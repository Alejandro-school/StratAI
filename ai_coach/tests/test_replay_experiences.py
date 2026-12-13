"""Development episodes preserve two independently validated causal readings."""
from copy import deepcopy
import hashlib
import json

import pytest

from ai_coach.datasets.replay_experiences import validate_experiences
from ai_coach.tests.test_replay_factual_round_guards import factual_packet, factual_view
from ai_coach.tests.test_replay_sound_information import packet as sound_packet
from ai_coach.interpretation.replay_utility_information import launcher_estimates


def episode(ticks=(100, 104), t0_index=0, phases=None):
    policy = sound_packet()['views'][0]
    views = [factual_view(tick, (phases or ['preplant'] * len(ticks))[i]) for i, tick in enumerate(ticks)]
    for view in views:
        tick = view['tick']
        view['schema_id'] = 'stratai.team_replay_projection@11'
        ally = deepcopy(view['frame']['players'][0])
        ally.update(steam_id='2', has_c4=False)
        ally['weapons'] = [w for w in ally['weapons'] if w != 'C4']
        ally['inventory_context']['weapons'] = [w for w in ally['inventory_context']['weapons'] if w != 'C4']
        ally['source']['reference'] = f'round:1:frame:{tick}:player:2'
        view['frame']['players'].append(ally)
        for field in ('information', 'utility_information', 'sound_information'):
            view[field] = deepcopy(policy[field])
            view[field].update(round_start_tick=100, observations=[])
        view['information'].update(contacts=[], known_team_players=[
            {'player_id': str(i), 'team': 'T', 'observation_tick': 100,
             'source': {'kind': 'demo_replay_frame', 'reference': f'round:1:frame:100:player:{i}'}}
            for i in (1, 2)], by_player=[{'player_id': str(i), 'observation_ids': []} for i in (1, 2)])
        view['utility_information'].update(source_status='unavailable', objects=[], segments=[],
            launcher_estimates=launcher_estimates([], 64),
            by_player=[{'player_id': str(i), 'observation_ids': []} for i in (1, 2)])
        view['sound_information'].update(source_status='unavailable', by_player=[
            {'player_id': str(i), 'individual_signal_ids': [], 'possible_shared_signal_ids': []} for i in (1, 2)])
        view['frame'].update(last_seen_markers=[], utility_markers=[], utility_segments=[])
    t0, t1 = factual_packet(*views[:t0_index + 1]), factual_packet(*views)
    t0['schema_id'] = t1['schema_id'] = 'stratai.replay_context_input@9'
    cut = ticks[t0_index]
    nominal = 100 if cut == 100 else 420
    candidate = dict(round=1, start_tick=100, origin_tick=100, origin_witness_tick=100,
        nominal_tick=nominal, cut_tick=cut, offset_ticks=nominal-cut, eligible=True, reason=None)
    priority = hashlib.sha256(json.dumps(['fixed', 1, 100, cut], separators=(',', ':')).encode()).hexdigest()
    manifest = dict(format='stratai.replay_development_experiences@1', development_only=True,
        training_allowed=False, independent_evaluation=False, product_supported=False,
        selection=dict(seed='fixed', algorithm='sha256_seed_round_start_cut_min_v1', population=1,
            probability=1, selected={**candidate, 'priority': priority}), candidates=[candidate],
        experience=dict(id='E001', round=1, round_start_tick=100, T0={**candidate, 'priority': priority},
            T1=dict(nominal_deadline_tick=cut+640, boundary_tick=cut+640, cut_tick=ticks[-1], offset_ticks=cut+640-ticks[-1],
                reasons=['deadline'], signals=[], pair_evaluable=True, terminal_only=False,
                censored=True, signal_observable_at_cut=False)))
    return manifest, deepcopy(t0), deepcopy(t1)


def test_two_real_reader_sessions_preserve_prefix_and_unknown_sources_without_a_model():
    result = validate_experiences(*episode())
    assert result['ok'] and result['pair_evaluable']
    assert result['cuts']['T0']['views'] == 1 and result['cuts']['T1']['views'] == 2
    assert not result['cuts']['T0']['receipt']['training_allowed']
    assert result['cuts']['T1']['facts_by_key']['own_player'] == 4


def test_a_real_plant_transition_witness_is_admitted_without_recommendations():
    manifest, t0, t1 = episode(phases=['preplant', 'planted'])
    manifest['experience']['T1'].update(boundary_tick=104, offset_ticks=0, reasons=['objective_change'],
        signals=[dict(kind='objective_change', tick=104, availability_tick=104)],
        censored=False, signal_observable_at_cut=True)
    result = validate_experiences(manifest, t0, t1)
    assert result['pair_evaluable'] and result['frontier_evidence_status'] == 'observable_prefix_checked'


