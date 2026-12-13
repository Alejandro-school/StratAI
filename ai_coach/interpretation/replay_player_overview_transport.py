"""Readable table transport of retrospective overviews; no source facts removed."""
from copy import deepcopy

from .replay_player_overview import VERSION
from .replay_player_transport import canonical, digest

TRANSPORT = 'stratai.player_overview_tables@1'
META_KEYS = ('source_policies','map_reference','tick_rate','person_bindings',
             'state_fields_available','state_fields_in_overview','interval_semantics')
RULES = ('Discovery only, never a causal judgment. headers keep original fields; meta_refs map field names to metadata indexes. '
         'Each round cells row is [from_tick,before_tick,record_count,record_counts,state_groups,context_groups]. '
         'record_counts rows are [kind_index,access_index,condition_index,count]. '
         'state_groups rows are [player_id,access_index,condition_index,first,last,ranges,sample_count]; '
         'context_groups use kind_index instead of player_id. first/last are '
         '[evidence_id,observation_tick,availability_tick,field_set_index,values]. ranges are '
         '[field_set_index,min_max_pairs]. Pair keys/values by order; absent keys stay absent, not null. '
         'All indexes are zero-based. E IDs and contacts are local to the round/archive; roles do not identify people across rounds. '
         'These remain partial overviews; evidence expansion is mandatory before claims. Counts are records, not pressure or enemies.')


CELL_TRANSPORT = 'stratai.player_overview_cells@1'


def _intern(tables):
    lookups={k:{} for k in tables}
    def intern(table,value):
        key=canonical(value)
        if key not in lookups[table]:
            lookups[table][key]=len(tables[table]);tables[table].append(deepcopy(value))
        return lookups[table][key]
    return intern


def _encode_cells(cells, intern):
    def point(value):
        fields=list(value['values'])
        return [value['evidence_id'],value['observation_tick'],value['availability_tick'],
                intern('field_sets',fields),[deepcopy(value['values'][key]) for key in fields]]
    def group(value,context=False):
        fields=list(value['observed_ranges'])
        return [intern('kinds',value['kind']) if context else value['player_id'],intern('accesses',value['access']),
            intern('conditions',value['condition']),point(value['first']),point(value['last']),
            [intern('field_sets',fields),[deepcopy(value['observed_ranges'][key]) for key in fields]],value['sample_count']]
    result=[]
    for c in cells:
        counts=[[intern('kinds',r['kind']),intern('accesses',r['access']),intern('conditions',r['condition']),r['count']]
                for r in c['record_counts']]
        result.append([c['from_tick'],c['before_tick'],c['record_count'],counts,
                       [group(g) for g in c['state_groups']],[group(g,True) for g in c['context_groups']]])
    return result


def pack_overviews(overviews,*,max_bytes=2097152):
    if not isinstance(overviews,list) or not 1<=len(overviews)<=64:raise ValueError('bounded overview list required')
    if type(max_bytes) is not int or not 1024<=max_bytes<=8*1024**2:raise ValueError('bounded transport size required')
    tables={key:[] for key in ('metadata','kinds','accesses','conditions','field_sets')}
    intern=_intern(tables)
    rounds=[];seen=set();identity=None
    for overview in overviews:
        if overview.get('schema_id')!=VERSION or overview.get('purpose')!='discovery':raise ValueError('retrospective overview required')
        who=(overview['source_alias'],overview['participant_ref']);number=overview['round']
        if identity is not None and who!=identity or number in seen:raise ValueError('same participant and unique rounds required')
        identity=who;seen.add(number)
        header={k:deepcopy(v) for k,v in overview.items() if k not in (*META_KEYS,'cells')}
        refs={k:intern('metadata',overview[k]) for k in META_KEYS}
        cells=_encode_cells(overview['cells'],intern)
        rounds.append({'header':header,'meta_refs':refs,'cells':cells})
    result={'schema_id':TRANSPORT,'rules':RULES,'tables':tables,'rounds':rounds,'original_sha256':digest(overviews)}
    if len(canonical(result))>max_bytes:raise ValueError('complete overview transport exceeds quota')
    # Admit only representations that recover every original field. Unknown
    # cell/group/point additions must not silently disappear under this version.
    restore_overviews(result)
    return result


def _item(tables):
    def item(table,index):
        values=tables[table]
        if type(index) is not int or not 0<=index<len(values):raise ValueError('invalid table reference')
        return deepcopy(values[index])
    return item


def _decode_cells(cells, item, resolve_point=None):
    def fields(index,values):
        names=item('field_sets',index)
        if len(names)!=len(values) or len(set(names))!=len(names):raise ValueError('field/value shape differs')
        return dict(zip(names,deepcopy(values)))
    def point(row,cell_index):
        if len(row)==2 and resolve_point is not None:
            return resolve_point(row[0],item('field_sets',row[1]),cell_index)
        eid,observed,available,index,values=row
        return {'evidence_id':eid,'observation_tick':observed,'availability_tick':available,'values':fields(index,values)}
    def group(row,cell_index,context=False):
        actor,access,condition,first,last,ranges,count=row
        return {('kind' if context else 'player_id'):item('kinds',actor) if context else actor,
            'access':item('accesses',access),'condition':item('conditions',condition),'first':point(first,cell_index),'last':point(last,cell_index),
            'observed_ranges':fields(ranges[0],ranges[1]),'sample_count':count}
    result=[]
    for ci,(low,high,n,counts,states,contexts) in enumerate(cells):
        result.append({'from_tick':low,'before_tick':high,'record_count':n,
            'record_counts':[{'kind':item('kinds',k),'access':item('accesses',a),'condition':item('conditions',c),'count':count}
                             for k,a,c,count in counts],
            'state_groups':[group(g,ci) for g in states],'context_groups':[group(g,ci,True) for g in contexts]})
    return result


def restore_overviews(encoded):
    if encoded.get('schema_id')!=TRANSPORT or encoded.get('rules')!=RULES:raise ValueError('overview transport identity differs')
    item=_item(encoded['tables'])
    try:
        result=[]
        for round_ in encoded['rounds']:
            value=deepcopy(round_['header'])
            for key,index in round_['meta_refs'].items():value[key]=item('metadata',index)
            cells=_decode_cells(round_['cells'],item)
            value['cells']=cells;result.append(value)
        if digest(result)!=encoded['original_sha256']:raise ValueError('restored overview digest differs')
        return result
    except (KeyError,TypeError,IndexError) as error:raise ValueError('malformed overview transport') from error


def pack_cells(cells):
    """Reuse the exact overview cell layout without fabricated round metadata."""
    tables={key:[] for key in ('kinds','accesses','conditions','field_sets')}
    result={'schema_id':CELL_TRANSPORT,'tables':tables,
            'cells':_encode_cells(cells,_intern(tables)), 'original_sha256':digest(cells)}
    if canonical(restore_cells(result))!=canonical(cells):raise ValueError('cell roundtrip differs')
    return result


def restore_cells(encoded,resolve_point=None):
    if encoded.get('schema_id')!=CELL_TRANSPORT:raise ValueError('cell transport identity differs')
    try:
        result=_decode_cells(encoded['cells'],_item(encoded['tables']),resolve_point)
        if digest(result)!=encoded['original_sha256']:raise ValueError('restored cells digest differs')
        return result
    except (KeyError,TypeError,IndexError) as error:raise ValueError('malformed cell transport') from error
