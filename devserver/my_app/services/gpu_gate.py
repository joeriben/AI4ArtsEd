"""
The gate: multi-slot ExecutorPool admission across configured ComfyUI workers.

In single-machine setups without `devserver/config/executor_nodes.json`, the
pool defaults to a single slot (`local-0` on `http://127.0.0.1:<COMFYUI_PORT>`,
`is_local=True`, `vram_budget_mb=None`), behaving identically to the classic
1-slot gate. When two or more workers are configured (for instance two local
workers on one 96 GB card with per-worker virtual VRAM budgets, or additional
LAN workers), `GpuGate` manages `N` named `ExecutorSlot` states under a single
`threading.Condition`:

  - Health cadence every 5 s (`GET {url}/system_stats`), inventory cache 15 s
    (`GET {url}/ai4artsed/inventory`).
  - Dispatch order:
      (a) node healthy + pinned ComfyUI version + requested weights/LoRAs in
          node inventory,
      (b) free eligible slot with `model_id` already resident (warm affinity),
      (c) otherwise free eligible slot with fitting VRAM and highest
          `compute_cap` (`sm_120` ahead of `sm_89`, critical for `nvfp4`),
      (d) all eligible slots busy -> shared FIFO queue (`GPU_ADMISSION_MAX_WAITERS`).
  - `LONG_HOLD_KINDS` (`lora_training`) occupies strictly its assigned slot
    rather than blocking the remaining slots of a multi-slot pool; callers are
    turned away with `reason="long_hold"` only when every eligible slot is held
    by a long-hold operation.
  - `acquire(...)` returns a `SlotLease(str)` carrying `.token`, `.node_id`,
    `.node_url`, `.is_local`, and `.worker_token` while remaining a `str` token
    for all existing callers.
  - `POST {node_url}/free` unloads strictly the targeted slot.

Plain `threading`, acquired on a worker thread. Never an asyncio primitive:
routes spin up fresh event loops per request, and an asyncio primitive shared
across loops loses wakeups.
"""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
import json
import logging
import os
from pathlib import Path
import re
import threading
import time
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Set, Tuple
from urllib.parse import urlparse
import uuid

logger = logging.getLogger(__name__)

WORKER_TOKEN_HEADER = "X-AI4ArtsEd-Worker-Token"

LONG_HOLD_KINDS = frozenset({"lora_training"})
LONG_HOLD_NAMES = {"lora_training": "a LoRA training"}
_FREE_ASK_MIN_GAP_S = 10.0


def _worker_headers(worker_token: str = "") -> Dict[str, str]:
    tok = (worker_token or "").strip()
    return {WORKER_TOKEN_HEADER: tok} if tok else {}


_OUTPUT_VRAM_CACHE: Optional[Tuple[Dict[str, float], Dict[str, float]]] = None


