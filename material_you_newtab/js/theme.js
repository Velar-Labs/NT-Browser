import { buildScheme, extractSeeds } from './color.js';
import * as store from './store.js';

const media = matchMedia('(prefers-color-scheme: dark)');
let wallpaperUrl = null;

export const isDark = () => {
  const mode = store.get('theme.mode');
  return mode === 'dark' || (mode === 'system' && media.matches);
};

export function applyTheme() {
  const { seed, style } = store.get('theme');
  const dark = isDark();
  const { roles } = buildScheme(seed, style, dark);
  const root = document.documentElement;
  const vars = {};
  for (const [k, v] of Object.entries(roles)) {
    vars['--md-' + k] = v;
    root.style.setProperty('--md-' + k, v);
  }
  root.dataset.theme = dark ? 'dark' : 'light';
  root.style.colorScheme = dark ? 'dark' : 'light';
  document.querySelector('meta[name="theme-color"]')?.setAttribute('content', roles.surface);
  // Cache for boot.js so the next new tab paints in the right colors instantly.
  try {
    localStorage.setItem('my:themeCache', JSON.stringify({ vars, dark, bg: root.dataset.bg }));
  } catch {}
  document.dispatchEvent(new CustomEvent('themechange', { detail: { dark } }));
}

export function applyBackground() {
  const bg = store.get('background');
  const el = document.getElementById('wallpaper');
  const hasImage = bg.type === 'image' && !!wallpaperUrl;
  const root = document.documentElement;
  root.dataset.bg = hasImage ? 'image' : bg.type === 'image' ? 'gradient' : bg.type;
  el.style.backgroundImage = hasImage ? `url("${wallpaperUrl}")` : '';
  root.style.setProperty('--wp-blur', `${bg.blur}px`);
  root.style.setProperty('--wp-dim', String(bg.dim / 100));
  try {
    const cache = JSON.parse(localStorage.getItem('my:themeCache') || 'null');
    if (cache) localStorage.setItem('my:themeCache', JSON.stringify({ ...cache, bg: root.dataset.bg }));
  } catch {}
}

export async function loadWallpaper() {
  wallpaperUrl = (await store.raw.get('wallpaperImage')) || null;
  applyBackground();
}

export const hasWallpaper = () => !!wallpaperUrl;

/** Resize an uploaded image, store it, and extract Material seed colors from it. */
export async function setWallpaperFromFile(file) {
  const bitmap = await createImageBitmap(file);
  const max = 2560;
  const scale = Math.min(1, max / Math.max(bitmap.width, bitmap.height));
  const canvas = document.createElement('canvas');
  canvas.width = Math.round(bitmap.width * scale);
  canvas.height = Math.round(bitmap.height * scale);
  canvas.getContext('2d').drawImage(bitmap, 0, 0, canvas.width, canvas.height);
  const dataUrl = canvas.toDataURL('image/jpeg', 0.88);

  const small = document.createElement('canvas');
  small.width = small.height = 96;
  const sctx = small.getContext('2d', { willReadFrequently: true });
  sctx.drawImage(bitmap, 0, 0, 96, 96);
  const seeds = extractSeeds(sctx.getImageData(0, 0, 96, 96).data, 4);

  await store.raw.set('wallpaperImage', dataUrl);
  wallpaperUrl = dataUrl;
  store.set('background.seeds', seeds);
  store.set('background.type', 'image');
  store.set('theme.seed', seeds[0]);
  return seeds;
}

export async function removeWallpaper() {
  await store.raw.remove('wallpaperImage');
  wallpaperUrl = null;
  store.set('background.seeds', []);
  if (store.get('background.type') === 'image') store.set('background.type', 'gradient');
  else applyBackground();
}

export function initTheme() {
  applyTheme();
  media.addEventListener('change', () => store.get('theme.mode') === 'system' && applyTheme());
  store.on('theme', applyTheme);
  store.on('background', applyBackground);
  store.on('*', (p) => p === '*' && (applyTheme(), loadWallpaper()));
}
