function isValidSteamId(steamId) {
  return typeof steamId === 'string' && /^\d{17}$/.test(steamId);
}

module.exports = { isValidSteamId };
