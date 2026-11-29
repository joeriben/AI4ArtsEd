"""
Build the directions of the played text's preset axes ahead, on every model
the Text Lab offers (text_presets.listing("all"), installed and run by the
loader), so that a run in the vector mode finds them kept on ComfyUI and
begins at once (services/text_probes.prepare_live_axes,
comfyui_nodes/ai4artsed_comfyui/_text_probes.prepare_axes).

A model whose directions are kept already is not loaded; one whose weights
changed is read anew. Every model is one prompt on ComfyUI's queue, run
through the gate like any reading. A run of this occupies the card: it is
started under the rules of the card, not on a whim.

    cd devserver && ../venv/bin/python scripts/build_live_text_axes.py [model_id ...]

Without arguments every offered model; with arguments those.

Location: devserver/scripts/build_live_text_axes.py
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from my_app.services import text_presets, text_probes  # noqa: E402


def main(argv):
    if argv:
        model_ids = argv
    else:
        model_ids = [m["id"] for m in text_presets.listing(text_presets.ALL)["presets"].values()]
    failed = 0
    for model_id in model_ids:
        t0 = time.monotonic()
        result, refusal = text_probes.prepare_live_axes(model_id)
        took = round(time.monotonic() - t0, 1)
        if refusal:
            failed += 1
            print(json.dumps({"model": model_id, "seconds": took, "refused": refusal.get("error")},
                             ensure_ascii=False), flush=True)
            continue
        print(json.dumps({"model": model_id, "seconds": took, **result}, ensure_ascii=False), flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
