/**
 * Material 3 Expressive shape library.
 *
 * Every shape is sampled as a radius at the same N angles around its center,
 * so all paths share an identical command structure. That lets CSS interpolate
 * the SVG `d` property between any two shapes — the M3 "shape morph".
 * Paths are in a 100×100 viewBox.
 */

const N = 120;
const TAU = Math.PI * 2;

/* ---------- outline builders (unit-ish size, origin inside the shape) ---------- */

// φ = 0 points up, increasing clockwise.
function polar(fn, steps = 720) {
  const pts = [];
  for (let i = 0; i < steps; i++) {
    const phi = (i / steps) * TAU;
    const r = fn(phi);
    pts.push([r * Math.sin(phi), -r * Math.cos(phi)]);
  }
  return pts;
}

// Lobed outline: k lobes of depth d. p < 1 sharpens peaks, p > 1 narrows valleys.
const lobes = (k, d, p = 1, phase = 0) =>
  polar((phi) => 1 - d * Math.pow((1 - Math.cos(k * (phi - phase))) / 2, p));

/** Polygon with (optionally per-corner) rounded corners, as a dense polyline. */
function roundedPolygon(verts, radius) {
  const n = verts.length;
  const radii = Array.isArray(radius) ? radius : verts.map(() => radius);
  const pts = [];
  for (let i = 0; i < n; i++) {
    const p = verts[(i - 1 + n) % n];
    const v = verts[i];
    const q = verts[(i + 1) % n];
    const a = [p[0] - v[0], p[1] - v[1]];
    const b = [q[0] - v[0], q[1] - v[1]];
    const la = Math.hypot(...a);
    const lb = Math.hypot(...b);
    const ua = [a[0] / la, a[1] / la];
    const ub = [b[0] / lb, b[1] / lb];
    const theta = Math.acos(Math.max(-1, Math.min(1, ua[0] * ub[0] + ua[1] * ub[1])));
    let r = radii[i];
    let t = r / Math.tan(theta / 2);
    const maxT = Math.min(la, lb) / 2;
    if (t > maxT) {
      t = maxT;
      r = t * Math.tan(theta / 2);
    }
    const t0 = [v[0] + ua[0] * t, v[1] + ua[1] * t];
    const t1 = [v[0] + ub[0] * t, v[1] + ub[1] * t];
    const bis = [ua[0] + ub[0], ua[1] + ub[1]];
    const lbis = Math.hypot(...bis);
    const dc = r / Math.sin(theta / 2);
    const c = [v[0] + (bis[0] / lbis) * dc, v[1] + (bis[1] / lbis) * dc];
    const a0 = Math.atan2(t0[1] - c[1], t0[0] - c[0]);
    let da = Math.atan2(t1[1] - c[1], t1[0] - c[0]) - a0;
    while (da > Math.PI) da -= TAU;
    while (da < -Math.PI) da += TAU;
    for (let s = 0; s <= 24; s++) {
      const ang = a0 + (da * s) / 24;
      pts.push([c[0] + r * Math.cos(ang), c[1] + r * Math.sin(ang)]);
    }
  }
  return pts;
}

const regular = (n, rot = 0, rad = 1) =>
  Array.from({ length: n }, (_, i) => {
    const phi = rot + (i / n) * TAU;
    return [rad * Math.sin(phi), -rad * Math.cos(phi)];
  });

const rotatePts = (pts, ang) => {
  const c = Math.cos(ang);
  const s = Math.sin(ang);
  return pts.map(([x, y]) => [x * c - y * s, x * s + y * c]);
};

function heart() {
  const pts = [];
  for (let i = 0; i < 400; i++) {
    const t = (i / 400) * TAU;
    const x = 16 * Math.sin(t) ** 3;
    const y = -(13 * Math.cos(t) - 5 * Math.cos(2 * t) - 2 * Math.cos(3 * t) - Math.cos(4 * t));
    pts.push([x / 16, (y - 1.5) / 16]);
  }
  return pts;
}

