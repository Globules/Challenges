const chatToggle = document.getElementById('chatToggle');
const chatWidget = document.getElementById('chatWidget');
const chatClose = document.getElementById('chatClose');
const chatMessages = document.getElementById('chatMessages');
const chatForm = document.getElementById('chatForm');
const chatInput = document.getElementById('chatInput');
const resetChatBtn = document.getElementById('resetChatBtn');
const chatStatus = document.getElementById('chatStatus');
const shareUrl = document.getElementById('shareUrl');
const shareBtn = document.getElementById('shareBtn');
const botHealthDot = document.getElementById('botHealthDot');
const botHealthLabel = document.getElementById('botHealthLabel');

function openChat() {
  if (!chatWidget) return;
  chatWidget.classList.remove('is-hidden');
  chatToggle?.classList.add('is-active');
  window.setTimeout(() => chatInput?.focus(), 50);
}

function closeChat() {
  if (!chatWidget) return;
  chatWidget.classList.add('is-hidden');
  chatToggle?.classList.remove('is-active');
}

function toggleChat() {
  if (!chatWidget) return;
  if (chatWidget.classList.contains('is-hidden')) {
    openChat();
  } else {
    closeChat();
  }
}

function escapeHtml(value) {
  return String(value)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#039;');
}

function formatMessage(value) {
  return escapeHtml(value || '').replaceAll('\n', '<br>');
}

function renderMessages(messages) {
  if (!chatMessages) return;
  chatMessages.innerHTML = '';

  messages.forEach((message) => {
    const item = document.createElement('div');
    const role = message.role === 'assistant' ? 'assistant' : 'visitor';
    const roleLabel = role === 'assistant' ? 'Support' : 'You';

    item.className = `message-row ${role}`;
    item.innerHTML = `
      <div class="message-bubble ${role}">
        <span class="message-role">${escapeHtml(roleLabel)}</span>
        <div class="message-content">${formatMessage(message.content)}</div>
      </div>
    `;

    chatMessages.appendChild(item);
  });

  const helperCard = document.createElement('div');
  helperCard.className = 'link-helper-card';
  helperCard.innerHTML = `
    <div class="link-helper-head">
      <strong>Need support to review an order page?</strong>
      <span>Paste the order-status page below and we will forward the same page to a reviewer.</span>
    </div>
  `;
  chatMessages.appendChild(helperCard);

  chatMessages.scrollTop = chatMessages.scrollHeight;
}

async function bootstrapConversation() {
  const response = await fetch('/api/chat/reset', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' }
  });

  const data = await response.json();
  renderMessages(data.messages);
}

async function sendMessage(message) {
  const response = await fetch('/api/chat/send', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message })
  });

  const data = await response.json();
  renderMessages(data.messages);
}

function normalizeSharedUrl(input) {
  const value = (input || '').trim();
  if (!value) return '';
    try {
    const parsed = new URL(value, window.location.origin);
    if (parsed.hostname === 'localhost' || parsed.hostname === '127.0.0.1') {
      parsed.protocol = 'http:';
      parsed.port = '';
      parsed.hostname = '127.0.0.1';
    }
    return parsed.toString();
  } catch (_error) {
    return value;
  }
}

async function reportLink() {
  const url = normalizeSharedUrl(shareUrl?.value || '');

  if (!url) {
    chatStatus.textContent = 'Paste an order status page before forwarding it to support.';
    shareUrl?.focus();
    return;
  }

  chatStatus.textContent = 'Forwarding your page to the support queue…';
  shareBtn?.setAttribute('disabled', 'disabled');

  try {
    const response = await fetch('/api/report-link', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url })
    });

    const data = await response.json();

    if (data.status !== 'ok') {
      chatStatus.textContent = data.message || 'We could not send that page right now.';
      return;
    }

    if (data.bot_status === 'sent') {
      chatStatus.textContent = 'Order page shared. A support reviewer will open the same page you sent.';
    } else if (data.bot_status === 'rejected') {
      chatStatus.textContent = 'That link could not be reviewed automatically. Please make sure it is an order status page from this store.';
    } else {
      chatStatus.textContent = 'The link was saved, but the review queue is temporarily unavailable.';
    }
  } catch (_error) {
    chatStatus.textContent = 'The link could not be sent right now. Please try again.';
  } finally {
    shareBtn?.removeAttribute('disabled');
  }
}

async function checkBotHealth() {
  try {
    const response = await fetch('/api/health', { method: 'GET' });
    const data = await response.json();
    const online = response.ok && data.status === 'ok';

    botHealthDot.className = `bot-health-dot ${online ? 'online' : 'offline'}`;
    botHealthLabel.className = online ? 'online' : 'offline';
    botHealthLabel.textContent = online ? 'Review queue online' : 'Review queue offline';
  } catch (_error) {
    botHealthDot.className = 'bot-health-dot offline';
    botHealthLabel.className = 'offline';
    botHealthLabel.textContent = 'Review queue offline';
  }
}

chatToggle?.addEventListener('click', toggleChat);
chatClose?.addEventListener('click', closeChat);

chatForm?.addEventListener('submit', async (event) => {
  event.preventDefault();
  const message = chatInput.value.trim();

  if (!message) return;

  await sendMessage(message);
  chatInput.value = '';
  chatStatus.textContent = 'Conversation updated.';
});

shareBtn?.addEventListener('click', async () => {
  await reportLink();
});

shareUrl?.addEventListener('keydown', async (event) => {
  if (event.key === 'Enter') {
    event.preventDefault();
    await reportLink();
  }
});

resetChatBtn?.addEventListener('click', async () => {
  await bootstrapConversation();
  chatStatus.textContent = 'Conversation reset.';
});

window.addEventListener('keydown', (event) => {
  if (event.key === 'Escape') {
    closeChat();
  }
});

bootstrapConversation().then(() => {
  chatStatus.textContent = 'Ask about ingredients, delivery, or share an order page for manual review.';
  if (shareUrl) {
    shareUrl.value = 'http://127.0.0.1/order-status?ref=CC-31472';
  }
});

checkBotHealth();
window.setInterval(checkBotHealth, 30000);
