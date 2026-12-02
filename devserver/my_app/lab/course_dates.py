"""
The dates of a course (2026-11-21).

A device enters a course with the code of one of its places, and only during a
date of that course that the admin approved (place_codes.access_open). The
leader asks for a date, with a beginning and an end; the admin approves it or
declines it with a reason the leader reads, in the settings, tab
"Scheduling" (2026-11-22). A date the
admin asks for on a course page is a request as well (2026-11-22). A course may have several dates, one per morning of
teaching, say.

All courses of an installation share one graphics card. Two dates of
different courses that overlap are shown, never refused: to the leader when
asking, without the other course's name or leader, and to the admin when
deciding, with both. The admin decides.

A date changes by a new request. The old date holds until the admin approves
the new one: an approved date replaces every approved date of its course that
it overlaps (`replace_overlapped`), so a date is moved, lengthened or
shortened by a request for its new time, and two approved dates of one course
never overlap. A date that only touches it stays, and the two run on as one
(`open_until`). A date moved to a time that overlaps nothing is a second date
until the leader cancels the first. Ending the access of a running course ends
the open span the course page shows: the date that runs is closed from this
moment (`ended_early_at`), and every approved date that carries it on goes
(`open_span`); the admin's taking back of an approval closes the course at
once if that date runs. Either way the course opens again at the next approved
date, and a date closed by its leader opens again when the leader opens it
within its time (2026-12-02). An archived course runs no date.

Opening now (UCD-615 Stage 3, 2026-12-02). "Open access" opens the course
with the approved date that is in its time and opens nothing: one without
autostart that nobody has opened, or one its leader closed. Where no approved
date is in its time, an admin opens the course with a date of
OPEN_NOW_SPAN from now, approved and opened at once; it ends where the next
approved date of the course begins (`open_now_end`). A course leader asks
for a date as before: the admin approves the time.

A course holds at most MAX_DATES_AHEAD requested and approved dates that lie
ahead or run.

Autostart (2026-11-23). An approved date opens the course at its start, as
every date did before; this is the default, and the course page says so. With
autostart off, the approved date opens the course only once its leader clicks
"Open access" during it (`started_at`); until then the course stays closed
(`opens`). The leader sets autostart with the request and can change it until
the date begins, without a new approval: the admin approves the time, and the
course is open within it or not at all.

Recurring dates (2026-11-23). The leader asks for several dates at once: a
first and a last day, a time of day, the days of the week. The browser counts
the dates out in its own time zone, so that 9 o'clock stays 9 o'clock across
the change to summer time, and sends them as one request (`parse_series`).
They share a `series_id`: the admin approves or declines them together, or
one of them alone, and the leader withdraws them together. A series counts as
one request on the gear (`open_request_count`).

Location: devserver/my_app/lab/course_dates.py
"""
from __future__ import annotations

import datetime as _dt
from typing import Optional, Union

from sqlalchemy import case, func
from sqlalchemy.orm import selectinload

from .models import (
    Course, CourseDate, CourseDateState, CourseEducator, CourseMembership, MembershipStatus, User,
)
from .place_codes import as_aware_utc, iso_utc

# The longest reason the admin can give for a decline.
MAX_REASON = 500

# The most requested and approved dates a course holds that lie ahead or run:
# one a week for two school years. Every request is on the admin's list.
MAX_DATES_AHEAD = 100

# How long the date runs that an admin's "Open access" makes where no
# approved date of the course is in its time (2026-12-02).
OPEN_NOW_SPAN = _dt.timedelta(hours=2)


def utcnow() -> _dt.datetime:
    return _dt.datetime.now(_dt.timezone.utc)


def parse_moment(raw, name: str) -> Union[_dt.datetime, str]:
    """A moment from the request, ISO 8601 with an offset, as UTC; or the
    error to answer with."""
    try:
        moment = _dt.datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return f"{name} must be ISO 8601"
    if moment.utcoffset() is None:
        # A moment without an offset names a different moment in every zone.
        return f"{name} needs an offset, e.g. +02:00 or Z"
    try:
        return moment.astimezone(_dt.timezone.utc)
    except OverflowError:  # 9999-12-31T23:30-01:00 is a moment of the year 10000
        return f"{name} lies beyond the year 9999"


def _start(d: CourseDate) -> _dt.datetime:
    return as_aware_utc(d.starts_at)


def _end(d: CourseDate) -> _dt.datetime:
    return as_aware_utc(d.ends_at)


def _in_time(d: CourseDate, now: _dt.datetime) -> bool:
    return _start(d) <= now < _end(d)


