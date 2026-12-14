"""
In-app beta feedback reports (/api/lab/feedback/*) and sanitized Dev-Ticket-Bridge.

Covers:
  - Sign-in gate & role enforcement: anonymous 401, participant 403, educator/admin
    201 on POST; admin-only 200 on GET/PATCH/screenshot (educator 403).
  - Session CSRF enforcement on POST and PATCH.
  - Validation of category, message length (max 4000), GitHub issue URL format,
    and screenshot uploads (PNG/JPEG/WEBP magic+Pillow verification, 8 MB limit,
    atomic write with mode 0600, strict path confinement on download).
  - Automatic table creation via init_db() and ON DELETE SET NULL when an
    educator account or course is deleted.
  - Operator triage CLI (`devserver/scripts/feedback_triage.py`): listing,
    stripping personal reporter data + redacting e-mails, dry-run, and
    GitHub issue URL write-back.

Run: venv/bin/python -m pytest devserver/tests/test_feedback.py -q
"""
from __future__ import annotations

import datetime as _dt
import io
import json
import stat
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from flask import Flask
from PIL import Image

from my_app.lab import db as lab_db
from my_app.lab import models as M
from my_app.lab import sign_in_gate, terms
from my_app.lab.auth_service import enforce_session_csrf, hash_password
from my_app.lab.db import Base, SessionLocal, engine
from my_app.routes import feedback_routes as fb_routes
from my_app.routes.auth_routes import auth_bp
from my_app.routes.courses_routes import courses_bp
from my_app.routes.feedback_routes import feedback_bp
from my_app.utils.url_ids import install_row_id_converter
from scripts import feedback_triage


def _png_bytes(color=(76, 175, 80)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (8, 8), color=color).save(buf, format="PNG")
    return buf.getvalue()


def _jpeg_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (8, 8), color=(30, 60, 90)).save(buf, format="JPEG")
    return buf.getvalue()


def _webp_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (8, 8), color=(120, 40, 200)).save(buf, format="WEBP")
    return buf.getvalue()


@pytest.fixture
def app(tmp_path, monkeypatch):
    SessionLocal.remove()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    fb_dir = tmp_path / "feedback_uploads"
    monkeypatch.setattr(fb_routes, "FEEDBACK_DIR", fb_dir)

    flask_app = Flask(__name__)
    flask_app.secret_key = "test-feedback-secret"
    flask_app.config["TESTING"] = True
    install_row_id_converter(flask_app)
    flask_app.register_blueprint(auth_bp)
    flask_app.register_blueprint(courses_bp)
    flask_app.register_blueprint(feedback_bp)
    sign_in_gate.install(flask_app)
    flask_app.before_request(enforce_session_csrf)

    @flask_app.teardown_appcontext
    def _cleanup(_exc=None):
        SessionLocal.remove()

    yield flask_app
    SessionLocal.remove()


def _make_user(role: M.Role, *, email: str, display_name: str, password: str = "valid-long-test-password") -> int:
    db = SessionLocal()
    u = M.User(
        role=role,
        email=email,
        display_name=display_name,
        password_hash=hash_password(password),
        is_active=True,
    )
    db.add(u)
    db.commit()
    return u.id


def _sign_in(client, identifier: str, password: str = "valid-long-test-password") -> str:
    resp = client.post(
        "/api/auth/login",
        json={
            "identifier": identifier,
            "password": password,
            "accept_terms": terms.TERMS_VERSION,
            "language": "de",
        },
    )
    assert resp.status_code == 200, resp.get_json()
    csrf_resp = client.get("/api/auth/csrf")
    assert csrf_resp.status_code == 200
    return csrf_resp.get_json()["csrf_token"]


def _enter_as_place(app) -> tuple:
    """Create a course with an approved running date and sign a participant client in."""
    admin_client = app.test_client()
    _make_user(M.Role.admin, email="admin@example.org", display_name="Admin")
    csrf = _sign_in(admin_client, "admin@example.org")
    course_resp = admin_client.post(
        "/api/courses",
        json={"title": "Workshop A", "safety_level": "youth"},
        headers={"X-CSRF-Token": csrf},
    )
    assert course_resp.status_code == 201
    cid = course_resp.get_json()["course"]["id"]
    now = _dt.datetime.now(_dt.timezone.utc)
    db = SessionLocal()
    db.add(
        M.CourseDate(
            course_id=cid,
            starts_at=now - _dt.timedelta(minutes=5),
            ends_at=now + _dt.timedelta(hours=2),
            state=M.CourseDateState.approved,
            autostart=True,
        )
    )
    db.commit()
    place_resp = admin_client.post(
        f"/api/courses/{cid}/places",
        json={"count": 1},
        headers={"X-CSRF-Token": csrf},
    )
    code = place_resp.get_json()["places"][0]["code"]
    part = app.test_client()
    login_resp = part.post("/api/auth/participant-login", json={"code": code})
    assert login_resp.status_code == 200
    part_csrf = part.get("/api/auth/csrf").get_json()["csrf_token"]
    return part, part_csrf, admin_client, csrf, cid


def test_anonymous_and_participant_cannot_submit_or_read_feedback(app):
    anon = app.test_client()
    assert anon.post("/api/lab/feedback", json={"category": "bug", "message": "x"}).status_code == 401
    assert anon.get("/api/lab/feedback").status_code == 401

    part, part_csrf, _, _, _ = _enter_as_place(app)
    resp = part.post(
        "/api/lab/feedback",
        json={"category": "bug", "message": "Cannot submit as place"},
        headers={"X-CSRF-Token": part_csrf},
    )
    assert resp.status_code == 403
    assert part.get("/api/lab/feedback").status_code == 403


def test_csrf_required_on_post_and_patch(app):
    _make_user(M.Role.admin, email="admin@example.org", display_name="Admin")
    client = app.test_client()
    csrf = _sign_in(client, "admin@example.org")

    no_csrf = client.post("/api/lab/feedback", json={"category": "bug", "message": "Missing token"})
    assert no_csrf.status_code == 403
    assert no_csrf.get_json()["error"] == "csrf_token_invalid"

    ok = client.post(
        "/api/lab/feedback",
        json={"category": "bug", "message": "With token"},
        headers={"X-CSRF-Token": csrf},
    )
    assert ok.status_code == 201
    rid = ok.get_json()["report"]["id"]

    patch_no_csrf = client.patch(f"/api/lab/feedback/{rid}", json={"status": "triaged"})
    assert patch_no_csrf.status_code == 403
    assert patch_no_csrf.get_json()["error"] == "csrf_token_invalid"


