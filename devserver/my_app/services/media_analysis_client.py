"""
Media Analysis client — the readers of the platform's node, run by ComfyUI.

Every reading is one prompt of the node ai4artsed_media_reading
(comfyui_nodes/ai4artsed_comfyui/): the file is put into ComfyUI's input
directory (services/llm_client.upload_input), the node is queued and tracked
the way a local language model is (llm_client.run_node), and the copy is
taken out of that directory again once the run has ended. Which reader
answers which task -- MiDashengLM for a recording, HeartTranscriptor for
the words, CLAP and MuQ-MuLan for the ranking, the vision model for a
picture or a video -- and what each is told is the reading block of the
table config/local_media_weights.json (services/local_media_weights). One
reading is no text: score_video asks the video reader one yes/no question
for the safety check at the result and gets the probability of yes. Until
stage 6 of the move to ComfyUI this posted to the GPU
service's /api/analysis/* stations; the methods are the ones the callers
had then (the cover band's chain, the VLM comparison, the flow's reading of
a run's sound or video).

Same shape as before: synchronous, one method per reading, no business
logic. The DevServer orchestrates; this only carries.

What comes back is not what it looks like, and callers have to carry that
into whatever they show:

- transcribe() on audio with no words in it does not return an empty string.
  It returns a short, fluent, confident sentence. Room noise produced
  "1. No triggerpull is required."; digital silence produced "you".
- tag() has no abstain. Cosine similarity always yields an order, so silence
  is ranked as confidently as a song. A result is "the best match inside the
  list we passed", never "what this is".

Measured 2026-08-05, see docs/analysis/HEARTTRANSCRIPTOR_raumaufnahme_test_2026-08-04.md.
"""

import json
import logging
import os
import uuid
from contextvars import ContextVar
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

NODE_CLASS = "ai4artsed_media_reading"
STATION = "media_reading"

# Why the last call came back empty, for the caller that has to say something.
# A ContextVar rather than an attribute: the client is one shared object and
# the requests arrive on independent threads, so an attribute would hand one
# caller another caller's reason.
LAST_REASON: "ContextVar[str]" = ContextVar("analysis_last_reason", default="")
# And the HTTP status that says which side it was (llm_client.node_failure_status).
LAST_STATUS: "ContextVar[int]" = ContextVar("analysis_last_status", default=500)


def last_reason() -> str:
    """What went wrong in the last call on this thread, in words to show."""
    return LAST_REASON.get("")


def last_status() -> int:
    """The status a route answers the last failure of this thread with."""
    return LAST_STATUS.get(500)


