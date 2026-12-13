import hashlib
import json
import os
import socket
import subprocess

import pytest

from ai_coach.audits import canonical_metadata as canonical
from ai_coach.audits import source_metadata_complement as complement
from ai_coach.audits import source_metadata_dossier as base


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def fact(value):
    return {'status': 'known', 'value': value, 'evidence': [{'field': 'fixture', 'value': value}]}


def setup_tree(tmp_path):
    source, workspace = tmp_path / 'source', tmp_path / 'workspace'
    source.mkdir()
    (workspace / 'outputs').mkdir(parents=True)
    hashes = ['1' * 64, '2' * 64]
    manifests, local_sources, public_sources, b2_records, custody = [], [], [], [], []
    for index, (identity, checksum) in enumerate(zip(('match-one', 'match-two'), hashes), 1):
        payload = {'schema_id': 'stratai.canonical_manifest@3', 'match_id': identity,
                   'demo_checksum_sha256': checksum, 'parser_version': 'v16',
                   'export_format_version': '3.8.0', 'lineage': {
                       'demo_checksum_sha256': checksum, 'parser_version': 'v16',
                       'map_name': 'de_mirage', 'export_format_version': '3.8.0',
                       'build_identifier': {'status': 'unavailable', 'value': None, 'source': None},
                       'metadata_source': {'source': 'metadata', 'checksum_sha256': '3' * 64,
                           'endpoint': 'https://user:SECRET@example.test/match-one?token=SECRET#SECRET'},
                       'warnings': ['TACTICAL_SECRET'], 'abstentions': ['OUTCOME_SECRET']},
                   'artifacts': [{'path': '../FORBIDDEN.json', 'sha256': checksum}],
                   'winner': 'OUTCOME_SECRET'}
        relative = f'analyzed/{identity}/canonical/manifest.json'
        path = source / relative
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(payload), encoding='utf-8')
        alias = 'F003' if index == 1 else 'F004'
        state = 'accredited' if index == 1 else 'proposed'
        record = {'alias': alias, 'kind': 'bundle_manifest', 'read_status': 'read',
                  'versions': {'parser_schema_version': 'v16', 'export_format_version': '3.8.0'}}
        b2_records.append(record)
        custody.append({'alias': alias, 'path': f'analyzed/{identity}/manifest.json',
                        'facts': {'match_identity': fact(identity), 'demo_hash': fact(checksum)},
                        'artifacts': [{'index': 0, 'path': 'canonical/manifest.json',
                                       'sha256': digest(path.read_bytes())}]})
        entry = {'alias': f'M{index:03d}', 'role': 'canonical_metadata',
                 'component': f'C{index:03d}', 'parent_alias': alias, 'descriptor_index': 0,
                 'expected_sha256': digest(path.read_bytes()), 'identity_anchor': state}
        public_sources.append(entry)
        local_sources.append({**entry, 'root': str(source), 'relative_path': relative})
        manifests.append(path)
    b2 = {'report_format': 'stratai.source_metadata_dossier@1', 'records': b2_records,
          'demos': [{'alias': 'F001', 'kind': 'demo', 'sha256': hashes[0], 'bytes': 100}],
          'components': [{'alias': 'C001', 'members': ['F001', 'F003'], 'identity_status': 'accredited'},
                         {'alias': 'C002', 'members': ['F004'], 'identity_status': 'proposed'}]}
    exposures = []
    for alias, relative in complement.EXPOSURE_PATHS.items():
        path = workspace / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = ({'source_alias': 'match-one', 'source_sha256': hashes[0],
                    'independent_evaluation': False, 'cases': [{'case_id': 'N01'}, {'case_id': 'N04'}]}
                   if alias == 'X001' else {'inputs': {'W01': {'path': '../FORBIDDEN.json',
                    'sha256': hashes[1]}}, 'configuration': {'api_key': 'SECRET'}})
        path.write_text(json.dumps(payload), encoding='utf-8')
        exposures.append({'alias': alias, 'workspace_path': relative, 'expected_sha256': None})
    values = {'b2': b2, 'custody': {'records': custody},
              'scope': {'canonical_sources': public_sources, 'exposure_catalogs': exposures},
              'scope_custody': {'canonical_sources': local_sources}}
    inputs = {}
    for name, value in values.items():
        path = workspace / f'{name}.json'
        path.write_text(json.dumps(value), encoding='utf-8')
        inputs[name] = (path.name, digest(path.read_bytes()))
    return source, workspace, inputs, manifests


