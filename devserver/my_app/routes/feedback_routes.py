"""
/api/lab/feedback/* — in-app beta feedback reports from course leaders and
admin triage (option A).

Course leaders and admins submit bug reports, usage questions and ideas
directly from ATELIER (SignInField -> FeedbackModal). Participants (five-
character place codes) have no access (403). Optional screenshots (PNG, JPEG,
WEBP up to 8 MB) are verified by content via Pillow and stored atomically with
mode 0600 under `devserver/var/feedback/`.

Admins inspect reports, download screenshots and record triage status, admin
notes and sanitized GitHub issue URLs in SettingsView -> Reports.

Every route stands behind the sign-in gate; POST and PATCH additionally carry
@require_csrf on top of enforce_session_csrf. All responses set
`Cache-Control: private, no-store`.

Location: devserver/my_app/routes/feedback_routes.py
"""
from __future__ import annotations

import io
import json
import logging
import os
import re
import tempfile
import uuid
from pathlib import Path
from typing import Any, Optional, Tuple

from flask import Blueprint, jsonify, request, send_file
from PIL import Image
from sqlalchemy import func

from my_app.lab.auth_service import (
    current_course_id,
    current_user,
    require_csrf,
    require_role,
)
from my_app.lab.db import SessionLocal
from my_app.lab.models import (
    FeedbackCategory,
    FeedbackReport,
    FeedbackStatus,
    Role,
)

logger = logging.getLogger(__name__)

feedback_bp = Blueprint("lab_feedback", __name__, url_prefix="/api/lab/feedback")

MAX_MESSAGE_LENGTH = 4000
MAX_ADMIN_NOTE_LENGTH = 4000
MAX_GITHUB_URL_LENGTH = 500
MAX_SCREENSHOT_BYTES = 8 * 1024 * 1024  # 8 MB
MAX_CONTEXT_BYTES = 16 * 1024

_ALLOWED_MIMES = frozenset({"image/png", "image/jpeg", "image/webp"})
_FORMAT_TO_EXT = {
    "PNG": (".png", "image/png"),
    "JPEG": (".jpg", "image/jpeg"),
    "WEBP": (".webp", "image/webp"),
}
_EXT_TO_MIME = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
}
_SAFE_FILENAME_RE = re.compile(r"^[a-f0-9]{32}\.(?:png|jpg|webp)$")
_GITHUB_ISSUE_URL_RE = re.compile(
    r"^https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/(?:issues|pull)/[0-9]+(?:#[A-Za-z0-9_.-]+)?$"
)
_ALLOWED_CONTEXT_KEYS = frozenset({
    "path",
    "view_type",
    "safety_level",
    "active_models",
    "last_run_id",
    "viewport",
    "user_agent",
    "locale",
    "timestamp",
})

# Default storage directory: devserver/var/feedback (gitignored).
# Overridable via AI4ARTSED_FEEDBACK_DIR or monkeypatching FEEDBACK_DIR in tests.
_DEVSERVER_DIR = Path(__file__).resolve().parents[2]
FEEDBACK_DIR = Path(
    os.environ.get("AI4ARTSED_FEEDBACK_DIR", str(_DEVSERVER_DIR / "var" / "feedback"))
)


def _no_store(response):
    response.headers["Cache-Control"] = "private, no-store"
    return response


def _sanitize_context(raw: Any) -> str:
    """Normalize client diagnostic context into a bounded JSON string."""
    if raw is None or raw == "":
        return "{}"
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except ValueError:
            return "{}"
    if not isinstance(raw, dict):
        return "{}"

    cleaned: dict[str, Any] = {}
    for key in _ALLOWED_CONTEXT_KEYS:
        if key not in raw:
            continue
        val = raw[key]
        if val is None:
            cleaned[key] = None
        elif key == "active_models" and isinstance(val, list):
            cleaned[key] = [str(item)[:160] for item in val[:20] if item is not None]
        elif isinstance(val, (str, int, float, bool)):
            cleaned[key] = str(val)[:500] if isinstance(val, str) else val

    encoded = json.dumps(cleaned, ensure_ascii=False, separators=(",", ":"))
    if len(encoded.encode("utf-8")) > MAX_CONTEXT_BYTES:
        return "{}"
    return encoded


