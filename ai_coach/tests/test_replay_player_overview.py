from copy import deepcopy

import pytest

from ai_coach.interpretation.replay_player_evidence import build_player_evidence
from ai_coach.interpretation.replay_player_match import archive_round
from ai_coach.interpretation.replay_player_overview import build_overview, evidence_page, resolve_expanded_claim
from ai_coach.interpretation.replay_player_transport import canonical, _rewrite_references
from ai_coach.tests.test_replay_player_evidence import source, ROSTER, observation


def archive(*, purpose='discovery', cut=1500, side='T'):
    data=source();data.update(tick=cut,round=1,availability_tick=cut,side=side)
    data['frame']['players'][1].update(x=10,y=20,z=0,health=100,money=900)
    data['frames']=[deepcopy(data['frame'])]
    data['frame']=deepcopy(data['frame']);data['frame']['tick']=cut
    data['frame']['players'][1].update(x=15,y=25,observation_tick=cut,availability_tick=cut)
    data['frames'].append(deepcopy(data['frame']))
    data['sound_information']['observations']=[observation('9','possible-call')]
    roster=deepcopy(ROSTER)
    if side=='CT':
        for p in roster:p['team']='CT' if p['team']=='T' else 'T'
        for f in [data['frame'],*data['frames']]:
            for p in f['players']:p['team']='CT'
    context=build_player_evidence(data,roster,target_player_id='7',source_alias='case',purpose=purpose,public_deaths_complete=True)
    descriptor={'round':1,'start_tick':100,'end_tick':max(1500,cut),'side':side,'roster':roster,'target_label':'T2' if side=='T' else 'CT2'}
    return archive_round(context,descriptor,target_id='7',source_sha256='a'*64)


def test_every_time_cell_including_empty_cells_is_present_without_an_error_label():
    active=archive();before=canonical(active);index=build_overview(active,bin_seconds=10)
    assert index['pressure_assessment']=='not_evaluated'
    assert sum(c['record_count'] for c in index['cells'])==len(active['context']['model_input']['records'])
    assert any(c['record_count']==0 and c['state_groups']==[] for c in index['cells'])
    assert index['cells'][0]['from_tick']==99 and index['cells'][-1]['before_tick']==1501
    assert all(a['before_tick']==b['from_tick'] for a,b in zip(index['cells'],index['cells'][1:]))
    assert canonical(active)==before


def test_overview_preserves_own_positions_conditional_team_context_and_clock_units():
    active=archive();index=build_overview(active)
    groups=[g for c in index['cells'] for g in c['state_groups']]
    own=[g for g in groups if g['access']=='self_state']
    assert own[0]['first']['values']['x']==10 and own[-1]['last']['values']['x']==15
    assert all(g['condition'] for g in groups if g['access']=='team_context_conditional')
    packet=active['context']['model_input']
    assert index['source_policies']==packet['source_policies'] and index['tick_rate']==packet['tick_rate']


def test_fresh_judgment_overview_does_not_emit_future_round_end_or_death():
    active=archive(purpose='judgment',cut=200);index=build_overview(active)
    assert index['cut_tick']==200 and index['cells'][-1]['before_tick']==201
    assert 'end_tick' not in index and 'public_death_tick' not in index
    assert all(c['from_tick']<=200 for c in index['cells'])


def test_expansion_is_exact_and_all_pages_cover_original_order_without_omissions():
    active=archive();original=active['context']['model_input']['records'];received=[];cursor=None
    while True:
        page=evidence_page(active,cursor=cursor,limit=2)
        received.extend(page['records']);cursor=page['next_cursor']
        if not page['more']:break
    assert [r['evidence_id'] for r in received]==list(active['wire_bindings']['evidence_aliases'])
    assert len(received)==len(original)
    reverse={native:short for short,native in active['wire_bindings']['reference_aliases'].items()}
    expected=[_rewrite_references(o,lambda ref:reverse[ref]) for o in original]
    assert all({k:v for k,v in r.items() if k!='evidence_id'}=={k:v for k,v in o.items() if k!='evidence_id'}
               for r,o in zip(received,expected))


