"""
Flask application factory and initialization
"""
import logging
import os
import secrets
import sys
from pathlib import Path
from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_compress import Compress

from config import LOG_LEVEL, LOG_FORMAT, PUBLIC_DIR, DISABLE_API_CACHE, CACHE_STRATEGY, ENABLE_LEGACY_MIGRATION, CORS_ALLOWED_ORIGINS, JSON_STORAGE_DIR, MAX_CONTENT_LENGTH


# --- Session signing key -----------------------------------------------------
# The session cookie lives in the browser and is only SIGNED, not encrypted.
# Whoever knows this key can mint a cookie carrying any user_id, role or
# settings_authenticated value, so it must never fall back to a literal: until
# 2026-08-18 it fell back to a boilerplate string that no start script overrode.
SESSION_KEY_FILE = Path(__file__).parent.parent / "session_signing.key"
PREVIOUS_SESSION_KEY_FILE = Path(__file__).parent.parent / "session_signing_previous.key"


def _load_session_signing_key() -> str:
    """Return the key used to sign session cookies.

    Order: SECRET_KEY from the environment, then session_signing.key beside the
    other *.key files, otherwise a freshly generated key written to that file.
    A key that cannot be persisted would silently change on every restart and
    drop every session, so a failing write aborts startup instead.
    """
    from_env = os.environ.get("SECRET_KEY")
    if from_env:
        return from_env

    if SESSION_KEY_FILE.exists():
        existing = SESSION_KEY_FILE.read_text().strip()
        if existing:
            return existing

    generated = secrets.token_hex(32)
    try:
        SESSION_KEY_FILE.write_text(generated + "\n")
        SESSION_KEY_FILE.chmod(0o600)
    except OSError as e:
        raise RuntimeError(
            f"Cannot write the session signing key to {SESSION_KEY_FILE}: {e}. "
            "Set SECRET_KEY in the environment instead."
        ) from e

    logging.warning(
        "[SESSION] Generated a new signing key at %s - existing sessions are logged out",
        SESSION_KEY_FILE,
    )
    return generated


def _load_previous_signing_key():
    """Return a superseded key that should still VERIFY cookies, or None.

    Flask >= 3.1 takes these via SECRET_KEY_FALLBACKS: they never sign, they only
    keep cookies issued before a rotation valid. Delete the file after one
    PERMANENT_SESSION_LIFETIME. A key that leaked belongs nowhere near it.
    """
    if not PREVIOUS_SESSION_KEY_FILE.exists():
        return None
    return PREVIOUS_SESSION_KEY_FILE.read_text().strip() or None



def _run_startup_migration():
    """Run legacy folder migration on startup if needed."""
    if not ENABLE_LEGACY_MIGRATION:
        logging.debug("[MIGRATION] Legacy migration disabled via config")
        return

    try:
        from pathlib import Path
        from my_app.utils.legacy_migration import is_legacy_folder, run_migration, run_migration_async

        # The run data's root, named in config (finding S-077 of the code review of 2026-10-10).
        export_base = Path(JSON_STORAGE_DIR)

        if not export_base.exists():
            logging.info("[MIGRATION] Export directory does not exist yet - skipping migration")
            return

        # Quick check: Count legacy folders
        legacy_count = 0
        try:
            for item in export_base.iterdir():
                if item.is_dir() and is_legacy_folder(item.name):
                    legacy_count += 1
                    if legacy_count > 50:  # Stop counting after 50 for performance
                        break
        except OSError as e:
            logging.error(f"[MIGRATION] Error scanning export directory: {e}")
            return

        if legacy_count == 0:
            logging.debug("[MIGRATION] No legacy folders found - migration complete")
            return

        logging.info(f"[MIGRATION] Starting legacy folder migration in {export_base}")
        logging.info(f"[MIGRATION] Found at least {legacy_count} legacy folders to process")

        # Small migrations: Run synchronously (don't block server start)
        if legacy_count <= 50:
            logging.info("[MIGRATION] Running migration synchronously")

            def progress_callback(current, total):
                if current % 10 == 0:
                    logging.info(f"[MIGRATION] Progress: {current}/{total}")

            result = run_migration(export_base, dry_run=False, progress_callback=progress_callback)

            # Log summary
            logging.info("[MIGRATION] ========== SUMMARY ==========")
            logging.info(f"[MIGRATION] Total found: {result.total_found}")
            logging.info(f"[MIGRATION] Migrated: {result.migrated}")
            logging.info(f"[MIGRATION] Already migrated: {result.already_migrated}")
            logging.info(f"[MIGRATION] Errors: {result.errors}")
            logging.info("[MIGRATION] ==============================")

            if result.errors > 0:
                logging.error("[MIGRATION] Some errors occurred during migration - check logs")

        # Large migrations: Run in background thread
        else:
            logging.info("[MIGRATION] Running migration in background thread")
            run_migration_async(export_base, dry_run=False)

    except Exception as e:
        logging.error(f"[MIGRATION] Unexpected error during startup migration: {e}")


