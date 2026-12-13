"""Bounded filesystem inventory. No demo parsing, downloader import or network.

The report is local audit evidence, not a canonical/game/runtime data contract.
Only source bytes, sizes and exact byte duplicates are established.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import time

WORKSPACE = Path(__file__).resolve().parents[2]
CHUNK_BYTES = 1024 * 1024
PATH_KEYS = {'DEMOS_DIR': 'demos', 'ANALYZED_DIR': 'analyzed_demos'}


@dataclass(frozen=True)
class Limits:
    max_entries: int = 60
    max_bytes: int = 20 * 1024**3
    max_seconds: float = 1800

    def __post_init__(self):
        if type(self.max_entries) is not int or not 2 <= self.max_entries <= 60:
            raise ValueError('entry limit must be between 2 and 60')
        if type(self.max_bytes) is not int or not 0 <= self.max_bytes <= 20 * 1024**3:
            raise ValueError('byte limit exceeds authorized scope')
        if (type(self.max_seconds) not in (int, float) or not math.isfinite(self.max_seconds)
                or not 0 <= self.max_seconds <= 1800):
            raise ValueError('time limit exceeds authorized scope')


def _checked(path: Path) -> Path:
    if '..' in path.parts:
        raise ValueError('parent traversal rejected')
    path = path.absolute()
    for part in [*reversed(path.parents), path]:
        try:
            info = part.lstat()
        except FileNotFoundError:
            continue
        if (stat.S_ISLNK(info.st_mode)
                or getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
            raise ValueError('link/reparse point rejected')
    return path.resolve()


def _identity(info):
    # Windows path stat and descriptor stat can disagree on deprecated ctime.
    # birthtime is stable on both; Unix ctime still detects metadata changes.
    stamp = getattr(info, 'st_birthtime_ns', None) if os.name == 'nt' else info.st_ctime_ns
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, stamp


def _open_regular(path):
    path = _checked(path)
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode):
        raise ValueError('not a regular file')
    flags = os.O_RDONLY | getattr(os, 'O_BINARY', 0) | getattr(os, 'O_NOFOLLOW', 0)
    fd = os.open(path, flags)
    try:
        if _identity(os.fstat(fd)) != _identity(before):
            raise ValueError('source changed before read')
        return os.fdopen(fd, 'rb', buffering=0), before
    except BaseException:
        os.close(fd)
        raise


def _path_settings(root, environ):
    """Read only two literal path settings; never import dotenv/the downloader."""
    values = {}
    env_path = root / '.env'
    try:
        env_path.lstat()
    except FileNotFoundError:
        pass
    else:
        stream, before = _open_regular(env_path)
        with stream:
            if before.st_size > 65536:
                raise ValueError('path configuration exceeds size limit')
            for raw in stream:
                match = re.match(rb'\s*(?:export\s+)?(DEMOS_DIR|ANALYZED_DIR)\s*=(.*)', raw)
                if not match:
                    continue
                key = match[1].decode('ascii')
                try:
                    value = match[2].decode('utf-8').strip()
                except UnicodeDecodeError:
                    raise ValueError('invalid path setting encoding') from None
                if value.startswith(('"', "'")):
                    end = value.find(value[0], 1)
                    if end < 0 or (value[end + 1:].strip() and not value[end + 1:].strip().startswith('#')):
                        raise ValueError('invalid quoted path setting')
                    value = value[1:end]
                else:
                    value = re.split(r'\s+#', value, maxsplit=1)[0].strip()
                values[key] = (value, 'path_file')
            if _identity(os.fstat(stream.fileno())) != _identity(before):
                raise ValueError('path configuration changed during read')
    for key, default in PATH_KEYS.items():
        if key in environ:
            values[key] = (environ[key], 'environment')
        else:
            values.setdefault(key, (default, 'default'))
    return values


def _output_directory(output, workspace, source):
    workspace = _checked(Path(workspace))
    output = _checked(Path(output))
    allowed = workspace / 'outputs'
    if output == allowed or not output.is_relative_to(allowed) or output.is_relative_to(source):
        raise ValueError('output must be a dedicated workspace outputs directory outside sources')
    if not output.parent.is_dir():
        raise ValueError('output parent must already exist')
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        raise ValueError('output must be empty; no overwrites')
    return output


def run_inventory(source_root, output, *, workspace=WORKSPACE, environ=None, limits=Limits()):
    started = time.monotonic()
    source = _checked(Path(source_root))
    if not source.is_dir():
        raise ValueError('source root must be a directory')
    output = _output_directory(output, workspace, source)  # before any configuration read
    if environ is None:
        environ = {key: os.environ[key] for key in PATH_KEYS if key in os.environ}
    report = {
        'report_format': 'stratai.local_source_inventory@1', 'source_root': str(source),
        'limits': asdict(limits), 'directories': [], 'entries': [], 'duplicate_groups': [],
        'examined_entries': 0, 'bytes_read': 0, 'stop_reasons': [],
        'selection': 'Nonrecursive filesystem-order prefix per directory, sorted after capture; half quota per population; not random or a census.',
        'claims': {'match_identity': 'not_checked', 'map_elo_patch': 'not_checked',
                   'bundle_validity': 'not_checked', 'training_allowed': False,
                   'product_supported': False},
    }

    def stop(reason):
        if reason not in report['stop_reasons']:
            report['stop_reasons'].append(reason)

    def expired():
        if time.monotonic() - started >= limits.max_seconds:
            stop('time_limit')
            return True
        return False

    def hash_file(path, row):
        if expired():
            row['hash_status'] = 'time_limit'
            return
        checked = _checked(path)
        before = checked.lstat()
        if not stat.S_ISREG(before.st_mode):
            raise ValueError('not a regular file')
        row['bytes'] = before.st_size
        row['mtime_ns'] = before.st_mtime_ns
        if not before.st_size:
            row['hash_status'] = 'empty'
            return
        if before.st_size > limits.max_bytes - report['bytes_read']:
            row['hash_status'] = 'byte_budget'
            stop('byte_budget')
            return
        stream, opened = _open_regular(checked)
        digest = hashlib.sha256()
        remaining = opened.st_size
        with stream:
            if _identity(opened) != _identity(before):
                raise ValueError('source changed before hash')
            while remaining:
                if expired():
                    row['hash_status'] = 'time_limit'
                    return
                chunk = stream.read(min(CHUNK_BYTES, remaining))
                if not chunk:
                    raise ValueError('source shortened during read')
                remaining -= len(chunk)
                report['bytes_read'] += len(chunk)
                digest.update(chunk)
            if (_identity(opened) != _identity(os.fstat(stream.fileno()))
                    or _identity(opened) != _identity(_checked(path).lstat())):
                raise ValueError('source changed during read')
        row.update(sha256=digest.hexdigest(), hash_status='complete')

    try:
        settings = _path_settings(source, environ)
    except (OSError, ValueError):
        settings = {}
        stop('configuration_rejected')
    populations = [('demos', 'DEMOS_DIR', limits.max_entries // 2),
                   ('bundles', 'ANALYZED_DIR', limits.max_entries - limits.max_entries // 2)]
    for population, key, quota in populations:
        directory = {'population': population, 'quota': quota, 'examined': 0,
                     'scan_complete': False, 'status': 'rejected', 'path': None}
        report['directories'].append(directory)
        if expired():
            directory['status'] = 'time_limit'
            continue
        try:
            value, origin = settings[key]
            directory['setting_source'] = origin
            if not value or any(c in value for c in ('$','%','`','\x00','\n','\r')):
                raise ValueError('nonliteral or empty path setting')
            candidate = source / value
            # Reject absolute/UNC/other-drive escapes before lstat/resolve;
            # even a metadata probe of a UNC path can cause network access.
            if ('..' in candidate.parts or candidate == source
                    or not candidate.is_relative_to(source)):
                raise ValueError('source directory outside root')
            folder = _checked(candidate)
            if folder == source or not folder.is_relative_to(source):
                raise ValueError('source directory outside root')
            directory['path'] = str(folder)
            if not folder.is_dir():
                directory['status'] = 'missing'
                stop('directory_missing')
                continue
            if folder == output or output.is_relative_to(folder):
                raise ValueError('output overlaps source directory')
            captured = []
            with os.scandir(folder) as listing:
                for entry in listing:
                    if expired():
                        break
                    captured.append(Path(entry.path))
                    directory['examined'] += 1
                    report['examined_entries'] += 1
                    if len(captured) == quota:
                        stop('entry_limit')
                        break
                else:
                    directory['scan_complete'] = True
            directory['status'] = 'examined'
            for path in sorted(captured, key=lambda p: p.name):
                row = {'alias': f'F{len(report["entries"]) + 1:03d}', 'population': population,
                       'relative_path': path.relative_to(source).as_posix(), 'kind': 'excluded',
                       'bytes': None, 'sha256': None, 'hash_status': 'excluded'}
                report['entries'].append(row)
                try:
                    if expired():
                        row['hash_status'] = 'time_limit'
                        continue
                    checked = _checked(path)
                    if path.name.startswith('.') or path.name.endswith('.part'):
                        row['reason'] = 'hidden_cache_or_partial'
                        continue
                    if population == 'demos' and checked.is_file():
                        if path.name.lower().endswith('.dem'):
                            row['kind'] = 'demo'
                        elif path.name.lower().endswith(('.dem.gz', '.dem.zst', '.dem.bz2', '.dem.zip')):
                            row['kind'] = 'compressed_transport'
                        else:
                            row['reason'] = 'not_a_demo_source'
                            continue
                    elif population == 'bundles' and checked.is_dir():
                        row['kind'] = 'bundle_manifest'
                        checked = _checked(path / 'manifest.json')
                        row['relative_path'] = checked.relative_to(source).as_posix()
                    else:
                        row['reason'] = 'directory_not_traversed_or_nonregular_entry'
                        continue
                    hash_file(checked, row)
                except (OSError, ValueError):
                    row.update(sha256=None, hash_status='rejected', reason='source_unreadable_link_or_changed')
                    stop('source_rejected')
        except (KeyError, OSError, ValueError):
            directory['status'] = 'rejected'
            stop('directory_rejected')

    groups = {}
    for row in report['entries']:
        if row['hash_status'] == 'complete':
            groups.setdefault((row['kind'], row['bytes'], row['sha256']), []).append(row['alias'])
    report['duplicate_groups'] = [
        {'kind': kind, 'bytes': size, 'sha256': digest, 'aliases': aliases}
        for (kind, size, digest), aliases in groups.items() if len(aliases) > 1
    ]
    report['status'] = 'partial' if report['stop_reasons'] else 'complete_for_examined_population'
    report['seconds'] = round(time.monotonic() - started, 6)
    # Recheck destination after reads. Exclusive creation prevents overwrites.
    _output_directory(output, workspace, source)
    output.mkdir(exist_ok=True)
    _checked(output)
    target = output / 'inventory.json'
    with target.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--max-entries', type=int, default=60)
    parser.add_argument('--max-bytes', type=int, default=20 * 1024**3)
    parser.add_argument('--max-seconds', type=float, default=1800)
    args = parser.parse_args()
    try:
        result = run_inventory(args.source_root, args.output,
                               limits=Limits(args.max_entries, args.max_bytes, args.max_seconds))
    except (OSError, ValueError) as error:
        parser.exit(2, f'inventory rejected: {type(error).__name__}; check paths and dedicated output\n')
    print(json.dumps({k: result[k] for k in ('status', 'examined_entries', 'bytes_read', 'stop_reasons', 'seconds')}))


if __name__ == '__main__':
    main()
