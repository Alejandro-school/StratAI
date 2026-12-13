"""The local mission inventories evidence before judging or choosing highlights."""
from dataclasses import replace

import pytest

from ai_coach.coaching.entry_support import (
    Assessment, Cancellation, Restart, detect_entries, review_entries, summarize_entries,
)
from ai_coach.tests.test_coaching_context import row
from ai_coach.tests.test_coaching_survey import source


def state(player, tick, area, *, alive=True, team='T'):
    value = row('player_state', tick, steam_id=player, alive=alive, team=team,
                access='self_state' if player == 'T5' else 'team_context_conditional')
    value['record']['last_nav_area'] = dict(name=area, source='canonical.player_states',
                                            availability_tick=tick, observation_tick=tick)
    if player != 'T5':
        value['condition'] = 'Only with a justified source'
    return value


def pair(player, tick, area):
    return [state('T5', tick, 'Outside'), state(player, tick, area)]


def entries(count=4):
    return [value for n in range(count) for i, area in enumerate(['Lane', 'BombsiteA'])
            for value in pair(f'T{n+1}', 1100 + 100*n + 50*i, area)]


def read(monkeypatch, rows):
    return detect_entries(source(monkeypatch, rows))


def decision(signal, status='fulfilled', tick=None, **changes):
    values = dict(signal=signal, status=status, cut_tick=tick or signal.approach.available,
                  reviewer='expert-fixture', reason='reviewed from the perspective of the second player',
                  action='supported' if status == 'fulfilled' else 'covered another route',
                  alternative='follow teammate' if status in ('failed', 'valid_alternative') else None)
    return Assessment(**{**values, **changes})


def test_fourth_candidate_is_judged_before_summary_and_alternative_is_separate(monkeypatch):
    scan = read(monkeypatch, entries())
    assert len(scan.signals) == 4
    states = ('fulfilled', 'valid_alternative', 'fulfilled', 'failed')
    reviews = [decision(signal, s) for signal, s in zip(scan.signals, states, strict=True)]
    cards = review_entries(scan, reversed(reviews))
    assert [c.status for c in cards] == list(states)
    summary = summarize_entries(cards)
    assert summary['measurement'] == '2 de 3'
    assert summary['counts']['valid_alternative'] == 1
    assert summary['scored'] == 3 and summary['highlights'] == [cards[3].id]
    assert cards[3].assessment.alternative and cards[3].assessment.reason
    failures = review_entries(scan, [decision(s, 'failed') for s in scan.signals])
    summary = summarize_entries(failures)
    assert summary['measurement'] == '0 de 4' and len(summary['highlights']) == 3
    assert len(failures) == 4


def test_pending_insufficient_excluded_and_zero_do_not_mean_success_or_failure(monkeypatch):
    assert summarize_entries(review_entries(read(monkeypatch, [])))['measurement'] == 'sin medición'
    scan = read(monkeypatch, entries(3) + [state('T4', 1500, 'BombsiteB')])
    cards = review_entries(scan, [decision(scan.signals[0], 'excluded'),
                                   decision(scan.signals[1], 'valid_alternative')])
    assert [c.status for c in cards] == ['excluded', 'valid_alternative', 'pending', 'insufficient']
    summary = summarize_entries(cards)
    assert summary['measurement'] == 'sin medición' and summary['scored'] == 0
    assert summary['highlights'] == [] and sum(summary['counts'].values()) == 4
    assert all(card.reason for card in cards)


def test_waiting_across_cells_and_changing_zone_keeps_a_single_choice(monkeypatch):
    rows = [value for t, name in [(1010, 'Lane'), (1300, 'Door'), (1700, 'Door'),
                                  (2340, 'Door'), (2370, 'BombsiteA'), (2800, 'BombsiteA')]
            for value in pair('T1', t, name)]
    scan = read(monkeypatch, rows)
    signal, = scan.signals
    assert scan.units == 4 and signal.approach.available == 1300
    assert signal.ally == 'T1' and signal.target == 'T5'
    assert signal.approach.condition and signal.own.access == 'self_state'
    card, = review_entries(scan, [decision(signal, tick=1600, reason='waited for support then followed')])
    assert card.status == 'fulfilled' and card.assessment.cut_tick == 1600
    assert all(e.available <= 1600 for e in card.decision_evidence)
    assert signal.crossing.available == 2370 and signal.crossing not in card.decision_evidence


def repeated():
    return entries(1) + pair('T1', 1400, 'Lane') + pair('T1', 2800, 'BombsiteA')


