"""
Text Client — the tokenizer and live-text control doors of the Latent Text Lab.

Tokenizer and encoder-row calls are routed to a healthy executor node carrying
the requested snapshot/encoder (preferring `local-0`), with worker-token headers
attached when configured. Live-text control calls (`live_controls`) route via
`comfyui_ws_client.binding_for_run(run_id)` to the exact worker running `run_id`.
"""

import logging
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)


class TextClient:
    """The tokenizer and live-control doors on ComfyUI's HTTP routes."""

    def __init__(self):
        from config import GPU_SERVICE_TIMEOUT
        self.timeout = (min(GPU_SERVICE_TIMEOUT, 60), None)
        logger.info(f"[TEXT-CLIENT] Initialized: timeout={self.timeout[0]}s connect")

    @staticmethod
    def _comfyui_url() -> str:
        from my_app.services.comfyui_ws_client import select_healthy_comfyui_target
        _nid, url, _hdrs = select_healthy_comfyui_target()
        return url

    @staticmethod
    def _target(
        *,
        model_id: Optional[str] = None,
        encoder: Optional[str] = None,
    ) -> Tuple[str, Dict[str, str]]:
        from my_app.services.comfyui_ws_client import select_healthy_comfyui_target
        _nid, url, hdrs = select_healthy_comfyui_target(model_id=model_id, encoder=encoder)
        return url, hdrs

    def _comfyui(
        self,
        method: str,
        path: str,
        data: Optional[dict] = None,
        *,
        base_url: Optional[str] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Optional[dict]:
        """One call to the node package's routes on ComfyUI."""
        import requests
        from my_app.services.comfyui_ws_client import worker_headers_for

        target_base = (base_url or self._comfyui_url()).rstrip("/")
        req_headers = headers if headers is not None else worker_headers_for(target_base)
        url = f"{target_base}{path}"
        req_kw: Dict[str, Any] = {"timeout": (self.timeout[0], 30)}
        if req_headers:
            req_kw["headers"] = req_headers
        try:
            if method == "GET":
                resp = requests.get(url, **req_kw)
            else:
                resp = requests.post(url, json=data, **req_kw)
        except requests.ConnectionError as e:
            logger.error(f"[TEXT-CLIENT] Nothing answers at {url}: {e}")
            return {"error": "Nothing answers where ComfyUI should be — it is down, or bound to another address.",
                    "http_status": 503}
        except requests.Timeout as e:
            logger.error(f"[TEXT-CLIENT] ComfyUI gave no answer on {path} within 30 s: {e}")
            return {"error": f"ComfyUI gave no answer on {path} within 30 s.", "http_status": 504}
        except requests.RequestException as e:
            logger.error(f"[TEXT-CLIENT] Request to ComfyUI failed: {e}")
            return {"error": f"The request to ComfyUI broke on {path}: {e}"}
        try:
            body = resp.json()
        except ValueError:
            logger.error(f"[TEXT-CLIENT] {path} answered {resp.status_code} with a body that is no JSON")
            if resp.status_code in (404, 405):
                return {"error": f"ComfyUI has no route at {path}: the node package did not register "
                                 f"its routes (ComfyUI answered {resp.status_code}).",
                        "http_status": resp.status_code}
            return {"error": f"ComfyUI answered {path} with {resp.status_code} and a body this client "
                             f"can read as no JSON.",
                    "http_status": resp.status_code}
        if not resp.ok and isinstance(body, dict) and "state" in body:
            return {**body, "http_status": resp.status_code}
        if not resp.ok:
            said = body.get("error") if isinstance(body, dict) else None
            logger.error(f"[TEXT-CLIENT] {path} answered {resp.status_code}: {said or '(no reason)'}")
            return {"error": said or f"ComfyUI answered {path} with {resp.status_code}",
                    "http_status": resp.status_code}
        if isinstance(body, dict):
            return body
        return {"error": f"ComfyUI answered {path} with {resp.status_code} and a body that is no object.",
                "http_status": 502}

    def live_controls(
        self,
        run_id: str,
        controls: Optional[Dict[str, Any]] = None,
        *,
        queued_owner_exists: bool = False,
    ) -> Optional[dict]:
        """Route `POST /ai4artsed/llm/live/{run_id}` to the exact worker assigned to `run_id`.
        If the run is still queued in ExecutorPool (`queued_owner_exists=True` and not yet
        bound to a slot), heartbeats succeed immediately and slider controls are queued."""
        from my_app.services.comfyui_ws_client import (
            binding_for_run,
            stash_pending_live_controls,
        )

        payload = dict(controls or {})
        binding = binding_for_run(run_id)
        if binding is not None:
            _node_id, node_url, hdrs = binding
            return self._comfyui(
                "POST",
                f"/ai4artsed/llm/live/{run_id}",
                payload,
                base_url=node_url,
                headers=hdrs,
            )
        if queued_owner_exists:
            if payload:
                stash_pending_live_controls(run_id, payload)
            return {"state": "queued"}
        return self._comfyui("POST", f"/ai4artsed/llm/live/{run_id}", payload)

    async def tokenize(self, text: str, model_id: str) -> Dict[str, Any]:
        """Tokenize `text` on a healthy node with `model_id` installed (preferring `local-0`)."""
        import asyncio
        url, hdrs = self._target(model_id=model_id)
        return await asyncio.to_thread(
            lambda: self._comfyui(
                "POST",
                "/ai4artsed/text/tokenize",
                {"text": text, "model_id": model_id},
                base_url=url,
                headers=hdrs,
            )
        )

    def _tokenizer_facts_sync(self, model_ids: List[str]) -> Dict[str, Any]:
        ids = list(model_ids)
        url, hdrs = self._target(model_id=ids[0] if len(ids) == 1 else None)
        primary = self._comfyui(
            "POST",
            "/ai4artsed/text/tokenizer-facts",
            {"model_ids": ids},
            base_url=url,
            headers=hdrs,
        )
        if not isinstance(primary, dict) or "error" in primary:
            return primary or {"error": "No answer from ComfyUI", "http_status": 502}

        missing = [
            mid for mid in ids
            if not (isinstance(primary.get(mid), dict) and primary[mid].get("available"))
        ]
        if not missing:
            return primary

        # Union across additional healthy nodes if they hold any missing snapshot
        try:
            from my_app.services.gpu_gate import get_gpu_gate
            gate = get_gpu_gate()
            tried = {url.rstrip("/")}
            for mid in list(missing):
                if isinstance(primary.get(mid), dict) and primary[mid].get("available"):
                    continue
                picked = gate.select_healthy_node(model_id=mid)
                if picked is None:
                    continue
                _nid, alt_url, alt_hdrs = picked
                norm_alt = alt_url.rstrip("/")
                if norm_alt in tried:
                    continue
                tried.add(norm_alt)
                alt = self._comfyui(
                    "POST",
                    "/ai4artsed/text/tokenizer-facts",
                    {"model_ids": missing},
                    base_url=norm_alt,
                    headers=alt_hdrs,
                )
                if isinstance(alt, dict) and "error" not in alt:
                    for k, v in alt.items():
                        if isinstance(v, dict) and v.get("available"):
                            primary[k] = v
        except Exception:
            pass
        return primary

    async def tokenizer_facts(self, model_ids: List[str]) -> Dict[str, Any]:
        import asyncio
        return await asyncio.to_thread(self._tokenizer_facts_sync, list(model_ids))

    async def encoder_rows(self, text: str, t5_min_length: int) -> Dict[str, Any]:
        import asyncio
        url, hdrs = self._target(encoder="t5")
        return await asyncio.to_thread(
            lambda: self._comfyui(
                "POST",
                "/ai4artsed/text/encoder-rows",
                {"text": text, "t5_min_length": int(t5_min_length)},
                base_url=url,
                headers=hdrs,
            )
        )


_client: Optional[TextClient] = None


def get_text_client() -> TextClient:
    """Get TextClient singleton."""
    global _client
    if _client is None:
        _client = TextClient()
    return _client
