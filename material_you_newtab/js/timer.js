import * as store from './store.js';
import { icon } from './icons.js';
import { toast } from './ui.js';

const R = 50;

/**
 * Circle path starting at 12 o'clock, drawn clockwise. With a wave amplitude
 * it becomes the M3 Expressive wavy progress indicator; both variants share
 * the same point count so CSS can morph between flat (paused) and wavy.
 */
function ringPath(amp, waves = 11, steps = 264) {
  let d = '';
  for (let i = 0; i <= steps; i++) {
    const t = (i / steps) * Math.PI * 2;
    const r = R + amp * Math.sin(waves * t);
    d += `${i ? 'L' : 'M'}${(60 + r * Math.sin(t)).toFixed(2)} ${(60 - r * Math.cos(t)).toFixed(2)}`;
  }
  return d;
}
const FLAT = ringPath(0);
const WAVY = ringPath(2.6);
let card, ring, timeEl, playBtn;
let raf = 0;

const t = () => store.get('timer');
const duration = (mode = t().mode) => (mode === 'focus' ? t().focusMin : t().breakMin) * 60000;
const left = () => (t().running ? Math.max(0, t().endAt - Date.now()) : t().remaining);
const fmt = (ms) => {
  const s = Math.ceil(ms / 1000);
  return `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
};

function patch(obj) {
  store.set('timer', { ...t(), ...obj });
}

function chime() {
  try {
    const ctx = new AudioContext();
    [0, 0.22, 0.44].forEach((at, i) => {
      const o = ctx.createOscillator();
      const g = ctx.createGain();
      o.type = 'sine';
      o.frequency.value = [660, 880, 990][i];
      g.gain.setValueAtTime(0.0001, ctx.currentTime + at);
      g.gain.exponentialRampToValueAtTime(0.25, ctx.currentTime + at + 0.02);
      g.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + at + 0.5);
      o.connect(g).connect(ctx.destination);
      o.start(ctx.currentTime + at);
      o.stop(ctx.currentTime + at + 0.55);
    });
  } catch {}
}

function complete() {
  const next = t().mode === 'focus' ? 'break' : 'focus';
  patch({ running: false, mode: next, remaining: duration(next), endAt: 0 });
  if (!document.hidden) {
    chime();
    toast(next === 'break' ? 'Focus session done. Time for a break.' : 'Break’s over. Ready to focus?');
  }
}

function frame() {
  cancelAnimationFrame(raf);
  const ms = left();
  if (t().running && ms <= 0) return complete();
  const total = duration();
  const progress = total ? 1 - ms / total : 0;
  ring.style.strokeDashoffset = String(100 * (1 - progress));
  const txt = fmt(ms);
  if (timeEl.textContent !== txt) timeEl.textContent = txt;
  document.title = t().running ? `${txt} · ${t().mode === 'focus' ? 'Focus' : 'Break'}` : 'New Tab';
  if (t().running) raf = requestAnimationFrame(() => setTimeout(frame, 250));
}

function render() {
  const s = t();
  card.classList.toggle('is-running', s.running);
  card.dataset.mode = s.mode;
  card.querySelectorAll('[data-mode]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.mode === s.mode)));
  playBtn.innerHTML = icon(s.running ? 'pause' : 'play', 28);
  playBtn.setAttribute('aria-label', s.running ? 'Pause timer' : 'Start timer');
  frame();
}

export function initTimer() {
  card = document.getElementById('timerWidget');
  card.innerHTML = `
    <div class="card__head">${icon('timer', 20)}<h2 class="card__title">Focus timer</h2></div>
    <div class="segmented segmented--sm timer__modes" role="group" aria-label="Timer mode">
      <button class="segmented__btn ripple" data-mode="focus">Focus</button>
      <button class="segmented__btn ripple" data-mode="break">Break</button>
    </div>
    <div class="timer__body">
      <div class="timer__dial">
        <svg viewBox="0 0 120 120" aria-hidden="true" style="--ring-flat:path('${FLAT}');--ring-wavy:path('${WAVY}')">
          <circle class="timer__track" cx="60" cy="60" r="${R}"/>
          <path class="timer__ring" pathLength="100" stroke-dasharray="100" stroke-dashoffset="100"/>
        </svg>
        <span class="timer__time" role="timer" aria-live="off">25:00</span>
      </div>
      <div class="timer__controls" role="group" aria-label="Timer controls">
        <button class="icon-btn ripple" data-act="reset" aria-label="Reset timer" title="Reset">${icon('refresh', 22)}</button>
        <button class="fab ripple" data-act="toggle"></button>
        <button class="icon-btn ripple" data-act="skip" aria-label="Skip to next session" title="Skip">${icon('skip', 22)}</button>
      </div>
    </div>`;
  ring = card.querySelector('.timer__ring');
  timeEl = card.querySelector('.timer__time');
  playBtn = card.querySelector('[data-act="toggle"]');

  card.addEventListener('click', (e) => {
    const mode = e.target.closest('[data-mode]')?.dataset.mode;
    if (mode && mode !== t().mode) return patch({ mode, running: false, remaining: duration(mode), endAt: 0 });
    const act = e.target.closest('[data-act]')?.dataset.act;
    if (act === 'toggle') {
      if (t().running) patch({ running: false, remaining: left(), endAt: 0 });
      else patch({ running: true, endAt: Date.now() + (t().remaining || duration()) });
    } else if (act === 'reset') patch({ running: false, remaining: duration(), endAt: 0 });
    else if (act === 'skip') {
      const next = t().mode === 'focus' ? 'break' : 'focus';
      patch({ running: false, mode: next, remaining: duration(next), endAt: 0 });
    }
  });

  render();
  store.on('timer', (path) => {
    if ((path === 'timer.focusMin' || path === 'timer.breakMin') && !t().running) {
      patch({ remaining: duration() });
      return;
    }
    render();
  });
  store.on('*', (p) => p === '*' && render());
  document.addEventListener('visibilitychange', () => !document.hidden && frame());
}
