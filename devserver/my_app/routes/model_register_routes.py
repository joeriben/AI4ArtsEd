"""What a model IS -- maker, year, how open its weights are, how big it is.

One register for the whole platform, read by every surface that offers models to
pick from, so the same model says the same thing wherever it is offered. The
facts live in devserver/config/model_register.json; nothing is derived here and
nothing is filled in when the register is silent.

Beside it, the profiles of the models layer (docs/ssot/models.yaml, flattened by
devserver/scripts/build_from_ssot.py into knowledge/model_profiles.json): the
technical roles, which role a slot of a place fills, the model families with
their variants, and the aliases that lead a config id to its variant. The route
hands them out language-neutral (neutral_profiles): the sentences about a role,
a family or a variant reach the frontend through vue-i18n, from the managed
`docs.modelRoles`, `docs.modelFamilies` and `docs.modelVariants` blocks that the
same build writes into en.ts and de.ts.

Keys are the bare model name for text models and the output config id for image
models. A caller hands in whatever id it holds -- 'mammouth/glm-5.3' as well as
'glm-5.3' -- and the prefix comes off before the lookup: the same model reaches
this installation through whichever provider is configured, and an entry per
provider would go silent the moment the operator switches.
"""
from __future__ import annotations

import json
import logging
import re
from pathlib import Path

from flask import Blueprint, jsonify

logger = logging.getLogger(__name__)

model_register_bp = Blueprint('model_register', __name__, url_prefix='/api/models')

_REGISTER_FILE = Path(__file__).parent.parent.parent / 'config' / 'model_register.json'
_PROFILES_FILE = Path(__file__).parent.parent / 'knowledge' / 'model_profiles.json'
PROFILE_KEYS = ('roles', 'place_roles', 'families', 'variants', 'aliases')
VARIANT_FACTS = ('name', 'year', 'openness', 'params_b', 'params_b_estimate', 'vram_gb', 'source', 'maker', 'country')


