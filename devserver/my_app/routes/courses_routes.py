"""
/api/courses/* — course CRUD, the places of a course (BAUPLAN Entscheid 2 in
the form of 2026-09-23) and its dates (2026-11-21, lab/course_dates.py), and
the two-step cascade deletion flow.

P1 + P3. Since 2026-08-15 this file also carries the v2 style PALETTE — the
opt-in list of styles a course shows its members (`CoursePaletteItem`), plus the
presets still available to add. The palette lives with the course, not with the
prompt library, exactly as the binding design v2 has it. It is adapted from the
design template (origin/design/user-course-system) to the committed
`my_app/lab/` package layout.

A course admits devices, not a roster: the leader asks for a number of places,
and each place is a number and a code (lab/place_codes.py). A place is a row of
`course_memberships` and has no account (UCD-615 Stage 1, 2026-12-01: until
then each place carried a password-less participant account of its own); a
device enters with the place's code (auth_routes.participant_login), and what
the place keeps belongs to the place (auth_service.PlacePrincipal).

Location: devserver/my_app/routes/courses_routes.py
"""
from __future__ import annotations

import logging
import uuid

from flask import Blueprint, request, jsonify
from sqlalchemy import and_, func, or_
from sqlalchemy.exc import IntegrityError

from my_app.lab.db import SessionLocal, begin_write
from my_app.lab.models import (
    Role, Course, CourseDate, CourseDateState, CourseEducator, CourseRole,
    CourseMembership, MembershipStatus,
    CoursePaletteItem, PaletteSourceType, InterceptionPrompt,
    TOGETHER_PROFILE_WORKSHOP, VALID_TOGETHER_PROFILES,
)
from my_app.lab.auth_service import (
    current_user, current_course_id, is_course_educator, is_course_member,
    require_auth, require_role,
    require_course_access, require_course_leader,
)
from my_app.lab import course_dates
from my_app.lab.place_codes import (
    access_open, as_aware_utc, course_stamp, iso_utc, issue_code, place_stamp, readable_code,
)
from my_app.services.course_prompt_resolver import owns_prompt
from my_app.services.favorites_store import drop_in_course, drop_owned, editing
from my_app.services import flow_board_store
from my_app.services.safety_level_resolver import COURSE_USES_INSTALLATION
from my_app.utils.url_ids import MAX_ROW_ID

logger = logging.getLogger(__name__)
courses_bp = Blueprint("courses", __name__, url_prefix="/api/courses")

# What a course may carry: kids or youth, or the installation's level. A course
# only tightens the installation's level (services/safety_level_resolver.py).
_SAFETY_LEVELS = {"kids", "youth", COURSE_USES_INSTALLATION}
_TOGETHER_PROFILES = set(VALID_TOGETHER_PROFILES)

# How many places one request makes at most. A school class is some thirty
# devices; the bound catches a typo that would hand out a thousand codes.
_MAX_PLACES_PER_REQUEST = 100


# ---------------------------------------------------------------------------
# Serialisers
# ---------------------------------------------------------------------------
def _course_dict(c: Course) -> dict:
    return {
        "id": c.id,
        "name": c.name,
        "description": c.description,
        "safety_level": c.safety_level,
        "together_profile": c.together_profile or TOGETHER_PROFILE_WORKSHOP,
        "educator_can_view_participant_works": c.educator_can_view_participant_works,
        "archived": c.archived,
        "educators": [
            {"user_id": e.user_id, "role": e.role_in_course.value} for e in c.educators
        ],
        "place_count": sum(1 for m in c.members if _is_place(m)),
        # What the dates make of the course now, for the CourseEditor panel and
        # the dashboard card (lab/course_dates.py).
        "access_open": access_open(c),
        "open_until": iso_utc(course_dates.open_until(c)),
        "next_date": course_dates.next_date(c),
        "requested_count": course_dates.requested_count(c),
        "declined_count": course_dates.declined_count(c),
    }


def _is_place(m: CourseMembership) -> bool:
    return m.status == MembershipStatus.active and m.place_number is not None


def _place_dict(m: CourseMembership) -> dict:
    """A place as its leader sees it: the number, its code and since when it
    has it (2026-11-22). `code` is None for a place without a code, and for a
    place whose code is kept as its hash alone until the next start recovers
    it (lab/db.py `_recover_place_codes`); `has_code` tells the two apart."""
    return {
        "number": m.place_number,
        "code": readable_code(m),
        "has_code": bool(m.code_hash),
        "code_issued_at": iso_utc(m.code_issued_at),
    }


# ---------------------------------------------------------------------------
# Course CRUD
# ---------------------------------------------------------------------------
@courses_bp.route("", methods=["GET"])
@require_auth
def list_my_courses():
    """Courses I lead, for an admin as for a course leader. A place is in the
    one course its session is bound to; an account holds no place
    (UCD-615 Stage 1).

    The list is the course overview's and the header menu's. Until 2026-11-22
    it gave an admin every course; the admin's functions are in an area of
    their own since (project lead, 2026-11-22: „Kursleiter und Admin-Funktion werden KOMPLETT getrennt und finden in KOMPLETT verschiedenen Menüs statt.“)."""
    user = current_user()
    db = SessionLocal()
    if user.role == Role.participant:
        cid = current_course_id()
        course = db.get(Course, cid) if cid is not None and is_course_member(user, cid) else None
        courses = [course] if course is not None else []
    else:
        ids = {e.course_id for e in db.query(CourseEducator).filter(CourseEducator.user_id == user.id)}
        courses = (
            db.query(Course).filter(Course.id.in_(ids)).order_by(Course.created_at.desc()).all()
            if ids else []
        )
    return jsonify({"courses": [_course_dict(c) for c in courses]}), 200


