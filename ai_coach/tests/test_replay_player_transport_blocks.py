from copy import deepcopy
import json

import pytest

from ai_coach.interpretation.replay_player_transport import pack_player_input,unpack_player_input,canonical
from ai_coach.interpretation.replay_player_transport_blocks import pack_tick_blocks,restore_tick_blocks
from ai_coach.tests.test_replay_player_transport import packet


def repeated():
    data=packet(100)
    for i,row in enumerate(data['records']):
        date=100+i//5
        row['observation_tick']=row['availability_tick']=date
        row['record']['observation_tick']=row['record']['availability_tick']=date
        if i%2:
            row['record']['steam_id']='T2'
            row['access']='team_context_conditional'
            row['condition']='communication not confirmed'
    return data


def test_tick_blocks_remove_only_redundancy_and_restore_the_original_wire_and_data():
    source=repeated();old,bindings=pack_player_input(source);before=deepcopy(old)
    block=pack_tick_blocks(old,bindings)
    assert canonical(restore_tick_blocks(block,bindings))==canonical(old)
    assert canonical(unpack_player_input(restore_tick_blocks(block,bindings),bindings))==canonical(source)
    assert old==before and len(canonical(block))<len(canonical(old))
    assert [row[0] for _,rows in block['blocks'] for row in rows]==list(bindings['evidence_aliases'])
    assert len(block['blocks'])==20 and all(isinstance(fields,list) for fields in block['streams'])
    assert canonical(restore_tick_blocks(json.loads(canonical(block)),bindings))==canonical(old)


def test_first_full_states_carry_identity_even_when_the_header_does_not_repeat_it():
    data=repeated();old,bindings=pack_player_input(data)
    rebuilt=restore_tick_blocks(pack_tick_blocks(old,bindings),bindings)
    assert rebuilt['streams']==old['streams']
    assert len(rebuilt['streams'])==2


@pytest.mark.parametrize('empty',[False,True])
def test_empty_inputs_and_typed_dates_survive(empty):
    source=packet(0 if empty else 3)
    if not empty:
        for row,date in zip(source['records'],[100,100.0,99]):
            row['observation_tick']=row['availability_tick']=date
            row['record']['observation_tick']=row['record']['availability_tick']=date
    old,bindings=pack_player_input(source);block=pack_tick_blocks(old,bindings)
    assert canonical(restore_tick_blocks(block,bindings))==canonical(old)
    if not empty:assert len(block['blocks'])==3


@pytest.mark.parametrize('change',['tick','id','empty_block','rules','field','stream'])
def test_block_decoder_rejects_malformed_or_changed_input(change):
    old,bindings=pack_player_input(repeated());block=pack_tick_blocks(old,bindings)
    if change=='tick':block['blocks'][0][0]+=1
    elif change=='id':block['blocks'][0][1][0][0]='E999'
    elif change=='empty_block':block['blocks'].append([999,[]])
    elif change=='rules':block['rules']='different instructions'
    elif change=='field':block['fields'][next(iter(block['fields']))]=['different']
    else:block['streams'][0]=['unknown']
    with pytest.raises((ValueError,KeyError)):
        restore_tick_blocks(block,bindings)
