// Monde : données de terrain générées + requêtes (altitude, eau, surface, collisions, plates-formes).
import * as THREE from 'three';
import { WORLD, PLACES, CLEARINGS, LAKE, regionAt } from './WorldMap.js';
import { generateWorld, CTRL_RES, FAR } from './WorldGen.js';
import { clamp, saturate } from '../Core/MathUtil.js';

const CELL = 16; // maille de la grille spatiale des collisions

export class World {
  constructor() {
    this.def = WORLD; this.places = PLACES; this.clearings = CLEARINGS; this.lake = LAKE;
    this.size = WORLD.size; this.half = WORLD.half; this.cell = WORLD.cell; this.res = WORLD.res;
    this.waterLevel = WORLD.waterLevel;
    this.bounds = 985;          // limite jouable (carré)
    this._hash = new Map();     // collisions statiques
    this._platHash = new Map(); // surfaces de marche (planchers, ponts, pontons)
    this.colliders = []; this.platforms = [];
    this.pois = [];             // points d'intérêt affichés sur la carte
    this._qid = 0;
  }

  async init(game) {
    const tick = () => new Promise((r) => setTimeout(r, 0));
    const d = await generateWorld((ratio, label) => game.events.emit('load:progress', { stage: 'Génération du monde', label, ratio }), tick);
    Object.assign(this, { heights: d.heights, lakeSdf: d.lake, control: d.control, biome: d.biome, far: d.far, roads: d.roads, river: d.river,
      pads: d.pads, bridges: d.bridges, roadDist: d.roadDist, roadType: d.roadType, roadLat: d.roadLat, roadS: d.roadS, riverDist: d.riverDist, riverLevel: d.riverLevel, padDist: d.padDist, padId: d.padId, fn: d.fn });
    this.padById = Object.fromEntries(this.pads.map((p) => [p.id, p]));
    this._buildTextures(game);
    for (const [id, p] of Object.entries(PLACES)) this.pois.push({ id, name: p.name, x: p.x, z: p.z, kind: 'place' });
  }

  // ---- Textures de données pour les shaders ------------------------------
  _buildTextures(game) {
    const res = this.res, n = res * res;
    const mk = (data, w, h, format, type, filter = THREE.LinearFilter) => {
      const t = new THREE.DataTexture(data, w, h, format, type);
      t.magFilter = filter; t.minFilter = filter; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.needsUpdate = true; return t;
    };
    // Altitude exacte (R32F, lecture manuelle) + version filtrable (demi-flottant).
    this.heightTex = mk(this.heights, res, res, THREE.RedFormat, THREE.FloatType, THREE.NearestFilter);
    // Normales + rivière : RG = normale xz, B = distance signée à la rivière, A = niveau d'eau de la rivière.
    const aux = new Float32Array(n * 4);
    const h = this.heights;
    for (let iz = 0; iz < res; iz++) for (let ix = 0; ix < res; ix++) {
      const k = iz * res + ix;
      const l = h[iz * res + Math.max(0, ix - 1)], r = h[iz * res + Math.min(res - 1, ix + 1)];
      const u = h[Math.max(0, iz - 1) * res + ix], dn = h[Math.min(res - 1, iz + 1) * res + ix];
      const nx = (l - r) / (2 * this.cell), nz = (u - dn) / (2 * this.cell);
      const inv = 1 / Math.hypot(nx, 1, nz);
      aux[k * 4] = nx * inv; aux[k * 4 + 1] = nz * inv;
      aux[k * 4 + 2] = clamp(this.riverDist[k], -8, 24);
      aux[k * 4 + 3] = this.riverLevel[k];
    }
    this.auxTex = mk(aux, res, res, THREE.RGBAFormat, THREE.FloatType, THREE.NearestFilter);
    const half16 = new Uint16Array(n * 4);
    const toHalf = THREE.DataUtils.toHalfFloat;
    // Version filtrable : R altitude, G distance au lac, B écart latéral signé à l'axe d'une route goudronnée, A demi-largeur de cette route.
    const nrm8 = new Uint8Array(n * 4);
    for (let k = 0; k < n; k++) {
      half16[k * 4] = toHalf(h[k]);
      half16[k * 4 + 1] = toHalf(clamp(this.lakeSdf[k], -200, 200));
      const rt = this.roadType[k]; const road = rt ? this.roads[rt - 1] : null;
      const asphalt = road && road.type === 'asphalt';
      half16[k * 4 + 2] = toHalf(asphalt ? clamp(this.roadLat[k], -20, 20) : 20);
      half16[k * 4 + 3] = toHalf(asphalt ? road.width / 2 : 0);
      // Normale (RG) + phase des pointillés de la ligne centrale (BA = cos, sin ; période 12 m).
      const ph = asphalt && road.width > 6.5 ? this.roadS[k] * (Math.PI * 2 / 12) : 0;
      nrm8[k * 4] = (aux[k * 4] * 0.5 + 0.5) * 255; nrm8[k * 4 + 1] = (aux[k * 4 + 1] * 0.5 + 0.5) * 255;
      nrm8[k * 4 + 2] = asphalt && road.width > 6.5 ? (Math.cos(ph) * 0.5 + 0.5) * 255 : 0; nrm8[k * 4 + 3] = (Math.sin(ph) * 0.5 + 0.5) * 255;
    }
    this.fieldTex = mk(half16, res, res, THREE.RGBAFormat, THREE.HalfFloatType);
    this.normalTex = mk(nrm8, res, res, THREE.RGBAFormat, THREE.UnsignedByteType);
    this.controlTex = mk(this.control, CTRL_RES, CTRL_RES, THREE.RGBAFormat, THREE.UnsignedByteType);
    this.biomeTex = mk(this.biome, CTRL_RES, CTRL_RES, THREE.RGBAFormat, THREE.UnsignedByteType);
    this.ctrlRes = CTRL_RES;
  }

