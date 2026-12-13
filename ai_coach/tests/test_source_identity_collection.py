"""Closed B3 collection: synthetic sources only, never uses the actual corpus."""
import hashlib
import json
import os
import subprocess
from unittest.mock import patch

import pytest

from ai_coach.audits.source_identity_collection import run_collection
from ai_coach.audits.source_metadata_dossier import Limits
from ai_coach.audits import source_identity_collection as collector, identity_metadata


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(value).encode() if isinstance(value, dict) else value
    path.write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def tree(tmp_path):
    workspace, source = tmp_path / 'workspace', tmp_path / 'source'
    folder = workspace / 'outputs/scope'; folder.mkdir(parents=True)
    targets, private, components, matches, inherited = [], [], [], {}, []
    w01 = hashlib.sha256(b'known-input').hexdigest()
    def add(alias, role, component, path, payload, parent=None, descriptor=None, root='corpus', deferred=False):
        pin = write((source if root == 'corpus' else workspace) / path, payload)
        row = dict(alias=alias, role=role, component=component, root=root,
                   expected_sha256=None if deferred or role in ('root_manifest', 'exposure_summary') else pin,
                   parent=parent, descriptor_path=descriptor)
        targets.append(row); private.append({**row, 'path': path})
        return pin
    for n in range(1, 32):
        component, identity = f'C{n:03d}', f'match-{n}'
        demo = f'synthetic-demo-{n}'.encode(); checksum = hashlib.sha256(demo).hexdigest()
        matches[component] = dict(match_id=identity, demo_sha256=checksum)
        components.append(dict(alias=component, members=[f'F{n:03d}'],
            identity_status='accredited' if n <= 15 else 'proposed',
            demo_integrity='inherited_B1' if n <= 15 else 'not_accredited',
            exposure={'status': 'known_development' if n == 4 else 'unknown'},
            map={'status': 'unknown' if n in (13, 15) else 'known', 'value': None if n in (13, 15) else 'de_mirage'},
            conflicts=[]))
        if n <= 15: inherited.append(dict(component=component, demo_alias=f'F{n:03d}', sha256=checksum))
        else: add(f'D{n:03d}', 'demo', component, f'demos/{identity}.dem', demo, parent=f'F{n:03d}')
        base = f'analyzed_demos/{identity}'
        deferred = n in (13, 15); parent = f'R{n:03d}' if deferred else f'F{n:03d}'
        players = [{'steam_id': str(76561190000000000 + value), 'player_id': f'steam:{76561190000000000 + value}',
                    'team_id': 'team_a', 'display_name': 'NAME_SECRET'} for value in (1, n + 1)]
        descriptors = []
        for prefix, role, artifact, payload in (
            ('T', 'participants', 'canonical/core/participants.json',
             dict(schema_id='stratai.participants@1', match_id=identity, players=players)),
            ('Q', 'match_metadata', 'canonical/core/match_metadata.json',
             dict(schema_id='stratai.match_metadata@1', match_id=identity, played_at='2026-08-20',
                  played_at_status='observed', played_at_source='faceit', origin_date='2026-08-20',
                  origin_date_status='derived_from_played_at', source={'source': 'faceit', 'checksum_sha256': checksum},
                  warnings=['TACTICAL_SECRET'], winner='OUTCOME_SECRET')),
            *([('K', 'canonical_manifest', 'canonical/manifest.json',
                dict(schema_id='stratai.canonical_manifest@3', match_id=identity, demo_checksum_sha256=checksum,
                     lineage={'demo_checksum_sha256': checksum, 'map_name': 'de_mirage'}))] if deferred else [])):
            pin = add(f'{prefix}{n:03d}', role, component, f'{base}/{artifact}', payload,
                      parent=parent, descriptor=artifact, deferred=deferred)
            descriptors.append(dict(path=artifact, sha256=pin))
        if deferred:
            add(parent, 'root_manifest', component, f'{base}/manifest.json',
                dict(match_id=identity, checksum=checksum, artifacts=descriptors))
    for alias, name in (('H001', 'smoke-summary.json'), ('H002', 'final-smoke-summary.json')):
        add(alias, 'exposure_summary', None, f'outputs/stratai-interpretation-audit-20261017/{name}',
            dict(source_sha256=matches['C001']['demo_sha256'], root='C:\\Temp\\known', capture='C:\\Temp\\known\\capture',
                 inventory=[dict(path='capture\\context-inputs\\W01.json', sha256=w01)], outcome='SECRET'), root='workspace')
    local = dict(source_root=str(source), targets=private, expected_matches=matches,
                 W01_reference=dict(case='W01', input_sha256=w01,
                                    reference={'local_value': 'C:\\Temp\\known\\capture\\context-inputs\\W01.json'}))
    scope = dict(scope_format='stratai.b3_deficit_scope@1', targets=targets, base_components=components,
                 inherited_demo_anchors=inherited, local_file=dict(path='sources.local.json', sha256=write(folder / 'sources.local.json', local)))
    pin = write(folder / 'scope.json', scope)
    return dict(workspace=workspace, source=source, folder=folder, scope=scope, local=local, pin=pin)


