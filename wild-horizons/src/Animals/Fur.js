// Pelage volumétrique en couches (« shell fur ») pour les mammifères vus de près.
// Le maillage animé est redessiné en N couches instanciées (un seul appel de dessin), chacune un peu plus loin de la peau
// et percée par un motif de mèches ancré sur la pose de repos : silhouette duveteuse, racines ombrées, reflets doux.
// La longueur varie selon l'os dominant (ras sur le museau et les pattes, long sur l'encolure et la queue).
import * as THREE from 'three';

const _s = new THREE.Vector3();
const LEN_BY_BONE = [
  [/hoof|paw|claw|tongue|nose/, 0.0], [/foot|cannon/, 0.22], [/jaw/, 0.12], [/lower/, 0.45], [/ear/, 0.3], [/head/, 0.42], [/upper/, 0.8], [/tail/, 1.0], [/neck/, 1.1],
];
const lenFor = (name, tail) => { for (const [re, v] of LEN_BY_BONE) if (re.test(name)) return /tail/.test(name) ? tail : v; return 1; };

// Attribut par sommet : longueur relative du poil, déduite des poids d'os. Calculé une fois par géométrie.
function furAttribute(mesh, tail) {
  const geo = mesh.geometry;
  if (geo.userData.furAttr) return geo.userData.furAttr;
  const si = geo.attributes.skinIndex, sw = geo.attributes.skinWeight, n = geo.attributes.position.count, out = new Float32Array(n);
  const table = mesh.skeleton.bones.map((b) => lenFor(b.name || '', tail));
  for (let i = 0; i < n; i++) {
    let v = 0, w = 0;
    for (let k = 0; k < 4; k++) { const wk = sw.getComponent(i, k); if (wk > 0) { v += wk * (table[si.getComponent(i, k)] ?? 1); w += wk; } }
    out[i] = w > 0 ? v / w : 1;
  }
  return (geo.userData.furAttr = new THREE.BufferAttribute(out, 1));
}

// Matériau de pelage dérivé du matériau de la robe. Un par animal affiché : chacun a ses uniformes (nombre de couches, fondu).
function furMaterial(base, uniforms) {
  const m = base.clone(); m.name = (base.name || 'coat') + '_fur';
  m.defines = { ...(base.defines || {}), WH_FUR: 1 };
  m.roughness = Math.min(1, (base.roughness ?? 0.8) + 0.08);
  const prev = base.onBeforeCompile;
  m.onBeforeCompile = (shader, renderer) => {
    if (prev) prev.call(m, shader, renderer);
    Object.assign(shader.uniforms, uniforms);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>
        attribute float aFur;
        uniform float uFurLen; uniform float uFurShells; uniform float uFurUnit; uniform float uFurFade;
        varying float vFurL; varying vec3 vFurP;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        float furL = ( float( gl_InstanceID ) + 1.0 ) / uFurShells;
        vFurL = furL; vFurP = position * uFurUnit;
        float furLen = uFurLen * aFur * uFurFade / uFurUnit;
        // Le poil part le long de la normale puis se couche vers l'arrière et le bas (mèche courbe).
        transformed += normalize( normal ) * ( furLen * furL ) + vec3( 0.0, -0.3, -0.45 ) * ( furLen * furL * furL );`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>
        uniform float uFurDensity;
        varying float vFurL; varying vec3 vFurP;
        float furHash( vec3 p ) { p = fract( p * 0.3183099 + 0.1 ); p *= 17.0; return fract( p.x * p.y * p.z * ( p.x + p.y + p.z ) ); }`)
      .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
        // Densité adaptée à l'écran : une mèche ne descend jamais sous ~2 pixels (sinon le pelage scintille comme du bruit).
        float furPx = length( fwidth( vFurP ) );
        float furK = exp2( ceil( log2( max( 1.0, uFurDensity * furPx * 2.2 ) ) ) );
        vec3 furP = vFurP * ( uFurDensity / furK ), furCell = floor( furP );
        float furH = furHash( furCell ), furJ = furHash( furCell + 17.3 );
        vec3 furD = fract( furP ) - 0.5 + ( vec3( furJ, fract( furJ * 7.31 ), fract( furJ * 13.73 ) ) - 0.5 ) * 0.45;
        float furTop = 0.4 + 0.6 * furH;
        if ( vFurL > furTop || length( furD ) > mix( 0.66, 0.16, vFurL / furTop ) ) discard;`)
      .replace('#include <map_fragment>', `#include <map_fragment>
        diffuseColor.rgb *= mix( 0.64, 1.07, vFurL ) * ( 0.94 + 0.12 * furJ );`);
  };
  m.customProgramCacheKey = () => 'fur|' + (base.customProgramCacheKey ? base.customProgramCacheKey() : '');
  return m;
}

// Ajoute le pelage à un maillage animé. opts : { length (m), density (mèches par mètre), tail (facteur de longueur sur la queue) }.
// Retourne { mesh, set(shells, fade), sync() } ; sync() réaligne le matériau quand celui du maillage change (variantes).
export function addFur(mesh, opts = {}) {
  if (!mesh.isSkinnedMesh || !mesh.geometry.attributes.skinIndex) return null;
  const src = mesh.geometry, geo = new THREE.InstancedBufferGeometry();
  geo.index = src.index;
  for (const name in src.attributes) geo.setAttribute(name, src.attributes[name]);
  geo.setAttribute('aFur', furAttribute(mesh, opts.tail ?? 1));
  geo.boundingSphere = src.boundingSphere; geo.boundingBox = src.boundingBox;
  geo.instanceCount = 0;
  // Les sommets sont quantifiés : l'échelle réelle (mètres par unité) est portée par les matrices inverses des os.
  const unit = _s.setFromMatrixScale(mesh.skeleton.boneInverses[0]).x || 1;
  const uniforms = { uFurLen: { value: opts.length ?? 0.02 }, uFurShells: { value: 12 }, uFurUnit: { value: unit }, uFurDensity: { value: opts.density ?? 300 }, uFurFade: { value: 1 } };
  const mats = new Map(), matFor = (base) => { let m = mats.get(base); if (!m) mats.set(base, m = furMaterial(base, uniforms)); return m; };
  const fur = new THREE.SkinnedMesh(geo, matFor(mesh.material));
  fur.name = (mesh.name || 'body') + '_fur';
  fur.bind(mesh.skeleton, mesh.bindMatrix);
  fur.position.copy(mesh.position); fur.quaternion.copy(mesh.quaternion); fur.scale.copy(mesh.scale);
  fur.frustumCulled = false; fur.castShadow = false; fur.receiveShadow = true; fur.visible = false;
  mesh.parent.add(fur);
  return {
    mesh: fur,
    set(shells, fade = 1) { shells |= 0; uniforms.uFurShells.value = Math.max(1, shells); uniforms.uFurFade.value = fade; geo.instanceCount = shells; fur.visible = shells > 0 && mesh.visible; },
    sync() { fur.material = matFor(mesh.material); },
  };
}
