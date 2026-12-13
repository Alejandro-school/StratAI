import hashlib
import json
import os
import socket
import subprocess
from types import SimpleNamespace

import pytest

from ai_coach.audits import local_source_inventory as inventory


def tree(tmp_path):
    source = tmp_path / 'faceit'
    (source / 'demos').mkdir(parents=True)
    (source / 'analyzed_demos').mkdir()
    workspace = tmp_path / 'workspace'
    (workspace / 'outputs').mkdir(parents=True)
    return source, workspace, workspace / 'outputs' / 'inventory'


def run(source, workspace, output, **kwargs):
    return inventory.run_inventory(source, output, workspace=workspace, environ={}, **kwargs)


def test_hashes_exact_duplicates_without_parsing_or_changing_sources(tmp_path, monkeypatch):
    source, workspace, output = tree(tmp_path)
    payload = b'not a valid demo; inventory must not parse this'
    for name in ('one.dem', 'two.dem'):
        (source / 'demos' / name).write_bytes(payload)
    bundle = source / 'analyzed_demos' / 'match-x'
    bundle.mkdir()
    (bundle / 'manifest.json').write_text('invalid JSON is still hashable metadata')
    before = {str(p): (p.read_bytes(), p.stat().st_mtime_ns) for p in source.rglob('*') if p.is_file()}
    def forbidden(*args, **kwargs):
        raise AssertionError('Network/process execution forbidden')
    monkeypatch.setattr(socket, 'create_connection', forbidden)
    monkeypatch.setattr(subprocess, 'Popen', forbidden)
    result = run(source, workspace, output)
    demos = [r for r in result['entries'] if r['kind'] == 'demo']
    assert len(demos) == 2
    assert {r['sha256'] for r in demos} == {hashlib.sha256(payload).hexdigest()}
    assert len(result['duplicate_groups']) == 1
    assert len(result['duplicate_groups'][0]['aliases']) == 2
    assert result['bytes_read'] == 2 * len(payload) + (bundle / 'manifest.json').stat().st_size
    assert result['claims']['match_identity'] == 'not_checked'
    assert json.loads((output / 'inventory.json').read_text(encoding='utf-8')) == result
    assert before == {str(p): (p.read_bytes(), p.stat().st_mtime_ns) for p in source.rglob('*') if p.is_file()}


def test_only_path_settings_are_read_without_expansion_or_secret_exposure(tmp_path):
    source, workspace, output = tree(tmp_path)
    (source / 'other demos').mkdir()
    (source / 'other demos' / 'a.dem').write_bytes(b'hello')
    (source / '.env').write_text('FACEIT_API_KEY=PRIVATE_SENTINEL\nDEMOS_DIR="other demos"\n', encoding='utf-8')
    result = run(source, workspace, output)
    assert result['directories'][0]['path'] == str(source / 'other demos')
    assert result['directories'][0]['setting_source'] == 'path_file'
    assert 'PRIVATE_SENTINEL' not in json.dumps(result)
    assert result['entries'][0]['sha256'] == hashlib.sha256(b'hello').hexdigest()


def test_environment_path_precedes_file_and_unrelated_environment_is_ignored(tmp_path):
    source, workspace, output = tree(tmp_path)
    (source / 'selected').mkdir()
    (source / 'selected' / 'a.dem').write_bytes(b'x')
    (source / '.env').write_text('DEMOS_DIR=demos\n')
    result = inventory.run_inventory(source, output, workspace=workspace,
                                     environ={'DEMOS_DIR': 'selected', 'FACEIT_API_KEY': 'PRIVATE_SENTINEL'})
    assert result['directories'][0]['setting_source'] == 'environment'
    assert result['entries'][0]['relative_path'] == 'selected/a.dem'
    assert 'PRIVATE_SENTINEL' not in json.dumps(result)


