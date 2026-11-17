import * as store from './store.js';
import { icon } from './icons.js';
import { $, $$, esc, toast, download } from './ui.js';
import { buildScheme, chromeThemeColors, SCHEME_STYLES } from './color.js';
import { isDark, setWallpaperFromFile, removeWallpaper, hasWallpaper } from './theme.js';
import { locate, searchCity } from './weather.js';
import { buildThemeZip } from './chrome-theme.js';
import { ENGINES, AI } from './search.js';
import { SHAPES, MIXED, shapeSvg } from './shapes.js';

const PRESETS = ['#3F6E5E', '#1A73E8', '#6750A4', '#B5487A', '#C4452C', '#E3A21A', '#5E8A2E', '#4A6572'];

const TABS = [
  ['appearance', 'palette', 'Style'],
  ['widgets', 'widgets', 'Widgets'],
  ['shortcuts', 'apps', 'Shortcuts'],
  ['clock', 'schedule', 'Clock'],
  ['weather', 'cloud', 'Weather'],
  ['search', 'search', 'Search'],
  ['chrome', 'web', 'Chrome'],
  ['backup', 'save', 'Backup'],
];

let sheet, scrim, opener;
let isOpen = false;
let chromeVariant = null;

/* ---------- control builders ---------- */

const seg = (path, options, label) => `
  <div class="segmented" role="group" aria-label="${esc(label)}" data-bind="${path}">
    ${options.map(([v, l]) => `<button type="button" class="segmented__btn ripple" data-value="${v}">${icon('check', 18, 'segmented__check')}${esc(l)}</button>`).join('')}
  </div>`;

const sw = (path, title, desc = '', ic = '') => `
  <label class="row row--switch">
    ${ic ? `<span class="row__icon">${icon(ic, 22)}</span>` : ''}
    <span class="row__text"><span class="row__title">${esc(title)}</span>${desc ? `<span class="row__desc">${esc(desc)}</span>` : ''}</span>
    <span class="switch"><input type="checkbox" role="switch" data-bind="${path}"><span class="switch__track"><span class="switch__thumb">${icon('check', 16)}</span></span></span>
  </label>`;

const slider = (path, title, min, max, unit) => `
  <label class="row row--slider">
    <span class="row__text"><span class="row__title">${esc(title)}</span></span>
    <input type="range" class="slider" min="${min}" max="${max}" data-bind="${path}" data-num>
    <output class="slider__value" data-out="${path}" data-unit="${unit}"></output>
  </label>`;

const group = (title, body, extra = '') => `
  <section class="group ${extra}">${title ? `<h3 class="group__title">${esc(title)}</h3>` : ''}${body}</section>`;

/* ---------- panels ---------- */

function panelAppearance() {
  return (
    group('Theme', seg('theme.mode', [['system', 'System'], ['light', 'Light'], ['dark', 'Dark']], 'Theme mode')) +
    group('Colors', `
      <div id="wallpaperSeeds" class="swatch-block" hidden>
        <p class="group__hint">From your wallpaper</p>
        <div class="swatches" data-swatches="wallpaper"></div>
      </div>
      <p class="group__hint">Basic colors</p>
      <div class="swatches" data-swatches="presets"></div>
      <label class="row row--color">
        <span class="row__text"><span class="row__title">Custom color</span><span class="row__desc">Pick any seed color</span></span>
        <input type="color" id="customSeed" class="color-input" aria-label="Custom seed color">
      </label>`) +
    group('Palette style', `
      <div class="chips" role="radiogroup" aria-label="Palette style" data-bind="theme.style">
        ${Object.entries(SCHEME_STYLES).map(([k, v]) => `<button type="button" class="chip ripple" data-value="${k}">${icon('check', 18, 'chip__check')}${esc(v.label)}</button>`).join('')}
      </div>`) +
    group('Background', `
      ${seg('background.type', [['gradient', 'Gradient'], ['solid', 'Solid'], ['image', 'Wallpaper']], 'Background type')}
      <div class="wallpaper-actions">
        <label class="btn btn--tonal ripple">${icon('upload', 18)}Upload image<input type="file" id="wallpaperFile" accept="image/*" hidden></label>
        <button type="button" class="btn btn--text ripple" id="removeWallpaper">Remove</button>
      </div>
      <p class="group__hint">Uploading a wallpaper also picks theme colors from it.</p>
      <div data-show-when="image">
        ${slider('background.dim', 'Dim', 0, 80, '%')}
        ${slider('background.blur', 'Blur', 0, 40, 'px')}
      </div>`) +
    group('Greeting', `
      <label class="field-wrap">
        <span class="field-wrap__label">Your name</span>
        <input class="field" data-bind="userName" maxlength="40" placeholder="Shown as “Good morning, …”">
      </label>`)
  );
}

