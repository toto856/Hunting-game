// Génération déterministe du relief et des cartes de contrôle de Black Pine Valley.
// Code pur (aucune dépendance au navigateur) : utilisable aussi par les outils.
import { Noise2D, smoothstep, saturate, lerp, samplePath } from '../Core/MathUtil.js';
import { WORLD, PEAKS, LAKE, MARSH, RIVER, ROADS, PADS, CLEARINGS } from './WorldMap.js';

const smoothMax = (a, b, k) => 0.5 * (a + b + Math.sqrt((a - b) * (a - b) + k));
const smin = (a, b, k) => { const h = saturate(0.5 + (0.5 * (b - a)) / k); return lerp(b, a, h) - k * h * (1 - h); };

export const CTRL_RES = 1024; // cartes de contrôle : 2 m par texel
export const FAR = { res: 257, half: 5120 };

export function createTerrainFunctions(seed = WORLD.seed) {
  const n1 = new Noise2D(seed), n2 = new Noise2D(seed + 101), n3 = new Noise2D(seed + 202);

  function baseHeight(x, z) {
    const wx = x + n1.fbm(x * 0.0016, z * 0.0016, 3) * 95;
    const wz = z + n2.fbm(x * 0.0016 + 7.7, z * 0.0016 - 3.1, 3) * 95;
    let roll = n1.fbm(wx * 0.0022, wz * 0.0022, 5) * 30;
    roll *= 1 - smoothstep(420, 820, z) * 0.55;
    let m = 0;
    for (let i = 0; i < PEAKS.length; i++) {
      const p = PEAKS[i];
      const d = Math.hypot(wx - p.x, wz - p.z);
      if (d < p.r) m += p.h * Math.pow(1 - d / p.r, 1.75);
    }
    const rg = n3.ridged(wx * 0.0026, wz * 0.0026, 5);
    const mh = m * (0.5 + 0.85 * rg);
    const north = smoothstep(-150, -1000, z);
    const west = smoothstep(-520, -1024, x);
    let h = 11 + roll + mh + north * north * 55 + west * 28 * (0.7 + 0.6 * rg);
    const alt = Math.min(m, 300);
    h += n2.fbm(x * 0.011, z * 0.011, 4) * (2.2 + alt * 0.035);
    h += n3.fbm(x * 0.045, z * 0.045, 3) * (0.5 + alt * 0.012);
    const floor = 2.6 + n1.noise(x * 0.004, z * 0.004) * 0.8;
    return smoothMax(h, floor, 4);
  }

  // Distance signée approximative au rivage (négative dans l'eau).
  function lakeSdf(x, z) {
    let d = 1e9;
    for (const b of LAKE.blobs) {
      const q = Math.hypot((x - b.x) / b.rx, (z - b.z) / b.rz);
      d = smin(d, (q - 1) * Math.min(b.rx, b.rz), 30);
    }
    if (d > 160) return d;
    return d + n2.fbm(x * 0.009, z * 0.009, 3) * 22;
  }

  function marshMask(x, z) {
    const q = Math.hypot((x - MARSH.x) / MARSH.rx, (z - MARSH.z) / MARSH.rz);
    return smoothstep(1.15, 0.6, q + n3.noise(x * 0.013, z * 0.013) * 0.22);
  }

  return { baseHeight, lakeSdf, marshMask, n1, n2, n3 };
}

// Distance d'un point à un segment + paramètre le long du segment.
function segDist(px, pz, ax, az, bx, bz) {
  const dx = bx - ax, dz = bz - az;
  const l2 = dx * dx + dz * dz || 1e-9;
  let t = ((px - ax) * dx + (pz - az) * dz) / l2;
  t = t < 0 ? 0 : t > 1 ? 1 : t;
  const qx = ax + dx * t, qz = az + dz * t;
  return [Math.hypot(px - qx, pz - qz), t];
}

