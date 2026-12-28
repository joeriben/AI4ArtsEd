#!/usr/bin/env python3
"""A picture's reading by the media table's reader is written as it goes and
ends with its reader (UCD-965).

/api/schema/compare/analyze-image serves two stations. The local language
models already wrote their reading piece by piece; the reader of the media
table (`media_analysis`, the node ai4artsed_media_reading) answered in one JSON
body even where a stream was asked for, and a request in one body cannot see
that its reader has left. Both stations now answer the stream, on one way:

- `stream: true` answers an event stream, and each paragraph passes the check
  at the result before it leaves; a refused one ends the reading.
- A reader who leaves cancels the reading's prompt at ComfyUI. The stream ends
  without an error and without a refusal: a stop is neither.
- A stop before the prompt went up sends nothing to ComfyUI; a stop after the
  end cancels nothing.
- The picture goes up with the reading's own prompt and with no other: the
  prompt of the check that reads the paragraphs does not carry it.
- Without `stream` the answer is the JSON body it was.
- The node publishes the pieces of a picture's reading under the prompt and the
  client that asked for it, and only where the workflow asks it to.

The ComfyUI client is a stand-in: nothing here reaches a running service.

Run: pytest devserver/tests/test_image_reading_ends_with_its_reader.py -q
"""
import base64
import json
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pytest

from my_app.routes import schema_pipeline_routes as R
from my_app.services import comfyui_ws_client as WS
from my_app.services import generation_abort as GA
from my_app.services import llm_client as LC
from my_app.services import local_media_weights
from my_app.services import media_analysis_client as MC

from test_image_reading_checks import (COMPARE, FIRST, INSTRUCTION, READING, SECOND,  # noqa: F401
                                       _frames, checks, client, reader)
from test_cache_booking import _Inputs, _Tok
from test_start_icon_cancel import _read_and_leave, _wait_for, comfyui  # noqa: F401
from test_video_check_reading import package  # noqa: F401

NODE = "ai4artsed_media_reading"
PROMPT_ID = "reading-1"


class Node:
    """The media reading's prompt at ComfyUI, in place of LLMClient._track.

    Publishes `pieces`, one by one. With `hold` it stands after them, as a
    model that is still writing, until its prompt is cancelled -- and then
    raises, as an interrupted prompt does."""

    def __init__(self, comfyui):
        self.comfyui = comfyui
        self.pieces = [FIRST, SECOND]
        self.whole = READING
        self.hold = False
        self.workflows = []
        self.uploads = []
        self.wrote = threading.Event()

    def __call__(self, workflow, on_progress=None, on_event=None):
        run_id = GA.CURRENT_RUN_ID.get()
        if run_id and GA.note_prompt(run_id, PROMPT_ID):
            raise RuntimeError("generation cancelled before queueing")
        try:
            self.workflows.append(workflow)
            self.uploads.append(LC._PENDING_INPUT_UPLOAD.get())
            if on_progress:
                on_progress(SimpleNamespace(event_type="submitted", prompt_id=PROMPT_ID))
            for piece in self.pieces:
                on_event(LC.TOKEN_EVENT, {"prompt_id": PROMPT_ID, "node": "1", "text": piece})
            self.wrote.set()
            if self.hold and self.comfyui.waiter(PROMPT_ID).wait(20.0):
                raise RuntimeError("Processing interrupted")
            return SimpleNamespace(prompt_id=PROMPT_ID, media_files=[], execution_time=0.1,
                                   outputs_metadata={LC.NODE_ID: {"analysis": [self.whole]}})
        finally:
            if run_id:
                GA.forget_prompt(run_id, PROMPT_ID)


@pytest.fixture
def node(monkeypatch, comfyui, reader):  # noqa: F811
    stand_in = Node(comfyui)
    monkeypatch.setattr(R, "_image_reader_backends", lambda: {"stand-in": "media_analysis"})
    monkeypatch.setattr(local_media_weights, "reader_dir",
                        lambda kind: ("stand-in", "owner--reader"))
    monkeypatch.setattr(LC.LLMClient, "_track", staticmethod(stand_in))
    return stand_in


