// Liste les nœuds « contrat » d'un GLB (portes, lumières, points d'intérêt…) avec leurs métadonnées.
//   node dump-nodes.mjs fichier.glb [filtre-regex]
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const doc = await io.read(process.argv[2]);
const re = new RegExp(process.argv[3] || '.');
const r = (a) => a.map((v) => +v.toFixed(2)).join(',');
const seen = {};
for (const n of doc.getRoot().listNodes()) {
  const name = n.getName(); if (!re.test(name)) continue;
  const kind = name.replace(/_?\d+$/, '').split('_')[0];
  seen[kind] = (seen[kind] || 0) + 1; if (seen[kind] > Number(process.argv[4] || 3)) continue;
  const parent = n.getParentNode();
  console.log(name, 't', r(n.getTranslation()), 'r', r(n.getRotation()), 's', r(n.getScale()), n.getMesh() ? 'mesh' : '-', parent ? 'parent=' + parent.getName() : '', JSON.stringify(n.getExtras()).slice(0, 260));
}
console.log('nœuds :', seen);
console.log('matériaux :', doc.getRoot().listMaterials().map((m) => m.getName()).join(', '));
console.log('animations :', doc.getRoot().listAnimations().map((a) => a.getName()).join(', '));
