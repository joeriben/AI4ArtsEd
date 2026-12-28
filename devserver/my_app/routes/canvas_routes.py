"""
Canvas Workflow Routes - API endpoints for Canvas Workflow Builder

LLM model selection with a dynamic local LLM list.
The cloud half of the LLM list is the platform's chat-model list (chat_routes).

Provides:
- /api/canvas/interception-configs - List available interception configs
- /api/canvas/output-configs - List available output/generation configs
- /api/canvas/llm-models - LLM models: the local ones live, the cloud ones from the chat-model list
- /api/canvas/keep - Keep the board as a run of its own, for the favourites strip
"""
import logging
from pathlib import Path
from flask import Blueprint, jsonify, request
import json
import re

from my_app.services.canvas_recorder import CanvasRecorder, get_canvas_recorder, cleanup_canvas_recorder
from my_app.services.canvas_executor import (
    CanvasWorkflowExecutor, as_seed, board_intake, intake_refusal,
)
from my_app.services.pipeline_recorder import generate_run_id
from my_app.services.research_retention import loggable
from my_app.services.safety_gate import check_intake
from my_app.services.safety_level_resolver import resolve_safety_level
from my_app.services.streaming_response import events_with_heartbeat, sse_response
from my_app.services.translation_instruction import (
    CANVAS_TRANSLATION_INSTRUCTION, CANVAS_TRANSLATION_LANGUAGE,
)
from schemas.engine.multi_image_params import picture_inputs
import config

logger = logging.getLogger(__name__)

def _load_cloud_models_from_matrix():
    """
    The cloud models a canvas node can pick: the models of the provider the
    settings choose, through it (chat_routes._cloud_chat_models_from_matrix
    with only_active, since 2026-10-27, as the Latent Lab's lists offer them),
    in the shape the canvas reads: id, name, register, provider, dsgvo. Where
    the choice cannot be read at this instant -- the settings caught mid-save
    -- the list over every provider with a key, one route per model, conform
    routes first, which is what the canvas offered from 2026-09-12 until then.
    Until 2026-09-12 this read every preset's role cells for itself, key or no
    key, and offered routes the installation could not take.

    Conformity is not derived here. It is a property of the service, and the
    platform has one place that records it -- flag plus the grounds it was set
    on, three-valued: True, False, or None for "nothing recorded".
    """
    from my_app.routes.chat_routes import (
        _chosen_provider, _cloud_chat_models_from_matrix, _load_llm_matrix,
    )
    from my_app.routes.settings_routes import _recorded_conformity
    from my_app.services.llm_providers import provider as provider_entry, split_provider

    matrix = _load_llm_matrix()
    presets = matrix.get('llm_presets', {}) if isinstance(matrix, dict) else {}

    listed = _cloud_chat_models_from_matrix(matrix, active=_chosen_provider(), only_active=True)
    if listed is None:
        listed = _cloud_chat_models_from_matrix(matrix)

    cloud_models = []
    for m in listed:
        provider, _path = split_provider(m['id'])
        label = ((provider_entry(provider) or {}).get('label')
                 or (presets.get(provider) or {}).get('label') or provider)
        cloud_models.append({
            'id': m['id'],
            'name': f"{m['register']} ({label})",
            'register': m['register'],
            'provider': provider,
            'dsgvo': _recorded_conformity(provider, presets),
        })
    return cloud_models

# ============================================================================
# RANDOM PROMPT PRESETS
# ============================================================================


# Create blueprint
canvas_bp = Blueprint('canvas', __name__)

# Batch abort support
BATCH_ABORT_FLAGS = {}  # {batch_id: True/False}
# Whose the batch is (services/run_scope.py, UCD-591 F1.2): only its own seat,
# its course's educator or an admin may stop it. Set and dropped together
# with the flag above.
BATCH_ABORT_OWNERS = {}  # {batch_id: owner_scope or None}


def _forget_batch(batch_id: str) -> None:
    """Drop a batch's abort flag and its owner together."""
    BATCH_ABORT_FLAGS.pop(batch_id, None)
    BATCH_ABORT_OWNERS.pop(batch_id, None)


def _canvas_run_withheld(run_id: str) -> bool:
    """Whether whoever asks may not read the canvas run (services/run_scope.py,
    UCD-591 F1.2). A run found nowhere is left to the route's own answer; a
    run found without a record of whose it is is withheld."""
    from my_app.services import canvas_run_service
    from my_app.services.run_scope import can_read_run
    found, metadata = canvas_run_service.owner_record(run_id)
    if not found:
        return False
    return metadata is None or not can_read_run(run_id, metadata)


def _canvas_run_not_theirs(run_id: str) -> bool:
    """Whether whoever asks may not stop the canvas run: the same question as
    above for a change (run_scope.can_mutate_run). A kept result that others
    may open does not let them stop the run it came from."""
    from my_app.services import canvas_run_service
    from my_app.services.run_scope import can_mutate_run
    found, metadata = canvas_run_service.owner_record(run_id)
    if not found:
        return False
    return metadata is None or not can_mutate_run(metadata)


def _get_schemas_path() -> Path:
    """Get the schemas directory path"""
    # Navigate from routes to devserver/schemas
    current_file = Path(__file__)
    devserver_path = current_file.parent.parent.parent  # my_app/routes -> my_app -> devserver
    return devserver_path / "schemas"


