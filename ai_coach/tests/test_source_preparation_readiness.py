from copy import deepcopy
import json

import pytest

from ai_coach.audits.source_preparation_readiness import assess_preparation


def evidence():
    return {'report_format': 'stratai.b3_new_evidence_reconciliation@1', 'gate': 'blocked', 'split_created': False,
        'components': [{'alias': 'C004', 'identity_status': 'accredited', 'physical_anchor': True,
            'quarantined': False, 'map': {'status': 'known', 'value': 'de_mirage'},
            'game_patch': {'status': 'unknown', 'value': None}, 'organization_status': 'unknown', 'series_status': 'unknown',
            'exposure_status': 'known_development', 'blockers': ['patch_compatibility_not_established',
                'team_series_overlap_assessment_pending', 'custody_and_independence_not_confirmed']} ]}


def test_known_development_can_prepare_scope_without_reserved_test_roles():
    result = assess_preparation(evidence())
    assert result['development_scope']['status'] == 'candidate_available'
    assert result['development_scope']['components'] == ['C004']
    assert result['independent_evaluation']['reported_gate'] == 'blocked'
    assert result['execution_authorized'] is False and result['split_created'] is False


@pytest.mark.parametrize('field,value,reason', [
    ('exposure_status', 'unknown', 'not_known_development'),
    ('identity_status', 'proposed', 'identity_not_accredited'),
    ('physical_anchor', False, 'physical_anchor_not_accredited'),
    ('quarantined', True, 'quarantined_evidence'),
    ('map', {'status': 'unknown', 'value': None}, 'mirage_not_accredited'),
    ('map', {'status': 'known', 'value': 'de_inferno'}, 'mirage_not_accredited'),
])
def test_unknown_or_conflicting_source_is_not_selected(field, value, reason):
    data = evidence(); data['components'][0][field] = value
    result = assess_preparation(data)
    assert result['development_scope']['components'] == []
    assert reason in result['components'][0]['source_blockers']


def test_patch_series_and_roles_do_not_become_universal_source_vetoes():
    result = assess_preparation(evidence())
    assert result['components'][0]['source_blockers'] == []
    assert set(result['components'][0]['conditional_checks']) == {'geometry_and_version_compatibility', 'evaluation_overlap_design'}
    assert result['independent_evaluation']['requested_new_lot'] == {'development': 12, 'validation': 6, 'test': 12, 'total': 30}


def test_preparation_does_not_fill_missing_episode_facts_or_mutate_input():
    data = evidence(); before = deepcopy(data); result = assess_preparation(data)
    assert data == before
    assert result['causal_episode_validated'] is False
    assert result['custody_appointments'] == []


def test_duplicate_aliases_rejected():
    data = evidence(); data['components'] *= 2
    with pytest.raises(ValueError): assess_preparation(data)


def test_missing_or_unsupported_contract_rejected():
    with pytest.raises(ValueError): assess_preparation({'components': []})


@pytest.mark.parametrize('invalid', [None, [], {'report_format': 'stratai.b3_new_evidence_reconciliation@1', 'components': [None]},
    {'report_format': 'stratai.b3_new_evidence_reconciliation@1', 'components': [{'alias': 'C004', 'map': 'SECRET'}]}])
def test_invalid_input_types_fail_at_assessment_boundary(invalid):
    with pytest.raises(ValueError): assess_preparation(invalid)


@pytest.mark.parametrize('gate', ['C:/private/SECRET', {'identity': 'SECRET'}, ['SECRET'], None])
def test_malformed_reported_gate_never_copies_private_content(gate):
    data = evidence(); data['gate'] = gate
    result = assess_preparation(data)
    assert result['independent_evaluation']['reported_gate'] == 'unknown'
    assert 'SECRET' not in json.dumps(result)
