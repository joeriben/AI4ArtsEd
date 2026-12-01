"""What the models layer says about one model, family or technical role.

The read behind the agent tool `lookup_model` (services/tool_registry.py).
Help, the interpretation help of the comparison surfaces and Together answer a
question about a model on this platform from the same two files the profile
card reads (components/ModelSteckbrief.vue):

  - knowledge/model_profiles.json, generated from docs/ssot/models.yaml by
    devserver/scripts/build_from_ssot.py: the technical roles, which role a
    slot of a place gives its models, the families with their variants, and the
    aliases that lead an output config id to its variant;
  - config/model_register.json: the register behind the card beside a model
    field (name, maker, year, openness, size), used here to find a model by
    the name a surface shows and to answer for a key the profiles do not hold.

Deterministic and read-only: nothing is generated, estimated or completed. A
field the files do not carry is not in the answer. Both files are cached and
read again when their modification time changes.
"""
from __future__ import annotations

import difflib
import json
import logging
import re
import threading
from typing import Any, Dict, List, Optional, Tuple

from my_app.routes.model_register_routes import (
    _PROFILES_FILE,
    _REGISTER_FILE,
    bare_name,
)

logger = logging.getLogger(__name__)

LANGS = ("de", "en")
OVERVIEW_QUERIES = {"*", "overview", "übersicht", "uebersicht"}
MAX_CANDIDATES = 12

VARIANT_FIELDS = ("name", "year", "openness", "params_b", "params_b_estimate",
                  "vram_gb", "source", "variant_note")
FAMILY_FIELDS = ("title", "maker", "country", "modality", "architecture_short",
                 "maker_purpose", "documented_effects", "training_and_consent",
                 "sources")
ROLE_FIELDS = ("label", "what_happens", "what_differs")
REGISTER_FIELDS = ("name", "maker", "country", "year", "openness", "params_b",
                   "params_b_estimate", "source")

_lock = threading.Lock()
_cache: Dict[str, Any] = {"stamp": None, "data": None}


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------

def _mtime(path) -> Optional[int]:
    try:
        return path.stat().st_mtime_ns
    except OSError:
        return None


def _read_json(path) -> dict:
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except FileNotFoundError:
        logger.warning("[MODEL-LOOKUP] %s not found", path)
    except json.JSONDecodeError as e:
        logger.error("[MODEL-LOOKUP] invalid JSON in %s: %s", path, e)
    return {}


def _norm(text: str) -> str:
    """Lower case, letters and digits only: 'SD 3.5 Large' meets 'sd35_large'."""
    return re.sub(r"[^0-9a-zäöüß]+", "", (text or "").lower())


def _build(profiles: dict, register: dict) -> dict:
    variants = profiles.get("variants") or {}
    families = profiles.get("families") or {}
    aliases = profiles.get("aliases") or {}
    reg_models = register.get("models") or {}

    # Every name a model or family answers to, normalised, to the targets it
    # names. A target is ("variant", key), ("family", id), ("register", key)
    # or ("slot", name).
    index: Dict[str, set] = {}

    def add(name: str, target: Tuple[str, str]):
        n = _norm(name)
        if n:
            index.setdefault(n, set()).add(target)

    for key, v in variants.items():
        add(key, ("variant", key))
        add(v.get("name", ""), ("variant", key))
    for fid, fam in families.items():
        add(fid, ("family", fid))
        for lang in LANGS:
            add((fam.get("title") or {}).get(lang, ""), ("family", fid))
    for alias, target in aliases.items():
        if target.startswith("@"):
            add(alias, ("slot", target[1:]))
        elif target in variants:
            add(alias, ("variant", target))
    for key, facts in reg_models.items():
        target = ("variant", key) if key in variants else ("register", key)
        add(key, target)
        add((facts or {}).get("name", ""), target)

    return {
        "version": profiles.get("version"),
        "roles": profiles.get("roles") or {},
        "place_roles": profiles.get("place_roles") or {},
        "families": families,
        "variants": variants,
        "aliases": aliases,
        "register": reg_models,
        "index": index,
    }


def _data() -> dict:
    stamp = (_mtime(_PROFILES_FILE), _mtime(_REGISTER_FILE))
    with _lock:
        if _cache["data"] is None or _cache["stamp"] != stamp:
            _cache["data"] = _build(_read_json(_PROFILES_FILE), _read_json(_REGISTER_FILE))
            _cache["stamp"] = stamp
        return _cache["data"]


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------

