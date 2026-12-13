from copy import deepcopy

import pytest

from ai_coach.interpretation.replay_player_match import (
    index_match, archive_round, history_page, check_archive, resolve_match_evidence,
)
from ai_coach.interpretation.replay_coach_evidence import _digest
from ai_coach.interpretation.replay_player_evidence import build_player_evidence
from ai_coach.tests.test_replay_player_evidence import source, ROSTER


def native_match():
    def frame(tick, side, target=True):
        other = 'CT' if side == 'T' else 'T'
        people = [{'steam_id': '2', 'name': 'P02', 'team': other, 'alive': True, 'health': 100}]
        if target:
            people.append({'steam_id': '7', 'name': 'P07', 'team': side, 'alive': True, 'health': 100})
        return {'tick': tick, 'players': people}
    return {'metadata': {'tick_rate': 64}, 'rounds': [
        {'round': 1, 'start_tick': 100, 'end_tick': 120,
         'frames': [frame(100, 'T'), frame(104, 'T'), frame(108, 'T', False)],
         'events': [{'type': 'kill', 'tick': 80, 'victim_id': '7', 'victim_team': 'CT'},
                    {'type': 'kill', 'tick': 108, 'victim_id': '7', 'victim_team': 'T'}]},
        {'round': 13, 'start_tick': 200, 'end_tick': 220,
         'frames': [frame(200, 'CT'), frame(204, 'CT')], 'events': []}]}


def index(data=None):
    return index_match(data or native_match(), target_id='7', source_alias='case', identity_scope='match_global')


def test_match_tracks_identity_across_side_change_without_equating_role_labels():
    data = native_match(); before = deepcopy(data)
    result = index(data)
    assert result['participant_ref'] == 'M7'
    assert [(r['round'], r['side'], r['target_label']) for r in result['rounds']] == [(1, 'T', 'T1'), (13, 'CT', 'CT1')]
    assert data == before


def test_warmup_death_does_not_kill_new_round_and_postmortem_absence_is_explicit():
    row = index()['rounds'][0]
    assert row['public_death_tick'] == 108
    assert row['events_before_start_excluded'] == 1
    assert row['presence_gaps'] == [{'first_tick': 108, 'last_tick': 108, 'frames': 1,
                                    'status': 'absent_after_public_death'}]
    assert row['unexplained_absence_frames'] == 0


def test_alive_missing_state_is_a_gap_without_inventing_a_death_or_position():
    data = native_match(); data['rounds'][0]['events'] = []
    row = index(data)['rounds'][0]
    assert row['public_death_tick'] is None and row['unexplained_absence_frames'] == 1
    assert row['presence_gaps'][0]['status'] == 'unexplained_absence'


@pytest.mark.parametrize('damage', ['changed_name', 'side_during_round', 'duplicate_tick', 'overlap', 'duplicate_round', 'missing_target'])
def test_identity_and_round_boundaries_reject_ambiguous_native_inputs(damage):
    data = native_match()
    if damage == 'changed_name': data['rounds'][1]['frames'][0]['players'][1]['name'] = 'someone_else'
    elif damage == 'side_during_round': data['rounds'][0]['frames'][1]['players'][1]['team'] = 'CT'
    elif damage == 'duplicate_tick': data['rounds'][0]['frames'][1]['tick'] = 100
    elif damage == 'overlap': data['rounds'][1]['start_tick'] = 110
    elif damage == 'duplicate_round': data['rounds'][1]['round'] = 1
    else: data['rounds'][0]['frames'][0]['players'] = data['rounds'][0]['frames'][0]['players'][:1]
    with pytest.raises(ValueError): index(data)


def test_match_global_alias_provenance_is_required():
    with pytest.raises(ValueError, match='global'):
        index_match(native_match(), target_id='7', source_alias='case', identity_scope='round_local')


def archived(number, start, side='T', purpose='discovery', policy=None, cut_tick=None):
    data = source()
    def shift(value):
        if isinstance(value, dict):
            return {key: item + start - 100 if key in ('tick', 'observation_tick', 'availability_tick') and type(item) is int
                    else shift(item) for key, item in value.items()}
        if isinstance(value, list): return [shift(item) for item in value]
        return value
    data = shift(data); data['round'] = number; data['side'] = side
    if cut_tick is not None: data['tick'] = cut_tick
    if policy is not None: data['sound_information']['geometry_revision'] = policy
    roster = deepcopy(ROSTER)
    if side == 'CT':
        for person in roster: person['team'] = 'CT' if person['team'] == 'T' else 'T'
        for frame in [data['frame'], *data['frames']]:
            for person in frame['players']: person['team'] = 'CT'
    context = build_player_evidence(data, roster, target_player_id='7', source_alias='case', purpose=purpose,
                                    public_deaths_complete=True)
    descriptor = {'round': number, 'start_tick': start, 'end_tick': start+1,
                  'side': side, 'roster': roster, 'target_label': 'T2' if side == 'T' else 'CT2'}
    return archive_round(context, descriptor, target_id='7', source_sha256='a'*64)