function smoothArray(arr, radius, passes = 3) {
  let a = Float32Array.from(arr);
  const n = a.length;
  for (let p = 0; p < passes; p++) {
    const b = new Float32Array(n);
    let sum = 0, cnt = 0;
    for (let i = 0; i < Math.min(n, radius + 1); i++) { sum += a[i]; cnt++; }
    for (let i = 0; i < n; i++) {
      b[i] = sum / cnt;
      const add = i + radius + 1, rem = i - radius;
      if (add < n) { sum += a[add]; cnt++; }
      if (rem >= 0) { sum -= a[rem]; cnt--; }
    }
    a = b;
  }
  return a;
}

// Génère tout le monde. onProgress(ratio, étiquette) est facultatif ; `yieldFn` permet
// de rendre la main au navigateur entre deux étapes (écran de chargement fluide).
export async function generateWorld(onProgress = () => {}, yieldFn = async () => {}) {
  const { size, half, cell, res } = WORLD;
  const fn = createTerrainFunctions();
  const { baseHeight, lakeSdf, marshMask, n1, n2, n3 } = fn;
  const heights = new Float32Array(res * res);
  const lake = new Float32Array(res * res);

  // 1. Relief de base + lac + marais --------------------------------------
  for (let iz = 0; iz < res; iz++) {
    const z = -half + iz * cell;
    for (let ix = 0; ix < res; ix++) {
      const x = -half + ix * cell;
      let h = baseHeight(x, z);
      const m = marshMask(x, z);
      if (m > 0) h = lerp(h, 0.14 + n1.fbm(x * 0.05, z * 0.05, 3) * 0.8, m);
      const d = lakeSdf(x, z);
      lake[iz * res + ix] = d;
      if (d <= 0) h = Math.max(-11, d * 0.085) + n3.noise(x * 0.06, z * 0.06) * 0.25 * Math.min(1, -d / 12);
      else if (d < 75) {
        const p = d * 0.062 + n3.noise(x * 0.07, z * 0.07) * 0.22 * Math.min(1, d / 8);
        h = lerp(h, p, smoothstep(75, 18, d) * (1 - m * 0.6));
      }
      heights[iz * res + ix] = h;
    }
    if ((iz & 63) === 0) { onProgress(0.05 + 0.55 * (iz / res), 'Relief'); await yieldFn(); }
  }

  const idx = (x, z) => {
    const fx = (x + half) / cell, fz = (z + half) / cell;
    const ix = Math.max(0, Math.min(res - 2, Math.floor(fx))), iz = Math.max(0, Math.min(res - 2, Math.floor(fz)));
    return [ix, iz, saturate(fx - ix), saturate(fz - iz)];
  };
  const sample = (arr, x, z) => {
    const [ix, iz, tx, tz] = idx(x, z);
    const i = iz * res + ix;
    const a = arr[i], b = arr[i + 1], c = arr[i + res], d = arr[i + res + 1];
    return (a + (b - a) * tx) * (1 - tz) + (c + (d - c) * tx) * tz;
  };
  const natural = Float32Array.from(heights);

  // 2. Plates-formes : hauteur de référence -------------------------------
  const pads = PADS.map((p) => ({ ...p, y: Math.max(p.minHeight || 1.2, sample(heights, p.x, p.z)) }));
  const padDistance = (p, x, z) => {
    const c = Math.cos(-p.rot), s = Math.sin(-p.rot);
    const lx = (x - p.x) * c - (z - p.z) * s, lz = (x - p.x) * s + (z - p.z) * c;
    const ox = Math.abs(lx) - p.w / 2, oz = Math.abs(lz) - p.d / 2;
    return Math.max(ox, oz) <= 0 ? Math.max(ox, oz) : Math.hypot(Math.max(ox, 0), Math.max(oz, 0));
  };

  // 3. Routes : profil en long lissé, raccords aux carrefours ---------------
  const roadDist = new Float32Array(res * res).fill(1e9);
  const roadH = new Float32Array(res * res);
  const roadType = new Uint8Array(res * res); // index + 1 dans ROADS
  const roadLat = new Float32Array(res * res).fill(20); // écart latéral signé à l'axe
  const roadS = new Float32Array(res * res);            // abscisse le long de la route
  const roads = [];
  for (let ri = 0; ri < ROADS.length; ri++) {
    const def = ROADS[ri];
    const raw = samplePath(def.points, 2);
    const ys = smoothArray(raw.map(([x, z]) => Math.max(0.9, sample(heights, x, z))), def.type === 'trail' ? 3 : 12, 3);
    const pts = [];
    let s = 0;
    for (let i = 0; i < raw.length; i++) {
      if (i > 0) s += Math.hypot(raw[i][0] - raw[i - 1][0], raw[i][1] - raw[i - 1][1]);
      pts.push({ x: raw[i][0], z: raw[i][1], y: ys[i], s });
    }
    const length = s;
    // Raccord des extrémités : route déjà tracée ou plate-forme.
    const pin = (end) => {
      const p = end === 0 ? pts[0] : pts[pts.length - 1];
      let target = null;
      for (const pad of pads) if (padDistance(pad, p.x, p.z) < 1.5 && pad.id !== 'station') target = pad.y;
      if (target === null) {
        let best = 9;
        for (const r of roads) for (const q of r.pts) { const d = Math.hypot(q.x - p.x, q.z - p.z); if (d < best) { best = d; target = q.y; } }
      }
      if (target === null) return;
      const delta = target - p.y;
      for (const q of pts) { const ds = end === 0 ? q.s : length - q.s; q.y += delta * (1 - smoothstep(0, 46, ds)); }
    };
    if (def.type !== 'trail') { pin(0); pin(1); }
    for (let i = 0; i < pts.length; i++) {
      const a = pts[Math.max(0, i - 1)], b = pts[Math.min(pts.length - 1, i + 1)];
      const l = Math.hypot(b.x - a.x, b.z - a.z) || 1;
      pts[i].tx = (b.x - a.x) / l; pts[i].tz = (b.z - a.z) / l;
    }
    const road = { ...def, index: ri, pts, length };
    roads.push(road);
    // Projection sur la grille.
    const hw = def.width / 2, R = hw + def.shoulder + 1;
    for (let i = 0; i < pts.length - 1; i++) {
      const a = pts[i], b = pts[i + 1];
      const x0 = Math.floor((Math.min(a.x, b.x) - R + half) / cell), x1 = Math.ceil((Math.max(a.x, b.x) + R + half) / cell);
      const z0 = Math.floor((Math.min(a.z, b.z) - R + half) / cell), z1 = Math.ceil((Math.max(a.z, b.z) + R + half) / cell);
      for (let iz = Math.max(0, z0); iz <= Math.min(res - 1, z1); iz++) for (let ix = Math.max(0, x0); ix <= Math.min(res - 1, x1); ix++) {
        const [d, t] = segDist(-half + ix * cell, -half + iz * cell, a.x, a.z, b.x, b.z);
        const k = iz * res + ix;
        // Une route plus large déjà présente garde la priorité près de son axe.
        const dd = d - hw;
        if (dd < roadDist[k]) {
          roadDist[k] = dd; roadH[k] = a.y + (b.y - a.y) * t; roadType[k] = ri + 1;
          const px = -half + ix * cell, pz = -half + iz * cell;
          roadLat[k] = ((px - a.x) * (b.z - a.z) - (pz - a.z) * (b.x - a.x)) > 0 ? d : -d;
          roadS[k] = a.s + (b.s - a.s) * t;
        }
      }
    }
  }
  onProgress(0.66, 'Routes'); await yieldFn();
  for (let k = 0; k < res * res; k++) {
    if (!roadType[k]) continue;
    const def = ROADS[roadType[k] - 1];
    if (def.type === 'trail') continue; // un sentier suit le terrain
    const w = 1 - smoothstep(0.3, def.shoulder, roadDist[k]);
    if (w > 0 && lake[k] > 2) heights[k] = lerp(heights[k], roadH[k], w);
  }
  // Station : au niveau de la route voisine.
  for (const p of pads) if (p.id === 'station') {
    let best = 1e9;
    for (const q of roads[0].pts) { const d = Math.hypot(q.x - p.x, q.z - p.z); if (d < best) { best = d; p.y = q.y; } }
  }
  const padDist = new Float32Array(res * res).fill(1e9);
  const padId = new Uint8Array(res * res);
  pads.forEach((p, pi) => {
    const R = Math.hypot(p.w, p.d) / 2 + p.margin + 2;
    const x0 = Math.max(0, Math.floor((p.x - R + half) / cell)), x1 = Math.min(res - 1, Math.ceil((p.x + R + half) / cell));
    const z0 = Math.max(0, Math.floor((p.z - R + half) / cell)), z1 = Math.min(res - 1, Math.ceil((p.z + R + half) / cell));
    for (let iz = z0; iz <= z1; iz++) for (let ix = x0; ix <= x1; ix++) {
      const d = padDistance(p, -half + ix * cell, -half + iz * cell);
      const k = iz * res + ix;
      if (d < padDist[k]) { padDist[k] = d; padId[k] = pi + 1; }
      const w = 1 - smoothstep(0, p.margin, d);
      if (w > 0) heights[k] = lerp(heights[k], p.y, w);
    }
  });

  // 4. Rivière : niveau d'eau monotone depuis le lac, puis creusement -----
  const rraw = samplePath(RIVER.points, 2);
  const rT = smoothArray(rraw.map(([x, z]) => sample(natural, x, z)), 5, 2);
  const rn = rraw.length;
  const level = new Float32Array(rn);
  let mouth = rn - 1;
  while (mouth > 0 && lakeSdf(rraw[mouth][0], rraw[mouth][1]) < 1) mouth--;
  for (let i = mouth; i < rn; i++) level[i] = LAKE.level;
  for (let i = mouth - 1; i >= 0; i--) {
    const ds = Math.hypot(rraw[i][0] - rraw[i + 1][0], rraw[i][1] - rraw[i + 1][1]);
    level[i] = Math.max(level[i + 1] + 0.003 * ds, Math.min(rT[i] - 1.0, level[i + 1] + 0.4 * ds));
  }
  const riverPts = [];
  { let s = 0;
    for (let i = 0; i < rn; i++) {
      if (i > 0) s += Math.hypot(rraw[i][0] - rraw[i - 1][0], rraw[i][1] - rraw[i - 1][1]);
      const a = rraw[Math.max(0, i - 1)], b = rraw[Math.min(rn - 1, i + 1)];
      const l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
      const slope = i < rn - 1 ? (level[i] - level[i + 1]) / 2 : 0;
      const hw = RIVER.halfWidth * (0.85 + 0.3 * (0.5 + 0.5 * n2.noise(s * 0.02, 3.3))) * (1 - 0.3 * saturate(slope * 6));
      riverPts.push({ x: rraw[i][0], z: rraw[i][1], y: level[i], s, tx: (b[0] - a[0]) / l, tz: (b[1] - a[1]) / l, hw, slope, inLake: i >= mouth });
    } }
  const riverDist = new Float32Array(res * res).fill(1e9);
  const riverLevel = new Float32Array(res * res);
  const BANK = 13, OUTER = 44;
  for (let i = 0; i < rn - 1; i++) {
    const a = riverPts[i], b = riverPts[i + 1];
    const R = Math.max(a.hw, b.hw) + BANK + OUTER + 2;
    const x0 = Math.floor((Math.min(a.x, b.x) - R + half) / cell), x1 = Math.ceil((Math.max(a.x, b.x) + R + half) / cell);
    const z0 = Math.floor((Math.min(a.z, b.z) - R + half) / cell), z1 = Math.ceil((Math.max(a.z, b.z) + R + half) / cell);
    for (let iz = Math.max(0, z0); iz <= Math.min(res - 1, z1); iz++) for (let ix = Math.max(0, x0); ix <= Math.min(res - 1, x1); ix++) {
      const [d, t] = segDist(-half + ix * cell, -half + iz * cell, a.x, a.z, b.x, b.z);
      const hw = a.hw + (b.hw - a.hw) * t, dd = d - hw, k = iz * res + ix;
      if (dd < riverDist[k]) { riverDist[k] = dd; riverLevel[k] = a.y + (b.y - a.y) * t; }
    }
  }
  for (let k = 0; k < res * res; k++) {
    const dd = riverDist[k];
    if (dd > BANK + OUTER || lake[k] <= 0) continue;
    const L = riverLevel[k];
    // Là où la rivière domine le terrain voisin, la berge redescend en pente douce (pas de marche).
    if (dd > BANK) { heights[k] = Math.max(heights[k], L + 0.55 - (dd - BANK) * 0.42); continue; }
    if (dd <= 0) {
      const hwApprox = RIVER.halfWidth;
      const q = saturate(1 + dd / hwApprox); // 0 au centre, 1 au bord
      heights[k] = L - (0.22 + 0.85 * (1 - q * q));
    } else {
      const t = smoothstep(0, BANK, dd);
      const bank = L + 0.28 + dd * 0.07;
      heights[k] = lerp(bank, Math.max(heights[k], L + 0.55), t);
    }
  }
  onProgress(0.74, 'Rivière'); await yieldFn();

  // Ponts : là où une route carrossable franchit la rivière.
  const bridges = [];
  for (const road of roads) {
    if (road.type === 'trail') continue;
    let run = null;
    for (const q of road.pts) {
      const [ix, iz] = idx(q.x, q.z); const k = iz * res + ix;
      const over = riverDist[k] < 5.5 && lake[k] > 0;
      if (over) { if (!run) run = { a: q, b: q }; run.b = q; }
      else if (run) { bridges.push(run); run = null; }
    }
    if (run) bridges.push(run);
    for (const br of bridges) if (!br.done) {
      br.done = true;
      const mx = (br.a.x + br.b.x) / 2, mz = (br.a.z + br.b.z) / 2;
      const ang = Math.atan2(br.b.tz + br.a.tz, br.b.tx + br.a.tx);
      const span = Math.hypot(br.b.x - br.a.x, br.b.z - br.a.z) + 9;
      Object.assign(br, { x: mx, z: mz, y: Math.max(br.a.y, br.b.y), angle: ang, length: span, width: road.width + 1.6, road: road.id, water: sample(riverLevel, mx, mz) });
    }
  }

  // 5. Cartes de contrôle ----------------------------------------------------
  const control = new Uint8Array(CTRL_RES * CTRL_RES * 4); // R terre, G forêt, B humide, A gravier
  const biome = new Uint8Array(CTRL_RES * CTRL_RES * 4);   // R herbe (hauteur), G marais, B sans végétation, A lit de rivière/eau
  const tc = size / CTRL_RES;
  const forestAt = (x, z, h, slope, dLake, rd, rType, rvd, marsh) => {
    let f = 0.52 + n1.fbm(x * 0.004 + 50, z * 0.004 - 20, 4) * 1.35;
    f += smoothstep(250, -350, x) * 0.24 + smoothstep(300, -250, z) * 0.16;
    f -= smoothstep(520, 760, z) * 0.95;
    for (const c of CLEARINGS) { const d = Math.hypot(x - c.x, z - c.z) + n2.noise(x * 0.03, z * 0.03) * 9; f *= smoothstep(c.r * 0.82, c.r * 1.2, d); }
    f *= smoothstep(4, 24, dLake) * (1 - marsh * 0.88);
    if (rType) { const def = ROADS[rType - 1]; f *= smoothstep(def.type === 'trail' ? 0.4 : 2.2, def.type === 'trail' ? 2.5 : 8.5, rd); }
    f *= smoothstep(1.2, 7, rvd);
    f *= 1 - smoothstep(245, 335, h + n3.noise(x * 0.01, z * 0.01) * 30);
    f *= 1 - smoothstep(0.6, 0.95, slope);
    return saturate(f);
  };
  for (let j = 0; j < CTRL_RES; j++) {
    const z = -half + (j + 0.5) * tc;
    for (let i = 0; i < CTRL_RES; i++) {
      const x = -half + (i + 0.5) * tc;
      const [ix, iz] = idx(x, z); const k = iz * res + ix;
      const h = sample(heights, x, z);
      const slope = Math.hypot(sample(heights, x + 2, z) - sample(heights, x - 2, z), sample(heights, x, z + 2) - sample(heights, x, z - 2)) / 4;
      const dLake = sample(lake, x, z), rd = roadDist[k], rType = roadType[k], rvd = riverDist[k], marsh = marshMask(x, z);
      const def = rType ? ROADS[rType - 1] : null;
      let dirt = 0, gravel = 0, wet = 0, bare = 0;
      if (def) {
        const core = 1 - smoothstep(-0.25, 0.9, rd);
        if (def.type === 'dirt') { dirt = core; gravel = (1 - smoothstep(0.5, 2.2, rd)) * 0.25; }
        else if (def.type === 'trail') dirt = core * 0.85;
        else if (def.type === 'gravel') { gravel = core; dirt = (1 - smoothstep(0.4, 1.8, rd)) * 0.3; }
        else { bare = 1 - smoothstep(0.2, 0.8, rd); gravel = (1 - smoothstep(0.6, 2.6, rd)) * 0.9; dirt = (1 - smoothstep(1.5, 4.5, rd)) * 0.35; }
        if (def.type !== 'asphalt') bare = Math.max(bare, core);
      }
      const pid = padId[k];
      if (pid && padDist[k] < 0) {
        const pad = pads[pid - 1];
        if (pad.id === 'station' || pad.id === 'trailhead') { gravel = Math.max(gravel, 0.85); bare = 1; }
        if (pad.id === 'tower') dirt = Math.max(dirt, 0.5);
      }
      // Rivage, berges, marais.
      if (dLake > 0) { wet = Math.max(wet, (1 - smoothstep(0.5, 7, dLake)) * 0.9); gravel = Math.max(gravel, (1 - smoothstep(0, 5, dLake)) * (0.45 + 0.4 * n2.noise(x * 0.05, z * 0.05))); }
      else { gravel = Math.max(gravel, smoothstep(-40, -1, dLake) * 0.75); wet = 1; }
      if (rvd < 6) { wet = Math.max(wet, 1 - smoothstep(0.5, 5, rvd)); gravel = Math.max(gravel, 1 - smoothstep(-0.5, 2.2, rvd)); }
      wet = Math.max(wet, marsh * 0.9);
      const forest = forestAt(x, z, h, slope, dLake, rd, rType, rvd, marsh);
      // Hauteur d'herbe : prairies et clairières hautes, sous-bois ras.
      let grass = (0.35 + 0.5 * (1 - forest)) * (0.75 + 0.5 * n3.noise(x * 0.02, z * 0.02));
      grass += smoothstep(520, 760, z) * 0.3 + marsh * 0.35;
      grass *= (1 - bare) * (1 - smoothstep(0.5, 0.85, slope)) * (1 - smoothstep(280, 360, h)) * smoothstep(-0.2, 0.6, h) * (1 - Math.min(1, dirt * 1.3)) * (1 - Math.min(1, gravel * 1.1));
      if (rvd < 0.6) grass = 0;
      const o = (j * CTRL_RES + i) * 4;
      control[o] = saturate(dirt) * 255; control[o + 1] = forest * 255; control[o + 2] = saturate(wet) * 255; control[o + 3] = saturate(gravel) * 255;
      biome[o] = saturate(grass) * 255; biome[o + 1] = marsh * 255; biome[o + 2] = saturate(bare) * 255; biome[o + 3] = rvd < 0 ? 255 : rvd < 3 ? 120 : 0;
    }
    if ((j & 127) === 0) { onProgress(0.75 + 0.2 * (j / CTRL_RES), 'Biomes'); await yieldFn(); }
  }

  // 6. Relief lointain (horizon) ------------------------------------------
  const far = new Float32Array(FAR.res * FAR.res);
  const fstep = (FAR.half * 2) / (FAR.res - 1);
  for (let j = 0; j < FAR.res; j++) for (let i = 0; i < FAR.res; i++) {
    const x = -FAR.half + i * fstep, z = -FAR.half + j * fstep;
    let h = baseHeight(x, z);
    const inside = Math.max(Math.abs(x), Math.abs(z));
    if (inside < half - fstep) h -= 14; // sous la zone détaillée
    far[j * FAR.res + i] = h;
  }
  onProgress(1, 'Monde prêt');

  return { heights, natural, lake, control, biome, far, roads, river: { ...RIVER, pts: riverPts, length: riverPts[rn - 1].s, mouthIndex: mouth }, pads, bridges, roadDist, roadType, roadLat, roadS, riverDist, riverLevel, padDist, padId, fn };
}
