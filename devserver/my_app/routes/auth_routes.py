"""
/api/auth/* — login, logout, identity.

Mirrors the style of settings_routes.py (Flask Blueprint, JSON, server session).
Scope:
  - POST /api/auth/login   {identifier, password} — educator/admin via
    email-or-username + password, and the agreement to the conditions of use
    (lab/terms.py, 2026-11-15).
  - POST /api/auth/participant-login {code} — a device enters an EXCLUSIVE
    course room (BAUPLAN Entscheid 2) with the code of one of the course's
    places (2026-09-23, lab/place_codes.py). NO password, NO name. The session
    then carries course_id (the exclusivity axis) and the place.
  - POST /api/auth/logout
  - POST /api/auth/password-link {token} — what a link to set a password
    is now, and for which account (2026-11-20, lab/passwords.py).
  - POST /api/auth/password-link/set {token, password} — the account sets
    its own password with the link.
  - POST /api/auth/password {current, new} — a signed-in course leader
    changes their own password; X-CSRF-Token required.
  - GET  /api/auth/csrf — the session's token for X-CSRF-Token.
  - POST /api/auth/active-course {course_id} — a leader or an admin chooses
    the course they work in, or null for their own use (2026-11-14).
  - POST /api/auth/ai-sign {form} — a leader or an admin chooses how what
    they and their courses make carries the visible AI sign (2026-12-23).
  - GET  /api/auth/me                — identity, the session's active course_id
    and that course's name, and the number of a place session's place.

Location: devserver/my_app/routes/auth_routes.py
"""
from __future__ import annotations

import logging

from flask import Blueprint, current_app, request, jsonify, session

from my_app.lab.db import SessionLocal
from my_app.lab.models import User, Role, MembershipStatus
from my_app.lab.auth_service import (
    PlacePrincipal, check_place_session, current_user, current_course_id,
    current_place_number, is_course_educator, is_session_course, login_user, login_place,
    logout_user, place_session_closed, place_session_unverified, set_active_course, verify_password,
    is_published_password, SET_ADMIN_COMMAND, UNUSABLE_PASSWORD_HASH,
    csrf_token, require_csrf, stamp_sign_in, needs_rehash, hash_password,
    spend_verification,
)
from my_app.lab import output_limits, passwords, password_policy, print_band, runtime_state
from my_app.lab import terms
from my_app.lab.sign_in_gate import sign_in_unreadable, signed_in_user
from my_app.utils.url_ids import MAX_ROW_ID
from my_app.lab.login_attempts import PASSWORD_LOGINS, attempts_of, client_address
from my_app.lab.place_codes import iso_utc
from my_app.lab.place_codes import access_open, find_place, has_code_form
from my_app.services.ai_sign import FORMS

logger = logging.getLogger(__name__)
auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")
# Every request of the app, before its view (auth_service.check_place_session).
auth_bp.before_app_request(check_place_session)