def test_history_cannot_read_future_or_same_round_even_before_touching_loader():
    active = archived(13, 300, 'CT')
    calls = []
    def loader(number): calls.append(number); raise AssertionError('future loaded')
    for number in (13, 14, 20):
        with pytest.raises(ValueError, match='causal scope'):
            history_page(loader, active, round_number=number)
    assert calls == []


@pytest.mark.parametrize('start,end', [(102, 101), (100, 100), (-1, 101), (True, 101), (100, 101.0)])
def test_archive_admission_rejects_rehashed_impossible_or_noninteger_epoch(start, end):
    archive = archived(1, 100)
    archive['start_tick'] = archive['descriptor']['start_tick'] = start
    archive['end_tick'] = archive['descriptor']['end_tick'] = end
    archive['archive_sha256'] = _digest({k: v for k, v in archive.items() if k != 'archive_sha256'})
    with pytest.raises(ValueError, match='epoch'):
        check_archive(archive)


@pytest.mark.parametrize('legacy', [False, True])
@pytest.mark.parametrize('field,value', [('player_id', '5'), ('name', 'P05'), ('team', 'CT')])
def test_archive_roster_cannot_be_rebound_independently_of_source(field, value, legacy):
    from ai_coach.interpretation.replay_coach_evidence import _identities
    archive = archived(1, 100)
    if legacy:
        archive['context']['bindings'].pop('source_roster', None)
    archive['descriptor']['roster'][0][field] = value
    _, labels, _ = _identities(archive['descriptor']['roster'])
    archive['person_bindings'] = {label: 'M' + native for native, label in labels.items()}
    archive['archive_sha256'] = _digest({k: v for k, v in archive.items() if k != 'archive_sha256'})
    with pytest.raises(ValueError):
        check_archive(archive)


def test_new_archive_keeps_complete_roster_locally_and_old_valid_binding_remains_admissible():
    archive = archived(1, 100)
    assert archive['context']['bindings']['source_roster'] == archive['descriptor']['roster']
    assert 'source_roster' not in archive['context']['model_input']
    legacy = deepcopy(archive)
    del legacy['context']['bindings']['source_roster']
    legacy['archive_sha256'] = _digest({k: v for k, v in legacy.items() if k != 'archive_sha256'})
    assert check_archive(legacy) is legacy


def test_archive_constructor_requires_roster_from_actual_individual_source():
    archive = archived(1, 100)
    descriptor = deepcopy(archive['descriptor'])
    descriptor['roster'][0]['player_id'] = '5'
    with pytest.raises(ValueError):
        archive_round(archive['context'], descriptor, target_id='7', source_sha256='a' * 64)


def test_legacy_roster_binding_includes_identity_of_enemy_absent_from_projection():
    from ai_coach.interpretation.replay_coach_evidence import _identities
    roster = [*deepcopy(ROSTER), {'player_id': '4', 'team': 'CT', 'name': 'P04'}]
    context = build_player_evidence(source(), roster, target_player_id='7', source_alias='case',
                                    purpose='discovery', public_deaths_complete=True)
    descriptor = {'round': 3, 'start_tick': 100, 'end_tick': 101,
                  'side': 'T', 'roster': roster, 'target_label': 'T2'}
    value = archive_round(context, descriptor, target_id='7', source_sha256='a' * 64)
    del value['context']['bindings']['source_roster']
    value['descriptor']['roster'][-1]['player_id'] = '5'
    _, labels, _ = _identities(value['descriptor']['roster'])
    value['person_bindings'] = {label: 'M' + native for native, label in labels.items()}
    value['archive_sha256'] = _digest({k: v for k, v in value.items() if k != 'archive_sha256'})
    with pytest.raises(ValueError, match='roster'):
        check_archive(value)


def test_history_preserves_round_scoped_references_roles_and_access():
    previous = archived(1, 100); active = archived(13, 300, 'CT')
    page = history_page(lambda _: previous, active, round_number=1, limit=100)
    assert page['participant_ref'] == 'M7' and page['role_label'] == 'T2'
    assert all(r['evidence_id'].startswith('H1:E') and r['recipient_id'] == 'T2' for r in page['records'])
    assert {r['access'] for r in page['records']} >= {'self_state', 'team_context_conditional'}
    assert page['person_bindings']['T2'] == 'M7'
    assert page['more'] is False and page['model_received_ids'] == [r['evidence_id'] for r in page['records']]
    assert page['human_perception_confirmed'] is False


