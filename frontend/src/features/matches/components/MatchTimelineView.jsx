// frontend/src/features/matches/components/MatchTimelineView.jsx
import React, { useMemo } from 'react';
import MatchCard from './MatchCard';
import { Calendar } from 'lucide-react';
import { getPlayedDate, UNKNOWN_MATCH_DATE } from '../matchDate';

const MatchTimelineView = ({ games, getPlayerStats, onViewDetails }) => {
  const groupedGames = useMemo(() => {
    const groups = new Map();
    const today = new Date();
    const yesterday = new Date(today);
    yesterday.setDate(yesterday.getDate() - 1);
    games.forEach(game => {
      const date = getPlayedDate(game.match_date);
      const key = date?.toDateString() ?? 'unknown';
      if (!groups.has(key)) {
        let label = UNKNOWN_MATCH_DATE;
        if (key === today.toDateString()) label = 'Hoy';
        else if (key === yesterday.toDateString()) label = 'Ayer';
        else if (date) {
          const formatted = date.toLocaleDateString('es-ES', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' });
          label = formatted.charAt(0).toUpperCase() + formatted.slice(1);
        }
        groups.set(key, { key, label, games: [] });
      }
      groups.get(key).games.push(game);
    });
    return Array.from(groups.values());
  }, [games]);

  if (games.length === 0) {
    return (
      <div className="timeline-empty">
        <Calendar size={48} className="empty-icon" />
        <h3>No hay partidas</h3>
        <p>Las partidas aparecerán aquí una vez procesadas</p>
      </div>
    );
  }

  return (
    <div className="match-timeline">
      {groupedGames.map((group, groupIdx) => (
        <div key={group.key} className="timeline-group">
          {/* Date/count separator */}
          <div className="timeline-date-separator">
            <div className="date-line" />
            <div className="date-badge">
              <Calendar size={14} />
              <span>{group.label}</span>
              <span className="games-count">{group.games.length} {group.games.length === 1 ? 'partida' : 'partidas'}</span>
            </div>
            <div className="date-line" />
          </div>
          
          {/* Cards grid */}
          <div className="timeline-cards-grid">
            {group.games.map((game, gameIdx) => (
              <MatchCard
                key={game.match_id}
                match={game}
                playerStats={getPlayerStats(game)}
                onViewDetails={onViewDetails}
                style={{
                  animationDelay: `${(groupIdx * 0.1) + (gameIdx * 0.05)}s`
                }}
              />
            ))}
          </div>
        </div>
      ))}
    </div>
  );
};

export default MatchTimelineView;
