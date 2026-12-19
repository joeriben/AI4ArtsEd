#!/usr/bin/env python3
"""The agents make new pictures from pictures of the conversation.

Since 2026-12-19 Together and Contesting offer FLUX 3 Image Klein with pictures
(`flux3_multi`). Together names the pictures in `generate_media`, by the ids the
conversation lists them with; Contesting names them in its marker, which the
page reads (ai_persona.pictures.spec.ts). Both pages hand the names to the
generation stream, which resolves them, writes the adaption to them and hands
both to the model (`adapt_to_pictures`), as a node of the Canvas does.

The models, the checks and stage 4 are stand-ins.

Run: python3 -m pytest devserver/tests/test_agent_pictures.py -q
"""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config
from my_app.routes import chat_routes, schema_pipeline_routes as spr
from my_app.services.safety_gate import (
    CHECKPOINT_BEFORE_MODEL, CHECKPOINT_INTAKE, REASON_PERSONAL_DATA, Verdict)
from my_app.services.tool_registry import get_tool_registry, picture_refs
from my_app.utils import media_ref
from my_app.utils.media_ref import MediaRefError, resolve_named_picture
from test_chat_checks import answer, app_ctx, call, gate, plays, turn  # noqa: F401
from test_sse_silent_windows import Opened, StubRecorder, _wire_the_generation
from test_sse_transport_sites import event_names, event_payloads
from test_streamed_run_records_its_prompt import Card

BROUGHT = "0f0e0d0c-1111-4222-8333-444455556666"
FOREIGN = "0f0e0d0c-9999-4222-8333-444455556666"


@pytest.fixture
def pictures(tmp_path, monkeypatch):
    """Two uploads and the picture of one run, resolved as on the server."""
    uploads = tmp_path / "uploads_tmp"
    uploads.mkdir()
    for upload_id in (BROUGHT, FOREIGN):
        (uploads / f"{upload_id}.png").write_bytes(b"an upload")
    made = tmp_path / "run_1" / "final" / "made.png"
    made.parent.mkdir(parents=True)
    made.write_bytes(b"a picture of a run")

    def from_run(run_id, kind, index, ref, level):
        if run_id != "run_1":
            raise MediaRefError(f"no run record for '{run_id}' (ref: {ref})")
        return made

    monkeypatch.setattr(config, "UPLOADS_TMP_DIR", uploads)
    monkeypatch.setattr(media_ref, "_from_run", from_run)
    return {"upload": uploads / f"{BROUGHT}.png", "run": made}


# --- Together's tool ------------------------------------------------------

def offer(**args):
    return get_tool_registry().execute(
        "generate_media", {"prompt": "the cat as a bronze sculpture", **args},
        context={"brought_upload_ids": [BROUGHT]}, level="adult")


def test_an_image_is_offered_from_a_run_and_an_upload(pictures):
    said = offer(config_id="flux3_multi", image_refs=["run_1", BROUGHT.upper()])
    assert said.startswith("Queued"), said
    assert f"made from 2 pictures: run_1, {BROUGHT}" in said


@pytest.mark.parametrize("args, why", [
    ({"config_id": "flux3_multi"}, "name them in image_refs"),
    ({"config_id": "flux3_multi", "image_refs": []}, "name them in image_refs"),
    ({"config_id": "flux3_multi", "image_refs": [FOREIGN]}, "not among the pictures"),
    ({"config_id": "flux3_multi", "image_refs": ["run_2"]}, "no run record"),
    ({"config_id": "flux3_multi", "image_refs": ["/etc/passwd"]}, "no run_id and no upload_id"),
    ({"config_id": "flux3_multi", "image_refs": [f"run_{n}" for n in range(11)]}, "at most 10"),
    ({"config_id": "sd35_large", "image_refs": ["run_1"]}, "reads no pictures"),
])
def test_what_does_not_fit_is_told_to_the_model(pictures, args, why):
    said = offer(**args)
    assert said.startswith("Error") and why in said


def test_a_model_may_write_one_string_and_name_a_picture_twice():
    assert picture_refs(f"run_aB1, {BROUGHT.upper()}, run_aB1") == ["run_aB1", BROUGHT]
    assert picture_refs(None) == [] and picture_refs({"a": 1}) == []


def test_a_path_is_taken_from_the_uploads_only(pictures, tmp_path):
    assert resolve_named_picture(str(pictures["upload"]), level="adult") == pictures["upload"]
    assert resolve_named_picture("/api/media/image/run_1/0", level="adult") == pictures["run"]
    elsewhere = tmp_path / "elsewhere.png"
    elsewhere.write_bytes(b"not handed over by anybody")
    with pytest.raises(MediaRefError):
        resolve_named_picture(str(elsewhere), level="adult")


# --- Together's turn ------------------------------------------------------

