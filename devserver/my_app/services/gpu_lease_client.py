"""
The lease: how a heavy operation takes an executor slot from GpuGate.

ComfyUI generations are driven from this process; VoxCPM, Blender and a LoRA
training run in processes of their own. To serialise and distribute heavy
operations across the configured executor pool (`services/gpu_gate.py`), each
operation holds a lease for its full execution length and binds the assigned
`SlotLease` into `CURRENT_GPU_LEASE` (`ContextVar`) so every upload, `/prompt`,
`/ws`, `/view`, and `/ai4artsed/cleanup` call inside that lease hits the exact
same worker node.
"""

import asyncio
import contextlib
from contextvars import ContextVar
import logging
import threading
from typing import Optional, Sequence

from my_app.services.gpu_gate import GpuBusy, SlotLease, get_gpu_gate

logger = logging.getLogger(__name__)

CURRENT_GPU_LEASE: "ContextVar[Optional[SlotLease]]" = ContextVar(
    "current_gpu_lease", default=None
)


def current_gpu_lease() -> Optional[SlotLease]:
    """Return the active `SlotLease` bound to the current execution context, if any."""
    return CURRENT_GPU_LEASE.get(None)


def _as_slot_lease(raw_token) -> SlotLease:
    if isinstance(raw_token, SlotLease):
        return raw_token
    import config
    tok = str(raw_token or "")
    return SlotLease(
        tok,
        node_id="local-0",
        node_url=getattr(config, "COMFYUI_URL", "http://127.0.0.1:17804"),
        is_local=True,
        worker_token="",
    )


class BackendGenerationError(RuntimeError):
    """A backend answered that the generation broke, and in whose words."""

    def __init__(self, reason: str, status: int = 0):
        self.reason = reason or "no reason given"
        self.status = int(status or 0)
        super().__init__(self.reason)

    @classmethod
    def from_response(cls, resp):
        from my_app.utils.response_reason import reason_line
        said = ""
        try:
            said = ((resp.json() or {}).get("error") or "")
        except Exception:
            said = ""
        return cls(reason_line(said or resp.text, 300), resp.status_code)


class GpuBusyError(Exception):
    """The gate refused a lease, carrying the refusal token (`reason`)."""

    def __init__(self, message: str, reason: str = "busy",
                 holder_kind: str = "", waiting: int = 0):
        super().__init__(message)
        self.reason = reason or "busy"
        self.holder_kind = holder_kind
        self.waiting = waiting

    @classmethod
    def from_gate(cls, e: GpuBusy):
        return cls(str(e), reason=e.reason, holder_kind=e.holder_kind,
                   waiting=int(e.waiting or 0))

    @classmethod
    def from_payload(cls, payload, fallback: str = "device busy"):
        d = payload if isinstance(payload, dict) else {}
        try:
            waiting = int(d.get("waiting") or 0)
        except (TypeError, ValueError):
            waiting = 0
        return cls(d.get("detail") or fallback,
                   reason=d.get("busy_reason") or "busy",
                   holder_kind=d.get("holder_kind") or "",
                   waiting=waiting)

    @classmethod
    def from_response(cls, resp):
        try:
            payload = resp.json()
        except Exception:
            payload = None
        return cls.from_payload(payload)


def _acquire(
    kind,
    model_id,
    required_mb,
    label,
    workload,
    timeout_s,
    required_weights: Optional[Sequence[str]] = None,
    required_loras: Optional[Sequence[str]] = None,
    preferred_node_id: Optional[str] = None,
    exclude_node_ids: Optional[Sequence[str]] = None,
    requires_nvfp4: Optional[bool] = None,
) -> SlotLease:
    """Acquire a slot lease from GpuGate. Extra pool kwargs are forwarded only
    when non-empty so minimal test doubles (`FakeGate`) stay compatible."""
    extra = {}
    if required_weights:
        extra["required_weights"] = required_weights
    if required_loras:
        extra["required_loras"] = required_loras
    if preferred_node_id is not None:
        extra["preferred_node_id"] = preferred_node_id
    if exclude_node_ids:
        extra["exclude_node_ids"] = exclude_node_ids
    if requires_nvfp4 is not None:
        extra["requires_nvfp4"] = requires_nvfp4
    try:
        raw = get_gpu_gate().acquire(
            kind,
            model_id,
            required_mb,
            label=label,
            workload=workload,
            timeout_s=timeout_s,
            **extra,
        )
        return _as_slot_lease(raw)
    except GpuBusy as e:
        raise GpuBusyError.from_gate(e) from e