def _in_lang(value: Any, lang: str) -> Any:
    """A bilingual {de, en} pair in one language, recursively; else as it is."""
    if isinstance(value, dict):
        if set(value) and set(value) <= set(LANGS):
            other = "en" if lang == "de" else "de"
            return value.get(lang) or value.get(other)
        return {k: _in_lang(v, lang) for k, v in value.items()}
    if isinstance(value, list):
        return [_in_lang(v, lang) for v in value]
    return value


def _pick(source: dict, fields, lang: str) -> dict:
    return {f: _in_lang(source[f], lang) for f in fields if f in source}


def _variant_block(d: dict, key: str, lang: str) -> dict:
    return {"key": key, **_pick(d["variants"][key], VARIANT_FIELDS, lang)}


def _family_block(d: dict, fid: str, lang: str, with_variants: bool) -> dict:
    fam = d["families"][fid]
    out = {"id": fid, **_pick(fam, FAMILY_FIELDS, lang)}
    if with_variants:
        out["variants"] = [
            {"key": k, **_pick(d["variants"][k], ("name", "year", "openness"), lang)}
            for k in fam.get("variants") or [] if k in d["variants"]
        ]
    return out


def _role_blocks(d: dict, role: str, lang: str) -> Tuple[List[dict], Optional[str]]:
    """The role(s) a role id or a place id names, or an explanation why none.

    A place with several slots (Flow, Canvas) names one by 'place:slot' or
    'place.slot'; without a slot all of its roles come back, each with the
    slot it belongs to.
    """
    role = (role or "").strip()
    roles, place_roles = d["roles"], d["place_roles"]
    if role in roles:
        return [{"id": role, **_pick(roles[role], ROLE_FIELDS, lang)}], None
    m = re.match(r"^([^:.]+)[:.](.+)$", role)
    place, slot = (m.group(1), m.group(2)) if m else (role, "")
    slots = place_roles.get(place)
    if not slots:
        return [], (f"'{role}' is neither a technical role nor a place of the models layer. "
                    f"Roles: {', '.join(roles)}. Places: {', '.join(place_roles)}.")
    if slot:
        # As the surfaces resolve it (useModelRegister.placeRoleId): the slot
        # named, else the place's default.
        if slot in slots:
            chosen = {slot: slots[slot]}
        elif "default" in slots:
            chosen = {"default": slots["default"]}
        else:
            return [], (f"The place '{place}' has no slot '{slot}'. "
                        f"Its slots: {', '.join(slots)}.")
    else:
        chosen = slots
    out = []
    for s, rid in chosen.items():
        if rid in roles:
            block = {"id": rid, "place": place, **_pick(roles[rid], ROLE_FIELDS, lang)}
            if s != "default":
                block["slot"] = s
            out.append(block)
    return out, None


def _overview(d: dict, lang: str) -> dict:
    return {
        "models_layer_version": d["version"],
        "roles": [{"id": rid, "label": _in_lang(r.get("label"), lang)}
                  for rid, r in d["roles"].items()],
        "families": [
            {"id": fid, "title": _in_lang(f.get("title"), lang), "maker": f.get("maker"),
             "modality": f.get("modality"),
             "variants": [d["variants"][k]["name"] for k in f.get("variants") or []
                          if k in d["variants"]]}
            for fid, f in d["families"].items()
        ],
        "how_to_ask": ("Call lookup_model again with a variant key, a family id or a "
                       "name from this list; pass role= a role id or a place id for "
                       "what the role does there."),
    }


def _label(d: dict, target: Tuple[str, str], lang: str) -> str:
    kind, key = target
    if kind == "variant":
        return f"{d['variants'][key].get('name', key)} (variant {key})"
    if kind == "family":
        return f"{_in_lang(d['families'][key].get('title'), lang)} (family {key})"
    if kind == "register":
        return f"{(d['register'][key] or {}).get('name', key)} (register {key})"
    return f"slot {key}"


def _resolve(d: dict, query: str) -> List[Tuple[str, str]]:
    """Targets for a query: exact keys first, then the normalised index, then
    substrings, then close spellings. The first stage that finds anything wins."""
    q = query.strip()
    bare = bare_name(q)
    for k in (q, bare):
        if k in d["variants"]:
            return [("variant", k)]
        if k in d["families"]:
            return [("family", k)]
    lowered = {k.lower(): k for k in d["variants"]}
    for k in (q.lower(), bare.lower()):
        if k in lowered:
            return [("variant", lowered[k])]

    index = d["index"]
    for n in (_norm(q), _norm(bare)):
        if n in index:
            return sorted(index[n])
    n = _norm(bare) or _norm(q)
    if len(n) >= 2:
        hits = set()
        for name, targets in index.items():
            if n in name:
                hits |= targets
        if hits:
            return sorted(hits)
        close = difflib.get_close_matches(n, list(index), n=MAX_CANDIDATES, cutoff=0.8)
        hits = set()
        for name in close:
            hits |= index[name]
        return sorted(hits)
    return []


