"""
Which favourites a request sees: the course or own use they were kept in.

Decided 2026-11-15 (docs/DEVELOPMENT_DECISIONS.md, the second part of the
sign-in) and narrowed 2026-11-22: a favourite carries the course it was kept
in, or none for the own use of its account; the strip lists the favourites of
the course chosen in the header.

- "Mine" (`per_user`): what whoever asks kept, in the course the request works
  in, or in the own use where it works in none.
- "All" (`global`): a place sees what was kept in its course, by its leaders
  and by every place of it (project lead, 2026-11-22: „Plätze haben eine
  nUmschalter der die Kurs-Favs zeigt“). A course leader in a course it leads
  sees what was kept in that course, its places' favourites included; in the
  own use, the own use and every course the account leads. An admin sees what
  a course leader sees: the admin's functions hold no favourites (project
  lead, 2026-11-22: „also auch keine Artefakrte etc.“). The
  checkbox on the course page (`Course.educator_can_view_participant_works`)
  does not touch the favourites (project lead, 2026-11-22: „Favoriten zu
  schalten habe ich nicht autorisiert.“).
- A favourite kept without an account (a star from a place whose sign-in had
  ended, which still works in its course; one sent while the account was
  deleted; one from before 2026-11-15) records the course of the session that
  kept it. It is seen from the same device by a request without an account,
  and, the same day, by an account working in that course, or in the own use
  where it records none; a leader, an admin as well, sees it under "All" by
  the rule of the places' favourites. One kept before 2026-11-15 without an
  account and without a device is listed to nobody since 2026-11-22; until
  then the admin saw it.

A favourite kept before 2026-11-22 carries no course. One kept by a place
belongs to the course of the place; any other belongs to the own use of its
account (project lead, 2026-11-22: „eigene Nutzung meines Kontos“).

A course is named by its id and the moment it was made
(`place_codes.course_stamp`): SQLite gives the id of a deleted course to the
next course made, and that one must not find the favourites of the one before.

Readers: routes/favorites_routes.py (the strip) and the Together tools
`lookup_shared_favorites` and `view_favorite` (services/tool_registry.py),
which receive the run ids a request sees under "All" from the route.
"""
from __future__ import annotations

import logging
from typing import Dict, Iterable, List, NamedTuple, Optional, Set, Tuple

logger = logging.getLogger(__name__)

CourseKey = Tuple[int, Optional[str]]


class Viewer(NamedTuple):
    """Whoever asks, as the favourites need to know them."""
    owner_id: Optional[int]
    owner_stamp: Optional[str]
    device_id: Optional[str]
    role: Optional[str]                 # 'admin' | 'educator' | 'participant' | None
    course: Optional[CourseKey]         # the course the request works in
    led: Set[CourseKey]                 # leader: the courses the account leads
    place_courses: Dict[int, Tuple[Optional[str], CourseKey]]  # place principal id -> (its stamp, its course)


def owns(fav: dict, viewer: Viewer) -> bool:
    """Whether `fav` was kept by whoever asks: under this account, or from
    this device without an account. An account reaches what its device kept
    without one only in the course the device kept it in, so that a tablet
    entering another course does not carry the stars of the last one into it
    (favorites_routes._owns, 2026-11-14, kept it for the same day)."""
    if fav.get('owner_id') is not None:
        return (viewer.owner_id is not None
                and fav.get('owner_id') == viewer.owner_id
                and fav.get('owner_stamp') == viewer.owner_stamp)
    if not viewer.device_id or fav.get('device_id') != viewer.device_id:
        return False
    return viewer.owner_id is None or course_of(fav, viewer.place_courses) == viewer.course


def _by_place(fav: dict, place_courses) -> Optional[CourseKey]:
    """The course of the place that kept `fav`, or None where no place kept
    it. The place is named by its negated id and the moment it was made
    (auth_service.PlacePrincipal): SQLite gives the id of a deleted place to
    the next place made. A favourite a place kept under its account, before
    UCD-615 Stage 1, was moved to the place at the start
    (favorites_store.reown)."""
    owner = fav.get('owner_id')
    if owner is None or owner not in place_courses:
        return None
    stamp, course = place_courses[owner]
    return course if fav.get('owner_stamp') == stamp else None


def course_of(fav: dict, place_courses) -> Optional[CourseKey]:
    """The course a favourite was kept in, or None for the own use."""
    if 'course_id' in fav:
        cid = fav.get('course_id')
        return None if cid is None else (cid, fav.get('course_stamp'))
    return _by_place(fav, place_courses)


