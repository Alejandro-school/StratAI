export const UNKNOWN_MATCH_DATE = 'Fecha no disponible';

export function getPlayedDate(value) {
  if (!value) return null;
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? null : date;
}

export function newestMatchFirst(a, b) {
  const aTime = getPlayedDate(a.match_date)?.getTime() ?? -Infinity;
  const bTime = getPlayedDate(b.match_date)?.getTime() ?? -Infinity;
  if (aTime !== bTime) return bTime - aTime;
  return String(a.match_id).localeCompare(String(b.match_id), 'en');
}