def _collapse(d: dict, targets: List[Tuple[str, str]]) -> List[Tuple[str, str]]:
    """A family together with only its own variants is that family; a variant
    together with its own family is that variant."""
    fams = {k for kind, k in targets if kind == "family"}
    vars_ = {k for kind, k in targets if kind == "variant"}
    others = [t for t in targets if t[0] not in ("family", "variant")]
    if others:
        return targets
    if len(vars_) == 1 and fams <= {d["variants"][next(iter(vars_))].get("family_id")}:
        return [("variant", next(iter(vars_)))]
    if len(fams) == 1 and all(d["variants"][v].get("family_id") in fams for v in vars_):
        return [("family", next(iter(fams)))]
    return targets


# ---------------------------------------------------------------------------
# The tool
# ---------------------------------------------------------------------------

def lookup_model(query: str, role: Optional[str] = None, lang: str = "de") -> dict:
    """The facts for one model, family or role, as a dict (see the module doc)."""
    d = _data()
    lang = lang if lang in LANGS else "de"
    query = (query or "").strip()
    out: Dict[str, Any] = {"lang": lang}

    if role:
        blocks, problem = _role_blocks(d, role, lang)
        if problem:
            out["role_error"] = problem
        elif len(blocks) == 1:
            out["role"] = blocks[0]
        else:
            out["roles"] = blocks

    if not query or query.lower() in OVERVIEW_QUERIES:
        if not query and role and "role_error" not in out:
            return out
        out["overview"] = _overview(d, lang)
        return out

    targets = _collapse(d, _resolve(d, query))
    if not targets:
        out["not_found"] = (
            f"'{query}' is not in the models layer of this platform. Nothing is "
            "known here about it; do not describe it from memory. "
            "lookup_model with query 'overview' lists every role and family.")
        return out
    if len(targets) > 1:
        out["ambiguous"] = (f"'{query}' matches several entries; ask again with one "
                            "of these keys.")
        out["candidates"] = [_label(d, t, lang) for t in targets[:MAX_CANDIDATES]]
        if len(targets) > MAX_CANDIDATES:
            out["more_candidates"] = len(targets) - MAX_CANDIDATES
        return out

    kind, key = targets[0]
    if kind == "variant":
        out["variant"] = _variant_block(d, key, lang)
        fid = d["variants"][key].get("family_id")
        if fid in d["families"]:
            out["family"] = _family_block(d, fid, lang, with_variants=False)
        aliases = sorted(a for a, t in d["aliases"].items() if t == key)
        if aliases:
            out["variant"]["aliases"] = aliases
    elif kind == "family":
        out["family"] = _family_block(d, key, lang, with_variants=True)
    elif kind == "register":
        out["register_entry"] = {"key": key, **_pick(d["register"][key] or {},
                                                     REGISTER_FIELDS, lang)}
        out["note"] = "The models layer holds no family profile for this model."
    else:
        out["slot"] = {
            "name": key,
            "configs": sorted(a for a, t in d["aliases"].items() if t == "@" + key),
            "note": ("These output configs run on whichever model is set for this slot "
                     "in the platform settings; the profile depends on that model."),
        }
    return out


def lookup_model_text(args: dict) -> str:
    """The tool handler: arguments in, the facts as JSON text out."""
    lang = str(args.get("lang") or "").strip().lower()
    if lang not in LANGS:
        conv = str(args.get("_language") or "").strip().lower()[:2]
        lang = conv if conv in LANGS else "de"
    result = lookup_model(str(args.get("query") or ""), args.get("role") or None, lang)
    return json.dumps(result, ensure_ascii=False, indent=1)


def place_role_id(place: str, slot: Optional[str] = None) -> Optional[str]:
    """The role id a place gives its models: the slot named, else its default.

    The server-side twin of useModelRegister.placeRoleId, for the chat route,
    which names the role of the model a conversation runs on.
    """
    slots = _data()["place_roles"].get(place) or {}
    return (slots.get(slot) if slot else None) or slots.get("default")
