"""
/api/admin/users/* — admin-only management of EDUCATOR accounts (BAUPLAN
Entscheid 3: educators are admin-created, there is NO self-signup).

Educators in turn make the places of a course, a number and a code per
device and no account (courses_routes.py, UCD-615 Stage 1); a place is
managed there and nowhere here.
Admins are seeded (seed.py) and are never created here.

Authz: every route is gated by require_role('admin'). The legacy settings-admin
session is bridged to the seeded admin User in auth_service.current_user(), so
the existing admin panel login grants access here too.

Nobody but the account knows its password (2026-11-20, lab/passwords.py).
An account is made without one, and the answer carries a link with which the
course leader sets it; the page puts it into an invitation text the admin
copies and sends on (2026-11-21). POST /<id>/password-link makes a new link,
for a password forgotten or a link expired, and takes the old password at
once. The invitation of an account that never had a password is valid 7
days, any other 24 hours (`passwords.link_lifetime`).
`first` in the answer says whether the account never had a password; the
page chooses its invitation text by it.
The token of a link stands in that one answer and nowhere else; the list
shows what the account's password is now (`password`: chosen, accepted,
set, link_open, link_expired, disabled, none). Every route that makes a link
requires X-CSRF-Token (lab/auth_service.py, `require_csrf`).

Location: devserver/my_app/routes/admin_users_routes.py
"""
from __future__ import annotations

import logging

from flask import Blueprint, request, jsonify

from my_app.lab.db import SessionLocal, begin_write
from my_app.lab.models import User, Role, CourseEducator, CourseMembership, PromptVersion
from my_app.lab.auth_service import (
    UNUSABLE_PASSWORD_HASH, account_stamp, current_user, require_csrf, require_role,
)
from my_app.lab import passwords
from my_app.lab.place_codes import iso_utc
from my_app.services.favorites_store import drop_owned, editing
from my_app.services import flow_board_store

logger = logging.getLogger(__name__)
admin_users_bp = Blueprint("admin_users", __name__, url_prefix="/api/admin/users")


def _holds_place(db, user: User) -> bool:
    """Whether the account is the account of a place: it holds a membership
    with a number. A place has no account since UCD-615 Stage 1; one made
    before stays the account of its place until a start takes the place off
    it (lab/db.py `_accountless_places`, which waits where the favourites of
    the account could not be moved).
    An account with the participant role that holds none and leads a course,
    an educator demoted by hand before the places, stays in the admin's hands;
    one that leads none may only be deleted (`_leads_a_course`).
    """
    return db.query(
        db.query(CourseMembership).filter(
            CourseMembership.user_id == user.id,
            CourseMembership.place_number.isnot(None),
        ).exists()
    ).scalar()


def _leads_a_course(db, user: User) -> bool:
    """Whether the account has a row in `course_educators`: the rule by which
    lab/db.py `_PLACE_ACCOUNT` keeps a participant account out of the places.
    A participant account that leads no course was stripped of its names
    there, and no field of it takes one again."""
    return db.query(
        db.query(CourseEducator).filter(CourseEducator.user_id == user.id).exists()
    ).scalar()


def _link_answer(token: str, link, first: bool) -> dict:
    """The link in the one answer that carries it: the token, from which the
    page builds the address, the moment it ends, and whether the account
    never had a password (`first`), for which the page writes the text of a
    new account; for any other, the text says the previous password is
    revoked, which holds for every account this route answers."""
    return {"token": token, "expires_at": iso_utc(link.expires_at), "first": first}


def _no_store(response):
    response.headers["Cache-Control"] = "no-store"
    return response


def _user_admin_dict(u: User, db=None) -> dict:
    """Admin-facing view: more fields than to_public(), still NO password hash."""
    out = {
        "id": u.id,
        "role": u.role.value,
        "email": u.email,
        "username": u.username,
        "display_name": u.display_name,
        "identifier": u.login_identifier,
        "locale": u.locale,
        "is_active": u.is_active,
        "created_by": u.created_by,
        "created_at": u.created_at.isoformat() if u.created_at else None,
    }
    if db is not None and u.role != Role.participant:
        out["password"] = passwords.password_state(db, u)
    return out


# ---------------------------------------------------------------------------
# List
# ---------------------------------------------------------------------------
@admin_users_bp.route("", methods=["GET"])
@require_role(Role.admin)
def list_users():
    """List users. Optional ?role=educator|participant|admin filter (default: all)."""
    db = SessionLocal()
    role_filter = (request.args.get("role") or "").strip()
    q = db.query(User)
    if role_filter:
        try:
            q = q.filter(User.role == Role(role_filter))
        except ValueError:
            return jsonify({"error": f"invalid role '{role_filter}'"}), 400
    rows = q.order_by(User.created_at.desc()).all()
    return _no_store(jsonify({"users": [_user_admin_dict(u, db) for u in rows]})), 200