def test_history_filters_before_pagination_and_keeps_original_record_ordinals():
    previous = archived(1, 100); active = archived(2, 200)
    page = history_page(lambda _: previous, active, round_number=1, kinds=['player_state'], limit=1)
    assert page['total_for_filter'] == 3 and page['more'] is True
    second = history_page(lambda _: previous, active, round_number=1, kinds=['player_state'], limit=1,
                          cursor=page['next_cursor'])
    assert page['records'][0]['evidence_id'] != second['records'][0]['evidence_id']
    assert second['records'][0]['kind'] == 'player_state'
    with pytest.raises(ValueError, match='cursor'):
        history_page(lambda _: previous, active, round_number=1, kinds=['projectiles'], limit=1,
                     cursor=page['next_cursor'])
    changed_cut = deepcopy(active)
    changed_cut['cut_tick'] += 1
    with pytest.raises(ValueError):
        history_page(lambda _: previous, changed_cut, round_number=1, kinds=['player_state'], limit=1,
                     cursor=page['next_cursor'])


def test_history_excludes_dates_before_pagination_and_does_not_reveal_future_totals():
    previous = archived(1, 100); active = archived(2, 200)
    page = history_page(lambda _: previous, active, round_number=1, through_tick=99)
    assert page['records'] == [] and page['total_for_filter'] == 0 and page['more'] is False


def test_history_rejects_future_date_parameter_and_wrong_source_cursor():
    previous = archived(1, 100); active = archived(2, 200)
    with pytest.raises(ValueError, match='causal scope'):
        history_page(lambda _: previous, active, round_number=1, through_tick=202)
    first = history_page(lambda _: previous, active, round_number=1, limit=1)
    other = archived(1, 100); other['source_sha256'] = 'b'*64
    with pytest.raises(ValueError):
        history_page(lambda _: other, active, round_number=1, limit=1, cursor=first['next_cursor'])


def test_archive_refuses_identity_drift_and_query_limits_are_bounded():
    previous = archived(1, 100); active = archived(2, 200)
    for limit in (0, 101, True):
        with pytest.raises(ValueError): history_page(lambda _: previous, active, round_number=1, limit=limit)
    with pytest.raises(ValueError, match='bytes'):
        history_page(lambda _: previous, active, round_number=1, max_bytes=50)
    context = deepcopy(previous['context']); context['model_input']['target_label'] = 'T3'
    with pytest.raises(ValueError):
        archive_round(context, previous['descriptor'], target_id='7', source_sha256='a'*64)


def current_self_id(archive):
    ids = {r['evidence_id'] for r in archive['context']['model_input']['records'] if r['access'] == 'self_state'}
    return next(alias for alias,native in archive['wire_bindings']['evidence_aliases'].items() if native in ids)


def test_rehashed_archive_metadata_must_still_match_its_causal_context():
    data = archived(1, 100)
    data['cut_tick'] += 1
    data['archive_sha256'] = _digest({k:v for k,v in data.items() if k != 'archive_sha256'})
    with pytest.raises(ValueError, match='binding'):
        check_archive(data)


def test_historical_citations_require_exposure_and_their_own_conditional_dependency():
    old = archived(1, 100); active = archived(13, 300, 'CT', 'judgment')
    page = history_page(lambda _: old, active, round_number=1, limit=100)
    historical = next(r['evidence_id'] for r in page['records'] if r['access'] == 'team_context_conditional')
    own = current_self_id(active)
    with pytest.raises(ValueError, match='provided'):
        resolve_match_evidence(active, lambda _: old, [own,historical], actor_label='CT2')
    exposed = {historical:old['archive_sha256']}
    with pytest.raises(ValueError, match='conditional'):
        resolve_match_evidence(active, lambda _: old, [own,historical], actor_label='CT2', history_exposed=exposed)
    result = resolve_match_evidence(active, lambda _: old, [own,historical], actor_label='CT2',
                                    history_exposed=exposed, conditional_ids=[historical])
    assert len(result) == 2 and result[1]['round'] == 1
    assert result[1]['participant_ref'] == 'M7' and result[1]['role_label'] == 'T2'