@pytest.mark.parametrize('setting', ['../outside', '${HOME}/demos', ''])
def test_unsafe_path_setting_is_reported_without_access_or_fallback(tmp_path, setting):
    source, workspace, output = tree(tmp_path)
    (source / '.env').write_text(f'DEMOS_DIR={setting}\n')
    result = run(source, workspace, output)
    assert result['directories'][0]['status'] == 'rejected'
    assert not any(e['population'] == 'demos' for e in result['entries'])
    assert result['status'] == 'partial'


def test_absolute_external_paths_are_rejected_before_filesystem_access(tmp_path, monkeypatch):
    source, workspace, output = tree(tmp_path)
    original = inventory._checked
    def within_authorized_trees(path):
        assert path == source or path.is_relative_to(source) or path.is_relative_to(workspace)
        return original(path)
    monkeypatch.setattr(inventory, '_checked', within_authorized_trees)
    settings = [str(tmp_path / 'outside')]
    if os.name == 'nt':
        settings += [r'\\unreachable.invalid\share\demos', r'Z:\outside', r'\outside']
    for index, setting in enumerate(settings):
        result = inventory.run_inventory(source, output.with_name(f'inventory-{index}'),
                                         workspace=workspace, environ={'DEMOS_DIR': setting})
        assert result['directories'][0]['status'] == 'rejected'
        assert result['bytes_read'] == 0


def test_entry_budget_counts_exclusions_and_does_not_recurse(tmp_path):
    source, workspace, output = tree(tmp_path)
    for i in range(10):
        (source / 'demos' / f'{i}.dem').write_bytes(bytes([i]))
    nested = source / 'analyzed_demos' / 'match'
    nested.mkdir()
    (nested / 'manifest.json').write_text('commit marker')
    (nested / 'large_game_data.dem').write_bytes(b'do not enumerate or hash me')
    result = run(source, workspace, output, limits=inventory.Limits(max_entries=4))
    assert result['examined_entries'] == 3  # two demos and one bundle directory
    assert len([e for e in result['entries'] if e['kind'] == 'demo']) == 2
    assert all('large_game_data' not in e['relative_path'] for e in result['entries'])
    assert result['directories'][0]['scan_complete'] is False
    assert 'entry_limit' in result['stop_reasons']


def test_byte_budget_never_returns_partial_digest(tmp_path):
    source, workspace, output = tree(tmp_path)
    (source / 'demos' / 'too-big.dem').write_bytes(b'12345')
    result = run(source, workspace, output, limits=inventory.Limits(max_bytes=4))
    row = result['entries'][0]
    assert row['sha256'] is None
    assert row['hash_status'] == 'byte_budget'
    assert result['bytes_read'] == 0
    assert result['duplicate_groups'] == []


def test_growth_between_budget_check_and_open_is_rejected_before_read(tmp_path, monkeypatch):
    source, workspace, output = tree(tmp_path)
    demo = source / 'demos' / 'growing.dem'
    demo.write_bytes(b'1234')
    original = inventory._open_regular
    def grow_before_open(path):
        if path == demo:
            demo.write_bytes(b'12345678')
        return original(path)
    monkeypatch.setattr(inventory, '_open_regular', grow_before_open)
    result = run(source, workspace, output, limits=inventory.Limits(max_bytes=4))
    assert result['bytes_read'] == 0
    assert result['entries'][0]['hash_status'] == 'rejected'
    assert result['entries'][0]['sha256'] is None


def test_mutation_during_hash_never_certifies_digest(tmp_path, monkeypatch):
    source, workspace, output = tree(tmp_path)
    demo = source / 'demos' / 'changing.dem'
    demo.write_bytes(b'12345678')
    original = inventory._open_regular
    class MutatingStream:
        def __init__(self, stream):
            self.stream = stream
        def __enter__(self):
            return self
        def __exit__(self, *args):
            self.stream.close()
        def fileno(self):
            return self.stream.fileno()
        def read(self, size):
            chunk = self.stream.read(size)
            with demo.open('ab') as writer:
                writer.write(b'!')
            return chunk
    def mutate_during_read(path):
        stream, info = original(path)
        return (MutatingStream(stream), info) if path == demo else (stream, info)
    monkeypatch.setattr(inventory, '_open_regular', mutate_during_read)
    result = run(source, workspace, output)
    assert result['bytes_read'] == 8
    assert result['entries'][0]['sha256'] is None
    assert result['entries'][0]['hash_status'] == 'rejected'