def opens(d: CourseDate) -> bool:
    """Whether the date opens its course in its time: it is approved,
    either starts by itself or its leader has opened it (2026-11-23), and
    its leader has not closed it during its time (2026-12-02)."""
    return (d.state == CourseDateState.approved
            and (d.autostart is not False or d.started_at is not None)
            and d.ended_early_at is None)


def is_running(d: CourseDate, now: _dt.datetime) -> bool:
    """Whether the date keeps its course open now."""
    return opens(d) and _in_time(d, now)


def is_startable(d: CourseDate, now: _dt.datetime) -> bool:
    """Whether the leader can open the course now with this date: it is
    approved, in its time, and waits for "Open access", because it has no
    autostart and nobody has opened it, or because its leader closed it."""
    return d.state == CourseDateState.approved and not opens(d) and _in_time(d, now)


def open_span(course: Course, now: Optional[_dt.datetime] = None) -> list[CourseDate]:
    """The approved dates that keep the course open from now on without a
    break: those that run now, and every approved date that begins before the
    end of these, or at it. A date without autostart that nobody has opened
    keeps nothing open and carries nothing on (`opens`). Empty when no
    approved date runs, and for an archived course."""
    now = now or utcnow()
    if course.archived:
        return []
    approved = [d for d in course.dates if opens(d)]
    running = [d for d in approved if _start(d) <= now < _end(d)]
    if not running:
        return []
    until = max(_end(d) for d in running)
    moved = True
    while moved:
        moved = False
        for d in approved:
            if _start(d) <= until < _end(d):
                until = _end(d)
                moved = True
    return [d for d in approved if _start(d) <= until and _end(d) > now]


def open_until(course: Course, now: Optional[_dt.datetime] = None) -> Optional[_dt.datetime]:
    """Until when the codes of the course enter it, counted from now: the end
    of its open span. None when the course is closed."""
    span = open_span(course, now)
    return max(_end(d) for d in span) if span else None


def _pending(d: CourseDate, now: _dt.datetime) -> bool:
    """Whether the date still lies ahead or runs."""
    return _end(d) > now


def next_date(course: Course, now: Optional[_dt.datetime] = None) -> Optional[dict]:
    """The approved date that runs now, or else the next one; for the course
    card. None for an archived course."""
    now = now or utcnow()
    if course.archived:
        return None
    ahead = sorted(
        (d for d in course.dates if d.state == CourseDateState.approved and _pending(d, now)),
        key=_start,
    )
    if not ahead:
        return None
    d = ahead[0]
    return {"starts_at": iso_utc(d.starts_at), "ends_at": iso_utc(d.ends_at),
            "running": is_running(d, now), "startable": is_startable(d, now)}


def requested_count(course: Course, now: Optional[_dt.datetime] = None) -> int:
    """How many of the course's requests wait for the admin. The admin
    decides no request of an archived course."""
    now = now or utcnow()
    if course.archived:
        return 0
    return sum(1 for d in course.dates
               if d.state == CourseDateState.requested and _pending(d, now))


def declined_count(course: Course, now: Optional[_dt.datetime] = None) -> int:
    """How many of the course's dates the admin declined or took back, of
    those that still lie ahead or run; the answer on the course card. Zero
    for an archived course."""
    now = now or utcnow()
    if course.archived:
        return 0
    return sum(1 for d in course.dates
               if d.state == CourseDateState.declined and _pending(d, now))


def date_dict(d: CourseDate, now: Optional[_dt.datetime] = None) -> dict:
    """A date as its course's leader sees it."""
    now = now or utcnow()
    archived = d.course.archived
    return {
        "id": d.id,
        "starts_at": iso_utc(d.starts_at),
        "ends_at": iso_utc(d.ends_at),
        "state": d.state.value,
        "running": is_running(d, now) and not archived,
        "startable": is_startable(d, now) and not archived,
        "autostart": d.autostart is not False,
        "started_at": iso_utc(d.started_at),
        "series_id": d.series_id,
        "ended_early_at": iso_utc(d.ended_early_at),
        "reason": d.reason or "",
        "requested_at": iso_utc(d.requested_at),
        "decided_at": iso_utc(d.decided_at),
    }