def test_educator_can_submit_with_screenshot_and_context_but_cannot_list_or_patch(app):
    _make_user(M.Role.educator, email="edu@example.org", display_name="Kursleitung Eins")
    _make_user(M.Role.admin, email="admin@example.org", display_name="Admin")

    edu = app.test_client()
    edu_csrf = _sign_in(edu, "edu@example.org")

    ctx = {
        "path": "/together",
        "view_type": "resona",
        "safety_level": "youth",
        "active_models": ["mistral/mistral-large"],
        "last_run_id": "run_20261208_abc",
        "viewport": "1440x900",
        "user_agent": "Mozilla/5.0 Test",
        "locale": "de",
        "timestamp": "2026-12-08T14:30:00Z",
        "ignored_field": "drop-me",
    }
    resp = edu.post(
        "/api/lab/feedback",
        data={
            "category": "bug",
            "message": "Die Karte lässt sich auf /together nicht schließen.",
            "context": json.dumps(ctx),
            "screenshot": (io.BytesIO(_png_bytes()), "screen.png", "image/png"),
        },
        content_type="multipart/form-data",
        headers={"X-CSRF-Token": edu_csrf},
    )
    assert resp.status_code == 201, resp.get_json()
    assert "no-store" in resp.headers.get("Cache-Control", "")
    report = resp.get_json()["report"]
    assert report["category"] == "bug"
    assert report["status"] == "open"
    assert report["has_screenshot"] is True
    assert report["context"]["path"] == "/together"
    assert "ignored_field" not in report["context"]

    # Stored file permissions must be 0600 inside FEEDBACK_DIR
    files = list(fb_routes.FEEDBACK_DIR.iterdir())
    assert len(files) == 1
    assert stat.S_IMODE(files[0].stat().st_mode) == 0o600

    # Educator cannot access admin routes
    assert edu.get("/api/lab/feedback").status_code == 403
    assert edu.get(f"/api/lab/feedback/{report['id']}/screenshot").status_code == 403
    assert edu.patch(
        f"/api/lab/feedback/{report['id']}",
        json={"status": "triaged"},
        headers={"X-CSRF-Token": edu_csrf},
    ).status_code == 403

    # Admin can list, inspect screenshot and update triage metadata
    admin = app.test_client()
    admin_csrf = _sign_in(admin, "admin@example.org")
    listing = admin.get("/api/lab/feedback")
    assert listing.status_code == 200
    data = listing.get_json()
    assert len(data["reports"]) == 1
    assert data["counts"]["open"] == 1

    img_resp = admin.get(f"/api/lab/feedback/{report['id']}/screenshot")
    assert img_resp.status_code == 200
    assert img_resp.mimetype == "image/png"
    assert img_resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert "no-store" in img_resp.headers.get("Cache-Control", "")
    assert img_resp.data[:8] == b"\x89PNG\r\n\x1a\n"

    patch_resp = admin.patch(
        f"/api/lab/feedback/{report['id']}",
        json={
            "status": "issue_created",
            "github_issue_url": "https://github.com/joeriben/AI4ArtsEd/issues/420",
            "admin_note": "Reproduziert und als Dev-Ticket erfasst.",
        },
        headers={"X-CSRF-Token": admin_csrf},
    )
    assert patch_resp.status_code == 200
    updated = patch_resp.get_json()["report"]
    assert updated["status"] == "issue_created"
    assert updated["github_issue_url"] == "https://github.com/joeriben/AI4ArtsEd/issues/420"
    assert updated["admin_note"] == "Reproduziert und als Dev-Ticket erfasst."


def test_validation_limits_and_screenshot_formats(app, monkeypatch):
    _make_user(M.Role.educator, email="edu@example.org", display_name="Edu")
    client = app.test_client()
    csrf = _sign_in(client, "edu@example.org")

    # Invalid category / empty / overlong message
    assert client.post(
        "/api/lab/feedback",
        json={"category": "other", "message": "x"},
        headers={"X-CSRF-Token": csrf},
    ).status_code == 400
    assert client.post(
        "/api/lab/feedback",
        json={"category": "idea", "message": "   "},
        headers={"X-CSRF-Token": csrf},
    ).status_code == 400
    assert client.post(
        "/api/lab/feedback",
        json={"category": "idea", "message": "a" * 4001},
        headers={"X-CSRF-Token": csrf},
    ).status_code == 400

    # Accept JPEG and WEBP
    for payload, fname, mime in [
        (_jpeg_bytes(), "shot.jpg", "image/jpeg"),
        (_webp_bytes(), "shot.webp", "image/webp"),
    ]:
        ok = client.post(
            "/api/lab/feedback",
            data={
                "category": "usage",
                "message": "Valid screenshot format",
                "screenshot": (io.BytesIO(payload), fname, mime),
            },
            content_type="multipart/form-data",
            headers={"X-CSRF-Token": csrf},
        )
        assert ok.status_code == 201

    # Reject fake PNG (SVG/HTML spoofed as image/png)
    spoof = client.post(
        "/api/lab/feedback",
        data={
            "category": "bug",
            "message": "Spoofed image",
            "screenshot": (io.BytesIO(b"<svg><script>alert(1)</script></svg>"), "x.png", "image/png"),
        },
        content_type="multipart/form-data",
        headers={"X-CSRF-Token": csrf},
    )
    assert spoof.status_code == 400
    assert spoof.get_json()["error"] == "invalid_image_type"

    # Reject oversized screenshot (> MAX_SCREENSHOT_BYTES)
    monkeypatch.setattr(fb_routes, "MAX_SCREENSHOT_BYTES", 64)
    big = client.post(
        "/api/lab/feedback",
        data={
            "category": "bug",
            "message": "Oversized image",
            "screenshot": (io.BytesIO(_png_bytes()), "big.png", "image/png"),
        },
        content_type="multipart/form-data",
        headers={"X-CSRF-Token": csrf},
    )
    assert big.status_code == 413
    assert big.get_json()["error"] == "image_too_large"


