const { readFileSync } = require('node:fs');
const { createClient } = require('redis');
const { isValidSteamId } = require('../services/steamId');
const { setReplayHttpAllowed } = require('../services/replayHttpPermission');

async function main() {
  const action = process.argv[2];
  if (process.argv.length !== 3 || !['enable', 'disable'].includes(action) || process.stdin.isTTY) {
    throw new Error('Uso: canaliza un SteamID64 por stdin a replay-http.cjs enable o disable.');
  }
  const steamId = readFileSync(0, 'utf8').trim();
  if (!isValidSteamId(steamId)) throw new Error('Introduce un único SteamID64 de 17 dígitos.');

  const config = require('../services/config');
  const redis = createClient({
    url: config.redis.url,
    socket: { connectTimeout: config.redis.connectTimeout, reconnectStrategy: false },
  });
  redis.on('error', () => {}); // The rejected command reports a redacted error below.
  try {
    await redis.connect();
    await setReplayHttpAllowed(redis, config.pipelineNamespace, steamId, action === 'enable');
  } catch {
    throw new Error('Redis no pudo confirmar el cambio del permiso HTTP.');
  } finally {
    if (redis.isOpen) redis.destroy();
  }
  console.log(action === 'enable' ? 'Permiso HTTP activado para la cuenta indicada.' : 'Permiso HTTP revocado para la cuenta indicada.');
}

main().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
