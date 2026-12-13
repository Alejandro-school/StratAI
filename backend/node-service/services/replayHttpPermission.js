const { isValidSteamId } = require('./steamId');

function permissionKey(namespace, steamId) {
  return `${namespace}:user:${steamId}:replay-http`;
}

async function isReplayHttpAllowed(redis, namespace, steamId) {
  if (!isValidSteamId(steamId)) return false;
  return (await redis.get(permissionKey(namespace, steamId))) === '1';
}

async function setReplayHttpAllowed(redis, namespace, steamId, allowed) {
  if (!isValidSteamId(steamId) || typeof allowed !== 'boolean') {
    throw new Error('El permiso requiere un SteamID64 válido y una decisión explícita.');
  }
  const key = permissionKey(namespace, steamId);
  if (allowed) await redis.set(key, '1');
  else await redis.del(key);
}

module.exports = { isReplayHttpAllowed, setReplayHttpAllowed };
