# 🏗️ Enterprise AI Knowledge Assistant — Architecture Specification

This document provides a comprehensive technical architecture specification for the **Enterprise AI Knowledge Assistant**. It details the system design, core components, data flow pipelines, database schemas, and an explicit **Built vs. Planned (README.md) Correspondence Matrix**.

---

## 📐 1. High-Level Architecture Overview

The system is engineered as a modern, decoupled, full-stack enterprise RAG (Retrieval-Augmented Generation) and multi-agent system. It integrates a **Vite/React single-page application**, a **FastAPI asynchronous backend**, **PostgreSQL** for relational metadata and conversation persistence, **ChromaDB** for vector storage, **LangGraph** for stateful multi-step agent orchestration, and **Google Gemini LLM** for reasoning and response synthesis.

### 🌐 System Context Diagram

```mermaid
flowchart TB
    subgraph Client ["Frontend Layer (Vite + React + TypeScript)"]
        UI["React SPA Interface"]
        ZustandStore["Zustand State Store (chatStore)"]
        ApiClient["Axios API Client"]
        UI --> ZustandStore
        ZustandStore --> ApiClient
    end

    subgraph API ["Backend API Layer (FastAPI + Async Python)"]
        Router["FastAPI Router (/api/v1)"]
        WorkspacesAPI["Workspaces Endpoint"]
        DocsAPI["Documents Ingestion API"]
        ChatAPI["Chat & Stream API"]
        SearchAPI["Standalone Search API"]
        
        Router --> WorkspacesAPI
        Router --> DocsAPI
        Router --> ChatAPI
        Router --> SearchAPI
    end

    subgraph CoreServices ["Core Application Services"]
        IngestionService["Ingestion Subsystem (Loader, Chunker, Embedder)"]
        HybridRetriever["Hybrid Retriever (Vector + BM25 + Re-Ranker)"]
        AgentEngine["LangGraph State Machine (Query Rewrite, Router, Nodes)"]
    end

    subgraph DataStores ["Data & Storage Layer"]
        Postgres[(PostgreSQL DB: Relational Metadata & Memory)]
        Chroma[(ChromaDB: Vector Collections per Workspace)]
        FileSystem["Uploads Storage / Temp Files"]
    end

    subgraph ExternalServices ["External AI & Tools Integration"]
        GeminiLLM["Google Gemini API (LLM Engine)"]
        TavilySearch["Tavily Search API (Web Retrieval)"]
        HuggingFace["SentenceTransformers / Cross-Encoder Models"]
    end

    ApiClient -->|HTTP REST / SSE| Router
    DocsAPI --> IngestionService
    IngestionService --> FileSystem
    IngestionService --> HuggingFace
    IngestionService --> Chroma
    IngestionService --> Postgres

    ChatAPI --> AgentEngine
    AgentEngine --> HybridRetriever
    HybridRetriever --> Chroma
    HybridRetriever --> HuggingFace
    AgentEngine --> TavilySearch
    AgentEngine --> GeminiLLM
    AgentEngine --> Postgres

    SearchAPI --> HybridRetriever
```

---

## 🧱 2. Subsystem Architecture Breakdown

### 2.1 Frontend Subsystem (`/frontend`)
- **Framework & Tooling:** Vite 6, React 19, TypeScript, CSS Modules / Custom CSS.
- **State Management:** Zustand (`src/store/chatStore.ts`) manages current workspace context, active tab, conversation threads, search filters, and web search toggles.
- **API Transport:** Centralized Axios instance (`src/api/client.ts`) communicating with the `/api/v1` backend endpoints.
- **UI Components:**
  - `WorkspaceSidebar.tsx`: Sidebar navigation, workspace creation/switching modal.
  - `DocumentManager.tsx`: Multi-format file upload, document list, chunk inspector, and document deletion.
  - `ChatWindow.tsx` & `MessageBubble.tsx`: Real-time chat interface with streaming support, web search toggle, source citations, and query rewrite disclosure.
  - `SearchWindow.tsx`: Standalone hybrid search engine with query expansion visualization and search result score cards.
  - `AppLayout.tsx`: Top-level responsive layout container.

---

