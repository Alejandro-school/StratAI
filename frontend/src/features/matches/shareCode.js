// CS2 copies either a bare match code or a link that opens the replay in Steam.
const steamShareCode = /^(?:steam:\/\/rungame\/730\/\d+\/\+csgo_download_match(?:%20| ))?(CSGO-(?:[A-Za-z0-9]{5}-){4}[A-Za-z0-9]{5})$/;

export function readShareCode(value) {
  return value.trim().match(steamShareCode)?.[1] ?? '';
}
