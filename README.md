# NEXUS — Secure Enterprise Knowledge Retrieval System

> A Role-Based Access Controlled (RBAC) Retrieval-Augmented Generation (RAG) platform for enterprise document intelligence, combining local neural inference with vector search and server-side security authorization.

---

## 1. Project Overview

**NEXUS** is an enterprise-grade document intelligence and retrieval platform engineered to securely index, search, and synthesize knowledge across organizational hierarchies. NEXUS addresses the challenge of deploying Retrieval-Augmented Generation (RAG) in corporate settings by enforcing strict **Role-Based Access Control (RBAC)** at the vector retrieval layer, API boundary, and document storage level.

---

## 2. Problem Statement

Standard generative AI and RAG architectures suffer from a critical security flaw: **flat access models**. When an organization indexes private documents (such as executive salaries, HR disciplinary records, or IP blueprints) into a centralized vector database, standard LLM query pipelines do not differentiate between an intern, a standard employee, and a C-level executive. A user can easily prompt or jailbreak the LLM to expose sensitive institutional data.

---

## 3. Project Objectives

1. **Role-Enforced Ingestion**: Classify and tag document chunks with immutable security metadata upon ingestion (`manager` vs. `employee`).
2. **Deterministic Retrieval Firewalls**: Apply server-verified security filters to Pinecone vector queries so that restricted chunks never enter the LLM prompt context for unauthorized roles.
3. **Anti-Spoofing Identity Verification**: Authoritatively derive caller roles from server-side user registries, rejecting client-side header or payload tampering.
4. **Multi-Format Document Parsing**: Support text extraction from enterprise document formats: PDF, DOCX, TXT, PPTX, XLSX, and XLS.
5. **Streaming & Auditing**: Stream generated answers via Server-Sent Events (SSE) while preserving an audit trail of queries and access attempts.

---

## 4. Key Features Verified in Code

- **Server-Side RBAC Enforcement**: Roles (`manager`, `employee`) verified against a server-side registry (`users.json`). Privilege escalation attempts (e.g., employee sending `role: "manager"`) are intercepted and downgraded to `employee`.
- **Document-Level Security Filtering**:
  - `GET /documents`: Employees only see employee-permitted documents; manager documents are completely omitted.
  - `GET /documents/view/<filename>`: Blocks unauthorized document preview/download with HTTP 403 Forbidden.
  - `DELETE /documents/<filename>` & `POST /documents/bulk_delete`: Restricted strictly to verified managers.
  - `GET /logs`: Restricted strictly to verified managers.
- **Vector Retrieval Security Filters**: Vector database queries dynamically apply `{"role": "employee"}` for employees, and `{"role": {"$in": ["manager", "employee"]}}` for managers.
- **Input Validation**: Rejects empty, whitespace-only, or malformed queries with HTTP 400 Bad Request.
- **Audit Logging**: Logs user identity, verified role, query, timestamp, and security alerts for privilege escalation attempts.
- **Streaming Responses**: Real-time token streaming using Flask's `stream_with_context` and browser `ReadableStream`.
- **Source Attribution Chips**: Displays precise source citations (document name, page number, sheet name) with direct links.

---

## 5. Technology Stack

| Layer | Component | Version / Specification |
|---|---|---|
| **Frontend** | React 19, Vite 7, Tailwind CSS 3, Lucide React, Axios | Browser SPA |
| **Backend** | Python 3.12, Flask 3.1, Flask-CORS 6.0 | RESTful API & SSE Streaming |
| **Orchestration** | LangChain 1.4, LangChain Community, LangChain Text Splitters | RAG Pipeline |
| **Local LLM** | Ollama running Llama 3 (`llama3`) | On-Premises Neural Inference |
| **Embeddings** | Ollama running `nomic-embed-text` | 768-dimensional dense vectors |
| **Vector DB** | Pinecone (`nexus-db` index) | Cloud Vector Index |
| **Document Parsers** | `pypdf`, `docx2txt`, `python-pptx`, `openpyxl`, `xlrd` | Native file text extraction |

---

## 6. Architecture Overview

