"""
ORM models for the Lab User/Course system (CANONICAL v2).

v2 model:
  - CoursePromptBinding is GONE (replaced by CoursePaletteItem).
  - Course.allowed_base_configs is GONE (replaced by explicit opt-in palette).
  - InterceptionPrompt.forked_from_preset + forked_from_prompt_id (fork provenance).
  - PromptVersion (non-destructive history of an educator's OWN edits).
  - CoursePaletteItem (per-course curated palette of presets + custom forks).

Places: a course admits
devices, each through a place — a number and a code
(CourseMembership.place_number / code / code_hash / code_issued_at) — during a date of
the course that the admin approved (CourseDate, 2026-11-21). The course key of BAUPLAN Entscheid 2
(Course.access_key_hash / access_key_expires_at) and the join code went with the
roster they served; lab/db.py drops their columns from an older file.

Preset interception styles (the JSON files in schemas/configs/interception/*.json)
are the Originale. They are NEVER mutated by any code path. "Editing a preset" is
done via SAVE AS = FORK into a course-owned InterceptionPrompt (forked_from_preset
set).

STYLE KEY FORMAT (identical backend<->frontend):
    "preset:<name>"      e.g. "preset:bauhaus"   -> a latent preset Original
    "custom:<prompt_id>" e.g. "custom:42"        -> a course-owned InterceptionPrompt
    A bare name with no prefix is treated as "preset:<name>" (backward compatibility).
"""
from __future__ import annotations

import datetime as _dt
import enum
from typing import Optional