@auth_bp.route("/login", methods=["POST"])
def login():
    """Password login by email (educator/admin) OR username.

    A wrong password costs the address an attempt of its budget
    (lab/login_attempts.py, 429 `too_many_attempts` with `retry_after` once
    it is spent) and counts on the account (lab/passwords.py): from
    WAITS_FROM failures in a row on, the account's next attempt waits (429
    as well, unchecked), and after MAX_FAILED_ATTEMPTS its password is
    taken. An unknown name, an account without a password and a wrong
    password take the same time. A right password that the admin chose
    before 2026-11-20, or one the rules refuse by now (shorter than they
    ask, or on the list of breached passwords; lab/password_policy.py),
    signs nobody in: 409 `password_change_required` with `token`, a link
    valid for ten minutes with which the account sets its own (routes POST
    /password-link/set). A right password hashed with fewer iterations than
    werkzeug uses now is hashed anew.

    EVERYONE on this endpoint authenticates with a password. Participants do NOT
    use this route — a device enters via /participant-login with the code of
    its place.
    An educator login does NOT set course_id: the educator picks the active
    course explicitly in the sign-in field of the header (BAUPLAN Entscheid
    1; POST /active-course).

    Body: {identifier, password, accept_terms?, language?}. 403
    `published_password` for a password earlier versions built into the code
    (auth_service.is_published_password), whoever's it is. 409
    `terms_required`, with `terms_version`, where the credentials hold and the
    account has not agreed to the version of the conditions that stands
    (lab/terms.py); the same request with `accept_terms` set to that version
    and `language` set to the language the text stood in keeps the agreement
    and signs in.
    """
    data = request.get_json(silent=True) or {}
    identifier = (data.get("identifier") or "").strip()
    password = data.get("password") or ""
    if not identifier or not password:
        return jsonify({"error": "identifier and password required"}), 400
    # A password earlier versions built into the code is refused before any
    # account is looked up, so the answer says nothing about the account.
    if is_published_password(password):
        logger.warning("[AUTH] refused a password that was published with the code; "
                       "set a new one with: %s", SET_ADMIN_COMMAND)
        return jsonify({"error": "published_password"}), 403

    with attempts_of(current_app, PASSWORD_LOGINS).attempt(client_address(request)) as attempt:
        if attempt.wait:
            logger.warning("[AUTH] sign-in refused: the address has spent its attempts")
            return _too_many(attempt.wait)
        db = SessionLocal()
        # Addresses are stored in lower case (admin_users_routes.py,
        # scripts/set_admin_account.py), so one typed in any case is found, as in
        # courses_routes.py.
        user = (
            db.query(User)
            .filter((User.email == identifier.lower()) | (User.username == identifier))
            .first()
        )
        # A place enters with its code and nowhere else. An account with the
        # participant role and a password (an educator demoted by hand) would get
        # a session here that is bound to no course.
        usable = (user is not None and user.is_active and user.role != Role.participant
                  and user.password_hash != UNUSABLE_PASSWORD_HASH)
        if usable:
            wait = passwords.account_wait(user)
            if wait:
                logger.warning("[AUTH] sign-in refused: account %s waits after %d failed attempts",
                               user.id, user.failed_password_attempts)
                return _too_many(wait)
        if not usable or not verify_password(user.password_hash, password):
            if not usable:
                spend_verification(password)
            # The code of a place typed into the field of the course leaders
            # names no account and guesses no password: it costs the address
            # nothing, or a class entering its codes there would lock the
            # course leaders of the school out.
            if user is not None or not has_code_form(identifier):
                attempt.spend()
            if usable:
                passwords.register_failure(db, user)
            # Without the identifier: the field also receives the code of a place
            # typed into the wrong tab, and a password typed into the wrong field.
            logger.warning("[AUTH] failed login")
            return jsonify({"error": "Invalid credentials"}), 401
    # The hash is taken before anything is written, so its work holds no
    # write lock of the lab database (UCD-615 Stage 1).
    rehashed = hash_password(password) if needs_rehash(user.password_hash, password) else None
    passwords.register_success(db, user)
    if rehashed is not None:
        user.password_hash = rehashed
        db.commit()

    # A password the admin chose and handed on (before 2026-11-20) is the
    # admin's knowledge as well, and one the rules refuse by now is weak or
    # known from a breach (NIST SP 800-63B-4, 3.1.1.2: a change is forced on
    # evidence of compromise): it opens a link to set the account's own, on
    # this device, and nothing else.
    if _needs_new_password(password, user):
        token, _ = passwords.issue_link(db, user, passwords.PURPOSE_SIGN_IN)
        db.commit()
        logger.info("[AUTH] account %s signed in with a password the admin chose or the rules "
                    "refuse: a link to set its own", user.id)
        response = jsonify({"error": "password_change_required", "token": token})
        response.headers["Cache-Control"] = "no-store"
        return response, 409

    # The conditions of use are agreed to with the sign-in (lab/terms.py). An
    # account that has not agreed to the version that stands is not signed in:
    # the answer names the version, and the page asks again with
    # `accept_terms` set to it and `language`, the language the text stood in.
    if terms.needs_terms(user) and not terms.has_accepted(db, user):
        if data.get("accept_terms") != terms.TERMS_VERSION:
            return jsonify({"error": "terms_required", "terms_version": terms.TERMS_VERSION}), 409
        language = data.get("language")
        if not isinstance(language, str) or language not in terms.LANGUAGES:
            return jsonify({"error": "language required"}), 400
        terms.record(db, user, language)
        logger.info("[AUTH] account %s agreed to the conditions of %s", user.id, terms.TERMS_VERSION)

    # The requests of the session read the account from the snapshot of the
    # lab database (lab/runtime_state.py), which shows a commit of this
    # process at once; an account scripts/set_admin_account.py has set from
    # another process shows from this reading on.
    runtime_state.reload(reason="sign-in")
    login_user(user)
    if terms.needs_terms(user):
        session[terms.SESSION_KEY] = terms.TERMS_VERSION
    logger.info("[AUTH] login ok: %s (%s)", user.login_identifier, user.role.value)
    return jsonify({
        "user": user.to_public(),
        "ai_sign": runtime_state.current().ai_sign(user.id, None),
        "print_band": runtime_state.current().print_band(user.id, None),
        "output_limits": runtime_state.current().output_limits(user.id, None),
    }), 200


