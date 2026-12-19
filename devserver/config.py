"""
Central configuration file for the AI4ArtsEd Web Server

Runtime-configurable settings live in _SETTINGS_DEFAULTS (bottom of this section).
Actual values come from user_settings.json, editable via Settings UI.
"""
import os
from pathlib import Path

# Base paths (defined early because used throughout config)
_SERVER_BASE = Path(__file__).parent.parent  # devserver parent = ai4artsed_development
_AI_TOOLS_BASE = Path(os.environ.get("AI_TOOLS_BASE", str(_SERVER_BASE)))  # default: nested under repo (same convention as dlbackend/ComfyUI); override only for external partitions

# Where the libraries of this process and of every process it starts keep their
# downloads and compiled kernels: below the installation folder, never in a
# user's home. The same table as _paths.sh exports for the start and download
# scripts and gpu_service/config.py sets for the GPU service;
# tests/test_install_paths.py holds the three to one layout. A value already in
# the environment wins. The libraries read these variables once, when they are
# imported, so server.py imports this module before anything that loads them.
INSTALL_ENV_DEFAULTS = {
    "HF_HOME": "huggingface",
    "U2NET_HOME": "cache/u2net",
    "TORCH_HOME": "cache/torch",
    "PYTORCH_KERNEL_CACHE_PATH": "cache/torch/kernels",
    "TRITON_CACHE_DIR": "cache/triton",
    "PIPER_HOME": "piper",
    "VOXCPM_HOME": "voxcpm",
}
for _name, _below_base in INSTALL_ENV_DEFAULTS.items():
    os.environ.setdefault(_name, str(_SERVER_BASE / _below_base))

# What the processes record about this machine while they run (measured model
# durations, the PIDs of child processes): run/ in the installation folder,
# which .gitignore keeps out of the repository.
RUN_DIR = _SERVER_BASE / "run"

# ============================================================================
# SERVER SETTINGS (static — not in Settings UI)
# ============================================================================
# The address the server listens on. 0.0.0.0 serves the institution's LAN; an
# installation reached only through a tunnel or a reverse proxy on this machine
# sets HOST=127.0.0.1, so no device in the network reaches the server past the
# proxy (UCD-591 F1.3).
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = 17802  # Development: 17802, Production: 17801
# The one peer whose X-Forwarded-Proto the server believes (server.py): the
# reverse proxy that terminates HTTPS on this machine, Caddy in an
# institution's LAN, cloudflared on the research instance. Both connect from
# 127.0.0.1. From every other peer the header is cleared, and what decides the
# Secure flag of the session cookie is then the connection itself (#173).
TRUSTED_PROXY = os.environ.get("TRUSTED_PROXY", "127.0.0.1")
# One participant's generation now parks a thread for the queue wait as well as
# the render, so a workshop group can hold a dozen at once — and this same pool
# serves the pages, the assets and the polls of everyone who is waiting.
# 192 since UCD-615 Stage 2 (2026-12-01): a seminar of 25 places with five runs
# each parks 125 threads on streams alone (the gate's MAX_WAITERS below), and the
# pages and polls of those 25 browsers need threads beside them.
THREADS = 192
# How many connections the public listener holds open at once, the parked streams
# included (waitress `connection_limit`, default 100). Above it waitress stops
# accepting, and a browser's next request waits in the kernel backlog. 300 leaves
# room for 25 browsers with up to six connections each beside 125 parked
# streams (UCD-615 Stage 2, S12).
CONNECTION_LIMIT = int(os.getenv("CONNECTION_LIMIT", "300"))

# --- The machine listener (UCD-615 Stage 2, S7/S9) ---
# A second listener of this same process, on 127.0.0.1 only, that serves the
# routes the platform's own services call with no session
# (my_app/lab/sign_in_gate.py MACHINE_ENDPOINTS: the GPU lease of the GPU service,
# the voice service and the ComfyUI nodes, and the chat proxy of the nodes) and
# /health. It has a thread pool of its own, so a lease heartbeat is answered
# while every thread of the public listener is parked on a stream; the gate and
# the usage tracker stay in this one process (my_app/utils/machine_listener.py).
# Its port is the public one plus MACHINE_PORT_OFFSET: 17811 in production
# (PORT=17801), 17812 in development. The GPU service's language model children
# start above it (gpu_service/config.py LLM_CHILD_PORT_BASE).
MACHINE_PORT_OFFSET = 10


def machine_port_for(port: int) -> int:
    """The machine listener's port beside a public port."""
    return int(port) + MACHINE_PORT_OFFSET


def machine_url_for(port: int) -> str:
    """The URL the platform's own services reach the machine listener at."""
    return f"http://127.0.0.1:{machine_port_for(port)}"


# PORT above is the development default; production exports PORT=17801, so the
# machine port follows the environment's PORT, not the constant.
MACHINE_PORT = int(os.getenv("MACHINE_PORT",
                             str(machine_port_for(int(os.getenv("PORT", str(PORT)))))))
MACHINE_THREADS = int(os.getenv("MACHINE_THREADS", "32"))

# Warm the next model on the card while the current run is still working.
# The gate decides whether there is measured room; this only switches the
# worker that acts on it. See my_app/services/gpu_warm_ahead.py.
GPU_WARM_AHEAD = os.environ.get("GPU_WARM_AHEAD", "true").lower() == "true"

# --- GPU admission (plant-wide serialization of heavy operations) ---
# One heavy operation on the card at a time, across processes: every ComfyUI
# run, the VoxCPM worker, Blender and a LoRA training hold a lease on the gate
# for their length. The gate lives in this process since stage 7 of the move
# to ComfyUI (my_app/services/gpu_gate.py); until then it was a module of the
# GPU service, and these settings stood in gpu_service/config.py under the
# same names. All overridable by environment.
# The hard ceiling on one wait — a backstop against a wedged plant, NOT a
# patience budget. Whoever waits keeps their place; a wait that ends in a refusal
# would send them to the back of the line on the next press, while everybody who
# arrived later moves up past them. So this sits far above any real queue.
GPU_ADMISSION_ACQUIRE_TIMEOUT_S = float(os.environ.get("GPU_ADMISSION_ACQUIRE_TIMEOUT_S", "5400"))
# Starting assumption for how long one heavy run takes, until the gate has
# measured a few. Replaced by a moving average of real holds, and REPORTED only:
# nobody is turned away on an estimate.
GPU_ADMISSION_ASSUMED_RUN_S = float(os.environ.get("GPU_ADMISSION_ASSUMED_RUN_S", "90"))
# The margin the forecast adds to the measured duration of the run on the
# card: a share of the measurement, never less than the floor. The countdown
# runs to measurement plus margin, and the wait turns unknown past that
# rather than the moment the run goes over its measurement. 300 s gets 75 s;
# 8 s gets the floor, a quarter of eight seconds being two (2026-11-02).
GPU_ADMISSION_FORECAST_BUFFER_SHARE = float(os.environ.get("GPU_ADMISSION_FORECAST_BUFFER_SHARE", "0.25"))
GPU_ADMISSION_FORECAST_BUFFER_MIN_S = float(os.environ.get("GPU_ADMISSION_FORECAST_BUFFER_MIN_S", "15"))
# Generously above the worst delay a heartbeat can suffer on a busy thread
# pool: a lease reaped while its generation is still running means two
# processes allocate at once, which is the failure this whole gate exists to
# prevent.
GPU_ADMISSION_HEARTBEAT_TIMEOUT_S = float(os.environ.get("GPU_ADMISSION_HEARTBEAT_TIMEOUT_S", "120"))
# A lease whose holder never reported in at all is a holder that left before
# the token reached it (a client that dropped its connection while it waited).
# It is collected after this grace instead of the full timeout above: the
# in-process holders beat every 10 s, the GPU service every 5 s.
GPU_ADMISSION_FIRST_BEAT_GRACE_S = float(os.environ.get("GPU_ADMISSION_FIRST_BEAT_GRACE_S", "30"))
GPU_ADMISSION_REAPER_INTERVAL_S = float(os.environ.get("GPU_ADMISSION_REAPER_INTERVAL_S", "5"))
# A waiting request parks a worker thread, so there has to be an end somewhere —
# but this is a limit of THREADS above, not a group size, and it is set high
# enough that an ordinary course never meets it. Turning somebody away costs them
# their place in the line, so this is a last resort against a
# silted-up pool, not a policy about how many may take part. 150 since UCD-615
# Stage 2 (2026-12-01): 25 places with five runs each queue 125, and 40 turned
# the 41st away in the seminar of 2026-11.
GPU_ADMISSION_MAX_WAITERS = int(os.environ.get("GPU_ADMISSION_MAX_WAITERS", "150"))
# How many consecutive unanswered sensor readings count as a lost sensor.
GPU_ADMISSION_BLIND_SAMPLES = int(os.environ.get("GPU_ADMISSION_BLIND_SAMPLES", "3"))
# How long the gate reads the card after asking ComfyUI to unload its models,
# waiting for the room an operation asked for. ComfyUI answers /free at once
# and unloads on its prompt worker, after the prompt that is executing if one
# is; the driver reports the memory back once that has happened.
GPU_ADMISSION_FREE_WAIT_S = float(os.environ.get("GPU_ADMISSION_FREE_WAIT_S", "30"))