def repin(t):
    t['scope']['local_file']['sha256'] = write(t['folder'] / 'sources.local.json', t['local'])
    t['pin'] = write(t['folder'] / 'scope.json', t['scope'])


def run(t, **options):
    return run_collection(t['folder'] / 'scope.json', t['pin'], t['source'],
                          t['workspace'] / 'outputs/collected', workspace=t['workspace'], **options)


def target(t, alias):
    row = next(row for row in t['local']['targets'] if row['alias'] == alias)
    return (t['source'] if row['root'] == 'corpus' else t['workspace']) / row['path']


def test_closed_collection_and_privacy(tmp_path):
    t = tree(tmp_path)
    before = {p: p.read_bytes() for p in t['source'].rglob('*') if p.is_file()}
    with patch('socket.socket', side_effect=AssertionError('no network')), \
         patch('subprocess.Popen', side_effect=AssertionError('no subprocess')):
        result = run(t)
    assert result['status'] == 'complete_for_closed_sources'
    assert result['counts']['demo_complete'] == 16
    assert result['counts']['JSON_read'] == 68
    assert result['exposure']['W01_status'] == 'linked_development'
    assert result['exposure']['components'] == ['C001']
    assert result['counts']['participants_projected'] == 31
    public = json.dumps(result)
    assert all(secret not in public for secret in ('NAME_SECRET', 'TACTICAL_SECRET', 'OUTCOME_SECRET', '7656119', 'match-1', 'C:\\Temp'))
    assert all(p.read_bytes() == raw for p, raw in before.items())
    assert not (t['source'] / 'demos/match-1.dem').exists()  # inherited B1 never opened
    assert result['split_assigned'] is False


def test_binary_mismatch_keeps_actual_hash(tmp_path):
    t = tree(tmp_path); target(t, 'D016').write_bytes(b'different')
    row = next(r for r in run(t)['records'] if r['alias'] == 'D016')
    assert row['read_status'] == 'integrity_mismatch' and row['link_status'] == 'rejected'
    assert row['sha256'] == hashlib.sha256(b'different').hexdigest()


def test_missing_binary_failure_has_reason_without_opening_other_sources(tmp_path):
    row = collector._hash_demo(tmp_path / 'absent.dem', collector.MetadataReader(Limits()), {'bytes': 0}, 1024)
    assert row['read_status'] == 'source_rejected' and row['failure']['reason'] == 'not_found'


def test_descriptor_absence_does_not_open_child(tmp_path):
    t = tree(tmp_path); path = target(t, 'R013'); payload = json.loads(path.read_bytes()); payload['artifacts'] = []
    write(path, payload)
    result = run(t)
    assert all(r['read_status'] == 'dependency_not_accredited' for r in result['records'] if r['alias'] in ('T013', 'Q013', 'K013'))


