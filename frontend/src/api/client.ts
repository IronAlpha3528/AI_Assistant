import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('access_token');
      // We could dispatch an event here to trigger logout in UI if needed
      window.dispatchEvent(new Event('unauthorized'));
    }
    return Promise.reject(error);
  }
);

export interface Workspace {
  id: string;
  name: string;
  description: string | null;
  created_at: string;
}

export interface Document {
  id: string;
  workspace_id: string;
  filename: string;
  status: string;
  created_at: string;
}

export interface Citation {
  document_id: string;
  document_name: string;
  excerpt: string;
  source_type: string;
}

export const authApi = {
  login: async (username: string, password: string) => {
    const formData = new URLSearchParams();
    formData.append('username', username);
    formData.append('password', password);
    const res = await apiClient.post('/auth/login', formData, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    });
    return res.data;
  },
  register: async (username: string, email: string, password: string) => {
    const res = await apiClient.post('/auth/register', { username, email, password });
    return res.data;
  },
  me: async () => {
    const res = await apiClient.get('/auth/me');
    return res.data;
  },
};

export const workspacesApi = {
  list: async (): Promise<Workspace[]> => {
    const res = await apiClient.get('/workspaces/');
    return res.data.workspaces;
  },
  create: async (name: string, description?: string): Promise<Workspace> => {
    const res = await apiClient.post('/workspaces/', { name, description });
    return res.data;
  },
};

export const documentsApi = {
  list: async (workspaceId: string): Promise<Document[]> => {
    const res = await apiClient.get(`/workspaces/${workspaceId}/documents/`);
    return res.data.documents;
  },
  upload: async (workspaceId: string, file: File): Promise<Document> => {
    const formData = new FormData();
    formData.append('file', file);
    const res = await apiClient.post(`/workspaces/${workspaceId}/documents/upload`, formData);
    return res.data;
  },
  delete: async (workspaceId: string, documentId: string): Promise<void> => {
    await apiClient.delete(`/workspaces/${workspaceId}/documents/${documentId}`);
  },
};

export interface SearchHit {
  content: string;
  metadata: {
    source?: string;
    page?: number;
    document_id?: string;
    chunk_id?: string;
    [key: string]: any;
  };
}

export interface SearchResponse {
  query_variants: string[];
  results: SearchHit[];
  total: number;
}

export const searchApi = {
  search: async (workspaceId: string, query: string, topK: number = 5): Promise<SearchResponse> => {
    const res = await apiClient.post('/search/', {
      workspace_id: workspaceId,
      query,
      top_k: topK,
    });
    return res.data;
  },
};

// We will handle the chat streaming via native fetch/EventSource instead of axios
// because axios doesn't support SSE (Server-Sent Events) streams natively in the browser well.
export const STREAM_URL = `${API_BASE_URL}/chat`;

