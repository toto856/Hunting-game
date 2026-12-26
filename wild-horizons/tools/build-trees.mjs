// Wild Horizons — préparation des arbres.
// Source : modèles CC0 Poly Haven (plusieurs millions de triangles chacun).
// Sortie : assets/models/trees/<espèce>.glb contenant, pour chaque variante,
// trois niveaux de détail jouables (lod0 proche, lod1 moyen, lod2 lointain).
//
// Méthode : le bois (tronc, branches) est simplifié par meshoptimizer ; le
// feuillage — une multitude de petites brindilles — est regroupé en rameaux :
// des cartes croisées posées sur les branches, habillées des rameaux composés
// par build-boughs.mjs (à lancer avant ou après, les deux sont indépendants).
//
//   node build-trees.mjs [espèce ...]
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { Document, NodeIO } from '@gltf-transform/core';
import { EXTMeshoptCompression, KHRMeshQuantization } from '@gltf-transform/extensions';
import { meshopt, quantize, prune } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const CACHE = process.env.WH_CACHE || path.join(HERE, '.cache');
const OUT = path.join(HERE, '..', 'assets', 'models', 'trees');

// Budgets en triangles du bois par niveau de détail ; le feuillage est fait de rameaux (cartes).
const LODS = [
  { name: 'lod0', wood: 5200, minBranch: 0.0 },
  { name: 'lod1', wood: 1300, minBranch: 0.35 },
  { name: 'lod2', wood: 220, minBranch: 1.6 },
];

// cards : nombre de rameaux par niveau de détail ; aspect : largeur minimale d'un rameau / sa longueur ;
// droop : affaissement de la pointe ; hang : la carte verticale pend sous la branche (conifères).
export const SPECIES = {
  fir_young: { src: 'fir_sapling_medium', foliage: /twigs?$/, budget: 0.75, cards: [170, 70, 26], aspect: 0.66, droop: 0.1, hang: 0.18 },
  fir: { src: 'fir_tree_01', foliage: /twig$/, budget: 1.25, cards: [400, 150, 52], aspect: 0.66, droop: 0.14, hang: 0.2 },
  pine: { src: 'pine_tree_01', foliage: /twig$/, budget: 1.25, cards: [260, 100, 38], aspect: 0.9, droop: 0.04, hang: 0.0 },
  broadleaf_a: { src: 'island_tree_01', foliage: /leaves$/, budget: 1.2, cards: [240, 90, 34], aspect: 0.85, droop: 0.06, hang: 0.0 },
  broadleaf_b: { src: 'tree_small_02', foliage: /leaves$/, budget: 1.0, cards: [210, 80, 30], aspect: 0.85, droop: 0.06, hang: 0.0 },
};

const CT = { 5120: Int8Array, 5121: Uint8Array, 5122: Int16Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array };
const NC = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 };