def _load_config_summaries(config_type: str) -> list:
    """
    Load config summaries from configs directory

    Args:
        config_type: 'interception' or 'output'

    Returns:
        List of config summary dicts with id, name, description, icon, color, etc.
    """
    schemas_path = _get_schemas_path()
    configs_path = schemas_path / "configs" / config_type

    if not configs_path.exists():
        logger.warning(f"Config path not found: {configs_path}")
        return []

    summaries = []

    for config_file in sorted(configs_path.glob("*.json")):
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # Extract summary info
            config_id = config_file.stem

            # Get name (multilingual dict or string)
            name_data = data.get('name', config_id)
            if isinstance(name_data, dict):
                name = name_data
            else:
                name = {'en': str(name_data), 'de': str(name_data)}

            # Get description (multilingual dict or string)
            desc_data = data.get('description', '')
            if isinstance(desc_data, dict):
                description = desc_data
            else:
                description = {'en': str(desc_data), 'de': str(desc_data)}

            # Get display properties
            display = data.get('display', {})
            icon = display.get('icon', '📦')
            color = display.get('color', '#64748b')

            # Build summary
            summary = {
                'id': config_id,
                'name': name,
                'description': description,
                'icon': icon,
                'color': color
            }

            # Add type-specific fields
            if config_type == 'interception':
                summary['category'] = data.get('category', {}).get('en', 'General')
            elif config_type == 'output':
                media_prefs = data.get('media_preferences', {})
                summary['mediaType'] = media_prefs.get('default_output', 'image')
                meta = data.get('meta', {})
                summary['backend'] = meta.get('backend', 'unknown')
                # How many pictures its model reads (0: none). The board names
                # the generation node whose connections do not fit it.
                summary['pictures'] = len(picture_inputs(
                    (data.get('parameters') or {}).get('OUTPUT_CHUNK')))
                # Not in the window for choosing a model, and still in this
                # list: a board from a file may name it.
                summary['offered'] = display.get('offered_on_canvas', True) is not False

            summaries.append(summary)

        except Exception as e:
            logger.error(f"Error loading config {config_file}: {e}")
            continue

    # Sort output configs by media type (image, video, audio, other) then alphabetically
    if config_type == 'output':
        media_type_order = {'image': 0, 'video': 1, 'audio': 2, 'music': 2}
        summaries.sort(key=lambda x: (
            media_type_order.get(x.get('mediaType', ''), 999),  # Media type priority
            x.get('name', {}).get('en', x.get('id', '')).lower()  # Alphabetically by EN name
        ))

    logger.info(f"Loaded {len(summaries)} {config_type} configs")
    return summaries


@canvas_bp.route('/api/canvas/translation', methods=['GET'])
def get_translation_defaults():
    """What a translation node shows, and the executor sends, where the node
    leaves its instruction empty: the platform's instruction, and English where
    no language is chosen either."""
    return jsonify({
        'status': 'success',
        'instruction': CANVAS_TRANSLATION_INSTRUCTION,
        'language': CANVAS_TRANSLATION_LANGUAGE,
    })


def _local_here(aliases) -> list:
    """The platform ids under which the given installed aliases run: each
    alias, and every second name of the table's "aliases" block that names
    it. What a node may hold of the local models (stores/canvas.ts,
    modelNotHere): a board from a file may name a model by its second name,
    or a model no list offers (`offered: false`) that is installed and runs."""
    from my_app.services import local_llm_weights
    here = set(aliases)
    second = (local_llm_weights.register().get("aliases") or {}).items()
    names = [*here, *(name for name, first in second if first in here)]
    return sorted(f"{local_llm_weights.LOCAL_PREFIX}{name}" for name in names)


@canvas_bp.route('/api/canvas/llm-models', methods=['GET'])
def get_llm_models():
    """
    Get available LLM models for Canvas nodes.

    Sources (all dynamic, no hardcoded model lists):
    1. Local models (queried live from LLM backend)
    2. Cloud models: the platform's chat-model list (chat_routes._cloud_chat_models_from_matrix)
    3. Configured default model (injected if not already in list)
    """
    from my_app.services import local_llm_weights
    models = []
    local_count = 0
    # Whether the local half was read. The board holds a node's local model
    # as missing only where it was (stores/canvas.ts): a table that could not
    # be read says nothing about which models are installed.
    local_listed = True
    local_here = []

    # Get default model from settings (Stage 2 Interception Model)
    # Note: config value already includes provider prefix (e.g., "local/qwen3:4b")
    default_model_id = config.STAGE2_INTERCEPTION_MODEL

    # 1. Dynamic local models (all locally installed models). The table itself,
    # not ModelSelector.get_local_models, which answers an unreadable table
    # with an empty list.
    try:
        installed = local_llm_weights.installed_aliases()
        for model_name in installed:
            model_id = f"local/{model_name}"
            models.append({
                'id': model_id,
                'name': f"{model_name} (Lokal)",
                'provider': 'local',
                'tier': 'local',
                'dsgvoCompliant': True,
                'isDefault': model_id == default_model_id
            })
            local_count += 1
        local_here = _local_here(installed)
        logger.info(f"[Canvas LLM] Loaded {local_count} local models")
    except Exception as e:
        local_listed = False
        logger.warning(f"[Canvas LLM] Failed to load local models: {e}")

    # 2. Cloud models: the platform's chat-model list, in the canvas's shape
    cloud_models = _load_cloud_models_from_matrix()
    seen_ids = {m['id'] for m in models}  # skip local duplicates
    cloud_count = 0
    for cm in cloud_models:
        if cm['id'] not in seen_ids:
            seen_ids.add(cm['id'])
            models.append({
                'id': cm['id'],
                'name': cm['name'],
                'register': cm['register'],
                'provider': cm['provider'],
                'tier': 'cloud',
                'dsgvoCompliant': cm['dsgvo'],
                'isDefault': cm['id'] == default_model_id
            })
            cloud_count += 1

    # 3. Ensure the configured default is always present (even if not in matrix),
    # except a local model that does not run here: that one is offered nowhere,
    # and a new node takes the list's first model instead (canvasNodeDefaults).
    # Where the local half could not be read, whether it runs is not known
    # either, and it is not offered.
    default_is_local = bool(default_model_id) and default_model_id.startswith(local_llm_weights.LOCAL_PREFIX)
    if default_is_local and not local_listed:
        logger.warning(f"[Canvas LLM] The configured default {default_model_id} is not offered: "
                       f"the local models could not be listed")
    elif default_is_local and not local_llm_weights.is_installed(default_model_id):
        logger.warning(f"[Canvas LLM] The configured default is not offered: "
                       f"{local_llm_weights.why_not_installed(default_model_id)}")
    elif default_model_id and not any(m['isDefault'] for m in models):
        parts = default_model_id.split('/', 1)
        provider_prefix = parts[0] if len(parts) == 2 else 'unknown'
        model_name = parts[1] if len(parts) == 2 else default_model_id
        # Same two lookups as the settings page: which service the string reaches,
        # then what the platform records about that service.
        from my_app.routes.settings_routes import _recorded_conformity, _service_reached
        models.append({
            'id': default_model_id,
            'name': f"{model_name} ({provider_prefix.title()})",
            'provider': provider_prefix,
            'tier': 'configured',
            'dsgvoCompliant': _recorded_conformity(_service_reached(default_model_id)),
            'isDefault': True
        })
        logger.info(f"[Canvas LLM] Injected configured default: {default_model_id}")

    logger.info(f"[Canvas LLM] Returning {len(models)} total models ({local_count} local + {cloud_count} cloud)")

    return jsonify({
        'status': 'success',
        'models': models,
        'count': len(models),
        'localCount': local_count,
        'localListed': local_listed,
        'localHere': local_here if local_listed else None,
    })


# ============================================================================
# VISION MODELS
# ============================================================================