def _ask(client, reader, **extra):  # noqa: F811
    return client.post(COMPARE, json={"image_path": reader.path, "model": "stand-in",
                                      "prompt": INSTRUCTION, **extra})


# ── the reading as it is written ────────────────────────────────────────────

def test_the_reading_is_streamed_paragraph_by_paragraph(client, checks, reader, node):  # noqa: F811
    response = _ask(client, reader, stream=True)
    assert response.mimetype == "text/event-stream"
    frames = _frames(response)
    assert [f["type"] for f in frames] == ["token", "token", "done"]
    assert "".join(f["text"] for f in frames if f["type"] == "token") == READING
    assert [(field, level) for field, _text, level in checks.result] == \
        [("description", "youth"), ("description", "youth")]
    assert "".join(text for _field, text, _level in checks.result) == READING
    (workflow,) = node.workflows
    inputs = workflow[LC.NODE_ID]["inputs"]
    assert workflow[LC.NODE_ID]["class_type"] == NODE
    assert inputs["task"] == "image" and inputs["model_name"] == "owner--reader"
    assert inputs["prompt"] == INSTRUCTION and inputs["stream"] is True


def test_a_refused_paragraph_ends_the_reading_and_does_not_leave(client, checks, reader, node):  # noqa: F811
    checks.refuse_result = SECOND
    frames = _frames(_ask(client, reader, stream=True))
    assert [f["type"] for f in frames] == ["token", "blocked"]
    assert SECOND not in json.dumps(frames)
    assert frames[1]["safety_block"]


def test_a_node_that_publishes_nothing_gives_its_text_checked_at_the_end(client, checks, reader, node):  # noqa: F811
    """A ComfyUI that still runs the package from before this change: it
    publishes no pieces. The whole text comes with the run, and passes the
    same check."""
    node.pieces = []
    frames = _frames(_ask(client, reader, stream=True))
    assert "".join(f["text"] for f in frames if f["type"] == "token") == READING
    assert frames[-1]["type"] == "done"
    assert "".join(text for _field, text, _level in checks.result) == READING

    checks.refuse_result = "description"
    frames = _frames(_ask(client, reader, stream=True))
    assert [f["type"] for f in frames] == ["blocked"]


def test_a_reader_that_fails_says_so(client, checks, reader, node, monkeypatch):  # noqa: F811
    def failing(workflow, on_progress=None, on_event=None):
        raise RuntimeError("ComfyUI execution error in ai4artsed_media_reading: no room")
    monkeypatch.setattr(LC.LLMClient, "_track", staticmethod(failing))
    frames = _frames(_ask(client, reader, stream=True))
    assert frames[-1]["type"] == "error" and "no room" in frames[-1]["error"]


def test_no_reader_configured_is_said_and_asks_nothing(node, monkeypatch):
    def none(kind):
        raise KeyError(kind)
    monkeypatch.setattr(local_media_weights, "reader_dir", none)
    items = list(MC.get_media_analysis_client().describe_image_stream(b"x", prompt="p"))
    assert items == [("error", "No reader is configured for image.")]
    assert node.workflows == []


# ── the picture goes up with its own prompt only ────────────────────────────

def test_the_picture_goes_up_with_the_reading_and_not_with_the_check(client, checks, reader, node,  # noqa: F811
                                                                     monkeypatch):
    """The check at the result asks a model of its own, from the thread that
    hands the paragraphs on. A picture left in that context would go up with
    the check's prompt."""
    in_the_check = []
    passing = checks.check_result_text

    def check(text, *, level, field="text"):
        in_the_check.append(LC._PENDING_INPUT_UPLOAD.get())
        return passing(text, level=level, field=field)

    monkeypatch.setattr(R, "check_result_text", check)
    frames = _frames(_ask(client, reader, stream=True))
    assert frames[-1]["type"] == "done"
    ((data, name),) = node.uploads
    assert data[:2] == b"\xff\xd8", "the picture goes up as the JPEG the route scaled it to"
    assert node.workflows[0][LC.NODE_ID]["inputs"]["file"] == name
    assert in_the_check == [None, None]
    assert LC._PENDING_INPUT_UPLOAD.get() is None


