"""Real loopback HTTP with synthetic judgements, never human acceptance."""
from contextlib import contextmanager
from http.client import HTTPConnection
import json
import socket
import time
from threading import Thread

import pytest

from ai_coach.datasets.replay_review_server import ReviewServer, MAX_BODY
from ai_coach.tests.test_replay_review_sessions import prepared, original


@contextmanager
def serving(root):
    with ReviewServer(root, synthetic=True) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield server
        finally:
            server.shutdown()
            worker.join(timeout=5)


def request(server, method, path, body=None, **headers):
    connection = HTTPConnection('127.0.0.1', server.server_port, timeout=5)
    headers.setdefault('Origin', server.origin)
    headers.setdefault('Content-Type', 'application/json')
    connection.request(method, path, body=body, headers=headers)
    response = connection.getresponse()
    result = response.status, dict(response.getheaders()), response.read()
    connection.close()
    return result


def test_normal_save_needs_no_download_and_retry_keeps_exact_original(tmp_path):
    root, state, _, _ = prepared(tmp_path)
    raw = original(tmp_path, state).read_bytes()
    with serving(root) as server:
        status, headers, html = request(server, 'GET', server.prefix)
        assert status == 200 and html == (root / 'T0/review.html').read_bytes()
        assert headers['Cache-Control'] == 'no-store'
        assert request(server, 'GET', server.prefix + 'receipt')[0] == 200
        first = request(server, 'POST', server.prefix + 'original', raw)
        assert first[0] == 201
        receipt = json.loads(first[2])['receipt']
        assert receipt['response_kind'] == 'synthetic_control'
        assert (root / 'coordinator/T0-original.json').read_bytes() == raw
        retry = request(server, 'POST', server.prefix + 'original', raw)
        assert retry[0] == 200 and json.loads(retry[2])['receipt'] == receipt
        assert request(server, 'POST', server.prefix + 'original', raw+b' ')[0] == 409
        assert request(server, 'GET', server.prefix+'receipt')[0] == 200
    with serving(root) as restarted:
        assert request(restarted, 'POST', restarted.prefix+'original', raw)[0] == 200
    assert not (root / 'T1').exists()


@pytest.mark.parametrize('kind', ['origin', 'host', 'path', 'oversized', 'duplicate', 'array',
    'nonfinite', 'binding', 'transfer', 'length', 'content_type'])
def test_untrusted_requests_cannot_write_or_read_other_paths(tmp_path, kind):
    root, state, _, _ = prepared(tmp_path)
    raw = original(tmp_path, state).read_bytes()
    headers, path = {}, None
    if kind == 'origin': headers['Origin'] = 'https://foreign.invalid'
    if kind == 'host': headers['Host'] = 'foreign.invalid'
    if kind == 'path': path = '/coordinator/T0-state.json'
    if kind == 'oversized': raw = b' '* (MAX_BODY+1)
    if kind == 'duplicate': raw = raw.rstrip()[:-1] + b',"minutes":2}'
    if kind == 'array': raw = b'[]'
    if kind == 'nonfinite': raw = b'{"minutes":NaN}'
    if kind == 'binding': raw = raw.replace(state['delivery_id'].encode(), b'review-0000000000000000')
    if kind == 'transfer': headers['Transfer-Encoding'] = 'chunked'
    if kind == 'length': headers['Content-Length'] = '-1'
    if kind == 'content_type': headers['Content-Type'] = 'text/plain'
    with serving(root) as server:
        status, _, _ = request(server, 'POST', path or server.prefix+'original', raw, **headers)
        assert status >= 400
    assert not (root / 'coordinator/T0-original.json').exists()


@pytest.mark.parametrize('kind', ['original', 'receipt', 'html', 'partial'])
def test_receipt_is_revalidated_and_partial_or_changed_artifacts_fail_closed(tmp_path, kind):
    root, state, _, _ = prepared(tmp_path)
    raw = original(tmp_path, state).read_bytes()
    with serving(root) as server:
        assert request(server, 'POST', server.prefix+'original', raw)[0] == 201
        target = root / ('T0/review.html' if kind == 'html' else
            'coordinator/T0-original.json' if kind in ('original','partial') else 'coordinator/T0-receipt.json')
        if kind == 'partial':
            # Retain the synthetic file under a new test-only name; no cleanup.
            target.rename(target.with_name('retained-test-original.json'))
        else:
            target.write_bytes(b'{}')
        assert request(server, 'POST', server.prefix+'original', raw)[0] >= 400
        assert request(server, 'GET', server.prefix+'receipt')[0] >= 400