@courses_bp.route("", methods=["POST"])
@require_role(Role.educator)
def create_course():
    """Create a course; the caller becomes its owner.

    Body: {title, safety_level?, max_size?, phase?, notes?, description?,
    educator_can_view_participant_works?}. `title` is the course name; `age_group`
    is accepted as an alias for safety_level. max_size/phase/notes are optional
    metadata kept in the description (no dedicated columns in the P0 schema).
    """
    user = current_user()
    data = request.get_json(silent=True) or {}
    # Accept both "title" (spec) and "name" (design/model) as the course name.
    name = (data.get("title") or data.get("name") or "").strip()
    if not name:
        return jsonify({"error": "title required"}), 400

    # Accept "safety_level" (canonical) or "age_group" (spec alias).
    safety = (data.get("safety_level") or data.get("age_group") or "youth").strip()
    if safety not in _SAFETY_LEVELS:
        return jsonify({"error": f"safety_level must be one of {sorted(_SAFETY_LEVELS)}"}), 400

    raw_profile = data.get("together_profile", TOGETHER_PROFILE_WORKSHOP)
    together_profile = raw_profile.strip() if isinstance(raw_profile, str) else ""
    if together_profile not in _TOGETHER_PROFILES:
        return jsonify({"error": f"together_profile must be one of {sorted(_TOGETHER_PROFILES)}"}), 400


    db = SessionLocal()
    course = Course(
        name=name,
        description=data.get("description") or data.get("notes", ""),
        safety_level=safety,
        together_profile=together_profile,
        educator_can_view_participant_works=bool(
            data.get("educator_can_view_participant_works", True)),
    )
    db.add(course)
    db.flush()  # get course.id
    db.add(CourseEducator(course_id=course.id, user_id=user.id, role_in_course=CourseRole.owner))
    db.commit()
    logger.info("[COURSE-CREATE] course=%s owner=%s safety=%s", course.id, user.id, safety)
    return jsonify({"course": _course_dict(course)}), 201


@courses_bp.route("/<int:course_id>", methods=["GET"])
@require_course_access
def get_course(course_id: int):
    db = SessionLocal()
    c = db.get(Course, course_id)
    if c is None:
        return jsonify({"error": "not found"}), 404
    out = _course_dict(c)
    # The list of places is the leader's. A place reads its course, and the
    # other places stay with the leader.
    if is_course_educator(current_user(), course_id):
        out["places"] = [
            _place_dict(m) for m in sorted(
                (m for m in c.members if _is_place(m)), key=lambda m: m.place_number
            )
        ]
    return jsonify({"course": out}), 200


@courses_bp.route("/<int:course_id>", methods=["PATCH"])
@require_course_leader
def update_course(course_id: int):
    db = SessionLocal()
    c = db.get(Course, course_id)
    if c is None:
        return jsonify({"error": "not found"}), 404
    data = request.get_json(silent=True) or {}
    if "safety_level" in data or "age_group" in data:
        safety = (data.get("safety_level") or data.get("age_group") or "").strip()
        if safety not in _SAFETY_LEVELS:
            return jsonify({"error": f"safety_level must be one of {sorted(_SAFETY_LEVELS)}"}), 400
        c.safety_level = safety
    if "together_profile" in data:
        raw_profile = data.get("together_profile")
        together_profile = raw_profile.strip() if isinstance(raw_profile, str) else ""
        if together_profile not in _TOGETHER_PROFILES:
            return jsonify({"error": f"together_profile must be one of {sorted(_TOGETHER_PROFILES)}"}), 400
        c.together_profile = together_profile
    if "title" in data or "name" in data:
        new_name = (data.get("title") or data.get("name") or "").strip()
        if not new_name:
            return jsonify({"error": "title cannot be empty"}), 400
        c.name = new_name
    for field in ("description", "educator_can_view_participant_works", "archived"):
        if field in data:
            setattr(c, field, data[field])
    db.commit()
    return jsonify({"course": _course_dict(c)}), 200


# ---------------------------------------------------------------------------
# Places (BAUPLAN Entscheid 2 in the form of 2026-09-23) and dates (2026-11-21)
#   POST   /:id/places                 make N places; their codes
#   POST   /:id/places/:number/code    replace one place's code; the new one
#   POST   /:id/places/codes           replace every code of the course; the new ones
#   GET    /:id/dates                  the course's dates, and the times of the others'
#   POST   /:id/dates                  ask for a date; the admin approves it
#   DELETE /:id/dates/:date_id         withdraw a request, or cancel a date not yet begun
#   DELETE /:id/access                 close the course now: end its running dates
# ---------------------------------------------------------------------------
@courses_bp.route("/<int:course_id>/places", methods=["POST"])
@require_course_leader
def add_places(course_id: int):
    """Make `count` new places, each with its own code, and return the codes.
    The course page reads them from GET /:id as well (2026-11-22).

    Body: {count}. The numbers continue after the highest number the course
    has had, so a number never passes to a second device. A place has no
    account (UCD-615 Stage 1): it is its row, its number and its code.
    """
    db = SessionLocal()
    course = db.get(Course, course_id)
    if course is None:
        return jsonify({"error": "not found"}), 404
    data = request.get_json(silent=True)
    count = data.get("count") if isinstance(data, dict) else None
    # A whole number, as the page sends it. int() would read true as 1, 2.9 as
    # 2 and "1_0" as 10, and fails on the infinity that 1e400 parses to.
    if isinstance(count, bool) or not isinstance(count, int):
        return jsonify({"error": "count must be a whole number"}), 400
    if not 1 <= count <= _MAX_PLACES_PER_REQUEST:
        return jsonify({"error": f"count must be between 1 and {_MAX_PLACES_PER_REQUEST}"}), 400

    # The highest number and the new rows in one write transaction: a second
    # request waits for this one instead of drawing the same numbers.
    begin_write(db)
    last = db.query(func.max(CourseMembership.place_number)).filter(
        CourseMembership.course_id == course_id
    ).scalar() or 0
    issued = []
    try:
        for number in range(last + 1, last + 1 + count):
            place = CourseMembership(
                course_id=course_id, status=MembershipStatus.active, place_number=number,
            )
            db.add(place)
            issued.append({"number": number, "code": issue_code(db, place)})
        db.commit()
    except IntegrityError:
        # Two requests for the course (its leader and an admin, or two windows)
        # asked at the same moment and drew the same numbers; the unique index
        # on (course, number) turned the second away.
        db.rollback()
        return jsonify({"error": "the places of this course changed meanwhile; ask again"}), 409
    logger.info("[COURSE-PLACES] course=%s: %s places made (%s-%s)",
                course_id, count, last + 1, last + count)
    return jsonify({"places": issued, "course": _course_dict(course)}), 201


