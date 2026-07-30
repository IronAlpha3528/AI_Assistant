import { useState } from 'react';
import { fetchEventSource } from '@microsoft/fetch-event-source';
import { STREAM_URL } from '../api/client';
import { useChatStore, type Message } from '../store/chatStore';

export const useChatStream = () => {
  const { activeWorkspace, useWebSearch, addMessage, updateLastMessage, isStreaming, setStreaming, conversationId, setConversationId } = useChatStore();
  const [inputValue, setInputValue] = useState('');

  const submitQuery = async (query: string) => {
    if (!query.trim() || !activeWorkspace || isStreaming) return;

    setInputValue('');
    
    // Add user message
    const userMsg: Message = {
      id: Date.now().toString(),
      role: 'user',
      content: query
    };
    addMessage(userMsg);

    // Add empty AI message to be filled by stream
    const aiMsgId = (Date.now() + 1).toString();
    addMessage({
      id: aiMsgId,
      role: 'ai',
      content: ''
    });

    setStreaming(true);

    try {
      const token = localStorage.getItem('access_token');
      await fetchEventSource(STREAM_URL, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(token ? { 'Authorization': `Bearer ${token}` } : {})
        },
        body: JSON.stringify({
          workspace_id: activeWorkspace.id,
          conversation_id: conversationId,
          message: query,
          use_web_search: useWebSearch,
        }),
        onmessage(ev) {
          if (ev.data === '[DONE]') return;
          try {
            const data = JSON.parse(ev.data);
            if (data.type === 'metadata') {
              if (data.conversation_id) setConversationId(data.conversation_id);
            } else if (data.type === 'chunk') {
              updateLastMessage(data.content);
            } else if (data.type === 'citations') {
              updateLastMessage('', data.citations);
            } else {
              updateLastMessage(data.content || '', data.citations);
            }
          } catch (e) {
            console.error('Failed to parse stream data', e);
          }
        },
        onerror(err) {
          console.error('Stream error:', err);
          throw err; 
        }
      });
    } catch (error) {
      console.error('Chat error:', error);
      updateLastMessage('\n\n*Error: Failed to get response from server.*');
    } finally {
      setStreaming(false);
    }
  };

  return {
    inputValue,
    setInputValue,
    submitQuery,
    isStreaming
  };
};
