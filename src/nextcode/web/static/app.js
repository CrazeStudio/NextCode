const API = "/api";
const MESSAGES = document.getElementById("messages");
const COMPOSER = document.getElementById("composer");
const INPUT = document.getElementById("messageInput");
const SEND_BTN = document.getElementById("sendBtn");
const TITLE = document.getElementById("chatTitle");
const STATUS = document.getElementById("chatStatus");
const LIST = document.getElementById("conversationList");
const PROVIDER = document.getElementById("providerSelect");
const BTN_NEW = document.getElementById("btnNewChat");
const BTN_CLEANUP = document.getElementById("btnCleanup");

let currentConvId = null;

function esc(t) {
  const d = document.createElement("div");
  d.textContent = t;
  return d.innerHTML;
}

function formatTime(ts) {
  if (!ts) return "";
  const d = new Date(ts * 1000);
  return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function addBubble(role, content, time) {
  const wrap = document.createElement("div");
  wrap.className = `message ${role}`;
  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.innerHTML = renderContent(content);
  const meta = document.createElement("div");
  meta.className = "meta";
  meta.textContent = formatTime(time);
  wrap.appendChild(bubble);
  wrap.appendChild(meta);
  MESSAGES.appendChild(wrap);
  scrollBottom();
  return wrap;
}

function renderContent(text) {
  let html = text.replace(/```([\s\S]*?)```/g, (m, code) => {
    const lines = code.split("\n");
    const lang = lines[0] || "";
    const body = lines.slice(1).join("\n");
    return `<pre><code class="lang-${esc(lang)}">${esc(body)}</code></pre>`;
  });
  html = html.replace(/`([^`]+)`/g, "<code>$1</code>");
  html = html.replace(/\n/g, "<br>");
  return html;
}

function showTyping(show) {
  let el = document.getElementById("typing-indicator");
  if (show) {
    if (el) return;
    el = document.createElement("div");
    el.id = "typing-indicator";
    el.className = "message assistant";
    el.innerHTML = `<div class="bubble"><span class="typing">NextCode is thinking…</span></div>`;
    MESSAGES.appendChild(el);
    scrollBottom();
  } else if (el) {
    el.remove();
  }
}

function setStatus(t) { STATUS.textContent = t; }
function scrollBottom() { MESSAGES.scrollTop = MESSAGES.scrollHeight; }

async function loadConversations() {
  const res = await fetch(`${API}/conversations`);
  const convs = await res.json();
  LIST.innerHTML = "";
  convs.forEach((c) => {
    const item = document.createElement("button");
    item.className = `conv-item ${c.id === currentConvId ? "active" : ""}`;
    item.innerHTML = `
      <div>
        <div class="conv-title">${esc(c.title || "New Conversation")}</div>
        <div class="conv-meta">${formatTime(c.updated_at)}</div>
      </div>
    `;
    item.onclick = () => openConversation(c.id, c.title || "New Conversation");
    LIST.appendChild(item);
  });
}

async function openConversation(id, title) {
  currentConvId = id;
  TITLE.textContent = title;
  MESSAGES.innerHTML = "";
  const res = await fetch(`${API}/conversations/${id}`);
  const conv = await res.json();
  (conv.messages || []).forEach((m) => addBubble(m.role, m.content, m.created_at));
  updateListActive(id);
  scrollBottom();
  setStatus("Idle");
}

function updateListActive(id) {
  document.querySelectorAll(".conv-item").forEach((el) => {
    el.classList.toggle("active", el.onclick.toString().includes(id));
  });
}

async function createConversation() {
  const res = await fetch(`${API}/conversations`, { method: "POST" });
  const data = await res.json();
  currentConvId = data.conversation_id;
  TITLE.textContent = "New Conversation";
  MESSAGES.innerHTML = `<div class="empty-state">Start a conversation — ask me to write, debug, or refactor code.</div>`;
  setStatus("Idle");
  await loadConversations();
  updateListActive(currentConvId);
  INPUT.focus();
}

async function sendMessage() {
  const text = INPUT.value.trim();
  if (!text) return;
  INPUT.value = "";
  SEND_BTN.disabled = true;

  addBubble("user", text, Date.now() / 1000);
  showTyping(true);
  setStatus("Thinking…");

  try {
    const res = await fetch(`${API}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        message: text,
        conversation_id: currentConvId,
        provider: PROVIDER.value,
      }),
    });
    const data = await res.json();
    if (!currentConvId) currentConvId = data.conversation_id;
    if (!res.ok) throw new Error(data.detail || "Request failed");

    showTyping(false);
    if (data.response) {
      addBubble("assistant", data.response, Date.now() / 1000);
      TITLE.textContent = data.response.split("\n")[0].slice(0, 40) || "New Conversation";
    }
    setStatus("Idle");
    await loadConversations();
  } catch (err) {
    showTyping(false);
    addBubble("assistant", `Error: ${err.message}`, Date.now() / 1000);
    setStatus("Error");
  } finally {
    SEND_BTN.disabled = false;
    INPUT.focus();
    scrollBottom();
  }
}

async function cleanupOld() {
  if (!confirm("Delete conversations not used in the last 3 months?")) return;
  const res = await fetch(`${API}/cleanup`, { method: "POST" });
  const data = await res.json();
  alert(`Removed ${data.removed} old conversation(s).`);
  await loadConversations();
}

COMPOSER.onsubmit = (e) => { e.preventDefault(); sendMessage(); };
INPUT.oninput = () => { SEND_BTN.disabled = !INPUT.value.trim(); };
BTN_NEW.onclick = createConversation;
BTN_CLEANUP.onclick = cleanupOld;

createConversation();