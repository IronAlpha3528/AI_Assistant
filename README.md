<div align="center">
  
# 🧠 Enterprise AI Knowledge Assistant

**A full-stack, multimodal generative AI system designed to empower organizations with deep, context-aware insights from internal documents and enterprise data.**

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115.5-009688.svg?logo=fastapi)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-Vite-61DAFB.svg?logo=react)](https://reactjs.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-336791.svg?logo=postgresql)](https://www.postgresql.org/)
[![Docker Compose](https://img.shields.io/badge/Docker-Compose-2496ED.svg?logo=docker)](https://www.docker.com/)

</div>

<br />

## 📖 Table of Contents
- [About The Project](#-about-the-project)
- [Key Capabilities](#-key-capabilities)
- [Technology Stack](#-technology-stack)
- [Development Phases & Roadmap](#-development-phases--roadmap)
- [Future Scope & Stretch Goals](#-future-scope--stretch-goals)
- [Getting Started](#-getting-started)
- [Contributing](#-contributing)
- [License](#-license)

---

## 🎯 About The Project

Enterprise AI Knowledge Assistant leverages the latest advancements in Large Language Models (LLMs), Vector Search, and Multi-Agent Orchestration. It enables seamless multi-document reasoning, automated workflow generation, and intelligent search capabilities out-of-the-box. Whether it's answering questions from 100-page PDFs, summarizing meetings, or reasoning across multiple sources—this assistant is built to handle complex enterprise demands.

---

## 🚀 Key Capabilities

### 👥 1. User & Workspace Management
* **Role-based Access Control (RBAC):** Secure user registration and login with Admin/User privileges.
* **Contextual Workspaces:** Segregated workspaces to manage projects and data contextually.

### 📚 2. Comprehensive Knowledge Base
* **Multi-Format Ingestion:** Support for PDFs, Word documents, PowerPoint presentations, CSVs, Excel, Markdown/Text files, images, audio, video, and web URLs.
* **Automated Processing:** Seamless text extraction, semantic chunking, and embedding generation prior to vector database indexing.

### 🔍 3. Smart Semantic Search & Document Intelligence
* **Hybrid Retrieval:** Blends natural language semantic search with keyword searches and metadata filtering.
* **Automated Insights:** Automatically generates executive summaries, key topics, named entities, action items, and timelines.
* **Verifiable Citations:** Pinpoint accuracy with source document tracking, page numbers, and supporting excerpts for every AI claim.

### 🧠 4. Advanced AI Chat & Reasoning
* **Conversational Memory:** Remembers past discussions for continuous context preservation.
* **Multi-Document Reasoning:** Cross-references information and compares multiple sources to synthesize answers.
* **Internet Search Integration:** Intelligently searches the web to supplement local knowledge dynamically.

### 🤖 5. Multi-modal AI & Agentic Capabilities
* **Images, Audio, and Video:** Diagram understanding, OCR, speech transcription, and video summarization.
* **Agentic Tools:** Multi-step planning, file search, local code execution (Python), SQL querying, and calculator integration.

### 📊 6. Analytics & Administration
* **Insights Dashboard:** Covers document storage, chat statistics, AI usage metrics, and popular documents.
* **Admin Control:** Complete control over permissions, API keys, and model configurations for system administrators.

---

## 🛠️ Technology Stack

| Component | Technologies |
| --- | --- |
| **Frontend** | Vite, React, TypeScript |
| **Backend** | Python, FastAPI, Uvicorn, SQLAlchemy (Async), Alembic |
| **Database** | PostgreSQL (with pgvector/relational data storage) |
| **AI & Orchestration** | LangChain, LangGraph, Google GenAI, Tavily (Web Search) |
| **Vector Database** | ChromaDB |
| **Document Processing** | PyPDF, pdfplumber, python-docx, beautifulsoup4, sentence-transformers |
| **Deployment** | Docker, Docker Compose |

---

## 🗺️ Development Phases & Roadmap

```mermaid
timeline
    title Project Implementation Roadmap
    Phase 1 : Auth & Frontend : User Management, UI Layout
    Phase 2 : Ingestion : Document Upload, Text Extraction, Embeddings
    Phase 3 : Core Chatbot : Basic RAG, Vector Search
    Phase 4 : Memory : Conversation History, Context Persistence
    Phase 5 : Advanced Retrieval : Query Rewriting, Hybrid Search, Re-ranking
    Phase 6 : Agentic AI : Tool Calling, Function Execution
    Phase 7 : Multimodal : Image OCR, Audio/Video Transcription
    Phase 8 : Admin & Analytics : Dashboards, User Analytics
    Phase 9 : Optimization : System Evaluation, Tracing
    Phase 10 : Deployment : External Integrations, Production Release
```

---

## 📋 Implementation Status & Remaining Tasks

Below is the breakdown of what has been implemented so far and what is **left to be implemented** in the project:

### ✅ Implemented Features
- [x] **Workspace Management**: Full CRUD API endpoints (`/workspaces`) and frontend workspace switcher sidebar.
- [x] **Core Document Ingestion**: Text extraction and chunking for PDF, DOCX, TXT, CSV, MD files, and Web URLs.
- [x] **Spreadsheet & Presentation Ingestion**: Parser support for `.pptx`, `.ppt`, `.xlsx`, and `.xls` formats using pandas and python-pptx.
- [x] **Vector Database & Embeddings**: Sentence-transformers embedding generation and persistent ChromaDB indexing/deletion.
- [x] **RAG Chat Engine & LangGraph Agent**: State graph orchestration, conversational memory persistence, and web search integration via Tavily.
- [x] **Hybrid Retrieval & Query Rewriting**: Combining vector similarity with BM25 keyword matching, LLM-based query expansion, and **Cross-Encoder Re-Ranking**.
- [x] **Standalone Search Engine**: Dedicated `/api/v1/search` endpoint and React UI with query expansion visualization.
- [x] **Frontend User Interface**: React + Vite UI components including Chat Window, Document Manager, Search Window, and Workspace Sidebar.
- [x] **Database Setup**: PostgreSQL database schema with Async SQLAlchemy and Alembic migration framework.

---

### ⏳ Remaining To Be Implemented

#### 🔐 1. User Authentication & Role-Based Access Control (RBAC)
- [ ] User Registration & Login endpoints (`/auth/login`, `/auth/register` with JWT tokens).
- [ ] User database model, password hashing (bcrypt), and session management.
- [ ] Role-Based Access Control (RBAC: Admin vs. Standard User permissions).
- [ ] Frontend Authentication UI (Login/Register modals, protected routes, and auth state management).

#### 🎙️ 2. Multimodal AI Processing
- [ ] **Audio Processing**: Speech-to-text transcription (Whisper / Gemini Audio) for meeting audio files.
- [ ] **Video Processing**: Transcript generation, timestamp extraction, and video content summarization.
- [ ] **Image OCR & Vision AI**: Diagram/chart analysis, OCR text extraction, and screenshot interpretation.

#### 📊 3. Document Intelligence & Auto-Summarization
- [ ] Automated generation of Executive Summaries, Key Topics, and Keywords upon upload.
- [ ] Named Entity Recognition (NER) & Important Dates / Timeline extraction.
- [ ] Action Items extraction and Frequently Asked Questions (FAQ) auto-generation per document.
- [ ] Dedicated Document Intelligence UI view tab in the frontend.

#### 🤖 4. Advanced Agent Tools & Execution Sandbox
- [ ] **Python Execution Tool**: Secure local Python execution sandbox for dynamic calculations and chart rendering.
- [ ] **SQL Querying Tool**: Text-to-SQL query generation against relational database tables.
- [ ] **Calculator & Math Tool**: Mathematical tool for multi-step numeric reasoning.
- [ ] **Multi-Step Automated Planner**: Extended agentic planning engine for multi-agent workflows.

#### 🔍 5. Search & Retrieval Enhancements
- [ ] Context Compression & token window optimization.

#### 📈 6. Analytics & Administrative Dashboard
- [ ] **Analytics Dashboard API & UI**: Storage metrics, document/chunk statistics, chat usage metrics, AI token tracking, and popular documents.
- [ ] **Admin Control Panel**: User management interface, API key management UI, LLM model selector, rate limits, and monitoring dashboard.

#### 📄 7. Report Generation & Workflow Automation
- [ ] Research Report & Meeting Summary generator engine (exportable to PDF / Markdown).
- [ ] Workflow Automation: Scheduled document summaries, recurring AI tasks, and email/webhook notifications.

#### 🌐 8. Knowledge Graph & Stretch Goals
- [ ] **GraphRAG**: Knowledge graph visualization of entity & topic relationships across documents.
- [ ] **Voice Conversations**: Real-time voice-to-voice interactive streaming chat interface.
- [ ] **Enterprise Connectors**: Integrations with GitHub, Google Drive, Slack, and Notion.
- [ ] **Collaborative Workspaces**: Real-time multi-user collaboration on reports and document sets.

#### 🛠️ 9. Testing, DevOps & Deployment
- [ ] Backend unit & integration test suite (Pytest).
- [ ] Frontend unit & component/E2E test suite (Vitest / Playwright).
- [ ] Full Docker containerization for Backend API and Frontend App in `docker-compose.yml`.
- [ ] CI/CD pipeline automation (GitHub Actions).

---

## 🔮 Future Scope & Stretch Goals

The AI Assistant is built with an extensible architecture, with several advanced capabilities mapped for future development:

1. **GraphRAG Integration:** Transitioning from pure vector-based RAG to Knowledge Graph-backed RAG to visualize relationships between documents, entities, and topics.
2. **Multi-Agent Collaboration:** Orchestrating multiple specialized AI agents that can debate, collaborate, and execute complex workflows autonomously.
3. **Voice Conversations:** Enabling real-time voice-to-voice interactive chats using native streaming audio APIs.
4. **Third-Party Integrations:** Deep synchronization with enterprise tools such as GitHub, Google Drive, Slack, and Notion to ingest context continuously.
5. **Collaborative Workspaces:** Real-time collaboration features for teams to work together on generated reports, document comparisons, and AI interactions.

---

## 📦 Getting Started

### Prerequisites
Make sure you have the following installed on your local machine:
* [Docker](https://www.docker.com/) & Docker Compose
* [Node.js](https://nodejs.org/) (v18+ recommended)
* [Python](https://www.python.org/) (v3.10+ recommended)
* PowerShell (for Windows environments)

### 1. Database Setup
The system relies on PostgreSQL. You can start the database instantly via Docker Compose:
```bash
docker-compose up -d
```

### 2. Environment Configuration
Create a `.env` file in the root directory (and `/backend` if required) containing your essential API keys:
```env
GOOGLE_API_KEY=your_google_genai_key
TAVILY_API_KEY=your_tavily_search_key
DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/ai_assistant_db
```

### 3. Starting the Application
**Backend:**
Launch the backend server which handles API requests, document processing, and AI orchestrations.
```powershell
.\start_backend.ps1
```

**Frontend:**
Launch the user interface to interact with the system.
```powershell
.\start_frontend.ps1
```

The application will be accessible at:
* **Frontend UI:** `http://localhost:5173`
* **Backend API (Swagger Docs):** `http://localhost:8000/docs`

---

## 🤝 Contributing
Contributions, issues, and feature requests are welcome! 
Feel free to check out the issues page if you want to contribute.

## 📄 License
This project is proprietary and confidential. All rights reserved.
