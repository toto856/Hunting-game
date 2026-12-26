// Wild Horizons — optimisation d'un GLB exporté de Blender : textures WebP, compression meshopt.
// Conserve les nœuds, leurs noms, les squelettes, les animations et les « extras ».
//
//   node optimize-glb.mjs entree.glb sortie.glb [--tex 1024] [--q 82] [--simplify 0.5]
import fs from 'node:fs';
import sharp from 'sharp';
import { NodeIO, PropertyType } from '@gltf-transform/core';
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
// Les matériaux nommés différemment restent distincts : leur nom porte un rôle (glass, emit_<groupe>…).
const steps = [dedup({ propertyTypes: [PropertyType.ACCESSOR, PropertyType.TEXTURE, PropertyType.MATERIAL], keepUniqueNames: true })];
if (ratio > 0 && ratio < 1) steps.push(weld(), simplify({ simplifier: MeshoptSimplifier, ratio, error: 0.005 }));
steps.push(resample(), textureCompress({ encoder: sharp, targetFormat: 'webp', resize: [tex, tex], quality: opt('q', 82) }), prune({ keepLeaves: true, keepAttributes: true, keepExtras: true }), meshopt({ encoder: MeshoptEncoder, level: 'medium' }));
// La quantification déplace l'origine des nœuds porteurs de maillage (elle y range son changement d'échelle) :
// or cette origine est un pivot pour le jeu (charnière de porte, moyeu de roue, aiguille…). On note donc la
// transformation d'origine de chaque nœud, puis on la rétablit en confiant le maillage à un nœud enfant.
const original = new Map();
for (const n of doc.getRoot().listNodes()) if (n.getMesh() && !n.getSkin()) original.set(n, n.getMatrix().slice());
await doc.transform(...steps);
const mul = (a, b) => { const o = new Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3]; return o; };
const inv = (m) => { // inverse d'une matrice affine 4×4 (colonnes)
  const [a, b, c, , d, e, f, , g, h, i, , tx, ty, tz] = m;
  const A = e * i - f * h, B = f * g - d * i, C = d * h - e * g, det = a * A + b * B + c * C;
  const r = [A / det, (c * h - b * i) / det, (b * f - c * e) / det, 0, B / det, (a * i - c * g) / det, (c * d - a * f) / det, 0, C / det, (b * g - a * h) / det, (a * e - b * d) / det, 0, 0, 0, 0, 1];
  r[12] = -(r[0] * tx + r[4] * ty + r[8] * tz); r[13] = -(r[1] * tx + r[5] * ty + r[9] * tz); r[14] = -(r[2] * tx + r[6] * ty + r[10] * tz);
  return r;
};
let pivots = 0;
for (const [n, m0] of original) {
  if (n.isDisposed() || !n.getMesh()) continue;
  const m1 = n.getMatrix();
  if (m1.every((v, k) => Math.abs(v - m0[k]) < 1e-6)) continue;
  const child = doc.createNode(n.getName() + '_mesh').setMatrix(mul(inv(m0), m1)).setMesh(n.getMesh());
  n.setMesh(null).setMatrix(m0).addChild(child);
  pivots++;
}
await io.write(dst, doc);
let tris = 0;
for (const mesh of doc.getRoot().listMeshes()) for (const p of mesh.listPrimitives()) tris += (p.getIndices() ? p.getIndices().getCount() : p.getAttribute('POSITION').getCount()) / 3;
const b = getBounds(doc.getRoot().listScenes()[0]);
console.log(JSON.stringify({ file: dst, ko: Math.round(fs.statSync(dst).size / 1024), triangles: Math.round(tris), nodes: doc.getRoot().listNodes().length, animations: doc.getRoot().listAnimations().map((a) => a.getName()), size: b.max.map((v, i) => +(v - b.min[i]).toFixed(2)) }));
