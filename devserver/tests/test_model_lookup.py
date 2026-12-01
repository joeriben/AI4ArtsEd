#!/usr/bin/env python3
"""The agent tool lookup_model: what the models layer says, and nothing else.

Every key used here is read from knowledge/model_profiles.json or
config/model_register.json at collection time; no model name is written into
this file. The tests hold the tool to the files: a variant answers with its own
fields and its family, an alias leads to its variant, a role id and a place id
answer with the role, an unknown name answers that nothing is known, and the
cache follows the file.

Run: venv/bin/pytest devserver/tests/test_model_lookup.py -q
"""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from my_app.routes import model_register_routes as R
from my_app.services import model_lookup as L

PROFILES = json.loads(R._PROFILES_FILE.read_text(encoding="utf-8"))
REGISTER = json.loads(R._REGISTER_FILE.read_text(encoding="utf-8"))
VARIANTS = PROFILES["variants"]
FAMILIES = PROFILES["families"]
ROLES = PROFILES["roles"]
PLACE_ROLES = PROFILES["place_roles"]
ALIASES = PROFILES["aliases"]


def _variant_keys_that_answer_as_themselves():
    return [k for k in VARIANTS if L.lookup_model(k).get("variant", {}).get("key") == k]


def _first(seq, what):
    seq = list(seq)
    if not seq:
        pytest.skip(f"the models layer holds no {what}")
    return seq[0]


@pytest.fixture
def variant_key():
    return _first(_variant_keys_that_answer_as_themselves(), "variant")


class TestAVariant:

    def test_every_variant_key_answers_with_that_variant(self):
        # An exact key is never ambiguous, whatever else shares its name.
        for k in VARIANTS:
            res = L.lookup_model(k)
            assert res.get("variant", {}).get("key") == k, (k, res)

    def test_the_answer_carries_the_variant_and_its_family(self, variant_key):
        res = L.lookup_model(variant_key)
        v = VARIANTS[variant_key]
        assert res["variant"]["name"] == v["name"]
        fid = v.get("family_id")
        if fid in FAMILIES:
            assert res["family"]["id"] == fid
            assert "variants" not in res["family"]

    def test_case_does_not_matter(self, variant_key):
        for q in (variant_key.upper(), variant_key.lower()):
            assert L.lookup_model(q)["variant"]["key"] == variant_key

    def test_no_field_the_file_does_not_carry(self, variant_key):
        res = L.lookup_model(variant_key)
        allowed = set(L.VARIANT_FIELDS) | {"key", "aliases"}
        assert set(res["variant"]) <= allowed
        for f in set(res["variant"]) - {"key", "aliases"}:
            assert f in VARIANTS[variant_key]

    def test_bilingual_fields_come_in_the_language_asked(self):
        fid = _first((f for f, fam in FAMILIES.items()
                      if isinstance(fam.get("title"), dict)), "bilingual family title")
        for lang in ("de", "en"):
            res = L.lookup_model(fid, lang=lang)
            assert res["lang"] == lang
            assert res["family"]["title"] == FAMILIES[fid]["title"][lang]

    def test_an_unknown_language_falls_back_to_german(self, variant_key):
        assert L.lookup_model(variant_key, lang="xx")["lang"] == "de"


class TestAnAlias:

    def test_an_alias_leads_to_its_variant(self):
        pairs = [(a, t) for a, t in ALIASES.items() if not t.startswith("@") and t in VARIANTS]
        _first(pairs, "alias to a variant")
        for alias, target in pairs:
            res = L.lookup_model(alias)
            assert res.get("variant", {}).get("key") == target, (alias, res)
            assert alias in res["variant"]["aliases"]

    def test_a_slot_alias_names_the_slot_and_its_configs(self):
        alias, target = _first(((a, t) for a, t in ALIASES.items() if t.startswith("@")),
                               "slot alias")
        res = L.lookup_model(alias)
        assert res["slot"]["name"] == target[1:]
        assert alias in res["slot"]["configs"]


class TestAFamily:

    def test_every_family_id_answers_with_its_family_and_variants(self):
        for fid, fam in FAMILIES.items():
            res = L.lookup_model(fid)
            if fid in VARIANTS:
                # A family id that is also a variant key answers as the
                # variant (exact keys first), with the family beside it.
                assert res["variant"]["key"] == fid
                assert res["family"]["id"] == VARIANTS[fid].get("family_id")
                continue
            assert res.get("family", {}).get("id") == fid, (fid, res)
            listed = [v["key"] for v in res["family"]["variants"]]
            assert listed == [k for k in fam.get("variants") or [] if k in VARIANTS]


