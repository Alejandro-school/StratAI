"""Reference-budget and native-age regressions, independent of any model call."""
from copy import deepcopy
import json

import pytest
from jsonschema import Draft202012Validator, ValidationError

from ai_coach.interpretation.replay_hypothesis_contract import (
    expand_reference_pool, last_observation_bound, reference_pool_schema,
)


def legacy_schema():
    reference = {'type': 'string', 'enum': [f'E{i}' for i in range(1, 15)]}
    ids = {'type': 'array', 'minItems': 1, 'uniqueItems': True, 'items': reference}
    text = {'type': 'string', 'minLength': 1}
    def obj(props):
        return {'type': 'object', 'additionalProperties': False,
                'properties': props, 'required': list(props)}
    link = obj({'fact_ids': ids, 'relevance': text})
    h = obj({'reading': text, 'explained_fact_ids': ids,
             'support': {'type': 'array', 'minItems': 1, 'items': link},
             'counterevidence': obj({'status': {'enum': ['identified', 'not_identified']},
                 'items': {'type': 'array', 'items': link},
                 'scope_id': {'const': 'selection_in_this_response'}}),
             'alternative': text})
    return {'oneOf': [obj({'status': {'const': 'interpretation'},
                          'hypotheses': obj({'H1': h})}),
                      obj({'status': {'const': 'abstention'}, 'hypotheses': obj({})})]}


def fragment(count=12):
    return {'status': 'interpretation', 'hypotheses': {'H1': {
        'references': [f'E{i + 1}' for i in range(count)], 'reading': 'Lectura literal.',
        'explained_reference_indices': [0],
        'support': [{'reference_indices': list(range(count)), 'relevance': 'Justificación conjunta.'},
                    {'reference_indices': [0], 'relevance': 'Otro enlace al mismo hecho.'}],
        'counterevidence': {'status': 'identified', 'items': [
            {'reference_indices': list(range(count)), 'relevance': 'Contraevidencia conjunta.'}],
            'scope_id': 'selection_in_this_response'}, 'alternative': 'Alternativa literal.'}}}


def test_all_twelve_atoms_can_have_grouped_support_and_counterevidence():
    schema = legacy_schema(); before = deepcopy(schema)
    value = fragment(); original = deepcopy(value)
    expanded = expand_reference_pool(value, schema)
    h = expanded['hypotheses']['H1']
    assert h['support'][0]['fact_ids'] == h['counterevidence']['items'][0]['fact_ids'] == value['hypotheses']['H1']['references']
    assert h['support'][1] == {'fact_ids': ['E1'], 'relevance': 'Otro enlace al mismo hecho.'}
    assert h['support'][0]['relevance'] == 'Justificación conjunta.'
    assert h['explained_fact_ids'] == ['E1']
    assert value == original and schema == before


@pytest.mark.parametrize('count', [1, 12])
def test_valid_pool_boundaries(count):
    value = fragment(count)
    assert expand_reference_pool(value, legacy_schema())['status'] == 'interpretation'


def test_thirteen_distinct_atoms_are_rejected_by_schema_before_composition():
    with pytest.raises(ValidationError):
        Draft202012Validator(reference_pool_schema(legacy_schema())).validate(fragment(13))


@pytest.mark.parametrize('variant', ['empty', 'duplicate', 'unknown', 'boolean', 'missing_index', 'negative', 'duplicate_index'])
def test_invalid_references_and_indices_are_never_repaired(variant):
    value = fragment(2); h = value['hypotheses']['H1']
    if variant == 'empty': h['references'] = []
    elif variant == 'duplicate': h['references'][1] = 'E1'
    elif variant == 'unknown': h['references'][0] = 'not-delivered'
    elif variant == 'boolean': h['support'][0]['reference_indices'] = [True]
    elif variant == 'missing_index': h['support'][0]['reference_indices'] = [2]
    elif variant == 'negative': h['support'][0]['reference_indices'] = [-1]
    else: h['support'][0]['reference_indices'] = [0, 0]
    original = deepcopy(value)
    with pytest.raises((ValidationError, ValueError)):
        expand_reference_pool(value, legacy_schema())
    assert value == original


def test_explained_atom_must_still_be_in_support():
    value = fragment(2)
    value['hypotheses']['H1']['support'] = [{'reference_indices': [1], 'relevance': 'No respalda E1.'}]
    with pytest.raises(ValueError, match='not in support'):
        expand_reference_pool(value, legacy_schema())


def test_abstention_preserves_the_original_shape():
    value = {'status': 'abstention', 'hypotheses': {}}
    assert expand_reference_pool(value, legacy_schema()) == value


@pytest.mark.parametrize('seconds', [8.0, 15.0])
def test_age_is_anchored_to_its_own_snapshot_without_recalculating(seconds):
    atom = {'seconds_in_window': seconds, 'qualifiers': {
        'observation_tick': 11764, 'age_seconds': .234375, 'age_ticks': 15}}
    original = deepcopy(atom)
    text = last_observation_bound('S4:18', atom)
    assert f'muestra de {seconds} segundos' in text
    assert json.dumps(atom['qualifiers'], separators=(',', ':')) in text
    assert 'al corte 12227' not in text and atom == original


def test_absent_age_is_not_invented():
    text = last_observation_bound('E1', {'seconds_in_window': 8, 'qualifiers': {'observation_tick': 2}})
    assert 'age_seconds' not in text and 'age_ticks' not in text


@pytest.mark.parametrize('seconds', [True, float('nan'), float('inf')])
def test_invalid_snapshot_date_is_rejected(seconds):
    with pytest.raises(ValueError, match='snapshot date'):
        last_observation_bound('E1', {'seconds_in_window': seconds, 'qualifiers': {}})