def _validate_and_save_screenshot(file_storage) -> Tuple[Optional[str], Optional[Tuple[dict, int]]]:
    """Validate an uploaded image (size, MIME, Pillow header) and write mode 0600.

    Returns (filename, None) on success or (None, (error_payload, status_code)).
    """
    declared_mime = (file_storage.mimetype or "").strip().lower()
    if declared_mime and declared_mime != "application/octet-stream" and declared_mime not in _ALLOWED_MIMES:
        return None, ({"error": "invalid_image_type"}, 400)

    raw = file_storage.stream.read(MAX_SCREENSHOT_BYTES + 1)
    if not raw:
        return None, ({"error": "invalid_image_type"}, 400)
    if len(raw) > MAX_SCREENSHOT_BYTES:
        return None, ({"error": "image_too_large", "max_bytes": MAX_SCREENSHOT_BYTES}, 413)

    try:
        with Image.open(io.BytesIO(raw)) as img:
            fmt = (img.format or "").upper()
            img.verify()
    except Image.DecompressionBombError:
        return None, ({"error": "image_too_large", "max_bytes": MAX_SCREENSHOT_BYTES}, 413)
    except Exception:
        return None, ({"error": "invalid_image_type"}, 400)

    if fmt not in _FORMAT_TO_EXT:
        return None, ({"error": "invalid_image_type"}, 400)

    ext, _ = _FORMAT_TO_EXT[fmt]
    filename = f"{uuid.uuid4().hex}{ext}"

    target_dir = Path(FEEDBACK_DIR)
    target_dir.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(target_dir, 0o700)
    except OSError:
        pass

    target_path = target_dir / filename
    tmp_path: Optional[str] = None
    try:
        fd, tmp_path = tempfile.mkstemp(prefix=".fb_", suffix=ext, dir=str(target_dir))
        try:
            os.fchmod(fd, 0o600)
        except OSError:
            pass
        with os.fdopen(fd, "wb") as handle:
            handle.write(raw)
        os.chmod(tmp_path, 0o600)
        os.replace(tmp_path, target_path)
        tmp_path = None
    except OSError as exc:
        logger.error("[FEEDBACK] failed to store screenshot: %s", exc)
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
        return None, ({"error": "screenshot_save_failed"}, 500)

    return filename, None


@feedback_bp.route("", methods=["POST"])
@require_role(Role.educator)
@require_csrf
def create_feedback():
    """Submit a new in-app feedback report (educator or admin)."""
    if request.content_type and request.content_type.lower().startswith("multipart/form-data"):
        raw_category = (request.form.get("category") or "").strip().lower()
        raw_message = request.form.get("message") or ""
        raw_context = request.form.get("context")
        screenshot_file = request.files.get("screenshot")
    else:
        data = request.get_json(silent=True) or {}
        if not isinstance(data, dict):
            return _no_store(jsonify({"error": "invalid_payload"})), 400
        raw_category = str(data.get("category") or "").strip().lower()
        raw_message = data.get("message") if isinstance(data.get("message"), str) else ""
        raw_context = data.get("context")
        screenshot_file = None

    try:
        category = FeedbackCategory(raw_category)
    except ValueError:
        return _no_store(jsonify({"error": "invalid_category"})), 400

    message = raw_message.strip()
    if not message:
        return _no_store(jsonify({"error": "message_required"})), 400
    if len(message) > MAX_MESSAGE_LENGTH:
        return _no_store(
            jsonify({"error": "message_too_long", "max_length": MAX_MESSAGE_LENGTH})
        ), 400

    context_json = _sanitize_context(raw_context)

    screenshot_filename: Optional[str] = None
    if screenshot_file is not None and (screenshot_file.filename or screenshot_file.mimetype):
        screenshot_filename, err = _validate_and_save_screenshot(screenshot_file)
        if err is not None:
            payload, code = err
            return _no_store(jsonify(payload)), code

    user = current_user()
    course_id = current_course_id()
    db = SessionLocal()
    try:
        report = FeedbackReport(
            user_id=user.id if user is not None else None,
            course_id=course_id,
            category=category,
            message=message,
            screenshot_path=screenshot_filename,
            context_json=context_json,
            status=FeedbackStatus.open,
        )
        db.add(report)
        db.commit()
        db.refresh(report)
        payload = report.to_dict()
    except Exception:
        db.rollback()
        if screenshot_filename:
            try:
                (Path(FEEDBACK_DIR) / screenshot_filename).unlink(missing_ok=True)
            except OSError:
                pass
        raise

    logger.info(
        "[FEEDBACK] created report id=%s category=%s user=%s course=%s screenshot=%s",
        payload["id"],
        category.value,
        user.id if user is not None else None,
        course_id,
        bool(screenshot_filename),
    )
    return _no_store(jsonify({"report": payload})), 201


