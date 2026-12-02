"""
Where the ComfyUI nodes reach the DevServer, and how often they ask it for its
model list (comfyui_nodes/ai4artsed_comfyui/_devserver.py, UCD-615 Stage 2).

The nodes' dropdowns read `GET /api/chat/models` at ComfyUI's start and at
every validation. Until Stage 2 each read waited up to five seconds on a
DevServer that did not answer, once per node. The list is now kept in memory:
a list the DevServer gave stands for CHAT_MODELS_TTL_S, a DevServer that did
not answer is not asked again for CHAT_MODELS_RETRY_S, one caller asks at a
time, and connect and read are bounded by CHAT_MODELS_TIMEOUT.

The calls go to the machine listener (devserver/my_app/utils/machine_listener.py)
first: AI4ARTSED_MACHINE_URL, then AI4ARTSED_DEVSERVER_URL, then the public
port plus config.MACHINE_PORT_OFFSET.

The module is loaded fresh from its file for every test, so no test sees the
memory of another. Nothing is sent over the network: `requests.get` is
replaced.
"""
import threading
import types

import pytest

import config
from file_modules import REPO, load_module

MODULE = REPO / "comfyui_nodes" / "ai4artsed_comfyui" / "_devserver.py"


@pytest.fixture
def nodes(monkeypatch):
    for name in ("AI4ARTSED_MACHINE_URL", "AI4ARTSED_DEVSERVER_URL", "PORT"):
        monkeypatch.delenv(name, raising=False)
    module = load_module("ai4artsed_nodes_devserver_under_test", MODULE)
    clock = types.SimpleNamespace(now=1000.0)
    monkeypatch.setattr(module, "time", types.SimpleNamespace(monotonic=lambda: clock.now))
    module.clock = clock
    return module


class Answer:
    def __init__(self, ids=None, fail=None):
        self.ids = ids or []
        self.fail = fail

    def raise_for_status(self):
        if self.fail:
            raise self.fail

    def json(self):
        return {"models": [{"id": i} for i in self.ids]}


def asking(module, monkeypatch, answer):
    """Replace requests.get; return the list of (url, timeout) it was called with."""
    calls = []

    def get(url, timeout=None):
        calls.append((url, timeout))
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(module.requests, "get", get)
    return calls


# ---------------------------------------------------------------------------
# Where the DevServer answers

def test_the_machine_url_comes_first(nodes, monkeypatch):
    monkeypatch.setenv("AI4ARTSED_MACHINE_URL", "http://127.0.0.1:17811/")
    monkeypatch.setenv("AI4ARTSED_DEVSERVER_URL", "http://127.0.0.1:17801")
    assert nodes.devserver_url() == "http://127.0.0.1:17811"


def test_the_devserver_url_where_no_machine_url_is_set(nodes, monkeypatch):
    monkeypatch.setenv("AI4ARTSED_DEVSERVER_URL", "http://127.0.0.1:17801")
    assert nodes.devserver_url() == "http://127.0.0.1:17801"


def test_the_machine_listener_beside_the_public_port_where_neither_is_set(nodes, monkeypatch):
    assert nodes.devserver_url() == "http://127.0.0.1:17812"
    monkeypatch.setenv("PORT", "17801")
    assert nodes.devserver_url() == "http://127.0.0.1:17811"


def test_the_offset_is_the_devservers(nodes):
    assert nodes._MACHINE_PORT_OFFSET == config.MACHINE_PORT_OFFSET
    assert int(nodes._DEFAULT_PORT) == config.PORT


# ---------------------------------------------------------------------------
# The model list, from memory where it can be

def test_a_given_list_stands_for_its_window(nodes, monkeypatch):
    calls = asking(nodes, monkeypatch, Answer(["a", "b"]))
    assert nodes.fetch_chat_models() == ["a", "b"]
    nodes.clock.now += nodes.CHAT_MODELS_TTL_S - 1
    assert nodes.fetch_chat_models() == ["a", "b"]
    assert len(calls) == 1
    nodes.clock.now += 2
    assert nodes.fetch_chat_models() == ["a", "b"]
    assert len(calls) == 2


def test_the_request_is_bounded_in_connect_and_read(nodes, monkeypatch):
    calls = asking(nodes, monkeypatch, Answer(["a"]))
    nodes.fetch_chat_models()
    assert calls == [("http://127.0.0.1:17812/api/chat/models", (1.5, 2.0))]
    assert nodes.CHAT_MODELS_TIMEOUT == (1.5, 2.0)


def test_a_devserver_that_does_not_answer_is_not_asked_again_inside_the_retry_window(nodes, monkeypatch):
    import requests
    calls = asking(nodes, monkeypatch, requests.ConnectionError("refused"))
    assert nodes.fetch_chat_models() == list(nodes.FALLBACK_CHAT_MODELS)
    nodes.clock.now += nodes.CHAT_MODELS_RETRY_S - 1
    assert nodes.fetch_chat_models() == list(nodes.FALLBACK_CHAT_MODELS)
    assert len(calls) == 1
    nodes.clock.now += 2
    nodes.fetch_chat_models()
    assert len(calls) == 2


def test_a_failure_keeps_the_last_list_the_devserver_gave(nodes, monkeypatch):
    import requests
    asking(nodes, monkeypatch, Answer(["a", "b"]))
    nodes.fetch_chat_models()
    nodes.clock.now += nodes.CHAT_MODELS_TTL_S + 1
    calls = asking(nodes, monkeypatch, Answer(fail=requests.HTTPError("503")))
    assert nodes.fetch_chat_models() == ["a", "b"]
    assert len(calls) == 1
    # And inside the retry window, the kept list without a request.
    nodes.clock.now += 1
    assert nodes.fetch_chat_models() == ["a", "b"]
    assert len(calls) == 1


def test_one_caller_asks_while_the_others_get_what_memory_holds(nodes, monkeypatch):
    inside, go = threading.Event(), threading.Event()
    calls = []

    def get(url, timeout=None):
        calls.append(url)
        inside.set()
        go.wait(5)
        return Answer(["a"])

    monkeypatch.setattr(nodes.requests, "get", get)
    first = []
    asker = threading.Thread(target=lambda: first.append(nodes.fetch_chat_models()))
    asker.start()
    try:
        assert inside.wait(5)
        assert nodes.fetch_chat_models() == list(nodes.FALLBACK_CHAT_MODELS)
        assert len(calls) == 1
    finally:
        go.set()
        asker.join(5)
    assert first == [["a"]]
    assert nodes.fetch_chat_models() == ["a"]
    assert len(calls) == 1


def test_the_dropdown_offers_the_role_first(nodes, monkeypatch):
    asking(nodes, monkeypatch, Answer(["a"]))
    assert nodes.model_choices("STAGE2_INTERCEPTION_MODEL") == ["platform/STAGE2_INTERCEPTION_MODEL", "a"]


def test_the_dropdown_offers_the_role_alone_before_the_devserver_answers(nodes, monkeypatch):
    import requests
    asking(nodes, monkeypatch, requests.ConnectionError("refused"))
    assert nodes.model_choices("STAGE2_INTERCEPTION_MODEL") == ["platform/STAGE2_INTERCEPTION_MODEL"]
