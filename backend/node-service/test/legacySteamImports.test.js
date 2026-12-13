const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs/promises');
const os = require('node:os');
const path = require('node:path');
const test = require('node:test');
const { encodeSteamSharecode } = require('../services/steamSharecode');
const { findLegacySteamImports, findArchivedSteamImports, matchesArchivedRoster } = require('../services/legacySteamImports');

const owner = '76561197960265729';
const other = '76561197960265730';
function makeAlias(token, matchId = 1234567890123456789n) {
  const code = encodeSteamSharecode({ matchId: String(matchId), outcomeId: '1234567890123456790', token });
  return code.slice(5).replaceAll('-', '');
}

const alias = makeAlias(123);
const sharecode = 'CSGO-' + alias.match(/.{5}/g).join('-');
const decimal = '1234567890123456789';
const date = '2026-07-14T20:01:02.000Z';
const map = 'de_nuke';
const sha = data => crypto.createHash('sha256').update(data).digest('hex');
const defaultRows = [{ match_id: decimal, map_name: map, date }, { match_id: alias, map_name: map, date: '' }];

function demo(server, fakeServerInOtherField = false) {
  const field = (tag, text) => Buffer.concat([Buffer.from([tag, Buffer.byteLength(text)]), Buffer.from(text)]);
  const valve = 'Valve Counter-Strike 2 spain Server (srcds123-mad1.111.111)';
  const hdr = Buffer.concat([field(10, 'PBDEMS2\0'), field(26, server ?? valve), field(34, fakeServerInOtherField ? valve : 'SourceTV Demo'), field(42, map)]);
  return Buffer.concat([Buffer.from('PBDEMS2\0'), Buffer.alloc(8), Buffer.from([1, 255, 255, 255, 255, 15, hdr.length]), hdr]);
}

async function fixture(t, options = {}) {
  const dataRoot = options.dataRoot || await fs.mkdtemp(path.join(os.tmpdir(), 'stratai-legacy-import-'));
  if (!options.dataRoot) t.after(() => fs.rm(dataRoot, { recursive: true, force: true }));
  const id = options.alias || alias;
  async function write(relative, data) {
    const file = path.join(dataRoot, relative);
    await fs.mkdir(path.dirname(file), { recursive: true });
    await fs.writeFile(file, data);
  }
  const bytes = demo(options.server, options.fakeServerInOtherField);
  await write('demos/match_' + id + '.dem', bytes);
  const checksum = sha(bytes);
  const bundle = 'exports/match_' + id + '/';
  const artifacts = [];
  async function artifact(type, fields) {
    const relative = 'canonical/core/' + type + '.json';
    const schema = 'stratai.' + type + '@1';
    const payload = JSON.stringify({ schema_id: schema, match_id: id, ...fields });
    await write(bundle + relative, payload);
    artifacts.push({ path: relative, schema_id: schema, bytes: Buffer.byteLength(payload), sha256: sha(payload) });
  }
  const players = options.players || [options.rosterOwner || owner];
  await artifact('participants', { players: players.map(steam_id => ({ steam_id, player_id: 'steam:' + steam_id })) });
  await artifact('match', { map_name: map });
  await artifact('match_metadata', { source: { source: options.source || 'demo', checksum_sha256: checksum } });
  await write(bundle + 'manifest.json', JSON.stringify({ match_id: id, validation_status: 'passed',
    validator_version: 'stratai.canonical_validator@2', checksum, artifacts, ...options.manifest }));
  const history = options.backup ? 'users_backup_tactical_20260728' : 'users';
  await write(history + '/' + owner + '/match_history.json',
    JSON.stringify({ steam_id: options.indexOwner || owner, matches: options.rows ?? defaultRows }));
  return { dataRoot, bundle, checksum, write, find: () => findLegacySteamImports(owner, { dataRoot }) };
}