def test_patch_rejects_invalid_github_url_and_screenshot_rejects_path_traversal(app):
    _make_user(M.Role.admin, email="admin@example.org", display_name="Admin")
    admin = app.test_client()
    csrf = _sign_in(admin, "admin@example.org")

    created = admin.post(
        "/api/lab/feedback",
        json={"category": "bug", "message": "Check url validation"},
        headers={"X-CSRF-Token": csrf},
    ).get_json()["report"]
    rid = created["id"]

    bad_url = admin.patch(
        f"/api/lab/feedback/{rid}",
        json={"github_issue_url": "javascript:alert(1)"},
        headers={"X-CSRF-Token": csrf},
    )
    assert bad_url.status_code == 400

    # Tampered DB value with traversal attempt must be rejected with 404
    db = SessionLocal()
    row = db.get(M.FeedbackReport, rid)
    row.screenshot_path = "../../etc/passwd"
    db.commit()
    assert admin.get(f"/api/lab/feedback/{rid}/screenshot").status_code == 404


def test_deleting_user_sets_feedback_user_id_null(app):
    uid = _make_user(M.Role.educator, email="gone@example.org", display_name="Gone Educator")
    db = SessionLocal()
    report = M.FeedbackReport(
        user_id=uid,
        category=M.FeedbackCategory.idea,
        message="Keep technical feedback after account deletion",
    )
    db.add(report)
    db.commit()
    rid = report.id

    user = db.get(M.User, uid)
    db.delete(user)
    db.commit()
    db.expire_all()

    kept = db.get(M.FeedbackReport, rid)
    assert kept is not None
    assert kept.user_id is None
    assert kept.to_dict()["user_display_name"] is None


def test_init_db_creates_feedback_reports_table_idempotently(app):
    lab_db.init_db()
    db = SessionLocal()
    assert db.query(M.FeedbackReport).count() == 0


def test_feedback_triage_cli_strips_personal_data_and_updates_db(app, monkeypatch):
    uid = _make_user(
        M.Role.educator,
        email="privat.person@schule.example.org",
        display_name="Maxine Musterperson",
    )
    db = SessionLocal()
    report = M.FeedbackReport(
        user_id=uid,
        category=M.FeedbackCategory.bug,
        message="Fehler beim Speichern. Rückfragen an privat.person@schule.example.org bitte.",
        context_json=json.dumps({
            "path": "/x2x-flow",
            "view_type": "x2x_flow",
            "safety_level": "youth",
            "active_models": ["flux2"],
            "last_run_id": "run_99",
            "viewport": "1280x800",
        }),
    )
    db.add(report)
    db.commit()
    rid = report.id

    db_path = Path(str(engine.url.database))
    listed = feedback_triage.list_reports(db_path, status="open")
    assert len(listed) == 1
    assert listed[0]["id"] == rid

    # Dry run strips all personal reporter info and redacts e-mail in message
    dry = feedback_triage.create_github_issue(
        db_path, rid, "joeriben/AI4ArtsEd", dry_run=True
    )
    assert dry["dry_run"] is True
    assert "Maxine" not in dry["body"]
    assert "privat.person@schule.example.org" not in dry["body"]
    assert "privat.person@schule.example.org" not in dry["title"]
    assert "[redacted-email]" in dry["body"]
    assert "/x2x-flow" in dry["body"]
    assert "run_99" in dry["body"]

    # Real run with mocked `gh issue create` writes URL back and sets status=issue_created
    called = {}

    def fake_run(cmd, capture_output=True, text=True, check=False):
        called["cmd"] = cmd
        return subprocess.CompletedProcess(
            cmd, 0, stdout="https://github.com/joeriben/AI4ArtsEd/issues/777\n", stderr=""
        )

    monkeypatch.setattr(feedback_triage.subprocess, "run", fake_run)
    res = feedback_triage.create_github_issue(db_path, rid, "joeriben/AI4ArtsEd")
    assert res["github_issue_url"] == "https://github.com/joeriben/AI4ArtsEd/issues/777"
    assert called["cmd"][:4] == ["gh", "issue", "create", "--repo=joeriben/AI4ArtsEd"]

    db.expire_all()
    updated = db.get(M.FeedbackReport, rid)
    assert updated.github_issue_url == "https://github.com/joeriben/AI4ArtsEd/issues/777"
    assert updated.status == M.FeedbackStatus.issue_created


def test_feedback_triage_redacts_known_reporter_course_and_unicode_idn_emails(app, monkeypatch):
    db = SessionLocal()
    user = M.User(
        role=M.Role.educator,
        email="sabine.müller@gymnasium-fürth.example",
        username="smueller",
        display_name="Dr. Sabine Müller",
        password_hash=hash_password("valid-long-test-password"),
        is_active=True,
    )
    db.add(user)
    db.flush()

    direct_course = M.Course(name="Leistungskurs Kunst Q12 Beispielschule", safety_level="youth")
    led_course = M.Course(name="Seminar Bildkritik Oberstufe", safety_level="youth")
    db.add_all([direct_course, led_course])
    db.flush()
    db.add(M.CourseEducator(course_id=led_course.id, user_id=user.id))

    # Include NFD umlaut, IDN domain, punctuation, URL-encoded name/email,
    # self-mention of display_name/username/courses, and path with ?query#hash.
    nfd_email = "sabine.müller@beispiel-fürth.de"
    report = M.FeedbackReport(
        user_id=user.id,
        course_id=direct_course.id,
        category=M.FeedbackCategory.bug,
        message=(
            "Export in Leistungskurs Kunst Q12 Beispielschule bricht ab "
            "(auch in Seminar Bildkritik Oberstufe).\n"
            f"Kontakt: sabine.müller@fau.example, ({nfd_email}).\n"
            "Link: https://example.invalid/?name=Sabine%20M%C3%BCller&mail=sabine.m%C3%BCller%40gymnasium-f%C3%BCrth.example\n"
            "Viele Grüße, Dr. Sabine Müller (smueller) — Rückfragen an Frau Müller."
        ),
        context_json=json.dumps({
            "path": "/courses/12?invite=secret_token&user=smueller#panel",
            "view_type": "courses",
            "active_models": ["flux2"],
        }),
    )
    db.add(report)
    db.commit()
    rid = report.id

    db_path = Path(str(engine.url.database))
    dry = feedback_triage.create_github_issue(
        db_path,
        rid,
        "joeriben/AI4ArtsEd",
        title_override="- Bug gemeldet von Dr. Sabine Müller (smueller) in Leistungskurs Kunst Q12 Beispielschule",
        labels=["bug", "triage"],
        dry_run=True,
    )

    combined = dry["title"] + "\n" + dry["body"]
    for leaked in (
        "Sabine",
        "Müller",
        "Müller",
        "sabine.mü",
        "smueller",
        "gymnasium-fürth",
        "beispiel-fürth",
        "fau.example",
        "Leistungskurs Kunst Q12 Beispielschule",
        "Seminar Bildkritik Oberstufe",
        "Sabine%20M%C3%BCller",
        "secret_token",
        "#panel",
    ):
        assert leaked.lower() not in combined.lower(), f"leaked {leaked!r} in:\n{combined}"

    assert "[redacted-email]" in dry["body"]
    assert "[redacted-reporter]" in dry["title"]
    assert "[redacted-reporter]" in dry["body"]
    assert "[redacted-course]" in dry["title"]
    assert "[redacted-course]" in dry["body"]
    assert "`/courses/12`" in dry["body"]
    # Punctuation around redacted email stays intact
    assert "([redacted-email])." in dry["body"]

    # CLI flags use --flag=value form so a leading '-' title cannot be parsed as a flag
    cmd = dry["command"]
    assert cmd[:4] == ["gh", "issue", "create", "--repo=joeriben/AI4ArtsEd"]
    assert any(arg.startswith("--title=- Bug gemeldet von [redacted-reporter]") for arg in cmd)
    assert any(arg.startswith("--body=") for arg in cmd)
    assert "--label=bug" in cmd
    assert "--label=triage" in cmd


