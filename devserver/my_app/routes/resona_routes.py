"""
Flask routes for Resona's Werkstatt-Journal API (Phase R1/J1).

Journal lifecycle (ensure/read/new/delete) + J2 media provenance. Delete
("new dialog") removes the journal's .jsonl+.meta.json AND clears the
Memory-Digest of the devices that wrote it; media run folders stay
(PLAN_DATENHALTUNG §5 / E5); export + retention-sweep + journal-code remain J4/R6.
Orchestrator and pipeline executor are untouched; this blueprint is pure
Resona-domain bookkeeping on top of my_app.services.resona_journal.
"""

import logging

from flask import Blueprint, jsonify, request

from my_app.services import resona_journal
from my_app.services.run_scope import (
    can_mutate_scope, can_read_run, current_owner_scope, owner_of, same_owner,
)
from my_app.services.safety_level_resolver import resolve_safety_level

logger = logging.getLogger(__name__)

resona_bp = Blueprint('resona', __name__, url_prefix='/api/resona')


# Whose a journal is (UCD-591 F1.2): the scope its meta records since
# 2026-11-30 (resona_journal.owner_scope). Reading it takes what reading a run
# takes, changing or deleting it what changing a run takes
# (services/run_scope.py); a journal made before carries no scope.
def _may_read(journal_id: str) -> bool:
    return can_read_run(journal_id, {"owner_scope": resona_journal.owner_scope(journal_id)})


def _may_change(journal_id: str) -> bool:
    return can_mutate_scope(resona_journal.owner_scope(journal_id))


def _forbidden():
    return jsonify({"error": "Forbidden"}), 403


@resona_bp.route('/journal/ensure', methods=['POST'])
def journal_ensure():
    """
    The conversation the place or the account has open, made where it has
    none (resona_journal.current, 2026-12-08): found through whose it is, on
    every device it signs in on. Until then the journal was named after the
    device id and went on only in the browser that kept that id.

    POST /api/resona/journal/ensure
    Body: {"device_id": "...", "hint": "..."}. device_id names a new
    journal's id. hint, optional: the journal the page kept open before
    2026-12-08, taken at the owner's first visit where it is the owner's.

    Response: {"journal_id", "created", "event_count", "read_only"}
    410 `gone` where the place, the account or the course was deleted
    meanwhile. Without an account (no sign-in gate in front, as in a test)
    the journal is named after the device id, as before.
    """
    try:
        data = request.get_json(silent=True) or {}
        device_id = data.get('device_id')
        if not device_id or not isinstance(device_id, str):
            return jsonify({"error": "device_id is required"}), 400

        scope = current_owner_scope()
        owner = owner_of(scope)
        if owner is not None:
            hint = data.get('hint') if isinstance(data.get('hint'), str) else None
            try:
                meta = resona_journal.current(owner, device_id, owner_scope=scope,
                                              place_id=scope.get("place_id"), hint=hint)
            except resona_journal.OwnerGone:
                return jsonify({"error": "gone"}), 410
        else:
            # An existing journal is answered only to whoever may read it.
            if resona_journal.journal_exists(device_id) and not _may_read(device_id):
                return _forbidden()
            meta = resona_journal.ensure(device_id, owner_scope=scope)
        if meta is None:
            return jsonify({"error": "invalid device_id"}), 400

        return jsonify({
            "journal_id": meta["journal_id"],
            "created": meta["created"],
            "event_count": meta["event_count"],
            "read_only": meta["read_only"],
        })
    except Exception as e:
        logger.error(f"[RESONA-ROUTES] journal_ensure error: {e}", exc_info=True)
        return jsonify({"error": "Internal server error", "details": str(e)}), 500


