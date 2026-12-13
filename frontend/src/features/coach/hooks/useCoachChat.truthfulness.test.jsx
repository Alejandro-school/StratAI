import { act, cleanup, renderHook } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import useCoachChat from './useCoachChat';
import useMatchAnalysisSession from './useMatchAnalysisSession';

const user = { steam_id: '76561198000000001', username: 'Synthetic account' };

afterEach(() => { cleanup(); sessionStorage.clear(); vi.useRealTimers(); });

describe('unconnected coach does not fabricate match analysis', () => {
  it('opens the selected match without timed phases or invented findings', () => {
    vi.useFakeTimers();
    const { result } = renderHook(() => useMatchAnalysisSession());
    const match = { match_id: 'synthetic', total_rounds: 20 };
    act(() => result.current.startAnalysis(match));
    act(() => vi.advanceTimersByTime(60000));
    expect(result.current.status).toBe('unavailable');
    expect(result.current.analyzedMatch).toBe(match);
    expect(result.current.evidenceList).toEqual([]);
    expect(result.current.progress).toBe(0);
    expect(vi.getTimerCount()).toBe(0);
  });

  it('reports availability without inferring mistakes from the score or question', () => {
    vi.useFakeTimers();
    const { result } = renderHook(() => useCoachChat(user));
    act(() => result.current.analyzeMatch({ map_name: 'de_mirage', result: 'L', team_score: 7, opponent_score: 13 }));
    act(() => result.current.submitMessage('He fallado con la utilidad, analiza mis errores'));
    act(() => vi.advanceTimersByTime(60000));
    const replies = result.current.messages.filter(m => m.sender === 'ai');
    expect(replies.length).toBeGreaterThan(0);
    expect(replies.every(m => m.kind === 'coach_status')).toBe(true);
    expect(replies.every(m => !m.interaction && !m.cards?.length)).toBe(true);
    expect(replies.map(m => m.text).join(' ')).toMatch(/no está conectado/i);
    expect(result.current.isAiTyping).toBe(false);
    expect(vi.getTimerCount()).toBe(0);
  });

  it('keeps user notes while removing unverified old simulated replies from display', () => {
    sessionStorage.setItem(`stratai_coach_chat_history:${user.steam_id}`, JSON.stringify([
      { id: 'note', sender: 'user', text: 'Mi nota personal.' },
      { id: 'fake', sender: 'ai', text: 'Tus aperturas fueron sólidas.', interaction: { startTick: 0.35 } },
    ]));
    const { result } = renderHook(() => useCoachChat(user));
    expect(result.current.messages.map(m => m.text)).toEqual(['Mi nota personal.']);
  });

  it('preserves hidden legacy replies and their interactions in owned storage after mount and append', () => {
    const key = `stratai_coach_chat_history:${user.steam_id}`;
    const original = [
      { id: 'note', sender: 'user', text: 'Mi nota personal.', context: 'NOTA' },
      { id: 'fake', sender: 'ai', text: 'Tus aperturas fueron sólidas.',
        interaction: { type: 'replay', startTick: 0.35, round: 3 },
        cards: [{ title: 'Consejo simulado antiguo', evidenceId: 'legacy' }] },
    ];
    sessionStorage.setItem(key, JSON.stringify(original));

    const { result } = renderHook(() => useCoachChat(user));
    expect(result.current.messages.map(message => message.text)).toEqual(['Mi nota personal.']);
    expect(JSON.parse(sessionStorage.getItem(key))).toEqual(original);

    act(() => result.current.analyzeMatch({ match_id: 'synthetic' }));
    const stored = JSON.parse(sessionStorage.getItem(key));
    expect(stored.slice(0, original.length)).toEqual(original);
    expect(stored.at(-1).kind).toBe('coach_status');
    expect(result.current.messages.map(message => message.id)).not.toContain('fake');
    expect(result.current.messages.every(message => !message.interaction && !message.cards?.length)).toBe(true);
  });
});
