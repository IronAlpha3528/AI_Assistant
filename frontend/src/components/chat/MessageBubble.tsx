import React from 'react';
import type { Message } from '../../store/chatStore';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Bot, User, FileText, Globe } from 'lucide-react';

interface MessageBubbleProps {
  message: Message;
}

export const MessageBubble: React.FC<MessageBubbleProps> = ({ message }) => {
  const isUser = message.role === 'user';
  
  return (
    <div className={`message-wrapper ${isUser ? 'user' : 'ai'}`}>
      <div className={`message-avatar ${isUser ? 'user-avatar' : 'ai-avatar'}`}>
        {isUser ? <User size={18} /> : <Bot size={18} />}
      </div>
      
      <div className="message-content-container">
        <div className="message-author">{isUser ? 'You' : 'Prime AI'}</div>
        <div className="message-content">
          {isUser ? (
            <div className="user-text">{message.content}</div>
          ) : (
            <ReactMarkdown remarkPlugins={[remarkGfm]}>
              {message.content}
            </ReactMarkdown>
          )}
        </div>
        
        {message.citations && message.citations.length > 0 && (
          <div className="citations-container">
            <div className="citations-list">
              {message.citations.map((citation, idx) => (
                <div key={`${citation.document_id}-${idx}`} className="citation-pill" title={citation.excerpt}>
                  {citation.source_type === 'web' ? (
                    <Globe size={12} className="citation-icon web" />
                  ) : (
                    <FileText size={12} className="citation-icon document" />
                  )}
                  <span>{citation.document_name}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
