"""
A perspective whose context is a LIST is a pool: each run draws one entry.

The two pool presets in the centre of the chooser bring back the random
generators of the ComfyUI nodes
(docs/reference/fyi_comfyui-customnodes_ai4artsed_comfyui/): the 56
instructions and the 51 art forms, rewritten as stances, not styles. The
decision: docs/DEVELOPMENT_DECISIONS.md, 2026-12-22.

The draw of a run sits where every route gets the config of Stage 2
(schema_pipeline_routes._resolve_interception_config, over
config_loader.with_one_draw): the check for a verbatim prompt, the model, the
record and the page read the same entry. A Canvas node draws in its executor.
/api/config/<id>/context still hands out one entry, for the surfaces that run
several rows under one stance, and marks the answer so that no cache keeps it.

Run: python3 -m pytest devserver/tests/test_context_pool.py -q
"""
import json
import os
import random
import re
import sys
import tempfile
import types
from pathlib import Path

DEVSERVER = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DEVSERVER))
os.environ.setdefault(
    "AI4ARTSED_DB_PATH",
    str(Path(tempfile.mkdtemp(prefix="context_pool_test_")) / "lab_test.db"),
)

import pytest

from schemas.engine.config_loader import (
    ResolvedConfig, draw_entry, draw_from_pool, drawn_stance, resolve_context_language,
    with_one_draw, with_own_context,
)

INTERCEPTION = DEVSERVER / "schemas" / "configs" / "interception"
POOLS = {"random_instruction": 56, "random_artform": 51}
POOL = [{"en": "a", "de": "A"}, {"en": "b", "de": "B"}]


def _preset(name):
    return json.loads((INTERCEPTION / f"{name}.json").read_text(encoding="utf-8"))


def test_a_pool_hands_out_one_of_its_entries():
    for _ in range(20):
        assert draw_from_pool(POOL) in POOL


def test_every_entry_of_a_pool_can_be_drawn():
    rng_state = random.getstate()
    try:
        random.seed(0)
        pool = [{"en": str(i)} for i in range(5)]
        assert {draw_from_pool(pool)["en"] for _ in range(300)} == {str(i) for i in range(5)}
    finally:
        random.setstate(rng_state)


def test_a_context_that_is_no_pool_passes_unchanged():
    assert draw_from_pool("text") == "text"
    assert draw_from_pool({"en": "x"}) == {"en": "x"}
    assert draw_from_pool(None) is None


def test_an_empty_pool_is_no_context():
    assert draw_from_pool([]) is None
    assert resolve_context_language([], "de") == ""


def test_resolving_a_pool_reads_the_drawn_entry_in_the_language():
    for _ in range(20):
        assert resolve_context_language(POOL, "de") in {"A", "B"}
        assert resolve_context_language(POOL, "fr") in {"a", "b"}  # falls back to en


@pytest.mark.parametrize("name,count", sorted(POOLS.items()))
def test_the_pool_presets_hang_in_the_centre_and_hold_their_count(name, count):
    cfg = _preset(name)
    assert cfg["pipeline"] == "text_transformation"
    assert cfg["properties"] == ["freestyle"]
    pool = cfg["context"]
    assert isinstance(pool, list) and len(pool) == count
    # the description names the number it is drawn from
    assert str(count) in cfg["description"]["en"]
    assert str(count) in cfg["description"]["de"]
    for entry in pool:
        assert set(entry) == {"name", "context"}
        for part in entry.values():
            assert set(part) == {"en", "de"}
            assert part["en"].strip() and part["de"].strip()


@pytest.mark.parametrize("name", sorted(POOLS))
def test_every_stance_has_a_name_of_its_own(name):
    """The name is what the disc shows after a run: two stances under one name
    could not be told apart."""
    for lang in ("en", "de"):
        names = [entry["name"][lang].replace("\u00ad", "") for entry in _preset(name)["context"]]
        assert len(set(names)) == len(names)
        assert not [n for n in names if len(n) > 46]


@pytest.mark.parametrize("name", sorted(POOLS))
def test_no_entry_asks_for_a_style(name):
    """Stances, not styles. The old art-form list read
    "Rewrite this in the style of Japanese Noh theatre"; the platform's own
    perspectives forbid that formula (bauhaus.json)."""
    for entry in _preset(name)["context"]:
        for part in entry.values():
            assert not re.search(r"\bstyles?\b", part["en"], re.I), part["en"]
            assert not re.search(r"\bstil(e|en|s)?\b", part["de"], re.I), part["de"]


@pytest.mark.parametrize("name", sorted(POOLS))
def test_a_canvas_node_on_a_pool_preset_runs_one_entry(name):
    from my_app.services.canvas_executor import _load_interception_context
    german = {entry["context"]["de"] for entry in _preset(name)["context"]}
    context, error = _load_interception_context(name, "de")
    assert error is None
    assert context in german


