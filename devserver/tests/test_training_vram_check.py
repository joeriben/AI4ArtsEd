"""
The VRAM check and the card it runs on (UCD-645).

One number of every card was wrong twice over: 50 GB asked of a 32 GB card can
never come true, and the run it guarded needs 18-22 GB with gradient
checkpointing anyway. The check now asks for the peak of the mode the card
runs in, from the same source the run configures itself by
(`min_required_vram_gb`, `calculate_training_params`), and the dialog tells
the case it met: enough free memory, a big enough card whose memory is held
by other models, and a card too small to hold the run at all.

Run: venv/bin/python -m pytest devserver/tests/test_training_vram_check.py -q
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from flask import Flask

from lab_sign_in import sign_in_admin
from my_app.lab.db import SessionLocal
from my_app.routes import training_routes as routes
from my_app.routes.auth_routes import auth_bp
from my_app.services import training_service as T
from my_app.services.training_service import (
    MIN_VRAM_CHECKPOINTED_GB,
    MIN_VRAM_UNCHECKPOINTED_GB,
    NO_CHECKPOINTING_FROM_GB,
    min_required_vram_gb,
)


@pytest.fixture(autouse=True)
def clean_schema():
    SessionLocal.remove()
    from my_app.lab.db import Base, engine
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    SessionLocal.remove()


@pytest.fixture
def client():
    app = Flask(__name__)
    app.secret_key = "test-secret"
    app.register_blueprint(auth_bp)
    app.register_blueprint(routes.training_bp)
    c = sign_in_admin(app.test_client())
    yield c


def _nvidia_smi(total_mib: int, used_mib: int) -> None:
    free_mib = total_mib - used_mib
    reading = f"{total_mib}, {used_mib}, {free_mib}\n"
    routes.subprocess.check_output = lambda *a, **k: reading


def _check(c):
    r = c.get("/api/training/check-vram")
    assert r.status_code == 200, r.get_data(as_text=True)[:200]
    return r.get_json()


# ---------------------------------------------------------------------------
# the shared source
# ---------------------------------------------------------------------------

def test_the_requirement_follows_the_mode_the_card_runs_in():
    # below the boundary every card checkpoints: peak 18-22 GB, the check
    # asks for its top
    assert min_required_vram_gb(16) == MIN_VRAM_CHECKPOINTED_GB == 22
    assert min_required_vram_gb(24) == 22
    assert min_required_vram_gb(31.8) == 22
    assert min_required_vram_gb(NO_CHECKPOINTING_FROM_GB - 0.1) == 22
    # from the boundary the run keeps its activations: peak 30-35 GB
    assert min_required_vram_gb(NO_CHECKPOINTING_FROM_GB) == MIN_VRAM_UNCHECKPOINTED_GB == 35
    assert min_required_vram_gb(48) == 35
    assert min_required_vram_gb(96) == 35


def test_the_requirement_and_the_run_configuration_share_one_boundary():
    svc = T.TrainingService()
    below = svc.calculate_training_params(NO_CHECKPOINTING_FROM_GB - 1)
    at = svc.calculate_training_params(NO_CHECKPOINTING_FROM_GB)
    assert below["gradient_checkpointing"] is True
    assert at["gradient_checkpointing"] is False
    assert min_required_vram_gb(NO_CHECKPOINTING_FROM_GB - 1) == MIN_VRAM_CHECKPOINTED_GB
    assert min_required_vram_gb(NO_CHECKPOINTING_FROM_GB) == MIN_VRAM_UNCHECKPOINTED_GB


# ---------------------------------------------------------------------------
# the route: the three cases of the dialog
# ---------------------------------------------------------------------------

def test_enough_free_memory_starts_the_run(client):
    _nvidia_smi(98304, 61440)  # 96 GB card, 36 GB free
    data = _check(client)
    assert data["can_train"] is True
    assert data["card_sufficient"] is True
    assert data["min_required_gb"] == 35
    assert data["recommendation"] is None


def test_an_occupied_card_big_enough_offers_freeing(client):
    _nvidia_smi(32607, 26112)  # 32 GB card, 6.3 GB free
    data = _check(client)
    assert data["total_gb"] == 31.8
    assert data["free_gb"] == 6.3
    assert data["can_train"] is False
    assert data["card_sufficient"] is True
    assert data["min_required_gb"] == 22
    assert data["recommendation"].startswith("Free ")


def test_a_card_too_small_gets_no_freeing_offer(client):
    _nvidia_smi(16384, 4096)  # 16 GB card, 12 GB free
    data = _check(client)
    assert data["total_gb"] == 16.0
    assert data["can_train"] is False
    assert data["card_sufficient"] is False
    assert data["min_required_gb"] == 22
    # freeing cannot reach the requirement, so the recommendation names the
    # card, not an amount to free
    assert "Free " not in data["recommendation"]
    assert "16.0" in data["recommendation"]