def test_feedback_triage_preserves_generic_words_and_name_particles():
    report = {
        "id": 99,
        "category": "bug",
        "message": "Im Admin-Reiter fehlt der Knopf von links nach rechts. Gruß, Eva von Berg.",
        "created_at": "2026-12-08T12:00:00Z",
        "has_screenshot": False,
        "context": {"path": "/settings?tab=feedback#top"},
        "_redaction": {
            "display_name": "Dr. Eva von Berg",
            "username": "admin",
            "email": "admin@example.org",
            "courses": [],
        },
    }
    title, body = feedback_triage.build_sanitized_issue(report)
    assert "Eva" not in body and "Berg" not in body
    assert "Eva" not in title and "Berg" not in title
    # Generic role word and German preposition remain intact in technical prose
    assert "Im Admin-Reiter fehlt der Knopf von links nach rechts." in body
    assert "`/settings`" in body
    assert "tab=feedback" not in body


def test_feedback_triage_redacts_umlaut_ascii_hyphen_cjk_hangul_and_nfd_urls():
    # 1. Umlaut display_name + ASCII e-mail with empty username
    report_umlaut = {
        "id": 11,
        "category": "bug",
        "message": (
            "Beim Export hängt das Bild. Viele Grüße, Frau Mueller (bzw. Sabine Mueller).\n"
            "Callback: https://atelier.example.org/callback?name=Sabine%20Mu%CC%88ller&alt=Sabine%20Mueller"
        ),
        "created_at": "2026-12-08T16:00:00Z",
        "has_screenshot": False,
        "context": {},
        "_redaction": {
            "display_name": "Dr. Sabine Müller",
            "username": "",
            "email": "sabine.mueller@example.org",
            "courses": [],
        },
    }
    title_u, body_u = feedback_triage.build_sanitized_issue(report_umlaut)
    combined_u = title_u + "\n" + body_u
    for leaked in ("Sabine", "Mueller", "Müller", "Mu%CC%88ller"):
        assert leaked.lower() not in combined_u.lower(), f"leaked {leaked!r} in:\n{combined_u}"
    assert "Frau [redacted-reporter] (bzw. [redacted-reporter])." in body_u
    assert "?name=[redacted-reporter]&alt=[redacted-reporter]" in body_u

    # 2. Hyphenated double names (both full tokens and split parts + transliteration)
    report_hyphen = {
        "id": 12,
        "category": "bug",
        "message": (
            "Rückmeldung von Frau Lüdenscheid (Anna) und Luedenscheid / Lena: "
            "Canvas friert ein."
        ),
        "created_at": "2026-12-08T16:01:00Z",
        "has_screenshot": False,
        "context": {},
        "_redaction": {
            "display_name": "Dr. Anna-Lena Müller-Lüdenscheid",
            "username": "",
            "email": "anna-lena@example.org",
            "courses": [],
        },
    }
    title_h, body_h = feedback_triage.build_sanitized_issue(report_hyphen)
    combined_h = title_h + "\n" + body_h
    for leaked in ("Lüdenscheid", "Luedenscheid", "Anna", "Lena"):
        assert leaked.lower() not in combined_h.lower(), f"leaked {leaked!r} in:\n{combined_h}"
    assert "Canvas friert ein." in body_h

    # 3. Korean & Traditional Chinese names (2-char names and suffix-attached particles)
    report_ko = {
        "id": 13,
        "category": "bug",
        "message": "안녕하세요, 김민수입니다. 이진 선생님과 미술반에서 테스트 중 오류가 납니다.",
        "created_at": "2026-12-08T16:02:00Z",
        "has_screenshot": False,
        "context": {},
        "_redaction": {
            "display_name": "김민수",
            "username": "이진",
            "email": "ko.teacher@example.org",
            "courses": ["미술반"],
        },
    }
    title_ko, body_ko = feedback_triage.build_sanitized_issue(report_ko)
    for leaked in ("김민수", "이진", "미술반"):
        assert leaked not in title_ko and leaked not in body_ko
    assert "[redacted-reporter]입니다." in body_ko
    assert "[redacted-reporter] 선생님과 [redacted-course]에서" in body_ko

    report_zh = {
        "id": 14,
        "category": "usage",
        "message": "你好，我是陳美玲老師，請聯絡王明確認匯出問題。",
        "created_at": "2026-12-08T16:03:00Z",
        "has_screenshot": False,
        "context": {},
        "_redaction": {
            "display_name": "陳 美玲",
            "username": "王明",
            "email": "zh.teacher@example.org",
            "courses": [],
        },
    }
    title_zh, body_zh = feedback_triage.build_sanitized_issue(report_zh)
    for leaked in ("陳美玲", "王明"):
        assert leaked not in title_zh and leaked not in body_zh
    assert "我是[redacted-reporter]老師，請聯絡[redacted-reporter]確認匯出問題。" in body_zh