def parse_series(raw, now: _dt.datetime) -> Union[list[tuple[_dt.datetime, _dt.datetime]], str]:
    """The dates of a recurring request, in the order of their beginning; or
    the error to answer with. Each ends after it begins and lies ahead, and no
    two of them overlap. The browser has counted them out
    (CourseEditor.vue, `seriesDates`)."""
    if not isinstance(raw, list) or not raw:
        return "dates must be a non-empty list"
    if len(raw) > MAX_DATES_AHEAD:
        return f"a series holds at most {MAX_DATES_AHEAD} dates"
    out = []
    for i, item in enumerate(raw):
        if not isinstance(item, dict):
            return f"dates[{i}] must be an object"
        start = parse_moment(item.get("starts_at"), f"dates[{i}].starts_at")
        if isinstance(start, str):
            return start
        end = parse_moment(item.get("ends_at"), f"dates[{i}].ends_at")
        if isinstance(end, str):
            return end
        if end <= start:
            return f"dates[{i}].ends_at must lie after its starts_at"
        if end <= now:
            return f"dates[{i}].ends_at must lie ahead"
        out.append((start, end))
    out.sort()
    for (_, end), (start, _) in zip(out, out[1:]):
        if start < end:
            return "two dates of the series overlap"
    return out


def own_dates(course: Course, now: Optional[_dt.datetime] = None) -> list[dict]:
    """The course's dates that still lie ahead or run, in the order of their
    beginning. A date that has ended drops out of the list."""
    now = now or utcnow()
    return [date_dict(d, now) for d in sorted(course.dates, key=_start) if _pending(d, now)]


def dates_ahead(course: Course, now: Optional[_dt.datetime] = None) -> int:
    """How many requested and approved dates of the course lie ahead or run."""
    now = now or utcnow()
    return sum(1 for d in course.dates
               if d.state in (CourseDateState.requested, CourseDateState.approved) and _pending(d, now))


def _others(db, course_id: Optional[int], now: _dt.datetime):
    """The approved and requested dates of the other courses that still lie
    ahead or run, with their course and its leaders loaded. An archived course
    admits nobody, and its dates occupy nothing."""
    q = (
        db.query(CourseDate)
        .join(Course, Course.id == CourseDate.course_id)
        .options(selectinload(CourseDate.course)
                 .selectinload(Course.educators).selectinload(CourseEducator.user))
        .filter(
            Course.archived.is_(False),
            CourseDate.state.in_([CourseDateState.approved, CourseDateState.requested]),
            CourseDate.ends_at > now.replace(tzinfo=None),
        )
    )
    if course_id is not None:
        q = q.filter(CourseDate.course_id != course_id)
    return sorted(q.all(), key=_start)


def busy(db, course_id: int, now: Optional[_dt.datetime] = None) -> list[dict]:
    """What a course page shows of the other courses: the times of their
    approved and requested dates, without the course and without its leader,
    to the admin as to a course leader (2026-11-22). The names stand in the
    settings, tab "Scheduling" (`admin_listing`)."""
    now = now or utcnow()
    return [{"starts_at": iso_utc(d.starts_at), "ends_at": iso_utc(d.ends_at), "state": d.state.value}
            for d in _others(db, course_id, now)]


def naive_utc(moment: _dt.datetime) -> _dt.datetime:
    """A moment in the form the database holds it: UTC without an offset."""
    return as_aware_utc(moment).replace(tzinfo=None)


def open_now_end(course: Course, now: _dt.datetime) -> _dt.datetime:
    """The end of the date an admin's "Open access" makes now: OPEN_NOW_SPAN
    from now, or the beginning of the course's next approved date, where that
    comes first. The two then touch and run on as one (`open_until`), and two
    approved dates of one course never overlap."""
    end = now + OPEN_NOW_SPAN
    for d in course.dates:
        if d.state == CourseDateState.approved and now < _start(d) < end:
            end = _start(d)
    return end


def _overlap(a: CourseDate, b: CourseDate) -> bool:
    """Whether two dates overlap; two that only touch do not."""
    return _start(a) < _end(b) and _start(b) < _end(a)


def replace_overlapped(db, d: CourseDate, now: Optional[_dt.datetime] = None) -> int:
    """Delete the approved dates of `d`'s course, other than `d`, that lie
    ahead or run and overlap it, as `d` is approved. Returns how many.

    They are read from the database, after the caller has written `d`'s
    approval in the same transaction: SQLite lets one transaction write at a
    time, so an approval another request committed just before is seen here,
    and two approvals in the same moment cannot leave two overlapping dates
    of one course. The caller commits."""
    now = now or utcnow()
    rows = db.query(CourseDate.id).filter(
        CourseDate.course_id == d.course_id,
        CourseDate.id != d.id,
        CourseDate.state == CourseDateState.approved,
        CourseDate.ends_at > naive_utc(now),
        CourseDate.starts_at < naive_utc(d.ends_at),
        CourseDate.ends_at > naive_utc(d.starts_at),
    ).all()
    ids = [r[0] for r in rows]
    if ids:
        db.query(CourseDate).filter(CourseDate.id.in_(ids)).delete(synchronize_session=False)
    return len(ids)


