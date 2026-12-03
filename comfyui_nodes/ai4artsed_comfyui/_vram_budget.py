"""Virtual per-worker VRAM budget for multi-worker execution on one GPU.

When AI4ARTSED_VRAM_BUDGET_MB is set (for example ~43000 MB per worker for two
ComfyUI workers sharing a 96 GB Blackwell card alongside shieldstral:3b), this
module caps ComfyUI's memory view so each worker plans evictions and cache
footprints strictly inside its own slice without check-then-act races against
its sibling:

  - get_total_memory(gpu_dev) -> min(raw_total_bytes, budget_bytes)
  - get_free_memory(gpu_dev)  -> min(driver_free_bytes,
                                     max(0, budget_bytes - own_active_bytes))
  - torch.cuda.set_per_process_memory_fraction(budget_bytes / card_total_bytes)

CPU memory queries (`torch.device("cpu")` used by `/system_stats` for host RAM)
pass through untouched. When AI4ARTSED_VRAM_BUDGET_MB is unset, nothing is
wrapped and single-worker behaviour stays identical.
"""

import logging
import os
from typing import Any, Optional, Tuple

logger = logging.getLogger(__name__)

VRAM_BUDGET_ENV = "AI4ARTSED_VRAM_BUDGET_MB"
_BYTES_PER_MB = 1024 * 1024

_installed_budget_mb: Optional[float] = None


def parse_budget_mb(raw: Optional[str] = None) -> Optional[float]:
    """Read a positive MB cap from `raw` or AI4ARTSED_VRAM_BUDGET_MB; None if unset."""
    text = (os.environ.get(VRAM_BUDGET_ENV, "") if raw is None else str(raw)).strip()
    if not text:
        return None
    try:
        val = float(text)
    except ValueError:
        logger.error(f"[AI4ArtsEd VRAM budget] ignoring non-numeric {VRAM_BUDGET_ENV}={text!r}")
        return None
    if val != val or val <= 0 or val == float("inf"):
        logger.error(f"[AI4ArtsEd VRAM budget] ignoring non-positive {VRAM_BUDGET_ENV}={text!r}")
        return None
    return val


def active_budget_mb() -> Optional[float]:
    """The installed VRAM budget in MB, or the parsed env value if not yet installed."""
    if _installed_budget_mb is not None:
        return _installed_budget_mb
    return parse_budget_mb()


def budgeted_total_bytes(
    raw_total_bytes: int,
    raw_torch_total_bytes: int,
    budget_bytes: Optional[int],
) -> Tuple[int, int]:
    """Pure cap for get_total_memory(dev, torch_total_too=True)."""
    total = int(raw_total_bytes)
    torch_total = int(raw_torch_total_bytes)
    if budget_bytes is None or budget_bytes <= 0:
        return total, torch_total
    cap = int(budget_bytes)
    return min(total, cap), min(torch_total, cap)


def budgeted_free_bytes(
    driver_free_bytes: int,
    own_active_bytes: int,
    raw_torch_free_bytes: int,
    budget_bytes: Optional[int],
) -> Tuple[int, int]:
    """Pure cap for get_free_memory(dev, torch_free_too=True).

    Enforces:
        free = min(driver_free_bytes, max(0, budget_bytes - own_active_bytes))
    so a worker never claims room beyond its own remaining slice even when the
    sibling worker is currently idle, and never claims room that is physically
    absent on the card either.
    """
    driver_free = max(0, int(driver_free_bytes))
    torch_free = max(0, int(raw_torch_free_bytes))
    if budget_bytes is None or budget_bytes <= 0:
        return driver_free, torch_free
    own_remaining = max(0, int(budget_bytes) - max(0, int(own_active_bytes)))
    capped_free = min(driver_free, own_remaining)
    capped_torch_free = min(torch_free, capped_free)
    return capped_free, capped_torch_free


def _is_cpu_or_mps(dev: Any) -> bool:
    dev_type = getattr(dev, "type", None)
    return dev_type in ("cpu", "mps")


def _own_cuda_active_bytes(torch_mod: Any, dev: Any) -> int:
    """Current active CUDA allocator bytes in THIS process on `dev`."""
    if torch_mod is None or not hasattr(torch_mod, "cuda"):
        return 0
    try:
        if not torch_mod.cuda.is_available():
            return 0
        stats = torch_mod.cuda.memory_stats(dev)
        return int(stats.get("active_bytes.all.current", 0) or 0)
    except Exception:
        return 0