function panelWidgets() {
  return (
    group('Show on home page', [
      sw('widgets.greeting', 'Greeting', 'Good morning, afternoon or evening', 'lightMode'),
      sw('widgets.clock', 'Clock and date', 'Large clock at the top', 'schedule'),
      sw('widgets.search', 'Search bar', 'With suggestions and voice search', 'search'),
      sw('widgets.shortcuts', 'Shortcuts', 'Up to 12 of your favorite sites', 'link'),
      sw('widgets.weather', 'Weather', 'Current conditions and 5‑day forecast', 'cloud'),
      sw('widgets.todo', 'To‑do list', 'Quick tasks that stay between tabs', 'task'),
      sw('widgets.timer', 'Focus timer', 'Pomodoro-style focus and break sessions', 'timer'),
    ].join('')) +
    group('Focus timer', `
      <div class="field-pair">
        <label class="field-wrap"><span class="field-wrap__label">Focus (minutes)</span><input class="field" type="number" min="1" max="180" data-bind="timer.focusMin" data-num></label>
        <label class="field-wrap"><span class="field-wrap__label">Break (minutes)</span><input class="field" type="number" min="1" max="60" data-bind="timer.breakMin" data-num></label>
      </div>
      <p class="group__hint">You’ll get a notification when a session ends, even if no new tab is open.</p>`)
  );
}

function panelShortcuts() {
  const mixed = `<span class="shape-mix">${MIXED.slice(0, 4).map((id) => shapeSvg(id)).join('')}</span>`;
  return (
    group('Shape', `
      <div class="shape-grid" role="radiogroup" aria-label="Shortcut shape" data-bind="tiles.shape">
        <button type="button" class="shape-opt shape-opt--lg ripple" data-value="mixed" title="Mixed" aria-label="Mixed shapes">${mixed}</button>
        ${SHAPES.map(({ id, label }) => `<button type="button" class="shape-opt shape-opt--lg ripple" data-value="${id}" title="${esc(label)}" aria-label="${esc(label)}">${shapeSvg(id)}</button>`).join('')}
      </div>
      <p class="group__hint" id="shapeName"></p>
      <p class="group__hint">To give one shortcut its own shape, hover it, click ⋮ and pick a shape.</p>`) +
    group('Color', seg('tiles.color', [['tonal', 'Tonal'], ['neutral', 'Neutral']], 'Shortcut color')) +
    group('', sw('tiles.labels', 'Show names', 'Site names under each shortcut'))
  );
}

function panelClock() {
  const styles = [
    ['stacked', 'Stacked'],
    ['inline', 'Inline'],
    ['pill', 'Pill'],
    ['analog', 'Analog'],
  ];
  return (
    group('Clock style', `
      <div class="clock-styles" role="radiogroup" aria-label="Clock style" data-bind="clock.style">
        ${styles.map(([v, l]) => `
          <button type="button" class="clock-style ripple" data-value="${v}">
            <span class="clock-style__preview clock-style__preview--${v}" aria-hidden="true">${
              v === 'analog' ? '<span class="mini-analog"></span>' : v === 'stacked' ? '<b>10</b><b>09</b>' : v === 'pill' ? '<b>10</b><b>09</b>' : '10:09'
            }</span>
            <span class="clock-style__label">${l}</span>
          </button>`).join('')}
      </div>`) +
    group('Options', [
      sw('clock.format24', '24‑hour time'),
      sw('clock.showSeconds', 'Show seconds'),
      sw('clock.showDate', 'Show date'),
    ].join(''))
  );
}

