#!/usr/bin/env python3
"""The safety classifier is read with config, at start (2026-12-11).

The gate imports the classifier and the picture check inside its functions.
Read at the first check instead of at start, a classifier written after the
start met the config module of the start: on 2026-12-11 the dev backend,
started on 2026-12-08, read the safety_classifier.py of af809cb51 (2026-12-10)
against a config without safety_service_url, and every check withheld with
AttributeError. create_app reads both at start (my_app._load_safety_chain).
"""
import ast
from pathlib import Path

DEVSERVER = Path(__file__).resolve().parents[1]


def _function(tree, name):
    return next(node for node in tree.body
                if isinstance(node, ast.FunctionDef) and node.name == name)


def test_create_app_reads_the_safety_chain():
    tree = ast.parse((DEVSERVER / "my_app" / "__init__.py").read_text(encoding="utf-8"))
    called = {node.func.id for node in ast.walk(_function(tree, "create_app"))
              if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)}
    assert "_load_safety_chain" in called


def test_the_safety_chain_loads_with_this_config():
    import sys
    from my_app import _load_safety_chain

    _load_safety_chain()
    assert "my_app.services.safety_classifier" in sys.modules
    assert "my_app.utils.vlm_safety" in sys.modules


def test_config_has_every_name_the_classifier_reads():
    """Every config.<name> the classifier reads is in config.py."""
    import config

    tree = ast.parse((DEVSERVER / "my_app" / "services" / "safety_classifier.py")
                     .read_text(encoding="utf-8"))
    read = {node.attr for node in ast.walk(tree)
            if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name)
            and node.value.id == "config"}
    assert read, "the classifier reads no config name; the scan is broken"
    missing = sorted(name for name in read if not hasattr(config, name))
    assert not missing, f"config.py has no {missing}"
