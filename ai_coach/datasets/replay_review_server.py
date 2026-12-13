"""One pinned T0 on loopback, with exclusive durable original/receipt storage.

Not an application API, identity service, evaluation or corpus publisher. The
operator controls TEMP. Each process serves exactly one selected delivery.
"""
import argparse
import base64
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import re
import secrets
from socket import SHUT_RDWR
from threading import Timer
import time

from ai_coach.audits.source_metadata_dossier import _pairs, _invalid_constant
from ai_coach.datasets.replay_review_io import ReviewIO, ReviewStore
from ai_coach.datasets.replay_review_sessions import (
    _response, _retained_original, _root, _sha, _stage, seal_original,
)
from ai_coach.spatial.review.build_contextual_review_forms import _canonical
from ai_coach.support.anchors import require

MAX_BODY = 512 * 1024


class ReviewServer(HTTPServer):
    def __init__(self, root, *, synthetic=False, port=0):
        self.root = _root(root)
        self.io = ReviewIO()
        self.store = ReviewStore(self.root)
        self.state = _stage(self.root, 'T0', self.io)
        self.html = self.io.raw(self.root / 'T0/review.html',
            {'sha256': self.state['html_sha256']}, maximum=4*1024**2)
        self.script = self.io.raw(self.root / 'T0/save.js', maximum=64*1024)
        integrity = base64.b64encode(bytes.fromhex(_sha(self.script)))
        require(self.html.count(b'src="./save.js" integrity="sha256-' + integrity + b'"') == 1,
                'review save asset integrity differs')
        self.synthetic = synthetic
        self.started = time.monotonic()
        self.posts = self.request_bytes = self.seal_JSON_bytes = self.seal_presentation_bytes = 0
        self.prefix = '/r/' + secrets.token_urlsafe(24) + '/'
        super().__init__(('127.0.0.1', port), ReviewHandler)
        self.origin = f'http://127.0.0.1:{self.server_port}'
        self.url = self.origin + self.prefix
        self.timeout = 1
        self.request_timeout = 10

    def current_receipt(self):
        self.store.guard()
        current = _stage(self.root, 'T0', self.io)
        require(current == self.state, 'review state changed')
        original = self.root / 'coordinator/T0-original.json'
        receipt = self.root / 'coordinator/T0-receipt.json'
        require(original.exists() == receipt.exists(), 'partial review registration')
        if not receipt.exists():
            return None
        _, retained = _retained_original(self.root, current, self.io)
        return retained

    def receive(self, raw):
        record = json.loads(raw.decode('utf-8-sig'), object_pairs_hook=_pairs,
                            parse_constant=_invalid_constant)
        require(isinstance(record, dict), 'review response must be an object')
        _response(record, self.state, 'T0')
        receipt = self.current_receipt()
        if receipt:
            return (200, receipt) if (receipt['original_sha256'] == _sha(raw)
                and receipt['original_bytes'] == len(raw)) else (409, None)
        incoming = 'coordinator/incoming-' + secrets.token_hex(12) + '.json'
        self.store.write(incoming, raw)
        try:
            receipt = seal_original(self.root, self.root / incoming, synthetic=self.synthetic)
        except Exception as error:
            self.charge_seal(getattr(error, 'review_audit', {}))
            raise
        self.charge_seal(receipt)
        return 201, receipt

    def charge_seal(self, audit):
        self.seal_JSON_bytes += audit.get('JSON_bytes_read', 0)
        self.seal_presentation_bytes += audit.get('presentation_bytes_read', 0)

    def audit(self):
        return {**self.io.audit(), 'request_bytes': self.request_bytes, 'posts': self.posts,
            'seal_JSON_bytes_read': self.seal_JSON_bytes,
            'seal_presentation_bytes_read': self.seal_presentation_bytes,
            'T1_served': False}