function panelWeather() {
  return (
    group('Location', `
      <div class="location-card" id="locationCard"></div>
      <button type="button" class="btn btn--tonal ripple" id="useLocation">${icon('myLocation', 18)}Use my location</button>
      <label class="field-wrap search-city">
        <span class="field-wrap__label">Search for a city</span>
        <input class="field" id="cityQuery" placeholder="e.g. Lisbon" autocomplete="off">
      </label>
      <ul class="city-results" id="cityResults" role="listbox" aria-label="Matching cities"></ul>`) +
    group('Units', seg('weather.unit', [['c', '°C, km/h'], ['f', '°F, mph']], 'Units')) +
    group('', sw('weather.showInGlance', 'Show weather next to the date')) +
    `<p class="group__hint group__hint--foot">Weather data by Open‑Meteo.com. No account or API key needed.</p>`
  );
}

function panelSearch() {
  return (
    group('Search engine', seg('search.engine', Object.entries(ENGINES).map(([k, v]) => [k, v.name]), 'Search engine')) +
    group('AI Mode', `
      <p class="group__text">The spark button in the search bar switches to asking an AI. Shift+Enter sends a query to the other mode.</p>
      <div class="chips" role="radiogroup" aria-label="AI answers from" data-bind="search.ai">
        ${Object.entries(AI).map(([k, v]) => `<button type="button" class="chip ripple" data-value="${k}">${icon('check', 18, 'chip__check')}${esc(v.name)}</button>`).join('')}
      </div>
      ${sw('search.startInAi', 'Start in AI Mode', 'New tabs open with AI Mode on')}`) +
    group('Image search', `
      <p class="group__text">Click the camera in the search bar, drop an image on the bar, or paste one into it to search with Google Lens.</p>`) +
    group('Options', [
      sw('search.suggestions', 'Search suggestions', 'Shows Google suggestions as you type'),
      sw('search.newTab', 'Open results in a new tab'),
    ].join('')) +
    group('Keyboard shortcuts', `
      <dl class="keys">
        <div><dt><kbd>/</kbd></dt><dd>Focus the search bar</dd></div>
        <div><dt><kbd>⇧</kbd> <kbd>Enter</kbd></dt><dd>Send the query to the other mode (search or AI)</dd></div>
        <div><dt><kbd>↑</kbd> <kbd>↓</kbd></dt><dd>Move through suggestions</dd></div>
        <div><dt><kbd>,</kbd></dt><dd>Open these settings</dd></div>
        <div><dt><kbd>Esc</kbd></dt><dd>Close settings or suggestions</dd></div>
      </dl>`)
  );
}

function panelChrome() {
  return (
    group('Match Chrome to your colors', `
      <p class="group__text">Chrome doesn’t let extensions recolor the browser window directly. Instead, this creates a Chrome theme from your current palette that you can install in a few clicks.</p>
      <div id="chromeVariant"></div>
      <div class="browser-preview" id="browserPreview" aria-label="Preview of Chrome with this theme" role="img"></div>
      <div class="stack-actions">
        <button type="button" class="btn btn--filled ripple" id="downloadTheme">${icon('download', 18)}Download Chrome theme</button>
        <button type="button" class="btn btn--outlined ripple" data-open="chrome://extensions">${icon('openNew', 18)}Open extensions page</button>
      </div>`) +
    group('Install the theme', `
      <ol class="steps">
        <li>Unzip the downloaded file.</li>
        <li>On <b>chrome://extensions</b>, turn on <b>Developer mode</b> (top right).</li>
        <li>Click <b>Load unpacked</b> and select the unzipped folder.</li>
      </ol>
      <p class="group__hint">After you change colors, download and load the theme again. The new theme replaces the old one.</p>
      <button type="button" class="btn btn--text ripple" data-open="chrome://settings/appearance">${icon('openNew', 18)}Chrome appearance settings</button>`)
  );
}

