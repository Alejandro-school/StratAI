import apiClient from '../../../lib/apiClient';

const getMatchList = (payload) => (
  Array.isArray(payload?.matches) ? payload.matches : []
);

export const matchesApi = {
  getAll: async ({ signal } = {}) => getMatchList(
    await apiClient.get('/steam/get-processed-demos', { signal }),
  ),
  getDetails: (matchId, { signal } = {}) => apiClient.get(
    `/steam/get-match-details/${encodeURIComponent(matchId)}`,
    { signal },
  ),
  discover: ({ signal } = {}) => apiClient.post('/steam/discovery', undefined, { signal }),
  backfill: knownCode => apiClient.post('/steam/history-backfill', { known_code: knownCode }),
};

export default matchesApi;