@resona_bp.route('/journal/<journal_id>', methods=['GET'])
def journal_get(journal_id: str):
    """
    Get paginated events for a journal (restore + teacher view).

    GET /api/resona/journal/<journal_id>?offset=&limit=

    Response: {"events": [...], "meta": {...}}
    404 if the journal does not exist (journal_id is sanitized server-side
    before lookup — an unsanitizable/foreign id is treated as not found).
    """
    try:
        offset = request.args.get('offset', default=0, type=int) or 0
        limit = request.args.get('limit', default=resona_journal.READ_LIMIT_DEFAULT, type=int)
        if limit is None:
            limit = resona_journal.READ_LIMIT_DEFAULT

        result = resona_journal.read_events(journal_id, offset=offset, limit=limit)
        if result is None:
            return jsonify({"error": "journal not found"}), 404
        if not can_read_run(journal_id, result["meta"]):
            return _forbidden()
        # Whose the journal is stays on the server.
        result["meta"] = {k: v for k, v in result["meta"].items() if k != "owner_scope"}

        # What a chat model would not be handed at this level, the restore and
        # the educator's view do not show either; what is restored goes back
        # to the model as the conversation's history.
        result["events"] = resona_journal.events_at(result["events"], resolve_safety_level())
        return jsonify(result)
    except Exception as e:
        logger.error(f"[RESONA-ROUTES] journal_get error: {e}", exc_info=True)
        return jsonify({"error": "Internal server error", "details": str(e)}), 500


@resona_bp.route('/journal/<journal_id>/media', methods=['POST'])
def journal_media_result(journal_id: str):
    """
    Report a finished/failed generation back into the journal (J2).

    POST /api/resona/journal/<journal_id>/media
    Body: {"intent_id", "status", "run_id"?, "media_type"?, "media_url"?,
           "seed"?, "device_id"?}

    status: completed | blocked | error | cancelled. For blocked results only
    this generic status is recorded — never safety term details (kids journal,
    PLAN_DATENHALTUNG E8).
    """
    try:
        data = request.get_json(silent=True) or {}
        intent_id = data.get('intent_id')
        status = data.get('status')
        if not intent_id or not isinstance(intent_id, str):
            return jsonify({"error": "intent_id is required"}), 400
        if not isinstance(status, str) or status.strip().lower() not in resona_journal.VALID_MEDIA_RESULT_STATUS:
            return jsonify({"error": "status must be one of: " + ", ".join(resona_journal.VALID_MEDIA_RESULT_STATUS)}), 400
        if not resona_journal.journal_exists(journal_id):
            return jsonify({"error": "journal not found"}), 404
        if not _may_change(journal_id):
            return _forbidden()

        seq = resona_journal.append_event(
            journal_id,
            "media_result",
            {
                "intent_id": intent_id,
                "run_id": data.get('run_id'),
                "status": status,
                "media_type": data.get('media_type'),
                "media_url": data.get('media_url'),
                "seed": data.get('seed'),
            },
            device_id=data.get('device_id'),
        )
        if seq is None:
            return jsonify({"error": "event rejected (journal read-only or payload invalid)"}), 409
        return jsonify({"seq": seq})
    except Exception as e:
        logger.error(f"[RESONA-ROUTES] journal_media_result error: {e}", exc_info=True)
        return jsonify({"error": "Internal server error", "details": str(e)}), 500



@resona_bp.route('/journal/new', methods=['POST'])
def journal_new():
    """
    Mint a FRESH empty journal ("Neues Gespraech"), keeping any existing
    journal on disk; it becomes the conversation the place or the account has
    open (resona_journal.current). POST /api/resona/journal/new
    Body: {"device_id"}, which names the new journal's id.
    Response: {"journal_id", "created", "event_count", "read_only"}; 410
    `gone` as for ensure.
    """
    try:
        data = request.get_json(silent=True) or {}
        device_id = data.get('device_id')
        if not device_id or not isinstance(device_id, str):
            return jsonify({"error": "device_id is required"}), 400
        scope = current_owner_scope()
        try:
            meta = resona_journal.new_journal(device_id, owner_scope=scope, owner=owner_of(scope))
        except resona_journal.OwnerGone:
            return jsonify({"error": "gone"}), 410
        if meta is None:
            return jsonify({"error": "invalid device_id"}), 400
        return jsonify({
            "journal_id": meta["journal_id"],
            "created": meta["created"],
            "event_count": meta["event_count"],
            "read_only": meta["read_only"],
        })
    except Exception as e:
        logger.error(f"[RESONA-ROUTES] journal_new error: {e}", exc_info=True)
        return jsonify({"error": "Internal server error", "details": str(e)}), 500


