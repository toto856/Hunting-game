// Wild Horizons — rameaux composés.
// Les arbres Poly Haven (CC0) portent des milliers de minuscules brindilles : trop lourd en jeu,
// et clairsemé dès qu'on en retire. Ici, on recompose de vrais rameaux fournis à partir des
// brindilles photographiées de chaque espèce (planche d'origine <espèce>_foliage.webp) :
// quatre rameaux par planche de 2048 px, que build-trees.mjs pose ensuite sur les branches.
//
//   node build-boughs.mjs [espèce ...] [--preview dossier]
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import sharp from 'sharp';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const TEX = path.join(HERE, '..', 'assets', 'textures', 'trees');
const SIZE = 2048, CELL = 1024;

// Brindilles utiles de chaque planche d'origine : [x0, y0, x1, y1] en 1/512 de planche,
// pied en bas au centre (sauf indication « base » / « tip » dans le même repère).
const SHEETS = {
  fir: { style: 'feather', sprites: [[95, 22, 218, 162], [335, 22, 482, 192], [152, 203, 332, 402], [323, 233, 492, 428], [248, 128, 327, 207], [268, 45, 307, 122]], big: [2, 3, 1], small: [4, 5, 0],
    // Une brindille nue traverse le coin de la planche : on l'écarte.
    exclude: (x, y) => y > 495 - (x - 385) * 1.13 - 18 && x > 400 },
  fir_young: { from: 'fir', style: 'feather', tint: [1.0, 1.06, 0.9] },
  pine: { style: 'brush', sprites: [[14, 22, 112, 226], { box: [330, 176, 484, 268], base: [338, 243], tip: [478, 196] }], big: [0, 1], small: [0], minSaturation: 0.24 },
  broadleaf_a: { style: 'spray', sprites: [[8, 12, 78, 208], [84, 8, 176, 202], [184, 14, 252, 188], [264, 18, 336, 190], [354, 8, 422, 212], [8, 318, 96, 502], [108, 298, 188, 508], [214, 308, 292, 508]], big: [0, 1, 2, 3, 4, 5, 6, 7], small: [2, 3] },
  broadleaf_b: { from: 'broadleaf_a', style: 'spray', tint: [0.92, 1.0, 0.72], round: 0.72 },
};

function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

async function loadSprites(name) {
  const spec = SHEETS[name], srcName = spec.from || name, src = SHEETS[srcName];
  const file = path.join(TEX, `${srcName}_foliage.webp`);
  const { data, info } = await sharp(file).ensureAlpha().raw().toBuffer({ resolveWithObject: true });
  const S = info.width / 512;
  const out = [];
  for (const def of src.sprites) {
    const box = Array.isArray(def) ? def : def.box;
    const x0 = Math.round(box[0] * S), y0 = Math.round(box[1] * S), w = Math.round((box[2] - box[0]) * S), h = Math.round((box[3] - box[1]) * S);
    const px = new Float32Array(w * h * 4);
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const o = ((y0 + y) * info.width + x0 + x) * 4, d = (y * w + x) * 4;
      let a = data[o + 3] / 255;
      const r = data[o] / 255, g = data[o + 1] / 255, b = data[o + 2] / 255;
      a = a < 0.5 ? 0 : a;                       // bavures semi-transparentes de la planche d'origine
      if (src.exclude && src.exclude((x0 + x) / S, (y0 + y) / S)) a = 0;
      if (src.minSaturation) { const mx = Math.max(r, g, b), mn = Math.min(r, g, b); if (mx < 0.02 || (mx - mn) / mx < src.minSaturation || b > g) a = 0; } // éclats gris du reste de la planche
      px[d] = r * a; px[d + 1] = g * a; px[d + 2] = b * a; px[d + 3] = a; // prémultiplié
    }
    let base = [w / 2, h - 2], up = [0, -1], len = h;
    if (!Array.isArray(def)) {
      base = [(def.base[0] - box[0]) * S, (def.base[1] - box[1]) * S];
      const tx = (def.tip[0] - def.base[0]) * S, ty = (def.tip[1] - def.base[1]) * S; len = Math.hypot(tx, ty); up = [tx / len, ty / len];
    } else {
      // Pied : centre des pixels opaques de la rangée basse.
      let sx = 0, n = 0; for (let y = h - 1; y > h - 1 - Math.max(4, h * 0.04); y--) for (let x = 0; x < w; x++) if (px[(y * w + x) * 4 + 3] > 0.5) { sx += x; n++; }
      if (n) base[0] = sx / n;
    }
    out.push({ px, w, h, base, up, len, rot: Math.atan2(up[0], -up[1]) });
  }
  return { sprites: out, big: src.big, small: src.small };
}

