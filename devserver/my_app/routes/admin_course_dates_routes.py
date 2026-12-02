"""
/api/admin/course-dates/* — the admin approves the dates of the courses
(2026-11-21, lab/course_dates.py).

A course leader asks for a date on the course page (courses_routes.py,
`request_date`), and the request waits here. The admin sees every request
with its course, the course's leader, number of places and level, and with
every date of another course it overlaps; an overlap is no reason the platform
refuses, the admin decides. A declined request carries the reason the admin
gives, and the leader reads it on the course page. An approved date replaces
the approved dates of its own course that it overlaps (course_dates
.replace_overlapped); the request names them. Taking back an approval closes
the course at once if the date runs: from its next request on, a device of
the course is answered without its place, and is back at it once the course
opens again (auth_service._check_place_session, UCD-615 Stage 1).

The number of the open requests stands on its own route as well (`/count`):
the admin's page asks for it every minute and shows it on the gear
(2026-11-22). The recurring dates a leader asks for together share a
`series_id` and count as one request; the admin approves or declines the
dates of a series that wait together (`/series/<id>/approve|decline`), or
one of them on its own route (2026-11-23).

Every route requires the admin role, and every route that changes a date
requires X-CSRF-Token (lab/auth_service.py, `require_csrf`).

Location: devserver/my_app/routes/admin_course_dates_routes.py
"""
from __future__ import annotations

import logging

from flask import Blueprint, request, jsonify

from my_app.lab import course_dates
from my_app.lab.db import SessionLocal
from my_app.lab.models import Course, CourseDate, CourseDateState, Role
from my_app.lab.auth_service import current_user, require_csrf, require_role
from my_app.lab.place_codes import as_aware_utc

logger = logging.getLogger(__name__)
admin_course_dates_bp = Blueprint("admin_course_dates", __name__, url_prefix="/api/admin/course-dates")


def _no_store(response):
    response.headers["Cache-Control"] = "no-store"
    return response


def _listing(db) -> dict:
    """The open requests and the approved dates ahead (course_dates.admin_listing)."""
    return course_dates.admin_listing(db)


@admin_course_dates_bp.route("", methods=["GET"])
@require_role(Role.admin)
def list_course_dates():
    db = SessionLocal()
    return _no_store(jsonify(_listing(db))), 200


@admin_course_dates_bp.route("/count", methods=["GET"])
@require_role(Role.admin)
def count_requests():
    """The number of the open requests, as the listing counts them
    (course_dates.open_request_count)."""
    db = SessionLocal()
    return _no_store(jsonify({"requests": course_dates.open_request_count(db)})), 200


def _decide(date_id: int, expected: CourseDateState, to: CourseDateState, reason: str = ""):
    """Move one date from `expected` to `to`, as decided by the admin now. The
    answer is the new listing, or 404 / 409 where the date is not there or no
    longer in that state, or has ended."""
    db = SessionLocal()
    date = db.get(CourseDate, date_id)
    if date is None or date.course is None or date.course.archived:
        return jsonify({"error": "not found"}), 404
    now = course_dates.utcnow()
    if date.state != expected or as_aware_utc(date.ends_at) <= now:
        return jsonify({"error": "this date has changed meanwhile", **_listing(db)}), 409
    admin_id = current_user().id
    # Written on the condition the date was read in: the leader may have
    # withdrawn it, or another decision taken it, since.
    changed = db.query(CourseDate).filter(
        CourseDate.id == date_id,
        CourseDate.state == expected,
        CourseDate.ends_at > course_dates.naive_utc(now),
    ).update({"state": to, "decided_by": admin_id, "decided_at": now, "reason": reason},
             synchronize_session=False)
    if changed != 1:
        db.rollback()
        db.expire_all()
        return jsonify({"error": "this date has changed meanwhile", **_listing(db)}), 409
    replaced = course_dates.replace_overlapped(db, date, now) if to == CourseDateState.approved else 0
    db.commit()
    db.expire_all()
    logger.info("[COURSE-DATES] course=%s date=%s %s -> %s by admin=%s, %s replaced",
                date.course_id, date_id, expected.value, to.value, admin_id, replaced)
    return _no_store(jsonify(_listing(db))), 200


