// DOM simulation for the portable transport. Browser verification is recorded separately.
import assert from 'node:assert/strict';
import { createHash, webcrypto } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { createContext, Script } from 'node:vm';
import test from 'node:test';

const template = readFileSync(new URL('../ai_coach/datasets/templates/replay_review.html', import.meta.url), 'utf8');
const responseBody = template.split('\n').find(line => line.startsWith('function responseBody()'));
const transport = readFileSync(new URL('../ai_coach/datasets/templates/replay_review_portable.js', import.meta.url), 'utf8');
const compiled = new Script(responseBody + '\n' + transport.replace('void restorePortableResponse();', 'globalThis.ready = restorePortableResponse();'));
const hash = text => createHash('sha256').update(text).digest('hex');
const packet = { delivery_id: 'review-synthetic', stage: 'T0', evidence_id: '0'.repeat(64) };

async function open(record = null, binding = packet, crypto = webcrypto) {
  const nodes = new Map(), downloads = [], blobs = [];
  const byId = id => {
    if (!nodes.has(id)) nodes.set(id, { value: '', textContent: '', valid: true, listeners: {},
      addEventListener(type, fn) { this.listeners[type] = fn; }, reportValidity() { return this.valid; } });
    return nodes.get(id);
  };
  byId('portable-response').textContent = JSON.stringify(record);
  const document = { documentElement: { cloneNode() {
    const state = { textContent: '' };
    return { querySelector(selector) { assert.equal(selector, '#portable-response'); return state; },
      get outerHTML() { return '<html><script type="application/json" id="portable-response">' + state.textContent + '</script></html>'; } };
  } } };
  const context = createContext({ document, packet: binding, byId, crypto, Blob, TextEncoder,
    node: () => ({ click() { downloads.push(this.download); } }),
    URL: { createObjectURL(blob) { blobs.push(blob); return 'blob:synthetic'; }, revokeObjectURL() {} },
    setTimeout(fn) { fn(); }, fetch() { throw new Error('Network forbidden in offline review'); } });
  compiled.runInContext(context);
  await context.ready;
  const submit = () => byId('review-form').listeners.submit({ preventDefault() {}, target: byId('review-form') });
  function fill() {
    for (const id of ['interpretation', 'alternatives', 'evidence-input', 'limits'])
      byId(id).value = 'CONTROL SINTÉTICO </script><img src=x onerror=alert(1)> á';
    byId('minutes').value = '1.5'; byId('exposure').value = 'unknown';
  }
  return { byId, submit, fill, downloads, blobs };
}

async function savedRecord(result) {
  const html = await result.blobs.at(-1).text();
  assert.ok(!html.includes('</script><img'), 'human text cannot close its inert JSON element');
  return JSON.parse(html.split('id="portable-response">')[1].split('</script>')[0]);
}

test('portable: validates before downloading; saves HTML and restores exact original', async () => {
  const first = await open();
  assert.equal(first.byId('save').disabled, false);
  first.byId('review-form').valid = false; await first.submit();
  assert.equal(first.downloads.length, 0);
  first.byId('review-form').valid = true; await first.submit();
  assert.equal(first.downloads.length, 0);
  first.fill(); await first.submit();
  assert.deepEqual(first.downloads, ['review-synthetic-T0-lectura.html']);
  assert.match(first.byId('receipt').textContent, /no confirma recepción/);
  const record = await savedRecord(first);
  assert.equal(hash(record.response), record.sha256);
  const reopened = await open(record);
  assert.match(reopened.byId('status').textContent, /recuperada/);
  assert.equal(reopened.byId('interpretation').value, first.byId('interpretation').value);
  await reopened.submit();
  assert.deepEqual(await savedRecord(reopened), record, 'unchanged saved copy preserves authored bytes/date');
  reopened.byId('interpretation').value += ' segunda versión';
  await reopened.submit();
  assert.notEqual((await savedRecord(reopened)).sha256, record.sha256);
});

test('portable: corrupt hash or other delivery cannot be restored or silently replaced', async () => {
  const first = await open(); first.fill(); await first.submit();
  const record = await savedRecord(first);
  for (const [candidate, binding] of [
    [{ ...record, sha256: 'a'.repeat(64) }, packet],
    [record, { ...packet, evidence_id: '1'.repeat(64) }],
    [record, { ...packet, delivery_id: 'review-other' }],
  ]) {
    const result = await open(candidate, binding);
    assert.match(result.byId('status').textContent, /No se pudo verificar/);
    result.fill(); await result.submit();
    assert.equal(result.downloads.length, 0);
  }
});