function panelBackup() {
  return (
    group('Back up and restore', `
      <p class="group__text">Save your colors, widgets, shortcuts and tasks to a file, or restore them on another computer. Wallpaper images aren’t included.</p>
      <div class="stack-actions">
        <button type="button" class="btn btn--tonal ripple" id="exportSettings">${icon('download', 18)}Export settings</button>
        <label class="btn btn--outlined ripple">${icon('upload', 18)}Import settings<input type="file" id="importSettings" accept="application/json,.json" hidden></label>
      </div>`) +
    group('Reset', `
      <p class="group__text">Restore every setting to its default. Your wallpaper is removed too.</p>
      <button type="button" class="btn btn--danger ripple" id="resetAll">${icon('delete', 18)}Reset all settings</button>`)
  );
}

const PANELS = {
  appearance: panelAppearance,
  widgets: panelWidgets,
  shortcuts: panelShortcuts,
  clock: panelClock,
  weather: panelWeather,
  search: panelSearch,
  chrome: panelChrome,
  backup: panelBackup,
};

/* ---------- syncing controls with settings ---------- */

function swatchHtml(seed, selected) {
  const { palettes: p } = buildScheme(seed, store.get('theme.style') === 'monochrome' ? 'tonalSpot' : store.get('theme.style'), isDark());
  return `
    <button type="button" class="swatch ripple${selected ? ' is-selected' : ''}" data-seed="${seed}" aria-label="Color ${seed}" aria-pressed="${selected}"
      style="--sw-a:${p.primary.tone(70)};--sw-b:${p.secondary.tone(85)};--sw-c:${p.tertiary.tone(70)}">
      <span class="swatch__check">${icon('check', 18)}</span>
    </button>`;
}

function renderSwatches() {
  const seed = store.get('theme.seed').toLowerCase();
  const seeds = store.get('background.seeds') || [];
  const wallBlock = $('#wallpaperSeeds', sheet);
  if (wallBlock) {
    wallBlock.hidden = !seeds.length || !hasWallpaper();
    $('[data-swatches="wallpaper"]', sheet).innerHTML = seeds.map((s) => swatchHtml(s, s.toLowerCase() === seed)).join('');
  }
  const presets = $('[data-swatches="presets"]', sheet);
  if (presets) presets.innerHTML = PRESETS.map((s) => swatchHtml(s, s.toLowerCase() === seed)).join('');
  const custom = $('#customSeed', sheet);
  if (custom && document.activeElement !== custom) custom.value = seed;
}

function renderLocation() {
  const card = $('#locationCard', sheet);
  if (!card) return;
  const loc = store.get('weather.location');
  card.innerHTML = loc
    ? `${icon('location', 22)}<span class="location-card__text"><b>${esc(loc.name)}</b><small>${loc.lat.toFixed(2)}, ${loc.lon.toFixed(2)}</small></span>`
    : `${icon('location', 22)}<span class="location-card__text"><b>No location set</b><small>Use your location or search below</small></span>`;
}