test('joins decimal and compact history keys into one hash-verified bundle receipt', async t => {
  const f = await fixture(t);
  assert.deepEqual(await f.find(), [{ matchId: alias, sharecode, matchDate: date, checksum: f.checksum, mapName: map }]);
});

test('recovers a prefixed alias from the owner backup and leaves an unknown date empty', async t => {
  const f = await fixture(t, { backup: true, rows: [{ match_id: 'match_' + alias, date: '' }] });
  assert.equal((await f.find())[0].matchDate, '');
});

test('requires owner history, exact official server header, map, manifest and roster', async t => {
  for (const options of [{ rows: [] }, { indexOwner: other }, { rosterOwner: other }, { source: 'faceit' },
    { server: 'FACEIT Server', fakeServerInOtherField: true }, { rows: [{ match_id: alias, map_name: 'de_dust2' }] },
    { manifest: { match_id: decimal } }, { manifest: { validation_status: 'pending' } }]) {
    const f = await fixture(t, options);
    assert.deepEqual(await f.find(), []);
  }
});

test('rejects altered raw demo bytes or an uncommitted roster', async t => {
  for (const file of ['demos/match_' + alias + '.dem', 'exports/match_' + alias + '/canonical/core/participants.json']) {
    const f = await fixture(t);
    await fs.appendFile(path.join(f.dataRoot, file), ' ');
    assert.deepEqual(await f.find(), []);
  }
});

test('a saved file stamp skips rehash only for the same verified file and checksum', async t => {
  const f = await fixture(t);
  const open = fs.open.bind(fs);
  let hashReads = 0;
  t.mock.method(fs, 'open', async (...args) => {
    const handle = await open(...args);
    if (!args[0].endsWith('.dem')) return handle;
    return {
      stat: (...values) => handle.stat(...values), close: () => handle.close(),
      read(...values) {
        if (values[2] !== 16 * 1024) hashReads++;
        return handle.read(...values);
      },
    };
  });
  let stamp = null;
  const lookupFileStamp = (code, match, digest) => {
    assert.deepEqual([code, match, digest], [sharecode, alias, f.checksum]);
    return stamp;
  };
  const recover = () => findLegacySteamImports(owner, { dataRoot: f.dataRoot, lookupFileStamp });
  const [verified] = await recover();
  assert.ok(hashReads > 0);
  stamp = verified.fileStamp;
  assert.match(stamp, /^\d+(?::\d+){4}$/);
  hashReads = 0;
  assert.deepEqual(await recover(), [verified]);
  assert.equal(hashReads, 0);
  await fs.appendFile(path.join(f.dataRoot, 'demos', 'match_' + alias + '.dem'), 'changed');
  assert.deepEqual(await recover(), []);
  assert.ok(hashReads > 0);
});

test('omits a conflicting date without dropping the owned match', async t => {
  const f = await fixture(t, { rows: [...defaultRows, { match_id: alias, date: '2026-07-15T20:01:02.000Z' }] });
  assert.equal((await f.find())[0].matchDate, '');
});

test('two different official-format codes for one decimal match do not produce two private entries', async t => {
  const f = await fixture(t);
  await f.write('demos/match_' + makeAlias(124) + '.dem', demo());
  assert.deepEqual(await f.find(), []);
});

test('a base-57 value wider than the Steam payload cannot supply a compact alias', async t => {
  const overflow = '9'.repeat(25);
  const f = await fixture(t, { rows: [{ match_id: overflow }] });
  await f.write('demos/match_' + overflow + '.dem', demo());
  assert.deepEqual(await f.find(), []);
});

test('invalid Steam ID or directory traversal cannot select a history', async () => {
  await assert.rejects(findLegacySteamImports('../untrusted'));
});

const roster = Array.from({ length: 10 }, (_, index) => String(BigInt(owner) + BigInt(index)));
const gcResponse = { matchID: decimal, matchDate: date, replayEvidence: { steamIds: [...roster].reverse(), mapName: map } };

