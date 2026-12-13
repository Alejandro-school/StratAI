"""Lossless date blocks over the existing individual delta transport.

Every factual record and explicit E citation remains visible. Stream identity
is already present in the first full state, so its redundant header is rebuilt
from that state rather than transmitted twice. No model, sampling or rounding.
"""
from copy import deepcopy
import math

from .replay_player_transport import (
    VERSION as DELTA_VERSION, TRANSPORT_RULES, canonical, digest, _inflate, _group,
)

VERSION='stratai.player_record_tick_blocks@1'
BLOCK_RULES=(
    'fields maps short keys to typed leaf paths (string=object, integer=array). '
    'blocks preserve global order: each is [absolute_tick,rows], with rows '
    '[E_id,stream,set?,remove?]. All rows of a block use its tick. '
    'Each stream starts empty; set replaces leaves, remove deletes leaves and other leaves inherit '
    'that streams last state across blocks. streams[stream] lists clock fields equal to the block tick. '
    'Rebuild the leaf tree after each patch. The first full state supplies the entity, access, recipient '
    'and other identity fields; no separate identity header is needed. Null/false/zero/empty containers '
    'are literal and distinct from removal. Each E_id is explicit and retains global one-based order. '
    'R names apply only to source references and observation/event ID links, with native bindings local. '
    'People, objects, regions, contacts and other literal strings are not renamed. '
    'packet supplies all other metadata; access, availability and uncertainty keep their meanings.'
)


def pack_tick_blocks(encoded,bindings):
    if encoded.get('encoding')!=DELTA_VERSION or digest(encoded)!=bindings['encoded_sha256']:
        raise ValueError('reviewed delta transport required')
    blocks=[];previous=None
    for row in encoded['rows']:
        tick=previous if row[2] is None else row[2]
        if not blocks or canonical(tick)!=canonical(blocks[-1][0]):blocks.append([tick,[]])
        blocks[-1][1].append([row[0],row[1],*deepcopy(row[3:])]);previous=tick
    result={'encoding':VERSION,'rules':BLOCK_RULES,'packet':deepcopy(encoded['packet']),
            'fields':deepcopy(encoded['fields']),
            'streams':[deepcopy(stream['clock_fields']) for stream in encoded['streams']],
            'blocks':blocks}
    if canonical(restore_tick_blocks(result,bindings))!=canonical(encoded):
        raise ValueError('date block roundtrip differs')
    return result


def restore_tick_blocks(blocks,bindings):
    if (set(blocks)!={'encoding','rules','packet','fields','streams','blocks'}
            or blocks['encoding']!=VERSION or blocks['rules']!=BLOCK_RULES):
        raise ValueError('date block contract differs')
    fields=blocks['fields'];streams=[None for _ in blocks['streams']];rows=[];previous=None
    for block in blocks['blocks']:
        if (not isinstance(block,list) or len(block)!=2 or type(block[0]) not in (int,float)
                or not math.isfinite(block[0]) or not isinstance(block[1],list) or not block[1]):
            raise ValueError('dated nonempty block required')
        tick,group=block
        for row in group:
            if not isinstance(row,list) or not 2<=len(row)<=4:
                raise ValueError('invalid block row')
            eid,sid=row[:2]
            if type(sid) is not int or not 0<=sid<len(streams):raise ValueError('unknown stream')
            if streams[sid] is None:
                changes=row[2] if len(row)>2 else {}
                if not isinstance(changes,dict):raise ValueError('first stream state required')
                flat={tuple(fields[name]):value for name,value in changes.items()}
                for name in blocks['streams'][sid]:flat[tuple(fields[name])]=tick
                state=_inflate(flat);state['evidence_id']=eid
                streams[sid]={'identity':_group(state),'clock_fields':deepcopy(blocks['streams'][sid])}
            rows.append([eid,sid,None if previous is not None and canonical(previous)==canonical(tick) else tick,
                         *deepcopy(row[2:])])
            previous=tick
    if any(stream is None for stream in streams):raise ValueError('unused stream metadata')
    result={'encoding':DELTA_VERSION,'rules':TRANSPORT_RULES,'packet':deepcopy(blocks['packet']),
            'fields':deepcopy(fields),'streams':streams,'rows':rows}
    if digest(result)!=bindings['encoded_sha256']:raise ValueError('delta values changed after preparation')
    return result