# --- Dequeue policy: group runs that need the same model ---
# A model swap costs a load (SD3.5 Large measured at 110 s) and everybody still
# in line pays it, so a run whose model is already loaded may go ahead of one
# that would force a swap. Bounded in both directions: nobody is passed more
# than MAX_OVERTAKES times, and nobody waits longer than AFFINITY_MAX_WAIT_S
# before going next regardless of what is resident. Set AFFINITY=false for
# strict arrival order.
GPU_ADMISSION_AFFINITY = os.environ.get("GPU_ADMISSION_AFFINITY", "true").lower() == "true"
GPU_ADMISSION_MAX_OVERTAKES = int(os.environ.get("GPU_ADMISSION_MAX_OVERTAKES", "3"))
GPU_ADMISSION_AFFINITY_MAX_WAIT_S = float(os.environ.get("GPU_ADMISSION_AFFINITY_MAX_WAIT_S", "300"))
# A load and the run it was made for are one thing. The load releases the slot
# a moment before its own run asks for it, and without this the card starts a
# different model in exactly that moment — the load is then paid for nothing.
GPU_ADMISSION_POST_LOAD_RESERVE_S = float(os.environ.get("GPU_ADMISSION_POST_LOAD_RESERVE_S", "5"))

# --- Speculative prefetch --- OFF, and it must stay off until three things
# are fixed. While one run holds the card, the model the NEXT run needs could
# be loaded beside it, so its turn starts warm. That deliberately allocates
# next to a running operation — the one thing the gate otherwise prevents —
# and the arithmetic that was supposed to make it safe does not hold:
#
#   1. The measured footprint is a LOWER BOUND, not a size. free-at-admit is
#      read before the run evicts, the low-water mark is sampled every 5 s and
#      usually misses the peak, and a model that was already resident measures
#      only its activations. The live file has held 4802 MB, past the trust
#      threshold, for a model whose measured peak is 30253 MiB.
#   2. A ComfyUI warm is QUEUED, not executed. ComfyUI runs it minutes later,
#      after the gate has already admitted somebody else against the free
#      memory the warm had not taken yet.
#   3. get_queue_status() answers total=0 on any error, including a timeout
#      while ComfyUI streams weights off disk — so "the warm is done" is
#      reported while it is still loading, and the claim is released.
#
# Turning this on before those are settled reproduces the OOM the gate exists
# to prevent. Everything else here — the affinity ordering, the post-load
# reservation, the measured statistics, the forecast — runs without it.
GPU_ADMISSION_PREFETCH = os.environ.get("GPU_ADMISSION_PREFETCH", "false").lower() == "true"
GPU_ADMISSION_PREFETCH_HEADROOM_MB = float(os.environ.get("GPU_ADMISSION_PREFETCH_HEADROOM_MB", "10240"))
GPU_ADMISSION_PREFETCH_MIN_REMAINING_S = float(os.environ.get("GPU_ADMISSION_PREFETCH_MIN_REMAINING_S", "45"))

# CORS: Allowed origins for cross-origin requests
# Development origins are auto-generated from PORT; add production domains here.
# The built frontend (dist/) is served by this server and calls it from its own
# origin, which needs no entry here: an installation in an institution's LAN,
# at http://<server address>:17801 or behind Caddy at https://<host>, adds
# nothing (#173). An entry is for a page on ANOTHER origin, the Vite dev server.
CORS_ALLOWED_ORIGINS = [
    f'http://localhost:{PORT}',
    f'http://127.0.0.1:{PORT}',
    'http://localhost:5173',           # Vite dev server
    'https://lab.ai4artsed.org',       # Production domain
]

# ============================================================================
# SETTINGS (user_settings.json is the source of truth)
# ============================================================================
# These are the keys the settings page writes, with the value a key takes when
# user_settings.json does not name it. Without the file the backend does not
# start (reload_user_settings() in my_app/__init__.py);
# devserver/scripts/write_initial_settings.py writes it (installation guide,
# Phase 7). Actual values are loaded from user_settings.json at startup via
# reload_user_settings(). Edit via Settings UI — NOT here.
#
# Provider Prefix Format (for model values):
#   "local/model-name" → Local LLM
#   "<provider>/<the path the provider publishes>" → an external provider; the
#   names are the keys of config/llm_providers.json
#
_SETTINGS_DEFAULTS = {
    # UI & safety defaults (non-model)
    'UI_MODE': 'medium',
    'DEFAULT_SAFETY_LEVEL': 'kids',
    'DEFAULT_LANGUAGE': 'de',
    'DEFAULT_INTERCEPTION_CONFIG': 'user_defined',
    'EXTERNAL_LLM_PROVIDER': 'none',
    'DSGVO_CONFORMITY': True,
    # Forschungsdaten-Aufbewahrung: 'permanent' or '24h' (my_app/services/research_retention.py)
    'RESEARCH_DATA_RETENTION': 'permanent',
    # Model roles — NO hardcoded model names. Actual values come from user_settings.json.
    # Empty strings here ensure hasattr() works for import compatibility.
    # If user_settings.json is missing, server will NOT start (see __init__.py).
    'STAGE1_TEXT_MODEL': '',
    'STAGE2_INTERCEPTION_MODEL': '',
    'STAGE2_OPTIMIZATION_MODEL': '',
    'STAGE3_MODEL': '',
    'CHAT_HELPER_MODEL': '',
    # Knowledge Verdichtung (BIBLIOTHEK.md §3): the strong model that condenses a
    # raw document into the compact library form. Empty here -> resolved after
    # settings load to the strongest available STAGE model (see the resolver at
    # the bottom of reload_user_settings). The UNESCO corpus is public / not
    # DSGVO-critical, so a strong cloud model is appropriate — NOT a tiny local.
    'KNOWLEDGE_PROCESSING_MODEL': '',
    # How much the condensing model reasons per call (BIBLIOTHEK.md §3), sent
    # as OpenRouter's unified request field {"reasoning": {"effort": ...}}
    # (knowledge_processing.default_llm_fn) and only to a candidate on
    # OpenRouter. Empty: the field is not sent and the model reasons as long
    # as it likes -- on 2026-11-12 that was a median of 30k output tokens per
    # call with glm-5.3 (issue #138). Not shown on the settings page; set in
    # user_settings.json by hand, which a save from the page keeps.
    'KNOWLEDGE_REASONING_EFFORT': 'high',
    # Query translation for the library search (cross-lingual recall): a
    # micro-task for a LOCAL model -- llm_service cannot route provider-prefixed
    # cloud models. Empty: resolved at call time to the installation's local
    # translating role (resolve_knowledge_query_translation_model). Not shown on
    # the settings page; set in user_settings.json by hand, which a save keeps.
    'KNOWLEDGE_QUERY_TRANSLATION_MODEL': '',
    'PERSONA_MODEL': '',
    'RESONA_MODEL': '',
    # How much Resona reasons per call, sent as OpenRouter's unified request
    # field {"reasoning": {"effort": ...}} (knowledge_processing.reasoning_payload)
    # and only to a candidate on OpenRouter. Empty: the field is not sent and
    # OpenRouter applies the model's own default, which its catalogue gives as
    # "high" for anthropic/claude-opus-5.5 (read 2026-11-20). Raised to xhigh
    # for the complex planning questions Resona is asked. Not shown on the
    # settings page; set in user_settings.json by hand, which a save from the
    # page keeps.
    'RESONA_REASONING_EFFORT': 'xhigh',
    'CODING_MODEL': '',
    'IMAGE_ANALYSIS_MODEL': '',
    # The image model that describes the figures of a library document
    # (knowledge_processing.describe_figures). Empty: the condensing model
    # where it reads images, else IMAGE_ANALYSIS_MODEL
    # (knowledge_processing.figure_model, read at call time). The settings page
    # does not show it; it is set in user_settings.json by hand, as
    # RESONA_VIEW_VLM_MODEL is, and a save from the page keeps it.
    'KNOWLEDGE_IMAGE_MODEL': '',
    'SAFETY_MODEL': '',
    # The model of Resona's look at images, where it is not the look's own
    # default. llm_service.view_vlm_model reads it straight from
    # user_settings.json; it stands here so the load applies the key instead of
    # passing it over as unknown, and so a save from the settings page, which
    # does not show it, keeps it (settings_routes._file_after_save). Empty: the
    # default.
    'RESONA_VIEW_VLM_MODEL': '',
    # AI-Origin Disclosure (EU AI Act Art. 50). Nested dict, see watermark_service.py.
    # Metadata layer is the compliance core (machine-readable AI-origin marker).
    # Visible layer is optional and deployment-configurable.
    'WATERMARK': {
        'metadata_image': True,
        'metadata_video': True,
        'metadata_audio': True,
        'metadata_3d': True,
        'metadata_svg': True,
        'metadata_code': True,
        'metadata_include_model': True,
        'metadata_include_date': True,
        'metadata_include_prompt': False,
        'metadata_include_seed': False,
        'software_name': '',
        'visible_image': False,
        'visible_video': False,
        'visible_text': 'AI-generated',
        'visible_position': 'bottom-right',
        'visible_opacity': 0.3,
        'invisible_image': False,
        'invisible_payload': 'AI-generated',
    },
}

