// frontend/src/hooks/useMatchProgress.js
// SSE hook for real-time match processing progress
import { useState, useEffect, useCallback, useRef } from 'react';
import { API_URL } from '../utils/api';

const ACTIVE_STAGES = ['discovery', 'queued', 'resolving', 'downloading', 'analyzing', 'retry_wait'];

/**
 * Connects to the Node.js SSE endpoint to receive real-time
 * match processing events (gc_resolving → downloading → processing → completed | error).
 *
 * @param {string|null} steamId - User's Steam ID. Null disables the connection.
 * @returns {{ events, isProcessing, latestEvent, historyRevision }}
 */
export default function useMatchProgress(steamId) {
  const [events, setEvents] = useState([]);
  const [isProcessing, setIsProcessing] = useState(false);
  const [latestEvent, setLatestEvent] = useState(null);
  const [historyRevision, setHistoryRevision] = useState(0);
  const [snapshot, setSnapshot] = useState(null);
  const [connectionState, setConnectionState] = useState('idle');
  const eventSourceRef = useRef(null);
  const completedJobsRef = useRef(new Set());
  const activeJobsRef = useRef(new Set());

  const connect = useCallback(() => {
    if (!steamId) return;
    if (typeof EventSource === 'undefined') {
      setConnectionState('closed');
      return;
    }

    // Close existing connection
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
    }

    const es = new EventSource(`${API_URL}/steam/download-progress`, { withCredentials: true });
    eventSourceRef.current = es;
    setConnectionState('connecting');

    const rememberHistoryChange = (data) => {
      const id = data.job_id || data.match_id;
      if (!id || !['completed', 'discovery_completed'].includes(data.stage)) return;
      // Discovery may restore existing analyses without issuing individual
      // processing events. Both kinds of completion can change the list.
      const key = `${data.stage}:${id}`;
      if (completedJobsRef.current.has(key)) return;
      completedJobsRef.current.add(key);
      setHistoryRevision(revision => revision + 1);
    };

    es.onopen = () => setConnectionState('connected');

    const handlePipelineEvent = (e) => {
      try {
        const data = JSON.parse(e.data);
        setLatestEvent(data);
        setEvents(prev => [...prev.slice(-49), data]); // keep last 50

        rememberHistoryChange(data);
        const key = data.job_id || data.match_id;
        if (key) {
          if (ACTIVE_STAGES.includes(data.stage)) activeJobsRef.current.add(key);
          else activeJobsRef.current.delete(key);
        }
        setIsProcessing(activeJobsRef.current.size > 0);
      } catch {
        // ignore parse errors (heartbeats, etc.)
      }
    };
    es.addEventListener('pipeline', handlePipelineEvent);
    es.addEventListener('snapshot', (event) => {
      try {
        const data = JSON.parse(event.data);
        setSnapshot(data);
        const jobs = data.jobs || [];
        activeJobsRef.current = new Set(jobs
          .filter(job => ACTIVE_STAGES.includes(job.stage))
          .map(job => job.job_id || job.match_id));
        jobs.forEach(rememberHistoryChange);
        const activeJob = jobs.find((job) => ACTIVE_STAGES.includes(job.stage));
        setLatestEvent(activeJob || jobs[0] || null);
        setIsProcessing(Boolean(activeJob));
      } catch {
        setSnapshot(null);
      }
    });

    es.onerror = () => {
      setConnectionState('reconnecting');
      if (es.readyState === EventSource.CLOSED) {
        setIsProcessing(false);
        setConnectionState('closed');
      }
    };
  }, [steamId]);

  useEffect(() => {
    activeJobsRef.current.clear();
    completedJobsRef.current.clear();
    setHistoryRevision(0);
    setEvents([]);
    setLatestEvent(null);
    setSnapshot(null);
    setIsProcessing(false);
    connect();
    return () => {
      if (eventSourceRef.current) {
        eventSourceRef.current.close();
        eventSourceRef.current = null;
      }
    };
  }, [connect]);

  return {
    events,
    isProcessing,
    latestEvent,
    historyRevision,
    snapshot,
    connectionState,
  };
}