def together(**more):
    return {"message": "Mach daraus eine Bronze.",
            "context": {"resona_mode": True, "language": "de", "device_id": "t", **more}}


def test_the_pictures_travel_to_the_page_and_stay_out_of_the_journal(
        app_ctx, gate, pictures, monkeypatch):
    plays(monkeypatch,
          ([], answer("", call("generate_media", config_id="flux3_multi", prompt="eine Bronze",
                               image_refs=[BROUGHT, "run_1"]))),
          (["Hier."], answer("Hier.")))
    from my_app.services import resona_journal
    kept = {}
    monkeypatch.setattr(resona_journal, "_load_meta", lambda safe: {"journal_id": safe})
    monkeypatch.setattr(resona_journal, "_write_events_locked",
                        lambda safe, meta, device_id, pairs: [
                            kept.setdefault(kind, payload) and 1 for kind, payload in pairs])
    done = turn(together(sent_pictures=[BROUGHT]), level="adult")[-1]
    assert done["type"] == "done", done
    medium = done["generated_media"][0]
    assert medium["config_id"] == "flux3_multi"
    assert medium["image_refs"] == [BROUGHT, "run_1"]
    resona_journal.append_dialog_batch("wj_1", [("assistant", "Hier.")], "t", media_intents=[medium])
    assert set(kept["media_intent"]) - {"dialog_ref"} == {
        "intent_id", "config_id", "prompt", "motivation", "safety_level"}


def test_pictures_sent_with_messages_have_a_name(app_ctx, gate, pictures, monkeypatch):
    sent = []

    def model(**kwargs):
        sent.append(kwargs)
        yield ("result", answer("Gut."))

    monkeypatch.setattr(chat_routes, "call_chat_helper_stream", model)
    turn(together(sent_pictures=["no id", FOREIGN, BROUGHT]), level="adult")
    system = json.dumps(sent[0]["messages"][0], ensure_ascii=False)
    block = system[system.index("SENT WITH A MESSAGE ("):]
    assert block.index(BROUGHT) < block.index(FOREIGN), "newest first"
    assert "no id" not in block and "with this message" not in block


def test_the_picture_of_this_message_stands_first(pictures):
    ids = chat_routes._sent_picture_ids({"sent_pictures": [FOREIGN]}, str(pictures["upload"]))
    assert ids == [BROUGHT, FOREIGN]
    lines = chat_routes._build_resona_sent_pictures_context(ids, str(pictures["upload"])).split("\n")
    assert lines[-2:] == [f"- upload_id={BROUGHT} (with this message)",
                          f"- upload_id={FOREIGN} (with an earlier message)"]
    assert chat_routes._sent_picture_ids(None, "data:image/png;base64,AA/BB") == []


def test_a_medium_pulled_back_onto_the_table_carries_its_run():
    items = chat_routes._sanitize_recalled_items([
        {"kind": "media", "title": "Katze", "run_id": "run_1766_abcdef"},
        {"kind": "media", "title": "Hund", "run_id": "run 1\nnew line"},
        {"kind": "plan", "title": "Plan", "run_id": "run_1766_abcdef"}])
    assert [it.get("run_id") for it in items] == ["run_1766_abcdef", None, None]
    assert "Katze (run_id=run_1766_abcdef)" in chat_routes._build_resona_recalled_context(items)


# --- the run --------------------------------------------------------------

class Recorder(StubRecorder):
    def __init__(self):
        self.kept, self.errors = [], []

    def save_entity(self, entity_type, content, *a, **kw):
        self.kept.append((entity_type, content))

    def save_error(self, **kw):
        self.errors.append(kw)


def said(wire, name):
    """What the stream wrote under one event name."""
    return [p for n, p in zip(event_names(wire), event_payloads(wire)) if n == name]


