// Wild Horizons — préparation des textures.
// Télécharge les textures CC0 de Poly Haven listées dans le manifeste, les met
// à la bonne taille et les enregistre en WebP dans assets/textures/.
//
//   node build-textures.mjs [filtre]
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import sharp from 'sharp';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const CACHE = path.join(process.env.WH_CACHE || path.join(HERE, '.cache'), 'tex');
const OUT = path.join(HERE, '..', 'assets', 'textures');
const PH = 'https://dl.polyhaven.org/file/ph-assets';

const M = (id, map, res = '1k', ext = 'jpg') => `${PH}/Models/${ext}/${res}/${id}/${id}_${map}_${res}.${ext}`;
const T = (id, map, res = '1k', ext = 'jpg') => `${PH}/Textures/${ext}/${res}/${id}/${id}_${map}_${res}.${ext}`;

// Matériau PBR complet d'une texture de terrain/surface : couleur, normale, ARM (AO/rugosité/métal).
function surface(out, id, size = 1024, opts = {}) {
  const res = size > 1024 ? '2k' : '1k';
  const list = [
    { out: `${out}_diff.webp`, rgb: T(id, 'diff', res), size, q: opts.q || 80 },
    { out: `${out}_nor.webp`, rgb: T(id, 'nor_gl', res), size, q: 84 },
  ];
  if (!opts.noArm) list.push({ out: `${out}_arm.webp`, rgb: T(id, 'arm', res), size: Math.min(size, 1024), q: 78 });
  return list;
}
// Couche de terrain : couleur + texture « NR » (normale xy dans RG, rugosité dans B).
function ground(name, id, size = 1024, diffName = 'diff') {
  return [
    { out: `terrain/${name}_diff.webp`, rgb: T(id, diffName, '1k'), size, q: 82 },
    { out: `terrain/${name}_nr.webp`, rgb: T(id, 'nor_gl', '1k'), rough: T(id, 'arm', '1k'), size, q: 86 },
  ];
}
function foliage(out, id, prefix, size = 2048) {
  const res = size > 1024 ? '2k' : '1k';
  return [
    { out: `trees/${out}_foliage.webp`, rgb: M(id, `${prefix}_diff`, res), alpha: M(id, `${prefix}_alpha`, res, 'png'), size, q: 84 },
    { out: `trees/${out}_foliage_nor.webp`, rgb: M(id, `${prefix}_nor_gl`, '1k'), size: 1024, q: 82 },
  ];
}
function bark(out, id, prefix, size = 1024) {
  return [
    { out: `trees/${out}_diff.webp`, rgb: M(id, `${prefix}_diff`, '1k'), size, q: 80 },
    { out: `trees/${out}_nor.webp`, rgb: M(id, `${prefix}_nor_gl`, '1k'), size, q: 82 },
  ];
}

export const MANIFEST = [
  // --- Terrain (l'ordre des couches est défini dans src/Terrain/TerrainLayers.js) ---
  ...ground('grass', 'sparse_grass'), ...ground('forest', 'forest_leaves_02', 1024, 'diffuse'), ...ground('leaves', 'leaves_forest_ground'),
  ...ground('dirt', 'stony_dirt_path'), ...ground('rock', 'mossy_rock'), ...ground('gravel', 'gravel_floor'),
  ...ground('pebbles', 'ganges_river_pebbles'), ...ground('mud', 'brown_mud_leaves_01'), ...ground('snow', 'snow_02'),
  ...ground('asphalt', 'asphalt_02'),
  // --- Arbres -------------------------------------------------------------
  ...foliage('fir_young', 'fir_sapling_medium', 'twigs'),
  ...bark('fir_young_bark', 'fir_sapling_medium', 'branches', 512),
  ...foliage('fir', 'fir_tree_01', 'twig'),
  ...bark('fir_bark', 'fir_tree_01', 'bark'),
  ...bark('fir_trunk_v0', 'fir_tree_01', 'trunk_a'), ...bark('fir_trunk_v1', 'fir_tree_01', 'trunk_b'), ...bark('fir_trunk_v2', 'fir_tree_01', 'trunk_c'),
  ...foliage('pine', 'pine_tree_01', 'twig'),
  ...bark('pine_bark', 'pine_tree_01', 'bark'),
  ...bark('pine_trunk_v0', 'pine_tree_01', 'trunk_a'), ...bark('pine_trunk_v1', 'pine_tree_01', 'trunk_b'), ...bark('pine_trunk_v2', 'pine_tree_01', 'trunk_c'),
  ...foliage('broadleaf_a', 'island_tree_01', 'leaves'),
  ...bark('broadleaf_a_bark', 'island_tree_01', 'branches', 512),
  { out: 'trees/broadleaf_a_trunk_v0_diff.webp', rgb: M('island_tree_01', 'diff'), size: 1024, q: 80 },
  { out: 'trees/broadleaf_a_trunk_v0_nor.webp', rgb: M('island_tree_01', 'nor_gl'), size: 1024, q: 82 },
  ...foliage('broadleaf_b', 'tree_small_02', 'leaves'),
  ...bark('broadleaf_b_bark', 'tree_small_02', 'branch', 512),
  { out: 'trees/broadleaf_b_trunk_v0_diff.webp', rgb: M('tree_small_02', 'diff'), size: 1024, q: 80 },
  { out: 'trees/broadleaf_b_trunk_v0_nor.webp', rgb: M('tree_small_02', 'nor_gl'), size: 1024, q: 82 },
];

