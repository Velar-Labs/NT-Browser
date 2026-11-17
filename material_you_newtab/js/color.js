/**
 * Material You dynamic color engine.
 *
 * Builds Material 3 tonal palettes and color schemes from a single seed color.
 * Hue and chroma are handled in OKLCH (perceptually even hues, no blue→purple drift),
 * while "tone" is solved against CIE L* exactly like Material's HCT, so the
 * light/dark role tones (40/90/10/80…) keep Material's contrast guarantees.
 */

const TAU = Math.PI * 2;

/* ---------- sRGB / OKLab conversions ---------- */

const toLinear = (c) => {
  c /= 255;
  return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
};
const fromLinear = (c) => {
  const v = c <= 0.0031308 ? 12.92 * c : 1.055 * Math.pow(c, 1 / 2.4) - 0.055;
  return Math.round(Math.min(1, Math.max(0, v)) * 255);
};

export function hexToRgb(hex) {
  let h = String(hex).trim().replace('#', '');
  if (h.length === 3) h = h.split('').map((c) => c + c).join('');
  const n = parseInt(h.slice(0, 6), 16);
  if (Number.isNaN(n)) return [103, 80, 164];
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

export function rgbToHex([r, g, b]) {
  return '#' + [r, g, b].map((v) => Math.round(v).toString(16).padStart(2, '0')).join('');
}

function linearToOklab([r, g, b]) {
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
  const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
  const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
  return [
    0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s,
    1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s,
    0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s,
  ];
}

function oklabToLinear([L, a, b]) {
  const l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3;
  const m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3;
  const s = (L - 0.0894841775 * a - 1.291485548 * b) ** 3;
  return [
    4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
    -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
    -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s,
  ];
}

export function rgbToOklch(rgb) {
  const [L, a, b] = linearToOklab(rgb.map(toLinear));
  const C = Math.hypot(a, b);
  let h = (Math.atan2(b, a) * 180) / Math.PI;
  if (h < 0) h += 360;
  return { L, C, h };
}

export const hexToOklch = (hex) => rgbToOklch(hexToRgb(hex));

const luminance = ([r, g, b]) => 0.2126 * r + 0.7152 * g + 0.0722 * b;

/** CIE L* (0–100) → relative luminance Y (0–1). */
function yFromLstar(t) {
  const f = (t + 16) / 116;
  return f > 6 / 29 ? f ** 3 : t / 903.2962962;
}

/** Relative luminance → L*, used to report the tone of any color. */
export function lstarFromY(y) {
  return y > 216 / 24389 ? 116 * Math.cbrt(y) - 16 : (24389 / 27) * y;
}

export const toneOfHex = (hex) => lstarFromY(luminance(hexToRgb(hex).map(toLinear)));

const inGamut = (lin) => lin.every((c) => c >= -1e-4 && c <= 1 + 1e-4);

/**
 * Find the sRGB color with the given OKLCH hue, the highest chroma ≤ `chroma`
 * that fits in gamut, and exactly the requested tone (L*).
 */
export function solveTone(hue, chroma, tone) {
  if (tone <= 0.5) return '#000000';
  if (tone >= 99.5) return '#ffffff';
  const targetY = yFromLstar(tone);
  const hr = (hue * Math.PI) / 180;
  const cos = Math.cos(hr);
  const sin = Math.sin(hr);

  const solveL = (C) => {
    const a = C * cos;
    const b = C * sin;
    let lo = 0;
    let hi = 1;
    for (let i = 0; i < 24; i++) {
      const mid = (lo + hi) / 2;
      if (luminance(oklabToLinear([mid, a, b])) < targetY) lo = mid;
      else hi = mid;
    }
    const lin = oklabToLinear([(lo + hi) / 2, a, b]);
    const ok = inGamut(lin) && Math.abs(luminance(lin) - targetY) < 0.002;
    return { lin, ok };
  };

  let best = solveL(0).lin;
  const full = solveL(chroma);
  if (full.ok) {
    best = full.lin;
  } else {
    let lo = 0;
    let hi = chroma;
    for (let i = 0; i < 16; i++) {
      const mid = (lo + hi) / 2;
      const res = solveL(mid);
      if (res.ok) {
        lo = mid;
        best = res.lin;
      } else hi = mid;
    }
  }
  return rgbToHex(best.map(fromLinear));
}

export class TonalPalette {
  constructor(hue, chroma) {
    this.hue = ((hue % 360) + 360) % 360;
    this.chroma = chroma;
    this.cache = new Map();
  }
  tone(t) {
    // OKLCH chroma reads stronger than HCT chroma in light tones; taper it so
    // containers stay soft pastels instead of neon (matches Material You feel).
    const taper = t <= 50 ? 1 : 1 - 0.4 * ((t - 50) / 50) ** 1.5;
    if (!this.cache.has(t)) this.cache.set(t, solveTone(this.hue, this.chroma * taper, t));
    return this.cache.get(t);
  }
}

/* ---------- Scheme styles (chroma in OKLCH units) ---------- */

export const SCHEME_STYLES = {
  tonalSpot: { label: 'Tonal spot' },
  vibrant: { label: 'Vibrant' },
  expressive: { label: 'Expressive' },
  fidelity: { label: 'Fidelity' },
  neutral: { label: 'Neutral' },
  monochrome: { label: 'Monochrome' },
};

function palettesFor(seedHex, style) {
  const { C, h } = hexToOklch(seedHex);
  const make = (dh, c) => new TonalPalette(h + dh, c);
  switch (style) {
    case 'vibrant':
      return {
        primary: make(0, 0.2),
        secondary: make(15, 0.075),
        tertiary: make(55, 0.11),
        neutral: make(0, 0.02),
        neutralVariant: make(0, 0.032),
      };
    case 'expressive':
      return {
        primary: make(-50, 0.13),
        secondary: make(-20, 0.085),
        tertiary: make(100, 0.11),
        neutral: make(15, 0.024),
        neutralVariant: make(15, 0.034),
      };
    case 'fidelity':
      return {
        primary: make(0, Math.max(C, 0.06)),
        secondary: make(0, Math.max(C * 0.35, 0.03)),
        tertiary: make(60, Math.max(C * 0.55, 0.05)),
        neutral: make(0, Math.min(C / 10, 0.02)),
        neutralVariant: make(0, Math.min(C / 7, 0.032)),
      };
    case 'neutral':
      return {
        primary: make(0, 0.045),
        secondary: make(0, 0.022),
        tertiary: make(40, 0.035),
        neutral: make(0, 0.007),
        neutralVariant: make(0, 0.012),
      };
    case 'monochrome':
      return {
        primary: make(0, 0),
        secondary: make(0, 0),
        tertiary: make(0, 0),
        neutral: make(0, 0),
        neutralVariant: make(0, 0),
      };
    case 'tonalSpot':
    default:
      return {
        primary: make(0, 0.12),
        secondary: make(0, 0.045),
        tertiary: make(60, 0.075),
        neutral: make(0, 0.012),
        neutralVariant: make(0, 0.024),
      };
  }
}

/** Rotate a fixed "custom" hue up to 15° toward the seed, like Material's harmonize(). */
function harmonizedHue(fixedHue, seedHue, maxShift = 15) {
  const diff = ((seedHue - fixedHue + 540) % 360) - 180;
  return fixedHue + Math.min(Math.abs(diff) * 0.5, maxShift) * Math.sign(diff);
}

/**
 * Build a full Material 3 scheme. Returns { roles, palettes } where roles map
 * CSS-friendly names (e.g. "primary-container") to hex strings.
 */
export function buildScheme(seedHex, style = 'tonalSpot', dark = false) {
  const p = palettesFor(seedHex, style);
  const { h: seedHue } = hexToOklch(seedHex);
  const mono = style === 'monochrome';
  const error = new TonalPalette(25, 0.19);
  const sun = new TonalPalette(harmonizedHue(80, seedHue), 0.16);
  const P = p.primary, S = p.secondary, T = p.tertiary, N = p.neutral, NV = p.neutralVariant;

  const r = dark
    ? {
        primary: P.tone(mono ? 100 : 80),
        'on-primary': P.tone(mono ? 10 : 20),
        'primary-container': P.tone(30),
        'on-primary-container': P.tone(90),
        secondary: S.tone(80),
        'on-secondary': S.tone(20),
        'secondary-container': S.tone(30),
        'on-secondary-container': S.tone(90),
        tertiary: T.tone(80),
        'on-tertiary': T.tone(20),
        'tertiary-container': T.tone(30),
        'on-tertiary-container': T.tone(90),
        error: error.tone(80),
        'on-error': error.tone(20),
        'error-container': error.tone(30),
        'on-error-container': error.tone(90),
        surface: N.tone(6),
        'surface-dim': N.tone(6),
        'surface-bright': N.tone(24),
        'surface-container-lowest': N.tone(4),
        'surface-container-low': N.tone(10),
        'surface-container': N.tone(12),
        'surface-container-high': N.tone(17),
        'surface-container-highest': N.tone(22),
        'on-surface': N.tone(90),
        'on-surface-variant': NV.tone(80),
        outline: NV.tone(60),
        'outline-variant': NV.tone(30),
        'inverse-surface': N.tone(90),
        'inverse-on-surface': N.tone(20),
        'inverse-primary': P.tone(40),
        'wx-sun': sun.tone(82),
        'wx-cloud': NV.tone(88),
        'wx-cloud-back': NV.tone(62),
        'wx-rain': P.tone(75),
      }
    : {
        primary: P.tone(mono ? 0 : 40),
        'on-primary': P.tone(mono ? 90 : 100),
        'primary-container': P.tone(90),
        'on-primary-container': P.tone(10),
        secondary: S.tone(40),
        'on-secondary': S.tone(100),
        'secondary-container': S.tone(90),
        'on-secondary-container': S.tone(10),
        tertiary: T.tone(40),
        'on-tertiary': T.tone(100),
        'tertiary-container': T.tone(90),
        'on-tertiary-container': T.tone(10),
        error: error.tone(40),
        'on-error': error.tone(100),
        'error-container': error.tone(90),
        'on-error-container': error.tone(10),
        surface: N.tone(98),
        'surface-dim': N.tone(87),
        'surface-bright': N.tone(98),
        'surface-container-lowest': N.tone(100),
        'surface-container-low': N.tone(96),
        'surface-container': N.tone(94),
        'surface-container-high': N.tone(92),
        'surface-container-highest': N.tone(90),
        'on-surface': N.tone(10),
        'on-surface-variant': NV.tone(30),
        outline: NV.tone(50),
        'outline-variant': NV.tone(80),
        'inverse-surface': N.tone(20),
        'inverse-on-surface': N.tone(95),
        'inverse-primary': P.tone(80),
        'wx-sun': sun.tone(78),
        'wx-cloud': NV.tone(97),
        'wx-cloud-back': NV.tone(82),
        'wx-rain': P.tone(55),
      };
  r.shadow = '#000000';
  r.scrim = '#000000';
  return { roles: r, palettes: p };
}

/* ---------- Wallpaper color extraction ---------- */

/**
 * Extract up to `count` seed colors from RGBA pixel data, similar to how
 * Android picks wallpaper colors: bucket chromatic pixels by hue, score buckets
 * by population × chroma, and keep well-separated winners.
 */
export function extractSeeds(data, count = 4) {
  const BINS = 36;
  const bins = Array.from({ length: BINS }, () => ({ score: 0, n: 0, L: 0, a: 0, b: 0 }));
  let total = 0;
  for (let i = 0; i < data.length; i += 4) {
    if (data[i + 3] < 200) continue;
    const [L, a, b] = linearToOklab([toLinear(data[i]), toLinear(data[i + 1]), toLinear(data[i + 2])]);
    const C = Math.hypot(a, b);
    total++;
    if (C < 0.035 || L < 0.2 || L > 0.96) continue;
    let h = (Math.atan2(b, a) * 180) / Math.PI;
    if (h < 0) h += 360;
    const bin = bins[Math.floor(h / (360 / BINS)) % BINS];
    bin.score += C;
    bin.n++;
    bin.L += L;
    bin.a += a;
    bin.b += b;
  }
  // Smooth scores across neighbouring bins so a hue split over two bins still wins.
  const smooth = bins.map((bin, i) => bin.score + 0.5 * (bins[(i + 1) % BINS].score + bins[(i + BINS - 1) % BINS].score));
  const order = smooth.map((s, i) => [s, i]).sort((x, y) => y[0] - x[0]);
  const picked = [];
  for (const [score, i] of order) {
    if (picked.length >= count || score <= 0) break;
    const bin = bins[i];
    if (bin.n < Math.max(4, total * 0.004)) continue;
    const hue = (i + 0.5) * (360 / BINS);
    if (picked.some((p) => Math.abs(((p.hue - hue + 540) % 360) - 180) < 40)) continue;
    const lin = oklabToLinear([Math.min(Math.max(bin.L / bin.n, 0.45), 0.7), bin.a / bin.n, bin.b / bin.n]);
    picked.push({ hue, hex: rgbToHex(lin.map(fromLinear)) });
  }
  if (!picked.length) return ['#6b6b73'];
  return picked.map((p) => p.hex);
}

/* ---------- Chrome browser theme colors ---------- */

/** Map a Material scheme onto Chrome theme manifest color keys. */
export function chromeThemeColors(seedHex, style, dark) {
  const { palettes: p } = buildScheme(seedHex, style, dark);
  const P = p.primary, S = p.secondary, N = p.neutral, NV = p.neutralVariant;
  const c = dark
    ? {
        frame: S.tone(12),
        frame_inactive: N.tone(10),
        frame_incognito: N.tone(8),
        frame_incognito_inactive: N.tone(6),
        toolbar: NV.tone(22),
        tab_text: N.tone(92),
        tab_background_text: NV.tone(80),
        tab_background_text_inactive: NV.tone(70),
        bookmark_text: N.tone(90),
        toolbar_text: N.tone(90),
        toolbar_button_icon: NV.tone(82),
        omnibox_background: N.tone(12),
        omnibox_text: N.tone(92),
        ntp_background: N.tone(6),
        ntp_text: N.tone(90),
        ntp_link: P.tone(80),
      }
    : {
        frame: S.tone(88),
        frame_inactive: N.tone(94),
        frame_incognito: N.tone(20),
        frame_incognito_inactive: N.tone(24),
        toolbar: N.tone(98),
        tab_text: N.tone(10),
        tab_background_text: S.tone(20),
        tab_background_text_inactive: NV.tone(40),
        bookmark_text: N.tone(15),
        toolbar_text: N.tone(15),
        toolbar_button_icon: NV.tone(30),
        omnibox_background: NV.tone(94),
        omnibox_text: N.tone(10),
        ntp_background: N.tone(98),
        ntp_text: N.tone(10),
        ntp_link: P.tone(40),
      };
  return {
    hex: c,
    rgb: Object.fromEntries(Object.entries(c).map(([k, v]) => [k, hexToRgb(v)])),
  };
}

/** A soft, scalloped "cookie" outline — the Material 3 Expressive shape. */
export function cookiePath(cx, cy, r, lobes = 12, depth = 0.08, steps = 240) {
  let d = '';
  for (let i = 0; i <= steps; i++) {
    const t = (i / steps) * TAU;
    const rr = r * (1 - (depth * (1 - Math.cos(lobes * t))) / 2);
    const x = cx + rr * Math.cos(t - Math.PI / 2);
    const y = cy + rr * Math.sin(t - Math.PI / 2);
    d += (i ? 'L' : 'M') + x.toFixed(2) + ' ' + y.toFixed(2);
  }
  return d + 'Z';
}