@auth_bp.route("/participant-login", methods=["POST"])
def participant_login():
    """A device enters a course with the code of one of its places.

    BAUPLAN Entscheid 2 (exclusive course room) in the form of 2026-09-23: the
    code alone names the place and its course, nothing else is asked, and
    there is no name to give. On success the session is pinned to that one
    course (session["course_id"], the exclusivity axis) and to the place.

    Body: {code}. 400 without one. 401 `invalid_code` where no active place
    carries this code: a typo, or a code its leader has replaced. 403
    `access_closed` where the code is right and the course cannot be entered
    now: no date of it that the admin approved runs, or it is archived. 429
    `too_many_attempts`, with `retry_after` in seconds and the same in the
    Retry-After header, to any entry from an address that has spent its
    budget of codes that name no active place (lab/login_attempts.py).
    The code is never logged.
    """
    data = request.get_json(silent=True)
    raw = data.get("code") if isinstance(data, dict) else None
    code = raw.strip() if isinstance(raw, str) else ""
    if not code:
        return jsonify({"error": "code required"}), 400

    # The check of the budget, the lookup and the charge run inside one
    # reservation of an attempt (lab/login_attempts.py): an empty budget
    # answers before the lookup, and only a code of the right form that
    # names no active place is charged. An entry that cannot be a code
    # reserves nothing and is looked up nowhere.
    form = has_code_form(code)
    with attempts_of(current_app).attempt(client_address(request), reserve=form) as attempt:
        if attempt.wait:
            logger.warning("[AUTH] place login refused: the address has spent its attempts")
            return _too_many(attempt.wait)

        db = SessionLocal()
        place = find_place(db, code) if form else None
        if place is None or place.status != MembershipStatus.active or place.place_number is None:
            attempt.spend()
            logger.info("[AUTH] place login rejected: no active place carries the given code")
            return jsonify({"error": "invalid_code"}), 401

    course = place.course
    if course is None or not access_open(course):
        logger.info("[AUTH] place login rejected: course %s is closed", place.course_id)
        return jsonify({"error": "access_closed"}), 403

    # The place's requests read it from the snapshot of the lab database
    # (lab/runtime_state.py): a place made or a code replaced in another
    # process shows from this reading on.
    runtime_state.reload(reason="place sign-in")
    login_place(place, course)
    logger.info("[AUTH] place login ok: course=%s place=%s", course.id, place.place_number)
    return jsonify({
        "user": PlacePrincipal.of(place).to_public(),
        "course": {
            "id": course.id,
            "name": course.name,
            "safety_level": course.safety_level,
            "together_profile": course.together_profile or "workshop",
        },
        "ai_sign": runtime_state.current().ai_sign(None, course.id),
        "print_band": runtime_state.current().print_band(None, course.id),
        "output_limits": runtime_state.current().output_limits(None, course.id),
        "place": place.place_number,
    }), 200


def _needs_new_password(password: str, user: User) -> bool:
    """Whether the password a sign-in has just proved leads to setting a
    new one: one the admin chose, or one the rules refuse by now. Where the
    list of breached passwords cannot be read, no new password could be set
    (503 at the link), and the sign-in is admitted as before; the log names
    the list."""
    problem = password_policy.blocklist_problem()
    if problem:
        logger.error("[AUTH] account %s signed in without being led to a new password, since "
                     "none can be set: %s", user.id, problem)
        return False
    context = password_policy.context_of(user.email, user.username, user.display_name)
    try:
        refused = password_policy.refusal(password, context) is not None
    except password_policy.BlocklistUnavailable as error:
        logger.error("[AUTH] account %s signed in without being led to a new password, since "
                     "none can be set: %s", user.id, error)
        return False
    return user.password_must_change or refused