def test_page_filters_before_counts_and_binds_cursor_to_query_and_archive():
    active=archive();first=evidence_page(active,kinds=['player_state'],limit=1)
    assert all(r['kind']=='player_state' for r in first['records'])
    assert first['total_for_filter']==sum(r['kind']=='player_state' for r in active['context']['model_input']['records'])
    with pytest.raises(ValueError):evidence_page(active,kinds=['round_context'],limit=1,cursor=first['next_cursor'])
    with pytest.raises(ValueError):evidence_page(archive(side='CT'),kinds=['player_state'],limit=1,cursor=first['next_cursor'])
    for kwargs in ({'before_tick':1502},{'from_tick':True},{'max_bytes':20},{'limit':101}):
        with pytest.raises(ValueError):evidence_page(active,**kwargs)


def test_empty_expansion_is_a_bounded_query_not_a_claim_that_no_pressure_existed():
    page=evidence_page(archive(),from_tick=800,before_tick=900)
    assert page['records']==[] and not page['more'] and page['total_for_filter']==0
    assert page['coverage']=='requested_filter_only' and page['human_perception_confirmed'] is False


def test_index_reference_alone_cannot_authorize_unexpanded_citations():
    active=archive(purpose='judgment');page=evidence_page(active,kinds=['player_state'],accesses=['self_state'])
    eid=page['model_received_ids'][0]
    with pytest.raises(ValueError):resolve_expanded_claim(active,[eid],actor_label='T2',received={})
    result=resolve_expanded_claim(active,[eid],actor_label='T2',received={eid:page['archive_ref']})
    assert result
    with pytest.raises(ValueError):resolve_expanded_claim(active,[eid],actor_label='T1',received={eid:page['archive_ref']})


def test_oversized_time_span_stops_before_building_unbounded_cells():
    with pytest.raises(ValueError,match='cell limit'):
        build_overview(archive(cut=3000000))


def test_malformed_filter_and_exposure_types_reject_cleanly():
    active=archive(purpose='judgment')
    with pytest.raises(ValueError):evidence_page(active,kinds=[{}])
    with pytest.raises(ValueError):resolve_expanded_claim(active,['E1'],actor_label='T2',received=None)


def test_discovery_and_foreign_exposure_cannot_authorize_a_judgment():
    active=archive();page=evidence_page(active,kinds=['player_state'],accesses=['self_state'])
    eid=page['model_received_ids'][0]
    with pytest.raises(ValueError,match='discovery'):
        resolve_expanded_claim(active,[eid],actor_label='T2',received={eid:page['archive_ref']})
    live=archive(purpose='judgment',cut=200)
    with pytest.raises(ValueError,match='expanded'):
        resolve_expanded_claim(live,[eid],actor_label='T2',received={eid:page['archive_ref']})


@pytest.mark.parametrize('kind', ['self_action', 'not_a_kind'])
def test_expansion_rejects_unknown_kinds_instead_of_reporting_no_evidence(kind):
    with pytest.raises(ValueError, match='kind'):
        evidence_page(archive(), kinds=[kind])


def test_known_supported_but_absent_kind_is_still_a_valid_empty_query():
    page = evidence_page(archive(), kinds=['self_damage'])
    assert page['total_for_filter'] == 0 and page['records'] == []


def test_overview_rejects_rehashed_individual_rows_not_supported_by_source():
    from ai_coach.tests.test_replay_player_match import reseal_archive
    active = archive(purpose='judgment', cut=200)
    row = next(r for r in active['context']['model_input']['records'] if r['access'] == 'self_state')
    row['record']['health'] = 17
    reseal_archive(active)
    with pytest.raises(ValueError):
        build_overview(active)