# ── the stop ────────────────────────────────────────────────────────────────

def test_leaving_ends_the_reading_at_comfyui(client, checks, reader, node, comfyui):  # noqa: F811
    """The press on the ring closes the stream while the model writes: its
    prompt is cancelled, and what had arrived was the finished paragraph."""
    node.hold = True
    with client.application.test_request_context(
            COMPARE, method="POST",
            json={"image_path": reader.path, "model": "stand-in", "prompt": INSTRUCTION, "stream": True}):
        response = R.compare_analyze_image()
        body = _read_and_leave(response, frames=2)
    assert FIRST.strip() in body
    assert _wait_for(lambda: comfyui.cancelled == [PROMPT_ID]), comfyui.cancelled
    assert len(node.workflows) == 1


@pytest.fixture
def source(node, reader, monkeypatch):  # noqa: F811
    """The reading's own source, as the shared transport is handed it: called
    with the signal of the reader's leaving, it gives the events themselves.
    What it gives after that signal would be written on, so it is read here
    to its end and not through a closed stream."""
    box = {}

    def transport(of_the_reading, **kwargs):
        box["source"] = of_the_reading
        return iter(())

    monkeypatch.setattr(R, "events_with_heartbeat", transport)
    picture = base64.b64encode(Path(reader.path).read_bytes()).decode()
    list(R._stream_image_reading("stand-in", "stand-in", INSTRUCTION, picture, "youth",
                                 station="media_analysis"))
    return box["source"]


def test_a_stopped_reading_is_neither_an_error_nor_a_refusal(source, node, checks, comfyui):  # noqa: F811
    node.hold = True
    gone = threading.Event()
    events = []
    worker = threading.Thread(target=lambda: [events.append(event) for event in source(gone)], daemon=True)
    worker.start()
    assert node.wrote.wait(10.0)
    assert _wait_for(lambda: len(events) == 1)
    gone.set()
    worker.join(20.0)
    assert not worker.is_alive(), "the reading did not end with its reader"
    assert [e["type"] for e in events] == ["token"]
    assert comfyui.cancelled == [PROMPT_ID]
    # The open paragraph was never finished, so nothing asked a check for it.
    assert [text for _field, text, _level in checks.result] == [FIRST]


def test_a_check_that_ends_with_its_reader_refuses_nothing(source, checks, monkeypatch):  # noqa: F811
    """The stop falls while the check reads a paragraph. What the check
    answers then is no verdict on the paragraph: neither the paragraph nor a
    refusal leaves."""
    gone = threading.Event()

    def check(text, *, level, field="text"):
        gone.set()
        checks.refuse_result = text
        return checks.check_result_text(text, level=level, field=field)

    monkeypatch.setattr(R, "check_result_text", check)
    assert list(source(gone)) == []


def test_a_stop_before_the_start_sends_nothing_to_comfyui(source, node, checks):  # noqa: F811
    gone = threading.Event()
    gone.set()
    assert list(source(gone)) == []
    assert node.workflows == [], "a stopped reading reached ComfyUI"
    assert checks.result == []


def test_a_stop_after_the_end_cancels_nothing(client, checks, reader, node, comfyui):  # noqa: F811
    response = _ask(client, reader, stream=True)
    assert _frames(response)[-1]["type"] == "done"
    response.close()
    assert not _wait_for(lambda: comfyui.cancelled, seconds=0.6)


# ── the answer in one body ──────────────────────────────────────────────────