def test_feedback_triage_punycode_tlds_functional_emails_sentinels_and_retina_assets():
    # 1. Punycode TLDs (.xn--j1amh, .xn--90ae, .xn--3e0b707e) and Retina assets
    report_puny = {
        "id": 20,
        "category": "bug",
        "message": (
            "Kontakt: olena@school.xn--j1amh oder ivan@uni.xn--90ae oder "
            "kim@art.xn--3e0b707e und user@xn--mnchen-3ya.xn--p1ai.\n"
            "Encoded IDN TLD: https://example.invalid/?m=olena%40school.%D1%83%D0%BA%D1%80&ok=1\n"
            "Assets: logo@2x.png, icon@3x.webp, hero@2x.png. und img@1.5x.svg "
            "(vs echte Mail user@2x.png.example.org)."
        ),
        "created_at": "2026-12-08T16:04:00Z",
        "has_screenshot": False,
        "context": {},
        "_redaction": {"display_name": "", "username": "", "email": "", "courses": []},
    }
    _, body_p = feedback_triage.build_sanitized_issue(report_puny)
    for leaked in (
        "xn--j1amh",
        "xn--90ae",
        "xn--3e0b707e",
        "xn--p1ai",
        "xn--mnchen-3ya",
        "%D1%83%D0%BA%D1%80",
        "user@2x.png.example.org",
    ):
        assert leaked not in body_p, f"leaked {leaked!r} in:\n{body_p}"
    assert "Kontakt: [redacted-email] oder [redacted-email] oder [redacted-email] und [redacted-email]." in body_p
    assert "?m=[redacted-email]&ok=1" in body_p
    assert "Assets: logo@2x.png, icon@3x.webp, hero@2x.png. und img@1.5x.svg" in body_p
    assert "(vs echte Mail [redacted-email])." in body_p

    # 2. Functional school e-mail local parts must not redact domain prose
    report_func = {
        "id": 21,
        "category": "bug",
        "message": (
            "Im Kurs Kunst wird auf dem Canvas-Board das Bild für das Seminar nicht geladen "
            "(Kontakt: kunst@gymnasium-musterstadt.example)."
        ),
        "created_at": "2026-12-08T16:05:00Z",
        "has_screenshot": False,
        "context": {},
        "_redaction": {
            "display_name": "Fachschaft Kunst",
            "username": "",
            "email": "kunst@gymnasium-musterstadt.example",
            "courses": [],
        },
    }
    _, body_f = feedback_triage.build_sanitized_issue(report_func)
    assert "Im Kurs Kunst wird auf dem Canvas-Board das Bild für das Seminar nicht geladen" in body_f
    assert "(Kontakt: [redacted-email])." in body_f
    assert "kunst@gymnasium-musterstadt.example" not in body_f

    # 3. No cascading corruption of `[redacted-...]` placeholders
    report_cascade = {
        "id": 22,
        "category": "bug",
        "message": "In course Seminar X mail an a@b.de von Course Leader.",
        "created_at": "2026-12-08T16:06:00Z",
        "has_screenshot": False,
        "context": {},
        "_redaction": {
            "display_name": "Course Leader",
            "username": "reporter",
            "email": "reporter@example.org",
            "courses": ["Seminar X"],
        },
    }
    _, body_c = feedback_triage.build_sanitized_issue(report_cascade)
    assert "In course [redacted-course] mail an [redacted-email] von [redacted-reporter]." in body_c
    assert "[redacted-[redacted-" not in body_c

    # Direct redact_text() call with adversarial rules matching placeholder words
    direct = feedback_triage.redact_text(
        "mail a@b.de course reporter redacted",
        entity_rules=[
            (feedback_triage._build_term_pattern("course"), "[redacted-course]"),
            (feedback_triage._build_term_pattern("reporter"), "[redacted-reporter]"),
            (feedback_triage._build_term_pattern("redacted"), "[redacted-reporter]"),
        ],
    )
    assert direct == "mail [redacted-email] [redacted-course] [redacted-reporter] [redacted-reporter]"


