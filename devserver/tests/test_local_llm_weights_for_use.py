#!/usr/bin/env python3
"""A model the platform uses holds its weights in 4 or 8 bit; a reading that
measures it takes them as published.

Until 2026-11-21 the node read every local language model onto the card as
the checkpoint holds it, in BF16 for every repository but the makers' FP8
ones: Qwen 1.5 7B 14.4 GiB of weights. The GPU service had run the local
models it held from GGUF files under llama.cpp until 2026-09-13, in Q8_0 up
to 4 B parameters and in Q4_K_M above, the image readers in Q4_K_M. Since
2026-11-21 _local_llm._weight_plan quantises the linear layers of the language
model as transformers reads them (4 bit, 8 bit below
INT8_BELOW_LINEAR_PARAMS, or the bits the model's row in the table names)
and keeps the output layer, the embedding and a vision tower as they are;
the Text Lab's readings and the video check ask for the weights as
published.

What this file holds: the plan quantises the language model's linear layers,
counts the 4-bit padding, and names every other linear layer to
transformers, closed so that a kept name does not keep its longer sibling;
the bits a row of the table names take the place of the size, the table
names 4 for the image readers Qwen 3 VL 2B, 4B and 8B and nothing else, a
build for use asks the model's row on every call and is kept under the bits
it names, a build of the published weights does not ask, and the row is read
as written, 4 or 8 and nothing else;
an 8-bit build holds on the card, to the byte, what the plan made room for,
ComfyUI is told that figure, and its answer stays close to the published
weights'; a checkpoint the maker quantised and a build asked for as
published are read as they are; the bytes of a quantised weight are counted
from the tensors inside it, and such a weight leaves the card, and its
memory with it, under inference mode, as ComfyUI takes a model off; the two
builds of one model stand apart, and a checkpoint the maker quantised is one
build; every caller says which it
takes, and the measurements and the verdict take the published weights.

The 4-bit kernel (tinygemm) runs on a CUDA card only: its plan is checked
here, its build on the card. The builds here need transformers 5, which the
node runs under (ComfyUI's venv); transformers 4 matches the names kept out
of quantisation as substrings, not as patterns.

Run: pytest devserver/tests/test_local_llm_weights_for_use.py -q
"""
import ast
import gc
import json
import os
import re
import sys
import types
import weakref

import pytest

from test_comfy_llm_stop_watch import native  # noqa: F401  (_comfy_llm with ComfyUI stubbed)
from test_local_llm_finite import PACKAGE, llm  # noqa: F401  (the node module with ComfyUI stubbed)

TABLE = PACKAGE.parents[1] / "devserver" / "config" / "local_llm_weights.json"

LINEARS_PER_LAYER = 7                           # q, k, v, o, gate, up, down


def _config(intermediate=384):
    from transformers import Qwen2Config
    return Qwen2Config(hidden_size=128, intermediate_size=intermediate, num_hidden_layers=2,
                       num_attention_heads=4, num_key_value_heads=2, vocab_size=512,
                       max_position_embeddings=256, tie_word_embeddings=False,
                       bos_token_id=511, eos_token_id=511)


def _transformers_5():
    import transformers
    if int(transformers.__version__.split(".")[0]) < 5:
        pytest.skip("the node runs under transformers 5; transformers 4 matches "
                    "modules_to_not_convert as substrings")