def apply_to_model_management(
    mm: Any,
    budget_mb: Optional[float],
    torch_mod: Any = None,
    active_bytes_fn=None,
) -> Optional[int]:
    """Wrap `mm.get_total_memory` and `mm.get_free_memory` idempotently.

    Passing `budget_mb=None` restores the original functions (useful in tests).
    Returns `budget_bytes` when a cap is active, else `None`.
    """
    global _installed_budget_mb
    orig_total = getattr(mm, "_ai4artsed_orig_get_total_memory", None)
    orig_free = getattr(mm, "_ai4artsed_orig_get_free_memory", None)
    if orig_total is None:
        orig_total = mm.get_total_memory
        setattr(mm, "_ai4artsed_orig_get_total_memory", orig_total)
    if orig_free is None:
        orig_free = mm.get_free_memory
        setattr(mm, "_ai4artsed_orig_get_free_memory", orig_free)

    if torch_mod is None:
        torch_mod = getattr(mm, "torch", None)

    if budget_mb is None or budget_mb <= 0:
        mm.get_total_memory = orig_total
        mm.get_free_memory = orig_free
        _installed_budget_mb = None
        try:
            dev = mm.get_torch_device()
            if not _is_cpu_or_mps(dev):
                mm.total_vram = orig_total(dev) / _BYTES_PER_MB
        except Exception:
            pass
        return None

    budget_bytes = int(round(float(budget_mb) * _BYTES_PER_MB))
    read_active = active_bytes_fn or (lambda dev: _own_cuda_active_bytes(torch_mod, dev))

    def _resolve_dev(dev):
        if dev is None and hasattr(mm, "get_torch_device"):
            return mm.get_torch_device()
        return dev

    def wrapped_get_total_memory(dev=None, torch_total_too=False):
        target = _resolve_dev(dev)
        raw = orig_total(dev, torch_total_too=True)
        raw_total, raw_torch_total = raw if isinstance(raw, tuple) else (raw, raw)
        if _is_cpu_or_mps(target):
            return (raw_total, raw_torch_total) if torch_total_too else raw_total
        capped_total, capped_torch_total = budgeted_total_bytes(
            raw_total, raw_torch_total, budget_bytes
        )
        return (capped_total, capped_torch_total) if torch_total_too else capped_total

    def wrapped_get_free_memory(dev=None, torch_free_too=False):
        target = _resolve_dev(dev)
        raw = orig_free(dev, torch_free_too=True)
        driver_free, raw_torch_free = raw if isinstance(raw, tuple) else (raw, raw)
        if _is_cpu_or_mps(target):
            return (driver_free, raw_torch_free) if torch_free_too else driver_free
        own_active = read_active(target)
        capped_free, capped_torch_free = budgeted_free_bytes(
            driver_free, own_active, raw_torch_free, budget_bytes
        )
        return (capped_free, capped_torch_free) if torch_free_too else capped_free

    mm.get_total_memory = wrapped_get_total_memory
    mm.get_free_memory = wrapped_get_free_memory
    _installed_budget_mb = float(budget_mb)

    # Set PyTorch's per-process allocator ceiling on real CUDA devices as a
    # hard second line of defence behind ComfyUI's budgeted planner.
    try:
        dev = _resolve_dev(None)
        if dev is not None and not _is_cpu_or_mps(dev):
            raw_card_bytes = orig_total(dev, torch_total_too=False)
            mm.total_vram = wrapped_get_total_memory(dev, torch_total_too=False) / _BYTES_PER_MB
            if (
                torch_mod is not None
                and hasattr(torch_mod, "cuda")
                and torch_mod.cuda.is_available()
                and raw_card_bytes > 0
            ):
                fraction = min(1.0, max(0.01, budget_bytes / float(raw_card_bytes)))
                dev_index = getattr(dev, "index", None)
                if dev_index is None:
                    torch_mod.cuda.set_per_process_memory_fraction(fraction)
                else:
                    torch_mod.cuda.set_per_process_memory_fraction(fraction, dev_index)
                logger.info(
                    f"[AI4ArtsEd VRAM budget] capped worker to {budget_mb:.0f} MB "
                    f"({fraction:.3f} of {raw_card_bytes / _BYTES_PER_MB:.0f} MB physical VRAM)"
                )
    except Exception as e:
        logger.warning(f"[AI4ArtsEd VRAM budget] CUDA memory fraction hook skipped: {e}")

    return budget_bytes


def install() -> bool:
    """Apply AI4ARTSED_VRAM_BUDGET_MB when set in the environment."""
    budget_mb = parse_budget_mb()
    if budget_mb is None:
        return False
    try:
        import comfy.model_management as mm
        apply_to_model_management(mm, budget_mb)
        return True
    except Exception as e:
        logger.error(f"[AI4ArtsEd VRAM budget] failed to install budget ({budget_mb} MB): {e}")
        return False
