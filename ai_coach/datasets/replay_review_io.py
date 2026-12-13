"""Bounded reads and identity guards for the private local review workspace."""
from functools import wraps
import hashlib
import os
import re
import time

from ai_coach.audits.local_source_inventory import _checked, _identity, _open_regular
from ai_coach.audits.source_metadata_dossier import MetadataReader, Limits
from ai_coach.spatial.review.build_contextual_review_forms import _write_new
from ai_coach.support.anchors import require

LIMIT = 8 * 1024**2


class ReviewIO:
    def __init__(self):
        self.reader = MetadataReader(Limits(max_bytes=LIMIT))
        self.presentation_bytes_read = 0

    def audit(self):
        return {'JSON_bytes_read': self.reader.bytes_read,
            'presentation_bytes_read': self.presentation_bytes_read,
            'elapsed_seconds': round(time.monotonic() - self.reader.started, 6)}

    def load(self, path, expected=None):
        require(expected is None or re.fullmatch('[a-f0-9]{64}', expected), 'invalid review source hash')
        self.reader.limits = Limits(max_bytes=LIMIT - self.presentation_bytes_read)
        ref, value = self.reader.read(path, expected)
        require(ref['read_status'] == 'read', 'review source rejected: ' + ref['read_status'])
        return value, ref

    def raw(self, path, ref=None, maximum=2 * 1024**2):
        path = _checked(path)
        before = path.lstat()
        require(before.st_size <= maximum and before.st_size <= LIMIT
            - self.reader.bytes_read - self.presentation_bytes_read, 'review byte limit exceeded')
        stream, opened = _open_regular(path)
        with stream:
            require(_identity(before) == _identity(opened), 'review source changed before read')
            chunks, remaining = [], before.st_size
            while remaining:
                require(not self.reader.expired(), 'review deadline exceeded')
                chunk = stream.read(min(65536, remaining))
                if path.suffix == '.json':
                    self.reader.bytes_read += len(chunk)
                else:
                    self.presentation_bytes_read += len(chunk)
                require(bool(chunk), 'short review read')
                chunks.append(chunk)
                remaining -= len(chunk)
            require(_identity(opened) == _identity(os.fstat(stream.fileno())), 'review source changed while open')
        raw = b''.join(chunks)
        require(not self.reader.expired() and _identity(before) == _identity(_checked(path).lstat())
            and (ref is None or hashlib.sha256(raw).hexdigest() == ref['sha256']), 'review source changed during read')
        return raw


def audited(operation):
    @wraps(operation)
    def run(*args, **kwargs):
        io = ReviewIO()
        try:
            return operation(*args, io=io, **kwargs)
        except Exception as error:
            error.review_audit = io.audit()
            raise
    return run


def _directory_id(path):
    info = _checked(path).lstat()
    # Directory mtime/size change when we legitimately create an artifact.
    return info.st_dev, info.st_ino, getattr(info, 'st_birthtime_ns', None)


class ReviewStore:
    def __init__(self, root):
        self.root = root
        self.identities = {root: _directory_id(root)}
        for name in ('coordinator', 'T0', 'T1'):
            path = root / name
            if path.exists():
                self.identities[path] = _directory_id(path)

    def guard(self):
        for path, expected in self.identities.items():
            require(_directory_id(path) == expected, 'review destination identity changed')

    def mkdir(self, name):
        self.guard()
        path = self.root / name
        require(path.parent == self.root, 'review directory differs')
        path.mkdir()
        self.identities[path] = _directory_id(path)
        self.guard()

    def write(self, name, payload):
        self.guard()
        path = self.root / name
        require('..' not in path.parts and path.parent in self.identities, 'review write parent differs')
        _write_new(path, payload)
        self.guard()
