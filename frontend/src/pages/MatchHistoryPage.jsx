// Redesigned Match History with Timeline View and Quick Stats Panel
import React, { Suspense, lazy, useState, useCallback, useMemo, useEffect, useRef } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Link, useNavigate } from 'react-router-dom';
import NavigationFrame from '../components/Layout/NavigationFrame';
import { useAuth } from '../auth/useAuth';
import useMatchProgress from '../hooks/useMatchProgress';
import matchesApi from '../features/matches/api/matchesApi';
import { getPlayedDate, newestMatchFirst } from '../features/matches/matchDate';
import { matchKeys, matchesQueryOptions } from '../features/matches/queries/matchQueries';

import MatchFilters from '../features/matches/components/MatchFilters';

// Styles
import '../styles/Stats/matchHistory.css';

const QuickStatsPanel = lazy(() => import('../features/matches/components/QuickStatsPanel'));
const MatchTimelineView = lazy(() => import('../features/matches/components/MatchTimelineView'));
const MatchTableView = lazy(() => import('../features/matches/components/MatchTableView'));
const EMPTY_MATCHES = Object.freeze([]);

const PIPELINE_ERROR_MESSAGES = {
  demo_url_unavailable: 'Steam ya no ofrece esta demo. Las partidas nuevas se procesarán automáticamente.',
  cdn_url_expired: 'El enlace de descarga ha caducado; se solicitará uno nuevo automáticamente.',
  cdn_url_unavailable: 'Steam no ofrece una descarga válida de esta demo. Las partidas nuevas se seguirán sincronizando.',
  cdn_tls_unavailable: 'Steam encontró la partida, pero no se pudo establecer una conexión segura con el servidor de la demo.',
  cdn_http_permission_required: 'La importación por HTTP está desactivada para tu cuenta.',
  replay_membership_unverified: 'StratAI no pudo comprobar que la demo corresponde a tu partida de Steam.',
  steam_credentials_invalid: 'Steam ha rechazado los códigos del historial. Vuelve a configurarlos.',
  history_backfill_seed_invalid: 'Steam ha rechazado el código de la partida anterior. Elige otra partida de tu cuenta del último mes y vuelve a importarla.',
  history_backfill_failed: 'No se pudo completar la búsqueda de partidas anteriores. Vuelve a iniciar la importación en unos instantes.',
};

function getPipelineMessage(event) {
  if (!event) return '';
  if (event.stage === 'discovery') return 'Buscando partidas en Steam...';
  if (event.source === 'history_backfill' && event.stage === 'discovery_completed') {
    return event.discovered === 1 ? 'Steam ha encontrado 1 partida desde el código indicado.'
      : `Steam ha encontrado ${event.discovered} partidas desde el código indicado.`;
  }
  if (event.stage === 'discovery_completed' && event.restored > 0) {
    return event.restored === 1 ? 'Se ha recuperado 1 partida ya analizada de tu cuenta.'
      : `Se han recuperado ${event.restored} partidas ya analizadas de tu cuenta.`;
  }
  if (event.stage === 'discovery_completed') return 'Steam ha terminado de consultar tu historial.';
  if (event.stage === 'queued') return 'Partida en cola...';
  if (event.stage === 'resolving') return 'Preparando la descarga...';
  if (event.stage === 'downloading') return 'Descargando demo...';
  if (event.stage === 'analyzing') return 'Analizando demo...';
  if (event.stage === 'completed') {
    return event.transport === 'http'
      ? 'Partida añadida a tu historial. La demo se descargó por HTTP sin cifrar y los jugadores coinciden con el registro de Steam.'
      : 'Partida procesada.';
  }
  if (event.stage === 'retry_wait') {
    if (event.source === 'history_backfill') return 'Se reintentará la búsqueda de partidas anteriores.';
    return event.failed_stage === 'analyzing'
      ? 'La demo ya está descargada. Se reintentará el análisis.'
      : 'Se reintentará el procesamiento de la partida.';
  }
  if (event.stage === 'discovery_failed') return 'No se pudo sincronizar el historial con Steam. Inténtalo de nuevo en unos instantes.';
  if (event.stage === 'failed') {
    return PIPELINE_ERROR_MESSAGES[event.error_code]
      || (event.failed_stage === 'analyzing' ? 'La demo se descargó, pero el análisis no pudo terminar.' : '')
      || `No se pudo procesar la partida (${event.error_code || 'error desconocido'}).`;
  }
  return '';
}