def load_register() -> dict:
    """The register as it stands on disk, or an empty one.

    An unreadable register costs the cards, never the surfaces: every caller
    treats a missing entry as 'nothing known about this model', which is the
    same state a model that simply is not listed is in.
    """
    try:
        with open(_REGISTER_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        logger.warning('[MODELS] %s not found', _REGISTER_FILE)
    except json.JSONDecodeError as e:
        logger.error('[MODELS] invalid JSON in %s: %s', _REGISTER_FILE, e)
    return {}


def load_profiles() -> dict:
    """The model profiles as built from docs/ssot/models.yaml, or an empty set.

    Read like the register: a missing or unreadable file costs the profiles,
    never the register response, and every key is present either way.
    """
    data: dict = {}
    try:
        with open(_PROFILES_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except FileNotFoundError:
        logger.warning('[MODELS] %s not found', _PROFILES_FILE)
    except json.JSONDecodeError as e:
        logger.error('[MODELS] invalid JSON in %s: %s', _PROFILES_FILE, e)
    if not isinstance(data, dict):
        data = {}
    return {key: data.get(key) if isinstance(data.get(key), dict) else {} for key in PROFILE_KEYS}


def variant_note_key(variant_key: str) -> str:
    """The `docs.modelVariants` key of a variant's note (build_from_ssot.model_variant_note_key)."""
    return re.sub(r'[^A-Za-z0-9_]', '_', variant_key) + '_note'


def neutral_profiles(profiles: dict) -> dict:
    """The profiles without a sentence in any language: ids, facts and i18n keys.

    A role goes out as its id, a family as its facts and its bibliographic
    sources, a variant as its facts and the key of its note (None where it has
    none). Every sentence stays in model_profiles.json for the lookup_model
    tool and reaches the surfaces through vue-i18n (`docs.model*`).
    """
    families = {}
    for fam_id, fam in profiles['families'].items():
        tc = fam.get('training_and_consent') or {}
        families[fam_id] = {
            'maker': fam.get('maker'),
            'country': fam.get('country'),
            'modality': fam.get('modality'),
            'disclosed': tc.get('disclosed'),
            'consent': tc.get('consent'),
            'license': tc.get('license'),
            'sources': [{'label': s.get('label'), 'url': s.get('url')} for s in fam.get('sources') or []],
            'variants': list(fam.get('variants') or []),
            'names': list(fam.get('names') or []),
        }
    variants = {
        key: {
            **{field: v.get(field) for field in VARIANT_FACTS},
            'note_key': variant_note_key(key) if v.get('variant_note') else None,
            'family_id': v.get('family_id'),
        }
        for key, v in profiles['variants'].items()
    }
    return {
        'roles': sorted(profiles['roles']),
        'place_roles': profiles['place_roles'],
        'families': families,
        'variants': variants,
        'aliases': profiles['aliases'],
    }


def bare_name(model_id: str) -> str:
    """The key an id looks up under: everything after the last slash.

    Local ids carry no prefix, cloud ids carry one or two ('openrouter/~google/
    <name>'), and a config id carries none. Taking the last segment answers all
    three without a list of providers to keep current. A reasoning level after
    the id ('… low', #131) is the role's and not part of the name.
    """
    from my_app.services.llm_providers import split_effort
    return split_effort(model_id or '')[0].rsplit('/', 1)[-1]


def facts_for(model_id: str, register: dict | None = None) -> dict | None:
    """What the register says about this model, or None while it says nothing."""
    reg = load_register() if register is None else register
    models = reg.get('models') or {}
    bare = bare_name(model_id)
    if bare in models:
        return models[bare]
    alias = (load_profiles().get('aliases') or {}).get(bare)
    if isinstance(alias, str) and not alias.startswith('@'):
        return models.get(alias)
    return None


# The slots a surface names its configured model by, and the setting each reads.
# Together answers with RESONA_MODEL where one is set, else PERSONA_MODEL
# (chat_routes._resona_chat_role); the other three read their own setting.
CONFIGURED_SLOTS = {
    'contesting': 'PERSONA_MODEL',
    'coding': 'CODING_MODEL',
    'help': 'CHAT_HELPER_MODEL',
}


def configured_models() -> dict:
    """The model ids this installation is configured to run its dialogue and
    coding roles on, read the way the chat route reads them (user_settings.json,
    else config.py), '' where a role is unset. Ids only: no key, no provider
    setting, nothing a signed-in reader may not see on the surface anyway.
    """
    import config as _cfg
    from my_app.routes.chat_routes import _resona_chat_role, get_user_setting

    def read(setting: str) -> str:
        value = get_user_setting(setting, default=getattr(_cfg, setting, ''))
        return value.strip() if isinstance(value, str) else ''

    out = {'together': read(_resona_chat_role())}
    out.update({slot: read(setting) for slot, setting in CONFIGURED_SLOTS.items()})
    return out


@model_register_bp.route('/register', methods=['GET'])
def get_register():
    """The whole register, for a surface that shows several models at once.

    Handed over in one piece rather than asked per model: a row of chips would
    otherwise open a request per chip for a file that is read once and changes
    only when someone edits it.

    A family goes out as its order alone: the lists sort by it
    (useModelRegister.ordered), and what the order rests on stays in the file.

    The profiles of the models layer go out under 'profiles', beside and
    independent of the register keys, which keep their shape, and without a
    sentence in any language (neutral_profiles). The configured
    dialogue and coding models go out under 'configured' (configured_models),
    so a surface can name its model before the first turn.
    """
    reg = load_register()
    families = reg.get('families') if isinstance(reg.get('families'), dict) else {}
    return jsonify({
        'models': reg.get('models') or {},
        'lineups': reg.get('interception_lineups') or {},
        'families': {name: f.get('order') or [] for name, f in families.items()
                     if isinstance(f, dict)},
        'profiles': neutral_profiles(load_profiles()),
        'configured': configured_models(),
    })
