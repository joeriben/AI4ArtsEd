"""The first requests after a start all read a loaded engine.

They arrive together: a page asks for the pipeline configs and for its model
cards in the same moment. Until 2026-12-23 the first one published the executor
before its ConfigLoader was filled, so the others read an empty one. The Flow
then got `{}` for its cards, does not ask again before a reload, and its model
names opened the simpler card of the series instead of the model's own.
"""
import threading
import time

import pytest
from flask import Flask

from my_app.routes import schema_pipeline_routes as R
from schemas.engine.config_loader import config_loader
from schemas.engine.pipeline_executor import PipelineExecutor, executor


@pytest.fixture
def unloaded(monkeypatch):
    """The state right after a start, with a loading that takes its time."""
    for name in ("pipelines", "configs", "resolved_configs"):
        monkeypatch.setattr(config_loader, name, {})
    monkeypatch.setattr(R, "pipeline_executor", None)
    monkeypatch.setattr(executor, "_initialized", False)
    real, loads = config_loader.initialize, []

    def slow(path):
        loads.append(path)
        time.sleep(0.2)
        real(path)

    monkeypatch.setattr(config_loader, "initialize", slow)
    return loads


def _together(*calls):
    results = [None] * len(calls)
    gate = threading.Barrier(len(calls))

    def run(i, call):
        gate.wait()
        results[i] = call()

    threads = [threading.Thread(target=run, args=(i, c)) for i, c in enumerate(calls)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return results


def test_every_first_request_gets_the_model_cards(unloaded):
    app = Flask(__name__)

    def cards():
        with app.test_request_context("/api/schema/output-cards?ids=sd35_large,flux2"):
            return sorted(R.get_output_cards().get_json())

    assert _together(*[cards] * 6) == [["flux2", "sd35_large"]] * 6
    assert len(unloaded) == 1


def test_a_second_executor_waits_for_the_same_loading(unloaded):
    other = PipelineExecutor(executor.schemas_path)

    def ready(e):
        e.ensure_ready()
        return e.config_loader.get_config("sd35_large") is not None

    assert _together(lambda: ready(executor), lambda: ready(other)) == [True, True]
    assert len(unloaded) == 1
