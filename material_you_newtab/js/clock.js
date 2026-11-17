import * as store from './store.js';
import { cookiePath } from './color.js';

const pad = (n) => String(n).padStart(2, '0');
let el;
let refs = {};
let timer = 0;
let lastKey = '';
let lastMinute = -1;
let lastDate = '';

function parts(now, c) {
  let h = now.getHours();
  const ampm = h >= 12 ? 'PM' : 'AM';
  if (!c.format24) h = h % 12 || 12;
  return {
    h: c.format24 || c.style !== 'inline' ? pad(h) : String(h),
    m: pad(now.getMinutes()),
    s: pad(now.getSeconds()),
    ampm: c.format24 ? '' : ampm,
  };
}

function build() {
  const c = store.get('clock');
  el.className = `clock clock--${c.style}`;
  el.dataset.seconds = String(c.showSeconds);
  lastKey = '';
  if (c.style === 'analog') {
    const ticks = [0, 90, 180, 270].map((a) => `<circle cx="100" cy="24" r="4" transform="rotate(${a} 100 100)"/>`).join('');
    el.innerHTML = `
      <svg class="analog" viewBox="0 0 200 200" aria-hidden="true">
        <path class="analog__face" d="${cookiePath(100, 100, 98, 12, 0.07)}"/>
        <g class="analog__ticks">${ticks}</g>
        <g class="analog__hour"><line x1="100" y1="100" x2="100" y2="56"/></g>
        <g class="analog__minute"><line x1="100" y1="100" x2="100" y2="36"/></g>
        <g class="analog__second"><circle cx="100" cy="19" r="6"/></g>
        <circle class="analog__pin" cx="100" cy="100" r="5"/>
      </svg>`;
    refs = {
      hour: el.querySelector('.analog__hour'),
      minute: el.querySelector('.analog__minute'),
      second: el.querySelector('.analog__second'),
    };
  } else {
    el.innerHTML = `<span class="clock__h"></span><span class="clock__sep" aria-hidden="true">:</span><span class="clock__m"></span><span class="clock__s"></span><span class="clock__ampm"></span>`;
    refs = {
      h: el.querySelector('.clock__h'),
      m: el.querySelector('.clock__m'),
      s: el.querySelector('.clock__s'),
      ampm: el.querySelector('.clock__ampm'),
    };
  }
  tick();
}

function tick() {
  clearTimeout(timer);
  const now = new Date();
  const c = store.get('clock');
  const p = parts(now, c);
  const label = `${p.h}:${p.m}${c.showSeconds ? ':' + p.s : ''} ${p.ampm}`.trim();
  el.setAttribute('aria-label', label);

  if (c.style === 'analog') {
    const s = now.getSeconds();
    const m = now.getMinutes() + s / 60;
    const h = (now.getHours() % 12) + m / 60;
    refs.hour.setAttribute('transform', `rotate(${h * 30} 100 100)`);
    refs.minute.setAttribute('transform', `rotate(${m * 6} 100 100)`);
    refs.second.setAttribute('transform', `rotate(${s * 6} 100 100)`);
    refs.second.style.display = c.showSeconds ? '' : 'none';
  } else if (label !== lastKey) {
    refs.h.textContent = p.h;
    refs.m.textContent = p.m;
    refs.s.textContent = c.showSeconds ? p.s : '';
    refs.ampm.textContent = c.style === 'inline' ? p.ampm : '';
    lastKey = label;
  }

  // The minute flip is the clock's one bit of motion: digits settle into weight.
  if (now.getMinutes() !== lastMinute) {
    lastMinute = now.getMinutes();
    el.classList.remove('is-flipping');
    void el.offsetWidth;
    el.classList.add('is-flipping');
  }

  updateDate(now);
  timer = setTimeout(tick, 1000 - (Date.now() % 1000) + 5);
}

function updateDate(now) {
  const dateEl = document.getElementById('glanceDate');
  dateEl.hidden = !store.get('clock.showDate');
  const txt = new Intl.DateTimeFormat(undefined, { weekday: 'long', month: 'long', day: 'numeric' }).format(now);
  if (txt !== lastDate) {
    dateEl.textContent = txt;
    lastDate = txt;
    document.dispatchEvent(new Event('daychange'));
  }
}

export function initClock() {
  el = document.getElementById('clock');
  build();
  store.on('clock', build);
  store.on('*', (p) => p === '*' && build());
  document.addEventListener('visibilitychange', () => !document.hidden && tick());
}
