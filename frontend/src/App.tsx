
import { Routes, Route } from 'react-router-dom';
import { AppLayout } from './components/layout/AppLayout';
import { ChatWindow } from './components/chat/ChatWindow';
import { DocumentManager } from './components/documents/DocumentManager';
import { SearchWindow } from './components/search/SearchWindow';

function App() {
  return (
    <Routes>
      <Route path="/" element={<AppLayout />}>
        <Route index element={<ChatWindow />} />
        <Route path="documents" element={<DocumentManager />} />
        <Route path="search" element={<SearchWindow />} />
      </Route>
    </Routes>
  );
}

export default App;