@courses_bp.route("/<int:course_id>/places/<int:number>/code", methods=["POST"])
@require_course_leader
def replace_place_code(course_id: int, number: int):
    """Give one place a new code, the lost-code case of the concept.

    The old code stops at once, the sessions that entered with it end at their
    next request, and what the place keeps stays with it. A place that has no
    code yet (a roster entry migrated into a place) receives its first one the
    same way. The new code is in this response and in GET /:id.
    """
    db = SessionLocal()
    begin_write(db)
    place = db.query(CourseMembership).filter(
        CourseMembership.course_id == course_id,
        CourseMembership.place_number == number,
        CourseMembership.status == MembershipStatus.active,
    ).first()
    if place is None:
        return jsonify({"error": "not found"}), 404
    try:
        code = issue_code(db, place)
        db.commit()
    except IntegrityError:
        # Another request gave the same code to a place in the same moment;
        # the unique index on the hash turned this one away.
        db.rollback()
        return jsonify({"error": "the places of this course changed meanwhile; ask again"}), 409
    logger.info("[COURSE-PLACES] course=%s place=%s: new code", course_id, number)
    return jsonify({"place": {**_place_dict(place), "code": code}}), 201


@courses_bp.route("/<int:course_id>/places/codes", methods=["POST"])
@require_course_leader
def replace_all_codes(course_id: int):
    """Give every place of the course a new code in one step (2026-11-14).

    The old codes stop at once, and the sessions that entered with them end at
    their next request. Replacing the codes deletes nothing
    (docs/DEVELOPMENT_DECISIONS.md, 2026-11-14). A place keeps its number and
    what it saved: its perspectives with their versions and palette entries,
    its favourites and LoRA adapters; the replacing of one code keeps them
    too. A device that enters with the new code reaches the same place. The
    dates of the course stay. The new codes are in this response and in
    GET /:id.
    """
    db = SessionLocal()
    begin_write(db)
    course = db.get(Course, course_id)
    if course is None:
        return jsonify({"error": "not found"}), 404
    places = db.query(CourseMembership).filter(
        CourseMembership.course_id == course_id,
        CourseMembership.place_number.isnot(None),
        CourseMembership.status == MembershipStatus.active,
    ).order_by(CourseMembership.place_number).all()
    try:
        codes = [issue_code(db, p) for p in places]
        # Each place as GET /:id lists it, so the page needs no second read
        # to show the new codes.
        issued = [{**_place_dict(p), "code": code} for p, code in zip(places, codes)]
        db.commit()
    except IntegrityError:
        # Another request gave one of the codes to a place in the same moment;
        # nothing of this one stands.
        db.rollback()
        return jsonify({"error": "the places of this course changed meanwhile; ask again"}), 409
    logger.info("[COURSE-PLACES] course=%s: all %s codes replaced", course_id, len(issued))
    return jsonify({"places": issued, "course": _course_dict(course)}), 201


def _dates_answer(db, course: Course) -> dict:
    """What the date routes answer: the course's dates, the times of the other
    courses' dates, and the course as the panel reads it. The other courses'
    names and leaders stand in the settings, tab "Scheduling"
    (admin_course_dates_routes.py);
    the course page shows them to nobody, the admin included (2026-11-22)."""
    now = course_dates.utcnow()
    return {
        "dates": course_dates.own_dates(course, now),
        "busy": course_dates.busy(db, course.id, now),
        "course": _course_dict(course),
        # How many more dates the course takes ahead (course_dates
        # .MAX_DATES_AHEAD); the page counts a series against it (2026-11-23).
        "room": max(course_dates.MAX_DATES_AHEAD - course_dates.dates_ahead(course, now), 0),
    }


@courses_bp.route("/<int:course_id>/dates", methods=["GET"])
@require_course_leader
def list_dates(course_id: int):
    """The course's dates that lie ahead or run, and the times of the
    approved and requested dates of every other course, without their names
    and leaders."""
    db = SessionLocal()
    course = db.get(Course, course_id)
    if course is None:
        return jsonify({"error": "not found"}), 404
    return jsonify(_dates_answer(db, course)), 200


def _autostart(data: dict, required: bool = False):
    """The `autostart` of a request body, True where it is left out; or the
    error to answer with."""
    if "autostart" not in data and not required:
        return True
    raw = data.get("autostart")
    if not isinstance(raw, bool):
        return "autostart must be true or false"
    return raw


