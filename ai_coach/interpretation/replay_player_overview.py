"""Factual time overview and bounded expansion; never classifies pressure/errors."""
from collections import Counter
from copy import deepcopy
import base64
import json
import math

from .replay_player_match import check_archive, ADMITTED_ACCESS
from .replay_player_evidence import resolve_player_evidence, validate_record_kinds
from .replay_player_transport import canonical, digest, _rewrite_references

VERSION = 'stratai.player_round_overview@1'
PAGE_VERSION = 'stratai.player_round_evidence_page@1'
STATE_FIELDS = ('x','y','z','alive','health','armor','money','cash','account','equipment_value',
                'has_c4','active_weapon','weapon','weapon_name','ammo_clip','ammo_reserve',
                'place','place_name','last_place_name')
CONTEXT_FIELDS = ('phase','time_remaining','round_remaining_seconds','clock_status',
                  'c4_remaining_seconds','c4_timer_status','state','carrier_id','site','planted','defused')


def _rows(archive):
    check_archive(archive)
    return archive['context']['model_input'], archive['context']['model_input']['records']


def _header(archive,packet):
    return {'source_alias':archive['source_alias'],'round':archive['round'],'cut_tick':archive['cut_tick'],
        'archive_ref':archive['archive_sha256'],'participant_ref':archive['participant_ref'],
        'target_label':archive['target_label'],'side':packet['side'],'tick_rate':packet['tick_rate'],
        'person_bindings':deepcopy(archive['person_bindings']),'map_reference':deepcopy(packet['map_reference']),
        'source_policies':deepcopy(packet['source_policies'])}


def _summary(rows,fields):
    ordered=sorted(rows,key=lambda item:(item[1]['availability_tick'],item[1]['observation_tick'],item[0]))
    def point(item):
        ordinal,row=item
        return {'evidence_id':f'E{ordinal+1}','observation_tick':row['observation_tick'],
                'availability_tick':row['availability_tick'],
                'values':{key:deepcopy(row['record'][key]) for key in fields if key in row['record']
                          and not isinstance(row['record'][key],(dict,list))}}
    ranges={}
    for key in fields:
        values=[row['record'][key] for _,row in rows if type(row['record'].get(key)) in (int,float)]
        if values:ranges[key]=[min(values),max(values)]
    return {'first':point(ordered[0]),'last':point(ordered[-1]),'observed_ranges':ranges,
            'sample_count':len(rows)}