def _too_many(wait: int):
    response = jsonify({"error": "too_many_attempts", "retry_after": wait})
    response.headers["Retry-After"] = str(wait)
    return response, 429


def _refused_password(password: str, user: User):
    """The answer for a new password that the rules refuse
    (lab/password_policy.py), or None when they accept it. 503
    `password_blocklist_missing` where the list cannot be read: no password
    is set without it."""
    try:
        refused = password_policy.refusal(
            password, password_policy.context_of(user.email, user.username, user.display_name))
    except password_policy.BlocklistUnavailable as error:
        logger.error("[AUTH] no password can be set: %s", error)
        return jsonify({"error": "password_blocklist_missing"}), 503
    if refused is not None:
        return jsonify(refused.as_answer()), 422
    return None


def _link_account(db, link) -> User | None:
    """The account a link sets the password of, where it may still do so."""
    user = db.get(User, link.user_id)
    if user is None or not user.is_active or user.role == Role.participant:
        return None
    return user


@auth_bp.route("/password-link", methods=["POST"])
def password_link_state():
    """What a link to set a password is now (lab/passwords.py, `link_state`).

    Body: {token}. The token travels in the body, never in the address of a
    request: the link carries it in the fragment, which no server receives,
    and the page takes it out of its address at once
    (views/PasswordLinkView.vue). 404 `link_unknown` for a token no link
    carries, which costs the address an attempt as a wrong password does
    (429 `too_many_attempts` once the budget is spent). Otherwise 200 with
    `state` (open, used, replaced, expired, inactive) and `at`; an open link
    adds the account it is for (`account`: user name, address, display
    name), `purpose` (admin: handed on by the admin; sign_in: made by the
    sign-in with a password the admin chose or the rules refuse) and the
    length a password needs (`minimum`, `maximum`).
    """
    data = request.get_json(silent=True)
    db = SessionLocal()
    with attempts_of(current_app, PASSWORD_LOGINS).attempt(client_address(request)) as attempt:
        if attempt.wait:
            return _too_many(attempt.wait)
        link = passwords.find_link(db, data.get("token") if isinstance(data, dict) else None)
        if link is None:
            attempt.spend()
            return _no_store(jsonify({"error": "link_unknown"})), 404
    state, at = passwords.link_state(link)
    body = {"state": state, "at": iso_utc(at), "purpose": link.purpose}
    if state == "open":
        user = _link_account(db, link)
        if user is None:
            body = {"state": "inactive", "at": None, "purpose": link.purpose}
        else:
            body["account"] = {"username": user.username, "email": user.email,
                               "display_name": user.display_name,
                               "identifier": user.login_identifier}
            body["minimum"] = password_policy.MIN_LENGTH
            body["maximum"] = password_policy.MAX_LENGTH
    return _no_store(jsonify(body)), 200


@auth_bp.route("/password-link/set", methods=["POST"])
def set_password_with_link():
    """The account sets its own password with the link.

    Body: {token, password}. 404 `link_unknown`, at the cost of an attempt
    (429 once spent). 410 `link_closed` with
    `state` where the link is used, replaced, expired, or its account is
    deactivated. 422 `password_refused` with `reason` where the rules refuse
    the password (lab/password_policy.py); the link stays open. 503
    `password_blocklist_missing`. 200 with `identifier`, the name the
    account signs in with: the page leads to the sign-in. The link is used
    once: of two requests with it, one sets the password.
    """
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        data = {}
    password = data.get("password")
    if not isinstance(password, str) or not password:
        return jsonify({"error": "password required"}), 400
    db = SessionLocal()
    with attempts_of(current_app, PASSWORD_LOGINS).attempt(client_address(request)) as attempt:
        if attempt.wait:
            return _too_many(attempt.wait)
        link = passwords.find_link(db, data.get("token"))
        if link is None:
            attempt.spend()
            return _no_store(jsonify({"error": "link_unknown"})), 404
    state, _ = passwords.link_state(link)
    user = _link_account(db, link) if state == "open" else None
    if state == "open" and user is None:
        state = "inactive"
    if state != "open":
        return _no_store(jsonify({"error": "link_closed", "state": state})), 410
    refused = _refused_password(password, user)
    if refused is not None:
        return refused
    # Hashed before the claim takes the write lock (UCD-615 Stage 1).
    digest = hash_password(password)
    if not passwords.claim_link(db, link):
        db.rollback()
        return _no_store(jsonify({"error": "link_closed", "state": "used"})), 410
    passwords.set_password(db, user, digest, "password_set")
    db.commit()
    logger.info("[AUTH] account %s set its password with a link", user.id)
    return _no_store(jsonify({"identifier": user.login_identifier})), 200