function renderChromePreview() {
  const box = $('#browserPreview', sheet);
  if (!box) return;
  const dark = chromeVariant ?? isDark();
  $('#chromeVariant', sheet).innerHTML = `
    <div class="segmented" role="group" aria-label="Chrome theme variant">
      <button type="button" class="segmented__btn ripple" data-variant="light" aria-pressed="${!dark}">${icon('check', 18, 'segmented__check')}Light</button>
      <button type="button" class="segmented__btn ripple" data-variant="dark" aria-pressed="${dark}">${icon('check', 18, 'segmented__check')}Dark</button>
    </div>`;
  const { hex: c } = chromeThemeColors(store.get('theme.seed'), store.get('theme.style'), dark);
  box.innerHTML = `
    <div class="bp" style="--f:${c.frame};--t:${c.toolbar};--tt:${c.tab_text};--bt:${c.tab_background_text};--o:${c.omnibox_background};--ot:${c.omnibox_text};--i:${c.toolbar_button_icon};--n:${c.ntp_background}">
      <div class="bp__frame">
        <span class="bp__tab bp__tab--active">New Tab</span>
        <span class="bp__tab">Inbox</span>
        <span class="bp__dots"><i></i><i></i><i></i></span>
      </div>
      <div class="bp__toolbar">
        <i class="bp__btn"></i><i class="bp__btn"></i>
        <span class="bp__omni">Search Google or type a URL</span>
        <i class="bp__btn"></i>
      </div>
      <div class="bp__page"></div>
    </div>`;
}

/** M3 Expressive slider: paint the active part of the track. */
function fillSlider(el) {
  const p = ((+el.value - +el.min) / (+el.max - +el.min)) * 100;
  el.style.setProperty('--p', `${p}%`);
}

function sync(path = '*') {
  if (!sheet) return;
  // Slider drags only need their readouts refreshed; skip rebuilding swatches.
  const heavy = path === '*' || /^(theme|background\.(seeds|type)|weather\.location)/.test(path);
  $$('[data-bind]', sheet).forEach((el) => {
    const path = el.dataset.bind;
    const val = store.get(path);
    if (el.matches('.segmented, .chips, .clock-styles, .shape-grid')) {
      el.querySelectorAll('[data-value]').forEach((b) => {
        const on = b.dataset.value === String(val);
        b.setAttribute(el.matches('.segmented') ? 'aria-pressed' : 'aria-checked', String(on));
        if (!el.matches('.segmented')) b.setAttribute('role', 'radio');
      });
    } else if (el.type === 'checkbox') {
      el.checked = !!val;
    } else if (document.activeElement !== el) {
      el.value = val ?? '';
    }
    if (el.type === 'range') fillSlider(el);
  });
  const shapeName = $('#shapeName', sheet);
  if (shapeName) {
    const v = store.get('tiles.shape');
    shapeName.textContent = v === 'mixed' ? 'Mixed: every shortcut gets a different shape.' : `${SHAPES.find((x) => x.id === v)?.label || ''} for every shortcut.`;
  }
  $$('[data-out]', sheet).forEach((o) => (o.textContent = `${store.get(o.dataset.out)}${o.dataset.unit}`));
  const bgType = store.get('background.type');
  $$('[data-show-when="image"]', sheet).forEach((n) => (n.hidden = bgType !== 'image' || !hasWallpaper()));
  const rm = $('#removeWallpaper', sheet);
  if (rm) rm.hidden = !hasWallpaper();
  if (!heavy) return;
  renderSwatches();
  renderLocation();
  renderChromePreview();
}

/* ---------- events ---------- */

