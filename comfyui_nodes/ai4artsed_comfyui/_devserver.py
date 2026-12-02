"""
The nodes' LLM calls go through the DevServer, which acts as their LLM proxy:
POST /api/chat/proxy resolves the model, holds the keys and
the provider table, and applies the fallback the settings page regulates
(the "as fallback" box per provider column, read by
build_model_candidate_chain for every role-based call). A node knows no
provider, no key and no model id.

A model dropdown offers the node's role on the platform first,
"platform/<ROLE>" (platform/STAGE2_INTERCEPTION_MODEL, ...): the settings'
model for that job, with the settings' fallback chain behind it. Then every
model this installation offers (GET /api/chat/models), by the id the
DevServer wants; such a model runs exactly, one attempt, no fallback, the
platform's rule for a model picked by hand.

Where the DevServer answers: AI4ARTSED_MACHINE_URL, else
AI4ARTSED_DEVSERVER_URL, else its machine listener at
http://127.0.0.1:<PORT + 10>, PORT being the variable server.py reads, with
config.py's default (17802, the development port). The machine listener
(devserver/my_app/utils/machine_listener.py, UCD-615 Stage 2) serves these
two routes on threads of its own, so a node's call is not queued behind the
browsers' streams. The DevServer passes both URLs to the ComfyUI it starts
(comfyui_manager.py), and the ComfyUI unit of install_systemd_services.sh
sets AI4ARTSED_MACHINE_URL; a ComfyUI started otherwise in production needs
one of the variables set.
"""

import os
import threading
import time

import requests

ROLE_PREFIX = "platform/"
_DEFAULT_PORT = "17802"
# devserver/config.py MACHINE_PORT_OFFSET.
_MACHINE_PORT_OFFSET = 10

# The model list is read at ComfyUI's start and at every validation, and
# ComfyUI waits for it each time. It is kept in memory: a list the DevServer
# gave is used for CHAT_MODELS_TTL_S, and a DevServer that did not answer is
# not asked again for CHAT_MODELS_RETRY_S. Connect and read are bounded
# (CHAT_MODELS_TIMEOUT), so a DevServer that is down or busy costs ComfyUI's
# start at most these seconds once, not five seconds per node.
CHAT_MODELS_TIMEOUT = (1.5, 2.0)
CHAT_MODELS_TTL_S = 300.0
CHAT_MODELS_RETRY_S = 30.0
# The list the dropdowns offer where the DevServer has given none yet: no
# model ids of its own. The node's role is always offered (model_choices), and
# a list of ids written here would be a second place naming the
# installation's models, next to the DevServer's.
FALLBACK_CHAT_MODELS = ()

_models_lock = threading.Lock()
_models = {"ids": None, "at": 0.0, "failed_at": None}


def devserver_url():
    url = (os.environ.get("AI4ARTSED_MACHINE_URL", "").strip()
           or os.environ.get("AI4ARTSED_DEVSERVER_URL", "").strip())
    if not url:
        port = int(os.environ.get("PORT", _DEFAULT_PORT)) + _MACHINE_PORT_OFFSET
        url = f"http://127.0.0.1:{port}"
    return url.rstrip("/")


def _cached_models():
    ids = _models["ids"]
    return list(ids) if ids is not None else list(FALLBACK_CHAT_MODELS)


def fetch_chat_models():
    """The ids of the models the DevServer offers (GET /api/chat/models), from
    memory where it can be.

    A list younger than CHAT_MODELS_TTL_S is answered as it is. Otherwise the
    DevServer is asked, by one caller at a time: a second caller meanwhile
    gets what memory holds. Where it does not answer, the last list it gave
    stands (or FALLBACK_CHAT_MODELS), with a line on the console, and it is
    not asked again for CHAT_MODELS_RETRY_S."""
    now = time.monotonic()
    if _models["ids"] is not None and now - _models["at"] < CHAT_MODELS_TTL_S:
        return list(_models["ids"])
    failed_at = _models["failed_at"]
    if failed_at is not None and now - failed_at < CHAT_MODELS_RETRY_S:
        return _cached_models()
    if not _models_lock.acquire(blocking=False):
        return _cached_models()
    try:
        url = devserver_url()
        try:
            response = requests.get(f"{url}/api/chat/models", timeout=CHAT_MODELS_TIMEOUT)
            response.raise_for_status()
            ids = [m["id"] for m in response.json().get("models", []) if m.get("id")]
        except Exception as e:
            _models["failed_at"] = time.monotonic()
            kept = _cached_models()
            print(f"[AI4ArtsEd nodes] DevServer at {url} did not list its models ({e}); "
                  f"the dropdowns keep {len(kept)} model(s) from memory, asked again in "
                  f"{CHAT_MODELS_RETRY_S:.0f}s")
            return kept
        _models.update(ids=tuple(ids), at=time.monotonic(), failed_at=None)
        return list(ids)
    finally:
        _models_lock.release()


def model_choices(role):
    """What a node's model dropdown offers, read at ComfyUI's start and again
    at every validation: the node's role, then the DevServer's list
    (fetch_chat_models). Where the DevServer has not answered yet, the role
    alone; the node still registers, and a workflow naming a model id then
    fails ComfyUI's validation until the DevServer is up."""
    return [f"{ROLE_PREFIX}{role}"] + fetch_chat_models()


def chat(node_label, messages, model, temperature=None, image_b64=None):
    """One LLM call through the DevServer: (content, model_used). Raises with
    the DevServer's answer where the call failed; no other model answers in a
    node's place, and no error text goes downstream as the result. No read
    timeout on the call (rule 5), a connect timeout only.

    A node runs inside ComfyUI's executor, and the DevServer runs a local
    model BY ComfyUI, one prompt at a time (ai4artsed_local_llm): a prompt it
    queued for this call would wait behind the one this node is part of. So
    the call says where it runs from ("runs_inside_comfyui"), and where the
    DevServer's chain reaches a local model it answers with the instruction
    to run it here ("run_in_caller": the model's folder, the messages as the
    chain fitted them, the picture where the model reads one), and the node
    runs it with the runner the DevServer's own calls go through."""
    url = devserver_url()
    payload = {"messages": messages, "model": model, "runs_inside_comfyui": True}
    if temperature is not None:
        payload["temperature"] = temperature
    if image_b64:
        payload["image_b64"] = image_b64
    try:
        response = requests.post(f"{url}/api/chat/proxy", json=payload, timeout=(10, None))
    except requests.RequestException as e:
        raise Exception(f"[{node_label}] DevServer at {url} not reached: {e}")
    if response.status_code != 200:
        try:
            detail = response.json().get("error") or response.text
        except Exception:
            detail = response.text
        raise Exception(f"[{node_label}] DevServer answered {response.status_code} for {model}: {detail}")
    data = response.json()
    local = data.get("run_in_caller")
    if local:
        from ._local_llm import generate
        answer = generate(
            local["llm_name"], messages=local["messages"],
            images=[local["image_b64"]] if local.get("image_b64") else None,
            temperature=0.7 if temperature is None else float(temperature))
        return answer["content"], data.get("model_used", model)
    return data.get("content", ""), data.get("model_used", model)