function mulberry(seed) {
  let a = seed >>> 0;
  return () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

function readAccessor(g, bin, i) {
  const a = g.accessors[i], bv = g.bufferViews[a.bufferView];
  const T = CT[a.componentType], n = NC[a.type];
  const off = (bv.byteOffset || 0) + (a.byteOffset || 0);
  const stride = bv.byteStride || T.BYTES_PER_ELEMENT * n;
  const out = new T(a.count * n);
  if (stride === T.BYTES_PER_ELEMENT * n) {
    const src = new T(bin.buffer, bin.byteOffset + off, a.count * n);
    out.set(src);
  } else {
    const dv = new DataView(bin.buffer, bin.byteOffset + off);
    for (let k = 0; k < a.count; k++) for (let c = 0; c < n; c++) {
      const o = k * stride + c * T.BYTES_PER_ELEMENT;
      out[k * n + c] = T === Float32Array ? dv.getFloat32(o, true) : T === Uint16Array ? dv.getUint16(o, true) : T === Uint32Array ? dv.getUint32(o, true) : dv.getUint8(o);
    }
  }
  return out;
}

// Îlots connexes par indices (union-find).
function islandsOf(idx, nv) {
  const parent = new Int32Array(nv);
  for (let i = 0; i < nv; i++) parent[i] = i;
  const find = (x) => { while (parent[x] !== x) { parent[x] = parent[parent[x]]; x = parent[x]; } return x; };
  for (let t = 0; t < idx.length; t += 3) {
    const a = find(idx[t]), b = find(idx[t + 1]);
    if (a !== b) parent[a] = b;
    const c = find(idx[t + 2]), b2 = find(b);
    if (c !== b2) parent[c] = b2;
  }
  const root = new Int32Array(nv);
  for (let i = 0; i < nv; i++) root[i] = find(i);
  return root;
}

function extractPrim(g, bin, p) {
  const pos = readAccessor(g, bin, p.attributes.POSITION);
  const nor = readAccessor(g, bin, p.attributes.NORMAL);
  let uv, noUv = false;
  if (p.attributes.TEXCOORD_0 !== undefined) uv = readAccessor(g, bin, p.attributes.TEXCOORD_0);
  else { // pas d'UV d'origine : projection cylindrique, texture d'écorce répétée
    noUv = true; uv = new Float32Array((pos.length / 3) * 2);
    for (let v = 0; v < pos.length / 3; v++) { uv[v * 2] = (Math.atan2(pos[v * 3 + 2], pos[v * 3]) / (Math.PI * 2) + 0.5) * 2; uv[v * 2 + 1] = pos[v * 3 + 1] * 0.5; }
  }
  let idx = readAccessor(g, bin, p.indices);
  if (!(idx instanceof Uint32Array)) idx = Uint32Array.from(idx);
  return { pos, nor, uv, idx, noUv };
}

// Compacte un sous-ensemble de triangles en un maillage indépendant.
function compact(prim, triKeep) {
  const { pos, nor, uv, idx } = prim;
  const remap = new Int32Array(pos.length / 3).fill(-1);
  let nv = 0, nt = 0;
  for (let t = 0; t < idx.length / 3; t++) if (triKeep[t]) { nt++; for (let k = 0; k < 3; k++) { const v = idx[t * 3 + k]; if (remap[v] < 0) remap[v] = nv++; } }
  const P = new Float32Array(nv * 3), N = new Float32Array(nv * 3), U = new Float32Array(nv * 2), I = new Uint32Array(nt * 3);
  for (let v = 0; v < remap.length; v++) { const r = remap[v]; if (r < 0) continue; P.set(pos.subarray(v * 3, v * 3 + 3), r * 3); N.set(nor.subarray(v * 3, v * 3 + 3), r * 3); U.set(uv.subarray(v * 2, v * 2 + 2), r * 2); }
  let w = 0;
  for (let t = 0; t < idx.length / 3; t++) if (triKeep[t]) for (let k = 0; k < 3; k++) I[w++] = remap[idx[t * 3 + k]];
  return { pos: P, nor: N, uv: U, idx: I };
}

function triArea(pos, a, b, c) {
  const ux = pos[b * 3] - pos[a * 3], uy = pos[b * 3 + 1] - pos[a * 3 + 1], uz = pos[b * 3 + 2] - pos[a * 3 + 2];
  const vx = pos[c * 3] - pos[a * 3], vy = pos[c * 3 + 1] - pos[a * 3 + 1], vz = pos[c * 3 + 2] - pos[a * 3 + 2];
  const x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx;
  return 0.5 * Math.hypot(x, y, z);
}

// Rayon de la couronne en fonction de la hauteur (pour normales "gonflées" et AO).
function canopyProfile(pos, bins = 24) {
  let ymin = Infinity, ymax = -Infinity;
  for (let i = 1; i < pos.length; i += 3) { ymin = Math.min(ymin, pos[i]); ymax = Math.max(ymax, pos[i]); }
  const R = new Float32Array(bins), cx = new Float32Array(bins), cz = new Float32Array(bins), n = new Float32Array(bins);
  for (let i = 0; i < pos.length; i += 3) { const b = Math.min(bins - 1, Math.floor(((pos[i + 1] - ymin) / (ymax - ymin + 1e-6)) * bins)); cx[b] += pos[i]; cz[b] += pos[i + 2]; n[b]++; }
  for (let b = 0; b < bins; b++) if (n[b]) { cx[b] /= n[b]; cz[b] /= n[b]; }
  const d = Array.from({ length: bins }, () => []);
  for (let i = 0; i < pos.length; i += 3 * 7) { const b = Math.min(bins - 1, Math.floor(((pos[i + 1] - ymin) / (ymax - ymin + 1e-6)) * bins)); d[b].push(Math.hypot(pos[i] - cx[b], pos[i + 2] - cz[b])); }
  for (let b = 0; b < bins; b++) { d[b].sort((a, c) => a - c); R[b] = d[b].length ? d[b][Math.floor(d[b].length * 0.92)] : 0.3; }
  return { ymin, ymax, bins, R, cx, cz };
}

// Valeurs et vecteurs propres d'une matrice symétrique 3×3 (Jacobi), triés par valeur décroissante.
function eigen3(m) {
  const a = [[m[0], m[1], m[2]], [m[1], m[3], m[4]], [m[2], m[4], m[5]]];
  const v = [[1, 0, 0], [0, 1, 0], [0, 0, 1]];
  for (let it = 0; it < 24; it++) {
    let p = 0, q = 1, big = Math.abs(a[0][1]);
    if (Math.abs(a[0][2]) > big) { big = Math.abs(a[0][2]); p = 0; q = 2; }
    if (Math.abs(a[1][2]) > big) { big = Math.abs(a[1][2]); p = 1; q = 2; }
    if (big < 1e-10) break;
    const th = 0.5 * Math.atan2(2 * a[p][q], a[q][q] - a[p][p]), c = Math.cos(th), sn = Math.sin(th);
    for (let k = 0; k < 3; k++) { const x = a[k][p], y = a[k][q]; a[k][p] = c * x - sn * y; a[k][q] = sn * x + c * y; }
    for (let k = 0; k < 3; k++) { const x = a[p][k], y = a[q][k]; a[p][k] = c * x - sn * y; a[q][k] = sn * x + c * y; }
    for (let k = 0; k < 3; k++) { const x = v[k][p], y = v[k][q]; v[k][p] = c * x - sn * y; v[k][q] = sn * x + c * y; }
  }
  const order = [0, 1, 2].sort((i, j) => a[j][j] - a[i][i]);
  return order.map((i) => ({ value: Math.max(0, a[i][i]), vec: [v[0][i], v[1][i], v[2][i]] }));
}

// Feuillage en rameaux : les milliers de brindilles d'origine sont regroupées en K paquets
// (k-moyennes) ; chaque paquet devient deux cartes croisées, orientées et dimensionnées d'après
// ses brindilles, et habillées d'un rameau composé (build-boughs.mjs). La silhouette et la
// structure de l'arbre photographié sont conservées, le feuillage reste dense à tous les niveaux.
function clusterCards(prim, K, seed, prof, spec, lodIndex) {
  const { pos, idx } = prim;
  const nv = pos.length / 3, nt = idx.length / 3;
  const root = islandsOf(idx, nv);
  const id = new Map(), area = [], cx = [], cy = [], cz = [];
  const triIsland = new Int32Array(nt);
  for (let t = 0; t < nt; t++) {
    const r = root[idx[t * 3]];
    let k = id.get(r);
    if (k === undefined) { k = area.length; id.set(r, k); area.push(0); cx.push(0); cy.push(0); cz.push(0); }
    triIsland[t] = k;
    const a = idx[t * 3], b = idx[t * 3 + 1], c = idx[t * 3 + 2], ar = triArea(pos, a, b, c) + 1e-9;
    area[k] += ar;
    cx[k] += ar * (pos[a * 3] + pos[b * 3] + pos[c * 3]) / 3; cy[k] += ar * (pos[a * 3 + 1] + pos[b * 3 + 1] + pos[c * 3 + 1]) / 3; cz[k] += ar * (pos[a * 3 + 2] + pos[b * 3 + 2] + pos[c * 3 + 2]) / 3;
  }
  const ni = area.length;
  for (let k = 0; k < ni; k++) { cx[k] /= area[k]; cy[k] /= area[k]; cz[k] /= area[k]; }
  K = Math.max(4, Math.min(K, Math.floor(ni / 2)));
  // Centres de départ : parcours spatial (Morton) échantillonné régulièrement.
  const rnd = mulberry(seed);
  const order = Array.from({ length: ni }, (_, k) => k);
  const key = new Float64Array(ni);
  for (let k = 0; k < ni; k++) {
    const gx = Math.floor(cx[k] / 0.5) + 512, gy = Math.floor(cy[k] / 0.5) + 512, gz = Math.floor(cz[k] / 0.5) + 512;
    let m = 0; for (let b = 0; b < 10; b++) m += (((gx >> b) & 1) * 2 ** (3 * b)) + (((gy >> b) & 1) * 2 ** (3 * b + 1)) + (((gz >> b) & 1) * 2 ** (3 * b + 2));
    key[k] = m + rnd() * 0.999;
  }
  order.sort((a, b) => key[a] - key[b]);
  const mx = new Float64Array(K), my = new Float64Array(K), mz = new Float64Array(K);
  for (let c = 0; c < K; c++) { const k = order[Math.min(ni - 1, Math.floor((c + 0.5) * ni / K))]; mx[c] = cx[k]; my[c] = cy[k]; mz[c] = cz[k]; }
  const assign = new Int32Array(ni);
  for (let it = 0; it < 7; it++) {
    for (let k = 0; k < ni; k++) {
      let best = 0, bd = Infinity;
      // La hauteur compte double : les rameaux d'un conifère s'étagent en couches.
      for (let c = 0; c < K; c++) { const dx = cx[k] - mx[c], dy = (cy[k] - my[c]) * 1.6, dz = cz[k] - mz[c], d = dx * dx + dy * dy + dz * dz; if (d < bd) { bd = d; best = c; } }
      assign[k] = best;
    }
    const sw = new Float64Array(K), sx = new Float64Array(K), sy = new Float64Array(K), sz = new Float64Array(K);
    for (let k = 0; k < ni; k++) { const c = assign[k], w = area[k]; sw[c] += w; sx[c] += cx[k] * w; sy[c] += cy[k] * w; sz[c] += cz[k] * w; }
    for (let c = 0; c < K; c++) if (sw[c] > 0) { mx[c] = sx[c] / sw[c]; my[c] = sy[c] / sw[c]; mz[c] = sz[c] / sw[c]; }
  }
  // Statistiques par paquet, à partir des sommets des triangles.
  const n = new Float64Array(K), sum = new Float64Array(K * 3), cov = new Float64Array(K * 6), ar = new Float64Array(K);
  for (let t = 0; t < nt; t++) {
    const c = assign[triIsland[t]];
    for (let j = 0; j < 3; j++) { const v = idx[t * 3 + j], x = pos[v * 3], y = pos[v * 3 + 1], z = pos[v * 3 + 2]; n[c]++; sum[c * 3] += x; sum[c * 3 + 1] += y; sum[c * 3 + 2] += z; cov[c * 6] += x * x; cov[c * 6 + 1] += x * y; cov[c * 6 + 2] += x * z; cov[c * 6 + 3] += y * y; cov[c * 6 + 4] += y * z; cov[c * 6 + 5] += z * z; }
  }
  for (let k = 0; k < ni; k++) ar[assign[k]] += area[k];
  let arMean = 0, used = 0; for (let c = 0; c < K; c++) if (n[c] > 0) { arMean += ar[c]; used++; }
  arMean /= Math.max(1, used);
  const P = [], N = [], U = [], I = [];
  const H = prof.ymax - prof.ymin + 1e-6;
  const quad = (base, e1, wAxis, nrm, L, W, cell, segs, droop, shift) => {
    const v0 = P.length / 3, u0 = (cell % 2) * 0.5 + 0.004, u1 = u0 + 0.492, vt = Math.floor(cell / 2) * 0.5 + 0.004, vb = vt + 0.492;
    for (let r = 0; r <= segs; r++) {
      const t = r / segs, d = droop * L * t * t;
      for (const side of [-0.5, 0.5]) {
        P.push(base[0] + e1[0] * L * t + wAxis[0] * (W * side + shift), base[1] + e1[1] * L * t + wAxis[1] * (W * side + shift) - d, base[2] + e1[2] * L * t + wAxis[2] * (W * side + shift));
        N.push(nrm[0], nrm[1], nrm[2]); U.push(side < 0 ? u0 : u1, vb + (vt - vb) * t);
      }
    }
    for (let r = 0; r < segs; r++) { const a = v0 + r * 2; I.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
  };
  let made = 0;
  for (let c = 0; c < K; c++) {
    if (n[c] < 9 || ar[c] < arMean * 0.12) continue;
    const m = [sum[c * 3] / n[c], sum[c * 3 + 1] / n[c], sum[c * 3 + 2] / n[c]];
    const C = [cov[c * 6] / n[c] - m[0] * m[0], cov[c * 6 + 1] / n[c] - m[0] * m[1], cov[c * 6 + 2] / n[c] - m[0] * m[2], cov[c * 6 + 3] / n[c] - m[1] * m[1], cov[c * 6 + 4] / n[c] - m[1] * m[2], cov[c * 6 + 5] / n[c] - m[2] * m[2]];
    const E = eigen3(C);
    let e1 = E[0].vec.slice(), e2 = E[1].vec.slice(), e3 = E[2].vec.slice();
    // e1 pointe vers l'extérieur de l'arbre (ou vers le haut, à la cime).
    const b = Math.max(0, Math.min(prof.bins - 1, Math.floor(((m[1] - prof.ymin) / H) * prof.bins)));
    const rx = m[0] - prof.cx[b], rz = m[2] - prof.cz[b], rr = Math.hypot(rx, rz);
    const out = rr > 0.25 ? e1[0] * rx + e1[2] * rz : e1[1];
    if (out < 0) e1 = e1.map((x) => -x);
    if (e3[1] < 0) e3 = e3.map((x) => -x);
    e2 = [e3[1] * e1[2] - e3[2] * e1[1], e3[2] * e1[0] - e3[0] * e1[2], e3[0] * e1[1] - e3[1] * e1[0]];
    const s1 = Math.sqrt(E[0].value), s2 = Math.sqrt(E[1].value), s3 = Math.sqrt(E[2].value);
    const grow = lodIndex === 0 ? 1.12 : lodIndex === 1 ? 1.2 : 1.3;
    const L = Math.max(0.35, 3.7 * s1 * grow), W = Math.max(3.6 * s2 * grow, L * spec.aspect), T = Math.max(3.4 * s3 * grow, W * 0.5);
    const base = [m[0] - e1[0] * L * 0.5, m[1] - e1[1] * L * 0.5 + spec.droop * L * 0.3, m[2] - e1[2] * L * 0.5];
    const cell = Math.floor(rnd() * 4), cell2 = (cell + 1 + Math.floor(rnd() * 3)) % 4;
    quad(base, e1, e2, e3, L, W, cell, lodIndex === 0 ? 2 : 1, spec.droop, 0);
    // Carte croisée : donne de l'épaisseur vue par la tranche.
    const up = Math.abs(e3[1]) > 0.5 ? e3 : [0, 1, 0];
    quad(base, e1, up, e2, L, Math.max(T, W * 0.6), cell2, 1, spec.droop, -spec.hang * W);
    made++;
  }
  const res = { pos: Float32Array.from(P), nor: Float32Array.from(N), uv: Float32Array.from(U), idx: Uint32Array.from(I) };
  res.stats = { islands: ni, clusters: K, cards: made };
  return res;
}

function simplifyWood(prim, targetTris, minBranch) {
  let p = prim;
  if (minBranch > 0) {
    const nv = p.pos.length / 3, nt = p.idx.length / 3;
    const root = islandsOf(p.idx, nv);
    const mn = new Map(), mx = new Map();
    for (let v = 0; v < nv; v++) {
      const r = root[v];
      let a = mn.get(r), b = mx.get(r);
      if (!a) { a = [Infinity, Infinity, Infinity]; b = [-Infinity, -Infinity, -Infinity]; mn.set(r, a); mx.set(r, b); }
      for (let c = 0; c < 3; c++) { a[c] = Math.min(a[c], p.pos[v * 3 + c]); b[c] = Math.max(b[c], p.pos[v * 3 + c]); }
    }
    const triKeep = new Uint8Array(nt);
    let any = 0, best = -1, bestD = 0;
    for (const [r, a] of mn) { const b = mx.get(r); const d = Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]); if (d > bestD) { bestD = d; best = r; } }
    for (let t = 0; t < nt; t++) { const r = root[p.idx[t * 3]]; const a = mn.get(r), b = mx.get(r); const d = Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]); if (d >= minBranch || r === best) { triKeep[t] = 1; any++; } }
    if (any) p = compact(p, triKeep);
  }
  if (p.idx.length / 3 > targetTris) {
    const [idx] = MeshoptSimplifier.simplify(p.idx, p.pos, 3, Math.max(36, targetTris * 3), 0.05, []);
    const keep = new Uint8Array(idx.length / 3).fill(1);
    p = compact({ ...p, idx }, keep);
    if (p.idx.length / 3 > targetTris * 1.6) {
      const [idx2] = MeshoptSimplifier.simplifySloppy ? MeshoptSimplifier.simplifySloppy(p.idx, p.pos, 3, null, Math.max(36, targetTris * 3), 0.2) : [p.idx];
      if (idx2.length >= 36) p = compact({ ...p, idx: idx2 }, new Uint8Array(idx2.length / 3).fill(1));
    }
  }
  return p;
}