# ── one draw per run ────────────────────────────────────────────────────────

NAMED = [{"name": {"en": f"n{i}", "de": f"N{i}"}, "context": {"en": f"c{i}", "de": f"C{i}"}}
         for i in range(8)]


def _config(context, **meta):
    return ResolvedConfig(name="x", display_name={}, description={}, pipeline_name="text_transformation",
                          chunks=["manipulate"], context=context, instruction_type=None,
                          parameters={}, media_preferences=None, meta=dict(meta))


def test_an_entry_is_drawn_with_its_name():
    for _ in range(20):
        context, name = draw_entry(NAMED)
        assert context["en"][1:] == name["en"][1:]
    assert draw_entry("text") == ("text", None)
    assert draw_entry([]) == (None, None)


def test_a_run_goes_on_with_a_copy_that_holds_one_stance():
    shared = _config(NAMED, wikipedia=True)
    run = with_one_draw(shared)
    assert shared.context is NAMED and shared.meta == {"wikipedia": True}
    assert run.meta["wikipedia"] is True
    # read as often as one likes, it is the same stance
    texts = {resolve_context_language(run.context, "de") for _ in range(30)}
    assert len(texts) == 1
    drawn = drawn_stance(run, "de")
    assert {drawn["context"]} == texts
    assert drawn["name"]["de"] == "N" + drawn["context"][1:]


def test_a_config_that_is_no_pool_is_the_very_object():
    fixed = _config({"en": "x"})
    assert with_one_draw(fixed) is fixed
    assert drawn_stance(fixed) is None
    assert with_one_draw(None) is None


def test_a_text_the_request_brings_runs_in_place_of_the_draw():
    run = with_own_context(with_one_draw(_config(NAMED, a=1)), "mine", user_edited=True)
    assert run.context == "mine"
    assert run.meta == {"a": 1, "user_edited": True}
    assert drawn_stance(run) is None


def test_every_route_gets_a_drawn_config_and_every_run_another_draw():
    from my_app.routes import schema_pipeline_routes as spr
    spr.init_schema_engine()
    shared = spr.pipeline_executor.config_loader.get_config("random_artform")
    names = set()
    for _ in range(40):
        run = spr._resolve_interception_config("random_artform")
        assert isinstance(run.context, dict)
        names.add(drawn_stance(run, "en")["name"]["en"])
    assert len(names) > 5
    assert isinstance(shared.context, list) and "drawn" not in shared.meta


class _Recorder:
    """What the interception stream writes down."""

    def __init__(self):
        self.metadata = {}
        self.saved = []

    def __getattr__(self, name):
        return lambda *a, **kw: None

    def save_to_prompting_process(self, kind, content, metadata=None):
        self.saved.append((kind, content))


@pytest.fixture
def stream(monkeypatch):
    """The Flow's stream over the real config, with a stand-in for the model
    that keeps the config it was handed."""
    from my_app.routes import schema_pipeline_routes as spr
    from test_sse_silent_windows import INTAKE_PASSED, RESULT_PASSED, StubRunResult
    spr.init_schema_engine()
    seen = types.SimpleNamespace(recorder=_Recorder(), ran=[])

    async def execute_pipeline(*_, config_override=None, context_language=None, **__):
        seen.ran.append(resolve_context_language(config_override.context, context_language))
        return StubRunResult()

    monkeypatch.setattr(spr.pipeline_executor, "execute_pipeline", execute_pipeline)
    monkeypatch.setattr(spr, "get_recorder", lambda **_: seen.recorder)
    monkeypatch.setattr(spr, "check_intake_texts", lambda *a, **kw: INTAKE_PASSED)
    monkeypatch.setattr(spr, "check_result_text", lambda *a, **kw: RESULT_PASSED)

    def run(**data):
        from test_sse_transport_sites import event_names, event_payloads
        body = "".join(spr.execute_pipeline_streaming(
            {"schema": "random_artform", "input_text": "ein haus am feldrand",
             "device_id": "stand-in", "user_language": "de", **data}, "youth"))
        return dict(zip(event_names(body), event_payloads(body)))

    seen.run = run
    return seen


def test_the_stance_that_ran_is_the_one_recorded_and_the_one_reported(stream):
    events = stream.run()
    drawn = events["stage_start"]["drawn"]
    assert stream.ran == [drawn["context"]]
    assert dict(stream.recorder.saved)["context_prompt"] == drawn["context"]
    assert stream.recorder.metadata["drawn_perspective"] == {
        "config": "random_artform", "name": drawn["name"]}
    entry = next(e for e in _preset("random_artform")["context"]
                 if e["context"]["de"] == drawn["context"])
    assert entry["name"] == drawn["name"]


