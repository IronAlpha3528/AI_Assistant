import { create } from 'zustand';
import { workspacesApi } from '../api/client';
import type { Citation, Workspace } from '../api/client';

export interface Message {
  id: string;
  role: 'user' | 'ai';
  content: string;
  citations?: Citation[];
}

interface ChatState {
  activeWorkspace: Workspace | null;
  conversationId: string | null;
  workspaces: Workspace[];
  messages: Message[];
  isLoading: boolean;
  isStreaming: boolean;
  useWebSearch: boolean;
  isSidebarOpen: boolean;
  
  // Actions
  fetchWorkspaces: () => Promise<void>;
  setActiveWorkspace: (workspace: Workspace | null) => void;
  setConversationId: (id: string | null) => void;
  setUseWebSearch: (use: boolean) => void;
  toggleSidebar: () => void;
  addMessage: (message: Message) => void;
  updateLastMessage: (contentChunk: string, citations?: Citation[]) => void;
  setStreaming: (isStreaming: boolean) => void;
  clearMessages: () => void;
  createWorkspace: (name: string) => Promise<void>;
}

export const useChatStore = create<ChatState>((set, get) => ({
  activeWorkspace: null,
  conversationId: null,
  workspaces: [],
  messages: [],
  isLoading: false,
  isStreaming: false,
  useWebSearch: false,
  isSidebarOpen: true,

  fetchWorkspaces: async () => {
    set({ isLoading: true });
    try {
      const workspaces = await workspacesApi.list();
      set({ workspaces });
      
      // Auto-select first workspace if none selected
      if (!get().activeWorkspace && workspaces.length > 0) {
        set({ activeWorkspace: workspaces[0] });
      }
    } catch (error) {
      console.error('Failed to fetch workspaces:', error);
    } finally {
      set({ isLoading: false });
    }
  },

  setActiveWorkspace: (workspace) => {
    set({ activeWorkspace: workspace, messages: [], conversationId: null });
  },

  setConversationId: (id) => {
    set({ conversationId: id });
  },

  setUseWebSearch: (use) => {
    set({ useWebSearch: use });
  },

  toggleSidebar: () => {
    set((state) => ({ isSidebarOpen: !state.isSidebarOpen }));
  },

  addMessage: (message) => {
    set((state) => ({ messages: [...state.messages, message] }));
  },

  updateLastMessage: (contentChunk, citations) => {
    set((state) => {
      const newMessages = [...state.messages];
      if (newMessages.length === 0) return state;
      
      const lastIdx = newMessages.length - 1;
      const lastMsg = newMessages[lastIdx];
      
      if (lastMsg.role === 'ai') {
        newMessages[lastIdx] = {
          ...lastMsg,
          content: lastMsg.content + contentChunk,
          citations: citations || lastMsg.citations,
        };
      }
      return { messages: newMessages };
    });
  },

  setStreaming: (isStreaming) => set({ isStreaming }),
  clearMessages: () => set({ messages: [] }),
  createWorkspace: async (name) => {
    try {
      const workspace = await workspacesApi.create(name);
      const currentWorkspaces = get().workspaces;
      set({ 
        workspaces: [...currentWorkspaces, workspace],
        activeWorkspace: workspace,
        conversationId: null,
        messages: []
      });
    } catch (error) {
      console.error('Failed to create workspace:', error);
    }
  },
}));