def reload_user_settings(settings_file=None):
    """Load user settings from user_settings.json and override config.py defaults.

    Can be called at startup or anytime to hot-reload settings without restart.
    Only the keys of config._SETTINGS_DEFAULTS are taken, the set the
    settings page writes; every other key in the file is reported and
    dropped. Until 2026-10-10 any name config.py had an attribute for was
    taken, the static server settings and config's functions among them
    (finding S-056 of the code review of 2026-10-10). `settings_file` names another file, for a test.
    """
    try:
        import json
        from pathlib import Path
        import config

        if settings_file is None:
            settings_file = Path(__file__).parent.parent / "user_settings.json"
        settings_file = Path(settings_file)

        if not settings_file.exists():
            logging.error(
                f"[CONFIG] FATAL: {settings_file.name} not found. "
                "This file is required — it contains all model assignments. "
                "Write it with devserver/scripts/write_initial_settings.py "
                "(installation guide, Phase 7)."
            )
            sys.exit(1)

        with open(settings_file) as f:
            data = json.load(f)

        if not data:
            logging.info("[CONFIG] user_settings.json is empty, using defaults")
            config._USER_CONFIGURED_KEYS = set()
            return

        logging.info(f"[CONFIG] Loading user settings from {settings_file.name}")

        # Override config values
        count = 0
        for key, value in data.items():
            if key in config._SETTINGS_DEFAULTS:
                setattr(config, key, value)
                count += 1
            else:
                logging.warning(f"[CONFIG] Unknown setting '{key}' ignored")

        # Track which keys came from the file itself (vs. config.py's coded
        # defaults) so Settings can flag "running on default, never explicitly
        # configured" instead of showing a value with no indication either way.
        config._USER_CONFIGURED_KEYS = set(data.keys())

        logging.info(f"[CONFIG] {count} user settings applied successfully")

        # Resolve the knowledge Verdichtung model: env > setting > strongest STAGE
        # model > chat helper (BIBLIOTHEK.md §3). Lands on the config attr so the
        # role lookup in call_chat_helper(role="KNOWLEDGE_PROCESSING_MODEL") works.
        try:
            resolved = config.resolve_knowledge_processing_model()
            if resolved and resolved != getattr(config, "KNOWLEDGE_PROCESSING_MODEL", ""):
                config.KNOWLEDGE_PROCESSING_MODEL = resolved
                logging.info(f"[CONFIG] KNOWLEDGE_PROCESSING_MODEL resolved to {resolved}")
        except Exception as e:
            logging.warning(f"[CONFIG] could not resolve KNOWLEDGE_PROCESSING_MODEL: {e}")

        # Normalize legacy safety level values
        if getattr(config, 'DEFAULT_SAFETY_LEVEL', '') == 'off':
            config.DEFAULT_SAFETY_LEVEL = 'research'
            logging.info("[CONFIG] Normalized safety level 'off' → 'research'")

    except Exception as e:
        logging.error(f"[CONFIG] Error loading user settings: {e}")


