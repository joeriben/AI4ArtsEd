"""The model settings are read from ``config`` at call time.

On ai4artsed03 (2026-11-28) a change of the image-reading model on the settings
page did not reach the image reading: ``my_app/services/llm_service.py`` bound
``IMAGE_ANALYSIS_MODEL`` and ``STAGE3_MODEL`` through a module-level
``from config import ...`` (``my_app/routes/chat_routes.py`` bound
``CHAT_HELPER_MODEL`` the same way). ``reload_user_settings()`` updated
``config`` after the save, and ``llm_service.analyze_image`` kept calling the
model that stood in ``user_settings.json`` when the server started.
"""
import ast
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DEVSERVER = REPO / "devserver"
if str(DEVSERVER) not in sys.path:
    sys.path.insert(0, str(DEVSERVER))


def test_llm_service_reads_reloaded_models_at_call_time(monkeypatch):
    import config
    from my_app.services.llm_service import llm_service

    seen = []

    def fake_chat(model, messages, images=None, **kwargs):
        seen.append((model, bool(images)))
        return {"content": "ok"}

    monkeypatch.setattr(llm_service, "_chat", fake_chat)

    monkeypatch.setattr(config, "IMAGE_ANALYSIS_MODEL", "local/qwen3-vl:4b")
    monkeypatch.setattr(config, "STAGE3_MODEL", "local/qwen3.5:9b")
    assert llm_service.analyze_image("data:image/png;base64,AAAA") == "ok"
    assert llm_service.translate_text("Hallo") == "ok"

    monkeypatch.setattr(config, "IMAGE_ANALYSIS_MODEL", "local/qwen3.8:27b")
    monkeypatch.setattr(config, "STAGE3_MODEL", "local/qwen3.8:27b")
    assert llm_service.analyze_image("AAAA") == "ok"
    assert llm_service.translate_text("Welt") == "ok"

    assert seen == [
        ("local/qwen3-vl:4b", True),
        ("local/qwen3.5:9b", False),
        ("local/qwen3.8:27b", True),
        ("local/qwen3.8:27b", False),
    ]


def test_no_module_imports_mutable_settings_by_value_at_import_time():
    import config

    mutable = set(config._SETTINGS_DEFAULTS.keys())
    offenders = []

    for subdir in ("my_app", "schemas"):
        for py_file in sorted((DEVSERVER / subdir).rglob("*.py")):
            rel = py_file.relative_to(DEVSERVER)
            if "archive" in rel.parts:
                continue
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(rel))

            def walk_module_and_classes(node):
                for child in ast.iter_child_nodes(node):
                    if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        continue
                    if isinstance(child, ast.ImportFrom) and child.module == "config":
                        hits = [a.name for a in child.names if a.name in mutable or a.name == "*"]
                        if hits:
                            offenders.append(f"{rel}:{child.lineno}: {', '.join(hits)}")
                    walk_module_and_classes(child)

            walk_module_and_classes(tree)

    assert offenders == [], (
        "Mutable settings in config._SETTINGS_DEFAULTS must be read from the "
        "config module at call time so reload_user_settings() takes effect "
        f"without a server restart; found module-level bindings: {offenders}"
    )
