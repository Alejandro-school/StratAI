import hashlib
import errno
import json
import os
import socket
import subprocess

import pytest

from ai_coach.audits import source_metadata_dossier as dossier


@pytest.mark.parametrize('error,reason', [
    (FileNotFoundError(errno.ENOENT, 'SECRET_PATH'), 'not_found'),
    (PermissionError(errno.EACCES, 'SECRET_PATH'), 'permission_denied'),
    (OSError(errno.EIO, 'SECRET_PATH'), 'filesystem_error'),
    (ValueError('SECRET_PATH'), 'safety_or_stability_rejected'),
])
def test_metadata_failure_reason_is_actionable_without_path_leak(tmp_path, monkeypatch, error, reason):
    path = tmp_path / 'metadata.json'
    path.write_text('{}')
    def rejected(_path): raise error
    monkeypatch.setattr(dossier, '_open_regular', rejected)
    row, payload = dossier.MetadataReader(dossier.Limits()).read(path)
    assert payload is None and row['read_status'] == 'source_rejected'
    assert row['failure']['reason'] == reason
    assert 'SECRET_PATH' not in json.dumps(row)


def test_missing_metadata_has_not_found_receipt_without_open(tmp_path):
    row, payload = dossier.MetadataReader(dossier.Limits()).read(tmp_path / 'absent.json')
    assert payload is None and row['failure']['reason'] == 'not_found'
    assert row['bytes'] is None and row['sha256'] is None


def fixture_tree(tmp_path, payload=None):
    source = tmp_path / 'source'
    (source / 'demos').mkdir(parents=True)
    (source / 'analyzed' / 'one').mkdir(parents=True)
    workspace = tmp_path / 'workspace'
    (workspace / 'outputs').mkdir(parents=True)
    demo_hash = hashlib.sha256(b'demo').hexdigest()
    # B2 must never open the demo, even when the B1 source has disappeared.
    owner = {'schema_id': 'faceit_demos.downloaded_demo@1', 'match_id': 'match-a',
             'demo_sha256': demo_hash}
    manifest = payload if payload is not None else {
        'match_id': 'match-a', 'checksum': demo_hash, 'parser_schema_version': '3.8.0',
        'export_format_version': '3.8.0', 'validation_status': 'passed',
        'lineage': {'map_name': 'de_mirage', 'build_identifier': {
            'status': 'unavailable', 'value': None, 'source': None}},
        'artifacts': [{'path': 'canonical/match.json', 'sha256': 'a' * 64,
                       'bytes': 100, 'schema_id': 'stratai.match@1'}],
        'winner': 'OUTCOME_SECRET', 'players': [{'steam_id': 'IDENTITY_SECRET'}]}
    paths = ['demos/one.dem.download.json', 'analyzed/one/manifest.json']
    for path, data in zip(paths, (owner, manifest)):
        (source / path).write_text(json.dumps(data), encoding='utf-8')
    rows = [{'alias': 'F001', 'kind': 'demo', 'population': 'demos',
             'relative_path': 'demos/one.dem', 'bytes': 4, 'sha256': demo_hash,
             'hash_status': 'complete'}]
    for alias, path, kind, pop in [('F002', paths[0], 'excluded', 'demos'),
                                    ('F003', paths[1], 'bundle_manifest', 'bundles')]:
        data = (source / path).read_bytes()
        rows.append({'alias': alias, 'relative_path': path, 'kind': kind,
                     'population': pop, 'hash_status': 'complete' if pop == 'bundles' else 'excluded',
                     'reason': 'not_a_demo_source', 'bytes': len(data) if pop == 'bundles' else None,
                     'sha256': hashlib.sha256(data).hexdigest() if pop == 'bundles' else None})
    inv = workspace / 'inventory.json'
    inv.write_text(json.dumps({'report_format': 'stratai.local_source_inventory@1',
                              'source_root': str(source), 'entries': rows}), encoding='utf-8')
    return source, workspace, inv


def run(tree, **kwargs):
    source, workspace, inv = tree
    return dossier.run_dossier(inv, hashlib.sha256(inv.read_bytes()).hexdigest(), source,
                               workspace / 'outputs' / 'new', workspace=workspace, **kwargs)


