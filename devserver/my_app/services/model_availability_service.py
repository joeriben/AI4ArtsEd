"""
Model Availability Service - Multi-Backend Detection

Checks model/backend availability across all generation backends:
- ComfyUI: Queries /object_info for installed models
- The media stations (HeartMuLa, Stable Audio 3): asked of ComfyUI's
  /ai4artsed/stations through their clients (until stage 6 of the move to ComfyUI
  the GPU service's availability endpoints on port 17803; the keys keep that name)
- Cloud APIs (Mammouth AI, OpenAI): available while the provider their chunk
  names holds a key; for a provider whose entry in config/llm_providers.json
  names the LiteLLM account API also one it accepts, with credit left
  (services/provider_account.py)

Each backend type is checked independently — ComfyUI being down does NOT
prevent Diffusers configs from being reported as available.
"""

import aiohttp
import asyncio
import logging
import threading
import time
import importlib
import json
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
from schemas.engine.config_loader import config_is_hidden

logger = logging.getLogger(__name__)


class ModelAvailabilityService:
    """
    Service to check model/backend availability across all generation backends.

    - ComfyUI configs: Queries /object_info for installed models
    - Diffusers/HeartMuLa configs: Queries GPU service availability endpoints
    - Cloud API configs: available while their provider holds a key; for a
      provider whose entry names the LiteLLM account API also one it accepts,
      with credit left (services/provider_account.py)
    """

    # Cache for ComfyUI model queries (5-minute TTL). A failed or timed-out
    # /object_info is kept as well, for failure_ttl_seconds: until then every
    # caller gets that failure without asking ComfyUI again (UCD-615 Stage 2).
    # Without it, one availability check asked a ComfyUI that was down once
    # per ComfyUI config, each waiting out the timeout.
    _cache: Dict[str, Any] = {
        "comfyui_models": None,
        "per_node_models": None,
        "timestamp": None,
        "ttl_seconds": 300,  # 5 minutes
        "last_reachable": False,
        "failed_at": None,
        "failure": None,
        "failure_ttl_seconds": 15,
    }
    # One /object_info request at a time across all threads and their event
    # loops; a caller that finds one under way waits for its outcome
    # (_FLIGHT_POLL_S) instead of sending its own.
    _object_info_flight = threading.Lock()
    _FLIGHT_POLL_S = 0.05

    # Cache for GPU service availability (same TTL)
    _gpu_cache: Dict[str, Any] = {
        "diffusers_available": None,
        "heartmula_available": None,
        "timestamp": None,
        "ttl_seconds": 300  # 5 minutes
    }

    def __init__(self, comfyui_base_url: Optional[str] = None):
        """
        Initialize the model availability service.

        Args:
            comfyui_base_url: Base URL for ComfyUI API (default: ExecutorPool / config.py)
        """
        self._explicit_base_url = comfyui_base_url is not None
        if comfyui_base_url is None:
            from config import COMFYUI_URL
            comfyui_base_url = COMFYUI_URL

        self.comfyui_base_url = comfyui_base_url
        self.config_dir = Path(__file__).parent.parent.parent / "schemas" / "configs" / "output"
        self.chunk_dir = Path(__file__).parent.parent.parent / "schemas" / "chunks"
        # The cloud configs this check found without a usable provider account,
        # so that a surface can name that cause (/api/models/availability),
        # and the provider each of them sends to, which the cause names.
        self.account_missing: set = set()
        self.account_provider: dict = {}

        logger.info(f"[MODEL_AVAILABILITY] Initialized with ComfyUI at {comfyui_base_url}")

    def _is_cache_valid(self) -> bool:
        """Check if the cached ComfyUI models data is still valid."""
        if not self._cache["timestamp"]:
            return False
        elapsed = time.time() - self._cache["timestamp"]
        return elapsed < self._cache["ttl_seconds"]

    def _get_cache_age(self) -> int:
        """Get the age of the cache in seconds."""
        if not self._cache["timestamp"]:
            return 0
        return int(time.time() - self._cache["timestamp"])

    def _is_comfyui_reachable(self) -> bool:
        """Check if the most recent ComfyUI query succeeded."""
        return self._cache["last_reachable"]

    def invalidate_caches(self):
        """Invalidate all caches (ComfyUI + GPU service). The provider account
        readings stay: this runs on ?force_refresh=true, which anyone can send,
        and it must not make this server call a provider with the operator's
        key at will (services/provider_account.py). A cached /object_info
        failure stays for the same reason: it holds failure_ttl_seconds, and
        a ComfyUI that is down is not asked again at will either."""
        self._cache["timestamp"] = None
        self._gpu_cache["timestamp"] = None

    def _is_gpu_cache_valid(self) -> bool:
        """Check if the cached GPU service data is still valid."""
        if not self._gpu_cache["timestamp"]:
            return False
        elapsed = time.time() - self._gpu_cache["timestamp"]
        return elapsed < self._gpu_cache["ttl_seconds"]

    async def get_gpu_service_status(self, force_refresh: bool = False) -> Dict[str, Any]:
        """
        The availability of HeartMuLa and Stable Audio, asked of
        their clients (ComfyUI's stations since stage 6 of the move); the
        Diffusers flag stays False (stage 4 of the move).

        Returns:
            {
                "diffusers": False,
                "heartmula": True/False,
                "gpu_service_reachable": True/False
            }
        """
        if not force_refresh and self._is_gpu_cache_valid():
            logger.info(f"[MODEL_AVAILABILITY] Using cached GPU status")
            return {
                "diffusers": self._gpu_cache["diffusers_available"] or False,
                "heartmula": self._gpu_cache["heartmula_available"] or False,
                "stable_audio": self._gpu_cache.get("stable_audio_available") or False,
                "gpu_service_reachable": bool(
                    self._gpu_cache["diffusers_available"]
                    or self._gpu_cache["heartmula_available"]
                    or self._gpu_cache.get("stable_audio_available")
                ),
            }

        logger.info("[MODEL_AVAILABILITY] Querying GPU service availability")
        status = {
            "diffusers": False,
            "heartmula": False,
            "stable_audio": False,
            "gpu_service_reachable": False,
        }

        # A ComfyUI that did not answer says nothing about the stations: the
        # answer is not kept, so the next question asks again.
        import asyncio
        from my_app.services import media_stations
        if await asyncio.to_thread(media_stations.read) is None:
            logger.info("[MODEL_AVAILABILITY] ComfyUI did not answer, station status not cached")
            return status

        # The Diffusers station is asked no more (stage 4 of the move to
        # ComfyUI): no surface offers a config that runs there, the checked
        # flag served the Diffusers twins alone, and the question was a call on
        # the old way every time a page asked for its ring. The twins read as
        # unavailable until stage 8 takes them.

        # Check HeartMuLa (the client asks ComfyUI's stations)
        try:
            from my_app.services.heartmula_client import HeartMuLaClient
            client = HeartMuLaClient()
            status["heartmula"] = await client.is_available()
            if status["heartmula"]:
                status["gpu_service_reachable"] = True
        except Exception as e:
            logger.warning(f"[MODEL_AVAILABILITY] HeartMuLa check failed: {e}")

        # Check Stable Audio (the client asks ComfyUI's stations)
        try:
            from my_app.services.stable_audio_client import StableAudioClient
            client = StableAudioClient()
            status["stable_audio"] = await client.is_available()
            if status["stable_audio"]:
                status["gpu_service_reachable"] = True
        except Exception as e:
            logger.warning(f"[MODEL_AVAILABILITY] Stable Audio check failed: {e}")

        # Update cache
        self._gpu_cache["diffusers_available"] = status["diffusers"]
        self._gpu_cache["heartmula_available"] = status["heartmula"]
        self._gpu_cache["stable_audio_available"] = status.get("stable_audio", False)
        self._gpu_cache["timestamp"] = time.time()

        logger.info(
            f"[MODEL_AVAILABILITY] GPU status: diffusers={status['diffusers']}, "
            f"heartmula={status['heartmula']}, stable_audio={status['stable_audio']}"
        )

        return status

    async def get_comfyui_models(self, force_refresh: bool = False) -> Dict[str, List[str]]:
        """
        Query ComfyUI's /object_info endpoint to get available models.

        Args:
            force_refresh: If True, bypass cache and query fresh

        Returns:
            Dictionary with model lists:
            {
                "checkpoints": ["flux2_dev_fp8mixed.safetensors", ...],
                "unets": ["qwen_image_fp8_e4m3fn.safetensors", ...],
                "vaes": ["flux2-vae.safetensors", ...],
                "clips": ["mistral_3_small_flux2_fp8.safetensors", ...]
            }

        Raises:
            aiohttp.ClientError: If ComfyUI is unreachable or returns error,
                also while a failure of the last failure_ttl_seconds is cached
                (force_refresh asks ComfyUI regardless)
        """
        if not force_refresh:
            answer = self._cached_answer()
            if answer is not None:
                return answer

        # Single flight: while another caller's request is under way, its
        # outcome answers this caller too.
        asked_at = time.time()
        flight = ModelAvailabilityService._object_info_flight
        while not flight.acquire(blocking=False):
            await asyncio.sleep(self._FLIGHT_POLL_S)
            answer = self._answer_since(asked_at)
            if answer is not None:
                return answer
        try:
            if not force_refresh:
                answer = self._cached_answer()
                if answer is not None:
                    return answer
            return await self._ask_object_info()
        finally:
            flight.release()

    def _cached_answer(self) -> Optional[Dict[str, List[str]]]:
        """The cached models while they are valid; the cached failure, raised,
        while it is younger than failure_ttl_seconds; otherwise None."""
        if self._is_cache_valid():
            logger.info(f"[MODEL_AVAILABILITY] Using cached ComfyUI models (age: {self._get_cache_age()}s)")
            return self._cache["comfyui_models"]
        self._raise_failure_since(time.time() - self._cache["failure_ttl_seconds"])
        return None

    def _answer_since(self, since: float) -> Optional[Dict[str, List[str]]]:
        """The outcome of an /object_info request that ended at or after
        `since`: its models, or its failure, raised; None while there is none."""
        stamp = self._cache["timestamp"]
        if stamp is not None and stamp >= since:
            return self._cache["comfyui_models"]
        self._raise_failure_since(since)
        return None

    def _raise_failure_since(self, since: float) -> None:
        failed_at = self._cache["failed_at"]
        if failed_at is not None and failed_at >= since:
            raise aiohttp.ClientError(
                f"ComfyUI did not answer /object_info {time.time() - failed_at:.0f}s ago "
                f"({self._cache['failure']}); it is asked again "
                f"{self._cache['failure_ttl_seconds']}s after that"
            )

    def _record_failure(self, error: BaseException) -> None:
        self._cache["last_reachable"] = False
        self._cache["failure"] = f"{type(error).__name__}: {error}"
        self._cache["failed_at"] = time.time()

    async def _ask_object_info(self) -> Dict[str, List[str]]:
        """One request across healthy ComfyUI workers, inside the flight; where
        all fail and a local `is_local` worker can be auto-started by the
        DevServer, one start and one request more."""
        try:
            return await self._query_object_info()
        except Exception as e:
            logger.error(f"[MODEL_AVAILABILITY] ComfyUI unreachable: {e!r}")

            if not self._explicit_base_url:
                try:
                    from my_app.services.comfyui_manager import get_comfyui_manager
                    manager = get_comfyui_manager()
                    if manager._auto_start_enabled and not manager.is_starting():
                        logger.info("[MODEL_AVAILABILITY] Triggering ComfyUI auto-start...")
                        started = await manager.ensure_comfyui_available()
                        if started:
                            logger.info("[MODEL_AVAILABILITY] ComfyUI started, retrying query...")
                            return await self._query_object_info()
                except Exception as start_err:
                    logger.warning(f"[MODEL_AVAILABILITY] ComfyUI auto-start failed: {start_err}")

            raise

    @staticmethod
    def _extract_models_from_object_info(data: dict) -> Dict[str, List[str]]:
        models: Dict[str, List[str]] = {
            "checkpoints": [],
            "unets": [],
            "vaes": [],
            "clips": [],
            "clip_visions": [],
            "background_removals": [],
        }
        if "CheckpointLoaderSimple" in data:
            ckpt_field = data["CheckpointLoaderSimple"]["input"]["required"]["ckpt_name"]
            if isinstance(ckpt_field, list) and len(ckpt_field) > 0:
                models["checkpoints"] = list(ckpt_field[0])
        if "UNETLoader" in data:
            unet_field = data["UNETLoader"]["input"]["required"]["unet_name"]
            if isinstance(unet_field, list) and len(unet_field) > 0:
                models["unets"] = list(unet_field[0])
        if "VAELoader" in data:
            vae_field = data["VAELoader"]["input"]["required"]["vae_name"]
            if isinstance(vae_field, list) and len(vae_field) > 0:
                models["vaes"] = list(vae_field[0])
        if "CLIPLoader" in data:
            clip_field = data["CLIPLoader"]["input"]["required"]["clip_name"]
            if isinstance(clip_field, list) and len(clip_field) > 0:
                models["clips"] = list(clip_field[0])
        if "CLIPVisionLoader" in data:
            vision_field = data["CLIPVisionLoader"]["input"]["required"]["clip_name"]
            if isinstance(vision_field, list) and len(vision_field) > 0:
                models["clip_visions"] = list(vision_field[0])
        if "LoadBackgroundRemovalModel" in data:
            # A node of ComfyUI's newer schema: ["COMBO", {"options": [...]}].
            removal_field = data["LoadBackgroundRemovalModel"]["input"]["required"]["bg_removal_name"]
            if isinstance(removal_field, list) and len(removal_field) > 1:
                models["background_removals"] = list(removal_field[1].get("options") or [])
        return models

    @staticmethod
    def _extract_models_from_inventory(inv: dict) -> Dict[str, List[str]]:
        return {
            "checkpoints": list(inv.get("checkpoints") or []),
            "unets": list(inv.get("diffusion_models") or []),
            "vaes": list(inv.get("vae") or []),
            "clips": list(inv.get("text_encoders") or []),
            "clip_visions": list(inv.get("clip_vision") or []),
            "background_removals": list(inv.get("background_removal") or []),
        }

    async def _fetch_one_node_object_info(
        self, base_url: str, headers: Optional[Dict[str, str]] = None
    ) -> Dict[str, List[str]]:
        sess_kw: Dict[str, Any] = {}
        if headers:
            sess_kw["headers"] = headers
        async with aiohttp.ClientSession(**sess_kw) as session:
            async with session.get(
                f"{base_url.rstrip('/')}/object_info",
                timeout=aiohttp.ClientTimeout(total=10),
            ) as response:
                if response.status != 200:
                    error_text = await response.text()
                    raise aiohttp.ClientError(
                        f"ComfyUI returned status {response.status}: {error_text}"
                    )
                data = await response.json()
                return self._extract_models_from_object_info(data)

    async def _query_object_info(self) -> Dict[str, List[str]]:
        """Query healthy ExecutorPool nodes (or explicit `self.comfyui_base_url`)
        for available ComfyUI models. A model is available as soon as at least
        one healthy node carries it."""
        try:
            per_node: Dict[str, Dict[str, List[str]]] = {}
            per_node_caps: Dict[str, str] = {}
            last_err: Optional[BaseException] = None

            if self._explicit_base_url:
                from my_app.services.comfyui_ws_client import worker_headers_for
                hdrs = worker_headers_for(self.comfyui_base_url)
                logger.info(f"[MODEL_AVAILABILITY] Querying ComfyUI at {self.comfyui_base_url}/object_info")
                one = await self._fetch_one_node_object_info(self.comfyui_base_url, hdrs or None)
                per_node["explicit"] = one
            else:
                from my_app.services import gpu_gate as gg
                gate = getattr(gg, "_gate", None)
                targets: List[Tuple[str, str, Dict[str, str], Optional[dict]]] = []
                if gate is not None and gate.slots():
                    polled = gate.has_polled_pool()
                    for s in gate.slots():
                        if polled and not (s.healthy and gate._slot_version_ok(s)):
                            continue
                        targets.append((
                            s.id,
                            s.url,
                            gg._worker_headers(s.worker_token()),
                            s.inventory if (s.healthy and gate._slot_version_ok(s)) else None,
                        ))
                    if polled and not targets:
                        raise aiohttp.ClientError("No healthy ComfyUI executor node in pool")
                if not targets:
                    from my_app.services.comfyui_ws_client import worker_headers_for
                    targets = [("local-0", self.comfyui_base_url, worker_headers_for(self.comfyui_base_url), None)]

                for node_id, node_url, hdrs, inv in targets:
                    if isinstance(inv, dict) and inv.get("compute_cap"):
                        per_node_caps[node_id] = str(inv["compute_cap"])
                    try:
                        node_models = await self._fetch_one_node_object_info(node_url, hdrs or None)
                        per_node[node_id] = node_models
                    except Exception as err:
                        if inv is not None and any(
                            inv.get(k) for k in ("checkpoints", "diffusion_models", "vae", "text_encoders")
                        ):
                            per_node[node_id] = self._extract_models_from_inventory(inv)
                        else:
                            last_err = err

                if not per_node:
                    if last_err is not None:
                        raise last_err
                    raise aiohttp.ClientError("ComfyUI /object_info returned no healthy node")

            union_sets: Dict[str, set] = {
                "checkpoints": set(),
                "unets": set(),
                "vaes": set(),
                "clips": set(),
                "clip_visions": set(),
                "background_removals": set(),
            }
            for nm in per_node.values():
                for cat in union_sets:
                    union_sets[cat].update(nm.get(cat) or ())

            models = {cat: sorted(vals) for cat, vals in union_sets.items()}
            logger.info(
                f"[MODEL_AVAILABILITY] Found {len(models['checkpoints'])} checkpoints, "
                f"{len(models['unets'])} UNETs, {len(models['vaes'])} VAEs, "
                f"{len(models['clips'])} CLIPs across {len(per_node)} node(s)"
            )

            self._cache["per_node_models"] = per_node if not self._explicit_base_url else None
            self._cache["per_node_caps"] = per_node_caps if not self._explicit_base_url else None
            self._cache["comfyui_models"] = models
            self._cache["last_reachable"] = True
            self._cache["failed_at"] = None
            self._cache["failure"] = None
            self._cache["timestamp"] = time.time()
            return models

        except Exception as e:
            self._record_failure(e)
            raise

    def _load_chunk_meta(self, chunk_name: str) -> dict:
        """Load chunk meta from .py (CHUNK_META) or .json (meta field).

        Python chunks take priority over JSON chunks.
        Returns the meta dict, or empty dict if not found.
        """
        # 1. Try Python chunk first
        chunk_py = self.chunk_dir / f"{chunk_name}.py"
        if chunk_py.exists():
            try:
                import importlib.util
                spec = importlib.util.spec_from_file_location(f"avail_{chunk_name}", chunk_py)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                return getattr(mod, 'CHUNK_META', {})
            except Exception as e:
                logger.debug(f"[MODEL_AVAILABILITY] Failed to load Python chunk {chunk_name}: {e}")

        # 2. Fallback to JSON
        chunk_json = self.chunk_dir / f"{chunk_name}.json"
        if chunk_json.exists():
            try:
                with open(chunk_json, 'r', encoding='utf-8') as f:
                    return json.load(f).get("meta", {})
            except Exception as e:
                logger.debug(f"[MODEL_AVAILABILITY] Failed to load JSON chunk {chunk_name}: {e}")

        return {}

    async def _check_fallback_chunk(self, config_id: str, output_chunk_name: str) -> bool:
        """Check if a chunk's fallback_chunk is available via ComfyUI.

        Loads the primary chunk, reads meta.fallback_chunk, then checks if
        ComfyUI has all models required by the fallback chunk's workflow.
        """
        try:
            # Load primary chunk meta (.py or .json)
            primary_meta = self._load_chunk_meta(output_chunk_name)
            fallback_name = primary_meta.get("fallback_chunk")
            if not fallback_name:
                return False

            # Load fallback chunk and check its models against ComfyUI
            fallback_path = self.chunk_dir / f"{fallback_name}.json"
            if not fallback_path.exists():
                # A Python fallback chunk runs on the GPU service, whose station
                # the caller has just read as unavailable. Until stage 4 of the
                # move to ComfyUI this answered True for the file's existence,
                # and four Diffusers twins reported available on a station
                # nobody asks any more.
                return False
            requirements = self._extract_chunk_requirements(fallback_path)

            if not requirements:
                # No model requirements = assume available
                return True

            available_models = await self.get_comfyui_models()
            return self._requirements_satisfied(config_id, requirements, available_models)

        except FileNotFoundError:
            return False
        except Exception as e:
            logger.debug(f"[MODEL_AVAILABILITY] {config_id}: Fallback check error: {e}")
            return False

    def _requirements_satisfied(
        self,
        config_id: str,
        requirements: List[Dict[str, str]],
        available_models: Dict[str, List[str]],
    ) -> bool:
        """True if at least one single healthy node carries every required model
        (or if `available_models` satisfies them directly when per-node sets are
        not active, e.g. under unit-test monkeypatching)."""
        type_map = {
            "checkpoint": "checkpoints",
            "unet": "unets",
            "vae": "vaes",
            "clip": "clips",
            "clip_vision": "clip_visions",
            "background_removal": "background_removals",
        }
        per_node = self._cache.get("per_node_models")
        per_node_caps = self._cache.get("per_node_caps") or {}
        needs_nvfp4 = any(
            any(tok in str(req.get("model_name") or "").lower() for tok in ("nvfp4", "_fp4", "-fp4"))
            for req in requirements
        )
        if (
            isinstance(per_node, dict)
            and per_node
            and self._cache.get("comfyui_models") is available_models
        ):
            for _nid, nm in per_node.items():
                cap = per_node_caps.get(_nid, "")
                if needs_nvfp4 and cap and cap != "sm_120":
                    continue
                if all(
                    req["model_name"] in (nm.get(type_map[req["loader_type"]]) or ())
                    for req in requirements
                    if req["loader_type"] in type_map
                ):
                    return True
            logger.info(f"[MODEL_AVAILABILITY] {config_id}: No single healthy node holds all required models")
            return False

        for req in requirements:
            cat = type_map.get(req["loader_type"])
            if not cat:
                logger.warning(f"[MODEL_AVAILABILITY] {config_id}: Unknown loader type '{req['loader_type']}'")
                continue
            if req["model_name"] not in (available_models.get(cat) or ()):
                logger.info(
                    f"[MODEL_AVAILABILITY] {config_id}: Missing {req['loader_type']} model '{req['model_name']}'"
                )
                return False
        return True

    def _extract_chunk_requirements(self, chunk_path: Path) -> List[Dict[str, str]]:
        """
        Parse a chunk file to extract required models from workflow JSON.

        Args:
            chunk_path: Path to chunk JSON file

        Returns:
            List of required models:
            [
                {"loader_type": "checkpoint", "model_name": "flux2_dev_fp8mixed.safetensors"},
                {"loader_type": "clip", "model_name": "mistral_3_small_flux2_fp8.safetensors"},
                ...
            ]
        """
        try:
            with open(chunk_path, 'r', encoding='utf-8') as f:
                chunk_data = json.load(f)

            workflow = chunk_data.get("workflow", {})
            if not workflow:
                logger.warning(f"[MODEL_AVAILABILITY] No workflow found in {chunk_path.name}")
                return []

            return self._workflow_requirements(workflow)

        except FileNotFoundError:
            logger.error(f"[MODEL_AVAILABILITY] Chunk file not found: {chunk_path}")
            return []
        except json.JSONDecodeError as e:
            logger.error(f"[MODEL_AVAILABILITY] Invalid JSON in {chunk_path.name}: {e}")
            return []
        except Exception as e:
            logger.error(f"[MODEL_AVAILABILITY] Error parsing chunk {chunk_path.name}: {e}")
            return []

    @staticmethod
    def _workflow_requirements(workflow: Dict) -> List[Dict[str, str]]:
        """The models the loader nodes of a ComfyUI workflow name, as
        _extract_chunk_requirements returns them."""
        requirements = []

        # Iterate through workflow nodes
        for node_id, node_data in workflow.items():
            class_type = node_data.get("class_type")
            inputs = node_data.get("inputs", {})

            # CheckpointLoaderSimple
            if class_type == "CheckpointLoaderSimple":
                if "ckpt_name" in inputs:
                    requirements.append({
                        "loader_type": "checkpoint",
                        "model_name": inputs["ckpt_name"]
                    })

            # UNETLoader
            elif class_type == "UNETLoader":
                if "unet_name" in inputs:
                    requirements.append({
                        "loader_type": "unet",
                        "model_name": inputs["unet_name"]
                    })

            # VAELoader
            elif class_type == "VAELoader":
                if "vae_name" in inputs:
                    requirements.append({
                        "loader_type": "vae",
                        "model_name": inputs["vae_name"]
                    })

            # CLIPLoader
            elif class_type == "CLIPLoader":
                if "clip_name" in inputs:
                    requirements.append({
                        "loader_type": "clip",
                        "model_name": inputs["clip_name"]
                    })

            # CLIPVisionLoader
            elif class_type == "CLIPVisionLoader":
                if "clip_name" in inputs:
                    requirements.append({
                        "loader_type": "clip_vision",
                        "model_name": inputs["clip_name"]
                    })

            # LoadBackgroundRemovalModel
            elif class_type == "LoadBackgroundRemovalModel":
                if "bg_removal_name" in inputs:
                    requirements.append({
                        "loader_type": "background_removal",
                        "model_name": inputs["bg_removal_name"]
                    })

            # DualCLIPLoader
            elif class_type == "DualCLIPLoader":
                if "clip_name1" in inputs:
                    requirements.append({
                        "loader_type": "clip",
                        "model_name": inputs["clip_name1"]
                    })
                if "clip_name2" in inputs:
                    requirements.append({
                        "loader_type": "clip",
                        "model_name": inputs["clip_name2"]
                    })

            # TripleCLIPLoader
            elif class_type == "TripleCLIPLoader":
                if "clip_name1" in inputs:
                    requirements.append({
                        "loader_type": "clip",
                        "model_name": inputs["clip_name1"]
                    })
                if "clip_name2" in inputs:
                    requirements.append({
                        "loader_type": "clip",
                        "model_name": inputs["clip_name2"]
                    })
                if "clip_name3" in inputs:
                    requirements.append({
                        "loader_type": "clip",
                        "model_name": inputs["clip_name3"]
                    })

        return requirements


    def api_provider(self, config_id: str) -> Optional[str]:
        """The provider a config's output chunk sends its request to, or None
        for a config that runs here or whose chunk names none."""
        try:
            with open(self.config_dir / f"{config_id}.json", 'r', encoding='utf-8') as f:
                return self._api_provider_of(json.load(f))
        except Exception:
            return None

    def _api_provider_of(self, config_data: dict) -> Optional[str]:
        """`api_config.provider` of the config's output chunk, where that chunk
        is an api_output_chunk -- the type backend_router sends to a provider,
        with the key of the provider named here."""
        chunk_name = config_data.get("parameters", {}).get("OUTPUT_CHUNK")
        if not chunk_name:
            return None
        try:
            with open(self.chunk_dir / f"{chunk_name}.json", 'r', encoding='utf-8') as f:
                chunk = json.load(f)
        except Exception:
            return None
        if chunk.get("type") != "api_output_chunk":
            return None
        return (chunk.get("api_config") or {}).get("provider") or None

    async def check_config_availability(self, config_id: str) -> bool:
        """
        Check if all required models for a config are available.

        Args:
            config_id: Config ID (e.g., "flux2", "sd35_large")

        Returns:
            True if all required models are available, False otherwise
        """
        config_path = self.config_dir / f"{config_id}.json"

        try:
            # Load config
            with open(config_path, 'r', encoding='utf-8') as f:
                config_data = json.load(f)

            # Skip hidden configs (incomplete stubs), read the one way
            if config_is_hidden(config_data):
                return True

            # Route availability check by backend_type
            backend_type = config_data.get("meta", {}).get("backend_type")

            if backend_type in ("diffusers", "heartmula", "stable_audio"):
                gpu_status = await self.get_gpu_service_status()
                gpu_key = backend_type  # Keys match: "diffusers", "heartmula", "stable_audio"
                available = gpu_status.get(gpu_key, False)

                if available:
                    logger.info(f"[MODEL_AVAILABILITY] {config_id}: {backend_type} backend, available=True")
                    return True

                # Primary backend unavailable — check ComfyUI fallback via chunk meta
                output_chunk_name = config_data.get("parameters", {}).get("OUTPUT_CHUNK")
                if output_chunk_name:
                    fallback_available = await self._check_fallback_chunk(config_id, output_chunk_name)
                    if fallback_available:
                        logger.info(f"[MODEL_AVAILABILITY] {config_id}: {backend_type} unavailable, ComfyUI fallback available")
                        return True

                logger.info(f"[MODEL_AVAILABILITY] {config_id}: {backend_type} backend unavailable, no fallback")
                return False

            elif backend_type and backend_type not in ("comfyui", "comfyui_legacy"):
                # Cloud APIs and code-based backends (mammouth, openai, config_model,
                # python). A cloud config reaches its model through the provider its
                # chunk names. It is reported unavailable without a key there and,
                # for a provider whose entry names the LiteLLM account API, also
                # with a key the provider refuses, with a
                # budget used up that the provider names (budget_exceeded), or with
                # one that services/provider_account.py judges used up. The
                # code-based ones name no
                # provider and stay available. The account check is imported here,
                # in the function (tests/test_provider_account.py).
                from my_app.services import provider_account
                provider_name = self._api_provider_of(config_data)
                if provider_name and not provider_account.usable(provider_name):
                    self.account_missing.add(config_id)
                    self.account_provider[config_id] = provider_name
                    logger.info(
                        f"[MODEL_AVAILABILITY] {config_id}: no usable {provider_name} account "
                        f"(no key, key refused, or no credit), available=False"
                    )
                    return False
                logger.info(f"[MODEL_AVAILABILITY] {config_id}: {backend_type} backend, marking available")
                return True

            # Fall through to ComfyUI check for backend_type == "comfyui", "comfyui_legacy", or None

            # Extract OUTPUT_CHUNK reference
            output_chunk = config_data.get("parameters", {}).get("OUTPUT_CHUNK")
            if not output_chunk:
                logger.warning(f"[MODEL_AVAILABILITY] {config_id}: No OUTPUT_CHUNK found")
                return False

            # Load chunk and extract requirements. The Latent Lab's ComfyUI
            # chunks are Python and build their graph at run time; what it
            # loads is read from schemas/engine/comfyui_chunk_support.py.
            chunk_path = self.chunk_dir / f"{output_chunk}.json"
            if chunk_path.exists():
                requirements = self._extract_chunk_requirements(chunk_path)
            elif (self.chunk_dir / f"{output_chunk}.py").exists():
                # A chunk with a graph of its own names the graph's module.
                graph = self._load_chunk_meta(output_chunk).get("graph")
                if graph:
                    loaders = importlib.import_module(f"my_app.services.{graph}").loaders()
                else:
                    from schemas.engine.comfyui_chunk_support import latent_lab_loaders
                    loaders = await latent_lab_loaders(
                        config_data.get("parameters", {}).get("backbone"))
                requirements = self._workflow_requirements(loaders)
            else:
                logger.error(f"[MODEL_AVAILABILITY] {config_id}: chunk {output_chunk} not found")
                return False
            # The model that writes the adaption is as much a condition of this
            # config as the one that makes the picture.
            adaption_chunk = config_data.get("meta", {}).get("adaption_chunk")
            if adaption_chunk:
                requirements = requirements + self._extract_chunk_requirements(
                    self.chunk_dir / f"{adaption_chunk}.json")

            if not requirements:
                logger.warning(f"[MODEL_AVAILABILITY] {config_id}: No model requirements found in chunk {output_chunk}")
                # If no requirements, assume available (might be a non-model chunk)
                return True

            # Get available models from ComfyUI
            available_models = await self.get_comfyui_models()
            if not self._requirements_satisfied(config_id, requirements, available_models):
                return False

            logger.info(f"[MODEL_AVAILABILITY] {config_id}: All models available")
            return True

        except FileNotFoundError:
            logger.error(f"[MODEL_AVAILABILITY] Config not found: {config_path}")
            return False
        except Exception as e:
            logger.error(f"[MODEL_AVAILABILITY] Error checking {config_id}: {e}")
            return False

    async def check_all_configs(self) -> Dict[str, bool]:
        """
        Check availability for all output configs.

        Returns:
            Dictionary mapping config_id to availability:
            {"flux2": true, "sd35_large": true, "wan22_video": false, ...}
        """
        availability = {}

        if not self.config_dir.exists():
            logger.error(f"[MODEL_AVAILABILITY] Config directory not found: {self.config_dir}")
            return availability

        # List all config files
        config_files = list(self.config_dir.glob("*.json"))
        logger.info(f"[MODEL_AVAILABILITY] Checking {len(config_files)} configs...")

        # Check each config
        for config_file in config_files:
            config_id = config_file.stem
            try:
                is_available = await self.check_config_availability(config_id)
                availability[config_id] = is_available
            except Exception as e:
                logger.error(f"[MODEL_AVAILABILITY] Error checking {config_id}: {e}")
                availability[config_id] = False

        available_count = sum(1 for v in availability.values() if v)
        logger.info(
            f"[MODEL_AVAILABILITY] Result: {available_count}/{len(availability)} configs available"
        )

        return availability


def clear_availability_caches() -> None:
    """Reset ComfyUI and station availability caches immediately when pool
    node health or worker inventories change."""
    ModelAvailabilityService._cache["timestamp"] = None
    ModelAvailabilityService._cache["per_node_models"] = None
    ModelAvailabilityService._cache["failed_at"] = None
    ModelAvailabilityService._gpu_cache["timestamp"] = None