def _int4_bytes(rows, cols, group):
    rows, cols = -(-rows // 8) * 8, -(-cols // 1024) * 1024
    return rows * cols // 2 + (cols // group) * rows * 2 * 2


def test_a_small_language_model_is_planned_in_8_bit_and_keeps_its_output_layer(llm):
    mod, torch = llm
    plan = mod._weight_plan(_config(), False, 123, as_published=False)
    assert plan.label == "int8"
    assert plan.quantised == 2 * LINEARS_PER_LAYER
    assert plan.quantization_config.modules_to_not_convert == [r"lm_head(?=\.|$)"]
    assert plan.working_bytes == 384 * 128 * 8


def test_a_large_one_is_planned_in_4_bit_with_its_padding_counted(llm, monkeypatch):
    """The 4-bit weight is packed from its columns padded to a multiple of
    1024: down_proj, 384 wide, is held as if it were 1024 wide."""
    mod, torch = llm
    monkeypatch.setattr(mod, "INT8_BELOW_LINEAR_PARAMS", 0)
    plan = mod._weight_plan(_config(intermediate=384), False, 123, as_published=False)
    assert plan.label == "int4"
    assert plan.quantised == 2 * LINEARS_PER_LAYER
    g = mod.INT4_GROUP_SIZE
    layer = (_int4_bytes(128, 128, g) + 2 * _int4_bytes(64, 128, g) + _int4_bytes(128, 128, g)
             + 2 * _int4_bytes(384, 128, g) + _int4_bytes(128, 384, g))
    from transformers import AutoModelForCausalLM
    with torch.device("meta"):
        skeleton = AutoModelForCausalLM.from_config(_config(), dtype=torch.bfloat16)
    quantised = {id(m.weight) for m in skeleton.modules()
                 if isinstance(m, torch.nn.Linear) and m is not skeleton.lm_head}
    rest = sum(t.numel() * t.element_size()
               for t in list(skeleton.parameters()) + list(skeleton.buffers())
               if id(t) not in quantised)
    assert plan.card_bytes == 2 * layer + rest
    assert plan.working_bytes == 384 * 1024 * 28     # gate and up, 128 columns padded to 1024


def test_a_layer_whose_width_is_no_multiple_of_the_group_stays_as_it_is_under_4_bit(llm, monkeypatch):
    mod, torch = llm
    monkeypatch.setattr(mod, "INT8_BELOW_LINEAR_PARAMS", 0)
    plan = mod._weight_plan(_config(intermediate=200), False, 123, as_published=False)
    assert plan.quantised == 2 * (LINEARS_PER_LAYER - 1)
    keep = plan.quantization_config.modules_to_not_convert
    assert sorted(keep) == sorted([r"lm_head(?=\.|$)"] + [
        re.escape(f"model.layers.{i}.mlp.down_proj") + r"(?=\.|$)" for i in range(2)])


def test_a_kept_name_does_not_keep_its_longer_sibling(llm):
    """transformers matches every entry of modules_to_not_convert as a pattern
    from the start of a name; the plan closes each at a dot or at its end."""
    mod, torch = llm
    _transformers_5()
    from transformers.quantizers.quantizers_utils import should_convert_module
    kept = [re.escape("model.layers.1.mlp.gate") + r"(?=\.|$)"]
    assert not should_convert_module("model.layers.1.mlp.gate.weight", kept)
    assert should_convert_module("model.layers.1.mlp.gate_proj.weight", kept)
    assert should_convert_module("model.layers.11.mlp.gate.weight", kept)


def test_the_bits_a_row_names_take_the_place_of_the_size(llm, monkeypatch):
    """A row of the table can name the bits (bits_for_use): the rows of the
    image readers Qwen 3 VL 2B, 4B and 8B name 4 (llama.cpp held them in
    Q4_K_M); 2B and 4B lie below the size at which the plan chooses 4 bit
    itself. The plan is then the one the size gives for 4
    bit, padding, reserve and kept names included; 8 where the row names 8;
    and the weights as published stay as they are."""
    mod, torch = llm
    named = mod._weight_plan(_config(), False, 123, as_published=False, bits=4)
    assert named.label == "int4"
    monkeypatch.setattr(mod, "INT8_BELOW_LINEAR_PARAMS", 0)
    for intermediate in (384, 200):     # 200: down_proj's width is no multiple of the group
        named = mod._weight_plan(_config(intermediate), False, 123, as_published=False, bits=4)
        by_size = mod._weight_plan(_config(intermediate), False, 123, as_published=False)
        assert (named.card_bytes, named.working_bytes, named.quantised) == \
            (by_size.card_bytes, by_size.working_bytes, by_size.quantised)
        assert named.quantization_config.modules_to_not_convert == \
            by_size.quantization_config.modules_to_not_convert
    assert mod._weight_plan(_config(), False, 123, as_published=False, bits=8).label == "int8"
    assert mod._weight_plan(_config(), False, 123, as_published=True, bits=4).label == "as published"


def test_the_table_names_4_bits_for_the_image_readers_and_for_nothing_else():
    """The bits the table names, 2026-11-21: Qwen 3 VL 2B, 4B and 8B in 4 bit,
    as llama.cpp held them until 2026-09-13; every other model the node
    quantises for use, by its size.
    A row that names bits is a decision about that model's precision and is
    entered here with it."""
    models = json.loads(TABLE.read_text(encoding="utf-8"))["models"]
    named = {alias: row["bits_for_use"] for alias, row in models.items()
             if isinstance(row, dict) and "bits_for_use" in row}
    assert named == {"qwen3-vl:2b": 4, "qwen3-vl:4b": 4, "qwen3-vl:8b": 4}


def _rows(monkeypatch, named):
    """_comfy_llm stood in for by a table of named bits; returns the folders asked."""
    asked = []
    table = types.ModuleType("ai4artsed_comfyui._comfy_llm")
    table.bits_for_use = lambda dir_name: asked.append(dir_name) or named.get(dir_name)
    monkeypatch.setitem(sys.modules, "ai4artsed_comfyui._comfy_llm", table)
    return asked


def test_a_build_for_use_asks_the_models_row_on_every_call_and_one_as_published_does_not(llm, monkeypatch):
    """get_built asks the row on every call for use and keeps the build
    under the bits it names: a row changed while ComfyUI runs takes effect at
    the next call. A build as published and a checkpoint its maker quantised
    do not ask."""
    mod, torch = llm
    named = {"Reader--VL": 4}
    asked = _rows(monkeypatch, named)
    made = []

    def build(dir_name, as_published, bits=None):
        made.append((dir_name, as_published, bits))
        return types.SimpleNamespace(module=torch.nn.Linear(1, 1), patcher=None, weight_bytes=0)

    monkeypatch.setattr(mod, "_build", build)
    monkeypatch.setattr(mod, "_quantised_by_its_maker", lambda d: d == "Maker--FP8")
    four = mod.get_built("Reader--VL", as_published=False)
    assert mod.get_built("Reader--VL", as_published=False) is four
    mod.get_built("Reader--VL", as_published=True)
    mod.get_built("Maker--FP8", as_published=False)
    named["Reader--VL"] = 8
    assert mod.get_built("Reader--VL", as_published=False) is not four
    assert asked == ["Reader--VL"] * 3
    assert made == [("Reader--VL", False, 4), ("Reader--VL", True, None),
                    ("Maker--FP8", True, None), ("Reader--VL", False, 8)]
    assert set(mod._registry.keys()) == {"Reader--VL|4 bit", "Reader--VL", "Maker--FP8", "Reader--VL|8 bit"}


def test_the_build_plans_with_the_bits_it_is_given(llm, monkeypatch):
    mod, torch = llm
    planned = []
    monkeypatch.setattr(mod, "weights_path", lambda d: "/nowhere/" + d)
    monkeypatch.setattr(mod, "_missing_requirements", lambda path: [])
    monkeypatch.setattr(mod, "_read_config", lambda path: _config())
    monkeypatch.setattr(mod, "_weight_bytes", lambda path: 0)

    class Planned(Exception):
        pass

    def plan(*args):
        planned.append(args[3:])
        raise Planned

    monkeypatch.setattr(mod, "_weight_plan", plan)
    with pytest.raises(Planned):
        mod._build("Reader--VL", False, 4)
    with pytest.raises(Planned):
        mod._build("Plain--LM", False)
    with pytest.raises(Planned):
        mod._build("Reader--VL", True)
    assert planned == [(False, 4), (False, None), (True, None)]


def _table(native, monkeypatch, tmp_path, models):
    path = tmp_path / "local_llm_weights.json"
    path.write_text(json.dumps({"models": models}), encoding="utf-8")
    monkeypatch.setattr(native, "_table_file", lambda: path)
    monkeypatch.setitem(native._table_cache, "stamp", None)
    return path


def test_bits_for_use_reads_the_row_as_written(native, monkeypatch, tmp_path):
    odd = {"six": 6, "text": "4", "flag": True, "float": 4.0, "none": None}
    _table(native, monkeypatch, tmp_path, {
        "a": {"dir": "Reader--VL", "bits_for_use": 4},
        "b": {"dir": "Small--LM", "bits_for_use": 8},
        "c": {"dir": "Plain--LM"},
        **{name: {"dir": f"Odd--{name}", "bits_for_use": value} for name, value in odd.items()}})
    assert native.bits_for_use("Reader--VL") == 4
    assert native.bits_for_use("Small--LM") == 8
    assert native.bits_for_use("Plain--LM") is None
    assert native.bits_for_use("Not--In-The-Table") is None
    for name in odd:
        with pytest.raises(ValueError):
            native.bits_for_use(f"Odd--{name}")


def test_bits_for_use_reads_the_table_again_and_forgets_it_when_it_is_gone(native, monkeypatch, tmp_path):
    path = _table(native, monkeypatch, tmp_path, {"a": {"dir": "Reader--VL", "bits_for_use": 4}})
    assert native.bits_for_use("Reader--VL") == 4
    before = path.stat()
    path.write_text(json.dumps({"models": {"a": {"dir": "Reader--VL", "bits_for_use": 8}}}),
                    encoding="utf-8")
    os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns + 10 ** 9))
    assert native.bits_for_use("Reader--VL") == 8
    path.unlink()
    assert native.bits_for_use("Reader--VL") is None


