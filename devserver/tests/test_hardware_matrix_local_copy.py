"""The model matrix is the installation's, not the repository's (#178 B2).

hardware_matrix.json is written by the Settings page and ignored by git
(test_install_paths); an installation that never saved one reads the shipped
set, hardware_matrix.defaults.json, and "Reset to our recommendations"
removes the local copy instead of writing the shipped set over it.
"""
import sys
from pathlib import Path

from flask import Flask

DEVSERVER = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(DEVSERVER))

from my_app.routes import settings_routes as sr  # noqa: E402


def test_the_local_copy_is_read_where_it_is_and_reset_removes_it(tmp_path, monkeypatch):
    local = tmp_path / "hardware_matrix.json"
    monkeypatch.setattr(sr, "MATRIX_FILE", local)
    shipped, error = sr.load_default_hardware_matrix()
    assert error is None and shipped
    assert sr.load_hardware_matrix() == shipped

    ok, _ = sr.save_hardware_matrix({"llm_presets": {}})
    assert ok and sr.load_hardware_matrix() == {"llm_presets": {}}
    # A copy that cannot be read is not replaced by the shipped set.
    local.write_text("{")
    assert sr.load_hardware_matrix() == {}

    with Flask(__name__).app_context():
        answer = sr.reset_matrix.__wrapped__()
    assert answer.get_json()["matrix"] == shipped
    assert not local.exists()
    assert sr.load_hardware_matrix() == shipped
