// Forêt : bibliothèque d'arbres photographiques (Poly Haven, CC0) à trois niveaux de détail,
// instanciés autour de la caméra, relayés au loin par des silhouettes plates cuites au chargement.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { injectGlobals, WH_WIND_VERTEX } from '../Lighting/WorldShading.js';
import { Rng, Noise2D, hash2, clamp, smoothstep } from '../Core/MathUtil.js';

export const SPECIES = {
  fir: { h: 19, leafy: false, barkRepeat: [2, 5], trunk: 0.36, flutter: 0.022 },
  pine: { h: 20, leafy: false, barkRepeat: [2, 5], trunk: 0.34, flutter: 0.02 },
  fir_young: { h: 8.7, leafy: false, barkRepeat: [1, 3], trunk: 0.13, flutter: 0.02, noTrunkMap: true },
  broadleaf_a: { h: 5, leafy: true, barkRepeat: [1, 2], trunk: 0.11, flutter: 0.035 },
  broadleaf_b: { h: 4.6, leafy: true, barkRepeat: [1, 2], trunk: 0.1, flutter: 0.035 },
};
const CHUNK = 64, EXTENT = 1536, GRID = 5.2;
const CAPS = [110, 620, 3400];

function dequantize(mesh) {
  // Les modèles sont stockés en entiers compacts : retour en mètres, transformation du nœud appliquée.
  const src = mesh.geometry, m = mesh.matrixWorld, nm = new THREE.Matrix3().getNormalMatrix(m);
  const geo = new THREE.BufferGeometry(), v = new THREE.Vector3();
  const count = src.attributes.position.count;
  const pos = new Float32Array(count * 3), nor = new Float32Array(count * 3), uv = new Float32Array(count * 2), col = new Float32Array(count * 3);
  for (let i = 0; i < count; i++) {
    v.fromBufferAttribute(src.attributes.position, i).applyMatrix4(m); pos[i * 3] = v.x; pos[i * 3 + 1] = v.y; pos[i * 3 + 2] = v.z;
    v.fromBufferAttribute(src.attributes.normal, i).applyMatrix3(nm).normalize(); nor[i * 3] = v.x; nor[i * 3 + 1] = v.y; nor[i * 3 + 2] = v.z;
    if (src.attributes.uv) { uv[i * 2] = src.attributes.uv.getX(i); uv[i * 2 + 1] = src.attributes.uv.getY(i); }
    const c = src.attributes.color ? src.attributes.color.getX(i) : 1; col[i * 3] = col[i * 3 + 1] = col[i * 3 + 2] = c;
  }
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
  geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
  geo.setIndex(src.index.clone());
  return geo;
}

export class Forest {
  constructor() { this.variants = []; this.group = new THREE.Group(); this.group.name = 'Foret'; this.leafTint = new THREE.Color(1, 1, 1); }

  async init(game) {
    this.world = game.world;
    game.scene.add(this.group);
    await this._loadLibrary(game);
    this._place(game);
    this._buildInstances(game);
    this._bakeImpostors(game);
    this._buildImpostors(game);
    this._candPos = new THREE.Vector3(1e9, 0, 0); this._cands = new Uint32Array(0); this._candCount = 0;
    this._frustum = new THREE.Frustum(); this._pm = new THREE.Matrix4(); this._sphere = new THREE.Sphere();
    game.events.on('config:quality', () => { this._candPos.set(1e9, 0, 0); });
  }

