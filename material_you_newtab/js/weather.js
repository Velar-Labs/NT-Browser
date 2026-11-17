import * as store from './store.js';
import { icon, weatherArt } from './icons.js';
import { esc, toast } from './ui.js';
import { ensureMorphKeyframes, shapePath } from './shapes.js';

const CACHE_MS = 30 * 60 * 1000;

/** WMO weather interpretation codes → [illustration, label] */
const CODES = {
  0: ['clear', 'Clear'],
  1: ['partly', 'Mostly clear'],
  2: ['partly', 'Partly cloudy'],
  3: ['cloudy', 'Cloudy'],
  45: ['fog', 'Fog'],
  48: ['fog', 'Freezing fog'],
  51: ['drizzle', 'Light drizzle'],
  53: ['drizzle', 'Drizzle'],
  55: ['drizzle', 'Heavy drizzle'],
  56: ['drizzle', 'Freezing drizzle'],
  57: ['drizzle', 'Freezing drizzle'],
  61: ['rain', 'Light rain'],
  63: ['rain', 'Rain'],
  65: ['rain', 'Heavy rain'],
  66: ['rain', 'Freezing rain'],
  67: ['rain', 'Freezing rain'],
  71: ['snow', 'Light snow'],
  73: ['snow', 'Snow'],
  75: ['snow', 'Heavy snow'],
  77: ['snow', 'Snow grains'],
  80: ['rain', 'Showers'],
  81: ['rain', 'Showers'],
  82: ['rain', 'Heavy showers'],
  85: ['snow', 'Snow showers'],
  86: ['snow', 'Snow showers'],
  95: ['thunder', 'Thunderstorm'],
  96: ['thunder', 'Thunderstorm, hail'],
  99: ['thunder', 'Thunderstorm, hail'],
};
const describe = (code) => CODES[code] || ['cloudy', 'Unknown'];

let card, glance;
let loading = false;
let pending = false;

async function fetchWeather(loc, unit) {
  const p = new URLSearchParams({
    latitude: loc.lat,
    longitude: loc.lon,
    current: 'temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,is_day,wind_speed_10m',
    daily: 'weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max',
    timezone: 'auto',
    forecast_days: '6',
    temperature_unit: unit === 'f' ? 'fahrenheit' : 'celsius',
    wind_speed_unit: unit === 'f' ? 'mph' : 'kmh',
  });
  const res = await fetch(`https://api.open-meteo.com/v1/forecast?${p}`);
  if (!res.ok) throw new Error(`Weather service returned ${res.status}`);
  return res.json();
}

async function getWeather(force = false) {
  const loc = store.get('weather.location');
  const unit = store.get('weather.unit');
  if (!loc) return null;
  const key = `${loc.lat.toFixed(3)},${loc.lon.toFixed(3)},${unit}`;
  const cache = await store.raw.get('weatherCache');
  if (!force && cache?.key === key && Date.now() - cache.at < CACHE_MS) return cache;
  const data = await fetchWeather(loc, unit);
  const fresh = { key, at: Date.now(), data };
  await store.raw.set('weatherCache', fresh);
  return fresh;
}

function renderEmpty() {
  card.innerHTML = `
    <div class="card__head">${icon('cloud', 20)}<h2 class="card__title">Weather</h2></div>
    <div class="empty">
      <p class="empty__text">Choose a location to see current conditions and a 5‑day forecast.</p>
      <div class="empty__actions">
        <button class="btn btn--tonal ripple" data-act="locate">${icon('myLocation', 18)}Use my location</button>
        <button class="btn btn--text ripple" data-act="search-city">Search city</button>
      </div>
    </div>`;
  glance.hidden = true;
}

/** M3 Expressive loading indicator: a shape that morphs while it spins. */
function renderLoading() {
  ensureMorphKeyframes('m3-morph');
  card.innerHTML = `
    <div class="card__head">${icon('cloud', 20)}<h2 class="card__title">Weather</h2></div>
    <div class="loader" role="progressbar" aria-label="Loading weather">
      <svg class="loader__shape" viewBox="0 0 100 100" aria-hidden="true"><path d="${shapePath('cookie9', { inset: 6 })}"/></svg>
    </div>`;
}

function renderError(msg) {
  card.innerHTML = `
    <div class="card__head">${icon('cloud', 20)}<h2 class="card__title">Weather</h2></div>
    <div class="empty">
      <p class="empty__text">${esc(msg)}</p>
      <div class="empty__actions"><button class="btn btn--tonal ripple" data-act="refresh">${icon('refresh', 18)}Try again</button></div>
    </div>`;
}