def run(tree, **kwargs):
    source, workspace, inputs, _ = tree
    return complement.run_complement(source, workspace / 'outputs/new',
                                     workspace=workspace, inputs=inputs, **kwargs)


def update_input(tree, name, change):
    path = tree[1] / tree[2][name][0]
    payload = json.loads(path.read_text())
    change(payload)
    path.write_text(json.dumps(payload))
    tree[2][name] = (path.name, digest(path.read_bytes()))


def test_real_metadata_path_without_binary_artifact_or_network_access(tmp_path, monkeypatch):
    tree = setup_tree(tmp_path)
    before = {p: p.read_bytes() for p in tree[0].rglob('*') if p.is_file()}
    def forbidden(*args, **kwargs):
        raise AssertionError('process/network forbidden')
    monkeypatch.setattr(socket, 'create_connection', forbidden)
    monkeypatch.setattr(subprocess, 'Popen', forbidden)
    result = run(tree)
    assert result['counts']['source_json_read'] == 4
    assert result['components'][0]['exposure']['status'] == 'known_development'
    assert result['components'][0]['usage'] == 'development_only'
    assert result['components'][1]['exposure']['status'] == 'unknown'
    assert result['components'][1]['identity_status'] == 'proposed'
    assert result['components'][0]['map']['value'] == 'de_mirage'
    assert result['gate_b3'] == 'not_accredited'
    text = json.dumps(result)
    assert 'match-one' not in text and 'match-two' not in text
    assert 'SECRET' not in text and 'FORBIDDEN.json' not in text
    assert before == {p: p.read_bytes() for p in tree[0].rglob('*') if p.is_file()}
    assert json.loads((tree[1] / 'outputs/new/complement.json').read_text()) == result
    assert (tree[1] / 'outputs/new/custody.local.json').is_file()


@pytest.mark.parametrize('change,status', [
    ({'status': 'observed', 'value': 'producer-v1', 'source': 'STRATAI_BUILD_ID'}, 'known'),
    ({'status': 'unavailable', 'value': None}, 'unknown'),
    ({'status': 'unavailable', 'value': 'producer-v1'}, 'contradictory'),
    ({'status': 'invented', 'value': 'producer-v1'}, 'contradictory'),
])
def test_projection_build_status_and_game_patch_separation(change, status):
    value = canonical.project({'schema_id': 'stratai.canonical_manifest@3',
                               'lineage': {'build_identifier': change}})
    assert value['facts']['producer_build']['status'] == status
    assert value['facts']['game_build']['status'] == 'unknown'
    assert value['facts']['patch']['status'] == 'unknown'
    assert value['facts']['origin']['status'] == 'unknown'


def test_projection_never_reads_invented_provenance_status_or_outcomes():
    value = canonical.project({'lineage': {'metadata_source': {'status': 'available'},
                                          'warnings': ['OUTCOME_SECRET']}, 'winner': 'SECRET'})
    assert value['facts']['origin']['status'] == 'unknown'
    assert value['quality']['warning_count'] == 1
    assert 'SECRET' not in json.dumps(value)


def test_urls_are_not_versions_builds_or_hash_keys_and_credentials_never_retained():
    url = 'https://alice:credential@example.test/v1'
    projected = canonical.project({'parser_version': url, 'transformation_versions': {url: url},
        'lineage': {'metadata_source': {'version': url,
            'queried_at': '2026-10-19T10:00:00+02:00', 'endpoint': url + '?token=credential'},
            'build_identifier': {'status': 'observed', 'value': url, 'source': url},
            'configuration_hashes': {url: 'a' * 64}}})
    public = canonical.public_projection(projected, set())
    assert projected['facts']['parser_version']['status'] == 'unknown'
    assert projected['facts']['producer_build']['status'] == 'contradictory'
    assert projected['versions'] == {'lineage.build_identifier.status': 'observed',
        'lineage.metadata_source.queried_at': '2026-10-19T10:00:00+02:00'}
    assert 'credential' not in json.dumps(projected)
    assert 'credential' not in json.dumps(public)