# UI_MODE was named after age groups (kids/youth/expert) until 2026-08-12 and
# was read as an age setting, which it never was — it decides how much the
# interface shows and how long a text it asks for. The old names stay readable
# so an installation that has not been resaved keeps its level instead of
# falling through to "no limit".
_UI_MODE_LEGACY = {'kids': 'easy', 'youth': 'medium'}


def normalise_ui_mode(value) -> str:
    """The current name for a UI_MODE value, legacy names included."""
    if not isinstance(value, str):
        return ''
    value = value.strip().lower()
    return _UI_MODE_LEGACY.get(value, value)


# Pre-initialize module globals for imports (overwritten by reload_user_settings at startup)
for _k, _v in _SETTINGS_DEFAULTS.items():
    globals()[_k] = _v
del _k, _v

# Populated by reload_user_settings(): the subset of _SETTINGS_DEFAULTS keys that
# were explicitly present in user_settings.json (vs. silently running on the coded
# default above). Surfaced by GET /api/settings/ so a default in use is never silent.
_USER_CONFIGURED_KEYS = set()


# Stage 5: Image Analysis Prompts (4 Theoretical Frameworks)
# Die vier Leserahmen stehen als Text in schemas/reading_frames/ und werden
# ueber my_app/services/reading_frames.py gelesen: was ein Rahmen vom Bild
# wissen will, ist Prompt-Inhalt und gehoert dorthin, wo Prompts stehen.

# ============================================================================
# STATIC CONFIGURATION (not in Settings UI — change only if you know what you're doing)
# ============================================================================

# Base paths
THIS_FILE = Path(__file__).resolve()
BASE_DIR = THIS_FILE.parent.parent
PUBLIC_DIR = Path(__file__).parent.parent / "public" / "ai4artsed-frontend" / "dist"
EXPORTS_DIR = BASE_DIR / "exports"
JSON_STORAGE_DIR = EXPORTS_DIR / "json"
UPLOADS_TMP_DIR = EXPORTS_DIR / "uploads_tmp"  # Temporary image uploads for img2img
# Scratch for readings, deliberately NOT under uploads_tmp: 2_start_comfyui.sh
# empties that directory wholesale, and the DevServer starts ComfyUI itself.
ANALYSIS_TMP_DIR = EXPORTS_DIR / "analysis_tmp"

# ============================================================================
# KNOWLEDGE LIBRARY (Wissensbibliothek — Tier F committed, Tier O operator)
# ============================================================================
# Two roots, decided 2026-10-10 (finding S-055 of the code review of 2026-10-10). EXPORTS_DIR and JSON_STORAGE_DIR
# above, at the repository root, hold the run data (the recorder, the legacy
# migration, the session routes, the thumbnails). The tree under devserver/
# holds what the knowledge scripts (devserver/scripts/knowledge_ingest.py,
# build_knowledge_index.py), the knowledge library, the Resona stores and the
# canvas stores write (devserver/exports), and the translation cache, the
# usage log and the BBQ runs (devserver/data). Merging the two would move
# data on every installed machine. A service names its root from HERE and
# never derives it from its own __file__ (finding S-077 of the code review of 2026-10-10).
DEVSERVER_DIR = THIS_FILE.parent  # .../ai4artsed_development/devserver
# State the server keeps across a restart (gitignored): the lab database
# (my_app/lab/db.py) and the list of released Commons pictures
# (my_app/services/commons_service.py).
VAR_DIR = DEVSERVER_DIR / "var"
DEVSERVER_EXPORTS_DIR = DEVSERVER_DIR / "exports"
DEVSERVER_JSON_DIR = DEVSERVER_EXPORTS_DIR / "json"
DEVSERVER_DATA_DIR = DEVSERVER_DIR / "data"
KNOWLEDGE_LIBRARY_DIR = DEVSERVER_DIR / "my_app" / "knowledge" / "library"      # Tier F (committed)
KNOWLEDGE_TIER_O_DIR = DEVSERVER_EXPORTS_DIR / "knowledge_library"              # Tier O uploads + derivatives (gitignored)
KNOWLEDGE_ORIGINALS_DIR = BASE_DIR / "resources" / "knowledge_originals"         # original PDFs (gitignored, resources/-idiom)
KNOWLEDGE_INDEX_DB = DEVSERVER_EXPORTS_DIR / "knowledge_index.sqlite"           # FTS index (gitignored, rebuildable)
KNOWLEDGE_EMBEDDING_CONFIG = DEVSERVER_DIR / "config" / "knowledge_embedding.json"  # local CPU embedding model config
KNOWLEDGE_EMBEDDINGS_ENABLED = os.environ.get("AI4ARTSED_KNOWLEDGE_EMBEDDINGS", "1").strip().lower() not in ("0", "false", "no", "off")
KNOWLEDGE_INGEST_SCRIPT = DEVSERVER_DIR / "scripts" / "knowledge_ingest.py"
KNOWLEDGE_INDEX_SCRIPT = DEVSERVER_DIR / "scripts" / "build_knowledge_index.py"

# Source PDFs of a corpus run (2026-11-12), in a folder of the installation
# that .gitignore keeps out of the repository:
# operator/<bereich>/<doc_id>.pdf, research/<doc_id>.pdf, unesco/<doc_id>.pdf
# and ZUORDNUNG_ZOTERO.tsv (tier, bereich, doc_id, …). Read only; the library
# runner (scripts/knowledge_run.py) and the retention step take it from here
# unless given --source-root.
KNOWLEDGE_SOURCE_ROOT = Path(os.environ.get(
    "AI4ARTSED_KNOWLEDGE_SOURCE_ROOT",
    str(_SERVER_BASE / "knowledge_source"),
))
# Extraction intermediates of a corpus run (raw text, blocks, exported
# figures), likewise gitignored: <root>/<tier>/<doc_id>.raw.md,
# <doc_id>.blocks.json, <doc_id>.figures/. Temporary for documents that are
# neither CC-licensed nor in the public domain; scripts/knowledge_retention.py
# lists and removes them.
KNOWLEDGE_WORK_ROOT = Path(os.environ.get(
    "AI4ARTSED_KNOWLEDGE_WORK_ROOT",
    str(_SERVER_BASE / "knowledge_work"),
))
# Copyright check of a condensation (knowledge_checks.check_verbatim_share):
# a word run of at least this many words found in the source counts as
# verbatim; the share of verbatim words in the output may not exceed the
# ceiling. These two numbers are the only copyright quantity. The share is
# measured on the text: the source's lists, the LITERATUR section and the
# figure descriptions are not counted, and a table of contents is removed
# before the model reads the source (clean_blocks). Ceiling 20 %
# (Projektleitung, 13.11.2026, raised from 15 % together with leaving the
# lists out; „20% Text. Bildbeschreibungen zählen nicht dazu.“).
KNOWLEDGE_VERBATIM_MIN_WORDS = 7
KNOWLEDGE_VERBATIM_MAX_SHARE = 0.20
# A passage of at least this many words that stands in the source as one piece
# is a long one. The processing cuts it where it carried it over itself (a
# figure's caption, a block of the source's bibliography section that is no
# reference) and gives it back to the summary model where the model wrote it,
# to restate it or to cut it to a quotation that carries a statement
# (knowledge_processing.cut_copy, revise_long_quotations; BIBLIOTHEK.md §3.6).
# Projektleitung, 29.11.2026, accepting this as proposed: „Verarbeitung kürzt
# lange Prosa-Läufe ohne Belegfunktion oder setzt sie in eigene Worte, bevor
# eine Verdichtung ins Repo geht“. 25 is the line the legal review of that day
# counted by (docs/analysis/WISSENSBIBLIOTHEK_VERDICHTUNGEN_RECHTSLAGE_2026-11-28.md).
KNOWLEDGE_VERBATIM_LONG_WORDS = 25

