"""Offline source-bound store tests, using genuine maintained archive fixtures."""
from copy import deepcopy
import gzip
from hashlib import sha256
from pathlib import Path

import pytest

from ai_coach.coaching.store import MatchStore
from ai_coach.interpretation.replay_player_match import INDEX_VERSION
from ai_coach.interpretation.replay_player_overview import build_overview
from ai_coach.interpretation.replay_player_overview_transport import pack_overviews, restore_overviews
from ai_coach.interpretation.replay_player_transport import canonical, digest
from ai_coach.tests.test_replay_player_match import archived


def write_json(path, value):
    raw = canonical(value)
    path.write_bytes(raw)
    return sha256(raw).hexdigest()


@pytest.fixture
def bundle(tmp_path):
    archives = [archived(1, 100), archived(13, 300, 'CT')]
    reports = []
    for archive in archives:
        raw = canonical(archive)
        compressed = gzip.compress(raw, mtime=0)
        path = tmp_path / f"r{archive['round']}.json.gz"
        path.write_bytes(compressed)
        reports.append({'round': archive['round'], 'archive_path': path.name,
            'archive_file_sha256': sha256(compressed).hexdigest(),
            'archive_sha256': archive['archive_sha256'], 'archive_bytes_gzip': len(compressed),
            'archive_bytes_uncompressed': len(raw), 'records': len(archive['context']['model_input']['records']),
            'target_label': archive['target_label'], 'side': archive['descriptor']['side'],
            'source_path': f"r{archive['round']}-source.json", 'source_sha256': archive['source_sha256']})
    index = {'schema_id': INDEX_VERSION, 'source_alias': 'case', 'participant_ref': 'M7',
        'target_local_id': '7', 'identity_scope': 'match_global',
        'tick_rate': archives[0]['context']['model_input']['tick_rate'],
        'rounds': [deepcopy(a['descriptor']) for a in archives]}
    manifest = {'source_alias': 'case', 'participant_ref': 'M7', 'rounds': reports,
        'index_path': 'index.json', 'index_sha256': write_json(tmp_path / 'index.json', index),
        'budget_proposal': 9999, 'authorization_status': 'not_authorized', 'model': 'untrusted-model'}
    path = tmp_path / 'manifest.json'
    pin = write_json(path, manifest)
    return {'path': path, 'pin': pin, 'manifest': manifest, 'index': index, 'archives': archives}


def store(bundle, **kwargs):
    return MatchStore(bundle['path'], bundle['pin'], **kwargs)


def rewrite_manifest(bundle):
    bundle['pin'] = write_json(bundle['path'], bundle['manifest'])


def rewrite_index(bundle):
    bundle['manifest']['index_sha256'] = write_json(bundle['path'].parent / 'index.json', bundle['index'])
    rewrite_manifest(bundle)


def replace_archive(bundle, archive, ordinal=0):
    report = bundle['manifest']['rounds'][ordinal]
    raw = canonical(archive)
    compressed = gzip.compress(raw, mtime=0)
    (bundle['path'].parent / report['archive_path']).write_bytes(compressed)
    report.update(archive_bytes_gzip=len(compressed), archive_bytes_uncompressed=len(raw),
        archive_file_sha256=sha256(compressed).hexdigest(), archive_sha256=archive['archive_sha256'])
    rewrite_manifest(bundle)


def test_store_loads_two_pinned_rounds_across_side_change_and_only_indexes_them(bundle):
    loaded = store(bundle)
    assert loaded.source_alias == 'case' and loaded.participant_ref == 'M7'
    assert tuple(loaded.round_numbers) == (1, 13)
    assert loaded.load(1)['target_label'] == 'T2'
    assert loaded.load(13)['target_label'] == 'CT2'
    observed = []
    payload = loaded.build_initial(lambda n, a, v: observed.append((n, a['round'], v['round'])))
    assert observed == [(1, 1, 1), (13, 13, 13)]
    expected = [build_overview(a) for a in bundle['archives']]
    assert canonical(restore_overviews(payload['overviews'])) == canonical(expected)
    assert payload['round_count'] == 2
    assert 'partial' in payload['coverage'] and 'original-record review' in payload['coverage']
    assert loaded.verify_initial(payload) == {
        'rounds': 2, 'records': sum(len(a['context']['model_input']['records']) for a in bundle['archives']),
        'cells': sum(len(v['cells']) for v in expected), 'payload_sha256': digest(payload)}
    assert store(bundle).verify_initial(payload) == loaded.verify_initial(payload)
    for name in ('budget_proposal', 'authorization_status', 'model'):
        assert not hasattr(loaded, name)
        assert name not in loaded.manifest