def test_root_cannot_use_match_alone(tmp_path):
    t = tree(tmp_path); path = target(t, 'R013'); payload = json.loads(path.read_bytes()); payload['checksum'] = 'f' * 64
    write(path, payload); result = run(t)
    assert next(r for r in result['records'] if r['alias'] == 'R013')['link_status'] == 'rejected'
    assert next(r for r in result['records'] if r['alias'] == 'K013')['read_status'] == 'dependency_not_accredited'


@pytest.mark.parametrize('bad', [None, {}, 'not-a-list'])
def test_invalid_root_descriptor_container_keeps_partial(tmp_path, bad):
    t = tree(tmp_path); path = target(t, 'R013'); payload = json.loads(path.read_bytes()); payload['artifacts'] = bad
    write(path, payload); result = run(t)
    root = next(r for r in result['records'] if r['alias'] == 'R013')
    assert root['issues'] == ['invalid_descriptor_container'] and result['status'] == 'partial'
    assert next(r for r in result['records'] if r['alias'] == 'T013')['read_status'] == 'dependency_not_accredited'


@pytest.mark.parametrize('path', ['../outside.json', 'C:/outside.json', '//server/share/file.json', 'canonical/file.json:stream'])
def test_unsafe_scope_path_rejected_without_target_access(tmp_path, path):
    t = tree(tmp_path); t['local']['targets'][0]['path'] = path; repin(t)
    assert run(t)['preflight_status'] == 'scope_rejected'


def test_missing_demo_hash_rejects_scope(tmp_path):
    t = tree(tmp_path); t['local']['expected_matches']['C013']['demo_sha256'] = None; repin(t)
    assert run(t)['preflight_status'] == 'scope_rejected'


@pytest.mark.parametrize('change', ['root', 'input_hash', 'source_hash'])
def test_W01_requires_whole_chain(tmp_path, change):
    t = tree(tmp_path)
    for alias in ('H001', 'H002'):
        path = target(t, alias); payload = json.loads(path.read_bytes())
        if change == 'root': payload['root'] = 'C:/Temp/other'
        if change == 'input_hash': payload['inventory'][0]['sha256'] = 'f' * 64
        if change == 'source_hash': payload['source_sha256'] = 'f' * 64
        write(path, payload)
    assert run(t)['exposure']['W01_status'] == 'unresolved'


def test_budget_shared_for_all_binaries(tmp_path):
    t = tree(tmp_path); result = run(t, max_demo_bytes=1)
    assert result['demo_bytes_read'] == 0
    assert all(r['read_status'] == 'byte_budget' for r in result['records'] if r['role'] == 'demo')


def test_zero_deadline_stops_at_inputs(tmp_path):
    result = run(tree(tmp_path), limits=Limits(max_bytes=48 * 1024**2, max_seconds=0))
    assert result['status'] == 'partial' and not result['records']


def test_occupied_output_rejected_before_inputs(tmp_path):
    t = tree(tmp_path); output = t['workspace'] / 'outputs/collected'; output.mkdir(); (output / 'retained').write_text('keep')
    with patch('ai_coach.audits.source_identity_collection.MetadataReader.read', side_effect=AssertionError('no reads')):
        with pytest.raises(ValueError): run(t)


def test_rejected_pin_retained_without_sources(tmp_path):
    t = tree(tmp_path); t['pin'] = 'f' * 64; result = run(t)
    assert result['preflight_status'] == 'inputs_rejected' and not result['records']


@pytest.mark.parametrize('bad', [b'{broken', b'{"x":1,"x":2}', b'{"x":NaN}'])
def test_invalid_json_retained(tmp_path, bad):
    t = tree(tmp_path); path = target(t, 'T001'); pin = write(path, bad)
    for rows in (t['scope']['targets'], t['local']['targets']):
        next(r for r in rows if r['alias'] == 'T001')['expected_sha256'] = pin
    repin(t)
    assert next(r for r in run(t)['records'] if r['alias'] == 'T001')['read_status'] == 'invalid_json'