@canvas_bp.route('/api/canvas/vision-models', methods=['GET'])
def get_vision_models():
    """
    Get available Vision models for image_evaluation nodes.

    Vision models are ALWAYS local (per Model Matrix architecture):
    - Run on local LLM backend
    - VRAM-dependent
    - DSGVO-compliant by default (no cloud APIs)

    Returns the local models that run on this installation and read images:
    the table of local models says which (config/local_llm_weights.json,
    "vision"), and leaves out a reader it does not offer ("offered": false),
    as it does for the readers of Image Understanding (chat_routes.chat_vlm_models).
    """
    from my_app.services import local_llm_weights
    models = []
    readers = []

    # Get default vision model from settings
    default_model_id = config.IMAGE_ANALYSIS_MODEL

    try:
        # The table itself, not ModelSelector.get_local_models, which answers
        # an unreadable table with an empty list.
        for model_name in local_llm_weights.installed_aliases():
            model_id = f"local/{model_name}"
            row = local_llm_weights.entry(model_name) or {}
            if row.get("vision"):
                readers.append(model_name)
            if row.get("vision") and row.get("offered", True) is not False:
                models.append({
                    'id': model_id,
                    'name': f"{model_name} (Vision)",
                    'provider': 'local',
                    'dsgvoCompliant': True,
                    'isDefault': model_id == default_model_id
                })

        logger.info(f"[Canvas Vision] Found {len(models)} vision models")

    except Exception as e:
        # No entry in place of the list: the configured reader may not run
        # here, and a model that does not run is offered nowhere.
        logger.warning(f"[Canvas Vision] Failed to load models: {e}")
        return jsonify({'status': 'error', 'error': str(e), 'models': [], 'count': 0}), 503

    return jsonify({
        'status': 'success',
        'models': models,
        'count': len(models),
        # Every installed reader, the ones the list does not offer included:
        # what an image-analysis node may hold (stores/canvas.ts, modelNotHere).
        'localHere': _local_here(readers),
    })


@canvas_bp.route('/api/canvas/output-configs', methods=['GET'])
def get_output_configs():
    """
    Get list of available output/generation configs

    Returns:
        {
            "configs": [
                {
                    "id": "sd35_large",
                    "name": {"en": "SD 3.5 Large", "de": "SD 3.5 Large"},
                    "description": {...},
                    "icon": "🎨",
                    "color": "#10b981",
                    "mediaType": "image",
                    "backend": "comfyui"
                },
                ...
            ]
        }
    """
    try:
        configs = _load_config_summaries('output')
        return jsonify({
            'status': 'success',
            'configs': configs,
            'count': len(configs)
        })
    except Exception as e:
        logger.error(f"Error loading output configs: {e}")
        return jsonify({
            'status': 'error',
            'error': str(e),
            'configs': []
        }), 500


def _canvas_presets_dir() -> Path:
    """Where the ready-made workflows stand: schemas/canvas_presets."""
    return _get_schemas_path() / "canvas_presets"


@canvas_bp.route('/api/canvas/presets', methods=['GET'])
def list_canvas_presets():
    """The ready-made workflows the Canvas offers under "New".

    Each is a `.atcanvas` file of its own in schemas/canvas_presets, the same
    format a person exports, with a `preset` block that says where it hangs in
    the ring (`kind`: basic forms or explorations, `order`), what it yields
    (`medium`) and the i18n keys of its name and description. The surface reads
    them through the reader the import uses, so a preset is a workflow like any
    other; what it names -- perspectives, models, lineups, frames -- is resolved
    there when it is opened, against what this installation holds then.

    A file that cannot be read is left out and logged, not answered with an
    error: the other presets are still worth offering. That every file reads,
    and that everything it names exists, is tests/test_canvas_presets.py's.

    Resona's saved strategies (services/canvas_workflow_store.py) are something
    else and stay where they are.
    """
    presets = []
    for path in sorted(_canvas_presets_dir().glob('*.atcanvas')):
        try:
            data = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError) as e:
            logger.error(f"[Canvas] Preset {path.name} unreadable: {e}")
            continue
        if not isinstance(data, dict) or not isinstance(data.get('preset'), dict):
            logger.error(f"[Canvas] Preset {path.name} carries no preset block")
            continue
        presets.append(data)
    presets.sort(key=lambda d: (d['preset'].get('kind') != 'basic', d['preset'].get('order', 0)))
    return jsonify({'status': 'success', 'presets': presets})



# The name the empty workflow carried until 2026-10-01 (frontend
# lib/canvasFile.ts). Nobody gave it, so it is no name.
_LEGACY_DEFAULT_NAME = 'New Workflow'

# A device id is a folder name in the run store; only the alphabet the
# frontend's ids are made of (a UUID and a date) is taken as one.
_DEVICE_ID_RE = re.compile(r'[A-Za-z0-9_-]{1,128}')


def workflow_name(workflow) -> str:
    """The name somebody gave the workflow, or an empty string."""
    name = workflow.get('name') if isinstance(workflow, dict) else None
    name = name.strip() if isinstance(name, str) else ''
    return '' if name == _LEGACY_DEFAULT_NAME else name


def _workflow_prompt(workflow: dict) -> str:
    """The prompt in the workflow's first input node that has one."""
    for node in workflow.get('nodes') or []:
        if not isinstance(node, dict) or node.get('type') != 'input':
            continue
        text = node.get('promptText')
        if isinstance(text, str) and text.strip():
            return text.strip()
    return ''


