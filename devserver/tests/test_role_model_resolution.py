"""A role field takes a model by the path its provider publishes; the platform
id is that path with the provider in front.

The settings page sends the id itself for a path one of the providers' live
lists holds (ROUTED_FIELDS). What the backend reads
(settings_routes.resolve_role_model) is the rest: a path no loaded list holds,
the register's name, a local model's name. A path goes to the provider that
publishes it (2026-12-23); a name goes the way the pickers offer the model
(chat_routes._cloud_routes: conform first, the active provider next, then the
table).
"""
import sys
from pathlib import Path

DEVSERVER = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(DEVSERVER))

from my_app.routes import settings_routes as sr  # noqa: E402

WORLD = {
    "local": ["qwen3.5:9b", "llama-guard3:1b"],
    "order": ["mammouth", "openrouter", "openai"],
    "routes": {
        "glm-5.3": {"mammouth": "glm-5.3", "openrouter": "z-ai/glm-5.3"},
        "gpt-5.6-terra": {"mammouth": "gpt-5.6-terra", "openrouter": "openai/gpt-5.6-terra",
                          "openai": "gpt-5.6-terra"},
        "claude-sonnet-5": {"openrouter": "anthropic/claude-sonnet-5",
                            "anthropic": "claude-sonnet-5"},
        "mistral-large-3": {"mistral": "mistral-large-2512"},
    },
}


def test_the_registers_name_takes_the_route_of_the_pickers():
    assert sr.resolve_role_model("glm-5.3", WORLD) == "mammouth/glm-5.3"
    assert sr.resolve_role_model("GLM-5.3 low", WORLD) == "mammouth/glm-5.3 low"


def test_a_path_goes_to_the_provider_that_publishes_it():
    """OpenRouter's path stays OpenRouter's, also where a provider ahead of it
    in the order reaches the same model."""
    assert sr.resolve_role_model("z-ai/glm-5.3", WORLD) == "openrouter/z-ai/glm-5.3"
    assert sr.resolve_role_model("openai/gpt-5.6-terra", WORLD) == "openrouter/openai/gpt-5.6-terra"
    assert sr.resolve_role_model("OpenAI/GPT-5.6-Terra xhigh", WORLD) == "openrouter/openai/gpt-5.6-terra xhigh"


def test_a_platform_id_of_a_keyed_provider_is_not_rerouted():
    assert sr.resolve_role_model("openrouter/openai/gpt-5.6-terra", WORLD) == "openrouter/openai/gpt-5.6-terra"
    assert sr.resolve_role_model("mammouth/gpt-5.6-terra", WORLD) == "mammouth/gpt-5.6-terra"


def test_a_path_outside_the_register_is_read_by_its_vendor():
    """'anthropic/claude-opus-5.6' copied from OpenRouter's page before the
    register knew the model: Anthropic holds no key here, OpenRouter publishes
    its paths under 'anthropic/', and the role is OpenRouter's. Stored as
    written it was asked of Anthropic without a key (2026-12-23)."""
    assert sr.resolve_role_model("anthropic/claude-opus-5.6", WORLD) == "openrouter/anthropic/claude-opus-5.6"
    assert sr.resolve_role_model("anthropic/claude-opus-5.6 xhigh", WORLD) == "openrouter/anthropic/claude-opus-5.6 xhigh"
    # With a key for Anthropic ahead in the order, the value is its platform id.
    keyed = dict(WORLD, order=["anthropic", *WORLD["order"]])
    assert sr.resolve_role_model("anthropic/claude-opus-5-6", keyed) == "anthropic/claude-opus-5-6"