def is_shared(fav: dict) -> bool:
    """Whether `fav` is shared with its course, or only kept by whoever kept it.

    A favourite kept is listed under "Mine" alone; a favourite shared is listed
    under "All" as well, and is what other seats of the course may open
    (`run_ids`, run_scope.is_shared_favorite_for_viewer) and what Together
    reads. A favourite written before keeping and sharing were told apart
    carries no `shared` and counts as shared, as it was listed then."""
    return isinstance(fav, dict) and fav.get('shared', True) is not False


def visible(fav: dict, viewer: Viewer, mode: str) -> bool:
    """Whether the strip lists `fav` to `viewer` in `mode` ('per_user' or 'global').

    "All" lists shared favourites only (`is_shared`); "Mine" lists the own
    favourites, kept and shared."""
    if not isinstance(fav, dict):
        return False
    if mode == 'global' and not is_shared(fav):
        return False
    if viewer.owner_id is None:
        return owns(fav, viewer)
    if viewer.role == 'participant':
        if mode != 'global':
            return owns(fav, viewer)
        return viewer.course is not None and course_of(fav, viewer.place_courses) == viewer.course
    where = course_of(fav, viewer.place_courses)
    if mode != 'global':
        return owns(fav, viewer) and where == viewer.course
    if viewer.course is not None:
        # A course the account does not lead shows nothing, also where the
        # check of the chosen course could not run (auth_service._check_chosen_course).
        return where == viewer.course and where in viewer.led
    if where is None:
        return owns(fav, viewer)
    return where in viewer.led


def select(favorites: Iterable, viewer: Viewer, mode: str) -> List[dict]:
    return [f for f in favorites if visible(f, viewer, mode)]


def course_fields(viewer: Viewer) -> dict:
    """What a favourite kept now records of where it was kept."""
    if viewer.course is None:
        return {'course_id': None, 'course_stamp': None}
    return {'course_id': viewer.course[0], 'course_stamp': viewer.course[1]}


def request_viewer(user, owner_stamp: Optional[str], device_id: Optional[str]) -> Viewer:
    """The viewer of the current request: `user` is the account the request
    asks as (`favorites_routes._asker`), or None. Raises where the course
    database cannot be read: a strip that cannot tell courses apart lists
    nothing."""
    from flask import session

    from my_app.lab import runtime_state
    from my_app.lab.auth_service import current_course_id
    from my_app.lab.models import Role
    from my_app.lab.place_codes import course_stamp, place_stamp

    # A session without an account keeps its course where a place's sign-in
    # ended (auth_service._check_chosen_course); its stars record it.
    cid = current_course_id()
    course = (cid, session.get('course_stamp')) if cid is not None else None
    if user is None:
        return Viewer(None, None, device_id, None, course, {}, {})
    owner_id = user.id
    role = user.role.value

    # Read from the snapshot of the lab database (lab/runtime_state.py): a
    # Together turn runs for minutes on a worker thread, and no connection is
    # held for it.
    snap = runtime_state.current()
    place_courses: Dict[int, Tuple[Optional[str], CourseKey]] = {}
    for place in snap.places.values():
        found = snap.course(place.course_id)
        if place.place_number is not None and found is not None:
            place_courses[-place.id] = (place_stamp(place), (found.id, course_stamp(found)))
    led: Set[CourseKey] = set()
    if role in (Role.educator.value, Role.admin.value):
        for cid in snap.led.get(user.id, ()):
            found = snap.course(cid)
            if found is not None:
                led.add((found.id, course_stamp(found)))
    return Viewer(owner_id, owner_stamp, device_id, role, course, led, place_courses)


def course_stands(course: Optional[CourseKey]) -> bool:
    """Whether the course a star is kept in still exists as the course that
    was chosen: a course deleted while the star was on its way takes no
    favourite any more (favorites_store.drop_in_course ran before it)."""
    if course is None:
        return True
    from my_app.lab import runtime_state
    from my_app.lab.place_codes import course_stamp
    row = runtime_state.current().course(course[0])
    return row is not None and course_stamp(row) == course[1]


def run_ids(favorites: Iterable, viewer: Viewer) -> Set[str]:
    """The run ids of what `viewer` sees under "All"."""
    return {str(f.get('run_id')) for f in select(favorites, viewer, 'global') if f.get('run_id')}


def request_run_ids(device_id: Optional[str]) -> Optional[Set[str]]:
    """The run ids the current request sees under "All", for the Together
    tools. None where the course database or the store cannot be read: the
    tools then say that, instead of telling the group nothing was kept."""
    try:
        from my_app.lab.auth_service import account_stamp, current_user
        from my_app.services.favorites_store import load_favorites
        user = current_user()
        viewer = request_viewer(user, account_stamp(user) if user else None, device_id)
        return run_ids(load_favorites().get('favorites', []), viewer)
    except Exception as e:
        logger.error(f"[FAVORITES] the favourites this request sees could not be read: {e}")
        return None