### 2.2 Backend API & Routing Layer (`/backend/app/api`)
- **Framework:** FastAPI 0.115 with Uvicorn ASGI web server.
- **Exception & CORS Handling:** Custom exception handlers for `SQLAlchemyError` and unhandled exceptions (`main.py`), and CORS middleware configured for Vite development servers.
- **API Endpoints (`/api/v1`):**
  - `/health`: System health and status check.
  - `/workspaces`: CRUD operations for workspace isolation.
  - `/documents`: File upload (`multipart/form-data`), URL ingestion (`/url`), document listing, and cascading deletion (deletes database record + vector embeddings).
  - `/chat`: Main RAG conversational endpoint executing the LangGraph agent and persisting message turns.
  - `/search`: Standalone hybrid retrieval endpoint returning re-ranked search results without conversational answer generation.

---

### 2.3 Document Ingestion Subsystem (`/backend/app/services/ingestion`)
Converts heterogeneous input files and web links into clean, indexed vector embeddings.

```mermaid
flowchart LR
    File["Input File / URL"] --> Loader["Loader Dispatcher (loader.py)"]
    Loader --> CleanText["Cleaned Plain Text"]
    CleanText --> Chunker["Recursive Chunker (chunker.py)"]
    Chunker --> Chunks["Text Chunks (1000 chars, 200 overlap)"]
    Chunks --> Embedder["HuggingFace Embedder (embedder.py)"]
    Embedder --> Vectors["384-dim Dense Embeddings"]
    Vectors --> Indexer["Indexer (indexer.py)"]
    Indexer --> ChromaDB[("ChromaDB Collection")]
    Indexer --> SQL[("PostgreSQL Document Table")]
```

- **Multi-Format Parsers (`loader.py`):**
  - `pypdf`: Extracts text per page from PDF files.
  - `python-docx`: Extracts paragraph text from `.docx` / `.doc`.
  - `python-pptx`: Extracts slide text shape-by-shape from presentations.
  - `pandas`: Renders `.xlsx`, `.xls`, `.csv` tabular data into structured text representations.
  - `BeautifulSoup` + `httpx`: Scrapes web URLs, stripping non-content tags (`<script>`, `<nav>`, `<footer>`).
  - Text loader for `.txt`, `.md` plain text files.
- **Chunking Engine (`chunker.py`):** Utilizes a format-aware chunking strategy via `LangChain`. Employs `MarkdownTextSplitter` for markdown files to respect header boundaries, and `RecursiveCharacterTextSplitter` with dynamic chunk sizing for plain text and tabular formats (e.g., preventing split rows in CSV/XLSX), while preserving metadata (page number, source filename).
- **Embedding & Indexing (`embedder.py`, `indexer.py`, `chroma.py`):** Generates dense embeddings using `sentence-transformers/all-MiniLM-L6-v2` and persists vectors into workspace-specific ChromaDB collections.

---

### 2.4 Hybrid Retrieval & Re-ranking Subsystem (`/backend/app/services/retrieval`)
Delivers high-precision, recall-optimized context retrieval by combining semantic search, keyword matching, and cross-encoder re-ranking.

```mermaid
flowchart TD
    Query["User Query"] --> QueryRewrite["Query Rewriter (LLM)"]
    QueryRewrite --> Variants["3 Query Variants"]
    
    subgraph ParallelRetrieval ["Parallel Retrieval Pass"]
        Variants --> VectorSearch["ChromaDB Vector Search (top-20 per variant)"]
        Variants --> BM25Search["PostgreSQL Full-Text Search (top-20 on corpus via tsvector)"]
    end
    
    VectorSearch --> Merge["Merge & Deduplicate Candidates"]
    BM25Search --> Merge
    
    Merge --> ReRanker["Cross-Encoder Re-Ranker (ms-marco-MiniLM-L-6-v2)"]
    ReRanker --> TopResults["Top-5 Final Context Chunks"]
```

- **Query Rewriting (`query_rewriter.py`):** Uses Gemini LLM to generate 2-3 search query variations from the original user prompt to maximize retrieval recall.
- **Hybrid Retrieval (`hybrid_retriever.py`):**
  - **Semantic Pass:** Queries ChromaDB for the top-20 dense vector matches across all query variants.
  - **Keyword Pass:** Executes a native PostgreSQL full-text search (`tsvector` with GIN index) over the entire document corpus for exact entity/code matches, ensuring highly scalable and accurate keyword retrieval.
