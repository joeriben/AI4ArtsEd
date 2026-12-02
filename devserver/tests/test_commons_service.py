"""The list of released Commons pictures outlives a restart (UCD-615 Stage 3).

At kids and youth /api/commons/image serves a picture only where a search
released it (`commons_service.released_for`). Until 2026-12-02 that list lived
in memory alone: a restart of the server emptied it, and every address a
lookup had handed out to a page that stayed open answered 403 until the next
search. The list is now written to a file (`config.VAR_DIR`, or the file
`AI4ARTSED_COMMONS_RELEASED_PATH` names) at the end of every search that
released a picture, and read again by the first question after a restart. An
entry holds for `RELEASE_TTL_SECONDS` from the search that released it.

Here a restart is the module forgetting its list and reading the file again;
nothing reaches a model or Wikimedia.
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from flask import Flask

import my_app.services.safety_level_resolver as resolver
from my_app.routes import commons_routes
from my_app.services import commons_service as C
from my_app.services.safety_gate import Verdict


def url(i):
    return f"https://upload.wikimedia.org/thumb/house{i}.jpg"


def shelf(n):
    return [C.CommonsImage(
        title=f"House {i}.jpg",
        thumb_proxy=f"{C.IMAGE_ROUTE}/{C.encode_image_ref(url(i))}",
        width=800, height=600, author=f"author {i}", licence="CC BY 4.0",
        file_page=f"https://commons.wikimedia.org/wiki/File:House_{i}.jpg",
        categories=["Houses"]) for i in range(n)]


def restart():
    """What a restart leaves of the module: no list in memory, the file on disk."""
    with C._released_lock:
        C._released.clear()
        C._released_loaded = False


@pytest.fixture()
def released_file(tmp_path, monkeypatch):
    path = tmp_path / "var" / C.RELEASED_FILE_NAME
    monkeypatch.setenv(C.RELEASED_PATH_ENV, str(path))
    restart()
    yield path
    restart()


@pytest.fixture()
def every_picture_passes(monkeypatch):
    monkeypatch.setattr(C, "check_result_image",
                        lambda picture, *, level, **kw: Verdict(True, "result", level, "image"))
    monkeypatch.setattr(C, "fetch_image_bytes", lambda u: (u.encode(), "image/jpeg"))


@pytest.fixture()
def app():
    app = Flask(__name__)
    app.secret_key = "test"
    app.register_blueprint(commons_routes.commons_bp)
    return app


def at_level(monkeypatch, level):
    monkeypatch.setattr(resolver, "resolve_safety_level", lambda: level)


def written(path):
    return {entry[0]: entry[1] for entry in json.loads(path.read_text("utf-8"))["released"]}


def test_a_search_writes_what_it_released(released_file, every_picture_passes):
    shown, _ = C._take(shelf(2), 2, "kids")

    assert len(shown) == 2
    assert written(released_file) == {url(0): "kids", url(1): "kids"}


def test_an_address_a_lookup_handed_out_serves_after_a_restart(
        app, released_file, monkeypatch, every_picture_passes):
    shown, _ = C._take(shelf(1), 1, "kids")
    at_level(monkeypatch, "kids")
    assert app.test_client().get(shown[0].thumb_proxy).status_code == 200

    restart()

    assert app.test_client().get(shown[0].thumb_proxy).status_code == 200


def test_a_release_keeps_its_level_across_a_restart(released_file, every_picture_passes):
    C._take(shelf(1), 1, "youth")

    restart()

    assert C.released_for(url(0), "youth") is True
    assert C.released_for(url(0), "kids") is False


def test_without_the_file_a_restart_forgets(released_file, every_picture_passes):
    C._take(shelf(1), 1, "kids")
    released_file.unlink()

    restart()

    assert C.released_for(url(0), "kids") is False


def test_an_expired_release_is_refused_and_dropped(released_file, every_picture_passes):
    now = time.time()
    released_file.parent.mkdir(parents=True)
    released_file.write_text(json.dumps({"released": [
        [url(0), "kids", now - C.RELEASE_TTL_SECONDS - 1],
        [url(1), "kids", now - 60],
    ]}), encoding="utf-8")

    assert C.released_for(url(0), "kids") is False
    assert C.released_for(url(1), "kids") is True

    C._take(shelf(3)[2:], 1, "kids")
    assert written(released_file) == {url(1): "kids", url(2): "kids"}


def test_a_release_held_in_memory_expires_as_well(released_file, monkeypatch, every_picture_passes):
    C._take(shelf(1), 1, "kids")
    later = time.time() + C.RELEASE_TTL_SECONDS + 1
    monkeypatch.setattr(C.time, "time", lambda: later)

    assert C.released_for(url(0), "kids") is False


def test_an_unreadable_file_starts_an_empty_list(released_file, every_picture_passes):
    released_file.parent.mkdir(parents=True)
    released_file.write_text("{ not json", encoding="utf-8")

    assert C.released_for(url(0), "kids") is False

    C._take(shelf(1), 1, "kids")
    assert written(released_file) == {url(0): "kids"}


def test_a_test_run_without_a_named_file_writes_nothing(monkeypatch):
    monkeypatch.delenv(C.RELEASED_PATH_ENV, raising=False)

    assert C._released_path() is None