def test_JSON_budget_includes_both_scope_inputs(tmp_path):
    t = tree(tmp_path)
    budget = (t['folder'] / 'scope.json').stat().st_size + (t['folder'] / 'sources.local.json').stat().st_size + 1
    result = run(t, limits=Limits(max_bytes=budget))
    assert result['JSON_bytes_read'] == budget - 1 and result['counts']['JSON_read'] == 0
    assert result['counts']['demo_complete'] == 16  # independent byte quota, same clock


def test_clock_is_not_reset_before_binaries(tmp_path, monkeypatch):
    t = tree(tmp_path); original = collector.MetadataReader.read
    def timed_read(reader, path, *args, **kwargs):
        value = original(reader, path, *args, **kwargs)
        if path == target(t, 'H002'): reader.started -= 1801
        return value
    monkeypatch.setattr(collector.MetadataReader, 'read', timed_read)
    result = run(t)
    assert result['counts']['JSON_read'] == 68 and result['demo_bytes_read'] == 0
    assert all(r['read_status'] == 'time_limit' for r in result['records'] if r['role'] == 'demo')


def test_binary_changes_are_not_accredited(tmp_path, monkeypatch):
    t = tree(tmp_path); original = collector._open_regular
    def changed_open(path):
        stream, opened = original(path)
        if path == target(t, 'D016'): path.write_bytes(b'changed')
        return stream, opened
    monkeypatch.setattr(collector, '_open_regular', changed_open)
    row = next(r for r in run(t)['records'] if r['alias'] == 'D016')
    assert row['read_status'] == 'source_rejected' and row['sha256'] is None


def test_oversized_JSON_is_not_opened(tmp_path, monkeypatch):
    from ai_coach.audits import source_metadata_dossier as metadata
    t = tree(tmp_path); path = target(t, 'T001'); path.write_bytes(b'x' * (2 * 1024**2 + 1))
    original = metadata._open_regular
    def guarded(path_to_open):
        assert path_to_open != path
        return original(path_to_open)
    monkeypatch.setattr(metadata, '_open_regular', guarded)
    assert next(r for r in run(t)['records'] if r['alias'] == 'T001')['read_status'] == 'file_limit'


def test_reparse_directory_is_not_followed(tmp_path):
    t = tree(tmp_path); core = target(t, 'T001').parent; retained = core.with_name('retained-core')
    assert core.resolve().is_relative_to(tmp_path.resolve()) and retained.resolve().is_relative_to(tmp_path.resolve())
    core.rename(retained)
    if os.name == 'nt':
        subprocess.run(['cmd', '/c', 'mklink', '/J', str(core), str(retained)], check=True, capture_output=True)
    else: core.symlink_to(retained, target_is_directory=True)
    result = run(t)
    assert next(r for r in result['records'] if r['alias'] == 'T001')['read_status'] == 'source_rejected'


def test_scope_pin_is_mandatory(tmp_path):
    t = tree(tmp_path); t['pin'] = None
    with pytest.raises(ValueError): run(t)


def test_scope_cannot_add_a_target(tmp_path):
    t = tree(tmp_path); t['scope']['targets'].append(dict(t['scope']['targets'][0])); repin(t)
    assert run(t)['preflight_status'] == 'scope_rejected'


def test_output_occupied_during_read_is_not_written(tmp_path, monkeypatch):
    t = tree(tmp_path); original = collector.MetadataReader.read; output = t['workspace'] / 'outputs/collected'
    def occupied(reader, path, *args, **kwargs):
        value = original(reader, path, *args, **kwargs)
        if path == t['folder'] / 'scope.json':
            output.mkdir(); (output / 'retained').write_text('keep')
        return value
    monkeypatch.setattr(collector.MetadataReader, 'read', occupied)
    with pytest.raises(ValueError): run(t)
    assert [p.name for p in output.iterdir()] == ['retained']


