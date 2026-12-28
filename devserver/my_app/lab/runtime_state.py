"""
The lab database as every request reads it: one immutable snapshot in memory
(UCD-615 Stage 1, 2026-12-01).

Why: every request of a place asked lab.db whether its sign-in still held,
which course it worked in, at which safety level, with which perspectives and
adapters. A request that streams (a generation, a chat answer) kept that
connection to its end, and a class of 25 places held the file open 25 times
over; when the file was locked or the process out of handles, the sign-in of
every place failed with it (docs/reports/2026-12-01_UCD-615_*). What a
request READS is small and changes rarely: the accounts of the admins and
course leaders, the courses with their leaders, dates and places, the
perspectives in their palettes, the adapters. It is held here, and the
requests read it without opening the file.

The snapshot:

- is read in one transaction over a Core connection (`_load`), so it shows
  the file as of one commit, and holds no ORM object: its records are frozen
  dataclasses built from the tables' own columns (`_record`), which borrow
  the methods the readers use from the models (`to_public`, `to_dict`,
  `login_identifier`). A record is never written to; a reader that hands
  a JSON value of one on (`context_text`, `parameters`) copies it first.
- leaves out what no reader needs and nobody should hold in memory: the
  password hashes of the accounts and the readable codes of the places.
- is read anew after every commit of a session of this process that wrote
  something (`_note_write`, `_after_commit`), on the thread that committed, so
  the request that changed something reads its own change. A sign-in reads it
  anew as well (routes/auth_routes.py): an account set by
  scripts/set_admin_account.py, which writes from another process, is then
  known. Other changes from outside this process show at the next commit in
  it.
- is read anew where the tables were made or dropped (`Base.metadata`
  `after_create` / `after_drop`) and where `my_app.lab.db.engine` names
  another file than the snapshot was read from.
- is never lost to a failing file. Where a reading fails (the file locked
  past its busy timeout, the process out of handles), the last snapshot stays
  and is marked stale; a later read tries again, at most once in
  `RETRY_S`, on one thread at a time. Only where no snapshot was ever read
  does `current()` raise (`SnapshotUnavailable`), which the readers already
  answer as a database they cannot read.
"""
from __future__ import annotations

import dataclasses
import datetime as _dt
import logging
import threading
import time
from types import MappingProxyType
from typing import Any, Dict, FrozenSet, List, Mapping, Optional, Tuple

from sqlalchemy import event, select
from sqlalchemy.orm import Session

from . import models as M

logger = logging.getLogger(__name__)

# How often a stale snapshot is read again, at most.
RETRY_S = 1.0


class SnapshotUnavailable(RuntimeError):
    """No snapshot of the lab database could be read since the process
    started."""


# ---------------------------------------------------------------------------
# Records
# ---------------------------------------------------------------------------

def _record(model, *, leave_out: Tuple[str, ...] = (), borrow: Tuple[str, ...] = ()):
    """A frozen record class with the columns of `model`'s table, less
    `leave_out`, and the methods and properties named in `borrow` taken from
    the model itself, so that a record answers them as a row does."""
    names = [c.key for c in model.__table__.columns if c.key not in leave_out]
    namespace = {name: model.__dict__[name] for name in borrow}
    return dataclasses.make_dataclass(
        f"{model.__name__}Record", names, frozen=True, namespace=namespace)


AccountRecord = _record(M.User, leave_out=("password_hash",),
                        borrow=("login_identifier", "to_public", "to_dict"))
TermsRecord = _record(M.TermsAcceptance, borrow=("to_public",))
SettingsRecord = _record(M.SettingsPasswordState)
CourseRecord = _record(M.Course)
CourseDateRecord = _record(M.CourseDate)
PlaceRecord = _record(M.CourseMembership, leave_out=("code",))
PromptRecord = _record(M.InterceptionPrompt)
PaletteRecord = _record(M.CoursePaletteItem)
LoraRecord = _record(M.LoraAdapter, borrow=("to_dict",))

