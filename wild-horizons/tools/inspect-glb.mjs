import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const doc = await io.read(process.argv[2]);
for (const n of doc.getRoot().listNodes().slice(0, Number(process.argv[3] || 4))) {
  const m = n.getMesh(); if (!m) { console.log('node', n.getName(), '(vide)', n.getTranslation(), n.getExtras()); continue; }
  console.log('node', n.getName(), 't', n.getTranslation().map(v=>+v.toFixed(3)), 's', n.getScale().map(v=>+v.toFixed(4)));
  for (const p of m.listPrimitives()) {
    const out = [];
    for (const s of p.listSemantics()) { const a = p.getAttribute(s); out.push(`${s}:${a.getArray().constructor.name}${a.getNormalized() ? '(n)' : ''} min ${a.getMin([]).map(v=>+v.toFixed(2))} max ${a.getMax([]).map(v=>+v.toFixed(2))}`); }
    console.log('  mat', p.getMaterial() && p.getMaterial().getName(), 'tris', p.getIndices().getCount() / 3, '\n   ', out.join('\n    '));
  }
}
console.log('ext', doc.getRoot().listExtensionsUsed().map(e => e.extensionName));
