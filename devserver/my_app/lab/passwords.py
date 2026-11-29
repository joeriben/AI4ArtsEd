"""
The life of an account's password (2026-11-20): the link with which an
account sets one of its own, the record of every event, and the count of
failed attempts. The rules a new password meets are in
lab/password_policy.py; hashing and the session are in lab/auth_service.py.

Nobody but the account knows its password. The admin makes an account
without one and hands on a link (routes/admin_users_routes.py); with it the
course leader sets the password (routes/auth_routes.py). The same holds for
an account whose password is to be replaced: a new link takes the old
password at once, and every session of the account ends. A password the
admin chose before this day (`User.password_must_change`) signs in once more,
to a link on the same device.

The figures are those of NIST SP 800-63B-4 (August 2025):
- LINK_LIFETIME, 24 hours: an issued recovery code is valid for at most 24
  hours when it is sent to an email address (4.2.1.2). It is the lifetime of
  a new invitation for an account that has had a password. The platform
  sends no mail; the admin copies the invitation text with the link and
  sends it on, by email (the page says so), and the recovery through the
  admin is the application-specific method whose risk analysis
  docs/DEVELOPMENT_DECISIONS.md records (2026-11-20).
- INVITATION_LIFETIME, 7 days: the invitation of an account that never had
  a password (see `ever_had_password`). The norm gives a confirmation code
  sent to an email address 24 hours as well (SP 800-63A-4); the seven days are a
  deviation the project lead decided on 2026-11-21, who called one day
  unrealistic for course leaders (docs/DEVELOPMENT_DECISIONS.md). The 24
  hours of the norm bound the time in which somebody other than the course
  leader can use a link that reaches them with the mail (a mistyped address,
  a forwarded or shared mailbox); the seven days lengthen that time.
- SIGN_IN_LINK_LIFETIME, 10 minutes: the link the sign-in makes for a
  password the admin chose, or one the rules refuse by now (3.1.1.2: a
  change is forced on evidence of compromise). It is opened on the same
  device at once; ten minutes is the shortest lifetime the norm gives an
  issued code (4.2.1.2, by text message or voice).
- MAX_FAILED_ATTEMPTS, 100: consecutive failed attempts with one
  authenticator of one account, after which it is disabled and has to be
  bound anew (3.2.2). Here that takes the password; a new link of the admin
  (for a course leader) or scripts/set_admin_account.py (for the admin
  account) binds a new one. The settings password counts its own failures
  (models.SettingsPasswordState). A success sets the count back to zero.
- From WAITS_FROM failures in a row on, each next attempt waits, from
  FIRST_WAIT doubling up to LONGEST_WAIT (3.2.2 names waits from 30 seconds
  to an hour among the means that keep an attacker from locking the
  account's holder out): the hundredth failure takes days instead of
  minutes, from any number of addresses.
- A token has 256 bits from `secrets` (an approved random bit generator;
  4.2.1.2 asks for at least six decimal digits). Only its SHA-256 is kept.
  A token no link carries costs the address an attempt
  (routes/auth_routes.py), as a wrong password does (4.2.1.2: the
  verification of recovery codes is throttled as in 3.2.2).

Location: devserver/my_app/lab/passwords.py
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import logging
import math
import secrets
from typing import Optional, Tuple

from sqlalchemy import update

from .models import PasswordEvent, PasswordLink, Role, SettingsPasswordState, User

logger = logging.getLogger(__name__)

LINK_LIFETIME = _dt.timedelta(hours=24)
INVITATION_LIFETIME = _dt.timedelta(days=7)
SIGN_IN_LINK_LIFETIME = _dt.timedelta(minutes=10)
MAX_FAILED_ATTEMPTS = 100
WAITS_FROM = 10
FIRST_WAIT = 30
LONGEST_WAIT = 3600

PURPOSE_ADMIN = "admin"
PURPOSE_SIGN_IN = "sign_in"
_LIFETIMES = {PURPOSE_ADMIN: LINK_LIFETIME, PURPOSE_SIGN_IN: SIGN_IN_LINK_LIFETIME}

# The events of the record that bind no password of the account and take
# none (`ever_had_password`): a link issued or closed, and the events of the
# settings password, which the record keeps under the first admin account
# (models.py, PasswordEvent). Every other kind counts as a password the
# account had, so a kind added later shortens a link rather than
# lengthening it.
_NOT_BINDING = ("link_issued", "links_closed",
                "settings_password_set_by_command", "settings_password_disabled")
# The events that set the account's password; the last one says how
# (`password_state`).
_SETTING = ("password_set", "password_changed", "password_set_by_command")

# A token from `issue_link` is 43 characters; anything far longer is no token.
_LONGEST_TOKEN = 128


def _now() -> _dt.datetime:
    return _dt.datetime.now(_dt.timezone.utc)


def _aware(moment: Optional[_dt.datetime]) -> Optional[_dt.datetime]:
    from .place_codes import as_aware_utc
    return as_aware_utc(moment)


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def record(db, user: User, kind: str, by: Optional[User] = None) -> None:
    """One event in the record of the account's password. Committed by the
    caller."""
    db.add(PasswordEvent(user_id=user.id, kind=kind, at=_now(),
                         by_user_id=by.id if by is not None else None))


def set_password(db, user: User, plain: str, kind: str, by: Optional[User] = None) -> None:
    """Give the account the password `plain`, which has passed
    password_policy.refusal. Every session of the account ends with the
    moment that moves (auth_service.credential_stamp); the caller re-stamps
    the session that made the change, where there is one. Committed by the
    caller."""
    from .auth_service import hash_password
    user.password_hash = hash_password(plain)
    user.credential_changed_at = _now()
    user.password_must_change = False
    user.failed_password_attempts = 0
    user.failed_password_at = None
    record(db, user, kind, by)


def take_password(db, user: User, kind: str, by: Optional[User] = None) -> None:
    """Take the account's password: it signs in nowhere until a new one is
    bound, and every session of the account ends. Committed by the caller."""
    from .auth_service import UNUSABLE_PASSWORD_HASH
    user.password_hash = UNUSABLE_PASSWORD_HASH
    user.credential_changed_at = _now()
    user.password_must_change = False
    user.failed_password_attempts = 0
    user.failed_password_at = None
    record(db, user, kind, by)


def register_failure(db, user: User) -> bool:
    """Count one failed attempt with the account's password, and take the
    password at MAX_FAILED_ATTEMPTS. True when it was taken. Commits: the
    count holds whatever the request does next."""
    db.execute(
        update(User).where(User.id == user.id)
        .values(failed_password_attempts=User.failed_password_attempts + 1,
                failed_password_at=_now())
        .execution_options(synchronize_session=False)
    )
    db.commit()
    db.refresh(user)
    if user.failed_password_attempts < MAX_FAILED_ATTEMPTS:
        return False
    take_password(db, user, "password_disabled")
    db.commit()
    logger.warning("[PASSWORD] account %s: %d failed attempts in a row, the password is taken; "
                   "a new link of the admin binds a new one", user.id, MAX_FAILED_ATTEMPTS)
    return True


def is_disabled(db, user: User) -> bool:
    """Whether the account's password was taken after MAX_FAILED_ATTEMPTS and
    nothing has been bound since: the last event of its record is
    `password_disabled`."""
    last = (db.query(PasswordEvent).filter(PasswordEvent.user_id == user.id)
            .order_by(PasswordEvent.at.desc(), PasswordEvent.id.desc()).first())
    return last is not None and last.kind == "password_disabled"


def register_success(db, user: User) -> None:
    """A right password sets the count back to zero. Commits where it
    changes anything."""
    if user.failed_password_attempts or user.failed_password_at is not None:
        user.failed_password_attempts = 0
        user.failed_password_at = None
        db.commit()


def wait_after(failures: int, last_at: Optional[_dt.datetime],
               now: Optional[_dt.datetime] = None) -> int:
    """The seconds the next attempt still waits after `failures` failed
    attempts in a row, the last at `last_at`: none below WAITS_FROM, then
    FIRST_WAIT, doubling with every further failure, LONGEST_WAIT at most."""
    last_at = _aware(last_at)
    if failures < WAITS_FROM or last_at is None:
        return 0
    wait = min(FIRST_WAIT * 2 ** min(failures - WAITS_FROM, 16), LONGEST_WAIT)
    left = wait - ((now or _now()) - last_at).total_seconds()
    return max(0, math.ceil(left))


def account_wait(user: User) -> int:
    """The seconds before the account's password may be tried again
    (`wait_after`). An attempt in the wait is refused unchecked and costs
    nothing."""
    return wait_after(user.failed_password_attempts, user.failed_password_at)


def close_links(db, user: User, kind: str = "links_closed", by: Optional[User] = None) -> int:
    """End every link of the account that is still open, recorded where
    there was one. Returns how many. Committed by the caller."""
    now = _now()
    links = db.query(PasswordLink).filter(
        PasswordLink.user_id == user.id,
        PasswordLink.used_at.is_(None),
        PasswordLink.replaced_at.is_(None)).all()
    for link in links:
        link.replaced_at = now
    if links:
        record(db, user, kind, by)
    return len(links)


# ---------------------------------------------------------------------------
# The settings password (routes/settings_routes.py)
# ---------------------------------------------------------------------------
def settings_state(db, stamp: Optional[str]) -> SettingsPasswordState:
    """The row of the settings password, made where missing. A row disabled
    for another stamp than `stamp` (the password the file holds now) belongs
    to a password set anew since: it starts over. Committed here."""
    from sqlalchemy.exc import IntegrityError
    row = db.get(SettingsPasswordState, 1)
    if row is None:
        db.add(SettingsPasswordState(id=1, failed_attempts=0))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
        row = db.get(SettingsPasswordState, 1)
    if row.disabled_stamp is not None and row.disabled_stamp != stamp:
        row.disabled_stamp = None
        row.failed_attempts = 0
        row.failed_at = None
        db.commit()
    return row


def settings_disabled(db, stamp: Optional[str]) -> bool:
    """Whether the settings password the file holds now was disabled after
    MAX_FAILED_ATTEMPTS failed attempts in a row."""
    return stamp is not None and settings_state(db, stamp).disabled_stamp == stamp


def settings_wait(db, stamp: Optional[str]) -> int:
    row = settings_state(db, stamp)
    return wait_after(row.failed_attempts, row.failed_at)


def register_settings_failure(db, stamp: Optional[str], admin: Optional[User]) -> bool:
    """Count one failed attempt with the settings password, and disable it
    at MAX_FAILED_ATTEMPTS. True when it was disabled. Commits."""
    row = settings_state(db, stamp)
    db.execute(
        update(SettingsPasswordState).where(SettingsPasswordState.id == row.id)
        .values(failed_attempts=SettingsPasswordState.failed_attempts + 1, failed_at=_now())
        .execution_options(synchronize_session=False)
    )
    db.commit()
    db.refresh(row)
    if row.failed_attempts < MAX_FAILED_ATTEMPTS or stamp is None:
        return False
    row.disabled_stamp = stamp
    if admin is not None:
        record(db, admin, "settings_password_disabled")
    db.commit()
    logger.warning("[PASSWORD] settings password: %d failed attempts in a row, it is disabled; "
                   "scripts/set_admin_account.py sets a new one", MAX_FAILED_ATTEMPTS)
    return True


def register_settings_success(db, stamp: Optional[str]) -> None:
    row = settings_state(db, stamp)
    if row.failed_attempts or row.failed_at is not None:
        row.failed_attempts = 0
        row.failed_at = None
        db.commit()


def ever_had_password(db, user: User) -> bool:
    """Whether a password was ever bound to the account: it holds one now,
    or its record names an event of its own password other than a link
    issued or closed (a password set, changed, taken, disabled). Flushes the
    session, so an event added in the same request counts."""
    from .auth_service import UNUSABLE_PASSWORD_HASH
    if user.password_hash != UNUSABLE_PASSWORD_HASH:
        return True
    db.flush()
    return db.query(
        db.query(PasswordEvent).filter(
            PasswordEvent.user_id == user.id,
            PasswordEvent.kind.notin_(_NOT_BINDING),
        ).exists()
    ).scalar()


def link_lifetime(db, user: User, purpose: str) -> _dt.timedelta:
    """How long a new link of `purpose` for the account is valid: the
    admin's invitation of an account that never had a password
    INVITATION_LIFETIME, any other link of the admin LINK_LIFETIME, the
    link of the sign-in SIGN_IN_LINK_LIFETIME."""
    if purpose == PURPOSE_ADMIN and not ever_had_password(db, user):
        return INVITATION_LIFETIME
    return _LIFETIMES[purpose]


def hold_account(db, user: User) -> None:
    """Take the database's write lock before a decision about the account's
    password. The statement changes no row; SQLite takes the lock for every
    UPDATE and keeps it to the commit or rollback, and the reads after it
    see what other requests committed before. A password set with a link, a
    role changed or an account deactivated in the same moment lands either
    before those reads or after this commit (lab/db.py: WAL, busy_timeout).
    Ended by the caller's commit or rollback."""
    db.execute(update(PasswordLink)
               .where(PasswordLink.user_id == user.id, PasswordLink.id < 0)
               .values(replaced_at=PasswordLink.replaced_at))


