import React, { useState, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useChatStore } from '../../store/chatStore';
import type { Message } from '../../store/chatStore';
import { STREAM_URL } from '../../api/client';
import { MessageBubble } from './MessageBubble';
import { fetchEventSource } from '@microsoft/fetch-event-source';
import { Send, Loader2, Sparkles, Globe, Paperclip, PanelLeftOpen, ChevronDown } from 'lucide-react';
import './chat.css';

export const ChatWindow: React.FC = () => {
  const { activeWorkspace, messages, addMessage, updateLastMessage, isStreaming, setStreaming, useWebSearch, setUseWebSearch, isSidebarOpen, toggleSidebar } = useChatStore();
  const [inputValue, setInputValue] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const navigate = useNavigate();

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputValue.trim() || !activeWorkspace || isStreaming) return;

    const query = inputValue;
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
      await fetchEventSource(STREAM_URL, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          workspace_id: activeWorkspace.id,
          message: query,
          use_web_search: useWebSearch,
        }),
        onmessage(ev) {
          if (ev.data === '[DONE]') return;
          try {
            const data = JSON.parse(ev.data);
            if (data.type === 'chunk') {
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

  if (!activeWorkspace) {
    return (
      <div className="empty-view">
        <div className="empty-content animate-fade-in">
          <div className="empty-chat-icon-wrapper">
            <Sparkles size={48} className="empty-chat-icon" />
          </div>
          <h2>Welcome to Prime AI</h2>
          <p>Please create or select a chat from the sidebar to begin.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="chat-window">
      <div className="chat-header">
        <div className="header-left">
          {!isSidebarOpen && (
            <button className="icon-btn sidebar-toggle-btn" onClick={toggleSidebar} title="Open Sidebar">
              <PanelLeftOpen size={18} />
            </button>
          )}
        </div>
        <div className="header-center">
          <button className="model-selector-btn">
            Prime AI 1.0 <ChevronDown size={14} />
          </button>
        </div>
        <div className="header-right"></div>
      </div>

      <div className="messages-container">
        {messages.length === 0 ? (
          <div className="empty-chat animate-fade-in">
            <div className="empty-chat-icon-wrapper">
              <Sparkles size={40} className="empty-chat-icon" />
            </div>
            <h3>How can I help you today?</h3>
          </div>
        ) : (
          <div className="messages-list">
            {messages.map((msg) => (
              <MessageBubble key={msg.id} message={msg} />
            ))}
            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      <div className="input-container">
        <div className="input-wrapper">
          <form onSubmit={handleSubmit} className="input-form">
            <div className="input-actions-left">
              <button 
                type="button" 
                className="icon-btn attach-btn" 
                onClick={() => navigate('/documents')}
                title="Attach Document"
              >
                <Paperclip size={18} />
              </button>
            </div>
            
            <input
              type="text"
              className="chat-input"
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              placeholder="Message Prime AI..."
              disabled={isStreaming}
            />
            
            <div className="input-actions-right">
              <button 
                type="button" 
                className={`icon-btn search-toggle-btn ${useWebSearch ? 'active' : ''}`}
                onClick={() => setUseWebSearch(!useWebSearch)}
                title="Toggle Web Search"
              >
                <Globe size={18} />
              </button>
              
              <button 
                type="submit" 
                className="send-btn"
                disabled={!inputValue.trim() || isStreaming}
              >
                {isStreaming ? (
                  <Loader2 size={18} className="animate-spin" />
                ) : (
                  <Send size={18} className="send-icon" />
                )}
              </button>
            </div>
          </form>
          <div className="input-footer">
            Prime AI can make mistakes. Consider verifying important information.
          </div>
        </div>
      </div>
    </div>
  );
};
