"""Pinned, bounded local match data. Loading data grants no execution authority."""
from collections import OrderedDict
from copy import deepcopy
import gzip
from hashlib import sha256
from io import BytesIO
import json
import math
from pathlib import Path
import re
import zlib

from ai_coach.interpretation.replay_coach_evidence import _identities
from ai_coach.interpretation.replay_player_match import INDEX_VERSION, check_archive
from ai_coach.interpretation.replay_player_overview import build_overview
from ai_coach.interpretation.replay_player_overview_transport import pack_overviews, restore_overviews
from ai_coach.interpretation.replay_player_transport import canonical, digest

MAX_COMPRESSED_BYTES = 64 * 1024**2
MAX_ARCHIVE_BYTES = 512 * 1024**2
MAX_MANIFEST_BYTES = 8 * 1024**2
MAX_INDEX_BYTES = 16 * 1024**2
COVERAGE = 'all round indexes; partial overviews, not complete original-record review'
REPORT_FIELDS = ('round', 'archive_path', 'archive_file_sha256', 'archive_sha256',
    'archive_bytes_gzip', 'archive_bytes_uncompressed', 'records', 'target_label', 'source_path', 'source_sha256')


def _sha(value):
    if not isinstance(value, str) or not re.fullmatch(r'[0-9a-f]{64}', value):
        raise ValueError('explicit SHA-256 data pin required')
    return value


def _round_map(rows):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 64:
        raise ValueError('one to sixty-four round records required')
    result = {}
    for row in rows:
        if not isinstance(row, dict) or type(row.get('round')) is not int or row['round'] <= 0:
            raise ValueError('positive integer round identity required')
        if row['round'] in result:
            raise ValueError('duplicate round identity')
        result[row['round']] = deepcopy(row)
    return result


