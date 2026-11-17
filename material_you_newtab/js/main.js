import * as store from './store.js';
import { icon } from './icons.js';
import { $, initRipples } from './ui.js';
import { initTheme, loadWallpaper, isDark } from './theme.js';
import { initClock } from './clock.js';
import { initSearch, focusSearch, voiceOpen } from './search.js';
import { initShortcuts } from './shortcuts.js';
import { initWeather } from './weather.js';
import { initTodo } from './todo.js';
import { initTimer } from './timer.js';
import { initSettings, openSettings, closeSettings, settingsOpen } from './settings.js';

function greetingText() {
  const h = new Date().getHours();
  const part = h < 5 ? 'Good night' : h < 12 ? 'Good morning' : h < 17 ? 'Good afternoon' : h < 22 ? 'Good evening' : 'Good night';
  const name = store.get('userName').trim();
  return name ? `${part}, ${name}` : part;
}

function renderGreeting() {
  const el = $('#greeting');
  el.textContent = greetingText();
}

function applyVisibility() {
  const w = store.get('widgets');
  const map = {
    greeting: '#greeting',
    clock: '#clockWrap',
    search: '#searchWidget',
    shortcuts: '#shortcutsWidget',
    weather: '#weatherWidget',
    todo: '#todoWidget',
    timer: '#timerWidget',
  };
  for (const [k, sel] of Object.entries(map)) $(sel).hidden = !w[k];
  // Collapse empty side columns so the hero re-centers.
  $('#dockStart').hidden = !w.weather && !w.timer;
  $('#dockEnd').hidden = !w.todo;
  document.body.classList.toggle('has-docks', w.weather || w.timer || w.todo);
}

function renderModeToggle() {
  const btn = $('#modeToggle');
  const dark = isDark();
  btn.innerHTML = icon(dark ? 'lightMode' : 'darkMode', 22);
  btn.setAttribute('aria-label', dark ? 'Switch to light theme' : 'Switch to dark theme');
  btn.title = btn.getAttribute('aria-label');
}

async function main() {
  await store.loadSettings();
  initTheme();
  await loadWallpaper();
  initRipples();

  initClock();
  initSearch();
  initShortcuts();
  initWeather({ openSettings });
  initTodo();
  initTimer();
  initSettings();

  renderGreeting();
  applyVisibility();
  renderModeToggle();

  $('#openSettings').innerHTML = icon('settings', 22);
  $('#openSettings').addEventListener('click', () => openSettings());
  $('#modeToggle').addEventListener('click', () => store.set('theme.mode', isDark() ? 'light' : 'dark'));

  store.on('widgets', applyVisibility);
  store.on('userName', renderGreeting);
  store.on('*', (p) => p === '*' && (applyVisibility(), renderGreeting()));
  document.addEventListener('themechange', renderModeToggle);
  document.addEventListener('daychange', renderGreeting);
  setInterval(renderGreeting, 60 * 1000);

  document.addEventListener('keydown', (e) => {
    if (voiceOpen()) return;
    const typing = e.target.closest('input, textarea, select, [contenteditable]');
    if (e.key === 'Escape' && settingsOpen() && !e.target.closest('dialog')) {
      e.preventDefault();
      closeSettings();
      return;
    }
    if (typing || e.ctrlKey || e.metaKey || e.altKey || document.querySelector('dialog[open]')) return;
    if (e.key === '/' && store.get('widgets.search')) {
      e.preventDefault();
      focusSearch();
    } else if (e.key === ',' && !settingsOpen()) {
      e.preventDefault();
      openSettings();
    }
  });

  document.documentElement.classList.add('is-ready');
}

main();
