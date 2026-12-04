(() => {
const openButton = document.querySelector("#av-chat-open");
const closeButton = document.querySelector("#av-chat-close");
const panel = document.querySelector("#av-chat-panel");
const form = document.querySelector("#av-chat-form");
const input = document.querySelector("#av-chat-input");
const sendButton = document.querySelector("#av-chat-send");
const messages = document.querySelector("#av-chat-messages");
const status = document.querySelector("#av-chat-status");
const suggestions = document.querySelector("#av-chat-suggestions");

const conversation = [];
let statusChecked = false;

function addMessage(role, text) {
  const bubble = document.createElement("div");
  bubble.className = `av-chat-message ${role}`;
  bubble.textContent = text;
  messages.append(bubble);
  messages.scrollTop = messages.scrollHeight;
  return bubble;
}

async function checkChatStatus() {
  if (statusChecked) return;
  statusChecked = true;
  try {
    const response = await fetch("/api/autovalue/chat/status");
    const result = await response.json();
    if (!response.ok || !result.ready) {
      status.textContent = "Chat is not configured yet";
      addMessage("notice", "The AI chat service is not connected yet. Add GROQ_API_KEY to the Vercel project settings to activate it.");
      suggestions.hidden = true;
    }
  } catch {
    status.textContent = "Connection unavailable";
  }
}

openButton.addEventListener("click", async () => {
  panel.hidden = false;
  openButton.setAttribute("aria-expanded", "true");
  openButton.hidden = true;
  input.focus();
  await checkChatStatus();
});

closeButton.addEventListener("click", () => {
  panel.hidden = true;
  openButton.hidden = false;
  openButton.setAttribute("aria-expanded", "false");
  openButton.focus();
});

suggestions.addEventListener("click", (event) => {
  const button = event.target.closest("[data-prompt]");
  if (!button) return;
  input.value = button.dataset.prompt;
  input.focus();
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = input.value.trim();
  if (!message || sendButton.disabled) return;

  addMessage("user", message);
  input.value = "";
  sendButton.disabled = true;
  const typing = addMessage("typing", "AutoValue is thinking…");

  try {
    const response = await fetch("/api/autovalue/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message, history: conversation.slice(-12) }),
    });
    const result = await response.json();
    typing.remove();
    if (!response.ok) {
      throw new Error(result.detail || "The chat service is temporarily unavailable.");
    }
    conversation.push({ role: "user", content: message }, { role: "assistant", content: result.reply });
    addMessage("assistant", result.reply);
  } catch (error) {
    typing.remove();
    addMessage("notice", error.message || "The chat service is temporarily unavailable.");
  } finally {
    sendButton.disabled = false;
    input.focus();
  }
});
})();
