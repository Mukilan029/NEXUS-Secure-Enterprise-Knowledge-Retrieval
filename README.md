![Nexus — Document search](./cover.svg)

Can two people ask the same question and get answers from different documents? In Nexus, the server resolves the user’s role before searching the index. The documents returned by that search determine what the model can use in its answer.

| Task | Start here |
| --- | --- |
| Configure the service | [Environment template](.env.example) and [setup guide](#installation--setup) |
| Trace a query | [API](backend/app.py) and [retrieval](backend/search.py) |
| Review the interface | [React application](frontend/src/App.jsx) |
| Check behaviour | [Test suite](backend/test_suite.py) |

> **Local demo.** Start Flask from a terminal and choose a password for `admin` on the first run. Use sample documents. Live retrieval sends embeddings and document metadata to Pinecone.

## Try it without cloud services

From the repository root, use an active Python virtual environment and Node.js 22.12 or newer.

```sh
python -m pip install flask python-dotenv
cd frontend
npm ci
npm run build
cd ../backend
```

In PowerShell, run `$env:MOCK_AI_MODE="true"`. In a Unix shell, run `export MOCK_AI_MODE=true`. Then run `python app.py` and open [127.0.0.1:5001](http://127.0.0.1:5001). Choose a password with at least 12 characters when prompted. For noninteractive setup, supply `NEXUS_MANAGER_PASSWORD` via your environment on the first run only.

Sign in as `admin`, create an employee in **Team**, and upload a sample text file with **Everyone on the team** selected. Sign out and try the employee account. In mock mode a query matching the filename or category returns simulated text and a source link. Mock uploads are local and do not create vectors. Use separate test documents from any live index.

To enable live retrieval, stop the process, clear the mock environment variable and follow the full setup below. Environment variables override the local `.env` file.

<details>
<summary>Stack, architecture and project layout</summary>

## Technology Stack

| Layer | Component | Specification | Description |
|---|---|---|---|
| **Frontend** | React 19, Vite 7 | Modern React SPA | Interactive UI with real-time token streaming |
| **Styling** | Tailwind CSS 3 | Utility-first CSS | Responsive dark-mode interface |
| **Icons** | Lucide React | SVG icon set | Enterprise iconography |
| **Backend API** | Flask 3.1, Python 3.12 | RESTful WSGI | Routing, RBAC authorization, and streaming endpoints |
| **Session** | Flask and Werkzeug | Same-origin cookie | Password verification and local account management |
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
- **Node.js**: 20.19+ or 22.12+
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
npm ci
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

From the repository root, run `python backend/test_suite.py`. The API checks use temporary files, a Flask test client and simulated retrieval. They cover login, logout, expiry, access to documents and logs, account removal, short queries, and attempts to submit another user’s identity. Chunking requires the indexing dependencies. Extraction checks skip when their optional sample documents are absent.

For the client, run `npm run lint` and `npm run build` inside `frontend/`. With Flask running, `python backend/test_server.py` prompts for a local account and a question.

## Security & RBAC Enforcement

The browser submits credentials to `POST /auth/login`. Flask checks the password hash in `backend/users.json`, sends an HTTP-only SameSite cookie and looks up the account on each request. Usernames supplied in headers, URLs or the query body grant no privileges. Signing out, deleting an account or restarting Flask ends its sessions. Sessions expire after eight hours.

Managers can add or remove accounts, upload and delete files, and review search history. Uploads are manager-only by default. Employees can search or open files shared with the whole team. Live search applies the corresponding role filter in Pinecone.

**Upgrading from the browser-only demo.** Rebuild the frontend and restart Flask together. The old shared passwords are no longer valid. The new client clears the old browser password cache. Recreate browser-only accounts in Team using fresh passwords. Legacy server entries without a hash cannot sign in. After verifying any old records, remove and recreate those entries through Team. Back up your account file first.

## Known Limitations

1. **Cloud Vector Hosting**: While Ollama runs locally, Pinecone requires cloud internet connectivity. For fully disconnected or air-gapped deployments, an on-premises vector database is required.
2. **Local deployment**. One Flask process holds sessions in memory. The JSON audit file contains query text. Keep the service on loopback. Shared deployments need HTTPS, login throttling, durable session and account storage, and access controls for logs.
3. **LLM VRAM Footprint**: Running `llama3` locally requires approximately 5 to 6 GB of dedicated GPU VRAM (or adequate CPU thread allocation).

---

## Troubleshooting Guide

| Issue | Root Cause | Solution |
|---|---|---|
| `AI Engine Offline (503)` | Ollama service is not running | Run `ollama serve` in a terminal window. |
| `401` | Session expired or sign-in failed | Sign in again with a local account. |
| `Access Denied (403)` | Attempting manager action with employee role | Ask a manager to perform the action. |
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