def _check_required_models():
    """Verify the core 4-stage pipeline's model roles are configured. Abort if any
    are blank -- they ship as '' in config.py's _SETTINGS_DEFAULTS purely so
    hasattr() works before user_settings.json loads; every request needs a real
    value for all four. A blank one used to fall through to a hardcoded local
    micro-model deep in the canvas path -- fail at boot instead,
    matching how a missing user_settings.json already aborts startup above."""
    import config

    required = {
        'STAGE1_TEXT_MODEL': 'Translation, written prompt',
        'STAGE2_INTERCEPTION_MODEL': 'Prompt Interception',
        'STAGE2_OPTIMIZATION_MODEL': 'Media adaption',
        'STAGE3_MODEL': 'Translation, final prompt; verdict on flagged code',
    }
    # The safety classifier: every check of a prompt, a picture or a name asks
    # SAFETY_MODEL, and without a model it comes back without a verdict and
    # blocks the run (my_app/services/safety_classifier.py). An installation
    # whose own level is research starts without it; the level is read as the
    # resolver reads it (safety_level_resolver._rank).
    level = getattr(config, 'DEFAULT_SAFETY_LEVEL', '')
    if not (isinstance(level, str) and level.strip().lower() == 'research'):
        required['SAFETY_MODEL'] = 'Safety classifier'

    # A role names its model in a text. A number, a list or true in its place
    # names none.
    def names_a_model(attr):
        value = getattr(config, attr, "")
        return isinstance(value, str) and bool(value.strip())

    missing = [
        f"{attr} ({label})" for attr, label in required.items()
        if not names_a_model(attr)
    ]
    if missing:
        logging.error(
            "[STARTUP] FATAL: required model role(s) not configured: "
            + ", ".join(missing)
            + ". The backend does not start without them. Set them in "
            "devserver/user_settings.json: devserver/user_settings.json.example names the "
            "keys, and devserver/scripts/write_initial_settings.py --print shows the roles "
            "recommended for this machine's card."
        )
        sys.exit(1)

    logging.info(f"[STARTUP] Core model roles OK: {', '.join(required.keys())}")


def _check_spacy_models():
    """Verify SpaCy + required NER models are installed. Abort if missing."""
    required_models = ['de_core_news_lg', 'xx_ent_wiki_sm']

    try:
        import spacy
    except ImportError:
        logging.error("[STARTUP] FATAL: spacy is not installed!")
        logging.error("[STARTUP] Install: venv/bin/python -m pip install 'spacy>=3.8.0'")
        logging.error("[STARTUP] Then:    venv/bin/python -m spacy download de_core_news_lg")
        logging.error("[STARTUP]          venv/bin/python -m spacy download xx_ent_wiki_sm")
        sys.exit(1)

    missing = []
    for model_name in required_models:
        if not spacy.util.is_package(model_name):
            missing.append(model_name)

    if missing:
        logging.error(f"[STARTUP] FATAL: Missing SpaCy NER models: {', '.join(missing)}")
        logging.error("[STARTUP] DSGVO protection requires these models. Install with:")
        for m in missing:
            logging.error(f"[STARTUP]   venv/bin/python -m spacy download {m}")
        sys.exit(1)

    logging.info(f"[STARTUP] SpaCy NER models OK: {', '.join(required_models)}")


def _load_safety_chain():
    """Read the safety classifier and the picture check from disk together
    with config, at start.

    The gate imports both inside its functions (safety_gate._ask, _ask_image),
    so without this they were read at the first check, which can come days
    after the start. On 2026-12-11 the dev backend, started on 2026-12-08, read
    a safety_classifier.py written on 2026-12-10 (af809cb51) against the config
    module of 2026-12-08, which had no safety_service_url: every check raised
    AttributeError, gave no verdict and withheld. Read here, they are the files
    of the same moment as config, and the journal says where the checks go.
    """
    import config
    from my_app.services import safety_classifier
    from my_app.utils import vlm_safety  # noqa: F401 - read now, see above

    model = safety_classifier.model_name() or "none (SAFETY_MODEL is empty)"
    where = ("an external safety service" if config.is_external_safety_service()
             else "the local GPU service")
    logging.info(f"[STARTUP] Safety classifier: {model} at "
                 f"{config.safety_service_url()} ({where})")