class MediaAnalysisClient:
    """The readers on ComfyUI, through the platform's node."""

    def __init__(self):
        pass

    # ------------------------------------------------------------------
    # The one way every reading goes.

    def _read(self, task: str, path: str, reader: Optional[str] = None,
              **inputs) -> Optional[Dict[str, Any]]:
        """One prompt of the node for `task` over the file at `path`: what the
        node wrote (its ui outputs), or None with the reason in LAST_REASON.
        The table's reader for `task` runs it, or the one for `reader` where a
        task is put to the reader of another (video_check, to the video
        reader).

        The file goes up under a name of its own, so that two readings of
        files that share a name never overwrite each other, and comes down
        again whichever way the run ended: a recording of people has no
        business lying in ComfyUI's input directory past its reading.
        """
        import asyncio
        from concurrent.futures import ThreadPoolExecutor
        from my_app.services import local_media_weights, llm_client
        from my_app.services.comfyui_ws_client import (
            ComfyUIUploadError,
            get_comfyui_ws_client,
            upload_name,
        )
        from my_app.services.gpu_lease_client import CURRENT_GPU_LEASE
        from my_app.services.llm_client import LLMClient, node_failure_status, upload_input
        LAST_REASON.set("")
        LAST_STATUS.set(500)
        try:
            alias, model_dir = local_media_weights.reader_dir(reader or task)
        except KeyError as e:
            logger.error(f"[ANALYSIS-CLIENT] {task}: {e}")
            LAST_REASON.set(f"No reader is configured for {reader or task}.")
            return None
        try:
            with open(path, "rb") as f:
                data = f.read()
        except OSError as e:
            logger.error(f"[ANALYSIS-CLIENT] {task}: cannot read {path}: {e}")
            LAST_REASON.set("The file to read could not be opened.")
            return None

        defer_to_lease = (
            CURRENT_GPU_LEASE.get() is None
            and upload_input is llm_client._DEFAULT_UPLOAD_INPUT
            and LLMClient.run_node.__func__ is llm_client._DEFAULT_RUN_NODE
        )
        if defer_to_lease:
            stored = upload_name(f"read{os.path.splitext(path)[1].lower() or '.bin'}")
            tok = llm_client._PENDING_INPUT_UPLOAD.set((data, stored))
            try:
                return LLMClient.run_node(
                    NODE_CLASS,
                    {"task": task, "model_name": model_dir, "file": stored, **inputs},
                )
            except ComfyUIUploadError as e:
                logger.error(f"[ANALYSIS-CLIENT] {task}: upload to ComfyUI failed: {e}")
                LAST_REASON.set(f"The file could not be handed to ComfyUI: {str(e)[:200]}")
                LAST_STATUS.set(node_failure_status(e))
                return None
            except Exception as e:
                reason = str(e) or type(e).__name__
                ran = inputs["model_name"] if "model_name" in inputs else alias
                logger.error(f"[ANALYSIS-CLIENT] {task} with {ran} failed: {reason}")
                LAST_REASON.set(reason[:300])
                LAST_STATUS.set(node_failure_status(e))
                return None
            finally:
                llm_client._PENDING_INPUT_UPLOAD.reset(tok)

        name = f"ai4artsed_read_{uuid.uuid4().hex}{os.path.splitext(path)[1].lower()}"
        try:
            stored = upload_input(data, name)
        except Exception as e:
            logger.error(f"[ANALYSIS-CLIENT] {task}: upload to ComfyUI failed: {e}")
            LAST_REASON.set(f"The file could not be handed to ComfyUI: {str(e)[:200]}")
            LAST_STATUS.set(node_failure_status(e))
            return None
        try:
            return LLMClient.run_node(NODE_CLASS, {"task": task, "model_name": model_dir,
                                                   "file": stored, **inputs})
        except Exception as e:
            reason = str(e) or type(e).__name__
            ran = inputs["model_name"] if "model_name" in inputs else alias
            logger.error(f"[ANALYSIS-CLIENT] {task} with {ran} failed: {reason}")
            LAST_REASON.set(reason[:300])
            LAST_STATUS.set(node_failure_status(e))
            if upload_input is llm_client._DEFAULT_UPLOAD_INPUT:
                try:
                    with ThreadPoolExecutor(max_workers=1) as pool:
                        pool.submit(
                            asyncio.run,
                            get_comfyui_ws_client().delete_uploaded_input(stored),
                        ).result()
                except Exception:
                    pass
            return None

    def is_available(self) -> bool:
        """Whether the readers can be asked at all: the station's library
        imports in ComfyUI's venv and a reader is installed."""
        from my_app.services import media_stations
        try:
            return media_stations.available(STATION)
        except Exception:
            return False

    # ------------------------------------------------------------------
    # The readings.

    def transcribe(self, path: str,
                   language: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """The words the model produces for this recording, and in what language.

        Returns {"text": str, "language": str | None}. The language is the
        model's own guess, made before any word was chosen -- see the note on
        transcribe in the package's _media_reading.
        """
        out = self._read("lyrics", path, language=language or "")
        if out is None:
            return None
        return {"text": str(out.get("text") or ""), "language": (out.get("language") or None)}

    def tag(self, path: str, labels: Optional[List[str]] = None,
            model: Optional[str] = None) -> Optional[List[Dict[str, Any]]]:
        """Full ranking of `labels` against the recording, best first.

        Returns the whole list including the tail -- what a model puts last is
        a statement about its own vocabulary, and the page shows it.

        `model` names which ranker answers, by its alias in the table. Left
        out, the table's reader for music_tags answers; the cover band names
        both of its machines explicitly, because the page says which one
        produced which list. `labels` left out is the table's vocabulary.
        """
        from my_app.services import local_media_weights
        inputs: Dict[str, Any] = {
            "labels": json.dumps(list(labels) if labels else local_media_weights.music_tag_vocabulary()),
            "center": local_media_weights.center_label_embeddings(),
        }
        if model:
            model_dir = local_media_weights.dir_name(model)
            if not model_dir:
                logger.error(f"[ANALYSIS-CLIENT] {model!r} is no ranker of the table")
                LAST_REASON.set(f"{model} is not a ranker this installation knows.")
                return None
            inputs["model_name"] = model_dir
        out = self._read("music_tags", path, **inputs)
        if out is None:
            return None
        try:
            tags = json.loads(out.get("tags") or "[]")
        except ValueError:
            LAST_REASON.set("The ranking came back unreadable.")
            return None
        return tags if isinstance(tags, list) else []

    def describe_image(self, path: str, prompt: Optional[str] = None) -> Optional[str]:
        """Reading of a still image by the table's image reader (the same
        weights as the video reading).

        The prompt is the caller's reading frame; without one the table's
        restrained default is used.
        """
        from my_app.services import local_media_weights
        out = self._read("image", path, prompt=prompt or local_media_weights.prompt("image"))
        return None if out is None else str(out.get("analysis") or "")

    def describe_image_stream(self, data: bytes, prompt: Optional[str] = None):
        """`describe_image`, handed on while it is written (UCD-965): yields
        what LLMClient.chat_stream yields, ("token", str) ..., then ("done",
        reason) or ("error", the cause in words).

        Takes the picture's bytes (JPEG) and not a file: they go up to
        ComfyUI with the prompt and come down with the run, and nothing is
        written on this side. The reading is ended through its run
        (generation_abort.ended_when_its_reader_leaves).
        """
        from my_app.services import local_media_weights
        from my_app.services.comfyui_ws_client import upload_name
        from my_app.services.llm_client import LLMClient
        try:
            _alias, model_dir = local_media_weights.reader_dir("image")
        except KeyError as e:
            logger.error(f"[ANALYSIS-CLIENT] image: {e}")
            yield ("error", "No reader is configured for image.")
            return
        stored = upload_name("read.jpg")
        yield from LLMClient.node_text_stream(
            NODE_CLASS,
            {"task": "image", "model_name": model_dir, "file": stored,
             "prompt": prompt or local_media_weights.prompt("image"), "stream": True},
            "analysis", upload=(data, stored))

    def describe_video(self, path: str, prompt: Optional[str] = None) -> Optional[str]:
        """Reading of a video by the table's video reader, frames sampled
        the way the station samples them."""
        from my_app.services import local_media_weights
        out = self._read("video", path, prompt=prompt or local_media_weights.prompt("video"))
        return None if out is None else str(out.get("analysis") or "")

    def score_video(self, path: str, system_prompt: str, prompt: str) -> Optional[float]:
        """The probability that the video reader answers yes to `prompt` about
        the video, or None with the reason in LAST_REASON.

        The safety check at the result asks it (safety_gate.check_result_video):
        the classifier takes no video, and the video reader is the model of
        this installation that watches one. None covers every way of not
        getting a number -- the reader not installed, the run broken, an
        answer that is neither yes nor no, a score that is no probability --
        and the caller blocks on it.
        """
        out = self._read("video_check", path, reader="video",
                         system_prompt=system_prompt, prompt=prompt)
        if out is None:
            return None
        value = out.get("score")
        # A JSON number only, between 0 and 1: true reads as 1.0 to float(),
        # a number outside the range (NaN as well) is no probability, and an
        # integer too large for a float is neither.
        try:
            probability = (not isinstance(value, bool) and isinstance(value, (int, float))
                           and 0.0 <= float(value) <= 1.0)
        except OverflowError:
            probability = False
        if not probability:
            logger.error(f"[ANALYSIS-CLIENT] video_check: the reader sent no probability ({value!r})")
            LAST_REASON.set("The video check sent back no probability.")
            return None
        return float(value)

    def describe(self, path: str, prompt: Optional[str] = None) -> Optional[str]:
        """Prose description of the recording (MiDashengLM).

        Used as a gate, not as a station: it is the only one of the three that
        answers "There is nothing." to an empty room. It also attributes gender
        and age to voices even when told not to, so its text must not be shown
        over recordings of people.
        """
        from my_app.services import local_media_weights
        out = self._read(
            "audio", path,
            prompt=prompt or local_media_weights.prompt("audio"),
            system_prompt=local_media_weights.prompt("audio_system"),
            trust_remote_code=local_media_weights.reader_trusts_remote_code("audio"))
        return None if out is None else str(out.get("analysis") or "")


_client: Optional[MediaAnalysisClient] = None


def get_media_analysis_client() -> MediaAnalysisClient:
    global _client
    if _client is None:
        _client = MediaAnalysisClient()
    return _client
