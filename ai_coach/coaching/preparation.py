"""Offline whole-match preparation from an explicitly pinned, aliased replay."""
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import tempfile
import time

from ai_coach.interpretation.replay_player_evidence import build_player_evidence
from ai_coach.interpretation.replay_player_match import archive_round, index_match
from ai_coach.interpretation.replay_player_transport import canonical


def _save(path, value):
    with path.open('xb') as stream:
        stream.write(value if isinstance(value, bytes) else canonical(value))


def _temporary_output(output):
    output = Path(output).absolute()
    for item in (output, *output.parents):
        if item.is_symlink() or (hasattr(item, 'is_junction') and item.is_junction()):
            raise ValueError('redirected output rejected')
    resolved, temporary = output.resolve(strict=True), Path(tempfile.gettempdir()).resolve()
    if (resolved == temporary or not resolved.is_relative_to(temporary)
            or not resolved.is_dir() or any(resolved.iterdir())):
        raise ValueError('dedicated empty TEMP output required; no overwrites')
    return resolved


def prepare_match(source, source_sha256, *, target_id, source_alias, output, project=None):
    """Retain full causal archives and a lossless overview index; never call a model.

    The caller supplies approval/provenance of the match-global aliases. A hash
    proves file integrity, not that the demo or its aliases have been approved.
    """
    output = _temporary_output(output)
    if not re.fullmatch(r'[a-f0-9]{64}', source_sha256):
        raise ValueError('source SHA-256 required')
    source = Path(source).resolve(strict=True)
    if source.stat().st_size > 512*1024**2:
        raise ValueError('replay exceeds 512 MiB')
    with source.open('rb') as stream:
        raw = stream.read(512*1024**2+1)
    if len(raw) > 512*1024**2 or sha256(raw).hexdigest() != source_sha256:
        raise ValueError('source size/hash differs')
    native = json.loads(raw)
    del raw
    index = index_match(native, target_id=target_id, source_alias=source_alias, identity_scope='match_global')
    if len(index['rounds']) > 64 or any(r['unexplained_absence_frames'] for r in index['rounds']):
        raise ValueError('round limit or unexplained target absence')
    if project is None:
        from .context_compiler import project_source
        project = project_source
    from .store import MatchStore
    started, reports = time.monotonic(), []
    receipt = {'schema_id': 'stratai.coach_preparation_receipt@1', 'status': 'stopped',
               'source_alias': source_alias, 'participant_ref': index['participant_ref'],
               'source_sha256': source_sha256, 'round_count': len(index['rounds']),
               'API_calls': 0, 'originals_confirmed_received': 0,
               'tactical_quality_approved': False, 'exhaustive_review_verified': False}
    try:
        _save(output/'index.json', index)
        for descriptor, native_round in zip(index['rounds'], native['rounds'], strict=True):
            if time.monotonic()-started > 3600:
                raise TimeoutError('preparation deadline')
            number = descriptor['round']
            folder = output/f'r{number:02}'
            folder.mkdir()
            single = {'metadata': native['metadata'], 'rounds': [native_round]}
            source_bytes = canonical(single)
            source_path = folder/'round-source.local.json'
            _save(source_path, source_bytes)
            source_pin = sha256(source_bytes).hexdigest()
            projection_dir = folder/'projection'
            projection_dir.mkdir()
            projection, ledger, proof = project(source=source_path, source_sha256=source_pin,
                tick=descriptor['end_tick'], output=projection_dir, target_id=index['target_local_id'],
                source_alias=source_alias, participant_ref=index['participant_ref'])
            if not proof.get('future_invariance'):
                raise ValueError('causal projection proof required')
            context = build_player_evidence(projection, ledger['roster'], target_player_id=index['target_local_id'],
                source_alias=source_alias, purpose='discovery', tick_rate=index['tick_rate'],
                public_deaths_complete=True, map_reference=ledger.get('map_reference'))
            archive = archive_round(context, descriptor, target_id=index['target_local_id'], source_sha256=source_pin)
            archive_bytes = canonical(archive)
            compressed = gzip.compress(archive_bytes, mtime=0)
            _save(folder/'archive.local.json.gz', compressed)
            report = {'round': number, 'side': descriptor['side'], 'target_label': archive['target_label'],
                'output': str(folder), 'source_path': str(source_path), 'source_sha256': source_pin,
                'archive_path': str(folder/'archive.local.json.gz'),
                'archive_sha256': archive['archive_sha256'], 'archive_file_sha256': sha256(compressed).hexdigest(),
                'archive_bytes_uncompressed': len(archive_bytes), 'archive_bytes_gzip': len(compressed),
                'records': len(context['model_input']['records']),
                'counts': dict(Counter(row['kind'] for row in context['model_input']['records'])),
                'future_invariance': True, 'target_life': context['model_input']['target_life']}
            _save(folder/'report.json', report)
            reports.append(report)
        manifest = {'schema_id': 'stratai.coach_match_manifest@1', 'source_alias': source_alias,
                    'participant_ref': index['participant_ref'], 'index_path': str(output/'index.json'),
                    'index_sha256': sha256((output/'index.json').read_bytes()).hexdigest(), 'rounds': reports,
                    'native_source_path': str(source), 'native_source_sha256': source_sha256,
                    'identity_scope': 'match_global', 'API_calls': 0}
        manifest_bytes = canonical(manifest)
        _save(output/'manifest.json', manifest_bytes)
        receipt['manifest_sha256'] = sha256(manifest_bytes).hexdigest()
        store = MatchStore(output/'manifest.json', receipt['manifest_sha256'])
        initial = store.build_initial()
        store.verify_initial(initial)
        _save(output/'initial.json', initial)
        receipt.update(status='prepared', initial_sha256=sha256(canonical(initial)).hexdigest(),
                       records=sum(row['records'] for row in reports))
    except BaseException as error:
        receipt['failure_class'] = type(error).__name__
        raise
    finally:
        receipt.update(seconds=time.monotonic()-started, rounds_completed=len(reports))
        _save(output/'preparation-receipt.json', receipt)
    return receipt