  // ---- Altitude ---------------------------------------------------------------
  _bil(arr, x, z) {
    const res = this.res, fx = clamp((x + this.half) / this.cell, 0, res - 1.001), fz = clamp((z + this.half) / this.cell, 0, res - 1.001);
    const ix = fx | 0, iz = fz | 0, tx = fx - ix, tz = fz - iz, i = iz * res + ix;
    const a = arr[i], b = arr[i + 1], c = arr[i + res], d = arr[i + res + 1];
    return (a + (b - a) * tx) * (1 - tz) + (c + (d - c) * tx) * tz;
  }
  _near(arr, x, z) {
    const res = this.res, ix = clamp(Math.round((x + this.half) / this.cell), 0, res - 1), iz = clamp(Math.round((z + this.half) / this.cell), 0, res - 1);
    return arr[iz * res + ix];
  }
  inside(x, z) { return Math.abs(x) < this.half - 2 && Math.abs(z) < this.half - 2; }

  // Altitude du terrain (sans les constructions).
  heightAt(x, z) {
    if (!this.inside(x, z)) return this.farHeightAt(x, z);
    return this._bil(this.heights, x, z);
  }
  farHeightAt(x, z) {
    const n = FAR.res, step = (FAR.half * 2) / (n - 1);
    const fx = clamp((x + FAR.half) / step, 0, n - 1.001), fz = clamp((z + FAR.half) / step, 0, n - 1.001);
    const ix = fx | 0, iz = fz | 0, tx = fx - ix, tz = fz - iz, i = iz * n + ix, f = this.far;
    let hh = (f[i] + (f[i + 1] - f[i]) * tx) * (1 - tz) + (f[i + n] + (f[i + n + 1] - f[i + n]) * tx) * tz;
    return hh;
  }
  normalAt(x, z, out = new THREE.Vector3()) {
    const e = 1.0;
    const nx = this.heightAt(x - e, z) - this.heightAt(x + e, z), nz = this.heightAt(x, z - e) - this.heightAt(x, z + e);
    return out.set(nx, 2 * e, nz).normalize();
  }
  slopeAt(x, z) { const e = 1.5; return Math.hypot(this.heightAt(x + e, z) - this.heightAt(x - e, z), this.heightAt(x, z + e) - this.heightAt(x, z - e)) / (2 * e); }

