from copy import deepcopy
import json

import pytest

from ai_coach.interpretation.replay_player_transport import (
    pack_player_input, unpack_player_input, canonical, digest,
)


def packet(count=4):
    records = []
    for i in range(count):
        tick = 100+i
        records.append({'evidence_id': f'p_{i}', 'kind': 'player_state', 'access': 'self_state',
            'recipient_id': 'T3', 'observation_tick': tick, 'availability_tick': tick, 'condition': '',
            'record': {'steam_id': 'T3', 'team': 'T', 'health': 100, 'x': i,
                'observation_tick': tick, 'availability_tick': tick,
                'inventory': ['Deagle', 'Knife'], 'source': {'kind': 'frame', 'reference': f'round:3:frame:{tick}:player:7'}}})
    return {'schema_id': 'stratai.player_evidence_input@1', 'target_label': 'T3', 'cut_tick': 200,
            'records': records, 'last_recorded_clock': {'evidence_id': 'p_0'} if records else None}


def test_full_input_and_native_types_restore_exactly_without_mutation():
    source = packet(); before = deepcopy(source)
    encoded, bindings = pack_player_input(source)
    assert encoded['encoding'] == 'stratai.player_record_deltas@1'
    assert canonical(unpack_player_input(encoded, bindings)) == canonical(before)
    assert source == before and 'reference_aliases' in bindings
    assert bindings['evidence_aliases']['E1'] == 'p_0'


def test_states_inherit_and_only_changed_fields_are_encoded():
    encoded, _ = pack_player_input(packet())
    assert len(encoded['streams']) == 1 and len(encoded['rows']) == 4
    # Only x and the short opaque source reference change after the first state;
    # dates are supplied once by the row clock, evidence IDs by global row order.
    assert len(encoded['rows'][1][3]) == 2
    assert encoded['streams'][0]['clock_fields']
    assert 'tables' not in encoded and 'absent' not in encoded


@pytest.mark.parametrize('values', [
    [{}, {'a': None}, {'a': False}, {'a': 0}],
    [{'a': []}, {'a': [1, 2]}, {'a': [3]}, {'a': {}}],
    [{'a': 1}, {'a': 1.0}, {'a': True}, {'a': -0.0}],
    [{'a': {'b': [None]}}, {'a': None}, {}, {'a': {'b': []}}],
])
def test_deletion_null_false_zero_lists_and_empty_objects_remain_distinct(values):
    source = packet()
    for row, value in zip(source['records'], values): row['record']['test'] = value
    encoded, bindings = pack_player_input(source)
    assert canonical(unpack_player_input(encoded, bindings)) == canonical(source)


def test_factoring_requires_presence_and_integer_equality_and_keeps_delayed_receipt():
    source = packet(); source['records'][1]['availability_tick'] = 110
    source['records'][2]['record'].pop('observation_tick')
    source['records'][3]['record']['availability_tick'] = False
    encoded, bindings = pack_player_input(source)
    assert canonical(unpack_player_input(encoded, bindings)) == canonical(source)


def test_reference_aliases_never_rename_people_contacts_objects_or_regions():
    source = packet(); row = source['records'][0]['record']
    row.update(contact_id='audible-contact:4', object_id='R1', region={'id': '4', 'reference': 'native-region-reference'},
               literal='round:3:frame:100:player:7')
    row['source']['reference'] = 'R1'
    encoded, bindings = pack_player_input(source)
    restored = unpack_player_input(encoded, bindings)['records'][0]['record']
    assert restored == row and restored['steam_id'] == 'T3'
    assert 'R1' in bindings['reference_aliases'].values()
    assert 'native-region-reference' not in bindings['reference_aliases'].values()


def test_original_order_and_interleaved_entity_states_survive():
    source = packet()
    source['records'][1]['record']['steam_id'] = 'T4'
    source['records'][1]['access'] = 'team_context_conditional'
    source['records'][1]['condition'] = 'Possible communication'
    source['records'][2]['observation_tick'] = source['records'][1]['observation_tick']
    encoded, bindings = pack_player_input(source)
    assert len(encoded['streams']) == 2 and encoded['rows'][2][2] is None
    assert unpack_player_input(encoded, bindings) == source


