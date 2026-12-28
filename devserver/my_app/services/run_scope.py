"""
Whose a run is: the account, seat and course a request works as, recorded
with what it makes, and checked where it is read, changed or stopped
(UCD-591, finding F1.2: horizontal isolation between seats and courses).

The scope (`current_owner_scope`) is a small dict:

    {"user_id", "user_stamp", "role", "course_id", "course_stamp", "place_id"}

It is written into what a request makes: a run's metadata.json
(services/pipeline_recorder.py, services/latent_lab_recorder.py), a chat
history, an in-memory generation, live text run, canvas run or batch, a
Parrot recording's owner file, a Resona journal, a scene ingest job. Without
a signed-in account the scope is None, and so is what it records.

Who may act on it:
  - `can_mutate_scope`: change, stop or delete. The account that made it (with
    the moment the account was made, `auth_service.account_stamp`, since SQLite
    gives a deleted account's id to the next one); the place that made it (its
    negated id with the moment the place was made, auth_service.PlacePrincipal;
    a scope a place recorded before UCD-615 Stage 1 names the place's account,
    which the start deleted, and holds by the place id in the same course); the
    leader of the course it was made in (with the moment the course was made,
    `place_codes.course_stamp`); an admin.
  - `can_read_run`: read a run. Whoever may change it, and whoever sees it
    among the course favourites under "All" (services/favorites_scope.py): a
    favourite kept in a course is shared with that course.

What records no scope was made before the scope existed (a run on disk from
before 2026-11-30), or by a request without an account. It stays readable;
changing, stopping or deleting it is refused to a place and left to the
leaders and admins. A request without an account reaches no route of the app
in production (lab/sign_in_gate.py); outside a request, and in a test that
mounts a blueprint without the sign-in, such an artifact stays open.

The scope travels to the work a request starts. In the request it is read
once, before the view (`capture_request_scope`, registered in
my_app/__init__.py after the sign-in gate), and kept on the request object. A
worker of services/streaming_response.py runs under a copy of the request's
context, in which the request context stays live after the request has ended:
it reads the scope kept on the request rather than the session again. Outside
a request the scope is None; the work that runs in a plain thread (the scene
ingest worker, the canvas run) receives the scope from the route that started
it. The scope is kept on nothing that outlives the request: a contextvar set
on the request thread stayed set after the request had ended, and a run made
later outside a request on that thread recorded the seat of the request
before.

Location: devserver/my_app/services/run_scope.py
"""
from __future__ import annotations

import hashlib
import json
import logging
from typing import Optional, Set

from flask import has_request_context, request, session

logger = logging.getLogger(__name__)

# Attributes on the request object: the scope read before the view, and the
# run ids the request sees among the course favourites. On the request and not
# on `flask.g`, for the reason given at auth_service._PLACE_CHECK.
_SCOPE_MEMO = "_ai4artsed_owner_scope"
_SHARED_MEMO = "_ai4artsed_shared_run_ids"
_UNSET = object()

SCOPE_KEYS = ("user_id", "user_stamp", "role", "course_id", "course_stamp", "place_id")


def _copied(scope: Optional[dict]) -> Optional[dict]:
    return dict(scope) if isinstance(scope, dict) else None


def _scope_of_session() -> Optional[dict]:
    """The scope of the session of this request, read now."""
    from my_app.lab.auth_service import account_stamp, current_course_id, current_user
    user = current_user()
    if user is None:
        return None
    return {
        "user_id": user.id,
        "user_stamp": account_stamp(user),
        "role": user.role.value,
        "course_id": current_course_id(),
        "course_stamp": session.get("course_stamp"),
        "place_id": session.get("place_id"),
    }


def capture_request_scope() -> None:
    """Read the scope of this request before its view, once. Registered for
    every request of the app (`install`), after the sign-in gate: a request
    the gate refuses never gets here.

    The routes of the sign-in itself are passed over: the request has no
    account yet, and reading one here would keep "no account" in `flask.g`
    for the rest of the request (auth_service.current_user). A request
    without a route is passed over as well; so is a request that is no API
    call (a file of the frontend), which would otherwise read the session and
    vary on the cookie (auth_service.check_place_session).
    """
    endpoint = request.endpoint
    if endpoint is None:
        return
    from my_app.lab.sign_in_gate import PUBLIC_ENDPOINTS
    if endpoint in PUBLIC_ENDPOINTS:
        return
    if not (request.path.startswith("/api/") or request.path.startswith("/exports/")):
        return
    try:
        scope = _scope_of_session()
    except Exception:
        # Not kept: the view reads it again and fails where it needs it.
        logger.exception("[RUN-SCOPE] the scope of this request could not be read")
        return
    setattr(request._get_current_object(), _SCOPE_MEMO, scope)


def install(app) -> None:
    """Register `capture_request_scope` before every view of `app`. Called
    in create_app after the sign-in gate; a test that mounts blueprints of
    its own calls it as well."""
    app.before_request(capture_request_scope)