- **Cross-Encoder Re-Ranking (`reranker.py`):** Reranks candidate chunks using `sentence-transformers/ms-marco-MiniLM-L-6-v2`, returning the top-5 highest-scoring relevant chunks.

---

### 2.5 Agentic AI & State Graph Subsystem (`/backend/app/services/agent`)
Built with **LangGraph**, orchestrating complex multi-step reasoning, routing, tool calling, and fallback behaviors.

```mermaid
stateDiagram-v2
    [*] --> QueryRewriteNode
    QueryRewriteNode --> RouterNode
    
    state RouterNode <<choice>>
    RouterNode --> RetrieveNode : Route == "docs"
    RouterNode --> WebSearchNode : Route == "web"
    RouterNode --> GenerateNode : Route == "direct"
    
    RetrieveNode --> GenerateNode
    WebSearchNode --> GenerateNode
    GenerateNode --> [*]
```

- **State Model (`state.py`):** `AgentState` tracks conversation messages, query variants, routing decisions, retrieved document chunks, web results, final answers, and citations.
- **Graph Pipeline Nodes (`graph.py`):**
  1. `query_rewrite_node`: Generates query expansion variants.
  2. `router_node`: Dynamically classifies intent (`docs`, `web`, `direct`) via LLM.
  3. `retrieve_node`: Executes hybrid retrieval and re-ranking for internal document knowledge.
  4. `web_search_node`: Calls Tavily Web Search tool (`tools/web_search.py`) when external context is required or selected.
  5. `generate_node`: Synthesizes final response using Gemini LLM, formatted with citations.
- **Conversational Memory Persistence (`memory.py`):** Integrates memory checkpointer (`MemorySaver` / Postgres saver) for thread state persistence.

---

### 2.6 Database & Persistence Subsystem (`/backend/app/models`, `/backend/app/core`)
- **Relational DB:** PostgreSQL managed via Async `SQLAlchemy` 2.0 ORM and `Alembic` schema migrations.
- **Entities:**
  - `Workspace` (`workspace.py`): Multi-tenant environment isolation (`id`, `name`, `description`, `created_at`).
  - `Document` (`document.py`): Metadata tracking for uploaded files (`id`, `workspace_id`, `name`, `file_type`, `file_path`, `file_size`, `status`).
  - `Conversation` & `Message` (`conversation.py`): Chat session history and individual message turns with citations.
- **Vector DB:** ChromaDB client (`core/chroma.py`) creating isolated vector collections named `workspace_<workspace_id>`.

---

## 📊 3. Correspondence Matrix: Built Architecture vs. README.md Roadmap

This section maps the existing codebase implementation against the project roadmap specified in `README.md` and `Enterprise_AI_Knowledge_Assistant_Features.md`.

