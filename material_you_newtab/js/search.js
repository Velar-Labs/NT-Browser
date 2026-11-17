import * as store from './store.js';
import { icon } from './icons.js';
import { esc, toast } from './ui.js';
import { ensureMorphKeyframes, shapePath } from './shapes.js';

export const ENGINES = {
  google: { name: 'Google', url: 'https://www.google.com/search?q=' },
  bing: { name: 'Bing', url: 'https://www.bing.com/search?q=' },
  duckduckgo: { name: 'DuckDuckGo', url: 'https://duckduckgo.com/?q=' },
};

/** AI answer engines that accept a prompt in the URL. */
export const AI = {
  google: { name: 'Google AI Mode', short: 'AI Mode', url: 'https://www.google.com/search?udm=50&q=' },
  chatgpt: { name: 'ChatGPT', short: 'ChatGPT', url: 'https://chatgpt.com/?q=' },
  perplexity: { name: 'Perplexity', short: 'Perplexity', url: 'https://www.perplexity.ai/search?q=' },
  claude: { name: 'Claude', short: 'Claude', url: 'https://claude.ai/new?q=' },
};

const LENS_UPLOAD = 'https://lens.google.com/v3/upload';
const LENS_URL = 'https://lens.google.com/uploadbyurl?url=';
const URLISH = /^(https?:\/\/)?(localhost|[\w-]+(\.[\w-]+)+|\d{1,3}(\.\d{1,3}){3})(:\d+)?([/?#]\S*)?$/i;

let form, input, list, lead, aiBtn, lensBtn, lensPanel, voiceEl;
let mode = 'web'; // web | ai
let items = []; // [{ text, ai? }]
let active = -1;
let reqId = 0;
let debounce = 0;

const engine = () => ENGINES[store.get('search.engine')] || ENGINES.google;
const ai = () => AI[store.get('search.ai')] || AI.google;
const lang = () => (navigator.language || 'en').slice(0, 2);

function navigate(url) {
  if (store.get('search.newTab')) window.open(url, '_blank', 'noopener');
  else location.href = url;
}

/** Run a query in the given mode (defaults to the bar's current mode). */
function go(query, as = mode) {
  const q = (query || '').trim();
  if (!q) return;
  if (as === 'ai') return navigate(ai().url + encodeURIComponent(q));
  if (!/\s/.test(q) && URLISH.test(q)) return navigate(/^https?:\/\//i.test(q) ? q : 'https://' + q);
  navigate(engine().url + encodeURIComponent(q));
}

/* ---------- mode ---------- */

function setMode(next, { focus = true } = {}) {
  mode = next;
  form.classList.toggle('search--ai', mode === 'ai');
  aiBtn.setAttribute('aria-pressed', String(mode === 'ai'));
  lead.innerHTML = icon(mode === 'ai' ? 'spark' : 'search', 24);
  updatePlaceholder();
  if (mode === 'ai') closeSuggestions();
  else if (input.value.trim()) suggest(input.value);
  if (focus) input.focus();
}

function updatePlaceholder() {
  input.placeholder = mode === 'ai' ? `Ask ${ai().short} anything` : `Search ${engine().name} or type a URL`;
  aiBtn.innerHTML = `${icon('spark', 18)}<span class="ai-toggle__label">${esc(ai().short)}</span>`;
  aiBtn.title = mode === 'ai' ? `Switch back to ${engine().name} search` : `Ask ${ai().name} instead`;
  aiBtn.setAttribute('aria-label', `${ai().name} mode`);
}

/* ---------- suggestions (M3 docked search view) ---------- */

function closeSuggestions() {
  list.hidden = true;
  form.classList.remove('search--open');
  input.setAttribute('aria-expanded', 'false');
  input.removeAttribute('aria-activedescendant');
  active = -1;
}

function renderSuggestions() {
  if (!items.length || mode === 'ai' || document.activeElement !== input) return closeSuggestions();
  list.innerHTML = items
    .map((s, i) => {
      const on = i === active;
      if (s.ai)
        return `
      <li role="option" id="sugg-${i}" class="suggestion suggestion--ai${on ? ' is-active' : ''}" data-i="${i}" aria-selected="${on}">
        ${icon('spark', 20)}<span class="suggestion__text"></span><span class="suggestion__badge">Ask ${esc(ai().short)}</span>
      </li>`;
      return `
      <li role="option" id="sugg-${i}" class="suggestion${on ? ' is-active' : ''}" data-i="${i}" aria-selected="${on}">
        ${icon('search', 20)}<span class="suggestion__text"></span>
        <button type="button" class="icon-btn icon-btn--sm suggestion__fill" data-fill="${i}" title="Edit this search" aria-label="Edit this search" tabindex="-1">${icon('northWest', 18)}</button>
      </li>`;
    })
    .join('');
  list.querySelectorAll('.suggestion__text').forEach((n, i) => (n.textContent = items[i].text));
  list.hidden = false;
  form.classList.add('search--open');
  input.setAttribute('aria-expanded', 'true');
  if (active >= 0) input.setAttribute('aria-activedescendant', `sugg-${active}`);
  else input.removeAttribute('aria-activedescendant');
}

async function suggest(q) {
  const id = ++reqId;
  const query = q.trim();
  if (!query || mode === 'ai') {
    items = [];
    return renderSuggestions();
  }
  let found = [];
  if (store.get('search.suggestions')) {
    try {
      const res = await fetch(`https://suggestqueries.google.com/complete/search?client=firefox&hl=${lang()}&q=${encodeURIComponent(query)}`);
      found = ((await res.json())[1] || []).slice(0, 6);
    } catch {
      found = [];
    }
  }
  if (id !== reqId) return;
  // Always offer to hand the question to AI Mode, as the last row.
  items = [...found.map((text) => ({ text })), { text: query, ai: true }];
  active = -1;
  renderSuggestions();
}

/* ---------- image search (Google Lens) ---------- */

function openLens() {
  closeSuggestions();
  lensPanel.hidden = false;
  lensBtn.setAttribute('aria-expanded', 'true');
  form.classList.add('search--lens');
  requestAnimationFrame(() => lensPanel.querySelector('[data-lens-upload]')?.focus());
}

function closeLens({ refocus = false } = {}) {
  if (lensPanel.hidden) return;
  lensPanel.hidden = true;
  lensBtn.setAttribute('aria-expanded', 'false');
  form.classList.remove('search--lens', 'is-dragover');
  lensPanel.querySelector('.lens__drop').classList.remove('is-over');
  if (refocus) lensBtn.focus();
}

/** Shrink very large photos before upload; also drops EXIF location data. */
async function prepareImage(file) {
  try {
    const bmp = await createImageBitmap(file);
    const max = 1600;
    if (Math.max(bmp.width, bmp.height) <= max && file.size < 3e6) return file;
    const s = max / Math.max(bmp.width, bmp.height);
    const c = new OffscreenCanvas(Math.round(bmp.width * Math.min(1, s)), Math.round(bmp.height * Math.min(1, s)));
    c.getContext('2d').drawImage(bmp, 0, 0, c.width, c.height);
    const blob = await c.convertToBlob({ type: 'image/jpeg', quality: 0.9 });
    return new File([blob], 'image.jpg', { type: 'image/jpeg' });
  } catch {
    return file;
  }
}

async function searchImageFile(file) {
  if (!file || !file.type.startsWith('image/')) return toast('That file isn’t an image. Choose a JPG, PNG, WebP or GIF.');
  if (file.size > 20e6) return toast('That image is over 20 MB. Choose a smaller one.');
  toast('Opening Google Lens…');
  const img = await prepareImage(file);
  const f = document.createElement('form');
  f.method = 'POST';
  f.enctype = 'multipart/form-data';
  f.action = `${LENS_UPLOAD}?hl=${lang()}&st=${Date.now()}`;
  f.target = store.get('search.newTab') ? '_blank' : '_self';
  f.hidden = true;
  const field = document.createElement('input');
  field.type = 'file';
  field.name = 'encoded_image';
  const dt = new DataTransfer();
  dt.items.add(img);
  field.files = dt.files;
  f.append(field);
  document.body.append(f);
  f.submit();
  setTimeout(() => f.remove(), 1000);
  closeLens();
}

function searchImageUrl(raw) {
  const url = (raw || '').trim();
  try {
    const u = new URL(url);
    if (!/^https?:$/.test(u.protocol)) throw 0;
  } catch {
    return toast('Paste a full image link that starts with https://');
  }
  closeLens();
  navigate(LENS_URL + encodeURIComponent(url));
}

function buildLensPanel() {
  lensPanel.innerHTML = `
    <div class="lens__head">
      <h2 class="lens__title">Search with an image</h2>
      <button type="button" class="icon-btn icon-btn--sm ripple" data-lens-close aria-label="Close image search">${icon('close', 20)}</button>
    </div>
    <div class="lens__drop">
      <svg class="lens__shape" viewBox="0 0 100 100" aria-hidden="true"><path d="${shapePath('cookie9')}"/></svg>
      <span class="lens__icon">${icon('image', 28)}</span>
      <p class="lens__hint">Drag an image here, paste one, or</p>
      <button type="button" class="btn btn--filled ripple" data-lens-upload>${icon('upload', 18)}Upload a file</button>
      <input type="file" accept="image/*" data-lens-file hidden>
    </div>
    <div class="lens__or" aria-hidden="true"><span>or</span></div>
    <form class="lens__url" novalidate>
      <input class="field field--pill" type="url" name="url" placeholder="Paste an image link" aria-label="Image link" autocomplete="off">
      <button type="submit" class="btn btn--tonal ripple">Search</button>
    </form>
    <p class="lens__note">Searches with Google Lens.</p>`;

  const drop = lensPanel.querySelector('.lens__drop');
  const file = lensPanel.querySelector('[data-lens-file]');
  lensPanel.querySelector('[data-lens-close]').addEventListener('click', () => closeLens({ refocus: true }));
  lensPanel.querySelector('[data-lens-upload]').addEventListener('click', () => file.click());
  file.addEventListener('change', () => file.files[0] && searchImageFile(file.files[0]));
  lensPanel.querySelector('.lens__url').addEventListener('submit', (e) => {
    e.preventDefault();
    searchImageUrl(e.target.url.value);
  });
  lensPanel.addEventListener('paste', (e) => {
    const img = [...(e.clipboardData?.files || [])].find((f) => f.type.startsWith('image/'));
    if (img) {
      e.preventDefault();
      searchImageFile(img);
    }
  });
  ['dragenter', 'dragover'].forEach((t) =>
    drop.addEventListener(t, (e) => {
      e.preventDefault();
      drop.classList.add('is-over');
    }),
  );
  drop.addEventListener('dragleave', (e) => !drop.contains(e.relatedTarget) && drop.classList.remove('is-over'));
  drop.addEventListener('drop', (e) => handleDrop(e));
}

function handleDrop(e) {
  e.preventDefault();
  form.classList.remove('is-dragover');
  const f = [...(e.dataTransfer?.files || [])].find((x) => x.type.startsWith('image/'));
  if (f) return searchImageFile(f);
  const url = e.dataTransfer?.getData('text/uri-list') || e.dataTransfer?.getData('text/plain');
  if (url) searchImageUrl(url.split('\n')[0]);
}

/* ---------- voice search ---------- */

const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
let rec = null;
let heard = '';

function voiceState(state, { title, text = '', action = null } = {}) {
  voiceEl.dataset.state = state;
  voiceEl.querySelector('.voice__status').textContent = title;
  voiceEl.querySelector('.voice__transcript').textContent = text;
  const act = voiceEl.querySelector('.voice__action');
  act.hidden = !action;
  if (action) {
    act.textContent = action.label;
    act.onclick = action.run;
  }
  voiceEl.querySelector('.voice__mic').innerHTML = icon(state === 'blocked' ? 'micOff' : 'mic', 40);
}

async function startVoice() {
  if (!SR) return toast('Voice search isn’t available in this browser.');
  closeSuggestions();
  closeLens();
  voiceEl.hidden = false;
  requestAnimationFrame(() => voiceEl.classList.add('is-open'));
  voiceEl.querySelector('.voice__close').focus();
  voiceState('starting', { title: 'Starting the microphone…' });

  // Ask for the microphone explicitly so Chrome shows its permission prompt.
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    stream.getTracks().forEach((t) => t.stop());
  } catch (err) {
    return voiceBlocked(err?.name === 'NotFoundError');
  }
  if (voiceEl.hidden) return;

  heard = '';
  rec = new SR();
  rec.lang = navigator.language || 'en-US';
  rec.interimResults = true;
  rec.maxAlternatives = 1;
  const as = mode;
  rec.onstart = () => voiceState('listening', { title: as === 'ai' ? `Ask ${ai().short}` : 'Listening…', text: '' });
  rec.onresult = (e) => {
    const r = e.results[e.results.length - 1];
    heard = [...e.results].map((x) => x[0].transcript).join('');
    voiceState('listening', { title: 'Listening…', text: heard });
    if (r.isFinal) {
      input.value = heard;
      stopVoice();
      go(heard, as);
    }
  };
  rec.onerror = (e) => {
    rec = null;
    if (e.error === 'not-allowed' || e.error === 'service-not-allowed') return voiceBlocked(false);
    if (e.error === 'audio-capture') return voiceBlocked(true);
    if (e.error === 'network') return voiceState('error', { title: 'Voice search needs an internet connection', action: { label: 'Try again', run: startVoice } });
    if (e.error === 'aborted') return;
    voiceState('error', { title: 'Didn’t catch that', text: 'Speak after the tone, close to the microphone.', action: { label: 'Try again', run: startVoice } });
  };
  rec.onend = () => {
    const wasActive = rec;
    rec = null;
    if (wasActive && !voiceEl.hidden && voiceEl.dataset.state === 'listening') {
      if (heard) {
        input.value = heard;
        stopVoice();
        go(heard, as);
      } else voiceState('error', { title: 'Didn’t hear anything', text: 'Check that your microphone is on, then try again.', action: { label: 'Try again', run: startVoice } });
    }
  };
  rec.start();
}

function voiceBlocked(noDevice) {
  voiceState('blocked', {
    title: noDevice ? 'No microphone found' : 'Microphone access is blocked',
    text: noDevice ? 'Connect a microphone, then try again.' : 'Allow the microphone for this extension in Chrome’s site settings, then try again.',
    action: noDevice
      ? { label: 'Try again', run: startVoice }
      : {
          label: 'Open microphone settings',
          run: () => (chrome?.tabs?.create ? chrome.tabs.create({ url: 'chrome://settings/content/microphone' }) : toast('Open chrome://settings/content/microphone')),
        },
  });
}

function stopVoice() {
  if (rec) {
    const r = rec;
    rec = null;
    try {
      r.abort();
    } catch {}
  }
  voiceEl.classList.remove('is-open');
  setTimeout(() => !voiceEl.classList.contains('is-open') && (voiceEl.hidden = true), 250);
}

function buildVoice() {
  ensureMorphKeyframes('m3-morph');
  voiceEl.innerHTML = `
    <div class="voice__inner">
      <p class="voice__status" id="voiceStatus"></p>
      <p class="voice__transcript" aria-live="polite"></p>
      <div class="voice__orb">
        <svg class="voice__shape" viewBox="0 0 100 100" aria-hidden="true"><path d="${shapePath('cookie9', { inset: 6 })}"/></svg>
        <span class="voice__mic"></span>
      </div>
      <button type="button" class="btn btn--tonal ripple voice__action" hidden></button>
    </div>
    <button type="button" class="icon-btn ripple voice__close" aria-label="Close voice search" title="Close (Esc)">${icon('close', 24)}</button>`;
  voiceEl.querySelector('.voice__close').addEventListener('click', stopVoice);
  voiceEl.addEventListener('click', (e) => e.target === voiceEl && stopVoice());
  voiceEl.querySelector('.voice__orb').addEventListener('click', () => (rec ? rec.stop() : startVoice()));
  voiceEl.addEventListener('keydown', (e) => e.key === 'Escape' && (e.stopPropagation(), stopVoice()));
}

/* ---------- init ---------- */

export function initSearch() {
  form = document.getElementById('searchForm');
  input = document.getElementById('searchInput');
  list = document.getElementById('suggestions');
  lead = form.querySelector('.search__lead');
  aiBtn = document.getElementById('aiBtn');
  lensBtn = document.getElementById('lensBtn');
  lensPanel = document.getElementById('lensPanel');
  voiceEl = document.getElementById('voiceOverlay');
  const voiceBtn = document.getElementById('voiceBtn');

  voiceBtn.innerHTML = icon('mic', 24);
  lensBtn.innerHTML = icon('camera', 22);
  voiceBtn.hidden = !SR;
  buildLensPanel();
  buildVoice();
  setMode(store.get('search.startInAi') ? 'ai' : 'web', { focus: false });

  form.addEventListener('submit', (e) => {
    e.preventDefault();
    const it = items[active];
    if (active >= 0 && it) go(it.text, it.ai ? 'ai' : 'web');
    else go(input.value);
  });

  input.addEventListener('input', () => {
    clearTimeout(debounce);
    debounce = setTimeout(() => suggest(input.value), 120);
  });

  input.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && e.shiftKey) {
      // Shift+Enter sends the query to the other mode.
      e.preventDefault();
      go(input.value, mode === 'ai' ? 'web' : 'ai');
    } else if ((e.key === 'ArrowDown' || e.key === 'ArrowUp') && items.length && !list.hidden) {
      e.preventDefault();
      const n = items.length;
      active = e.key === 'ArrowDown' ? (active + 1) % n : (active - 1 + n) % n;
      renderSuggestions();
    } else if (e.key === 'Escape') {
      if (!list.hidden) closeSuggestions();
      else if (!lensPanel.hidden) closeLens();
      else if (mode === 'ai' && !input.value) setMode('web');
      else input.blur();
    }
  });

  input.addEventListener('paste', (e) => {
    const img = [...(e.clipboardData?.files || [])].find((f) => f.type.startsWith('image/'));
    if (img) {
      e.preventDefault();
      searchImageFile(img);
    }
  });

  list.addEventListener('mousedown', (e) => e.preventDefault()); // keep focus in the input
  list.addEventListener('click', (e) => {
    const fill = e.target.closest('[data-fill]');
    if (fill) {
      input.value = items[+fill.dataset.fill].text + ' ';
      input.focus();
      suggest(input.value);
      return;
    }
    const li = e.target.closest('.suggestion');
    if (li) {
      const it = items[+li.dataset.i];
      go(it.text, it.ai ? 'ai' : 'web');
    }
  });

  input.addEventListener('blur', () => setTimeout(() => document.activeElement !== input && closeSuggestions(), 120));
  input.addEventListener('focus', () => items.length && input.value && renderSuggestions());

  aiBtn.addEventListener('click', () => setMode(mode === 'ai' ? 'web' : 'ai'));
  lensBtn.addEventListener('click', () => (lensPanel.hidden ? openLens() : closeLens({ refocus: true })));
  voiceBtn.addEventListener('click', startVoice);

  // Drop an image anywhere on the search bar.
  form.addEventListener('dragenter', (e) => {
    if ([...(e.dataTransfer?.types || [])].includes('Files')) {
      form.classList.add('is-dragover');
      if (lensPanel.hidden) openLens();
    }
  });
  form.addEventListener('dragover', (e) => e.preventDefault());
  form.addEventListener('drop', handleDrop);

  document.addEventListener('pointerdown', (e) => {
    if (!lensPanel.hidden && !lensPanel.contains(e.target) && !lensBtn.contains(e.target)) closeLens();
  });
  lensPanel.addEventListener('keydown', (e) => e.key === 'Escape' && (e.stopPropagation(), closeLens({ refocus: true })));

  store.on('search', updatePlaceholder);
}

export const focusSearch = () => input?.focus();
export const voiceOpen = () => voiceEl && !voiceEl.hidden;