test('portable: T1 retains prior original binding', async () => {
  const binding = { ...packet, stage: 'T1', previous: { sha256: 'b'.repeat(64) } };
  const result = await open(null, binding); result.fill(); await result.submit();
  const record = await savedRecord(result);
  assert.equal(JSON.parse(record.response).prior_original_sha256, binding.previous.sha256);
  const reopened = await open(record, binding);
  assert.equal(reopened.byId('save').disabled, false);
});

test('portable: hashing failure keeps editable form and never claims reception', async () => {
  const unavailable = await open(null, packet, null); unavailable.fill(); await unavailable.submit();
  assert.equal(unavailable.downloads.length, 0);
  assert.equal(unavailable.byId('save').disabled, false);
  assert.match(unavailable.byId('status').textContent, /No se preparó/);
});

test('portable: full DOM serializes and reopens HTML, including hostile Unicode text', async () => {
  const { JSDOM, VirtualConsole } = createRequire(new URL('../frontend/package.json', import.meta.url))('jsdom');
  const syntheticPacket = { ...packet, radar: 'data:image/webp;base64,', previous: null, map_review: null,
    evidence: { perception: 'calculated_not_actual_perception', samples: [{ seconds: 0, facts: [
      { id: 'S0:0', key: 'own_player', subject: 'P01', value: { x: 0, y: 0, alive: true }, seconds_in_window: 0, status: 'observed' },
    ], events: [] }], events: [] } };
  const html = template.split('let pendingOriginal=null,sealed=false;')[0]
    .replace('__REVIEW_PACKET__', JSON.stringify(syntheticPacket))
    .replace(/<script src="\.\/save.js"[^>]*><\/script>/, '<script type="application/json" id="portable-response">null</script>')
    + responseBody + '\n' + transport + '\nshow();</script></body></html>';
  async function load(text) {
    const blobs = [], errors = [], downloads = [];
    let submit;
    const virtualConsole = new VirtualConsole();
    virtualConsole.on('jsdomError', error => errors.push(error.message));
    const dom = new JSDOM(text, { runScripts: 'dangerously', virtualConsole, beforeParse(window) {
      Object.defineProperty(window, 'crypto', { value: webcrypto });
      window.TextEncoder = TextEncoder; window.Blob = Blob;
      window.URL.createObjectURL = blob => { blobs.push(blob); return 'blob:synthetic'; };
      window.URL.revokeObjectURL = () => {};
      window.HTMLAnchorElement.prototype.click = function () { downloads.push(this.download); };
      window.fetch = () => { throw new Error('No network allowed'); };
      const add = window.EventTarget.prototype.addEventListener;
      window.EventTarget.prototype.addEventListener = function (type, callback, ...args) {
        if (this.id === 'review-form' && type === 'submit') submit = callback;
        return add.call(this, type, callback, ...args);
      };
    } });
    // Await the actual initialization callback, not a fixed delay.
    await dom.window.eval('restorePortableResponse()');
    assert.deepEqual(errors, []);
    return { dom, blobs, downloads, errors, submit, doc: dom.window.document };
  }
  const first = await load(html);
  try {
    assert.ok(first.doc.querySelector('#map svg'), 'the existing map actually builds in a DOM');
    const hostile = 'Lectura sintética: á 😀 </script><img src=x onerror="throw new Error(123)">';
    for (const id of ['interpretation', 'alternatives', 'evidence-input', 'limits']) first.doc.getElementById(id).value = hostile;
    first.doc.getElementById('exposure').value = 'unknown'; first.doc.getElementById('minutes').value = '2';
    // Obtain completion of the real async submit listener without invoking a browser download.
    const form = first.doc.getElementById('review-form');
    await first.submit({ preventDefault() {}, target: form });
    assert.equal(first.downloads.length, 1);
    const saved = await first.blobs[0].text();
    assert.ok(saved.startsWith('<!doctype html>'));
    const reopened = await load(saved);
    try {
      assert.equal(reopened.doc.getElementById('interpretation').value, hostile);
      assert.match(reopened.doc.getElementById('status').textContent, /recuperada/);
      assert.equal(reopened.doc.querySelectorAll('img').length, 0, 'response text creates no image element');
      assert.ok(reopened.doc.querySelector('#map svg'));
      const record = JSON.parse(reopened.doc.getElementById('portable-response').textContent);
      assert.equal(hash(record.response), record.sha256);
      assert.deepEqual(JSON.parse(reopened.doc.getElementById('review-packet').textContent), syntheticPacket);
    } finally { reopened.dom.window.close(); }
  } finally { first.dom.window.close(); }
});
