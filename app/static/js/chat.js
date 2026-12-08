"use strict";

const TOKEN_KEY = "itc_guest_token";
const CONVERSATIONS_KEY = "itc_conversations";
const WELCOME_MESSAGES = [
  "Got a question, an idea or a problem to solve? I'm all ears. Let's have a chat!",
  "Right then, what are we getting stuck into today?",
  "Technology, creativity, big ideas or the meaning of life? Go on, give me a challenge!",
  "Well, you found me! What can I help you figure out?",
  "Have a thought bubbling away? Let's turn it into something brilliant."
];

const form = document.getElementById("chat-form");
const input = document.getElementById("message-input");
const sendButton = document.getElementById("send-button");
const messages = document.getElementById("messages");
const welcome = document.getElementById("welcome");
const conversationList = document.getElementById("conversation-list");
const sidebar = document.getElementById("sidebar");
const sidebarScrim = document.getElementById("sidebar-scrim");
const modelSelect = document.getElementById("model-select");
const modelStatus = document.getElementById("model-status");

let activeConversationId = null;
let conversations = [];
let busy = false;
let listRequestVersion = 0;

function renderAssistantContent(container, markdown) {
  const source = String(markdown ?? "");
  if (window.marked && window.DOMPurify) {
    const raw = window.marked.parse(source, { breaks: true, gfm: true });
    container.innerHTML = window.DOMPurify.sanitize(raw, { USE_PROFILES: { html: true } });
    container.querySelectorAll("pre").forEach(pre => {
      const code = pre.querySelector("code");
      const wrap = document.createElement("div"); wrap.className = "code-block-wrap";
      const bar = document.createElement("div"); bar.className = "code-block-bar";
      const lang = (code?.className.match(/language-([\w-]+)/) || [])[1] || "CODE";
      const tag = document.createElement("span"); tag.textContent = lang.toUpperCase();
      const copy = document.createElement("button"); copy.type = "button"; copy.className = "copy-code"; copy.textContent = "Copy code";
      copy.addEventListener("click", async () => { try { await navigator.clipboard.writeText(code?.textContent || pre.textContent); copy.textContent = "Copied!"; setTimeout(() => copy.textContent = "Copy code", 1400); } catch { copy.textContent = "Select code to copy"; } });
      bar.append(tag, copy); pre.parentNode.insertBefore(wrap, pre); wrap.append(bar, pre);
    });
    container.querySelectorAll("a").forEach(a => { a.target = "_blank"; a.rel = "noopener noreferrer"; });
  } else container.textContent = source;
}

function rotateWelcomeMessage() {
  const target = document.getElementById("welcome-message");
  if (!target) return;
  const choice = WELCOME_MESSAGES[Math.floor(Math.random() * WELCOME_MESSAGES.length)];
  target.textContent = choice;
}


async function loadModels() {
  if (!modelSelect) return;
  try {
    const response = await fetch("/api/models", { cache: "no-store" });
    const data = await response.json().catch(() => ({}));
    if (!response.ok || !Array.isArray(data.models)) throw new Error(data.error || "Model catalogue unavailable.");
    modelSelect.replaceChildren();
    data.models.forEach(model => {
      const option = document.createElement("option");
      option.value = model.id;
      option.textContent = model.name;
      option.title = model.description || "";
      modelSelect.appendChild(option);
    });
    modelSelect.value = data.default_model || "openrouter/free";
    if (modelStatus) modelStatus.textContent = data.provider_configured ? "Ready when you are ☘" : "Getting Waffler ready";
  } catch (error) {
    if (modelStatus) modelStatus.textContent = "Waffler is warming up…";
    console.error("Model catalogue:", error);
  }
}

