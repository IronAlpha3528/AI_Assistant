import React, { useEffect } from 'react';
import { Outlet } from 'react-router-dom';
import { WorkspaceSidebar } from '../sidebar/WorkspaceSidebar';
import { useChatStore } from '../../store/chatStore';
import './layout.css';

export const AppLayout: React.FC = () => {
  const fetchWorkspaces = useChatStore((state) => state.fetchWorkspaces);
  const isSidebarOpen = useChatStore((state) => state.isSidebarOpen);

  useEffect(() => {
    fetchWorkspaces();
  }, [fetchWorkspaces]);

  return (
    <div className={`app-container ${!isSidebarOpen ? 'sidebar-closed' : ''}`}>
      <WorkspaceSidebar />
      <main className="main-content">
        <Outlet />
      </main>
    </div>
  );
};
