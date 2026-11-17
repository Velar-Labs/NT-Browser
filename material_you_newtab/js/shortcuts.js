import * as store from './store.js';
import { icon } from './icons.js';
import { esc, toast } from './ui.js';
import { SHAPES, resolveShape, shapeVars, shapeSvg } from './shapes.js';

const MAX = 12;
let grid, dialog, form;
let editing = -1;
let dragFrom = -1;
let pickedShape = '';

const TONES = ['primary', 'secondary', 'tertiary'];

function shapeFor(s, i) {
  const global = store.get('tiles.shape');
  return resolveShape(s.shape || (global === 'mixed' ? null : global), i);
}

function toneVars(i) {
  if (store.get('tiles.color') === 'neutral') return '--tile-bg:var(--md-surface-container-highest);--tile-fg:var(--md-primary)';
  const t = TONES[i % TONES.length];
  return `--tile-bg:var(--md-${t}-container);--tile-fg:var(--md-on-${t}-container)`;
}

const hasFaviconApi = typeof chrome !== 'undefined' && !!chrome.runtime?.id;

function faviconUrl(url) {
  if (hasFaviconApi) {
    const u = new URL(chrome.runtime.getURL('/_favicon/'));
    u.searchParams.set('pageUrl', url);
    u.searchParams.set('size', '64');
    return u.toString();
  }
  try {
    return `https://www.google.com/s2/favicons?domain=${new URL(url).hostname}&sz=64`;
  } catch {
    return '';
  }
}

const normalize = (url) => {
  const u = url.trim();
  if (!u) return '';
  return /^[a-z][a-z0-9+.-]*:/i.test(u) ? u : 'https://' + u;
};

const titleFrom = (url) => {
  try {
    const host = new URL(url).hostname.replace(/^www\./, '');
    const name = host.split('.')[0];
    return name.charAt(0).toUpperCase() + name.slice(1);
  } catch {
    return url;
  }
};

function render() {
  const list = store.get('shortcuts');
  grid.classList.toggle('shortcut-grid--no-labels', !store.get('tiles.labels'));
  grid.innerHTML =
    list
      .map((s, i) => `
      <li class="tile" draggable="true" data-i="${i}">
        <a class="tile__link ripple" href="${esc(s.url)}" title="${esc(s.title)}\n${esc(s.url)}">
          <span class="tile__icon" style="${shapeVars(shapeFor(s, i))};${toneVars(i)}">
            <svg class="tile__shape" viewBox="0 0 100 100" aria-hidden="true"><path/></svg>
            <img alt="" src="${esc(faviconUrl(s.url))}" loading="lazy">
            <span class="tile__letter">${esc((s.title || '?').charAt(0))}</span>
          </span>
          <span class="tile__label">${esc(s.title)}</span>
        </a>
        <button class="icon-btn icon-btn--xs tile__menu ripple" data-edit="${i}" aria-label="Edit ${esc(s.title)}" title="Edit">${icon('moreVert', 16)}</button>
      </li>`)
      .join('') +
    (list.length < MAX
      ? `<li class="tile tile--add"><button class="tile__link ripple" data-add aria-label="Add shortcut">
           <span class="tile__icon" style="${shapeVars(shapeFor({}, list.length))}">
             <svg class="tile__shape" viewBox="0 0 100 100" aria-hidden="true"><path/></svg>${icon('add', 24)}
           </span><span class="tile__label">Add shortcut</span></button></li>`
      : '');

  grid.querySelectorAll('.tile__icon img').forEach((img) => {
    img.addEventListener('error', () => img.remove(), { once: true });
    img.addEventListener('load', () => img.closest('.tile__icon').classList.add('has-img'), { once: true });
  });
}

function renderShapePicker() {
  const box = dialog.querySelector('[data-sc-shapes]');
  const auto = store.get('tiles.shape') === 'mixed' ? 'Automatic (mixed shapes)' : 'Automatic (same as other shortcuts)';
  box.innerHTML =
    `<button type="button" class="shape-opt shape-opt--auto ripple" role="radio" data-shape="" aria-label="${auto}" title="${auto}">${icon('autoShape', 20)}</button>` +
    SHAPES.map(({ id, label }) => `<button type="button" class="shape-opt ripple" role="radio" data-shape="${id}" aria-label="${esc(label)}" title="${esc(label)}">${shapeSvg(id)}</button>`).join('');
  syncShapePicker();
}

function syncShapePicker() {
  dialog.querySelectorAll('[data-shape]').forEach((b) => {
    const on = b.dataset.shape === pickedShape;
    b.setAttribute('aria-checked', String(on));
    b.tabIndex = on ? 0 : -1;
  });
}