@auth_bp.route("/password", methods=["POST"])
@require_csrf
def change_password():
    """A signed-in course leader changes their own password.

    Body: {current, new}. 401 without a sign-in. 403 for every other
    account: an admin account sets its password with
    scripts/set_admin_account.py, which also sets the settings password,
    and a place has none. A wrong
    `current` answers 403 `current_password_wrong`, costs the address an
    attempt and counts on the account, as at the sign-in. 422
    `password_refused` with `reason`, 503 `password_blocklist_missing`. 200:
    the password is changed, every other session of the account ends, and
    this one holds on.
    """
    user = signed_in_user()
    if user is None:
        return jsonify({"error": "Authentication required"}), 401
    if user.role != Role.educator:
        return jsonify({"error": "Forbidden"}), 403
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        data = {}
    current = data.get("current")
    new = data.get("new")
    if not isinstance(current, str) or not current or not isinstance(new, str) or not new:
        return jsonify({"error": "current and new required"}), 400
    db = SessionLocal()
    user = db.get(User, user.id)
    with attempts_of(current_app, PASSWORD_LOGINS).attempt(client_address(request)) as attempt:
        if attempt.wait:
            return _too_many(attempt.wait)
        wait = passwords.account_wait(user)
        if wait:
            return _too_many(wait)
        if not verify_password(user.password_hash, current):
            attempt.spend()
            if user.password_hash != UNUSABLE_PASSWORD_HASH:
                passwords.register_failure(db, user)
            logger.warning("[AUTH] account %s: change of password refused, the current one is wrong",
                           user.id)
            return jsonify({"error": "current_password_wrong"}), 403
    refused = _refused_password(new, user)
    if refused is not None:
        passwords.register_success(db, user)
        return refused
    # Hashed before anything is written (UCD-615 Stage 1).
    digest = hash_password(new)
    passwords.register_success(db, user)
    passwords.set_password(db, user, digest, "password_changed", by=user)
    db.commit()
    stamp_sign_in(user, keep_csrf=True)
    logger.info("[AUTH] account %s changed its password", user.id)
    return jsonify({"success": True}), 200


@auth_bp.route("/csrf", methods=["GET"])
def csrf():
    """The session's token, sent back in X-CSRF-Token by every request that
    changes something (lab/auth_service.py, `enforce_session_csrf`).

    Answered from the signed cookie alone, and open to the sign-in gate
    (lab/sign_in_gate.py): every sign-in stamps the token (`login_user`,
    `login_place`, `stamp_settings_sign_in`), and the route hands back what
    the cookie holds. It opened the lab database before (UCD-615 Stage 1,
    2026-12-01), and a place signed in a minute earlier got 401 whenever the
    file did not answer, and with it every change it tried. A token is no
    sign-in: each route that changes something checks the sign-in itself.
    401 where the cookie holds no sign-in."""
    signed_in = ("user_id" in session or "place_id" in session
                 or session.get("settings_authenticated"))
    if not signed_in:
        return jsonify({"error": "Authentication required"}), 401
    return _no_store(jsonify({"csrf_token": csrf_token()})), 200


def _no_store(response):
    response.headers["Cache-Control"] = "no-store"
    return response


@auth_bp.route("/logout", methods=["POST"])
def logout():
    logout_user()
    return jsonify({"success": True}), 200