@pytest.mark.parametrize('damage', ['manifest_hash', 'index_hash', 'archive_file_hash', 'archive_logical_hash',
    'missing_report', 'duplicate_report', 'duplicate_descriptor', 'wrong_source', 'wrong_participant',
    'wrong_target', 'wrong_source_hash', 'wrong_record_count', 'wrong_descriptor', 'wrong_index_identity'])
def test_all_admissions_are_bound_to_complete_manifest_index_and_source(bundle, damage):
    manifest = bundle['manifest']; report = manifest['rounds'][0]
    if damage == 'manifest_hash': bundle['pin'] = 'b' * 64
    elif damage == 'index_hash': manifest['index_sha256'] = 'b' * 64
    elif damage == 'archive_file_hash': report['archive_file_sha256'] = 'b' * 64
    elif damage == 'archive_logical_hash': report['archive_sha256'] = 'b' * 64
    elif damage == 'missing_report': manifest['rounds'].pop()
    elif damage == 'duplicate_report': manifest['rounds'].append(deepcopy(report))
    elif damage == 'duplicate_descriptor': bundle['index']['rounds'].append(deepcopy(bundle['index']['rounds'][0]))
    elif damage == 'wrong_source': manifest['source_alias'] = 'foreign'
    elif damage == 'wrong_participant': manifest['participant_ref'] = 'M2'
    elif damage == 'wrong_target': report['target_label'] = 'T1'
    elif damage == 'wrong_source_hash': report['source_sha256'] = 'b' * 64
    elif damage == 'wrong_record_count': report['records'] += 1
    elif damage == 'wrong_descriptor': bundle['index']['rounds'][0]['frame_count'] = 999
    else: bundle['index']['target_local_id'] = '2'
    if damage != 'manifest_hash':
        if damage in ('duplicate_descriptor', 'wrong_descriptor', 'wrong_index_identity'): rewrite_index(bundle)
        else: rewrite_manifest(bundle)
    with pytest.raises(ValueError): store(bundle).load(1)


@pytest.mark.parametrize('purpose,cut', [('judgment', None), ('discovery', 100)])
def test_only_complete_discovery_archives_can_back_match_overviews(bundle, purpose, cut):
    replace_archive(bundle, archived(1, 100, purpose=purpose, cut_tick=cut))
    with pytest.raises(ValueError): store(bundle).load(1)


@pytest.mark.parametrize('rehash', [False, True])
def test_warm_cache_rechecks_full_content_and_approved_hash(bundle, rehash):
    loaded = store(bundle)
    value = loaded.load(1)
    value['source_sha256'] = 'b' * 64
    if rehash:
        value['archive_sha256'] = digest({k: v for k, v in value.items() if k != 'archive_sha256'})
    with pytest.raises(ValueError): loaded.load(1)


def test_exposed_reports_and_index_cannot_redefine_source_authority(bundle):
    loaded = store(bundle)
    loaded.reports[1]['source_sha256'] = 'b' * 64
    loaded.descriptors[1]['target_label'] = 'T1'
    loaded.index['participant_ref'] = 'M2'
    assert loaded.load(1)['source_sha256'] == 'a' * 64
    assert loaded.load(1)['target_label'] == 'T2'


def test_lru_reuses_only_validated_contents_and_reloads_evicted_archives(bundle):
    reads = []
    def read(path):
        reads.append(path.name)
        return Path.read_bytes(path)
    loaded = store(bundle, read=read, cache_size=1)
    loaded.load(1); loaded.load(1); loaded.load(13); loaded.load(1)
    assert reads.count('r1.json.gz') == 2
    assert reads.count('r13.json.gz') == 1
    assert len(loaded.cache) == 1


@pytest.mark.parametrize('value', [0, -1, True, 1.5, 65])
def test_cache_size_is_explicitly_bounded(bundle, value):
    with pytest.raises(ValueError): store(bundle, cache_size=value)