  // ---- Eau -------------------------------------------------------------------
  // Niveau de la surface de l'eau en (x, z), ou -Infinity s'il n'y a pas d'eau.
  waterAt(x, z) {
    if (!this.inside(x, z)) return -Infinity;
    const h = this._bil(this.heights, x, z);
    if (h < this.waterLevel && this._bil(this.lakeSdf, x, z) < 6) return this.waterLevel;
    if (h < this.waterLevel) return this.waterLevel; // mares du marais
    const rd = this._bil(this.riverDist, x, z);
    if (rd < 0.6) { const l = this._near(this.riverLevel, x, z); if (h < l) return l; }
    return -Infinity;
  }
  waterDepthAt(x, z) { const w = this.waterAt(x, z); return w === -Infinity ? 0 : Math.max(0, w - this._bil(this.heights, x, z)); }
  isLake(x, z) { return this.inside(x, z) && this._bil(this.lakeSdf, x, z) < 0; }
  lakeDistance(x, z) { return this._bil(this.lakeSdf, x, z); }
  riverDistance(x, z) { return this.inside(x, z) ? this._bil(this.riverDist, x, z) : 1e9; }

  // ---- Biome / surface ------------------------------------------------------
  _ctrl(arr, x, z, c) {
    const i = clamp(((x + this.half) / this.size * CTRL_RES) | 0, 0, CTRL_RES - 1), j = clamp(((z + this.half) / this.size * CTRL_RES) | 0, 0, CTRL_RES - 1);
    return arr[(j * CTRL_RES + i) * 4 + c] / 255;
  }
  forestAt(x, z) { return this.inside(x, z) ? this._ctrl(this.control, x, z, 1) : 0.6; }
  grassAt(x, z) { return this.inside(x, z) ? this._ctrl(this.biome, x, z, 0) : 0.3; }
  biomeAt(x, z) {
    if (!this.inside(x, z)) return { forest: 0.6, grass: 0.3, marsh: 0, wet: 0, bare: 0, dirt: 0, gravel: 0 };
    return { dirt: this._ctrl(this.control, x, z, 0), forest: this._ctrl(this.control, x, z, 1), wet: this._ctrl(this.control, x, z, 2), gravel: this._ctrl(this.control, x, z, 3),
      grass: this._ctrl(this.biome, x, z, 0), marsh: this._ctrl(this.biome, x, z, 1), bare: this._ctrl(this.biome, x, z, 2) };
  }
  // Route la plus proche : { road, dist (au bord, négatif = sur la chaussée) } ou null.
  roadAt(x, z) {
    if (!this.inside(x, z)) return null;
    const t = this._near(this.roadType, x, z); if (!t) return null;
    return { road: this.roads[t - 1], dist: this._bil(this.roadDist, x, z) };
  }
  // Nature du sol sous un point (bruits de pas, adhérence, traces).
  surfaceAt(x, z, y) {
    const g = this.groundAt(x, z, y === undefined ? 1e9 : y);
    if (g.platform) return g.platform.surface || 'wood';
    if (!this.inside(x, z)) return 'grass';
    const w = this.waterAt(x, z);
    if (w > g.y + 0.05) return 'water';
    const r = this.roadAt(x, z);
    if (r && r.dist < 0.1) return r.road.type === 'asphalt' ? 'asphalt' : r.road.type === 'gravel' ? 'gravel' : 'dirt';
    const b = this.biomeAt(x, z);
    if (b.gravel > 0.55) return 'gravel';
    if (b.marsh > 0.4 || b.wet > 0.75) return 'mud';
    if (b.dirt > 0.5) return 'dirt';
    if (g.y > 330 + 10) return 'snow';
    if (this.slopeAt(x, z) > 0.85) return 'rock';
    if (b.forest > 0.45) return 'forest';
    return 'grass';
  }
  regionAt(x, z) { return regionAt(x, z); }