@feedback_bp.route("", methods=["GET"])
@require_role(Role.admin)
def list_feedback():
    """List feedback reports for admin triage, newest first."""
    raw_status = (request.args.get("status") or "").strip().lower()
    raw_category = (request.args.get("category") or "").strip().lower()

    status_filter: Optional[FeedbackStatus] = None
    if raw_status:
        try:
            status_filter = FeedbackStatus(raw_status)
        except ValueError:
            return _no_store(jsonify({"error": "invalid_status"})), 400

    category_filter: Optional[FeedbackCategory] = None
    if raw_category:
        try:
            category_filter = FeedbackCategory(raw_category)
        except ValueError:
            return _no_store(jsonify({"error": "invalid_category"})), 400

    db = SessionLocal()
    query = db.query(FeedbackReport)
    if status_filter is not None:
        query = query.filter(FeedbackReport.status == status_filter)
    if category_filter is not None:
        query = query.filter(FeedbackReport.category == category_filter)

    rows = (
        query.order_by(FeedbackReport.created_at.desc(), FeedbackReport.id.desc())
        .all()
    )

    counts = {s.value: 0 for s in FeedbackStatus}
    for st, cnt in db.query(FeedbackReport.status, func.count(FeedbackReport.id)).group_by(FeedbackReport.status).all():
        key = st.value if isinstance(st, FeedbackStatus) else str(st)
        counts[key] = int(cnt)

    return _no_store(
        jsonify({
            "reports": [r.to_dict() for r in rows],
            "counts": counts,
        })
    ), 200


@feedback_bp.route("/<int:report_id>", methods=["PATCH"])
@require_role(Role.admin)
@require_csrf
def update_feedback(report_id: int):
    """Update triage status, sanitized GitHub issue URL or admin note."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _no_store(jsonify({"error": "invalid_payload"})), 400

    db = SessionLocal()
    report = db.get(FeedbackReport, report_id)
    if report is None:
        return _no_store(jsonify({"error": "not_found"})), 404

    if "status" in data:
        raw_status = str(data.get("status") or "").strip().lower()
        try:
            report.status = FeedbackStatus(raw_status)
        except ValueError:
            return _no_store(jsonify({"error": "invalid_status"})), 400

    if "github_issue_url" in data:
        raw_url = data.get("github_issue_url")
        if raw_url is None or (isinstance(raw_url, str) and not raw_url.strip()):
            report.github_issue_url = None
        elif isinstance(raw_url, str):
            url = raw_url.strip()
            if len(url) > MAX_GITHUB_URL_LENGTH or not _GITHUB_ISSUE_URL_RE.match(url):
                return _no_store(jsonify({"error": "invalid_github_issue_url"})), 400
            report.github_issue_url = url
        else:
            return _no_store(jsonify({"error": "invalid_github_issue_url"})), 400

    if "admin_note" in data:
        raw_note = data.get("admin_note")
        if raw_note is None:
            report.admin_note = None
        elif isinstance(raw_note, str):
            if len(raw_note) > MAX_ADMIN_NOTE_LENGTH:
                return _no_store(
                    jsonify({"error": "admin_note_too_long", "max_length": MAX_ADMIN_NOTE_LENGTH})
                ), 400
            report.admin_note = raw_note.strip() or None
        else:
            return _no_store(jsonify({"error": "invalid_admin_note"})), 400

    db.commit()
    db.refresh(report)
    logger.info(
        "[FEEDBACK] updated report id=%s status=%s issue=%s",
        report.id,
        report.status.value,
        bool(report.github_issue_url),
    )
    return _no_store(jsonify({"report": report.to_dict()})), 200


@feedback_bp.route("/<int:report_id>/screenshot", methods=["GET"])
@require_role(Role.admin)
def get_feedback_screenshot(report_id: int):
    """Serve an uploaded feedback screenshot to an authenticated admin."""
    db = SessionLocal()
    report = db.get(FeedbackReport, report_id)
    if report is None or not report.screenshot_path:
        return _no_store(jsonify({"error": "not_found"})), 404

    filename = report.screenshot_path
    if not _SAFE_FILENAME_RE.match(filename):
        return _no_store(jsonify({"error": "not_found"})), 404

    base_dir = Path(FEEDBACK_DIR).resolve()
    file_path = (base_dir / filename).resolve()
    if file_path.parent != base_dir or not file_path.is_file():
        return _no_store(jsonify({"error": "not_found"})), 404

    ext = file_path.suffix.lower()
    mime = _EXT_TO_MIME.get(ext, "application/octet-stream")
    response = send_file(
        file_path,
        mimetype=mime,
        as_attachment=False,
        download_name=f"feedback-{report.id}{ext}",
        conditional=False,
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    return _no_store(response)
