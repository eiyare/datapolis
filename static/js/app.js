(() => {
  const btn     = document.getElementById('punditBtn');
  const drawer  = document.getElementById('punditDrawer');
  const overlay = document.getElementById('punditOverlay');
  const closeBtn= document.getElementById('punditClose');
  const form    = document.getElementById('punditForm');
  const input   = document.getElementById('punditInput');
  const feed    = document.getElementById('punditMessages');

  if (!btn) return;

  const PUNDIT_URL = '/analytics/pundit/';
  let history = [];
  let busy = false;

  // ── Drawer open / close ──────────────────────────────────────────────────

  function openDrawer() {
    drawer.classList.add('pundit-drawer--open');
    overlay.classList.add('pundit-overlay--visible');
    drawer.setAttribute('aria-hidden', 'false');
    setTimeout(() => input.focus(), 320);
  }

  function closeDrawer() {
    drawer.classList.remove('pundit-drawer--open');
    overlay.classList.remove('pundit-overlay--visible');
    drawer.setAttribute('aria-hidden', 'true');
  }

  btn.addEventListener('click', openDrawer);
  closeBtn.addEventListener('click', closeDrawer);
  overlay.addEventListener('click', closeDrawer);
  document.addEventListener('keydown', e => { if (e.key === 'Escape') closeDrawer(); });

  // ── DOM helpers ──────────────────────────────────────────────────────────

  function scrollToBottom() {
    feed.scrollTop = feed.scrollHeight;
  }

  function addBubble(text, role) {
    const div = document.createElement('div');
    div.className = `pundit-msg pundit-msg--${role}`;
    const p = document.createElement('p');
    p.textContent = text;
    div.appendChild(p);
    feed.appendChild(div);
    scrollToBottom();
    return p;
  }

  function showTyping() {
    const div = document.createElement('div');
    div.className = 'pundit-msg pundit-msg--pundit pundit-msg--typing';
    div.innerHTML = '<span></span><span></span><span></span>';
    feed.appendChild(div);
    scrollToBottom();
    return div;
  }

  function getCsrf() {
    const el = form.querySelector('[name=csrfmiddlewaretoken]');
    return el ? el.value : '';
  }

  // ── Streaming send ───────────────────────────────────────────────────────

  form.addEventListener('submit', async e => {
    e.preventDefault();
    const message = input.value.trim();
    if (!message || busy) return;

    busy = true;
    input.value = '';
    input.disabled = true;

    addBubble(message, 'user');
    const typing = showTyping();

    let fullReply = '';
    let replyP = null;

    try {
      const res = await fetch(PUNDIT_URL, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': getCsrf(),
        },
        body: JSON.stringify({ message, history }),
      });

      if (!res.ok) throw new Error(`HTTP ${res.status}`);

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const parts = buffer.split('\n\n');
        buffer = parts.pop();

        for (const part of parts) {
          if (!part.startsWith('data: ')) continue;
          const token = part.slice(6);
          if (token === '[DONE]') break;

          const text = token.replace(/\\n/g, '\n');
          fullReply += text;

          if (!replyP) {
            typing.remove();
            replyP = addBubble('', 'pundit');
          }
          replyP.textContent = fullReply;
          scrollToBottom();
        }
      }
    } catch (err) {
      typing.remove();
      addBubble('Could not reach The Pundit. Check your connection.', 'pundit');
    }

    if (fullReply) {
      history.push({ role: 'user', content: message });
      history.push({ role: 'assistant', content: fullReply });
      if (history.length > 12) history = history.slice(-12);
    }

    busy = false;
    input.disabled = false;
    input.focus();
  });
})();
