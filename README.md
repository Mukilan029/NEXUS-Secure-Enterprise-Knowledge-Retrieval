![Nexus — Document search](./cover.svg)

Can two people ask the same question and get answers from different documents? In Nexus, the server resolves the user’s role before searching the index. The documents returned by that search determine what the model can use in its answer.

| Task | Start here |
| --- | --- |
| Configure the service | [Environment template](.env.example) and [setup guide](#installation--setup) |
| Trace a query | [API](backend/app.py) and [retrieval](backend/search.py) |
| Review the interface | [React application](frontend/src/App.jsx) |
| Check behaviour | [Test suite](backend/test_suite.py) |

> **Development use.** The client stores user records in browser storage. Use test credentials and sample documents. Verify server-side authorization and data handling before connecting sensitive records.

<details>
<summary>Stack, architecture and project layout</summary>

## Technology Stack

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

## Architecture Overview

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
> Ollama runs locally. Pinecone receives embeddings and metadata over the network. For an offline deployment, replace Pinecone with a local vector store.

---

## Project Directory Structure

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


</details>

## System Requirements & Prerequisites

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

## Installation & Setup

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

## Environment Configuration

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

## Ollama Model Setup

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

## Pinecone Vector DB Configuration

1. Log into your [Pinecone Console](https://app.pinecone.io/).
2. Create an index with the following specifications:
   - **Index Name**: `nexus-db`
   - **Dimensions**: `768` (must match `nomic-embed-text` output)
   - **Metric**: `cosine`
3. Copy your API key into `backend/.env`.

---

## Running the Application

### Serve the built client
Flask serves both the REST API and the compiled React SPA from `frontend/dist`:

```bash
cd backend
python app.py
```
Open **`http://127.0.0.1:5001/`** in your browser.

### Run the development server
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

## Automated Testing

Run the comprehensive test suite to verify ingestion, API routes, and RBAC security:

```bash
cd backend
python test_suite.py
```

### Recorded test results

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

## Security & RBAC Enforcement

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

## Known Limitations

1. **Cloud Vector Hosting**: While Ollama runs locally, Pinecone requires cloud internet connectivity. For fully disconnected or air-gapped deployments, an on-premises vector database is required.
2. **Session Depth**: Current authentication uses session-level username verification designed for institutional demonstration. Production environments should integrate OAuth2/OIDC, SAML 2.0, or LDAP with signed JWT bearer tokens.
3. **LLM VRAM Footprint**: Running `llama3` locally requires approximately 5 to 6 GB of dedicated GPU VRAM (or adequate CPU thread allocation).

---

## Troubleshooting Guide

| Issue | Root Cause | Solution |
|---|---|---|
| `AI Engine Offline (503)` | Ollama service is not running | Run `ollama serve` in a terminal window. |
| `(401) Invalid API key` | Missing or invalid Pinecone key | Add your Pinecone key to `backend/.env`. |
| `Access Denied (403)` | Attempting manager action with employee role | Log in with manager credentials (`Mukilan` or `admin`). |
| `Frontend Not Found` | Static production bundle not generated | Run `npm run build` in the `frontend/` directory. |
| `Query cannot be empty (400)` | Blank query submitted | Provide a non-empty text prompt. |

---

## Contributing

Contributions are welcome. Please follow these steps:

1. Fork the repository.
2. Create a feature branch: `git checkout -b feature/your-feature-name`.
3. Ensure all tests pass: `python backend/test_suite.py` and `npm run lint`.
4. Commit your changes: `git commit -m "feat: add your feature description"`.
5. Push to your branch: `git push origin feature/your-feature-name`.
6. Open a Pull Request.

---

## License

This project is licensed under the [MIT License](LICENSE).