def test_the_weights_as_published_and_a_quantised_checkpoint_are_read_as_they_are(llm):
    mod, torch = llm
    config = _config()
    plan = mod._weight_plan(config, False, 4321, as_published=True)
    assert (plan.label, plan.quantization_config, plan.card_bytes) == ("as published", None, 4321)
    config.quantization_config = {"quant_method": "fp8"}
    plan = mod._weight_plan(config, False, 4321, as_published=False)
    assert (plan.label, plan.quantization_config, plan.card_bytes) == ("as published", None, 4321)


def test_the_bytes_of_a_quantised_weight_are_those_it_holds(llm):
    """ComfyUI counts a tensor by its shape and dtype; a quantised weight
    reports those of the BF16 weight it replaces."""
    mod, torch = llm
    pytest.importorskip("torchao")
    from torchao.quantization import Int8WeightOnlyConfig, quantize_
    from torchao.quantization.quantize_.workflows.int4.int4_tile_packed_to_4d_tensor import (
        Int4TilePackedTo4dTensor)

    lin8 = torch.nn.Linear(256, 64, dtype=torch.bfloat16)
    quantize_(lin8, Int8WeightOnlyConfig(version=1, set_inductor_config=False))
    assert mod._card.module_bytes(lin8) == 64 * 256 + 64 * (2 + 8) + 64 * 2

    lin4 = torch.nn.Linear(1024, 64, bias=False, dtype=torch.bfloat16)
    lin4.weight = torch.nn.Parameter(Int4TilePackedTo4dTensor(
        qdata=torch.zeros(8, 8, 32, 4, dtype=torch.int32),
        scale_and_zero=torch.zeros(8, 64, 2, dtype=torch.bfloat16),
        block_size=[1, 128], shape=torch.Size([64, 1024])), requires_grad=False)
    assert lin4.weight.numel() * lin4.weight.element_size() == 64 * 1024 * 2
    assert mod._card.module_bytes(lin4) == _int4_bytes(64, 1024, 128) == 64 * 1024 // 2 + 8 * 64 * 4
    inner = weakref.ref(lin4.weight.qdata)
    _taken_off(mod, torch, lin4)
    gc.collect()
    assert lin4.weight.device.type == "meta" and inner() is None