@resona_bp.route('/journal/<journal_id>', methods=['DELETE'])
def journal_delete(journal_id: str):
    """
    "New dialog": delete this journal's .jsonl + .meta.json AND drop the
    Memory-Digest records made in it, so Resona starts with an empty head
    instead of re-reading her old working notes into every following turn
    (chat_routes._build_resona_memory_digest). Everything kept of the
    conversation goes (resona_journal.discard): its notes, its stage, its
    document space; the place's next visit begins a new conversation.

    DELETE /api/resona/journal/<journal_id>
    404 if the journal is unknown. Media run folders are NOT touched
    (PLAN_DATENHALTUNG §5 / E5 — kept favorites reference run_ids).

    Order matters: the memory goes first, the journal only if that succeeded.
    Both halves are irreversible, and of the two, a journal deleted while its
    memory quietly stayed is the failure this endpoint exists to prevent — the
    group would be told the dialog was dropped and then meet it again in
    Resona's next sentence, with no journal left to explain where it came from.
    """
    try:
        if not resona_journal.journal_exists(journal_id):
            return jsonify({"error": "journal not found"}), 404
        if not _may_change(journal_id):
            return _forbidden()

        removed, forgotten = resona_journal.discard(journal_id)
        if not removed:
            # The journal was there a moment ago and its memory is already
            # gone, so this is a failed unlink, not an unknown id. Saying 404
            # here would tell the group nothing happened while their notes went.
            logger.error(f"[RESONA-ROUTES] memory purged but journal files survived: {journal_id}")
            return jsonify({"error": "journal files could not be removed"}), 500
        return jsonify({
            "deleted": True,
            "journal_id": journal_id,
            "memories_forgotten": forgotten,
        })
    except Exception as e:
        logger.error(f"[RESONA-ROUTES] journal_delete error: {e}", exc_info=True)
        return jsonify({"error": "Internal server error", "details": str(e)}), 500


# ---------------------------------------------------------------------------
# The stage and shelves of a conversation (2026-12-08)
# ---------------------------------------------------------------------------
# Until 2026-12-08 they lay in the browser's localStorage
# (views/resona_board_memory.ts) and came back only there. Now they are kept
# with the conversation (resona_journal.board_dir), by the core of the Flow
# board and with its protocol (routes/flow_board_routes.py,
# composables/useKeptBoard.ts): a revision counted up by every save, the
# window and its count, the level the stage answers for, `held`. `owner`
# names the conversation (resona_journal.board_token): a save made on a
# conversation that was deleted and is not this one is refused (409 `moved`).
def _board_journal(journal_id: str):
    """(meta, owner, None) for the session's own conversation, else
    (None, None, answer): 410 `gone` where it is not there (deleted, swept),
    401 `no_owner` without an account, 403 where it is another owner's."""
    meta = resona_journal.meta_of(journal_id)
    if meta is None:
        return None, None, (jsonify({"error": "gone"}), 410)
    scope = current_owner_scope()
    owner = owner_of(scope)
    if owner is None:
        return None, None, (jsonify({"error": "no_owner"}), 401)
    if not same_owner(meta.get("owner_scope"), owner, (scope or {}).get("place_id")):
        return None, None, _forbidden()
    return meta, owner, None


@resona_bp.route('/journal/<journal_id>/board', methods=['GET'])
def journal_board_get(journal_id: str):
    """GET {board, revision, held, owner}. board is null where none is kept,
    or where it is kept at a less strict level than the session's (`held`)."""
    from my_app.services import flow_board_store
    from my_app.services.safety_gate import run_opens_at
    meta, _owner, refused = _board_journal(journal_id)
    if refused:
        return refused
    level = resolve_safety_level()
    board, revision, written_at = flow_board_store.load_at(resona_journal.board_dir(journal_id))
    held = board is not None and not run_opens_at(written_at, level)
    if held:
        logger.info(f"[RESONA-ROUTES] a stage kept at {written_at!r} stays back at {level!r}")
        board = None
    return jsonify({"board": board, "revision": revision, "held": held,
                    "owner": resona_journal.board_token(meta.get("journal_id"), meta)}), 200