# ---------------------------------------------------------------------------
# Create (educators only — Entscheid 3)
# ---------------------------------------------------------------------------
@admin_users_bp.route("", methods=["POST"])
@require_role(Role.admin)
@require_csrf
def create_user():
    """Create an EDUCATOR account, without a password.

    Body: {email, username?, display_name?, locale?}. An email is required
    (educators are adults). A username is optional (email is the primary
    login identifier). The answer carries `link` (token, expires_at): the
    admin hands it on, and with it the course leader sets the password
    (routes/auth_routes.py). 400 for `temp_password`, which is gone: the
    admin chooses no password.
    """
    data = request.get_json(silent=True) or {}
    role = (data.get("role") or "educator").strip()
    if role != Role.educator.value:
        return jsonify({"error": "only 'educator' accounts may be created here"}), 400

    email = (data.get("email") or "").strip().lower()
    if not email:
        return jsonify({"error": "email required for an educator"}), 400

    if "temp_password" in data:
        return jsonify({"error": "the admin chooses no password: the account sets its own with the link"}), 400

    db = SessionLocal()
    begin_write(db)  # the checks below and the new account in one transaction
    if db.query(User).filter(User.email == email).first() is not None:
        return jsonify({"error": "email already in use"}), 409

    username = (data.get("username") or "").strip() or None
    if username and db.query(User).filter(User.username == username).first() is not None:
        return jsonify({"error": "username already in use"}), 409

    me = current_user()
    user = User(
        email=email,
        username=username,
        role=Role.educator,
        display_name=(data.get("display_name") or email).strip(),
        locale=data.get("locale", "de"),
        password_hash=UNUSABLE_PASSWORD_HASH,
        is_active=True,
        created_by=me.id,
    )
    db.add(user)
    db.flush()
    token, link = passwords.issue_link(db, user, passwords.PURPOSE_ADMIN, by=me)
    db.commit()
    out = _user_admin_dict(user, db)
    logger.info("[ADMIN-USER-CREATE] educator id=%s email=%s, link until %s",
                user.id, email, iso_utc(link.expires_at))
    return _no_store(jsonify({"user": out, "link": _link_answer(token, link, True)})), 201


# ---------------------------------------------------------------------------
# A new link
# ---------------------------------------------------------------------------
@admin_users_bp.route("/<int:user_id>/password-link", methods=["POST"])
@require_role(Role.admin)
@require_csrf
def new_password_link(user_id: int):
    """A new link for a course leader's account: for a password forgotten,
    a link expired, a password taken after too many failed attempts, or a
    password the admin chose before 2026-11-20.

    The account's password is taken at once, every session of the account
    ends, and every link still open is replaced (lab/passwords.py). 400 for
    an admin account, whose password is set with
    scripts/set_admin_account.py, for the account of
    a place (`link_only_for_course_leaders`), and for a deactivated account
    (`account_inactive`). 200 with `user` and `link`.
    """
    db = SessionLocal()
    target = db.get(User, user_id)
    if target is None:
        return jsonify({"error": "not found"}), 404
    # Every check and decision below reads the account under the write lock
    # (`passwords.hold_account`): none of them meets a state that a request
    # of the same moment changes before this commit.
    passwords.hold_account(db, target)
    db.refresh(target)
    if target.role != Role.educator or _holds_place(db, target):
        db.rollback()
        return jsonify({"error": "link_only_for_course_leaders"}), 400
    if not target.is_active:
        db.rollback()
        return jsonify({"error": "account_inactive"}), 400
    me = current_user()
    first = not passwords.ever_had_password(db, target)
    if target.password_hash != UNUSABLE_PASSWORD_HASH:
        passwords.take_password(db, target, "password_taken", by=me)
    token, link = passwords.issue_link(db, target, passwords.PURPOSE_ADMIN, by=me)
    db.commit()
    logger.info("[ADMIN-USER-LINK] user=%s: new link until %s", target.id, iso_utc(link.expires_at))
    return _no_store(jsonify({"user": _user_admin_dict(target, db),
                              "link": _link_answer(token, link, first)})), 200