def test_manifest_hash_mismatch_retains_receipt_and_abstains(tmp_path):
    tree = setup_tree(tmp_path)
    tree[3][0].write_text('{"match_id":"wrong"}')
    result = run(tree)
    assert result['records'][0]['read_status'] == 'integrity_mismatch'
    assert result['records'][0]['facts'] == {}
    assert result['components'][0]['map']['status'] == 'unknown'
    assert result['status'] == 'partial'


def test_canonical_parent_identity_conflict_quarantines_component(tmp_path):
    tree = setup_tree(tmp_path)
    path = tree[3][0]
    payload = json.loads(path.read_text()); payload['match_id'] = 'other-match'
    path.write_text(json.dumps(payload)); checksum = digest(path.read_bytes())
    update_input(tree, 'custody', lambda p: p['records'][0]['artifacts'][0].update(sha256=checksum))
    update_input(tree, 'scope', lambda p: p['canonical_sources'][0].update(expected_sha256=checksum))
    update_input(tree, 'scope_custody', lambda p: p['canonical_sources'][0].update(expected_sha256=checksum))
    result = run(tree)
    assert result['records'][0]['link_status'] == 'rejected'
    assert result['components'][0]['identity_status'] == 'contradictory'
    assert result['components'][0]['test_eligible'] is False


@pytest.mark.parametrize('value', ['../outside.json', '//host/share/file.json',
                                  'Z:/outside.json', 'analyzed/file.json:secret'])
def test_modified_scope_cannot_expand_access_even_with_recomputed_pin(tmp_path, value):
    tree = setup_tree(tmp_path)
    update_input(tree, 'scope_custody', lambda p: p['canonical_sources'][0].update(relative_path=value))
    result = run(tree)
    assert result['preflight_status'] == 'scope_rejected'
    assert result['counts']['source_json_read'] == 0


def test_catalogue_path_is_closed_not_permission_from_json(tmp_path):
    tree = setup_tree(tmp_path)
    update_input(tree, 'scope', lambda p: p['exposure_catalogs'][0].update(workspace_path='outside.json'))
    result = run(tree)
    assert result['preflight_status'] == 'scope_rejected'
    assert result['counts']['source_json_read'] == 0


def test_exposure_on_unanchored_identity_remains_proposed(tmp_path):
    tree = setup_tree(tmp_path)
    path = tree[1] / complement.EXPOSURE_PATHS['X001']
    payload = json.loads(path.read_text()); payload['source_sha256'] = '2' * 64
    path.write_text(json.dumps(payload))
    result = run(tree)
    assert result['components'][1]['exposure']['status'] == 'proposed_match'
    assert result['components'][1]['test_eligible'] is False


def test_budget_partial_keeps_both_populations_and_never_resets_ledger(tmp_path):
    tree = setup_tree(tmp_path)
    input_bytes = sum((tree[1] / path).stat().st_size for path, _ in tree[2].values())
    result = run(tree, limits=complement.Limits(max_bytes=input_bytes))
    assert result['bytes_read'] == input_bytes
    assert result['counts']['source_json_read'] == 0
    assert len(result['records']) == 4
    assert result['status'] == 'partial'


def test_occupied_output_rejected_before_inputs(tmp_path, monkeypatch):
    tree = setup_tree(tmp_path)
    output = tree[1] / 'outputs/new'; output.mkdir(); (output / 'keep').write_text('keep')
    monkeypatch.setattr(complement.MetadataReader, 'read', lambda *a, **k: pytest.fail('input access'))
    with pytest.raises(ValueError):
        run(tree)


def test_public_redaction_does_not_modify_alias_status_or_sha():
    projected = canonical.project({'match_id': 'read', 'demo_checksum_sha256': 'a' * 64,
                                  'transformation_versions': {'read': 'v1'}})
    result = canonical.public_projection(projected, {'read', 'F001', 'a'})
    assert result['facts']['demo_hash']['value'] == 'a' * 64
    assert result['facts']['match_identity']['value'] is None
    assert result['versions'] == {}