@resona_bp.route('/journal/<journal_id>/board', methods=['PUT'])
def journal_board_put(journal_id: str):
    """PUT {board, revision, owner, window, seq, held} -> {revision, owner};
    409 `moved`, `stale`, `superseded`; 410 `gone` where the conversation,
    its place, account or course was deleted meanwhile; 413 `too_large`;
    400 `invalid`; 403. X-CSRF-Token, as every changing request of a
    session."""
    from my_app.routes.flow_board_routes import save_answer
    from my_app.services import flow_board_store
    meta, owner, refused = _board_journal(journal_id)
    if refused:
        return refused
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "invalid"}), 400
    token = resona_journal.board_token(meta.get("journal_id"), meta)
    if data.get("owner") != token:
        logger.info("[RESONA-ROUTES] a stage saved for another conversation was not kept")
        return jsonify({"error": "moved"}), 409
    status, revision = flow_board_store.save_at(
        resona_journal.board_dir(journal_id), owner, data.get("board"), data.get("revision"),
        resolve_safety_level(), data.get("window"), data.get("seq"),
        held=data.get("held") is True, stamped=False)
    if status != flow_board_store.SAVED:
        logger.info(f"[RESONA-ROUTES] a stage was not kept: {status} (revision {revision})")
    return save_answer(status, revision, token)


@resona_bp.route('/library/<doc_id>', methods=['GET'])
def library_dossier_get(doc_id: str):
    """
    Reader-facing full summary of one published knowledge-library document for
    card focus on Together (profile, sections, glossary, citation metadata, and
    optional stored courtesy translation for `?lang=`).
    Drafts and unknown/unsafe ids return 404.
    """
    try:
        from my_app.services import knowledge_library as kl
        lang = (request.args.get('lang') or '').strip().lower() or None
        dossier = kl.published_dossier(
            doc_id,
            target_lang=lang,
            safety_level=resolve_safety_level() if lang else None,
        )
        if dossier is None:
            return jsonify({"error": "document not found"}), 404
        return jsonify(dossier)
    except Exception as e:
        logger.error(f"[RESONA-ROUTES] library_dossier_get error: {e}", exc_info=True)
        return jsonify({"error": "Internal server error"}), 500


def _run_library_translate(doc_id: str, data: dict, safety_level: str):
    from my_app.services import library_courtesy_translation as lct

    target_language = (data or {}).get("target_language")
    return lct.translate_library_dossier(doc_id, target_language, safety_level=safety_level)


@resona_bp.route('/library/<doc_id>/translate', methods=['POST'])
def library_dossier_translate(doc_id: str):
    """
    Courtesy translation of one published knowledge-library document into the
    requested platform language, persisted in the library store so subsequent
    opens require zero LLM inference. Supports `answered_either_way` streaming.
    """
    try:
        data = request.get_json(silent=True)
        if data is None:
            data = {}
        if not isinstance(data, dict):
            return jsonify({"status": "error", "error": "JSON object expected"}), 400
        safety_level = resolve_safety_level()
    except Exception as e:
        logger.error(f"[RESONA-ROUTES] library_dossier_translate init error: {e}", exc_info=True)
        return jsonify({"status": "error", "error": str(e)}), 500

    from my_app.services.streaming_response import answered_either_way

    return answered_either_way(
        data,
        _run_library_translate,
        doc_id,
        data,
        safety_level,
        label="LIBRARY-TRANSLATE",
    )


def _run_scenario_translate(data: dict, safety_level: str):
    from my_app.services import library_courtesy_translation as lct

    scenario_id = str((data or {}).get("scenario") or "").strip()
    target_language = (data or {}).get("target_language")
    return lct.translate_scenario_card(scenario_id, target_language, safety_level=safety_level)


@resona_bp.route('/scenario/translate', methods=['POST'])
def scenario_card_translate():
    """
    Courtesy translation of a fixed use-report teaching scenario (`02/S1`) into
    the requested platform language, persisted server-side.
    """
    try:
        data = request.get_json(silent=True)
        if data is None:
            data = {}
        if not isinstance(data, dict):
            return jsonify({"status": "error", "error": "JSON object expected"}), 400
        safety_level = resolve_safety_level()
    except Exception as e:
        logger.error(f"[RESONA-ROUTES] scenario_card_translate init error: {e}", exc_info=True)
        return jsonify({"status": "error", "error": str(e)}), 500

    from my_app.services.streaming_response import answered_either_way

    return answered_either_way(
        data,
        _run_scenario_translate,
        data,
        safety_level,
        label="SCENARIO-TRANSLATE",
    )