def test_feedback_triage_pct_delimiters_email_display_name_reverse_umlaut_and_cjk_titles():
    # 1. Percent-encoded ASCII & UTF-8 space delimiters before ASCII tokens in URLs and context["path"]
    report_url = {
        "id": 30,
        "category": "bug",
        "message": (
            "Siehe https://atelier.example.org/cb?user=Frau%20Mueller&note=Hallo%20Sabine"
            "&name=Mu%CC%88ller%2C%20Sabine&u=id%3Asmueller&n=a%C2%A0Mueller&c=2026%20Atelierkurs"
        ),
        "created_at": "2026-12-08T18:10:00Z",
        "has_screenshot": False,
        "context": {
            "path": "/files/Entwurf%20Mueller.png?token=secret#frag",
            "last_run_id": "/kurs/2026%20Atelierkurs",
        },
        "_redaction": {
            "display_name": "Dr. Sabine Müller",
            "username": "smueller",
            "email": "sabine.mueller@uni.example.org",
            "courses": ["Atelierkurs"],
        },
    }
    title_u, body_u = feedback_triage.build_sanitized_issue(report_url)
    combined_u = title_u + "\n" + body_u
    for leaked in ("Mueller", "Sabine", "Mu%CC%88ller", "smueller", "Atelierkurs", "token=secret"):
        assert leaked.lower() not in combined_u.lower(), f"leaked {leaked!r} in:\n{combined_u}"
    assert (
        "?user=Frau%20[redacted-reporter]&note=Hallo%20[redacted-reporter]"
        "&name=[redacted-reporter]%2C%20[redacted-reporter]&u=id%3A[redacted-reporter]"
        "&n=a%C2%A0[redacted-reporter]&c=2026%20[redacted-course]"
    ) in body_u
    assert "`/files/Entwurf%20[redacted-reporter].png`" in body_u
    assert "`/kurs/2026%20[redacted-course]`" in body_u

    # Hyphenated double name inside percent-encoded URL parameters
    report_hyphen_url = {
        "id": 31,
        "category": "bug",
        "message": (
            "https://atelier.example.org/cb?who=Frau%20Luedenscheid"
            "&first=Hallo%20Anna-Lena&part=Hi%20Lena"
        ),
        "created_at": "2026-12-08T18:11:00Z",
        "has_screenshot": False,
        "context": {},
        "_redaction": {
            "display_name": "Dr. Anna-Lena Müller-Lüdenscheid",
            "username": "",
            "email": "anna-lena@example.org",
            "courses": [],
        },
    }
    title_hu, body_hu = feedback_triage.build_sanitized_issue(report_hyphen_url)
    combined_hu = title_hu + "\n" + body_hu
    for leaked in ("Luedenscheid", "Anna", "Lena"):
        assert leaked.lower() not in combined_hu.lower(), f"leaked {leaked!r} in:\n{combined_hu}"
    assert "?who=Frau%20[redacted-reporter]&first=Hallo%20[redacted-reporter]&part=Hi%20[redacted-reporter]" in body_hu

    # UTF-8 multibyte bytes (e.g. %BC in %C3%BCber) must NOT act as word delimiters
    report_utf8_guard = {
        "id": 32,
        "category": "bug",
        "message": "Link: https://example.org/?q=%C3%BCber%20ber",
        "created_at": "2026-12-08T18:12:00Z",
        "has_screenshot": False,
        "context": {},
        "_redaction": {"display_name": "", "username": "ber", "email": "", "courses": []},
    }
    _, body_g = feedback_triage.build_sanitized_issue(report_utf8_guard)
    assert "?q=%C3%BCber%20[redacted-reporter]" in body_g

    # 2. Account created without display_name (display_name = email) + reverse umlaut + no domain leakage
    report_nodn = {
        "id": 33,
        "category": "bug",
        "message": (
            "Beim Export hängt das Bild an der Hochschule (UNI). "
            "Viele Grüße, Sabine Müller (Frau Müller) / ?x=M%C3%BCller&y=Mu%CC%88ller"
        ),
        "created_at": "2026-12-08T18:13:00Z",
        "has_screenshot": False,
        "context": {},
        "_redaction": {
            "display_name": "sabine.mueller@uni.example.org",
            "username": "",
            "email": "sabine.mueller@uni.example.org",
            "courses": [],
        },
    }
    title_nd, body_nd = feedback_triage.build_sanitized_issue(report_nodn)
    combined_nd = title_nd + "\n" + body_nd
    for leaked in ("Sabine", "Müller", "Mueller", "M%C3%BCller", "Mu%CC%88ller"):
        assert leaked.lower() not in combined_nd.lower(), f"leaked {leaked!r} in:\n{combined_nd}"
    assert "an der Hochschule (UNI)." in body_nd
    assert "Viele Grüße, [redacted-reporter] [redacted-reporter] (Frau [redacted-reporter])" in body_nd
    assert "?x=[redacted-reporter]&y=[redacted-reporter]" in body_nd

    # Combined multi-digraph reverse umlaut (oeztuerk -> Öztürk, strauss -> Strauß) + case-encoded URLs
    report_rev = {
        "id": 34,
        "category": "bug",
        "message": (
            "Institut-Test: Öztürk, Strauß, Lüdenscheid, "
            "?u=%C3%96zt%C3%BCrk&l=%C3%B6zt%C3%BCrk&n=O%CC%88ztu%CC%88rk"
        ),
        "created_at": "2026-12-08T18:14:00Z",
        "has_screenshot": False,
        "context": {},
        "_redaction": {
            "display_name": "Bärbel Strauss <oeztuerk.luedenscheid@institut.example.org>",
            "username": "",
            "email": "oeztuerk.luedenscheid@institut.example.org",
            "courses": [],
        },
    }
    title_rev, body_rev = feedback_triage.build_sanitized_issue(report_rev)
    combined_rev = title_rev + "\n" + body_rev
    for leaked in ("Öztürk", "Strauß", "Lüdenscheid", "Bärbel", "%C3%96zt%C3%BCrk", "%C3%B6zt%C3%BCrk", "O%CC%88ztu%CC%88rk"):
        assert leaked.lower() not in combined_rev.lower(), f"leaked {leaked!r} in:\n{combined_rev}"
    assert "Institut-Test:" in body_rev

    # 3. CJK/Hangul suffix titles and U+3000 fullwidth space (without corrupting domain prose)
    for rid, dn, uname, msg, forbidden, expected in (
        (35, "陳美玲老師", "", "你好，我是陳美玲，匯出失敗。", ("陳美玲",), "你好，我是[redacted-reporter]，匯出失敗。"),
        (36, "김민수선생님", "", "안녕하세요, 김민수입니다.", ("김민수",), "안녕하세요, [redacted-reporter]입니다."),
        (37, "王 明 老師", "", "你好，我是王明老師。", ("王明",), "你好，我是[redacted-reporter]老師。"),
        (38, "陳 美玲 老師", "", "你好，我是陳美玲老師。", ("陳美玲", "我是陳["), "你好，我是[redacted-reporter]老師。"),
        (
            39,
            "陳\u3000美玲",
            "王\u3000明",
            "你好，我是陳美玲老師，請聯絡王明確認匯出問題。URL: ?a=%E7%8E%8B%E3%80%80%E6%98%8E",
            ("陳美玲", "王明", "我是陳[", "%E7%8E%8B%E3%80%80%E6%98%8E"),
            "我是[redacted-reporter]老師，請聯絡[redacted-reporter]確認匯出問題。URL: ?a=[redacted-reporter]",
        ),
        (
            40,
            "김민수 교수",
            "",
            "김민수 교수입니다. 미술 교수법 테스트 중 오류가 발생했습니다.",
            ("김민수",),
            "[redacted-reporter]입니다. 미술 교수법 테스트 중 오류가 발생했습니다.",
        ),
    ):
        t_cjk, b_cjk = feedback_triage.build_sanitized_issue(
            {
                "id": rid,
                "category": "bug",
                "message": msg,
                "created_at": "2026-12-08T18:15:00Z",
                "has_screenshot": False,
                "context": {},
                "_redaction": {"display_name": dn, "username": uname, "email": "", "courses": []},
            }
        )
        comb_cjk = t_cjk + "\n" + b_cjk
        for leaked in forbidden:
            assert leaked not in comb_cjk, f"id={rid}: leaked {leaked!r} in:\n{comb_cjk}"
        assert expected in b_cjk, f"id={rid}: missing {expected!r} in:\n{b_cjk}"