function render({ data, at }) {
  const loc = store.get('weather.location');
  const unit = store.get('weather.unit');
  const cur = data.current;
  const [kind, label] = describe(cur.weather_code);
  const day = !!cur.is_day;
  const d = data.daily;
  const t = (v) => `${Math.round(v)}°`;
  const windUnit = unit === 'f' ? 'mph' : 'km/h';
  const dayFmt = new Intl.DateTimeFormat(undefined, { weekday: 'short' });
  const updated = new Intl.DateTimeFormat(undefined, { hour: 'numeric', minute: '2-digit' }).format(at);

  const forecast = d.time
    .slice(1, 6)
    .map((iso, i) => {
      const idx = i + 1;
      const [k, l] = describe(d.weather_code[idx]);
      const date = new Date(iso + 'T12:00');
      const rain = d.precipitation_probability_max?.[idx];
      return `
        <li class="fc" title="${esc(l)}${rain != null ? ` · ${rain}% chance of precipitation` : ''}">
          <span class="fc__day">${dayFmt.format(date)}</span>
          ${weatherArt(k, true)}
          <span class="fc__hi">${t(d.temperature_2m_max[idx])}</span>
          <span class="fc__lo">${t(d.temperature_2m_min[idx])}</span>
        </li>`;
    })
    .join('');

  card.innerHTML = `
    <div class="card__head">
      ${icon('location', 20)}
      <h2 class="card__title weather__place" title="${esc(loc.name)}">${esc(loc.name)}</h2>
      <button class="icon-btn icon-btn--sm ripple" data-act="refresh" title="Refresh (updated ${updated})" aria-label="Refresh weather">${icon('refresh', 20)}</button>
    </div>
    <div class="weather__now">
      <div class="weather__temp">
        <span class="weather__deg">${Math.round(cur.temperature_2m)}°</span>
        <span class="weather__label">${esc(label)}</span>
        <span class="weather__range">H ${t(d.temperature_2m_max[0])}  ·  L ${t(d.temperature_2m_min[0])}</span>
      </div>
      <div class="weather__art">${weatherArt(kind, day)}</div>
    </div>
    <div class="weather__chips">
      <span class="stat" title="Feels like">${icon('thermo', 18)}Feels ${t(cur.apparent_temperature)}</span>
      <span class="stat" title="Humidity">${icon('water', 18)}${cur.relative_humidity_2m}%</span>
      <span class="stat" title="Wind">${icon('air', 18)}${Math.round(cur.wind_speed_10m)} ${windUnit}</span>
    </div>
    <ul class="forecast">${forecast}</ul>`;

  // "At a glance" chip next to the date.
  glance.hidden = !store.get('weather.showInGlance');
  glance.innerHTML = `${weatherArt(kind, day)}<span>${Math.round(cur.temperature_2m)}°</span>`;
  glance.title = `${label} in ${loc.name}`;
}

export async function refresh(force = false) {
  if (!card) return;
  if (loading) {
    pending = true;
    return;
  }
  if (!store.get('widgets.weather')) {
    glance.hidden = true;
    return;
  }
  if (!store.get('weather.location')) return renderEmpty();
  loading = true;
  card.classList.add('is-loading');
  if (!card.querySelector('.weather__now')) renderLoading();
  try {
    const w = await getWeather(force);
    if (w) render(w);
  } catch (e) {
    console.warn(e);
    const cache = await store.raw.get('weatherCache');
    if (cache?.data) render(cache);
    else renderError('Weather couldn’t load. Check your connection and try again.');
  } finally {
    loading = false;
    card.classList.remove('is-loading');
    if (pending) {
      pending = false;
      refresh(force);
    }
  }
}

/** Resolve the browser's location and a readable place name. */
export function locate() {
  return new Promise((resolve, reject) => {
    if (!navigator.geolocation) return reject(new Error('Location isn’t available in this browser.'));
    navigator.geolocation.getCurrentPosition(
      async ({ coords }) => {
        const lat = +coords.latitude.toFixed(4);
        const lon = +coords.longitude.toFixed(4);
        let name = 'Current location';
        try {
          const r = await fetch(`https://api.bigdatacloud.net/data/reverse-geocode-client?latitude=${lat}&longitude=${lon}&localityLanguage=${(navigator.language || 'en').slice(0, 2)}`);
          const j = await r.json();
          name = j.city || j.locality || j.principalSubdivision || name;
        } catch {}
        const loc = { name, lat, lon };
        store.set('weather.location', loc);
        resolve(loc);
      },
      (err) => reject(new Error(err.code === 1 ? 'Location permission was denied. Search for a city instead.' : 'Couldn’t get your location. Search for a city instead.')),
      { timeout: 10000, maximumAge: 10 * 60 * 1000 },
    );
  });
}

export async function searchCity(q) {
  const res = await fetch(`https://geocoding-api.open-meteo.com/v1/search?name=${encodeURIComponent(q)}&count=6&language=${(navigator.language || 'en').slice(0, 2)}&format=json`);
  const j = await res.json();
  return (j.results || []).map((r) => ({
    name: r.name,
    detail: [r.admin1, r.country].filter(Boolean).join(', '),
    lat: r.latitude,
    lon: r.longitude,
  }));
}

export function initWeather({ openSettings }) {
  card = document.getElementById('weatherWidget');
  glance = document.getElementById('glanceWeather');
  card.addEventListener('click', async (e) => {
    const act = e.target.closest('[data-act]')?.dataset.act;
    if (act === 'refresh') refresh(true);
    if (act === 'search-city') openSettings('weather');
    if (act === 'locate') {
      try {
        const loc = await locate();
        toast(`Weather set to ${loc.name}`);
      } catch (err) {
        toast(err.message);
      }
    }
  });
  glance.addEventListener('click', () => card.scrollIntoView({ behavior: 'smooth', block: 'center' }));
  refresh();
  store.on('weather', () => refresh());
  store.on('widgets.weather', () => refresh());
  store.on('*', (p) => p === '*' && refresh());
  // Refresh when the tab becomes visible again and the cache is stale.
  document.addEventListener('visibilitychange', () => !document.hidden && refresh());
  setInterval(() => refresh(), CACHE_MS);
}