@auth_bp.route("/me", methods=["GET"])
def me():
    """Current identity plus the session's active course_id (Entscheid 1/2).

    For a participant this is their fixed course binding; for a leader or an
    admin it is the course chosen in the sign-in field of the header
    (POST /active-course), or null for their own use.

    A device asks here whether the sign-in of its place still holds
    (stores/labAuth.ts, `checkPlaceSession`). Where the check of this
    request's place session failed, the answer carries `unverified`: its
    null user ends nothing, and the session stays for the next request.
    Where the place's course is closed now, the answer carries
    `course_closed` (UCD-615 Stage 3, 2026-12-02): the session stays, and the
    place is signed in again as soon as the course opens.

    Signed in is what the gate lets through (lab/sign_in_gate.py): an account
    with a password that has not agreed to the conditions with this sign-in
    answers here as no one. Where the sign-in could not be read at all (the
    lab database refused), the answer carries `unverified` as well.
    """
    user = signed_in_user()
    if user is None:
        body = {"user": None, "course_id": None, "course": None, "place": None}
        if sign_in_unreadable() or place_session_unverified():
            body["unverified"] = True
        elif place_session_closed():
            body["course_closed"] = True
        return jsonify(body), 200
    return jsonify(_identity(user)), 200


def _identity(user: User) -> dict:
    """What /me answers for a signed-in session. `course` is the active
    course's id and name, which the sign-in field of the header shows, and its
    profile of Together; null where no course is active, or where the course
    under the session's id is not the one it entered (the safety level then
    holds the strictest)."""
    cid = current_course_id()
    snap = runtime_state.current()
    course = None
    if cid is not None:
        found = snap.course(cid)
        if found is not None and is_session_course(found):
            course = {
                "id": found.id,
                "name": found.name,
                "together_profile": getattr(found, "together_profile", "workshop") or "workshop",
            }
    body = {
        "user": user.to_public(),
        "course_id": cid,
        "course": course,
        "place": current_place_number(),
        # The form of the visible AI sign that holds for what is made now.
        "ai_sign": snap.ai_sign(user.id, course["id"] if course else None),
        # What the band under a printed picture says, null for no band.
        "print_band": snap.print_band(user.id, course["id"] if course else None),
        # How far the Flow's model chip goes.
        "output_limits": snap.output_limits(user.id, course["id"] if course else None),
    }
    # The settings of the course leader area show when the account agreed to
    # which version of the conditions; a place agrees to none.
    if terms.needs_terms(user):
        agreed = snap.latest_terms.get(user.id)
        body["terms"] = agreed.to_public() if agreed is not None else None
    # The settings of the course leader area (components/LeaderSettings.vue):
    # the account's own form of the sign, which an admin at work in somebody
    # else's course does not see above; and when a course leader's password
    # was last set, null for one from before 2026-11-20, with the length a
    # new one needs.
    if user.role in (Role.educator, Role.admin):
        body["own_ai_sign"] = snap.ai_sign(user.id, None)
        body["own_print_band"] = snap.print_band(user.id, None)
        body["own_output_limits"] = snap.output_limits(user.id, None)
    if user.role == Role.educator:
        body["password"] = {"changed_at": iso_utc(user.credential_changed_at),
                            "minimum": password_policy.MIN_LENGTH}
    return body


@auth_bp.route("/active-course", methods=["POST"])
def choose_course():
    """The course a leader or an admin works in (2026-11-14), chosen in the
    sign-in field of the header; null is the account's own use ("Eigene
    Nutzung", decided 2026-10-31).

    Body: {course_id: int | null}. 401 without a sign-in. 403 for a place,
    whose course is the one its code entered, and for a course id the
    account leads no course under (`is_course_educator`; an admin passes),
    whether or not a course has it: the answer tells nobody which ids exist.
    404 where no course has the id, for an admin, and for an id no course
    can have. 400 where the body names no course_id or one that is no whole
    number. The answer is that of /me.
    """
    user = current_user()
    if user is None:
        return jsonify({"error": "Authentication required"}), 401
    if user.role == Role.participant:
        return jsonify({"error": "Forbidden"}), 403
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or "course_id" not in data:
        return jsonify({"error": "course_id required"}), 400
    raw = data["course_id"]
    if raw is None:
        set_active_course(None)
        logger.info("[AUTH] account %s works in its own use", user.id)
        return jsonify(_identity(user)), 200
    if isinstance(raw, bool) or not isinstance(raw, int):
        return jsonify({"error": "course_id must be a whole number or null"}), 400
    if not 0 < raw <= MAX_ROW_ID:
        return jsonify({"error": "Not found"}), 404
    if not is_course_educator(user, raw):
        return jsonify({"error": "Forbidden"}), 403
    course = runtime_state.current().course(raw)
    if course is None:
        return jsonify({"error": "Not found"}), 404
    set_active_course(course)
    logger.info("[AUTH] account %s works in course %s", user.id, course.id)
    return jsonify(_identity(user)), 200