  // ---- Plates-formes (planchers, pont, ponton, escaliers) --------------------
  // def : { x, z, w, d, rot, y, y2?, axis?, surface, thickness } — rectangle orienté ;
  // si y2 est fourni, la surface est une rampe de y (bord -axis) à y2 (bord +axis), axis = 'x' ou 'z'.
  addPlatform(def) {
    const p = { rot: 0, thickness: 0.4, surface: 'wood', ...def };
    p.cos = Math.cos(-p.rot); p.sin = Math.sin(-p.rot);
    this.platforms.push(p);
    this._insert(this._platHash, p, Math.hypot(p.w, p.d) / 2);
    return p;
  }
  removePlatform(p) { const i = this.platforms.indexOf(p); if (i >= 0) this.platforms.splice(i, 1); this._remove(this._platHash, p); }
  _platY(p, x, z) {
    const lx = (x - p.x) * p.cos - (z - p.z) * p.sin, lz = (x - p.x) * p.sin + (z - p.z) * p.cos;
    if (Math.abs(lx) > p.w / 2 || Math.abs(lz) > p.d / 2) return null;
    if (p.y2 === undefined) return p.y;
    const t = p.axis === 'x' ? lx / p.w + 0.5 : lz / p.d + 0.5;
    return p.y + (p.y2 - p.y) * t;
  }
  // Sol sous un point : la surface la plus haute ne dépassant pas « y + marche ».
  groundAt(x, z, y = 1e9, step = 0.55) {
    let best = this.heightAt(x, z), plat = null;
    const cell = this._platHash.get(this._key(x, z));
    if (cell) for (const p of cell) {
      const py = this._platY(p, x, z);
      if (py !== null && py <= y + step && py > best) { best = py; plat = p; }
    }
    return { y: best, platform: plat };
  }
  // Plafond au-dessus d'un point (dessous d'une plate-forme), ou +Infinity.
  ceilingAt(x, z, y) {
    let best = Infinity;
    const cell = this._platHash.get(this._key(x, z));
    if (cell) for (const p of cell) { const py = this._platY(p, x, z); if (py !== null && py - p.thickness > y && py - p.thickness < best) best = py - p.thickness; }
    return best;
  }