def _release_sync(token: str, failed: bool = False) -> None:
    with contextlib.suppress(Exception):
        get_gpu_gate().release(str(token), failed=bool(failed))


def report_node_failure(node_id: Optional[str], reason: str = "") -> None:
    """Mark `node_id` unhealthy on GpuGate so subsequent dispatches and
    availability checks exclude it immediately until `/system_stats` recovers."""
    if not node_id:
        return
    with contextlib.suppress(Exception):
        gate = get_gpu_gate()
        fn = getattr(gate, "mark_node_unhealthy", None)
        if callable(fn):
            fn(str(node_id), reason=reason)


def _beat(token: str) -> bool:
    try:
        alive = get_gpu_gate().heartbeat(str(token))
    except Exception as e:  # noqa: BLE001
        logger.warning("[GPU-LEASE] heartbeat failed for %s: %s", token, e)
        return True
    if not alive:
        logger.error(
            "[GPU-LEASE] Lease %s is gone — this generation is no "
            "longer holding the GPU slot", token,
        )
    return alive


@contextlib.contextmanager
def gpu_lease_sync(
    kind="comfyui",
    model_id="comfyui",
    required_mb=0,
    label="",
    heartbeat_interval_s=10,
    workload="",
    timeout_s=None,
    *,
    required_weights: Optional[Sequence[str]] = None,
    required_loras: Optional[Sequence[str]] = None,
    preferred_node_id: Optional[str] = None,
    exclude_node_ids: Optional[Sequence[str]] = None,
    requires_nvfp4: Optional[bool] = None,
):
    """Synchronous context manager acquiring an executor slot and binding
    `CURRENT_GPU_LEASE` for the body."""
    lease = _acquire(
        kind,
        model_id,
        required_mb,
        label,
        workload,
        timeout_s,
        required_weights=required_weights,
        required_loras=required_loras,
        preferred_node_id=preferred_node_id,
        exclude_node_ids=exclude_node_ids,
        requires_nvfp4=requires_nvfp4,
    )
    logger.info(
        "[GPU-LEASE] Acquired %s (%s/%s on %s, sync)",
        lease, kind, model_id, lease.node_id,
    )
    stop = threading.Event()

    def _keep_alive():
        while not stop.wait(heartbeat_interval_s):
            if not _beat(lease):
                return

    hb = threading.Thread(target=_keep_alive, name="gpu-lease-heartbeat", daemon=True)
    hb.start()
    ctx_tok = CURRENT_GPU_LEASE.set(lease)
    failed = False
    try:
        yield lease
    except BaseException:
        failed = True
        raise
    finally:
        CURRENT_GPU_LEASE.reset(ctx_tok)
        stop.set()
        _release_sync(lease, failed)
        logger.info(
            "[GPU-LEASE] Released %s (sync%s)",
            lease, ", failed" if failed else "",
        )


@contextlib.asynccontextmanager
async def gpu_lease(
    kind="comfyui",
    model_id="comfyui",
    required_mb=0,
    heartbeat_interval_s=10,
    label="",
    workload="",
    *,
    required_weights: Optional[Sequence[str]] = None,
    required_loras: Optional[Sequence[str]] = None,
    preferred_node_id: Optional[str] = None,
    exclude_node_ids: Optional[Sequence[str]] = None,
    requires_nvfp4: Optional[bool] = None,
):
    """Async context manager acquiring an executor slot on a worker thread and
    binding `CURRENT_GPU_LEASE` for the async body."""
    lease = await asyncio.to_thread(
        _acquire,
        kind,
        model_id,
        required_mb,
        label,
        workload,
        None,
        required_weights,
        required_loras,
        preferred_node_id,
        exclude_node_ids,
        requires_nvfp4,
    )
    logger.info(
        "[GPU-LEASE] Acquired %s (%s/%s on %s)",
        lease, kind, model_id, lease.node_id,
    )

    async def _heartbeat_loop():
        with contextlib.suppress(asyncio.CancelledError):
            while True:
                await asyncio.sleep(heartbeat_interval_s)
                if not _beat(lease):
                    return

    hb = asyncio.create_task(_heartbeat_loop())
    ctx_tok = CURRENT_GPU_LEASE.set(lease)
    failed = False
    try:
        yield lease
    except BaseException:
        failed = True
        raise
    finally:
        CURRENT_GPU_LEASE.reset(ctx_tok)
        hb.cancel()
        with contextlib.suppress(BaseException):
            await hb
        _release_sync(lease, failed)
        logger.info(
            "[GPU-LEASE] Released %s%s",
            lease, " (failed)" if failed else "",
        )