def test_identity_uses_platform_appropriate_timestamps():
    values = dict(st_dev=1, st_ino=2, st_size=3, st_mtime_ns=4, st_ctime_ns=5, st_birthtime_ns=6)
    first = inventory._identity(SimpleNamespace(**values))
    values['st_ctime_ns'] = 7
    assert (first == inventory._identity(SimpleNamespace(**values))) == (os.name == 'nt')
    values['st_mtime_ns'] = 8
    assert first != inventory._identity(SimpleNamespace(**values))


def test_deadline_records_partial_report_without_reading_files(tmp_path, monkeypatch):
    source, workspace, output = tree(tmp_path)
    (source / 'demos' / 'a.dem').write_bytes(b'payload')
    ticks = iter([0, 2])
    monkeypatch.setattr(inventory.time, 'monotonic', lambda: next(ticks, 2))
    result = run(source, workspace, output, limits=inventory.Limits(max_seconds=1))
    assert result['bytes_read'] == 0
    assert 'time_limit' in result['stop_reasons']
    assert result['status'] == 'partial'


def test_occupied_output_rejected_before_source_configuration_is_read(tmp_path, monkeypatch):
    source, workspace, output = tree(tmp_path)
    output.mkdir()
    (output / 'keep.txt').write_text('keep')
    monkeypatch.setattr(inventory, '_path_settings', lambda *a, **k: pytest.fail('source config read'))
    with pytest.raises(ValueError, match='empty'):
        run(source, workspace, output)
    assert (output / 'keep.txt').read_text() == 'keep'


def junction(link, target):
    if os.name == 'nt':
        result = subprocess.run(['cmd', '/c', 'mklink', '/J', str(link), str(target)], capture_output=True)
        assert result.returncode == 0
    else:
        link.symlink_to(target, target_is_directory=True)


def test_source_directory_junction_is_rejected_without_reading_target(tmp_path):
    source, workspace, output = tree(tmp_path)
    external = tmp_path / 'external'
    external.mkdir()
    (external / 'private.dem').write_bytes(b'must not read')
    junction(source / 'linked', external)
    (source / '.env').write_text('DEMOS_DIR=linked\n')
    result = run(source, workspace, output)
    assert result['directories'][0]['status'] == 'rejected'
    assert result['bytes_read'] == 0


def test_output_junction_is_rejected(tmp_path):
    source, workspace, output = tree(tmp_path)
    external = tmp_path / 'external'
    external.mkdir()
    junction(output, external)
    with pytest.raises(ValueError, match='link'):
        run(source, workspace, output)
    assert not list(external.iterdir())


def test_incomplete_and_empty_sources_do_not_create_duplicate_matches(tmp_path):
    source, workspace, output = tree(tmp_path)
    (source / 'demos' / 'part.dem.part').write_bytes(b'partial')
    (source / 'demos' / 'empty.dem').touch()
    (source / 'demos' / 'copy.dem').touch()
    result = run(source, workspace, output)
    assert result['duplicate_groups'] == []
    assert result['bytes_read'] == 0
    assert any(e['hash_status'] == 'excluded' for e in result['entries'])


def test_limits_cannot_exceed_the_authorized_scope():
    for kwargs in ({'max_entries': 61}, {'max_bytes': 21 * 1024**3}, {'max_seconds': 1801}):
        with pytest.raises(ValueError):
            inventory.Limits(**kwargs)