@courses_bp.route("/<int:course_id>/dates", methods=["POST"])
@require_course_leader
def request_date(course_id: int):
    """Ask for a date of the course.

    Body: {starts_at, ends_at, autostart?} — ISO 8601 with an offset; the end
    lies ahead and after the beginning. With `autostart` false the approved
    date opens the course only when its leader opens it during the date
    (POST .../start); left out, it opens the course at its start
    (2026-11-23). The admin approves it or declines it in the
    settings, tab "Scheduling" (routes/admin_course_dates_routes.py), also a date the admin
    asks for here: on a course page the admin acts as a course leader
    (2026-11-22; until then the admin's date was approved with the asking). An
    overlap with another course's date is no reason to refuse: the page shows
    it, and the admin decides. A course holds at most
    course_dates.MAX_DATES_AHEAD dates that lie ahead or run.
    """
    db = SessionLocal()
    course = db.get(Course, course_id)
    if course is None:
        return jsonify({"error": "not found"}), 404
    if course.archived:
        return jsonify({"error": "the course is archived"}), 409
    data = request.get_json(silent=True)
    data = data if isinstance(data, dict) else {}
    starts_at = course_dates.parse_moment(data.get("starts_at"), "starts_at")
    if isinstance(starts_at, str):
        return jsonify({"error": starts_at}), 400
    ends_at = course_dates.parse_moment(data.get("ends_at"), "ends_at")
    if isinstance(ends_at, str):
        return jsonify({"error": ends_at}), 400
    if ends_at <= starts_at:
        return jsonify({"error": "ends_at must lie after starts_at"}), 400
    autostart = _autostart(data)
    if isinstance(autostart, str):
        return jsonify({"error": autostart}), 400
    now = course_dates.utcnow()
    if ends_at <= now:
        return jsonify({"error": "ends_at must lie ahead"}), 400
    # The count and the new date in one write transaction: two requests at
    # once cannot both find the last room.
    begin_write(db)
    if course_dates.dates_ahead(course, now) >= course_dates.MAX_DATES_AHEAD:
        return jsonify({"error": f"the course already holds {course_dates.MAX_DATES_AHEAD} dates "
                                 "that lie ahead; withdraw one first"}), 409

    user = current_user()
    # Stored as UTC: SQLite keeps the wall-clock digits and drops the offset.
    date = CourseDate(
        course_id=course_id, starts_at=starts_at, ends_at=ends_at, autostart=autostart,
        state=CourseDateState.requested, requested_by=user.id, requested_at=now,
    )
    db.add(date)
    db.commit()
    db.expire_all()
    logger.info("[COURSE-DATES] course=%s date=%s %s by user=%s",
                course_id, date.id, date.state.value, user.id)
    return jsonify({"date": course_dates.date_dict(date), **_dates_answer(db, course)}), 201


@courses_bp.route("/<int:course_id>/dates/series", methods=["POST"])
@require_course_leader
def request_series(course_id: int):
    """Ask for recurring dates of the course, as one request (2026-11-23).

    Body: {dates: [{starts_at, ends_at}, ...], autostart?} — each date as for
    a single request; no two of them overlap. The browser counts them out of
    a first and a last day, a time of day and the days of the week, in its
    own time zone (course_dates.parse_series). The dates share a `series_id`;
    the admin decides them together or one by one. The course holds at most
    course_dates.MAX_DATES_AHEAD dates that lie ahead or run, these included.
    """
    db = SessionLocal()
    course = db.get(Course, course_id)
    if course is None:
        return jsonify({"error": "not found"}), 404
    if course.archived:
        return jsonify({"error": "the course is archived"}), 409
    data = request.get_json(silent=True)
    data = data if isinstance(data, dict) else {}
    now = course_dates.utcnow()
    spans = course_dates.parse_series(data.get("dates"), now)
    if isinstance(spans, str):
        return jsonify({"error": spans}), 400
    autostart = _autostart(data)
    if isinstance(autostart, str):
        return jsonify({"error": autostart}), 400
    begin_write(db)  # as in request_date
    room = course_dates.MAX_DATES_AHEAD - course_dates.dates_ahead(course, now)
    if len(spans) > room:
        return jsonify({"error": f"the course holds at most {course_dates.MAX_DATES_AHEAD} dates "
                                 f"that lie ahead; {max(room, 0)} more fit"}), 409

    user = current_user()
    series_id = uuid.uuid4().hex
    db.add_all([
        CourseDate(
            course_id=course_id, starts_at=start, ends_at=end, autostart=autostart,
            series_id=series_id, state=CourseDateState.requested,
            requested_by=user.id, requested_at=now,
        )
        for start, end in spans
    ])
    db.commit()
    db.expire_all()
    logger.info("[COURSE-DATES] course=%s series=%s of %s dates requested by user=%s",
                course_id, series_id, len(spans), user.id)
    return jsonify({"series_id": series_id, **_dates_answer(db, course)}), 201


def _set_autostart(db, course: Course, mine, autostart: bool):
    """Write `autostart` to the dates `mine` selects that have not begun and
    are requested or approved; 409 where there is none."""
    now = course_dates.utcnow()
    changed = mine.filter(
        CourseDate.state.in_([CourseDateState.requested, CourseDateState.approved]),
        CourseDate.starts_at > course_dates.naive_utc(now),
    ).update({"autostart": autostart}, synchronize_session=False)
    if changed < 1:
        db.rollback()
        db.expire_all()
        return jsonify({"error": "this date has begun or changed meanwhile",
                        **_dates_answer(db, course)}), 409
    db.commit()
    db.expire_all()
    return jsonify(_dates_answer(db, course)), 200


@courses_bp.route("/<int:course_id>/dates/<int:date_id>", methods=["PATCH"])
@require_course_leader
def set_date_autostart(course_id: int, date_id: int):
    """Switch autostart of a requested or approved date that has not begun
    (2026-11-23). Body: {autostart}. An approved date stays approved: the
    admin approved its time."""
    db = SessionLocal()
    course = db.get(Course, course_id)
    if course is None:
        return jsonify({"error": "not found"}), 404
    data = request.get_json(silent=True)
    autostart = _autostart(data if isinstance(data, dict) else {}, required=True)
    if isinstance(autostart, str):
        return jsonify({"error": autostart}), 400
    mine = db.query(CourseDate).filter(CourseDate.id == date_id, CourseDate.course_id == course_id)
    if mine.first() is None:
        return jsonify({"error": "not found"}), 404
    response = _set_autostart(db, course, mine, autostart)
    logger.info("[COURSE-DATES] course=%s date=%s autostart=%s", course_id, date_id, autostart)
    return response


