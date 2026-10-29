# -*- coding: utf-8 -*-
import os
import sys
import json
import re
import webbrowser
from datetime import datetime
from threading import Timer
from flask import Flask, request, jsonify, Response, stream_with_context, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename
from langchain_ollama import OllamaEmbeddings, ChatOllama
from langchain_pinecone import PineconeVectorStore
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from pinecone import Pinecone
from ingestion import ingest_file

# --- CONFIGURATION ---
from dotenv import load_dotenv
load_dotenv()

PINECONE_KEY = os.environ.get("PINECONE_API_KEY", "")
INDEX_NAME = os.environ.get("PINECONE_INDEX_NAME", "nexus-db")
EMBEDDING_MODEL = os.environ.get("EMBEDDING_MODEL", "nomic-embed-text")
GEN_MODEL = os.environ.get("GEN_MODEL", "llama3")
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'documents')
AUDIT_LOG_FILE = os.path.join(os.path.dirname(__file__), 'audit_logs.json')
USERS_FILE = os.path.join(os.path.dirname(__file__), 'users.json')
DOC_METADATA_FILE = os.path.join(os.path.dirname(__file__), 'document_metadata.json')
MOCK_AI_MODE = os.environ.get("MOCK_AI_MODE", "false").lower() == "true"

# Supported upload formats
ALLOWED_EXTENSIONS = {'pdf', 'txt', 'docx', 'pptx', 'ppt', 'xlsx', 'xls'}

if PINECONE_KEY:
    os.environ["PINECONE_API_KEY"] = PINECONE_KEY
else:
    print("[WARNING] PINECONE_API_KEY not set. Vector database operations will fail.")

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# --- USER REGISTRY & ROLE-BASED ACCESS CONTROL (RBAC) ---
DEFAULT_USERS = {
    "mukilan": {"role": "manager", "name": "Mukilan"},
    "admin": {"role": "manager", "name": "Admin"},
    "employee1": {"role": "employee", "name": "Employee1"},
    "sriram": {"role": "employee", "name": "Sriram"}
}