def test_feedback_triage_mixed_encoded_idn_tlds_and_composite_functional_emails():
    # 1. Mixed Latin + UTF-8 percent-encoded IDN TLDs, %2E dots and URL delimiter preservation
    report_idn = {
        "id": 41,
        "category": "bug",
        "message": (
            "Mail: gast@schule.XN--J1AMH, info%40stadt.k%C3%B6ln, a%40b.verm%C3%B6gensberater, "
            "nfd%40stadt.ko%CC%88ln, dot%40stadt%2Ek%C3%B6ln, "
            "https://x.example.org/?note=Hallo%20info%40stadt.k%C3%B6ln%20text"
            "&m=kontakt%40schule.de%20siehe%20bild.png "
            "und mailto%3A%C3%B6zt%C3%BCrk%40stadt.k%C3%B6ln%C2%A0hier "
            "sowie olena%40school.%D1%83%D0%BA%D1%80 und kim%40art.%ED%95%9C%EA%B5%AD. "
            "Assets: logo@2x.png, logo%402x.png, logo%402x%2Epng."
        ),
        "created_at": "2026-12-08T18:16:00Z",
        "has_screenshot": False,
        "context": {},
        "_redaction": {"display_name": "", "username": "", "email": "", "courses": []},
    }
    title_i, body_i = feedback_triage.build_sanitized_issue(report_idn)
    comb_i = title_i + "\n" + body_i
    for leaked in (
        "XN--J1AMH",
        "k%C3%B6ln",
        "verm%C3%B6gensberater",
        "ko%CC%88ln",
        "kontakt%40schule.de",
        "%C3%B6zt%C3%BCrk",
        "%D1%83%D0%BA%D1%80",
        "%ED%95%9C%EA%B5%AD",
    ):
        assert leaked.lower() not in comb_i.lower(), f"leaked {leaked!r} in:\n{comb_i}"
    assert (
        "Mail: [redacted-email], [redacted-email], [redacted-email], "
        "[redacted-email], [redacted-email],"
    ) in body_i
    assert "?note=Hallo%20[redacted-email]%20text&m=[redacted-email]%20siehe%20bild.png" in body_i
    assert "mailto%3A[redacted-email]%C2%A0hier" in body_i
    assert "sowie [redacted-email] und [redacted-email]." in body_i
    assert "Assets: logo@2x.png, logo%402x.png, logo%402x%2Epng." in body_i

    # 2. Composite functional e-mail local parts must not redact compound domain prose
    report_comp = {
        "id": 42,
        "category": "bug",
        "message": (
            "Im Kunst-Kurs und im Atelier-Team stürzt das Canvas-Board ab "
            "(kunst-kurs@schule.example)."
        ),
        "created_at": "2026-12-08T18:17:00Z",
        "has_screenshot": False,
        "context": {},
        "_redaction": {
            "display_name": "Fachschaft Kunst",
            "username": "atelier-team",
            "email": "kunst-kurs@schule.example",
            "courses": [],
        },
    }
    _, body_c = feedback_triage.build_sanitized_issue(report_comp)
    assert "Im Kunst-Kurs und im Atelier-Team stürzt das Canvas-Board ab ([redacted-email])." in body_c
    assert "kunst-kurs@schule.example" not in body_c


def test_feedback_triage_encoded_uppercase_word_boundaries_and_rfc5322_affixes():
    # 1. Uppercase & mixed-case percent-encoded non-ASCII, capital sharp S, Cyrillic,
    # double-encoded sequences, and %C2%A0 / + spaces in multi-word courses
    report_upper = {
        "id": 50,
        "category": "bug",
        "message": (
            "URL: https://atelier.example.org/cb?u=SABINE%20M%C3%9CLLER"
            "&c=EINF%C3%9CHRUNG%20MALEREI&s2=STRAU%E1%BA%9E"
            "&cy=%D0%9A%D0%9E%D0%92%D0%90%D0%9B%D0%AC%D0%A7%D0%A3%D0%9A"
            "&nb=Seminar%C2%A0Bildkritik&pl=Seminar+Bildkritik"
            "&mx=sAbInE%20m%C3%9ClLeR&dbl=M%25C3%259CLLER"
        ),
        "created_at": "2026-12-08T19:30:00Z",
        "has_screenshot": False,
        "context": {"path": "/files/ENTWURF%20M%C3%9CLLER.PNG"},
        "_redaction": {
            "display_name": "sabine.mueller@uni.example.org",
            "username": "Олена Ковальчук",
            "email": "baerbel.strauss@uni.example.org",
            "courses": ["Einführung Malerei", "Seminar Bildkritik"],
        },
    }
    title_up, body_up = feedback_triage.build_sanitized_issue(report_upper)
    comb_up = title_up + "\n" + body_up
    for leaked in (
        "SABINE",
        "M%C3%9CLLER",
        "EINF%C3%9CHRUNG",
        "MALEREI",
        "STRAU%E1%BA%9E",
        "%D0%9A%D0%9E%D0%92%D0%90%D0%9B%D0%AC%D0%A7%D0%A3%D0%9A",
        "Seminar%C2%A0Bildkritik",
        "Seminar+Bildkritik",
        "m%C3%9ClLeR",
        "M%25C3%259CLLER",
    ):
        assert leaked.lower() not in comb_up.lower(), f"leaked {leaked!r} in:\n{comb_up}"
    assert (
        "?u=[redacted-reporter]%20[redacted-reporter]&c=[redacted-course]"
        "&s2=[redacted-reporter]&cy=[redacted-reporter]&nb=[redacted-course]"
        "&pl=[redacted-course]&mx=[redacted-reporter]%20[redacted-reporter]"
        "&dbl=[redacted-reporter]"
    ) in body_up
    assert "`/files/ENTWURF%20[redacted-reporter].PNG`" in body_up

    # 2. Strict word-boundary protection on percent-encoded umlauts and right UTF-8 boundary
    report_wb = {
        "id": 51,
        "category": "bug",
        "message": (
            "URL: https://atelier.example.org/cb?bg=Hintergr%C3%BCnde.png"
            "&p=sch%C3%B6ne%20Farben&w=wei%C3%9Fe_Fl%C3%A4che"
            "&nfd=Hintergru%CC%88nde.png&ok=Frau%20Gr%C3%BCn"
        ),
        "created_at": "2026-12-08T19:31:00Z",
        "has_screenshot": False,
        "context": {"path": "/assets/Hintergr%C3%BCnde.png"},
        "_redaction": {
            "display_name": "eva.gruen@uni.example.org",
            "username": "",
            "email": "peter.schoen@uni.example.org",
            "courses": ["Weiß"],
        },
    }
    _, body_wb = feedback_triage.build_sanitized_issue(report_wb)
    assert (
        "?bg=Hintergr%C3%BCnde.png&p=sch%C3%B6ne%20Farben&w=wei%C3%9Fe_Fl%C3%A4che"
        "&nfd=Hintergru%CC%88nde.png&ok=Frau%20[redacted-reporter]"
    ) in body_wb
    assert "`/assets/Hintergr%C3%BCnde.png`" in body_wb

    report_ber = {
        "id": 52,
        "category": "bug",
        "message": "Link: https://example.org/?q=ber%C3%BCcksichtigen&ok=%C3%BCber%20ber",
        "created_at": "2026-12-08T19:32:00Z",
        "has_screenshot": False,
        "context": {"path": "/docs/ber%C3%BChren.pdf"},
        "_redaction": {"display_name": "", "username": "ber", "email": "", "courses": []},
    }
    _, body_ber = feedback_triage.build_sanitized_issue(report_ber)
    assert "?q=ber%C3%BCcksichtigen&ok=%C3%BCber%20[redacted-reporter]" in body_ber
    assert "`/docs/ber%C3%BChren.pdf`" in body_ber

    # 3. RFC-5322 quoted/angle-bracketed names and CJK/Hangul parentheticals after suffix titles
    report_rfc = {
        "id": 53,
        "category": "bug",
        "message": "你好，我是陳美玲老師，請聯絡王明老師確認。視覺藝術課程正常。",
        "created_at": "2026-12-08T19:33:00Z",
        "has_screenshot": False,
        "context": {},
        "_redaction": {
            "display_name": '"陳 美玲" <chen.meiling@uni.example.org>',
            "username": "王 明 老師 (視覺藝術)",
            "email": "",
            "courses": [],
        },
    }
    title_rfc, body_rfc = feedback_triage.build_sanitized_issue(report_rfc)
    comb_rfc = title_rfc + "\n" + body_rfc
    for leaked in ("陳美玲", "王明", "我是陳["):
        assert leaked not in comb_rfc, f"leaked {leaked!r} in:\n{comb_rfc}"
    assert "你好，我是[redacted-reporter]老師，請聯絡[redacted-reporter]老師確認。視覺藝術課程正常。" in body_rfc

    report_rfc2 = {
        "id": 54,
        "category": "bug",
        "message": "請聯絡王明老師，김민수 교수입니다. 미술교육 및 視覺藝術 정상. Hallo Sabine.",
        "created_at": "2026-12-08T19:34:00Z",
        "has_screenshot": False,
        "context": {},
        "_redaction": {
            "display_name": '"王 明 老師 (視覺藝術)"<wang.ming@uni.example.org>',
            "username": "김민수 교수 (미술교육)",
            "email": "<sabine.mueller@uni.example.org>",
            "courses": [],
        },
    }
    _, body_rfc2 = feedback_triage.build_sanitized_issue(report_rfc2)
    assert "請聯絡[redacted-reporter]老師，[redacted-reporter] 교수입니다. 미술교육 및 視覺藝術 정상. Hallo [redacted-reporter]." in body_rfc2