```
                      ┌──────────────────────────────────────┐
                      │          React 19 Frontend           │
                      │  (Neural Chat, Ingestion, Audits)    │
                      └──────────────────┬───────────────────┘
                                         │ HTTP / SSE Stream
                                         ▼
                      ┌──────────────────────────────────────┐
                      │          Flask Backend API           │
                      │ ┌──────────────────────────────────┐ │
                      │ │   Server-Side RBAC Validator     │ │
                      │ │ (Derives role from users.json)   │ │
                      │ └─────────────────┬────────────────┘ │
                      └───────────────────┼──────────────────┘
                                          │
                   ┌──────────────────────┴──────────────────────┐
                   │                                             │
                   ▼                                             ▼
       ┌───────────────────────┐                     ┌───────────────────────┐
       │     Ollama LLM        │                     │   Pinecone Vector DB  │
       │  (Local 'llama3'      │                     │   ('nexus-db' index)  │
       │   & 'nomic-embed')    │                     │  [Metadata Filtered]  │
       └───────────────────────┘                     └───────────────────────┘
```

> **Data Privacy Notice**: While Ollama runs models locally on your hardware, **Pinecone is a cloud-hosted vector database**. Storing document embeddings and metadata in Pinecone transmits vector representations to Pinecone's cloud infrastructure. If full data residency is required, an open-source local vector store (such as Chroma or Qdrant) should be substituted.

---

## 7. System Requirements

- **Operating System**: Windows 10/11, macOS, or Linux
- **RAM**: Minimum 8 GB (16 GB+ recommended for running local 8B parameter models)
- **Disk Space**: At least 10 GB free space for Ollama models
- **GPU (Optional)**: NVIDIA GPU with CUDA support for accelerated local inference

---

## 8. Prerequisites

- **Python**: Version 3.10 to 3.12
- **Node.js**: Version 18.x to 22.x
- **Ollama**: Installed and running (`http://127.0.0.1:11434`)
- **Pinecone Account**: Free tier API key and serverless index

---

## 9. Installation Instructions

### Clone the Repository
```bash
git clone <repository_url>
cd Nexus_Project
```

### Backend Setup
1. Create and activate a Python virtual environment:
   ```bash
   cd backend
   python -m venv venv
   # On Windows:
   .\venv\Scripts\activate
   # On Linux / macOS:
   source venv/bin/activate
   ```
2. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```

### Frontend Setup
1. Navigate to the frontend directory:
   ```bash
   cd ../frontend
   ```
2. Install Node dependencies:
   ```bash
   npm install
   ```
3. Build production assets:
   ```bash
   npm run build
   ```

---

## 10. Environment Configuration

Copy the example environment file:
```bash
cp .env.example backend/.env
```

Edit `backend/.env` with your configuration:
```env
# Pinecone Configuration
PINECONE_API_KEY=your_actual_pinecone_api_key_here
PINECONE_INDEX_NAME=nexus-db

# Ollama Model Configuration
EMBEDDING_MODEL=nomic-embed-text
GEN_MODEL=llama3

# Optional: Run without external Ollama/Pinecone for testing
MOCK_AI_MODE=false
```

---

## 11. Ollama Model Setup

1. Start the Ollama background daemon:
   ```bash
   ollama serve
   ```
2. Pull the required models:
   ```bash
   # Pull embedding model (approx. 274 MB)
   ollama pull nomic-embed-text

   # Pull generation model (approx. 4.7 GB)
   ollama pull llama3
   ```
3. Verify models are ready:
   ```bash
   ollama list
   ```

---

## 12. Pinecone Configuration

1. Log into your [Pinecone Console](https://app.pinecone.io/).
2. Create an index named `nexus-db`:
   - **Dimensions**: `768` (matching `nomic-embed-text`)
   - **Metric**: `cosine`
3. Retrieve your API key and set it in `backend/.env`.

---

## 13. Running the Application

### Option A: Production Mode (Recommended)
The Flask backend automatically serves the built React frontend from `frontend/dist`:

```bash
cd backend
python app.py
```
Open your browser to: **`http://127.0.0.1:5001/`**

### Option B: Development Mode (Hot Reload)
Run the backend and frontend development servers concurrently:

**Terminal 1 (Backend):**
```bash
cd backend
python app.py
```