@courses_bp.route("/<int:course_id>/dates/series/<string:series_id>", methods=["PATCH"])
@require_course_leader
def set_series_autostart(course_id: int, series_id: str):
    """Switch autostart of every date of a series that has not begun and is
    requested or approved (2026-11-23). Body: {autostart}."""
    db = SessionLocal()
    course = db.get(Course, course_id)
    if course is None:
        return jsonify({"error": "not found"}), 404
    data = request.get_json(silent=True)
    autostart = _autostart(data if isinstance(data, dict) else {}, required=True)
    if isinstance(autostart, str):
        return jsonify({"error": autostart}), 400
    mine = db.query(CourseDate).filter(CourseDate.series_id == series_id,
                                       CourseDate.course_id == course_id)
    if mine.first() is None:
        return jsonify({"error": "not found"}), 404
    response = _set_autostart(db, course, mine, autostart)
    logger.info("[COURSE-DATES] course=%s series=%s autostart=%s", course_id, series_id, autostart)
    return response


def _open_date(db, course: Course, date_id: int):
    """Open the course with its approved date `date_id`, which is in its time
    and opens nothing (course_dates.is_startable): one without autostart that
    nobody has opened gets `started_at`, one its leader closed during its time
    loses `ended_early_at` (2026-12-02). The codes of the course's places enter
    it from now until the end of the date, or until DELETE /access."""
    now = course_dates.utcnow()
    moment = course_dates.naive_utc(now)
    # Written on the condition that allows it, as it stands when written: the
    # admin may have taken the approval back, and the date may have ended.
    in_time = db.query(CourseDate).filter(
        CourseDate.id == date_id,
        CourseDate.course_id == course.id,
        CourseDate.state == CourseDateState.approved,
        CourseDate.starts_at <= moment,
        CourseDate.ends_at > moment,
    )
    changed = in_time.filter(CourseDate.ended_early_at.isnot(None)).update(
        {"ended_early_at": None}, synchronize_session=False)
    if changed == 0:
        changed = in_time.filter(
            CourseDate.autostart.is_(False),
            CourseDate.started_at.is_(None),
        ).update({"started_at": now}, synchronize_session=False)
    if changed != 1:
        db.rollback()
        db.expire_all()
        return jsonify({"error": "this date cannot be opened now", **_dates_answer(db, course)}), 409
    db.commit()
    db.expire_all()
    logger.info("[COURSE-ACCESS] course=%s opened with date=%s", course.id, date_id)
    return jsonify(_dates_answer(db, course)), 200


@courses_bp.route("/<int:course_id>/dates/<int:date_id>/start", methods=["POST"])
@require_course_leader
def start_date(course_id: int, date_id: int):
    """Open the course with an approved date that runs and does not start by
    itself ("Open access", 2026-11-23), or that its leader closed during its
    time (2026-12-02); as POST /access with `date_id`."""
    db = SessionLocal()
    course = db.get(Course, course_id)
    date = db.get(CourseDate, date_id)
    if course is None or date is None or date.course_id != course_id:
        return jsonify({"error": "not found"}), 404
    if course.archived:
        return jsonify({"error": "the course is archived"}), 409
    return _open_date(db, course, date_id)


@courses_bp.route("/<int:course_id>/dates/<int:date_id>", methods=["DELETE"])
@require_course_leader
def withdraw_date(course_id: int, date_id: int):
    """Withdraw a request the admin has not answered, or cancel an approved
    date that has not begun. A running date is ended by DELETE /access; a
    declined or past one stays as it is."""
    db = SessionLocal()
    course = db.get(Course, course_id)
    date = db.get(CourseDate, date_id)
    if course is None or date is None or date.course_id != course_id:
        return jsonify({"error": "not found"}), 404
    now = course_dates.utcnow()
    # Deleted on the condition that allows it, as it stands when written: the
    # admin may have approved the request in the meantime, and its time begun.
    gone = db.query(CourseDate).filter(
        CourseDate.id == date_id,
        CourseDate.course_id == course_id,
        or_(CourseDate.state == CourseDateState.requested,
            and_(CourseDate.state == CourseDateState.approved,
                 CourseDate.starts_at > course_dates.naive_utc(now))),
    ).delete(synchronize_session=False)
    if gone != 1:
        db.rollback()
        db.expire_all()
        return jsonify({"error": "this date can no longer be withdrawn", **_dates_answer(db, course)}), 409
    db.commit()
    db.expire_all()
    logger.info("[COURSE-DATES] course=%s date=%s withdrawn", course_id, date_id)
    return jsonify(_dates_answer(db, course)), 200


@courses_bp.route("/<int:course_id>/dates/series/<string:series_id>", methods=["DELETE"])
@require_course_leader
def withdraw_series(course_id: int, series_id: str):
    """Withdraw the dates of a series the admin has not answered, and cancel
    its approved dates that have not begun (2026-11-23). A running date of
    it is ended by DELETE /access; a declined or past one stays."""
    db = SessionLocal()
    course = db.get(Course, course_id)
    if course is None:
        return jsonify({"error": "not found"}), 404
    mine = db.query(CourseDate).filter(CourseDate.series_id == series_id,
                                       CourseDate.course_id == course_id)
    if mine.first() is None:
        return jsonify({"error": "not found"}), 404
    now = course_dates.utcnow()
    gone = mine.filter(
        or_(CourseDate.state == CourseDateState.requested,
            and_(CourseDate.state == CourseDateState.approved,
                 CourseDate.starts_at > course_dates.naive_utc(now))),
    ).delete(synchronize_session=False)
    if gone < 1:
        db.rollback()
        db.expire_all()
        return jsonify({"error": "this series can no longer be withdrawn", **_dates_answer(db, course)}), 409
    db.commit()
    db.expire_all()
    logger.info("[COURSE-DATES] course=%s series=%s: %s dates withdrawn", course_id, series_id, gone)
    return jsonify(_dates_answer(db, course)), 200