// Dessine une brindille : pied en (bx, by), pointe vers « angle » (0 = haut, sens horaire), longueur en pixels.
function draw(dst, spr, bx, by, angle, length, tint = [1, 1, 1], squash = 1) {
  const scale = length / spr.len, a = angle - spr.rot, c = Math.cos(a), s = Math.sin(a);
  const R = Math.hypot(spr.w, spr.h) * scale * Math.max(1, 1 / squash) + 2;
  const x0 = Math.max(0, Math.floor(bx - R)), x1 = Math.min(CELL - 1, Math.ceil(bx + R)), y0 = Math.max(0, Math.floor(by - R)), y1 = Math.min(CELL - 1, Math.ceil(by + R));
  const step = Math.max(1, Math.round(0.5 / scale)); // sur-échantillonnage grossier quand la brindille est réduite
  for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
    const dx = x - bx, dy = y - by;
    const sx = ((dx * c + dy * s) / scale) / squash + spr.base[0], sy = (-dx * s + dy * c) / scale + spr.base[1];
    if (sx < -1 || sy < -1 || sx > spr.w || sy > spr.h) continue;
    let r = 0, g = 0, b = 0, al = 0, n = 0;
    for (let oy = 0; oy < step; oy++) for (let ox = 0; ox < step; ox++) {
      const fx = sx + (ox + 0.5) / step - 0.5 + (step > 1 ? (ox - step / 2) * 0.9 : 0), fy = sy + (oy + 0.5) / step - 0.5 + (step > 1 ? (oy - step / 2) * 0.9 : 0);
      const ix = Math.floor(fx), iy = Math.floor(fy), tx = fx - ix, ty = fy - iy;
      for (let k = 0; k < 4; k++) {
        const qx = ix + (k & 1), qy = iy + (k >> 1);
        if (qx < 0 || qy < 0 || qx >= spr.w || qy >= spr.h) continue;
        const w = ((k & 1) ? tx : 1 - tx) * ((k >> 1) ? ty : 1 - ty), o = (qy * spr.w + qx) * 4;
        r += spr.px[o] * w; g += spr.px[o + 1] * w; b += spr.px[o + 2] * w; al += spr.px[o + 3] * w;
      }
      n++;
    }
    if (al <= 0.001) continue;
    r /= n; g /= n; b /= n; al /= n;
    const d = (y * CELL + x) * 4, ia = 1 - al;
    dst[d] = r * tint[0] + dst[d] * ia; dst[d + 1] = g * tint[1] + dst[d + 1] * ia; dst[d + 2] = b * tint[2] + dst[d + 2] * ia; dst[d + 3] = al + dst[d + 3] * ia;
  }
}

function line(dst, x0, y0, x1, y1, w0, w1, col) {
  const n = Math.ceil(Math.hypot(x1 - x0, y1 - y0));
  for (let i = 0; i <= n; i++) {
    const t = i / n, cx = x0 + (x1 - x0) * t, cy = y0 + (y1 - y0) * t, w = (w0 + (w1 - w0) * t) / 2;
    for (let y = Math.floor(cy - w - 1); y <= cy + w + 1; y++) for (let x = Math.floor(cx - w - 1); x <= cx + w + 1; x++) {
      if (x < 0 || y < 0 || x >= CELL || y >= CELL) continue;
      const a = Math.max(0, Math.min(1, w + 0.5 - Math.hypot(x - cx, y - cy)));
      if (a <= 0) continue;
      const d = (y * CELL + x) * 4, k = 0.85 + 0.3 * Math.sin(i * 0.7);
      dst[d] = col[0] * k * a + dst[d] * (1 - a); dst[d + 1] = col[1] * k * a + dst[d + 1] * (1 - a); dst[d + 2] = col[2] * k * a + dst[d + 2] * (1 - a); dst[d + 3] = a + dst[d + 3] * (1 - a);
    }
  }
}

const D2R = Math.PI / 180;
const mul = (t, k) => [t[0] * k, t[1] * k, t[2] * k];