**Terminal 2 (Frontend):**
```bash
cd frontend
npm run dev
```
Open your browser to: **`http://localhost:5173/`**

---

## 14. Testing Instructions

A comprehensive automated test suite covers unit logic, ingestion, API behavior, and RBAC security:

```bash
cd backend
python test_suite.py
```

### Verified Test Cases:
- `test_chunking_and_metadata_preservation`: Chunk splitting retains security role tags.
- `test_docx_extraction`: Text extraction from Microsoft Word documents.
- `test_pdf_extraction`: Multi-page text extraction from PDF files.
- `test_authorized_roles`: Validates identity resolution for manager and employee accounts.
- `test_role_spoofing_prevention`: Blocks privilege escalation when an employee sends `role: "manager"`.
- `test_unknown_user_fallback`: Untrusted or unlisted users default strictly to `employee`.
- `test_empty_query_validation`: Empty and malformed queries return HTTP 400.
- `test_casual_chat_response`: Casual conversation bypasses vector retrieval for efficiency.
- `test_logs_access_control`: System logs endpoint denies non-managers with HTTP 403.
- `test_document_listing_rbac`: Manager documents are hidden from employee document listings.
- `test_document_view_rbac`: Direct URL preview of restricted documents is blocked with HTTP 403.
- `test_audit_log_recording`: User, verified role, query, and timestamps are recorded.

---

## 15. Security & RBAC Architecture

### 1. Zero Trust on Client Role Claims
In previous revisions, the backend accepted client-provided `role` values. The system now enforces **server-side role derivation**:
- The client sends identity credentials (`username`).
- The backend resolves the user's role against the authoritative registry (`users.json`).
- If an employee submits `{"role": "manager"}`, the server downgrades the role to `employee` and logs a security alert.

### 2. Retrieval-Layer Firewall
Pinecone vector search enforces security boundaries at query time:
- **Employee Search**: `filter={"role": "employee"}`
- **Manager Search**: `filter={"role": {"$in": ["manager", "employee"]}}`
This ensures manager chunks are physically filtered out by the vector index before reaching the LLM.

### 3. Document Storage Protection
Accessing `/documents/view/<filename>` checks file-level classification. Unprivileged users attempting to load confidential documents receive HTTP 403 Forbidden.

---

## 16. Default Credentials

| Username | Password | Role | Permissions |
|---|---|---|---|
| `Mukilan` | `admin123` | `manager` | Full Access: Query, Ingestion, Deletion, Audit Logs, Team Management |
| `admin` | `admin123` | `manager` | Full Access |
| `Employee1` | `emp123` | `employee` | Standard Access: Query public docs, View public docs |
| `sriram` | `emp123` | `employee` | Standard Access |

---

## 17. Known Limitations

- **Cloud Vector Storage**: As documented, Pinecone is a cloud service. For air-gapped deployments, an on-premises vector database (e.g., Chroma or Milvus) is required.
- **Authentication Depth**: Current identity handling uses username-based session verification suitable for internal demonstration. Production enterprise rollout should integrate OAuth2/OIDC, SAML, or LDAP with signed JWT bearer tokens.
- **Large Model VRAM**: Running `llama3` locally requires approximately 5 to 6 GB of available VRAM.

---

## 18. Troubleshooting

| Symptom | Cause | Resolution |
|---|---|---|
| `AI Engine Offline (503)` | Ollama is not running | Run `ollama serve` in a terminal |
| `(401) Invalid API key` | Missing Pinecone key in `.env` | Add your Pinecone key to `backend/.env` |
| `Access Denied (403)` | Attempting manager action as employee | Log in with manager credentials (`Mukilan` or `admin`) |
| `Frontend Not Found` | Production dist not built | Run `npm run build` in `frontend/` directory |

---

## 19. Future Improvements

- [ ] Transition from static `users.json` to enterprise LDAP / Active Directory / Okta integration.
- [ ] Add support for local vector database fallback (ChromaDB / SQLite-vss) for complete air-gapped isolation.
- [ ] Implement OCR parsing for scanned and image-only PDFs using Tesseract.
- [ ] Add conversational memory caching with Redis.
