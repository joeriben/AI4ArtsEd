"""The store of standard outputs (my_app/services/standard_outputs.py).

What is held here: what may be kept is decided by the platform's own inputs and
seeds and never by a request; a kept run is answered without the card; a changed
parameter, a drawn seed, a foreign text, a picture or an adapter runs; a broken
entry costs a run and no answer.
"""
import asyncio
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from my_app.services import comfyui_ws_client as ws
from my_app.services import standard_outputs as so

REPO = Path(__file__).resolve().parents[2]
CATALOGUE = json.loads(so.CATALOGUE_FILE.read_text(encoding="utf-8"))
HOUSE = CATALOGUE["instruments"]["presets"]["en"]["house"]
SEED = CATALOGUE["instruments"]["standard_seed"]


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setenv("AI4ARTSED_STANDARD_OUTPUTS_DIR", str(tmp_path / "store"))
    monkeypatch.setitem(so._written, "bytes", None)
    return tmp_path / "store"


def _graph(prompt=HOUSE, seed=SEED, steps=25, prefix="ComfyUI"):
    return {
        "1": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt}, "_meta": {"title": "Positive"}},
        "2": {"class_type": "KSampler", "inputs": {"seed": seed, "steps": steps, "positive": ["1", 0]}},
        "3": {"class_type": "SaveImage", "inputs": {"images": ["2", 0], "filename_prefix": prefix}},
    }


class _Card:
    """Stands where submit_and_track goes to ComfyUI and counts its runs."""

    def __init__(self, data=b"picture"):
        self.runs = 0
        self.data = data

    def client(self):
        card = self

        class Client:
            @so.through_the_store
            async def submit_and_track(self, workflow, timeout=None, on_progress=None, before_submit=None):
                card.runs += 1
                await asyncio.sleep(0.01)
                return ws.GenerationResult(
                    prompt_id="p", execution_time=7.5, model_used="a model",
                    outputs_metadata={"3": {"images": []}},
                    media_files=[ws.MediaFile(data=card.data, filename="a.png", media_type="image",
                                              node_id="3", meta={"k": 1})])
        return Client()


def _run(client, workflow, texts=(HOUSE,), foreign=False, **kw):
    with so.standard_run(texts, foreign=foreign) as run:
        return asyncio.run(client.submit_and_track(workflow, **kw)), run


def test_a_second_identical_run_is_answered_without_the_card(store):
    card = _Card()
    client = card.client()
    first, run = _run(client, _graph())
    assert run.computed == 1 and run.record()["stored"] is False
    heard = []
    second, run = _run(client, _graph(prefix="another_name"), on_progress=heard.append)
    assert card.runs == 1
    assert run.record()["stored"] is True and run.record()["seconds"] == 7.5
    assert second.media_files[0].data == first.media_files[0].data
    assert second.media_files[0].meta == {"k": 1} and second.model_used == "a model"
    assert second.execution_time == 7.5 and heard[-1].overall_percent == 1.0


@pytest.mark.parametrize("workflow, texts, foreign", [
    (_graph(steps=26), (HOUSE,), False),                         # another parameter
    (_graph(seed=987654321), (HOUSE,), False),                   # a drawn seed
    (_graph(prompt="mein Garten"), ("mein Garten",), False),     # a person's text
    (_graph(), (HOUSE, "mein Garten"), False),                   # one of two texts
    (_graph(), (HOUSE,), True),                                  # a picture or an adapter
    (_graph(), (), False),                                       # no text at all
])
def test_any_other_run_goes_to_the_card(store, workflow, texts, foreign):
    card = _Card()
    client = card.client()
    _run(client, _graph())
    _run(client, workflow, texts, foreign)
    assert card.runs == 2


@pytest.mark.parametrize("workflow, texts, foreign", [
    (_graph(seed=987654321), (HOUSE,), False),
    (_graph(prompt="mein Garten"), ("mein Garten",), False),
    (_graph(), (HOUSE,), True),
])
def test_nothing_a_person_writes_or_draws_is_kept(store, workflow, texts, foreign):
    _run(_Card().client(), workflow, texts, foreign)
    assert not list(store.rglob("entry.json"))


