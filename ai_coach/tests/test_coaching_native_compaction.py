"""Native-size optimizations must retain every original value and scope."""
from copy import deepcopy
import pytest

from ai_coach.coaching import survey_transport as transport
from ai_coach.interpretation.replay_player_transport import canonical
from ai_coach.tests.test_coaching_survey_transport import payload


def numeric_payload():
    value=payload()
    rows=[]
    for n in range(8):
        number=123.1234567890123 if n%2 else -345.9876543210123
        rows.append({'evidence_id':f'E{100+n}', 'kind':'sample', 'access':'self_state',
            'observation_tick':n, 'availability_tick':n,
            'record':{'x':number,'y':number,'literal':'N0','person':f'P{n}'}})
    value['units']= [{'round':1,'unit_key':'r1:p1','records':rows,
                     'prepared_evidence_ids':[r['evidence_id'] for r in rows]}]
    return value


def test_exact_column_sharing_and_numeric_constants_preserve_types_and_literals():
    original=numeric_payload()
    wire=transport.pack_survey(original)
    assert wire['encoding']=='stratai.survey_original_tables@2'
    assert wire['numbers'] and any(t.get('same_as') for t in wire['tables'])
    assert any(t.get('number_columns') for t in wire['tables'])
    assert canonical(transport.restore_survey(wire))==canonical(original)
    assert all(r['record']['literal']=='N0' for r in transport.restore_survey(wire)['units'][0]['records'])
    assert any(type(n) is float for n in wire['numbers'])


@pytest.mark.parametrize('mutation',['alias_cycle','unknown_alias','number_outside_pool','negative_pool_index'])
def test_column_and_numeric_reference_corruption_is_rejected(mutation):
    wire=transport.pack_survey(numeric_payload())
    table=wire['tables'][0]
    assert table.get('same_as')
    source=next(iter(table['same_as']))
    if mutation=='alias_cycle':table['same_as'][source]=source
    elif mutation=='unknown_alias':table['same_as'][source]='unknown'
    else:
        assert wire['numbers']
        i=next(i for i,f in enumerate(table['columns']) if f in table['number_columns'])
        table['rows'][0][i+1]='N99999' if mutation=='number_outside_pool' else 'N-1'
    with pytest.raises(ValueError):transport.restore_survey(wire)


def test_v1_packets_still_decode_but_new_encoder_only_writes_v2():
    original=payload()
    legacy=transport._pack_rows(original)
    assert legacy['encoding']=='stratai.survey_original_tables@1'
    assert canonical(transport.restore_survey(legacy))==canonical(original)


def test_compact_cells_reference_only_exact_originals_and_restore_all_metadata():
    from ai_coach.tests.test_coaching_flow import SweepStore
    from ai_coach.coaching.survey import build_screening_plan
    plan=build_screening_plan(SweepStore())
    found=False
    for batch in plan['batches']:
        wire=batch['wire_payload']
        if 'encoding' not in wire:continue
        found=True
        assert wire['overview_cells']['schema_id']=='stratai.player_overview_cells@1'
        assert canonical(transport.restore_survey(wire))==canonical(batch['payload'])
        assert all('prepared_evidence_numbers' in u and 'prepared_evidence_ids' not in u
                   for u in wire['packet']['units'])
        for unit in wire['packet']['units']:
            if 'coverage' in unit:assert 'family_rows' in unit['coverage']
        corrupted=deepcopy(wire)
        groups=corrupted['overview_cells']['cells'][0][4]
        assert groups
        groups[0][3]=['E999999',0]
        with pytest.raises(ValueError):transport.restore_survey(corrupted)
    assert found


def test_cell_codec_rejects_unknown_fields_instead_of_silent_omission():
    from ai_coach.interpretation.replay_player_overview_transport import pack_cells
    cell={'from_tick':1,'before_tick':2,'record_count':0,'record_counts':[],
          'state_groups':[],'context_groups':[],'new_source_condition':True}
    with pytest.raises(ValueError):pack_cells([cell])
