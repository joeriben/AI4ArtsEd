"""
/api/flow/board — the Flow board of the place or the account that asks
(services/flow_board_store.py, 2026-12-08).

  GET /api/flow/board   {board, revision, held, owner}; board is null where
                        none is kept for the owner, or where it is kept at a
                        less strict level than the session's (`held`).
                        `owner` names the owner (flow_board_store.owner_token).
                        401 `no_owner` without an account: the page then keeps
                        its board in the tab.
  PUT /api/flow/board   {board, revision, owner, window, seq, held} →
                        {revision, owner}. 409 `moved` where the owner of the
                        session is not the one the board was made on (a change
                        of course, a sign-in in another tab); 409 `stale` with
                        the revision kept now, where another window of the same
                        owner saved in between; 409 `superseded` where a later
                        save of the same window is kept already; 410 `gone`
                        where the place, the account or the course was deleted
                        meanwhile; 413 `too_large`; 400 `invalid`.
                        X-CSRF-Token, as every changing request of a session
                        (auth_service.enforce_session_csrf).

The level is resolved here, in the view, on the request thread
(safety_level_resolver).

Location: devserver/my_app/routes/flow_board_routes.py
"""
from __future__ import annotations

import logging

from flask import Blueprint, jsonify, request

from my_app.services import flow_board_store
from my_app.services.run_scope import current_owner_scope

logger = logging.getLogger(__name__)
flow_board_bp = Blueprint("flow_board", __name__, url_prefix="/api/flow")


def _owner():
    return flow_board_store.owner_of(current_owner_scope())


@flow_board_bp.route("/board", methods=["GET"])
def get_board():
    """The board of whoever asks. One saved at a less strict level than the
    session's stays back (run_opens_at, as the favourites' restore asks it);
    its revision still goes out, so that the next save replaces it."""
    from my_app.services.safety_gate import run_opens_at
    from my_app.services.safety_level_resolver import resolve_safety_level
    owner = _owner()
    if owner is None:
        return jsonify({"error": "no_owner"}), 401
    level = resolve_safety_level()
    board, revision, written_at = flow_board_store.load(owner)
    held = board is not None and not run_opens_at(written_at, level)
    if held:
        logger.info(f"[FLOW-BOARD] a board kept at {written_at!r} stays back at {level!r}")
        board = None
    if board is not None:
        flow_board_store.lay_pictures(owner, board)
    return jsonify({"board": board, "revision": revision, "held": held,
                    "owner": flow_board_store.owner_token(owner)}), 200


@flow_board_bp.route("/board", methods=["PUT"])
def put_board():
    from my_app.services.safety_level_resolver import resolve_safety_level
    owner = _owner()
    if owner is None:
        return jsonify({"error": "no_owner"}), 401
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "invalid"}), 400
    token = flow_board_store.owner_token(owner)
    if data.get("owner") != token:
        logger.info("[FLOW-BOARD] a save made for another owner was not kept")
        return jsonify({"error": "moved"}), 409
    status, revision = flow_board_store.save(
        owner, data.get("board"), data.get("revision"), resolve_safety_level(),
        data.get("window"), data.get("seq"), held=data.get("held") is True)
    if status != flow_board_store.SAVED:
        logger.info(f"[FLOW-BOARD] a save was not kept: {status} (revision {revision})")
    return save_answer(status, revision, token)


def save_answer(status: str, revision: int, token: str):
    """The answer to a save (flow_board_store.save, .save_at). The stage of
    a Together conversation is answered the same way
    (resona_routes.journal_board_put)."""
    if status == flow_board_store.STALE:
        return jsonify({"error": "stale", "revision": revision}), 409
    if status == flow_board_store.SUPERSEDED:
        return jsonify({"error": "superseded", "revision": revision}), 409
    if status == flow_board_store.GONE:
        return jsonify({"error": "gone"}), 410
    if status == flow_board_store.TOO_LARGE:
        return jsonify({"error": "too_large"}), 413
    if status == flow_board_store.INVALID:
        return jsonify({"error": "invalid"}), 400
    return jsonify({"revision": revision, "owner": token}), 200
