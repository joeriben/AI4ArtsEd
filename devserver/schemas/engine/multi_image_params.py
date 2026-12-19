"""The images a multi-image run hands over: input_image1, input_image2, ...

MAX_MULTI_IMAGES is the most any chunk takes (FLUX 3 Image Klein names ten
references). How many a given run may fill is the chunk's own input_mappings;
a run that carries more than those is refused by the router, never cut short
in silence (images_past_the_limit, #174).
"""
import ast
import json
from pathlib import Path

CHUNKS_DIR = Path(__file__).resolve().parents[1] / 'chunks'

MAX_MULTI_IMAGES = 10
MULTI_IMAGE_KEYS = tuple(f'input_image{n}' for n in range(1, MAX_MULTI_IMAGES + 1))


def multi_images_from(source) -> dict:
    """The multi-image parameters a request carries, in order, empty ones left out."""
    return {key: source.get(key) for key in MULTI_IMAGE_KEYS if source.get(key)}


def multi_image_inputs(input_mappings) -> tuple:
    """The input_imageN a chunk names an input for, in order: its limit (#174)."""
    return tuple(key for key in MULTI_IMAGE_KEYS if key in (input_mappings or {}))


def picture_inputs(chunk_name) -> tuple:
    """The picture parameters an output chunk reads, in order; () where it reads none.

    input_image1, input_image2, ... where it takes several, input_image where it
    takes one. A JSON chunk names them in its input_mappings, a Python chunk in
    the signature of its `execute`; the file is read, not run.
    """
    if not chunk_name:
        return ()
    workflow = CHUNKS_DIR / f'{chunk_name}.json'
    if workflow.is_file():
        named = json.loads(workflow.read_text(encoding='utf-8')).get('input_mappings') or {}
        return multi_image_inputs(named) or (('input_image',) if 'input_image' in named else ())
    script = CHUNKS_DIR / f'{chunk_name}.py'
    if script.is_file():
        for node in ast.parse(script.read_text(encoding='utf-8')).body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == 'execute':
                args = node.args.posonlyargs + node.args.args + node.args.kwonlyargs
                return tuple(a.arg for a in args if a.arg == 'input_image')
    return ()


def images_past_the_limit(input_mappings, parameters) -> list:
    """The multi-image parameters a run carries that the chunk has no input for.

    Empty for a chunk that takes no multi-image input at all: that one never
    read input_imageN, and the request's single picture travels as
    input_image. For a chunk that does take them, a fourth picture sent to
    Qwen 2511 Multi (three inputs) had no node to go to and was left out
    without a word, while the prompt the adaption wrote still named it
    (#174).
    """
    taken = multi_image_inputs(input_mappings)
    if not taken:
        return []
    return [key for key in MULTI_IMAGE_KEYS
            if (parameters or {}).get(key) and key not in taken]


def input_pictures_record(input_image, multi_images) -> list:
    """The pictures a generation took in, as the run record keeps them (#174).

    One {key, ref} per picture, in the order of the inputs, `ref` as the
    request carried it (a stored upload or a media URL of an earlier run).
    """
    record = [{'key': 'input_image', 'ref': input_image}] if input_image else []
    record += [{'key': key, 'ref': (multi_images or {})[key]}
               for key in MULTI_IMAGE_KEYS if (multi_images or {}).get(key)]
    return record
