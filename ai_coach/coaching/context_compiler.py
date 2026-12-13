"""Compile a fresh causal player cut with pinned source and maintained JS runtime.

No retrospective selection rationale, API environment or historical outputs module
enters the compiler. Prepared artifacts never assert that a model received them.
"""
from hashlib import sha256
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile

from ai_coach.coaching.contracts import strict_json
from ai_coach.interpretation.replay_player_evidence import build_player_evidence
from ai_coach.interpretation.replay_player_match import archive_round, check_archive
from ai_coach.interpretation.replay_player_transport import canonical

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT/'scripts/replay-player-context.mjs'
SCHEMA = 'stratai.player_context_compilation@1'
MAX_SOURCE_BYTES = 64*1024**2
_CHILD_ENV = {'path', 'systemroot', 'windir', 'comspec', 'pathext', 'temp', 'tmp',
              'userprofile', 'localappdata', 'appdata', 'programfiles',
              'programfiles(x86)', 'number_of_processors'}


def _require(condition, reason):
    if not condition:
        raise ValueError(reason)


def _identity(target_id, source_alias, participant_ref):
    _require(isinstance(target_id, str) and re.fullmatch(r'[1-9][0-9]{0,2}', target_id)
             and participant_ref == 'M'+target_id and isinstance(source_alias, str)
             and source_alias.strip(), 'local participant/source identity required')


def _output_path(output):
    path = Path(os.path.abspath(output))
    resolved = path.resolve(strict=True)
    temporary = Path(tempfile.gettempdir()).resolve()
    _require(path == resolved and resolved != temporary and resolved.is_relative_to(temporary)
             and resolved.is_dir() and not any(p.is_symlink() for p in (path, *path.parents)),
             'dedicated unredirected TEMP output required')
    _require(not any(path.iterdir()), 'compiler output must be empty; no overwrites')
    return path


def _command(source, pin, tick, output, target_id, source_alias, participant_ref):
    return ['node', '--max-old-space-size=4096', str(SCRIPT), '--source', str(source),
            '--sha', pin, '--tick', str(tick), '--output', str(output), '--target', target_id,
            '--source-alias', source_alias, '--participant-ref', participant_ref]


def _read_source(source, read):
    if read is Path.read_bytes:
        _require(source.is_file() and source.stat().st_size <= MAX_SOURCE_BYTES,
                 'native source size exceeds bounded read')
        with source.open('rb') as stream:
            raw = stream.read(MAX_SOURCE_BYTES+1)
    else:
        # An injected accounting reader owns its allocation; its result is still bounded.
        raw = read(source)
    _require(isinstance(raw, bytes) and len(raw) <= MAX_SOURCE_BYTES,
             'native source size exceeds bounded read')
    return raw


def _verify_dependencies(receipt, output, read):
    dependencies = receipt.get('dependencies')
    _require(isinstance(dependencies, dict) and dependencies, 'compiler dependency pins absent')
    for relative, expected in dependencies.items():
        _require(isinstance(relative, str) and not Path(relative).is_absolute(), 'compiler dependency path differs')
        dependency = (ROOT/relative).resolve()
        _require(dependency.is_relative_to(ROOT) and dependency != ROOT
                 and re.fullmatch(r'[a-f0-9]{64}', str(expected))
                 and sha256(read(dependency)).hexdigest() == expected, 'compiler dependency pin differs')
    _require(sha256(read(output/'runtime/projection.mjs')).hexdigest() == receipt.get('runtime_sha256'),
             'compiler runtime hash differs')


