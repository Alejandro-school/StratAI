"""Prepare one individual coach input from a published, personally imported match."""
import argparse
import gzip
import json
import re
import sqlite3
import tempfile
from hashlib import sha256
from pathlib import Path

from ai_coach.coaching.context_compiler import project_source
from ai_coach.coaching.preparation import _temporary_output
from ai_coach.datasets.published_player_signals import enrich_published_round
from ai_coach.datasets.streaming import load_direct_bundle_manifest
from ai_coach.interpretation.replay_player_evidence import build_player_evidence
from ai_coach.interpretation.replay_player_transport import canonical
from backend.app.utils.match_artifact_catalog import load_match_manifest


ROOT = Path(__file__).resolve().parents[1]
NAME_FIELDS = {
    'name': 'steam_id', 'killer_name': 'killer_id', 'victim_name': 'victim_id',
    'assister_name': 'assister_id', 'player_name': 'player_id',
    'actor_name': 'actor_id', 'thrower_name': 'thrower_id', 'shooter_name': 'shooter_id',
}


def localize(value, aliases, match_id, source_alias):
    """Keep replay joins and timestamps intact while substituting private identities."""
    if isinstance(value, dict):
        mapped = {}
        for key, item in value.items():
            identity_key = NAME_FIELDS.get(key)
            if key == 'name':
                identity_key = next((k for k in ('steam_id', 'victim_id', 'subject_id') if k in value), None)
            if identity_key and item:
                # Bind nicknames by their adjacent identity, including duplicate nicknames.
                local_id = aliases.get(str(value.get(identity_key)))
                if local_id is None:
                    raise ValueError('player name without a match-roster identity')
                mapped[key] = 'P' + local_id.zfill(2)
            else:
                mapped[key] = localize(item, aliases, match_id, source_alias)
        return mapped
    if isinstance(value, list):
        return [localize(item, aliases, match_id, source_alias) for item in value]
    if type(value) is int and value > 9_999_999_999_999:
        if str(value) not in aliases:
            raise ValueError('unresolved numeric private reference')
        return aliases[str(value)]
    if isinstance(value, str):
        if value == match_id:
            return source_alias
        if value in aliases:
            return aliases[value]
        if re.search(r'(?<!\d)7656119\d{10}(?!\d)', value):
            raise ValueError('unresolved private participant reference')
        if value.startswith(match_id + ':'):
            return source_alias + value[len(match_id):]
    return value


def save(path, data):
    with path.open('xb') as stream:
        stream.write(data)


def _frame_basis(frame):
    return {
        str(p['steam_id']): tuple(p.get(k) for k in ('team', 'alive', 'x', 'y', 'z', 'yaw', 'pitch'))
        for p in frame['players']
    }


def _projectile_links(round_data, tick):
    return {
        (e['tick'], e.get('actor_id'), e.get('utility_type'), e.get('projectile_id'))
        for e in round_data.get('event_context', {}).get('events', [])
        if e.get('type') == 'grenade_throw' and e['tick'] <= tick
    }