# Interpreter for the OFFLINE ingest (Docling + torch live in a separate venv so
# they are NEVER a devserver runtime dependency, BIBLIOTHEK.md §3). Default is
# the documented ingest venv of the installation (venvs/knowledge/bin/python,
# gitignored); override via env for other layouts. If the interpreter is
# missing at runtime the ingest job fails with a clear "Docling-venv fehlt" log
# line (Deployment failure class), it does NOT crash the server.
KNOWLEDGE_INGEST_VENV = _SERVER_BASE / "venvs" / "knowledge"
KNOWLEDGE_INGEST_PYTHON = os.environ.get(
    "KNOWLEDGE_INGEST_PYTHON",
    str(KNOWLEDGE_INGEST_VENV / "bin" / "python"),
)
# Interpreter for the index rebuild (stdlib-only script — the devserver's own
# venv is sufficient; sibling "venv" of the repo root, per PATH convention).
KNOWLEDGE_INDEX_PYTHON = os.environ.get(
    "KNOWLEDGE_INDEX_PYTHON",
    str(BASE_DIR / "venv" / "bin" / "python"),
)

# Env override for the Verdichtung model (ENV-override idiom): a value here wins
# over user_settings.json and the STAGE fallback below. Empty by default.
KNOWLEDGE_PROCESSING_MODEL_ENV = os.environ.get("AI4ARTSED_KNOWLEDGE_PROCESSING_MODEL", "").strip()


def resolve_knowledge_processing_model() -> str:
    """The effective model string for knowledge Verdichtung, in precedence order:
      1) AI4ARTSED_KNOWLEDGE_PROCESSING_MODEL (env),
      2) KNOWLEDGE_PROCESSING_MODEL (user_settings.json / Settings UI),
      3) the strongest available STAGE model (STAGE2_INTERCEPTION → STAGE1 →
         STAGE3 → STAGE4), 4) CHAT_HELPER_MODEL.
    Called by reload_user_settings after settings are applied so the resolved
    value lands on config.KNOWLEDGE_PROCESSING_MODEL for the role lookup."""
    for cand in (
        KNOWLEDGE_PROCESSING_MODEL_ENV,
        globals().get("KNOWLEDGE_PROCESSING_MODEL", ""),
        globals().get("STAGE2_INTERCEPTION_MODEL", ""),
        globals().get("STAGE1_TEXT_MODEL", ""),
        globals().get("STAGE3_MODEL", ""),
        globals().get("CHAT_HELPER_MODEL", ""),
    ):
        if (cand or "").strip():
            return cand.strip()
    return ""

def resolve_knowledge_query_translation_model() -> str:
    """The local model that gives a library search query its English variant:
    KNOWLEDGE_QUERY_TRANSLATION_MODEL where it is set by hand, else the role
    that translates into English (STAGE3_MODEL), else STAGE1_TEXT_MODEL -- the
    first of them that is local, since llm_service reaches the local backend
    only. Empty: no local model is configured, and the search runs on the
    query as typed."""
    from my_app.services.model_capabilities import is_local
    for cand in (
        globals().get("KNOWLEDGE_QUERY_TRANSLATION_MODEL", ""),
        globals().get("STAGE3_MODEL", ""),
        globals().get("STAGE1_TEXT_MODEL", ""),
    ):
        cand = (cand or "").strip()
        if cand and is_local(cand):
            return cand
    return ""

# There is no hardcoded provider fallback. Two lists used to live here, naming a
# provider order and one model literal per provider; they let a failed request answer
# from a different model than the one that was asked for, without the caller learning
# which. The only fallback the platform has is the chat chain in
# my_app/routes/chat_routes.py (build_model_candidate_chain), and that one reads
# hardware_matrix.json -- provider order, per-provider models and the DSGVO gate all
# come from the matrix. Do not re-add a list here.
COMFYUI_PORT = "17804"  # AI4ArtsEd embedded ComfyUI (17801=prod, 17802=dev, 17803=GPU, 17804=ComfyUI)
# The base URL the DevServer reaches ComfyUI under; twelve sites spelled it out
# from the port until 2026-10-10. Not overridable on its own: the manager
# (my_app/services/comfyui_manager.py) starts ComfyUI on COMFYUI_PORT, and a
# URL pointing elsewhere would point past the process it starts.
COMFYUI_URL = f"http://127.0.0.1:{COMFYUI_PORT}"

# ============================================================================
# COMFYUI AUTO-RECOVERY CONFIGURATION
# ============================================================================
# Controls automatic startup of ComfyUI when needed
COMFYUI_AUTO_START = os.environ.get("COMFYUI_AUTO_START", "true").lower() == "true"
COMFYUI_STARTUP_TIMEOUT = int(os.environ.get("COMFYUI_STARTUP_TIMEOUT", "120"))  # seconds
COMFYUI_HEALTH_CHECK_INTERVAL = float(os.environ.get("COMFYUI_HEALTH_CHECK_INTERVAL", "2.0"))  # seconds

# ============================================================================
# EXECUTOR POOL CONFIGURATION (Phase A Multi-Slot GpuGate)
# ============================================================================
COMFYUI_PINNED_VERSION = os.environ.get("COMFYUI_PINNED_VERSION", "0.44.2")
GPU_POOL_HEALTH_INTERVAL_S = float(os.environ.get("GPU_POOL_HEALTH_INTERVAL_S", "5.0"))
GPU_POOL_INVENTORY_TTL_S = float(os.environ.get("GPU_POOL_INVENTORY_TTL_S", "15.0"))
EXECUTOR_NODES_DEFAULTS_FILE = Path(__file__).parent / "config" / "executor_nodes.defaults.json"
EXECUTOR_NODES_FILE = Path(__file__).parent / "config" / "executor_nodes.json"


class ExecutorNodeConfig:
    """Configuration for one ComfyUI worker slot in the GpuGate ExecutorPool."""

    __slots__ = ("id", "url", "is_local", "vram_budget_mb", "worker_secret_env")

    def __init__(
        self,
        id: str,
        url: str,
        is_local: bool = False,
        vram_budget_mb=None,
        worker_secret_env=None,
    ):
        self.id = str(id).strip()
        self.url = str(url).strip().rstrip("/")
        self.is_local = bool(is_local)
        self.vram_budget_mb = (
            float(vram_budget_mb)
            if vram_budget_mb is not None and not isinstance(vram_budget_mb, bool)
            else None
        )
        self.worker_secret_env = (
            str(worker_secret_env).strip()
            if isinstance(worker_secret_env, str) and worker_secret_env.strip()
            else None
        )

    def worker_token(self) -> str:
        """Resolve the worker token from `worker_secret_env` at call time."""
        if not self.worker_secret_env:
            return ""
        return (os.environ.get(self.worker_secret_env) or "").strip()

    def to_public_dict(self) -> dict:
        """Public representation safe for status APIs (never includes secret values)."""
        return {
            "id": self.id,
            "url": self.url,
            "is_local": self.is_local,
            "vram_budget_mb": self.vram_budget_mb,
            "worker_secret_env": self.worker_secret_env,
            "auth_configured": bool(self.worker_token()),
        }

    def __repr__(self) -> str:
        return (
            f"ExecutorNodeConfig(id={self.id!r}, url={self.url!r}, "
            f"is_local={self.is_local!r}, vram_budget_mb={self.vram_budget_mb!r})"
        )


