
import { Routes, Route } from 'react-router-dom';
import { AppLayout } from './components/layout/AppLayout';
import { ChatWindow } from './components/chat/ChatWindow';
import { DocumentManager } from './components/documents/DocumentManager';
import { SearchWindow } from './components/search/SearchWindow';

import { ProtectedRoute } from './components/auth/ProtectedRoute';
import { Login } from './components/auth/Login';
import { Register } from './components/auth/Register';
import { useEffect } from 'react';
import { useAuthStore } from './store/authStore';

function App() {
  const checkToken = useAuthStore((state) => state.checkToken);
  const logout = useAuthStore((state) => state.logout);

  useEffect(() => {
    checkToken();

    const handleUnauthorized = () => {
      logout();
    };
    window.addEventListener('unauthorized', handleUnauthorized);
    
    return () => {
      window.removeEventListener('unauthorized', handleUnauthorized);
    };
  }, [checkToken, logout]);

  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route element={<ProtectedRoute />}>
        <Route path="/" element={<AppLayout />}>
          <Route index element={<ChatWindow />} />
          <Route path="documents" element={<DocumentManager />} />
          <Route path="search" element={<SearchWindow />} />
        </Route>
      </Route>
    </Routes>
  );
}

export default App;