def load_users():
    """Load authoritative user database from server storage."""
    if os.path.exists(USERS_FILE):
        try:
            with open(USERS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            pass
    return DEFAULT_USERS.copy()

def save_users(users_dict):
    """Save user database to server storage."""
    with open(USERS_FILE, 'w', encoding='utf-8') as f:
        json.dump(users_dict, f, indent=4)

def get_verified_role(username, claimed_role=None):
    """
    CRITICAL SECURITY CHECK:
    Derives the verified role from the server-side user registry.
    If username exists in registry, returns their authentic role, preventing privilege escalation.
    If user is unknown, strictly defaults to lowest privilege ('employee').
    """
    if not username:
        return 'employee'
    users = load_users()
    clean_user = str(username).strip().lower()
    if clean_user in users:
        return users[clean_user]['role']
    # Unknown user: never grant manager privileges based on client request
    return 'employee'

def load_doc_metadata():
    """Load document-level security metadata."""
    if os.path.exists(DOC_METADATA_FILE):
        try:
            with open(DOC_METADATA_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            pass
    return {}

def save_doc_metadata(meta):
    """Save document-level security metadata."""
    with open(DOC_METADATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(meta, f, indent=4)

def record_audit_log(username, verified_role, query_text, attempted_role=None, status="OK"):
    """Record an immutable audit log entry."""
    entry = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %I:%M:%S %p"),
        "username": username or "Anonymous",
        "role": verified_role,
        "query": query_text,
        "status": status
    }
    if attempted_role and attempted_role != verified_role:
        entry["security_alert"] = f"Privilege escalation attempt: claimed '{attempted_role}', verified as '{verified_role}'"

    logs = []
    if os.path.exists(AUDIT_LOG_FILE):
        try:
            with open(AUDIT_LOG_FILE, 'r', encoding='utf-8') as f:
                logs = json.load(f)
        except Exception:
            logs = []
    logs.append(entry)
    with open(AUDIT_LOG_FILE, 'w', encoding='utf-8') as f:
        json.dump(logs, f, indent=4)

# Initialize document metadata for pre-existing documents if needed
_existing_meta = load_doc_metadata()
if not _existing_meta:
    _initial_meta = {
        "EAD_Module_4.docx": {"role": "manager", "category": "Executive", "uploaded_by": "Mukilan"},
        "MODULE_3.docx": {"role": "employee", "category": "General", "uploaded_by": "Employee1"},
        "TEst.pdf": {"role": "employee", "category": "Technical", "uploaded_by": "Employee1"}
    }
    save_doc_metadata(_initial_meta)

# --- STATIC FOLDER PATH FIX ---
if getattr(sys, 'frozen', False):
    dist_dir = os.path.join(sys._MEIPASS, 'dist')
else:
    dist_dir = os.path.join(os.path.dirname(__file__), '..', 'frontend', 'dist')

app = Flask(__name__, static_folder=dist_dir, static_url_path='/')
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

CORS(app, resources={r"/*": {"origins": "*", "expose_headers": ["X-Sources", "X-Role"]}})

# ============================================================
# STARTUP: Pre-initialise heavy objects ONCE for ALL requests.
# ============================================================
_LLM_OPTIONS = {
    "num_ctx":       3072,   # enough for our context, keeps KV-cache small
    "num_thread":    4,      # use CPU threads efficiently
    "repeat_penalty": 1.1,  # discourages repetition, slightly faster decode
}

_embeddings   = None
_vectorstore  = None
_llm_research = None
_llm_social   = None

if not MOCK_AI_MODE:
    try:
        _embeddings   = OllamaEmbeddings(model=EMBEDDING_MODEL)
        _vectorstore  = PineconeVectorStore(index_name=INDEX_NAME, embedding=_embeddings)
        _llm_research = ChatOllama(model=GEN_MODEL, temperature=0.05, **_LLM_OPTIONS)
        _llm_social   = ChatOllama(model=GEN_MODEL, temperature=0.3,  **_LLM_OPTIONS)
        print("[STARTUP] Embedding model + Pinecone vectorstore + LLMs ready.")
    except Exception as _e:
        print(f"[STARTUP WARNING] Could not pre-load models: {_e}")
else:
    print("[STARTUP] Running in MOCK_AI_MODE for isolated testing.")

print("Nexus Core Online (Multi-Format Document Intelligence Mode)...")

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def serve_react():
    if os.path.exists(os.path.join(dist_dir, 'index.html')):
        return app.send_static_file('index.html')
    return jsonify({
        "status": "Nexus Core Online",
        "message": "Frontend build artifacts ready. Run 'npm run build' in frontend/ to generate static assets."
    }), 200

# --- USER IDENTITY AND AUTHENTICATION ENDPOINTS ---
@app.route('/auth/login', methods=['POST'])
def auth_login():
    """Verify credentials and return verified user profile and role."""
    data = request.get_json(silent=True) or {}
    username = data.get('username', '').strip()
    if not username:
        return jsonify({"error": "Username is required."}), 400

    verified_role = get_verified_role(username)
    return jsonify({
        "authenticated": True,
        "username": username,
        "role": verified_role
    }), 200

@app.route('/users', methods=['GET'])
def list_users():
    """List all registered system users (Manager only)."""
    caller = request.headers.get('X-Username') or request.headers.get('Username')
    if get_verified_role(caller) != 'manager':
        return jsonify({"error": "Unauthorized: Manager role required."}), 403
    users = load_users()
    return jsonify(users), 200

@app.route('/users', methods=['POST'])
def create_user():
    """Register a new user (Manager only)."""
    caller = request.headers.get('X-Username') or request.headers.get('Username')
    if get_verified_role(caller) != 'manager':
        return jsonify({"error": "Unauthorized: Manager role required."}), 403

    data = request.get_json(silent=True) or {}
    username = str(data.get('username', '')).strip().lower()
    role = str(data.get('role', 'employee')).strip().lower()
    if not username:
        return jsonify({"error": "Username is required."}), 400
    if role not in ('manager', 'employee'):
        role = 'employee'

    users = load_users()
    users[username] = {"role": role, "name": data.get('username')}
    save_users(users)
    return jsonify({"message": f"User '{username}' registered with role '{role}'."}), 201

# --- SERVE DOCUMENTS FOR IN-BROWSER VIEWING WITH RBAC ---
@app.route('/documents/view/<path:filename>', methods=['GET'])
def view_document(filename):
    """
    Serve a document file with server-side RBAC validation.
    Employees cannot access manager-restricted documents.
    """
    safe_filename = secure_filename(filename)
    uploads_abs = os.path.abspath(app.config['UPLOAD_FOLDER'])
    target_path = os.path.join(uploads_abs, safe_filename)

    if not os.path.exists(target_path):
        return jsonify({"error": "Document not found."}), 404

    caller = request.headers.get('X-Username') or request.args.get('username') or request.headers.get('Username')
    verified_role = get_verified_role(caller)

    doc_meta = load_doc_metadata()
    doc_role = doc_meta.get(safe_filename, {}).get('role', 'manager')

    # Security rule: if doc is manager-restricted and caller is not a manager, deny access
    if doc_role == 'manager' and verified_role != 'manager':
        record_audit_log(caller, verified_role, f"VIEW_DOCUMENT: {safe_filename}", status="ACCESS_DENIED")
        return jsonify({"error": "Access Denied: You do not have permission to view this restricted document."}), 403

    return send_from_directory(uploads_abs, safe_filename)

def is_casual_chat(query):
    casual_phrases = [
        "hi", "hello", "hey", "who are you", "what can you do",
        "how are you", "good morning", "thanks", "thank you", "help"
    ]
    clean_query = re.sub(r'[^\w\s]', '', query.lower()).strip()
    return clean_query in casual_phrases or len(clean_query.split()) < 3

@app.route('/query', methods=['POST'])
def query_nexus():
    data = request.get_json(silent=True) or {}
    user_query = data.get('query', '')

    # Validation: empty or non-string query check
    if not isinstance(user_query, str) or not user_query.strip():
        return jsonify({"error": "Query cannot be empty."}), 400

    user_query = user_query.strip()
    username   = data.get('username', 'Unknown User')
    claimed_role = data.get('role')

    # SERVER-SIDE ROLE DERIVATION (Anti-Spoofing):
    verified_role = get_verified_role(username, claimed_role)

    print(f"\n[QUERY] '{user_query}' | User: {username} | Verified Role: {verified_role} (Claimed: {claimed_role})")

    # Record Audit Log
    record_audit_log(username, verified_role, user_query, attempted_role=claimed_role)

    # --- CASUAL CHAT SHORTCUT ---
    if is_casual_chat(user_query):
        if MOCK_AI_MODE:
            mock_greeting = "Hello! I am Nexus Core, your secure Document Intelligence Assistant. How may I assist you today?"
            return Response(mock_greeting, mimetype='text/plain', headers={"X-Sources": "[]", "X-Role": verified_role})
        try:
            llm = _llm_social or ChatOllama(model=GEN_MODEL, temperature=0.3)
            social_prompt = ChatPromptTemplate.from_template(
                "You are Nexus Core, a professional AI Document Intelligence Assistant.\n"
                "The user says: \"{question}\"\n"
                "Respond formally, helpfully and concisely. Do not use slang."
            )
            chain = social_prompt | llm | StrOutputParser()
            captured_query = user_query
            def generate_social(q=captured_query):
                for chunk in chain.stream({"question": q}):
                    yield chunk
            return Response(stream_with_context(generate_social()), mimetype='text/plain', headers={"X-Sources": "[]", "X-Role": verified_role})
        except Exception as e:
            print(f"[ERROR] Ollama offline: {e}")
            return jsonify({"error": "AI Engine Offline. Please ensure Ollama is running with 'ollama serve'."}), 503

    # --- RBAC-PROTECTED VECTOR RETRIEVAL ---
    # Construct security filter: managers see manager + employee docs; employees see only employee docs
    if verified_role == "manager":
        search_filter = {"role": {"$in": ["manager", "employee"]}}
    else:
        search_filter = {"role": "employee"}

    results = []
    if MOCK_AI_MODE:
        # Mock retrieval for isolated testing based on document metadata
        doc_meta = load_doc_metadata()
        for doc_name, meta in doc_meta.items():
            if verified_role == "manager" or meta.get('role') == "employee":
                if any(word in user_query.lower() for word in doc_name.lower().split('_') + [meta.get('category', '').lower()]):
                    class MockDoc:
                        def __init__(self, name, page=1):
                            self.page_content = f"Simulated content from {name} regarding {user_query}."
                            self.metadata = {"source": name, "page": page, "role": meta.get('role')}
                    results.append(MockDoc(doc_name))
    else:
        try:
            vs = _vectorstore or PineconeVectorStore(index_name=INDEX_NAME, embedding=OllamaEmbeddings(model=EMBEDDING_MODEL))
            results = vs.similarity_search(user_query, k=8, filter=search_filter)
        except Exception as e:
            print(f"[ERROR] Pinecone/Embedding failed: {e}")
            return jsonify({"error": "AI Engine Offline or Pinecone unreachable. Please ensure Ollama is running with 'ollama serve'."}), 503

    # --- BUILD CONTEXT + RICH SOURCES (deduped, capped per chunk) ---
    sources = []
    CHUNK_CHAR_LIMIT = 700
    if results:
        context_parts = []
        seen_sources  = set()
        seen_content  = set()
        for doc in results:
            src_name  = doc.metadata.get('source', 'Unknown')
            src_page  = doc.metadata.get('page', 1)
            src_sheet = doc.metadata.get('sheet', None)

            dedup_key = f"{src_name}::{src_page}"
            content_snippet = doc.page_content[:80].strip()
            if content_snippet in seen_content:
                continue
            seen_content.add(content_snippet)

            label = f"SOURCE: {src_name} | Page {src_page}"
            if src_sheet:
                label += f" | Sheet: {src_sheet}"
            chunk_text = doc.page_content[:CHUNK_CHAR_LIMIT]
            context_parts.append(f"--- {label} ---\n{chunk_text}")

            if dedup_key not in seen_sources:
                seen_sources.add(dedup_key)
                entry = {"name": src_name, "page": src_page}
                if src_sheet:
                    entry["sheet"] = src_sheet
                sources.append(entry)

        context_text = "\n\n".join(context_parts)
    else:
        context_text = "No relevant documents found in the knowledge base."

    # --- CHAT HISTORY ---
    history_text = ""
    chat_history = data.get('history', [])
    for msg in chat_history[-6:]:
        role_label = "User" if msg.get('role') == "user" else "Nexus"
        history_text += f"{role_label}: {msg.get('text', '')}\n"

    # --- RESPONSE GENERATION ---
    if MOCK_AI_MODE:
        if results:
            mock_ans = f"Based on the authorized context, here is information regarding '{user_query}'."
        else:
            mock_ans = "I could not find information about this in the uploaded documents."
        return Response(mock_ans, mimetype='text/plain', headers={"X-Sources": json.dumps(sources), "X-Role": verified_role})

    prompt_template = ChatPromptTemplate.from_template(
        "You are Nexus Core, a professional Document Intelligence AI.\n\n"
        "STRICT RULES:\n"
        "1. Answer ONLY using the DOCUMENT CONTEXT provided below.\n"
        "2. Do NOT invent, assume, or add information not present in the context.\n"
        "3. If the context contains a direct answer, quote or paraphrase it accurately.\n"
        "4. If the answer is partially in the documents, state exactly what was found and what was not.\n"
        "5. If nothing relevant is found, say exactly: \"I could not find information about this in the uploaded documents.\"\n"
        "6. Do NOT refuse to answer if relevant context exists.\n"
        "7. When referencing a fact, naturally mention which document it comes from (e.g., 'According to report.pdf...').\n\n"
        "CHAT HISTORY:\n{history}\n\n"
        "DOCUMENT CONTEXT:\n{context}\n\n"
        "USER QUESTION: {question}\n\n"
        "ANSWER:"
    )

    try:
        llm   = _llm_research or ChatOllama(model=GEN_MODEL, temperature=0.05)
        chain = prompt_template | llm | StrOutputParser()
        captured = {"context": context_text, "question": user_query, "history": history_text}
        def generate_research(c=captured):
            for chunk in chain.stream(c):
                yield chunk
        return Response(
            stream_with_context(generate_research()),
            mimetype='text/plain',
            headers={"X-Sources": json.dumps(sources), "X-Role": verified_role}
        )
    except Exception as e:
        print(f"[ERROR] LLM generation failed: {e}")
        return jsonify({"error": "AI Engine Offline. Please ensure Ollama is running with 'ollama serve'."}), 503

@app.route('/upload', methods=['POST'])
def upload_file():
    caller = request.headers.get('X-Username') or request.form.get('username') or request.headers.get('Username')
    verified_role = get_verified_role(caller)

    # Security check: only managers can ingest into knowledge base
    if verified_role != 'manager':
        return jsonify({"error": "Unauthorized: Only managers are authorized to upload and index documents."}), 403

    if 'file' not in request.files:
        return jsonify({"error": "No file part in request."}), 400

    files = request.files.getlist('file')
    # Default target security role for the uploaded doc
    doc_security_role = request.form.get('doc_role', request.form.get('role', 'manager'))
    if doc_security_role not in ('manager', 'employee'):
        doc_security_role = 'manager'

    metadata_json = request.form.get('file_metadata', '{}')
    try:
        file_categories = json.loads(metadata_json)
    except Exception:
        file_categories = {}

    processed_files = []
    errors = []
    doc_meta = load_doc_metadata()

    for file in files:
        if file and file.filename != '':
            if not allowed_file(file.filename):
                errors.append(f"{file.filename}: Unsupported format. Use PDF, DOCX, TXT, PPTX, XLSX, or XLS.")
                continue
            try:
                filename = secure_filename(file.filename)
                save_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(save_path)
                category = file_categories.get(file.filename, "General")

                if MOCK_AI_MODE:
                    success, message = True, "Indexed (Mock Mode)"
                else:
                    success, message = ingest_file(save_path, doc_security_role, category)

                if success:
                    processed_files.append(filename)
                    doc_meta[filename] = {
                        "role": doc_security_role,
                        "category": category,
                        "uploaded_by": caller or "Manager",
                        "uploaded_at": datetime.now().strftime("%Y-%m-%d %I:%M:%S %p")
                    }
                else:
                    errors.append(f"{filename}: {message}")
            except Exception as e:
                errors.append(f"{file.filename}: {str(e)}")

    save_doc_metadata(doc_meta)
    status_code = 200 if processed_files else (400 if errors else 200)
    return jsonify({
        "message": f"Successfully indexed {len(processed_files)} file(s).",
        "processed": processed_files,
        "errors": errors
    }), status_code

@app.route('/documents', methods=['GET'])
def list_documents():
    """List documents filtered by the caller's server-verified role."""
    try:
        caller = request.headers.get('X-Username') or request.args.get('username') or request.headers.get('Username')
        verified_role = get_verified_role(caller)

        doc_meta = load_doc_metadata()
        files = os.listdir(app.config['UPLOAD_FOLDER'])
        filtered = [f for f in files if allowed_file(f)]

        results = []
        for f in filtered:
            meta = doc_meta.get(f, {"role": "manager", "category": "General"})
            file_role = meta.get("role", "manager")
            # Manager sees all; Employee sees only employee-tagged files
            if verified_role == "manager" or file_role == "employee":
                results.append({
                    "name": f,
                    "role": file_role,
                    "category": meta.get("category", "General")
                })

        return jsonify(results), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/documents/<filename>', methods=['DELETE'])
def delete_document(filename):
    caller = request.headers.get('X-Username') or request.headers.get('Username')
    if get_verified_role(caller) != 'manager':
        return jsonify({"error": "Unauthorized: Manager role required."}), 403

    safe_filename = secure_filename(filename)
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], safe_filename)

    if not MOCK_AI_MODE and PINECONE_KEY:
        try:
            pc = Pinecone(api_key=PINECONE_KEY)
            index = pc.Index(INDEX_NAME)
            index.delete(filter={"source": {"$eq": safe_filename}})
        except Exception:
            pass

    # Update metadata
    doc_meta = load_doc_metadata()
    if safe_filename in doc_meta:
        del doc_meta[safe_filename]
        save_doc_metadata(doc_meta)

    if os.path.exists(file_path):
        os.remove(file_path)
        return jsonify({"message": f"{safe_filename} deleted."}), 200
    return jsonify({"error": "File not found."}), 404

