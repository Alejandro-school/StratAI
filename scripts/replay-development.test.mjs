import assert from 'node:assert/strict';
import { test } from 'node:test';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { compactView, nativeSampleTicks, rawPrefix, requireEmptyTemporaryDirectory, readPinnedJSON, materialize, assertOutputIdentity, requireWriteAndReadBudget } from './replay-development.mjs';

test('native sampling retains boundaries, including a shorter final interval', () => {
  assert.deepEqual(nativeSampleTicks([0, 4, 64, 100, 128, 132].map(tick => ({ tick })), 64), [0, 64, 128, 132]);
  assert.deepEqual(nativeSampleTicks([{tick: 7}], 64), [7]);
  assert.deepEqual(nativeSampleTicks([0, 64, 128, 192, 256, 260].map(tick => ({tick})), 128), [0, 128, 256, 260]);
  for (const frames of [[], [{tick: 1}, {tick: 1}], [{tick: 2}, {tick: 1}]]) {
    assert.throws(() => nativeSampleTicks(frames, 64));
  }
  assert.throws(() => nativeSampleTicks([{tick: 1}], 0));
  assert.throws(() => nativeSampleTicks([{tick: 0}, {tick: 64}], 64, 1));
});

test('writes reserve all subsequent packet reads within the same quota', () => {
  const limit = 2048 * 1024 ** 2;
  requireWriteAndReadBudget(1, {bytes: limit - 4, reservedReaderBytes: 2});
  assert.throws(() => requireWriteAndReadBudget(2, {bytes: limit - 4, reservedReaderBytes: 2}));
  assert.throws(() => requireWriteAndReadBudget(64 * 1024 ** 2 + 1, {bytes: 0, reservedReaderBytes: 0}));
  assert.throws(() => requireWriteAndReadBudget(100, {bytes: limit - 250, reservedReaderBytes: 100}));
});

test('reads cooperate with deadline and preserve partial byte accounting', async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'stratai-b4a-node-budget-'));
  const source = path.join(root, 'source.json');
  await fs.writeFile(source, '{}', {flag: 'wx'});
  const budget = {bytes: 0, deadline: 0};
  await assert.rejects(readPinnedJSON(source, '0'.repeat(64), 10, budget), /deadline/);
  assert.equal(budget.bytes, 2);
  const exhausted = {bytes: 2048 * 1024 ** 2, deadline: Infinity};
  await assert.rejects(readPinnedJSON(source, '0'.repeat(64), 10, exhausted), /budget/);
  assert.equal(exhausted.bytes, 2048 * 1024 ** 2);
  const identity = await fs.lstat(root);
  await assertOutputIdentity(root, identity);
  await assert.rejects(assertOutputIdentity(root, {...identity, ino: -1}), /identity/);
  const redirected = path.join(root, 'redirected');
  await fs.symlink(root, redirected, process.platform === 'win32' ? 'junction' : 'dir');
  await assert.rejects(assertOutputIdentity(redirected, identity), /link|redirected/);
});

test('compact view keeps dated facets but never repeated history or oracle extras', () => {
  const view = {schema_id: 'test', frame: {players: []}, frames: ['large history'], information: {}, utility_information: {}, sound_information: {}, future_winner: 'CT'};
  const compact = compactView(view);
  assert.equal(compact.frame, view.frame);
  assert.deepEqual(compact.sound_information, {});
  assert.equal('frames' in compact, false);
  assert.equal('future_winner' in compact, false);
});

test('future removal starts from raw frames/events before normalization', () => {
  const raw = {round: 1, winner: 'CT', end_tick: 999, frames: [{tick: 1}, {tick: 3}], events: [{tick: 1}, {tick: 2, availability_tick: 3}], combat_shots: [{tick: 3}]};
  const prefix = rawPrefix(raw, 2);
  assert.deepEqual(prefix.frames, [{tick: 1}]);
  assert.deepEqual(prefix.events, [{tick: 1}]);
  assert.deepEqual(prefix.combat_shots, []);
  assert.equal(prefix.end_tick, 2);
  assert.equal('winner' in prefix, false);
  assert.equal(raw.frames.length, 2);
});

test('output guards and input pins fail before materialization', async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'stratai-b4a-node-test-'));
  await requireEmptyTemporaryDirectory(root);
  await assert.rejects(requireEmptyTemporaryDirectory(os.tmpdir()));
  await assert.rejects(requireEmptyTemporaryDirectory(process.cwd()));
  await fs.writeFile(path.join(root, 'occupied'), 'x', {flag: 'wx'});
  await assert.rejects(requireEmptyTemporaryDirectory(root));
  const source = path.join(root, 'source.json');
  await fs.writeFile(source, '{}', {flag: 'wx'});
  await assert.rejects(readPinnedJSON(source, '0'.repeat(64), 10));
  await assert.rejects(readPinnedJSON(source, '0'.repeat(64), 1));
  const pin = createHash('sha256').update('{}').digest('hex');
  assert.deepEqual(await readPinnedJSON(source, pin, 2), {data: {}, bytes: 2});
  await assert.rejects(materialize({source: 'NONEXISTENT_INPUT', output: root, demoHash: '0'.repeat(64)}), /occupied/);
  const link = path.join(root, 'link');
  await fs.symlink(root, link, process.platform === 'win32' ? 'junction' : 'dir');
  await assert.rejects(requireEmptyTemporaryDirectory(link));
  // Retained intentionally; project policy prohibits automatic TEMP cleanup.
});