def test_a_run_outside_a_standard_run_never_meets_the_store(store):
    card = _Card()
    client = card.client()
    _run(client, _graph())
    asyncio.run(client.submit_and_track(_graph()))
    assert card.runs == 2


def test_a_broken_entry_costs_a_run_and_is_made_anew(store):
    card = _Card()
    client = card.client()
    _run(client, _graph())
    next(store.rglob("0.png")).write_bytes(b"torn")
    result, _ = _run(client, _graph())
    assert card.runs == 2 and result.media_files[0].data == b"picture"
    _run(client, _graph())
    assert card.runs == 2


def test_a_run_without_bytes_is_not_kept(store):
    _run(_Card(data=b"").client(), _graph())
    assert not list(store.rglob("entry.json"))


def test_devices_pressing_at_once_ask_the_card_for_one_picture(store):
    card = _Card()
    client = card.client()

    async def all_of_them():
        return await asyncio.gather(*(client.submit_and_track(_graph()) for _ in range(5)))

    with so.standard_run((HOUSE,)):
        results = asyncio.run(all_of_them())
    assert card.runs == 1 and len({r.media_files[0].data for r in results}) == 1


def test_a_failed_run_leaves_the_way_free(store):
    class Broken:
        @so.through_the_store
        async def submit_and_track(self, workflow):
            raise RuntimeError("the card is gone")

    with pytest.raises(RuntimeError):
        _run(Broken(), _graph())
    card = _Card()
    _run(card.client(), _graph())
    assert card.runs == 1 and not so._under_way


def test_the_store_is_refused_inside_the_working_tree(monkeypatch):
    monkeypatch.setenv("AI4ARTSED_STANDARD_OUTPUTS_DIR", str(REPO / "exports" / "standard"))
    assert so.root() is None


def test_the_ceiling_holds(store, monkeypatch):
    monkeypatch.setattr(so, "MAX_BYTES", 3)
    _run(_Card().client(), _graph())
    assert not list(store.rglob("entry.json"))


def test_the_code_of_an_own_node_belongs_to_the_key(store, monkeypatch):
    graph = {**_graph(), "9": {"class_type": "AI4ArtsEdKeepLatent", "inputs": {}}}
    before = so.graph_key(graph)
    assert so.node_code("AI4ArtsEdKeepLatent") and not so.node_code("KSampler")
    monkeypatch.setattr(so, "node_code", lambda c: "changed" if c.startswith("AI4") else "")
    assert so.graph_key(graph) != before


def test_every_own_node_the_chunks_name_is_found():
    """A node whose file is not found would leave its code out of the key."""
    named = set()
    for path in (REPO / "devserver" / "schemas" / "chunks").glob("*"):
        if path.suffix not in (".json", ".py"):
            continue
        text = path.read_text(encoding="utf-8")
        named |= {c for c in so._node_files() if f'"{c}"' in text or f"'{c}'" in text}
    assert {"AI4ArtsEdAttentionCapture", "AI4ArtsEdKeepLatent"} <= named


def test_a_file_loaded_by_name_belongs_to_the_node(tmp_path):
    (tmp_path / "beside.py").write_text("X = 1\n")
    (tmp_path / "node.py").write_text('"""beside.py"""\nimport os\nPATH = os.path.join(HERE, "beside.py")\n')
    code, beside = so._module_code(tmp_path / "node.py")
    assert beside == (tmp_path / "beside.py",)
    assert "type_params" not in code and "=None" not in code


def test_an_unreadable_store_costs_a_run_and_no_request(store):
    card = _Card()
    client = card.client()
    _run(client, _graph())
    store.chmod(0)
    try:
        result, _ = _run(client, _graph())
        assert card.runs == 2 and result.media_files[0].data == b"picture"
        assert so.kept_text("variants", [HOUSE]) is None and not so.is_standard_text("mein Garten")
        with so.marked_run(True):
            assert so.kept_bytes("mean", {"a": 1}) is None
    finally:
        store.chmod(0o755)


def test_half_an_entry_is_made_anew(store):
    card = _Card()
    client = card.client()
    _run(client, _graph())
    next(store.rglob("entry.json")).unlink()
    _run(client, _graph())
    _run(client, _graph())
    assert card.runs == 2