def current_owner_scope() -> Optional[dict]:
    """The scope whatever is made now is recorded under, or None (no account).

    In a request: the scope read before the view, or, where nothing read it
    (a blueprint mounted without `install`), the session's, read now. In the
    work of a streamed response, which runs under a copy of the request's
    context: the scope kept on the request; the session is not read again
    there, the request may have ended, and where nothing was kept the work
    records None. Outside any request: None.
    """
    if not has_request_context():
        return None
    req = request._get_current_object()
    memo = getattr(req, _SCOPE_MEMO, _UNSET)
    if memo is not _UNSET:
        return _copied(memo)
    from my_app.services.streaming_response import runs_off_the_request_thread
    if runs_off_the_request_thread():
        return None
    memo = _scope_of_session()
    setattr(req, _SCOPE_MEMO, memo)
    return _copied(memo)


def _scope_or_none(owner_scope) -> Optional[dict]:
    return owner_scope if isinstance(owner_scope, dict) and owner_scope else None


def _course_still_stands(owner_scope: dict) -> bool:
    """Whether the course the scope names is the course it was made in and not
    one made later under its id (place_codes.course_stamp). A scope recorded
    without the course's moment names the course by its id alone."""
    stamp = owner_scope.get("course_stamp")
    if not stamp:
        return True
    from my_app.lab import runtime_state
    from my_app.lab.place_codes import course_stamp
    course = runtime_state.current().course(int(owner_scope["course_id"]))
    return course is not None and course_stamp(course) == stamp


def _made_by_place(scope: dict, place) -> bool:
    """Whether the place `place` (auth_service.PlacePrincipal) made what
    `scope` was recorded under. Since UCD-615 Stage 1 a place records its
    negated id with the moment it was made. Before, it recorded the account
    it had then, which the start deleted (lab/db.py `_accountless_places`):
    such a scope is the place's by the place id, in the course the session
    entered."""
    if scope.get("place_id") != place.place_id:
        return False
    if scope.get("user_id") == place.id:
        stamp = scope.get("user_stamp")
        from my_app.lab.auth_service import account_stamp
        return not stamp or stamp == account_stamp(place)
    return (scope.get("role") == "participant"
            and scope.get("course_id") == place.course_id
            and bool(scope.get("course_stamp"))
            and scope.get("course_stamp") == session.get("course_stamp"))


# ---------------------------------------------------------------------------
# The owner of what is kept between visits
# ---------------------------------------------------------------------------
def owner_of(scope: Optional[dict]) -> Optional[dict]:
    """The owner what a request keeps between visits is kept under, from a
    scope (`current_owner_scope`, or the one a record carries), or None
    without an account: the account or the place the request acts as, with
    the moment it was made (auth_service.account_stamp; a place stands with
    its negated id), and the course the session works in, with the moment that
    course was made (place_codes.course_stamp), or none, a leader's or an
    admin's own use. A place keeps its id when its code is replaced. The Flow
    board (flow_board_store) is kept under it, and so are Together's
    conversations, their notes and their stage (resona_journal, resona_memory,
    2026-12-08)."""
    if not isinstance(scope, dict) or scope.get("user_id") is None:
        return None
    course_id = scope.get("course_id")
    return {
        "owner_id": int(scope["user_id"]),
        "owner_stamp": scope.get("user_stamp"),
        "course_id": int(course_id) if course_id is not None else None,
        "course_stamp": scope.get("course_stamp") if course_id is not None else None,
    }


def owner_key(owner: dict) -> str:
    """A file name for `owner`; the same owner always gives the same name."""
    named = json.dumps([owner["owner_id"], owner.get("owner_stamp"),
                        owner.get("course_id"), owner.get("course_stamp")])
    return hashlib.sha256(named.encode("utf-8")).hexdigest()[:32]


def same_owner(recorded_scope, owner: Optional[dict], place_id=None) -> bool:
    """Whether what was recorded under `recorded_scope` is kept for `owner`.

    A place recorded, before UCD-615 Stage 1 (2026-12-01), the account it had
    then (`_made_by_place`): such a scope is the place's by the place's id
    `place_id` (the session's `place_id`), in the course `owner` names, made
    at the same moment."""
    if owner is None:
        return False
    scope = _scope_or_none(recorded_scope)
    if scope is None:
        return False
    if owner_of(scope) == owner:
        return True
    try:
        same_course = (owner.get("course_id") is not None
                       and scope.get("course_id") is not None
                       and int(scope["course_id"]) == owner["course_id"])
    except (TypeError, ValueError):
        return False
    return (place_id is not None
            and scope.get("place_id") == place_id
            and scope.get("role") == "participant"
            and same_course
            and bool(scope.get("course_stamp"))
            and scope.get("course_stamp") == owner.get("course_stamp"))


