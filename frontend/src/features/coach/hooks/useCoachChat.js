import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { createCoachMessage } from '../domain/coachMessageTypes';
import { readCoachHistory, saveCoachHistory } from '../../../auth/browserPrivacy';

const nextId = () => Date.now() + Math.random();
const UNAVAILABLE = 'El coach automático está en desarrollo y todavía no está conectado a esta pantalla. Puedes revisar la partida en el replay; aquí no se ha realizado un análisis de tus decisiones.';
const EMPTY_ACTIONS = Object.freeze([]);

// Older AI entries came from the removed local simulation, not reviewed matches.
// Hide them in the view while retaining their original content in owned storage.
const visibleHistory = (history) => history
  .filter(message => message.sender === 'user' || message.kind === 'coach_status')
  .map(message => ({ ...createCoachMessage({ id: message.id, sender: message.sender, text: message.text }),
    ...(message.kind === 'coach_status' ? { kind: 'coach_status', context: 'ESTADO DEL COACH' } : {}) }));

const statusMessage = () => ({ ...createCoachMessage({ id: nextId(), sender: 'ai',
  text: UNAVAILABLE, context: 'ESTADO DEL COACH' }), kind: 'coach_status' });

const useCoachChat = (user) => {
  const owner = user?.steam_id || null;
  const [chatInput, setChatInput] = useState('');
  const [conversation, setConversation] = useState(() => ({ owner, messages: readCoachHistory(owner) }));
  const hasGreetedRef = useRef(false);
  const messages = useMemo(() => conversation.owner === owner ? visibleHistory(conversation.messages) : [],
    [conversation, owner]);
  const append = useCallback(entries => {
    if (!owner) return;
    setConversation(current => current.owner !== owner ? current : {
      owner, messages: [...current.messages, ...entries].slice(-100),
    });
  }, [owner]);

  useEffect(() => {
    setConversation(current => current.owner === owner ? current : { owner, messages: readCoachHistory(owner) });
    setChatInput('');
    hasGreetedRef.current = false;
  }, [owner]);

  useEffect(() => {
    if (conversation.owner === owner) saveCoachHistory(owner, conversation.messages);
  }, [conversation, owner]);

  const sendProactiveGreeting = useCallback(() => {
    if (!owner || hasGreetedRef.current) return;
    hasGreetedRef.current = true;
    if (!messages.length) append([statusMessage()]);
  }, [owner, messages.length, append]);

  const analyzeMatch = useCallback(match => {
    if (!owner || !match) return;
    append([statusMessage()]);
  }, [owner, append]);

  const submitMessage = useCallback(value => {
    const text = value.trim();
    if (!owner || !text) return;
    append([createCoachMessage({ id: nextId(), sender: 'user', text }), statusMessage()]);
    setChatInput('');
  }, [owner, append]);

  return { messages, chatInput: conversation.owner === owner ? chatInput : '', setChatInput,
    isAiTyping: false, quickActions: EMPTY_ACTIONS, submitMessage, sendProactiveGreeting, analyzeMatch };
};

export default useCoachChat;