  // ---- Collisions statiques -------------------------------------------------
  _key(x, z) { return (Math.floor(x / CELL) + 512) * 4096 + (Math.floor(z / CELL) + 512); }
  _insert(hash, o, radius) {
    o._cells = [];
    for (let cx = Math.floor((o.x - radius) / CELL); cx <= Math.floor((o.x + radius) / CELL); cx++)
      for (let cz = Math.floor((o.z - radius) / CELL); cz <= Math.floor((o.z + radius) / CELL); cz++) {
        const k = (cx + 512) * 4096 + (cz + 512);
        let arr = hash.get(k); if (!arr) hash.set(k, arr = []);
        arr.push(o); o._cells.push(arr);
      }
  }
  _remove(hash, o) { if (o._cells) for (const arr of o._cells) { const i = arr.indexOf(o); if (i >= 0) arr.splice(i, 1); } o._cells = null; }
  // Cylindre vertical : { x, z, r, y0, y1 }
  addCircle(x, z, r, y0 = -1e9, y1 = 1e9, tag = null) {
    const c = { kind: 0, x, z, r, y0, y1, tag, enabled: true };
    this.colliders.push(c); this._insert(this._hash, c, r); return c;
  }
  // Boîte orientée : centre (x, z), demi-dimensions hx, hz, rotation rot, étendue verticale [y0, y1].
  addBox(x, z, hx, hz, rot = 0, y0 = -1e9, y1 = 1e9, tag = null) {
    const c = { kind: 1, x, z, hx, hz, rot, cos: Math.cos(-rot), sin: Math.sin(-rot), y0, y1, tag, enabled: true };
    this.colliders.push(c); this._insert(this._hash, c, Math.hypot(hx, hz)); return c;
  }
  removeCollider(c) { const i = this.colliders.indexOf(c); if (i >= 0) this.colliders.splice(i, 1); this._remove(this._hash, c); }
  moveCollider(c, x, z, rot) {
    this._remove(this._hash, c); c.x = x; c.z = z;
    if (rot !== undefined && c.kind === 1) { c.rot = rot; c.cos = Math.cos(-rot); c.sin = Math.sin(-rot); }
    this._insert(this._hash, c, c.kind === 0 ? c.r : Math.hypot(c.hx, c.hz));
  }
  _each(x, z, radius, fn) {
    const id = ++this._qid;
    for (let cx = Math.floor((x - radius) / CELL); cx <= Math.floor((x + radius) / CELL); cx++)
      for (let cz = Math.floor((z - radius) / CELL); cz <= Math.floor((z + radius) / CELL); cz++) {
        const arr = this._hash.get((cx + 512) * 4096 + (cz + 512)); if (!arr) continue;
        for (const c of arr) { if (c._q === id || !c.enabled) continue; c._q = id; fn(c); }
      }
  }
  // Repousse un cylindre (pos.x, pos.z, rayon, pieds y0, tête y1) hors des obstacles. Modifie pos ; retourne true s'il y a eu contact.
  resolve(pos, radius, y0, y1, ignore = null) {
    let hit = false;
    for (let iter = 0; iter < 3; iter++) {
      let moved = false;
      this._each(pos.x, pos.z, radius + 0.5, (c) => {
        if (c === ignore || (ignore && c.tag === ignore) || y1 < c.y0 || y0 > c.y1) return;
        if (c.kind === 0) {
          const dx = pos.x - c.x, dz = pos.z - c.z, rr = c.r + radius, d2 = dx * dx + dz * dz;
          if (d2 < rr * rr) { const d = Math.sqrt(d2) || 1e-4; pos.x = c.x + dx / d * rr; pos.z = c.z + dz / d * rr; moved = hit = true; }
        } else {
          const dx = pos.x - c.x, dz = pos.z - c.z;
          const lx = dx * c.cos - dz * c.sin, lz = dx * c.sin + dz * c.cos;
          const qx = clamp(lx, -c.hx, c.hx), qz = clamp(lz, -c.hz, c.hz);
          let ox = lx - qx, oz = lz - qz; const d2 = ox * ox + oz * oz;
          if (d2 >= radius * radius) return;
          let nlx, nlz;
          if (d2 > 1e-8) { const d = Math.sqrt(d2); nlx = qx + ox / d * radius; nlz = qz + oz / d * radius; }
          else { // centre à l'intérieur : sortie par la face la plus proche
            const px = c.hx - Math.abs(lx), pz = c.hz - Math.abs(lz);
            if (px < pz) { nlx = Math.sign(lx || 1) * (c.hx + radius); nlz = lz; } else { nlx = lx; nlz = Math.sign(lz || 1) * (c.hz + radius); }
          }
          pos.x = c.x + nlx * c.cos + nlz * c.sin; pos.z = c.z - nlx * c.sin + nlz * c.cos; moved = hit = true;
        }
      });
      if (!moved) break;
    }
    return hit;
  }
  // Lancer de rayon contre le terrain, l'eau (option) et les obstacles. Retourne { dist, point, normal, kind, collider } ou null.
  raycast(origin, dir, maxDist = 500, opts = {}) {
    let best = null;
    // Terrain : marche le long du rayon puis affinage par dichotomie.
    let t = 0, prevT = 0, step = 0.6;
    const p = new THREE.Vector3();
    while (t < maxDist) {
      p.copy(origin).addScaledVector(dir, t);
      const g = this.heightAt(p.x, p.z);
      const floor = opts.water ? Math.max(g, this.waterAt(p.x, p.z)) : g;
      if (p.y < floor) {
        let a = prevT, b = t;
        for (let i = 0; i < 10; i++) { const m = (a + b) / 2; p.copy(origin).addScaledVector(dir, m); const gg = opts.water ? Math.max(this.heightAt(p.x, p.z), this.waterAt(p.x, p.z)) : this.heightAt(p.x, p.z); if (p.y < gg) b = m; else a = m; }
        p.copy(origin).addScaledVector(dir, b);
        const isWater = opts.water && this.waterAt(p.x, p.z) > this.heightAt(p.x, p.z);
        best = { dist: b, point: p.clone(), normal: isWater ? new THREE.Vector3(0, 1, 0) : this.normalAt(p.x, p.z), kind: isWater ? 'water' : 'terrain', collider: null };
        break;
      }
      prevT = t; step = Math.min(6, Math.max(0.6, (p.y - floor) * 0.5)); t += step;
    }
    if (opts.colliders !== false) {
      const limit = best ? best.dist : maxDist;
      const seen = new Set();
      const stepLen = CELL * 0.75;
      for (let s = 0; s <= limit; s += stepLen) {
        const cx = origin.x + dir.x * s, cz = origin.z + dir.z * s;
        this._each(cx, cz, stepLen, (c) => {
          if (seen.has(c) || c === opts.ignore || (opts.ignore && c.tag === opts.ignore)) return; seen.add(c);
          const hit = c.kind === 0 ? rayCylinder(origin, dir, c) : rayBox(origin, dir, c);
          if (hit && hit.dist < (best ? best.dist : maxDist)) best = { dist: hit.dist, point: new THREE.Vector3().copy(origin).addScaledVector(dir, hit.dist), normal: hit.normal, kind: 'collider', collider: c };
        });
      }
    }
    return best;
  }
  // Ligne de vue dégagée entre deux points ? (terrain + obstacles)
  lineOfSight(a, b) {
    const d = new THREE.Vector3().subVectors(b, a); const len = d.length(); if (len < 1e-3) return true;
    d.multiplyScalar(1 / len);
    return !this.raycast(a, d, len - 0.2);
  }
  clampToBounds(pos) {
    const b = this.bounds; let out = false;
    if (pos.x > b) { pos.x = b; out = true; } else if (pos.x < -b) { pos.x = -b; out = true; }
    if (pos.z > b) { pos.z = b; out = true; } else if (pos.z < -b) { pos.z = -b; out = true; }
    return out;
  }
  // Point d'une route à l'abscisse s (interpolé) : { x, z, y, tx, tz }.
  roadPoint(road, s) {
    const pts = road.pts; s = clamp(s, 0, road.length);
    let i = Math.min(pts.length - 2, Math.max(0, Math.floor(s / 2)));
    while (i > 0 && pts[i].s > s) i--;
    while (i < pts.length - 2 && pts[i + 1].s < s) i++;
    const a = pts[i], b = pts[i + 1], t = saturate((s - a.s) / Math.max(1e-6, b.s - a.s));
    return { x: a.x + (b.x - a.x) * t, z: a.z + (b.z - a.z) * t, y: a.y + (b.y - a.y) * t, tx: a.tx + (b.tx - a.tx) * t, tz: a.tz + (b.tz - a.tz) * t };
  }
}