# ---------------------------------------------------------------------------
# Update — deactivate/reactivate, role/display_name/locale, password reset
# ---------------------------------------------------------------------------
@admin_users_bp.route("/<int:user_id>", methods=["PATCH"])
@require_role(Role.admin)
@require_csrf
def update_user(user_id: int):
    """Patch is_active / role / display_name / locale. X-CSRF-Token required.

    The password is no field of it (2026-11-20): `reset_password` and
    `temp_password` answer 400, and a new link comes from
    POST /<id>/password-link. Deactivating an account, or changing its role,
    ends every link of it that is still open (lab/passwords.py,
    `close_links`): a link handed on for a course leader sets no password
    of an admin, and none of an account switched off and on again.

    Guard rails: an admin may not demote themselves out of admin, and may not
    deactivate their own account (avoids locking the panel). The account of a
    place (`_holds_place`) is managed in its course (courses_routes.py): it
    keeps its role, carries no name and has no password, and every field of it
    is refused here. So is every field of a participant account that leads no
    course (`_leads_a_course`); it may only be deleted. No other account takes
    the participant role.
    """
    db = SessionLocal()
    begin_write(db)  # every guard below reads what this commit leaves
    target = db.get(User, user_id)
    if target is None:
        return jsonify({"error": "not found"}), 404

    data = request.get_json(silent=True) or {}
    me = current_user()
    if "reset_password" in data or "temp_password" in data:
        return jsonify({"error": "the admin chooses no password: POST /password-link makes a new link"}), 400

    if _holds_place(db, target):
        return jsonify({"error": "a place is managed in its course"}), 400
    if target.role == Role.participant and not _leads_a_course(db, target):
        return jsonify({"error": "a participant account that leads no course can only be deleted"}), 400

    if "role" in data:
        try:
            new_role = Role(data["role"])
        except ValueError:
            return jsonify({"error": f"invalid role '{data['role']}'"}), 400
        if new_role == Role.participant:
            return jsonify({"error": "participant accounts are the places of a course"}), 400
        if target.id == me.id and target.role == Role.admin and new_role != Role.admin:
            return jsonify({"error": "cannot demote your own admin account"}), 400
        if new_role != target.role:
            passwords.close_links(db, target, by=me)
        target.role = new_role

    if "is_active" in data:
        if target.id == me.id and not data["is_active"]:
            return jsonify({"error": "cannot deactivate your own account"}), 400
        if target.is_active and not data["is_active"]:
            passwords.close_links(db, target, by=me)
        target.is_active = bool(data["is_active"])

    if "display_name" in data:
        target.display_name = (data["display_name"] or "").strip()
    if "locale" in data:
        target.locale = data["locale"]

    db.commit()
    return jsonify({"user": _user_admin_dict(target, db)}), 200


# ---------------------------------------------------------------------------
# Delete
# ---------------------------------------------------------------------------
@admin_users_bp.route("/<int:user_id>", methods=["DELETE"])
@require_role(Role.admin)
@require_csrf
def delete_user(user_id: int):
    """Hard-delete a user account. X-CSRF-Token required.

    Refuses to delete your own account. User-owned rows (courses they lead via
    CourseEducator, memberships, prompts) are removed by the
    User -> * ON DELETE CASCADE in models.py, and its favourites, which live
    outside the database, by favorites_store.drop_owned, and its Flow boards
    by flow_board_store.drop_owned, and its Together conversations and notes
    by resona_journal.drop_owned and resona_memory.drop_owned. Preset JSON files are
    never touched.

    NOTE: deleting an educator who solely owns courses also cascades those
    courses; the UI should warn.

    The account of a place is refused: a place goes with its course, and
    deleting its account alone would hand its number to the next place
    (courses_routes.add_places). The accounts this one made keep standing and
    lose the pointer to it: `users.created_by` has no ON DELETE rule. The
    versions it wrote of
    other accounts' perspectives stay and lose their author the same way
    (`prompt_versions.created_by`): an admin writes one with every edit of
    somebody else's perspective, and the migration copied them with the
    perspectives (lab/db.py `_copy_perspectives`).
    """
    db = SessionLocal()
    begin_write(db)
    target = db.get(User, user_id)
    if target is None:
        return jsonify({"error": "not found"}), 404
    me = current_user()
    if target.id == me.id:
        return jsonify({"error": "cannot delete your own account"}), 400
    if _holds_place(db, target):
        return jsonify({"error": "a place is managed in its course"}), 400

    led = db.query(CourseEducator).filter(CourseEducator.user_id == user_id).count()
    memberships = db.query(CourseMembership).filter(CourseMembership.user_id == user_id).count()
    db.query(User).filter(User.created_by == user_id).update(
        {User.created_by: None}, synchronize_session=False)
    db.query(PromptVersion).filter(PromptVersion.created_by == user_id).update(
        {PromptVersion.created_by: None}, synchronize_session=False)
    owner = (target.id, account_stamp(target))
    db.delete(target)
    # The store is held from the commit until its favourites are out, as in
    # courses_routes.delete_course.
    with editing():
        db.commit()
        dropped = drop_owned([owner])
    if dropped < 0:
        logger.error("[ADMIN-USER-DELETE] user=%s: its favourites could not be removed", user_id)
    if flow_board_store.drop_owned([owner]) < 0:
        logger.error("[ADMIN-USER-DELETE] user=%s: its Flow boards could not be removed", user_id)
    from my_app.services import resona_journal, resona_memory
    if resona_journal.drop_owned([owner]) < 0:
        logger.error("[ADMIN-USER-DELETE] user=%s: a Together conversation could not be removed",
                     user_id)
    if resona_memory.drop_owned([owner]) < 0:
        logger.error("[ADMIN-USER-DELETE] user=%s: its Together notes could not be removed", user_id)
    logger.info("[ADMIN-USER-DELETE] user=%s role=%s led_courses=%s memberships=%s",
                user_id, target.role.value, led, memberships)
    return jsonify({"success": True}), 200