function bindEvents() {
  sheet.addEventListener('click', async (e) => {
    const valBtn = e.target.closest('[data-value]');
    const bound = valBtn?.closest('[data-bind]');
    if (bound) {
      const v = valBtn.dataset.value;
      if (bound.dataset.bind === 'background.type' && v === 'image' && !hasWallpaper()) {
        $('#wallpaperFile', sheet).click();
        return;
      }
      store.set(bound.dataset.bind, v);
      return;
    }
    const swatch = e.target.closest('[data-seed]');
    if (swatch) return store.set('theme.seed', swatch.dataset.seed);

    const variant = e.target.closest('[data-variant]');
    if (variant) {
      chromeVariant = variant.dataset.variant === 'dark';
      return renderChromePreview();
    }

    const open = e.target.closest('[data-open]');
    if (open) {
      if (typeof chrome !== 'undefined' && chrome.tabs?.create) chrome.tabs.create({ url: open.dataset.open });
      else toast(`Open ${open.dataset.open} in the address bar`);
      return;
    }

    const id = e.target.closest('button')?.id;
    if (id === 'removeWallpaper') {
      await removeWallpaper();
      toast('Wallpaper removed');
    } else if (id === 'useLocation') {
      const btn = e.target.closest('button');
      btn.disabled = true;
      try {
        const loc = await locate();
        toast(`Weather set to ${loc.name}`);
      } catch (err) {
        toast(err.message);
      } finally {
        btn.disabled = false;
      }
    } else if (id === 'downloadTheme') {
      const dark = chromeVariant ?? isDark();
      const { filename, blob } = buildThemeZip(store.get('theme.seed'), store.get('theme.style'), dark);
      download(filename, blob);
      toast('Theme downloaded. Load it from chrome://extensions');
    } else if (id === 'exportSettings') {
      const blob = new Blob([JSON.stringify({ app: 'material-you-newtab', version: 1, settings: store.getSettings() }, null, 2)], { type: 'application/json' });
      download(`material-you-newtab-backup-${new Date().toISOString().slice(0, 10)}.json`, blob);
    } else if (id === 'resetAll') {
      const before = structuredClone(store.getSettings());
      await removeWallpaper();
      store.replaceAll(structuredClone(store.DEFAULTS));
      toast('All settings reset', { label: 'Undo', onClick: () => store.replaceAll(before) });
    }

    const city = e.target.closest('[data-city]');
    if (city) {
      const r = JSON.parse(city.dataset.city);
      store.set('weather.location', { name: r.name, lat: r.lat, lon: r.lon });
      $('#cityResults', sheet).innerHTML = '';
      $('#cityQuery', sheet).value = '';
      toast(`Weather set to ${r.name}`);
    }
  });

  sheet.addEventListener('change', async (e) => {
    const el = e.target;
    if (el.id === 'wallpaperFile' && el.files[0]) {
      try {
        await setWallpaperFromFile(el.files[0]);
        toast('Wallpaper set. Colors updated to match.');
      } catch {
        toast('That image couldn’t be opened. Try a JPG, PNG or WebP.');
      }
      el.value = '';
      return;
    }
    if (el.id === 'importSettings' && el.files[0]) {
      try {
        const json = JSON.parse(await el.files[0].text());
        if (!json.settings) throw new Error();
        store.replaceAll(json.settings);
        toast('Settings imported');
      } catch {
        toast('That file isn’t a Material You New Tab backup.');
      }
      el.value = '';
      return;
    }
    if (el.id === 'customSeed') return store.set('theme.seed', el.value);
    if (el.dataset.bind && el.type === 'checkbox') store.set(el.dataset.bind, el.checked);
    if (el.dataset.bind && el.type === 'number') {
      const v = Math.min(+el.max, Math.max(+el.min, Math.round(+el.value || +el.min)));
      el.value = v;
      store.set(el.dataset.bind, v);
    }
  });

  let cityTimer = 0;
  sheet.addEventListener('input', (e) => {
    const el = e.target;
    if (el.id === 'customSeed') return store.set('theme.seed', el.value);
    if (el.id === 'cityQuery') {
      clearTimeout(cityTimer);
      const q = el.value.trim();
      const out = $('#cityResults', sheet);
      if (q.length < 2) return (out.innerHTML = '');
      cityTimer = setTimeout(async () => {
        try {
          const results = await searchCity(q);
          out.innerHTML = results.length
            ? results.map((r) => `<li><button type="button" class="city ripple" data-city='${esc(JSON.stringify(r))}'>${icon('location', 20)}<span><b>${esc(r.name)}</b><small>${esc(r.detail)}</small></span></button></li>`).join('')
            : '<li class="city-results__empty">No matching places. Check the spelling or try a nearby city.</li>';
        } catch {
          out.innerHTML = '<li class="city-results__empty">Search is unavailable. Check your connection.</li>';
        }
      }, 250);
      return;
    }
    if (el.dataset.bind && el.type === 'range') {
      fillSlider(el);
      store.set(el.dataset.bind, +el.value);
    }
    else if (el.dataset.bind && el.type === 'text') store.set(el.dataset.bind, el.value);
    else if (el.dataset.bind && !el.type) store.set(el.dataset.bind, el.value);
  });

  $('.sheet__rail', sheet).addEventListener('click', (e) => {
    const tab = e.target.closest('[data-tab]');
    if (tab) showTab(tab.dataset.tab);
  });
  $('.sheet__rail', sheet).addEventListener('keydown', (e) => {
    if (!['ArrowDown', 'ArrowUp'].includes(e.key)) return;
    e.preventDefault();
    const tabs = $$('[data-tab]', sheet);
    const i = tabs.indexOf(document.activeElement);
    const next = tabs[(i + (e.key === 'ArrowDown' ? 1 : tabs.length - 1)) % tabs.length];
    next.focus();
    showTab(next.dataset.tab);
  });
}