def project_source(source, source_sha256, tick, output, target_id, source_alias, participant_ref,
                   *, read=Path.read_bytes, run=subprocess.run):
    """Return (projection, ledger, receipt) for one existing empty TEMP directory.

    Alive status is intentionally not required: discovery also compiles a round
    after the player's death. Judgment-specific admission belongs to compile_fresh.
    """
    output = _output_path(output)
    _identity(target_id, source_alias, participant_ref)
    _require(type(tick) is int and re.fullmatch(r'[a-f0-9]{64}', str(source_sha256)),
             'integer cut and pinned native round source required')
    source = Path(source).resolve(strict=True)
    raw = _read_source(source, read)
    _require(sha256(raw).hexdigest() == source_sha256,
             'pinned native round source changed')
    native = strict_json(raw.decode('utf-8-sig'))
    _require(isinstance(native.get('rounds'), list) and len(native['rounds']) == 1, 'one native round required')
    original = native['rounds'][0]
    rate = native.get('metadata', {}).get('tick_rate')
    _require(type(rate) in (int, float) and math.isfinite(rate) and rate > 0, 'native tick rate required')
    _require(type(original.get('round')) is int and original['round'] > 0
             and type(original.get('start_tick')) is int and type(original.get('end_tick')) is int
             and original['start_tick'] <= tick <= original['end_tick'], 'fresh causal cut outside round')
    roster = [{'player_id': str(p['steam_id']), 'team': p['team'], 'name': p.get('name', '')}
              for p in original['frames'][0]['players']]
    target = next((p for p in roster if p['player_id'] == target_id), None)
    _require(target is not None and target['team'] in ('T', 'CT'), 'target absent from native roster')
    command = _command(source, source_sha256, tick, output, target_id, source_alias, participant_ref)
    env = {key: value for key, value in os.environ.items() if key.lower() in _CHILD_ENV}
    with output.with_name(output.name+'.compiler-command.json').open('xb') as stream:
        stream.write(canonical({'command': command, 'API_calls': 0}))
    with output.with_name(output.name+'.compiler.log').open('xb') as log:
        try:
            completed = run(command, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=900)
        except (OSError, subprocess.SubprocessError) as error:
            raise ValueError('fresh causal compiler failed; output retained') from error
    _require(completed.returncode == 0, 'fresh causal compiler failed; output retained')
    receipt = strict_json(read(output/'receipt.json').decode('utf-8-sig'))
    expected = {'schema_id': SCHEMA, 'round': original['round'], 'cut_tick': tick,
                'round_start_tick': original['start_tick'], 'round_end_tick': original['end_tick'], 'tick_rate': rate,
                'source_sha256': source_sha256, 'source_bytes': len(raw), 'source_alias': source_alias,
                'target_local_id': target_id, 'participant_ref': participant_ref, 'target_side': target['team'],
                'exposure_status': 'prepared_not_confirmed', 'API_calls': 0}
    _require(all(receipt.get(key) == value for key, value in expected.items())
             and type(receipt.get('API_calls')) is int
             and receipt.get('future_invariance') is True and receipt.get('public_deaths_complete') is True,
             'fresh causal compiler receipt differs')
    projection_raw, ledger_raw = read(output/'projection.json'), read(output/'ledger.json')
    _require(sha256(projection_raw).hexdigest() == receipt.get('projection_sha256')
             and sha256(ledger_raw).hexdigest() == receipt.get('ledger_sha256'), 'fresh artifact hash differs')
    projection = strict_json(projection_raw.decode('utf-8-sig'))
    ledger = strict_json(ledger_raw.decode('utf-8-sig'))
    _require(projection.get('schema_id') == 'stratai.team_replay_projection@14'
             and projection.get('history_policy') == 'all_admitted_observations'
             and projection.get('round') == original['round'] and projection.get('tick') == tick
             and projection.get('side') == target['team'], 'fresh projection identity differs')
    _require(ledger.get('roster') == roster and ledger.get('target_side') == target['team']
             and ledger.get('target') == {'local_id': target_id, 'participant_ref': participant_ref,
                                          'source_alias': source_alias, 'side': target['team']}
             and ledger.get('map_reference') == native.get('metadata', {}).get('map_config')
             and ledger.get('public_deaths_complete') is True, 'fresh ledger identity differs')
    deaths = [{'tick': e['tick'], 'victim_id': str(e['victim_id'])} for e in original.get('events', [])
              if e.get('type') == 'kill' and type(e.get('tick')) is int and original['start_tick'] <= e['tick'] <= tick]
    _require(ledger.get('public_deaths') == deaths
             and [{'tick': e['tick'], 'victim_id': str(e['victim_id'])} for e in projection.get('deaths', [])] == deaths
             and type(receipt.get('public_deaths_checked')) is int and receipt['public_deaths_checked'] == len(deaths),
             'fresh public deaths differ')
    _verify_dependencies(receipt, output, read)
    return projection, ledger, receipt


def compile_fresh(store, number, tick, *, read=Path.read_bytes, children=None, run=subprocess.run):
    """Compile a selected live judgment, binding it to its actual store identity."""
    target_id = store.index['target_local_id']
    _identity(target_id, store.source_alias, store.participant_ref)
    _require(store.index.get('source_alias') == store.source_alias
             and store.index.get('participant_ref') == store.participant_ref, 'store identity differs')
    _require(type(number) is int and number in store.descriptors and number in store.reports,
             'selected round absent from store')
    descriptor, report = store.descriptors[number], store.reports[number]
    approved = check_archive(store.load(number))
    _require(approved['round'] == number and approved['source_alias'] == store.source_alias
             and approved['participant_ref'] == store.participant_ref
             and approved['descriptor'] == descriptor and approved['source_sha256'] == report['source_sha256']
             and approved['context']['model_input']['tick_rate'] == store.index['tick_rate'],
             'public store views differ from approved round identity or source')
    _require(type(tick) is int and descriptor['start_tick'] <= tick <= descriptor['end_tick'],
             'fresh causal cut required')
    work = Path(tempfile.mkdtemp(prefix='stratai-player-causal-cut-'))
    output = work/'projection'
    output.mkdir()
    command = _command(Path(report['source_path']).resolve(), report['source_sha256'], tick,
                       output, target_id, store.source_alias, store.participant_ref)
    child = {'command': command, 'work': str(work), 'accounting_complete': False,
             'explicit_child_input_read_bytes': 0, 'no_API_credential_in_environment': True}
    if children is not None:
        children.append(child)
    projection, ledger, receipt = project_source(report['source_path'], report['source_sha256'], tick,
        output, target_id, store.source_alias, store.participant_ref, read=read, run=run)
    child.update(explicit_child_input_read_bytes=receipt['source_bytes'], accounting_complete=True, receipt=receipt)
    _require(receipt['round'] == number and ledger['roster'] == descriptor['roster']
             and ledger['target_side'] == descriptor['side']
             and receipt['round_start_tick'] == descriptor['start_tick']
             and receipt['round_end_tick'] == descriptor['end_tick']
             and receipt['tick_rate'] == store.index['tick_rate'], 'fresh round descriptor differs')
    context = build_player_evidence(projection, ledger['roster'], target_player_id=target_id,
        source_alias=store.source_alias, purpose='judgment', tick_rate=store.index['tick_rate'],
        public_deaths_complete=True, map_reference=ledger['map_reference'])
    active = check_archive(archive_round(context, descriptor, target_id=target_id, source_sha256=report['source_sha256']))
    _require(active['participant_ref'] == store.participant_ref
             and active['context']['model_input']['target_life']['can_act'] is True,
             'selected protagonist must be alive at this cut')
    with (work/'archive.local.json').open('xb') as stream:
        stream.write(canonical(active))
    return active