@courses_bp.route("/<int:course_id>/access", methods=["POST"])
@require_course_leader
def open_access(course_id: int):
    """Open the course now ("Open access", UCD-615 Stage 3, 2026-12-02).

    Body: {date_id?}. With `date_id`, as POST .../dates/<id>/start: the
    approved date that is in its time and opens nothing opens the course,
    whether it waits without autostart or its leader closed it (DELETE
    /access). Without `date_id`, the course's approved date that is in its
    time and opens nothing does. Where no approved date of the course is in
    its time, an admin opens the course with a date of
    course_dates.OPEN_NOW_SPAN from now, approved and opened at once, which
    ends where the next approved date of the course begins
    (course_dates.open_now_end); a course leader gets 409, and asks for a
    date. A course that is open answers as it stands.
    """
    db = SessionLocal()
    course = db.get(Course, course_id)
    if course is None:
        return jsonify({"error": "not found"}), 404
    if course.archived:
        return jsonify({"error": "the course is archived"}), 409
    data = request.get_json(silent=True)
    data = data if isinstance(data, dict) else {}
    raw = data.get("date_id")
    if raw is not None:
        if isinstance(raw, bool) or not isinstance(raw, int):
            return jsonify({"error": "date_id must be a whole number"}), 400
        date = db.get(CourseDate, raw) if 0 < raw <= MAX_ROW_ID else None
        if date is None or date.course_id != course_id:
            return jsonify({"error": "not found"}), 404
        return _open_date(db, course, raw)

    # What opens the course is read in the write transaction that opens it:
    # a second click, or a date the admin approves meanwhile, waits for it.
    begin_write(db)
    now = course_dates.utcnow()
    if access_open(course, now=now):
        return jsonify(_dates_answer(db, course)), 200
    waiting = sorted((d for d in course.dates if course_dates.is_startable(d, now)),
                     key=lambda d: as_aware_utc(d.starts_at))
    if waiting:
        return _open_date(db, course, waiting[0].id)
    user = current_user()
    if user.role != Role.admin:
        return jsonify({"error": "no approved date of this course is in its time now",
                        **_dates_answer(db, course)}), 409
    if course_dates.dates_ahead(course, now) >= course_dates.MAX_DATES_AHEAD:
        return jsonify({"error": f"the course already holds {course_dates.MAX_DATES_AHEAD} dates "
                                 "that lie ahead; withdraw one first",
                        **_dates_answer(db, course)}), 409
    date = CourseDate(
        course_id=course_id, starts_at=now, ends_at=course_dates.open_now_end(course, now),
        autostart=True, started_at=now, state=CourseDateState.approved,
        requested_by=user.id, requested_at=now, decided_by=user.id, decided_at=now,
    )
    db.add(date)
    db.commit()
    db.expire_all()
    logger.info("[COURSE-ACCESS] course=%s opened by admin=%s with date=%s until %s",
                course_id, user.id, date.id, iso_utc(date.ends_at))
    return jsonify({"date": course_dates.date_dict(date), **_dates_answer(db, course)}), 201


@courses_bp.route("/<int:course_id>/access", methods=["DELETE"])
@require_course_leader
def close_access(course_id: int):
    """Close the course now, without the admin: the open span the page shows
    ends at this moment (course_dates.open_span). The approved date that runs
    is closed from now on (`ended_early_at`) and keeps its time, so that POST
    /access opens it again within it (2026-12-02); an approved date that
    carries it on without a break goes. No code enters the course, and a
    session of its places that makes a request while the course is closed
    waits for it to open (auth_service, `_CLOSED`); a device idle until the
    next date keeps its session. The places and their codes stay, and the
    same codes enter again when the course opens. A request that waits stays;
    if the admin approves it, it opens the course in its time."""
    db = SessionLocal()
    course = db.get(Course, course_id)
    if course is None:
        return jsonify({"error": "not found"}), 404
    now = course_dates.utcnow()
    for date in course_dates.open_span(course, now):
        # Each write on the condition the date was read in: an approval of
        # the admin may have replaced it, or a taking back declined it, since.
        mine = db.query(CourseDate).filter(
            CourseDate.id == date.id,
            CourseDate.state == CourseDateState.approved,
            CourseDate.ended_early_at.is_(None),
            CourseDate.ends_at > course_dates.naive_utc(now),
        )
        if as_aware_utc(date.starts_at) >= now:
            done = mine.delete(synchronize_session=False)
        else:
            done = mine.update({"ended_early_at": now}, synchronize_session=False)
        if done != 1:
            db.rollback()
            db.expire_all()
            return jsonify({"error": "the dates of this course changed meanwhile; ask again",
                            **_dates_answer(db, course)}), 409
    db.commit()
    db.expire_all()
    logger.info("[COURSE-ACCESS] course=%s closed", course_id)
    return jsonify(_dates_answer(db, course)), 200


# ---------------------------------------------------------------------------
# Course DELETION (Entscheid 4) — two-step: impact preview, then confirmed cascade.
# ---------------------------------------------------------------------------
def _deletion_impact(db, course_id: int) -> dict:
    """Counts shown to the leader before a destructive cascade.

    course_custom_prompts is always 0 in P1 (the per-course palette / custom
    forks arrive in P3); the field is kept for a stable UI/API contract. So is
    course_works, always 0 since the table of works went unused and was
    dropped (UCD-615 Stage 1, 2026-12-01).
    """
    # The same filter as _is_place: a removed membership keeps its number
    # (lab/db.py) and counted here while the course card left it out (finding S-057 of the code review of 2026-10-10).
    places = db.query(CourseMembership).filter(
        CourseMembership.course_id == course_id,
        CourseMembership.status == MembershipStatus.active,
        CourseMembership.place_number.isnot(None),
    ).count()
    return {
        "places": places,
        "course_works": 0,
        "course_custom_prompts": 0,
    }


