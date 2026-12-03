"""
ComfyUI Manager — Process lifecycle management

Architecture:
    - Health check via GET /system_stats on configured executor node(s)
    - Auto-start via 2_start_comfyui.sh strictly limited to nodes with is_local == True
    - Singleton with double-check locking
"""

import asyncio
import logging
import os
import subprocess
import threading
import time
from pathlib import Path
from typing import List, Optional
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


class ComfyUIManager:
    """Manages ComfyUI lifecycle: startup, health checks, auto-recovery.

    Design Pattern: Singleton with lazy initialization.
    Thread Safety: one threading.Lock for concurrent startup attempts. The
    callers run on loops of their own (asyncio.run per Flask or pool
    thread), and an asyncio.Lock holds within one loop only.

    Multi-node rule (Phase A ExecutorPool): automatic process management runs
    EXCLUSIVELY for executor nodes configured with `is_local == True`. Remote
    or externally managed nodes (`is_local == False`) are health-checked over
    HTTP and never started locally.
    """

    def __init__(self):
        try:
            from config import (
                COMFYUI_PORT,
                COMFYUI_AUTO_START,
                COMFYUI_STARTUP_TIMEOUT,
                COMFYUI_HEALTH_CHECK_INTERVAL,
                BASE_DIR,
            )
            self.comfyui_port = int(COMFYUI_PORT)
            self._auto_start_enabled = COMFYUI_AUTO_START
            self._startup_timeout = COMFYUI_STARTUP_TIMEOUT
            self._health_check_interval = COMFYUI_HEALTH_CHECK_INTERVAL
            self._base_dir = BASE_DIR

        except ImportError as e:
            logger.error(f"[COMFYUI-MANAGER] Failed to import config: {e}")
            self.comfyui_port = 17804
            self._auto_start_enabled = True
            self._startup_timeout = 120
            self._health_check_interval = 2.0
            self._base_dir = Path(__file__).parent.parent.parent.parent

        self._startup_lock = threading.Lock()
        self._is_starting = False

        logger.info(
            f"[COMFYUI-MANAGER] Initialized (port={self.comfyui_port}, "
            f"auto_start={self._auto_start_enabled})"
        )

    def _configured_nodes(self) -> List:
        try:
            from config import load_executor_nodes
            return load_executor_nodes()
        except Exception as e:
            logger.debug(f"[COMFYUI-MANAGER] Falling back to default local-0 node: {e}")
            from types import SimpleNamespace
            return [
                SimpleNamespace(
                    id="local-0",
                    url=f"http://127.0.0.1:{self.comfyui_port}",
                    is_local=True,
                    vram_budget_mb=None,
                    worker_secret_env=None,
                    worker_token=lambda: "",
                )
            ]

    def local_nodes(self) -> List:
        """Return only executor nodes with `is_local == True`."""
        return [n for n in self._configured_nodes() if bool(getattr(n, "is_local", False))]

    async def ensure_comfyui_available(self, node_id: Optional[str] = None) -> bool:
        """Ensure at least one executor node (or a specific `node_id`) is healthy.

        Starts a local ComfyUI process ONLY when the target (or pool fallback)
        has `is_local == True` and `COMFYUI_AUTO_START` is enabled.
        """
        nodes = self._configured_nodes()
        if node_id is not None:
            target = next((n for n in nodes if n.id == node_id), None)
            if target is None:
                logger.warning(f"[COMFYUI-MANAGER] Unknown executor node '{node_id}'")
                return False
            if await self.is_node_healthy(target):
                return True
            if not getattr(target, "is_local", False):
                logger.warning(
                    f"[COMFYUI-MANAGER] Node '{target.id}' ({target.url}) has is_local=False; "
                    f"skipping local process start"
                )
                return False
            local_targets = [target]
        else:
            if await self.is_healthy():
                return True
            local_targets = [n for n in nodes if getattr(n, "is_local", False)]
            if not local_targets:
                logger.warning(
                    "[COMFYUI-MANAGER] No healthy executor node and no node has is_local=True; "
                    "skipping local process start"
                )
                return False

        if not self._auto_start_enabled:
            logger.warning("[COMFYUI-MANAGER] Auto-start disabled, ComfyUI not available")
            return False

        while not self._startup_lock.acquire(blocking=False):
            await asyncio.sleep(self._health_check_interval)
        try:
            if node_id is not None:
                if await self.is_node_healthy(local_targets[0]):
                    return True
            elif await self.is_healthy():
                logger.info("[COMFYUI-MANAGER] Another thread started ComfyUI")
                return True

            # Auto-start manages the primary local node (e.g. local-0 on 17804);
            # additional workers on a shared GPU (such as :17805) are started
            # deliberately by operations when enabled.
            primary_local = local_targets[0]
            logger.warning(
                f"[COMFYUI-MANAGER] ComfyUI node '{primary_local.id}' not available, starting..."
            )
            return await self._start_comfyui(primary_local)
        finally:
            self._startup_lock.release()

    async def is_node_healthy(self, node) -> bool:
        """Check whether a specific executor node responds on GET /system_stats."""
        try:
            from my_app.services.comfyui_ws_client import get_comfyui_ws_client
            client = get_comfyui_ws_client(node)
            return await client.health_check()
        except TypeError:
            # Transitional compatibility before get_comfyui_ws_client accepts `node`
            from my_app.services.comfyui_ws_client import get_comfyui_ws_client
            client = get_comfyui_ws_client()
            return await client.health_check()
        except Exception as e:
            logger.debug(f"[COMFYUI-MANAGER] Health check failed for {getattr(node, 'id', node)}: {e}")
            return False

    async def is_healthy(self) -> bool:
        """True if at least one configured executor node is responsive."""
        nodes = self._configured_nodes()
        if not nodes:
            return False
        results = await asyncio.gather(
            *(self.is_node_healthy(n) for n in nodes),
            return_exceptions=True,
        )
        return any(r is True for r in results)

    async def _start_comfyui(self, node=None) -> bool:
        """Execute startup script for an `is_local == True` node and wait for ready state."""
        if node is not None and not getattr(node, "is_local", False):
            logger.warning(
                f"[COMFYUI-MANAGER] Refusing _start_comfyui for non-local node '{getattr(node, 'id', '')}'"
            )
            return False
        try:
            self._is_starting = True

            script_path = self._get_startup_script_path()
            if not script_path.exists():
                logger.error(f"[COMFYUI-MANAGER] Startup script not found: {script_path}")
                logger.error("[COMFYUI-MANAGER] Please start ComfyUI manually")
                return False

            logger.info(f"[COMFYUI-MANAGER] Starting ComfyUI via: {script_path}")

            from my_app.utils.machine_listener import child_environment
            env = dict(child_environment())
            if node is not None:
                parsed = urlparse(getattr(node, "url", "") or "")
                if parsed.port:
                    env["COMFYUI_PORT"] = str(parsed.port)
                budget_mb = getattr(node, "vram_budget_mb", None)
                if budget_mb is not None and float(budget_mb) > 0:
                    env["AI4ARTSED_VRAM_BUDGET_MB"] = str(int(round(float(budget_mb))))
                secret_env = getattr(node, "worker_secret_env", None)
                if secret_env:
                    secret_val = (os.environ.get(str(secret_env)) or "").strip()
                    if secret_val:
                        env["AI4ARTSED_WORKER_SECRET"] = secret_val

            process = subprocess.Popen(
                [str(script_path)],
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                cwd=script_path.parent,
                start_new_session=True,
            )

            logger.info(f"[COMFYUI-MANAGER] ComfyUI process started (PID: {process.pid})")

            ready = await self._wait_for_ready(node=node)
            if ready:
                from my_app.services import gpu_card
                gpu_card.reset_cache()
            return ready

        except Exception as e:
            logger.error(f"[COMFYUI-MANAGER] Startup failed: {e}")
            import traceback
            traceback.print_exc()
            return False
        finally:
            self._is_starting = False

    async def _wait_for_ready(self, node=None) -> bool:
        """Poll health endpoint until ready or timeout."""
        start_time = time.time()
        logger.info(
            f"[COMFYUI-MANAGER] Waiting for ComfyUI (timeout: {self._startup_timeout}s)..."
        )

        while True:
            elapsed = time.time() - start_time

            if elapsed > self._startup_timeout:
                logger.error(f"[COMFYUI-MANAGER] Startup timeout after {self._startup_timeout}s")
                return False

            healthy = (
                await self.is_node_healthy(node)
                if node is not None
                else await self.is_healthy()
            )
            if healthy:
                logger.info(f"[COMFYUI-MANAGER] ComfyUI ready! (took {elapsed:.1f}s)")
                return True

            logger.debug(f"[COMFYUI-MANAGER] Still waiting... ({elapsed:.1f}s elapsed)")
            await asyncio.sleep(self._health_check_interval)

    def _get_startup_script_path(self) -> Path:
        """Resolve path to 2_start_comfyui.sh."""
        return self._base_dir / "2_start_comfyui.sh"

    def is_starting(self) -> bool:
        """Check if ComfyUI is currently in startup process."""
        return self._is_starting


# Singleton
_comfyui_manager: Optional[ComfyUIManager] = None


def get_comfyui_manager() -> ComfyUIManager:
    """Get singleton ComfyUI Manager instance."""
    global _comfyui_manager
    if _comfyui_manager is None:
        _comfyui_manager = ComfyUIManager()
    return _comfyui_manager
