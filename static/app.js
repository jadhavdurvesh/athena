const form = document.getElementById("chat-form");
const input = document.getElementById("prompt");
const sendButton = document.getElementById("send");
const messagesEl = document.getElementById("messages");
const newChatButton = document.getElementById("new-chat");
const STORAGE_KEY = "athena-chat-v1";

let history = [];
let busy = false;

function saveHistory() {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(history.slice(-30)));
  } catch (_) {
    // Browser storage may be unavailable; the current chat still works.
  }
}

function loadHistory() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
    if (Array.isArray(saved)) {
      history = saved.filter(item =>
        item && ["user", "assistant"].includes(item.role) &&
        typeof item.content === "string"
      ).slice(-30);
    }
  } catch (_) {
    history = [];
  }
}

function renderMessage(role, content, extraClass = "") {
  const welcome = document.getElementById("welcome");
  if (welcome) welcome.remove();

  const row = document.createElement("div");
  row.className = `message ${role} ${extraClass}`.trim();

  const avatar = document.createElement("div");
  avatar.className = "avatar";
  avatar.textContent = role === "user" ? "YOU" : "Α";

  const body = document.createElement("div");
  body.className = "message-body";
  // textContent prevents model responses from being interpreted as HTML.
  body.textContent = content;

  row.append(avatar, body);
  messagesEl.appendChild(row);
  messagesEl.scrollTop = messagesEl.scrollHeight;
  return row;
}

function showWelcomeIfEmpty() {
  if (messagesEl.children.length) return;
  messagesEl.innerHTML = `
    <div id="welcome" class="welcome">
      <div class="welcome-symbol">Α</div>
      <div class="eyebrow">ATHENA · EXPERIMENTAL INTELLIGENCE</div>
      <h1>Glory to Athena.</h1>
      <p>Your cloud-based AI agent, powered by NVIDIA Nemotron.</p>
      <div class="suggestions">
        <button class="suggestion" data-prompt="Calculate 125 multiplied by 48.">Calculate 125 × 48 <span>↗</span></button>
        <button class="suggestion" data-prompt="What time is it right now?">Check the current time <span>↗</span></button>
        <button class="suggestion" data-prompt="Explain how an AI agent uses tools.">Explore AI agents <span>↗</span></button>
      </div>
    </div>`;
}

function renderHistory() {
  messagesEl.innerHTML = "";
  if (!history.length) {
    showWelcomeIfEmpty();
    return;
  }
  history.forEach(item => renderMessage(item.role, item.content));
}

async function sendMessage(text) {
  if (busy || !text.trim()) return;

  busy = true;
  sendButton.disabled = true;
  input.disabled = true;

  history.push({ role: "user", content: text.trim() });
  history = history.slice(-30);
  renderMessage("user", text.trim());
  saveHistory();

  const typing = renderMessage("assistant", "ATHENA is thinking…", "typing");

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ messages: history })
    });
    const data = await response.json();
    typing.remove();

    if (!response.ok) {
      renderMessage("assistant", data.error || "The request failed.", "error");
      history.pop();
      saveHistory();
    } else {
      history.push({ role: "assistant", content: data.reply });
      history = history.slice(-30);
      renderMessage("assistant", data.reply);
      saveHistory();
    }
  } catch (_) {
    typing.remove();
    renderMessage("assistant", "Could not reach ATHENA's server. Check your connection and try again.", "error");
    history.pop();
    saveHistory();
  } finally {
    busy = false;
    sendButton.disabled = false;
    input.disabled = false;
    input.focus();
  }
}

form.addEventListener("submit", event => {
  event.preventDefault();
  const message = input.value;
  input.value = "";
  input.style.height = "auto";
  sendMessage(message);
});

input.addEventListener("input", () => {
  input.style.height = "auto";
  input.style.height = Math.min(input.scrollHeight, 180) + "px";
});

input.addEventListener("keydown", event => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    form.requestSubmit();
  }
});

messagesEl.addEventListener("click", event => {
  const button = event.target.closest("[data-prompt]");
  if (button) sendMessage(button.dataset.prompt);
});

newChatButton.addEventListener("click", () => {
  history = [];
  saveHistory();
  renderHistory();
  input.focus();
});

loadHistory();
renderHistory();