def issue_link(db, user: User, purpose: str, by: Optional[User] = None) -> Tuple[str, PasswordLink]:
    """A new link for the account, valid for `link_lifetime`. Every link of
    the account that is still open is replaced. Returns the token, which
    stands nowhere else, and the row. Committed by the caller."""
    lifetime = link_lifetime(db, user, purpose)
    now = _now()
    for link in db.query(PasswordLink).filter(
            PasswordLink.user_id == user.id,
            PasswordLink.used_at.is_(None),
            PasswordLink.replaced_at.is_(None)).all():
        link.replaced_at = now
    token = secrets.token_urlsafe(32)
    link = PasswordLink(
        user_id=user.id, token_hash=_token_hash(token), purpose=purpose,
        created_at=now, expires_at=now + lifetime,
        created_by=by.id if by is not None else None,
    )
    db.add(link)
    record(db, user, "link_issued", by)
    return token, link


def find_link(db, token) -> Optional[PasswordLink]:
    if not isinstance(token, str) or not token or len(token) > _LONGEST_TOKEN:
        return None
    return db.query(PasswordLink).filter(PasswordLink.token_hash == _token_hash(token)).first()


def link_state(link: PasswordLink, now: Optional[_dt.datetime] = None) -> Tuple[str, Optional[_dt.datetime]]:
    """What the link is now, and since or until when: ("used", when),
    ("replaced", when), ("expired", when) or ("open", until)."""
    now = now or _now()
    if link.used_at is not None:
        return "used", _aware(link.used_at)
    if link.replaced_at is not None:
        return "replaced", _aware(link.replaced_at)
    expires = _aware(link.expires_at)
    if expires is None or expires <= now:
        return "expired", expires
    return "open", expires