def test_under_highvram_a_quantised_model_leaves_the_card_and_a_plain_one_stays(llm):
    """Under --highvram the offload device is the card: the base class moves
    a plain model to where it is, and a quantised one is released."""
    mod, torch = llm
    pytest.importorskip("torchao")
    from torchao.quantization import Int8WeightOnlyConfig, quantize_
    with torch.inference_mode():
        quantised = torch.nn.Linear(256, 64, dtype=torch.bfloat16)
        quantize_(quantised, Int8WeightOnlyConfig(version=1, set_inductor_config=False))
        plain = torch.nn.Linear(256, 64, dtype=torch.bfloat16)
        for module in (quantised, plain):
            patcher = mod._card.wrap(module)
            patcher.unpatch_model(device_to=patcher.load_device, unpatch_weights=True)
    assert quantised.weight.device.type == "meta"
    assert plain.weight.device == torch.device("cpu")


def _taken_off(mod, torch, module):
    """ComfyUI's unload of the module: GoneWhenTakenOff.unpatch_model with an
    offload device, inside the inference mode every prompt runs in."""
    with torch.inference_mode():
        mod._card.wrap(module).unpatch_model(device_to=torch.device("meta"), unpatch_weights=True)


def _snapshot(torch, root, name):
    """A tiny Qwen2 written the way the installer leaves a snapshot: weights,
    config and a tokenizer."""
    from tokenizers import Tokenizer, models, pre_tokenizers
    from transformers import PreTrainedTokenizerFast, Qwen2ForCausalLM
    path = root / "llm" / name
    torch.manual_seed(0)
    Qwen2ForCausalLM(_config()).to(torch.bfloat16).save_pretrained(path)
    vocab = {f"w{i}": i for i in range(511)}
    vocab["<eos>"] = 511
    tok = Tokenizer(models.WordLevel(vocab, unk_token="w0"))
    tok.pre_tokenizer = pre_tokenizers.Whitespace()
    PreTrainedTokenizerFast(tokenizer_object=tok, eos_token="<eos>", unk_token="w0").save_pretrained(path)
    return path