@pytest.fixture
def run(monkeypatch, pictures):
    """One run of the stream: what each station was handed, and what came out."""
    seen = {"order": [], "recorder": Recorder(), "adaption": ({
        "success": True, "optimized_prompt": "Replace the cat with a bronze cat.",
        "model": "local/writer"}, 200)}
    _wire_the_generation(monkeypatch, Opened())

    def intake(fields, *, level):
        seen["order"].append("intake")
        return seen.get("intake") or Verdict(True, CHECKPOINT_INTAKE, level)

    def adaption(data, level, client_gone=None, pictures=None):
        seen["order"].append("adaption")
        seen["asked"] = {**data, "level": level, "pictures": pictures}
        return seen["adaption"]

    def check(texts, *, level, originals=(), images=(), **kw):
        seen["order"].append("check")
        seen["checked"] = {"texts": dict(texts), "images": dict(images)}
        return Verdict(True, CHECKPOINT_BEFORE_MODEL, level)

    async def stage4(**kw):
        seen["order"].append("stage4")
        seen["stage4"] = kw
        return {"success": True, "run_id": kw["run_id"], "loras": [],
                "media_output": {"media_type": "image", "url": "stand-in"}}

    monkeypatch.setattr(spr, "check_intake_texts", intake)
    monkeypatch.setattr(spr, "_run_optimize_prompt", adaption)
    monkeypatch.setattr(spr, "check_before_model", check)
    monkeypatch.setattr(spr, "execute_stage4_generation_only", stage4)
    monkeypatch.setattr(spr, "get_recorder", lambda **kw: seen["recorder"])
    monkeypatch.setattr(spr, "requests", Card())
    monkeypatch.setattr(spr, "_pictures_of_run", lambda *a, **kw: ([], None))
    monkeypatch.setattr(spr, "_load_adaption_chunk",
                        lambda name: "adaption_image_flux3" if name == "flux3_multi" else None)

    def start(**more):
        data = {"prompt": "the cat as a bronze", "output_config": "flux3_multi",
                "device_id": "stand-in-device", "adapt_to_pictures": True, **more}
        seen["wire"] = "".join(spr.execute_generation_streaming(data, "adult"))
        return seen

    seen["start"] = start
    return seen


def test_the_run_writes_its_adaption_to_the_named_pictures(run, pictures):
    seen = run["start"](input_image1=BROUGHT, input_image2="run_1")
    files = {"input_image1": str(pictures["upload"]), "input_image2": str(pictures["run"])}
    assert seen["order"] == ["intake", "adaption", "check", "stage4"]
    assert seen["asked"]["input_text"] == "the cat as a bronze"
    assert seen["asked"]["pictures"] == files
    # The check and the model read what the adaption wrote, with the same pictures.
    assert seen["checked"] == {"texts": {"prompt": "Replace the cat with a bronze cat."},
                               "images": files}
    assert seen["stage4"]["prompt"] == "Replace the cat with a bronze cat."
    assert seen["stage4"]["multi_images"] == files
    assert seen["stage4"]["seed"] is None
    # The run keeps both texts, and the page is told the second.
    assert seen["recorder"].kept[:2] == [
        ("sent_prompt", "the cat as a bronze"),
        ("optimized_prompt", "Replace the cat with a bronze cat.")]
    [done] = said(seen["wire"], "complete")
    assert done["adapted_prompt"] == "Replace the cat with a bronze cat."


def test_a_run_that_does_not_ask_for_it_is_left_alone(run):
    seen = run["start"](adapt_to_pictures=False, input_image1="/uploads/a.png")
    assert seen["order"] == ["intake", "check", "stage4"]
    assert seen["stage4"]["prompt"] == "the cat as a bronze"
    assert seen["stage4"]["multi_images"] == {"input_image1": "/uploads/a.png"}
    [done] = said(seen["wire"], "complete")
    assert "adapted_prompt" not in done


@pytest.mark.parametrize("more, why", [
    ({}, "none is named"),
    ({"input_image1": "run_2"}, "input_image1 could not be read: no run record"),
    ({"input_image1": "run_1", "output_config": "sd35_large"}, "no adaption that reads pictures"),
])
def test_a_run_without_fitting_pictures_ends_with_the_reason(run, more, why):
    seen = run["start"](**more)
    assert seen["order"] == []
    [error] = said(seen["wire"], "error")
    assert why in error["message"]


def test_a_failed_adaption_ends_the_run_with_its_cause(run):
    run["adaption"] = ({"success": False, "error": "the card is taken",
                        "busy": {"reason": "queue_full", "waiting": 3}}, 500)
    seen = run["start"](input_image1="run_1")
    assert seen["order"] == ["intake", "adaption"]
    [error] = said(seen["wire"], "error")
    assert error["message"] == "the card is taken"
    assert error["code"] == "gpu_busy"


def test_a_withheld_adaption_ends_the_run_as_a_block(run):
    block = Verdict(False, CHECKPOINT_INTAKE, "adult", "optimized_prompt",
                    REASON_PERSONAL_DATA, "a name on a sign").block()
    run["adaption"] = ({"success": False, "status": "blocked", "error": "a name on a sign",
                        "safety_block": block}, 403)
    seen = run["start"](input_image1="run_1")
    assert seen["order"] == ["intake", "adaption"]
    [blocked] = said(seen["wire"], "blocked")
    assert blocked["safety_block"] == block
    assert seen["recorder"].errors[0]["error_type"] == "safety_blocked"
    assert not said(seen["wire"], "error")


def test_a_refused_prompt_asks_no_adaption(run):
    run["intake"] = Verdict(False, CHECKPOINT_INTAKE, "adult", "prompt",
                            REASON_PERSONAL_DATA, "a name")
    seen = run["start"](input_image1="run_1")
    assert seen["order"] == ["intake"]
    assert len(said(seen["wire"], "blocked")) == 1