def test_return_to_site_requires_a_new_documented_choice(monkeypatch):
    scan = read(monkeypatch, repeated())
    first, second = scan.signals
    one, = review_entries(scan, [decision(first)])
    assert one.signals == (first, second)
    assert summarize_entries([one])['measurement'] == '1 de 1'
    with pytest.raises(ValueError, match='restart'):
        review_entries(scan, [decision(first), decision(second, tick=1700)])
    restart = Restart(cancelled_tick=1400, reason='regrouped and could choose again')
    cards = review_entries(scan, [decision(first, 'excluded'),
                                  decision(second, tick=1700, restart=restart)])
    assert len(cards) == 2 and cards[1].assessment.restart == restart
    assert summarize_entries(cards)['measurement'] == '1 de 1'
    for invalid in [replace(restart, reason=' '), replace(restart, cancelled_tick=1100),
                    replace(restart, cancelled_tick=1700)]:
        with pytest.raises(ValueError, match='restart'):
            review_entries(scan, [decision(second, tick=1700, restart=invalid)])


def test_after_plant_dead_and_missing_approach_are_visible_but_not_personal_errors(monkeypatch):
    rows = entries(1) + [state('T5', 1210, 'Outside', alive=False), state('T2', 1210, 'Lane'),
                         state('T2', 1220, 'BombsiteB'),
                         row('bomb', 1300, access='public_or_objective_proxy', state='planted')]
    rows += [state('T1', 1350, 'Outside'), state('T1', 1400, 'BombsiteA')]
    scan = read(monkeypatch, rows)
    cards = review_entries(scan)
    assert [c.status for c in cards] == ['pending', 'excluded', 'excluded']
    assert cards[1].reason == 'target_dead' and cards[2].reason == 'after_plant'
    assert scan.plant.available == 1300
    assert summarize_entries(cards)['scored'] == 0
    with pytest.raises(ValueError):
        review_entries(scan, [decision(scan.signals[2])])


def test_no_allied_approach_from_hidden_opponent_self_dead_or_future_area(monkeypatch):
    rows = [state('T5', 1100, 'BombsiteA'), state('CT1', 1100, 'BombsiteB', team='CT'),
            state('T1', 1100, 'BombsiteB', alive=False), state('T3', 1100, 'BombsiteA')]
    rows[-1]['record']['last_nav_area']['availability_tick'] = 1500
    assert read(monkeypatch, rows).signals == ()
    with pytest.raises(ValueError, match='causal'):
        read(monkeypatch, [{**state('T1', 1100, 'Lane'), 'recipient_id': 'T1'}])


def test_archive_scope_duplicates_missing_action_and_backdating_fail_closed(monkeypatch):
    scan = read(monkeypatch, entries(1))
    first, = scan.signals
    item = decision(first)
    with pytest.raises(ValueError):
        review_entries(scan, [item, item])
    for invalid in [replace(item, signal=replace(first, archive_ref='other')),
                    replace(item, cut_tick=1099), replace(item, cut_tick=1151),
                    replace(item, status='failed'), replace(item, status='unknown'),
                    replace(item, action=''), replace(item, reason=' ')]:
        with pytest.raises(ValueError):
            review_entries(scan, [invalid])
    cards = review_entries(scan, [item])
    with pytest.raises(ValueError):
        summarize_entries(cards + cards)


def test_two_teammates_cannot_score_the_same_choice_twice(monkeypatch):
    rows = [r for t, area in [(1100, 'Lane'), (1300, 'BombsiteA')]
            for r in [*pair('T1', t, area), state('T2', t, area)]]
    scan = read(monkeypatch, rows)
    first, second = map(decision, scan.signals)
    with pytest.raises(ValueError, match='same decision'):
        review_entries(scan, [first, second])
    a, _ = review_entries(scan, [first])
    _, b = review_entries(scan, [second])
    with pytest.raises(ValueError, match='same decision'):
        summarize_entries([a, b])