def test_an_8_bit_build_holds_what_was_made_room_for_and_comfyui_is_told(llm, tmp_path, monkeypatch):
    mod, torch = llm
    pytest.importorskip("torchao")
    pytest.importorskip("tokenizers")
    _transformers_5()
    _snapshot(torch, tmp_path, "Tiny--Qwen2")
    asked = []
    monkeypatch.setattr(mod._card, "room_for", lambda to_load, reserve, name, keep=None:
                        asked.append((to_load, reserve, name)))

    with torch.inference_mode():
        used = mod._build("Tiny--Qwen2", as_published=False)
    plan = mod._weight_plan(mod._read_config(used.path), False, 0, as_published=False)
    assert used.weights == "int8"
    assert mod._quantised_linears(used.module.hf) == plan.quantised == 2 * LINEARS_PER_LAYER
    assert used.weight_bytes == mod._card.module_bytes(used.module) == plan.card_bytes
    assert used.patcher.model_size() == used.weight_bytes
    assert asked == [(plan.card_bytes, plan.working_bytes, "Tiny--Qwen2")]
    from torch.utils._python_dispatch import is_traceable_wrapper_subclass
    assert not is_traceable_wrapper_subclass(used.module.hf.lm_head.weight)

    published = mod._build("Tiny--Qwen2", as_published=True)
    assert published.weights == "as published"
    assert mod._quantised_linears(published.module.hf) == 0
    assert published.weight_bytes == mod._card.module_bytes(published.module) > used.weight_bytes

    ids = torch.tensor([[1, 5, 9, 33, 70, 200]])
    with torch.no_grad():
        a = used.module.hf(input_ids=ids).logits.float()
        b = published.module.hf(input_ids=ids).logits.float()
    assert torch.nn.functional.cosine_similarity(a.flatten(), b.flatten(), dim=0) > 0.99

    with torch.inference_mode():
        used.patcher.unpatch_model(device_to=torch.device("meta"), unpatch_weights=True)
    assert all(p.device.type == "meta" for p in used.module.parameters())


