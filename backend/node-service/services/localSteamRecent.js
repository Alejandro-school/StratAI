const crypto = require('node:crypto');
const fs = require('node:fs/promises');
const os = require('node:os');
const path = require('node:path');
const { promisify } = require('node:util');
const execFile = promisify(require('node:child_process').execFile);
const { CMsgGCCStrike15_v2_MatchList: MatchList } = require('globaloffensive/protobufs/generated/_load');
const { encodeSteamSharecode } = require('./steamSharecode');
const config = require('./config');
const { gcReplayEvidence, assertReplayOwner } = require('./replayMembership');

const STEAM_ID_BASE = 76561197960265728n;
const MAX_REPLY_BYTES = 2 * 1024 * 1024;
const TOOL_DIR = path.resolve(__dirname, '../../data/tools/steam-history/v1.7.0/bin');
// Hashes of the three files in upstream boiler-writter-win-1.7.0.zip.
const RELEASE_FILES = {
  'boiler-writter.exe': 'e2e498cff1e4c305b64f0ee11dc3c805043242a47e5bcff755372e2ebfdf5fec',
  'steam_api64.dll': 'e3fe06e2d802c2f753aeb46869e2af898f34715ce85f08001456fd8a80ecd21e',
  'steam_appid.txt': '6f5ad861cd3a10dc7c3c4f8c390021152ba634ba5b10026bbed75a1d8da68563',
};

function isLocalSteamHistoryEnabled(env = config.env, platform = process.platform,
  flag = process.env.STRATAI_LOCAL_STEAM_HISTORY, ci = process.env.CI) {
  return platform === 'win32' && env === 'development' && flag === 'true' && !ci;
}

function individualAccountId(steamId) {
  if (typeof steamId !== 'string' || !/^\d{17}$/.test(steamId)) return null;
  const account = BigInt(steamId) - STEAM_ID_BASE;
  return account > 0n && account <= 0xffffffffn ? Number(account) : null;
}

function encodeMatch(match) {
  const lastRound = match.roundstatsall?.at(-1) || match.roundstats_legacy;
  const token = match.watchablematchinfo?.tv_port;
  if (!Number.isInteger(token) || token < 0 || token > 0xffffffff) return null;
  return encodeSteamSharecode({ matchId: match.matchid, outcomeId: lastRound?.reservationid, token: token & 0xffff });
}

function decodeRecentCodes(bytes, steamId) {
  if (bytes.length > MAX_REPLY_BYTES) throw new Error('Local Steam reply is too large');
  const accountId = individualAccountId(steamId);
  const msg = MatchList.toObject(MatchList.decode(bytes), { longs: String });
  if (!accountId || msg.msgrequestid !== 9141 || msg.accountid !== accountId || (msg.matches?.length || 0) > 8) return [];
  const matches = new Map();
  for (const match of msg.matches || []) {
    if (!Number.isInteger(match.matchtime) || match.matchtime <= 0) continue;
    try { assertReplayOwner(steamId, gcReplayEvidence(match)); }
    catch { continue; }
    const sharecode = encodeMatch(match);
    if (sharecode && !matches.has(sharecode)) {
      matches.set(sharecode, { sharecode, matchDate: new Date(match.matchtime * 1000).toISOString() });
    }
  }
  return [...matches.values()].sort((a, b) => a.matchDate.localeCompare(b.matchDate) || a.sharecode.localeCompare(b.sharecode));
}

async function verifyToolDirectory(dir, manifest = RELEASE_FILES) {
  if (path.relative(dir, await fs.realpath(dir)) !== '') throw new Error('Unexpected local Steam helper directory');
  const entries = await fs.readdir(dir, { withFileTypes: true });
  if (entries.length !== Object.keys(manifest).length) throw new Error('Unexpected local Steam helper files');
  for (const entry of entries) {
    if (!entry.isFile() || !Object.hasOwn(manifest, entry.name)) throw new Error('Unexpected local Steam helper file');
    const file = path.join(dir, entry.name);
    if ((await fs.stat(file)).size > 8 * 1024 * 1024) throw new Error('Unexpected local Steam helper size');
    const digest = crypto.createHash('sha256').update(await fs.readFile(file)).digest('hex');
    if (digest !== manifest[entry.name]) throw new Error('Local Steam helper integrity check failed');
  }
}

