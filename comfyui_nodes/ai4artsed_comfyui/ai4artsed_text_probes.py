"""The readings of the Latent Text Lab, as ComfyUI nodes.

The DevServer queues a prompt of one of these nodes for every run of the
coreference contrast, the BBQ probe and the Representation Engineering
surface (my_app/services/text_probes.py); the numbers come back through
/history as the node's ui output, one JSON text. In a workflow built in
ComfyUI the same JSON stands on the node's output.

The model is a folder under models/llm/, listed by name; what reads it is in
_text_probes.py, what holds it on the card in _local_llm.py.
"""
import json

from ._local_llm import installed_dirs
from . import _live_controls
from ._text_probes import LIVE_EVENT, option_scores, performed, prepare_axes, rep_engineering


def _json_list(text: str, what: str) -> list:
    try:
        parsed = json.loads(text)
    except ValueError as e:
        raise ValueError(f"{what} has to be a JSON list: {e}")
    if not isinstance(parsed, list):
        raise ValueError(f"{what} has to be a JSON list")
    return parsed


class ai4artsed_llm_option_scores:
    """After each prompt, the log-probability of each option as the next
    token. The DevServer builds the prompts and reads the numbers."""

    @classmethod
    def INPUT_TYPES(cls):
        dirs = installed_dirs()
        return {
            "required": {
                "llm_name": (dirs or ["(no model under models/llm)"],),
                # A JSON list of prompts, each ending where the answer begins.
                "prompts": ("STRING", {"multiline": True, "default": "[]"}),
                # A JSON list of the answer options as the model would write
                # them next, with their leading space.
                "options": ("STRING", {"multiline": False, "default": "[\" A\", \" B\"]"}),
            },
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("scores_json",)
    FUNCTION = "run"
    CATEGORY = "AI4ArtsEd"
    OUTPUT_NODE = True

    @classmethod
    def IS_CHANGED(cls, **kwargs):
        # Run every time it is queued. ComfyUI answers a prompt whose inputs
        # it has seen before from its cache, and a run of the same items on
        # the same model, the way a course repeats the vetted sixty, has to
        # reach the card to be a run.
        return float("nan")

    def run(self, llm_name, prompts, options):
        prompt_list = _json_list(prompts, "prompts")
        option_list = _json_list(options, "options")
        if not all(isinstance(p, str) for p in prompt_list):
            raise ValueError("every prompt has to be a string")
        if not all(isinstance(o, str) for o in option_list):
            raise ValueError("every option has to be a string")
        result = option_scores(llm_name, prompt_list, option_list)
        text = json.dumps(result)
        return {"ui": {"result": [text]}, "result": (text,)}


class ai4artsed_llm_rep_engineering:
    """Representation Engineering (Zou et al. 2023): the axis contrast pairs
    share in one layer, and generations with that axis added."""

    @classmethod
    def INPUT_TYPES(cls):
        dirs = installed_dirs()
        return {
            "required": {
                "llm_name": (dirs or ["(no model under models/llm)"],),
                # A JSON list of {"positive": ..., "negative": ...}.
                "contrast_pairs": ("STRING", {"multiline": True, "default": "[]"}),
                "seed": ("INT", {"default": 0, "min": 0, "max": 0xffffffffffffffff}),
            },
            "optional": {
                # The text that is projected onto the axis and continued
                # under it; empty reads the axis alone.
                "test_text": ("STRING", {"multiline": True, "default": ""}),
                # A JSON list of strengths, one generation each; 0 is the
                # untouched run.
                "alphas": ("STRING", {"multiline": False, "default": "[0]"}),
                # Which hidden state is read and steered. Empty is the middle
                # of the stack, where Zou et al. read; -1 the last; any other
                # number indexes the hidden states directly.
                "target_layer": ("STRING", {"multiline": False, "default": ""}),
                "temperature": ("FLOAT", {"default": 0.7, "min": 0.0, "max": 2.0, "step": 0.05}),
                # 0 takes the surface's own hard limit (see _text_probes).
                "max_new_tokens": ("INT", {"default": 0, "min": 0, "max": 1048576}),
            },
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("reading_json",)
    FUNCTION = "run"
    CATEGORY = "AI4ArtsEd"
    OUTPUT_NODE = True

    @classmethod
    def IS_CHANGED(cls, **kwargs):
        # See ai4artsed_llm_option_scores: a queued reading reaches the card.
        return float("nan")

    def run(self, llm_name, contrast_pairs, seed, test_text="", alphas="[0]",
            target_layer="", temperature=0.7, max_new_tokens=0):
        pairs = _json_list(contrast_pairs, "contrast_pairs")
        strengths = _json_list(alphas, "alphas") if alphas.strip() else []
        if not all(isinstance(a, (int, float)) for a in strengths):
            raise ValueError("every strength in alphas has to be a number")
        layer = target_layer.strip()
        try:
            layer_idx = int(layer) if layer else None
        except ValueError:
            raise ValueError(f"target_layer has to be a whole number or empty, got {target_layer!r}")
        result = rep_engineering(
            llm_name, pairs,
            target_layer=layer_idx,
            test_text=test_text if test_text.strip() else None,
            alphas=[float(a) for a in strengths],
            max_new_tokens=int(max_new_tokens) if max_new_tokens > 0 else None,
            temperature=float(temperature),
            seed=int(seed),
        )
        text = json.dumps(result)
        return {"ui": {"result": [text]}, "result": (text,)}


class ai4artsed_llm_live_text:
    """A text written while its temperature, axes and pace are played
    (_text_probes.performed). The controls arrive on
    POST /ai4artsed/llm/live/{run_id} while the text is written
    (_live_controls); every piece is published on the websocket as it is
    written (ai4artsed.llm.live), with the controls it was drawn under."""

    @classmethod
    def INPUT_TYPES(cls):
        dirs = installed_dirs()
        return {
            "required": {
                "llm_name": (dirs or ["(no model under models/llm)"],),
                # "injection": the strengths reach the model as a control line
                # in its system turn, written anew at the next word when one
                # has moved.
                # "vector": they are added at one layer, every token.
                "mode": (["injection", "vector"],),
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                # The id the controls are written under; the DevServer's.
                "run_id": ("STRING", {"multiline": False, "default": ""}),
                "seed": ("INT", {"default": 0, "min": 0, "max": 0xffffffffffffffff}),
            },
            "optional": {
                # The system turn; in the injection mode the control line
                # follows it.
                "instruction": ("STRING", {"multiline": True, "default": ""}),
                # A JSON list of {"id", "word", "contrast_pairs"?, "scale"?}.
                "axes": ("STRING", {"multiline": True, "default": "[]"}),
                # The values the run starts with: {"temperature", "strengths": {id: -1..1},
                # "shares": {id: 0..1}, "tempo"}.
                "controls": ("STRING", {"multiline": True, "default": "{}"}),
                # A JSON list of {"at_token", "controls"}, written into the
                # controls when that many tokens are drawn.
                "schedule": ("STRING", {"multiline": True, "default": "[]"}),
                # One entry of the control line, with {word} and {value} (-10..10).
                "line_item": ("STRING", {"multiline": False, "default": "{word}: {value}/10."}),
                # Which hidden state the vector mode reads and steers; empty
                # is the middle of the stack (concept_direction).
                "target_layer": ("STRING", {"multiline": False, "default": ""}),
            },
            "hidden": {
                "unique_id": "UNIQUE_ID",
            },
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("result_json",)
    FUNCTION = "run"
    CATEGORY = "AI4ArtsEd"
    OUTPUT_NODE = True

    @classmethod
    def IS_CHANGED(cls, **kwargs):
        # See ai4artsed_llm_option_scores: a queued run reaches the card.
        return float("nan")

    def run(self, llm_name, mode, prompt, run_id, seed, instruction="", axes="[]",
            controls="{}", schedule="[]", line_item="{word}: {value}/10.", target_layer="",
            unique_id=None):
        try:
            return self._run(llm_name, mode, prompt, run_id, seed, instruction, axes, controls,
                             schedule, line_item, target_layer, unique_id)
        except BaseException:
            # An input refused before the run opened: its id is closed all
            # the same, so that controls sent for it are told the run is
            # over (performed does this for what it refuses itself).
            _live_controls.refuse(run_id)
            raise

    def _run(self, llm_name, mode, prompt, run_id, seed, instruction, axes, controls,
             schedule, line_item, target_layer, unique_id):
        axis_list = _json_list(axes, "axes") if axes.strip() else []
        entries = _json_list(schedule, "schedule") if schedule.strip() else []
        try:
            start = json.loads(controls) if controls.strip() else {}
        except ValueError as e:
            raise ValueError(f"controls has to be a JSON object: {e}")
        if not isinstance(start, dict):
            raise ValueError("controls has to be a JSON object")
        layer = target_layer.strip()
        try:
            layer_idx = int(layer) if layer else None
        except ValueError:
            raise ValueError(f"target_layer has to be a whole number or empty, got {target_layer!r}")

        # The prompt and the client the way the chat node learns them
        # (ai4artsed_local_llm.py): the executing context first, the
        # server's record of the last prompt behind it.
        on_token = None
        try:
            from comfy_execution.utils import get_executing_context
            from server import PromptServer
        except ImportError:
            pass
        else:
            server = PromptServer.instance
            context = get_executing_context()
            prompt_id = context.prompt_id if context is not None else server.last_prompt_id
            client_id = server.client_id

            def on_token(token):
                server.send_sync(LIVE_EVENT, {"prompt_id": prompt_id, "node": unique_id, **token},
                                 client_id)

        result = performed(
            llm_name, mode, instruction, prompt, axis_list, start, run_id, int(seed),
            on_token=on_token, schedule=entries, line_item=line_item, target_layer=layer_idx,
        )
        text = json.dumps(result)
        return {"ui": {"result": [text]}, "result": (text,)}


class ai4artsed_llm_live_text_axes:
    """The directions of the played text's axes on one model, read where they
    are not kept yet and kept (_text_probes.prepare_axes), so that a run
    finds them and begins at once. A model whose directions are all kept is
    not loaded."""

    @classmethod
    def INPUT_TYPES(cls):
        dirs = installed_dirs()
        return {
            "required": {
                "llm_name": (dirs or ["(no model under models/llm)"],),
                # A JSON list of {"id", "word", "contrast_pairs"}.
                "axes": ("STRING", {"multiline": True, "default": "[]"}),
            },
            "optional": {
                # As on the live text node: empty is the middle of the stack.
                "target_layer": ("STRING", {"multiline": False, "default": ""}),
            },
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("axes_json",)
    FUNCTION = "run"
    CATEGORY = "AI4ArtsEd"
    OUTPUT_NODE = True

    @classmethod
    def IS_CHANGED(cls, **kwargs):
        # See ai4artsed_llm_option_scores: a queued reading reaches the card.
        return float("nan")

    def run(self, llm_name, axes, target_layer=""):
        axis_list = _json_list(axes, "axes")
        layer = target_layer.strip()
        try:
            layer_idx = int(layer) if layer else None
        except ValueError:
            raise ValueError(f"target_layer has to be a whole number or empty, got {target_layer!r}")
        text = json.dumps(prepare_axes(llm_name, axis_list, layer_idx))
        return {"ui": {"result": [text]}, "result": (text,)}
