import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Send, Loader2, Globe, Paperclip } from 'lucide-react';
import { useChatStore } from '../../store/chatStore';

interface ChatInputProps {
  inputValue: string;
  setInputValue: (val: string) => void;
  onSubmit: (query: string) => void;
  isStreaming: boolean;
}

export const ChatInput: React.FC<ChatInputProps> = ({ inputValue, setInputValue, onSubmit, isStreaming }) => {
  const navigate = useNavigate();
  const { useWebSearch, setUseWebSearch } = useChatStore();

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit(inputValue);
  };

  return (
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
  );
};