| Architecture Module | README / Spec Requirement | Implementation Status | Implementation Location in Codebase |
| :--- | :--- | :--- | :--- |
| **Workspace Management** | Segregated workspaces for multi-tenant context isolation | ✅ **Built** | `models/workspace.py`<br>`api/v1/workspaces.py`<br>`WorkspaceSidebar.tsx` |
| **Multi-Format Document Ingestion** | Support for PDF, DOCX, PPTX, XLSX, CSV, TXT, MD, Web URLs | ✅ **Built** | `services/ingestion/loader.py`<br>`services/ingestion/chunker.py`<br>`api/v1/documents.py` |
| **Vector Storage & Embeddings** | SentenceTransformers embeddings & ChromaDB indexing | ✅ **Built** | `core/chroma.py`<br>`services/ingestion/embedder.py`<br>`services/ingestion/indexer.py` |
| **Hybrid Retrieval & Search** | Vector + BM25 keyword search, query rewriting, Cross-Encoder re-ranking | ✅ **Built** | `services/retrieval/hybrid_retriever.py`<br>`services/retrieval/query_rewriter.py`<br>`services/retrieval/reranker.py` |
| **LangGraph Agent Engine** | StateGraph workflow with routing (docs/web/direct) & memory | ✅ **Built** | `services/agent/graph.py`<br>`services/agent/state.py`<br>`services/agent/memory.py` |
| **Web Search Integration** | Live Tavily web search fallback | ✅ **Built** | `services/agent/tools/web_search.py` |
| **Frontend UI Dashboard** | React + Vite UI with Chat, Document Manager, Search, Sidebar | ✅ **Built** | `frontend/src/components/*`<br>`frontend/src/store/chatStore.ts` |
| **Relational Database** | Async PostgreSQL with SQLAlchemy & Alembic migrations | ✅ **Built** | `core/database.py`<br>`models/*`<br>`migrations/` |
| **User Authentication & RBAC** | JWT Auth (`/auth/login`, `/auth/register`), User models, bcrypt, RBAC permissions | ⏳ **Pending** *(Phase 1 Roadmap)* | Planned for `api/v1/auth.py`, `models/user.py` |
| **Multimodal Processing** | Speech-to-text (Whisper), Video summarization, Image OCR/Vision AI | ⏳ **Pending** *(Phase 7 Roadmap)* | Planned for `services/multimodal/` |
| **Document Intelligence** | Auto-generated Executive Summaries, Key Topics, FAQ, Action Items, Timelines | ⏳ **Pending** *(Phase 4 Roadmap)* | Planned for `services/intelligence/` |
| **Code & SQL Sandboxes** | Python execution sandbox, Text-to-SQL tool, Math calculator tool | ⏳ **Pending** *(Phase 6 Roadmap)* | Planned for `services/agent/tools/sandbox.py` |
| **Analytics & Admin Dashboard** | Storage metrics, usage charts, admin model config, API key manager | ⏳ **Pending** *(Phase 8 Roadmap)* | Planned for `api/v1/admin.py`, `components/admin/` |
| **Knowledge Graph (GraphRAG)** | Graph visualization of entity & topic relationships | ⏳ **Pending** *(Phase 10 / Stretch)* | Planned for `services/graph/` |

---

## 📁 4. Repository Directory & Architectural Mapping

```
AI_Assistant/
├── README.md                                    # Project documentation & roadmap
├── Enterprise_AI_Knowledge_Assistant_Features.md# Detailed feature specifications
├── docker-compose.yml                           # Container orchestration (PostgreSQL)
├── ARCHITECTURE.md                              # System Architecture Specification (This File)
├── backend/                                     # FastAPI Asynchronous Backend
│   ├── alembic.ini                              # Alembic migration configuration
│   ├── requirements.txt                         # Python backend dependencies
│   ├── app/
│   │   ├── main.py                              # FastAPI initialization & middleware
│   │   ├── api/v1/                              # REST API Route Handlers
│   │   │   ├── chat.py                          # Chat endpoint invoking LangGraph agent
│   │   │   ├── documents.py                     # Document upload & ingestion endpoint
│   │   │   ├── health.py                        # Health check endpoint
│   │   │   ├── search.py                        # Standalone search endpoint
│   │   │   └── workspaces.py                    # Workspace CRUD endpoints
│   │   ├── core/                                # System Configuration & Infrastructure
│   │   │   ├── chroma.py                        # ChromaDB client initialization
│   │   │   ├── config.py                        # Pydantic environment settings
│   │   │   ├── database.py                      # Async SQLAlchemy engine setup
│   │   │   └── lifespan.py                      # Application startup/shutdown lifespan
│   │   ├── models/                              # SQLAlchemy Relational ORM Models
│   │   │   ├── conversation.py                  # Conversation & Message DB tables
│   │   │   ├── document.py                      # Document metadata DB table
│   │   │   └── workspace.py                     # Workspace DB table
│   │   ├── schemas/                             # Pydantic Data Transfer Objects (DTOs)
│   │   │   ├── chat.py                          # Request/Response schemas for chat
│   │   │   ├── document.py                      # Document schemas
│   │   │   ├── search.py                        # Standalone search schemas
│   │   │   └── workspace.py                     # Workspace schemas
│   │   └── services/                            # Core Business & AI Logic
│   │       ├── llm.py                           # Gemini LLM factory
│   │       ├── agent/                           # LangGraph Agent Engine
│   │       │   ├── graph.py                     # StateGraph definition & nodes
│   │       │   ├── state.py                     # Agent state data structures
│   │       │   ├── memory.py                    # Postgres memory saver checkpointer
│   │       │   └── tools/                       # Agent Tools
│   │       │       ├── file_ops.py              # File management tool
│   │       │       └── web_search.py            # Tavily API web search tool
│   │       ├── ingestion/                       # Ingestion Subsystem
│   │       │   ├── loader.py                    # Multi-format document loader
│   │       │   ├── chunker.py                   # Recursive text splitting logic
│   │       │   ├── embedder.py                  # SentenceTransformer embedder
│   │       │   └── indexer.py                   # Ingestion workflow orchestrator
│   │       └── retrieval/                       # Retrieval & Re-ranking Subsystem
│   │           ├── hybrid_retriever.py          # Dual Vector + BM25 retriever
│   │           ├── query_rewriter.py            # LLM-based query expansion
│   │           ├── reranker.py                  # Cross-Encoder re-ranker
│   │           └── retriever.py                 # Core vector retrieval interface
└── frontend/                                    # Vite + React + TypeScript Frontend
    ├── package.json                             # Frontend dependencies
    ├── vite.config.ts                           # Vite build configuration
    └── src/
        ├── App.tsx                              # App component root
        ├── main.tsx                             # React entrypoint
        ├── api/client.ts                        # Axios API client setup
        ├── store/chatStore.ts                   # Zustand application state store
        └── components/                          # Modular React UI Components
            ├── chat/                            # Chat Window & Message Bubbles
            ├── documents/                       # Document Manager & Upload UI
            ├── layout/                          # App Shell & Navigation Layout
            ├── search/                          # Standalone Hybrid Search UI
            └── sidebar/                         # Workspace Switcher Sidebar
```

