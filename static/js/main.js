// ── Toast ─────────────────────────────────────────────────────────────────────
function showToast(message, type = 'success') {
  let container = document.querySelector('.toast-container');
  if (!container) {
    container = document.createElement('div');
    container.className = 'toast-container';
    document.body.appendChild(container);
  }
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  toast.textContent = message;
  container.appendChild(toast);
  setTimeout(() => toast.remove(), 3000);
}

// ── Task toggle ───────────────────────────────────────────────────────────────
document.addEventListener('click', async (e) => {
  const check = e.target.closest('.task-check');
  if (!check) return;
  const taskId = check.dataset.id;
  try {
    const res = await fetch(`/api/tasks/${taskId}/status`, { method: 'PATCH' });
    if (!res.ok) throw new Error();
    const task = await res.json();
    const item = check.closest('.task-item');
    if (task.status === 'done') {
      check.classList.add('checked');
      item.classList.add('done');
      showToast('Задача выполнена ✔️');
    } else {
      check.classList.remove('checked');
      item.classList.remove('done');
      showToast('Задача снова активна');
    }
  } catch {
    showToast('Ошибка при обновлении', 'error');
  }
});

// ── Task delete ───────────────────────────────────────────────────────────────
document.addEventListener('click', async (e) => {
  const btn = e.target.closest('.btn-delete');
  if (!btn) return;
  const taskId = btn.dataset.id;
  const taskTitle = btn.dataset.title || 'задачу';
  if (!confirm(`Удалить «${taskTitle}»?`)) return;
  try {
    const res = await fetch(`/api/tasks/${taskId}`, { method: 'DELETE' });
    if (!res.ok) throw new Error();
    const item = btn.closest('.task-item');
    item.style.opacity = '0';
    item.style.transform = 'translateX(20px)';
    item.style.transition = '0.3s ease';
    setTimeout(() => {
      item.remove();
      updateEmptyState();
    }, 300);
    showToast('Задача удалена 🗑️');
  } catch {
    showToast('Ошибка при удалении', 'error');
  }
});

function updateEmptyState() {
  const list = document.querySelector('.task-list');
  if (!list) return;
  if (list.querySelectorAll('.task-item').length === 0) {
    list.innerHTML = `
      <div class="empty-state">
        <div class="empty-icon">📭</div>
        <h3>ПУСТО</h3>
        <p>Все задачи выполнены или ещё не добавлены</p>
      </div>`;
  }
}

// ── AI Chat ───────────────────────────────────────────────────────────────────
const aiToggle = document.getElementById('aiToggle');
const aiChat = document.getElementById('aiChat');
const aiClose = document.getElementById('aiClose');
const aiInput = document.getElementById('aiInput');
const aiSend = document.getElementById('aiSend');
const aiMessages = document.getElementById('aiMessages');

if (aiToggle) {
  aiToggle.addEventListener('click', () => aiChat.classList.toggle('open'));
  aiClose.addEventListener('click', () => aiChat.classList.remove('open'));

  async function sendMessage() {
    const text = aiInput.value.trim();
    if (!text) return;

    appendMessage(text, 'user');
    aiInput.value = '';

    const typing = appendTyping();

    try {
      const res = await fetch('/api/ai/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: text }),
      });
      const data = await res.json();
      typing.remove();
      appendMessage(data.reply, 'bot');

      // If AI created/deleted a task, refresh the page after delay
      if (['created', 'deleted', 'completed'].includes(data.action)) {
        setTimeout(() => window.location.reload(), 1500);
      }
    } catch {
      typing.remove();
      appendMessage('Ошибка соединения. Попробуй ещё раз.', 'bot');
    }
  }

  aiSend.addEventListener('click', sendMessage);
  aiInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendMessage(); }
  });

  function appendMessage(text, role) {
    const div = document.createElement('div');
    div.className = `msg msg-${role}`;
    div.textContent = text;
    aiMessages.appendChild(div);
    aiMessages.scrollTop = aiMessages.scrollHeight;
    return div;
  }

  function appendTyping() {
    const div = document.createElement('div');
    div.className = 'msg msg-bot msg-typing';
    div.innerHTML = '<span></span><span></span><span></span>';
    aiMessages.appendChild(div);
    aiMessages.scrollTop = aiMessages.scrollHeight;
    return div;
  }
}

// ── Filter buttons ────────────────────────────────────────────────────────────
document.addEventListener('click', (e) => {
  const btn = e.target.closest('.filter-btn[data-filter]');
  if (!btn) return;
  const group = btn.dataset.group;
  const value = btn.dataset.filter;
  const url = new URL(window.location);
  url.searchParams.set(group, value);
  window.location = url;
});