class TestARole:

    def test_every_role_id_answers_with_that_role(self):
        for rid, r in ROLES.items():
            res = L.lookup_model("", role=rid, lang="en")
            assert res["role"]["id"] == rid
            if isinstance(r.get("label"), dict):
                assert res["role"]["label"] == r["label"]["en"]
            assert "overview" not in res

    def test_a_place_answers_with_the_roles_of_its_slots(self):
        for place, slots in PLACE_ROLES.items():
            res = L.lookup_model("", role=place)
            got = [res["role"]] if "role" in res else res["roles"]
            assert [b["id"] for b in got] == [rid for rid in slots.values() if rid in ROLES]
            assert all(b["place"] == place for b in got)

    def test_place_and_slot_resolve_as_the_surfaces_do(self):
        place, slots = _first(((p, s) for p, s in PLACE_ROLES.items()
                               if any(k != "default" for k in s)), "place with a named slot")
        for slot, rid in slots.items():
            for sep in (":", "."):
                res = L.lookup_model("", role=f"{place}{sep}{slot}")
                assert res["role"]["id"] == rid
                assert res["role"]["id"] == L.place_role_id(place, slot)

    def test_an_unknown_slot_falls_back_to_the_default(self):
        place, slots = _first(((p, s) for p, s in PLACE_ROLES.items() if "default" in s),
                              "place with a default slot")
        missing = "slot_" + "x" * 12
        assert missing not in slots
        assert L.lookup_model("", role=f"{place}:{missing}")["role"]["id"] == slots["default"]
        assert L.place_role_id(place, missing) == slots["default"]

    def test_an_unknown_role_is_said_not_guessed(self):
        res = L.lookup_model("", role="no_such_role_" + "x" * 8)
        assert "role_error" in res
        assert "role" not in res and "roles" not in res

    def test_a_role_with_a_model_answers_both(self, variant_key):
        rid = next(iter(ROLES))
        res = L.lookup_model(variant_key, role=rid)
        assert res["role"]["id"] == rid
        assert res["variant"]["key"] == variant_key


class TestTheOverview:

    @pytest.mark.parametrize("query", ["*", "overview", ""])
    def test_lists_every_role_and_family(self, query):
        ov = L.lookup_model(query)["overview"]
        assert [r["id"] for r in ov["roles"]] == list(ROLES)
        assert [f["id"] for f in ov["families"]] == list(FAMILIES)
        assert ov["models_layer_version"] == PROFILES["version"]


class TestAnUnknownModel:

    def test_says_nothing_is_known(self):
        res = L.lookup_model("zzqx" * 5)
        assert "not_found" in res
        assert not {"variant", "family", "register_entry", "slot"} & set(res)

    def test_ambiguous_names_list_candidates_without_choosing(self):
        # A name shared by variants of more than one family is never resolved
        # to one of them.
        by_name = {}
        for k, v in VARIANTS.items():
            by_name.setdefault(L._norm(v.get("name", "")), set()).add(v.get("family_id"))
        name = next((n for n, fams in by_name.items() if n and len(fams) > 1), None)
        if name is None:
            pytest.skip("no variant name shared across families")
        res = L.lookup_model(name)
        assert "ambiguous" in res and res["candidates"]


class TestTheRegister:

    def test_a_register_key_outside_the_profiles_answers_from_the_register(self):
        key = _first((k for k in REGISTER.get("models", {})
                      if k not in VARIANTS and L.bare_name(k) not in VARIANTS
                      and "register_entry" in L.lookup_model(k)),
                     "register-only key")
        res = L.lookup_model(key)
        assert res["register_entry"]["key"] == key

    def test_every_register_key_finds_an_entry(self):
        for k in REGISTER.get("models", {}):
            res = L.lookup_model(k)
            assert "not_found" not in res, (k, res)


class TestTheHandler:

    def test_returns_json_in_the_conversation_language(self, variant_key):
        out = json.loads(L.lookup_model_text({"query": variant_key, "_language": "en-US"}))
        assert out["lang"] == "en"
        assert out["variant"]["key"] == variant_key

    def test_an_explicit_language_wins(self, variant_key):
        out = json.loads(L.lookup_model_text(
            {"query": variant_key, "lang": "de", "_language": "en"}))
        assert out["lang"] == "de"


class TestTheRegistration:

    def test_held_by_help_and_together_not_by_the_surface_grant(self):
        from my_app.services.tool_registry import get_tool_registry
        registry = get_tool_registry()

        def names(scope):
            return {t["function"]["name"] for t in registry.get_openai_format(scope=scope)}

        assert "lookup_model" in names(None)
        assert "lookup_model" in names("resona")
        assert "lookup_model" not in names("surface")

    def test_executes_through_the_registry(self, variant_key):
        from my_app.services.tool_registry import get_tool_registry
        out = json.loads(get_tool_registry().execute("lookup_model", {"query": variant_key}))
        assert out["variant"]["key"] == variant_key


class TestTheCache:

    def test_a_changed_file_is_read_again(self, tmp_path, monkeypatch):
        profiles = tmp_path / "model_profiles.json"
        register = tmp_path / "model_register.json"
        shutil.copy(R._PROFILES_FILE, profiles)
        shutil.copy(R._REGISTER_FILE, register)
        monkeypatch.setattr(L, "_PROFILES_FILE", profiles)
        monkeypatch.setattr(L, "_REGISTER_FILE", register)
        monkeypatch.setitem(L._cache, "stamp", None)
        monkeypatch.setitem(L._cache, "data", None)

        fid = next(iter(FAMILIES))
        assert L.lookup_model(fid)["family"]["id"] == fid

        data = json.loads(profiles.read_text(encoding="utf-8"))
        del data["families"][fid]
        for v in data["variants"].values():
            if v.get("family_id") == fid:
                v.pop("family_id")
        profiles.write_text(json.dumps(data), encoding="utf-8")
        st = profiles.stat()
        os.utime(profiles, ns=(st.st_atime_ns, st.st_mtime_ns + 10_000_000))

        assert L.lookup_model(fid).get("family", {}).get("id") != fid
        monkeypatch.setitem(L._cache, "stamp", None)
        monkeypatch.setitem(L._cache, "data", None)


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