from sqlalchemy import (
    Boolean, CheckConstraint, DateTime, Enum, ForeignKey, Index, Integer, String,
    Text, JSON, UniqueConstraint, func, text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base
from .output_limits import DEFAULT_STORED as OUTPUT_LIMITS_DEFAULT
from .print_band import ALL as PRINT_BAND_ALL


def _utcnow() -> _dt.datetime:
    return _dt.datetime.now(_dt.timezone.utc)


# ---------------------------------------------------------------------------
# style_key helpers — single source of truth for the "preset:" / "custom:" format
# ---------------------------------------------------------------------------
def make_preset_style_key(name: str) -> str:
    return f"preset:{name}"


def make_custom_style_key(prompt_id: int) -> str:
    return f"custom:{prompt_id}"


def parse_style_key(style_key: str) -> tuple[str, str]:
    """Return (source_type, value). A bare name is treated as a preset name.

    source_type is one of "preset" | "custom".
    For "preset" the value is the preset name; for "custom" it is the prompt id (str).
    """
    if not style_key:
        return "preset", ""
    if ":" in style_key:
        kind, value = style_key.split(":", 1)
        if kind in ("preset", "custom"):
            return kind, value
    # Backward compatibility: bare name == preset.
    return "preset", style_key


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------
class Role(str, enum.Enum):
    admin = "admin"
    educator = "educator"
    participant = "participant"


class CourseRole(str, enum.Enum):
    owner = "owner"


class MembershipStatus(str, enum.Enum):
    invited = "invited"
    active = "active"
    removed = "removed"


class CourseDateState(str, enum.Enum):
    """A date of a course: asked for by its leader, then approved or declined
    by the admin (CourseDate)."""
    requested = "requested"
    approved = "approved"
    declined = "declined"


class PaletteSourceType(str, enum.Enum):
    """A palette item points either at a latent PRESET Original or a course-owned
    CUSTOM fork/prompt. Mirrors the style_key prefixes exactly."""
    preset = "preset"
    custom = "custom"


# ---------------------------------------------------------------------------
# User
# ---------------------------------------------------------------------------
class User(Base):
    """One table for all roles (single-table, `role` discriminator).

    Educators are ADMIN-CREATED — there is no educator self-signup. Educators in
    turn create the places of their courses, which are no accounts
    (CourseMembership; UCD-615 Stage 1, 2026-12-01): no personal data on the
    platform, for devices are not persons. The participant role names the
    session of a place (auth_service.PlacePrincipal); an account row with it
    is left from before that day, and lab/db.py removes it at start.
    """
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    # email: only for educator/admin (adults). Unique where present.
    email: Mapped[Optional[str]] = mapped_column(String(255), unique=True, nullable=True)
    # username: an optional login name for educator/admin; a place has none.
    username: Mapped[Optional[str]] = mapped_column(String(120), unique=True, nullable=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[Role] = mapped_column(Enum(Role), nullable=False, default=Role.participant)
    display_name: Mapped[str] = mapped_column(String(120), default="")
    locale: Mapped[str] = mapped_column(String(8), default="de")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[_dt.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    # The password (lab/password_policy.py, NIST SP 800-63B-4): the moment it
    # last changed in any way. Set with a link, changed in the course leader area, set by
    # scripts/set_admin_account.py, taken by a new link of the admin or by too
    # many failed attempts. A session keeps this moment
    # (auth_service.credential_stamp) and ends when it moves.
    credential_changed_at: Mapped[Optional[_dt.datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True)
    # Failed password attempts in a row; at passwords.MAX_FAILED_ATTEMPTS
    # the password is taken (NIST SP 800-63B-4, 3.2.2).
    failed_password_attempts: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0"))
    # The moment of the last of those attempts: from passwords.WAITS_FROM on,
    # the next attempt waits (passwords.account_wait).
    failed_password_at: Mapped[Optional[_dt.datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True)
    # A password the admin chose and saw, as every course leader's password
    # was before 2026-11-20: it signs in once more, and only to a link with
    # which the account sets a password of its own (routes/auth_routes.py,
    # `login`). lab/db.py marks the course leaders of an older file.
    # The two columns stand in the order in which an older file receives
    # them (lab/db.py, `_ADDED_COLUMNS`, then `_mark_chosen_passwords`), and
    # with the default it gives them: a migrated file has the layout of a
    # fresh one (tests/test_lab_places_migration.py).
    password_must_change: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("0"))
    # The form in which what the account and its courses make carries the
    # visible sign and the spoken announcement of the AI-origin disclosure:
    # 'chip' in the picture or 'band' below it (services/ai_sign), empty for
    # none (2026-12-23, ARCHITECTURE PART 36, section 12). The
    # machine-readable marking does not depend on it.
    ai_sign: Mapped[str] = mapped_column(
        String(8), nullable=False, default="", server_default=text("''"))
    # What the band under a printed picture says (lab/print_band.py): the
    # names of its parts, or '-' for no band (2026-12-23).
    print_band: Mapped[str] = mapped_column(
        String(64), nullable=False, default=PRINT_BAND_ALL,
        server_default=text(f"'{PRINT_BAND_ALL}'"))
    # How far the Flow's model chip goes (lab/output_limits.py): the largest
    # picture and video, and whether a length may be chosen (2026-12-24).
    output_limits: Mapped[str] = mapped_column(
        String(32), nullable=False, default=OUTPUT_LIMITS_DEFAULT,
        server_default=text(f"'{OUTPUT_LIMITS_DEFAULT}'"))

    led_courses = relationship("CourseEducator", back_populates="user", cascade="all, delete-orphan")
    memberships = relationship("CourseMembership", back_populates="user", cascade="all, delete-orphan")
    prompts = relationship("InterceptionPrompt", back_populates="owner", cascade="all, delete-orphan")
    terms_acceptances = relationship(
        "TermsAcceptance", back_populates="user", cascade="all, delete-orphan",
        order_by="TermsAcceptance.accepted_at",
    )
    password_links = relationship(
        "PasswordLink", back_populates="user", cascade="all, delete-orphan",
        foreign_keys="PasswordLink.user_id",
    )
    password_events = relationship(
        "PasswordEvent", back_populates="user", cascade="all, delete-orphan",
        foreign_keys="PasswordEvent.user_id", order_by="PasswordEvent.at",
    )

    @property
    def login_identifier(self) -> str:
        return self.email or self.username or f"user#{self.id}"

    def to_public(self) -> dict:
        """Safe representation for the frontend (NO password hash, minimal PII)."""
        return {
            "id": self.id,
            "role": self.role.value,
            "display_name": self.display_name,
            "identifier": self.login_identifier,
            "locale": self.locale,
            "is_active": self.is_active,
        }

    def to_dict(self) -> dict:
        """Admin-facing representation (NO password hash). Used by /api/admin/users."""
        return {
            "id": self.id,
            "email": self.email,
            "username": self.username,
            "role": self.role.value,
            "display_name": self.display_name,
            "locale": self.locale,
            "is_active": self.is_active,
            "created_by": self.created_by,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class TermsAcceptance(Base):
    """One agreement of an account with a password to the conditions of use
    (2026-11-15, lab/terms.py): the version of the conditions, the moment, and
    the language the text stood in on the page. One row per agreement; an
    earlier one stays when the account agrees to a later version. The rows go
    with the account. A place agrees to nothing: the conditions are addressed
    to the course leader, who opens the course to its places."""
    __tablename__ = "terms_acceptances"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    version: Mapped[str] = mapped_column(String(16), nullable=False)
    language: Mapped[str] = mapped_column(String(16), nullable=False)
    accepted_at: Mapped[_dt.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    user = relationship("User", back_populates="terms_acceptances")

    def to_public(self) -> dict:
        from .place_codes import iso_utc
        return {
            "version": self.version,
            "language": self.language,
            "accepted_at": iso_utc(self.accepted_at),
        }


class PasswordLink(Base):
    """A link with which an account sets a password of its own (2026-11-20,
    routes/auth_routes.py). The admin makes one for a new course-leader
    account and for one whose password is to be replaced
    (routes/admin_users_routes.py); the sign-in makes one for an account whose
    password the admin chose (`User.password_must_change`). Only the SHA-256
    of its token is kept, so the link itself stands in the one answer that
    made it. It is used once, ends at `expires_at`, and a newer link of the
    same account replaces it (`replaced_at`)."""
    __tablename__ = "password_links"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    # "admin": made by the admin and sent on by the admin; "sign_in": made by
    # the sign-in with a password the admin chose, opened on the same device.
    purpose: Mapped[str] = mapped_column(String(16), nullable=False)
    created_at: Mapped[_dt.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    expires_at: Mapped[_dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[Optional[_dt.datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    replaced_at: Mapped[Optional[_dt.datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    user = relationship("User", back_populates="password_links", foreign_keys=[user_id])


class PasswordEvent(Base):
    """The record of an account's password: one row per event, with its
    moment and, where somebody else caused it, who (NIST SP 800-63B-4, 4.1:
    the date and time of the significant events in the life of an
    authenticator). `kind` is one of: link_issued, password_set (with a link),
    password_changed (in the course leader area), password_set_by_command
    (scripts/set_admin_account.py), password_taken (a new link of the admin),
    password_disabled (too many failed attempts), links_closed (the account
    was deactivated or changed its role while a link was open). The
    settings password, an authenticator of its own, writes its events into
    the record of the first admin account (auth_service.settings_admin):
    settings_password_set_by_command, settings_password_disabled. The rows
    go with the account."""
    __tablename__ = "password_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    at: Mapped[_dt.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    by_user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    user = relationship("User", back_populates="password_events", foreign_keys=[user_id])


class SettingsPasswordState(Base):
    """The failed attempts with the settings password, an authenticator of
    its own beside the password of the admin account (routes/settings_routes.py,
    `authenticate`; NIST SP 800-63B-4, 3.2.2). One row (id 1).

    `disabled_stamp` is the stamp (auth_service.settings_stamp) of the
    settings password that was disabled after passwords.MAX_FAILED_ATTEMPTS
    in a row: it opens nothing, and no session opened with it holds, until
    scripts/set_admin_account.py writes a new one, whose stamp differs."""
    __tablename__ = "settings_password_state"

    id: Mapped[int] = mapped_column(primary_key=True)
    failed_attempts: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0"))
    failed_at: Mapped[Optional[_dt.datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    disabled_stamp: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)


# ---------------------------------------------------------------------------
# Course (Kurs)
# ---------------------------------------------------------------------------
TOGETHER_PROFILE_WORKSHOP = "workshop"
TOGETHER_PROFILE_INQUIRY = "inquiry"
TOGETHER_PROFILE_INQUIRY_SWITCHABLE = "inquiry_switchable"
VALID_TOGETHER_PROFILES = (
    TOGETHER_PROFILE_WORKSHOP,
    TOGETHER_PROFILE_INQUIRY,
    TOGETHER_PROFILE_INQUIRY_SWITCHABLE,
)


class Course(Base):
    """A course. v2 REMOVES `allowed_base_configs`: which styles appear is now
    expressed PURELY by the explicit, opt-in CoursePaletteItem rows.

    A course runs EXCLUSIVELY (BAUPLAN Entscheid 2): a device enters it with the
    code of one of its places (CourseMembership), and only during one of its
    `dates` that the admin approved (CourseDate, lab/place_codes.py).
    """
    __tablename__ = "courses"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    safety_level: Mapped[str] = mapped_column(String(16), default="youth")  # kids|youth|installation
    # May the leader see the works of the course's places? On by default (project lead,
    # 2026-11-15: „das Häkchen lassen, aber default an“). Since 2026-11-22 it
    # decides whether the places' favourites appear under "All"
    # (services/favorites_scope.py).
    educator_can_view_participant_works: Mapped[bool] = mapped_column(Boolean, default=True)
    archived: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[_dt.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    # Together conversational role profile (2026-12-07, UCD-688): appended last
    # so fresh and ALTER-migrated SQLite tables keep identical column order.
    together_profile: Mapped[str] = mapped_column(
        String(24), nullable=False, default=TOGETHER_PROFILE_WORKSHOP,
        server_default=text("'workshop'"),
    )

    educators = relationship("CourseEducator", back_populates="course", cascade="all, delete-orphan")
    members = relationship("CourseMembership", back_populates="course", cascade="all, delete-orphan")
    dates = relationship(
        "CourseDate",
        back_populates="course",
        cascade="all, delete-orphan",
        order_by="CourseDate.starts_at",
    )
    palette = relationship(
        "CoursePaletteItem",
        back_populates="course",
        cascade="all, delete-orphan",
        order_by="CoursePaletteItem.position",
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "safety_level": self.safety_level,
            "together_profile": self.together_profile or TOGETHER_PROFILE_WORKSHOP,
            "educator_can_view_participant_works": self.educator_can_view_participant_works,
            "archived": self.archived,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class CourseEducator(Base):
    """Who leads a course: the account that made it. Only
    routes/courses_routes.py `create_course` writes a row; co-leaders were
    removed on 2026-11-21 (lab/db.py, `_drop_co_leaders`)."""
    __tablename__ = "course_educators"
    __table_args__ = (UniqueConstraint("course_id", "user_id", name="uq_course_educator"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    role_in_course: Mapped[CourseRole] = mapped_column(Enum(CourseRole), default=CourseRole.owner)

    course = relationship("Course", back_populates="educators")
    user = relationship("User", back_populates="led_courses")


class CourseDate(Base):
    """A date of a course, from `starts_at` to `ends_at` (2026-11-21).

    The leader asks for it, and the admin approves or declines it in the admin
    area, also a date the admin asks for (2026-11-22). The codes of the course's
    places enter it only during an approved date (lab/place_codes.py). A date
    that overlaps a date of another course is shown, never refused: the admin
    decides (lab/course_dates.py). Both moments are stored as UTC. An
    approved date opens the course at its start, or, with `autostart` off,
    when its leader opens it during the date (2026-11-23). Recurring dates
    are requested together and share `series_id`. A date the leader closed
    during its time keeps its time and opens nothing until the leader opens
    it again within it (`ended_early_at`, 2026-12-02).
    """
    __tablename__ = "course_dates"
    __table_args__ = (
        CheckConstraint("ends_at > starts_at", name="ck_course_date_order"),
        Index("ix_course_dates_course", "course_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), nullable=False)
    starts_at: Mapped[_dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ends_at: Mapped[_dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    state: Mapped[CourseDateState] = mapped_column(
        Enum(CourseDateState), nullable=False, default=CourseDateState.requested)
    requested_by: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    requested_at: Mapped[_dt.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    decided_by: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    decided_at: Mapped[Optional[_dt.datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    # Why the admin declined it; the leader reads it on the course page.
    reason: Mapped[str] = mapped_column(Text, nullable=False, default="")
    # Whether the approved date opens the course at its start (2026-11-23,
    # the default). Without it the leader opens the course during the date
    # ("Open access"), and `started_at` holds the moment. The three columns
    # stand in the order in which an older file receives them (lab/db.py,
    # `_ADDED_COLUMNS`), with the default it gives them.
    autostart: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("1"))
    started_at: Mapped[Optional[_dt.datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    # The recurring dates requested together share this mark (2026-11-23):
    # the leader withdraws them together, the admin decides them together.
    series_id: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    # The moment the leader closed the course during this date (DELETE
    # /access, UCD-615 Stage 3, 2026-12-02); None while the date is not
    # closed. Until then the end of the date was moved to that moment, and a
    # course closed by mistake stayed closed until its next date; now POST
    # /access opens it again within the date's time.
    ended_early_at: Mapped[Optional[_dt.datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    course = relationship("Course", back_populates="dates")


class CourseMembership(Base):
    """M:N — the accounts assigned to a course.

    Since 2026-09-23 a participant's membership is a PLACE: `place_number` is
    its number in the course, and the code that enters it is kept readable as
    `code` (since 2026-11-22) and as `code_hash` (SHA-256 of the normalised
    code, which the login looks up; lab/place_codes.py).
    `code_issued_at` is when the current code was made; a session remembers
    it, so a replaced code ends the sessions that entered with the old one.

    A place has no account (UCD-615 Stage 1, 2026-12-01; KONZEPT_KURSVERWALTUNG
    2026-08-17: „Der Platz ist eine Nummer und ein Code"): `user_id` is None
    on every place, and what a place keeps (its perspectives) names the place
    (`InterceptionPrompt.owner_place_id`). A session of a place is the signed
    cookie and this row (lab/auth_service.py, `PlacePrincipal`). `user_id`
    stays for a membership of an account from before the places, which
    grants nothing (auth_service.is_course_member).
    """
    __tablename__ = "course_memberships"
    __table_args__ = (
        UniqueConstraint("course_id", "user_id", name="uq_course_member"),
        # An index and not a table constraint: an older file receives it as
        # CREATE UNIQUE INDEX (lab/db.py `_ADDED_INDEXES`), and a fresh file
        # carries the same form. NULLs never collide, so a membership without
        # a place needs no number.
        Index("uq_course_place_number", "course_id", "place_number", unique=True),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"))
    user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    status: Mapped[MembershipStatus] = mapped_column(Enum(MembershipStatus), default=MembershipStatus.active)
    joined_at: Mapped[_dt.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    place_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    code_hash: Mapped[Optional[str]] = mapped_column(
        String(64), nullable=True, unique=True, index=True
    )
    code_issued_at: Mapped[Optional[_dt.datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    # Last, where `_ensure_columns` adds it to an older file (lab/db.py), so a
    # fresh file has the layout of a migrated one.
    code: Mapped[Optional[str]] = mapped_column(String(5), nullable=True)

    course = relationship("Course", back_populates="members")
    user = relationship("User", back_populates="memberships")


# ---------------------------------------------------------------------------
# Interception prompts (educator-authored AND forks) + version history
# ---------------------------------------------------------------------------
class InterceptionPrompt(Base):
    """An educator-owned interception prompt: either authored from scratch OR a
    FORK of a preset / another custom prompt.

    Mirrors the fields of a standard interception config
    (schemas/configs/interception/<name>.json): `context_text` == config `context`.

    Forking semantics (decision 2):
      - SAVE AS from a preset copies the preset content into a NEW prompt with
        `forked_from_preset` == the preset name; `base_config` == that preset name
        initially (so the resolver inherits pipeline/chunks from it).
      - "Restore original" (revert-to-preset) re-copies the current preset content
        into the fork, discarding leader edits. The preset file is never touched.
      - PromptVersion snapshots give non-destructive undo of the leader's OWN edits.
    """
    __tablename__ = "interception_prompts"

    id: Mapped[int] = mapped_column(primary_key=True)
    # The account that keeps it, or None where a place keeps it
    # (`owner_place_id`, UCD-615 Stage 1): exactly one of the two is set.
    owner_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    # Structural base for pipeline/chunks inheritance (a preset config name) or null.
    base_config: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    pipeline: Mapped[str] = mapped_column(String(80), default="text_transformation")
    # THE prompt text. str OR i18n dict {de,en,...}; resolve_context_language() handles both.
    context_text: Mapped[object] = mapped_column(JSON, nullable=False)
    # Optional TASK_INSTRUCTION override (else the instruction_type default applies).
    task_instruction: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    parameters: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    is_published: Mapped[bool] = mapped_column(Boolean, default=False)
    # Provenance (decision 2): which latent preset Original this was SAVED AS from.
    forked_from_preset: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    # Optional: which custom prompt this was duplicated from (self-FK).
    forked_from_prompt_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("interception_prompts.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[_dt.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[_dt.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)
    # The place that keeps it (UCD-615 Stage 1). Last, where `_ensure_columns`
    # adds it to an older file (lab/db.py), so a fresh file has the layout of
    # a migrated one. A place deleted takes what it kept with it.
    owner_place_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("course_memberships.id", ondelete="CASCADE"), nullable=True, index=True
    )

    owner = relationship("User", back_populates="prompts")
    forked_from = relationship(
        "InterceptionPrompt",
        remote_side="InterceptionPrompt.id",
        backref="forks",
    )
    versions = relationship(
        "PromptVersion",
        back_populates="prompt",
        cascade="all, delete-orphan",
        order_by="PromptVersion.version_no",
    )
    palette_items = relationship(
        "CoursePaletteItem",
        back_populates="prompt",
        cascade="all, delete-orphan",
    )

    @property
    def style_key(self) -> str:
        return make_custom_style_key(self.id)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "owner_id": self.owner_id,
            "owner_place_id": self.owner_place_id,
            "name": self.name,
            "base_config": self.base_config,
            "pipeline": self.pipeline,
            "context_text": self.context_text,
            "task_instruction": self.task_instruction,
            "parameters": self.parameters or {},
            "is_published": self.is_published,
            "forked_from_preset": self.forked_from_preset,
            "forked_from_prompt_id": self.forked_from_prompt_id,
            "style_key": self.style_key,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def snapshot_version(self, version_no: int, created_by: Optional[int]) -> "PromptVersion":
        """Build a PromptVersion capturing the CURRENT (about-to-be-overwritten)
        state. The route layer calls this BEFORE applying an edit (PUT), so that
        revert/:versionNo can restore an earlier OWN edit non-destructively."""
        return PromptVersion(
            prompt_id=self.id,
            version_no=version_no,
            name=self.name,
            context_text=self.context_text,
            task_instruction=self.task_instruction,
            parameters=self.parameters or {},
            created_by=created_by,
        )


class PromptVersion(Base):
    """Immutable snapshot of a PRIOR state of an InterceptionPrompt.

    A snapshot is written on every UPDATE (PUT) of the prompt — capturing the
    state that is about to be replaced — so the owner can revert to an earlier
    OWN edit (POST .../revert/:versionNo). This is independent of revert-to-preset,
    which restores the latent preset Original instead.
    """
    __tablename__ = "prompt_versions"
    __table_args__ = (
        UniqueConstraint("prompt_id", "version_no", name="uq_prompt_version_no"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    prompt_id: Mapped[int] = mapped_column(
        ForeignKey("interception_prompts.id", ondelete="CASCADE"), index=True
    )
    version_no: Mapped[int] = mapped_column(Integer, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    context_text: Mapped[object] = mapped_column(JSON, nullable=False)
    task_instruction: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    parameters: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    created_at: Mapped[_dt.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    created_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)

    prompt = relationship("InterceptionPrompt", back_populates="versions")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "prompt_id": self.prompt_id,
            "version_no": self.version_no,
            "name": self.name,
            "context_text": self.context_text,
            "task_instruction": self.task_instruction,
            "parameters": self.parameters or {},
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "created_by": self.created_by,
        }


# ---------------------------------------------------------------------------
# Per-course palette (opt-in) — REPLACES CoursePromptBinding
# ---------------------------------------------------------------------------
class CoursePaletteItem(Base):
    """One curated entry in a course's palette (decision 2: maximum leader
    sovereignty). The leader explicitly opts each item in — NOT all-or-nothing.

    An item points either at a latent PRESET Original (`source_type == preset`,
    `preset_name` set, `prompt_id` null) or at a course-owned CUSTOM prompt/fork
    (`source_type == custom`, `prompt_id` set, `preset_name` null).

    "Overriding a preset" is expressed PURELY by palette composition: include the
    fork (labelled e.g. "Bauhaus") and omit the preset item. There is NO
    overrides_base_config flag anymore.

    The addressable style key is derived (see `style_key`) and matches the
    backend<->frontend format exactly.
    """
    __tablename__ = "course_palette_items"
    __table_args__ = (
        # Invariant: preset => preset_name set & prompt_id null;
        #            custom => prompt_id set & preset_name null.
        CheckConstraint(
            "(source_type = 'preset' AND preset_name IS NOT NULL AND prompt_id IS NULL) "
            "OR (source_type = 'custom' AND prompt_id IS NOT NULL AND preset_name IS NULL)",
            name="ck_palette_source_invariant",
        ),
        # No duplicate preset entries in the same course.
        UniqueConstraint("course_id", "preset_name", name="uq_palette_course_preset"),
        # No duplicate custom-prompt entries in the same course.
        UniqueConstraint("course_id", "prompt_id", name="uq_palette_course_prompt"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    source_type: Mapped[PaletteSourceType] = mapped_column(Enum(PaletteSourceType), nullable=False)
    # Exactly one of these is set per the CHECK invariant above.
    preset_name: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    prompt_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("interception_prompts.id", ondelete="CASCADE"), nullable=True
    )
    # Optional display override (e.g. show a fork as "Bauhaus").
    label: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    position: Mapped[int] = mapped_column(Integer, default=0)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[_dt.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    course = relationship("Course", back_populates="palette")
    prompt = relationship("InterceptionPrompt", back_populates="palette_items")

    @property
    def style_key(self) -> str:
        """Canonical addressable key — identical to the frontend format."""
        if self.source_type == PaletteSourceType.preset:
            return make_preset_style_key(self.preset_name or "")
        return make_custom_style_key(self.prompt_id or 0)

    def to_dict(self) -> dict:
        st = self.source_type.value if isinstance(self.source_type, PaletteSourceType) else self.source_type
        out = {
            "id": self.id,
            "course_id": self.course_id,
            "source_type": st,
            "preset_name": self.preset_name,
            "prompt_id": self.prompt_id,
            "label": self.label,
            "position": self.position,
            "enabled": self.enabled,
            "style_key": self.style_key,
        }
        # Surface fork provenance for the palette UI when this is a custom item.
        if self.source_type == PaletteSourceType.custom and self.prompt is not None:
            out["forked_from_preset"] = self.prompt.forked_from_preset
        return out


# ---------------------------------------------------------------------------
# LoRA register — which adapter files this platform offers, and to whom
# ---------------------------------------------------------------------------
class LoraVisibility(str, enum.Enum):
    """Who is offered an adapter on a surface.

    `platform`: every session. `course`: the sessions of `course_id` alone.
    `none`: registered and released nowhere — the state a training leaves an
    adapter in when no course was active at the training place, until somebody
    releases it in the Settings. A personal training (a face, a family) must
    never reach a workshop by default (issue #70), so nothing is released by
    being trained.
    """
    platform = "platform"
    course = "course"
    none = "none"


class LoraAdapter(Base):
    """One adapter file the platform offers: the register of issue #70.

    The file name decided membership until 2026-09-21 — `sd35_*` in the LoRA
    folder was "trained here", everything else was not — and a pattern cannot
    say who may see an adapter or what to write in a prompt to call it. This
    row says both. WHICH MODEL carries it is no field here (2026-09-22): the
    adapter file says what it was trained over and
    `services/lora_base.py` reads it, so nobody can tick the wrong one.
    What is NOT here is not offered:
    the accelerators of the video pipelines lie in the same folder and never
    appear, and every epoch file of a project stays on disk while the register
    names the ONE file that stands for the adapter.
    """
    __tablename__ = "lora_adapters"

    id: Mapped[int] = mapped_column(primary_key=True)
    # The file in LORA_OUTPUT_DIR, as the workflow loads it. One row per file.
    file: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    # What a surface calls it: the project name at training time, editable.
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    # The word the captions were written under; it goes in front of the prompt.
    trigger: Mapped[str] = mapped_column(Text, default="")
    # The kind of thing it makes, as the chooser sorts by it (2026-09-22): a
    # short key, empty where nobody has said. An adapter without one hangs in
    # the chooser under its release instead of under a kind.
    category: Mapped[str] = mapped_column(String(40), default="")
    owner_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    course_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("courses.id", ondelete="SET NULL"), nullable=True
    )
    visibility: Mapped[LoraVisibility] = mapped_column(
        Enum(LoraVisibility), default=LoraVisibility.none
    )
    created_at: Mapped[_dt.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[_dt.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )

    owner = relationship("User")
    course = relationship("Course")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "file": self.file,
            "name": self.name,
            "trigger": self.trigger or "",
            "category": self.category or "",
            "owner_id": self.owner_id,
            "course_id": self.course_id,
            "visibility": self.visibility.value,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


# ---------------------------------------------------------------------------
# In-app beta feedback reports from course leaders and admins
# ---------------------------------------------------------------------------
class FeedbackCategory(str, enum.Enum):
    """Kind of feedback submitted via the in-app dialog."""
    bug = "bug"
    usage = "usage"
    idea = "idea"


class FeedbackStatus(str, enum.Enum):
    """Triage lifecycle of a feedback report."""
    open = "open"
    triaged = "triaged"
    issue_created = "issue_created"
    resolved = "resolved"


class FeedbackReport(Base):
    """One in-app feedback report submitted by an educator or admin.

    Stored in lab.db alongside courses and accounts. Optional screenshot files
    live in devserver/var/feedback/ with mode 0600; `screenshot_path` stores
    the validated basename only (never an arbitrary client path).
    Deleting an account or course clears the foreign key (SET NULL) so
    anonymised technical reports remain intact.
    """
    __tablename__ = "feedback_reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    course_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("courses.id", ondelete="SET NULL"), nullable=True, index=True
    )
    category: Mapped[FeedbackCategory] = mapped_column(
        Enum(FeedbackCategory), nullable=False
    )
    message: Mapped[str] = mapped_column(Text, nullable=False)
    screenshot_path: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    context_json: Mapped[str] = mapped_column(Text, default="{}")
    status: Mapped[FeedbackStatus] = mapped_column(
        Enum(FeedbackStatus), default=FeedbackStatus.open, nullable=False, index=True
    )
    github_issue_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    admin_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[_dt.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, index=True
    )

    user = relationship("User")
    course = relationship("Course")

    def to_dict(self) -> dict:
        import json as _json
        from .place_codes import iso_utc

        try:
            ctx = _json.loads(self.context_json) if self.context_json else {}
            if not isinstance(ctx, dict):
                ctx = {}
        except ValueError:
            ctx = {}
        return {
            "id": self.id,
            "user_id": self.user_id,
            "user_display_name": self.user.display_name if self.user is not None else None,
            "user_identifier": self.user.login_identifier if self.user is not None else None,
            "course_id": self.course_id,
            "course_name": self.course.name if self.course is not None else None,
            "category": self.category.value if isinstance(self.category, FeedbackCategory) else self.category,
            "message": self.message,
            "has_screenshot": bool(self.screenshot_path),
            "screenshot_url": f"/api/lab/feedback/{self.id}/screenshot" if self.screenshot_path else None,
            "context": ctx,
            "status": self.status.value if isinstance(self.status, FeedbackStatus) else self.status,
            "github_issue_url": self.github_issue_url,
            "admin_note": self.admin_note or "",
            "created_at": iso_utc(self.created_at),
        }