def test_cancel_before_crossing_is_only_a_separate_attempt_with_expert_evidence(monkeypatch):
    rows = [r for tick, zone in [(1100, 'Lane'), (1200, 'Door'), (1300, 'Lane'),
                                  (1800, 'Door'), (1900, 'BombsiteA')] for r in pair('T1', tick, zone)]
    scan = read(monkeypatch, rows)
    final, = scan.signals
    assert len(review_entries(scan)) == 1
    earlier = next(s for s in scan.movements if s.crossing.available == 1200)
    aborted = decision(earlier, 'excluded', reason='entry cancelled before a choice was possible',
                       cancelled=Cancellation('BombsiteA', 1300))
    restart = Restart(1300, 'returned to Lane then made a fresh choice')
    resumed = decision(final, tick=1830, restart=restart)
    first, second = review_entries(scan, [resumed, aborted])
    assert first.status == 'excluded' and second.status == 'fulfilled'
    assert summarize_entries([first, second])['measurement'] == '1 de 1'
    for invalid in [decision(earlier), replace(aborted, cancelled=Cancellation('BombsiteA', 1199)),
                    replace(aborted, cancelled=Cancellation('BombsiteB', 1300))]:
        with pytest.raises(ValueError):
            review_entries(scan, [invalid, resumed])
    with pytest.raises(ValueError, match='restart'):
        review_entries(scan, [aborted, decision(final)])


def test_late_death_or_plant_cannot_erase_an_earlier_decision(monkeypatch):
    rows = entries(1)
    dead = read(monkeypatch, rows + [state('T5', 1120, 'Outside', alive=False)])
    with pytest.raises(ValueError, match='death'):
        review_entries(dead, [decision(dead.signals[0], tick=1140)])
    planted = read(monkeypatch, rows + [row('event', 1140, access='public_or_objective_proxy', type='bomb_plant')])
    assert review_entries(planted)[0].status == 'pending'
    with pytest.raises(ValueError, match='plant'):
        review_entries(planted, [decision(planted.signals[0], tick=1140)])
    for scan in (dead, planted):
        card, = review_entries(scan, [decision(scan.signals[0], tick=1110)])
        assert card.status == 'fulfilled' and all(e.available <= 1110 for e in card.decision_evidence)


def test_mixed_rounds_and_other_side_are_rejected(monkeypatch):
    first = read(monkeypatch, entries(1))
    other = detect_entries(source(monkeypatch, entries(1), number=2))
    with pytest.raises(ValueError, match='scope'):
        summarize_entries(review_entries(first) + review_entries(other))
    ct = source(monkeypatch, [])
    ct['context']['model_input']['side'] = 'CT'
    with pytest.raises(ValueError, match='perspective'):
        detect_entries(ct)


def test_clip_includes_continuation_but_not_plant_and_keeps_cut_evidence_separate(monkeypatch):
    rows = entries(1) + pair('T1', 1400, 'BombsiteA')
    scan = read(monkeypatch, rows + [row('bomb', 1500, access='public_or_objective_proxy', state='planted')])
    signal, = scan.signals
    assert signal.includes(1110) and signal.includes(1450)
    assert not signal.includes(1099) and not signal.includes(1500)
    changed = read(monkeypatch, rows + pair('T1', 1405, 'Lane'))
    assert not changed.signals[0].includes(1450)
    assert (review_entries(scan, [decision(signal)])[0].decision_evidence ==
            review_entries(changed, [decision(changed.signals[0])])[0].decision_evidence)


def test_public_death_without_later_self_sample_blocks_only_later_decision(monkeypatch):
    archive = source(monkeypatch, entries(1))
    archive['context']['model_input']['target_life'].update(public_death_tick=1120, can_act=False)
    scan = detect_entries(archive)
    signal, = scan.signals
    assert review_entries(scan, [decision(signal)])[0].status == 'fulfilled'
    with pytest.raises(ValueError, match='death'):
        review_entries(scan, [decision(signal, tick=1120)])


def test_new_site_crossing_does_not_inherit_score_from_confirmed_cancellation(monkeypatch):
    rows = pair('T1', 1100, 'Lane') + pair('T1', 1200, 'Door') + pair('T1', 1300, 'Lane')
    scan = read(monkeypatch, rows + pair('T1', 1800, 'BombsiteA'))
    aborted = decision(scan.movements[0], 'excluded', cancelled=Cancellation('BombsiteA', 1300))
    cards = review_entries(scan, [aborted])
    assert [c.status for c in cards] == ['excluded', 'pending']
    assert summarize_entries(cards)['measurement'] == 'sin medición'


def test_real_archive_rejects_mutation_and_wrong_purpose_without_stub():
    from ai_coach.tests.test_coaching_flow import real_archive

    archive = real_archive(5)
    scan = detect_entries(archive)
    assert (scan.round, scan.target, scan.archive_ref) == (5, 'T3', archive['archive_sha256'])
    archive['context']['model_input']['records'][0]['availability_tick'] = 1
    with pytest.raises(ValueError):
        detect_entries(archive)
    with pytest.raises(ValueError):
        detect_entries(real_archive(5, purpose='judgment'))
