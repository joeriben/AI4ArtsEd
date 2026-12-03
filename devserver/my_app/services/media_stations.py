"""What ComfyUI's media stations report about themselves across the ExecutorPool.

The platform's node package answers `GET /ai4artsed/stations` (and includes
`stations` inside `GET /ai4artsed/inventory`) on each ComfyUI worker: for each
station -- Stable Audio 3, ImageBind, MMAudio, HeartMuLa, Hunyuan3D 2, the
media readers -- whether its library imports inside ComfyUI's venv and which
weight folders under models/<station>/ are whole. Asked off the queue, it puts
nothing on the card.

Across a multi-worker pool, a station folder is available as soon as at least
one healthy (`healthy and version_ok`) worker imports the station's library and
holds that whole weight folder.
"""
import logging
from typing import Any, Dict, List, Optional, Tuple

import requests

logger = logging.getLogger(__name__)


def _merge_station_reports(reports: List[Dict[str, dict]]) -> Dict[str, dict]:
    merged: Dict[str, dict] = {}
    for rep in reports:
        for st_name, info in rep.items():
            if not isinstance(info, dict):
                continue
            cur = merged.setdefault(
                st_name,
                {"library": False, "installed": [], "error": info.get("error", "")},
            )
            if info.get("library"):
                cur["library"] = True
                cur["error"] = ""
                seen = set(cur["installed"])
                for folder in info.get("installed") or []:
                    s_folder = str(folder)
                    if s_folder not in seen:
                        cur["installed"].append(s_folder)
                        seen.add(s_folder)
            elif not cur["library"] and info.get("error") and not cur.get("error"):
                cur["error"] = info.get("error", "")
    return merged


def _targets() -> Tuple[bool, List[Tuple[str, Dict[str, str]]]]:
    """Return `(pool_authoritative_empty, [(base_url, headers), ...])`."""
    try:
        from my_app.services import gpu_gate as gg
        gate = getattr(gg, "_gate", None)
        if gate is not None:
            auth, union = gate.pool_stations_union()
            if auth and union is not None:
                return False, [("__inventory__", union)]  # type: ignore[list-item]
            if auth and union is None:
                return True, []
            slots = [
                s for s in gate.slots()
                if s.healthy and gate._slot_version_ok(s)
            ]
            if slots:
                return False, [
                    (s.url, gg._worker_headers(s.worker_token()))
                    for s in slots
                ]
    except Exception:
        pass
    from config import COMFYUI_URL
    from my_app.services.comfyui_ws_client import worker_headers_for
    return False, [(COMFYUI_URL, worker_headers_for(COMFYUI_URL))]


def read() -> Optional[Dict[str, dict]]:
    """Every station as the healthy worker pool reports it:
    `{station: {"library": bool, "installed": [folder names], "error": str}}`.

    None when no healthy ComfyUI worker answered.
    """
    auth_empty, targets = _targets()
    if auth_empty:
        return None
    if len(targets) == 1 and targets[0][0] == "__inventory__":
        return targets[0][1]  # type: ignore[return-value]

    reports: List[Dict[str, dict]] = []
    for base_url, headers in targets:
        url = f"{base_url.rstrip('/')}/ai4artsed/stations"
        req_kw: Dict[str, Any] = {"timeout": (5, 30)}
        if headers:
            req_kw["headers"] = headers
        try:
            resp = requests.get(url, **req_kw)
        except Exception as e:
            logger.warning(f"[MEDIA-STATIONS] ComfyUI did not answer {url}: {e}")
            continue
        if not resp.ok:
            logger.warning(f"[MEDIA-STATIONS] {url} answered {resp.status_code}")
            continue
        try:
            data = resp.json()
        except ValueError:
            logger.warning(f"[MEDIA-STATIONS] {url} answered with no JSON")
            continue
        if isinstance(data, dict):
            reports.append(data)

    if not reports:
        return None
    if len(reports) == 1:
        return reports[0]
    return _merge_station_reports(reports)


def station(name: str, stations: Optional[Dict[str, dict]] = None) -> Optional[dict]:
    if stations is None:
        stations = read()
    if not stations:
        return None
    one = stations.get(name)
    return one if isinstance(one, dict) else None


def installed(name: str, stations: Optional[Dict[str, dict]] = None) -> List[str]:
    one = station(name, stations)
    return [str(d) for d in (one or {}).get("installed", [])]


def available(name: str, stations: Optional[Dict[str, dict]] = None) -> bool:
    one = station(name, stations)
    return bool(one and one.get("library") and one.get("installed"))


def why_unavailable(name: str, stations: Optional[Dict[str, dict]] = None) -> str:
    if stations is None:
        stations = read()
    if not stations:
        return "ComfyUI did not answer /ai4artsed/stations (down, restarting, or started without the package)"
    one = stations.get(name)
    if not isinstance(one, dict):
        return f"ComfyUI's stations answer lists no station {name!r}"
    if not one.get("library"):
        return f"the station's library does not import in ComfyUI's venv ({one.get('error') or 'no error given'})"
    if not one.get("installed"):
        return f"no whole weights folder under ComfyUI's models/{name}/"
    return ""


def has_folder(name: str, folder: str, stations: Optional[Dict[str, dict]] = None) -> bool:
    one = station(name, stations)
    return bool(one and one.get("library") and folder in (one.get("installed") or []))
