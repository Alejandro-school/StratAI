const ALPHABET = 'ABCDEFGHJKLMNOPQRSTUVWXYZabcdefhijkmnopqrstuvwxyz23456789';
const COMPACT = new RegExp('^[' + ALPHABET + ']{25}$');
const STEAM_SHARECODE = new RegExp('^CSGO-(?:[' + ALPHABET + ']{5}-){4}[' + ALPHABET + ']{5}$');
const GAME_LINK = 'steam://rungame/730/76561202255233023/+csgo_download_match%20';
const MAX_ID = (1n << 64n) - 1n;

function decodeSteamSharecode(code) {
  if (typeof code !== 'string') return null;
  if (code.startsWith(GAME_LINK)) code = code.slice(GAME_LINK.length);
  const alias = STEAM_SHARECODE.test(code) ? code.slice(5).replaceAll('-', '') : code;
  if (!COMPACT.test(alias)) return null;
  // The 25 base-57 digits are least significant first. Their 18-byte payload
  // stores two little-endian uint64 IDs and a little-endian uint16 TV token.
  let value = 0n;
  for (let i = alias.length - 1; i >= 0; i--) {
    value = value * 57n + BigInt(ALPHABET.indexOf(alias[i]));
  }
  if (value >= (1n << 144n)) return null;
  const bytes = Buffer.from(value.toString(16).padStart(36, '0'), 'hex');
  const matchId = bytes.readBigUInt64LE(0);
  const outcomeId = bytes.readBigUInt64LE(8);
  if (!matchId || !outcomeId) return null;
  return { matchId: String(matchId), outcomeId: String(outcomeId), token: String(bytes.readUInt16LE(16)) };
}

function encodeSteamSharecode({ matchId, outcomeId, token }) {
  if ([matchId, outcomeId].some(id => typeof id !== 'string' || !/^[1-9]\d{0,19}$/.test(id) || BigInt(id) > MAX_ID)) return null;
  if (typeof token === 'string' && /^(?:0|[1-9]\d{0,4})$/.test(token)) token = Number(token);
  if (!Number.isInteger(token) || token < 0 || token > 0xffff) return null;
  const bytes = Buffer.alloc(18);
  bytes.writeBigUInt64LE(BigInt(matchId));
  bytes.writeBigUInt64LE(BigInt(outcomeId), 8);
  bytes.writeUInt16LE(token, 16);
  let value = BigInt('0x' + bytes.toString('hex'));
  let alias = '';
  for (let i = 0; i < 25; i++) {
    alias += ALPHABET[Number(value % 57n)];
    value /= 57n;
  }
  return 'CSGO-' + alias.match(/.{5}/g).join('-');
}

module.exports = { STEAM_SHARECODE, decodeSteamSharecode, encodeSteamSharecode };
