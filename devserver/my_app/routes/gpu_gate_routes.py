"""
The gate on HTTP: the lease for a holder that is not this process, and the
gate's reading for whoever wants to look at the card.
"""

import logging

from flask import Blueprint, jsonify, request

from my_app.routes.settings_routes import require_machine_or_settings_auth, require_settings_auth
from my_app.services.gpu_gate import GpuBusy, SlotLease, get_gpu_gate

logger = logging.getLogger(__name__)

gpu_gate_bp = Blueprint("gpu_gate", __name__, url_prefix="/api/gate")


def _busy(e: GpuBusy):
    return jsonify({
        "error": str(e), "code": "gpu_busy", "detail": str(e),
        "busy_reason": e.reason, "holder_kind": e.holder_kind, "waiting": e.waiting,
        "free_mb": e.free_mb, "required_mb": e.required_mb,
    }), 503


@gpu_gate_bp.route("/lease/acquire", methods=["POST"])
@require_machine_or_settings_auth
def acquire_lease():
    data = request.get_json(force=True, silent=True) or {}
    if not isinstance(data, dict):
        return jsonify({"error": "the body must be a JSON object"}), 400
    kind = str(data.get("kind") or "comfyui")
    model_id = str(data.get("model_id") or "comfyui")
    try:
        required_mb = float(data.get("required_mb") or 0)
    except (TypeError, ValueError):
        return jsonify({"error": "required_mb must be a number"}), 400
    label = str(data.get("label") or "")
    workload = str(data.get("workload") or "")
    holder = str(data.get("holder") or "")
    raw_timeout = data.get("timeout_s")
    try:
        timeout_s = float(raw_timeout) if raw_timeout is not None else None
    except (TypeError, ValueError):
        return jsonify({"error": "timeout_s must be a number"}), 400
    try:
        lease = get_gpu_gate().acquire(
            kind,
            model_id,
            required_mb,
            label=label,
            workload=workload,
            timeout_s=timeout_s,
            holder=holder,
        )
        body = {"token": str(lease)}
        if isinstance(lease, SlotLease):
            body["node_id"] = lease.node_id
            body["node_url"] = lease.node_url
        return jsonify(body), 200
    except GpuBusy as e:
        logger.warning("[GATE] Lease denied (busy): %s", e)
        return _busy(e)
    except Exception as e:
        logger.error("[GATE] acquire error: %s", e)
        return jsonify({"error": f"the lease could not be taken: {e}"}), 500


@gpu_gate_bp.route("/lease/heartbeat", methods=["POST"])
@require_machine_or_settings_auth
def heartbeat_lease():
    data = request.get_json(force=True, silent=True) or {}
    token = data.get("token") if isinstance(data, dict) else None
    ok = bool(token) and get_gpu_gate().heartbeat(str(token))
    return jsonify({"ok": ok}), (200 if ok else 404)


@gpu_gate_bp.route("/lease/release", methods=["POST"])
@require_machine_or_settings_auth
def release_lease():
    data = request.get_json(force=True, silent=True) or {}
    token = data.get("token") if isinstance(data, dict) else None
    failed = bool(data.get("failed")) if isinstance(data, dict) else False
    gate = get_gpu_gate()
    info = gate.lease_info(str(token)) if token and hasattr(gate, "lease_info") else None
    ok = bool(token) and gate.release(str(token), failed=failed)
    if ok and isinstance(data, dict) and data.get("cleared_comfyui"):
        gate.forget_resident(
            "the holder asked ComfyUI to free everything during its hold",
            node_id=(info or {}).get("node_id"),
        )
    return jsonify({"ok": ok}), 200


@gpu_gate_bp.route("/status", methods=["GET"])
def gate_status():
    return jsonify(get_gpu_gate().get_status()), 200


@gpu_gate_bp.route("/plan", methods=["GET"])
def gate_plan():
    return jsonify(get_gpu_gate().plan()), 200


@gpu_gate_bp.route("/stats", methods=["GET"])
def gate_stats():
    from my_app.services.gpu_model_stats import SPREAD_LIMIT, TRUSTED_SAMPLES, get_model_stats
    return jsonify({
        "models": get_model_stats().snapshot(),
        "trusted_samples": TRUSTED_SAMPLES,
        "spread_limit": SPREAD_LIMIT,
    }), 200


@gpu_gate_bp.route("/prefetch-advice", methods=["GET"])
def gate_prefetch_advice():
    return jsonify(get_gpu_gate().prefetch_advice()), 200


@gpu_gate_bp.route("/prefetch-claim", methods=["POST"])
@require_settings_auth
def gate_prefetch_claim():
    data = request.get_json(force=True, silent=True) or {}
    model_id = str(data.get("model_id") or "") if isinstance(data, dict) else ""
    if not model_id:
        return jsonify({"claimed": False, "error": "model_id required"}), 400
    return jsonify({"claimed": get_gpu_gate().prefetch_claim(model_id)}), 200


@gpu_gate_bp.route("/prefetch-done", methods=["POST"])
@require_settings_auth
def gate_prefetch_done():
    data = request.get_json(force=True, silent=True) or {}
    model_id = str(data.get("model_id") or "") if isinstance(data, dict) else ""
    get_gpu_gate().prefetch_done(model_id)
    return jsonify({"ok": True}), 200


@gpu_gate_bp.route("/vram", methods=["GET"])
def gate_vram():
    try:
        return jsonify(get_gpu_gate().vram_status()), 200
    except Exception as e:
        logger.error("[GATE] vram status error: %s", e)
        return jsonify({"error": f"the card could not be read: {e}"}), 500