@courses_bp.route("/<int:course_id>/deletion-impact", methods=["GET"])
@require_course_leader
def deletion_impact(course_id: int):
    db = SessionLocal()
    if db.get(Course, course_id) is None:
        return jsonify({"error": "not found"}), 404
    return jsonify({"impact": _deletion_impact(db, course_id)}), 200


@courses_bp.route("/<int:course_id>", methods=["DELETE"])
@require_course_leader
def delete_course(course_id: int):
    """Cascade delete per Entscheid 4.

    Requires {"confirm": true}. Without it -> 409 + the impact preview so the UI
    can show the GDPR warning (minors' works WILL be deleted).

    Cascade:
      1. the Course row — its places (memberships), educators, dates and
         palette items, and the perspectives its places kept, are removed by
         ON DELETE CASCADE (models.py). A place has no account to remove
         (UCD-615 Stage 1); `participant_accounts_removed` stays in the
         answer, always 0, for a stable UI/API contract.
      2. the favourites of the places that went (favorites_store.drop_owned),
         as their perspectives go by the cascade, and the favourites its
         leader or an admin kept in the course (favorites_store.drop_in_course).
      3. the Flow boards of those places and the boards its leaders kept in
         the course (flow_board_store.drop_owned, .drop_in_course).
      4. Together's conversations of those places and those kept in the
         course, each with its notes, its stage and its document space, and
         the notes kept there (resona_journal.drop_owned, .drop_in_course;
         resona_memory likewise; 2026-12-08). After the Flow boards: their
         drops mark the owners, and nothing is kept for them from then on.
    Preset JSON files are NEVER touched.
    """
    db = SessionLocal()
    course = db.get(Course, course_id)
    if course is None:
        return jsonify({"error": "not found"}), 404

    data = request.get_json(silent=True) or {}
    if not data.get("confirm"):
        return jsonify({
            "error": "confirmation required",
            "impact": _deletion_impact(db, course_id),
            "warning": "Cascade delete is irreversible. Minors' works WILL be "
                       "deleted (GDPR). Preset styles are never affected.",
        }), 409

    # The places as their favourites name them, read in the transaction that
    # deletes them: a place made meanwhile goes with the course as well.
    begin_write(db)
    stamp = course_stamp(course)
    gone = [
        (-m.id, place_stamp(m)) for m in db.query(CourseMembership).filter(
            CourseMembership.course_id == course_id,
            CourseMembership.place_number.isnot(None),
        )
    ]
    db.delete(course)

    # Their favourites, which live outside the database. The store is held
    # from the commit until they are out. A star sent under one of these
    # places before the commit and written after it is kept by its device
    # (favorites_routes.add_favorite); written in between, it was kept under
    # the place and taken out with it, and the device kept nothing.
    with editing():
        db.commit()
        dropped = drop_owned(gone)
        dropped_here = drop_in_course(course_id, stamp)
    if dropped < 0:
        logger.error("[COURSE-DELETE] course=%s: the favourites of its places could not be removed",
                     course_id)
    if dropped_here < 0:
        logger.error("[COURSE-DELETE] course=%s: the favourites kept in it could not be removed",
                     course_id)
    if flow_board_store.drop_owned(gone) < 0:
        logger.error("[COURSE-DELETE] course=%s: a Flow board of its places could not be removed",
                     course_id)
    if flow_board_store.drop_in_course(course_id, stamp) < 0:
        logger.error("[COURSE-DELETE] course=%s: a Flow board kept in it could not be removed",
                     course_id)
    from my_app.services import resona_journal, resona_memory
    if min(resona_journal.drop_owned(gone), resona_journal.drop_in_course(course_id, stamp)) < 0:
        logger.error("[COURSE-DELETE] course=%s: a Together conversation could not be removed",
                     course_id)
    if min(resona_memory.drop_owned(gone), resona_memory.drop_in_course(course_id, stamp)) < 0:
        logger.error("[COURSE-DELETE] course=%s: Together notes could not be removed", course_id)
    logger.info("[COURSE-DELETE] course=%s places=%s", course_id, len(gone))
    return jsonify({
        "success": True,
        "deleted": {
            "course_id": course_id,
            "course_works": 0,
            "participant_accounts_removed": 0,
        },
    }), 200


# ---------------------------------------------------------------------------
# The palette (P3) — what a course SHOWS its members
# ---------------------------------------------------------------------------
# A course's available styles are expressed PURELY by palette composition: the
# leader adds/removes/reorders items, each pointing either at a latent PRESET
# Original or at a kept custom prompt. "Overriding" a preset means including the
# fork and omitting the preset item — there is no override flag.
#
# Who may add what: a leader adds presets freely, and custom prompts only from
# what they themselves keep. Handing somebody else's written perspective to a
# whole course is not a curation decision, it is theirs to make.
def _palette_or_404(db, course_id: int, item_id: int):
    item = db.get(CoursePaletteItem, item_id)
    if item is None or item.course_id != course_id:
        return None
    return item


@courses_bp.route("/<int:course_id>/palette", methods=["GET"])
@require_course_access
def list_palette(course_id: int):
    """The course's palette, in order.

    A leader sees the list as they curated it, switched-off entries included —
    that is the thing they are editing. A member sees their menu: what they can
    actually pick. An entry that is off, or that points at a perspective its
    author has not published, is not on their menu and its name is not either.
    """
    from my_app.lab.auth_service import is_course_educator
    db = SessionLocal()
    items = (
        db.query(CoursePaletteItem)
        .filter(CoursePaletteItem.course_id == course_id)
        .order_by(CoursePaletteItem.position.asc(), CoursePaletteItem.id.asc())
        .all()
    )
    if not is_course_educator(current_user(), course_id):
        visible = []
        for i in items:
            if not i.enabled:
                continue
            if i.prompt_id is not None:
                prompt = db.get(InterceptionPrompt, i.prompt_id)
                if prompt is None or not prompt.is_published:
                    continue
            visible.append(i)
        items = visible
    return jsonify({"palette": [i.to_dict() for i in items]}), 200