def repin_manifest(tree, raw):
    tree[3][0].write_bytes(raw)
    checksum = digest(raw)
    update_input(tree, 'custody', lambda p: p['records'][0]['artifacts'][0].update(sha256=checksum))
    update_input(tree, 'scope', lambda p: p['canonical_sources'][0].update(expected_sha256=checksum))
    update_input(tree, 'scope_custody', lambda p: p['canonical_sources'][0].update(expected_sha256=checksum))


@pytest.mark.parametrize('raw', [b'{', b'[]', b'{"key":1,"key":2}', b'{"key":NaN}'])
def test_invalid_json_with_valid_hash_retains_partial(tmp_path, raw):
    tree = setup_tree(tmp_path)
    repin_manifest(tree, raw)
    result = run(tree)
    assert result['records'][0]['read_status'] == 'invalid_json'
    assert result['records'][0]['sha256'] == digest(raw)
    assert result['records'][0]['facts'] == {}
    assert result['status'] == 'partial'


def test_oversized_manifest_not_opened_and_other_records_retained(tmp_path, monkeypatch):
    tree = setup_tree(tmp_path)
    tree[3][0].write_bytes(b'x' * (2 * 1024**2 + 1))
    original = base._open_regular
    def guard(path):
        assert path != tree[3][0]
        return original(path)
    monkeypatch.setattr(base, '_open_regular', guard)
    result = run(tree)
    assert result['records'][0]['read_status'] == 'file_limit'
    assert result['counts']['source_json_read'] == 3


def test_rejected_input_pin_retains_receipt_without_source_reads(tmp_path, monkeypatch):
    tree = setup_tree(tmp_path)
    (tree[1] / tree[2]['scope'][0]).write_text('{"changed":true}')
    original = base._open_regular
    def guard(path):
        assert not path.is_relative_to(tree[0])
        return original(path)
    monkeypatch.setattr(base, '_open_regular', guard)
    result = run(tree)
    assert result['preflight_status'] == 'inputs_rejected'
    assert result['input_receipts']['scope']['read_status'] == 'integrity_mismatch'
    assert result['bytes_read'] > 0 and result['records'] == []
    assert result['status'] == 'partial'


@pytest.mark.parametrize('limits', [{'max_seconds': 0}, {'max_bytes': 0}])
def test_deadline_or_zero_budget_before_input_keeps_empty_partial(tmp_path, limits):
    result = run(setup_tree(tmp_path), limits=complement.Limits(**limits))
    assert result['bytes_read'] == 0
    assert result['preflight_status'] == 'inputs_rejected'
    assert result['status'] == 'partial'
    assert result['stop_reasons']


def test_untyped_catalogue_fields_abstain_without_crashing(tmp_path):
    tree = setup_tree(tmp_path)
    path = tree[1] / complement.EXPOSURE_PATHS['X001']
    value = json.loads(path.read_text()); value['cases'] = [{'case_id': {}}, {'case_id': []}]
    path.write_text(json.dumps(value))
    result = run(tree)
    assert result['counts']['source_json_read'] == 4
    assert all(c['exposure']['status'] == 'unknown' for c in result['components'])


def test_missing_source_keeps_deficit_without_searching_replacement(tmp_path):
    tree = setup_tree(tmp_path)
    tree[3][0].rename(tree[3][0].with_name('manifest.retained'))
    result = run(tree)
    assert result['records'][0]['read_status'] == 'source_rejected'
    assert len(result['records']) == 4
    assert result['components'][0]['map']['status'] == 'unknown'


def test_junction_source_rejected_without_following(tmp_path):
    tree = setup_tree(tmp_path)
    original = tree[0] / 'analyzed'
    retained = tree[0] / 'analyzed-retained'
    assert original.resolve().is_relative_to(tmp_path.resolve())
    assert retained.absolute().is_relative_to(tmp_path.resolve())
    original.rename(retained)
    if os.name == 'nt':
        completed = subprocess.run(['cmd', '/c', 'mklink', '/J', str(original), str(retained)],
                                   capture_output=True, text=True)
        assert completed.returncode == 0, completed.stderr
    else:
        original.symlink_to(retained, target_is_directory=True)
    result = run(tree)
    assert all(row['read_status'] == 'source_rejected' for row in result['records'][:2])
    assert result['counts']['source_json_read'] == 2