async function fetchCached(url) {
  const file = path.join(CACHE, url.replace(PH + '/', '').replace(/[\/]/g, '__'));
  if (fs.existsSync(file) && fs.statSync(file).size > 0) return file;
  fs.mkdirSync(CACHE, { recursive: true });
  for (let attempt = 0; attempt < 4; attempt++) {
    try {
      const r = await fetch(url, { headers: { 'User-Agent': 'asset-fetcher/1.0' } });
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      fs.writeFileSync(file, Buffer.from(await r.arrayBuffer()));
      return file;
    } catch (e) {
      if (attempt === 3) throw new Error(`${url}: ${e.message}`);
      await new Promise((res) => setTimeout(res, 1500 * (attempt + 1)));
    }
  }
}

async function build(entry) {
  const dst = path.join(OUT, entry.out);
  if (fs.existsSync(dst) && !process.env.WH_FORCE) return 'ok (déjà présent)';
  fs.mkdirSync(path.dirname(dst), { recursive: true });
  const rgbFile = await fetchCached(entry.rgb);
  let img = sharp(rgbFile).resize(entry.size, entry.size, { fit: 'fill' }).removeAlpha();
  if (entry.alpha) {
    const aFile = await fetchCached(entry.alpha);
    const a = await sharp(aFile).resize(entry.size, entry.size, { fit: 'fill' }).greyscale().raw().toBuffer({ resolveWithObject: true });
    const ch = a.info.channels; const alpha = Buffer.alloc(entry.size * entry.size);
    for (let i = 0; i < alpha.length; i++) alpha[i] = a.data[i * ch];
    img = sharp(await img.raw().toBuffer(), { raw: { width: entry.size, height: entry.size, channels: 3 } }).joinChannel(alpha, { raw: { width: entry.size, height: entry.size, channels: 1 } });
  }
  if (entry.rough) {
    // La rugosité (canal vert de la texture ARM) remplace le canal bleu de la normale.
    const n = await img.raw().toBuffer();
    const r = await sharp(await fetchCached(entry.rough)).resize(entry.size, entry.size, { fit: 'fill' }).removeAlpha().raw().toBuffer();
    for (let i = 0; i < entry.size * entry.size; i++) n[i * 3 + 2] = r[i * 3 + 1];
    img = sharp(n, { raw: { width: entry.size, height: entry.size, channels: 3 } });
  }
  await img.webp({ quality: entry.q || 80, alphaQuality: 90, effort: 5 }).toFile(dst);
  return `${(fs.statSync(dst).size / 1024).toFixed(0)} Ko`;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const filter = process.argv[2];
  let total = 0, failed = 0;
  const queue = MANIFEST.filter((e) => !filter || e.out.includes(filter));
  const worker = async () => { while (queue.length) { const e = queue.shift(); try { const r = await build(e); console.log(e.out.padEnd(46), r); } catch (err) { failed++; console.log(e.out.padEnd(46), 'ÉCHEC', err.message); } } };
  await Promise.all(Array.from({ length: 6 }, worker));
  for (const e of MANIFEST) { const f = path.join(OUT, e.out); if (fs.existsSync(f)) total += fs.statSync(f).size; }
  console.log(`Total textures : ${(total / 1048576).toFixed(1)} Mo${failed ? `, ${failed} échec(s)` : ''}`);
}