def can_mutate_scope(owner_scope) -> bool:
    """Whether the request may change, stop or delete what `owner_scope` was
    recorded under: its own account or its own place (`_made_by_place`), the
    leader of its course, or an admin. Read from the snapshot of the lab
    database (lab/runtime_state.py), without a connection.

    Without a scope (made before 2026-11-30, or without an account): a leader
    and an admin may; a place may not. Outside a request, or in a request
    without an account (a blueprint mounted without the sign-in gate; in
    production the gate answers such a request 401), it stays open.
    """
    scope = _scope_or_none(owner_scope)
    if not has_request_context():
        return scope is None

    from my_app.lab.auth_service import account_stamp, current_user, is_course_educator, is_place
    from my_app.lab.models import Role

    user = current_user()
    if scope is None:
        return user is None or user.role in (Role.admin, Role.educator)
    if user is None:
        return False
    if user.role == Role.admin:
        return True
    if is_place(user):
        return _made_by_place(scope, user)

    if scope.get("user_id") == user.id:
        stamp = scope.get("user_stamp")
        if not stamp or stamp == account_stamp(user):
            return True

    course_id = scope.get("course_id")
    if user.role == Role.educator and course_id is not None:
        try:
            return is_course_educator(user, int(course_id)) and _course_still_stands(scope)
        except Exception:
            logger.exception("[RUN-SCOPE] the course %s could not be checked", course_id)
            return False
    return False


def _shared_run_ids() -> Set[str]:
    """The run ids this request sees among the favourites under "All"
    (services/favorites_scope.py), read once per request. Empty where the
    favourites or the courses cannot be read: nothing counts as shared then."""
    req = request._get_current_object() if has_request_context() else None
    if req is not None:
        memo = getattr(req, _SHARED_MEMO, None)
        if memo is not None:
            return memo
    from my_app.services.favorites_scope import request_run_ids
    ids = request_run_ids(None) or set()
    if req is not None:
        setattr(req, _SHARED_MEMO, ids)
    return ids


def is_shared_favorite_for_viewer(run_id: str) -> bool:
    """Whether `run_id` is among the favourites the request sees under "All":
    a favourite kept in a course is seen by that course
    (services/favorites_scope.py, `visible`)."""
    if not run_id or not has_request_context():
        return False
    return str(run_id) in _shared_run_ids()


def owner_scope_of(metadata) -> Optional[dict]:
    """The scope a run's metadata records, or None."""
    if not isinstance(metadata, dict):
        return None
    return _scope_or_none(metadata.get("owner_scope"))


def ai_sign_of_run(metadata) -> Optional[str]:
    """The form of the visible AI sign for a run (`Snapshot.ai_sign`): that of
    the leader of the course it was made in, outside a course that of the
    account; None where the course or the account is gone."""
    whose = _setting_holder(metadata)
    if whose is None:
        return None
    from my_app.lab import runtime_state
    return runtime_state.current().ai_sign(*whose)


def print_band_of_run(metadata) -> Optional[list]:
    """What the band under a picture of this run says in the export
    (`Snapshot.print_band`), or None for no band; every part where the course
    or the account is gone."""
    from my_app.lab import runtime_state
    return runtime_state.current().print_band(*(_setting_holder(metadata) or (None, None)))


def _setting_holder(metadata) -> Optional[tuple]:
    """Whose settings hold for a run, as `(account id, course id)` of the
    snapshot's questions: the course it was made in, outside a course the
    account; None where that one is gone."""
    scope = owner_scope_of(metadata)
    if not scope:
        return None
    if scope.get("course_id"):
        return (None, int(scope["course_id"])) if _course_still_stands(scope) else None
    from my_app.lab import runtime_state
    # SQLite gives a deleted account's id to a later one.
    from my_app.lab.auth_service import account_stamp
    account, stamp = runtime_state.current().account(scope.get("user_id")), scope.get("user_stamp")
    if account is None or (stamp and stamp != account_stamp(account)):
        return None
    return account.id, None


def can_read_run(run_id: Optional[str], metadata) -> bool:
    """Whether the request may read the run `run_id`: a run without a scope;
    one it may change (`can_mutate_scope`); one it sees among the course
    favourites (`is_shared_favorite_for_viewer`)."""
    scope = owner_scope_of(metadata)
    if scope is None:
        return True
    if can_mutate_scope(scope):
        return True
    return bool(run_id) and is_shared_favorite_for_viewer(str(run_id))


def can_read_run_in_context(run_id: Optional[str], metadata) -> bool:
    """`can_read_run` for the readers inside the server that resolve a run on
    someone's behalf (utils/media_ref.py, the chat's tools, Mean Images'
    latents, the chat's look at a favourite's picture; UCD-591 Paket C 4b).

    In a request, and in the work of a streamed response, which runs under a
    copy of the request's context: `can_read_run`. Outside any request there is
    no request to ask about: the work of a plain thread (the canvas run, the
    scene ingest worker) and the server's own sweeps. Admitted there, because
    `can_read_run` alone would refuse every run with a scope outside a request
    (`can_mutate_scope`) and stop that work. A reference to another seat's run
    inside a workflow a canvas run executes is therefore not asked about here;
    that run carries its scope from the route, not a request."""
    if not has_request_context():
        return True
    return can_read_run(run_id, metadata)


def can_mutate_run(metadata) -> bool:
    """Whether the request may change the run whose metadata this is."""
    return can_mutate_scope(owner_scope_of(metadata))