/* ---------- the library ---------- */

const DEFS = {
  circle: { label: 'Circle', outline: () => polar(() => 1) },
  square: { label: 'Square', outline: () => roundedPolygon([[-1, -1], [1, -1], [1, 1], [-1, 1]], 0.62) },
  cookie4: { label: '4-sided cookie', outline: () => lobes(4, 0.2, 1, TAU / 8) },
  cookie6: { label: '6-sided cookie', outline: () => lobes(6, 0.14) },
  cookie7: { label: '7-sided cookie', outline: () => lobes(7, 0.12) },
  cookie9: { label: '9-sided cookie', outline: () => lobes(9, 0.1) },
  cookie12: { label: '12-sided cookie', outline: () => lobes(12, 0.08) },
  clover4: { label: '4-leaf clover', outline: () => lobes(4, 0.38, 2.2, TAU / 8), smooth: 1 },
  clover8: { label: '8-leaf clover', outline: () => lobes(8, 0.3, 2.6), smooth: 1 },
  sunny: { label: 'Sunny', outline: () => lobes(8, 0.18, 0.75) },
  burst: { label: 'Soft burst', outline: () => lobes(12, 0.17, 0.7), smooth: 1 },
  flower: { label: 'Flower', outline: () => lobes(10, 0.2, 1.5) },
  arch: {
    label: 'Arch',
    outline: () => roundedPolygon([[-0.82, -1], [0.82, -1], [0.82, 1], [-0.82, 1]], [0.82, 0.82, 0.24, 0.24]),
  },
  pill: {
    label: 'Pill',
    outline: () => rotatePts(roundedPolygon([[-1.3, -0.6], [1.3, -0.6], [1.3, 0.6], [-1.3, 0.6]], 0.6), -Math.PI / 4),
  },
  triangle: { label: 'Triangle', outline: () => roundedPolygon(regular(3, 0, 1.15), 0.42), center: true },
  diamond: { label: 'Diamond', outline: () => roundedPolygon([[0, -1.18], [0.92, 0], [0, 1.18], [-0.92, 0]], 0.34) },
  pentagon: { label: 'Pentagon', outline: () => roundedPolygon(regular(5), 0.3), center: true },
  gem: {
    label: 'Gem',
    outline: () => roundedPolygon([[-0.52, -0.96], [0.52, -0.96], [1.04, 0], [0.52, 0.96], [-0.52, 0.96], [-1.04, 0]], 0.3),
  },
  heart: { label: 'Heart', outline: heart, smooth: 3 },
};

export const SHAPES = Object.entries(DEFS).map(([id, d]) => ({ id, label: d.label }));

/** The order used when shortcuts are set to "Mixed". */
export const MIXED = ['cookie9', 'clover4', 'sunny', 'arch', 'gem', 'cookie4', 'flower', 'pill', 'cookie12', 'pentagon', 'clover8', 'burst', 'heart'];

/* ---------- sampling ---------- */

const outlineCache = new Map();
const pathCache = new Map();

function outlineOf(id) {
  if (!outlineCache.has(id)) {
    let pts = (DEFS[id] || DEFS.circle).outline();
    if (DEFS[id]?.center) {
      // Put the ray origin at the shape's area center rather than its bbox.
      const cx = pts.reduce((s, p) => s + p[0], 0) / pts.length;
      const cy = pts.reduce((s, p) => s + p[1], 0) / pts.length;
      pts = pts.map(([x, y]) => [x - cx, y - cy]);
    }
    outlineCache.set(id, pts);
  }
  return outlineCache.get(id);
}

