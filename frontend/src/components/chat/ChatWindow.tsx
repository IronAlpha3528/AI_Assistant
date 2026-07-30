import React from 'react';
import { useChatStore } from '../../store/chatStore';
import { Sparkles, PanelLeftOpen, ChevronDown } from 'lucide-react';
import { useChatStream } from '../../hooks/useChatStream';
import { ChatInput } from './ChatInput';
import { MessageList } from './MessageList';
import './chat.css';

export const ChatWindow: React.FC = () => {
  const { activeWorkspace, messages, isSidebarOpen, toggleSidebar } = useChatStore();
  const { inputValue, setInputValue, submitQuery, isStreaming } = useChatStream();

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

      <MessageList messages={messages} />

      <ChatInput 
        inputValue={inputValue} 
        setInputValue={setInputValue} 
        onSubmit={submitQuery} 
        isStreaming={isStreaming} 
      />
    </div>
  );
};
