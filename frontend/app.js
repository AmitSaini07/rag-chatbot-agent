/**
 * Document Q&A RAG Chatbot - frontend logic.
 * Talks to the FastAPI backend at /api/*. No build step required.
 */
const API_BASE = ""; // same-origin; set to e.g. "http://localhost:8000" if hosted separately
const SESSION_STORAGE_KEY = "rag_chatbot_session_id";

const el = {
  dropZone: document.getElementById("dropZone"),
  fileInput: document.getElementById("fileInput"),
  docList: document.getElementById("docList"),
  docCount: document.getElementById("docCount"),
  uploadStatus: document.getElementById("uploadStatus"),
  newSessionBtn: document.getElementById("newSessionBtn"),
  sessionLabel: document.getElementById("sessionLabel"),
  messages: document.getElementById("messages"),
  chatForm: document.getElementById("chatForm"),
  questionInput: document.getElementById("questionInput"),
  sendBtn: document.getElementById("sendBtn"),
};

let sessionId = null;

// --------------------------------------------------------------------- //
// Session bootstrap
// --------------------------------------------------------------------- //
async function initSession() {
  const stored = localStorage.getItem(SESSION_STORAGE_KEY);
  if (stored) {
    const res = await fetch(`${API_BASE}/api/session/${stored}`);
    if (res.ok) {
      const data = await res.json();
      sessionId = data.session_id;
      renderDocs(data.documents);
      updateSessionLabel();
      toggleChatInput();
      return;
    }
  }
  await createNewSession();
}

async function createNewSession() {
  const res = await fetch(`${API_BASE}/api/session`, { method: "POST" });
  const data = await res.json();
  sessionId = data.session_id;
  localStorage.setItem(SESSION_STORAGE_KEY, sessionId);
  renderDocs([]);
  clearMessages();
  updateSessionLabel();
  toggleChatInput();
}

function updateSessionLabel() {
  el.sessionLabel.textContent = sessionId ? `Session: ${sessionId.slice(0, 8)}...` : "No active session";
}

// --------------------------------------------------------------------- //
// Document list rendering
// --------------------------------------------------------------------- //
function renderDocs(documents) {
  el.docList.innerHTML = "";
  el.docCount.textContent = documents.length;

  if (documents.length === 0) {
    const li = document.createElement("li");
    li.className = "doc-item";
    li.style.justifyContent = "center";
    li.style.color = "var(--muted)";
    li.textContent = "No documents yet";
    el.docList.appendChild(li);
    return;
  }

  documents.forEach((doc) => {
    const li = document.createElement("li");
    li.className = "doc-item";
    li.innerHTML = `
      <div class="doc-meta">
        <div class="doc-name" title="${escapeHtml(doc.filename)}">${escapeHtml(doc.filename)}</div>
        <div class="doc-sub">${doc.num_chunks} chunks</div>
      </div>
      <button title="Remove document" data-doc-id="${doc.doc_id}">✕</button>
    `;
    li.querySelector("button").addEventListener("click", () => removeDocument(doc.doc_id));
    el.docList.appendChild(li);
  });
}

async function removeDocument(docId) {
  const res = await fetch(`${API_BASE}/api/documents/${sessionId}/${docId}`, { method: "DELETE" });
  if (res.ok) {
    const data = await res.json();
    renderDocs(data.remaining_documents);
    toggleChatInput();
  }
}

function toggleChatInput() {
  const hasDocs = el.docCount.textContent !== "0";
  el.questionInput.disabled = !hasDocs;
  el.sendBtn.disabled = !hasDocs;
  el.questionInput.placeholder = hasDocs
    ? "Ask a question about your document(s)..."
    : "Upload a document to start asking questions...";
}