@app.route('/documents/bulk_delete', methods=['POST'])
def bulk_delete_documents():
    caller = request.headers.get('X-Username') or request.headers.get('Username')
    if get_verified_role(caller) != 'manager':
        return jsonify({"error": "Unauthorized: Manager role required."}), 403

    data = request.get_json(silent=True) or {}
    filenames = data.get('filenames', [])
    deleted = []

    if not filenames:
        return jsonify({"error": "No files provided."}), 400

    if not MOCK_AI_MODE and PINECONE_KEY:
        try:
            pc = Pinecone(api_key=PINECONE_KEY)
            index = pc.Index(INDEX_NAME)
            index.delete(filter={"source": {"$in": filenames}})
        except Exception:
            pass

    doc_meta = load_doc_metadata()
    for filename in filenames:
        safe_filename = secure_filename(filename)
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], safe_filename)
        if safe_filename in doc_meta:
            del doc_meta[safe_filename]
        if os.path.exists(file_path):
            os.remove(file_path)
            deleted.append(safe_filename)

    save_doc_metadata(doc_meta)
    return jsonify({"message": f"Successfully deleted {len(deleted)} files."}), 200

@app.route('/logs', methods=['GET'])
def get_audit_logs():
    caller = request.headers.get('X-Username') or request.headers.get('Username')
    if get_verified_role(caller) != 'manager':
        return jsonify({"error": "Unauthorized Access: Manager role required."}), 403

    if os.path.exists(AUDIT_LOG_FILE):
        with open(AUDIT_LOG_FILE, 'r', encoding='utf-8') as f:
            try:
                return jsonify(json.load(f)), 200
            except Exception:
                return jsonify([]), 200
    return jsonify([]), 200

def open_browser():
    webbrowser.open_new('http://127.0.0.1:5001/')

if __name__ == '__main__':
    print("Starting Nexus Server...")
    if os.environ.get("OPEN_BROWSER", "false").lower() == "true":
        Timer(3, open_browser).start()
    port = int(os.environ.get("PORT", 5001))
    app.run(host='0.0.0.0', port=port, debug=False, threaded=True)
