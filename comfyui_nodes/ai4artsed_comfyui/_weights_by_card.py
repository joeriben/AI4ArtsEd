"""Which of a model's files in ComfyUI's format the table names for a card.

A row of devserver/config/local_llm_weights.json can carry, in its
"comfy_weights" block beside "default", an entry "on_card_below":
{"gib": N, "format": F}. On a card with less than N GiB the model answers
from its file of the format F and from no other: the node refuses it there
without that file (_comfy_llm.weights_file), since its larger files and its
folder through transformers are refused on such a card
(AI4ArtsEd-dev#177).

Three places apply the entry: the node (_comfy_llm), the conversion script
(devserver/scripts/convert_llm_for_comfyui.py) and the DevServer's test whether
a model runs on this installation (my_app/services/local_llm_weights.is_installed).
The entry is read here, once, for all three. The node reads the card as
ComfyUI counts it (get_total_memory); the script and the DevServer read it with
card_gib below, which gives the same figure without ComfyUI and without a CUDA
context. Standard library only: the DevServer and the script load this file by
path, as the DevServer loads _snapshot.py.
"""
import math
import subprocess
from typing import Optional, Tuple

# How long nvidia-smi may take to answer, as the settings page's card reading
# allows it (settings_routes.detect_gpu_vram). No model runs in it.
NVIDIA_SMI_S = 5


def card_gib() -> float:
    """The memory of the first card in GiB as CUDA counts it, the figure the
    node decides by (ComfyUI's get_total_memory): nvidia-smi's memory.total
    less its memory.reserved. On an RTX 5090 32,607 - 498 = 32,109 MiB, the
    total ComfyUI logs on that card. Raises RuntimeError, with nvidia-smi's
    failure, where no figure comes back."""
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.total,memory.reserved",
                              "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, check=True,
                             timeout=NVIDIA_SMI_S).stdout
        total, reserved = (int(part) for part in out.strip().splitlines()[0].split(","))
        return (total - reserved) / 1024
    except (OSError, subprocess.SubprocessError, ValueError, IndexError) as e:
        raise RuntimeError(f"nvidia-smi gave no memory size of the card "
                           f"({type(e).__name__}: {e})") from e


def rule(name: str, block: dict) -> Optional[Tuple[float, str]]:
    """(N, F) where the block carries "on_card_below", None where it does not.

    An entry of another shape, an N that is not a positive finite number or
    an F the block names no file for is an error (ValueError, with the
    model's name); nothing is filled in."""
    below = block.get("on_card_below")
    if below is None:
        return None
    files = block.get("files") or {}
    if not isinstance(below, dict) or set(below) != {"gib", "format"}:
        raise ValueError(f"{name}: on_card_below in its row of the table is {below!r}; "
                         f"it takes {{'gib': N, 'format': F}}")
    gib, small = below["gib"], below["format"]
    if isinstance(gib, bool) or not isinstance(gib, (int, float)) \
            or not math.isfinite(gib) or not gib > 0:
        raise ValueError(f"{name}: on_card_below names {gib!r} GiB; it takes a positive number")
    if small not in files:
        raise ValueError(f"{name}: on_card_below names the format {small!r}, and the row has no "
                         f"file of it; it names {sorted(files)}")
    return float(gib), small


def pick(block: dict, card_rule: Optional[Tuple[float, str]],
         card: Optional[float] = None) -> str:
    """The format for this card: F on a card below the rule's threshold,
    the block's "default" from there and where the block has no rule (no
    card is read then, and none is passed)."""
    if card_rule is not None and card < card_rule[0]:
        return card_rule[1]
    return block.get("default")
