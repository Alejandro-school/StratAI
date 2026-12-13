import { useQuery } from '@tanstack/react-query';
import { useAuth } from '../../../auth/useAuth';
import performanceApi from '../api/performanceApi';

const QUERY_OPTIONS = {
  staleTime: 2 * 60 * 1000,
  gcTime: 10 * 60 * 1000,
  refetchOnWindowFocus: false,
  retry: 1,
};

function usePerformanceQuery(key, queryFn, enabled) {
  const { user } = useAuth();
  return useQuery({
    queryKey: ['performance', user?.steam_id, ...key],
    queryFn,
    enabled: Boolean(user?.steam_id) && enabled,
    ...QUERY_OPTIONS,
  });
}

export const usePerformanceOverview = ({ mapName, limit, enabled = true } = {}) => (
  usePerformanceQuery(
    ['overview', mapName || 'all', limit || 'all'],
    () => performanceApi.getOverview({ mapName, limit }),
    enabled,
  )
);

export const usePerformancePlayer = (steamId, { mapName, limit, enabled = true } = {}) => (
  usePerformanceQuery(
    ['player', steamId, mapName || 'all', limit || 'all'],
    () => performanceApi.getPlayerStats(steamId, { mapName, limit }),
    enabled && Boolean(steamId),
  )
);

export const usePerformancePlayers = (query = '', enabled = true) => (
  usePerformanceQuery(
    ['players', query.trim().toLowerCase()],
    () => performanceApi.searchPlayers(query.trim()),
    enabled,
  )
);
