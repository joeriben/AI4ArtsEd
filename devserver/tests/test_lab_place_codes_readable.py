"""
Tests for the readable place codes of 2026-11-22 (lab/db.py
`_recover_place_codes`, lab/place_codes.py `readable_code`).

Until that day a place kept its code as its SHA-256 alone. `init_db()` runs in
a fresh interpreter: db.py binds its engine to AI4ARTSED_DB_PATH at import
time, and the other lab tests in this process have bound it to their own
files already. Afterwards:
  - a file without the column of the readable code receives it, and every
    place with a code has it readable, under the same hash, so every code
    handed out enters as before;
  - a place whose readable code is not the one its hash names (code from
    before that day, run on the file since, replaced the code) receives the
    right one;
  - a place without a code stays without one;
  - a second start changes nothing.

Run: python3 -m pytest devserver/tests/test_lab_place_codes_readable.py -q
"""
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

from file_modules import DEVSERVER

# A course with four places: three with a code, the fourth without one.
_MAKE = r"""
import sys
sys.path.insert(0, sys.argv[1])
from my_app.lab.db import init_db, SessionLocal
from my_app.lab import models as M
from my_app.lab.place_codes import issue_code
init_db()
db = SessionLocal()
course = M.Course(name="Herbst")
db.add(course)
db.flush()
codes = []
for number in (1, 2, 3, 4):
    account = M.User(role=M.Role.participant, password_hash="!")
    db.add(account)
    db.flush()
    place = M.CourseMembership(course_id=course.id, user_id=account.id, place_number=number)
    db.add(place)
    db.flush()
    if number < 4:
        codes.append(issue_code(db, place))
db.commit()
print("codes:" + ",".join(codes))
print("started")
"""

_START = r"""
import sys
sys.path.insert(0, sys.argv[1])
from my_app.lab.db import init_db
init_db()
print("started")
"""


def _run(script: str, db_path: Path) -> str:
    env = dict(os.environ, AI4ARTSED_DB_PATH=str(db_path))
    out = subprocess.run([sys.executable, "-c", script, str(DEVSERVER)],
                         env=env, capture_output=True, text=True, timeout=300)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip().endswith("started"), out.stdout + out.stderr
    return out.stdout


def _made(tmp_path: Path):
    path = tmp_path / "lab.db"
    out = _run(_MAKE, path)
    line = next(l for l in out.splitlines() if l.startswith("codes:"))
    return path, line[len("codes:"):].split(",")


def _places(path: Path):
    con = sqlite3.connect(path)
    try:
        return {n: (code, digest) for n, code, digest in con.execute(
            "SELECT place_number, code, code_hash FROM course_memberships")}
    finally:
        con.close()


def _sql(path: Path, *statements: str) -> None:
    con = sqlite3.connect(path)
    try:
        for statement in statements:
            con.execute(statement)
        con.commit()
    finally:
        con.close()


def test_a_file_that_kept_the_hashes_alone_receives_every_code(tmp_path):
    path, codes = _made(tmp_path)
    before = _places(path)
    _sql(path, "ALTER TABLE course_memberships DROP COLUMN code")
    _run(_START, path)
    after = _places(path)
    assert [after[n][0] for n in (1, 2, 3)] == codes
    assert all(after[n][1] == before[n][1] for n in (1, 2, 3))
    assert after[4] == (None, None)


def test_a_readable_code_its_hash_does_not_name_is_written_anew(tmp_path):
    path, codes = _made(tmp_path)
    wrong = "AAAAA" if codes[1] != "AAAAA" else "CCCCC"
    _sql(path,
         f"UPDATE course_memberships SET code = '{wrong}' WHERE place_number = 2",
         "UPDATE course_memberships SET code = NULL WHERE place_number = 3")
    _run(_START, path)
    after = _places(path)
    assert [after[n][0] for n in (1, 2, 3)] == codes
    assert after[4] == (None, None)


def test_a_second_start_changes_nothing(tmp_path):
    path, _codes = _made(tmp_path)
    _sql(path, "UPDATE course_memberships SET code = NULL")
    _run(_START, path)
    first = _places(path)
    _run(_START, path)
    assert _places(path) == first
