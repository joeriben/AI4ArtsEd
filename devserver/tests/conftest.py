#!/usr/bin/env python3
"""Shared fixtures for the devserver suite.

Two things, both about what a test run may touch. Besides, the list of
breached passwords the rules compare with (my_app/lab/password_policy.py) is
a small file of the suite (tests/fixtures/password_blocklist.txt): the real
one is downloaded outside the repository and is missing where the suite runs.

The apparatus export never writes into the room's own record while tests run.
Added 2026-09-09, after a suite run left six invented apparatus in
devserver/exports/json/canvas_graph_runs/ — the directory whose whole purpose is
to say what a room actually built. A record that counts test fixtures cannot
answer the question it was ordered for.

The lab database is a throwaway file (2026-09-24). my_app.lab.db binds its engine
to AI4ARTSED_DB_PATH at import time, and every create_app() runs the start-up
migration of lab/db.py on the file it names, which removes the names of the
participant accounts and cannot be undone. Without the redirect, a test that
builds the app would migrate the checkout's own devserver/var/lab.db, on the
development server the file the running backend serves; lab/db.py refuses to
bind that file while pytest runs.
"""
import atexit
import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Before anything imports my_app.lab.db. A test module that names a file of its
# own later replaces one throwaway file with another.
_LAB_DB_DIR = tempfile.mkdtemp(prefix="lab_suite_")
os.environ["AI4ARTSED_DB_PATH"] = str(Path(_LAB_DB_DIR) / "lab.db")
atexit.register(shutil.rmtree, _LAB_DB_DIR, ignore_errors=True)

# The list of released Commons pictures (my_app/services/commons_service.py)
# goes to a throwaway file as well, never to the checkout's devserver/var.
os.environ["AI4ARTSED_COMMONS_RELEASED_PATH"] = str(Path(_LAB_DB_DIR) / "commons_released.json")

os.environ["AI4ARTSED_PASSWORD_BLOCKLIST"] = str(
    Path(__file__).resolve().parent / "fixtures" / "password_blocklist.txt")

# A test run starts no ComfyUI. Every local model call asks for one
# (llm_client._tracked), and the start script ends whatever listens on its
# port: on the development server, the ComfyUI the running backend uses.
os.environ["COMFYUI_AUTO_START"] = "false"

# The store of standard outputs (my_app/services/standard_outputs.py) is off:
# an answer kept there would replace the run a test means to watch, and a run
# on a test's double would be kept for the surfaces. Its own tests name a
# throwaway directory.
os.environ["AI4ARTSED_STANDARD_OUTPUTS_DIR"] = "off"

import pytest


@pytest.fixture
def settings_key(tmp_path_factory, monkeypatch):
    """A settings password for the test, in a file of its own: a session
    opened with it holds only while the file holds the hash it proved
    (lab/auth_service.py, `settings_session_holds`). Returns the file. It
    lies in a directory of its own and not in `tmp_path`, which several
    tests use as the export directory they list.

    A settings session is checked against the count of failed settings
    passwords in the lab database (lab/passwords.py, `settings_disabled`), so
    the fixture makes the tables of the throwaway database the suite runs on.
    Without it a test found them only where an earlier test had built the app."""
    from werkzeug.security import generate_password_hash
    from my_app.lab import seed
    from my_app.lab.db import init_db
    init_db()
    key = tmp_path_factory.mktemp("settings_key") / "settings_password.key"
    key.write_text(generate_password_hash("a-settings-password-for-tests", method="pbkdf2:sha256"))
    monkeypatch.setattr(seed, "SETTINGS_PASSWORD_FILE", key)
    return key


@pytest.fixture(autouse=True)
def apparatus_exports_stay_out_of_the_record(tmp_path, monkeypatch):
    """Point the apparatus export at a scratch directory for every test.

    Autouse and unconditional: any test that reaches run_canvas_graph writes a
    file, and most of them reach it without meaning to (through the registry,
    through a chat turn). A test that wants to read what it wrote points the two
    paths somewhere of its own and overrides this.
    """
    try:
        from my_app.services import canvas_graph_export as cge
    except Exception:
        yield
        return
    runs = tmp_path / "canvas_graph_runs"
    monkeypatch.setattr(cge, "EXPORT_DIR", runs)
    monkeypatch.setattr(cge, "REJECTED_DIR", runs / "rejected")
    # Everything else a Resona turn writes about the room, for the same reason:
    # the kept repertoire, what she noted, and the workshop's own journal.
    for module, attr, name in (
        ("canvas_workflow_store", "STORAGE_DIR", "canvas_workflows"),
        ("resona_memory", "STORAGE_DIR", "resona_memory"),
        ("resona_journal", "STORAGE_DIR", "resona_journal"),
    ):
        try:
            mod = __import__(f"my_app.services.{module}", fromlist=[module])
            monkeypatch.setattr(mod, attr, tmp_path / name)
        except Exception:
            pass
    yield


@pytest.fixture(autouse=True)
def comfy_weights_files_present_for_tests(monkeypatch):
    """No ComfyUI file is required by default in a test run.

    local_llm_weights.is_installed asks required_comfy_file for the file in
    ComfyUI's format a row needs ("required": true, the two 27 B models since
    UCD-613, #177), and a test run has no ComfyUI. Answering None here lets
    the snapshot-only tests count qwen3.8:27b and qwen3.5:27b as installed
    from their fake tmp_path snapshots. A test of required_comfy_file or
    is_installed itself restores the real function
    (test_comfy_llm_card_format.py, REAL_REQUIRED_COMFY_FILE)."""
    try:
        from my_app.services import local_llm_weights
    except Exception:
        yield
        return
    monkeypatch.setattr(local_llm_weights, "required_comfy_file", lambda _id: None)
    yield


@pytest.fixture
def chat_checks_pass(monkeypatch):
    """The chat's checks, passing everything, for tests of the turn itself.

    What the checks decide is tested in test_chat_checks.py; a test about the
    turn's history, its tools or its stream must not ask a classifier.
    """
    from my_app.routes import chat_routes
    from my_app.services.safety_gate import CHECKPOINT_INTAKE, CHECKPOINT_RESULT, Verdict
    monkeypatch.setattr(chat_routes, "check_intake_texts",
                        lambda fields, *, level, kind="text":
                        Verdict(True, CHECKPOINT_INTAKE, level))
    monkeypatch.setattr(chat_routes, "check_intake",
                        lambda material, *, level, kind, field:
                        Verdict(True, CHECKPOINT_INTAKE, level, field))
    monkeypatch.setattr(chat_routes, "check_result_text",
                        lambda text, *, level, field="text":
                        Verdict(True, CHECKPOINT_RESULT, level, field))
    monkeypatch.setattr(chat_routes, "remember_chat_reply",
                        lambda text, *, level: None)