class ReviewHandler(BaseHTTPRequestHandler):
    server_version = 'StratAI-local-review'
    sys_version = ''

    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def log_message(self, format, *args):
        pass  # No reviewer text, token or private filesystem paths in access logs.

    def handle(self):
        # A peer dripping headers/body must not reset a per-read timeout forever.
        def expire():
            try:
                self.connection.shutdown(SHUT_RDWR)
            except OSError:
                pass
        timer = Timer(self.server.request_timeout, expire)
        timer.daemon = True
        timer.start()
        try:
            super().handle()
        finally:
            timer.cancel()

    def reply(self, status, payload, content_type='application/json; charset=utf-8'):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(payload)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', "frame-ancestors 'none'")
        self.send_header('Connection', 'close')
        self.end_headers()
        self.wfile.write(payload)

    def allowed(self):
        server = self.server
        if time.monotonic() - server.started >= 1800:
            self.reply(410, b'{"error":"review_session_expired"}')
            return False
        # Opening the private link from another page is a legitimate top-level
        # navigation. Cross-site fetches/subresources and every cross-site POST
        # remain rejected; no CORS grant is emitted.
        navigation = (self.command == 'GET' and self.path == server.prefix
            and self.headers.get('Sec-Fetch-Mode') == 'navigate'
            and self.headers.get('Sec-Fetch-Dest') == 'document')
        if (self.headers.get_all('Host') != [server.origin.removeprefix('http://')]
                or (self.headers.get('Sec-Fetch-Site') not in (None, 'none', 'same-origin')
                    and not navigation)):
            self.reply(403, b'{"error":"review_origin_rejected"}')
            return False
        return True

    def do_GET(self):
        if not self.allowed():
            return
        server = self.server
        try:
            if self.path == server.prefix:
                self.reply(200, server.html, 'text/html; charset=utf-8')
            elif self.path == server.prefix + 'save.js':
                self.reply(200, server.script, 'text/javascript; charset=utf-8')
            elif self.path == server.prefix + 'receipt':
                self.reply(200, _canonical({'receipt': server.current_receipt()}))
            else:
                self.reply(404, b'{"error":"unknown_review_resource"}')
        except (ValueError, OSError, RecursionError):
            self.reply(409, b'{"error":"review_registration_inconsistent"}')

    def do_POST(self):
        if not self.allowed():
            return
        server = self.server
        if (self.path != server.prefix + 'original'
                or self.headers.get_all('Origin') != [server.origin]):
            self.reply(403, b'{"error":"review_origin_rejected"}')
            return
        lengths = self.headers.get_all('Content-Length') or []
        if (self.headers.get_all('Transfer-Encoding') or len(lengths) != 1
                or not re.fullmatch('[0-9]{1,7}', lengths[0])
                or self.headers.get_all('Content-Type') != ['application/json']):
            self.reply(400, b'{"error":"review_framing_rejected"}')
            return
        length = int(lengths[0])
        if not 0 < length <= MAX_BODY:
            self.reply(413, b'{"error":"review_body_limit"}')
            return
        if server.posts >= 16 or server.request_bytes + length > 8*1024**2:
            self.reply(429, b'{"error":"review_request_limit"}')
            return
        server.posts += 1
        try:
            chunks, remaining = [], length
            while remaining:
                chunk = self.rfile.read1(min(65536, remaining))
                server.request_bytes += len(chunk)
                require(bool(chunk), 'incomplete review request')
                chunks.append(chunk)
                remaining -= len(chunk)
            raw = b''.join(chunks)
            require(len(raw) == length, 'incomplete review request')
            status, receipt = server.receive(raw)
            self.reply(status, _canonical({'receipt': receipt}))
        except (ValueError, OSError, RecursionError):
            self.reply(409, b'{"error":"review_original_not_confirmed"}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--port', type=int, default=0)
    parser.add_argument('--synthetic', action='store_true')
    args = parser.parse_args()
    require(0 <= args.port <= 65535, 'invalid loopback port')
    with ReviewServer(args.root, synthetic=args.synthetic, port=args.port) as server:
        descriptor = {'url': server.url, 'delivery_id': server.state['delivery_id'],
            'stage': 'T0', 'expires_seconds': 1800, 'html_sha256': server.state['html_sha256'],
            'synthetic': args.synthetic}
        server.store.write('coordinator/serve-' + secrets.token_hex(8) + '.json', _canonical(descriptor))
        print(json.dumps(descriptor), flush=True)
        while time.monotonic() - server.started < 1800:
            server.handle_request()
        print(json.dumps(server.audit()), flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