def board_as_run(nodes: list, connections: list,
                 prompt_override=None, run_seed=None, run_index=None) -> tuple:
    """The board as one batch run ran it, for that run's workflow.json.

    A kept output reopens the board of its run in the Canvas, so the board has
    to say what the run did, in the Canvas's own nodes, and still vary when it
    is run as a batch again:
    - prompt mode: every input node carries the run's prompt, as the executor
      gives it to them (CanvasWorkflowExecutor._find_source_nodes);
    - a "Batch (+1)" seed node rendered its base plus the run's place, which
      becomes its base;
    - a run seed: a generation node with no seed node of its own was rendered
      with it (CanvasWorkflowExecutor, "Use run_seed if no connected seed
      node"), so it gets a "Batch (+1)" seed node with that base, wired as
      Resona's authoring wires one (canvas_graph_authoring.validate_and_expand).
      Alone it renders that seed; in a batch again it counts up from it.
    The executor itself still runs the board as given.
    """
    def as_run(n):
        if not isinstance(n, dict):
            return n
        if prompt_override is not None and n.get('type') == 'input':
            return {**n, 'promptText': prompt_override}
        if n.get('type') == 'seed' and n.get('seedMode') == 'increment':
            # Read as the executor reads it (as_seed). A base it cannot read
            # gave the generation no seed, which then rendered the run seed:
            # that becomes the base. Without a run seed it rendered a random
            # one, and the node stays as it was.
            base = as_seed(n.get('seedBase', 0))
            if base is None:
                return n if run_seed is None else {**n, 'seedBase': run_seed}
            return {**n, 'seedBase': base + run_index} if run_index else n
        return n

    run_nodes = [as_run(n) for n in nodes]
    run_connections = list(connections)
    if run_seed is None:
        return run_nodes, run_connections
    ids = {n.get('id') for n in run_nodes if isinstance(n, dict)}
    seeds = {n.get('id') for n in run_nodes if isinstance(n, dict) and n.get('type') == 'seed'}
    seeded = {c.get('targetId') for c in connections
              if isinstance(c, dict) and c.get('sourceId') in seeds}
    for n in list(run_nodes):
        if not isinstance(n, dict) or n.get('type') != 'generation' or n.get('id') in seeded:
            continue
        sid, k = f"{n['id']}__seed", 2
        while sid in ids:
            sid, k = f"{n['id']}__seed_{k}", k + 1
        ids.add(sid)
        x, y = n.get('x'), n.get('y')
        run_nodes.append({
            'id': sid, 'type': 'seed', 'seedMode': 'increment', 'seedBase': run_seed,
            'x': max(x - 220, 0) if isinstance(x, (int, float)) else 0,
            'y': (y + 160) if isinstance(y, (int, float)) else 0,
        })
        run_connections.append({'sourceId': sid, 'targetId': n['id'], 'label': None})
    return run_nodes, run_connections


@canvas_bp.route('/api/canvas/keep', methods=['POST'])
def keep_workflow():
    """
    Keep the board as it stands, as a run of its own.

    A favourite is a run (favorites_routes), and a board that has not run, or
    has been changed since, has none that holds it. This one holds nothing but
    the workflow, as the entity `canvas`; the favourites strip shows it, opens
    it back into the Canvas and saves it as a `.atcanvas` file.

    The board passes the intake first (canvas_executor.board_intake): a kept
    board stands in the favourites and opens from there.

    Body: {workflow: {name?, nodes: [...], connections: [...]}, device_id?}
    Returns 201 {status, run_id}; 400 when the body holds no workflow; 403
    {status: blocked, safety_block} when the intake refuses the board.
    """
    from config import JSON_STORAGE_DIR
    from my_app.services.pipeline_recorder import LivePipelineRecorder

    data = request.get_json(silent=True)
    workflow = data.get('workflow') if isinstance(data, dict) else None
    if (not isinstance(workflow, dict)
            or not isinstance(workflow.get('nodes'), list)
            or not isinstance(workflow.get('connections', []), list)):
        return jsonify({'status': 'error', 'error': 'workflow with nodes and connections expected'}), 400

    device_id = data.get('device_id')
    if device_id is not None and not (isinstance(device_id, str) and _DEVICE_ID_RE.fullmatch(device_id)):
        return jsonify({'status': 'error', 'error': 'device_id malformed'}), 400

    name = workflow_name(workflow)
    safety_level = resolve_safety_level()
    verdict, _node = board_intake(workflow['nodes'], level=safety_level, workflow=workflow)
    if not verdict.passed:
        logger.warning(f"[Canvas] Keeping refused at the intake ({verdict.field})")
        return jsonify({'status': 'blocked', 'error': verdict.reason,
                        'safety_block': verdict.block(),
                        'safety_level': safety_level}), 403
    run_id = generate_run_id(suffix='canvasfile')
    recorder = LivePipelineRecorder(
        run_id=run_id,
        config_name='canvas_workflow',
        safety_level=safety_level,
        device_id=device_id,
        base_path=JSON_STORAGE_DIR,
    )
    recorder.save_entity('canvas', workflow, metadata={
        'name': name,
        # What the strip writes on the plate: the name, else the prompt the
        # board starts from.
        'label': name or _workflow_prompt(workflow),
        'node_count': len(workflow['nodes']),
    })
    recorder.mark_complete()
    logger.info(f"[Canvas] Kept workflow {loggable(repr(name), 'title')} as {run_id}")
    return jsonify({'status': 'success', 'run_id': run_id}), 201



