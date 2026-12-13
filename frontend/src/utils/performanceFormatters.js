const DASH = '—';

const toNumber = (value) => {
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : null;
};

export const formatDecimal = (value, decimals = 1, suffix = '') => {
  const numericValue = toNumber(value);
  if (numericValue === null) return DASH;
  return `${numericValue.toFixed(decimals)}${suffix}`;
};

export const formatInteger = (value) => {
  const numericValue = toNumber(value);
  if (numericValue === null) return DASH;
  return numericValue.toLocaleString();
};

export const formatPercent = (value, decimals = 1) => formatDecimal(value, decimals, '%');

export const formatMapName = (mapName) => {
  if (!mapName) return 'Mapa desconocido';

  const cleanedMap = String(mapName).replace(/^de_/i, '').toLowerCase();

  const mapNames = {
    dust2: 'Dust II',
    inferno: 'Inferno',
    mirage: 'Mirage',
    nuke: 'Nuke',
    ancient: 'Ancient',
    anubis: 'Anubis',
    vertigo: 'Vertigo',
    overpass: 'Overpass',
    train: 'Train',
    cache: 'Cache',
  };

  return mapNames[cleanedMap] || cleanedMap.charAt(0).toUpperCase() + cleanedMap.slice(1);
};

export const formatWeaponName = (weaponName) => {
  if (!weaponName) return 'Desconocida';

  const normalized = String(weaponName).replace(/^weapon_/i, '').toLowerCase();

  const displayNames = {
    ak47: 'AK-47',
    m4a1: 'M4A4',
    m4a1_silencer: 'M4A1-S',
    awp: 'AWP',
    galilar: 'Galil AR',
    famas: 'FAMAS',
    ssg08: 'SSG 08',
    g3sg1: 'G3SG1',
    scar20: 'SCAR-20',
    aug: 'AUG',
    sg556: 'SG 553',
    glock: 'Glock-18',
    usp_silencer: 'USP-S',
    hkp2000: 'P2000',
    p250: 'P250',
    tec9: 'Tec-9',
    fiveseven: 'Five-SeveN',
    elite: 'Dual Berettas',
    deagle: 'Desert Eagle',
    revolver: 'R8 Revolver',
    cz75a: 'CZ75-Auto',
    mac10: 'MAC-10',
    mp9: 'MP9',
    mp7: 'MP7',
    ump45: 'UMP-45',
    p90: 'P90',
    bizon: 'PP-Bizon',
    nova: 'Nova',
    xm1014: 'XM1014',
    sawedoff: 'Sawed-Off',
    mag7: 'MAG-7',
    m249: 'M249',
    negev: 'Negev',
    hegrenade: 'Granada HE',
    flashbang: 'Cegadora',
    smokegrenade: 'Humo',
    molotov: 'Molotov',
    incgrenade: 'Incendiaria',
    decoy: 'Señuelo',
    knife: 'Cuchillo',
    taser: 'Zeus x27',
  };

  return displayNames[normalized] || normalized.replace(/_/g, ' ').replace(/\b\w/g, (char) => char.toUpperCase());
};

export const getWeaponIconPath = (weaponName) => {
  if (!weaponName) return null;

  const normalized = String(weaponName).replace(/^weapon_/i, '').trim().toLowerCase();

  const assetNames = {
    'ak-47': 'ak47',
    ak47: 'ak47',
    'm4a4': 'm4a1',
    m4a1: 'm4a1',
    'm4a1-s': 'm4a1_silencer',
    m4a1_silencer: 'm4a1_silencer',
    awp: 'awp',
    aug: 'aug',
    famas: 'famas',
    'galil ar': 'galilar',
    galilar: 'galilar',
    'ssg 08': 'ssg08',
    ssg08: 'ssg08',
    'sg 553': 'sg556',
    sg553: 'sg556',
    sg556: 'sg556',
    scar20: 'scar20',
    'scar-20': 'scar20',
    g3sg1: 'g3sg1',
    'desert eagle': 'deagle',
    deagle: 'deagle',
    'usp-s': 'usp_silencer',
    usp_silencer: 'usp_silencer',
    'glock-18': 'glock',
    glock: 'glock',
    p2000: 'hkp2000',
    hkp2000: 'hkp2000',
    p250: 'p250',
    'five-seven': 'fiveseven',
    fiveseven: 'fiveseven',
    'tec-9': 'tec9',
    tec9: 'tec9',
    'cz75-auto': 'cz75a',
    cz75a: 'cz75a',
    'dual berettas': 'elite',
    elite: 'elite',
    'r8 revolver': 'revolver',
    revolver: 'revolver',
    'mac-10': 'mac10',
    mac10: 'mac10',
    mp9: 'mp9',
    mp7: 'mp7',
    'ump-45': 'ump45',
    ump45: 'ump45',
    'pp-bizon': 'bizon',
    bizon: 'bizon',
    p90: 'p90',
    'mp5-sd': 'mp5sd',
    mp5sd: 'mp5sd',
    nova: 'nova',
    xm1014: 'xm1014',
    'sawed-off': 'sawedoff',
    sawedoff: 'sawedoff',
    'mag-7': 'mag7',
    mag7: 'mag7',
    m249: 'm249',
    negev: 'negev',
    knife: 'knife',
    taser: 'taser',
    zeus: 'taser',
    'zeus x27': 'taser',
    'he grenade': 'hegrenade',
    hegrenade: 'hegrenade',
    flashbang: 'flashbang',
    smoke: 'smokegrenade',
    'smoke grenade': 'smokegrenade',
    smokegrenade: 'smokegrenade',
    molotov: 'molotov',
    incendiary: 'incgrenade',
    'incendiary grenade': 'incgrenade',
    incgrenade: 'incgrenade',
    decoy: 'decoy',
    'decoy grenade': 'decoy',
  };

  const assetName = assetNames[normalized];
  return assetName ? `/images/weapons/weapon_${assetName}.png` : null;
};
