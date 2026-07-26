import React from 'react';
import { NavLink } from 'react-router-dom';
import { useChatStore } from '../../store/chatStore';
import { MessageSquare, FileText, Search, Plus, Bot, User, PanelLeftClose } from 'lucide-react';
import './sidebar.css';

export const WorkspaceSidebar: React.FC = () => {
  const { workspaces, activeWorkspace, setActiveWorkspace, isLoading, createWorkspace, toggleSidebar } = useChatStore();

  const handleCreateWorkspace = () => {
    const name = window.prompt('Enter new workspace name:');
    if (name && name.trim()) {
      createWorkspace(name.trim());
    }
  };

  return (
    <aside className="sidebar">
      <div className="sidebar-header">
        <div className="logo-container">
          <Bot size={24} className="logo-icon" />
          <h2>Prime AI</h2>
        </div>
        <button className="icon-btn" onClick={toggleSidebar} title="Close Sidebar">
          <PanelLeftClose size={18} />
        </button>
      </div>
      
      <div className="sidebar-actions">
        <button className="btn btn-primary new-chat-btn" onClick={handleCreateWorkspace}>
          <Plus size={18} />
          New Chat
        </button>
      </div>

      <nav className="sidebar-nav">
        <div className="nav-section">
          <NavLink to="/" end className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
            <MessageSquare size={18} className="nav-icon" />
            <span>Chat</span>
          </NavLink>
          <NavLink to="/documents" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
            <FileText size={18} className="nav-icon" />
            <span>Documents</span>
          </NavLink>
          <NavLink to="/search" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
            <Search size={18} className="nav-icon" />
            <span>Search</span>
          </NavLink>
        </div>


        <div className="nav-section workspaces-section">
          <h3 className="section-title">History</h3>
          {isLoading ? (
            <div className="loading-state animate-fade-in">Loading...</div>
          ) : workspaces.length === 0 ? (
            <div className="empty-state animate-fade-in">No chats found</div>
          ) : (
            <div className="workspace-list">
              {workspaces.map((ws) => (
                <button
                  key={ws.id}
                  className={`workspace-item ${activeWorkspace?.id === ws.id ? 'active' : ''}`}
                  onClick={() => setActiveWorkspace(ws)}
                >
                  <MessageSquare size={16} className="ws-icon" />
                  <span className="workspace-name">{ws.name}</span>
                </button>
              ))}
            </div>
          )}
        </div>
      </nav>
      
      <div className="sidebar-footer">
        <div className="user-profile">
          <div className="avatar">
            <User size={18} />
          </div>
          <div className="user-info">
            <div className="user-name">Admin User</div>
            <div className="user-role">Free Plan</div>
          </div>
        </div>
      </div>
    </aside>
  );
};