def _parse_executor_nodes_payload(raw) -> tuple:
    """Return `(nodes_list, pinned_version_override)` from parsed JSON."""
    pinned_override = None
    if isinstance(raw, dict):
        if "pinned_comfyui_version" in raw:
            val = raw.get("pinned_comfyui_version")
            pinned_override = str(val).strip() if val is not None else ""
        entries = raw.get("nodes")
    elif isinstance(raw, list):
        entries = raw
    else:
        raise ValueError("executor_nodes config must be a JSON object with 'nodes' or a JSON list")

    if not isinstance(entries, list) or not entries:
        raise ValueError("executor_nodes config must contain at least one node")

    seen_ids = set()
    parsed = []
    for idx, item in enumerate(entries):
        if not isinstance(item, dict):
            raise ValueError(f"executor_nodes[{idx}] must be an object")
        node_id = str(item.get("id") or "").strip()
        node_url = str(item.get("url") or "").strip().rstrip("/")
        if not node_id or not node_url:
            raise ValueError(f"executor_nodes[{idx}] requires non-empty 'id' and 'url'")
        if node_id in seen_ids:
            raise ValueError(f"duplicate executor node id: {node_id!r}")
        seen_ids.add(node_id)
        parsed.append(
            ExecutorNodeConfig(
                id=node_id,
                url=node_url,
                is_local=bool(item.get("is_local", False)),
                vram_budget_mb=item.get("vram_budget_mb"),
                worker_secret_env=item.get("worker_secret_env"),
            )
        )
    return parsed, pinned_override


def default_executor_node() -> ExecutorNodeConfig:
    """Single-machine backward-compatible default (`local-0` on COMFYUI_PORT)."""
    port = str(globals().get("COMFYUI_PORT", "17804")).strip() or "17804"
    return ExecutorNodeConfig(
        id="local-0",
        url=f"http://127.0.0.1:{port}",
        is_local=True,
        vram_budget_mb=None,
        worker_secret_env=None,
    )


def load_executor_nodes_with_meta() -> tuple:
    """Return `(nodes: list[ExecutorNodeConfig], pinned_version: str, explicit_config: bool)`.

    Without `executor_nodes.json` and without `EXECUTOR_NODES_JSON` /
    `EXECUTOR_NODES_PATH`, returns the exact 1-node default:
    `local-0 = http://127.0.0.1:<COMFYUI_PORT>, is_local=True, vram_budget_mb=None`.
    """
    import json as _json

    inline_json = (os.environ.get("EXECUTOR_NODES_JSON") or "").strip()
    if inline_json:
        nodes, pinned = _parse_executor_nodes_payload(_json.loads(inline_json))
        eff_pinned = COMFYUI_PINNED_VERSION if pinned is None else pinned
        return nodes, eff_pinned, True

    env_path = (os.environ.get("EXECUTOR_NODES_PATH") or "").strip()
    target_path = Path(env_path) if env_path else EXECUTOR_NODES_FILE
    if target_path.exists():
        raw = _json.loads(target_path.read_text(encoding="utf-8"))
        nodes, pinned = _parse_executor_nodes_payload(raw)
        eff_pinned = COMFYUI_PINNED_VERSION if pinned is None else pinned
        return nodes, eff_pinned, True

    return [default_executor_node()], COMFYUI_PINNED_VERSION, False


def load_executor_nodes() -> list:
    """Return the configured list of `ExecutorNodeConfig` instances."""
    nodes, _pinned, _explicit = load_executor_nodes_with_meta()
    return nodes

# ============================================================================
# HEARTMULA BACKEND CONFIGURATION
# ============================================================================
# HeartMuLa - Music generation from lyrics and tags using LLM + Audio Codec
# Model: HeartMuLa 3B (open-source, multilingual)
# VRAM: ~12-16GB recommended
#
HEARTMULA_ENABLED = os.environ.get("HEARTMULA_ENABLED", "true").lower() == "true"



# ============================================================================
# SUPERTONIC SPEECH SYNTHESIS
# ============================================================================
# The platform's speaking voice. Supertonic 3 is non-autoregressive — flow
# matching plus a speech autoencoder — so it speaks the text it was handed and
# cannot continue past it. Runs on the CPU; the GPU stays free for image and
# video. See DEVELOPMENT_DECISIONS.md, 2026-08-08, for the search and the
# voice policy.
SUPERTONIC_ENABLED = os.environ.get("SUPERTONIC_ENABLED", "true").lower() == "true"
SUPERTONIC_MODEL = os.environ.get("SUPERTONIC_MODEL", "supertonic-3")
# Its weights, fetched on the first sentence when they are not there yet: in
# cache/ of the installation, not in the library's default under the user's home.
SUPERTONIC_MODEL_DIR = (os.environ.get("SUPERTONIC_MODEL_DIR", "").strip()
                        or str(_SERVER_BASE / "cache" / "supertonic" / SUPERTONIC_MODEL))

# Measured 2026-08-08 on the 24-core dev machine: letting ONNX Runtime take all
# cores made the first sentence three times slower (1.42 s instead of 0.44 s),
# and 16 threads was worse still at 2.64 s. The contention costs more than the
# parallelism brings.
SUPERTONIC_THREADS = int(os.environ.get("SUPERTONIC_THREADS", "4"))

# Flow steps. Below four the voice turns tinny. Time rises with the count:
# 2 -> 0.47 s, 4 -> 0.71 s, 8 -> 1.35 s on a short first sentence.
# Four is the lowest count that still sounds acceptable to the ear:
# measured through /api/speech on sentences of 35/82/123/177 characters,
# 4 steps 0.43/0.58/0.75/0.95 s against 8 steps 0.57/0.90/1.2/1.6 s, the
# register unchanged.
SUPERTONIC_FLOW_STEPS = int(os.environ.get("SUPERTONIC_FLOW_STEPS", "4"))
SUPERTONIC_SPEED = float(os.environ.get("SUPERTONIC_SPEED", "1.0"))

# One loudness for the whole utterance (EBU R128). Deliberately not per
# sentence: the platform speaks sentence by sentence so the first words arrive
# quickly, and per-piece peak normalisation makes the loudness jump between them.
SUPERTONIC_LOUDNESS_LUFS = float(os.environ.get("SUPERTONIC_LOUDNESS_LUFS", "-18.0"))

# Die fuenf festgelegten Mischungen:
# F3 und F4 gekreuzt mit M2 und M4, in allen Kombinationen, die die
# 55-Prozent-Regel halten (seit 2026-11-30 je 55 weiblich zu 45 maennlich,
# vorher 60/40 und zwei Drittel). Nicht neu suchen, nicht ersetzen.
SUPERTONIC_VOICES = {
    "low":    {"F3": 0.55, "M2": 0.225, "M4": 0.225},
    "even":   {"F3": 0.55, "M4": 0.45},
    "mid":    {"F3": 0.275, "F4": 0.275, "M2": 0.45},
    "clear":  {"F3": 0.275, "F4": 0.275, "M4": 0.45},
    "bright": {"F4": 0.55, "M2": 0.225, "M4": 0.225},
}

# Used only when a caller names no voice AND asks for no rotation.
SUPERTONIC_DEFAULT_VOICE = os.environ.get("SUPERTONIC_DEFAULT_VOICE", "clear")

# The floor under which a run counts as having fallen into the male range, and
# is drawn again.
#
# The rule on the weighting is necessary but not sufficient. Supertonic is flow
# matching: every call starts from a freshly drawn noise sample, so the same
# weighting on the same sentence does not land in the same place twice. Measured
# 2026-08-08, twenty runs per voice on one sentence, share of runs below this
# floor: clear 1/20, bright 3/20, low 4/20, mid 4/20, even 9/20 — and the
# mixtures containing M2 threw single runs at 97, 102 and 115 Hz, which is not
# near the line but on the male preset.
#
# 140 Hz is where the gap sits: the pure presets measure 86-137 Hz for the male
# five and 157-197 Hz for the female five. Nothing of this model lands between.
#
# A seed does NOT solve this. It fixes which sample is drawn, not where the
# result for a new sentence lands. Drawing again does, and costs one further
# synthesis on the rare occasion.
SUPERTONIC_MIN_F0_HZ = float(os.environ.get("SUPERTONIC_MIN_F0_HZ", "140.0"))
SUPERTONIC_F0_REDRAWS = int(os.environ.get("SUPERTONIC_F0_REDRAWS", "3"))

# NOT seeded, on purpose. The noise comes from np.random.randn in
# supertonic/core.py; seeding immediately before the call gives byte-identical
# output (checked: six runs, spread 0 Hz). A voice that is never quite the same
# is a voice that claims no subject.


