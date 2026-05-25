(() => {
  const btn     = document.getElementById('punditBtn');
  const drawer  = document.getElementById('punditDrawer');
  const overlay = document.getElementById('punditOverlay');
  const close   = document.getElementById('punditClose');
  const form    = document.getElementById('punditForm');
  const input   = document.getElementById('punditInput');
  const feed    = document.getElementById('punditMessages');

  if (!btn) return;

  const PUNDIT_URL = '/analytics/pundit/';

  function openDrawer() {
    drawer.classList.add('pundit-drawer--open');
    overlay.classList.add('pundit-overlay--visible');
    drawer.setAttribute('aria-hidden', 'false');
    setTimeout(() => input.focus(), 300);
  }

  function closeDrawer() {
    drawer.classList.remove('pundit-drawer--open');
    overlay.classList.remove('pundit-overlay--visible');
    drawer.setAttribute('aria-hidden', 'true');
  }

  btn.addEventListener('click', openDrawer);
  close.addEventListener('click', closeDrawer);
  overlay.addEventListener('click', closeDrawer);

  document.addEventListener('keydown', e => {
    if (e.key === 'Escape') closeDrawer();
  });

  function scrollToBottom() {
    feed.scrollTop = feed.scrollHeight;
  }

  function appendMessage(text, role) {
    const div = document.createElement('div');
    div.className = `pundit-msg pundit-msg--${role}`;
    const p = document.createElement('p');
    p.textContent = text;
    div.appendChild(p);
    feed.appendChild(div);
    scrollToBottom();
    return div;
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

  form.addEventListener('submit', async e => {
    e.preventDefault();
    const message = input.value.trim();
    if (!message) return;

    input.value = '';
    input.disabled = true;

    appendMessage(message, 'user');
    const typing = showTyping();

    try {
      const res = await fetch(PUNDIT_URL, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': getCsrf(),
        },
        body: JSON.stringify({ message }),
      });

      const data = await res.json();
      typing.remove();
      appendMessage(data.reply || data.error || 'No response.', 'pundit');
    } catch {
      typing.remove();
      appendMessage('Could not reach The Pundit. Check your connection.', 'pundit');
    } finally {
      input.disabled = false;
      input.focus();
    }
  });
})();