def leader_names(course: Course) -> list[str]:
    """The accounts that lead the course, by the name the admin gave them."""
    names = []
    for e in course.educators:
        u: Optional[User] = e.user
        if u is not None:
            names.append(u.username or u.email or u.display_name or "")
    return [n for n in names if n]


def place_counts(db, course_ids) -> dict[int, int]:
    """The number of places of each course, in one query."""
    ids = list(set(course_ids))
    if not ids:
        return {}
    rows = db.query(CourseMembership.course_id, func.count(CourseMembership.id)).filter(
        CourseMembership.course_id.in_(ids),
        CourseMembership.status == MembershipStatus.active,
        CourseMembership.place_number.isnot(None),
    ).group_by(CourseMembership.course_id).all()
    counts = {cid: 0 for cid in ids}
    counts.update({cid: n for cid, n in rows})
    return counts


def overlaps(d: CourseDate, others: list[CourseDate]) -> list[dict]:
    """The dates among `others` of another course that overlap `d`, with
    their course, its leader and the overlapping span; for the admin.
    `others` holds the approved and requested dates that lie ahead or run."""
    out = []
    for o in others:
        if o.course_id == d.course_id or not _overlap(o, d):
            continue
        start = max(_start(o), _start(d))
        end = min(_end(o), _end(d))
        if start < end:
            out.append({
                "course": {"id": o.course_id, "name": o.course.name},
                "leaders": leader_names(o.course),
                "state": o.state.value,
                "starts_at": iso_utc(o.starts_at),
                "ends_at": iso_utc(o.ends_at),
                "overlap_from": iso_utc(start),
                "overlap_to": iso_utc(end),
            })
    return out


def admin_listing(db, now: Optional[_dt.datetime] = None) -> dict:
    """What the admin decides on: the open requests, oldest first, and the
    approved dates that lie ahead or run, in the order of their beginning;
    of courses that are not archived. Each with its course, the course's
    leader, its number of places and level, what it overlaps and, for a
    request, the dates its approval replaces. The dates are read in one
    query, the numbers of places in a second."""
    now = now or utcnow()
    rows = _others(db, None, now)
    counts = place_counts(db, [d.course_id for d in rows])
    requests = sorted((d for d in rows if d.state == CourseDateState.requested),
                      key=lambda d: (as_aware_utc(d.requested_at), d.id))
    approved = sorted((d for d in rows if d.state == CourseDateState.approved),
                      key=lambda d: (_start(d), d.id))
    return {
        "requests": [admin_dict(d, rows, counts[d.course_id], now) for d in requests],
        "approved": [admin_dict(d, rows, counts[d.course_id], now) for d in approved],
    }


def open_request_count(db, now: Optional[_dt.datetime] = None) -> int:
    """The number of requests `admin_listing` lists, in one query: the number
    on the gear, which the admin's page asks for every minute (App.vue,
    2026-11-22). The requested dates of one series count once, as the
    settings, tab "Scheduling", show them as one request (2026-11-23)."""
    now = now or utcnow()
    series, singles = (
        db.query(func.count(func.distinct(CourseDate.series_id)),
                 func.sum(case((CourseDate.series_id.is_(None), 1), else_=0)))
        .join(Course, Course.id == CourseDate.course_id)
        .filter(
            Course.archived.is_(False),
            CourseDate.state == CourseDateState.requested,
            CourseDate.ends_at > now.replace(tzinfo=None),
        )
        .one()
    )
    return int(series or 0) + int(singles or 0)


def admin_dict(d: CourseDate, others: list[CourseDate], place_count: int,
               now: Optional[_dt.datetime] = None) -> dict:
    """A date as the admin sees it (`admin_listing`)."""
    now = now or utcnow()
    c = d.course
    return {
        **date_dict(d, now),
        "course": {
            "id": c.id,
            "name": c.name,
            "safety_level": c.safety_level,
            "place_count": place_count,
            "leaders": leader_names(c),
        },
        "overlaps": overlaps(d, others),
        # The approved dates of its own course that the approval replaces.
        "replaces": [
            {"starts_at": iso_utc(o.starts_at), "ends_at": iso_utc(o.ends_at)}
            for o in others
            if o.course_id == d.course_id and o.id != d.id
            and o.state == CourseDateState.approved and _overlap(o, d)
        ] if d.state == CourseDateState.requested else [],
    }