def test_feedback_triage_functional_display_names_utf8_punctuation_and_subdomains():
    # 1. Composite functional display_names must not redact compound technical prose
    report_dn = {
        "id": 55,
        "category": "bug",
        "message": "Im Kunst-Kurs und im Atelier-Team stürzt das Canvas-Board ab.",
        "created_at": "2026-12-08T19:35:00Z",
        "has_screenshot": False,
        "context": {},
        "_redaction": {
            "display_name": "Atelier-Team",
            "username": "Dr. Kunst-Kurs",
            "email": "kunst-kurs@schule.example",
            "courses": [],
        },
    }
    _, body_dn = feedback_triage.build_sanitized_issue(report_dn)
    assert "Im Kunst-Kurs und im Atelier-Team stürzt das Canvas-Board ab." in body_dn

    # 2. Percent-encoded UTF-8 punctuation, emojis & CJK/Hangul neighbors around e-mails
    report_punct = {
        "id": 56,
        "category": "bug",
        "message": (
            "?q=%E2%80%9Einfo%40stadt.k%C3%B6ln%E2%80%9C"
            "&n=kontakt%40schule.de%E2%80%93bitte"
            "&zh=info%40stadt.k%C3%B6ln%EF%BC%8C%E8%AC%9D%E8%AC%9D"
            "&em=info%40stadt.de%F0%9F%98%80hi"
            " | 請聯絡info@schule.de確認 | 안녕하세요 info@schule.de입니다"
        ),
        "created_at": "2026-12-08T19:36:00Z",
        "has_screenshot": False,
        "context": {},
        "_redaction": {"display_name": "", "username": "", "email": "", "courses": []},
    }
    _, body_p = feedback_triage.build_sanitized_issue(report_punct)
    assert (
        "?q=%E2%80%9E[redacted-email]%E2%80%9C"
        "&n=[redacted-email]%E2%80%93bitte"
        "&zh=[redacted-email]%EF%BC%8C%E8%AC%9D%E8%AC%9D"
        "&em=[redacted-email]%F0%9F%98%80hi"
    ) in body_p
    assert "請聯絡[redacted-email]確認 | 안녕하세요 [redacted-email]입니다" in body_p

    # 3. Full subdomain e-mail redaction ahead of known shorter e-mail rules + NFD Hangul + Retina check
    report_sub = {
        "id": 57,
        "category": "bug",
        "user_email": "sabine@localhost",
        "message": (
            "Sub: info@stadt.de.archiv.koeln, info%40stadt.de.k%C3%B6ln, "
            "info%40stadt.de%2Earchiv%2Ekoeln, sabine%40localhost. "
            "NFD-KO: %E1%84%80%E1%85%B5%E1%86%B7%E1%84%86%E1%85%B5%E1%86%AB%E1%84%89%E1%85%AE. "
            "Retina vs IDN: logo@2x.png, user%402x.png.k%C3%B6ln."
        ),
        "created_at": "2026-12-08T19:37:00Z",
        "has_screenshot": False,
        "context": {},
        "_redaction": {
            "display_name": "김민수",
            "username": "",
            "email": "info@stadt.de",
            "courses": [],
        },
    }
    _, body_sub = feedback_triage.build_sanitized_issue(report_sub)
    assert "Sub: [redacted-email], [redacted-email], [redacted-email], [redacted-email]." in body_sub
    assert "NFD-KO: [redacted-reporter]." in body_sub
    assert "Retina vs IDN: logo@2x.png, [redacted-email]." in body_sub