// Rameau de sapin : axe central et brindilles alternées, comme une plume.
function feather(dst, S, rnd, v, tint) {
  const bx = CELL / 2, by = CELL - 14, L = CELL - 40;
  const spread = [62, 50, 66, 74][v], taper = [0.72, 0.6, 0.66, 0.5][v], reach = [0.5, 0.42, 0.52, 0.56][v], N = [14, 15, 12, 10][v], lenK = [1, 1, 0.92, 0.72][v];
  const pick = (arr) => S.sprites[arr[Math.floor(rnd() * arr.length)]];
  const bend = (rnd() - 0.5) * 0.12;
  const at = (t) => [bx + Math.sin(t * 2.2) * bend * L, by - t * L * lenK];
  // Fond : brindilles sombres, pour l'épaisseur.
  for (let i = 0; i < 26; i++) { const t = 0.05 + rnd() * 0.85, p = at(t), side = rnd() < 0.5 ? -1 : 1; draw(dst, pick(S.big), p[0], p[1], side * (spread - 34 * t + (rnd() - 0.5) * 30) * D2R, L * (reach * (1 - taper * t) + 0.06) * (0.75 + rnd() * 0.45), mul(tint, 0.5 + rnd() * 0.14)); }
  line(dst, bx, by, at(0.9)[0], at(0.9)[1], 9, 2, [0.16, 0.115, 0.07]);
  for (let i = 0; i < N; i++) {
    const t = 0.05 + 0.88 * (i / (N - 1)), p = at(t);
    for (const side of [-1, 1]) {
      if (v === 2 && rnd() < 0.16) continue; // rameau irrégulier
      const ang = side * (spread - 30 * t + (rnd() - 0.5) * 16) * D2R, len = L * (reach * (1 - taper * t) + 0.07) * (0.88 + rnd() * 0.24);
      draw(dst, pick(S.big), p[0] + side * 3, p[1] + (rnd() - 0.5) * 10, ang, len, mul(tint, 0.84 + rnd() * 0.2));
    }
  }
  for (let i = 0; i < 12; i++) { const t = 0.1 + rnd() * 0.8, p = at(t); draw(dst, pick(S.small), p[0], p[1], (rnd() - 0.5) * 70 * D2R, L * 0.16 * (0.7 + rnd() * 0.6), mul(tint, 0.95 + rnd() * 0.15)); }
  const tp = at(0.9); draw(dst, pick(S.big), tp[0], tp[1], bend * 2, L * 0.17 * lenK, mul(tint, 1.05));
}

// Pin : bouquet d'aiguilles en brosse au bout de la branche.
function brush(dst, S, rnd, v, tint) {
  const bx = CELL / 2, by = CELL - 14, L = CELL - 40;
  const fan = [64, 48, 78, 58][v], M = [11, 9, 13, 8][v];
  const pick = (arr) => S.sprites[arr[Math.floor(rnd() * arr.length)]];
  const stemTop = by - L * 0.3;
  for (let pass = 0; pass < 2; pass++) {
    const n = pass === 0 ? M + 4 : M;
    for (let i = 0; i < n; i++) {
      const u = n === 1 ? 0 : (i / (n - 1)) * 2 - 1, ang = (u * fan + (rnd() - 0.5) * 14) * D2R;
      const start = 0.04 + rnd() * 0.3, len = L * (0.62 - 0.2 * Math.abs(u) + rnd() * 0.12) * (pass === 0 ? 1.05 : 0.95);
      const px = bx + Math.sin(ang) * L * start * 0.5, py = by - L * start;
      if (pass === 1) line(dst, bx, by - L * start * 0.4, px, py, 5, 3, [0.2, 0.15, 0.1]);
      draw(dst, pick(S.big), px, py, ang, len, mul(tint, pass === 0 ? 0.55 + rnd() * 0.12 : 0.88 + rnd() * 0.2));
    }
    if (pass === 0) line(dst, bx, by, bx, stemTop, 11, 5, [0.2, 0.15, 0.1]);
  }
}

