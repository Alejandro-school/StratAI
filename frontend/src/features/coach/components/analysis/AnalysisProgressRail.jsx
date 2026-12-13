import React from 'react';
import { RotateCcw } from 'lucide-react';

const AnalysisProgressRail = ({ onReset }) => (
  <aside className="analysis-progress-rail" aria-label="Estado del coach">
    <div className="analysis-rail-summary">
      <div className="analysis-status-copy" role="status">
        <span className="analysis-kicker">Coach IA</span>
        <strong>Análisis no disponible</strong>
        <span>El motor está en desarrollo y aún no está conectado a esta pantalla.</span>
      </div>
      <button type="button" className="analysis-reset-btn" onClick={onReset}>
        <RotateCcw size={14} aria-hidden="true" />
        Cambiar partida
      </button>
    </div>
  </aside>
);

export default AnalysisProgressRail;