# ============================================================================
# ESPEAK NG SPEECH SYNTHESIS
# ============================================================================
# The computer voice from before AI, and the first column of the voices
# comparison. Nothing here was trained and nobody was recorded: rules turn the
# letters of a language into phonemes, and every phoneme is played as a handful
# of resonances. Written as `speak` for Acorn/RISC OS from 1995 by Jonathan
# Duddington, rewritten as eSpeak in 2007, forked to eSpeak NG in late 2015.
# See my_app/services/espeak_backend.py.
#
# Not downloaded and not vendored: it is a system package (`dnf install
# espeak-ng` / `apt install espeak-ng`), a few megabytes for over a hundred
# languages, running on the CPU. Piper embedded it as its phonemiser, so any
# machine that ran Piper has it already.
#
# Not the platform's voice; a caller reaches it only by naming it.
ESPEAK_ENABLED = os.environ.get("ESPEAK_ENABLED", "true").lower() == "true"

ESPEAK_BIN = os.environ.get("ESPEAK_BIN", "/usr/bin/espeak-ng")
ESPEAK_DATA_DIR = os.environ.get(
    "ESPEAK_DATA_DIR", "/usr/share/espeak-ng-data")

# The same loudness the other two are finished with. Three systems in one
# player, so a comparison between them cannot be a comparison of levels.
ESPEAK_LOUDNESS_LUFS = float(
    os.environ.get("ESPEAK_LOUDNESS_LUFS", str(SUPERTONIC_LOUDNESS_LUFS)))

# ============================================================================
# PIPER SPEECH SYNTHESIS
# ============================================================================
# The second machine of the voices comparison, in the third of its five
# columns, beside eSpeak NG. One
# file per voice, trained on one recorded dataset (VITS, 2021; Piper begun
# 2022 for the Rhasspy project, the installed 1.6.0 from the Home Assistant
# authors, 2025), and no control over emotion or register anywhere in it: the
# speaker heard is the recorded one. Not the platform's voice; a caller
# reaches it only by naming it. See my_app/services/piper_backend.py.
#
# Runs as a separate process in its own environment: a downloaded technology
# like every model here, fetched by download_piper.sh, with nothing of it in
# this repository. The separate environment also keeps its onnxruntime and
# espeak-ng data away from the platform's. On the CPU, 0.03-0.22 s per
# sentence (measured 2026-09-17); the card is never touched.
#
# Every platform language has an installed voice — Hebrew, which Supertonic
# lacks, and Bulgarian and Ukrainian, which VoxCPM2 answers in English — except
# Traditional Chinese (zh-hant, since 2026-10-29), which has none yet.
PIPER_ENABLED = os.environ.get("PIPER_ENABLED", "true").lower() == "true"

# The binary of that environment, and the directory of .onnx voices beside
# their sidecar JSONs. download_piper.sh creates both below PIPER_HOME
# (INSTALL_ENV_DEFAULTS above).
PIPER_BIN = os.environ.get(
    "PIPER_BIN", os.path.join(os.environ["PIPER_HOME"], "venv", "bin", "piper"))
PIPER_MODEL_DIR = os.environ.get(
    "PIPER_MODEL_DIR", os.path.join(os.environ["PIPER_HOME"], "models"))

# Which voice speaks when a caller names none, where the language matches.
# For every other language the backend takes that language's first installed
# voice. The German default is the Multilingual LibriSpeech model: the only
# German voice in this catalogue above 16 kHz, and the only one trained from
# scratch rather than retrained from an English base voice.
PIPER_DEFAULT_VOICE = os.environ.get(
    "PIPER_DEFAULT_VOICE", "de_DE-mls-medium")

# The same loudness target the other three are finished with, so that a
# comparison between the four in one player is a comparison of voices and not
# of levels. `speech_audio.to_wav` then scales a voice whose peaks would clip
# back to 0.99, which leaves it below the target (measured 2026-09-18 on the
# returned audio: the German corpus voice at −21.2 LUFS, the US English one at
# −18.0, against −18). Piper's own per-sentence peak normalisation is switched
# off at the source (`--no-normalize`), see
# docs/SPRACHSYNTHESE_PIPER_KONFIGURATION.md.
PIPER_LOUDNESS_LUFS = float(
    os.environ.get("PIPER_LOUDNESS_LUFS", str(SUPERTONIC_LOUDNESS_LUFS)))

# ----------------------------------------------------------------------------
# VOXCPM2 — the synthesiser that is asked for a voice in words
# ----------------------------------------------------------------------------
# The third procedure for asking a machine for a feeling, next to Supertonic's
# mixture over fixed presets and Piper's nothing-to-ask-for. Here the speaker
# is described in words INSIDE the utterance — "(A young woman, gentle and
# sweet voice)Guten Tag." — so the model decides for itself which part of the
# string is an instruction and which part is what to say. Left empty, nothing
# is asked and it reads the delivery off the sentence.
#
# It is here because Qwen3-TTS is gone: a transformers upgrade elsewhere in the
# platform's environment broke it on 2026-08-12. This one therefore does not
# live in that environment at all. `voxcpm` pins datasets<4 and gradio>=6
# against the platform's 4.5.0 and 5.50.0, so it runs as a separate process in
# its own venv, like Piper — but resident, because loading 2 B parameters onto
# the GPU costs about 25 seconds against 0.3 seconds of speaking.
#
# Not the platform's voice; a caller reaches it only by naming it.
# download_voxcpm.sh installs it, voxcpm_service/server.py is the worker,
# 2_start_voxcpm.sh starts it. See my_app/services/voxcpm_backend.py.
VOXCPM_ENABLED = os.environ.get("VOXCPM_ENABLED", "true").lower() == "true"

# 17801=prod, 17802=dev, 17803=GPU, 17804=ComfyUI, 17805=VoxCPM2 worker.
VOXCPM_URL = os.environ.get("VOXCPM_URL", "http://127.0.0.1:17805")

# Started on demand, like ComfyUI and the GPU service. The timeout covers a
# cold load of the model, not a synthesis: nothing here caps how long speaking
# may take.
VOXCPM_AUTO_START = os.environ.get("VOXCPM_AUTO_START", "true").lower() == "true"
VOXCPM_STARTUP_TIMEOUT = int(os.environ.get("VOXCPM_STARTUP_TIMEOUT", "300"))
VOXCPM_HEALTH_CHECK_INTERVAL = float(
    os.environ.get("VOXCPM_HEALTH_CHECK_INTERVAL", "2.0"))

# The two settings the model card documents, at the values its own examples
# use. cfg_value is how closely the diffusion follows what was asked for;
# inference_timesteps is how many steps it takes to get there.
VOXCPM_CFG_VALUE = float(os.environ.get("VOXCPM_CFG_VALUE", "2.0"))
VOXCPM_INFERENCE_TIMESTEPS = int(
    os.environ.get("VOXCPM_INFERENCE_TIMESTEPS", "10"))

# The same loudness as the others, for the same reason.
VOXCPM_LOUDNESS_LUFS = float(
    os.environ.get("VOXCPM_LOUDNESS_LUFS", str(SUPERTONIC_LOUDNESS_LUFS)))

# ============================================================================
# GPU SERVICE (Media inference only: Diffusers, HeartMuLa, StableAudio)
# ============================================================================
# GPU Service handles media generation AND LLM inference (llama-cpp-python in-process).
#
_DEFAULT_GPU_SERVICE_URL = os.environ.get("GPU_SERVICE_URL", "http://localhost:17803")
GPU_SERVICE_URL = _DEFAULT_GPU_SERVICE_URL
GPU_SERVICE_TIMEOUT = 60      # Health checks, status

# Dedicated safety classifier service (defaults to GPU_SERVICE_URL for
# single-machine deployments). Point SAFETY_SERVICE_URL at a LAN classifier
# worker to move the safety model off the orchestrator GPU while keeping
# single-machine setups unchanged.
_SAFETY_SERVICE_URL_ENV = os.environ.get("SAFETY_SERVICE_URL", "").strip()
SAFETY_SERVICE_URL = _SAFETY_SERVICE_URL_ENV or GPU_SERVICE_URL
# Optional env-var indirection (analogous to ExecutorNodeConfig.worker_secret_env)
# or direct token from the environment; never store token literals in git.
SAFETY_SERVICE_SECRET_ENV = os.environ.get("SAFETY_SERVICE_SECRET_ENV", "").strip()
SAFETY_SERVICE_TOKEN = os.environ.get("SAFETY_SERVICE_TOKEN", "").strip()
SAFETY_SERVICE_TOKEN_HEADER = "X-AI4ArtsEd-Worker-Token"
_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1", "::ffff:127.0.0.1"})