class MatchStore:
    """Read an explicit data manifest, never model/budget/authorization fields.

    Relative paths are relative to the manifest. The default reader bounds file
    reads before allocation; an injected reader owns its I/O, with returned sizes
    still checked here. Cached objects stay mutable for existing consumers, so
    every hit revalidates the complete content against the approved logical pin.
    """

    def __init__(self, manifest_path, manifest_sha256, *, read=Path.read_bytes, cache_size=2):
        if type(cache_size) is not int or not 1 <= cache_size <= 64:
            raise ValueError('cache size must be between one and sixty-four')
        self.read = read
        self.manifest_path = Path(manifest_path).resolve()
        self.manifest_sha256 = _sha(manifest_sha256)
        self._cache_size = cache_size
        raw = self._read_object(self.manifest_path, self.manifest_sha256, MAX_MANIFEST_BYTES)
        try:
            self._source_alias = raw['source_alias']
            self._participant_ref = raw['participant_ref']
            if (not isinstance(self._source_alias, str) or not self._source_alias
                    or not isinstance(self._participant_ref, str)
                    or not re.fullmatch(r'M[1-9][0-9]{0,2}', self._participant_ref)):
                raise ValueError('local source and participant identities required')
            index_path = self._path(raw['index_path'])
            index_pin = _sha(raw['index_sha256'])
            self._index = self._read_object(index_path, index_pin, MAX_INDEX_BYTES)
            self._descriptors = _round_map(self._index['rounds'])
            self._reports = _round_map(raw['rounds'])
            self._round_numbers = tuple(self._descriptors)
            self._validate_index()
            if tuple(self._reports) != self._round_numbers:
                raise ValueError('manifest rounds must exactly match ordered identity index')
            for report in self._reports.values():
                self._validate_report(report)
            # Public views are independent: consumer mutation cannot redefine pins.
            self.index = deepcopy(self._index)
            self.descriptors = deepcopy(self._descriptors)
            self.reports = deepcopy(self._reports)
            self.source_alias = self._source_alias
            self.participant_ref = self._participant_ref
            self.round_numbers = self._round_numbers
            self.manifest = {'source_alias': self._source_alias, 'participant_ref': self._participant_ref,
                'index_path': str(index_path), 'index_sha256': index_pin,
                'rounds': [deepcopy(self._reports[n]) for n in self._round_numbers]}
        except (KeyError, TypeError) as error:
            raise ValueError('malformed explicit match data manifest or index') from error
        self.cache = OrderedDict()
        self._approved_overviews_sha256 = None

    def _path(self, value):
        if not isinstance(value, str) or not value:
            raise ValueError('explicit local data path required')
        path = Path(value)
        return path if path.is_absolute() else self.manifest_path.parent / path

    def _read_bytes(self, path, expected_sha256, limit):
        _sha(expected_sha256)
        if self.read is Path.read_bytes:
            with path.open('rb') as stream:
                raw = stream.read(limit + 1)
        else:
            raw = self.read(path)
        if not isinstance(raw, bytes) or len(raw) > limit:
            raise ValueError('local data exceeds bounded read size')
        if sha256(raw).hexdigest() != expected_sha256:
            raise ValueError('approved local data hash differs')
        return raw

    def _read_object(self, path, expected_sha256, limit):
        try:
            value = json.loads(self._read_bytes(path, expected_sha256, limit))
        except (UnicodeError, json.JSONDecodeError) as error:
            raise ValueError('invalid local JSON data') from error
        if not isinstance(value, dict):
            raise ValueError('local JSON object required')
        return value

    def _validate_index(self):
        index = self._index
        target = self._participant_ref[1:]
        rate = index.get('tick_rate')
        if (index.get('schema_id') != INDEX_VERSION or index.get('source_alias') != self._source_alias
                or index.get('participant_ref') != self._participant_ref
                or index.get('target_local_id') != target or index.get('identity_scope') != 'match_global'
                or type(rate) not in (int, float) or not math.isfinite(rate) or rate <= 0):
            raise ValueError('match identity index differs from manifest')
        previous_end = -1
        previous_number = 0
        for number, descriptor in self._descriptors.items():
            start, end = descriptor.get('start_tick'), descriptor.get('end_tick')
            if (type(start) is not int or type(end) is not int
                    or not previous_end < start <= end or number <= previous_number):
                raise ValueError('ordered non-overlapping round epochs required')
            people, labels, _ = _identities(descriptor['roster'])
            if (target not in people or labels[target] != descriptor.get('target_label')
                    or people[target]['team'] != descriptor.get('side')):
                raise ValueError('round role differs from match participant')
            previous_end, previous_number = end, number

    def _validate_report(self, report):
        if any(key not in report for key in REPORT_FIELDS):
            raise ValueError('complete pinned archive report required')
        for key in ('archive_file_sha256', 'archive_sha256', 'source_sha256'):
            _sha(report[key])
        for key, maximum in (('archive_bytes_gzip', MAX_COMPRESSED_BYTES),
                             ('archive_bytes_uncompressed', MAX_ARCHIVE_BYTES)):
            if type(report[key]) is not int or not 0 < report[key] <= maximum:
                raise ValueError('declared archive size exceeds bounded limits')
        if type(report['records']) is not int or report['records'] < 0:
            raise ValueError('nonnegative original-record count required')
        descriptor = self._descriptors[report['round']]
        if (report['target_label'] != descriptor['target_label']
                or report.get('side', descriptor['side']) != descriptor['side']):
            raise ValueError('archive report role differs from identity index')
        for key in ('archive_path', 'source_path'):
            report[key] = str(self._path(report[key]))

    def _admit_archive(self, number, archive):
        check_archive(archive)
        report = self._reports[number]
        packet = archive['context']['model_input']
        if (archive['archive_sha256'] != report['archive_sha256'] or archive['round'] != number
                or archive['participant_ref'] != self._participant_ref or archive['source_alias'] != self._source_alias
                or archive['source_sha256'] != report['source_sha256']
                or archive['descriptor'] != self._descriptors[number]
                or archive['target_label'] != report['target_label']
                or archive['cut_tick'] != archive['end_tick'] or packet['purpose'] != 'discovery'
                or packet['tick_rate'] != self._index['tick_rate'] or len(packet['records']) != report['records']):
            raise ValueError('archive differs from approved match data')
        return archive

    def load(self, number):
        if type(number) is not int or number not in self._reports:
            raise ValueError('round outside approved data manifest')
        if number in self.cache:
            archive = self._admit_archive(number, self.cache[number])
            self.cache.move_to_end(number)
            return archive
        report = self._reports[number]
        raw = self._read_bytes(Path(report['archive_path']), report['archive_file_sha256'],
                               report['archive_bytes_gzip'])
        if len(raw) != report['archive_bytes_gzip']:
            raise ValueError('compressed archive size differs from manifest')
        try:
            with gzip.GzipFile(fileobj=BytesIO(raw)) as stream:
                decoded = stream.read(report['archive_bytes_uncompressed'] + 1)
        except (OSError, EOFError, zlib.error) as error:
            raise ValueError('invalid gzip archive') from error
        if len(decoded) != report['archive_bytes_uncompressed']:
            raise ValueError('uncompressed archive size differs from manifest')
        try:
            archive = json.loads(decoded)
            if not isinstance(archive, dict):
                raise ValueError('archive JSON object required')
            self._admit_archive(number, archive)
        except (KeyError, TypeError, UnicodeError, json.JSONDecodeError) as error:
            raise ValueError('malformed pinned archive') from error
        self.cache[number] = archive
        while len(self.cache) > self._cache_size:
            self.cache.popitem(last=False)
        return archive

    def build_initial(self, on_round=None):
        """Build every round index, without claiming original-record review."""
        views = []
        for number in self._round_numbers:
            archive = self.load(number)
            view = build_overview(archive)
            views.append(view)
            if on_round is not None:
                on_round(number, archive, deepcopy(view))
        tables = pack_overviews(views)
        if canonical(restore_overviews(tables)) != canonical(views):
            raise ValueError('match overview roundtrip differs')
        self._approved_overviews_sha256 = digest(views)
        return {'source_alias': self._source_alias, 'participant_ref': self._participant_ref,
            'round_count': len(self._round_numbers), 'coverage': COVERAGE, 'overviews': tables}

    def assert_public_views(self):
        """Working copies cannot redefine approved facts consumed by the coordinator."""
        public = {name: getattr(self, name) for name in (
            'index', 'descriptors', 'reports', 'source_alias', 'participant_ref', 'round_numbers')}
        approved = {name: getattr(self, '_'+name) for name in public}
        # Canonical comparison also distinguishes JSON booleans from integers;
        # ordinary dict equality would accept True in place of round number 1.
        if type(self.round_numbers) is not tuple or canonical(public) != canonical(approved):
            raise ValueError('public match views differ from approved data')

    def verify_initial(self, payload):
        """Verify index facts against pinned originals, not a self-declared hash."""
        self.assert_public_views()
        if (not isinstance(payload, dict) or payload.get('source_alias') != self._source_alias
                or payload.get('participant_ref') != self._participant_ref
                or type(payload.get('round_count')) is not int
                or payload['round_count'] != len(self._round_numbers) or payload.get('coverage') != COVERAGE):
            raise ValueError('initial input identity or index-only coverage differs')
        views = restore_overviews(payload['overviews'])
        if tuple(v['round'] for v in views) != self._round_numbers:
            raise ValueError('all approved ordered round indexes required')
        if self._approved_overviews_sha256 is None:
            self.build_initial()
        if digest(views) != self._approved_overviews_sha256:
            raise ValueError('overview facts differ from approved original sources')
        return {'rounds': len(views), 'records': sum(v['record_count'] for v in views),
            'cells': sum(len(v['cells']) for v in views), 'payload_sha256': digest(payload)}