function getDiscoveryErrorMessage(error) {
  if (!error) return '';
  if (error.status === 409) return 'Conecta tu historial con los códigos de tu cuenta de Steam.';
  if (error.status === 429) return 'Espera unos segundos antes de volver a buscar partidas.';
  return 'No se pudo iniciar la búsqueda en Steam. Inténtalo de nuevo en unos instantes.';
}

const MatchHistoryPage = () => {
  const [currentView, setCurrentView] = useState('cards'); // 'cards' or 'table'
  const [filters, setFilters] = useState({
    map: null,
    dateRange: null,
    result: null,
    search: ''
  });
  
  const { user } = useAuth();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const autoFetchAccount = useRef(null);
  const [refreshCooldown, setRefreshCooldown] = useState(0);
  const { isProcessing, latestEvent, historyRevision } = useMatchProgress(user?.steam_id);
  const matchesQuery = useQuery(matchesQueryOptions(user?.steam_id));
  const steamId = user?.steam_id;
  const discovery = useMutation({
    mutationKey: ['discoverMatches', steamId],
    mutationFn: () => matchesApi.discover(),
    onSuccess: () => {
      localStorage.setItem(`lastMatchFetch:${steamId}`, String(Date.now()));
      // An already processed sharecode can be reused without a new completion event.
      queryClient.invalidateQueries({ queryKey: matchKeys.list(steamId) });
    },
  });
  const { mutate: discover, error: discoveryError } = discovery;
  const games = matchesQuery.data || EMPTY_MATCHES;
  const loading = Boolean(user?.steam_id) && matchesQuery.isPending;
  const needsCodes = discoveryError?.status === 409 || latestEvent?.error_code === 'steam_credentials_invalid';
  const syncMessage = getDiscoveryErrorMessage(discoveryError) || getPipelineMessage(latestEvent)
    || (discovery.isSuccess ? 'Búsqueda solicitada a Steam.' : '');

  // Auto-fetch new matches on mount (with 5-min staleness check)
  useEffect(() => {
    if (!steamId || autoFetchAccount.current === steamId) return;
    autoFetchAccount.current = steamId;

    const lastFetch = localStorage.getItem(`lastMatchFetch:${steamId}`);
    const staleMs = 5 * 60 * 1000;
    if (lastFetch && Date.now() - parseInt(lastFetch, 10) < staleMs) return;

    discover();
  }, [steamId, discover]);

  useEffect(() => {
    if (historyRevision > 0) queryClient.invalidateQueries({ queryKey: matchKeys.list(steamId) });
  }, [historyRevision, queryClient, steamId]);

  // Manual refresh handler
  const handleRefreshMatches = () => {
    discover(undefined, {
      onSuccess: () => setRefreshCooldown(60),
      onError: () => setRefreshCooldown(10),
    });
  };

  // Cooldown timer
  useEffect(() => {
    if (refreshCooldown <= 0) return;
    const timer = setInterval(() => {
      setRefreshCooldown(c => (c <= 1 ? 0 : c - 1));
    }, 1000);
    return () => clearInterval(timer);
  }, [refreshCooldown]);

  // Apply filters
  const filteredGames = useMemo(() => {
    let result = [...games];

    if (filters.map) {
      result = result.filter(g => g.map_name === filters.map);
    }
    if (filters.result) {
      result = result.filter(g => g.result === filters.result);
    }
    if (filters.search) {
      const searchLower = filters.search.toLowerCase();
      result = result.filter(g => 
        g.map_name?.toLowerCase().includes(searchLower)
      );
    }
    if (filters.dateRange) {
      const now = new Date();
      const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
      
      let filterDate;
      switch (filters.dateRange) {
        case 'Hoy':
          filterDate = today;
          break;
        case 'Esta semana':
          filterDate = new Date(today);
          filterDate.setDate(filterDate.getDate() - 7);
          break;
        case 'Este mes':
          filterDate = new Date(today);
          filterDate.setMonth(filterDate.getMonth() - 1);
          break;
        case 'Últimos 3 meses':
          filterDate = new Date(today);
          filterDate.setMonth(filterDate.getMonth() - 3);
          break;
        default:
          filterDate = null;
      }
      
      if (filterDate) {
        result = result.filter(g => {
          const date = getPlayedDate(g.match_date);
          return date && date >= filterDate;
        });
      }
    }

    return result.sort(newestMatchFirst);
  }, [games, filters]);

  // Get player stats from a game
  const getPlayerStats = useCallback((game) => {
    return game.players?.[0] || {};
  }, []);

  // Apply filters callback
  const handleFilterChange = useCallback((newFilters) => {
    setFilters(newFilters);
  }, []);

  // View match details
  const handleViewDetails = useCallback((matchID) => {
    navigate(`/match/${user?.steam_id}/${matchID}`);
  }, [navigate, user?.steam_id]);

  // Get available maps from games
  const availableMaps = useMemo(() => 
    [...new Set(games.map(g => g.map_name).filter(Boolean))],
    [games]
  );

  // Loading skeleton
  if (loading) {
    return (
      <NavigationFrame>
        <div className="match-history-container">
          <div className="match-history-content">
            <div className="loading-skeleton">
              <div className="skeleton-sidebar" />
              <div className="skeleton-content">
                <div className="skeleton-header" />
                <div className="skeleton-filters" />
                <div className="skeleton-grid">
                  <div className="skeleton-card" />
                  <div className="skeleton-card" />
                  <div className="skeleton-card" />
                </div>
              </div>
            </div>
          </div>
        </div>
      </NavigationFrame>
    );
  }

  // Error state
  if (matchesQuery.isError || discoveryError?.status === 401) {
    const expired = matchesQuery.error?.status === 401 || discoveryError?.status === 401;
    return (
      <NavigationFrame>
        <div className="match-history-container">
          <div className="match-history-content">
            <div className="matches-main-content">
              <div className="timeline-empty">
                <h3>Error</h3>
                <p role="alert">{expired ? 'Sesión expirada. Por favor, inicia sesión de nuevo.' : 'No se pudo cargar tu historial de partidas.'}</p>
                {expired ? <Link to="/">Volver al inicio</Link> : <button onClick={() => matchesQuery.refetch()}>Reintentar</button>}
              </div>
            </div>
          </div>
        </div>
      </NavigationFrame>
    );
  }

  return (
    <NavigationFrame>
      <div className="match-history-container">
        <div className="match-history-content">
          {/* Quick Stats Sidebar */}
          <Suspense fallback={<div className="skeleton-sidebar" aria-hidden="true" />}>
            <QuickStatsPanel
              games={filteredGames}
              getPlayerStats={getPlayerStats}
            />
          </Suspense>

          {/* Main Content */}
          <div className="matches-main-content">
            {/* Header */}
            <div className="matches-header">
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                <div>
                  <h1>Historial de Partidas</h1>
                  <p className="subtitle">
                    {games.length} partidas analizadas
                  </p>
                </div>
                <button
                  onClick={handleRefreshMatches}
                  disabled={refreshCooldown > 0 || discovery.isPending}
                  className="refresh-matches-btn"
                  title={refreshCooldown > 0 ? `Disponible en ${refreshCooldown}s` : 'Buscar nuevas partidas'}
                >
                  {discovery.isPending || isProcessing ? '⏳ Procesando...' : refreshCooldown > 0 ? `${refreshCooldown}s` : '🔄 Buscar partidas'}
                </button>
              </div>
              {steamId && !needsCodes && (
                <Link className="history-backfill-link" to="/history-backfill">Importar partidas anteriores</Link>
              )}
              {syncMessage && (
                <div className="match-progress-bar" role="status">
                  <span className="progress-stage">
                    {syncMessage}{needsCodes && <> <Link to="/history-code">Configurar códigos de Steam</Link></>}
                  </span>
                </div>
              )}
            </div>

            {/* Filters */}
            <MatchFilters
              onFilterChange={handleFilterChange}
              onViewChange={setCurrentView}
              currentView={currentView}
              availableMaps={availableMaps}
              filters={filters}
              setFilters={setFilters}
            />

            {/* Content based on view */}
            <Suspense fallback={<div className="skeleton-grid" aria-hidden="true" />}>
              {currentView === 'cards' ? (
                <MatchTimelineView
                  games={filteredGames}
                  getPlayerStats={getPlayerStats}
                  onViewDetails={handleViewDetails}
                />
              ) : (
                <MatchTableView
                  games={filteredGames}
                  getPlayerStats={getPlayerStats}
                  onViewDetails={handleViewDetails}
                />
              )}
            </Suspense>
          </div>
        </div>
      </div>
    </NavigationFrame>
  );
};

export default MatchHistoryPage;