function rayCylinder(o, d, c) {
  const ox = o.x - c.x, oz = o.z - c.z;
  const a = d.x * d.x + d.z * d.z; if (a < 1e-9) return null;
  const b = 2 * (ox * d.x + oz * d.z), cc = ox * ox + oz * oz - c.r * c.r;
  const disc = b * b - 4 * a * cc; if (disc < 0) return null;
  const t = (-b - Math.sqrt(disc)) / (2 * a); if (t < 0) return null;
  const y = o.y + d.y * t; if (y < c.y0 || y > c.y1) return null;
  return { dist: t, normal: new THREE.Vector3(ox + d.x * t, 0, oz + d.z * t).normalize() };
}
function rayBox(o, d, c) {
  const dx = o.x - c.x, dz = o.z - c.z;
  const lo = [dx * c.cos - dz * c.sin, o.y, dx * c.sin + dz * c.cos];
  const ld = [d.x * c.cos - d.z * c.sin, d.y, d.x * c.sin + d.z * c.cos];
  const mn = [-c.hx, c.y0, -c.hz], mx = [c.hx, c.y1, c.hz];
  let t0 = 0, t1 = 1e9, axis = -1, sign = 0;
  for (let i = 0; i < 3; i++) {
    if (Math.abs(ld[i]) < 1e-9) { if (lo[i] < mn[i] || lo[i] > mx[i]) return null; continue; }
    let a = (mn[i] - lo[i]) / ld[i], b = (mx[i] - lo[i]) / ld[i], s = -1;
    if (a > b) { const tmp = a; a = b; b = tmp; s = 1; }
    if (a > t0) { t0 = a; axis = i; sign = s; }
    if (b < t1) t1 = b;
    if (t0 > t1) return null;
  }
  if (axis < 0) return null;
  const n = [0, 0, 0]; n[axis] = sign;
  return { dist: t0, normal: new THREE.Vector3(n[0] * c.cos + n[2] * c.sin, n[1], -n[0] * c.sin + n[2] * c.cos) };
}
