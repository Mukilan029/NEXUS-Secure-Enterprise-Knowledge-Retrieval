import { useState, useRef, useEffect, useCallback } from "react";
import axios from "axios";
import { Send, Shield, Bot, FileText, Database, FolderInput, FilePlus, Lock, UserCheck, UserPlus, Users, Trash2, Download, FileDigit, ClipboardList, ExternalLink } from "lucide-react";

const API_BASE = import.meta.env.VITE_API_BASE ?? (import.meta.env.DEV ? "/api" : "");
const api = axios.create({ baseURL: API_BASE });

api.interceptors.response.use(response => response, error => {
  if (error.response?.status === 401 && error.config?.url !== "/auth/login") {
    window.location.reload();
  }
  return Promise.reject(error);
});

export default function App() {
  const [userDB, setUserDB] = useState([]);
  const [documentRole, setDocumentRole] = useState("manager");
  useEffect(() => {
    // Discard the old demo's plaintext credential cache on upgrade.
    localStorage.removeItem("nexus_users");
  }, []);

  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [loginUser, setLoginUser] = useState("");
  const [loginPass, setLoginPass] = useState("");
  const [loginError, setLoginError] = useState("");
  const [currentUser, setCurrentUser] = useState(null);

  const [activeTab, setActiveTab] = useState("chat");
  const [query, setQuery] = useState("");
  const [messages, setMessages] = useState([{ role: "bot", text: "Ask a question about the documents you can access." }]);
  const [loading, setLoading] = useState(false);
  const [files, setFiles] = useState([]);
  const [uploadStatus, setUploadStatus] = useState("");
  const [databaseFiles, setDatabaseFiles] = useState([]);
  const [selectedFiles, setSelectedFiles] = useState(new Set());


  const [auditLogs, setAuditLogs] = useState([]);

  const [newUsername, setNewUsername] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [newRole, setNewRole] = useState("employee");
  const [adminMessage, setAdminMessage] = useState("");

  const fileInputRef = useRef(null);
  const folderInputRef = useRef(null);

  const fetchDocuments = useCallback(async () => {
    try {
      const { data } = await api.get("/documents");
      setDatabaseFiles(data);
      setSelectedFiles(new Set());
    } catch { setUploadStatus("Could not load documents."); }
  }, []);

  const fetchLogs = useCallback(async () => {
    try {
      const { data } = await api.get("/logs");
      setAuditLogs(data.reverse());
    } catch { window.alert("Could not load search history."); }
  }, []);

  const fetchUsers = async () => {
    try {
      const { data } = await api.get("/users");
      setUserDB(data);
    } catch { setAdminMessage("Could not load the account list."); }
  };

  const handleLogin = async (event) => {
    event.preventDefault();
    setLoginError("");
    setLoading(true);
    try {
      const { data } = await api.post("/auth/login", { username: loginUser, password: loginPass });
      setCurrentUser(data);
      setLoginPass("");
      setIsAuthenticated(true);
      setActiveTab("chat");
    } catch (error) {
      setLoginError(error.response?.data?.error || "Could not reach the server. Check that Flask is running.");
    } finally { setLoading(false); }
  };

  const handleLogout = async () => {
    try {
      await api.post("/auth/logout");
      window.location.reload();
    } catch { window.alert("Sign-out failed. Check your connection and try again."); }
  };

  const handleClearChat = () => setMessages([{ role: "bot", text: "Ask a question about the documents you can access." }]);

  const handleExportChat = () => {
    const chatText = messages.map(m => `${m.role.toUpperCase()}:\n${m.text}\n`).join("\n---\n");
    const blob = new Blob([chatText], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `Nexus_Chat_Log_${new Date().toISOString().slice(0,10)}.txt`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleCreateAccount = async (event) => {
    event.preventDefault();
    try {
      const { data } = await api.post("/users", {
        username: newUsername, password: newPassword, role: newRole
      });
      setAdminMessage(`Added ${data.username} as ${data.role}.`);
      setNewUsername("");
      setNewPassword("");
      await fetchUsers();
    } catch (error) {
      setAdminMessage(error.response?.data?.error || "Could not create the account.");
    }
  };

  const handleDeleteUser = async (username) => {
    if (!window.confirm(`Remove ${username} and sign them out?`)) return;
    try {
      await api.delete(`/users/${encodeURIComponent(username)}`);
      setAdminMessage(`Removed ${username}.`);
      await fetchUsers();
    } catch (error) {
      setAdminMessage(error.response?.data?.error || "Could not remove the account.");
    }
  };

  const handleDeleteDocument = async (filename) => {
    if (!window.confirm(`Permanently delete ${filename}?`)) return;
    setUploadStatus(`Deleting ${filename}...`);
    try {
      const res = await api.delete(`/documents/${encodeURIComponent(filename)}`);
      setUploadStatus(`${res.data.message}`);
      fetchDocuments();
    } catch { setUploadStatus("Failed to delete."); }
  };

  const handleToggleSelect = (filename) => {
    setSelectedFiles(prev => {
      const newSet = new Set(prev);
      if (newSet.has(filename)) newSet.delete(filename);
      else newSet.add(filename);
      return newSet;
    });
  };

  const handleSelectAll = () => {
    if (selectedFiles.size === databaseFiles.length) setSelectedFiles(new Set());
    else setSelectedFiles(new Set(databaseFiles.map(d => d.name)));
  };

  const handleDeleteSelected = async () => {
    if (selectedFiles.size === 0) return;
    if (!window.confirm(`Permanently delete ${selectedFiles.size} selected file(s)?`)) return;
    setUploadStatus(`Deleting ${selectedFiles.size} file(s)...`);
    try {
      const res = await api.post("/documents/bulk_delete", { filenames: [...selectedFiles] });
      setUploadStatus(`${res.data.message}`);
      setSelectedFiles(new Set());
      fetchDocuments();
    } catch { setUploadStatus("Failed to delete files."); }
  };

  const handleAsk = async () => {
    if (loading || !query.trim()) return;
    const newMessages = [...messages, { role: "user", text: query }];
    setMessages(newMessages);
    setQuery("");
    setLoading(true);

    try {
      const response = await fetch(`${API_BASE}/query`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query, history: messages }),
      });
      if (response.status === 401) {
        window.location.reload();
        return;
      }

      if (!response.ok) {
        const errData = await response.json();
        setMessages(prev => [...prev, { role: "bot", text: `${errData.error || "Server Connection Error"}` }]);
        setLoading(false);
        return;
      }

      const sourcesHeader = response.headers.get("X-Sources");
      const sources = sourcesHeader ? JSON.parse(sourcesHeader) : [];
      let botResponseText = "";
      setMessages(prev => [...prev, { role: "bot", text: "", sources }]);

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        botResponseText += decoder.decode(value, { stream: true });
        setMessages(prev => {
          const updated = [...prev];
          updated[updated.length - 1] = { ...updated.at(-1), text: botResponseText };
          return updated;
        });
      }
    } catch {
      setMessages(prev => [...prev, { role: "bot", text: "Couldn’t reach the document server. Check the connection and try again." }]);
    }
    setLoading(false);
  };

  const handleFileChange = (e) => { if (e.target.files) setFiles(Array.from(e.target.files)); };

  const handleUpload = async () => {
    if (files.length === 0) return;
    setLoading(true);
    setUploadStatus(`Indexing ${files.length} items...`);
    const formData = new FormData();
    const fileCategories = {};

    files.forEach((file) => {
      formData.append("file", file);
      fileCategories[file.name] = file.webkitRelativePath ? (file.webkitRelativePath.split('/').length > 1 ? file.webkitRelativePath.split('/')[file.webkitRelativePath.split('/').length - 2] : "General") : "General";
    });
    formData.append("file_metadata", JSON.stringify(fileCategories));
    formData.append("doc_role", documentRole);

    try {
      const { data } = await api.post("/upload", formData);
      setUploadStatus([data.message, ...data.errors].join(" "));
      setFiles([]);
      setDocumentRole("manager");
      fetchDocuments();
    } catch (error) {
      setUploadStatus(error.response?.data?.errors?.join(" ") || "Upload failed. Check your files and connection.");
    }
    setLoading(false);
  };

  if (!isAuthenticated) {
    return (
      <div className="flex h-screen bg-zinc-950 text-white font-sans items-center justify-center relative overflow-hidden">


        <div className="w-full max-w-md bg-zinc-900 p-8 rounded-lg border border-gray-800 shadow-none z-10">
          <div className="text-center mb-8">
            <div className="flex justify-center mb-4"><Shield size={48} className="text-teal-500" /></div>
            <h1 className="text-3xl font-bold tracking-tight">Nexus <span className="text-teal-400">Library</span></h1>
            <p className="text-zinc-300 mt-2 text-sm">Sign in to search your document library.</p>
          </div>
          <form onSubmit={handleLogin} className="space-y-6">
            <div>
              <label className="block text-sm font-medium text-zinc-300 mb-2">Username</label>
              <div className="relative">
                <UserCheck className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-500" size={18} />
                <input type="text" value={loginUser} onChange={(e) => setLoginUser(e.target.value)} placeholder="Username" className="w-full bg-zinc-950 text-white pl-10 pr-4 py-3 rounded-lg border border-gray-700 focus:border-teal-500 outline-none" required />
              </div>
            </div>
            <div>
              <label className="block text-sm font-medium text-zinc-300 mb-2">Password</label>
              <div className="relative">
                <Lock className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-500" size={18} />
                <input type="password" value={loginPass} onChange={(e) => setLoginPass(e.target.value)} placeholder="Password" className="w-full bg-zinc-950 text-white pl-10 pr-4 py-3 rounded-lg border border-gray-700 focus:border-teal-500 outline-none" required />
              </div>
            </div>
            {loginError && <div className="text-red-400 text-sm text-center bg-red-900/20 py-2 rounded-lg border border-red-900/50">{loginError}</div>}
            <button type="submit" disabled={loading} className="w-full bg-teal-600 hover:bg-teal-500 text-white font-bold py-3 rounded-lg flex items-center justify-center gap-2"><Shield size={20} /> Sign in</button>
          </form>
        </div>
      </div>
    );
  }

  return (
    <div className="flex h-screen bg-zinc-900 text-white font-sans">
      <div className="w-72 bg-gray-800 p-6 flex flex-col border-r border-gray-700">
        <h1 className="text-2xl font-bold flex items-center gap-2 mb-8 text-teal-400"><Shield size={28} /> Nexus <span className="text-xs bg-teal-900 text-teal-200 px-2 py-1 rounded">Library</span></h1>
        <div className="mb-8 p-4 bg-zinc-900 rounded-xl border border-gray-700">
            <p className="text-xs text-gray-500 uppercase font-bold tracking-tight">Signed in as</p>
            <p className="text-white font-medium capitalize flex items-center gap-2 mt-1">
                <UserCheck size={16} className={currentUser.role === "manager" ? "text-teal-400" : "text-green-400"}/>
                {currentUser.username} <span className="text-xs text-gray-500">({currentUser.role})</span>
            </p>
        </div>

        <div className="flex flex-col gap-2 mb-auto">
            <button onClick={() => setActiveTab("chat")} className={`p-3 rounded-lg flex items-center gap-3 ${activeTab === "chat" ? "bg-gray-700 text-white" : "text-zinc-300 hover:text-white"}`}> <Bot size={20} /> Ask a question </button>
            {currentUser.role === "manager" && (
                <>
                    <button onClick={() => { setActiveTab("upload"); fetchDocuments(); }} className={`p-3 rounded-lg flex items-center gap-3 ${activeTab === "upload" ? "bg-gray-700 text-white" : "text-zinc-300 hover:text-white"}`}> <Database size={20} /> Documents </button>
                    <button onClick={() => { setActiveTab("admin"); fetchUsers(); }} className={`p-3 rounded-lg flex items-center gap-3 ${activeTab === "admin" ? "bg-gray-700 text-white" : "text-zinc-300 hover:text-white"}`}> <Users size={20} /> Team </button>
                    <button onClick={() => { setActiveTab("logs"); fetchLogs(); }} className={`p-3 rounded-lg flex items-center gap-3 ${activeTab === "logs" ? "bg-gray-700 text-white" : "text-zinc-300 hover:text-white"}`}> <ClipboardList size={20} /> Activity </button>
                </>
            )}
        </div>
        <button onClick={handleLogout} className="mt-8 p-3 w-full rounded-lg flex items-center justify-center gap-2 text-red-400 hover:bg-red-900/20 hover:text-red-300 transition-colors border border-transparent hover:border-red-900/50"><Lock size={18} /> Sign out</button>
      </div>

      <div className="flex-1 flex flex-col relative">
        {activeTab === "chat" && (
            <>
                <div className="bg-gray-800/50 border-b border-gray-700 p-4 flex justify-between items-center">
                    <span className="text-sm text-zinc-300 font-medium">Signed in</span>
                    <div className="flex gap-3">
                        <button onClick={handleExportChat} className="flex items-center gap-2 text-sm text-teal-400 hover:text-teal-300 transition-colors bg-teal-900/20 px-3 py-1.5 rounded-lg border border-teal-900/50"><Download size={16} /> Export</button>
                        <button disabled={loading} onClick={handleClearChat} className="flex items-center gap-2 text-sm text-red-400 hover:text-red-300 transition-colors bg-red-900/20 px-3 py-1.5 rounded-lg border border-red-900/50"><Trash2 size={16} /> Clear chat</button>
                    </div>
                </div>
                <div className="flex-1 p-8 overflow-y-auto space-y-6">
                {messages.map((msg, index) => (
                    <div key={index} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
                    <div className={`max-w-[75%] p-4 rounded-lg ${msg.role === "user" ? "bg-teal-600 text-white" : "bg-gray-700 text-gray-100 border border-gray-600"}`}>
                        <div className="text-xs opacity-50 font-bold mb-1 uppercase">{msg.role === "user" ? currentUser.username : "Nexus"}</div>
                        <p className="whitespace-pre-wrap leading-relaxed">{msg.text}</p>
                        {msg.role === "bot" && msg.sources && msg.sources.length > 0 && (
                            <div className="mt-3 pt-3 border-t border-gray-600/50">
                                <p className="text-xs text-zinc-300 mb-2 font-semibold uppercase tracking-wide">Sources</p>
                                <div className="flex flex-wrap gap-2">
                                    {msg.sources.map((src, i) => {
                                        const pageParam = src.page ? `#page=${src.page}` : "";
                                        const href = `${API_BASE}/documents/view/${encodeURIComponent(src.name)}${pageParam}`;
                                        const label = src.sheet
                                            ? `${src.name} — ${src.sheet}`
                                            : `${src.name}${src.page ? ` (p.${src.page})` : ""}`;
                                        return (
                                            <a key={i} href={href} target="_blank" rel="noopener noreferrer"
                                               className="inline-flex items-center gap-1.5 text-xs bg-teal-900/40 hover:bg-teal-700/50 text-teal-300 hover:text-teal-200 border border-teal-700/50 hover:border-teal-500 px-2.5 py-1 rounded-full transition-all cursor-pointer">
                                                <ExternalLink size={10} />
                                                {label}
                                            </a>
                                        );
                                    })}
                                </div>
                            </div>
                        )}
                    </div>
                    </div>
                ))}
                {loading && messages[messages.length - 1]?.role === "user" && (
                    <div className="flex justify-start">
                        <div className="max-w-[70%] p-4 rounded-lg bg-gray-700 text-gray-100 border border-gray-600">
                            <div className="text-xs opacity-50 font-bold mb-2 uppercase">Nexus</div>
                            <div className="flex gap-1.5 items-center h-4">
                                <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></div>
                                <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></div>
                                <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></div>
                            </div>
                        </div>
                    </div>
                )}
                </div>
                <div className="p-6 bg-gray-800 border-t border-gray-700">
                    <div className="flex gap-4 max-w-4xl mx-auto">
                        <input type="text" value={query} onChange={(e) => setQuery(e.target.value)} onKeyDown={(e) => e.key === "Enter" && handleAsk()} placeholder="What would you like to find in your documents?" className="flex-1 bg-zinc-900 text-white p-4 rounded-xl border border-gray-600 focus:border-teal-500 outline-none" />
                        <button onClick={handleAsk} disabled={loading} className="bg-teal-600 px-6 rounded-xl hover:bg-teal-500 disabled:opacity-50"><Send size={20} /></button>
                    </div>
                </div>
            </>
        )}

        {/* --- UPLOAD TAB --- */}
        {activeTab === "upload" && currentUser.role === "manager" && (
            <div className="flex-1 flex flex-col items-center p-12 bg-zinc-900 overflow-y-auto">
               <div className="w-full max-w-2xl bg-gray-800 p-8 rounded-lg border border-gray-700 shadow-none mb-8">
                    <div className="text-center mb-8">
                        <div className="w-16 h-16 bg-teal-900/30 rounded-full flex items-center justify-center mx-auto mb-4 text-teal-400"><Database size={32}/></div>
                        <h2 className="text-2xl font-bold text-white">Add documents</h2>
                    </div>
                    <div className="border-2 border-dashed border-gray-600 rounded-xl p-8 text-center bg-zinc-900/50">
                        <FileText className="mx-auto mb-4 text-gray-500" size={40} />
                        <p className="text-gray-300 font-medium mb-1">{files.length > 0 ? `${files.length} Item(s) Selected` : "Choose documents to index"}</p>
                        <p className="text-gray-500 text-xs mb-6">Supported: PDF, DOCX, TXT, PPTX, XLSX, XLS</p>
                        <div className="flex gap-4 justify-center">
                            <button onClick={() => fileInputRef.current.click()} className="flex items-center gap-2 bg-gray-700 hover:bg-gray-600 text-white font-bold py-2 px-4 rounded-xl"><FilePlus size={18} /> Select files</button>
                            <button onClick={() => folderInputRef.current.click()} className="flex items-center gap-2 bg-gray-700 hover:bg-gray-600 text-white font-bold py-2 px-4 rounded-xl"><FolderInput size={18} /> Select folder</button>
                        </div>
                        <input type="file" multiple ref={fileInputRef} accept=".pdf,.docx,.txt,.pptx,.ppt,.xlsx,.xls" onChange={handleFileChange} className="hidden" />
                        <input type="file" multiple webkitdirectory="" directory="" ref={folderInputRef} accept=".pdf,.docx,.txt,.pptx,.ppt,.xlsx,.xls" onChange={handleFileChange} className="hidden" />
                    </div>
                    <div className="mt-6">
                        <label className="mb-4 flex items-center justify-between">
                            Who can read these files?
                            <select value={documentRole} onChange={e => setDocumentRole(e.target.value)} className="bg-gray-900 p-2">
                                <option value="manager">Managers only</option>
                                <option value="employee">Everyone on the team</option>
                            </select>
                        </label>
                        <button onClick={handleUpload} disabled={files.length === 0 || loading} className="w-full bg-teal-600 hover:bg-teal-500 disabled:opacity-50 text-white font-bold p-4 rounded-xl">{loading ? "Indexing…" : "Upload documents"}</button>
                    </div>
                    {uploadStatus && <div className="mt-6 p-4 rounded-lg text-sm text-center font-medium bg-zinc-900/50 border border-gray-700 text-gray-300">{uploadStatus}</div>}
                </div>
                <div className="w-full max-w-2xl bg-gray-800 p-8 rounded-lg border border-gray-700 shadow-none">
                     <div className="flex justify-between items-center mb-4 border-b border-gray-700 pb-2">
                         <h3 className="text-lg font-bold text-white flex items-center gap-2"><FileDigit size={20} className="text-teal-400" /> Indexed documents </h3>
                         {databaseFiles.length > 0 && (
                             <div className="flex gap-2">
                                 <button onClick={handleSelectAll} className="text-xs bg-gray-700 hover:bg-gray-600 text-white py-1 px-3 rounded">{selectedFiles.size === databaseFiles.length ? "Deselect All" : "Select All"}</button>
                                 <button onClick={handleDeleteSelected} disabled={selectedFiles.size === 0} className="text-xs bg-red-600 hover:bg-red-500 disabled:opacity-50 text-white py-1 px-3 rounded">Delete Selected</button>
                             </div>
                         )}
                     </div>
                     {databaseFiles.length === 0 ? <p className="text-center text-gray-500 py-6 text-sm">Empty.</p> : (
                         <div className="space-y-2 max-h-64 overflow-y-auto pr-2">
                             {databaseFiles.map((doc, idx) => (
                                 <div key={idx} className={`flex justify-between items-center p-3 rounded-lg border ${selectedFiles.has(doc.name) ? 'bg-teal-900/20 border-teal-500/50' : 'bg-zinc-900/50 border-gray-700'} transition-colors cursor-pointer`} onClick={() => handleToggleSelect(doc.name)}>
                                     <div className="flex items-center gap-3 max-w-[80%]">
                                         <input type="checkbox" checked={selectedFiles.has(doc.name)} readOnly className="w-4 h-4 rounded bg-gray-800 border-gray-600 text-teal-500 focus:ring-teal-500 focus:ring-offset-gray-900" />
                                         <span className="text-gray-300 text-sm truncate">{doc.name}</span>
                                     </div>
                                     <button onClick={(e) => { e.stopPropagation(); handleDeleteDocument(doc.name); }} className="text-gray-500 hover:text-red-400 p-2 rounded-lg transition-all"><Trash2 size={16} /></button>
                                 </div>
                             ))}
                         </div>
                     )}
                </div>
            </div>
        )}

        {/* --- ADMIN TAB --- */}
        {activeTab === "admin" && currentUser.role === "manager" && (
            <div className="flex-1 flex flex-col p-12 bg-zinc-900 overflow-y-auto items-center">
               <div className="w-full max-w-2xl bg-gray-800 p-8 rounded-lg border border-gray-700 shadow-none">
                    <div className="text-center mb-10">
                        <div className="w-16 h-16 bg-green-900/30 rounded-full flex items-center justify-center mx-auto mb-4 text-green-400"><UserPlus size={32}/></div>
                        <h2 className="text-2xl font-bold text-white">Team</h2>
                    </div>
                    <div className="bg-zinc-900/50 p-6 rounded-xl border border-gray-700 mb-8">
                        <form onSubmit={handleCreateAccount} className="space-y-4">
                            <div className="grid grid-cols-2 gap-4">
                                <div>
                                    <label className="block text-xs text-zinc-300 mb-1 uppercase tracking-wide">Role</label>
                                    <select value={newRole} onChange={(e) => setNewRole(e.target.value)} className="w-full bg-gray-800 text-white p-3 rounded-lg border border-gray-600 focus:border-green-500 outline-none"><option value="manager">Manager</option><option value="employee">Employee</option></select>
                                </div>
                                <div>
                                    <label className="block text-xs text-zinc-300 mb-1 uppercase tracking-wide">Username</label>
                                    <input type="text" value={newUsername} onChange={(e) => setNewUsername(e.target.value)} className="w-full bg-gray-800 text-white p-3 rounded-lg border border-gray-600 focus:border-green-500 outline-none" required />
                                </div>
                            </div>
                            <div>
                                <label className="block text-xs text-zinc-300 mb-1 uppercase tracking-wide">Password</label>
                                <input type="password" minLength={12} placeholder="At least 12 characters" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} className="w-full bg-gray-800 text-white p-3 rounded-lg border border-gray-600 focus:border-green-500 outline-none" required />
                            </div>
                            <button type="submit" className="w-full bg-green-600 hover:bg-green-500 text-white font-bold py-3 mt-4 rounded-lg flex items-center justify-center gap-2"><UserPlus size={20} /> Create Account</button>
                        </form>
                        {adminMessage && <div className="mt-4 p-3 rounded-lg text-sm text-center font-medium bg-zinc-900/50 border border-gray-700 text-gray-300">{adminMessage}</div>}
                    </div>
                    <div className="bg-zinc-900/50 p-6 rounded-xl border border-gray-700">
                        <h3 className="text-lg font-bold text-white mb-4 border-b border-gray-700 pb-2">Accounts</h3>
                        <div className="space-y-3">
                            {userDB.map((user, idx) => (
                                <div key={idx} className="flex justify-between items-center bg-gray-800 p-3 rounded-lg border border-gray-700">
                                    <div className="flex flex-col"><span className="text-white font-medium">{user.username}</span><span className={`text-xs uppercase font-bold tracking-tight ${user.role === 'manager' ? 'text-teal-400' : 'text-green-400'}`}>{user.role}</span></div>
                                    <button aria-label={`Remove ${user.username}`} disabled={user.username === currentUser.username} onClick={() => handleDeleteUser(user.username)} className="text-zinc-300 hover:text-red-400 hover:bg-red-900/20 p-2 rounded-lg transition-all"><Trash2 size={18} /></button>
                                </div>
                            ))}
                        </div>
                    </div>
                </div>
            </div>
        )}

        {activeTab === "logs" && currentUser.role === "manager" && (
            <div className="flex-1 flex flex-col p-12 bg-zinc-900 overflow-y-auto items-center">
                <div className="w-full max-w-4xl bg-gray-800 p-8 rounded-lg border border-gray-700 shadow-none">
                    <div className="text-center mb-10">
                        <div className="w-16 h-16 bg-purple-900/30 rounded-full flex items-center justify-center mx-auto mb-4 text-purple-400"><ClipboardList size={32}/></div>
                        <h2 className="text-2xl font-bold text-white">Search history</h2>
                        <p className="text-zinc-300 mt-2">Review past questions, who asked them and when.</p>
                    </div>

                    <div className="bg-zinc-900/50 rounded-xl border border-gray-700 overflow-hidden">
                        <table className="w-full text-left border-collapse">
                            <thead>
                                <tr className="bg-gray-800/80 border-b border-gray-700 text-xs uppercase tracking-tight text-zinc-300">
                                    <th className="p-4 font-bold">Timestamp</th>
                                    <th className="p-4 font-bold">User</th>
                                    <th className="p-4 font-bold">Role</th>
                                    <th className="p-4 font-bold w-1/2">Query Prompt</th>
                                </tr>
                            </thead>
                            <tbody>
                                {auditLogs.length === 0 ? (
                                    <tr><td colSpan="4" className="p-8 text-center text-gray-500">No activity logged yet.</td></tr>
                                ) : (
                                    auditLogs.map((log, idx) => (
                                        <tr key={idx} className="border-b border-gray-700/50 hover:bg-gray-800/50 transition-colors">
                                            <td className="p-4 text-sm text-gray-300 whitespace-nowrap">{log.timestamp}</td>
                                            <td className="p-4 text-sm text-white font-medium">{log.username}</td>
                                            <td className="p-4 text-xs">
                                                <span className={`px-2 py-1 rounded-full bg-opacity-20 ${log.role === 'manager' ? 'bg-teal-500 text-teal-400' : 'bg-green-500 text-green-400'}`}>
                                                    {log.role}
                                                </span>
                                            </td>
                                            <td className="p-4 text-sm text-gray-300 italic">"{log.query}"</td>
                                        </tr>
                                    ))
                                )}
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        )}
      </div>
    </div>
  );
}
