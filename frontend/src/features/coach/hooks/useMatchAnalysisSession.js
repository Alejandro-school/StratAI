import { useCallback, useState } from 'react';

const EMPTY = Object.freeze([]);

// Opening a real replay does not run the offline coaching engine.
export const useMatchAnalysisSession = () => {
  const [analyzedMatch, setAnalyzedMatch] = useState(null);
  const startAnalysis = useCallback(match => {
    if (match) setAnalyzedMatch(match);
  }, []);
  const resetAnalysis = useCallback(() => setAnalyzedMatch(null), []);

  return {
    status: analyzedMatch ? 'unavailable' : 'idle',
    analyzedMatch,
    phases: EMPTY,
    activePhaseId: null,
    progress: 0,
    evidenceList: EMPTY,
    selectedEvidence: null,
    startAnalysis,
    resetAnalysis,
  };
};

export default useMatchAnalysisSession;