def test_historical_reference_does_not_authorize_another_actor_or_future_round():
    active = archived(13, 300, 'CT', 'judgment'); own = current_self_id(active)
    calls = []
    def no_load(number): calls.append(number); raise AssertionError('future loaded')
    with pytest.raises(ValueError):
        resolve_match_evidence(active, no_load, [own,'H20:E1'], actor_label='CT2', history_exposed={'H20:E1':'x'})
    with pytest.raises(ValueError):
        resolve_match_evidence(active, no_load, [own], actor_label='T2')
    assert calls == []


def test_transport_alias_rebinding_is_rejected_even_after_rehash_and_warm_admission():
    good = archived(1, 100)
    check_archive(good)
    bad = deepcopy(good)
    aliases = bad['wire_bindings']['evidence_aliases']
    own = current_self_id(bad)
    clocks = {r['evidence_id'] for r in bad['context']['model_input']['records'] if r['kind'] == 'clock_display'}
    aliases[own] = next(iter(clocks))
    bad['archive_sha256'] = _digest({k:v for k,v in bad.items() if k != 'archive_sha256'})
    with pytest.raises(ValueError): check_archive(bad)


def test_history_page_carries_its_own_channel_qualifiers_and_tick_units():
    old = archived(1, 100, policy='old-geometry')
    active = archived(13, 300, 'CT', policy='new-geometry')
    page = history_page(lambda _: old, active, round_number=1, limit=1)
    assert page['tick_rate'] == 64
    assert page['source_policies'] == old['context']['model_input']['source_policies']
    assert page['source_policies']['channels']['sound_information']['geometry_revision'] == 'old-geometry'
    assert page['source_policies'] != active['context']['model_input']['source_policies']


def reseal_archive(value):
    from ai_coach.interpretation.replay_player_transport import pack_player_input
    packet = value['context']['model_input']
    value['context']['bindings']['model_input_sha256'] = _digest(packet)
    value['wire_input'], value['wire_bindings'] = pack_player_input(packet)
    value['archive_sha256'] = _digest({k: v for k, v in value.items() if k != 'archive_sha256'})
    return value


@pytest.mark.parametrize('damage', ['record', 'future', 'recipient', 'kind', 'access', 'condition', 'observation', 'omission'])
def test_rehashed_transport_cannot_change_individual_facts_or_admission(damage):
    value = archived(1, 100)
    check_archive(value)
    packet = value['context']['model_input']
    row = next(r for r in packet['records'] if r['kind'] == 'player_state' and r['access'] == 'team_context_conditional')
    if damage == 'record':
        row['record']['health'] = 17
        value['context']['bindings']['evidence'][row['evidence_id']]['record_sha256'] = _digest(row['record'])
    elif damage == 'future': row['availability_tick'] = value['cut_tick']+1
    elif damage == 'recipient': row['recipient_id'] = 'T1'
    elif damage == 'kind': row['kind'] = 'event'
    elif damage == 'access':
        row['access'] = 'self_state'
        value['context']['bindings']['evidence'][row['evidence_id']]['access'] = 'self_state'
    elif damage == 'condition': row['condition'] = ''
    elif damage == 'observation': row['observation_tick'] -= 1
    else: packet['records'].remove(row)
    reseal_archive(value)
    with pytest.raises(ValueError, match='individual|source|provenance|causal'):
        check_archive(value)


def test_history_response_metadata_cannot_mutate_its_source_archive():
    previous = archived(1, 100)
    active = archived(2, 200, purpose='judgment')
    before = deepcopy(previous)
    page = history_page(lambda _: previous, active, round_number=1)
    page['person_bindings']['T2'] = 'changed'
    assert previous == before
    assert check_archive(previous) is previous


@pytest.mark.parametrize('kind', ['self_action', 'not_a_kind'])
def test_history_rejects_unknown_kinds_before_loading(kind):
    active = archived(2, 200, purpose='judgment')
    with pytest.raises(ValueError, match='kind'):
        history_page(lambda _: pytest.fail('invalid kind must not load history'), active,
                     round_number=1, kinds=[kind])


def test_warm_archive_admission_reuses_only_content_validated_success(monkeypatch):
    import ai_coach.interpretation.replay_player_match as module
    value = archived(1, 100)
    module._ADMITTED_ARCHIVES.clear()
    original = module.restore_player_projection
    calls = []
    def counted(context):
        calls.append(context)
        return original(context)
    monkeypatch.setattr(module, 'restore_player_projection', counted)
    check_archive(value)
    check_archive(value)
    assert len(calls) == 1
    value['context']['model_input']['records'][0]['availability_tick'] += 100
    with pytest.raises(ValueError, match='integrity'):
        check_archive(value)
    reseal_archive(value)
    with pytest.raises(ValueError):
        check_archive(value)
    assert len(calls) == 2