// Feuillu : gerbe de tiges garnies de feuilles alternées.
function spray(dst, S, rnd, v, tint, round = 1) {
  const bx = CELL / 2, by = CELL - 14, L = CELL - 40;
  const stems = [5, 4, 6, 5][v], fan = [56, 40, 70, 62][v];
  const pick = () => S.sprites[S.big[Math.floor(rnd() * S.big.length)]];
  const leaf = (x, y, ang, len, k) => draw(dst, pick(), x, y, ang, len * round, mul(tint, k), 1 / Math.max(0.6, round));
  const paths = [];
  for (let s = 0; s < stems; s++) {
    const u = stems === 1 ? 0 : (s / (stems - 1)) * 2 - 1, a0 = (u * fan + (rnd() - 0.5) * 12) * D2R, len = L * (0.93 - 0.32 * Math.abs(u)) * (0.9 + rnd() * 0.12), curve = (rnd() - 0.5) * 0.5 - u * 0.25;
    paths.push({ a0, len, curve });
  }
  const pt = (p, t) => { const a = p.a0 + p.curve * t; return [bx + Math.sin(a) * p.len * t, by - Math.cos(a) * p.len * t, a]; };
  // Fond sombre, puis tiges, puis feuilles au premier plan.
  for (const p of paths) for (let i = 0; i < 9; i++) { const t = 0.2 + rnd() * 0.8, q = pt(p, t); leaf(q[0], q[1], q[2] + (rnd() - 0.5) * 2.4, L * (0.17 + rnd() * 0.07), 0.5 + rnd() * 0.15); }
  for (const p of paths) { let prev = pt(p, 0); for (let i = 1; i <= 12; i++) { const q = pt(p, i / 12); line(dst, prev[0], prev[1], q[0], q[1], 7 - i * 0.4, 6.6 - i * 0.4, [0.23, 0.17, 0.11]); prev = q; } }
  for (const p of paths) {
    const n = 9 + Math.floor(rnd() * 4);
    for (let i = 0; i < n; i++) {
      const t = 0.16 + 0.84 * (i / (n - 1)), q = pt(p, t), side = i % 2 ? 1 : -1;
      const ang = i === n - 1 ? q[2] : q[2] + side * (58 - 22 * t + (rnd() - 0.5) * 22) * D2R;
      leaf(q[0], q[1], ang, L * (0.2 - 0.06 * t) * (0.85 + rnd() * 0.35), 0.86 + rnd() * 0.24);
    }
  }
}

async function build(name, previewDir) {
  const spec = SHEETS[name];
  const S = await loadSprites(name);
  const tint = spec.tint || [1, 1, 1];
  const sheet = Buffer.alloc(SIZE * SIZE * 4);
  for (let v = 0; v < 4; v++) {
    const dst = new Float32Array(CELL * CELL * 4), rnd = rng(1000 + v * 77 + name.length * 13);
    if (spec.style === 'feather') feather(dst, S, rnd, v, tint);
    else if (spec.style === 'brush') brush(dst, S, rnd, v, tint);
    else spray(dst, S, rnd, v, tint, spec.round || 1);
    // Dé-prémultiplication ; la couleur est étendue sous les bords pour éviter les liserés.
    const ox = (v % 2) * CELL, oy = Math.floor(v / 2) * CELL;
    let sr = 0, sg = 0, sb = 0, sa = 0;
    for (let i = 0; i < CELL * CELL; i++) { sr += dst[i * 4]; sg += dst[i * 4 + 1]; sb += dst[i * 4 + 2]; sa += dst[i * 4 + 3]; }
    const avg = [sr / sa, sg / sa, sb / sa];
    for (let y = 0; y < CELL; y++) for (let x = 0; x < CELL; x++) {
      const i = (y * CELL + x) * 4, a = dst[i + 3], o = ((oy + y) * SIZE + ox + x) * 4;
      const edge = Math.min(x, y, CELL - 1 - x, CELL - 1 - y) < 3 ? 0 : 1; // marge transparente autour de chaque case
      for (let c = 0; c < 3; c++) sheet[o + c] = Math.round(255 * Math.min(1, a > 0.02 ? dst[i + c] / a : avg[c]));
      sheet[o + 3] = Math.round(255 * Math.min(1, a) * edge);
    }
  }
  const img = sharp(sheet, { raw: { width: SIZE, height: SIZE, channels: 4 } });
  const out = path.join(TEX, `${name}_boughs.webp`);
  await img.clone().webp({ quality: 86, alphaQuality: 90, effort: 5 }).toFile(out);
  console.log(`${name.padEnd(12)} → ${path.basename(out)} ${(fs.statSync(out).size / 1024).toFixed(0)} Ko`);
  if (previewDir) await img.clone().resize(1024, 1024).flatten({ background: '#6f8fb0' }).png().toFile(path.join(previewDir, `boughs_${name}.png`));
}

const args = process.argv.slice(2);
const pi = args.indexOf('--preview');
const previewDir = pi >= 0 ? args[pi + 1] : null;
const names = args.filter((a, i) => !a.startsWith('--') && i !== pi + 1);
for (const n of names.length ? names : Object.keys(SHEETS)) await build(n, previewDir);
