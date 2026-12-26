// Wild Horizons — fallback used by the animal build scripts ONLY when tools/optimize-glb.mjs fails.
// Same pipeline and same options as tools/optimize-glb.mjs (WebP textures, meshopt, resample, prune); the only
// difference is that dedup() receives the PropertyType constants expected by @gltf-transform/functions >= 4.5
// (the project tool passes 'accessors' / 'textures' / 'materials', which that version rejects).
//
//   node animal_optimize.mjs in.glb out.glb [--tex 1024] [--q 82]
import fs from 'node:fs';
import sharp from 'sharp';
import { NodeIO, PropertyType } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, prune, textureCompress, meshopt, resample, getBounds } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';

const args = process.argv.slice(2);
const opt = (name, def) => { const i = args.indexOf('--' + name); return i >= 0 ? Number(args[i + 1]) : def; };
const [src, dst] = args;
if (!src || !dst) { console.error('usage: node animal_optimize.mjs in.glb out.glb [--tex 1024] [--q 82]'); process.exit(1); }
await MeshoptEncoder.ready; await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
const doc = await io.read(src);
const tex = opt('tex', 1024);
await doc.transform(
  dedup({ propertyTypes: [PropertyType.ACCESSOR, PropertyType.TEXTURE, PropertyType.MATERIAL] }),
  resample(),
  textureCompress({ encoder: sharp, targetFormat: 'webp', resize: [tex, tex], quality: opt('q', 82) }),
  prune({ keepLeaves: true, keepAttributes: true, keepExtras: true }),
  meshopt({ encoder: MeshoptEncoder, level: 'medium' }),
);
await io.write(dst, doc);
let tris = 0;
for (const mesh of doc.getRoot().listMeshes()) for (const p of mesh.listPrimitives()) tris += (p.getIndices() ? p.getIndices().getCount() : p.getAttribute('POSITION').getCount()) / 3;
const b = getBounds(doc.getRoot().listScenes()[0]);
console.log(JSON.stringify({ file: dst, ko: Math.round(fs.statSync(dst).size / 1024), triangles: Math.round(tris), nodes: doc.getRoot().listNodes().length, animations: doc.getRoot().listAnimations().map((a) => a.getName()), size: b.max.map((v, i) => +(v - b.min[i]).toFixed(2)) }));
