// Wild Horizons — optimisation d'un GLB exporté de Blender : textures WebP, compression meshopt.
// Conserve les nœuds, leurs noms, les squelettes, les animations et les « extras ».
//
//   node optimize-glb.mjs entree.glb sortie.glb [--tex 1024] [--q 82] [--simplify 0.5]
import fs from 'node:fs';
import sharp from 'sharp';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, prune, textureCompress, meshopt, simplify, weld, resample, getBounds } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptDecoder, MeshoptSimplifier } from 'meshoptimizer';

const args = process.argv.slice(2);
const opt = (name, def) => { const i = args.indexOf('--' + name); return i >= 0 ? Number(args[i + 1]) : def; };
const [src, dst] = args;
if (!src || !dst) { console.error('usage : node optimize-glb.mjs entree.glb sortie.glb [--tex 1024] [--q 82] [--simplify ratio]'); process.exit(1); }
await MeshoptEncoder.ready; await MeshoptDecoder.ready; await MeshoptSimplifier.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
const doc = await io.read(src);
const tex = opt('tex', 1024), ratio = opt('simplify', 0);
const steps = [dedup({ propertyTypes: ['accessors', 'textures', 'materials'] })];
if (ratio > 0 && ratio < 1) steps.push(weld(), simplify({ simplifier: MeshoptSimplifier, ratio, error: 0.005 }));
steps.push(resample(), textureCompress({ encoder: sharp, targetFormat: 'webp', resize: [tex, tex], quality: opt('q', 82) }), prune({ keepLeaves: true, keepAttributes: true, keepExtras: true }), meshopt({ encoder: MeshoptEncoder, level: 'medium' }));
await doc.transform(...steps);
await io.write(dst, doc);
let tris = 0;
for (const mesh of doc.getRoot().listMeshes()) for (const p of mesh.listPrimitives()) tris += (p.getIndices() ? p.getIndices().getCount() : p.getAttribute('POSITION').getCount()) / 3;
const b = getBounds(doc.getRoot().listScenes()[0]);
console.log(JSON.stringify({ file: dst, ko: Math.round(fs.statSync(dst).size / 1024), triangles: Math.round(tris), nodes: doc.getRoot().listNodes().length, animations: doc.getRoot().listAnimations().map((a) => a.getName()), size: b.max.map((v, i) => +(v - b.min[i]).toFixed(2)) }));
