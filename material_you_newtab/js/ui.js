export const $ = (sel, root = document) => root.querySelector(sel);
export const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

export const esc = (s) =>
  String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);

let toastTimer = 0;
/** Material snackbar with an optional single action. */
export function toast(message, action) {
  const bar = $('#snackbar');
  bar.innerHTML = '<span class="snackbar__text"></span>';
  bar.firstChild.textContent = message;
  if (action) {
    const btn = document.createElement('button');
    btn.className = 'btn btn--text snackbar__action';
    btn.textContent = action.label;
    btn.onclick = () => {
      action.onClick();
      bar.classList.remove('is-open');
    };
    bar.append(btn);
  }
  bar.classList.add('is-open');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => bar.classList.remove('is-open'), action ? 6000 : 3500);
}

/** Ink ripple for any element with the .ripple class. */
export function initRipples() {
  document.addEventListener('pointerdown', (e) => {
    const host = e.target.closest('.ripple');
    if (!host || host.disabled) return;
    const rect = host.getBoundingClientRect();
    const size = Math.hypot(rect.width, rect.height) * 2;
    const ink = document.createElement('span');
    ink.className = 'ripple__ink';
    ink.style.width = ink.style.height = `${size}px`;
    ink.style.left = `${e.clientX - rect.left - size / 2}px`;
    ink.style.top = `${e.clientY - rect.top - size / 2}px`;
    host.append(ink);
    const done = () => {
      ink.classList.add('is-out');
      setTimeout(() => ink.remove(), 400);
    };
    host.addEventListener('pointerup', done, { once: true });
    host.addEventListener('pointerleave', done, { once: true });
  });
}

export function download(filename, blob) {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  document.body.append(a);
  a.click();
  setTimeout(() => {
    URL.revokeObjectURL(a.href);
    a.remove();
  }, 1000);
}
