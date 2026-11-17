/**
 * Settings store backed by chrome.storage.local (falls back to localStorage
 * when the page is opened outside the extension, e.g. for development).
 */

const hasChromeStorage = typeof chrome !== 'undefined' && !!chrome.storage?.local;

export const DEFAULTS = {
  userName: '',
  theme: {
    mode: 'system', // system | light | dark
    seed: '#3F6E5E',
    style: 'tonalSpot',
  },
  background: {
    type: 'gradient', // gradient | solid | image
    dim: 25,
    blur: 0,
    seeds: [], // colors extracted from the uploaded wallpaper
  },
  widgets: {
    greeting: true,
    clock: true,
    search: true,
    shortcuts: true,
    weather: true,
    todo: true,
    timer: true,
  },
  clock: {
    style: 'stacked', // stacked | inline | pill | analog
    format24: false,
    showSeconds: false,
    showDate: true,
  },
  weather: {
    unit: 'c',
    location: null, // { name, lat, lon }
    showInGlance: true,
  },
  search: {
    engine: 'google',
    suggestions: true,
    newTab: false,
    ai: 'google', // google | chatgpt | perplexity | claude
    startInAi: false,
  },
  tiles: {
    shape: 'mixed', // mixed, or any id from js/shapes.js
    color: 'tonal', // tonal | neutral
    labels: true,
  },
  shortcuts: [
    { title: 'Gmail', url: 'https://mail.google.com' },
    { title: 'YouTube', url: 'https://www.youtube.com' },
    { title: 'Drive', url: 'https://drive.google.com' },
    { title: 'Calendar', url: 'https://calendar.google.com' },
    { title: 'Maps', url: 'https://maps.google.com' },
    { title: 'Wikipedia', url: 'https://www.wikipedia.org' },
  ],
  todos: [],
  timer: {
    focusMin: 25,
    breakMin: 5,
    mode: 'focus',
    running: false,
    endAt: 0,
    remaining: 25 * 60 * 1000,
  },
};

export const raw = {
  async get(key) {
    if (hasChromeStorage) return (await chrome.storage.local.get(key))[key];
    try {
      const v = localStorage.getItem('my:' + key);
      return v == null ? undefined : JSON.parse(v);
    } catch {
      return undefined;
    }
  },
  async set(key, value) {
    if (hasChromeStorage) return chrome.storage.local.set({ [key]: value });
    try {
      localStorage.setItem('my:' + key, JSON.stringify(value));
    } catch (e) {
      console.warn('Storage full', e);
    }
  },
  async remove(key) {
    if (hasChromeStorage) return chrome.storage.local.remove(key);
    localStorage.removeItem('my:' + key);
  },
};

const isObj = (v) => v && typeof v === 'object' && !Array.isArray(v);

function merge(base, extra) {
  if (!isObj(extra)) return base;
  for (const [k, v] of Object.entries(extra)) {
    if (isObj(v) && isObj(base[k])) merge(base[k], v);
    else if (v !== undefined) base[k] = v;
  }
  return base;
}

let settings = structuredClone(DEFAULTS);
let saveTimer = 0;
const listeners = [];

// chrome.storage returns objects with keys sorted, so compare a canonical form.
const canon = (v) =>
  JSON.stringify(v, (k, val) => (isObj(val) ? Object.fromEntries(Object.entries(val).sort(([a], [b]) => (a < b ? -1 : 1))) : val));

// Our own recent writes echo back through storage.onChanged; ignore those echoes
// so they can't roll back edits made in the meantime.
const recentWrites = [];
const remember = (json) => {
  recentWrites.push(json);
  if (recentWrites.length > 8) recentWrites.shift();
};

export async function loadSettings() {
  const saved = await raw.get('settings');
  settings = merge(structuredClone(DEFAULTS), saved);

  // Keep every open new tab in sync.
  const onExternal = (value) => {
    if (!value) return;
    const json = canon(value);
    if (recentWrites.includes(json) || json === canon(settings)) return;
    clearTimeout(saveTimer);
    settings = merge(structuredClone(DEFAULTS), value);
    emit('*');
  };
  if (hasChromeStorage) {
    chrome.storage.onChanged.addListener((changes, area) => {
      if (area === 'local' && changes.settings) onExternal(changes.settings.newValue);
    });
  } else {
    window.addEventListener('storage', (e) => {
      if (e.key === 'my:settings' && e.newValue) onExternal(JSON.parse(e.newValue));
    });
  }
  return settings;
}

export const getSettings = () => settings;

export function get(path) {
  return path.split('.').reduce((o, k) => (o == null ? o : o[k]), settings);
}

/** Set a value by dotted path ("clock.style"), persist, and notify listeners. */
export function set(path, value) {
  const keys = path.split('.');
  let o = settings;
  keys.slice(0, -1).forEach((k) => (o = o[k] ??= {}));
  o[keys.at(-1)] = value;
  persist();
  emit(path);
}

export function replaceAll(next) {
  settings = merge(structuredClone(DEFAULTS), next);
  persist(true);
  emit('*');
}

function persist(now = false) {
  clearTimeout(saveTimer);
  const write = () => {
    remember(canon(settings));
    raw.set('settings', settings);
  };
  if (now) write();
  else saveTimer = setTimeout(write, 150);
}

/**
 * Subscribe to changes under a path prefix. `on('clock', fn)` fires for
 * "clock.style", "clock.format24"… and for full reloads ("*").
 */
export function on(prefix, fn) {
  listeners.push({ prefix, fn });
}

function emit(path) {
  for (const { prefix, fn } of listeners) {
    if (path === '*' || prefix === '*' || path === prefix || path.startsWith(prefix + '.')) {
      try {
        fn(path);
      } catch (e) {
        console.error(e);
      }
    }
  }
}