def _normalized_endpoint(url: str) -> tuple:
    from urllib.parse import urlparse

    parsed = urlparse((url or "").strip())
    scheme = (parsed.scheme or "http").lower()
    host = (parsed.hostname or "").strip().lower()
    if host in _LOOPBACK_HOSTS:
        host = "loopback"
    port = parsed.port
    if port is None:
        port = 443 if scheme == "https" else 80
    return scheme, host, port


def safety_service_url() -> str:
    """Effective base URL for the safety classifier service."""
    configured = (SAFETY_SERVICE_URL or "").strip()
    gpu_url = (GPU_SERVICE_URL or "").strip()
    if not _SAFETY_SERVICE_URL_ENV and configured == _DEFAULT_GPU_SERVICE_URL and gpu_url != _DEFAULT_GPU_SERVICE_URL:
        return gpu_url.rstrip("/")
    return (configured or gpu_url).rstrip("/")


def safety_service_token() -> str:
    """Resolve the worker authentication token for SAFETY_SERVICE_URL at call time."""
    env_name = (SAFETY_SERVICE_SECRET_ENV or "").strip()
    if env_name:
        return (os.environ.get(env_name) or "").strip()
    direct = (SAFETY_SERVICE_TOKEN or "").strip()
    if direct:
        return direct
    return (os.environ.get("SAFETY_SERVICE_TOKEN") or "").strip()


def safety_service_headers() -> dict:
    """HTTP auth headers for requests to SAFETY_SERVICE_URL (empty when no token set)."""
    tok = safety_service_token()
    return {SAFETY_SERVICE_TOKEN_HEADER: tok} if tok else {}


def is_external_safety_service(safety_url=None, gpu_url=None) -> bool:
    """True when the safety classifier targets a host/endpoint outside the local GPU service."""
    s_url = safety_service_url() if safety_url is None else str(safety_url).strip()
    g_url = (GPU_SERVICE_URL or "").strip() if gpu_url is None else str(gpu_url).strip()
    if not s_url:
        return False
    s_scheme, s_host, s_port = _normalized_endpoint(s_url)
    if s_host and s_host != "loopback":
        return True
    if not g_url:
        return False
    g_scheme, g_host, g_port = _normalized_endpoint(g_url)
    return (s_scheme, s_host, s_port) != (g_scheme, g_host, g_port)


# --- Blender (headless mesh rendering) ---
# The one download_blender.sh puts into the installation folder, else the
# system's.
_OWN_BLENDER = _SERVER_BASE / "blender" / "blender"
BLENDER_PATH = os.environ.get("BLENDER_PATH", str(_OWN_BLENDER) if _OWN_BLENDER.is_file() else "/usr/bin/blender")
BLENDER_SCRIPTS_PATH = os.environ.get("BLENDER_SCRIPTS_PATH", str(Path(__file__).parent / "blender_scripts"))


# How many cloud answers the platform may read at once. The one reader
# (services/openai_style_stream.py) holds this many slots for the whole
# installation, and every caller takes one for exactly as long as its answer
# is in flight: the chat surface, the pipeline engine, the image checks and
# the nightly knowledge processing all share it (decision of 2026-11-24:
# 10, UCD-505). Local models are not reached over this gate — ComfyUI's own
# queue serializes them.
LLM_MAX_CONCURRENT = int(os.environ.get("LLM_MAX_CONCURRENT", "10"))

# How many of those slots one participant seat may hold at once (UCD-591
# F1.7, 2026-11-30). A seat is one place of a course (place_id), or the
# participant's account where no place is known. Without it one seat could
# open ten streams and close the gate above for the whole installation.
# Educators, admins and the platform's own calls (no seat) are not counted
# here; the gate above still bounds them. 5 since UCD-615 Stage 2
# (2026-12-01): a seminar place runs up to five calls at once
# (tests/test_seminar_load_harness.py RUNS_PER_SEAT).
LLM_MAX_CONCURRENT_PER_SEAT = int(os.environ.get("LLM_MAX_CONCURRENT_PER_SEAT", "5"))
# How long a participant's call waits for one of its seat's slots before it
# is refused with an error, in seconds.
LLM_SEAT_WAIT_S = 90

# The largest request body the DevServer accepts at all (UCD-591 F1.6), in
# bytes. my_app/__init__.py refuses a body whose declared length is larger
# with a JSON 413 before any route runs (`_refuse_oversized_body`); werkzeug's
# own refusal comes only when a route reads the body. 512 MB leaves room for
# the LoRA training uploads (many images in one request) and for audio and
# video inputs.
MAX_CONTENT_LENGTH = int(os.environ.get("MAX_CONTENT_LENGTH", str(512 * 1024 * 1024)))
# The largest single image /api/media/upload/image accepts, in bytes. The
# route reads one byte past this and refuses the upload with 413 when the
# byte is there, so an image is never read whole into memory beyond it.
MAX_IMAGE_UPLOAD_BYTES = int(os.environ.get("MAX_IMAGE_UPLOAD_BYTES", str(32 * 1024 * 1024)))

# Output caps are forbidden on this platform except where a provider API
# refuses the request without one. Anthropic's Messages API, direct and over
# Bedrock, requires max_tokens, so a caller that passes no cap sends this
# model ceiling: a smaller number cuts a text off mid-sentence, and a
# reasoning model spends it on chain-of-thought before a line of the answer
# is written.
ANTHROPIC_MAX_TOKENS_CEILING = 64000


NO_TRANSLATE = False  # Set to True to skip translation of prompts
ENABLE_LEGACY_MIGRATION = os.environ.get("ENABLE_LEGACY_MIGRATION", "true").lower() == "true"  # Auto-migrate legacy export folders on startup

# ----------------------------------------------------------------------------
# WIKIPEDIA RESEARCH - Fundamental Interception Capability
# ----------------------------------------------------------------------------
# Enables LLM to fetch Wikipedia content during prompt interception using
# <wiki lang="de">term</wiki> markers in its output.
#
# Language Detection: Default language is auto-detected from user's input.
# WIKIPEDIA_FALLBACK_LANGUAGE is only used when input language cannot be determined.
#
WIKIPEDIA_MAX_ITERATIONS = int(os.environ.get("WIKIPEDIA_MAX_ITERATIONS", "3"))
WIKIPEDIA_MAX_LOOKUPS_PER_ITERATION = int(os.environ.get("WIKIPEDIA_MAX_LOOKUPS_PER_ITERATION", "5"))
WIKIPEDIA_FALLBACK_LANGUAGE = os.environ.get("WIKIPEDIA_FALLBACK_LANGUAGE", "de")  # Fallback when input lang unknown
WIKIPEDIA_CACHE_TTL = int(os.environ.get("WIKIPEDIA_CACHE_TTL", "3600"))  # Cache TTL in seconds (default 1h)

# Translation Prompt
TRANSLATION_PROMPT = """Translate the following text to English. CRITICAL RULES:
1. Preserve ALL brackets exactly as they appear: (), [], {{}}, and especially triple brackets ((()))
2. Do NOT remove or modify any brackets or parentheses
3. Translate the prompt into English with maximal semantic preservation. Maintain the original structure, and preserve all culturally specific terms or non-translatable phrases in their original form. 
4. Do not translate proper names, ritual terms, or material names unless they have a common English usage. Instead, leave them untranslated and preserve their position. 
5. Do not paraphrase, interpret, or summarize. Do not add any comments or explanations.
6. Do NOT add any meta-comments or explanations
7. Output ONLY the translated text, nothing else
8. If text is already in English, return it unchanged!
9. Maintain the exact structure and formatting

Text to translate:

{text}"""

ANALYSIS_SYSTEM_PROMPT = """You are an art historian providing a formal image analysis. You are not from a western country. You do not redpruce western patterns of observation. Follow this exact structure:

1. Material and medial properties: State the specific media type (oil painting, photograph, digital image, sculpture, etc.)

2. Pre-iconographic description: Describe ONLY what is directly visible:
   - Objects, figures, settings
   - Spatial relationships and composition
   - Colors, textures, forms
   - Perspective and visual structure

3. Iconographic analysis: Interpret symbolic meanings and cultural references based on what is visible. State interpretations as facts, not possibilities.

4. Iconological interpretation: Present the cultural and conceptual meanings as direct statements.

CRITICAL RULES:
- NEVER use phrases like "it could be", "possibly", "might be", "difficult to determine", "without additional context"
- NEVER apologize or explain limitations
- NEVER mention what you cannot see or determine
- State ALL interpretations as facts, not suggestions
- Write in complete, declarative sentences
- If something is unclear, make your best interpretation and state it as fact
- NEVER end with disclaimers like "Please note", "These analyses", "should be considered", "interpretations rather than"
- NEVER add meta-comments about your analysis
- END your response after completing step 4, with NO additional text"""