@admin_course_dates_bp.route("/<int:date_id>/approve", methods=["POST"])
@require_role(Role.admin)
@require_csrf
def approve_date(date_id: int):
    """Approve a request: the codes of its course enter the course during it.
    The approved dates of the course that it overlaps go."""
    return _decide(date_id, CourseDateState.requested, CourseDateState.approved)


@admin_course_dates_bp.route("/<int:date_id>/decline", methods=["POST"])
@require_role(Role.admin)
@require_csrf
def decline_date(date_id: int):
    """Decline a request. Body: {reason?} — the leader reads it on the course page."""
    reason, error = _reason()
    if error:
        return error
    return _decide(date_id, CourseDateState.requested, CourseDateState.declined, reason)


def _decide_series(series_id: str, to: CourseDateState, reason: str = ""):
    """Decide every request of a series that lies ahead (2026-11-23). Dates of
    it that were decided one by one, withdrawn or have ended are not touched;
    a series never gains a date, so what is decided is part of what the admin
    saw. 404 where the series is not there, 409 where none of it waits."""
    db = SessionLocal()
    now = course_dates.utcnow()
    waiting = (
        db.query(CourseDate)
        .join(Course, Course.id == CourseDate.course_id)
        .filter(CourseDate.series_id == series_id, Course.archived.is_(False))
        .all()
    )
    if not waiting:
        return jsonify({"error": "not found"}), 404
    waiting = [d for d in waiting
               if d.state == CourseDateState.requested and as_aware_utc(d.ends_at) > now]
    if not waiting:
        return jsonify({"error": "this series has changed meanwhile", **_listing(db)}), 409
    ids = [d.id for d in waiting]
    admin_id = current_user().id
    changed = db.query(CourseDate).filter(
        CourseDate.id.in_(ids),
        CourseDate.state == CourseDateState.requested,
        CourseDate.ends_at > course_dates.naive_utc(now),
    ).update({"state": to, "decided_by": admin_id, "decided_at": now, "reason": reason},
             synchronize_session=False)
    if changed != len(ids):
        db.rollback()
        db.expire_all()
        return jsonify({"error": "this series has changed meanwhile", **_listing(db)}), 409
    replaced = 0
    if to == CourseDateState.approved:
        for d in waiting:
            replaced += course_dates.replace_overlapped(db, d, now)
    db.commit()
    db.expire_all()
    logger.info("[COURSE-DATES] series=%s: %s dates requested -> %s by admin=%s, %s replaced",
                series_id, len(ids), to.value, admin_id, replaced)
    return _no_store(jsonify(_listing(db))), 200


def _reason():
    """The reason of a decline body, or the error to answer with."""
    data = request.get_json(silent=True)
    reason = data.get("reason") if isinstance(data, dict) else None
    reason = reason.strip() if isinstance(reason, str) else ""
    if len(reason) > course_dates.MAX_REASON:
        return None, (jsonify({"error": f"reason must be at most {course_dates.MAX_REASON} characters"}), 400)
    return reason, None


@admin_course_dates_bp.route("/series/<string:series_id>/approve", methods=["POST"])
@require_role(Role.admin)
@require_csrf
def approve_series(series_id: str):
    """Approve every request of a series that lies ahead. Each replaces the
    approved dates of its course that it overlaps."""
    return _decide_series(series_id, CourseDateState.approved)


@admin_course_dates_bp.route("/series/<string:series_id>/decline", methods=["POST"])
@require_role(Role.admin)
@require_csrf
def decline_series(series_id: str):
    """Decline every request of a series that lies ahead. Body: {reason?}."""
    reason, error = _reason()
    if error:
        return error
    return _decide_series(series_id, CourseDateState.declined, reason)


@admin_course_dates_bp.route("/<int:date_id>/revoke", methods=["POST"])
@require_role(Role.admin)
@require_csrf
def revoke_date(date_id: int):
    """Take back an approval. The date counts as declined; if it runs, the
    course is closed at once."""
    return _decide(date_id, CourseDateState.approved, CourseDateState.declined)