@pytest.mark.parametrize('kind', ['population', 'priority', 'probability', 'future_grid', 'training', 'future_T1', 'hidden_custody'])
def test_selection_frontier_flags_and_model_boundary_tampering_are_rejected(kind):
    manifest, t0, t1 = episode()
    if kind == 'population':
        manifest['selection']['population'] = 2
    elif kind == 'priority':
        manifest['selection']['selected']['priority'] = '0' * 64
    elif kind == 'probability':
        manifest['selection']['probability'] = .5
    elif kind == 'future_grid':
        manifest['experience']['T0']['nominal_tick'] = 99
    elif kind == 'training':
        manifest['training_allowed'] = True
    elif kind == 'future_T1':
        manifest['experience']['T1']['boundary_tick'] = 103
    else:
        t0['next_cut_tick'] = 104
    with pytest.raises(ValueError):
        validate_experiences(manifest, t0, t1)


def test_a_valid_but_changed_shared_history_does_not_replace_T0():
    manifest, t0, t1 = episode()
    t1['views'][0]['frame']['players'][0]['money'] = 100
    with pytest.raises(ValueError, match='shared history'):
        validate_experiences(manifest, t0, t1)


def test_inserting_valid_earlier_views_cannot_renumber_the_T0_history_ids():
    manifest, t0, _ = episode((100, 104, 108), 1)
    _, _, expanded = episode((100, 102, 104, 108), 2)
    with pytest.raises(ValueError, match='shared history'):
        validate_experiences(manifest, t0, expanded)


@pytest.mark.parametrize('kind', ['kill', 'utility_received', 'objective_change', 'own_life_change'])
def test_observable_frontier_signal_needs_a_real_witness_in_the_second_packet(kind):
    manifest, t0, t1 = episode()
    manifest['experience']['T1'].update(boundary_tick=104, offset_ticks=0, reasons=[kind],
        signals=[dict(kind=kind, tick=104, availability_tick=104, id='invented',
                      observation_id='invented', previous_alive=True, alive=False)],
        censored=False, signal_observable_at_cut=True)
    with pytest.raises(ValueError, match='signal witness'):
        validate_experiences(manifest, t0, t1)


def test_terminal_frontier_retains_T0_without_delivering_an_outcome_or_replacing_the_case():
    manifest, t0, _ = episode()
    manifest['experience']['T1'].update(boundary_tick=102, cut_tick=100, offset_ticks=2,
        reasons=['round_end'], signals=[dict(kind='round_end', tick=102, availability_tick=102, witness_tick=104)],
        pair_evaluable=False, terminal_only=True, censored=True)
    result = validate_experiences(manifest, t0, None)
    assert not result['pair_evaluable'] and result['cuts']['T1'] is None
    assert result['frontier_evidence_status'] == 'external_witness_required'
    with pytest.raises(ValueError):
        validate_experiences(manifest, t0, t0)


def test_empty_population_is_a_successful_audited_absence_without_packet_replacement():
    manifest, _, _ = episode()
    manifest.update(candidates=[], experience=None)
    manifest['selection'].update(population=0, probability=None, selected=None)
    result = validate_experiences(manifest)
    assert result['ok'] and result['frontier_evidence_status'] == 'no_selected_candidate'


@pytest.mark.parametrize('after_t0', [True, False])
def test_dated_c4_witness_can_be_acquired_after_t0_or_remembered_before_an_unknown_snapshot(after_t0):
    manifest, t0, t1 = episode((100, 102, 104), 0 if after_t0 else 1)
    missing = 0 if after_t0 else 1
    for packet in (t0, t1):
        frame = packet['views'][missing]['frame']
        frame['bomb']['state'] = 'unknown'
        frame['bomb'].pop('carrier_id', None)
        for player in frame['players']:
            player['has_c4'] = False
            player['weapons'] = [w for w in player['weapons'] if w != 'C4']
            player['inventory_context']['weapons'] = [w for w in player['inventory_context']['weapons'] if w != 'C4']
    t1['views'][-1]['frame']['bomb']['state'] = 'planting'
    basis = 102 if after_t0 else 100
    manifest['experience']['T1'].update(boundary_tick=104, offset_ticks=0, reasons=['objective_change'],
        signals=[dict(kind='objective_change', tick=104, availability_tick=104, basis_tick=basis,
                      basis_observation_tick=basis, basis_availability_tick=basis)],
        censored=False, signal_observable_at_cut=True)
    assert validate_experiences(manifest, t0, t1)['frontier_evidence_status'] == 'observable_prefix_checked'