function openEditor(i = -1) {
  editing = i;
  const s = i >= 0 ? store.get('shortcuts')[i] : { title: '', url: '' };
  dialog.querySelector('.dialog__title').textContent = i >= 0 ? 'Edit shortcut' : 'Add shortcut';
  form.scTitle.value = s.title;
  form.scUrl.value = s.url;
  pickedShape = s.shape || '';
  renderShapePicker();
  dialog.querySelector('[data-remove]').hidden = i < 0;
  dialog.showModal();
  (i >= 0 ? form.scTitle : form.scUrl).focus();
}

function save(e) {
  e.preventDefault();
  const url = normalize(form.scUrl.value);
  try {
    new URL(url);
  } catch {
    form.scUrl.setCustomValidity('Enter a valid web address');
    form.scUrl.reportValidity();
    return;
  }
  const title = form.scTitle.value.trim() || titleFrom(url);
  const list = [...store.get('shortcuts')];
  const item = pickedShape ? { title, url, shape: pickedShape } : { title, url };
  if (editing >= 0) list[editing] = item;
  else list.push(item);
  store.set('shortcuts', list);
  dialog.close();
}

function remove() {
  const list = [...store.get('shortcuts')];
  const [removed] = list.splice(editing, 1);
  const at = editing;
  store.set('shortcuts', list);
  dialog.close();
  toast(`Removed ${removed.title}`, {
    label: 'Undo',
    onClick: () => {
      const l = [...store.get('shortcuts')];
      l.splice(at, 0, removed);
      store.set('shortcuts', l);
    },
  });
}

export function initShortcuts() {
  grid = document.getElementById('shortcutGrid');
  dialog = document.getElementById('shortcutDialog');
  form = dialog.querySelector('form');

  grid.addEventListener('click', (e) => {
    const edit = e.target.closest('[data-edit]');
    if (edit) {
      e.preventDefault();
      openEditor(+edit.dataset.edit);
    } else if (e.target.closest('[data-add]')) openEditor(-1);
  });

  // Drag and drop to reorder
  grid.addEventListener('dragstart', (e) => {
    const tile = e.target.closest('.tile[data-i]');
    if (!tile) return;
    dragFrom = +tile.dataset.i;
    tile.classList.add('is-dragging');
    e.dataTransfer.effectAllowed = 'move';
  });
  grid.addEventListener('dragover', (e) => {
    const tile = e.target.closest('.tile[data-i]');
    if (dragFrom < 0 || !tile) return;
    e.preventDefault();
    grid.querySelectorAll('.is-drop').forEach((t) => t.classList.remove('is-drop'));
    tile.classList.add('is-drop');
  });
  grid.addEventListener('drop', (e) => {
    const tile = e.target.closest('.tile[data-i]');
    if (dragFrom < 0 || !tile) return;
    e.preventDefault();
    const to = +tile.dataset.i;
    const list = [...store.get('shortcuts')];
    const [moved] = list.splice(dragFrom, 1);
    list.splice(to, 0, moved);
    store.set('shortcuts', list);
  });
  grid.addEventListener('dragend', () => {
    dragFrom = -1;
    render();
  });

  form.addEventListener('submit', save);
  form.scUrl.addEventListener('input', () => form.scUrl.setCustomValidity(''));
  dialog.querySelector('[data-cancel]').addEventListener('click', () => dialog.close());
  dialog.querySelector('[data-remove]').addEventListener('click', remove);
  const picker = dialog.querySelector('[data-sc-shapes]');
  picker.addEventListener('click', (e) => {
    const b = e.target.closest('[data-shape]');
    if (!b) return;
    pickedShape = b.dataset.shape;
    syncShapePicker();
  });
  picker.addEventListener('keydown', (e) => {
    if (!['ArrowRight', 'ArrowLeft', 'ArrowDown', 'ArrowUp'].includes(e.key)) return;
    e.preventDefault();
    const opts = [...picker.querySelectorAll('[data-shape]')];
    const i = opts.findIndex((b) => b.dataset.shape === pickedShape);
    const next = opts[(i + (e.key === 'ArrowRight' || e.key === 'ArrowDown' ? 1 : opts.length - 1)) % opts.length];
    pickedShape = next.dataset.shape;
    syncShapePicker();
    next.focus();
  });

  render();
  store.on('shortcuts', render);
  store.on('tiles', render);
  store.on('*', (p) => p === '*' && render());
}
