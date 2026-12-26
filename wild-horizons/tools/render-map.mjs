// Aperçu vertical du monde généré (contrôle du relief, des routes et des biomes).
//   node render-map.mjs [sortie.png]
import sharp from 'sharp';
import { generateWorld, CTRL_RES } from '../src/World/WorldGen.js';
import { WORLD } from '../src/World/WorldMap.js';

const t0 = Date.now();
const w = await generateWorld();
console.log('génération :', Date.now() - t0, 'ms');
const { res } = WORLD;
let mn = 1e9, mx = -1e9; for (const h of w.heights) { mn = Math.min(mn, h); mx = Math.max(mx, h); }
console.log('altitudes :', mn.toFixed(1), '→', mx.toFixed(1));
console.log('plates-formes :', w.pads.map((p) => `${p.id}=${p.y.toFixed(1)}m`).join(' '));
console.log('ponts :', w.bridges.map((b) => `${b.road} (${b.x.toFixed(0)},${b.z.toFixed(0)}) y=${b.y.toFixed(1)} eau=${b.water.toFixed(1)} L=${b.length.toFixed(0)}`).join(' | '));
console.log('rivière : source', w.river.pts[0].y.toFixed(1), 'm, longueur', w.river.length.toFixed(0), 'm');
const N = CTRL_RES, img = Buffer.alloc(N * N * 3);
for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
  const k = j * res + i, h = w.heights[k];
  const hx = w.heights[k + 1] - h, hz = w.heights[k + res] - h;
  const shade = Math.max(0.25, Math.min(1.25, 0.8 - hx * 0.35 - hz * 0.25));
  const o = (j * N + i) * 4;
  const forest = w.control[o + 1] / 255, dirt = w.control[o] / 255, gravel = w.control[o + 3] / 255, grass = w.biome[o] / 255, bare = w.biome[o + 2] / 255;
  let r = 120 + grass * 30, g = 150 + grass * 40, b = 90;
  r = r * (1 - forest) + 40 * forest; g = g * (1 - forest) + 85 * forest; b = b * (1 - forest) + 45 * forest;
  if (h > 330) { r = g = b = 235; } else if (h > 250) { r = 130; g = 125; b = 118; }
  r = r * (1 - gravel) + 170 * gravel; g = g * (1 - gravel) + 165 * gravel; b = b * (1 - gravel) + 150 * gravel;
  r = r * (1 - dirt) + 150 * dirt; g = g * (1 - dirt) + 110 * dirt; b = b * (1 - dirt) + 70 * dirt;
  if (bare > 0.5 && w.roadType[k] && ['route9', 'forest'].includes(w.roads[w.roadType[k] - 1].id)) { r = g = b = 60; }
  r *= shade; g *= shade; b *= shade;
  if (h < 0) { const d = Math.min(1, -h / 8); r = 60 - d * 40; g = 110 - d * 50; b = 140 - d * 40; }
  if (w.biome[o + 3] === 255) { r = 70; g = 130; b = 170; }
  img[(j * N + i) * 3] = Math.max(0, Math.min(255, r)); img[(j * N + i) * 3 + 1] = Math.max(0, Math.min(255, g)); img[(j * N + i) * 3 + 2] = Math.max(0, Math.min(255, b));
}
const out = process.argv[2] || 'map-preview.png';
await sharp(img, { raw: { width: N, height: N, channels: 3 } }).png().toFile(out);
console.log('→', out);