function getToken() {
  try { return sessionStorage.getItem(TOKEN_KEY); }
  catch { return null; }
}
function setToken(token) {
  try { sessionStorage.setItem(TOKEN_KEY, token); }
  catch (error) { console.warn("Session storage is unavailable.", error); }
}
function clearToken() {
  try {
    sessionStorage.removeItem(TOKEN_KEY);
    sessionStorage.removeItem(CONVERSATIONS_KEY);
  } catch (error) { console.warn("Could not clear session storage.", error); }
}
function closeSidebar() {
  sidebar.classList.remove("open");
  sidebarScrim.classList.remove("visible");
}
function toggleSidebar() {
  const open = !sidebar.classList.contains("open");
  sidebar.classList.toggle("open", open);
  sidebarScrim.classList.toggle("visible", open);
}
function scrollToLatest() {
  const area = document.getElementById("chat-area");
  area.scrollTop = area.scrollHeight;
}
function showChat() {
  welcome.hidden = true;
}
function showWelcome() {
  messages.replaceChildren();
  welcome.hidden = false;
}
function addMessage(role, content, options = {}) {
  const safeRole = role === "user" ? "user" : "assistant";
  const row = document.createElement("article");
  row.className = `message ${safeRole}${options.pending ? " pending" : ""}`;
  if (options.id) row.dataset.messageId = options.id;

  const avatar = document.createElement("div");
  avatar.className = "message-avatar";
  if (safeRole === "user") avatar.textContent = "YOU";
  else { const logo = document.createElement("img"); logo.src = "/static/images/waffler-badge.jpg"; logo.alt = ""; avatar.appendChild(logo); }
  avatar.setAttribute("aria-hidden", "true");

  const body = document.createElement("div");
  body.className = "message-body";

  const label = document.createElement("div");
  label.className = "message-role";
  label.textContent = safeRole === "user" ? "YOU" : "WAFFLER";

  const text = document.createElement("div");
  text.className = "message-content";
  if (safeRole === "assistant" && !options.pending) renderAssistantContent(text, content);
  else text.textContent = String(content ?? "");

  body.append(label, text);
  row.append(avatar, body);
  messages.appendChild(row);
  scrollToLatest();
  return row;
}
function renderConversationList() {
  conversationList.replaceChildren();
  if (!conversations.length) {
    const empty = document.createElement("div");
    empty.className = "empty-list";
    empty.textContent = "Your conversations will appear here.";
    conversationList.appendChild(empty);
    return;
  }
  conversations.forEach(item => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "conversation-item" + (item.id === activeConversationId ? " active" : "");
    button.textContent = item.title || "New conversation";
    button.title = item.title || "New conversation";
    button.setAttribute("aria-current", item.id === activeConversationId ? "true" : "false");
    button.addEventListener("click", () => loadConversation(item.id));
    conversationList.appendChild(button);
  });
}
async function refreshConversations() {
  const token = getToken();
  const requestVersion = ++listRequestVersion;
  if (!token) {
    conversations = [];
    renderConversationList();
    return;
  }
  try {
    const response = await fetch("/api/conversations", {
      method: "GET",
      headers: { "X-Conversation-Token": token },
      cache: "no-store"
    });
    if (response.status === 401 || response.status === 403) {
      clearToken();
      conversations = [];
      renderConversationList();
      return;
    }
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.error || "Unable to retrieve conversations.");
    if (requestVersion !== listRequestVersion) return;
    conversations = Array.isArray(data.conversations) ? data.conversations : [];
    try { sessionStorage.setItem(CONVERSATIONS_KEY, JSON.stringify(conversations)); } catch {}
    renderConversationList();
  } catch (error) {
    console.error("Conversation history:", error);
    renderConversationList();
  }
}
function startNewConversation() {
  activeConversationId = null;
  showWelcome();
  renderConversationList();
  closeSidebar();
  input.focus();
}
async function loadConversation(id) {
  const token = getToken();
  if (!token) {
    startNewConversation();
    return;
  }
  closeSidebar();
  messages.replaceChildren();
  showChat();
  addMessage("assistant", "Loading your conversation…", { pending: true });
  try {
    const response = await fetch(`/api/conversations/${encodeURIComponent(id)}`, {
      method: "GET",
      headers: { "X-Conversation-Token": token },
      cache: "no-store"
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.error || "Unable to load this conversation.");
    activeConversationId = id;
    messages.replaceChildren();
    if (Array.isArray(data.messages)) {
      data.messages.forEach(message => addMessage(message.role, message.content, { id: message.id }));
    }
    renderConversationList();
    scrollToLatest();
  } catch (error) {
    messages.replaceChildren();
    addMessage("assistant", error.message);
  }
}
function upsertConversation(id, title) {
  if (!id) return;
  const existing = conversations.find(item => item.id === id);
  if (existing) {
    if (title) existing.title = title;
  } else {
    conversations.unshift({ id, title: title || "New conversation" });
  }
  conversations.sort((a, b) => String(b.updated_at || "").localeCompare(String(a.updated_at || "")));
  try { sessionStorage.setItem(CONVERSATIONS_KEY, JSON.stringify(conversations)); } catch {}
  renderConversationList();
}
async function sendMessage(rawText) {
  const message = String(rawText || "").trim();
  if (busy || !message) return;

  busy = true;
  sendButton.disabled = true;
  input.disabled = true;
  showChat();
  addMessage("user", message);
  const pending = addMessage("assistant", "Preparing your workspace response…", { pending: true });

  const payload = { message, model: modelSelect?.value || "openrouter/free" };
  if (activeConversationId) payload.conversation_id = activeConversationId;
  const headers = { "Content-Type": "application/json" };
  const token = getToken();
  if (token) headers["X-Conversation-Token"] = token;

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers,
      body: JSON.stringify(payload)
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.error || "Your message could not be saved.");

    if (data.guest_token) setToken(data.guest_token);
    activeConversationId = data.conversation_id || activeConversationId;
    upsertConversation(activeConversationId, message.slice(0, 60));

    pending.classList.remove("pending");
    const responseText = data.reply || "The AI returned an empty response.";
    renderAssistantContent(pending.querySelector(".message-content"), responseText);
    const roleLabel = pending.querySelector(".message-role");
    if (roleLabel && data.model_label) roleLabel.textContent = "WAFFLER";
    await refreshConversations();
  } catch (error) {
    pending.classList.remove("pending");
    pending.querySelector(".message-content").textContent = `Connection message: ${error.message}`;
  } finally {
    busy = false;
    sendButton.disabled = false;
    input.disabled = false;
    input.focus();
    scrollToLatest();
  }
}

form.addEventListener("submit", event => {
  event.preventDefault();
  if (busy) return;
  const text = input.value;
  if (!text.trim()) return;
  input.value = "";
  input.style.height = "auto";
  sendMessage(text);
});
input.addEventListener("input", () => {
  input.style.height = "auto";
  input.style.height = `${Math.min(input.scrollHeight, 160)}px`;
});
input.addEventListener("keydown", event => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    form.requestSubmit();
  }
});
document.getElementById("new-chat").addEventListener("click", startNewConversation);
document.getElementById("mobile-menu").addEventListener("click", toggleSidebar);
document.getElementById("sidebar-close").addEventListener("click", closeSidebar);
sidebarScrim.addEventListener("click", closeSidebar);
document.querySelectorAll(".suggestion").forEach(button => {
  button.addEventListener("click", () => sendMessage(button.dataset.prompt));
});

rotateWelcomeMessage();
loadModels();
renderConversationList();
refreshConversations();