def test_without_the_stream_the_answer_is_the_body_it_was(client, checks, reader, node, monkeypatch):  # noqa: F811
    seen = []

    def describe_image(self, path, prompt=None):
        seen.append(prompt)
        return READING

    monkeypatch.setattr(MC.MediaAnalysisClient, "describe_image", describe_image)
    response = _ask(client, reader)
    assert response.mimetype == "application/json"
    assert response.get_json()["description"] == READING
    assert seen == [INSTRUCTION] and node.workflows == []
    assert [field for field, _text, _level in checks.result] == ["description"]


# ── the node ────────────────────────────────────────────────────────────────

@pytest.fixture
def server(monkeypatch):
    """ComfyUI's websocket and the context of the prompt it executes."""
    sent = []
    instance = SimpleNamespace(client_id="the-client", last_prompt_id="another-prompt",
                               send_sync=lambda event, data, sid=None: sent.append((event, data, sid)))
    monkeypatch.setitem(sys.modules, "server",
                        SimpleNamespace(PromptServer=SimpleNamespace(instance=instance)))
    utils = SimpleNamespace(get_executing_context=lambda: SimpleNamespace(prompt_id=PROMPT_ID))
    monkeypatch.setitem(sys.modules, "comfy_execution", SimpleNamespace(utils=utils))
    monkeypatch.setitem(sys.modules, "comfy_execution.utils", utils)
    return sent


class _Writer:
    """A model that writes READING into the streamer it is handed."""
    config = SimpleNamespace()
    dtype = None

    def generate(self, **kw):
        for piece in (FIRST, SECOND):
            kw["streamer"].text_queue.put(piece)
        kw["streamer"].end()


@pytest.fixture
def written(package, server, monkeypatch, tmp_path):  # noqa: F811
    """The node on a picture, with a model that writes READING."""
    torch, read = package.torch, package.reading
    picture = tmp_path / "a.jpg"
    picture.write_bytes(b"x")
    built = SimpleNamespace(lock=threading.Lock(), tokenizer=_Tok(), config=SimpleNamespace(),
                            module=SimpleNamespace(hf=_Writer()), eos_ids=(0,), patcher=object())
    monkeypatch.setattr(package.node._media_files, "input_path", lambda name: str(picture))
    monkeypatch.setattr(read._local_llm, "get_built", lambda name, **k: built)
    monkeypatch.setattr(read._local_llm, "_on_card", lambda b, r: torch.device("cpu"))
    monkeypatch.setattr(read._local_llm, "_kv_cache_bytes", lambda config, tokens: tokens)
    monkeypatch.setattr(read, "_visual_inputs", lambda b, messages, video: _Inputs(
        input_ids=torch.zeros((1, 9), dtype=torch.long)))
    monkeypatch.setattr(read, "_window", lambda config: 4096)
    node = package.node.ai4artsed_media_reading()
    return lambda **kw: node.run("image", "owner--reader", "a.jpg", prompt="p", unique_id="7", **kw)


def test_the_node_publishes_the_reading_while_it_is_written(written, server):
    out = written(stream=True)
    assert out["ui"]["analysis"] == [READING]
    assert "".join(data["text"] for _event, data, _sid in server) == READING
    assert len(server) == 2
    for event, data, sid in server:
        assert event == LC.TOKEN_EVENT
        assert data["prompt_id"] == PROMPT_ID and data["node"] == "7"
        assert sid == "the-client"


def test_the_node_publishes_nothing_where_nobody_asked(written, server):
    out = written()
    assert out["ui"]["analysis"] == [READING]
    assert server == []


def test_the_nodes_switch_is_an_input_with_its_default_off(package):  # noqa: F811
    inputs = package.node.ai4artsed_media_reading.INPUT_TYPES()
    assert inputs["optional"]["stream"] == ("BOOLEAN", {"default": False})
    assert inputs["hidden"] == {"unique_id": "UNIQUE_ID"}
