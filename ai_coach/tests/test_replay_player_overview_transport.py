from copy import deepcopy

import pytest

from ai_coach.interpretation.replay_player_overview import build_overview
from ai_coach.interpretation.replay_player_overview_transport import pack_overviews,restore_overviews
from ai_coach.interpretation.replay_player_transport import canonical
from ai_coach.tests.test_replay_player_overview import archive


def test_overview_table_transport_restores_all_metadata_precision_absence_and_conditions():
    original=[build_overview(archive())]
    original[0]['map_reference']={'a':100,'b':100.0,'c':None,'d':[]}
    before=canonical(original)
    encoded=pack_overviews(original)
    assert canonical(restore_overviews(encoded))==canonical(original)
    assert len(canonical(encoded))<len(canonical(original))
    assert canonical(original)==before
    original[0]['map_reference']['a']=999
    assert canonical(restore_overviews(encoded))==before


@pytest.mark.parametrize('damage',['metadata','count','rules','index'])
def test_changed_table_payload_cannot_claim_the_original_digest(damage):
    encoded=pack_overviews([build_overview(archive())]);bad=deepcopy(encoded)
    if damage=='metadata':bad['tables']['metadata'][0]={'changed':True}
    elif damage=='count':bad['rounds'][0]['cells'][0][2]+=1
    elif damage=='rules':bad['rules']='changed'
    elif damage=='index':bad['rounds'][0]['cells'][0][3][0][0]=True
    with pytest.raises(ValueError):restore_overviews(bad)


def test_retrospective_transport_cannot_mix_in_a_judgment_or_duplicate_round():
    with pytest.raises(ValueError):pack_overviews([build_overview(archive(purpose='judgment'))])
    value=build_overview(archive())
    with pytest.raises(ValueError):pack_overviews([value,value])


def test_metadata_sharing_keeps_round_roles_and_integer_float_values_distinct():
    a=build_overview(archive());b=build_overview(archive(side='CT'));b['round']=2
    a['map_reference']={'value':100};b['map_reference']={'value':100.0}
    encoded=pack_overviews([a,b]);restored=restore_overviews(encoded)
    assert canonical(restored)==canonical([a,b])
    assert restored[0]['target_label']=='T2' and restored[1]['target_label']=='CT2'


@pytest.mark.parametrize('where',['cell','group','point'])
def test_pack_never_emits_a_transport_that_silently_omits_an_unrepresented_fact(where):
    value=build_overview(archive())
    target=value['cells'][0]
    if where in ('group','point'):target=next(c['state_groups'][0] for c in value['cells'] if c['state_groups'])
    if where=='point':target=target['first']
    target['extra_fact']='must preserve or reject'
    with pytest.raises(ValueError):pack_overviews([value])