@canvas_bp.route('/api/canvas/execute-stream', methods=['POST'])
def execute_workflow_stream():
    """
    Start a canvas workflow run and stream its SSE events.

    Architecture (canvas-partial-recovery): the run no longer lives inside this
    request generator. It is started as a background job (canvas_run_service),
    which drives the CanvasWorkflowExecutor on a daemon thread and
    persists every event to events.jsonl + a status.json in the recorder run
    folder. This request is a TAIL over that job's event stream. If the client
    reconnects (GET variant below with ?after=<n>), it replays what it missed —
    lossless within a live process. If the backend dies mid-run, the finished
    nodes are already on disk and reachable via /api/media/image/<run_id> and
    /api/canvas/partial/<run_id>; the run is marked `interrupted` on next start.

    Events (unchanged contract for existing consumers; run_started is additive):
    - run_started: {run_id} - FIRST event, before any node; lets the client
                              store the run id so it can reconnect / recover.
    - started: {total_nodes: N} - Execution begins (back-compat).
    - progress: {node_id, node_type, status, message} - Node starts executing.
    - node_complete: {node_id, node_type, output_preview} - Node finished.
    - complete: {results, collectorOutput, executionOrder, exportPath, run_id}.
    - cancelled: the same keys, with what had finished before the run was
                 stopped (cancel_canvas_run below). Not an error.
    - error: {message} - Error occurred.

    The board passes the intake first (canvas_executor.board_intake), on the
    server, before the run exists. A refused board gets one `error` event,
    shaped as a failed run's, and no run.
    """
    from my_app.services import canvas_run_service

    try:
        data = request.get_json()
        if not data:
            def error_gen():
                yield f"event: error\ndata: {json.dumps({'message': 'JSON request expected'})}\n\n"
            return sse_response(error_gen())

        nodes = data.get('nodes', [])
        connections = data.get('connections', [])

        if not nodes:
            def error_gen():
                yield f"event: error\ndata: {json.dumps({'message': 'No nodes provided'})}\n\n"
            return sse_response(error_gen())

        device_id = data.get('device_id')
        logger.info(f"[Canvas Stream] Starting job with {len(nodes)} nodes, {len(connections)} connections")

        from flask import current_app
        app = current_app._get_current_object()
        # Resolved HERE, while the session is still in reach: the run itself
        # executes in a worker thread that cannot see it. So is whose the run
        # is (services/run_scope.py, UCD-591 F1.2).
        run_safety_level = resolve_safety_level()
        from my_app.services.run_scope import current_owner_scope
        run_owner_scope = current_owner_scope()
        intake, run = {}, {}

        def _intake_work(client_gone):
            """The board's intake, under the stream's breathing: it can ask the
            classifier, and the connection must not stay silent meanwhile.

            It runs before the run exists, so a refused board leaves no run, no
            record and no event file behind; a refusal can name people. Its one
            `yield ''` makes it a source of events and puts nothing on the wire.
            """
            if not client_gone.is_set():
                intake['verdict'] = board_intake(nodes, level=run_safety_level,
                                                 workflow=data.get('workflow'))
            yield ''

        def _tail(client_gone):
            """The run's events, with the leaving signal reaching the tail.

            Handed over as a FUNCTION rather than as a generator already made,
            which is how a source under this transport asks to be told that its
            reader has gone. The RUN is not cancelled by that -- it is a
            background job, it finishes and saves what it made, and a client
            that comes back reads every event of it from events.jsonl. Only the
            following ends, instead of sitting on the run registry's lock for
            five minutes for nobody.
            """
            return canvas_run_service.iter_events(run['id'], after=-1,
                                                  client_gone=client_gone)

        def generate():
            try:
                yield from events_with_heartbeat(
                    _intake_work, label='CANVAS-RUN-INTAKE', frame=lambda chunk: chunk)
                if 'verdict' not in intake:
                    logger.info("[Canvas Stream] The reader left during the intake; no run")
                    return
                verdict, node = intake['verdict']
                if not verdict.passed:
                    logger.warning(f"[Canvas Stream] Refused at the intake ({verdict.field})")
                    yield f"event: error\ndata: {json.dumps(intake_refusal(verdict, node))}\n\n"
                    return
                # Start the background job; get the run_id back BEFORE any node runs.
                run['id'] = canvas_run_service.start_run(
                    nodes=nodes, connections=connections, device_id=device_id, app=app,
                    safety_level=run_safety_level,
                    lang=str(data.get('lang') or '').strip() or None,
                    name=workflow_name(data.get('workflow')),
                    owner_scope=run_owner_scope,
                )
            except Exception as e:
                logger.error(f"[Canvas Stream] The run could not start: {e}")
                yield f"event: error\ndata: {json.dumps({'message': str(e)})}\n\n"
                return
            run_id = run['id']
            # run_started FIRST so the client can persist the run id immediately.
            yield f"event: run_started\ndata: {json.dumps({'run_id': run_id})}\n\n"
            # Back-compat: existing consumers key off `started`/total_nodes.
            yield f"event: started\ndata: {json.dumps({'total_nodes': len(nodes)})}\n\n"
            # A node waiting at the admission gate for the card emits
            # nothing, for as long as GPU_ADMISSION_ACQUIRE_TIMEOUT_S lets
            # it wait, and the tunnel in front of this server ends a
            # proxied request that has been silent for about a hundred
            # seconds. What goes out in between is an SSE comment: no
            # event, no field, nothing a reader of `data:` frames ever
            # sees. The events are untouched -- `frame` writes exactly the
            # line this loop wrote, and in the same order.
            try:
                yield from events_with_heartbeat(
                    _tail,
                    label='CANVAS-RUN-STREAM',
                    # id: carries the running event index for lossless reconnect.
                    frame=lambda rec: f"id: {rec['_i']}\nevent: {rec['type']}\ndata: {json.dumps(rec['data'])}\n\n",
                )
            except Exception as e:
                # The status line went out with the first frame, so a failure
                # from here on can only travel as this route's own error event.
                # Raised out of the generator instead, it leaves the client a
                # 200 with a torn, empty body and no word about why.
                logger.error(f"[Canvas Stream] {run_id}: {e}")
                yield f"event: error\ndata: {json.dumps({'message': str(e)})}\n\n"

        return sse_response(generate())

    except Exception as e:
        err_msg = str(e)
        logger.error(f"[Canvas Stream] Setup error: {err_msg}")
        def error_gen():
            yield f"event: error\ndata: {json.dumps({'message': err_msg})}\n\n"
        return sse_response(error_gen())


# Reconnect endpoint: re-attach to a still-running (or just-finished) job and
# replay everything after a given event index. This is what makes a torn live
# stream lossless — the client keeps its run_id and picks up where it dropped.
_RUN_ID_RE = re.compile(r'^run_[A-Za-z0-9_]+$')


@canvas_bp.route('/api/canvas/execute-stream/<run_id>', methods=['GET'])
def reconnect_workflow_stream(run_id: str):
    """Re-attach to an in-flight canvas run and tail its events after ?after=<n>
    (or the Last-Event-ID header). Same SSE frame format as the POST route."""
    from my_app.services import canvas_run_service

    if not _RUN_ID_RE.match(run_id or ''):
        def bad():
            yield f"event: error\ndata: {json.dumps({'message': 'invalid run_id'})}\n\n"
        return sse_response(bad())
    if _canvas_run_withheld(run_id):
        return jsonify({'error': 'Forbidden'}), 403

    # Resume point: ?after=<n> wins; else Last-Event-ID; else from the start.
    after = request.args.get('after', type=int)
    if after is None:
        leid = request.headers.get('Last-Event-ID')
        try:
            after = int(leid) if leid is not None else -1
        except ValueError:
            after = -1

    def _tail(client_gone):
        """As in the POST route above: the tail is told when its reader leaves,
        and the run behind it carries on regardless."""
        return canvas_run_service.iter_events(run_id, after=after,
                                              client_gone=client_gone)

    def generate():
        yield f"event: run_started\ndata: {json.dumps({'run_id': run_id})}\n\n"
        # The same breathing as the POST route above. This is the path a
        # client reaches after it has already lost one stream, so it is the
        # one place where a second silent gap must not cost it the run.
        try:
            yield from events_with_heartbeat(
                _tail,
                label='CANVAS-RUN-RECONNECT',
                frame=lambda rec: f"id: {rec['_i']}\nevent: {rec['type']}\ndata: {json.dumps(rec['data'])}\n\n",
            )
        except Exception as e:
            logger.error(f"[Canvas Reconnect] {run_id}: {e}")
            yield f"event: error\ndata: {json.dumps({'message': str(e)})}\n\n"

    return sse_response(generate())