def attach_local_capture(directory, demo_sha256, metadata, native, roster, tick):
    """Use only the two native receiver channels of a matching isolated recapture."""
    directory = Path(directory).absolute()
    temp = Path(tempfile.gettempdir()).resolve()
    if directory.resolve(strict=True) != directory or not directory.is_relative_to(temp):
        raise ValueError('capture must be an unredirected local TEMP bundle')
    expected_id = 'demo-' + demo_sha256[:20]
    bundle = load_direct_bundle_manifest(directory, expected_match_id=expected_id, expected_demo_checksum=demo_sha256)
    capture_roster = json.loads(bundle.one('participants').physical_path.read_bytes())['players']
    if sorted((p['player_id'], p['steam_id']) for p in capture_roster) != sorted(
        (p['player_id'], p['steam_id']) for p in roster
    ):
        raise ValueError('recaptured roster differs from the publication')
    index = json.loads(bundle.one('replay_index').physical_path.read_bytes())
    if index['match_id'] != expected_id or any(
        index['metadata'].get(k) != metadata.get(k) for k in ('map_name', 'tick_rate', 'map_config')
    ):
        raise ValueError('recaptured metadata differs from the publication')
    chapter, = (r for r in index['rounds'] if r['round_number'] == native['round'])
    artifact, = (a for a in bundle.many('replay_round') if a.relative_path == chapter['path'])
    raw = artifact.physical_path.read_bytes()
    if sha256(raw).hexdigest() != chapter['sha256']:
        raise ValueError('recaptured chapter differs from its index')
    payload = json.loads(gzip.decompress(raw))
    other = payload['round']
    if payload['match_id'] != expected_id or any(
        native[k] != other[k] for k in ('round', 'start_tick', 'end_tick')
    ):
        raise ValueError('recapture round identity differs')
    previous = (f for f in native['frames'] if f['tick'] <= tick)
    captured = (f for f in other['frames'] if f['tick'] <= tick)
    for left, right in zip(previous, captured, strict=True):
        if left['tick'] != right['tick'] or _frame_basis(left) != _frame_basis(right):
            raise ValueError('recaptured observer frame differs from the publication')
    if _projectile_links(native, tick) != _projectile_links(other, tick):
        raise ValueError('recaptured projectile affiliations differ from the publication')
    for key in ('utility_vision', 'sound_information'):
        if not isinstance(other.get(key), dict):
            raise ValueError(f'native capture channel absent: {key}')
        native[key] = other[key]
    return {
        'demo_sha256': demo_sha256, 'capture_manifest_sha256': sha256((directory / 'canonical/manifest.json').read_bytes()).hexdigest(),
        'round_sha256': chapter['sha256'], 'channels': ['utility_vision', 'sound_information'],
        'matching_observer_frames_through_tick': tick, 'projectile_launch_links_verified': True,
    }


