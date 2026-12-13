const fs = require('node:fs');
const path = require('node:path');
const { DatabaseSync } = require('node:sqlite');
const { isValidSteamId } = require('./steamId');

const databasePath = path.resolve(__dirname, '../../data/steam_imports.sqlite3');
const sha256 = /^[a-f0-9]{64}$/;
const catalogId = /^(?:\d{1,20}|http-[a-f0-9]{32}|[ABCDEFGHJKLMNOPQRSTUVWXYZabcdefhijkmnopqrstuvwxyz23456789]{25})$/;

function validateIdentity(namespace, steamId, identity) {
  if (typeof namespace !== 'string' || !namespace || !isValidSteamId(steamId)
      || typeof identity !== 'string' || !sha256.test(identity)) {
    throw new TypeError('Invalid confirmed Steam import identity');
  }
}

function recordSteamImport(namespace, { steamId, identity, matchId, checksum, matchDate, fileStamp }, dbPath = databasePath) {
  validateIdentity(namespace, steamId, identity);
  if (typeof matchId !== 'string' || !catalogId.test(matchId)
      || typeof checksum !== 'string' || !sha256.test(checksum)
      || (matchDate != null && typeof matchDate !== 'string')
      || (fileStamp != null && (typeof fileStamp !== 'string' || !/^\d+(?::\d+){4}$/.test(fileStamp)))) {
    throw new TypeError('Invalid confirmed Steam import metadata');
  }
  fs.mkdirSync(path.dirname(dbPath), { recursive: true });
  const db = new DatabaseSync(dbPath);
  try {
    db.exec(`
      PRAGMA busy_timeout = 1500;
      BEGIN IMMEDIATE;
      CREATE TABLE IF NOT EXISTS steam_imports (
        namespace TEXT NOT NULL, steam_id TEXT NOT NULL, job_identity TEXT NOT NULL,
        match_id TEXT NOT NULL, checksum TEXT NOT NULL, match_date TEXT,
        PRIMARY KEY (namespace, steam_id, job_identity)
      ) WITHOUT ROWID;
    `);
    const result = db.prepare(`
      INSERT INTO steam_imports (namespace, steam_id, job_identity, match_id, checksum, match_date)
      VALUES (?, ?, ?, ?, ?, ?)
      ON CONFLICT(namespace, steam_id, job_identity) DO UPDATE SET
        match_date = COALESCE(steam_imports.match_date, excluded.match_date)
      WHERE steam_imports.match_id = excluded.match_id AND steam_imports.checksum = excluded.checksum
    `).run(namespace, steamId, identity, matchId, checksum, matchDate || null);
    if (result.changes === 0) throw new Error('Conflicting confirmed Steam import');
    if (fileStamp) {
      db.exec(`
        CREATE TABLE IF NOT EXISTS legacy_demo_files (
          namespace TEXT NOT NULL, steam_id TEXT NOT NULL, job_identity TEXT NOT NULL, file_stamp TEXT NOT NULL,
          PRIMARY KEY (namespace, steam_id, job_identity)
        ) WITHOUT ROWID;
      `);
      db.prepare(`
        INSERT INTO legacy_demo_files VALUES (?, ?, ?, ?)
        ON CONFLICT(namespace, steam_id, job_identity) DO UPDATE SET file_stamp = excluded.file_stamp
      `).run(namespace, steamId, identity, fileStamp);
    }
    db.exec('COMMIT');
  } finally {
    // Closing also rolls back the transaction when a conflicting retry or a write fails.
    db.close();
  }
}

function getSteamImport(namespace, steamId, identity, dbPath = databasePath) {
  validateIdentity(namespace, steamId, identity);
  if (!fs.statSync(dbPath, { throwIfNoEntry: false })) return null;
  const db = new DatabaseSync(dbPath, { readOnly: true });
  try {
    db.exec('PRAGMA busy_timeout = 1500');
    const row = db.prepare(`
      SELECT match_id AS matchId, checksum, match_date AS matchDate FROM steam_imports
      WHERE namespace = ? AND steam_id = ? AND job_identity = ?
    `).get(namespace, steamId, identity);
    return row ? { ...row } : null;
  } finally {
    db.close();
  }
}

function getLegacyDemoStamp(namespace, steamId, identity, matchId, checksum, dbPath = databasePath) {
  validateIdentity(namespace, steamId, identity);
  if (!fs.statSync(dbPath, { throwIfNoEntry: false })) return null;
  const db = new DatabaseSync(dbPath, { readOnly: true });
  try {
    db.exec('PRAGMA busy_timeout = 1500');
    if (!db.prepare("SELECT 1 FROM sqlite_schema WHERE name = 'legacy_demo_files'").get()) return null;
    return db.prepare(`
      SELECT f.file_stamp FROM legacy_demo_files f JOIN steam_imports i USING (namespace, steam_id, job_identity)
      WHERE i.namespace = ? AND i.steam_id = ? AND i.job_identity = ? AND i.match_id = ? AND i.checksum = ?
    `).get(namespace, steamId, identity, matchId, checksum)?.file_stamp ?? null;
  } finally {
    db.close();
  }
}

module.exports = { recordSteamImport, getSteamImport, getLegacyDemoStamp };