---

## 🔄 5. Key Operational Data Flows

### 5.1 End-to-End RAG Chat & Agent Query Sequence

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Frontend as React SPA (ChatWindow)
    participant API as FastAPI (/api/v1/chat)
    participant Graph as LangGraph Agent (graph.py)
    participant Rewriter as Query Rewriter
    participant Router as Query Router
    participant Hybrid as Hybrid Retriever
    participant Chroma as ChromaDB
    participant ReRanker as Cross-Encoder
    participant Tavily as Tavily Web API
    participant LLM as Google Gemini API
    participant DB as PostgreSQL DB

    User->>Frontend: Submit prompt ("Summarize project architecture")
    Frontend->>API: POST /api/v1/chat {workspace_id, prompt, use_web_search}
    API->>Graph: Execute get_compiled_graph().ainvoke(state)
    
    Graph->>Rewriter: query_rewrite_node
    Rewriter->>LLM: Generate query variants
    LLM-->>Rewriter: Return 3 search variants
    
    Graph->>Router: router_node
    Router->>LLM: Classify intent ("docs", "web", or "direct")
    LLM-->>Router: Classified Route ("docs")
    
    alt Route == "docs"
        Graph->>Hybrid: retrieve_node(variants)
        Hybrid->>Chroma: Vector search (top-20 hits)
        Hybrid->>DB: PostgreSQL full-text search (top-20 hits via tsvector)
        Hybrid->>ReRanker: Re-rank merged hits
        ReRanker-->>Hybrid: Top-5 re-ranked chunks
        Hybrid-->>Graph: Return context chunks
    else Route == "web"
        Graph->>Tavily: web_search_node(query)
        Tavily-->>Graph: Return web search results
    end

    Graph->>LLM: generate_node(system_prompt + context + history)
    LLM-->>Graph: Synthesized Answer + Citations
    
    Graph->>DB: Save Message turn & Update Checkpoint State
    Graph-->>API: Return final response payload
    API-->>Frontend: HTTP JSON Response {answer, citations, route}
    Frontend-->>User: Render formatted markdown answer & citation tags
```

---

## 🛡️ 6. Reliability, Performance & Future Architectural Principles

1. **Workspace Isolation:** Every workspace maintains dedicated ChromaDB vector collections (`workspace_<id>`) and relational schema foreign keys to prevent data leakage between projects.
2. **State Machine Scalability:** LangGraph's state graph architecture allows seamless addition of new nodes (e.g., Python execution sandbox, OCR parser, or SQL querying tools) without rewriting existing RAG execution pipelines.
3. **Hybrid Search Efficiency:** Pre-filtering candidate chunks via dual vector + BM25 passes before executing the cross-encoder ensures low latency while maximizing hit recall.
4. **Resilient Error Fallbacks:** Routers and retrievers gracefully fall back to safe defaults (e.g., defaulting to internal document search if router LLM fails) to ensure service uptime.