def create_app():
    """
    Create and configure the Flask application

    Returns:
        Flask app instance
    """
    # Configure logging
    logging.basicConfig(level=LOG_LEVEL, format=LOG_FORMAT)

    # Load user settings BEFORE creating app
    reload_user_settings()

    # Verify the core pipeline's model roles are configured (a blank one used
    # to fall through to a hardcoded local micro-model in the canvas path)
    _check_required_models()

    # Verify DSGVO-critical SpaCy models are available
    _check_spacy_models()

    # The safety classifier and the picture check, read with config
    _load_safety_chain()

    # A prompt of the local language model that the previous process left
    # running when it ended stays in ComfyUI's history, conversation and
    # pictures included: taken out once per start, on a thread of its own.
    from my_app.services.llm_client import forget_left_prompts_in_background
    forget_left_prompts_in_background()

    # Create Flask app
    # static_url_path=None disables Flask's automatic static file serving
    # We handle static files manually in static_routes.py for SPA support
    app = Flask(__name__, static_folder=str(PUBLIC_DIR), static_url_path=None)

    # An integer in a path ends where SQLite's INTEGER ends; a larger one
    # matches no route (my_app/utils/url_ids.py). Before the first blueprint.
    from my_app.utils.url_ids import install_row_id_converter
    install_row_id_converter(app)
    
    # Configure session
    app.secret_key = _load_session_signing_key()
    _previous_key = _load_previous_signing_key()
    if _previous_key:
        app.config['SECRET_KEY_FALLBACKS'] = [_previous_key]
    # Secure where the request came over HTTPS (native TLS, or X-Forwarded-Proto
    # from the trusted proxy server.py names), or as SESSION_COOKIE_SECURE in
    # the environment fixes it. Not the port: an installation in the
    # institution's LAN runs on 17801 over plain HTTP (#173).
    from my_app.utils.transport_security import install_session_cookie_security
    install_session_cookie_security(app)
    app.config['SESSION_COOKIE_HTTPONLY'] = True
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
    app.config['SESSION_COOKIE_PATH'] = '/'
    app.config['PERMANENT_SESSION_LIFETIME'] = 86400  # 24 hours

    # No request body beyond this many bytes (UCD-591 F1.6, config.py). Werkzeug
    # refuses a larger one with 413 only when a route reads it, and a route
    # that wraps its reading in `except Exception` (upload_image, among
    # others) answered 500 with the exception's text instead. A body whose
    # declared length is larger is therefore refused here, before any view
    # runs; waitress declares the length of every body it hands on, a chunked
    # one included. The answer is JSON like every other refusal of the API.
    app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

    @app.errorhandler(413)
    def _payload_too_large(_error):
        return jsonify({"error": "payload_too_large",
                        "max_bytes": app.config.get("MAX_CONTENT_LENGTH")}), 413

    # Behind Cloudflare Access, the token Access signed or the server's own
    # request, before anything else runs (UCD-591 F2.2,
    # utils/transport_security.py). Off where CF_ACCESS_TEAM_DOMAIN and
    # CF_ACCESS_AUD are not both set. Registered first, so it runs before the
    # sign-in gate and every other hook.
    from my_app.utils.transport_security import install_cloudflare_access
    install_cloudflare_access(app)

    @app.before_request
    def _refuse_oversized_body():
        limit = app.config.get("MAX_CONTENT_LENGTH")
        if limit is not None and (request.content_length or 0) > limit:
            return _payload_too_large(None)
        return None

    @app.before_request
    def _fresh_generation_context():
        """A request starts with no output config on its thread.

        Today this guards an invariant rather than fixing a leak: every
        setter of CURRENT_OUTPUT_CONFIG sits inside a coroutine, and a
        coroutine runs in a context copy that dies with its task — nothing
        set there reaches the worker thread. But waitress serves one request
        after another on the same thread, and the day someone sets the var
        synchronously in a route — the pattern CURRENT_RUN_ID already uses,
        with a token only discipline remembers to reset — the previous
        request’s value would still be standing when the next one arrives,
        and a hold would be recorded under a neighbour’s config: a poisoned
        measurement, not a coarse one. This boundary makes that impossible
        instead of unlikely.
        """
        try:
            from my_app.services.generation_abort import CURRENT_OUTPUT_CONFIG
            CURRENT_OUTPUT_CONFIG.set("")
        except Exception:
            pass

    # Enable CORS with session support
    # Must explicitly set origins when using credentials (cannot use wildcard)
    # Content-Disposition: a page on another origin (the Vite dev server) reads
    # `_ai_generated` out of it when it saves a file (lib/downloadMedia.ts).
    CORS(app,
         supports_credentials=True,
         origins=CORS_ALLOWED_ORIGINS,
         allow_headers=['Content-Type', 'X-CSRF-Token'],
         expose_headers=['Set-Cookie', 'Content-Disposition'])

    # gzip/brotli compression for large responses (e.g. attention_maps: 50MB → ~3MB)
    Compress(app)

    # Environment-based API caching strategy
    @app.after_request
    def add_cache_headers(response):
        """
        Add cache headers to API responses based on environment

        Development (DISABLE_API_CACHE=true):
        - Aggressive no-cache headers to prevent stale data during development
        - Fixes: Cloudflare Edge + Safari caching issues

        Production (DISABLE_API_CACHE=false):
        - Intelligent caching for GET requests (configs/models: 5min)
        - POST/SSE requests are never cached (browser default)
        - Reduces server load and improves performance
        """
        # DS-03: Security-Header auf ALLE Antworten
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'SAMEORIGIN'
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'

        # A response may declare itself immutable content - a cached miniature of
        # an export that never changes again. Its own Cache-Control then stands,
        # in development too, because there is no stale data to guard against.
        if response.headers.pop('X-Immutable-Asset', None):
            return response

        # A response may declare that it holds a random draw: the wording of a
        # pool perspective (config_loader.draw_from_pool). Kept by a cache, the
        # next pick would be handed the same entry, so it is never stored.
        if response.headers.pop('X-Drawn', None):
            response.headers['Cache-Control'] = 'no-store'
            return response

        # Only add headers to API routes and exports (not static assets)
        if request.path.startswith(('/api/', '/pipeline_configs_', '/exports/')):
            if DISABLE_API_CACHE:
                # Development: Disable all caching
                response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate, max-age=0'
                response.headers['Pragma'] = 'no-cache'
                response.headers['Expires'] = '0'
                return response
            # Production: Enable intelligent caching for GET requests.
            # Only an answer is kept: a refusal (the sign-in gate's 401)
            # kept for five minutes outlasts the sign-in that follows it.
            if response.status_code == 200:
                for route_prefix, cache_header in CACHE_STRATEGY.items():
                    if request.path.startswith(route_prefix):
                        response.headers['Cache-Control'] = cache_header
                        return response
            # Everything else these routes answer belongs to the signed-in
            # browser that asked, and nothing of it may be kept, by that
            # browser or by a cache in front of the server (UCD-591 F2.5).
            # Until then no header was added, and send_file's `no-cache` let a
            # browser keep a participant's pictures on disk. A route that
            # already said `no-store` keeps its own wording.
            if 'no-store' not in (response.headers.get('Cache-Control') or ''):
                response.headers['Cache-Control'] = 'private, no-store'

        return response

    # Register blueprints
    from my_app.routes.static_routes import static_bp
    from my_app.routes.config_routes import config_bp
    from my_app.routes.schema_pipeline_routes import schema_bp, schema_compat_bp
    from my_app.routes.media_routes import media_bp
    from my_app.routes.pipeline_routes import pipeline_bp  # NEW: LivePipelineRecorder API
    from my_app.routes.chat_routes import chat_bp  # Chat overlay helper
    from my_app.routes.settings_routes import settings_bp  # Settings configuration API
    from my_app.routes.training_routes import training_bp # LoRA Training
    from my_app.routes.favorites_routes import favorites_bp  # Footer Gallery Favorites
    from my_app.routes.canvas_routes import canvas_bp  # Canvas Workflow Builder
    from my_app.routes.parrot_routes import parrot_bp  # Silly Parrot re-enactment
    from my_app.routes.speech_routes import speech_bp  # speech synthesis
    from my_app.routes.resona_routes import resona_bp  # Resona Werkstatt-Journal
    from my_app.routes.dev_routes import dev_bp  # Dev tools: pixel template editor
    from my_app.routes.text_routes import text_bp  # Latent Text Lab
    from my_app.routes.cross_aesthetic_routes import cross_aesthetic_bp  # Cross-Aesthetic proxy
    from my_app.routes.fusion_workbench_routes import fusion_workbench_bp  # Fusion Workbench: scheduled-fusion research proxy
    from my_app.routes.latent_lab_recorder_routes import latent_lab_recorder_bp  # Latent Lab research data export
    from my_app.routes.mean_images_routes import mean_images_bp  # Latent Lab: Mean Images overlays
    from my_app.routes.news_routes import news_bp  # Platform news items
    from my_app.routes.hardware_routes import hardware_bp  # GPU model footprints + capabilities
    from my_app.routes.knowledge_routes import knowledge_bp  # Wissensbibliothek Tier-O curation (Phase 2)
    from my_app.routes.scene_routes import scene_bp  # Szenen-Kapsel-Pipeline: /api/scene/* (UCD-132)
    from my_app.routes.commons_routes import commons_bp  # Wikimedia Commons comparison row
    from my_app.routes.model_register_routes import model_register_bp  # what a model is
    from my_app.routes.gpu_gate_routes import gpu_gate_bp  # the gate on HTTP: leases, plan, the card
    from my_app.routes.flow_board_routes import flow_board_bp  # the Flow board of a place or an account
    from my_app.routes.scene3d_routes import scene3d_bp  # the 3D window of the flow

    # Register API blueprints FIRST (before static catch-all)
    app.register_blueprint(config_bp)
    app.register_blueprint(settings_bp)
    app.register_blueprint(schema_bp)  # New API: /api/schema/*
    app.register_blueprint(schema_compat_bp)  # Backward compatibility: /list_workflows, /workflow_metadata
    app.register_blueprint(media_bp)
    app.register_blueprint(pipeline_bp)  # NEW: LivePipelineRecorder API: /api/pipeline/*
    app.register_blueprint(chat_bp)  # Chat overlay helper: /api/chat/*
    app.register_blueprint(training_bp) # LoRA Training
    app.register_blueprint(favorites_bp)  # Footer Gallery Favorites
    app.register_blueprint(canvas_bp)  # Canvas Workflow Builder: /api/canvas/*
    app.register_blueprint(parrot_bp)  # Silly Parrot re-enactment: /api/parrot/*
    app.register_blueprint(speech_bp)  # speech synthesis: /api/speech/*
    app.register_blueprint(resona_bp)  # Resona Werkstatt-Journal: /api/resona/*
    app.register_blueprint(dev_bp)  # Dev tools: /api/dev/*
    app.register_blueprint(text_bp)  # Latent Text Lab proxy: /api/text/*
    app.register_blueprint(cross_aesthetic_bp)  # Cross-Aesthetic proxy: /api/cross_aesthetic/*
    app.register_blueprint(fusion_workbench_bp)  # Fusion Workbench proxy: /api/fusion_workbench/*
    app.register_blueprint(latent_lab_recorder_bp)  # Latent Lab research data: /api/latent-lab/record/*
    app.register_blueprint(mean_images_bp)  # Mean Images: /api/latent-lab/mean-images/*
    app.register_blueprint(news_bp)  # Platform news: /api/news
    app.register_blueprint(hardware_bp)  # GPU model footprints: /api/hardware/*
    app.register_blueprint(knowledge_bp)  # Wissensbibliothek Tier-O curation: /api/knowledge/*
    app.register_blueprint(scene_bp)  # Szenen-Kapsel-Pipeline: /api/scene/* (UCD-132)
    app.register_blueprint(commons_bp)  # Found-images row in Model Comparison: /api/commons/*
    app.register_blueprint(model_register_bp)  # maker/year/openness/size: /api/models/*
    app.register_blueprint(gpu_gate_bp)  # one heavy operation on the card at a time: /api/gate/*
    app.register_blueprint(flow_board_bp)  # the Flow board of a place or an account: /api/flow/board
    app.register_blueprint(scene3d_bp)  # the 3D window of the flow: /api/flow/scene3d

    # Lab user/course system (Phase 0 + P1): DB + seed admin + /api/auth/*,
    # /api/admin/users/* and /api/courses/* blueprints.
    # FAIL-SAFE — a DB/import error must NOT prevent server start. Since
    # 2026-11-15 nothing behind the sign-in is reachable without it
    # (lab/sign_in_gate.py): with the lab down, the start page stands and
    # every other route answers 401.
    try:
        from my_app.lab import init_lab
        from my_app.routes.auth_routes import auth_bp
        from my_app.routes.admin_users_routes import admin_users_bp
        from my_app.routes.admin_course_dates_routes import admin_course_dates_bp
        from my_app.routes.courses_routes import courses_bp
        from my_app.routes.feedback_routes import feedback_bp
        init_lab(app)
        app.register_blueprint(auth_bp)          # /api/auth/*
        app.register_blueprint(admin_users_bp)   # /api/admin/users/* (P1)
        app.register_blueprint(admin_course_dates_bp)  # /api/admin/course-dates/* (2026-11-21)
        app.register_blueprint(courses_bp)       # /api/courses/* (P1)
        app.register_blueprint(feedback_bp)      # /api/lab/feedback/* (beta feedback)

        # Keeping a perspective (P3) in a try of its own: it sits on top of the
        # lab, nothing else depends on it, and an import error here must not take
        # login and courses down with it.
        try:
            from my_app.routes.interception_prompts_routes import prompts_bp
            app.register_blueprint(prompts_bp)   # /api/interception-prompts/*
        except Exception as _pe:
            logging.warning(f"[LAB] kept perspectives unavailable: {_pe}")

        # The LoRA register (issue #70) lives in the same DB, beside the kept
        # perspectives, and is as separable: without it the Flow offers no
        # adapters and everything else stands.
        try:
            from my_app.routes.lora_routes import loras_bp
            app.register_blueprint(loras_bp)     # /api/loras/*
            # The adapters the platform's own perspectives bring get their row
            # once, so a fresh install applies them as before there was a
            # register; a row an admin changed stands.
            from my_app.services.lora_register import seed_from_presets
            seed_from_presets()
        except Exception as _le:
            logging.warning(f"[LAB] LoRA register unavailable: {_le}")
    except Exception as _e:
        logging.warning(f"[LAB] user/course system skipped (server continues): {_e}")

    # Register static blueprint LAST (catch-all for SPA routing)
    app.register_blueprint(static_bp)

    # Nothing without a sign-in (2026-11-15): every route but the few named in
    # lab/sign_in_gate.py answers 401 to a session that is not signed in.
    # Outside the lab's try: the gate closes whether or not the lab started.
    from my_app.lab.sign_in_gate import install as install_sign_in_gate
    install_sign_in_gate(app)

    # Every request that changes something in a signed-in session carries the
    # session's token against cross-site requests (UCD-591 F2.1,
    # lab/auth_service.py). After the gate: a request it refuses never
    # reaches here.
    from my_app.lab.auth_service import enforce_session_csrf
    app.before_request(enforce_session_csrf)

    # Whose a run is (UCD-591, F1.2): the account, place and course of the
    # request, read once before the view and after the gate and
    # auth_routes' check of the place session, and carried into the work the
    # request starts (services/run_scope.py).
    from my_app.services.run_scope import install as install_run_scope
    install_run_scope(app)

    # Run legacy folder migration on startup if enabled
    _run_startup_migration()

    # Restart detection for canvas runs: any run whose status.json still
    # says 'running' was orphaned by a process that died mid-run. Re-mark it
    # 'interrupted' so a client that reconnects/polls afterward gets an
    # honest state plus its partial results (served via /api/media/...).
    try:
        from my_app.services.canvas_run_service import mark_orphans_interrupted
        mark_orphans_interrupted()
    except Exception as _e:
        logging.warning(f"[CANVAS-RUN] orphan startup scan skipped: {_e}")

    # Warm the next model while the current one is still working, whenever the
    # gate reports measured room for it. Purely an accelerator — if it never
    # runs, models are simply loaded when their turn comes, as before.
    try:
        from my_app.services.gpu_warm_ahead import start_warm_ahead_worker
        start_warm_ahead_worker()
    except Exception as _e:
        logging.warning(f"[WARM-AHEAD] not started: {_e}")

    return app