def claim_link(db, link: PasswordLink) -> bool:
    """Mark the link used, if it is open at this moment. False where another
    request used it first, or it ended meanwhile. Committed by the caller."""
    now = _now()
    # The database decides, in one statement: SQLite hands back a naive
    # datetime, which Python cannot weigh against an aware one, so nothing
    # of this is evaluated on the objects in the session.
    claimed = db.execute(
        update(PasswordLink)
        .where(PasswordLink.id == link.id,
               PasswordLink.used_at.is_(None),
               PasswordLink.replaced_at.is_(None),
               PasswordLink.expires_at > now)
        .values(used_at=now)
        .execution_options(synchronize_session=False)
    ).rowcount
    db.expire(link)
    return claimed == 1


def password_state(db, user: User) -> dict:
    """The state of the account's password for the admin's list
    (components/MemberManagementTab.vue): `state` and, where it has one, the
    moment `at`.
    - chosen: the admin chose it before 2026-11-20; the next sign-in leads to
      a link.
    - accepted: the account set its password with the admin's invitation,
      at `at`, and has not changed it since.
    - set: the account has a password of its own, set or changed at `at`.
    - link_open: no password; a link is open until `at`.
    - link_expired: no password; the last link ended at `at` unused.
    - disabled: taken after MAX_FAILED_ATTEMPTS failed attempts at `at`.
    - none: no password and no link.
    """
    from .auth_service import UNUSABLE_PASSWORD_HASH
    from .place_codes import iso_utc
    if user.password_must_change and user.password_hash != UNUSABLE_PASSWORD_HASH:
        return {"state": "chosen", "at": None}
    if user.password_hash != UNUSABLE_PASSWORD_HASH:
        at = iso_utc(user.credential_changed_at)
        setting = (db.query(PasswordEvent)
                   .filter(PasswordEvent.user_id == user.id, PasswordEvent.kind.in_(_SETTING))
                   .order_by(PasswordEvent.at.desc(), PasswordEvent.id.desc()).first())
        if setting is not None and setting.kind == "password_set":
            used = (db.query(PasswordLink)
                    .filter(PasswordLink.user_id == user.id, PasswordLink.used_at.isnot(None))
                    .order_by(PasswordLink.used_at.desc(), PasswordLink.id.desc()).first())
            if used is not None and used.purpose == PURPOSE_ADMIN:
                return {"state": "accepted", "at": at}
        return {"state": "set", "at": at}
    last_event = (db.query(PasswordEvent).filter(PasswordEvent.user_id == user.id)
                  .order_by(PasswordEvent.at.desc(), PasswordEvent.id.desc()).first())
    link = (db.query(PasswordLink)
            .filter(PasswordLink.user_id == user.id, PasswordLink.purpose == PURPOSE_ADMIN)
            .order_by(PasswordLink.created_at.desc(), PasswordLink.id.desc()).first())
    if last_event is not None and last_event.kind == "password_disabled":
        return {"state": "disabled", "at": iso_utc(last_event.at)}
    if link is not None:
        state, at = link_state(link)
        if state == "open":
            return {"state": "link_open", "at": iso_utc(at)}
        if state == "expired":
            return {"state": "link_expired", "at": iso_utc(at)}
    return {"state": "none", "at": None}


def holds_own_password(user: User) -> bool:
    """Whether the account signs in with a password that is its own: a course
    leader's or an admin's, set and not chosen by the admin."""
    from .auth_service import UNUSABLE_PASSWORD_HASH
    return (user.role in (Role.educator, Role.admin)
            and user.password_hash != UNUSABLE_PASSWORD_HASH
            and not user.password_must_change)