def test_a_published_path_is_read_as_a_platform_id_too():
    """'anthropic/claude-sonnet-5' is OpenRouter's path and Anthropic's
    platform id: with a key for both, the first in the order takes it."""
    assert sr.resolve_role_model("anthropic/claude-sonnet-5", dict(WORLD, order=["anthropic", "openrouter"])) \
        == "anthropic/claude-sonnet-5"
    assert sr.resolve_role_model("anthropic/claude-sonnet-5", dict(WORLD, order=["openrouter", "anthropic"])) \
        == "openrouter/anthropic/claude-sonnet-5"


def test_the_repository_of_a_local_model_goes_to_no_provider():
    world = dict(WORLD, repos={"openai/gpt-oss-20b"})
    assert sr.resolve_role_model("openai/gpt-oss-20b", world) == "openai/gpt-oss-20b"
    assert sr.resolve_role_model("openai/gpt-7", world) == "openrouter/openai/gpt-7"


def test_a_path_of_a_provider_without_a_key_still_names_the_model():
    """Anthropic holds no key here (it is not in the order), but its own id
    and OpenRouter's path for the model both find the route that exists."""
    assert sr.resolve_role_model("anthropic/claude-sonnet-5", WORLD) == "openrouter/anthropic/claude-sonnet-5"
    assert sr.resolve_role_model("claude-sonnet-5", WORLD) == "openrouter/anthropic/claude-sonnet-5"


def test_a_model_no_keyed_provider_reaches_is_stored_as_written():
    """Mistral is not in the order: the model is named, the route is nobody's."""
    assert sr.resolve_role_model("mistral-large-3", WORLD) == "mistral-large-3"
    assert sr.resolve_role_model("mistral/mistral-large-2512", WORLD) == "mistral/mistral-large-2512"


def test_a_name_the_local_station_lists_is_a_local_model():
    """Whatever a provider calls one of its own: the station's name wins, in
    the form it was written, with the station's spelling."""
    world = dict(WORLD, routes=dict(WORLD["routes"], **{"qwen3.5:9b": {"mammouth": "qwen3.5:9b"}}))
    assert sr.resolve_role_model("qwen3.5:9b", world) == "qwen3.5:9b"
    assert sr.resolve_role_model("local/qwen3.5:9b", world) == "local/qwen3.5:9b"
    assert sr.resolve_role_model("LOCAL/QWEN3.5:9B", world) == "local/qwen3.5:9b"
    assert sr.resolve_role_model("llama-guard3:1b", world) == "llama-guard3:1b"


def test_what_nobody_names_is_stored_as_written():
    assert sr.resolve_role_model("gemma3:4b", WORLD) == "gemma3:4b"
    assert sr.resolve_role_model("nobody/nothing", WORLD) == "nobody/nothing"
    assert sr.resolve_role_model("local/not-here", WORLD) == "local/not-here"
    assert sr.resolve_role_model("mammouth/gemini-3.6-flash", WORLD) == "mammouth/gemini-3.6-flash"
    assert sr.resolve_role_model("  ", WORLD) == ""


def test_the_world_is_read_once_per_save_and_ranked_by_the_saved_provider(monkeypatch):
    """One list build for every field of a save, ranked by the provider the
    save makes active -- not the one still on disk."""
    from my_app.routes import chat_routes
    asked = []
    monkeypatch.setattr(chat_routes, "list_chat_models",
                        lambda: ([{"id": "local/qwen3.5:9b", "service": "local"}], False, {"m": 1}))
    monkeypatch.setattr(chat_routes, "_cloud_routes",
                        lambda matrix, active=None: asked.append(active) or (["openrouter"], WORLD["routes"]))
    world = sr._model_world(active="openrouter")
    assert asked == ["openrouter"]
    # The local names of the list first, then every alias of the table: a name
    # of the table stays local where no list carries it on this installation.
    from my_app.services import local_llm_weights
    assert world["local"][0] == "qwen3.5:9b"
    assert set(world["local"]) == {"qwen3.5:9b", *local_llm_weights.models()}
    assert sr.resolve_role_model("glm-5.3", world) == "openrouter/z-ai/glm-5.3"
