"""Causal compiler integration without a parser, model, credentials or outputs imports."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace

import pytest

from ai_coach.coaching.context_compiler import compile_fresh, project_source
from ai_coach.coaching.store import MatchStore
from ai_coach.interpretation.replay_player_evidence import build_player_evidence
from ai_coach.interpretation.replay_player_match import archive_round
from ai_coach.tests.test_replay_player_evidence import source, ROSTER
from ai_coach.tests.test_coaching_store import bundle  # Shared pinned archive fixture.


def encoded(value):
    return json.dumps(value, separators=(',', ':')).encode()


@pytest.fixture
def fixture():
    root = Path(tempfile.mkdtemp(prefix='stratai-context-compiler-python-'))
    native = root/'native.json'
    native.write_bytes(encoded({'metadata': {'tick_rate': 64}, 'rounds': [{
        'round': 3, 'start_tick': 100, 'end_tick': 110, 'events': [],
        'frames': [{'tick': 100, 'players': [{'steam_id': p['player_id'], 'name': p['name'],
            'team': p['team'], 'alive': True} for p in ROSTER]}]}]}))
    output = root/'projection'
    output.mkdir()
    descriptor = {'round': 3, 'start_tick': 100, 'end_tick': 110, 'side': 'T',
                  'target_label': 'T1', 'roster': deepcopy(ROSTER)}
    store = SimpleNamespace(source_alias='synthetic', participant_ref='M1',
        index={'target_local_id': '1', 'tick_rate': 64, 'source_alias': 'synthetic', 'participant_ref': 'M1'},
        descriptors={3: descriptor}, reports={3: {'source_path': str(native), 'source_sha256': sha256(native.read_bytes()).hexdigest()}})
    retrospective = source()
    retrospective['tick'] = 110
    context = build_player_evidence(retrospective, ROSTER, target_player_id='1', source_alias='synthetic',
                                   purpose='discovery', public_deaths_complete=True)
    approved = archive_round(context, descriptor, target_id='1', source_sha256=store.reports[3]['source_sha256'])
    store.load = lambda number: approved
    return root, native, output, store


def runner(fixture, *, change=None, code=0):
    _, native, _, _ = fixture
    def run(command, *, cwd, env, stdout, stderr, timeout):
        assert 'OPENAI_API_KEY' not in env and 'UNRELATED_SECRET' not in env
        assert '--target' in command and command[command.index('--target')+1] == '1'
        assert 'outputs' not in Path(command[2]).parts
        if code:
            return SimpleNamespace(returncode=code)
        output = Path(command[command.index('--output')+1])
        output.joinpath('runtime').mkdir()
        runtime = b'export default null;\n'
        output.joinpath('runtime/projection.mjs').write_bytes(runtime)
        projection = source()
        ledger = {'roster': deepcopy(ROSTER), 'map_reference': None, 'target_side': 'T',
                  'public_deaths_complete': True, 'public_deaths': [],
                  'target': {'local_id': '1', 'participant_ref': 'M1', 'source_alias': 'synthetic', 'side': 'T'}}
        raw = encoded(projection); ledger_raw = encoded(ledger)
        output.joinpath('projection.json').write_bytes(raw)
        output.joinpath('ledger.json').write_bytes(ledger_raw)
        dependency = Path(cwd)/'scripts/replay-player-context.mjs'
        receipt = {'schema_id': 'stratai.player_context_compilation@1', 'round': 3, 'cut_tick': 101,
            'round_start_tick': 100, 'round_end_tick': 110, 'tick_rate': 64,
            'target_local_id': '1', 'participant_ref': 'M1', 'source_alias': 'synthetic', 'target_side': 'T',
            'source_sha256': sha256(native.read_bytes()).hexdigest(), 'source_bytes': native.stat().st_size,
            'dependencies': {'scripts/replay-player-context.mjs': sha256(dependency.read_bytes()).hexdigest()},
            'projection_sha256': sha256(raw).hexdigest(), 'ledger_sha256': sha256(ledger_raw).hexdigest(),
            'runtime_sha256': sha256(runtime).hexdigest(), 'future_invariance': True,
            'public_deaths_complete': True, 'public_deaths_checked': 0,
            'exposure_status': 'prepared_not_confirmed', 'API_calls': 0}
        if change:
            change(receipt, ledger, projection, output)
        output.joinpath('receipt.json').write_bytes(encoded(receipt))
        return SimpleNamespace(returncode=0)
    return run


def project(fixture, run):
    _, native, output, store = fixture
    return project_source(native, store.reports[3]['source_sha256'], 101, output,
                          '1', 'synthetic', 'M1', run=run)


def test_project_source_validates_prepared_receipts_and_strips_credentials(fixture, monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY', 'MUST_NOT_INHERIT')
    monkeypatch.setenv('UNRELATED_SECRET', 'MUST_NOT_INHERIT')
    projection, ledger, receipt = project(fixture, runner(fixture))
    assert projection == source() and ledger['target']['local_id'] == '1'
    assert receipt['exposure_status'] == 'prepared_not_confirmed'
    assert receipt['API_calls'] == 0


def test_compile_fresh_uses_generic_store_identity_and_retains_child_accounting(fixture):
    _, native, _, store = fixture
    children = []
    result = compile_fresh(store, 3, 101, children=children, run=runner(fixture))
    assert result['participant_ref'] == 'M1' and result['source_alias'] == 'synthetic'
    assert result['target_label'] == 'T1' and result['context']['model_input']['purpose'] == 'judgment'
    assert result['context']['model_input']['target_life']['can_act'] is True
    assert children[0]['accounting_complete'] is True
    assert children[0]['explicit_child_input_read_bytes'] == native.stat().st_size
    assert Path(children[0]['work'], 'archive.local.json').is_file()


@pytest.mark.parametrize('field,value', [('future_invariance', False), ('round', 4),
    ('cut_tick', 102), ('participant_ref', 'M9'), ('source_alias', 'foreign'),
    ('target_local_id', '9'), ('source_bytes', 0), ('source_sha256', '0'*64),
    ('ledger_sha256', '0'*64), ('projection_sha256', '0'*64), ('runtime_sha256', '0'*64),
    ('public_deaths_complete', False), ('public_deaths_checked', 1),
    ('round_start_tick', 99), ('round_end_tick', 111), ('tick_rate', 128), ('API_calls', False),
    ('exposure_status', 'confirmed'), ('API_calls', 1), ('dependencies', {'../outside': '0'*64})])
def test_invalid_child_receipts_fail_closed(fixture, field, value):
    with pytest.raises(ValueError):
        project(fixture, runner(fixture, change=lambda receipt, *_: receipt.update({field: value})))


def test_source_change_and_invalid_store_identity_prevent_child_execution(fixture):
    _, native, _, store = fixture
    store.participant_ref = 'M9'
    with pytest.raises(ValueError, match='identity'):
        compile_fresh(store, 3, 101, run=lambda *a, **k: pytest.fail('child started'))
    store.participant_ref = 'M1'
    native.write_bytes(b'changed')
    with pytest.raises(ValueError, match='source'):
        compile_fresh(store, 3, 101, run=lambda *a, **k: pytest.fail('child started'))


def test_output_guard_preserves_existing_files_before_child_execution(fixture):
    _, _, output, _ = fixture
    output.joinpath('keep').write_text('unchanged')
    with pytest.raises(ValueError, match='empty|occupied'):
        project(fixture, lambda *a, **k: pytest.fail('child started'))
    assert output.joinpath('keep').read_text() == 'unchanged'


def test_failed_compiler_is_retained_and_never_retried(fixture):
    children = []
    with pytest.raises(ValueError, match='compiler failed'):
        compile_fresh(fixture[3], 3, 101, children=children, run=runner(fixture, code=1))
    assert len(children) == 1 and children[0]['accounting_complete'] is False
    assert Path(children[0]['work']).is_dir()


@pytest.mark.parametrize('mutation', ['descriptor', 'source_pin', 'rate'])
def test_public_store_views_cannot_override_loaded_source_pins(fixture, mutation):
    _, _, _, store = fixture
    if mutation == 'descriptor':
        store.descriptors[3]['end_tick'] = 111
    elif mutation == 'source_pin':
        store.reports[3]['source_sha256'] = '0'*64
    else:
        store.index['tick_rate'] = 128
    with pytest.raises(ValueError, match='approved|identity'):
        compile_fresh(store, 3, 101, run=lambda *a, **k: pytest.fail('child started'))


def test_rehashed_public_manifest_cannot_redefine_an_existing_store_approval(bundle):
    store = MatchStore(bundle['path'], bundle['pin'])
    store.load(1)
    store.descriptors[1]['end_tick'] += 1
    store.index['rounds'][0] = deepcopy(store.descriptors[1])
    store.reports[1]['source_sha256'] = 'b'*64
    store.manifest['rounds'][0]['source_sha256'] = 'b'*64
    changed = encoded(store.manifest)
    bundle['path'].write_bytes(changed)
    # A fresh hash of a mutated public view is not the existing store's approval.
    store.manifest_sha256 = sha256(changed).hexdigest()
    with pytest.raises(ValueError, match='approved'):
        compile_fresh(store, 1, 100, run=lambda *a, **k: pytest.fail('child started'))


def test_default_source_reader_bounds_allocation_before_read(fixture, monkeypatch):
    from ai_coach.coaching import context_compiler
    open_file = Path.open
    native = fixture[1]
    def guarded_open(path, *args, **kwargs):
        if path == native:
            pytest.fail('oversized source opened before its size guard')
        return open_file(path, *args, **kwargs)
    monkeypatch.setattr(Path, 'open', guarded_open)
    monkeypatch.setattr(context_compiler, 'MAX_SOURCE_BYTES', 8)
    with pytest.raises(ValueError, match='source.*size|size.*source'):
        project(fixture, lambda *a, **k: pytest.fail('child started'))


def test_resigned_ledger_tampering_is_rejected(fixture):
    def corrupt(receipt, ledger, projection, output):
        ledger['target']['local_id'] = '9'
        raw = encoded(ledger)
        output.joinpath('ledger.json').write_bytes(raw)
        receipt['ledger_sha256'] = sha256(raw).hexdigest()
    with pytest.raises(ValueError, match='ledger identity'):
        project(fixture, runner(fixture, change=corrupt))


def test_judgment_rejects_a_dead_snapshot_even_when_artifact_hashes_match(fixture):
    def dead(receipt, ledger, projection, output):
        for frame in [projection['frame'], *projection['frames']]:
            next(p for p in frame['players'] if p['steam_id'] == '1')['alive'] = False
        raw = encoded(projection)
        output.joinpath('projection.json').write_bytes(raw)
        receipt['projection_sha256'] = sha256(raw).hexdigest()
    projection, _, _ = project(fixture, runner(fixture, change=dead))
    assert projection['frame']['players'][0]['alive'] is False
    with pytest.raises(ValueError, match='alive|death'):
        compile_fresh(fixture[3], 3, 101, run=runner(fixture, change=dead))
