#!/usr/bin/env python3
"""What a model IS: the register behind the card beside a model field.

The card exists so that a field naming a model also says who made it, when, and
whether its weights are open. Everything it shows is a factual claim, so the
tests here are about the register never saying more than it knows: an entry
carries the page it was read off, a lineup names only models the register can
speak about, and a word for the reader is never stored in it.

Run: python3 -m pytest devserver/tests/test_model_register.py -q
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from my_app.routes import model_register_routes as R

REGISTER = json.loads(R._REGISTER_FILE.read_text(encoding='utf-8'))
MODELS = REGISTER['models']
LINEUPS = REGISTER['interception_lineups']
MAKERS = REGISTER.get('makers', {})
ESTIMATES = REGISTER.get('size_estimates', {})

OPENNESS = {'open', 'weights', 'closed'}


class TestEveryEntryCarriesItsSource:
    """A fact without a page it was read off is a fact remembered.

    The one failure this file exists to prevent is an entry written from what a
    model name sounds like. A url does not prove the fact, but it names where
    the next reader checks it, and an entry that cannot name one was not read.
    """

    @pytest.mark.parametrize('key', sorted(MODELS))
    def test_it_names_a_page(self, key):
        src = MODELS[key].get('source', '')
        assert src.startswith('https://'), f'{key} carries no source'

    @pytest.mark.parametrize('key', sorted(MODELS))
    def test_it_says_nothing_it_cannot_say(self, key):
        entry = MODELS[key]
        assert set(entry) <= {'name', 'maker', 'country', 'year', 'openness', 'params_b',
                              'params_b_estimate', 'medium', 'source'}, entry
        # The one mark the register carries besides the facts: an image network,
        # which shows its count without a size class (useModelRegister.sizeClass).
        if 'medium' in entry:
            assert entry['medium'] == 'image', entry
        if 'openness' in entry:
            assert entry['openness'] in OPENNESS, entry['openness']
        if 'year' in entry:
            assert 2000 < entry['year'] < 2100, entry['year']
        # A size that is not known is null, never zero and never absent: the
        # card tells 'no figure published' from 'nothing recorded' by it, and a
        # zero would print as a model of no size at all.
        if 'params_b' in entry and entry['params_b'] is not None:
            assert entry['params_b'] > 0, entry


class TestAnEstimateIsMarkedAndGrounded:
    """Where no count is published, the lists order by a reasoned estimate.

    It is not a fact, so it never stands where a fact stands (params_b), and it
    is never without the grounds it was reached on: those stand under
    'size_estimates' with the pages they rest on, as a maker's country stands
    under 'makers' with its page.
    """

    ESTIMATED = sorted(k for k, m in MODELS.items() if 'params_b_estimate' in m)

    def test_there_are_estimates(self):
        assert self.ESTIMATED

    @pytest.mark.parametrize('key', ESTIMATED)
    def test_it_stands_only_where_no_count_is_published(self, key):
        entry = MODELS[key]
        assert entry.get('params_b') is None, f'{key}: a published count and an estimate'
        assert isinstance(entry['params_b_estimate'], (int, float)) and entry['params_b_estimate'] > 0, entry

    @pytest.mark.parametrize('key', ESTIMATED)
    def test_it_names_its_grounds_and_their_pages(self, key):
        basis = (ESTIMATES.get(key) or {}).get('basis', '')
        assert 'https://' in basis or 'arXiv:' in basis, f'{key}: an estimate without grounds'

    def test_no_grounds_for_an_estimate_that_is_not_there(self):
        assert set(ESTIMATES) == set(self.ESTIMATED)


class TestEveryLanguageModelSaysWhereItComesFrom:
    """A list of language models shows each one as its name, its maker's
    country and year, and its size (useModelRegister.modelLabel).

    The country is a fact about the maker, so it is recorded once per maker with
    the page it was read off, and an entry's country is its maker's. A language
    model without one would stand in the list without the place its makers'
    law and language come from.
    """

    LANGUAGE = sorted(k for k, m in MODELS.items() if m.get('medium') != 'image')

    @pytest.mark.parametrize('key', LANGUAGE)
    def test_it_carries_a_name_and_its_makers_country(self, key):
        entry = MODELS[key]
        assert entry.get('name'), f'{key} has no name to be listed under'
        maker = MAKERS.get(entry.get('maker'))
        assert maker, f'{key}: the maker {entry.get("maker")!r} is not in makers'
        assert entry.get('country') == maker['country'], (key, entry.get('country'), maker['country'])

    @pytest.mark.parametrize('name', sorted(MAKERS))
    def test_a_maker_names_its_page_and_a_code(self, name):
        maker = MAKERS[name]
        assert set(maker) == {'country', 'source'}, maker
        assert maker['source'].startswith('https://'), f'{name} carries no source'
        # A code, never a word: the surface names it in the reader's language
        # (Intl.DisplayNames). ISO 3166 alpha-2, or a UN M49 region ('150').
        code = maker['country']
        assert (len(code) == 2 and code.isalpha() and code.isupper()) or (len(code) == 3 and code.isdigit()), code


class TestTheRegisterHoldsNoWordsForTheReader:
    """Openness is a STEP here, and the surface holds the word for it.

    A word in the register would be one language's word, and the same entry
    serves ten. This is the same rule the platform applies to every reason it
    hands a surface.
    """

    @pytest.mark.parametrize('key', sorted(MODELS))
    def test_no_sentence_stands_in_an_entry(self, key):
        for field, value in MODELS[key].items():
            if field in ('source',) or not isinstance(value, str):
                continue
            # Several makers stand side by side; the mark between them is no word.
            words = [w for w in value.split() if w not in ('·', '/')]
            assert len(words) <= 4, f'{key}.{field} reads as prose: {value}'


class TestALineupOnlySpeaksOfModelsTheRegisterKnows:
    """A lineup member without an entry is a field with no card.

    The lineups and the entries live in the same file, so they can drift apart
    in one edit — a model added to a lineup and not to the register looks right
    in the list and says nothing when it is asked.
    """

    @pytest.mark.parametrize('name', sorted(LINEUPS))
    def test_every_member_has_an_entry(self, name):
        missing = [m for m in LINEUPS[name] if m not in MODELS]
        assert not missing, f'{name} names models the register does not hold: {missing}'

    @pytest.mark.parametrize('name', sorted(LINEUPS))
    def test_a_lineup_compares_at_least_two(self, name):
        assert len(LINEUPS[name]) >= 2, f'{name} compares nothing'

    @pytest.mark.parametrize('name,allowed', [
        ('openWeights', {'open', 'weights'}),
        ('closedWeights', {'closed'}),
    ])
    def test_a_lineup_named_after_openness_holds_what_it_names(self, name, allowed):
        """These two names are claims about every model standing in them.

        The rows are read as the difference the name states, so one model on the
        wrong side puts a published model under „closed weights" and nothing on
        the surface says otherwise. A lineup this installation has dropped is
        skipped rather than asserted about.
        """
        members = LINEUPS.get(name)
        if members is None:
            pytest.skip(f'{name} is not in this register')
        steps = {MODELS[m].get('openness') for m in members}
        assert steps <= allowed, f'{name}: {steps}'


FAMILIES = REGISTER.get('families', {})


def members(order: list) -> list[str]:
    """The models of a family, a place that holds several read flat."""
    return [m for place in order for m in (place if isinstance(place, list) else [place])]


class TestAFamilyOrderRestsOnAPageAndOnModelsTheRegisterKnows:
    """The members of a family stand in a list from the weakest to the
    strongest (since 2026-11-24), in the order the register names them. A place
    that is itself a list holds models that stand level ('Argon = Carbon').

    That order is a claim like any count: it carries what it rests on and the
    pages, it names only models the register holds, and no model stands in two
    places at once, or the list would have to pick one of them.
    """

    def test_there_are_families(self):
        assert FAMILIES, 'the register names no family'

    @pytest.mark.parametrize('name', sorted(FAMILIES))
    def test_it_names_its_basis_and_its_pages(self, name):
        family = FAMILIES[name]
        assert set(family) == {'order', 'basis', 'sources'}, family
        assert family['basis'].strip(), f'{name} says nothing about what its order rests on'
        assert family['sources'], f'{name} names no page'
        assert all(s.startswith('https://') for s in family['sources']), family['sources']

    @pytest.mark.parametrize('name', sorted(FAMILIES))
    def test_every_member_has_an_entry_of_one_maker(self, name):
        order = FAMILIES[name]['order']
        for place in order:
            if isinstance(place, list):
                assert len(place) >= 2 and all(isinstance(m, str) for m in place), \
                    f'{name}: a shared place holds two models or more, by name: {place}'
            else:
                assert isinstance(place, str), f'{name}: {place!r} is no model'
        flat = members(order)
        missing = [m for m in flat if m not in MODELS]
        assert not missing, f'{name} names models the register does not hold: {missing}'
        assert len(order) >= 2, f'{name} orders nothing'
        assert len(set(flat)) == len(flat), f'{name} names a model twice'
        makers = {MODELS[m].get('maker') for m in flat}
        assert len(makers) == 1, f'{name} spans makers: {makers}'

    def test_a_model_stands_in_one_family_at_most(self):
        seen = {}
        for name, family in FAMILIES.items():
            for m in members(family['order']):
                assert m not in seen, f'{m} stands in {seen[m]} and in {name}'
                seen[m] = name

    def test_the_route_hands_over_the_order_alone(self):
        from flask import Flask
        with Flask(__name__).app_context():
            answer = R.get_register().get_json()
        assert answer['families'] == {n: f['order'] for n, f in FAMILIES.items()}


class TestAnIdFindsItsEntryWhicheverProviderItCameThrough:
    """The same model reaches this installation through whichever provider is
    configured. A key per provider would go silent the moment that changes."""

    @pytest.mark.parametrize('given', [
        'glm-5.3',
        'mammouth/glm-5.3',
        'openrouter/~z-ai/glm-5.3',
    ])
    def test_the_prefix_comes_off(self, given):
        assert R.bare_name(given) == 'glm-5.3'
        assert R.facts_for(given, REGISTER) is MODELS['glm-5.3']

    def test_effort_and_provider_alias_resolve_to_register_entry(self):
        assert R.bare_name('mistral/deepseek-v4-1-flash-1017 none') == 'deepseek-v4-1-flash-1017'
        assert R.facts_for('mistral/deepseek-v4-1-flash-1017 none', REGISTER) is MODELS['deepseek-v4.1-flash-1017']
        assert R.facts_for('openrouter/deepseek/deepseek-v4.1-flash-1017 none', REGISTER) is MODELS['deepseek-v4.1-flash-1017']

    def test_a_model_it_does_not_hold_answers_nothing(self):
        assert R.facts_for('a-model-nobody-installed', REGISTER) is None

    def test_an_empty_id_answers_nothing(self):
        assert R.facts_for('', REGISTER) is None


class TestAnUnreadableRegisterCostsTheCardsAndNothingElse:
    def test_it_answers_empty_rather_than_raising(self, monkeypatch, tmp_path):
        monkeypatch.setattr(R, '_REGISTER_FILE', tmp_path / 'not-there.json')
        assert R.load_register() == {}
        assert R.facts_for('glm-5.3') is None


# --- the models layer of the Single Source of Truth ------------------------

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / 'devserver' / 'scripts'))
import build_from_ssot as SSOT  # noqa: E402
import yaml  # noqa: E402

MODELS_YAML = REPO / 'docs' / 'ssot' / 'models.yaml'
MODELS_DOC = yaml.safe_load(MODELS_YAML.read_text(encoding='utf-8'))
PROFILES = json.loads(R._PROFILES_FILE.read_text(encoding='utf-8'))
VARIANT_FAMILY = SSOT.model_variant_index(MODELS_DOC)


class TestTheModelsLayer:
    """docs/ssot/models.yaml: ten technical roles, 32 families, 121 variants,
    validated by the ModelsDoc branch of docs/ssot/schema.json."""

    def test_it_validates_against_the_schema(self):
        import jsonschema
        schema = json.loads((REPO / 'docs' / 'ssot' / 'schema.json').read_text(encoding='utf-8'))
        sub = {'$schema': schema['$schema'], '$defs': schema['$defs'], '$ref': '#/$defs/ModelsDoc'}
        errors = list(jsonschema.Draft202012Validator(sub).iter_errors(MODELS_DOC))
        assert not errors, [e.message for e in errors[:5]]

    def test_counts(self):
        assert MODELS_DOC['schema_kind'] == 'models'
        assert len(MODELS_DOC['roles']) == 10
        assert len(MODELS_DOC['families']) == 32
        assert sum(len(f['variants']) for f in MODELS_DOC['families'].values()) == 121
        assert len(VARIANT_FAMILY) == 121, 'a variant key stands in two families'

    def test_referential_integrity(self):
        errors: list[str] = []
        SSOT.check_models_doc(MODELS_DOC, errors)
        assert not errors, errors

    def test_every_configured_model_key_resolves(self):
        errors: list[str] = []
        SSOT.check_model_inventory_coverage(MODELS_DOC, errors)
        assert not errors, errors
        inventories = SSOT.model_inventory_keys()
        assert all(inventories.values()), 'an inventory came out empty'
        register_rel = R._REGISTER_FILE.relative_to(REPO).as_posix()
        assert inventories[register_rel] == list(MODELS), 'the register is read whole'

    def test_a_local_model_resolves_by_its_repository(self):
        """Bias Research 1 and 2 and Representation Engineering hold the
        repository of a model, not its alias; a repository that led nowhere
        left the model without the button to its profile (2026-12-19)."""
        from my_app.services import text_presets
        members = [m for row in text_presets.scenarios().values() for m in row.values()]
        assert members
        for m in members:
            assert MODELS_DOC['aliases'].get(m['id']) == m['alias'], m['id']

    def test_a_repository_without_its_alias_is_reported(self):
        errors: list[str] = []
        aliases = {a: t for a, t in MODELS_DOC['aliases'].items() if a != 'allenai/Olmo-3-7B-Instruct'}
        SSOT.check_model_inventory_coverage({**MODELS_DOC, 'aliases': aliases}, errors)
        assert len(errors) == 1 and 'allenai/Olmo-3-7B-Instruct' in errors[0]

    @pytest.mark.parametrize('alias', sorted(MODELS_DOC['aliases']))
    def test_an_alias_leads_to_a_variant_or_a_named_slot(self, alias):
        target = MODELS_DOC['aliases'][alias]
        assert target.startswith('@') or target in VARIANT_FAMILY, f'{alias} -> {target}'


class TestTheProfilesFile:
    """knowledge/model_profiles.json is generated from models.yaml and nothing else."""

    def test_it_is_in_sync_with_the_yaml(self):
        expected = SSOT.render_model_profiles_json(MODELS_DOC)
        assert R._PROFILES_FILE.read_text(encoding='utf-8') == expected, \
            'run devserver/scripts/build_from_ssot.py'

    def test_its_keys(self):
        assert list(PROFILES) == ['version', 'roles', 'place_roles', 'families', 'variants', 'aliases']
        assert PROFILES['version'] == MODELS_DOC['version']

    def test_every_variant_carries_its_family(self):
        assert list(PROFILES['variants']) == list(VARIANT_FAMILY)
        for key, fields in PROFILES['variants'].items():
            fam_id = fields['family_id']
            assert fam_id == VARIANT_FAMILY[key]
            assert {k: v for k, v in fields.items() if k != 'family_id'} == \
                MODELS_DOC['families'][fam_id]['variants'][key]

    def test_a_family_lists_its_variants_by_key(self):
        for fam_id, fam in PROFILES['families'].items():
            assert fam['variants'] == list(MODELS_DOC['families'][fam_id]['variants'])


class TestTheRouteHandsOverTheProfiles:
    def _answer(self):
        from flask import Flask
        with Flask(__name__).app_context():
            return R.get_register().get_json()

    def test_profiles_beside_the_register(self):
        answer = self._answer()
        assert set(answer) == {'models', 'lineups', 'families', 'profiles', 'configured'}
        assert answer['models'] == MODELS
        assert answer['lineups'] == LINEUPS
        assert answer['profiles'] == R.neutral_profiles({k: PROFILES[k] for k in R.PROFILE_KEYS})
        assert set(answer['profiles']) == set(R.PROFILE_KEYS)

    def test_missing_profiles_cost_the_profiles_alone(self, monkeypatch, tmp_path):
        monkeypatch.setattr(R, '_PROFILES_FILE', tmp_path / 'not-there.json')
        answer = self._answer()
        assert answer['profiles'] == {'roles': [], 'place_roles': {}, 'families': {},
                                      'variants': {}, 'aliases': {}}
        assert answer['models'] == MODELS

    def test_the_profiles_carry_no_sentence(self):
        """The register response is language-neutral: no {de, en} pair anywhere
        in the profiles. The sentences reach the surfaces through vue-i18n."""
        def pairs(node, path='profiles'):
            if isinstance(node, dict):
                if {'de', 'en'} & set(node):
                    yield path
                for k, v in node.items():
                    yield from pairs(v, f'{path}.{k}')
            elif isinstance(node, list):
                for i, v in enumerate(node):
                    yield from pairs(v, f'{path}[{i}]')
        assert list(pairs(self._answer()['profiles'])) == []

    def test_the_profiles_carry_ids_facts_and_keys(self):
        prof = self._answer()['profiles']
        assert prof['roles'] == sorted(MODELS_DOC['roles'])
        assert prof['place_roles'] == MODELS_DOC['place_roles']
        assert prof['aliases'] == MODELS_DOC['aliases']
        assert set(prof['families']) == set(MODELS_DOC['families'])
        for fam_id, fam in prof['families'].items():
            src = MODELS_DOC['families'][fam_id]
            assert fam['maker'] == src['maker']
            assert fam['sources'] == src['sources']
            assert fam['variants'] == list(src['variants'])
        for key, v in prof['variants'].items():
            src = MODELS_DOC['families'][v['family_id']]['variants'][key]
            assert v['name'] == src['name']
            expected = SSOT.model_variant_note_key(key) if 'variant_note' in src else None
            assert v['note_key'] == expected

    def test_every_note_key_is_a_managed_i18n_entry(self):
        """Each note key the route hands out names an entry of `docs.modelVariants`."""
        blocks = SSOT.model_docs_blocks(MODELS_DOC)
        managed = {e['entry_id'] for e in blocks['modelVariants']}
        keys = {v['note_key'] for v in self._answer()['profiles']['variants'].values() if v['note_key']}
        assert keys == managed

    def test_the_lookup_file_keeps_both_languages(self):
        """model_profiles.json stays bilingual: the lookup_model tool reads it."""
        for role in PROFILES['roles'].values():
            assert set(role['label']) == {'de', 'en'}
        for fam in PROFILES['families'].values():
            assert set(fam['maker_purpose']) == {'de', 'en'}



class TestTheRouteNamesTheConfiguredModels:
    """A dialogue surface names its model before the first turn: the route hands
    out the ids the installation runs each role on, read as the chat route reads
    them, and nothing else of the settings."""

    def _configured(self, monkeypatch, settings):
        from my_app.routes import chat_routes
        monkeypatch.setattr(chat_routes, 'get_user_setting',
                            lambda key, default=None: settings.get(key, default))
        from flask import Flask
        with Flask(__name__).app_context():
            return R.get_register().get_json()['configured']

    def test_each_slot_reads_its_setting(self, monkeypatch):
        got = self._configured(monkeypatch, {
            'RESONA_MODEL': 'p/together-model', 'PERSONA_MODEL': 'p/persona-model',
            'CODING_MODEL': 'p/coding-model', 'CHAT_HELPER_MODEL': ' p/help-model ',
        })
        assert got == {'together': 'p/together-model', 'contesting': 'p/persona-model',
                       'coding': 'p/coding-model', 'help': 'p/help-model'}

    def test_together_falls_back_to_the_persona_model(self, monkeypatch):
        got = self._configured(monkeypatch, {'RESONA_MODEL': '', 'PERSONA_MODEL': 'p/persona-model'})
        assert got['together'] == 'p/persona-model'

    def test_an_unset_role_is_empty_and_only_ids_go_out(self, monkeypatch):
        import config as _cfg
        for key in ('PERSONA_MODEL', 'RESONA_MODEL', 'CODING_MODEL', 'CHAT_HELPER_MODEL'):
            monkeypatch.setattr(_cfg, key, '', raising=False)
        got = self._configured(monkeypatch, {})
        assert got == {'together': '', 'contesting': '', 'coding': '', 'help': ''}


if __name__ == '__main__':
    sys.exit(pytest.main([__file__, '-q']))