def test_mutated_save_script_cannot_be_served_under_an_old_HTML_pin(tmp_path):
    root, _, _, _ = prepared(tmp_path)
    (root / 'T0/save.js').write_bytes(b'changed')
    with pytest.raises(ValueError):
        ReviewServer(root, synthetic=True)


@pytest.mark.parametrize('headers', [
    'Content-Length: 2\r\nContent-Length: 2\r\n',
    'Content-Type: application/json\r\n',
])
def test_duplicate_or_absent_lengths_are_rejected_before_body_reads(tmp_path, headers):
    root, _, _, _ = prepared(tmp_path)
    with serving(root) as server:
        with socket.create_connection(('127.0.0.1', server.server_port), timeout=3) as connection:
            raw = (f'POST {server.prefix}original HTTP/1.1\r\nHost: 127.0.0.1:{server.server_port}\r\n'
                f'Origin: {server.origin}\r\nContent-Type: application/json\r\n{headers}\r\n').encode()
            connection.sendall(raw)
            assert b'400' in connection.recv(1024)
        assert server.request_bytes == 0


def test_slow_headers_release_the_single_local_receiver_at_its_absolute_deadline(tmp_path):
    root, _, _, _ = prepared(tmp_path)
    with serving(root) as server:
        server.request_timeout = 0.2
        with socket.create_connection(('127.0.0.1', server.server_port), timeout=2) as connection:
            connection.sendall(b'GET / HTTP/1.1\r\nHost: ')
            started = time.monotonic()
            assert connection.recv(1024) == b''
            assert time.monotonic() - started < 1.5
        assert request(server, 'GET', server.prefix)[0] == 200


def test_interrupted_body_charges_received_bytes_and_never_registers_partial_text(tmp_path):
    root, _, _, _ = prepared(tmp_path)
    with serving(root) as server:
        server.request_timeout = 0.2
        with socket.create_connection(('127.0.0.1', server.server_port), timeout=2) as connection:
            raw = (f'POST {server.prefix}original HTTP/1.1\r\nHost: 127.0.0.1:{server.server_port}\r\n'
                f'Origin: {server.origin}\r\nContent-Type: application/json\r\nContent-Length: 100\r\n\r\n').encode()
            connection.sendall(raw + b'{"partial":')
            assert connection.recv(1024) == b''
        # The server returns to its loop only after retaining the byte charge.
        assert request(server, 'GET', server.prefix)[0] == 200
        assert server.request_bytes == len(b'{"partial":')
    assert not (root / 'coordinator/T0-original.json').exists()


def test_expiry_and_POST_budget_fail_before_any_original_write(tmp_path):
    root, state, _, _ = prepared(tmp_path)
    raw = original(tmp_path, state).read_bytes()
    with serving(root) as server:
        server.posts = 16
        assert request(server, 'POST', server.prefix+'original', raw)[0] == 429
        server.started -= 1801
        assert request(server, 'GET', server.prefix)[0] == 410
    assert not (root / 'coordinator/T0-original.json').exists()


def test_private_link_opens_by_navigation_but_cross_site_fetch_or_POST_is_rejected(tmp_path):
    root, state, _, _ = prepared(tmp_path)
    raw = original(tmp_path, state).read_bytes()
    headers = {'Sec-Fetch-Site':'cross-site', 'Sec-Fetch-Mode':'navigate', 'Sec-Fetch-Dest':'document'}
    with serving(root) as server:
        assert request(server, 'GET', server.prefix, **headers)[0] == 200
        assert request(server, 'GET', server.prefix, **{'Sec-Fetch-Site':'cross-site'})[0] == 403
        assert request(server, 'POST', server.prefix+'original', raw, **headers)[0] == 403
        assert request(server, 'GET', server.prefix+'receipt', **headers)[0] == 403