@canvas_bp.route('/api/canvas/runs/<run_id>/status', methods=['GET'])
def get_canvas_run_status(run_id: str):
    """Cheap status snapshot for polling: state (running|complete|error|
    cancelled|interrupted|unknown) + last event index. Reads the live registry, then
    status.json on disk, then 'unknown'."""
    from my_app.services import canvas_run_service
    if not _RUN_ID_RE.match(run_id or ''):
        return jsonify({'error': 'invalid run_id'}), 400
    if _canvas_run_withheld(run_id):
        return jsonify({'error': 'Forbidden'}), 403
    return jsonify(canvas_run_service.get_status(run_id))


@canvas_bp.route('/api/canvas/runs/<run_id>/cancel', methods=['POST'])
def cancel_canvas_run(run_id: str):
    """Stop a canvas run (UCD-965, 2026-12-28): what it has on the card ends, no
    further node starts, and its stream ends with `cancelled` and what had
    finished until then.

    Answers the run's status, as the route above does. A run that has ended
    before is answered as it ended: a stop that comes too late is no failure.
    Only whoever may change the run stops it (services/run_scope.py)."""
    from my_app.services import canvas_run_service
    if not _RUN_ID_RE.match(run_id or ''):
        return jsonify({'error': 'invalid run_id'}), 400
    if _canvas_run_not_theirs(run_id):
        return jsonify({'error': 'Forbidden'}), 403
    status = canvas_run_service.cancel_run(run_id)
    return jsonify(status), 404 if status['state'] == 'unknown' else 200


@canvas_bp.route('/api/canvas/partial/<run_id>', methods=['GET'])
def get_canvas_partial(run_id: str):
    """Partial-result recovery for a torn run. Reads the finished outputs already
    persisted in the run's final/ folder and returns them as items with URLs that
    reuse the SAME media serve path completed runs use (/api/media/image/...).

    Response: {run_id, state, items: [{kind, url, node_label?, index}],
               prompts_pending}
      state: partial   - some but not all expected outputs are present
             complete  - the run finished (completed_at set)
             unknown   - no such run on disk
    """
    from my_app.services import canvas_run_service
    from my_app.routes.media_routes import _find_entities_by_type
    from my_app.services.pipeline_recorder import load_recorder
    from config import JSON_STORAGE_DIR

    # Strict sanitisation: only the run_ name shape; rules out path traversal.
    if not _RUN_ID_RE.match(run_id or ''):
        return jsonify({'error': 'invalid run_id'}), 400

    recorder = load_recorder(run_id, base_path=JSON_STORAGE_DIR)
    if recorder is None:
        return jsonify({'run_id': run_id, 'state': 'unknown',
                        'items': [], 'prompts_pending': 0}), 404
    # Whose the run is, asked of its record (services/run_scope.py, UCD-591 F1.2).
    from my_app.services.run_scope import can_read_run
    if not can_read_run(run_id, recorder.metadata):
        return jsonify({'error': 'Forbidden'}), 403

    entities = recorder.metadata.get('entities', [])
    image_entities = _find_entities_by_type(entities, 'image')

    items = []
    for idx, entity in enumerate(image_entities):
        filename = entity.get('filename')
        if not filename:
            continue
        file_path = recorder.final_folder / filename
        if not file_path.exists():
            continue
        meta = entity.get('metadata', {}) or {}
        # Only surface a label if it is trivially derivable; else index suffices.
        node_label = meta.get('node_title') or meta.get('config_id')
        item = {
            'kind': 'image',
            'url': f'/api/media/image/{run_id}/{idx}',  # same serve path as complete runs
            'index': idx,
        }
        if node_label and node_label != 'unknown':
            item['node_label'] = node_label
        items.append(item)

    # How many generations were expected but haven't landed yet. Best effort:
    # count generation nodes in workflow.json vs. images present.
    prompts_pending = 0
    try:
        wf_path = recorder.run_folder / 'workflow.json'
        if wf_path.exists():
            wf = json.loads(wf_path.read_text(encoding='utf-8'))
            gen_nodes = [n for n in wf.get('nodes', []) if n.get('type') == 'generation']
            prompts_pending = max(0, len(gen_nodes) - len(items))
    except Exception:
        prompts_pending = 0

    completed = recorder.metadata.get('completed_at') is not None
    # Cross-check the job registry: an interrupted/errored job is still 'partial'
    # from the recovery standpoint (finished pieces + a hard stop).
    state = 'complete' if completed else 'partial'
    _ = canvas_run_service  # (registry state is exposed via the status route)

    return jsonify({
        'run_id': run_id,
        'state': state,
        'items': items,
        'prompts_pending': prompts_pending,
    })