// --------------------------------------------------------------------- //
// Upload handling
// --------------------------------------------------------------------- //
el.dropZone.addEventListener("click", () => el.fileInput.click());
el.dropZone.addEventListener("dragover", (e) => {
  e.preventDefault();
  el.dropZone.classList.add("dragover");
});
el.dropZone.addEventListener("dragleave", () => el.dropZone.classList.remove("dragover"));
el.dropZone.addEventListener("drop", (e) => {
  e.preventDefault();
  el.dropZone.classList.remove("dragover");
  if (e.dataTransfer.files.length) uploadFiles(e.dataTransfer.files);
});
el.fileInput.addEventListener("change", () => {
  if (el.fileInput.files.length) uploadFiles(el.fileInput.files);
  el.fileInput.value = "";
});

async function uploadFiles(fileList) {
  const formData = new FormData();
  formData.append("session_id", sessionId);
  Array.from(fileList).forEach((f) => formData.append("files", f));

  setUploadStatus(`Uploading ${fileList.length} file(s)...`, "");

  try {
    const res = await fetch(`${API_BASE}/api/upload`, { method: "POST", body: formData });
    const data = await res.json();

    if (!res.ok) {
      setUploadStatus(data.detail || "Upload failed.", "error");
      return;
    }

    renderDocs(data.documents);
    toggleChatInput();
    setUploadStatus(data.message, data.message.includes("issues") ? "error" : "success");
  } catch (err) {
    setUploadStatus("Network error while uploading.", "error");
  }
}

function setUploadStatus(text, kind) {
  el.uploadStatus.textContent = text;
  el.uploadStatus.className = "upload-status" + (kind ? ` ${kind}` : "");
}

// --------------------------------------------------------------------- //
// Chat
// --------------------------------------------------------------------- //
el.chatForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const question = el.questionInput.value.trim();
  if (!question) return;

  addMessage("user", question);
  el.questionInput.value = "";
  el.sendBtn.disabled = true;

  const typingEl = addTypingIndicator();

  try {
    const res = await fetch(`${API_BASE}/api/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: sessionId, question }),
    });
    const data = await res.json();
    typingEl.remove();

    if (!res.ok) {
      addMessage("bot", data.detail || "Something went wrong.", { noContext: true });
      return;
    }

    addMessage("bot", data.answer, { noContext: !data.grounded, sources: data.sources });
  } catch (err) {
    typingEl.remove();
    addMessage("bot", "Network error - please try again.", { noContext: true });
  } finally {
    el.sendBtn.disabled = false;
    el.questionInput.focus();
  }
});

function clearMessages() {
  el.messages.innerHTML = `
    <div class="empty-state">
      <div class="empty-icon">💬</div>
      <p>Upload a PDF or DOCX to get started, then ask a question about its contents.</p>
    </div>`;
}

function addMessage(role, text, opts = {}) {
  const emptyState = el.messages.querySelector(".empty-state");
  if (emptyState) emptyState.remove();

  const wrap = document.createElement("div");
  wrap.className = `msg ${role}`;

  const bubble = document.createElement("div");
  bubble.className = "bubble" + (opts.noContext ? " no-context" : "");
  bubble.textContent = text;
  wrap.appendChild(bubble);

  if (opts.sources && opts.sources.length) {
    const sourcesWrap = document.createElement("div");
    sourcesWrap.className = "sources";
    opts.sources.forEach((s) => {
      const chip = document.createElement("span");
      chip.className = "source-chip";
      chip.title = s.snippet;
      chip.textContent = `📄 ${s.filename} · ${(s.score * 100).toFixed(0)}%`;
      sourcesWrap.appendChild(chip);
    });
    wrap.appendChild(sourcesWrap);
  }

  el.messages.appendChild(wrap);
  el.messages.scrollTop = el.messages.scrollHeight;
  return wrap;
}

function addTypingIndicator() {
  const wrap = document.createElement("div");
  wrap.className = "msg bot";
  wrap.innerHTML = `<div class="bubble"><div class="typing"><span></span><span></span><span></span></div></div>`;
  el.messages.appendChild(wrap);
  el.messages.scrollTop = el.messages.scrollHeight;
  return wrap;
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

// --------------------------------------------------------------------- //
el.newSessionBtn.addEventListener("click", async () => {
  if (confirm("Start a new session? This clears the current document list from view (files remain stored under the old session).")) {
    await createNewSession();
  }
});

initSession();