@auth_bp.route("/ai-sign", methods=["POST"])
def choose_ai_sign():
    """How what this account and its courses make carries the visible sign and
    the spoken announcement of the AI-origin disclosure (services/ai_sign).

    Body: {form: "chip" | "band" | null}; null switches it off. 401 without a
    sign-in, 403 for a place, 400 for any other form. The answer is that of
    /me.
    """
    user = current_user()
    if user is None:
        return jsonify({"error": "Authentication required"}), 401
    if user.role == Role.participant:
        return jsonify({"error": "Forbidden"}), 403
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or "form" not in data:
        return jsonify({"error": "form required"}), 400
    form = data["form"]
    if form is not None and form not in FORMS:
        return jsonify({"error": f"form must be null or one of {list(FORMS)}"}), 400
    db = SessionLocal()
    db.get(User, user.id).ai_sign = form or ""
    db.commit()
    logger.info("[AUTH] account %s: AI sign %s", user.id, form or "off")
    return jsonify(_identity(user)), 200


@auth_bp.route("/print-band", methods=["POST"])
def choose_print_band():
    """What the band under a printed picture says, for this account and its
    courses (lab/print_band.py).

    Body: {parts: [names of PARTS] | null}; null switches the band off, an
    empty list leaves it without a part of the record. 401 without a sign-in,
    403 for a place, 400 for anything else. The answer is that of /me.
    """
    user = current_user()
    if user is None:
        return jsonify({"error": "Authentication required"}), 401
    if user.role == Role.participant:
        return jsonify({"error": "Forbidden"}), 403
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or "parts" not in data:
        return jsonify({"error": "parts required"}), 400
    parts = data["parts"]
    if parts is not None and not (
            isinstance(parts, list) and all(part in print_band.PARTS for part in parts)):
        return jsonify({"error": f"parts must be null or a list out of {list(print_band.PARTS)}"}), 400
    db = SessionLocal()
    db.get(User, user.id).print_band = print_band.stored_as(parts)
    db.commit()
    logger.info("[AUTH] account %s: print band %s", user.id, "off" if parts is None else parts)
    return jsonify(_identity(user)), 200


@auth_bp.route("/output-limits", methods=["POST"])
def choose_output_limits():
    """How far the Flow's model chip goes, for this account and its courses
    (lab/output_limits.py).

    Body: {limits: {image, video, seconds}}, all three: the largest size of a
    picture (IMAGE_SIZES) and of a video (VIDEO_SIZES), and whether the length
    of a video or sound may be chosen. 401 without a sign-in, 403 for a place,
    400 for anything else. The answer is that of /me.
    """
    user = current_user()
    if user is None:
        return jsonify({"error": "Authentication required"}), 401
    if user.role == Role.participant:
        return jsonify({"error": "Forbidden"}), 403
    data = request.get_json(silent=True)
    limits = data.get("limits") if isinstance(data, dict) else None
    if not output_limits.is_limits(limits):
        return jsonify({"error": "limits must name image, one of "
                                 f"{list(output_limits.IMAGE_SIZES)}, video, one of "
                                 f"{list(output_limits.VIDEO_SIZES)}, and seconds, true or false"}), 400
    db = SessionLocal()
    db.get(User, user.id).output_limits = output_limits.stored_as(limits)
    db.commit()
    logger.info("[AUTH] account %s: output limits %s", user.id, limits)
    return jsonify(_identity(user)), 200