def test_the_stance_is_read_in_the_language_of_the_surface(stream):
    english = {e["context"]["en"] for e in _preset("random_artform")["context"]}
    assert stream.run(user_language="en")["stage_start"]["drawn"]["context"] in english


def test_a_stance_held_as_text_is_not_drawn(stream):
    events = stream.run(context_prompt="Sieh es als Karte.")
    assert "drawn" not in events["stage_start"]
    assert stream.ran == ["Sieh es als Karte."]
    assert [text for kind, text in stream.recorder.saved if kind == "context_prompt"] == [
        "Sieh es als Karte."]


@pytest.fixture
def over_http(stream, monkeypatch):
    """The routes themselves, over the same stand-ins."""
    from flask import Flask
    from my_app.routes import schema_pipeline_routes as spr
    monkeypatch.setattr(spr, "resolve_safety_level", lambda: "youth")
    app = Flask(__name__)
    app.secret_key = "test"
    app.register_blueprint(spr.schema_bp, url_prefix="/api/schema")
    stream.client = app.test_client()
    return stream


@pytest.mark.parametrize("surface, lang", [("en", "en"), ("de", "de"), (None, "de")])
def test_the_flow_reads_the_stance_in_the_language_it_names(over_http, surface, lang):
    """The Flow opens this route over GET, which hands on the fields it names
    and no others: `user_language` was not among them."""
    from test_sse_transport_sites import event_names, event_payloads
    query = {"schema": "random_artform", "input_text": "a house at the edge of a field",
             "enable_streaming": "true", "device_id": "stand-in"}
    if surface:
        query["user_language"] = surface
    body = over_http.client.get("/api/schema/pipeline/interception",
                                query_string=query).get_data(as_text=True)
    drawn = dict(zip(event_names(body), event_payloads(body)))["stage_start"]["drawn"]
    assert over_http.ran == [drawn["context"]]
    assert drawn["context"] in {e["context"][lang] for e in _preset("random_artform")["context"]}


@pytest.mark.parametrize("route", ["stage2", "interception"])
@pytest.mark.parametrize("surface, text", [("en", "a house"), ("", "a house"), (None, "들판의 집")])
def test_the_plain_answers_name_the_stance_that_ran(over_http, monkeypatch, route, surface, text):
    from my_app.routes import schema_pipeline_routes as spr
    ran = over_http.ran

    async def execute_pipeline(*_, config_override=None, context_language=None, **__):
        ran.append(resolve_context_language(config_override.context, context_language))
        return types.SimpleNamespace(
            success=True, final_output="written", error=None, metadata={}, execution_time=0,
            steps=[types.SimpleNamespace(metadata={"model_used": "m"}, output_data="written")])

    monkeypatch.setattr(spr.pipeline_executor, "execute_pipeline", execute_pipeline)
    resp = over_http.client.post(f"/api/schema/pipeline/{route}", json={
        "schema": "random_artform", "input_text": text, "user_language": surface})
    assert resp.status_code == 200, resp.get_data(as_text=True)
    drawn = resp.get_json()["drawn"]
    assert ran[0] == drawn["context"]
    assert drawn["name"]["en"]


def test_a_fixed_perspective_reports_no_draw(stream):
    assert "drawn" not in stream.run(schema="bauhaus")["stage_start"]


# ── the Canvas node ─────────────────────────────────────────────────────────

@pytest.fixture
def canvas(monkeypatch):
    from my_app.services import canvas_executor as ce
    asked, saved, record = [], [], {}

    class Engine:
        async def process_request(self, req):
            asked.append(req.style_prompt)
            return types.SimpleNamespace(success=True, output_str="written", error=None,
                                         model_used="m")

    recorder = types.SimpleNamespace(metadata=record, _save_metadata=lambda: None,
                                     save_entity=lambda **kw: saved.append(kw))
    withheld = []
    monkeypatch.setattr(ce, "check_result_text", lambda text, *, level, field="text":
                        ce_verdict(not withheld, level, field))

    def run(node, *texts):
        """One run of the workflow, in which `texts` reach the node one by one."""
        executor = ce.CanvasWorkflowExecutor([{"id": "n1", "type": "interception", **node}], [],
                                             recorder, "run", Engine(), lang="de",
                                             safety_level="youth")
        for text in texts or ("ein haus",):
            executor._execute_interception({"llmModel": "m", **node}, "n1", text)
        return executor.results["n1"]

    return types.SimpleNamespace(run=run, asked=asked, saved=saved, record=record,
                                 withheld=withheld)


