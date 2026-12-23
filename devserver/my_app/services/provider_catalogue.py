"""What a provider lists for the key held here: its model catalogue, live.

The settings page offers these lists under the fields that name a language
model (GET /api/settings/provider-models/<provider>). An entry's id is the path as
the provider publishes it, verbatim: 'anthropic/claude-sonnet-5.6' at
OpenRouter, 'mistral-large-4-0' at Mistral. scripts/build_model_providers.py
reads the same catalogues for the committed reach list.

The catalogue is asked with the key, on the host the requests go to
(config/llm_providers.json), so it holds what THIS key reaches there.
OpenRouter leaves out what the account's own rules exclude, such as a model
without a zero-data-retention endpoint where the account requires one.
"""
import hashlib
import logging
import threading
import time
from typing import Dict, List, Optional, Tuple

import requests

from my_app.services.llm_providers import MESSAGES, credentials, provider

logger = logging.getLogger(__name__)

CONNECT_TIMEOUT = 10
# How long a catalogue stands: as long as a reading of an account does
# (services/provider_account.py).
CATALOGUE_TTL_SECONDS = 300

_lock = threading.Lock()
# provider -> (when it was read, fingerprint of the key it was read with, entries)
_catalogues: Dict[str, Tuple[float, str, List[dict]]] = {}


def _writes_text(item: dict) -> bool:
    """Whether the catalogue describes a model that answers a chat with text.

    OpenRouter names the output modalities, Mistral a chat capability; the
    embedding, OCR and speech models of a catalogue are told apart by them. A
    catalogue that says nothing leaves the question open, and the model stays.
    """
    architecture = item.get("architecture")
    outputs = architecture.get("output_modalities") if isinstance(architecture, dict) else None
    if isinstance(outputs, list) and outputs:
        return "text" in outputs
    capabilities = item.get("capabilities")
    if isinstance(capabilities, dict) and isinstance(capabilities.get("completion_chat"), bool):
        return capabilities["completion_chat"]
    return True


def fetch(name: str) -> Tuple[Optional[List[dict]], str]:
    """(entries, reason), asked now: one {"id", "text"} per listed model.
    Entries are None where the catalogue did not arrive, and the reason says why."""
    entry = provider(name) or {}
    if not entry.get("key_file"):
        # Bedrock: its credentials live with the AWS SDK, and it has no
        # catalogue of this shape.
        return None, "keeps no key file and has no catalogue of this kind"
    try:
        api_url, key = credentials(name, quiet=True)
        key = key.strip()
    except Exception as e:  # noqa: BLE001
        return None, f"credentials unreadable: {e}"
    if not key:
        return None, "no credential on this machine"

    if entry.get("dialect") == MESSAGES:
        # Twenty entries a page unless asked for more, a thousand at most
        # (platform.claude.com/docs/en/api/models/list).
        url = api_url.rsplit("/messages", 1)[0] + "/models?limit=1000"
        headers = {"x-api-key": key, "anthropic-version": "2023-06-01"}
    else:
        url = api_url.rsplit("/chat/completions", 1)[0] + "/models"
        headers = {"Authorization": f"Bearer {key}"}

    try:
        r = requests.get(url, headers=headers, timeout=(CONNECT_TIMEOUT, None))
    except requests.exceptions.InvalidHeader:
        # The message of this one quotes the header, and the key with it.
        return None, "the stored key holds characters no request can carry"
    except Exception as e:  # noqa: BLE001
        return None, f"catalogue unreachable: {e}"
    if not r.ok:
        return None, f"catalogue answered HTTP {r.status_code}"
    try:
        data = r.json()
    except Exception as e:  # noqa: BLE001
        return None, f"catalogue is not JSON: {e}"

    items = data.get("data") if isinstance(data, dict) else data
    if not isinstance(items, list):
        return None, "catalogue carries no list"
    out, seen = [], set()
    for item in items:
        path = item.get("id") if isinstance(item, dict) else item
        if not isinstance(path, str) or not path or path in seen:
            continue
        seen.add(path)
        out.append({"id": path, "text": _writes_text(item) if isinstance(item, dict) else True})
    return out, ""


def _key_mark(name: str) -> str:
    try:
        key = credentials(name, quiet=True)[1]
    except Exception:  # noqa: BLE001
        key = ""
    return hashlib.sha256(key.encode()).hexdigest()


def catalogue(name: str) -> Tuple[Optional[List[dict]], str]:
    """`fetch`, kept for CATALOGUE_TTL_SECONDS per provider and key. An answer
    that did not arrive is not kept: the next caller asks again. Neither is one
    during which the key was replaced: whose list it is, nobody can say."""
    mark = _key_mark(name)
    with _lock:
        held = _catalogues.get(name)
    if held and held[1] == mark and time.monotonic() - held[0] < CATALOGUE_TTL_SECONDS:
        return held[2], ""
    entries, reason = fetch(name)
    if entries is None:
        logger.warning(f"[CATALOGUE] {name}: {reason}")
        return None, reason
    if _key_mark(name) == mark:
        with _lock:
            _catalogues[name] = (time.monotonic(), mark, entries)
    return entries, ""