@pytest.mark.parametrize('state,value,expected', [('observed', '2026-08-20', 'known'),
    ('observed', '2026-08-20T10:00:00Z', 'known'), ('unavailable', None, 'unknown'),
    ('unavailable', '2026-08-20', 'contradictory'), ('observed', 'invalid', 'contradictory')])
def test_date_status_and_contract(state, value, expected):
    projected = identity_metadata.dates({'schema_id': 'stratai.match_metadata@1', 'played_at': value,
        'played_at_status': state, 'played_at_source': 'faceit', 'source': {'source': 'faceit'}}, set())
    assert projected['played_at']['status'] == expected


def test_derived_date_must_match_observed_date():
    projected = identity_metadata.dates({'schema_id': 'stratai.match_metadata@1', 'played_at': '2026-08-20',
        'played_at_status': 'observed', 'played_at_source': 'faceit', 'source': {'source': 'faceit'},
        'origin_date_status': 'derived_from_played_at', 'origin_date': '2026-08-21'}, set())
    assert projected['origin_date']['status'] == 'contradictory'


@pytest.mark.parametrize('missing', ['provider', 'played_at_source', 'played_at_status'])
def test_missing_date_provenance_is_unknown_not_contradiction(missing):
    payload = {'schema_id': 'stratai.match_metadata@1', 'played_at': '2026-08-20',
        'played_at_status': 'observed', 'played_at_source': 'faceit', 'source': {'source': 'faceit'},
        'origin_date_status': 'derived_from_played_at', 'origin_date': '2026-08-20'}
    if missing == 'provider': payload['source'] = {}
    else: payload.pop(missing)
    result = identity_metadata.dates(payload, set())
    assert result['played_at']['status'] == 'unknown'
    assert result['origin_date']['status'] == 'unknown'


def test_explicit_date_source_conflict_stays_contradictory():
    result = identity_metadata.dates({'schema_id': 'stratai.match_metadata@1', 'played_at': '2026-08-20',
        'played_at_status': 'observed', 'played_at_source': 'different_provider', 'source': {'source': 'faceit'}}, set())
    assert result['played_at']['status'] == 'contradictory'


@pytest.mark.parametrize('bad', [[], [{'steam_id': '123', 'player_id': 'steam:123'}],
    [{'steam_id': '76561190000000001', 'player_id': 'unrelated'}]])
def test_invalid_participant_identity_is_not_projected(bad):
    with pytest.raises(ValueError): identity_metadata.participants({'schema_id': 'stratai.participants@1', 'players': bad})


@pytest.mark.parametrize('hash_value', [None, '', 'not-a-sha'])
def test_absent_or_invalid_input_hash_never_links_W01(hash_value):
    payload = {'root': 'C:/Temp/run', 'capture': 'C:/Temp/run/capture', 'source_sha256': 'a' * 64,
               'inventory': [{'path': 'capture/context-inputs/W01.json', 'sha256': hash_value}]}
    reference = {'case': 'W01', 'input_sha256': hash_value,
                 'reference': {'local_value': 'C:/Temp/run/capture/context-inputs/W01.json'}}
    assert identity_metadata.exposure_source(payload, reference) is None


def test_invalid_W01_scope_rejected_before_sources(tmp_path):
    t = tree(tmp_path); t['local']['W01_reference']['input_sha256'] = None; repin(t)
    result = run(t)
    assert result['preflight_status'] == 'scope_rejected' and result['records'] == []


def test_metadata_versions_and_provenance_do_not_emit_credentials():
    projected = identity_metadata.match_metadata({'schema_id': 'stratai.match_metadata@1',
        'parser_version': 'v16', 'export_format_version': '3.8.0',
        'source': {'source': 'faceit', 'version': 'https://user:SECRET@host/v1',
                   'endpoint': 'https://user:SECRET@host/api?key=SECRET', 'checksum_sha256': 'a' * 64}}, set())
    assert projected['versions'] == {'parser_version': 'v16', 'export_format_version': '3.8.0'}
    assert 'SECRET' not in json.dumps(projected)
    assert projected['provenance']['declared_demo_sha256'] == 'a' * 64