@canvas_bp.route('/api/interception/<preset_id>', methods=['GET'])
def get_interception_config(preset_id: str):
    """
    Get a single interception config by ID

    Used by the Canvas Interception node to fetch the context prompt
    when a preset is selected.

    Args:
        preset_id: The interception config ID (e.g., 'bauhaus', 'overdrive')

    Returns:
        Full config including context field with en/de translations
    """
    try:
        schemas_path = _get_schemas_path()
        config_path = schemas_path / "configs" / "interception" / f"{preset_id}.json"

        if not config_path.exists():
            return jsonify({
                'status': 'error',
                'error': f'Interception config not found: {preset_id}'
            }), 404

        with open(config_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        from schemas.engine.config_loader import draw_from_pool
        return jsonify({
            'status': 'success',
            'id': preset_id,
            'name': data.get('name', {}),
            'description': data.get('description', {}),
            # A pool preset hands out one entry, as the perspective chooser does.
            'context': draw_from_pool(data.get('context', {})),
            'parameters': data.get('parameters', {}),
            'display': data.get('display', {})
        })

    except Exception as e:
        logger.error(f"Error loading interception config {preset_id}: {e}")
        return jsonify({
            'status': 'error',
            'error': str(e)
        }), 500


@canvas_bp.route('/api/canvas/abort-batch', methods=['POST'])
def abort_batch():
    """
    Abort a running batch execution.

    Batch abort endpoint for workshop safety.

    Request body:
    {
        "batch_id": "batch_..."
    }
    """
    try:
        data = request.get_json()
        batch_id = data.get('batch_id') if data else None

        if not batch_id:
            return jsonify({'success': False, 'error': 'batch_id required'}), 400

        if batch_id in BATCH_ABORT_FLAGS:
            # Only whoever may change the batch's runs stops it
            # (services/run_scope.py, UCD-591 F1.2).
            from my_app.services.run_scope import can_mutate_scope
            if not can_mutate_scope(BATCH_ABORT_OWNERS.get(batch_id)):
                return jsonify({'success': False, 'error': 'Forbidden'}), 403
            BATCH_ABORT_FLAGS[batch_id] = True
            logger.info(f"[Canvas Batch] Abort requested for {batch_id}")
            return jsonify({'success': True, 'message': f'Abort requested for {batch_id}'})
        else:
            return jsonify({'success': False, 'error': f'Batch {batch_id} not found or already completed'}), 404

    except Exception as e:
        logger.error(f"[Canvas Batch] Abort error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@canvas_bp.route('/api/canvas/execute-batch', methods=['POST'])
def execute_batch():
    """
    Execute a canvas workflow multiple times with SSE streaming.

    Batch execution for research data production.
    Uses CanvasWorkflowExecutor and supports abort.

    Request body:
    {
        "workflow": {"nodes": [...], "connections": [...]},
        "count": 3,                    // Number of runs (for seed variance)
        "prompts": ["prompt1", ...],   // OR list of prompts (1 prompt = 1 run)
        "device_id": "...",            // Optional device identifier
        "base_seed": 42                // Optional base seed for reproducibility
    }

    Events:
    - batch_started: {batch_id, total_runs}
    - run_start: {run_index, total_runs, run_id}
    - progress: {run_index, node_id, node_type, status, message}
    - run_complete: {run_index, run_id, export_path, results}
    - batch_complete: {batch_id, total_runs, export_paths}
    - error: {message, run_index}

    The board passes the intake before the first run
    (canvas_executor.board_intake), and in prompt mode each prompt passes it
    before its run. A refused board is one `error` event, shaped as a failed
    run's, and no run; a refused prompt is its run's `run_error` with the
    block message, and the batch goes on with the next.
    """
    from schemas.engine.prompt_interception_engine import PromptInterceptionEngine, PromptInterceptionRequest
    import time

    # Resolved before the generator starts: the batch runs inside the generator,
    # on the worker thread of `events_with_heartbeat`. So is whose
    # the batch and its runs are (services/run_scope.py, UCD-591 F1.2).
    batch_safety_level = resolve_safety_level()
    from my_app.services.run_scope import current_owner_scope
    batch_owner_scope = current_owner_scope()
    import uuid

    try:
        data = request.get_json()
        if not data:
            def error_gen():
                yield f"event: error\ndata: {json.dumps({'message': 'JSON request expected'})}\n\n"
            return sse_response(error_gen())

        workflow = data.get('workflow', {})
        nodes = workflow.get('nodes', [])
        connections = workflow.get('connections', [])
        batch_name = workflow_name(workflow)

        if not nodes:
            def error_gen():
                yield f"event: error\ndata: {json.dumps({'message': 'No nodes in workflow'})}\n\n"
            return sse_response(error_gen())

        # Determine batch mode: prompts list OR count
        prompts = data.get('prompts')  # List of input prompts
        count = data.get('count', 1)   # Number of runs (seed variance)
        device_id = data.get('device_id')
        # Optional base seed. A whole number or nothing: a cleared field in the
        # batch dialog arrives as '' and stopped the batch at its first run.
        base_seed = as_seed(data.get('base_seed'))

        if prompts and len(prompts) > 0:
            total_runs = len(prompts)
            batch_mode = 'prompts'
        else:
            total_runs = count
            batch_mode = 'seed_variance'

        batch_id = generate_run_id(suffix="canvas_batch")

        def generate(client_gone):
            """Generator that yields SSE events for batch execution using CanvasWorkflowExecutor

            `client_gone` is the transport's leaving signal (services/
            streaming_response.py). It is read at the event boundary inside the
            run below -- the one place a closed tab used to be noticed.
            """
            try:
                # The board's intake, before any run of it. In prompt mode
                # the prompts replace the input nodes' texts, and each is
                # read below, for its run.
                verdict, node = board_intake(nodes, level=batch_safety_level,
                                             workflow=workflow,
                                             with_inputs=batch_mode != 'prompts')
                if not verdict.passed:
                    logger.warning(f"[Canvas Batch] Batch {batch_id} refused at the "
                                   f"intake ({verdict.field})")
                    yield f"event: error\ndata: {json.dumps(intake_refusal(verdict, node))}\n\n"
                    return

                # Initialize abort flag, and whose the batch is
                BATCH_ABORT_FLAGS[batch_id] = False
                BATCH_ABORT_OWNERS[batch_id] = batch_owner_scope

                logger.info(f"[Canvas Batch] Starting batch {batch_id}: {total_runs} runs ({batch_mode})")

                # Send batch_started event
                yield f"event: batch_started\ndata: {json.dumps({'batch_id': batch_id, 'total_runs': total_runs, 'batch_mode': batch_mode})}\n\n"

                export_paths = []
                engine = PromptInterceptionEngine()

                for run_index in range(total_runs):
                    # The signal, read where the next run would otherwise
                    # begin. Inside the loop over `execute_with_events()`
                    # below it is reached only once a run has something to
                    # say: a departure noticed BETWEEN two runs had already
                    # made the next run's recorder and its two directories,
                    # and a run whose executor yields nothing at all -- 'No
                    # source nodes found' -- was never checked at all, so
                    # every remaining run of a malformed batch executed for a
                    # reader that had gone.
                    if client_gone.is_set():
                        logger.info(
                            f"[Canvas Batch] Batch {batch_id}: reader gone "
                            f"before run {run_index}, remaining runs dropped")
                        _forget_batch(batch_id)
                        return
                    # Check abort flag before each run
                    if BATCH_ABORT_FLAGS.get(batch_id):
                        logger.info(f"[Canvas Batch] Batch {batch_id} aborted at run {run_index}")
                        yield f"event: batch_aborted\ndata: {json.dumps({'batch_id': batch_id, 'aborted_at_run': run_index, 'completed_runs': len(export_paths)})}\n\n"
                        break

                    run_id = f"{batch_id}_{run_index + 1:03d}"

                    # Get prompt override for this run (if using prompts mode)
                    prompt_override = prompts[run_index] if batch_mode == 'prompts' else None

                    # Calculate seed for this run (if using seed variance)
                    run_seed = None
                    if base_seed is not None:
                        run_seed = base_seed + run_index

                    yield f"event: run_start\ndata: {json.dumps({'run_index': run_index, 'total_runs': total_runs, 'run_id': run_id, 'seed': run_seed})}\n\n"

                    try:
                        if prompt_override is not None:
                            verdict = check_intake(prompt_override, level=batch_safety_level,
                                                   kind="text", field=f"prompts[{run_index}]")
                            if not verdict.passed:
                                logger.warning(f"[Canvas Batch] Run {run_index} refused at "
                                               f"the intake")
                                reason = verdict.reason or 'Content blocked by safety check'
                                refused = {'run_index': run_index, 'run_id': run_id,
                                           'error': reason, 'safety_block': verdict.block()}
                                yield f"event: run_error\ndata: {json.dumps(refused)}\n\n"
                                continue

                        # Initialize recorder for this run, with the board as
                        # THIS run ran it (board_as_run): a kept output reopens
                        # it in the Canvas.
                        run_nodes, run_connections = board_as_run(
                            nodes, connections, prompt_override, run_seed, run_index)
                        recorder = get_canvas_recorder(
                            run_id=run_id,
                            workflow={'name': batch_name, 'nodes': run_nodes,
                                      'connections': run_connections},
                            device_id=device_id,
                            batch_id=batch_id,
                            batch_index=run_index,
                            safety_level=batch_safety_level,
                            owner_scope=batch_owner_scope,
                        )

                        # Create executor for this run - use recorder's device_id
                        executor = CanvasWorkflowExecutor(
                            nodes=nodes,
                            connections=connections,
                            recorder=recorder,
                            run_id=run_id,
                            engine=engine,
                            prompt_override=prompt_override,
                            run_seed=run_seed,
                            run_index=run_index,
                            device_id=recorder.device_id,  # Use recorder's device_id
                            safety_level=batch_safety_level,
                            lang=str(data.get('lang') or '').strip() or None,
                        )

                        # Execute and yield events with run_index context
                        for event_type, event_data in executor.execute_with_events():
                            # Where the GeneratorExit of a closed tab used
                            # to land. Until this stream was carried by the
                            # shared transport, abandoning the response
                            # raised it at the `yield` below and the batch
                            # stopped right here: the node in flight
                            # finished, the remaining runs never started.
                            # Read at the same boundary, the signal restores
                            # exactly that -- and it has to, because every
                            # remaining run takes a GPU lease and renders
                            # onto the shared card for nobody.
                            # BATCH_ABORT_FLAGS cannot stand in for it:
                            # nothing sets the flag on a disconnect, and the
                            # batch id lived only in the tab that closed.
                            if client_gone.is_set():
                                logger.info(
                                    f"[Canvas Batch] Batch {batch_id}: reader gone "
                                    f"during run {run_index}, remaining runs dropped")
                                # Exactly what the abort path below does. An
                                # abandoned batch used to leave both entries
                                # standing for the life of the process: its
                                # flag in BATCH_ABORT_FLAGS, keyed by a batch
                                # id nothing will ever ask about again, and
                                # the in-flight run in the recorder registry.
                                cleanup_canvas_recorder(run_id)
                                _forget_batch(batch_id)
                                return
                            # Check abort during execution
                            if BATCH_ABORT_FLAGS.get(batch_id):
                                logger.info(f"[Canvas Batch] Batch {batch_id} aborted during run {run_index}")
                                cleanup_canvas_recorder(run_id)
                                yield f"event: batch_aborted\ndata: {json.dumps({'batch_id': batch_id, 'aborted_at_run': run_index, 'completed_runs': len(export_paths)})}\n\n"
                                # Clean up abort flag
                                _forget_batch(batch_id)
                                return

                            # Add run_index to event data
                            event_data['run_index'] = run_index
                            yield f"event: {event_type}\ndata: {json.dumps(event_data)}\n\n"

                        # Get result
                        run_result = executor.get_result()

                        if run_result.get('success'):
                            # Mark complete and cleanup
                            recorder.mark_complete()
                            export_path = str(recorder.run_folder)
                            export_paths.append(export_path)
                            cleanup_canvas_recorder(run_id)

                            yield f"event: run_complete\ndata: {json.dumps({'run_index': run_index, 'run_id': run_id, 'export_path': export_path, 'success': True})}\n\n"
                        else:
                            cleanup_canvas_recorder(run_id)
                            failed = {'run_index': run_index, 'run_id': run_id,
                                      'error': run_result.get('error', 'Unknown error')}
                            # A node the checks refused: its block message, for
                            # the safety window.
                            block = next((e['safety_block'] for e in run_result.get('errors') or []
                                          if isinstance(e, dict) and e.get('safety_block')), None)
                            if block:
                                failed['safety_block'] = block
                            yield f"event: run_error\ndata: {json.dumps(failed)}\n\n"

                    except Exception as e:
                        logger.error(f"[Canvas Batch] Run {run_index} failed: {e}")
                        import traceback
                        traceback.print_exc()
                        cleanup_canvas_recorder(run_id)
                        yield f"event: run_error\ndata: {json.dumps({'run_index': run_index, 'run_id': run_id, 'error': str(e)})}\n\n"

                # Clean up abort flag
                _forget_batch(batch_id)

                # Send batch_complete event (only if not aborted)
                if not BATCH_ABORT_FLAGS.get(batch_id):
                    yield f"event: batch_complete\ndata: {json.dumps({'batch_id': batch_id, 'total_runs': total_runs, 'completed_runs': len(export_paths), 'export_paths': export_paths})}\n\n"
                    logger.info(f"[Canvas Batch] Batch {batch_id} complete: {len(export_paths)} successful runs")

            except Exception as e:
                logger.error(f"[Canvas Batch] Fatal error: {e}")
                import traceback
                traceback.print_exc()
                # Clean up abort flag on error
                _forget_batch(batch_id)
                yield f"event: error\ndata: {json.dumps({'message': str(e)})}\n\n"

        def _breathing_frames():
            """The frames above, over a connection that keeps breathing.

            A node waiting at the admission gate for the card produces no
            event for as long as that wait lasts, and a batch waits once
            per run. `frame` is the identity: every frame written above
            goes on the wire byte for byte, and what fills the gaps is an
            SSE comment, which reaches no consumer as an event.

            The work itself stays in `generate` above, under the name the
            safety-coverage census knows it by. It is handed over as the
            FUNCTION, not as a generator already made, so that the transport
            passes it the leaving signal it asks for.
            """
            try:
                yield from events_with_heartbeat(
                    generate, label='CANVAS-BATCH', frame=lambda s: s,
                )
            except Exception as e:
                # `generate` turns its own failures into an error event; what
                # reaches here is what the transport itself could not carry.
                # The status line is long gone, so this is the only way left to
                # say so instead of tearing the body.
                logger.error(f"[Canvas Batch] Batch {batch_id}: {e}")
                yield f"event: error\ndata: {json.dumps({'message': str(e)})}\n\n"

        return sse_response(_breathing_frames())

    except Exception as e:
        err_msg = str(e)
        logger.error(f"[Canvas Batch] Setup error: {err_msg}")
        def error_gen():
            yield f"event: error\ndata: {json.dumps({'message': err_msg})}\n\n"
        return sse_response(error_gen())


