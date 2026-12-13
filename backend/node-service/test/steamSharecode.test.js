const assert = require('node:assert/strict');
const test = require('node:test');
const { decodeSteamSharecode, encodeSteamSharecode } = require('../services/steamSharecode');

test('public match code and a group containing CSGO round-trip with the exact uint64s and token', () => {
  for (const [code, outcomeId, token] of [
    ['CSGO-GADqf-jjyJ8-cSP2r-smZRo-TO2xK', '3230647599455273103', '55788'],
    ['CSGO-ACSGO-jjyJ8-cSP2r-smZRo-TO2xK', '2218745058180464783', '63781'],
  ]) {
    const expected = { matchId: '3230642215713767580', outcomeId, token };
    const compact = code.slice(5).replaceAll('-', '');
    assert.deepEqual(decodeSteamSharecode(code), expected);
    assert.deepEqual(decodeSteamSharecode(compact), expected);
    assert.deepEqual(decodeSteamSharecode('steam://rungame/730/76561202255233023/+csgo_download_match%20' + code), expected);
    assert.equal(encodeSteamSharecode(expected), code);
  }
});

test('the 144-bit payload preserves zero and maximum tokens and rejects overflow and malformed IDs', () => {
  const maximum = '18446744073709551615';
  for (const token of ['0', '65535']) {
    const fields = { matchId: maximum, outcomeId: maximum, token };
    assert.deepEqual(decodeSteamSharecode(encodeSteamSharecode(fields)), fields);
  }
  for (const fields of [
    { matchId: '18446744073709551616', outcomeId: '1', token: 0 },
    { matchId: '1', outcomeId: '0', token: 0 },
    { matchId: 9007199254740992, outcomeId: '1', token: 0 },
    { matchId: '1', outcomeId: '2', token: 65536 },
  ]) assert.equal(encodeSteamSharecode(fields), null);
  for (const invalid of ['9'.repeat(25), 'A'.repeat(25), 'g'.repeat(25), 'CSGO-ACSGOjjyJ8cSP2rsmZRoTO2xK']) {
    assert.equal(decodeSteamSharecode(invalid), null);
  }
});