function radii(pts) {
  const out = new Array(N);
  for (let i = 0; i < N; i++) {
    const phi = (i / N) * TAU;
    const dx = Math.sin(phi);
    const dy = -Math.cos(phi);
    let best = Infinity;
    for (let j = 0; j < pts.length; j++) {
      const [ax, ay] = pts[j];
      const [bx, by] = pts[(j + 1) % pts.length];
      const ex = bx - ax;
      const ey = by - ay;
      const den = dx * ey - ex * dy;
      if (Math.abs(den) < 1e-12) continue;
      const t = (ax * ey - ex * ay) / den;
      const u = (ax * dy - dx * ay) / den;
      if (t > 1e-9 && u >= -1e-6 && u <= 1 + 1e-6 && t < best) best = t;
    }
    out[i] = Number.isFinite(best) ? best : 1;
  }
  return out;
}

function smoothRadii(r, passes) {
  let a = r;
  for (let k = 0; k < passes; k++) a = a.map((v, i) => (a[(i - 1 + N) % N] + 2 * v + a[(i + 1) % N]) / 4);
  return a;
}

/**
 * SVG path data for a shape in a 100×100 box.
 * rotate: radians. soften: 0–1, blends the outline toward a circle.
 */
export function shapePath(id, { rotate = 0, soften = 0, inset = 2 } = {}) {
  const key = `${id}|${rotate}|${soften}|${inset}`;
  if (pathCache.has(key)) return pathCache.get(key);
  let r = radii(rotate ? rotatePts(outlineOf(id), rotate) : outlineOf(id));
  if (DEFS[id]?.smooth) r = smoothRadii(r, DEFS[id].smooth);
  if (soften) {
    const mean = r.reduce((s, v) => s + v, 0) / N;
    r = r.map((v) => v * (1 - soften) + mean * soften);
  }
  const pts = r.map((v, i) => {
    const phi = (i / N) * TAU;
    return [v * Math.sin(phi), -v * Math.cos(phi)];
  });
  const xs = pts.map((p) => p[0]);
  const ys = pts.map((p) => p[1]);
  const minX = Math.min(...xs);
  const minY = Math.min(...ys);
  const w = Math.max(...xs) - minX;
  const h = Math.max(...ys) - minY;
  const size = 100 - inset * 2;
  const s = size / Math.max(w, h);
  const ox = 50 - ((minX + w / 2) * s);
  const oy = 50 - ((minY + h / 2) * s);
  const d =
    pts.map(([x, y], i) => `${i ? 'L' : 'M'}${(x * s + ox).toFixed(2)} ${(y * s + oy).toFixed(2)}`).join('') + 'Z';
  pathCache.set(key, d);
  return d;
}

/** Resolve "mixed"/"auto" choices to a concrete shape id. */
export function resolveShape(choice, index = 0) {
  if (choice && DEFS[choice]) return choice;
  return MIXED[index % MIXED.length];
}

/**
 * CSS custom properties for a shape and the softened shape it morphs into on
 * hover/press. Use with `d: var(--shape)` on an SVG path.
 */
export function shapeVars(id) {
  const base = shapePath(id);
  const hover = id === 'circle' ? shapePath('cookie12', { soften: 0.25 }) : shapePath(id, { soften: 0.38 });
  return `--shape:path('${base}');--shape-hover:path('${hover}')`;
}

export function shapeSvg(id, cls = '') {
  return `<svg class="${cls}" viewBox="0 0 100 100" aria-hidden="true" focusable="false"><path d="${shapePath(id)}"/></svg>`;
}

/**
 * Inject an @keyframes rule that morphs through several shapes — the M3
 * Expressive loading indicator. Returns the animation name.
 */
export function ensureMorphKeyframes(name = 'm3-morph', ids = ['cookie9', 'clover4', 'sunny', 'cookie4', 'gem', 'burst', 'pentagon']) {
  if (document.getElementById(`kf-${name}`)) return name;
  const seq = [...ids, ids[0]];
  const frames = seq
    .map((id, i) => `${((i / (seq.length - 1)) * 100).toFixed(2)}% { d: path('${shapePath(id, { inset: 6 })}'); }`)
    .join('\n');
  const style = document.createElement('style');
  style.id = `kf-${name}`;
  style.textContent = `@keyframes ${name} {\n${frames}\n}`;
  document.head.append(style);
  return name;
}