def test_the_quantised_build_and_the_published_one_stand_apart(llm, monkeypatch):
    mod, torch = llm
    _rows(monkeypatch, {})
    made = []

    def build(dir_name, as_published, bits=None):
        made.append((dir_name, as_published))
        return types.SimpleNamespace(module=torch.nn.Linear(1, 1), patcher=None, weight_bytes=0)

    monkeypatch.setattr(mod, "_build", build)
    monkeypatch.setattr(mod, "_quantised_by_its_maker", lambda d: d == "Maker--FP8")
    used = mod.get_built("Some--Model", as_published=False)
    published = mod.get_built("Some--Model", as_published=True)
    assert used is not published
    assert mod.get_built("Some--Model", as_published=False) is used
    assert made == [("Some--Model", False), ("Some--Model", True)]
    assert set(mod._registry.keys()) == {"Some--Model|quantised", "Some--Model"}
    with pytest.raises(TypeError):
        mod.get_built("Some--Model")
    assert mod.get_built("Maker--FP8", as_published=False) is mod.get_built("Maker--FP8", as_published=True)
    assert made[-1] == ("Maker--FP8", True) and "Maker--FP8|quantised" not in mod._registry.keys()


# Who takes which weights: an answer and a description run on the quantised
# model; the Text Lab's readings measure the model, and the video check's
# score is a verdict of the safety chain. The played text (_performed) reads
# them as published too: its vector mode is rep_engineering's computation,
# and both of its modes run on one build. prepare_axes reads the directions
# of the played text's axes ahead of a run, on that same build.
CHOICES = {
    ("_local_llm.py", "generate"): False,
    ("_media_reading.py", "_describe_visual"): False,
    ("_media_reading.py", "score_video"): True,
    ("_text_probes.py", "option_scores"): True,
    ("_text_probes.py", "rep_engineering"): True,
    ("_text_probes.py", "_performed"): True,
    ("_text_probes.py", "prepare_axes"): True,
}


def _own_calls(fn):
    """The calls in a function's body, not in the functions defined in it."""
    stack = list(fn.body)
    while stack:
        node = stack.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if isinstance(node, ast.Call):
            yield node
        stack.extend(ast.iter_child_nodes(node))


def _calls_the_llm_build(call, bare):
    """_local_llm.get_built, called as `_local_llm.get_built` or, where the
    file is _local_llm or imports the name from it, as `get_built`. The media
    stations have a get_built of their own."""
    f = call.func
    if isinstance(f, ast.Attribute):
        return f.attr == "get_built" and isinstance(f.value, ast.Name) and f.value.id == "_local_llm"
    return bare and isinstance(f, ast.Name) and f.id == "get_built"


def test_every_caller_says_which_weights_it_takes():
    """Every function of the package that calls _local_llm.get_built, with
    what it asks for; a new caller fails here until it is entered above."""
    found, owners = {}, {}
    for path in sorted(PACKAGE.glob("*.py")):
        file = path.name
        tree = ast.parse(path.read_text(encoding="utf-8"))
        bare = file == "_local_llm.py" or any(
            isinstance(n, ast.ImportFrom) and (n.module or "").endswith("_local_llm")
            and any(a.name == "get_built" for a in n.names) for n in ast.walk(tree))
        for fn in ast.walk(tree):
            if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for call in _own_calls(fn):
                if not _calls_the_llm_build(call, bare):
                    continue
                kw = {k.arg: k.value for k in call.keywords}
                assert isinstance(kw.get("as_published"), ast.Constant), \
                    f"{file} {fn.name}: get_built without a literal as_published"
                assert owners.setdefault((file, fn.name), fn) is fn, \
                    f"{file}: two functions named {fn.name} call get_built"
                found[(file, fn.name)] = kw["as_published"].value
    assert found == CHOICES