@courses_bp.route("/<int:course_id>/palette", methods=["POST"])
@require_course_leader
def add_palette_item(course_id: int):
    """Add one entry. Body: {source_type, preset_name?|prompt_id?, label?, position?}"""
    data = request.get_json(silent=True) or {}
    source_type = (data.get("source_type") or "").strip()
    if source_type not in ("preset", "custom"):
        return jsonify({"error": "source_type must be 'preset' or 'custom'"}), 400

    db = SessionLocal()
    user = current_user()
    preset_name = None
    prompt_id = None

    if source_type == "preset":
        preset_name = (data.get("preset_name") or "").strip()
        if not preset_name:
            return jsonify({"error": "preset_name required"}), 400
        # The same predicate the perspective chooser answers to. Admitting an
        # interception config the chooser cannot show (surrealizer, latent_lab,
        # the split instruments) meant a palette could narrow the offer to
        # nothing at all and leave members with an empty surface.
        from my_app.routes.schema_pipeline_routes import init_schema_engine
        init_schema_engine()
        from schemas.engine.config_loader import config_loader
        from my_app.services.course_prompt_resolver import is_offerable_perspective
        resolved = config_loader.get_config(preset_name)
        if not is_offerable_perspective(preset_name, resolved):
            return jsonify({
                "error": f"'{preset_name}' cannot be offered as a perspective"
            }), 400
        begin_write(db)  # the check below and the new entry in one transaction
        if db.query(CoursePaletteItem).filter(
            CoursePaletteItem.course_id == course_id,
            CoursePaletteItem.preset_name == preset_name,
        ).first():
            return jsonify({"error": "already in the palette"}), 409
    else:
        try:
            prompt_id = int(data.get("prompt_id"))
        except (TypeError, ValueError):
            return jsonify({"error": "prompt_id required"}), 400
        prompt = db.get(InterceptionPrompt, prompt_id)
        if prompt is None:
            return jsonify({"error": "prompt not found"}), 404
        if not owns_prompt(prompt, user):
            # Not a 403: do not confirm that somebody else's prompt exists.
            return jsonify({"error": "prompt not found"}), 404
        if not prompt.is_published:
            return jsonify({
                "error": "publish the perspective before putting it in a course"
            }), 400
        begin_write(db)  # the check below and the new entry in one transaction
        if db.query(CoursePaletteItem).filter(
            CoursePaletteItem.course_id == course_id,
            CoursePaletteItem.prompt_id == prompt_id,
        ).first():
            return jsonify({"error": "already in the palette"}), 409

    position = data.get("position")
    if position is None:
        last = (
            db.query(CoursePaletteItem)
            .filter(CoursePaletteItem.course_id == course_id)
            .order_by(CoursePaletteItem.position.desc())
            .first()
        )
        position = (last.position + 1) if last else 0

    item = CoursePaletteItem(
        course_id=course_id,
        source_type=(PaletteSourceType.preset if source_type == "preset"
                     else PaletteSourceType.custom),
        preset_name=preset_name,
        prompt_id=prompt_id,
        label=(data.get("label") or None),
        position=int(position),
        enabled=bool(data.get("enabled", True)),
    )
    db.add(item)
    db.commit()
    logger.info("[PALETTE] course=%s + %s", course_id, item.style_key)
    return jsonify({"item": item.to_dict()}), 201


@courses_bp.route("/<int:course_id>/palette/<int:item_id>", methods=["PATCH"])
@require_course_leader
def update_palette_item(course_id: int, item_id: int):
    """Rename, reorder or switch an entry off. What it points at cannot change —
    that would be a different entry."""
    db = SessionLocal()
    item = _palette_or_404(db, course_id, item_id)
    if item is None:
        return jsonify({"error": "not found"}), 404
    data = request.get_json(silent=True) or {}
    if "label" in data:
        item.label = (data.get("label") or None)
    if "position" in data:
        try:
            item.position = int(data["position"])
        except (TypeError, ValueError):
            return jsonify({"error": "position must be a number"}), 400
    if "enabled" in data:
        item.enabled = bool(data["enabled"])
    db.commit()
    return jsonify({"item": item.to_dict()}), 200


@courses_bp.route("/<int:course_id>/palette/<int:item_id>", methods=["DELETE"])
@require_course_leader
def delete_palette_item(course_id: int, item_id: int):
    """Take an entry out. The prompt behind it is untouched — only the course
    stops showing it."""
    db = SessionLocal()
    item = _palette_or_404(db, course_id, item_id)
    if item is None:
        return jsonify({"error": "not found"}), 404
    db.delete(item)
    db.commit()
    return jsonify({"success": True}), 200


@courses_bp.route("/<int:course_id>/available-presets", methods=["GET"])
@require_course_leader
def available_presets(course_id: int):
    """Every offerable perspective, and which of them the palette already has."""
    from my_app.services.course_prompt_resolver import course_prompt_resolver
    # The loader reads its JSON only when asked to. Straight after a restart this
    # is the first thing an educator may open, and an unasked loader knows
    # nothing — the list came back empty with no error to show for it.
    from my_app.routes.schema_pipeline_routes import init_schema_engine
    init_schema_engine()
    db = SessionLocal()
    taken = {
        i.preset_name for i in db.query(CoursePaletteItem).filter(
            CoursePaletteItem.course_id == course_id,
            CoursePaletteItem.preset_name.isnot(None),
        )
    }
    styles = course_prompt_resolver.list_preset_styles()
    for s in styles:
        s["in_palette"] = s["name"] in taken
    return jsonify({"presets": styles}), 200
