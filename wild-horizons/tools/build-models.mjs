// Wild Horizons — préparation des modèles 3D (accessoires, mobilier, rochers, plantes).
// Télécharge des modèles CC0 de Poly Haven, réduit le maillage, convertit les textures
// en WebP et écrit un GLB compact (meshopt) dans assets/models/<dossier>/.
//
//   node build-models.mjs [filtre]        le manifeste est dans models.json
//   WH_MANIFEST=models.maison.json node build-models.mjs    autre manifeste
//
// Entrée du manifeste : { "id": "boulder_01", "out": "nature/boulder_01", "tris": 3000, "tex": 1024, "res": "1k" }
//   tris : nombre de triangles visé pour l'ensemble du modèle (0 = inchangé)
//   tex  : taille maximale des textures ; keepAlpha : conserver le canal alpha (feuillages)
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import sharp from 'sharp';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, prune, weld, simplify, textureCompress, meshopt, getBounds } from '@gltf-transform/functions';
import { MeshoptSimplifier, MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const CACHE = path.join(process.env.WH_CACHE || path.join(HERE, '.cache'), 'models');
const OUT = path.join(HERE, '..', 'assets', 'models');
const UA = { 'User-Agent': 'asset-fetcher/1.0' };

async function download(url, file) {
  if (fs.existsSync(file) && fs.statSync(file).size > 0) return;
  fs.mkdirSync(path.dirname(file), { recursive: true });
  for (let attempt = 0; ; attempt++) {
    try {
      const r = await fetch(url, { headers: UA });
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      fs.writeFileSync(file, Buffer.from(await r.arrayBuffer()));
      return;
    } catch (e) {
      if (attempt >= 3) throw new Error(`${url}: ${e.message}`);
      await new Promise((res) => setTimeout(res, 1500 * (attempt + 1)));
    }
  }
}

async function fetchModel(id, res) {
  const dir = path.join(CACHE, `${id}_${res}`);
  const marker = path.join(dir, '.ok');
  const gltfFile = path.join(dir, `${id}.gltf`);
  if (fs.existsSync(marker)) return gltfFile;
  const r = await fetch(`https://api.polyhaven.com/files/${id}`, { headers: UA });
  if (!r.ok) throw new Error(`API ${id}: HTTP ${r.status}`);
  const files = await r.json();
  const entry = files.gltf && (files.gltf[res] || files.gltf['1k']) && (files.gltf[res] || files.gltf['1k']).gltf;
  if (!entry) throw new Error(`${id}: pas de glTF`);
  await download(entry.url, gltfFile);
  for (const [rel, inc] of Object.entries(entry.include || {})) {
    const target = path.join(dir, rel);
    if (!target.startsWith(dir)) continue; // chemin relatif suspect : ignoré
    await download(inc.url, target);
  }
  fs.writeFileSync(marker, new Date().toISOString());
  return gltfFile;
}

function countTris(doc) {
  let n = 0;
  for (const mesh of doc.getRoot().listMeshes()) for (const prim of mesh.listPrimitives()) {
    const idx = prim.getIndices(); const pos = prim.getAttribute('POSITION');
    n += (idx ? idx.getCount() : pos ? pos.getCount() : 0) / 3;
  }
  return Math.round(n);
}

async function build(entry, io) {
  const dst = path.join(OUT, entry.out + '.glb');
  if (fs.existsSync(dst) && !process.env.WH_FORCE) return 'déjà présent';
  const src = await fetchModel(entry.id, entry.res || '1k');
  const doc = await io.read(src);
  const before = countTris(doc);
  await doc.transform(dedup(), weld());
  if (entry.tris && before > entry.tris * 1.15) {
    await doc.transform(simplify({ simplifier: MeshoptSimplifier, ratio: Math.max(0.01, entry.tris / before), error: entry.error || 0.02, lockBorder: false }));
  }
  const size = entry.tex || 1024;
  await doc.transform(
    textureCompress({ encoder: sharp, targetFormat: 'webp', resize: [size, size], quality: entry.q || 80 }),
    prune(),
    meshopt({ encoder: MeshoptEncoder, level: 'medium' }),
  );
  fs.mkdirSync(path.dirname(dst), { recursive: true });
  await io.write(dst, doc);
  const scene = doc.getRoot().listScenes()[0];
  const b = getBounds(scene);
  const dims = b.max.map((v, i) => (v - b.min[i]).toFixed(2)).join(' × ');
  const nodes = doc.getRoot().listNodes().filter((n) => n.getMesh()).map((n) => n.getName());
  // Fiche descriptive à côté du modèle (dimensions, nœuds), lue par les outils et les développeurs.
  fs.writeFileSync(path.join(OUT, entry.out + '.json'), JSON.stringify({ source: `polyhaven:${entry.id}`, license: 'CC0', triangles: countTris(doc), size: b.max.map((v, i) => +(v - b.min[i]).toFixed(3)), min: b.min.map((v) => +v.toFixed(3)), nodes }, null, 1));
  return `${before} → ${countTris(doc)} tris, ${dims} m, ${(fs.statSync(dst).size / 1024).toFixed(0)} Ko, nœuds : ${nodes.slice(0, 8).join(', ')}${nodes.length > 8 ? '…' : ''}`;
}

// Manifeste : models.json par défaut, ou un autre fichier du dossier tools (WH_MANIFEST=models.maison.json).
const manifest = JSON.parse(fs.readFileSync(path.join(HERE, process.env.WH_MANIFEST || 'models.json'), 'utf8'));
const filter = process.argv[2];
await MeshoptEncoder.ready; await MeshoptDecoder.ready; await MeshoptSimplifier.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
let failed = 0;
for (const entry of manifest) {
  if (filter && !entry.out.includes(filter) && !entry.id.includes(filter)) continue;
  try { console.log(entry.out.padEnd(34), await build(entry, io)); }
  catch (e) { failed++; console.log(entry.out.padEnd(34), 'ÉCHEC', e.message); }
}
if (failed) process.exitCode = 1;