def prepare(*, data_dir, demo_sha256, source_alias, number, tick, output, owner_alias=None, capture_bundle=None):
    if not re.fullmatch('[a-f0-9]{64}', demo_sha256):
        raise ValueError('expected demo SHA-256')
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_.-]{0,62}', source_alias):
        raise ValueError('an opaque local source alias is required')
    output = _temporary_output(output)
    with sqlite3.connect((data_dir / 'steam_imports.sqlite3').resolve().as_uri() + '?mode=ro', uri=True) as db:
        owners = db.execute(
            'SELECT DISTINCT match_id, steam_id FROM steam_imports WHERE checksum=?', (demo_sha256,),
        ).fetchall()
    matches = {str(mid) for mid, _ in owners}
    if len(matches) != 1:
        raise ValueError('expected one match linked to this personally imported demo')
    match_id = matches.pop()
    exports = (data_dir / 'exports').resolve()
    bundle = (exports / ('match_' + match_id)).resolve()
    if bundle.parent != exports:
        raise ValueError('invalid published match folder')
    manifest = load_match_manifest(bundle)
    if (manifest.get('match_id'), manifest.get('checksum'), manifest.get('validation_status')) != (
        match_id, demo_sha256, 'passed',
    ):
        raise ValueError('no matching validated publication')
    hashes = {}

    def verified(relative, artifact_type):
        rows = [r for r in manifest['artifacts'] if r['path'] == relative and r['artifact_type'] == artifact_type]
        file = (bundle / relative).resolve()
        if len(rows) != 1 or not file.is_relative_to(bundle) or not file.is_file():
            raise ValueError(f'publication lacks a unique declared {artifact_type}')
        raw = file.read_bytes()
        pin = sha256(raw).hexdigest()
        if (len(raw), pin) != (rows[0]['bytes'], rows[0]['sha256']):
            raise ValueError(f'publication integrity failed for {artifact_type}')
        hashes[relative] = pin
        return raw

    roster = json.loads(verified('canonical/core/participants.json', 'participants'))['players']
    aliases = {}
    for i, player in enumerate(sorted(roster, key=lambda p: p['player_id']), 1):
        for native_id in {player['player_id'], str(player['steam_id'])}:
            if native_id in aliases:
                raise ValueError('ambiguous participant in the published roster')
            aliases[native_id] = str(i)
    candidates = {aliases[str(sid)] for _, sid in owners if str(sid) in aliases}
    if owner_alias is not None:
        candidates = {local_id for local_id in candidates if 'M' + local_id == owner_alias}
    if len(candidates) != 1:
        raise ValueError('select one imported participant with --owner-alias M<number>')
    target = candidates.pop()
    index = json.loads(verified('canonical/presentation/replay/index.json', 'replay_index'))
    chapters = [r for r in index['rounds'] if r['round_number'] == number]
    if len(chapters) != 1 or index['match_id'] != match_id:
        raise ValueError('round missing from the published replay index')
    chapter = chapters[0]
    compressed = verified('canonical/' + chapter['path'], 'replay_round')
    if sha256(compressed).hexdigest() != chapter['sha256']:
        raise ValueError('replay chapter differs from its index')
    payload = json.loads(gzip.decompress(compressed))
    native = payload['round']
    if payload['match_id'] != match_id or native['round'] != number or not any(f['tick'] == tick for f in native['frames']):
        raise ValueError('expected an exact published frame of the requested match and round')
    signals = {}
    for relative, kind in (
        ('canonical/events/utility_events.jsonl', 'utility_events'),
        ('canonical/states/tactical/observed.jsonl.gz', 'tactical_observations'),
        (f'canonical/states/player_states/round_{number:03}.jsonl', 'player_states'),
    ):
        if (bundle / relative).exists() or any(r['path'] == relative for r in manifest['artifacts']):
            signals[relative] = verified(relative, kind)
    capture = (attach_local_capture(capture_bundle, demo_sha256, index['metadata'], native, roster, tick)
               if capture_bundle is not None else None)
    native = enrich_published_round(native, roster, signals)
    source = localize({'metadata': index['metadata'], 'rounds': [native]}, aliases, match_id, source_alias)
    source_bytes = canonical(source)
    source_pin = sha256(source_bytes).hexdigest()
    source_path = output / 'native-aliased.local.json'
    save(source_path, source_bytes)
    work = output / 'projection'
    work.mkdir()
    projection, ledger, receipt = project_source(source_path, source_pin, tick, work, target, source_alias, 'M' + target)
    context = build_player_evidence(
        projection, ledger['roster'], target_player_id=target, source_alias=source_alias, purpose='judgment',
        tick_rate=source['metadata']['tick_rate'], public_deaths_complete=receipt['public_deaths_complete'],
        map_reference=ledger['map_reference'],
    )
    individual = context['model_input']
    if not individual['target_life']['can_act']:
        raise ValueError('the player cannot make a decision at this cut')
    if any(row['recipient_id'] != individual['target_label']
           or not native['start_tick'] <= row['observation_tick'] <= row['availability_tick'] <= tick
           for row in individual['records']):
        raise ValueError('individual evidence outside the round, receiver or cut')
    packet = canonical(individual)
    save(output / 'model-input.json', packet)
    summary = {
        'source_alias': source_alias, 'round': number, 'tick': tick, 'demo_sha256': demo_sha256,
        'sources': hashes, 'source_sha256': source_pin, 'model_input_sha256': sha256(packet).hexdigest(),
        'model_input_schema': individual['schema_id'], 'records': len(individual['records']),
        'participant_ref': 'M' + target, 'future_invariance': receipt['future_invariance'],
        'exposure_status': receipt['exposure_status'], 'API_calls': receipt['API_calls'],
    }
    if capture is not None:
        summary['local_native_capture'] = capture
    save(output / 'receipt.json', canonical(summary))
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir', type=Path, default=ROOT / 'backend/data')
    parser.add_argument('--demo-sha256', required=True)
    parser.add_argument('--source-alias', required=True)
    parser.add_argument('--owner-alias', help='match-local M<number> when multiple importers share a match')
    parser.add_argument('--capture-bundle', type=Path, help='optional direct canonical TEMP recapture of this demo with native receiver channels')
    parser.add_argument('--round', dest='number', required=True, type=int)
    parser.add_argument('--tick', required=True, type=int)
    parser.add_argument('--output', type=Path, help='existing empty directory in TEMP; otherwise create one')
    args = vars(parser.parse_args())
    if args['output'] is None:
        args['output'] = Path(tempfile.mkdtemp(prefix='stratai-personal-coach-cut-'))
    print(f"Output: {args['output']}", flush=True)
    receipt = prepare(**args)
    print(f"Prepared {receipt['records']} dated records; no model calls.")


if __name__ == '__main__':
    main()