def test_a_full_store_does_not_queue_the_devices(store, monkeypatch):
    monkeypatch.setattr(so, "MAX_BYTES", 3)
    under_way, most = 0, 0

    class Client:
        @so.through_the_store
        async def submit_and_track(self, workflow):
            nonlocal under_way, most
            under_way += 1
            most = max(most, under_way)
            await asyncio.sleep(0.05)
            under_way -= 1
            return ws.GenerationResult(prompt_id="p", execution_time=1.0, media_files=[
                ws.MediaFile(data=b"picture", filename="a.png", media_type="image")])

    async def all_of_them():
        return await asyncio.gather(*(Client().submit_and_track(_graph()) for _ in range(5)))

    with so.standard_run((HOUSE,)):
        asyncio.run(all_of_them())
    assert most == 4


def test_a_refused_kept_variant_is_replaced_for_this_press(store, monkeypatch):
    from types import SimpleNamespace
    from my_app.routes import chat_routes
    from my_app.routes import mean_images_routes as mean
    so.keep_text("variants", [HOUSE], ["one house", "two houses", "three houses"])

    def check(text, **_):
        return SimpleNamespace(passed=text != "two houses", reason="", block=lambda: {}, field="")

    for name in ("check_result_text", "check_english_before_model", "check_intake"):
        if hasattr(mean, name):
            monkeypatch.setattr(mean, name, check)
    monkeypatch.setattr(chat_routes, "call_chat_helper",
                        lambda *a, **k: {"content": '["four houses"]'})
    payload, status = mean._run_variants({"prompt": HOUSE, "translation_en": HOUSE, "n": 4}, "kids")
    assert status == 200 and payload["variants"] == [HOUSE, "one house", "three houses", "four houses"]
    assert so.kept_text("variants", [HOUSE]) == ["one house", "two houses", "three houses"]


def test_kept_texts_become_the_platforms_own(store):
    assert not so.is_standard_text("a house, reworded")
    so.keep_text("variants", [HOUSE], ["a house, reworded"])
    assert so.kept_text("variants", [HOUSE]) == ["a house, reworded"]
    assert so.is_standard_text("a house, reworded")
    so.keep_text("variants", ["mein Garten"], ["a garden"])
    assert so.kept_text("variants", ["mein Garten"]) is None and not so.is_standard_text("a garden")


def test_scores_are_kept_prompt_by_prompt(store, monkeypatch):
    from my_app.services import text_probes as probes
    asked = []

    def node(class_type, inputs, workload):
        prompts = json.loads(inputs["prompts"])
        asked.append(prompts)
        return {"result": json.dumps({"option_ids": [5, 6],
                                      "scores": [[-float(len(p)), -0.25] for p in prompts]})}

    monkeypatch.setattr(probes, "_run_node", node)
    first = probes._scores("folder", ["a", "bb"], [" A", " B"], "w")
    again = probes._scores("folder", ["bb", "ccc", "a"], [" A", " B"], "w")
    assert asked == [["a", "bb"], ["ccc"]]
    assert first["scores"] == [[-1.0, -0.25], [-2.0, -0.25]]
    assert again["scores"] == [[-2.0, -0.25], [-3.0, -0.25], [-1.0, -0.25]]
    probes._scores("another", ["a"], [" A", " B"], "w")
    assert asked[-1] == ["a"]


def test_every_ready_made_prompt_has_the_english_wording():
    for texts in CATALOGUE["instruments"]["presets"].values():
        for name, text in texts.items():
            assert so.english_of(text) == CATALOGUE["instruments"]["presets"]["en"][name]


def test_the_english_of_a_ready_made_prompt_is_never_a_models(store):
    german = CATALOGUE["instruments"]["presets"]["de"]["house"]
    so.keep_text("translation", [german], "a model's reading of it", "en")
    so.keep_text("translation", [german], "une maison", "fr")
    assert so.kept_translation(german, "en") == HOUSE
    assert so.kept_translation(german, "fr") == "une maison"
    assert so.kept_translation("mein Garten", "en") is None


@pytest.mark.skipif(not (REPO / "public/ai4artsed-frontend/node_modules/esbuild").exists()
                    or shutil.which("node") is None, reason="the frontend is not installed here")
def test_the_catalogue_is_what_the_frontend_carries():
    done = subprocess.run(["node", str(REPO / "scripts/build_standard_inputs.mjs"), "--check"],
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