  // ---- Bibliothèque -------------------------------------------------------
  async _loadLibrary(game) {
    const A = game.assets;
    const names = Object.keys(SPECIES);
    const loaded = await Promise.all(names.map((n) => Promise.all([A.gltf(`models/trees/${n}.glb`), A.json(`models/trees/${n}.json`)])));
    this.materials = {};
    names.forEach((name, si) => {
      const [gltf, meta] = loaded[si], sp = SPECIES[name];
      gltf.scene.updateMatrixWorld(true);
      // Rameaux composés à partir des brindilles photographiées de l'espèce (tools/build-boughs.mjs).
      const foliageMap = A.texture(`textures/trees/${name}_boughs.webp`, { srgb: true, flipY: false, wrap: 'clamp' });
      const foliage = this._foliageMaterial(name, sp, foliageMap);
      const bark = this._barkMaterial(A.texture(`textures/trees/${name}_bark_diff.webp`, { srgb: true, flipY: false, repeat: sp.barkRepeat }), A.texture(`textures/trees/${name}_bark_nor.webp`, { flipY: false, repeat: sp.barkRepeat }));
      const depth = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: foliageMap, alphaTest: 0.42, side: THREE.DoubleSide });
      this.materials[name] = { foliage, bark, depth };
      meta.variants.forEach((vm, vi) => {
        const trunkBase = `textures/trees/${name}_trunk_v${vi}`;
        const trunk = sp.noTrunkMap ? bark : this._barkMaterial(A.texture(`${trunkBase}_diff.webp`, { srgb: true, flipY: false }), A.texture(`${trunkBase}_nor.webp`, { flipY: false }));
        const variant = { species: name, sp, index: this.variants.length, height: vm.height, radius: vm.radius, lods: [], foliage, depth };
        for (let l = 0; l < 3; l++) {
          const node = gltf.scene.getObjectByName(`v${vi}_lod${l}`);
          const parts = { foliage: [], bark: [], trunk: [] };
          node.traverse((o) => { if (o.isMesh) { const mn = o.material.name; parts[mn === 'foliage' ? 'foliage' : mn === 'bark' ? 'bark' : 'trunk'].push(dequantize(o)); } });
          const lod = [];
          for (const kind of ['foliage', 'bark', 'trunk']) {
            if (!parts[kind].length) continue;
            const geo = parts[kind].length > 1 ? mergeGeometries(parts[kind]) : parts[kind][0];
            geo.computeBoundingSphere();
            lod.push({ kind, geo, material: kind === 'foliage' ? foliage : kind === 'bark' ? bark : trunk });
          }
          variant.lods.push(lod);
        }
        this.variants.push(variant);
      });
    });
    // Les silhouettes lointaines sont cuites à partir de ces textures : on attend qu'elles soient là.
    await A.settled();
    this.bySpecies = {};
    for (const v of this.variants) (this.bySpecies[v.species] = this.bySpecies[v.species] || []).push(v);
  }

  _foliageMaterial(name, sp, map) {
    const mat = new THREE.MeshStandardMaterial({ map, alphaTest: 0.42, side: THREE.DoubleSide, vertexColors: true, roughness: 0.8, metalness: 0 });
    mat.alphaToCoverage = true;
    const uniforms = { uTreeH: { value: sp.h }, uFlutter: { value: sp.flutter }, uLeafDrop: { value: 0 }, uLeafTint: { value: sp.leafy ? this.leafTint : new THREE.Color(1, 1, 1) } };
    mat.uniforms_ = uniforms;
    mat.defines = { WH_SNOW_SCALE: '0.75', WH_NO_WET: 1 };
    mat.onBeforeCompile = (shader) => {
      injectGlobals(shader); Object.assign(shader.uniforms, uniforms);
      shader.vertexShader = shader.vertexShader
        .replace('#include <common>', '#include <common>\n' + WH_WIND_VERTEX + '\nuniform float uTreeH; uniform float uFlutter;')
        .replace('#include <project_vertex>', /* glsl */`
          vec4 mvPosition = vec4( transformed, 1.0 );
          #ifdef USE_INSTANCING
            mvPosition = instanceMatrix * mvPosition;
            vec3 whBase = instanceMatrix[3].xyz;
            float whScale = length(instanceMatrix[1].xyz);
            mvPosition.xyz += whWind(whBase, clamp(position.y / uTreeH, 0.0, 1.0), uFlutter * (0.4 + 0.6 * color.r), position) * whScale;
          #endif
          mvPosition = modelViewMatrix * mvPosition;
          gl_Position = projectionMatrix * mvPosition;`);
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', '#include <common>\nuniform float uLeafDrop; uniform vec3 uLeafTint;')
        .replace('#include <map_fragment>', /* glsl */`#include <map_fragment>
          {
            // Les petits niveaux de texture perdent de la matière : on la compense pour garder des houppiers pleins au loin.
            vec2 whTs = vec2(textureSize(map, 0));
            vec2 whDx = dFdx(vMapUv * whTs), whDy = dFdy(vMapUv * whTs);
            diffuseColor.a *= 1.0 + min(2.5, max(0.0, 0.5 * log2(max(dot(whDx, whDx), dot(whDy, whDy))))) * 0.16;
          }
          diffuseColor.rgb *= uLeafTint;
          if (uLeafDrop > 0.0 && texture2D(uWhNoise, vMapUv * 9.0).b < uLeafDrop) discard;`)
        .replace('#include <normal_fragment_begin>', THREE.ShaderChunk.normal_fragment_begin.replace(/normal \*= faceDirection;/g, ''))
        .replace('#include <lights_fragment_end>', /* glsl */`#include <lights_fragment_end>
          // Un feuillage n'est pas un miroir : pas de reflet de ciel sur les cartes vues en biais.
          reflectedLight.indirectSpecular *= 0.12; reflectedLight.directSpecular *= 0.35;
          #if NUM_DIR_LIGHTS > 0
          {
            // Lumière traversant le feuillage : visible à contre-jour.
            vec3 whL = directionalLights[0].direction;
            float whBack = pow(clamp(dot(geometryViewDir, -whL), 0.0, 1.0), 3.0) * 0.9 + clamp(dot(-normal, whL), 0.0, 1.0) * 0.28;
            reflectedLight.directDiffuse += directionalLights[0].color * material.diffuseColor * vec3(1.15, 1.25, 0.6) * whBack * vColor.r * vColor.r * 0.5 * whCloudShadow(vWhWorld);
          }
          #endif`);
    };
    mat.customProgramCacheKey = () => 'wh-foliage';
    return mat;
  }
  _barkMaterial(map, normalMap) {
    const mat = new THREE.MeshStandardMaterial({ map, normalMap, roughness: 0.92, metalness: 0, vertexColors: true });
    mat.defines = { WH_SNOW_SCALE: '0.5' };
    return mat;
  }

  // ---- Implantation -----------------------------------------------------------
  _place(game) {
    const w = this.world, rng = new Rng(w.def.seed + 77), n1 = new Noise2D(w.def.seed + 5), n2 = new Noise2D(w.def.seed + 9);
    const density = game.quality.treeDensity;
    const pick = (list) => list[Math.floor(rng.next() * list.length)];
    const trees = [];
    const nC = (EXTENT * 2) / CHUNK;
    this.chunkCount = nC; this.chunks = Array.from({ length: nC * nC }, () => []);
    const steps = Math.floor((EXTENT * 2) / GRID);
    for (let gz = 0; gz < steps; gz++) for (let gx = 0; gx < steps; gx++) {
      const x = -EXTENT + (gx + 0.15 + rng.next() * 0.7) * GRID, z = -EXTENT + (gz + 0.15 + rng.next() * 0.7) * GRID;
      const inside = w.inside(x, z);
      let f, y;
      const keep = rng.next(), r2 = rng.next(), r3 = rng.next(), r4 = rng.next(), r5 = rng.next();
      if (inside) { f = w.forestAt(x, z); y = w.heightAt(x, z); if (y < 0.35) continue; }
      else {
        y = w.farHeightAt(x, z);
        const edge = Math.max(Math.abs(x), Math.abs(z));
        f = clamp(0.5 + n1.fbm(x * 0.004 + 50, z * 0.004 - 20, 3) * 1.3, 0, 1) * (1 - smoothstep(245, 335, y)) * (z > 560 ? 0.25 : 1) * (1 - smoothstep(1250, 1536, edge) * 0.5);
        if (y < 1.5) continue;
      }
      if (keep > Math.pow(f, 1.25) * density) continue;
      // Essence selon l'altitude, l'humidité et la lisière.
      const wetLow = inside ? w.biomeAt(x, z).wet : 0;
      const edgeK = f < 0.5 ? 1 : 0;
      let species;
      const mix = n2.noise(x * 0.006, z * 0.006) * 0.5 + 0.5;
      if (y > 170 + mix * 50) species = r2 < 0.62 ? 'pine' : 'fir';
      else if (wetLow > 0.3 || (edgeK && r2 < 0.5)) species = r2 < 0.28 ? 'broadleaf_a' : r2 < 0.5 ? 'broadleaf_b' : r2 < 0.78 ? 'fir_young' : 'fir';
      else species = r2 < 0.36 + mix * 0.2 ? 'fir' : r2 < 0.62 ? 'pine' : r2 < 0.9 ? 'fir_young' : (r2 < 0.95 ? 'broadleaf_a' : 'broadleaf_b');
      const variant = pick(this.bySpecies[species]);
      const leafy = variant.sp.leafy;
      const scale = leafy ? 0.95 + r3 * 0.65 : species === 'fir_young' ? 0.55 + r3 * 1.0 : 0.8 + r3 * r3 * 0.75;
      trees.push({ x, y: y - 0.12 * scale, z, s: scale, rot: r4 * Math.PI * 2, v: variant.index, hue: r5 });
    }
    const N = trees.length;
    this.count = N;
    this.pos = new Float32Array(N * 3); this.scale = new Float32Array(N); this.variantOf = new Uint8Array(N); this.hue = new Float32Array(N); this.matrices = new Float32Array(N * 16);
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), p = new THREE.Vector3(), s = new THREE.Vector3();
    trees.forEach((t, i) => {
      this.pos[i * 3] = t.x; this.pos[i * 3 + 1] = t.y; this.pos[i * 3 + 2] = t.z; this.scale[i] = t.s; this.variantOf[i] = t.v; this.hue[i] = t.hue;
      m.compose(p.set(t.x, t.y, t.z), q.setFromAxisAngle(up, t.rot), s.set(t.s, t.s * (0.94 + t.hue * 0.12), t.s)); m.toArray(this.matrices, i * 16);
      const cx = Math.floor((t.x + EXTENT) / CHUNK), cz = Math.floor((t.z + EXTENT) / CHUNK);
      this.chunks[cz * nC + cx].push(i);
      if (w.inside(t.x, t.z)) { const v = this.variants[t.v]; w.addCircle(t.x, t.z, v.sp.trunk * t.s, t.y, t.y + v.height * t.s * 0.7, 'tree'); }
    });
    this.chunks = this.chunks.map((c) => Uint32Array.from(c));
  }

  // Arbres dans un rayon (IA : couverts, perchoirs). Retourne des index.
  treesNear(x, z, radius, out = []) {
    out.length = 0;
    const nC = this.chunkCount;
    for (let cz = Math.max(0, Math.floor((z - radius + EXTENT) / CHUNK)); cz <= Math.min(nC - 1, Math.floor((z + radius + EXTENT) / CHUNK)); cz++)
      for (let cx = Math.max(0, Math.floor((x - radius + EXTENT) / CHUNK)); cx <= Math.min(nC - 1, Math.floor((x + radius + EXTENT) / CHUNK)); cx++)
        for (const i of this.chunks[cz * nC + cx]) { const dx = this.pos[i * 3] - x, dz = this.pos[i * 3 + 2] - z; if (dx * dx + dz * dz < radius * radius) out.push(i); }
    return out;
  }
  treeInfo(i) { const v = this.variants[this.variantOf[i]]; return { x: this.pos[i * 3], y: this.pos[i * 3 + 1], z: this.pos[i * 3 + 2], height: v.height * this.scale[i], species: v.species, leafy: v.sp.leafy }; }

  // ---- Instances proches ----------------------------------------------------
  _buildInstances() {
    this.buckets = [];
    for (const variant of this.variants) {
      const perLod = [];
      for (let l = 0; l < 3; l++) {
        const meshes = variant.lods[l].map((part) => {
          const im = new THREE.InstancedMesh(part.geo, part.material, CAPS[l]);
          im.frustumCulled = false; im.castShadow = l < 2; im.receiveShadow = true; im.count = 0; im.matrixAutoUpdate = false;
          im.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
          im.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(CAPS[l] * 3), 3); im.instanceColor.setUsage(THREE.DynamicDrawUsage);
          if (part.kind === 'foliage') im.customDepthMaterial = variant.depth;
          this.group.add(im);
          return im;
        });
        perLod.push({ meshes, n: 0 });
      }
      this.buckets.push(perLod);
    }
  }

  // ---- Silhouettes lointaines -------------------------------------------------
  _bakeImpostors(game) {
    const r = game.renderer, n = this.variants.length;
    const cols = 6, rows = Math.ceil(n / cols), cw = 170, ch = 512;
    const rt = new THREE.WebGLRenderTarget(cols * cw, rows * ch, { samples: 4, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter });
    rt.texture.colorSpace = THREE.SRGBColorSpace; rt.texture.anisotropy = 4;
    const scene = new THREE.Scene(), cam = new THREE.OrthographicCamera();
    const prevClear = r.getClearColor(new THREE.Color()), prevAlpha = r.getClearAlpha(), prevAuto = r.autoClear;
    r.setRenderTarget(rt); r.setClearColor(0x1c2a16, 0); r.clear(); r.autoClear = false;
    this.cells = [];
    this.variants.forEach((variant, i) => {
      const g = new THREE.Group();
      for (const part of variant.lods[1]) {
        const src = part.material;
        const mat = new THREE.MeshBasicMaterial({ map: src.map, alphaTest: part.kind === 'foliage' ? 0.42 : 0, side: THREE.DoubleSide, vertexColors: true, fog: false });
        if (part.kind !== 'foliage') mat.color.setScalar(0.55);
        g.add(new THREE.Mesh(part.geo, mat));
      }
      scene.add(g);
      const hw = variant.radius * 1.08, h = variant.height * 1.03;
      cam.left = -hw; cam.right = hw; cam.bottom = 0; cam.top = h; cam.near = 0.1; cam.far = 200; cam.position.set(0, 0, 100); cam.lookAt(0, 0, 0); cam.position.y = 0; cam.updateProjectionMatrix(); cam.updateMatrixWorld();
      cam.rotation.set(0, 0, 0); cam.updateMatrixWorld();
      const cx = i % cols, cy = Math.floor(i / cols);
      rt.viewport.set(cx * cw + 2, cy * ch + 2, cw - 4, ch - 4); rt.scissor.copy(rt.viewport); rt.scissorTest = true;
      r.setRenderTarget(rt); r.render(scene, cam);
      scene.remove(g);
      g.traverse((o) => { if (o.material) o.material.dispose(); });
      this.cells.push({ u0: (cx * cw + 2) / (cols * cw), v0: (cy * ch + 2) / (rows * ch), u1: ((cx + 1) * cw - 2) / (cols * cw), v1: ((cy + 1) * ch - 2) / (rows * ch), w: hw * 2, h });
    });
    rt.viewport.set(0, 0, cols * cw, rows * ch); rt.scissorTest = false;
    r.autoClear = prevAuto; r.setClearColor(prevClear, prevAlpha); r.setRenderTarget(null);
    this.atlas = rt;
  }

  _buildImpostors(game) {
    const N = this.count;
    const base = new Float32Array(N * 4 * 3), corner = new Float32Array(N * 4 * 2), uv = new Float32Array(N * 4 * 2), size = new Float32Array(N * 4 * 2), tint = new Float32Array(N * 4 * 3);
    const idx = new Uint32Array(N * 6);
    for (let i = 0; i < N; i++) {
      const c = this.cells[this.variantOf[i]], s = this.scale[i], leafy = this.variants[this.variantOf[i]].sp.leafy ? 1 : 0;
      for (let k = 0; k < 4; k++) {
        const o = i * 4 + k, cx = k === 0 || k === 3 ? -0.5 : 0.5, cy = k < 2 ? 0 : 1;
        base[o * 3] = this.pos[i * 3]; base[o * 3 + 1] = this.pos[i * 3 + 1]; base[o * 3 + 2] = this.pos[i * 3 + 2];
        corner[o * 2] = cx; corner[o * 2 + 1] = cy;
        uv[o * 2] = cx < 0 ? c.u0 : c.u1; uv[o * 2 + 1] = cy ? c.v1 : c.v0;
        size[o * 2] = c.w * s; size[o * 2 + 1] = c.h * s;
        tint[o * 3] = 0.82 + this.hue[i] * 0.3; tint[o * 3 + 1] = leafy; tint[o * 3 + 2] = this.hue[i];
      }
      idx.set([i * 4, i * 4 + 1, i * 4 + 2, i * 4, i * 4 + 2, i * 4 + 3], i * 6);
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(base, 3)); geo.setAttribute('aCorner', new THREE.BufferAttribute(corner, 2));
    geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); geo.setAttribute('aSize', new THREE.BufferAttribute(size, 2)); geo.setAttribute('aTint', new THREE.BufferAttribute(tint, 3));
    geo.setIndex(new THREE.BufferAttribute(idx, 1));
    geo.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 200, 0), 3000);
    const mat = new THREE.MeshStandardMaterial({ map: this.atlas.texture, alphaTest: 0.5, roughness: 0.9, metalness: 0, side: THREE.DoubleSide });
    mat.alphaToCoverage = true;
    const uniforms = { uLodOrigin: { value: new THREE.Vector3() }, uLodNear: { value: 200 }, uLeafTintI: { value: this.leafTint }, uLeafDropI: { value: 0 } };
    this.impUniforms = uniforms;
    mat.defines = { WH_SNOW_SCALE: '0.7', WH_NO_WET: 1 };
    mat.onBeforeCompile = (shader) => {
      injectGlobals(shader); Object.assign(shader.uniforms, uniforms);
      shader.vertexShader = shader.vertexShader
        .replace('#include <common>', '#include <common>\nattribute vec2 aCorner; attribute vec2 aSize; attribute vec3 aTint; uniform vec3 uLodOrigin; uniform float uLodNear; varying vec3 vTint; varying float vShade;')
        .replace('#include <beginnormal_vertex>', /* glsl */`
          vec3 whToCam = cameraPosition - position; whToCam.y = 0.0; whToCam = normalize(whToCam);
          vec3 whRight = vec3(whToCam.z, 0.0, -whToCam.x);
          vec3 objectNormal = normalize(whToCam * 0.45 + vec3(0.0, 0.55 + aCorner.y * 0.3, 0.0) + whRight * aCorner.x * 1.3);`)
        .replace('#include <begin_vertex>', /* glsl */`
          float whD = distance(position, uLodOrigin);
          float whOn = step(uLodNear, whD);
          vec3 transformed = position + (whRight * aCorner.x * aSize.x + vec3(0.0, aCorner.y * aSize.y, 0.0)) * whOn;
          vTint = aTint; vShade = 0.55 + 0.45 * aCorner.y;`);
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vTint; varying float vShade; uniform vec3 uLeafTintI; uniform float uLeafDropI;')
        .replace('#include <map_fragment>', /* glsl */`#include <map_fragment>
          {
            // Les petits niveaux de texture perdent de la matière : on la compense pour garder des houppiers pleins au loin.
            vec2 whTs = vec2(textureSize(map, 0));
            vec2 whDx = dFdx(vMapUv * whTs), whDy = dFdy(vMapUv * whTs);
            diffuseColor.a *= 1.0 + min(2.5, max(0.0, 0.5 * log2(max(dot(whDx, whDx), dot(whDy, whDy))))) * 0.16;
          }
          diffuseColor.rgb *= vTint.x * vShade * mix(vec3(1.0), uLeafTintI, vTint.y);
          diffuseColor.a *= 1.0 - vTint.y * uLeafDropI * 0.85;`);
    };
    mat.customProgramCacheKey = () => 'wh-impostor';
    this.impostors = new THREE.Mesh(geo, mat);
    this.impostors.frustumCulled = false; this.impostors.castShadow = false; this.impostors.receiveShadow = false; this.impostors.matrixAutoUpdate = false; this.impostors.name = 'ArbresLointains';
    this.group.add(this.impostors);
  }

  // Saison : teinte des feuillus, chute des feuilles.
  setSeason(autumn, winter) {
    this.autumn = autumn; this.winterK = winter;
    this.leafTint.setRGB(1 + autumn * 0.55, 1 - autumn * 0.12 - winter * 0.25, 1 - autumn * 0.55);
    const drop = clamp(autumn * 0.35 + winter * 0.75, 0, 0.92);
    for (const name in this.materials) if (SPECIES[name].leafy) this.materials[name].foliage.uniforms_.uLeafDrop.value = drop;
    this.impUniforms.uLeafDropI.value = drop;
  }

  update(dt) {
    const game = this.game, cam = game.camera, q = game.quality;
    const d0 = q.treeLod0, d1 = q.treeLod1, d2 = q.treeLod2;
    const cp = cam.position;
    // Liste des arbres candidats : dalles à portée, recalculée quand la caméra s'est déplacée.
    if (cp.distanceToSquared(this._candPos) > 100 || this._candRange !== d2) {
      this._candPos.copy(cp); this._candRange = d2;
      const R = d2 + 12, nC = this.chunkCount;
      let total = 0; const lists = [];
      for (let cz = Math.max(0, Math.floor((cp.z - R + EXTENT) / CHUNK)); cz <= Math.min(nC - 1, Math.floor((cp.z + R + EXTENT) / CHUNK)); cz++)
        for (let cx = Math.max(0, Math.floor((cp.x - R + EXTENT) / CHUNK)); cx <= Math.min(nC - 1, Math.floor((cp.x + R + EXTENT) / CHUNK)); cx++) { const c = this.chunks[cz * nC + cx]; if (c.length) { lists.push(c); total += c.length; } }
      if (this._cands.length < total) this._cands = new Uint32Array(total + 1024);
      let o = 0; for (const c of lists) { this._cands.set(c, o); o += c.length; }
      this._candCount = total;
    }
    cam.updateMatrixWorld(); this._pm.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse.copy(cam.matrixWorld).invert()); this._frustum.setFromProjectionMatrix(this._pm);
    for (const perLod of this.buckets) for (const b of perLod) b.n = 0;
    const d0s = d0 * d0, d1s = d1 * d1, d2s = d2 * d2, pos = this.pos, sph = this._sphere, fr = this._frustum;
    const shadowR = (game.quality.shadowFar || game.quality.shadowNear || 0) + 20, shadowR2 = shadowR * shadowR;
    const autumn = this.autumn || 0;
    for (let k = 0; k < this._candCount; k++) {
      const i = this._cands[k];
      const dx = pos[i * 3] - cp.x, dy = pos[i * 3 + 1] - cp.y, dz = pos[i * 3 + 2] - cp.z;
      const dd = dx * dx + dy * dy + dz * dz;
      if (dd >= d2s) continue;
      const variant = this.variants[this.variantOf[i]], s = this.scale[i], h = variant.height * s;
      // Hors champ : conservé seulement s'il peut projeter une ombre visible.
      sph.center.set(pos[i * 3], pos[i * 3 + 1] + h * 0.5, pos[i * 3 + 2]); sph.radius = h * 0.62 + (dd < shadowR2 ? Math.min(40, h * 1.6) : 0);
      if (!fr.intersectsSphere(sph)) continue;
      const lod = dd < d0s ? 0 : dd < d1s ? 1 : 2;
      const b = this.buckets[variant.index][lod];
      if (b.n >= CAPS[lod]) { if (lod === 2) continue; const b2 = this.buckets[variant.index][lod + 1]; if (b2.n >= CAPS[lod + 1]) continue; this._push(b2, i, variant, autumn); continue; }
      this._push(b, i, variant, autumn);
    }
    for (const perLod of this.buckets) for (const b of perLod) for (const im of b.meshes) {
      im.count = b.n; im.visible = b.n > 0;
      if (b.n) { im.instanceMatrix.clearUpdateRanges(); im.instanceMatrix.addUpdateRange(0, b.n * 16); im.instanceMatrix.needsUpdate = true; im.instanceColor.clearUpdateRanges(); im.instanceColor.addUpdateRange(0, b.n * 3); im.instanceColor.needsUpdate = true; }
    }
    this.impUniforms.uLodOrigin.value.copy(cp); this.impUniforms.uLodNear.value = d2;
    this.impostors.visible = game.quality.impostorDistance > d2;
  }

  _push(b, i, variant, autumn) {
    const n = b.n++, hue = this.hue[i];
    let r = 0.84 + hue * 0.3, g = 0.86 + hue * 0.26, bl = 0.8 + hue * 0.3;
    if (variant.sp.leafy && autumn > 0) { const k = autumn * (0.5 + hue); r *= 1 + k * 0.25; g *= 1 - k * 0.2 * hue; bl *= 1 - k * 0.3; }
    for (const im of b.meshes) {
      im.instanceMatrix.array.set(this.matrices.subarray(i * 16, i * 16 + 16), n * 16);
      const c = im.instanceColor.array; c[n * 3] = r; c[n * 3 + 1] = g; c[n * 3 + 2] = bl;
    }
  }
}
