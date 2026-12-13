"""Selection stays inside dated evidence already admitted by the individual archive."""

import pytest

from ai_coach.coaching.survey import build_survey, restore_survey_records
from ai_coach.interpretation.replay_player_evidence import build_player_evidence
from ai_coach.interpretation.replay_player_match import archive_round
from ai_coach.interpretation.replay_player_transport import digest
from ai_coach.tests.test_coaching_context import row
from ai_coach.tests.test_coaching_survey import all_records, source
from ai_coach.tests.test_replay_player_evidence import ROSTER, observation, source as projection


def state(who, tick, x, *, alive=True, team='T'):
    return row('player_state', tick, access='self_state' if who == 'T5' else 'team_context_conditional',
               team=team, steam_id=who, x=x, y=0, z=0, alive=alive)


def test_unpaired_incomplete_opponent_or_dead_states_do_not_trigger_extra_samples(monkeypatch):
    rows = []
    for t, x in [(1000, 0), (1064, 240), (1128, 0)]:
        rows.extend([state('T5', t, 0), state('CT1', t, x, team='CT'), state('T1', t, x, alive=False),
                     state('T2', t, None), state('T3', t + 1, x)])
    packet = build_survey(source(monkeypatch, rows))
    assert {r['observation_tick'] for r in all_records(packet)} == {1000, 1001, 1128, 1129}


def test_movement_retains_synchronous_originals_and_does_not_depend_on_later_positions(monkeypatch):
    def selected(end_x):
        rows = [r for t, x in [(1000, 0), (1064, 100), (1128, 0), (1192, end_x)]
                for r in (state('T5', t, 0), state('T1', t, x))]
        active = source(monkeypatch, list(reversed(rows)))
        packet = build_survey(active)
        original = restore_survey_records(packet, active)
        assert len({r['evidence_id'] for r in original}) == len(original)
        return [(r['observation_tick'], r['record']['steam_id'], r['record']['x']) for r in original
                if r['observation_tick'] < 1192]
    first = selected(0)
    assert first == selected(900)
    assert [r[:2] for r in first if r[0] == 1064] == [(1064, 'T1'), (1064, 'T5')]
    assert (1128, 'T1', 0) in first


def test_objective_preserves_dated_carrier_and_state_changes_even_when_the_ends_match(monkeypatch):
    steps = [('carried', 'T1'), ('carried', 'T5'), ('planting', 'T5'), ('carried', 'T5'),
             ('carried', 'T5'), ('carried', 'T1')]
    rows = [row('bomb', 1000+i, access='public_or_objective_proxy', state=phase, carrier_id=carrier)
            for i, (phase, carrier) in enumerate(steps)]
    packet = build_survey(source(monkeypatch, rows))
    assert [r['availability_tick'] for r in all_records(packet)] == [1000, 1001, 1002, 1003, 1005]


@pytest.mark.parametrize('initial', ['Canal', None])
def test_dated_area_after_a_gap_keeps_only_the_affected_pair(monkeypatch, initial):
    rows = []
    for t, area in enumerate((initial, None, 'Courtyard', 'Courtyard'), 1000):
        teammate = state('T1', t, 40)
        if area:
            teammate['record']['last_nav_area'] = {
                'name': area, 'source': 'canonical.player_states', 'observation_tick': t, 'availability_tick': t,
            }
        rows.extend([state('T5', t, 0), teammate, state('T2', t, 100)])
    selected = all_records(build_survey(source(monkeypatch, rows)))
    assert [(r['observation_tick'], r['record']['steam_id']) for r in selected if 1000 < r['observation_tick'] < 1003] == [
        (1002, 'T5'), (1002, 'T1')]


def test_parallel_movement_without_a_relative_change_does_not_expand_every_frame(monkeypatch):
    rows = [r for t in range(1000, 1160) for r in (state('T5', t, t), state('T1', t, t + 40))]
    selected = all_records(build_survey(source(monkeypatch, rows)))
    assert [r['observation_tick'] for r in selected] == [1000, 1000, 1159, 1159]


def test_survey_preserves_individual_and_conditional_observations_without_inventing_receipt():
    data = projection()
    missing = observation('7', 'not-admitted')
    missing['recipients'] = []
    data['information']['observations'] = [observation('7', 'own'), observation('9', 'other'), missing]
    context = build_player_evidence(data, ROSTER, target_player_id='7', source_alias='signal-fixture',
                                    purpose='discovery', tick_rate=64, public_deaths_complete=True)
    descriptor = dict(round=3, start_tick=90, end_tick=101, side='T', target_label='T2', roster=ROSTER)
    archive = archive_round(context, descriptor, target_id='7', source_sha256=digest(data))
    restored = restore_survey_records(build_survey(archive), archive)
    signals = [r for r in restored if r['kind'] == 'information_observation']
    assert [(r['access'], r['record']['observer_id']) for r in signals] == [
        ('individual_proxy', 'T2'), ('communication_conditional', 'T3')]
    assert all(r['recipient_id'] == 'T2' and r['availability_tick'] == r['observation_tick'] == 99 for r in signals)
    assert signals[1]['condition']