_TABLES = (
    ("accounts", M.User, AccountRecord),
    ("terms", M.TermsAcceptance, TermsRecord),
    ("settings", M.SettingsPasswordState, SettingsRecord),
    ("courses", M.Course, CourseRecord),
    ("educators", M.CourseEducator, None),
    ("dates", M.CourseDate, CourseDateRecord),
    ("places", M.CourseMembership, PlaceRecord),
    ("prompts", M.InterceptionPrompt, PromptRecord),
    ("palette", M.CoursePaletteItem, PaletteRecord),
    ("lora", M.LoraAdapter, LoraRecord),
)


def _frozen(mapping: Dict) -> Mapping:
    return MappingProxyType(mapping)


@dataclasses.dataclass(frozen=True)
class Snapshot:
    """The lab database as of one commit. Every mapping is read-only."""
    source: Tuple[int, str]
    read_at: float
    accounts: Mapping[int, Any]                         # id -> AccountRecord
    latest_terms: Mapping[int, Any]                     # account id -> its latest TermsRecord
    settings_state: Optional[Any]                       # SettingsRecord of row 1, or None
    courses: Mapping[int, Any]                          # id -> CourseRecord
    owners: Mapping[int, FrozenSet[int]]                # course id -> ids of its leaders
    led: Mapping[int, FrozenSet[int]]                   # account id -> ids of the courses it leads
    opened_dates: Mapping[int, Tuple[Any, ...]]         # course id -> its approved, opened dates
    places: Mapping[int, Any]                           # membership id -> PlaceRecord
    places_of_course: Mapping[int, Tuple[Any, ...]]     # course id -> its places, by number
    prompts: Mapping[int, Any]                          # id -> PromptRecord
    palette: Mapping[int, Tuple[Any, ...]]              # course id -> its items, by position
    lora: Tuple[Any, ...]                               # every adapter, by name

    # -- the questions the hot paths ask --------------------------------------

    def account(self, user_id) -> Optional[Any]:
        return self.accounts.get(user_id) if user_id is not None else None

    def course(self, course_id) -> Optional[Any]:
        return self.courses.get(course_id) if course_id is not None else None

    def place(self, place_id) -> Optional[Any]:
        return self.places.get(place_id) if place_id is not None else None

    def leads(self, user_id, course_id) -> bool:
        """Whether the account leads the course (an owner row of
        course_educators)."""
        return user_id in self.owners.get(course_id, frozenset())

    def ai_sign(self, account_id, course_id) -> Optional[str]:
        """The form of the visible AI sign ('chip' or 'band'), or None: in a
        course its leader's setting, without a course the account's own."""
        ids = self.owners.get(course_id, ()) if course_id is not None else (account_id,)
        forms = (getattr(self.account(i), "ai_sign", None) for i in ids)
        return next((form for form in forms if form), None)

    def print_band(self, account_id, course_id) -> Optional[list]:
        """The parts of the band under a printed picture (lab/print_band.py),
        or None where it is off: whose setting it is as for `ai_sign`, and
        every part where nobody holds one."""
        from .print_band import parts_of
        ids = self.owners.get(course_id, ()) if course_id is not None else (account_id,)
        holder = next((a for a in map(self.account, ids) if a is not None), None)
        return parts_of(getattr(holder, "print_band", None))

    def output_limits(self, account_id, course_id) -> dict:
        """How far the Flow's model chip goes (lab/output_limits.py): whose
        setting it is as for `print_band`, the default where nobody holds one."""
        from .output_limits import limits_of
        ids = self.owners.get(course_id, ()) if course_id is not None else (account_id,)
        holder = next((a for a in map(self.account, ids) if a is not None), None)
        return limits_of(getattr(holder, "output_limits", None))

    def access_open(self, course_id, *, now: Optional[_dt.datetime] = None) -> bool:
        """`place_codes.access_open`, from the snapshot: the course is not
        archived, and one of its approved dates runs now, by autostart or
        opened by its leader, and not closed during its time. Compared as the database compares, in naive
        UTC, on the clock of `place_codes`, which the login asks as well."""
        from .place_codes import _utcnow
        course = self.course(course_id)
        if course is None or course.archived:
            return False
        moment = (now or _utcnow()).astimezone(
            _dt.timezone.utc).replace(tzinfo=None)
        return any(_naive(d.starts_at) <= moment < _naive(d.ends_at)
                   for d in self.opened_dates.get(course_id, ()))

    def settings_disabled(self, stamp: Optional[str]) -> bool:
        """`passwords.settings_disabled`, from the snapshot: the settings
        password whose stamp is `stamp` was taken by failed attempts. The
        reset of a stale mark (`passwords.settings_state`) is written by the
        settings sign-in, not here."""
        state = self.settings_state
        return stamp is not None and state is not None and state.disabled_stamp == stamp

    def enabled_palette(self, course_id) -> Tuple[Any, ...]:
        return tuple(i for i in self.palette.get(course_id, ()) if i.enabled)

    def first_admin(self) -> Optional[Any]:
        """The account a session opened with the settings password acts as
        (auth_service.settings_admin): the admin with the lowest id."""
        admins = [a for a in self.accounts.values() if a.role == M.Role.admin]
        return min(admins, key=lambda a: a.id) if admins else None