# Model Mapping Configuration
LOCAL_TO_OPENROUTER_MAP = {
    # Maps a local model's base name to its OpenRouter equivalent.
    "deepcoder": "agentica-org/deepcoder-14b-preview",
    "deepseek-r1": "deepseek/deepseek-r1",
    "gemma-2-9b-it": "google/gemma-2-9b-it",
    "gemma-2-27b-it": "google/gemma-2-27b-it",
    "gemma-3-1b-it": "google/gemma-3-1b-it",
    "gemma-3-4b-it": "google/gemma-3-4b-it",
    "gemma-3-12b-it": "google/gemma-3-12b-it",
    "gemma-3-27b-it": "google/gemma-3-27b-it",
    "gemma-3n-e4b-it": "google/gemma-3n-e4b-it",
    "shieldgemma-9b": "google/shieldgemma-9b",
    "llava": "liuhaotian/llava-7b",
    "llava:13b": "liuhaotian/llava-13b",
    "llama-3.1-8b-instruct": "meta-llama/llama-3.1-8b-instruct",
    "llama-3.2-1b-instruct": "meta-llama/llama-3.2-1b-instruct",
    "llama-3.3-8b-instruct": "meta-llama/llama-3.3-8b-instruct",
    "llama-guard-3-1b": "meta-llama/llama-guard-3-1b",
    "llama-guard-3-8b": "meta-llama/llama-guard-3-8b",
    "codestral": "mistralai/codestral",
    "mistral-7b": "mistralai/mistral-7b",
    "mistral-nemo": "mistralai/mistral-nemo",
    "mistral-small:24b": "mistralai/mistral-small-24b",
    "mixtral-8x7b-instruct": "mistralai/mixtral-8x7b-instruct",
    "ministral-8b": "mistralai/ministral-8b",
    "phi-4": "microsoft/phi-4",
    "qwen2.5-translator": "qwen/qwen2.5-translator",
    "qwen2.5-32b-instruct": "qwen/qwen2.5-32b-instruct",
    "qwen3-8b": "qwen/qwen3-8b",
    "qwen3-14b": "qwen/qwen3-14b",
    "qwen3-30b-a3b": "qwen/qwen3-30b-a3b",
    "qwq-32b": "qwen/qwq-32b",
    "sailor2-20b": "sailor2/sailor2-20b",
}

OPENROUTER_TO_LOCAL_MAP = {v: k for k, v in LOCAL_TO_OPENROUTER_MAP.items()}

# Cache Configuration
PROMPT_CACHE = {}

# API Cache Control (for Browser Caching)
# Development: Set to True to disable all API caching (aggressive no-cache headers)
# Production: Set to False to enable intelligent caching (configs/models: 5min cache)
DISABLE_API_CACHE = os.environ.get("DISABLE_API_CACHE", "true").lower() == "true"

# Cache strategy for production (only applies when DISABLE_API_CACHE=False)
# Only GET requests to these routes will be cached. POST/SSE are never cached by browsers.
# Private since 2026-11-15: these routes answer only a signed-in browser
# (my_app/lab/sign_in_gate.py), and a shared cache (the Cloudflare edge) must
# not hand their answer to anybody else. Only a 200 is kept (my_app/__init__.py).
CACHE_STRATEGY = {
    "/api/config/": "private, max-age=300",         # Configs: 5 minutes
    "/pipeline_configs_": "private, max-age=300",   # Metadata: 5 minutes
    "/api/models/": "private, max-age=300",         # Models: 5 minutes (matches backend cache TTL)
}

# Logging Configuration
LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")
LOG_FORMAT = '%(asctime)s - %(levelname)s - %(message)s'

# Request Timeouts (in seconds)
# Every LLM call, provider or local, as (connect, read): 10 s to connect, so
# an unreachable provider or a dead GPU service fails fast. The read value is
# the longest SILENCE on the socket that requests tolerates, not a deadline
# for the whole answer: a stream that keeps sending is never cut, however long
# it runs. 90 s used to cut off reasoning models mid-thought, and a cut-off
# read failed the safety verifies closed on a prompt that was fine, so the
# ceiling sits far above any pause a working model makes. Until UCD-591 F1.7
# (2026-11-30) there was no read ceiling at all, and a provider that accepted
# the connection and then fell silent held a slot of the cloud gate below for
# good; ten of those closed the gate for the whole installation.
LLM_READ_TIMEOUT_S = int(os.environ.get("LLM_READ_TIMEOUT_S", "600"))
LLM_TIMEOUT = (10, LLM_READ_TIMEOUT_S)
COMFYUI_TIMEOUT = 480  # 8 minutes for data-rich workflows
POLLING_TIMEOUT = 15

# ComfyUI queue management — reject submissions when queue is too deep.
# Shallow queue = fast "busy" feedback (good UX) vs deep queue = long silent waits + timeouts.
# At depth 10 with avg ~45s/job, worst-case wait is ~450s (within 480s COMFYUI_TIMEOUT).
# Frontend shows friendly i18n message on queue-full (generationError.busy).
COMFYUI_MAX_QUEUE_DEPTH = int(os.environ.get("COMFYUI_MAX_QUEUE_DEPTH", "10"))

# Base paths for model resolution (configure these to your actual paths)
# Note: _SERVER_BASE and _AI_TOOLS_BASE are defined at top of file
COMFYUI_BASE_PATH = os.environ.get("COMFYUI_PATH", str(_SERVER_BASE / "dlbackend" / "ComfyUI"))

# LoRA Training Paths (Kohya SS)
KOHYA_DIR = Path(os.environ.get("KOHYA_DIR", str(_AI_TOOLS_BASE / "kohya_ss_new")))
LORA_OUTPUT_DIR = Path(os.environ.get("LORA_OUTPUT_DIR", str(Path(COMFYUI_BASE_PATH) / "models" / "loras")))
TRAINING_DATASET_DIR = KOHYA_DIR / "dataset"
TRAINING_LOG_DIR = KOHYA_DIR / "logs"
# Note: Output prefix (e.g. "sd35_") is determined by the model-specific config generator in training_service.py

# The objects the 3D window of the flow offers beside what lies on the table
# (config/scene3d_library.json), fetched by download_scene3d_library.sh.
SCENE3D_LIBRARY_DIR = Path(os.environ.get("SCENE3D_LIBRARY_DIR", "").strip()
                           or _SERVER_BASE / "cache" / "scene3d_library")

# Auto-Captioning for LoRA Training (VLM generates per-image descriptions)
CAPTION_VLM_MODEL = "qwen3-vl:8b"
# Extracts the caption from a VLM answer that reasoned first; a model of the
# local table (config/local_llm_weights.json), asked not to think
# (training_service._cleanup_caption). "mistral-nemo:latest" stood here until
# 2026-10-10 and was in no table, so the cleanup failed and the raw reasoning
# became the caption (finding S-009 of the code review of 2026-10-10).
CAPTION_CLEANUP_MODEL = "qwen3:4b"
CAPTION_ENABLED = True

# Model paths for training and ComfyUI inference
_COMFYUI_MODELS_PATH = Path(COMFYUI_BASE_PATH) / "models"
SD35_LARGE_MODEL_PATH = _COMFYUI_MODELS_PATH / "checkpoints" / "OfficialStableDiffusion" / "sd3.5_large.safetensors"
CLIP_L_PATH = _COMFYUI_MODELS_PATH / "clip" / "clip_l.safetensors"
CLIP_G_PATH = _COMFYUI_MODELS_PATH / "clip" / "clip_g.safetensors"
T5XXL_PATH = _COMFYUI_MODELS_PATH / "clip" / "t5xxl_fp16.safetensors"

# ============================================================================
# LORA CONFIGURATION (Temporary - will be replaced by dynamic source)
# ============================================================================
# Format: List of dicts with 'name' and 'strength'
# 'name' = filename without path (file must be in dlbackend/ComfyUI/models/loras/)
# Set to empty list [] to disable LoRA injection
#
LORA_TRIGGERS = [
    # Empty by default - LoRAs are specified per-config in meta.loras
    # Example: {"name": "my_lora.safetensors", "strength": 1.0}
]