@pytest.mark.parametrize('number', [True, 0, 2, '1'])
def test_unknown_or_noninteger_round_rejected_before_archive_read(bundle, number):
    loaded = store(bundle)
    with pytest.raises(ValueError): loaded.load(number)


def test_rehashed_fake_overview_is_rejected_both_after_build_and_on_new_instance(bundle):
    loaded = store(bundle)
    payload = loaded.build_initial()
    views = restore_overviews(payload['overviews'])
    views[0]['cells'][0]['state_groups'][0]['first']['values']['health'] = 17
    payload['overviews'] = pack_overviews(views)
    for checker in (loaded, store(bundle)):
        with pytest.raises(ValueError): checker.verify_initial(payload)


def test_foreign_source_overview_cannot_be_swapped_into_the_initial_input(bundle):
    loaded = store(bundle)
    payload = loaded.build_initial()
    views = restore_overviews(payload['overviews'])
    views[0]['archive_ref'] = 'b' * 64
    payload['overviews'] = pack_overviews(views)
    with pytest.raises(ValueError): loaded.verify_initial(payload)


@pytest.mark.parametrize('damage', ['count', 'participant', 'coverage', 'omission', 'order'])
def test_initial_identity_coverage_and_complete_round_order_are_verified(bundle, damage):
    loaded = store(bundle); payload = loaded.build_initial()
    if damage == 'count': payload['round_count'] = 20
    elif damage == 'participant': payload['participant_ref'] = 'M2'
    elif damage == 'coverage': payload['coverage'] = 'every original reviewed'
    else:
        views = restore_overviews(payload['overviews'])
        payload['overviews'] = pack_overviews(views[:1] if damage == 'omission' else list(reversed(views)))
    with pytest.raises(ValueError): loaded.verify_initial(payload)


@pytest.mark.parametrize('field', ['archive_bytes_gzip', 'archive_bytes_uncompressed'])
def test_reported_sizes_must_match_actual_file_and_decoded_bytes(bundle, field):
    bundle['manifest']['rounds'][0][field] -= 1
    rewrite_manifest(bundle)
    with pytest.raises(ValueError): store(bundle).load(1)


def test_gzip_decompression_stops_at_declared_bound_before_json_loading(bundle, monkeypatch):
    report = bundle['manifest']['rounds'][0]
    compressed = gzip.compress(b' ' * 100000, mtime=0)
    (bundle['path'].parent / report['archive_path']).write_bytes(compressed)
    report.update(archive_bytes_gzip=len(compressed), archive_bytes_uncompressed=128,
        archive_file_sha256=sha256(compressed).hexdigest())
    rewrite_manifest(bundle)
    sizes = []
    original = gzip.GzipFile.read
    def bounded_read(self, size=-1):
        sizes.append(size)
        return original(self, size)
    monkeypatch.setattr(gzip.GzipFile, 'read', bounded_read)
    with pytest.raises(ValueError): store(bundle).load(1)
    assert sizes == [129]


@pytest.mark.parametrize('field,limit', [('archive_bytes_gzip', 64 * 1024**2),
    ('archive_bytes_uncompressed', 512 * 1024**2)])
def test_declared_global_size_limits_fail_before_reading_archive(bundle, field, limit):
    bundle['manifest']['rounds'][0][field] = limit + 1
    rewrite_manifest(bundle)
    reads = []
    def read(path):
        reads.append(path.name)
        return path.read_bytes()
    with pytest.raises(ValueError): store(bundle, read=read).load(1)
    assert not any(name.endswith('.gz') for name in reads)


def test_corrupt_gzip_is_a_clear_admission_failure(bundle):
    report = bundle['manifest']['rounds'][0]
    raw = b'not gzip'
    (bundle['path'].parent / report['archive_path']).write_bytes(raw)
    report.update(archive_bytes_gzip=len(raw), archive_file_sha256=sha256(raw).hexdigest())
    rewrite_manifest(bundle)
    with pytest.raises(ValueError, match='gzip'): store(bundle).load(1)


def test_manifest_json_must_be_an_object(bundle):
    bundle['pin'] = write_json(bundle['path'], [])
    with pytest.raises(ValueError): store(bundle)

