# NEXUS — Secure Enterprise Knowledge Retrieval System

![Python 3.12](https://img.shields.io/badge/Python-3.12-blue.svg)
![React 19](https://img.shields.io/badge/React-19-61dafb.svg)
![Vite 7](https://img.shields.io/badge/Vite-7-646cff.svg)
![License MIT](https://img.shields.io/badge/License-MIT-green.svg)
![Architecture](https://img.shields.io/badge/Architecture-RAG%20%2B%20RBAC-orange.svg)

> A Role-Based Access Controlled (RBAC) Retrieval-Augmented Generation (RAG) platform for enterprise document intelligence, combining local neural inference with vector search and server-side security authorization.

---

## Table of Contents

- [1. Project Overview](#1-project-overview)
- [2. Problem Statement](#2-problem-statement)
- [3. Key Objectives](#3-key-objectives)
- [4. Verified Implementation vs. Planned Features](#4-verified-implementation-vs-planned-features)
- [5. Technology Stack](#5-technology-stack)
- [6. Architecture Overview](#6-architecture-overview)
- [7. Project Directory Structure](#7-project-directory-structure)
- [8. System Requirements & Prerequisites](#8-system-requirements--prerequisites)
- [9. Installation & Setup](#9-installation--setup)
- [10. Environment Configuration](#10-environment-configuration)
- [11. Ollama Model Setup](#11-ollama-model-setup)
- [12. Pinecone Vector DB Configuration](#12-pinecone-vector-db-configuration)
- [13. Running the Application](#13-running-the-application)
- [14. Automated Testing](#14-automated-testing)
- [15. Security & RBAC Enforcement](#15-security--rbac-enforcement)
- [16. Capturing Application Screenshots](#16-capturing-application-screenshots)
- [17. Known Limitations](#17-known-limitations)
- [18. Troubleshooting Guide](#18-troubleshooting-guide)
- [19. Contributing](#19-contributing)
- [20. License](#20-license)

---

## 1. Project Overview

**NEXUS** is an enterprise-grade document intelligence and retrieval platform engineered to securely index, search, and synthesize knowledge across organizational hierarchies. NEXUS addresses the challenge of deploying Retrieval-Augmented Generation (RAG) in corporate settings by enforcing strict **Role-Based Access Control (RBAC)** at the vector retrieval layer, API boundary, and document storage level.

---

## 2. Problem Statement

Standard generative AI and RAG architectures suffer from a critical security vulnerability: **flat access models**. When an organization indexes private documents (such as executive compensation, HR disciplinary records, or intellectual property) into a centralized vector database, standard LLM query pipelines do not differentiate between an intern, a standard employee, and a C-level executive. A user can easily prompt or jailbreak the LLM to expose sensitive institutional data.

---

## 3. Key Objectives

1. **Role-Enforced Ingestion**: Classify and tag document chunks with immutable security metadata upon ingestion (`manager` vs. `employee`).
2. **Deterministic Retrieval Firewalls**: Apply server-verified security filters to Pinecone vector queries so that restricted chunks never enter the LLM prompt context for unauthorized roles.
3. **Anti-Spoofing Identity Verification**: Authoritatively derive caller roles from server-side user registries, rejecting client-side header or payload tampering.
4. **Multi-Format Document Parsing**: Support text extraction from enterprise document formats: PDF, DOCX, TXT, PPTX, XLSX, and XLS.
5. **Streaming & Auditing**: Stream generated answers via Server-Sent Events (SSE) while preserving an audit trail of queries and access attempts.

---

## 4. Verified Implementation vs. Planned Features

To maintain complete engineering integrity, the table below clearly differentiates features that have been implemented and verified from future roadmap items:

| Feature | Category | Implementation Status | Verification Method |
|---|---|---|---|
| **Multi-Format Ingestion** | Document Processing | ✅ **Verified** | Parsed DOCX (27k chars) & PDF (12 pages) via LangChain loaders |
| **Server-Side Role Resolution** | Security & RBAC | ✅ **Verified** | Server registry resolves roles; anti-spoofing tests pass |
| **Document View & List Protection** | Security & RBAC | ✅ **Verified** | HTTP 403 on unauthorized file views; role-filtered lists |
| **Input Validation** | API Safety | ✅ **Verified** | Empty, whitespace, and malformed queries return HTTP 400 |
| **Audit Logging** | Compliance | ✅ **Verified** | Query events, timestamps, and spoofing alerts logged to JSON |
| **Real-time SSE Streaming** | Response Delivery | ✅ **Verified** | Flask `stream_with_context` with browser `ReadableStream` |
| **Production Frontend Build** | Client UI | ✅ **Verified** | Vite 7 production bundle built with 0 ESLint errors |
| **Live Local LLM Generation** | AI Inference | ⚠️ **Integration Dependent** | Requires local Ollama service running (`ollama serve`) |
| **Live Cloud Vector Search** | Vector Indexing | ⚠️ **Credential Dependent** | Requires user-provided Pinecone API key in `.env` |
| **OAuth2 / OIDC / SAML** | Identity Management | 📋 *Planned* | Future roadmap item for single sign-on integration |
| **Local Vector DB (ChromaDB)** | Air-Gapped Residency | 📋 *Planned* | Alternative to cloud-hosted Pinecone |

---

## 5. Technology Stack

| Layer | Component | Specification | Description |
|---|---|---|---|
| **Frontend** | React 19, Vite 7 | Modern React SPA | Interactive UI with real-time token streaming |
| **Styling** | Tailwind CSS 3 | Utility-first CSS | Responsive dark-mode interface |
| **Icons** | Lucide React | SVG icon set | Enterprise iconography |
| **Backend API** | Flask 3.1, Python 3.12 | RESTful WSGI | Routing, RBAC authorization, and streaming endpoints |
| **CORS** | Flask-CORS 6.0 | Cross-Origin middleware | Controlled API access and exposed headers |
| **AI Orchestration** | LangChain 1.4 | RAG Framework | Text splitting, prompt engineering, output parsing |
| **Local LLM** | Ollama (`llama3`) | 8B parameter model | On-premises neural response generation |
| **Embeddings** | Ollama (`nomic-embed-text`) | 768-dim dense vectors | Semantic vectorization of document chunks |
| **Vector Database** | Pinecone (`nexus-db`) | Cloud vector index | Cosine similarity search with metadata filtering |
| **Document Parsers** | `pypdf`, `docx2txt`, `python-pptx`, `openpyxl`, `xlrd` | Native file libraries | Native text extraction across 6 formats |

---

## 6. Architecture Overview

### Component Workflow

```
                                 ┌───────────────────────────────────┐
                                 │         React 19 Frontend         │
                                 │ (Neural Chat, Ingestion, Audits)  │
                                 └─────────────────┬─────────────────┘
                                                   │ HTTP / SSE Stream
                                                   ▼
                                 ┌───────────────────────────────────┐
                                 │         Flask Backend API         │
                                 │  ┌─────────────────────────────┐  │
                                 │  │  Server-Side RBAC Firewall  │  │
                                 │  │  (Identity via users.json)  │  │
                                 │  └──────────────┬──────────────┘  │
                                 └─────────────────┼─────────────────┘
                                                   │
                         ┌─────────────────────────┴─────────────────────────┐
                         │                                                   │
                         ▼                                                   ▼
             ┌───────────────────────┐                           ┌───────────────────────┐
             │      Ollama LLM       │                           │  Pinecone Vector DB   │
             │   ('llama3' Local     │                           │   ('nexus-db' Index)  │
             │   8B Neural Engine)   │                           │  [Metadata Filtered]  │
             └───────────────────────┘                           └───────────────────────┘
```

### Data Residency & Privacy Notice

> [!IMPORTANT]
> While Ollama runs neural models **locally on your host hardware**, **Pinecone is an external, cloud-hosted vector database service**. Storing document embeddings in Pinecone transmits vectorized text representations and metadata across the network to Pinecone infrastructure. For strictly air-gapped or confidential on-premises environments, replace Pinecone with an on-premises vector database (such as ChromaDB or Qdrant).

---

## 7. Project Directory Structure

```
NEXUS-Secure-Enterprise-Knowledge-Retrieval/
├── .env.example                 # Environment variable template (safe for VCS)
├── .gitignore                   # Excludes secrets, venvs, node_modules, logs, uploads
├── LICENSE                      # MIT Open-Source License
├── README.md                    # Repository documentation
├── backend/
│   ├── .env                     # Local environment file (ignored by Git)
│   ├── app.py                   # Main Flask API server with RBAC middleware
│   ├── document_metadata.json   # Document security classification mappings
│   ├── ingestion.py             # Multi-format document text extraction & chunking
│   ├── requirements.txt         # Pinned Python package dependencies
│   ├── reset.py                 # Index reset utility
│   ├── search.py                # Standalone semantic search test script
│   ├── status.py                # Pinecone index status monitor
│   ├── test_server.py           # Manual HTTP test script
│   └── test_suite.py            # Comprehensive automated unit & RBAC test suite
└── frontend/
    ├── README.md                # Frontend architecture and scripts guide
    ├── eslint.config.js         # ESLint configuration
    ├── index.html               # SPA HTML entry point
    ├── package.json             # NPM package manifest with cross-platform scripts
    ├── package-lock.json        # NPM dependency lockfile
    ├── postcss.config.js        # PostCSS configuration for Tailwind
    ├── tailwind.config.js       # Tailwind CSS design system configuration
    ├── vite.config.js           # Vite build and development configuration
    └── src/
        ├── App.css              # Application styling
        ├── App.jsx              # Main React SPA component
        ├── index.css            # Tailwind directives
        └── main.jsx             # React DOM root mounting
```

---

## 8. System Requirements & Prerequisites

### System Requirements
- **OS**: Windows 10/11, macOS 12+, or Ubuntu 20.04+
- **Memory**: Minimum 8 GB RAM (16 GB recommended for running local 8B LLM)
- **Disk Storage**: At least 10 GB free space for Ollama models
- **GPU (Optional)**: NVIDIA GPU with CUDA support for accelerated local inference

### Prerequisites
- **Python**: 3.10, 3.11, or 3.12
- **Node.js**: 18.x, 20.x, or 22.x LTS
- **Git**: 2.30+
- **Ollama**: Download from [ollama.com](https://ollama.com/) (for live local LLM inference)
- **Pinecone Account**: Free API key from [pinecone.io](https://www.pinecone.io/) (for cloud vector storage)

---

## 9. Installation & Setup

### 1. Clone the Repository
```bash
git clone https://github.com/Mukilan029/NEXUS-Secure-Enterprise-Knowledge-Retrieval.git
cd NEXUS-Secure-Enterprise-Knowledge-Retrieval
```

### 2. Backend Setup
Create an isolated Python virtual environment:

```bash
cd backend
python -m venv venv

# Activate virtual environment:
# On Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# On Linux / macOS:
source venv/bin/activate

# Install dependencies:
pip install -r requirements.txt
```

### 3. Frontend Setup
```bash
cd ../frontend
npm install
npm run build
```

---

## 10. Environment Configuration

Create your local `.env` file from the provided template:

```bash
# In the backend directory:
cp ../.env.example .env
```

Configure `backend/.env`:
```env
# Pinecone Configuration
PINECONE_API_KEY=your_actual_pinecone_api_key_here
PINECONE_INDEX_NAME=nexus-db

# Ollama Model Configuration
EMBEDDING_MODEL=nomic-embed-text
GEN_MODEL=llama3

# Optional: Set to true for isolated testing without live Ollama/Pinecone
MOCK_AI_MODE=false
```

> [!WARNING]
> Never commit `backend/.env` or any file containing real API keys to version control. The repository `.gitignore` is configured to prevent accidental staging of `.env` files.

---

## 11. Ollama Model Setup

1. Start the Ollama background daemon:
   ```bash
   ollama serve
   ```
2. Pull the required models:
   ```bash
   # Dense vector embedding model (approx. 274 MB)
   ollama pull nomic-embed-text

   # Generative language model (approx. 4.7 GB)
   ollama pull llama3
   ```
3. Confirm installation:
   ```bash
   ollama list
   ```

---

## 12. Pinecone Vector DB Configuration

1. Log into your [Pinecone Console](https://app.pinecone.io/).
2. Create an index with the following specifications:
   - **Index Name**: `nexus-db`
   - **Dimensions**: `768` (must match `nomic-embed-text` output)
   - **Metric**: `cosine`
3. Copy your API key into `backend/.env`.

---

## 13. Running the Application

### Option A: Production Mode (Recommended)
Flask serves both the REST API and the compiled React SPA from `frontend/dist`:

```bash
cd backend
python app.py
```
Open **`http://127.0.0.1:5001/`** in your browser.

### Option B: Development Mode (Hot Reload)
Run the backend and frontend concurrently:

**Terminal 1 (Backend API):**
```bash
cd backend
python app.py
```

**Terminal 2 (Frontend Dev Server):**
```bash
cd frontend
npm run dev
```
Open **`http://localhost:5173/`** in your browser.

---

## 14. Automated Testing

Run the comprehensive test suite to verify ingestion, API routes, and RBAC security:

```bash
cd backend
python test_suite.py
```

### Verified Test Suite Results (13/13 Passing)

```
==================================================
RUNNING NEXUS COMPREHENSIVE AUTOMATED TEST SUITE
==================================================
  [PASS] Chunking: 12 chunks created with security metadata preserved.
  [PASS] DOCX Extraction: 27047 characters extracted.
  [PASS] PDF Extraction: 12 pages loaded.
  [PASS] Known user role verification.
  [PASS] Role spoofing defense: privilege escalation blocked.
  [PASS] Unknown and empty identities strictly default to lowest privilege.
  [PASS] Audit logging: query event recorded with user and role.
  [PASS] Casual chat shortcut responds properly.
  [PASS] Document listing RBAC: manager documents hidden from employee list.
  [PASS] Document view RBAC: unauthorized document view blocked (403), authorized permitted (200).
  [PASS] Query input validation: empty and malformed queries rejected with 400.
  [PASS] Audit logs RBAC: unauthorized access denied (403), manager permitted (200).
  [PASS] Root endpoint response 200.
==================================================
Tests run: 13 | Failures: 0 | Errors: 0 | Skipped: 0
==================================================
```

---

## 15. Security & RBAC Enforcement

### 1. Zero Trust on Client Role Claims
In naive implementations, clients send `{ "role": "manager" }`, allowing trivial privilege escalation. NEXUS enforces **server-side role derivation**:
- The client provides its identity credentials (`username`).
- The backend resolves the authentic role against `users.json`.
- If an employee attempts to claim `manager`, the server forcibly downgrades the role to `employee` and records a security incident in the audit logs.

### 2. Retrieval-Layer Firewall
Pinecone vector searches apply deterministic metadata filters:
- **Employee Filter**: `{"role": "employee"}`
- **Manager Filter**: `{"role": {"$in": ["manager", "employee"]}}`
This guarantees that confidential manager document chunks are physically eliminated by the vector index before prompt assembly.

### 3. Document Storage & Endpoint Authorization
- `GET /documents`: Employees see only employee-accessible files.
- `GET /documents/view/<filename>`: Direct preview or download of manager-classified documents by unauthorized users returns HTTP 403 Forbidden.
- `DELETE /documents/<filename>` & `POST /documents/bulk_delete`: Restricted strictly to verified managers.
- `GET /logs`: System audit logs accessible only to managers.

### Default Institutional Accounts

| Username | Password | Role | Permissions |
|---|---|---|---|
| `Mukilan` | `admin123` | `manager` | Full Access: Query, Ingestion, Deletion, Audit Logs, Team Management |
| `admin` | `admin123` | `manager` | Full Access |
| `Employee1` | `emp123` | `employee` | Standard Access: Query public docs, View public docs |
| `sriram` | `emp123` | `employee` | Standard Access |

---

## 16. Capturing Application Screenshots

To add UI screenshots to your repository without exposing private information:

1. **Neural Chat View**:
   - Log in as `Employee1`.
   - Ask a general query (e.g., *"What is covered in Module 3?"*).
   - Capture the response showing streaming markdown and source attribution chips.
2. **Dataset Ingestion View**:
   - Log in as `Mukilan` (Manager).
   - Navigate to the **Knowledge Base** tab showing the multi-format drag-and-drop zone and indexed file list.
3. **Audit Log View**:
   - As a Manager, open **System Logs** to display the timestamped audit table.
4. **Privacy Precautions**:
   - Ensure no real employee names, private company documents, or API keys are visible on screen before taking screenshots.
   - Save screenshots to a `docs/images/` directory and reference them using relative links.

---

## 17. Known Limitations

1. **Cloud Vector Hosting**: While Ollama runs locally, Pinecone requires cloud internet connectivity. For fully disconnected or air-gapped deployments, an on-premises vector database is required.
2. **Session Depth**: Current authentication uses session-level username verification designed for institutional demonstration. Production environments should integrate OAuth2/OIDC, SAML 2.0, or LDAP with signed JWT bearer tokens.
3. **LLM VRAM Footprint**: Running `llama3` locally requires approximately 5 to 6 GB of dedicated GPU VRAM (or adequate CPU thread allocation).

---

## 18. Troubleshooting Guide

| Issue | Root Cause | Solution |
|---|---|---|
| `AI Engine Offline (503)` | Ollama service is not running | Run `ollama serve` in a terminal window. |
| `(401) Invalid API key` | Missing or invalid Pinecone key | Add your Pinecone key to `backend/.env`. |
| `Access Denied (403)` | Attempting manager action with employee role | Log in with manager credentials (`Mukilan` or `admin`). |
| `Frontend Not Found` | Static production bundle not generated | Run `npm run build` in the `frontend/` directory. |
| `Query cannot be empty (400)` | Blank query submitted | Provide a non-empty text prompt. |

---

## 19. Contributing

Contributions are welcome. Please follow these steps:

1. Fork the repository.
2. Create a feature branch: `git checkout -b feature/your-feature-name`.
3. Ensure all tests pass: `python backend/test_suite.py` and `npm run lint`.
4. Commit your changes: `git commit -m "feat: add your feature description"`.
5. Push to your branch: `git push origin feature/your-feature-name`.
6. Open a Pull Request.

---

## 20. License

This project is licensed under the [MIT License](LICENSE).