def build_overview(archive,*,bin_seconds=10,max_bytes=262144):
    packet,rows=_rows(archive)
    if type(bin_seconds) is not int or not 1<=bin_seconds<=60 or type(max_bytes) is not int or not 1024<=max_bytes<=1048576:
        raise ValueError('bounded overview configuration required')
    width=packet['tick_rate']*bin_seconds
    if not float(width).is_integer():raise ValueError('whole native tick bins required')
    width=int(width);cut=archive['cut_tick']
    if type(cut) is not int or cut<0:raise ValueError('nonnegative native cut required')
    start=math.floor(min([archive['start_tick'],*(r['availability_tick'] for r in rows)]))
    if start<0:raise ValueError('negative availability cannot be indexed')
    if (cut-start)//width+1>4096:raise ValueError('overview cell limit exceeded')
    buckets={low:[] for low in range(start,cut+1,width)}
    for ordinal,row in enumerate(rows):
        low=start+int((row['availability_tick']-start)//width)*width
        buckets[low].append((ordinal,row))
    cells=[];state_keys=set()
    for low,items in buckets.items():
        topics=Counter();groups={};contexts={}
        for ordinal,row in items:
            condition=canonical(row['condition']).decode('utf-8')
            topics[(row['kind'],row['access'],condition)]+=1
            if row['kind']=='player_state':
                state_keys.update(row['record'])
                key=(row['record']['steam_id'],row['access'],condition)
                groups.setdefault(key,[]).append((ordinal,row))
            elif row['kind'] in ('round_context','bomb'):
                contexts.setdefault((row['kind'],row['access'],condition),[]).append((ordinal,row))
        cells.append({'from_tick':low,'before_tick':min(low+width,cut+1),'record_count':len(items),
            'record_counts':[{'kind':kind,'access':access,'condition':json.loads(condition),'count':count}
                             for (kind,access,condition),count in sorted(topics.items())],
            'state_groups':[{'player_id':player,'access':access,'condition':json.loads(condition),
                              **_summary(group,STATE_FIELDS)} for (player,access,condition),group in sorted(groups.items())],
            'context_groups':[{'kind':kind,'access':access,'condition':json.loads(condition),
                                **_summary(group,CONTEXT_FIELDS)} for (kind,access,condition),group in sorted(contexts.items())]})
    result={'schema_id':VERSION,**_header(archive,packet),'purpose':packet['purpose'],
        'target_life':deepcopy(packet['target_life']),'round_start_tick':archive['start_tick'],
        'bin_seconds':bin_seconds,'interval_semantics':'from inclusive, before exclusive; cut+1 is a bound, not a future observation',
        'record_count':len(rows),'state_fields_available':sorted(state_keys),'state_fields_in_overview':list(STATE_FIELDS),
        'pressure_assessment':'not_evaluated','all_original_records_expandable':True,
        'counts_are_records_not_enemies_actions_or_pressure':True,'human_perception_confirmed':False,
        'summary_omissions_do_not_remove_player_knowledge':True,'claims_require_expansion':True,
        'positions_are_observed_samples_and_ranges_not_routes':True,'cells':cells}
    if len(canonical(result))>max_bytes:raise ValueError('complete overview cannot fit; no silent truncation')
    return result


def evidence_page(archive,*,from_tick=None,before_tick=None,kinds=(),accesses=(),cursor=None,limit=30,max_bytes=65536):
    """Legacy page format; model_received_ids names prepared page contents only.

    This local function cannot confirm model receipt. New consumers use
    coaching.evidence and confirm exposure in their transport receipts.
    """
    packet,rows=_rows(archive);cut=archive['cut_tick']
    low=0 if from_tick is None else from_tick;high=cut+1 if before_tick is None else before_tick
    if (type(low) is not int or type(high) is not int or not 0<=low<high<=cut+1
            or type(limit) is not int or not 1<=limit<=100 or type(max_bytes) is not int or not 1<=max_bytes<=65536):
        raise ValueError('bounded causal query required')
    validate_record_kinds(kinds)
    if (not isinstance(accesses,(list,tuple)) or len(accesses)>32
            or any(not isinstance(v,str) or v not in ADMITTED_ACCESS for v in accesses)
            or len(set(accesses))!=len(accesses)):raise ValueError('bounded distinct known access filters required')
    eligible=[(i,r) for i,r in enumerate(rows) if low<=r['availability_tick']<high
        and r['observation_tick']<=r['availability_tick']<=cut and r['recipient_id']==packet['target_label']
        and r['access'] in ADMITTED_ACCESS and (not kinds or r['kind'] in kinds)
        and (not accesses or r['access'] in accesses)]
    query={'from_tick':from_tick,'before_tick':before_tick,'kinds':sorted(kinds),'accesses':sorted(accesses),'limit':limit}
    binding=digest({'archive':archive['archive_sha256'],'query':query,'max_bytes':max_bytes});offset=0
    if cursor is not None:
        try:
            value=json.loads(base64.urlsafe_b64decode(cursor.encode('ascii')))
            if set(value)!={'binding','offset'} or value['binding']!=binding or type(value['offset']) is not int or not 0<=value['offset']<len(eligible):
                raise ValueError('foreign cursor')
            offset=value['offset']
        except (ValueError,TypeError,AttributeError,UnicodeError) as error:raise ValueError('invalid evidence cursor') from error
    reverse={native:short for short,native in archive['wire_bindings']['reference_aliases'].items()}
    selected=[]
    for ordinal,row in eligible[offset:offset+limit]:
        expanded=_rewrite_references(row,lambda ref:reverse[ref]);expanded['evidence_id']=f'E{ordinal+1}'
        selected.append(expanded)
    def page():
        end=offset+len(selected);more=end<len(eligible)
        token=base64.urlsafe_b64encode(canonical({'binding':binding,'offset':end})).decode('ascii') if more else None
        return {'schema_id':PAGE_VERSION,**_header(archive,packet),'query':query,'records':selected,
            'model_received_ids':[r['evidence_id'] for r in selected],'human_perception_confirmed':False,
            'player_availability_preserved':True,'coverage':'requested_filter_only',
            'total_for_filter':len(eligible),'more':more,'next_cursor':token}
    result=page()
    while selected and len(canonical(result))>max_bytes:
        selected.pop();result=page()
    if len(canonical(result))>max_bytes or not selected and eligible[offset:]:raise ValueError('complete record cannot fit')
    return result


def resolve_expanded_claim(archive,evidence_ids,*,actor_label,received,conditional_ids=()):
    """received is caller-tracked exposure, never accepted from model arguments."""
    check_archive(archive)
    if not evidence_ids or len(evidence_ids)>12 or not isinstance(received,dict):
        raise ValueError('bounded citations and caller-tracked exposure required')
    if any(received.get(eid)!=archive['archive_sha256'] for eid in evidence_ids):
        raise ValueError('citation not expanded into this causal judgment')
    aliases=archive['wire_bindings']['evidence_aliases']
    try:
        originals=[aliases[eid] for eid in evidence_ids];conditional=[aliases[eid] for eid in conditional_ids]
    except KeyError as error:raise ValueError('unknown current evidence') from error
    return resolve_player_evidence(archive['context'],originals,actor_label=actor_label,
                                   conditional_evidence_ids=conditional)