function showTab(name) {
  $$('[data-tab]', sheet).forEach((t) => {
    const on = t.dataset.tab === name;
    t.setAttribute('aria-selected', String(on));
    t.tabIndex = on ? 0 : -1;
  });
  $$('.panel', sheet).forEach((p) => (p.hidden = p.dataset.panel !== name));
  $('.sheet__title', sheet).textContent = TABS.find((t) => t[0] === name)[2];
  $('.sheet__body', sheet).scrollTop = 0;
}

export function openSettings(tab = null) {
  opener = document.activeElement;
  if (tab) showTab(tab);
  isOpen = true;
  sync();
  sheet.hidden = false;
  scrim.hidden = false;
  requestAnimationFrame(() => {
    if (!isOpen) return;
    sheet.classList.add('is-open');
    scrim.classList.add('is-open');
    $('[data-tab][aria-selected="true"]', sheet)?.focus();
  });
}

export function closeSettings() {
  isOpen = false;
  sheet.classList.remove('is-open');
  scrim.classList.remove('is-open');
  setTimeout(() => {
    if (!isOpen) {
      sheet.hidden = true;
      scrim.hidden = true;
    }
  }, 300);
  opener?.focus?.();
}

export const settingsOpen = () => isOpen;

export function initSettings() {
  sheet = document.getElementById('settingsSheet');
  scrim = document.getElementById('scrim');
  sheet.innerHTML = `
    <nav class="sheet__rail" role="tablist" aria-orientation="vertical" aria-label="Settings sections">
      ${TABS.map(([id, ic, label], i) => `
        <button type="button" class="rail__item" role="tab" data-tab="${id}" id="tab-${id}" aria-controls="panel-${id}" aria-selected="${i === 0}" tabindex="${i === 0 ? 0 : -1}">
          <span class="rail__icon ripple">${icon(ic, 22)}</span><span class="rail__label">${label}</span>
        </button>`).join('')}
    </nav>
    <div class="sheet__main">
      <header class="sheet__head">
        <h2 class="sheet__title" id="sheetTitle">Style</h2>
        <button type="button" class="icon-btn ripple" id="closeSettings" aria-label="Close settings" title="Close (Esc)">${icon('close', 22)}</button>
      </header>
      <div class="sheet__body">
        ${TABS.map(([id], i) => `<div class="panel" data-panel="${id}" id="panel-${id}" role="tabpanel" aria-labelledby="tab-${id}" ${i ? 'hidden' : ''}>${PANELS[id]()}</div>`).join('')}
      </div>
    </div>`;
  sheet.setAttribute('aria-labelledby', 'sheetTitle');
  bindEvents();
  $('#closeSettings', sheet).addEventListener('click', closeSettings);
  scrim.addEventListener('click', closeSettings);
  store.on('*', (p) => settingsOpen() && sync(p));
  document.addEventListener('themechange', () => settingsOpen() && sync());
}
