#!/usr/bin/env python3
"""Transport-level execution phase frames (`note_phase` -> `event: run_phase`)."""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from flask import Flask, Response, stream_with_context
from my_app.services import streaming_response as SR


def phases_in(text: str):
    out = []
    for block in text.split("\n\n"):
        if not block.startswith("event: run_phase"):
            continue
        line = [ln for ln in block.split("\n") if ln.startswith("data: ")][0]
        out.append(json.loads(line[len("data: "):]))
    return out


def test_phase_transitions_flush_immediately_without_waiting_for_heartbeat_interval():
    """Even with a 10 s heartbeat interval, phase transitions flush onto the wire immediately."""
    def events():
        SR.note_phase("thinking", step=1, count=0)
        time.sleep(0.02)
        SR.note_phase("searching", step=1, count=0)
        time.sleep(0.02)
        SR.note_phase("reading", step=1, count=2)
        time.sleep(0.02)
        SR.note_phase("writing", step=2, count=2)
        yield {"type": "token", "text": "Antwort"}
        SR.note_phase(None)
        yield {"type": "done", "reply": "Antwort"}

    app = Flask(__name__)

    @app.post("/stream")
    def stream():
        return Response(
            stream_with_context(
                SR.events_with_heartbeat(
                    events(),
                    label="TEST-PHASE",
                    frame=lambda ev: "data: " + json.dumps(ev) + "\n\n",
                    interval=10.0,
                )
            ),
            mimetype="text/event-stream",
        )

    started = time.monotonic()
    res = app.test_client().post("/stream", json={})
    elapsed = time.monotonic() - started
    assert elapsed < 1.0
    seen = [p["phase"] for p in phases_in(res.get_data(as_text=True))]
    assert "thinking" in seen
    assert "searching" in seen
    assert "reading" in seen
    assert "writing" in seen
    assert seen[-1] is None


def test_routes_without_phase_never_emit_run_phase_frames():
    def work():
        return {"ok": True}, 200

    app = Flask(__name__)

    @app.post("/plain")
    def plain():
        return SR.sse_response(SR.streamed_answer(work, label="PLAIN", interval=0.02))

    raw = app.test_client().post("/plain", json={"enable_streaming": True}).get_data(as_text=True)
    assert phases_in(raw) == []
    assert ": heartbeat" in raw