def test_repacking_after_json_reload_has_identical_columns_patches_and_bytes():
    source = packet(); reloaded = json.loads(canonical(source))
    first, b1 = pack_player_input(source); second, b2 = pack_player_input(reloaded)
    assert canonical(first) == canonical(second) and b1 == b2


def test_empty_history_is_reversible():
    source = packet(0); encoded, bindings = pack_player_input(source)
    assert encoded['rows'] == [] and unpack_player_input(encoded, bindings) == source


@pytest.mark.parametrize('defect', ['id', 'date', 'schema', 'nan'])
def test_invalid_input_stops_instead_of_guessing(defect):
    source = packet()
    if defect == 'id': source['records'][1]['evidence_id'] = 'p_0'
    if defect == 'date': source['records'][0]['observation_tick'] = None
    if defect == 'schema': source['schema_id'] = 'other'
    if defect == 'nan': source['records'][0]['record']['x'] = float('nan')
    with pytest.raises(ValueError): pack_player_input(source)


@pytest.mark.parametrize('defect', ['metadata', 'patch', 'binding'])
def test_tampering_is_rejected(defect):
    encoded, bindings = pack_player_input(packet())
    if defect == 'metadata': encoded['packet']['target_label'] = 'CT3'
    if defect == 'patch': encoded['rows'][1][3]['unknown'] = 1
    if defect == 'binding': bindings['reference_aliases']['R1'] = 'different'
    with pytest.raises(ValueError): unpack_player_input(encoded, bindings)


def test_sparse_inventory_changes_do_not_create_dense_padding():
    source = packet(30)
    for i, row in enumerate(source['records']):
        row['record']['inventory'] = [] if i % 2 else [{'name': 'Deagle', 'ammo': 7}]
    encoded, bindings = pack_player_input(source)
    assert unpack_player_input(encoded, bindings) == source
    assert 'absence' not in encoded and len(encoded['rows']) == 30


def test_every_citation_is_explicitly_visible_to_model_in_its_own_row():
    encoded, bindings = pack_player_input(packet())
    assert [row[0] for row in encoded['rows']] == list(bindings['evidence_aliases'])


def test_empty_reference_stays_visibly_unavailable():
    source = packet(); source['records'][0]['record']['source']['reference'] = ''
    encoded, bindings = pack_player_input(source)
    assert '' not in bindings['reference_aliases'].values()
    assert unpack_player_input(encoded, bindings) == source


@pytest.mark.parametrize('defect', ['unknown_field', 'duplicate_remove', 'bad_stream', 'date', 'reorder', 'duplicate_clock'])
def test_decoder_rejects_invalid_operations_even_with_updated_encoded_hash(defect):
    encoded, bindings = pack_player_input(packet())
    if defect == 'unknown_field': encoded['rows'][1][3]['unknown'] = 1
    if defect == 'duplicate_remove': encoded['rows'][1].append(['a', 'a'])
    if defect == 'bad_stream': encoded['rows'][1][1] = 500
    if defect == 'date': encoded['rows'][0][2] = None
    if defect == 'reorder': encoded['rows'][1][0] = 'E3'
    if defect == 'duplicate_clock': encoded['streams'][0]['clock_fields'] *= 2
    bindings['encoded_sha256'] = digest(encoded)
    with pytest.raises(ValueError): unpack_player_input(encoded, bindings)


@pytest.mark.parametrize('replacement', [1.0, True])
def test_stream_identity_uses_native_types_not_python_numeric_equality(replacement):
    source = packet(1); source['records'][0]['record']['object_id'] = 1
    encoded, bindings = pack_player_input(source)
    pair = next(pair for pair in encoded['streams'][0]['identity'] if isinstance(pair, list) and pair[0] == 'object_id')
    pair[1] = replacement; bindings['encoded_sha256'] = digest(encoded)
    with pytest.raises(ValueError): unpack_player_input(encoded, bindings)