def test_links_bytes_identity_and_local_custody_without_binary_or_network(tmp_path, monkeypatch):
    tree = fixture_tree(tmp_path)
    before = {p: p.read_bytes() for p in tree[0].rglob('*') if p.is_file()}
    def forbidden(*args, **kwargs):
        raise AssertionError('network/process forbidden')
    monkeypatch.setattr(socket, 'create_connection', forbidden)
    monkeypatch.setattr(subprocess, 'Popen', forbidden)
    result = run(tree)
    assert result['counts']['metadata_read'] == 2
    assert len([x for x in result['links'] if x['status'] == 'accredited']) >= 2
    assert result['components'][0]['identity_status'] == 'accredited'
    assert result['components'][0]['exposure']['status'] == 'unknown'
    assert result['gate_b3'] == 'not_accredited'
    assert result['records'][1]['facts']['map']['value'] == 'de_mirage'
    assert result['records'][1]['facts']['game_build']['status'] == 'unknown'
    public = json.dumps(result)
    assert 'match-a' not in public and 'one.dem' not in public
    assert 'OUTCOME_SECRET' not in public and 'IDENTITY_SECRET' not in public
    assert before == {p: p.read_bytes() for p in tree[0].rglob('*') if p.is_file()}
    assert json.loads((tree[1] / 'outputs/new/dossier.json').read_text()) == result
    custody = json.loads((tree[1] / 'outputs/new/custody.local.json').read_text())
    assert custody['records'][1]['facts']['match_identity']['value'] == 'match-a'


@pytest.mark.parametrize('payload,reason', [(b'{', 'invalid_json'), (b'[]', 'invalid_json'),
    (b'{"match_id":"a","match_id":"b"}', 'invalid_json'),
    (b'{"x":NaN}', 'invalid_json')])
def test_invalid_json_retains_hash_and_abstains(tmp_path, payload, reason):
    tree = fixture_tree(tmp_path)
    (tree[0] / 'demos/one.dem.download.json').write_bytes(payload)
    row = run(tree)['records'][0]
    assert row['read_status'] == reason
    assert row['sha256'] == hashlib.sha256(payload).hexdigest()
    assert not row['facts']


def test_integrity_mismatch_not_used_for_links(tmp_path):
    tree = fixture_tree(tmp_path)
    (tree[0] / 'analyzed/one/manifest.json').write_text('{"match_id":"wrong"}')
    result = run(tree)
    assert result['records'][1]['read_status'] == 'integrity_mismatch'
    assert result['records'][1]['facts'] == {}
    assert not any(x['status'] == 'accredited' and 'F003' in x['aliases'] for x in result['links'])


def test_limits_checked_before_open_and_partials_retained(tmp_path, monkeypatch):
    tree = fixture_tree(tmp_path)
    metadata = tree[0] / 'demos/one.dem.download.json'
    metadata.write_bytes(b'x' * (2 * 1024**2 + 1))
    original = dossier._open_regular
    def guarded(path):
        assert path != metadata
        return original(path)
    monkeypatch.setattr(dossier, '_open_regular', guarded)
    result = run(tree)
    assert result['records'][0]['read_status'] == 'file_limit'
    assert result['counts']['metadata_read'] == 1


@pytest.mark.parametrize('limits,reason', [({'max_bytes': 0}, 'byte_budget'),
                                         ({'max_seconds': 0}, 'time_limit')])
def test_budget_before_inventory_produces_partial(tmp_path, limits, reason):
    result = run(fixture_tree(tmp_path), limits=dossier.Limits(**limits))
    assert result['bytes_read'] == 0
    assert reason in result['stop_reasons']
    assert result['status'] == 'partial'


