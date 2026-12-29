let chatId = null;

const chatToggle = document.getElementById("chatToggle");
const chatWidget = document.getElementById("chatWidget");
const chatClose = document.getElementById("chatClose");
const chatMessages = document.getElementById("chatMessages");
const chatForm = document.getElementById("chatForm");
const chatInput = document.getElementById("chatInput");
const reportBtn = document.getElementById("reportBtn");
const resetChatBtn = document.getElementById("resetChatBtn");
const chatStatus = document.getElementById("chatStatus");

function openChat() {
  chatWidget.classList.remove("is-hidden");
  chatInput.focus();
}

function closeChat() {
  chatWidget.classList.add("is-hidden");
}

function toggleChat() {
  if (chatWidget.classList.contains("is-hidden")) {
    openChat();
  } else {
    closeChat();
  }
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function formatRichMessage(value) {
  // Support keeps copied formatting from customer messages so order details remain readable.
  return String(value || "").replaceAll("\n", "<br>");
}

function renderMessages(messages) {
  chatMessages.innerHTML = "";
  messages.forEach((message) => {
    const item = document.createElement("div");
    item.className = `message-bubble ${message.role === "assistant" ? "assistant" : "visitor"}`;

    const roleLabel = message.role === "assistant" ? "Support" : "You";
    item.innerHTML = `
      <span class="message-role">${escapeHtml(roleLabel)}</span>
      <div class="message-content">${formatRichMessage(message.content)}</div>
    `;
    chatMessages.appendChild(item);
  });
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

async function bootstrapConversation() {
  const response = await fetch("/api/chat/reset", {
    method: "POST",
    headers: { "Content-Type": "application/json" }
  });
  const data = await response.json();
  chatId = data.chat_id;
  renderMessages(data.messages);
}

async function sendMessage(message) {
  const response = await fetch("/api/chat/send", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      chat_id: chatId,
      message
    })
  });

  const data = await response.json();
  chatId = data.chat_id;
  renderMessages(data.messages);
}

async function reportTranscript() {
  chatStatus.textContent = "Forwarding your transcript to support...";
  const response = await fetch("/api/report", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ chat_id: chatId })
  });
  const data = await response.json();

  if (data.status === "ok") {
    if (data.bot_status === "sent") {
      chatStatus.textContent = "Your transcript has been forwarded to our support team.";
    } else if (data.bot_status === "rejected") {
      chatStatus.textContent = "We could not submit your transcript automatically. Please try again.";
    } else {
      chatStatus.textContent = "Your transcript was saved, but the support queue is temporarily unavailable.";
    }
  } else {
    chatStatus.textContent = data.message || "We could not find this conversation.";
  }
}

chatToggle.addEventListener("click", toggleChat);
chatClose.addEventListener("click", closeChat);

chatForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = chatInput.value.trim();
  if (!message) return;
  await sendMessage(message);
  chatInput.value = "";
  chatStatus.textContent = "Conversation updated.";
});

reportBtn.addEventListener("click", async () => {
  await reportTranscript();
});

resetChatBtn.addEventListener("click", async () => {
  await bootstrapConversation();
  chatStatus.textContent = "Conversation reset.";
});

const botHealthDot = document.getElementById("botHealthDot");
const botHealthLabel = document.getElementById("botHealthLabel");

async function checkBotHealth() {
  try {
    const response = await fetch("/api/health", { method: "GET" });
    const data = await response.json();
    const online = response.ok && data.status === "ok";
    botHealthDot.className = "bot-health-dot " + (online ? "online" : "offline");
    botHealthLabel.className = online ? "online" : "offline";
    botHealthLabel.textContent = online ? "Support is online" : "Support is offline";
  } catch (_) {
    botHealthDot.className = "bot-health-dot offline";
    botHealthLabel.className = "offline";
    botHealthLabel.textContent = "Support is offline";
  }
}

bootstrapConversation().then(() => {
  chatStatus.textContent = "You can ask about ingredients, delivery, or an order issue.";
});

checkBotHealth();
setInterval(checkBotHealth, 30000);