function addPrim(doc, buffer, mesh, material, p, extra = {}) {
  const prim = doc.createPrimitive().setMaterial(material)
    .setAttribute('POSITION', doc.createAccessor().setType('VEC3').setArray(p.pos).setBuffer(buffer))
    .setAttribute('NORMAL', doc.createAccessor().setType('VEC3').setArray(p.nor).setBuffer(buffer))
    .setAttribute('TEXCOORD_0', doc.createAccessor().setType('VEC2').setArray(p.uv).setBuffer(buffer))
    .setIndices(doc.createAccessor().setType('SCALAR').setArray(p.idx).setBuffer(buffer));
  if (extra.color) prim.setAttribute('COLOR_0', doc.createAccessor().setType('VEC4').setNormalized(true).setArray(extra.color).setBuffer(buffer));
  mesh.addPrimitive(prim);
}

async function buildSpecies(name) {
  const spec = SPECIES[name];
  const gltfPath = path.join(CACHE, spec.src + '.gltf'), binPath = path.join(CACHE, spec.src + '.bin');
  console.log(`\n== ${name} (${spec.src})`);
  const g = JSON.parse(fs.readFileSync(gltfPath, 'utf8'));
  const bin = fs.readFileSync(binPath);
  const doc = new Document();
  const buffer = doc.createBuffer();
  const scene = doc.createScene(name);
  const mats = new Map();
  const matOf = (n) => { if (!mats.has(n)) mats.set(n, doc.createMaterial(n)); return mats.get(n); };
  const meta = { species: name, source: `polyhaven:${spec.src}`, license: 'CC0', variants: [] };
  let vi = 0;
  for (const node of g.nodes) {
    if (node.mesh === undefined) continue;
    const me = g.meshes[node.mesh];
    const vname = 'v' + (vi++);
    const prims = me.primitives.map((p) => ({ mat: g.materials[p.material].name.replace(spec.src + '_', ''), data: extractPrim(g, bin, p) }));
    // Profil de couronne à partir du feuillage.
    const fol = prims.filter((p) => spec.foliage.test(p.mat));
    const prof = canopyProfile(fol[0].data.pos);
    const height = prof.ymax;
    let radius = 0; for (const r of prof.R) radius = Math.max(radius, r);
    const vinfo = { name: vname, height: +height.toFixed(2), radius: +radius.toFixed(2), lods: {} };
    LODS.forEach((lod, li) => {
      const mesh = doc.createMesh(`${vname}_${lod.name}`);
      let tris = 0;
      for (const p of prims) {
        const isFol = spec.foliage.test(p.mat);
        if (isFol) {
          const out = clusterCards(p.data, spec.cards[li], 1234 + vi * 17 + li, prof, spec, li);
          // Normales gonflées + occlusion approchée en couleur de sommet.
          const nvv = out.pos.length / 3;
          const col = new Uint8Array(nvv * 4);
          for (let v = 0; v < nvv; v++) {
            const y = out.pos[v * 3 + 1];
            const b = Math.max(0, Math.min(prof.bins - 1, Math.floor(((y - prof.ymin) / (prof.ymax - prof.ymin + 1e-6)) * prof.bins)));
            const dx = out.pos[v * 3] - prof.cx[b], dz = out.pos[v * 3 + 2] - prof.cz[b];
            const r = Math.hypot(dx, dz), R = Math.max(0.15, prof.R[b]);
            const rel = Math.min(1, r / R);
            const k = 0.62; // part de normale sphérique
            let nx = out.nor[v * 3] * (1 - k) + (dx / (r + 1e-5)) * k * 0.85;
            let ny = out.nor[v * 3 + 1] * (1 - k) + 0.45 * k;
            let nz = out.nor[v * 3 + 2] * (1 - k) + (dz / (r + 1e-5)) * k * 0.85;
            const l = Math.hypot(nx, ny, nz) || 1; out.nor[v * 3] = nx / l; out.nor[v * 3 + 1] = ny / l; out.nor[v * 3 + 2] = nz / l;
            const hrel = (y - prof.ymin) / (prof.ymax - prof.ymin + 1e-6);
            const ao = Math.min(1, 0.38 + 0.62 * Math.pow(rel, 1.3)) * (0.78 + 0.22 * hrel);
            col[v * 4] = col[v * 4 + 1] = col[v * 4 + 2] = Math.round(ao * 255); col[v * 4 + 3] = 255;
          }
          addPrim(doc, buffer, mesh, matOf('foliage'), out, { color: col });
          tris += out.idx.length / 3;
          console.log(`   ${vname} ${lod.name} feuillage: ${p.data.idx.length / 3} → ${out.idx.length / 3} tris`, out.stats);
        } else {
          const share = p.data.idx.length / 3;
          const totalWood = prims.filter((q) => !spec.foliage.test(q.mat)).reduce((a, q) => a + q.data.idx.length / 3, 0);
          const out = simplifyWood(p.data, Math.max(24, Math.round(lod.wood * spec.budget * share / totalWood)), /trunk/.test(p.mat) ? 0 : lod.minBranch);
          if (out.idx.length < 9) continue;
          const mname = /dead/.test(p.mat) || p.data.noUv ? 'bark' : /trunk|^island|^tree_small/.test(p.mat) || p.mat === spec.src ? 'trunk_' + vname : /bark|branch/.test(p.mat) ? 'bark' : p.mat;
          const nvv = out.pos.length / 3; const col = new Uint8Array(nvv * 4).fill(255);
          addPrim(doc, buffer, mesh, matOf(mname), out, { color: col });
          tris += out.idx.length / 3;
        }
      }
      const n = doc.createNode(`${vname}_${lod.name}`).setMesh(mesh);
      scene.addChild(n);
      vinfo.lods[lod.name] = tris;
    });
    console.log(`   ${vname}: h=${vinfo.height}m r=${vinfo.radius}m`, vinfo.lods);
    meta.variants.push(vinfo);
  }
  doc.getRoot().getAsset().copyright = 'Poly Haven (CC0) — optimisé pour Wild Horizons';
  await MeshoptEncoder.ready; await MeshoptSimplifier.ready;
  doc.createExtension(EXTMeshoptCompression).setRequired(true);
  doc.createExtension(KHRMeshQuantization).setRequired(true);
  await doc.transform(prune({ keepAttributes: true }), quantize({ pattern: /^(POSITION|NORMAL|COLOR)(_\d+)?$/, quantizePosition: 14, quantizeNormal: 8, quantizeColor: 8 }), meshopt({ encoder: MeshoptEncoder, level: 'medium' }));
  const io = new NodeIO().registerExtensions([EXTMeshoptCompression, KHRMeshQuantization]).registerDependencies({ 'meshopt.encoder': MeshoptEncoder });
  fs.mkdirSync(OUT, { recursive: true });
  const glb = await io.writeBinary(doc);
  fs.writeFileSync(path.join(OUT, name + '.glb'), glb);
  fs.writeFileSync(path.join(OUT, name + '.json'), JSON.stringify(meta, null, 1));
  console.log(`   → ${name}.glb ${(glb.length / 1024).toFixed(0)} Ko`);
}

await MeshoptSimplifier.ready;
const list = process.argv.slice(2).length ? process.argv.slice(2) : Object.keys(SPECIES);
for (const s of list) await buildSpecies(s);