def test_conflicting_identity_for_same_demo_quarantines_entire_component(tmp_path):
    tree = fixture_tree(tmp_path)
    inv = json.loads(tree[2].read_text())
    path = tree[0] / 'analyzed/one/manifest.json'
    data = json.loads(path.read_text())
    data['match_id'] = 'match-b'
    path.write_text(json.dumps(data))
    inv['entries'][2]['bytes'] = path.stat().st_size
    inv['entries'][2]['sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
    tree[2].write_text(json.dumps(inv))
    result = run(tree)
    assert result['components'][0]['identity_status'] == 'contradictory'
    assert result['contradictions']
    assert any(x['status'] == 'rejected' for x in result['links'])


def test_same_match_with_distinct_demo_bytes_is_logical_link_not_hash_contradiction(tmp_path):
    tree = fixture_tree(tmp_path, {'match_id': 'match-a', 'checksum': 'b' * 64})
    result = run(tree)
    component = result['components'][0]
    assert component['identity_status'] == 'accredited'
    assert component['demo_representation_status'] == 'same_match_different_demo_bytes_content_unverified'
    assert not result['contradictions']
    assert not result['exact_duplicates']
    assert any(link['basis'] == 'explicit_match' for link in result['links'])


@pytest.mark.parametrize('escape', ['../outside.json', '/outside.json',
                                  'Z:/outside.json', '//server/share/a.json',
                                  'demos/../outside.json', 'demos/a.json:secret'])
def test_lexical_escape_rejected_before_source_access(tmp_path, monkeypatch, escape):
    tree = fixture_tree(tmp_path)
    inv = json.loads(tree[2].read_text())
    inv['entries'][2]['relative_path'] = escape
    tree[2].write_text(json.dumps(inv))
    original = dossier._checked
    def guard(path):
        assert str(path) != escape
        return original(path)
    monkeypatch.setattr(dossier, '_checked', guard)
    result = run(tree)
    assert result['records'][1]['read_status'] == 'unsafe_path'


def test_output_occupied_and_inventory_hash_rejected_before_metadata(tmp_path, monkeypatch):
    tree = fixture_tree(tmp_path)
    target = tree[1] / 'outputs/new'
    target.mkdir()
    (target / 'keep').write_text('keep')
    monkeypatch.setattr(dossier, '_open_regular', lambda p: pytest.fail('read before output guard'))
    with pytest.raises(ValueError):
        run(tree)


def test_hash_pin_failure_opens_no_sources(tmp_path, monkeypatch):
    tree = fixture_tree(tmp_path)
    original = dossier._open_regular
    def guard(path):
        assert path == tree[2]
        return original(path)
    monkeypatch.setattr(dossier, '_open_regular', guard)
    with pytest.raises(ValueError, match='inventory'):
        dossier.run_dossier(tree[2], '0' * 64, tree[0], tree[1] / 'outputs/new', workspace=tree[1])


def test_unknown_and_internal_contradictions_do_not_fabricate_identity():
    facts, versions, artifacts = dossier.project_metadata({
        'match_id': 'match-a', 'source_match_id': 'match-b', 'map_name': 'de_mirage',
        'lineage': {'map_name': 'de_inferno', 'build_identifier': {'value': 'producer-v2'}},
        'artifacts': [{'path': '//server/share/private.json', 'sha256': 'b' * 64}],
        'transformation_versions': {'projection': 'v2'},
        'outcomes': {'patch': 'invented'}})
    assert facts['match_identity']['status'] == 'contradictory'
    assert facts['map']['status'] == 'contradictory'
    assert facts['game_build']['status'] == 'unknown'
    assert facts['patch']['status'] == 'unknown'
    assert facts['producer_build']['value'] == 'producer-v2'
    assert versions['transformation_versions.projection'] == 'v2'
    assert artifacts[0]['path_status'] == 'rejected'
    assert 'path' not in artifacts[0]


def test_provenance_availability_is_not_provider_and_paths_stay_out(tmp_path):
    payload = {'match_id': 'match-a', 'source': 'https://faceit.com/matches/match-a',
               'source_provider': 'FACEIT', 'parser_version': 'release-match-a',
               'lineage': {'metadata_source': {'status': 'available',
                                              'source': 'local/match-a.json'}}}
    result = run(fixture_tree(tmp_path, payload))
    record = result['records'][1]
    assert record['facts']['origin']['value'] == 'FACEIT'
    assert record['facts']['metadata_availability']['value'] == 'available'
    assert 'https://' not in json.dumps(result)
    assert 'match-a' not in json.dumps(result)
    custody = json.loads((tmp_path / 'workspace/outputs/new/custody.local.json').read_text())
    assert custody['records'][2]['provenance_references'][0]['local_value'].endswith('/match-a')
    facts, _, _ = dossier.project_metadata({'lineage': {'metadata_source': {'status': 'available'}}})
    assert facts['origin']['status'] == 'unknown'


def test_url_references_strip_credentials_and_are_never_followed():
    refs = dossier._provenance_references({'source': 'https://user:SECRET@example.test/match-a?token=SECRET#SECRET'})
    assert refs[0]['local_value'] == 'https://example.test/match-a'
    assert 'SECRET' not in json.dumps(refs)
    assert refs[0]['followed'] is False


@pytest.mark.parametrize('identity', ['a', 'match_identity', 'read', 'F003'])
def test_short_identity_cannot_rename_keys_or_change_hashes(tmp_path, identity):
    result = run(fixture_tree(tmp_path, {'match_id': identity, 'checksum': 'a' * 64}))
    record = result['records'][1]
    assert 'facts' in record and 'match_identity' in record['facts']
    assert record['facts']['demo_hash']['value'] == 'a' * 64
    assert record['alias'] == 'F003'
    assert record['read_status'] == 'read'


def test_dynamic_version_keys_with_identity_remain_in_custody(tmp_path):
    result = run(fixture_tree(tmp_path, {'match_id': 'match-a',
                                         'transformation_versions': {'match-a': 'v1'}}))
    assert 'match-a' not in json.dumps(result)
    assert result['records'][1]['withheld_version_fields'] == 1


def test_conflicting_text_identity_stays_in_custody(tmp_path):
    result = run(fixture_tree(tmp_path, {'match_id': 'match-a', 'game_build': 'build-match-a',
                                        'lineage': {'game_build': 'other'}}))
    assert 'match-a' not in json.dumps(result)
    assert result['contradictions'][0]['field'] == 'game_build'


def test_invalid_or_untrusted_json_still_has_exact_byte_duplicates(tmp_path):
    tree = fixture_tree(tmp_path)
    for relative in ('demos/one.dem.download.json', 'analyzed/one/manifest.json'):
        (tree[0] / relative).write_bytes(b'{invalid')
    result = run(tree)
    assert result['records'][0]['read_status'] == 'invalid_json'
    assert result['records'][1]['read_status'] == 'integrity_mismatch'
    assert result['exact_duplicates'][0]['aliases'] == ['F002', 'F003']
    assert not any(x['status'] == 'accredited' for x in result['links'])


def test_filename_is_only_a_proposal_and_artifact_hash_is_not_demo_identity(tmp_path):
    tree = fixture_tree(tmp_path, {'artifacts': [{'path': 'match-a.json',
            'sha256': hashlib.sha256(b'demo').hexdigest()}], 'winner': 'SECRET'})
    result = run(tree)
    assert result['records'][1]['facts']['match_identity']['status'] == 'unknown'
    assert result['records'][1]['facts']['demo_hash']['status'] == 'unknown'
    assert any(c['members'] == ['F003'] and c['identity_status'] == 'unknown'
               for c in result['components'])
    assert all(x['basis'] == 'filename_only' for x in result['links'] if 'F003' in x['aliases'])


def test_byte_budget_keeps_first_metadata_and_accounts_all_reads(tmp_path):
    tree = fixture_tree(tmp_path)
    first_size = (tree[0] / 'demos/one.dem.download.json').stat().st_size
    inv_size = tree[2].stat().st_size
    result = run(tree, limits=dossier.Limits(max_bytes=inv_size + first_size))
    assert result['records'][0]['read_status'] == 'read'
    assert result['records'][1]['read_status'] == 'byte_budget'
    assert result['bytes_read'] == inv_size + first_size
    assert result['status'] == 'partial'


def test_changed_during_read_is_rejected_with_actual_bytes_counted(tmp_path, monkeypatch):
    tree = fixture_tree(tmp_path)
    target = tree[0] / 'demos/one.dem.download.json'
    original = dossier._open_regular
    class MutatingStream:
        def __init__(self, stream):
            self.stream = stream
        def __enter__(self):
            return self
        def __exit__(self, *args):
            self.stream.close()
        def fileno(self):
            return self.stream.fileno()
        def read(self, count):
            data = self.stream.read(count)
            # mtime mutation works without opening the source for write on Windows.
            stamp = target.stat().st_mtime_ns
            os.utime(target, ns=(stamp, stamp + 1000000000))
            return data
    def changing(path):
        stream, info = original(path)
        return (MutatingStream(stream) if path == target else stream), info
    monkeypatch.setattr(dossier, '_open_regular', changing)
    result = run(tree)
    assert result['records'][0]['read_status'] == 'source_rejected'
    assert result['records'][0]['sha256'] is None
    assert result['bytes_read'] >= tree[2].stat().st_size + target.stat().st_size


def test_junction_rejected_without_following(tmp_path):
    tree = fixture_tree(tmp_path)
    folder = tree[0] / 'analyzed/one'
    # Preserve the original folder; create a separate inventoried junction.
    linked = tree[0] / 'analyzed/link'
    if os.name == 'nt':
        completed = subprocess.run(['cmd', '/c', 'mklink', '/J', str(linked), str(folder)],
                                   capture_output=True, text=True)
        assert completed.returncode == 0, completed.stderr
    else:
        linked.symlink_to(folder, target_is_directory=True)
    inv = json.loads(tree[2].read_text())
    inv['entries'][2]['relative_path'] = 'analyzed/link/manifest.json'
    tree[2].write_text(json.dumps(inv))
    result = run(tree)
    assert result['records'][1]['read_status'] == 'source_rejected'


@pytest.mark.parametrize('kwargs', [{'max_file_bytes': 2 * 1024**2 + 1},
    {'max_bytes': 64 * 1024**2 + 1}, {'max_seconds': float('nan')}, {'max_seconds': 1801}])
def test_cannot_raise_authorized_limits(kwargs):
    with pytest.raises(ValueError):
        dossier.Limits(**kwargs)