def _naive(moment: _dt.datetime) -> _dt.datetime:
    if moment.tzinfo is None:
        return moment
    return moment.astimezone(_dt.timezone.utc).replace(tzinfo=None)


# ---------------------------------------------------------------------------
# Reading
# ---------------------------------------------------------------------------

def _engine():
    from . import db
    return db.engine


def _source_of(engine) -> Tuple[int, str]:
    return (id(engine), str(engine.url))


def _load(engine) -> Snapshot:
    """Read every table of `_TABLES` in one transaction. A table the file
    does not have yet reads as empty."""
    rows: Dict[str, List[Any]] = {}
    with engine.connect() as con:
        # One read transaction: every table as of the same commit. The
        # connection's close rolls it back.
        con.exec_driver_sql("BEGIN")
        present = {r[0] for r in con.exec_driver_sql(
            "SELECT name FROM sqlite_master WHERE type = 'table'")}
        for key, model, record in _TABLES:
            table = model.__table__
            if table.name not in present:
                rows[key] = []
                continue
            if record is None:
                rows[key] = list(con.execute(select(table)))
                continue
            fields = [f.name for f in dataclasses.fields(record)]
            rows[key] = [record(**dict(zip(fields, r)))
                         for r in con.execute(select(*[table.c[f] for f in fields]))]

    accounts = {a.id: a for a in rows["accounts"]}

    latest: Dict[int, Any] = {}
    for t in rows["terms"]:
        held = latest.get(t.user_id)
        if held is None or (_naive(t.accepted_at), t.id) > (_naive(held.accepted_at), held.id):
            latest[t.user_id] = t

    settings = next((s for s in rows["settings"] if s.id == 1), None)
    courses = {c.id: c for c in rows["courses"]}

    owners: Dict[int, set] = {}
    led: Dict[int, set] = {}
    for e in rows["educators"]:
        if e.role_in_course == M.CourseRole.owner:
            owners.setdefault(e.course_id, set()).add(e.user_id)
            led.setdefault(e.user_id, set()).add(e.course_id)

    opened: Dict[int, List[Any]] = {}
    for d in rows["dates"]:
        if (d.state == M.CourseDateState.approved and (d.autostart or d.started_at is not None)
                and d.ended_early_at is None):
            opened.setdefault(d.course_id, []).append(d)

    places = {p.id: p for p in rows["places"]}
    of_course: Dict[int, List[Any]] = {}
    for p in rows["places"]:
        of_course.setdefault(p.course_id, []).append(p)

    palette: Dict[int, List[Any]] = {}
    for item in rows["palette"]:
        palette.setdefault(item.course_id, []).append(item)

    return Snapshot(
        source=_source_of(engine),
        read_at=time.monotonic(),
        accounts=_frozen(accounts),
        latest_terms=_frozen(latest),
        settings_state=settings,
        courses=_frozen(courses),
        owners=_frozen({k: frozenset(v) for k, v in owners.items()}),
        led=_frozen({k: frozenset(v) for k, v in led.items()}),
        opened_dates=_frozen({k: tuple(v) for k, v in opened.items()}),
        places=_frozen(places),
        places_of_course=_frozen({
            k: tuple(sorted(v, key=lambda p: (p.place_number is None, p.place_number or 0, p.id)))
            for k, v in of_course.items()}),
        prompts=_frozen({p.id: p for p in rows["prompts"]}),
        palette=_frozen({k: tuple(sorted(v, key=lambda i: (i.position, i.id)))
                         for k, v in palette.items()}),
        lora=tuple(sorted(rows["lora"], key=lambda r: (r.name, r.id))),
    )