test('a local orphan requires the exact Valve game, roster and map and uses only its GC date', async t => {
  const f = await fixture(t, { rows: [], players: roster });
  assert.deepEqual(await f.find(), []);
  const candidates = [];
  const receipts = await findArchivedSteamImports(owner, {
    dataRoot: f.dataRoot,
    confirmRoster: candidate => {
      candidates.push(candidate);
      return matchesArchivedRoster(candidate, gcResponse);
    },
  });
  assert.equal(candidates.length, 1);
  assert.equal(candidates[0].matchId, decimal);
  assert.equal(candidates[0].alias, alias);
  assert.deepEqual(candidates[0].steamIds, roster);
  assert.deepEqual(receipts, [{ matchId: alias, sharecode, matchDate: date, checksum: f.checksum, mapName: map }]);
  for (const fields of [
    { matchID: '1' }, { matchDate: 'invalid' },
    { replayEvidence: { steamIds: roster, mapName: '' } },
    { replayEvidence: { steamIds: roster, mapName: 'de_inferno' } },
    { replayEvidence: { steamIds: roster.slice(1), mapName: map } },
    { replayEvidence: { steamIds: [...roster.slice(0, -1), owner], mapName: map } },
    { replayEvidence: { steamIds: [...roster.slice(0, -1), '76561197960265799'], mapName: map } },
  ]) {
    assert.equal(matchesArchivedRoster(candidates[0], { ...gcResponse, ...fields }), null);
  }
  assert.deepEqual(matchesArchivedRoster(candidates[0], { ...gcResponse, matchDate: '' }), { matchDate: null });
});

test('only two locally eligible candidates per run reach Valve, and cooled candidates bypass raw hashing', async t => {
  const f = await fixture(t, { rows: [], players: roster });
  const ids = [alias];
  for (let i = 0; i < 3; i++) {
    const id = makeAlias(123, 1234567890123456790n + BigInt(i));
    await fixture(t, { dataRoot: f.dataRoot, alias: id, rows: [], players: roster });
    ids.push(id);
  }
  ids.sort();
  const rawIds = [];
  const open = fs.open.bind(fs);
  t.mock.method(fs, 'open', (...args) => {
    if (args[0].endsWith('.dem')) rawIds.push(path.basename(args[0], '.dem').slice(6));
    return open(...args);
  });
  const receipts = await findArchivedSteamImports(owner, {
    dataRoot: f.dataRoot, maxArchivedLookups: 30,
    shouldCheck: candidate => candidate.alias !== ids[0],
    confirmRoster: candidate => matchesArchivedRoster(candidate, { ...gcResponse, matchID: candidate.matchId, matchDate: '' }),
  });
  assert.deepEqual(rawIds, ids.slice(1, 3));
  assert.deepEqual(receipts.map(r => [r.matchId, r.matchDate]), ids.slice(1, 3).map(id => [id, null]));
});

test('no Valve request for indexed matches, an incomplete team, unrelated player, FACEIT, damaged raw, or a previous receipt', async t => {
  const cases = [
    { rows: defaultRows }, { players: roster.slice(0, 9) }, { players: [...roster.slice(1), '76561197960265799'] },
    { players: [...roster.slice(0, 9), owner] }, { server: 'FACEIT' }, { corrupt: true }, { imported: true },
  ];
  for (const options of cases) {
    const f = await fixture(t, { rows: [], players: roster, ...options });
    if (options.corrupt) await fs.appendFile(path.join(f.dataRoot, 'demos', 'match_' + alias + '.dem'), 'x');
    let lookups = 0;
    const result = await findArchivedSteamImports(owner, {
      dataRoot: f.dataRoot, alreadyImported: async () => Boolean(options.imported),
      confirmRoster: () => { lookups++; return { matchDate: date }; },
    });
    assert.deepEqual(result, []);
    assert.equal(lookups, 0);
  }
});