def _output_vram_tables() -> Tuple[Dict[str, float], Dict[str, float]]:
    """Return `(by_config_id_mb, by_model_file_mb)` from `schemas/configs/output/*.json`."""
    global _OUTPUT_VRAM_CACHE
    if _OUTPUT_VRAM_CACHE is not None:
        return _OUTPUT_VRAM_CACHE
    by_config: Dict[str, float] = {}
    by_file: Dict[str, float] = {}
    cfg_dir = Path(__file__).resolve().parents[2] / "schemas" / "configs" / "output"
    if cfg_dir.is_dir():
        for path in sorted(cfg_dir.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                continue
            meta = data.get("meta") if isinstance(data, dict) else None
            if not isinstance(meta, dict):
                continue
            raw_vram = meta.get("gpu_vram_mb")
            if isinstance(raw_vram, (int, float)) and not isinstance(raw_vram, bool) and raw_vram > 0:
                val = float(raw_vram)
                by_config[path.stem] = val
                mf = str(meta.get("model_file") or "").strip().lower()
                if mf and "img2img" not in path.stem:
                    base = mf.rsplit("/", 1)[-1]
                    prev = by_file.get(base)
                    if prev is None or val < prev:
                        by_file[base] = val
    _OUTPUT_VRAM_CACHE = (by_config, by_file)
    return _OUTPUT_VRAM_CACHE


def estimate_workload_vram_mb(model_id: str = "", workload: str = "") -> float:
    """Conservative declared VRAM requirement in MB for heterogeneous slot routing.

    Returns 0.0 when no declared figure exists. Used to keep heavy workloads off
    tightly budgeted LAN workers (such as a 15 GB slice on a 24 GB card) when a
    higher-VRAM slot exists in the pool.
    """
    by_config, by_file = _output_vram_tables()
    from my_app.services.generation_abort import VARIANT_MARK
    wl = str(workload or "").split(VARIANT_MARK)[0].strip()
    if wl and wl in by_config:
        return by_config[wl]

    mid = str(model_id or "").strip()
    if not mid:
        return 0.0

    try:
        from my_app.services import local_llm_weights
        row = local_llm_weights.entry(mid)
        if isinstance(row, dict):
            vram_gb = row.get("vram_gb")
            if isinstance(vram_gb, (int, float)) and not isinstance(vram_gb, bool) and vram_gb > 0:
                return float(vram_gb) * 1024.0
            size_gb = row.get("size_gb")
            if isinstance(size_gb, (int, float)) and not isinstance(size_gb, bool) and size_gb > 0:
                bits = row.get("bits_for_use")
                factor = 0.5 if bits == 4 else 1.0
                return float(size_gb) * factor * 1024.0
    except Exception:
        pass

    base = mid.replace("\\", "/").rsplit("/", 1)[-1].lower()
    if base in by_file:
        return by_file[base]
    return 0.0


def parse_compute_cap_rank(compute_cap: str) -> Tuple[int, int]:
    """Parse `'sm_120'` -> `(12, 0)`, `'sm_89'` -> `(8, 9)`, else `(0, 0)`."""
    raw = (compute_cap or "").strip().lower()
    m = re.match(r"^sm_(\d+)(\d)$", raw)
    if m:
        return int(m.group(1)), int(m.group(2))
    m2 = re.match(r"^(\d+)\.(\d+)$", raw)
    if m2:
        return int(m2.group(1)), int(m2.group(2))
    return (0, 0)


class SlotLease(str):
    """A lease token `str` enriched with its assigned executor slot metadata."""

    node_id: str
    node_url: str
    is_local: bool
    worker_token: str

    def __new__(
        cls,
        token: str,
        node_id: str = "local-0",
        node_url: str = "",
        is_local: bool = True,
        worker_token: str = "",
    ):
        obj = super().__new__(cls, token)
        obj.node_id = str(node_id or "local-0")
        obj.node_url = str(node_url or "").rstrip("/")
        obj.is_local = bool(is_local)
        obj.worker_token = str(worker_token or "")
        return obj

    @property
    def token(self) -> str:
        return str(self)


class GpuBusy(Exception):
    """The GPU pool cannot admit an operation (queue_full, wait_timeout,
    long_hold, no_memory, sensor_lost, no_healthy_node, model_unavailable)."""

    def __init__(self, message: str, free_mb: float = 0.0, required_mb: float = 0.0,
                 reason: str = "", holder_kind: str = "", waiting: int = 0):
        super().__init__(message)
        self.free_mb = free_mb
        self.required_mb = required_mb
        self.reason = reason or "busy"
        self.holder_kind = holder_kind
        self.waiting = waiting


@dataclass
class Lease:
    kind: str
    model_id: str
    required_mb: float
    priority: int
    source: str
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    token: str = field(default_factory=lambda: uuid.uuid4().hex)
    created_at: float = field(default_factory=time.time)
    admitted_at: float = 0.0
    last_heartbeat: float = field(default_factory=time.time)
    label: str = ""
    overtaken: int = 0
    free_at_admit_mb: float = 0.0
    min_free_mb: float = 0.0
    max_free_mb: float = 0.0
    failed: bool = False
    workload: str = ""
    was_resident: bool = True
    refused: bool = False
    holder: str = ""
    beats: int = 0
    granted_at: float = 0.0
    node_id: str = "local-0"
    node_url: str = ""
    required_weights: Tuple[str, ...] = ()
    required_loras: Tuple[str, ...] = ()
    preferred_node_id: Optional[str] = None
    exclude_node_ids: Tuple[str, ...] = ()
    requires_nvfp4: bool = False
    estimated_vram_mb: float = 0.0

    @property
    def stats_key(self) -> str:
        if self.kind.endswith("-load"):
            return self.model_id or self.kind
        return self.workload or self.model_id or self.kind

    @property
    def weights_id(self) -> str:
        return self.model_id or self.kind

    @property
    def stats_kind(self) -> str:
        if self.kind.endswith("-load"):
            return self.kind
        return self.kind if self.was_resident else f"{self.kind}-cold"

    @property
    def affinity_key(self) -> str:
        return self.model_id or self.kind


def _norm_weight_keys(name: str) -> Set[str]:
    """Normalized lookup keys for a weight path, directory name, or platform alias."""
    s = (name or "").strip().replace("\\", "/")
    if not s:
        return set()
    keys = {s, s.lower()}
    base = os.path.basename(s)
    if base:
        keys.add(base)
        keys.add(base.lower())
        stem, _ext = os.path.splitext(base)
        if stem:
            keys.add(stem)
            keys.add(stem.lower())
    # Bridge platform aliases (`local/<alias>`, `<alias>`) <-> on-disk folder names
    try:
        from my_app.services import local_llm_weights
        alias = local_llm_weights.alias_of_dir(base or s)
        if alias:
            keys.update({alias, alias.lower(), f"local/{alias}", f"local/{alias}".lower()})
        dname = local_llm_weights.dir_name(s)
        if dname:
            keys.update({dname, dname.lower()})
    except Exception:
        pass
    try:
        from my_app.services import local_media_weights
        malias = local_media_weights.alias_of_folder(base or s)
        if malias:
            keys.update({malias, malias.lower()})
        mdname = local_media_weights.dir_name(base or s)
        if mdname:
            keys.update({mdname, mdname.lower()})
    except Exception:
        pass
    return keys


class ExecutorSlot:
    """State of one named ComfyUI worker slot inside `GpuGate`."""

    def __init__(self, index: int, node_cfg: Any):
        self.index = index
        self.node = node_cfg
        self.active: Optional[Lease] = None
        self.last_key: Optional[str] = None
        self.reserved_key: Optional[str] = None
        self.reserved_until: float = 0.0
        self.last_free_ask_at: float = 0.0
        self.last_free_ask_note: str = "not asked yet"

        self.healthy: bool = True
        self.health_error: str = ""
        self.last_health_at: float = 0.0

        self.inventory: Optional[Dict[str, Any]] = None
        self.last_inventory_at: float = 0.0
        self._weight_index: Set[str] = set()
        self._lora_index: Set[str] = set()
        self._station_index: Set[str] = set()

        self.live_vram_free_mb: Optional[float] = None
        self.live_vram_total_mb: Optional[float] = None

    @property
    def id(self) -> str:
        return self.node.id

    @property
    def url(self) -> str:
        return self.node.url

    @property
    def is_local(self) -> bool:
        return bool(getattr(self.node, "is_local", False))

    @property
    def vram_budget_mb(self) -> Optional[float]:
        val = getattr(self.node, "vram_budget_mb", None)
        return float(val) if val is not None else None

    def worker_token(self) -> str:
        fn = getattr(self.node, "worker_token", None)
        return fn() if callable(fn) else ""

    @property
    def port_str(self) -> str:
        parsed = urlparse(self.url)
        return str(parsed.port) if parsed.port else ""

    @property
    def comfyui_version(self) -> str:
        if not self.inventory:
            return ""
        return str(self.inventory.get("comfyui_version") or "")

    @property
    def package_hash(self) -> str:
        if not self.inventory:
            return ""
        return str(self.inventory.get("package_hash") or "")

    @property
    def compute_cap(self) -> str:
        if not self.inventory:
            return ""
        return str(self.inventory.get("compute_cap") or "")

    @property
    def compute_cap_rank(self) -> Tuple[int, int]:
        return parse_compute_cap_rank(self.compute_cap)

    @property
    def device_name(self) -> str:
        if not self.inventory:
            return ""
        return str(self.inventory.get("device_name") or "")

    @property
    def resident_models(self) -> List[str]:
        if not self.inventory:
            return [self.last_key] if self.last_key else []
        inv_res = [str(m) for m in (self.inventory.get("resident_models") or []) if m]
        if self.last_key and self.last_key not in inv_res:
            return [self.last_key] + inv_res
        return inv_res

    def set_inventory(self, inv: Dict[str, Any], now: Optional[float] = None) -> None:
        self.inventory = dict(inv)
        self.last_inventory_at = time.time() if now is None else now
        if inv.get("vram_free_mb") is not None:
            self.live_vram_free_mb = float(inv["vram_free_mb"])
        if inv.get("vram_total_mb") is not None:
            self.live_vram_total_mb = float(inv["vram_total_mb"])

        weights: Set[str] = set()
        for cat in ("checkpoints", "diffusion_models", "vae", "text_encoders", "clip_vision",
                    "background_removal", "loras", "llm", "media"):
            for entry in inv.get(cat) or []:
                weights |= _norm_weight_keys(str(entry))

        stations = inv.get("stations")
        st_index: Set[str] = set()
        if isinstance(stations, dict):
            for st_name, st_info in stations.items():
                if not isinstance(st_info, dict) or not st_info.get("library"):
                    continue
                st_index.add(str(st_name))
                for inst in st_info.get("installed") or []:
                    pair = f"{st_name}:{inst}"
                    st_index.add(pair)
                    st_index.add(pair.lower())
                    weights |= _norm_weight_keys(str(inst))
                    weights |= _norm_weight_keys(pair)

        loras: Set[str] = set()
        for entry in inv.get("loras") or []:
            loras |= _norm_weight_keys(str(entry))

        self._weight_index = weights
        self._lora_index = loras
        self._station_index = st_index

    def inventory_contains_weight(self, weight: str) -> bool:
        if self.inventory is None:
            return True
        w = (weight or "").strip()
        if not w:
            return True
        if ":" in w and w.split(":", 1)[0] in (
            "stable_audio", "imagebind", "mmaudio", "heartmula", "media_reading"
        ):
            return w in self._station_index or w.lower() in self._station_index
        return bool(_norm_weight_keys(w) & self._weight_index)

    def inventory_contains_lora(self, lora_name: str) -> bool:
        if self.inventory is None:
            return True
        w = (lora_name or "").strip()
        if not w:
            return True
        return bool(_norm_weight_keys(w) & self._lora_index)

    def has_resident(self, affinity_key: str) -> bool:
        if not affinity_key:
            return False
        if self.last_key == affinity_key:
            return True
        if self.inventory is not None:
            target_keys = _norm_weight_keys(affinity_key)
            for res in self.inventory.get("resident_models") or []:
                if _norm_weight_keys(str(res)) & target_keys:
                    return True
        return False

    def effective_total_mb(self, fallback_sensor_total: Optional[float] = None) -> Optional[float]:
        if self.vram_budget_mb is not None and self.vram_budget_mb > 0:
            if self.live_vram_total_mb is not None and self.live_vram_total_mb > 0:
                return min(self.vram_budget_mb, self.live_vram_total_mb)
            return self.vram_budget_mb
        if self.live_vram_total_mb is not None and self.live_vram_total_mb > 0:
            return self.live_vram_total_mb
        return fallback_sensor_total

    def effective_free_mb(self, fallback_sensor_free: Optional[float] = None) -> Optional[float]:
        if self.live_vram_free_mb is not None:
            return self.live_vram_free_mb
        return fallback_sensor_free

    def to_status_dict(self, now: float, pinned_version: str = "") -> Dict[str, Any]:
        a = self.active
        version_ok = (
            True
            if (not pinned_version or not self.comfyui_version)
            else (self.comfyui_version == pinned_version)
        )
        return {
            "id": self.id,
            "url": self.url,
            "is_local": self.is_local,
            "healthy": self.healthy and version_ok,
            "raw_healthy": self.healthy,
            "version_ok": version_ok,
            "health_error": (
                self.health_error
                if not self.healthy
                else (
                    ""
                    if version_ok
                    else f"comfyui_version {self.comfyui_version!r} != pinned {pinned_version!r}"
                )
            ),
            "comfyui_version": self.comfyui_version,
            "package_hash": self.package_hash,
            "compute_cap": self.compute_cap,
            "device_name": self.device_name,
            "vram_total_mb": self.live_vram_total_mb,
            "vram_free_mb": self.live_vram_free_mb,
            "vram_budget_mb": self.vram_budget_mb,
            "resident_model": self.last_key,
            "resident_models": self.resident_models,
            "auth_configured": bool(self.worker_token()),
            "inventory_loaded": self.inventory is not None,
            "inventory_age_s": (
                round(now - self.last_inventory_at, 1) if self.last_inventory_at > 0 else None
            ),
            "active": None if a is None else {
                "id": a.id,
                "kind": a.kind,
                "model_id": a.model_id,
                "label": a.label,
                "holder": a.holder,
                "held_s": round(now - (a.admitted_at or a.created_at), 1),
            },
        }


class CardSensor:
    """Local NVML card sensor for processes and memory on the DevServer host."""

    def __init__(self, comfyui_port: str = "", extra_ports: Optional[Sequence[str]] = None):
        self.configured = False
        self.why = ""
        self._handle = None
        self._comfyui_port = str(comfyui_port or "")
        self._extra_ports = tuple(str(p) for p in (extra_ports or ()) if p)
        try:
            import pynvml
            pynvml.nvmlInit()
            self._handle = pynvml.nvmlDeviceGetHandleByIndex(0)
            self.configured = True
        except Exception as e:  # noqa: BLE001
            self.why = f"{type(e).__name__}: {e}"

    def free_mb(self) -> Optional[float]:
        if not self.configured:
            return None
        try:
            import pynvml
            return pynvml.nvmlDeviceGetMemoryInfo(self._handle).free / (1024 * 1024)
        except Exception as e:  # noqa: BLE001
            self.why = f"{type(e).__name__}: {e}"
            return None

    def name(self) -> str:
        if not self.configured:
            return ""
        try:
            import pynvml
            raw = pynvml.nvmlDeviceGetName(self._handle)
            return raw.decode() if isinstance(raw, bytes) else str(raw)
        except Exception:  # noqa: BLE001
            return ""

    def read(self) -> Optional[Dict[str, Any]]:
        if not self.configured:
            return None
        try:
            import pynvml
            mem = pynvml.nvmlDeviceGetMemoryInfo(self._handle)
            procs = []
            seen_pids = set()
            for read_list in (pynvml.nvmlDeviceGetComputeRunningProcesses,
                              pynvml.nvmlDeviceGetGraphicsRunningProcesses):
                try:
                    listed = read_list(self._handle)
                except Exception:  # noqa: BLE001
                    listed = []
                for proc in listed:
                    if int(proc.pid) in seen_pids:
                        continue
                    seen_pids.add(int(proc.pid))
                    procs.append(proc)
        except Exception as e:  # noqa: BLE001
            self.why = f"{type(e).__name__}: {e}"
            return None
        me = os.getpid()
        processes = []
        foreign_mb = 0.0
        extra_ports = getattr(self, "_extra_ports", ()) or ()
        ports_to_check = [p for p in (self._comfyui_port, *extra_ports) if p]
        for proc in procs:
            pid = int(proc.pid)
            unknown = proc.usedGpuMemory is None
            vram_mb = (proc.usedGpuMemory or 0) / (1024 * 1024)
            cmdline = _proc_cmdline(pid)
            label = _label_process(pid, cmdline, me, self._comfyui_port)
            if label == "foreign" and len(ports_to_check) > 1:
                for extra_port in ports_to_check[1:]:
                    cand = _label_process(pid, cmdline, me, extra_port)
                    if cand == "comfyui":
                        label = "comfyui"
                        break
            foreign = label == "foreign"
            if foreign:
                foreign_mb += vram_mb
            processes.append({
                "pid": pid,
                "vram_mb": round(vram_mb, 1),
                "vram_unknown": unknown,
                "foreign": foreign,
                "owned": label in _CHILD_LABELS,
                "label": label,
                "cmdline": cmdline,
            })
        return {
            "total_mb": round(mem.total / (1024 * 1024), 1),
            "used_mb": round(mem.used / (1024 * 1024), 1),
            "free_mb": round(mem.free / (1024 * 1024), 1),
            "foreign_mb": round(foreign_mb, 1),
            "processes": processes,
        }


def _proc_cmdline(pid: int) -> str:
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as fh:
            return fh.read(512).replace(b"\0", b" ").decode("utf-8", "replace").strip()
    except OSError:
        return ""


def _proc_parent(pid: int) -> Optional[int]:
    try:
        with open(f"/proc/{pid}/stat", "r", encoding="utf-8", errors="replace") as fh:
            tail = fh.read().rsplit(")", 1)[1].split()
        return int(tail[1])
    except (OSError, IndexError, ValueError):
        return None


def _short_cmdline(cmdline: str) -> str:
    words = cmdline.split()
    if not words:
        return ""
    scripts = [p for p in words if p.endswith(".py")]
    if scripts:
        return "/".join(scripts[0].split("/")[-2:])
    line = os.path.basename(words[0])
    if "-m" in words[1:]:
        at = words.index("-m", 1)
        if at + 1 < len(words):
            line += " -m " + os.path.basename(words[at + 1])
    return line[:80]


def _proc_cwd(pid: int) -> str:
    try:
        return os.readlink(f"/proc/{pid}/cwd")
    except OSError:
        return ""


_CHILD_LABELS = ("child", "blender", "lora_training")


def _child_label(cmdline: str) -> str:
    words = cmdline.split()
    first = os.path.basename(words[0]) if words else ""
    if first.startswith("blender"):
        return "blender"
    if any(w.endswith("train_network.py") for w in words):
        return "lora_training"
    return "child"


def _label_process(pid: int, cmdline: str, me: int, comfyui_port: str = "") -> str:
    if pid == me:
        return "self"
    if comfyui_port and cmdline and _names_port(cmdline, comfyui_port):
        return "comfyui"
    if _proc_parent(pid) == me:
        return _child_label(cmdline)
    if "voxcpm_service" in cmdline:
        return "voxcpm"
    if os.path.basename(_proc_cwd(pid)) == "gpu_service":
        return "gpu_service"
    return "foreign"


def _names_port(cmdline: str, port: str) -> bool:
    return re.search(rf"(?<!\d){re.escape(port)}(?!\d)", cmdline) is not None


class GpuGate:
    """Multi-slot plant-wide ExecutorPool admission gate. Singleton via get_gpu_gate()."""

    def __init__(
        self,
        sensor: Optional[CardSensor] = None,
        nodes: Optional[Sequence[Any]] = None,
        pinned_version: Optional[str] = None,
        enable_health_poller: Optional[bool] = None,
    ):
        self._cv = threading.Condition()
        self._waiters: List[Lease] = []
        self._leases: Dict[str, Lease] = {}
        self._lease_slots: Dict[str, ExecutorSlot] = {}
        self._degraded = False
        self._warned_no_sensor = False
        self._blind_samples = 0
        self._overtakes_granted = 0
        self._prefetch_in_flight: Optional[str] = None
        self._prefetch_started_at = 0.0
        self._closed = False

        import config as _cfg
        self._acquire_timeout_s = float(getattr(_cfg, "GPU_ADMISSION_ACQUIRE_TIMEOUT_S", 5400.0))
        self._heartbeat_timeout_s = float(getattr(_cfg, "GPU_ADMISSION_HEARTBEAT_TIMEOUT_S", 120.0))
        self._first_beat_grace_s = float(getattr(_cfg, "GPU_ADMISSION_FIRST_BEAT_GRACE_S", 30.0))
        self._reaper_interval_s = float(getattr(_cfg, "GPU_ADMISSION_REAPER_INTERVAL_S", 5.0))
        self._max_waiters = int(getattr(_cfg, "GPU_ADMISSION_MAX_WAITERS", 150))
        self._blind_samples_to_declare = int(getattr(_cfg, "GPU_ADMISSION_BLIND_SAMPLES", 3))
        self._ema_hold_s = float(getattr(_cfg, "GPU_ADMISSION_ASSUMED_RUN_S", 90.0))
        self._forecast_buffer_share = float(getattr(_cfg, "GPU_ADMISSION_FORECAST_BUFFER_SHARE", 0.25))
        self._forecast_buffer_min_s = float(getattr(_cfg, "GPU_ADMISSION_FORECAST_BUFFER_MIN_S", 15.0))
        self._affinity_enabled = bool(getattr(_cfg, "GPU_ADMISSION_AFFINITY", True))
        self._affinity_max_overtakes = int(getattr(_cfg, "GPU_ADMISSION_MAX_OVERTAKES", 3))
        self._affinity_max_wait_s = float(getattr(_cfg, "GPU_ADMISSION_AFFINITY_MAX_WAIT_S", 300.0))
        self._prefetch_enabled = bool(getattr(_cfg, "GPU_ADMISSION_PREFETCH", False))
        self._prefetch_headroom_mb = float(getattr(_cfg, "GPU_ADMISSION_PREFETCH_HEADROOM_MB", 10240.0))
        self._prefetch_min_remaining_s = float(getattr(_cfg, "GPU_ADMISSION_PREFETCH_MIN_REMAINING_S", 45.0))
        self._post_load_reserve_s = float(getattr(_cfg, "GPU_ADMISSION_POST_LOAD_RESERVE_S", 5.0))
        self._free_wait_s = float(getattr(_cfg, "GPU_ADMISSION_FREE_WAIT_S", 30.0))
        self._comfyui_port = str(getattr(_cfg, "COMFYUI_PORT", ""))
        self._health_interval_s = float(getattr(_cfg, "GPU_POOL_HEALTH_INTERVAL_S", 5.0))
        self._inventory_ttl_s = float(getattr(_cfg, "GPU_POOL_INVENTORY_TTL_S", 15.0))

        explicit_cfg = False
        cfg_pinned = getattr(_cfg, "COMFYUI_PINNED_VERSION", "0.44.2")
        if nodes is not None:
            node_list = list(nodes)
            explicit_cfg = True
        elif hasattr(_cfg, "load_executor_nodes_with_meta"):
            node_list, cfg_pinned, explicit_cfg = _cfg.load_executor_nodes_with_meta()
        else:
            node_list = [_cfg.default_executor_node()]

        self._pinned_version = (
            str(cfg_pinned if pinned_version is None else pinned_version).strip()
        )
        self._explicit_pool = explicit_cfg
        self._slots: List[ExecutorSlot] = [
            ExecutorSlot(idx, n) for idx, n in enumerate(node_list)
        ]
        self._slots_by_id: Dict[str, ExecutorSlot] = {s.id: s for s in self._slots}

        local_ports = [s.port_str for s in self._slots if s.is_local and s.port_str]
        primary_port = self._comfyui_port or (local_ports[0] if local_ports else "")
        extra_ports = [p for p in local_ports if p != primary_port]

        self._sensor = (
            sensor if sensor is not None else CardSensor(primary_port, extra_ports=extra_ports)
        )
        if not self._sensor.configured and any(s.is_local for s in self._slots):
            logger.error(
                "[GPU-GATE] The card's memory cannot be read (NVML: %s). Admission "
                "serialises the heavy operations and cannot check the room they "
                "ask for — a DEPLOYMENT matter: nvidia-ml-py in the DevServer's "
                "venv, and a driver that answers nvidia-smi.", self._sensor.why)

        if enable_health_poller is None:
            enable_health_poller = bool(
                explicit_cfg
                or len(self._slots) > 1
                or os.environ.get("GPU_POOL_HEALTH_POLLER", "").lower() == "true"
            )
        self._health_poller_enabled = bool(enable_health_poller)

        if self._health_poller_enabled:
            try:
                self.poll_pool_once(force_inventory=True)
            except Exception as e:
                logger.debug("[GPU-GATE] Initial pool poll failed: %s", e)
            self._poller = threading.Thread(
                target=self._health_loop, name="gpu-gate-pool-health", daemon=True
            )
            self._poller.start()

        self._reaper = threading.Thread(
            target=self._reaper_loop, name="gpu-gate-reaper", daemon=True
        )
        self._reaper.start()
        logger.info(
            "[GPU-GATE] Initialized (%d slot(s): %s; acquire_timeout=%.0fs, "
            "heartbeat_timeout=%.0fs, max_waiters=%d, sensor=%s)",
            len(self._slots),
            ", ".join(f"{s.id}@{s.url}" for s in self._slots),
            self._acquire_timeout_s,
            self._heartbeat_timeout_s,
            self._max_waiters,
            "NVML" if self._sensor.configured else "none",
        )

    def close(self) -> None:
        self._closed = True
        with self._cv:
            self._cv.notify_all()

    # ---------------------------------------------------------------- compatibility properties
    @property
    def _active(self) -> Optional[Lease]:
        for s in self._slots:
            if s.active is not None:
                return s.active
        return None

    @_active.setter
    def _active(self, val: Optional[Lease]) -> None:
        if self._slots:
            self._slots[0].active = val

    @property
    def _last_key(self) -> Optional[str]:
        return self._slots[0].last_key if self._slots else None

    @_last_key.setter
    def _last_key(self, val: Optional[str]) -> None:
        if self._slots:
            self._slots[0].last_key = val

    @property
    def _reserved_key(self) -> Optional[str]:
        return self._slots[0].reserved_key if self._slots else None

    @_reserved_key.setter
    def _reserved_key(self, val: Optional[str]) -> None:
        if self._slots:
            self._slots[0].reserved_key = val

    @property
    def _reserved_until(self) -> float:
        return self._slots[0].reserved_until if self._slots else 0.0

    @_reserved_until.setter
    def _reserved_until(self, val: float) -> None:
        if self._slots:
            self._slots[0].reserved_until = float(val)

    @property
    def _last_free_ask_at(self) -> float:
        return self._slots[0].last_free_ask_at if self._slots else 0.0

    @_last_free_ask_at.setter
    def _last_free_ask_at(self, val: float) -> None:
        if self._slots:
            self._slots[0].last_free_ask_at = float(val)

    @property
    def _last_free_ask_note(self) -> str:
        return self._slots[0].last_free_ask_note if self._slots else "not asked yet"

    @_last_free_ask_note.setter
    def _last_free_ask_note(self, val: str) -> None:
        if self._slots:
            self._slots[0].last_free_ask_note = str(val)

    # ---------------------------------------------------------------- pool inspection & health
    def slots(self) -> List[ExecutorSlot]:
        return list(self._slots)

    def get_slot(self, node_id: str) -> Optional[ExecutorSlot]:
        return self._slots_by_id.get(node_id)

    def get_node_config(self, node_id: str) -> Optional[Any]:
        slot = self._slots_by_id.get(node_id)
        return slot.node if slot is not None else None

    def healthy_nodes(self) -> List[Any]:
        with self._cv:
            return [
                s.node for s in self._slots
                if s.healthy and self._slot_version_ok(s)
            ]

    def healthy_inventories(self, refresh_if_stale: bool = False) -> Dict[str, Dict[str, Any]]:
        """Return `{node_id: inventory_dict}` across healthy version-valid nodes."""
        now = time.time()
        need_poll = False
        with self._cv:
            for s in self._slots:
                if refresh_if_stale and (
                    s.inventory is None or (now - s.last_inventory_at) >= self._inventory_ttl_s
                ):
                    need_poll = True
                    break
        if need_poll:
            try:
                self.poll_pool_once(force_inventory=False)
            except Exception as e:
                logger.debug("[GPU-GATE] On-demand inventory poll failed: %s", e)
        with self._cv:
            return {
                s.id: dict(s.inventory)
                for s in self._slots
                if s.healthy and self._slot_version_ok(s) and s.inventory is not None
            }

    def select_healthy_node(
        self,
        *,
        model_id: Optional[str] = None,
        encoder: Optional[str] = None,
    ) -> Optional[Tuple[str, str, Dict[str, str]]]:
        """Pick `(node_id, node_url, worker_headers)` for an off-queue read
        (tokenizers, token-count, object_info), preferring `local-0` among
        healthy nodes that carry the requested snapshot/encoder."""
        encoder_files = {
            "clip_l": ("clip_l.safetensors",),
            "clip_g": ("clip_g.safetensors",),
            "t5": ("t5xxl_fp16.safetensors", "t5xxl_enconly.safetensors"),
        }.get((encoder or "").strip(), ())
        with self._cv:
            healthy = [
                s for s in self._slots if s.healthy and self._slot_version_ok(s)
            ]
            if not healthy:
                return None
            healthy.sort(
                key=lambda s: (
                    0 if s.id == "local-0" else 1,
                    0 if s.is_local else 1,
                    s.index,
                )
            )
            if model_id:
                matching = [
                    s for s in healthy
                    if s.inventory is not None and s.inventory_contains_weight(model_id)
                ]
                if matching:
                    chosen = matching[0]
                    return chosen.id, chosen.url, _worker_headers(chosen.worker_token())
            if encoder_files:
                matching = [
                    s for s in healthy
                    if s.inventory is not None
                    and any(s.inventory_contains_weight(ef) for ef in encoder_files)
                ]
                if matching:
                    chosen = matching[0]
                    return chosen.id, matching[0].url, _worker_headers(chosen.worker_token())
            chosen = healthy[0]
            return chosen.id, chosen.url, _worker_headers(chosen.worker_token())

    def has_polled_pool(self) -> bool:
        """True once at least one slot has been probed or populated with inventory."""
        slots = getattr(self, "_slots", None) or ()
        return any(
            s.last_health_at > 0 or s.inventory is not None
            for s in slots
        )

    def pool_has_llm(
        self, dir_name: str, required_comfy_file: Optional[str] = None
    ) -> Optional[bool]:
        """Return True/False when the pool carries worker inventory truth, or None
        when no worker inventory has been observed yet on an implicit single-node
        setup (so offline CLI/unit-test callers fall back to local disk)."""
        slots = getattr(self, "_slots", None) or ()
        if not slots:
            return None
        with self._cv:
            any_polled = any(s.last_health_at > 0 or s.inventory is not None for s in slots)
            any_inv_ever = any(s.inventory is not None for s in slots)
            explicit = bool(getattr(self, "_explicit_pool", False))
            if not any_polled or (not explicit and not any_inv_ever):
                return None
            healthy_slots = [
                s for s in slots if s.healthy and self._slot_version_ok(s)
            ]
            if not healthy_slots:
                return False
            # If healthy slots exist but none has reported an inventory endpoint
            # (e.g. a bare /system_stats mock), let local disk decide unless explicit multi-node
            inv_slots = [s for s in healthy_slots if s.inventory is not None]
            if not inv_slots:
                return None
            needs_nvfp4 = bool(
                required_comfy_file
                and any(t in required_comfy_file.lower() for t in ("nvfp4", "_fp4", "-fp4"))
            )
            if not needs_nvfp4:
                try:
                    from my_app.services import local_llm_weights
                    alias = local_llm_weights.alias_of_dir(dir_name)
                    row = (local_llm_weights.entry(alias) if alias else None) or {}
                    cw = row.get("comfy_weights") or {}
                    if cw.get("required") is True and str(cw.get("default") or "").lower() == "nvfp4":
                        needs_nvfp4 = True
                except Exception:
                    pass
            for s in inv_slots:
                if needs_nvfp4 and s.compute_cap and s.compute_cap != "sm_120":
                    continue
                inv = s.inventory or {}
                llm_dirs = set(inv.get("llm") or ())
                if dir_name not in llm_dirs:
                    continue
                if required_comfy_file:
                    te = set(inv.get("text_encoders") or ()) | set(inv.get("clips") or ())
                    if required_comfy_file not in te and not s.inventory_contains_weight(required_comfy_file):
                        continue
                return True
            return False

    def pool_has_media(self, station: str, dir_name: str) -> Optional[bool]:
        """Return True/False from healthy worker inventories, or None before any
        worker inventory has been loaded."""
        slots = getattr(self, "_slots", None) or ()
        if not slots:
            return None
        with self._cv:
            any_polled = any(s.last_health_at > 0 or s.inventory is not None for s in slots)
            any_inv_ever = any(s.inventory is not None for s in slots)
            explicit = bool(getattr(self, "_explicit_pool", False))
            if not any_polled or (not explicit and not any_inv_ever):
                return None
            healthy_slots = [
                s for s in slots if s.healthy and self._slot_version_ok(s)
            ]
            if not healthy_slots:
                return False
            inv_slots = [s for s in healthy_slots if s.inventory is not None]
            if not inv_slots:
                return None
            pair = f"{station}:{dir_name}"
            for s in inv_slots:
                if pair in s._station_index or pair.lower() in s._station_index:
                    return True
                st_map = (s.inventory or {}).get("stations") or {}
                st_info = st_map.get(station) if isinstance(st_map, dict) else None
                if (
                    isinstance(st_info, dict)
                    and st_info.get("library")
                    and dir_name in (st_info.get("installed") or ())
                ):
                    return True
            return False

    def pool_stations_union(self) -> Tuple[bool, Optional[Dict[str, dict]]]:
        """Return `(authoritative, merged_stations)`:
        - `(False, None)` if the pool has not been polled with station inventories yet
        - `(True, None)` if the pool was polled and ZERO healthy nodes exist
        - `(True, merged)` when >=1 healthy node carries `stations` in its inventory."""
        slots = getattr(self, "_slots", None) or ()
        if not slots:
            return False, None
        with self._cv:
            any_polled = any(s.last_health_at > 0 or s.inventory is not None for s in slots)
            if not any_polled:
                return False, None
            healthy_slots = [
                s for s in slots if s.healthy and self._slot_version_ok(s)
            ]
            if not healthy_slots:
                return True, None
            with_stations = [
                s for s in healthy_slots
                if isinstance((s.inventory or {}).get("stations"), dict)
            ]
            if not with_stations:
                return False, None
            merged: Dict[str, dict] = {}
            for s in with_stations:
                for st_name, info in ((s.inventory or {}).get("stations") or {}).items():
                    if not isinstance(info, dict):
                        continue
                    cur = merged.setdefault(
                        st_name,
                        {"library": False, "installed": [], "error": info.get("error", "")},
                    )
                    if info.get("library"):
                        cur["library"] = True
                        cur["error"] = ""
                        existing = set(cur["installed"])
                        for folder in info.get("installed") or []:
                            if str(folder) not in existing:
                                cur["installed"].append(str(folder))
                                existing.add(str(folder))
                    elif not cur["library"] and info.get("error") and not cur.get("error"):
                        cur["error"] = info.get("error", "")
            return True, merged

    def mark_node_unhealthy(self, node_id: str, reason: str = "") -> None:
        """Exclude `node_id` from dispatch immediately until health check recovers."""
        with self._cv:
            slot = self._slots_by_id.get(node_id)
            if slot is None:
                return
            was_healthy = slot.healthy
            slot.healthy = False
            slot.last_health_at = max(slot.last_health_at, time.time())
            slot.health_error = reason or "transport failure"
            slot.last_key = None
            slot.reserved_key = None
            self._cv.notify_all()
        if was_healthy:
            logger.warning("[GPU-GATE] Marked node %s unhealthy: %s", node_id, reason)
            _notify_availability_changed()

    def _slot_version_ok(self, slot: ExecutorSlot) -> bool:
        if not self._pinned_version or not slot.comfyui_version:
            return True
        return slot.comfyui_version == self._pinned_version

    def _probe_one_slot(self, slot: ExecutorSlot, force_inventory: bool = False) -> Tuple[bool, str, Optional[Dict[str, Any]], Optional[float], Optional[float]]:
        import requests
        headers = _worker_headers(slot.worker_token())
        stats_url = f"{slot.url}/system_stats"
        try:
            resp = requests.get(stats_url, headers=headers, timeout=(2.5, 4.0))
        except Exception as e:  # noqa: BLE001
            return False, f"{type(e).__name__}: {e}", None, None, None
        if resp.status_code != 200:
            return False, f"HTTP {resp.status_code} on /system_stats", None, None, None

        free_mb = None
        total_mb = None
        try:
            sdata = resp.json()
            devs = (sdata or {}).get("devices") or []
            if devs and isinstance(devs[0], dict):
                vt = devs[0].get("vram_total")
                vf = devs[0].get("vram_free")
                if isinstance(vt, (int, float)) and vt > 0:
                    total_mb = round(float(vt) / (1024 * 1024), 1)
                if isinstance(vf, (int, float)) and vf >= 0:
                    free_mb = round(float(vf) / (1024 * 1024), 1)
        except Exception:
            pass

        now = time.time()
        need_inv = (
            force_inventory
            or not slot.healthy
            or slot.inventory is None
            or (now - slot.last_inventory_at) >= self._inventory_ttl_s
        )
        inv_data = None
        if need_inv:
            inv_url = f"{slot.url}/ai4artsed/inventory"
            try:
                iresp = requests.get(inv_url, headers=headers, timeout=(2.5, 6.0))
                if iresp.status_code == 200:
                    parsed = iresp.json()
                    if isinstance(parsed, dict):
                        inv_data = parsed
                elif iresp.status_code == 401:
                    return False, "HTTP 401 unauthorized on /ai4artsed/inventory", None, None, None
            except Exception as e:  # noqa: BLE001
                logger.debug("[GPU-GATE] Inventory fetch skipped on %s: %s", slot.id, e)

        return True, "", inv_data, free_mb, total_mb

    def poll_pool_once(self, force_inventory: bool = False) -> None:
        """Probe `/system_stats` (and `/ai4artsed/inventory` when due) across all slots."""
        slots = list(self._slots)
        if not slots:
            return
        if len(slots) == 1:
            results = [self._probe_one_slot(slots[0], force_inventory=force_inventory)]
        else:
            with ThreadPoolExecutor(max_workers=min(len(slots), 8)) as pool:
                results = list(
                    pool.map(lambda s: self._probe_one_slot(s, force_inventory=force_inventory), slots)
                )

        changed = False
        now = time.time()
        with self._cv:
            for slot, (ok, err, inv, free_mb, total_mb) in zip(slots, results):
                prev_healthy = slot.healthy
                prev_inv = slot.inventory is not None
                slot.last_health_at = now
                slot.healthy = ok
                slot.health_error = "" if ok else err
                if not ok:
                    slot.last_key = None
                if free_mb is not None:
                    slot.live_vram_free_mb = free_mb
                if total_mb is not None:
                    slot.live_vram_total_mb = total_mb
                if inv is not None:
                    slot.set_inventory(inv, now=now)
                if prev_healthy != ok or (inv is not None and not prev_inv) or inv is not None:
                    changed = True
            if changed:
                self._cv.notify_all()
        if changed:
            _notify_availability_changed()

    def _health_loop(self) -> None:
        while not self._closed:
            time.sleep(self._health_interval_s)
            if self._closed:
                break
            try:
                self.poll_pool_once(force_inventory=False)
            except Exception as e:
                logger.error("[GPU-GATE] Pool health loop error: %s", e)

    # ---------------------------------------------------------------- leases
    def acquire(
        self,
        kind: str,
        model_id: str,
        required_mb: float,
        priority: int = 2,
        label: str = "",
        workload: str = "",
        timeout_s: Optional[float] = None,
        holder: str = "",
        *,
        required_weights: Optional[Sequence[str]] = None,
        required_loras: Optional[Sequence[str]] = None,
        preferred_node_id: Optional[str] = None,
        exclude_node_ids: Optional[Sequence[str]] = None,
        requires_nvfp4: Optional[bool] = None,
    ) -> SlotLease:
        """Acquire an executor slot and return a `SlotLease(str)` carrying
        `.token`, `.node_id`, `.node_url`, `.is_local`, and `.worker_token`."""
        req_w_list = [str(x) for x in (required_weights or ()) if x]
        comfy_llm_file: Optional[str] = None
        llm_default_fmt: str = ""
        if model_id:
            try:
                from my_app.services import local_llm_weights
                comfy_llm_file = local_llm_weights.required_comfy_file(model_id)
                row = local_llm_weights.entry(model_id) or {}
                cw = row.get("comfy_weights") or {}
                if cw.get("required") is True:
                    llm_default_fmt = str(cw.get("default") or "").lower()
            except Exception:
                pass
        if comfy_llm_file and any(
            s.inventory is not None and s.inventory_contains_weight(comfy_llm_file)
            for s in self._slots
        ):
            if comfy_llm_file not in req_w_list:
                req_w_list.append(comfy_llm_file)
        req_w = tuple(req_w_list)
        req_l = tuple(str(x) for x in (required_loras or ()) if x)
        excl = tuple(str(x) for x in (exclude_node_ids or ()) if x)
        if requires_nvfp4 is None:
            expanded = set(_norm_weight_keys(model_id or ""))
            if comfy_llm_file:
                expanded.add(comfy_llm_file.lower())
            if llm_default_fmt:
                expanded.add(llm_default_fmt)
            for w in req_w:
                expanded |= _norm_weight_keys(w)
            joined = " ".join(expanded).lower()
            nvfp4 = ("nvfp4" in joined) or ("_fp4" in joined) or ("-fp4" in joined)
        else:
            nvfp4 = bool(requires_nvfp4)

        lease = Lease(
            kind=kind,
            model_id=model_id,
            required_mb=float(required_mb),
            priority=int(priority),
            source="remote",
            label=label,
            workload=workload,
            holder=holder,
            required_weights=req_w,
            required_loras=req_l,
            preferred_node_id=preferred_node_id,
            exclude_node_ids=excl,
            requires_nvfp4=nvfp4,
            estimated_vram_mb=(
                float(required_mb)
                if float(required_mb) > 0
                else estimate_workload_vram_mb(model_id=model_id, workload=workload)
            ),
        )
        slot = self._wait_for_slot(lease, timeout_s)
        with self._cv:
            self._leases[lease.token] = lease
            self._lease_slots[lease.token] = slot
        try:
            self._admit(lease, slot)
        except BaseException:
            lease.failed = True
            lease.refused = True
            self._release_active(lease, slot)
            raise
        with self._cv:
            lease.last_heartbeat = time.time()
            lease.granted_at = lease.last_heartbeat
        handle = SlotLease(
            lease.token,
            node_id=slot.id,
            node_url=slot.url,
            is_local=slot.is_local,
            worker_token=slot.worker_token(),
        )
        logger.info(
            "[GPU-GATE] Lease acquired: %s (%s/%s on %s)",
            lease.id, kind, model_id, slot.id,
        )
        return handle

    def lease_info(self, token: str) -> Optional[Dict[str, Any]]:
        with self._cv:
            lease = self._leases.get(str(token))
            slot = self._lease_slots.get(str(token))
            if lease is None or slot is None:
                return None
            return {
                "token": lease.token,
                "id": lease.id,
                "node_id": slot.id,
                "node_url": slot.url,
                "is_local": slot.is_local,
            }

    def heartbeat(self, token: str) -> bool:
        with self._cv:
            lease = self._leases.get(str(token))
            if lease is None:
                return False
            lease.last_heartbeat = time.time()
            lease.beats += 1
            return True

    def release(self, token: str, failed: bool = False) -> bool:
        with self._cv:
            tok = str(token)
            lease = self._leases.pop(tok, None)
            slot = self._lease_slots.pop(tok, None)
            if lease is None:
                return False
            if failed:
                lease.failed = True
            if slot is not None and slot.active is lease:
                self._note_hold(lease, slot)
                slot.active = None
            else:
                for s in self._slots:
                    if s.active is lease:
                        self._note_hold(lease, s)
                        s.active = None
                        break
            self._cv.notify_all()
        logger.info("[GPU-GATE] Lease released: %s (slot %s)", lease.id, lease.node_id)
        return True

    # ---------------------------------------------------------------- eligibility & dispatch
    def _any_slot_knows_model(self, model_id: str) -> bool:
        if not model_id or model_id in ("comfyui", "lora", "unknown", "research", "voxcpm", "blender"):
            return False
        return any(
            s.inventory is not None and s.inventory_contains_weight(model_id)
            for s in self._slots
        )

    def _max_pool_total_mb(self) -> float:
        best = 0.0
        for s in self._slots:
            t_mb = s.effective_total_mb()
            if t_mb is not None and t_mb > best:
                best = t_mb
        return best

    def _slot_eligibility(
        self,
        slot: ExecutorSlot,
        lease: Lease,
        any_knows_model: bool,
        max_pool_total_mb: Optional[float] = None,
    ) -> Tuple[bool, str]:
        if slot.id in lease.exclude_node_ids:
            return False, "excluded_for_retry"
        if not slot.healthy:
            return False, slot.health_error or "node_unhealthy"
        if not self._slot_version_ok(slot):
            return (
                False,
                f"comfyui_version {slot.comfyui_version!r} != pinned {self._pinned_version!r}",
            )
        if lease.requires_nvfp4 and slot.compute_cap and slot.compute_cap != "sm_120":
            return False, f"requires_nvfp4 (node compute_cap={slot.compute_cap!r})"
        if slot.inventory is not None:
            for w in lease.required_weights:
                if not slot.inventory_contains_weight(w):
                    return False, f"missing_weight:{w}"
            for lr in lease.required_loras:
                if not slot.inventory_contains_lora(lr):
                    return False, f"missing_lora:{lr}"
            if any_knows_model and not slot.inventory_contains_weight(lease.model_id):
                return False, f"missing_model:{lease.model_id}"
        if lease.required_mb > 0:
            total_mb = slot.effective_total_mb()
            if total_mb is not None and total_mb > 0 and lease.required_mb > total_mb:
                return False, f"insufficient_total_vram:{total_mb:.0f}MB<{lease.required_mb:.0f}MB"
        elif lease.estimated_vram_mb > 0 and slot.vram_budget_mb is not None:
            total_mb = slot.effective_total_mb()
            pool_max = self._max_pool_total_mb() if max_pool_total_mb is None else max_pool_total_mb
            if (
                total_mb is not None
                and total_mb > 0
                and lease.estimated_vram_mb > total_mb
                and pool_max > total_mb
            ):
                return (
                    False,
                    f"exceeds_vram_budget:{total_mb:.0f}MB<{lease.estimated_vram_mb:.0f}MB",
                )
        return True, ""

    def _eligible_slots_locked(self, lease: Lease) -> Tuple[List[ExecutorSlot], List[str]]:
        any_knows = self._any_slot_knows_model(lease.model_id)
        max_pool_total_mb = 0.0
        for s in self._slots:
            t_mb = s.effective_total_mb()
            if t_mb is not None and t_mb > max_pool_total_mb:
                max_pool_total_mb = t_mb
        eligible: List[ExecutorSlot] = []
        reasons: List[str] = []
        for s in self._slots:
            ok, why = self._slot_eligibility(
                s, lease, any_knows, max_pool_total_mb=max_pool_total_mb
            )
            if ok:
                eligible.append(s)
            else:
                reasons.append(f"{s.id}: {why}")
        return eligible, reasons

    def _slot_reserved_for_someone_else(
        self, slot: ExecutorSlot, lease: Lease, now: float
    ) -> bool:
        if slot.reserved_key is None or now >= slot.reserved_until:
            return False
        if not self._affinity_enabled:
            return False
        if lease.affinity_key == slot.reserved_key:
            return False
        if (now - lease.created_at) >= self._affinity_max_wait_s:
            return False
        if lease.overtaken >= self._affinity_max_overtakes:
            return False
        return True

    def _reserved_for_someone_else(self, lease: Lease) -> bool:
        now = time.time()
        return bool(self._slots) and self._slot_reserved_for_someone_else(
            self._slots[0], lease, now
        )

    def _slot_rank_for_lease(
        self, slot: ExecutorSlot, lease: Lease, now: float
    ) -> Tuple[int, int, int, int, Tuple[int, int], float, int]:
        preferred = 1 if (lease.preferred_node_id and slot.id == lease.preferred_node_id) else 0
        reserved_for_me = (
            1
            if (
                self._affinity_enabled
                and slot.reserved_key is not None
                and now < slot.reserved_until
                and slot.reserved_key == lease.affinity_key
            )
            else 0
        )
        warm = 1 if (self._affinity_enabled and slot.has_resident(lease.affinity_key)) else 0
        free_mb = slot.effective_free_mb()
        fits_now = (
            1
            if (lease.required_mb <= 0 or free_mb is None or free_mb >= lease.required_mb)
            else 0
        )
        cap_rank = slot.compute_cap_rank
        return (
            preferred,
            reserved_for_me,
            warm,
            fits_now,
            cap_rank,
            float(free_mb or 0.0),
            -slot.index,
        )

    def _best_free_slot_locked(
        self, lease: Lease, free_slots: Iterable[ExecutorSlot], now: float
    ) -> Optional[ExecutorSlot]:
        any_knows = self._any_slot_knows_model(lease.model_id)
        pool_max = self._max_pool_total_mb()
        candidates = []
        for s in free_slots:
            if s.active is not None:
                continue
            ok, _why = self._slot_eligibility(s, lease, any_knows, max_pool_total_mb=pool_max)
            if not ok:
                continue
            if self._slot_reserved_for_someone_else(s, lease, now):
                continue
            candidates.append(s)
        if not candidates:
            return None
        return max(candidates, key=lambda s: self._slot_rank_for_lease(s, lease, now))

    def _compute_assignments_locked(self, now: float) -> Dict[str, ExecutorSlot]:
        """Deterministically pair currently-free healthy slots with waiting leases."""
        free_slots = [
            s for s in self._slots
            if s.active is None and s.healthy and self._slot_version_ok(s)
        ]
        if not free_slots or not self._waiters:
            return {}

        remaining_slots = list(free_slots)
        remaining_waiters = list(self._waiters)
        assigned: Dict[str, ExecutorSlot] = {}

        # 1. Starvation bounds first, strictly in arrival order.
        for w in list(remaining_waiters):
            if not remaining_slots:
                break
            starved = (
                (now - w.created_at) >= self._affinity_max_wait_s
                or w.overtaken >= self._affinity_max_overtakes
            )
            if not starved:
                continue
            slot = self._best_free_slot_locked(w, remaining_slots, now)
            if slot is not None:
                assigned[w.token] = slot
                remaining_slots.remove(slot)
                remaining_waiters.remove(w)

        # 2. Post-load reservation matches.
        if self._affinity_enabled and remaining_slots and remaining_waiters:
            for s in list(remaining_slots):
                if s.reserved_key is None or now >= s.reserved_until:
                    continue
                for w in list(remaining_waiters):
                    if w.affinity_key != s.reserved_key:
                        continue
                    if self._best_free_slot_locked(w, [s], now) is not None:
                        assigned[w.token] = s
                        remaining_slots.remove(s)
                        remaining_waiters.remove(w)
                        break

        # 3. Warm-affinity matches: if the head waiter isn't warm on any free slot
        #    or a later waiter matches a free slot's resident model, pair warm runs first.
        if self._affinity_enabled and remaining_slots and remaining_waiters:
            for w in list(remaining_waiters):
                if not remaining_slots:
                    break
                warm_slots = [
                    s for s in remaining_slots
                    if s.has_resident(w.affinity_key)
                    and self._best_free_slot_locked(w, [s], now) is not None
                ]
                if warm_slots:
                    best_warm = max(
                        warm_slots, key=lambda s: self._slot_rank_for_lease(s, w, now)
                    )
                    assigned[w.token] = best_warm
                    remaining_slots.remove(best_warm)
                    remaining_waiters.remove(w)

        # 4. Remaining free slots go to the earliest eligible waiters in FIFO order,
        #    picking each waiter's highest-ranked slot (compute_cap, VRAM, index).
        for w in list(remaining_waiters):
            if not remaining_slots:
                break
            slot = self._best_free_slot_locked(w, remaining_slots, now)
            if slot is not None:
                assigned[w.token] = slot
                remaining_slots.remove(slot)
                remaining_waiters.remove(w)

        return assigned

    # ---------------------------------------------------------------- internals
    def _note_hold(self, lease: Lease, slot: Optional[ExecutorSlot] = None) -> None:
        target_slot = slot or (self._slots[0] if self._slots else None)
        if not lease.admitted_at or lease.refused:
            return
        held = time.time() - lease.admitted_at
        if held <= 0:
            return
        if not lease.failed:
            self._ema_hold_s = max(10.0, min(900.0, 0.7 * self._ema_hold_s + 0.3 * held))
        if target_slot is not None:
            target_slot.last_key = (
                None if (lease.failed and not lease.was_resident) else lease.affinity_key
            )
            if (
                lease.kind.endswith("-load")
                and not lease.failed
                and self._load_is_claimable(lease)
            ):
                target_slot.reserved_key = lease.affinity_key
                target_slot.reserved_until = time.time() + self._post_load_reserve_s
        try:
            from my_app.services.gpu_model_stats import get_model_stats
            stats = get_model_stats()
            if not lease.failed:
                stats.record_hold(lease.stats_kind, lease.stats_key, held,
                                  model_id=lease.weights_id)
            top = max(lease.max_free_mb, lease.free_at_admit_mb)
            if top > 0 and lease.min_free_mb > 0 and not lease.failed:
                used = top - lease.min_free_mb
                if used > 0:
                    stats.record_footprint(lease.kind, lease.model_id, used)
        except Exception as e:
            logger.debug("[GPU-GATE] Could not record model statistics: %s", e)

    _RUN_KINDS_WITHOUT_A_SLOT = frozenset({"llm"})

    def _load_is_claimable(self, lease: Lease) -> bool:
        run_kind = lease.kind[:-len("-load")]
        return run_kind not in self._RUN_KINDS_WITHOUT_A_SLOT

    def _pick_next_locked(self) -> Optional[Lease]:
        return self._pick_from(self._waiters, self._last_key, time.time())

    def _check_pool_can_serve_locked(self, lease: Lease) -> List[ExecutorSlot]:
        eligible, reasons = self._eligible_slots_locked(lease)
        if not eligible:
            healthy_any = any(s.healthy and self._slot_version_ok(s) for s in self._slots)
            detail = "; ".join(reasons) if reasons else "no executor slots configured"
            if not healthy_any:
                raise GpuBusy(
                    f"GPU pool unavailable: no healthy executor node ({detail})",
                    reason="no_healthy_node",
                )
            raise GpuBusy(
                f"requested model or weight is not available on any healthy executor node ({detail})",
                reason="model_unavailable",
            )

        # LONG_HOLD_KINDS occupies strictly its assigned slot. Only when EVERY
        # eligible slot in the pool is held by a long-hold operation must a
        # non-long-hold caller be turned away immediately.
        if lease.kind not in LONG_HOLD_KINDS and all(
            s.active is not None and s.active.kind in LONG_HOLD_KINDS
            for s in eligible
        ):
            holder_kind = eligible[0].active.kind  # type: ignore[union-attr]
            raise GpuBusy(
                "device busy: %s is running and will hold the card for a while yet"
                % LONG_HOLD_NAMES.get(holder_kind, "a long operation"),
                reason="long_hold",
                holder_kind=holder_kind,
            )
        return eligible

    def _wait_for_slot(self, lease: Lease, timeout_s: Optional[float] = None) -> ExecutorSlot:
        budget = self._acquire_timeout_s if timeout_s is None else float(timeout_s)
        deadline = time.time() + budget
        with self._cv:
            self._check_pool_can_serve_locked(lease)
            if len(self._waiters) >= self._max_waiters:
                raise GpuBusy(
                    "device busy: %d operations already waiting for the GPU" % len(self._waiters),
                    reason="queue_full",
                    waiting=len(self._waiters),
                )
            self._waiters.append(lease)
            chosen_slot: Optional[ExecutorSlot] = None
            assigned_snapshot: Dict[str, ExecutorSlot] = {}
            try:
                while True:
                    self._check_pool_can_serve_locked(lease)
                    now = time.time()
                    assigned_snapshot = self._compute_assignments_locked(now)
                    chosen_slot = assigned_snapshot.get(lease.token)
                    if chosen_slot is not None:
                        break
                    remaining = deadline - now
                    if remaining <= 0:
                        raise GpuBusy(
                            "device busy: waited %.0fs for the GPU" % budget,
                            reason="wait_timeout",
                        )
                    self._cv.wait(timeout=min(remaining, 1.0))
            except BaseException:
                if lease in self._waiters:
                    self._waiters.remove(lease)
                self._cv.notify_all()
                raise

            idx = self._waiters.index(lease)
            if idx > 0:
                passed = [
                    w for w in self._waiters[:idx]
                    if w.token not in assigned_snapshot
                ]
                if passed:
                    for w in passed:
                        w.overtaken += 1
                    self._overtakes_granted += 1
                    _now = time.time()
                    if (_now - lease.created_at) >= self._affinity_max_wait_s:
                        why = "it has waited past the fairness limit"
                    elif lease.overtaken >= self._affinity_max_overtakes:
                        why = "it has been passed as often as it may be"
                    elif (
                        chosen_slot.reserved_key is not None
                        and lease.affinity_key == chosen_slot.reserved_key
                    ):
                        why = "its model was just loaded for it"
                    else:
                        why = "its model is already loaded or fits an idle slot"
                    logger.info(
                        "[GPU-GATE] %s/%s goes ahead of %d waiting on %s — %s "
                        "(they have been passed %s times so far, limit %d)",
                        lease.kind,
                        lease.model_id,
                        len(passed),
                        chosen_slot.id,
                        why,
                        [w.overtaken for w in passed],
                        self._affinity_max_overtakes,
                    )

            self._waiters.remove(lease)
            if chosen_slot.reserved_key is not None and lease.affinity_key == chosen_slot.reserved_key:
                chosen_slot.reserved_key = None
            chosen_slot.active = lease
            lease.node_id = chosen_slot.id
            lease.node_url = chosen_slot.url
            lease.was_resident = chosen_slot.has_resident(lease.affinity_key)
            lease.admitted_at = time.time()
            lease.last_heartbeat = lease.admitted_at
            if len(assigned_snapshot) > 1:
                self._cv.notify_all()
            return chosen_slot

    def _read_slot_free_mb(self, slot: ExecutorSlot) -> Tuple[Optional[float], bool]:
        """Return `(free_mb, used_local_nvml)` for `slot`."""
        use_nvml = slot.is_local and slot.vram_budget_mb is None
        if use_nvml:
            return self._sensor.free_mb(), True

        card = read_comfyui_card_url(slot.url, worker_token=slot.worker_token(), timeout=(3, 5))
        if card.get("reachable") and card.get("free_mb") is not None:
            val = float(card["free_mb"])
            with self._cv:
                slot.live_vram_free_mb = val
                if card.get("total_mb") is not None:
                    slot.live_vram_total_mb = float(card["total_mb"])
            return val, False
        if slot.live_vram_free_mb is not None:
            return slot.live_vram_free_mb, False
        if slot.is_local and self._sensor.configured:
            raw = self._sensor.free_mb()
            if raw is not None and slot.vram_budget_mb is not None:
                return min(raw, slot.vram_budget_mb), False
            return raw, True
        return None, False

    def _admit(self, lease: Lease, slot: ExecutorSlot) -> None:
        free, used_nvml = self._read_slot_free_mb(slot)
        if used_nvml:
            if free is not None:
                if self._degraded:
                    logger.info("[GPU-GATE] VRAM sensor is answering again — degraded state cleared")
                self._blind_samples = 0
                self._degraded = False
            elif not self._sensor.configured:
                if not self._warned_no_sensor:
                    self._warned_no_sensor = True
                    logger.error(
                        "[GPU-GATE] NVML not configured (%s): admission serialises "
                        "the heavy operations and cannot see the card's memory. "
                        "DEPLOYMENT issue — install nvidia-ml-py in the DevServer's "
                        "venv. Heavy ops proceed WITHOUT a memory guarantee until "
                        "that is fixed.", self._sensor.why)
            else:
                self._blind_samples += 1
                if self._blind_samples < self._blind_samples_to_declare:
                    logger.warning(
                        "[GPU-GATE] VRAM sensor missed a reading (%d/%d) admitting %s",
                        self._blind_samples, self._blind_samples_to_declare, lease.kind,
                    )
                else:
                    self._degraded = True
                    raise GpuBusy(
                        "GPU not reachable: the VRAM sensor is not answering (%s), so no "
                        "heavy operation can run. Check the driver / nvidia-smi."
                        % (self._sensor.why or "no reading"),
                        reason="sensor_lost",
                    )

        deadline = time.time() + 120.0
        while True:
            with self._cv:
                pf = self._prefetch_in_flight
                if not pf or pf == lease.affinity_key:
                    break
            if time.time() > deadline:
                logger.warning(
                    "[GPU-GATE] Warm-up of %s has not finished in 120s — "
                    "admitting %s anyway rather than holding the queue",
                    pf, lease.model_id,
                )
                break
            logger.info("[GPU-GATE] %s waits for the warm-up of %s to finish", lease.model_id, pf)
            with self._cv:
                lease.last_heartbeat = time.time()
            time.sleep(1.0)

        if free is not None and free > 0:
            lease.free_at_admit_mb = free
            lease.min_free_mb = free
            lease.max_free_mb = free

        if lease.required_mb <= 0:
            logger.info(
                "[GPU-GATE] Admitted %s/%s on %s (serialize only, lease %s)",
                lease.kind, lease.model_id, slot.id, lease.id,
            )
            return
        if free is None:
            logger.warning(
                "[GPU-GATE] Admitted %s/%s on %s asking for %.0fMB WITHOUT a memory "
                "check — the sensor is not configured (lease %s)",
                lease.kind, lease.model_id, slot.id, lease.required_mb, lease.id,
            )
            return

        note = "the card holds enough"
        if free < lease.required_mb:
            asked, note = self._ask_comfyui_to_free(lease, free, slot=slot)
            if asked:
                asked_at = time.time()
                free = self._wait_for_room(lease.required_mb, free, lease, slot=slot)
                if free < lease.required_mb:
                    note = (
                        "ComfyUI was asked to unload its models and %.0fs later "
                        "the room was still short" % (time.time() - asked_at)
                    )
        if free < lease.required_mb:
            raise GpuBusy(
                "device busy: %s cannot get %.0fMB — %.0fMB free; %s"
                % (lease.kind, lease.required_mb, free, note),
                free_mb=free,
                required_mb=lease.required_mb,
                reason="no_memory",
            )
        logger.info(
            "[GPU-GATE] Admitted %s/%s on %s (need %.0fMB, free %.0fMB, lease %s)",
            lease.kind, lease.model_id, slot.id, lease.required_mb, free, lease.id,
        )

    def _ask_comfyui_to_free(
        self, lease: Lease, free: float, slot: Optional[ExecutorSlot] = None
    ) -> Tuple[bool, str]:
        target_slot = slot or self._slots[0]
        now = time.time()
        since = now - target_slot.last_free_ask_at
        if since < _FREE_ASK_MIN_GAP_S:
            note = (
                "ComfyUI was asked to unload %.0fs ago and is not asked again "
                "within %.0fs" % (since, _FREE_ASK_MIN_GAP_S)
            )
            target_slot.last_free_ask_note = note
            return False, note

        if target_slot.is_local and len(self._slots) == 1 and not self._comfyui_port:
            note = "ComfyUI's port is not configured, so it cannot be asked to unload"
            target_slot.last_free_ask_note = note
            return False, note

        if target_slot.is_local and target_slot.vram_budget_mb is None:
            reading = self._sensor.read()
            if reading is not None:
                comfy_mb = sum(
                    p["vram_mb"] for p in reading["processes"] if p["label"] == "comfyui"
                )
                others = [
                    "%s (%.0fMB)" % (p["label"], p["vram_mb"])
                    for p in reading["processes"]
                    if p["label"] not in ("self", "comfyui") and p["vram_mb"] > 0
                ]
                if comfy_mb > 0 and free + comfy_mb < lease.required_mb:
                    note = (
                        "ComfyUI holds %.0fMB and freeing all of it would still leave %.0fMB "
                        "short; the rest of the card is held by %s, and only those processes "
                        "free what they hold"
                        % (
                            comfy_mb,
                            lease.required_mb - free - comfy_mb,
                            ", ".join(others) or "processes the driver could not attribute",
                        )
                    )
                    target_slot.last_free_ask_note = note
                    return False, note

        target_slot.last_free_ask_at = now
        with self._cv:
            lease.last_heartbeat = now

        # Preserve exact URL for single-machine default if COMFYUI_PORT was monkeypatched.
        if (
            len(self._slots) == 1
            and not self._explicit_pool
            and target_slot.is_local
            and self._comfyui_port
        ):
            url = f"http://127.0.0.1:{self._comfyui_port}/free"
        else:
            url = f"{target_slot.url}/free"

        logger.info(
            "[GPU-GATE] %s/%s on %s needs %.0fMB and %.0fMB are free — asking ComfyUI "
            "to unload its models",
            lease.kind, lease.model_id, target_slot.id, lease.required_mb, free,
        )
        try:
            import requests
            headers = _worker_headers(target_slot.worker_token())
            post_kwargs: Dict[str, Any] = {
                "json": {"unload_models": True, "free_memory": True},
                "timeout": (5, 60),
            }
            if headers:
                post_kwargs["headers"] = headers
            resp = requests.post(url, **post_kwargs)
        except Exception as e:  # noqa: BLE001
            note = f"ComfyUI did not take the request to unload ({type(e).__name__}: {e})"
            target_slot.last_free_ask_note = note
            return False, note
        if not 200 <= resp.status_code < 300:
            note = f"ComfyUI answered the request to unload with HTTP {resp.status_code}"
            target_slot.last_free_ask_note = note
            return False, note
        self.forget_resident("ComfyUI was asked to free everything", node_id=target_slot.id)
        note = "ComfyUI was asked to unload its models"
        target_slot.last_free_ask_note = note
        return True, note

    def _wait_for_room(
        self,
        required_mb: float,
        free: float,
        lease: Lease,
        slot: Optional[ExecutorSlot] = None,
    ) -> float:
        target_slot = slot or self._slots[0]
        deadline = time.time() + self._free_wait_s
        last = free
        while time.time() < deadline:
            with self._cv:
                lease.last_heartbeat = time.time()
            time.sleep(0.5)
            now_free, _ = self._read_slot_free_mb(target_slot)
            if now_free is None:
                continue
            last = now_free
            if last >= required_mb:
                break
        logger.info("[GPU-GATE] %.0fMB free on %s after ComfyUI was asked to unload", last, target_slot.id)
        return last

    def _release_active(self, lease: Lease, slot: Optional[ExecutorSlot] = None) -> None:
        with self._cv:
            self._leases.pop(lease.token, None)
            self._lease_slots.pop(lease.token, None)
            target = slot or self._slots_by_id.get(lease.node_id)
            if target is not None and target.active is lease:
                self._note_hold(lease, target)
                target.active = None
            else:
                for s in self._slots:
                    if s.active is lease:
                        self._note_hold(lease, s)
                        s.active = None
                        break
            self._cv.notify_all()

    def _reaper_loop(self) -> None:
        while not self._closed:
            time.sleep(self._reaper_interval_s)
            if self._closed:
                break
            try:
                with self._cv:
                    if (
                        self._prefetch_in_flight
                        and time.time() - self._prefetch_started_at > 300
                    ):
                        logger.warning(
                            "[GPU-GATE] Prefetch claim for %s expired — "
                            "releasing it so warming can happen again",
                            self._prefetch_in_flight,
                        )
                        self._prefetch_in_flight = None
                self._sample_active_footprint()
                with self._cv:
                    now = time.time()
                    reaped = False
                    for slot in self._slots:
                        a = slot.active
                        if a is None:
                            continue
                        age = now - a.last_heartbeat
                        never = (
                            a.beats == 0
                            and a.granted_at > 0
                            and now - a.granted_at > self._first_beat_grace_s
                        )
                        if age > self._heartbeat_timeout_s or never:
                            logger.warning(
                                "[GPU-GATE] Reaping dead lease %s (%s on %s) — %s",
                                a.id,
                                a.kind,
                                slot.id,
                                "granted %.0fs ago and never reported in" % (now - a.granted_at)
                                if never
                                else "no heartbeat for %.0fs" % age,
                            )
                            slot.active = None
                            self._leases.pop(a.token, None)
                            self._lease_slots.pop(a.token, None)
                            slot.last_key = None
                            reaped = True
                    if reaped:
                        self._cv.notify_all()
            except Exception as e:
                logger.error("[GPU-GATE] Reaper error: %s", e)

    def prefetch_advice(self) -> Dict[str, Any]:
        out: Dict[str, Any] = {"recommended": None, "reason": ""}
        if not self._prefetch_enabled:
            out["reason"] = "prefetch disabled"
            return out
        if self._degraded:
            out["reason"] = "gate degraded — no speculative allocation"
            return out

        with self._cv:
            a = self._active
            if a is None:
                out["reason"] = "nothing running — the next run has the card to itself"
                return out
            resident = a.affinity_key
            now = time.time()
            nxt = self._pick_from(list(self._waiters), resident, now)
            held = now - (a.admitted_at or a.created_at)
            _exp = self._expected_hold_s(a, self._last_key)
            remaining = None if _exp is None else max(0.0, _exp - held)
            in_flight = self._prefetch_in_flight

        if in_flight:
            out["reason"] = f"already warming {in_flight}"
            return out
        if nxt is None:
            out["reason"] = "nobody waiting"
            return out
        if nxt.affinity_key == resident:
            out["reason"] = "next run uses the model that is already loaded"
            return out
        if remaining is None:
            out["reason"] = (
                "no measured duration for the running model — "
                "how much time is left is not known"
            )
            return out
        if remaining < self._prefetch_min_remaining_s:
            out["reason"] = (
                f"only {remaining:.0f}s left on the running operation — "
                f"not enough to finish a load beside it"
            )
            return out

        try:
            from my_app.services.gpu_model_stats import get_model_stats
            need = get_model_stats().vram_estimate_mb(nxt.kind, nxt.model_id, trusted_only=True)
        except Exception as e:
            out["reason"] = f"statistics unavailable: {e}"
            return out
        if need is None:
            out["reason"] = (
                f"{nxt.model_id} has no measured footprint yet — "
                f"a guess is exactly how the card ran dry"
            )
            return out

        free = self._sensor.free_mb()
        if free is None:
            out["reason"] = "no trustworthy VRAM reading"
            return out

        room = free - need - self._prefetch_headroom_mb
        if room < 0:
            out["reason"] = (
                f"{free:.0f}MB free, {nxt.model_id} needs {need:.0f}MB "
                f"plus {self._prefetch_headroom_mb:.0f}MB to spare"
            )
            return out

        out["recommended"] = {
            "kind": nxt.kind,
            "model_id": nxt.model_id,
            "affinity_key": nxt.affinity_key,
            "source": nxt.source,
            "label": nxt.label,
            "measured_mb": round(need),
            "free_mb": round(free),
            "room_to_spare_mb": round(room),
            "running_has_left_s": round(remaining),
        }
        out["reason"] = "room and time to warm the next model beside the running one"
        return out

    def forget_resident(self, why: str = "", node_id: Optional[str] = None) -> None:
        with self._cv:
            targets = (
                [self._slots_by_id[node_id]]
                if (node_id and node_id in self._slots_by_id)
                else list(self._slots)
            )
            for s in targets:
                if s.last_key is not None:
                    logger.info(
                        "[GPU-GATE] Forgetting resident model %s on %s (%s)",
                        s.last_key, s.id, why or "card was cleared",
                    )
                    s.last_key = None
                if s.inventory is not None:
                    s.inventory["resident_models"] = []

    def prefetch_claim(self, model_id: str) -> bool:
        with self._cv:
            if self._prefetch_in_flight:
                return False
            self._prefetch_in_flight = model_id
            self._prefetch_started_at = time.time()
            return True

    def prefetch_done(self, model_id: str) -> None:
        with self._cv:
            if self._prefetch_in_flight == model_id:
                self._prefetch_in_flight = None

    def _sample_active_footprint(self) -> None:
        if len(self._slots) != 1 or not self._slots[0].is_local or self._slots[0].vram_budget_mb is not None:
            return
        with self._cv:
            a = self._slots[0].active
            base = a.free_at_admit_mb if a else 0.0
        if a is None or base <= 0:
            return
        free = self._sensor.free_mb()
        if free is None or free <= 0:
            return
        with self._cv:
            if self._slots[0].active is not a:
                return
            if free < a.min_free_mb:
                a.min_free_mb = free
            if free > a.max_free_mb:
                a.max_free_mb = free

    def _expected_hold_s(
        self, lease: Lease, resident_key: Optional[str]
    ) -> Optional[float]:
        est = None
        try:
            from my_app.services.gpu_model_stats import get_model_stats
            stats = get_model_stats()

            def measured(kind: str):
                v = stats.hold_estimate_s(kind, lease.stats_key)
                if v is None and lease.stats_key != lease.model_id:
                    v = stats.hold_estimate_s(kind, lease.model_id)
                return v

            if lease.kind.endswith("-load"):
                return stats.hold_estimate_s(lease.kind, lease.stats_key)

            will_be_resident = (lease.affinity_key == resident_key)
            includes_load = False
            if will_be_resident:
                est = measured(lease.kind)
            else:
                est = measured(f"{lease.kind}-cold")
                includes_load = est is not None
                if est is None:
                    est = measured(lease.kind)

            if est is not None and not will_be_resident and not includes_load:
                load_est = stats.load_estimate_s(f"{lease.kind}-load", lease.model_id)
                if load_est:
                    est += load_est
                else:
                    est = None
        except Exception:
            est = None
        return None if est is None else float(est)

    def _quoted_s(self, est_s: Optional[float]) -> Optional[float]:
        if est_s is None:
            return None
        return est_s + max(est_s * self._forecast_buffer_share, self._forecast_buffer_min_s)

    def plan(self) -> Dict[str, Any]:
        import dataclasses as _dc

        with self._cv:
            now = time.time()
            healthy_slots = [
                s for s in self._slots
                if s.healthy and self._slot_version_ok(s)
            ] or list(self._slots)

            active_entries: List[Dict[str, Any]] = []
            lanes: List[Dict[str, Any]] = []

            for s in healthy_slots:
                a = s.active
                res_key = s.last_key
                ahead_s = 0.0
                ahead_known = True
                exp_active = None
                if a is not None:
                    held = now - (a.admitted_at or a.created_at)
                    exp_active = self._quoted_s(self._expected_hold_s(a, res_key))
                    if exp_active is None:
                        ahead_known = False
                    else:
                        ahead_s = exp_active - held
                        if ahead_s <= 0:
                            ahead_s, ahead_known = 0.0, False
                    rem = None if exp_active is None else (exp_active - held)
                    active_entries.append({
                        "id": a.id,
                        "kind": a.kind,
                        "model_id": a.model_id,
                        "label": a.label,
                        "source": a.source,
                        "node_id": s.id,
                        "held_s": round(held, 1),
                        "expected_remaining_s": (
                            None if rem is None or rem <= 0 else round(rem, 1)
                        ),
                    })
                if a is not None and a.kind in LONG_HOLD_KINDS and len(healthy_slots) > 1:
                    # A slot holding a multi-hour training does not drain normal queue items
                    # while sibling slots are serving the room.
                    continue
                lanes.append({
                    "slot_id": s.id,
                    "start_s": ahead_s,
                    "known": ahead_known,
                    "resident": a.affinity_key if a is not None else res_key,
                })

            if not lanes:
                lanes.append({
                    "slot_id": self._slots[0].id if self._slots else "local-0",
                    "start_s": 0.0,
                    "known": False,
                    "resident": self._last_key,
                })

            real_by_id = {w.id: w for w in self._waiters}
            pool = [_dc.replace(w) for w in self._waiters]
            queue = []
            guard = 0
            pos = 0
            while pool and guard < 200:
                guard += 1
                lane = min(lanes, key=lambda ln: ln["start_s"])
                sim_now = now + lane["start_s"]
                sim_resident = lane["resident"]
                pick = self._pick_from(pool, sim_resident, sim_now)
                if pick is None:
                    break
                idx = pool.index(pick)
                for w in pool[:idx]:
                    w.overtaken += 1
                pool.remove(pick)
                own = self._expected_hold_s(pick, sim_resident)
                pos += 1
                real = real_by_id.get(pick.id)
                queue.append({
                    "position": pos,
                    "id": pick.id,
                    "kind": pick.kind,
                    "model_id": pick.model_id,
                    "label": pick.label,
                    "source": pick.source,
                    "node_id": lane["slot_id"],
                    "waiting_s": round(now - pick.created_at, 1),
                    "overtaken": real.overtaken if real is not None else pick.overtaken,
                    "model_already_loaded": pick.affinity_key == sim_resident,
                    "expected_run_s": None if own is None else round(own, 1),
                    "expected_start_in_s": (
                        round(lane["start_s"], 1) if lane["known"] else None
                    ),
                })
                lane["start_s"] += own if own is not None else self._ema_hold_s
                if own is None:
                    lane["known"] = False
                lane["resident"] = pick.affinity_key

            first_active = active_entries[0] if active_entries else None
            compat_active = None
            if first_active is not None:
                compat_active = {
                    "id": first_active["id"],
                    "kind": first_active["kind"],
                    "model_id": first_active["model_id"],
                    "label": first_active["label"],
                    "source": first_active["source"],
                    "node_id": first_active["node_id"],
                    "held_s": first_active["held_s"],
                    "expected_remaining_s": first_active["expected_remaining_s"],
                }

            return {
                "active": compat_active,
                "active_slots": active_entries,
                "slot_count": len(self._slots),
                "healthy_slot_count": sum(
                    1 for s in self._slots if s.healthy and self._slot_version_ok(s)
                ),
                "resident_model": self._last_key,
                "queue": queue,
                "queue_length": len(queue),
                "affinity_enabled": self._affinity_enabled,
                "max_overtakes": self._affinity_max_overtakes,
                "affinity_max_wait_s": self._affinity_max_wait_s,
                "overtakes_granted": self._overtakes_granted,
                "acquire_timeout_s": self._acquire_timeout_s,
            }

    def _pick_from(
        self, pool: List[Lease], resident: Optional[str], now: float
    ) -> Optional[Lease]:
        if not pool:
            return None
        for w in pool:
            if (now - w.created_at) >= self._affinity_max_wait_s:
                return w
            if w.overtaken >= self._affinity_max_overtakes:
                return w
        if (
            self._affinity_enabled
            and self._reserved_key is not None
            and now < self._reserved_until
        ):
            for w in pool:
                if w.affinity_key == self._reserved_key:
                    return w

        head = pool[0]
        if not self._affinity_enabled or resident is None:
            return head
        if head.affinity_key == resident:
            return head
        for w in pool:
            if w.affinity_key == resident:
                return w
        return head

    def get_status(self) -> Dict[str, Any]:
        with self._cv:
            now = time.time()
            active_list = []
            for s in self._slots:
                a = s.active
                if a is not None:
                    active_list.append({
                        "id": a.id,
                        "kind": a.kind,
                        "model_id": a.model_id,
                        "label": a.label,
                        "holder": a.holder,
                        "source": a.source,
                        "required_mb": a.required_mb,
                        "node_id": s.id,
                        "node_url": s.url,
                        "held_s": round(now - (a.admitted_at or a.created_at), 1),
                        "heartbeat_age_s": round(now - a.last_heartbeat, 1),
                    })
            compat_active = None
            if active_list:
                first = active_list[0]
                compat_active = {
                    "id": first["id"],
                    "kind": first["kind"],
                    "model_id": first["model_id"],
                    "label": first["label"],
                    "holder": first["holder"],
                    "source": first["source"],
                    "required_mb": first["required_mb"],
                    "held_s": first["held_s"],
                    "heartbeat_age_s": first["heartbeat_age_s"],
                }
            slot_dicts = [s.to_status_dict(now, self._pinned_version) for s in self._slots]
            return {
                "active": compat_active,
                "active_leases": active_list,
                "slots": slot_dicts,
                "slot_count": len(self._slots),
                "healthy_slot_count": sum(1 for sd in slot_dicts if sd["healthy"]),
                "pinned_comfyui_version": self._pinned_version,
                "waiting": [
                    {
                        "kind": w.kind,
                        "model_id": w.model_id,
                        "source": w.source,
                        "label": w.label,
                        "overtaken": w.overtaken,
                        "waiting_s": round(now - w.created_at, 1),
                    }
                    for w in self._waiters
                ],
                "resident_model": self._last_key,
                "max_waiters": self._max_waiters,
                "typical_run_s": round(self._ema_hold_s, 1),
                "acquire_timeout_s": self._acquire_timeout_s,
                "heartbeat_timeout_s": self._heartbeat_timeout_s,
                "leases": len(self._leases),
                "degraded": self._degraded,
                "sensor": "NVML" if self._sensor.configured else "none",
                "last_free_ask": self._last_free_ask_note,
                "affinity_enabled": self._affinity_enabled,
                "overtakes_granted": self._overtakes_granted,
            }

    def card_name(self) -> str:
        name = self._sensor.name()
        if name:
            return name
        with self._cv:
            for s in self._slots:
                if s.device_name and s.device_name != "cpu":
                    return s.device_name
        return ""

    def vram_status(self, card_timeout=(5, 5)) -> Dict[str, Any]:
        reading = self._sensor.read()
        if len(self._slots) == 1 and not self._explicit_pool and self._slots[0].is_local:
            primary_card = read_comfyui_card(self._comfyui_port, timeout=card_timeout)
            node_cards = [(self._slots[0], primary_card)]
        else:
            node_cards = [
                (
                    s,
                    read_comfyui_card_url(
                        s.url, worker_token=s.worker_token(), timeout=card_timeout
                    ),
                )
                for s in self._slots
            ]
            primary_card = next(
                (c for _s, c in node_cards if c.get("reachable")),
                node_cards[0][1] if node_cards else {"reachable": False, "error": "", "loaded_models": []},
            )

        with self._cv:
            a = self._active
            active_kind = a.kind if a is not None else ""
            active_holder = a.holder if a is not None else ""

        models = []
        listed_local_mb = 0.0
        any_reachable = False
        nodes_summary = []
        now_ts = time.time()
        for s, card in node_cards:
            if card.get("reachable"):
                any_reachable = True
            st_dict = s.to_status_dict(now_ts, self._pinned_version)
            node_healthy = bool(card.get("reachable")) and bool(st_dict.get("version_ok", True)) and bool(s.healthy)
            nodes_summary.append({
                "id": s.id,
                "url": s.url,
                "is_local": s.is_local,
                "reachable": bool(card.get("reachable")),
                "healthy": node_healthy,
                "version_ok": st_dict.get("version_ok", True),
                "comfyui_version": st_dict.get("comfyui_version", ""),
                "compute_cap": st_dict.get("compute_cap", ""),
                "device_name": st_dict.get("device_name", ""),
                "error": card.get("error", "") or st_dict.get("health_error", ""),
                "free_mb": card.get("free_mb") if card.get("free_mb") is not None else st_dict.get("vram_free_mb"),
                "total_mb": card.get("total_mb") if card.get("total_mb") is not None else st_dict.get("vram_total_mb"),
                "vram_budget_mb": s.vram_budget_mb,
                "active": st_dict.get("active"),
                "resident_models": st_dict.get("resident_models") or [],
                "loaded_models": card.get("loaded_models") or [],
            })
            for m in card.get("loaded_models") or []:
                vram_mb = round(float(m.get("vram_mb") or 0.0), 1)
                if s.is_local:
                    listed_local_mb += vram_mb
                models.append({
                    "backend": "comfyui",
                    "model": m.get("model", ""),
                    "vram_mb": vram_mb,
                    "priority": "-",
                    "in_use": 1 if m.get("in_use") else 0,
                    "last_used": None,
                    "source": "card",
                })

        for proc in ([] if reading is None else reading["processes"]):
            label = proc["label"]
            if label in ("self", "foreign"):
                continue
            held = proc["vram_mb"]
            if label == "comfyui":
                if any_reachable:
                    held = round(held - listed_local_mb, 1)
                    what = "beyond the models listed: context, activations, cache"
                else:
                    what = "resident, unlisted: %s" % (
                        primary_card.get("error") or "ComfyUI did not answer"
                    )
                if held <= 0:
                    continue
            else:
                what = _short_cmdline(proc["cmdline"]) or "pid %d" % proc["pid"]
            models.append({
                "backend": label,
                "model": what,
                "vram_mb": held,
                "vram_unknown": bool(proc.get("vram_unknown")),
                "priority": "-",
                "in_use": 1
                if (
                    (active_holder and active_holder == label)
                    or (active_kind and active_kind.startswith(label))
                )
                else 0,
                "last_used": None,
                "source": "driver",
            })

        out: Dict[str, Any] = {
            "free_mb": (
                reading["free_mb"]
                if reading is not None
                else primary_card.get("free_mb")
            ),
            "total_mb": (
                reading["total_mb"]
                if reading is not None
                else primary_card.get("total_mb")
            ),
            "nvml_available": reading is not None,
            "registered_backends": ["comfyui"] if any_reachable else [],
            "loaded_models": models,
            "gpu_processes": [] if reading is None else reading["processes"],
            "foreign_vram_mb": None if reading is None else reading["foreign_mb"],
            "nvml_free_mb": None if reading is None else reading["free_mb"],
            "nvml_used_mb": None if reading is None else reading["used_mb"],
            "comfyui": {
                "reachable": any_reachable,
                "error": "" if any_reachable else primary_card.get("error", ""),
                "free_mb": primary_card.get("free_mb"),
                "total_mb": primary_card.get("total_mb"),
            },
            "nodes": nodes_summary,
            "gate": self.get_status(),
        }
        if reading is None:
            out["sensor_error"] = self._sensor.why
        return out


_CARD_WARN_GAP_S = 600.0
_card_warned_at = 0.0


def _warn_about_the_card(text: str) -> None:
    global _card_warned_at
    now = time.time()
    if now - _card_warned_at >= _CARD_WARN_GAP_S:
        _card_warned_at = now
        logger.warning("[GPU-GATE] %s", text)


def _notify_availability_changed() -> None:
    try:
        from my_app.services.model_availability_service import clear_availability_caches
        clear_availability_caches()
    except Exception:
        pass


def free_comfyui(
    label: str,
    *,
    interrupt: bool = False,
    free_memory: bool = False,
    timeout: float = 30.0,
    wait_s: Optional[float] = None,
    node_id: Optional[str] = None,
):
    """Ask ComfyUI slot(s) to unload everything they hold, under the gate's lease."""
    import requests
    import config
    from my_app.services.gpu_lease_client import gpu_lease_sync

    gate = get_gpu_gate()
    slots = getattr(gate, "_slots", None)
    explicit_pool = bool(getattr(gate, "_explicit_pool", False))

    # Single-machine compatibility path (preserves exact call sequence for existing tests)
    if not slots or (len(slots) == 1 and not explicit_pool and node_id is None):
        worker_tok = slots[0].worker_token() if slots else ""
        headers = _worker_headers(worker_tok)
        base_url = slots[0].url if (slots and explicit_pool) else config.COMFYUI_URL
        if interrupt:
            kw_int: Dict[str, Any] = {"timeout": 5}
            if headers:
                kw_int["headers"] = headers
            requests.post(f"{base_url}/interrupt", **kw_int)
        with gpu_lease_sync("comfyui-free", "comfyui", 0, label=label, timeout_s=wait_s):
            payload: Dict[str, Any] = {"unload_models": True}
            if free_memory:
                payload["free_memory"] = True
            kw_free: Dict[str, Any] = {"json": payload, "timeout": timeout}
            if headers:
                kw_free["headers"] = headers
            response = requests.post(f"{base_url}/free", **kw_free)
        if response.status_code == 200:
            gate.forget_resident(label)
        return response

    target_slots = (
        [s for s in slots if s.id == node_id]
        if node_id is not None
        else [s for s in slots if s.healthy]
    )
    last_resp = None
    for s in target_slots:
        headers = _worker_headers(s.worker_token())
        if interrupt:
            kw_int = {"timeout": 5}
            if headers:
                kw_int["headers"] = headers
            requests.post(f"{s.url}/interrupt", **kw_int)
        with gpu_lease_sync(
            "comfyui-free",
            "comfyui",
            0,
            label=label,
            timeout_s=wait_s,
            preferred_node_id=s.id,
        ):
            payload = {"unload_models": True}
            if free_memory:
                payload["free_memory"] = True
            kw_free = {"json": payload, "timeout": timeout}
            if headers:
                kw_free["headers"] = headers
            last_resp = requests.post(f"{s.url}/free", **kw_free)
        if last_resp is not None and last_resp.status_code == 200:
            gate.forget_resident(label, node_id=s.id)
    return last_resp


def read_comfyui_card_url(
    base_url: str, worker_token: str = "", timeout=(5, 5)
) -> Dict[str, Any]:
    """Read `GET {base_url}/ai4artsed/card` with optional worker token header."""
    out: Dict[str, Any] = {"reachable": False, "error": "", "loaded_models": []}
    clean_base = (base_url or "").strip().rstrip("/")
    if not clean_base:
        out["error"] = "ComfyUI URL is not configured"
        return out
    url = f"{clean_base}/ai4artsed/card"
    headers = _worker_headers(worker_token)
    try:
        import requests
        kw: Dict[str, Any] = {"timeout": timeout}
        if headers:
            kw["headers"] = headers
        resp = requests.get(url, **kw)
    except Exception as e:  # noqa: BLE001
        out["error"] = f"ComfyUI is not answering {url} ({type(e).__name__}: {e})"
        return out
    if resp.status_code != 200:
        out["error"] = f"ComfyUI answered {url} with HTTP {resp.status_code}: {resp.text[:200]}"
        _warn_about_the_card(out["error"] + " — is the ai4artsed_comfyui package loaded there?")
        return out
    try:
        data = resp.json()
    except Exception as e:  # noqa: BLE001
        out["error"] = f"ComfyUI answered {url} with something that is not JSON ({e})"
        _warn_about_the_card(out["error"])
        return out
    if not isinstance(data, dict) or not isinstance(data.get("loaded_models"), list):
        out["error"] = f"ComfyUI answered {url} without a model list: {str(data)[:200]}"
        _warn_about_the_card(out["error"])
        return out
    out["reachable"] = True
    out["free_mb"] = data.get("free_mb")
    out["total_mb"] = data.get("total_mb")
    out["loaded_models"] = data["loaded_models"]
    return out


def read_comfyui_card(port: str, timeout=(5, 5), worker_token: str = "") -> Dict[str, Any]:
    """Read `GET http://127.0.0.1:{port}/ai4artsed/card`."""
    if not port:
        return {
            "reachable": False,
            "error": "ComfyUI's port is not configured",
            "loaded_models": [],
        }
    return read_comfyui_card_url(
        f"http://127.0.0.1:{port}", worker_token=worker_token, timeout=timeout
    )


_gate: Optional[GpuGate] = None
_gate_singleton_lock = threading.Lock()


def get_gpu_gate() -> GpuGate:
    global _gate
    if _gate is None:
        with _gate_singleton_lock:
            if _gate is None:
                _gate = GpuGate()
    return _gate


def reset_gpu_gate_singleton() -> None:
    global _gate
    with _gate_singleton_lock:
        old = _gate
        _gate = None
    if old is not None:
        old.close()