# ---------------------------------------------------------------------------
# The snapshot in force
# ---------------------------------------------------------------------------

_snapshot: Optional[Snapshot] = None
_stale = False
_last_try = 0.0
# One reading at a time; a reading that started after a commit has ended
# shows that commit, so a thread that waited for one may skip its own.
_reading = threading.Lock()
_read_started = 0.0


def reload(*, reason: str, after: Optional[float] = None) -> Optional[Snapshot]:
    """Read the snapshot anew and put it in force. Returns it, or None where
    the reading failed: the last snapshot then stays, marked stale. Raises
    nothing.

    `after` is the moment (time.monotonic) of the commit that asks for it;
    where a reading that started later has been put in force meanwhile, it
    shows the commit and is not repeated."""
    global _snapshot, _stale, _last_try, _read_started
    with _reading:
        if after is not None and _snapshot is not None and not _stale and _read_started > after:
            return _snapshot
        started = time.monotonic()
        _last_try = started
        engine = _engine()
        try:
            fresh = _load(engine)
        except Exception as e:
            _stale = True
            logger.warning("[LAB-STATE] the lab database could not be read (%s): %s; "
                           "the last snapshot stays", reason, e)
            return None
        _snapshot = fresh
        _stale = False
        _read_started = started
        return fresh


def mark_stale(reason: str) -> None:
    """The snapshot no longer shows the file; the next `current()` reads it
    anew."""
    global _stale
    _stale = True
    logger.debug("[LAB-STATE] snapshot marked stale: %s", reason)


def is_stale() -> bool:
    return _stale


def current() -> Snapshot:
    """The snapshot in force. Read anew where it is stale or was read from
    another file than `my_app.lab.db.engine` names now: by one thread, at
    most once in RETRY_S, while the others go on with the last one. Raises
    SnapshotUnavailable where none could be read since the start."""
    snap = _snapshot
    engine = _engine()
    same_file = snap is not None and snap.source == _source_of(engine)
    if same_file and not _stale:
        return snap
    if not same_file or time.monotonic() - _last_try >= RETRY_S:
        if not same_file:
            fresh = reload(reason="another lab database file")
        elif _reading.acquire(blocking=False):
            # Only the thread that finds the reading free tries; the rest
            # use the last snapshot in the meantime.
            _reading.release()
            fresh = reload(reason="stale snapshot")
        else:
            fresh = None
        if fresh is not None:
            return fresh
    snap = _snapshot
    if snap is not None and snap.source == _source_of(engine):
        return snap
    raise SnapshotUnavailable("no snapshot of the lab database could be read")


# ---------------------------------------------------------------------------
# What keeps it current
# ---------------------------------------------------------------------------

_WROTE = "_lab_state_wrote"


def _of_this_database(session) -> bool:
    bind = session.bind
    if bind is None:
        return False
    engine = getattr(bind, "engine", bind)
    return str(engine.url) == str(_engine().url)


def _note_write(session, *_args) -> None:
    session.info[_WROTE] = True


def _note_statement(state) -> None:
    if not state.is_select:
        state.session.info[_WROTE] = True


def _after_commit(session) -> None:
    if not session.info.pop(_WROTE, False):
        return
    try:
        if _of_this_database(session):
            reload(reason="commit", after=time.monotonic())
    except Exception:
        # A commit has happened; nothing here may undo the request that made it.
        logger.exception("[LAB-STATE] the snapshot was not read after a commit")
        mark_stale("commit")


def _after_rollback(session) -> None:
    session.info.pop(_WROTE, None)


def _tables_changed(_target, _connection, **_kw) -> None:
    mark_stale("tables made or dropped")


event.listen(Session, "after_flush", _note_write)
event.listen(Session, "do_orm_execute", _note_statement)
event.listen(Session, "after_commit", _after_commit)
event.listen(Session, "after_rollback", _after_rollback)
event.listen(M.Base.metadata, "after_create", _tables_changed)
event.listen(M.Base.metadata, "after_drop", _tables_changed)