function childOptions() {
  const systemRoot = process.env.SystemRoot;
  if (!systemRoot || !path.win32.isAbsolute(systemRoot)) throw new Error('Windows system directory unavailable');
  const bin = path.join(systemRoot, 'System32');
  const env = { SystemRoot: systemRoot, windir: systemRoot, PATH: bin + ';' + systemRoot };
  for (const name of ['USERPROFILE', 'LOCALAPPDATA', 'APPDATA', 'TEMP', 'TMP', 'ProgramFiles', 'ProgramFiles(x86)']) {
    if (process.env[name]) env[name] = process.env[name];
  }
  return { bin, options: { env, windowsHide: true, shell: false, timeout: 5000, maxBuffer: 16 * 1024, cwd: bin } };
}

async function localSession() {
  const { bin, options } = childOptions();
  const ps = path.join(bin, 'WindowsPowerShell', 'v1.0', 'powershell.exe');
  const script = [
    "$ErrorActionPreference='Stop'",
    "$steam=Get-ItemProperty -LiteralPath 'HKCU:\\Software\\Valve\\Steam\\ActiveProcess' -Name ActiveUser -ErrorAction SilentlyContinue",
    "$game=Get-Process -Name 'cs2' -ErrorAction SilentlyContinue",
    '[pscustomobject]@{account=[long]$steam.ActiveUser; playing=[bool]$game; sid=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value} | ConvertTo-Json -Compress',
  ].join('; ');
  const { stdout } = await execFile(ps, ['-NoProfile', '-NonInteractive', '-Command', script], options);
  return JSON.parse(stdout);
}

async function readFromHelper(steamId, sid) {
  await verifyToolDirectory(TOOL_DIR);
  const { bin, options } = childOptions();
  const privateDir = await fs.mkdtemp(path.join(os.tmpdir(), 'stratai-recent-'));
  const replyPath = path.join(privateDir, 'matches.pb');
  try {
    // NTFS ignores POSIX mode bits. Restrict inheritance before the GC writes any player data.
    await execFile(path.join(bin, 'icacls.exe'), [privateDir, '/inheritance:r', '/grant:r', '*' + sid + ':(OI)(CI)F'], options);
    await execFile(path.join(TOOL_DIR, 'boiler-writter.exe'), [replyPath], { ...options, cwd: TOOL_DIR, timeout: 45000 });
    if (path.relative(replyPath, await fs.realpath(replyPath)) !== '') throw new Error('Unexpected local Steam output');
    const stat = await fs.lstat(replyPath);
    if (!stat.isFile() || !stat.size || stat.size > MAX_REPLY_BYTES) throw new Error('Invalid local Steam output size');
    return decodeRecentCodes(await fs.readFile(replyPath), steamId);
  } finally {
    // Delete only the one output file and the empty directory created by this invocation.
    await fs.rm(replyPath, { force: true });
    await fs.rmdir(privateDir);
  }
}

async function readForActiveAccount(steamId, readSession, readMatches) {
  const account = individualAccountId(steamId);
  if (!account) return [];
  const session = await readSession();
  if (session.account !== account || session.playing || !/^S-1-(?:\d+-)+\d+$/.test(session.sid || '')) return [];
  return readMatches(steamId, session.sid);
}

async function getLocalSteamRecentCodes(steamId) {
  if (!isLocalSteamHistoryEnabled()) return [];
  try {
    return await readForActiveAccount(steamId, localSession, readFromHelper);
  } catch {
    // Native errors may carry stdout or private paths. Expose a stable operational error only.
    throw new Error('Local Steam recent history unavailable');
  }
}

module.exports = {
  getLocalSteamRecentCodes, isLocalSteamHistoryEnabled,
  testHooks: { decodeRecentCodes, readForActiveAccount, verifyToolDirectory },
};