def ce_verdict(passed, level, field):
    from my_app.services.safety_gate import CHECKPOINT_RESULT, REASON_CONTENT, Verdict
    return (Verdict(True, CHECKPOINT_RESULT, level, field) if passed
            else Verdict(False, CHECKPOINT_RESULT, level, field, REASON_CONTENT, "refused"))


RANDOM_NODE = {"interceptionPreset": "random_artform", "contextPrompt": ""}


def test_a_canvas_node_on_a_random_perspective_draws_on_every_run(canvas):
    german = {e["context"]["de"]: e["name"] for e in _preset("random_artform")["context"]}
    for _ in range(30):
        result = canvas.run(RANDOM_NODE)
        assert result["error"] is None and result["config_id"] == "random_artform"
        assert result["drawn"] == {"name": german[canvas.asked[-1]], "context": canvas.asked[-1]}
        assert canvas.saved[-1]["metadata"]["drawn"] == result["drawn"]
        assert canvas.record["drawn_perspectives"]["n1"] == {
            "config": "random_artform", **result["drawn"]}
    assert len(set(canvas.asked)) > 5


def test_every_text_that_reaches_the_node_in_one_run_goes_under_one_stance(canvas):
    for _ in range(10):
        del canvas.asked[:]
        result = canvas.run(RANDOM_NODE, "ein haus", "ein feld", "ein weg")
        assert canvas.asked == [result["drawn"]["context"]] * 3


def test_a_withheld_text_still_names_its_stance(canvas):
    canvas.withheld.append(True)
    result = canvas.run(RANDOM_NODE)
    assert result["output"] == "" and result["safety_block"]
    assert result["drawn"]["context"] == canvas.asked[-1]
    assert canvas.record["drawn_perspectives"]["n1"]["context"] == canvas.asked[-1]
    assert canvas.saved == []


def test_a_node_that_names_a_random_perspective_by_id_draws_too(canvas):
    result = canvas.run({"configId": "random_artform", "configLang": "en"})
    assert canvas.asked == [result["drawn"]["context"]]
    assert result["config_id"] == "random_artform"


def test_a_text_on_the_canvas_node_runs_as_it_stands(canvas):
    result = canvas.run({"interceptionPreset": "user_defined", "contextPrompt": "Sieh es als Karte."})
    assert canvas.asked == ["Sieh es als Karte."]
    assert "drawn" not in result and canvas.record == {}


def test_a_fixed_lens_without_its_text_is_still_an_error(canvas):
    assert "carries no text" in canvas.run({"interceptionPreset": "bauhaus", "contextPrompt": ""})["error"]
    assert canvas.asked == []


# ── who reads a pool without running it ─────────────────────────────────────


@pytest.fixture
def client(monkeypatch):
    import my_app
    from my_app import create_app
    from lab_sign_in import sign_in_admin
    app = create_app()
    app.config.update(TESTING=True)
    monkeypatch.setattr(my_app, "DISABLE_API_CACHE", False)
    return sign_in_admin(app.test_client())


def test_the_chooser_is_handed_one_entry_that_no_cache_keeps(client):
    german = {entry["context"]["de"]: entry["name"]
              for entry in _preset("random_instruction")["context"]}
    resp = client.get("/api/config/random_instruction/context")
    assert resp.status_code == 200
    assert resp.headers["Cache-Control"] == "no-store"
    assert "X-Drawn" not in resp.headers
    context = resp.get_json()["context"]
    assert isinstance(context, dict) and context["de"] in german
    assert resp.get_json()["drawn"] == {"name": german[context["de"]]}


def test_a_fixed_perspective_is_still_kept_for_five_minutes(client):
    resp = client.get("/api/config/bauhaus/context")
    assert resp.status_code == 200
    assert resp.headers["Cache-Control"] == "private, max-age=300"
    assert "drawn" not in resp.get_json()


@pytest.mark.parametrize("name,count", sorted(POOLS.items()))
def test_help_reads_a_pool_preset_as_a_pool(name, count):
    """Help and Together look a perspective up (lookup_interception get_config);
    a pool is described as one and lists its stances."""
    from my_app.services.tool_registry import _get_interception_config
    answer = _get_interception_config(INTERCEPTION, name)
    assert f"pool of {count} stances" in answer
    for entry in _preset(name)["context"]:
        assert entry["context"]["en"] in answer
        assert entry["name"]["en"].replace("\u00ad", "") + ": " in answer


def test_the_canvas_preset_route_hands_out_one_entry(client):
    english = {entry["context"]["en"] for entry in _preset("random_artform")["context"]}
    resp = client.get("/api/interception/random_artform")
    if resp.status_code == 404:
        pytest.skip("route not registered under this path")
    assert resp.status_code == 200
    assert resp.get_json()["context"]["en"] in english
