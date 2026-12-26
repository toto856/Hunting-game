// Terrain : dalles à niveaux de détail autour de la caméra + relief lointain.
// Le matériau mélange dix couches photographiques (tableaux de textures) d'après
// les cartes de biomes, la pente, l'altitude, les routes et la météo.
import * as THREE from 'three';
import { injectGlobals } from '../Lighting/WorldShading.js';
import { FAR } from '../World/WorldGen.js';

export const LAYERS = ['grass', 'forest', 'leaves', 'dirt', 'rock', 'gravel', 'pebbles', 'mud', 'snow', 'asphalt'];
const CHUNK = 128;
const STEPS = [2, 4, 8, 16];

const TERRAIN_PARS = /* glsl */`
precision highp sampler2DArray;
uniform sampler2DArray uLayersD; uniform sampler2DArray uLayersN;
uniform sampler2D uControl; uniform sampler2D uBiome; uniform sampler2D uField; uniform sampler2D uNormalTex;
uniform vec4 uTerrain;   // demi-taille, taille, résolution, maille
uniform vec4 uSeason;    // feuilles mortes, jaunissement de l'herbe, verdeur, -
uniform vec3 uShadowFade; // début, fin de la portée des ombres, intensité de l'ombre de canopée lointaine
vec3 whTN; float whTRough; float whTAO;
vec4 whLayer(sampler2DArray t, float layer, vec2 p, float dist, float scaleNear, float scaleFar) {
  vec2 a = p / scaleNear, b = p / scaleFar;
  float k = smoothstep(26.0, 80.0, dist);
  vec4 c = vec4(0.0);
  if (k < 0.999) c += textureGrad(t, vec3(a, layer), dFdx(a), dFdy(a)) * (1.0 - k);
  if (k > 0.001) c += textureGrad(t, vec3(b, layer), dFdx(b), dFdy(b)) * k;
  return c;
}
// Roche : projection sur trois axes, pour que les parois raides ne soient pas étirées.
vec4 whRock(sampler2DArray t, vec3 wp, vec3 nw, float dist) {
  vec3 w = abs(nw); w = w * w * w; w /= (w.x + w.y + w.z);
  vec4 c = whLayer(t, 4.0, wp.xz, dist, 7.0, 41.0) * w.y;
  vec2 a = wp.zy / 9.0, b = wp.xy / 9.0;
  if (w.x > 0.02) c += textureGrad(t, vec3(a, 4.0), dFdx(a), dFdy(a)) * w.x; else c += c * (w.x / max(w.y, 0.001));
  if (w.z > 0.02) c += textureGrad(t, vec3(b, 4.0), dFdx(b), dFdy(b)) * w.z; else c += c * (w.z / max(w.y, 0.001));
  return c;
}
`;

const TERRAIN_MAP = /* glsl */`
{
  vec3 wp = vWhWorld;
  float dist = length(wp - cameraPosition);
  vec2 guv = (wp.xz + uTerrain.x) / uTerrain.y;
  vec2 fuv = (wp.xz + uTerrain.x) / (uTerrain.z * uTerrain.w) + 0.5 / uTerrain.z;
  #ifdef WH_FAR
    vec3 Nw = normalize(vWhNormal);
    float inZone = 0.0;
    vec4 ctrl = vec4(0.0, 0.62, 0.0, 0.0); vec4 bio = vec4(0.3, 0.0, 0.0, 0.0); vec4 field = vec4(wp.y, 200.0, 20.0, 0.0); vec4 nt = vec4(0.0);
  #else
    vec4 nt = texture2D(uNormalTex, fuv);
    vec3 Nw = vec3(nt.x * 2.0 - 1.0, 0.0, nt.y * 2.0 - 1.0); Nw.y = sqrt(max(0.02, 1.0 - Nw.x * Nw.x - Nw.z * Nw.z));
    vec4 ctrl = texture2D(uControl, guv); vec4 bio = texture2D(uBiome, guv); vec4 field = texture2D(uField, fuv);
  #endif
  vec4 nz = texture2D(uWhNoise, wp.xz * 0.0041);
  vec4 nz2 = texture2D(uWhNoise, wp.xz * 0.031);
  float slope = 1.0 - Nw.y;
  float alt = wp.y;
  #ifdef WH_FAR
    ctrl.g = smoothstep(0.38, 0.6, nz.r * 0.7 + texture2D(uWhNoise, wp.xz * 0.0009).g * 0.5) * (1.0 - smoothstep(250.0, 340.0, alt + nz.g * 40.0)) * (1.0 - smoothstep(0.32, 0.5, slope));
  #endif
  // --- Poids des couches (ordre de superposition) ---
  float wForest = smoothstep(0.16, 0.5, ctrl.g + (nz2.r - 0.5) * 0.25);
  float wLeaves = wForest * smoothstep(0.74 - uSeason.x * 0.5, 0.94 - uSeason.x * 0.45, nz2.g + nz.b * 0.25) * (0.2 + 0.8 * uSeason.x);
  float wMud = smoothstep(0.35, 0.8, ctrl.b + (nz2.r - 0.5) * 0.3) * (1.0 - ctrl.a) * smoothstep(8.0, 0.0, alt) + bio.g * 0.7;
  float wDirt = smoothstep(0.25, 0.7, ctrl.r + (nz2.b - 0.5) * 0.3);
  float wGravel = smoothstep(0.3, 0.72, ctrl.a + (nz2.g - 0.5) * 0.3);
  float wPebble = max(smoothstep(0.3, 0.6, bio.a), smoothstep(0.4, -0.5, alt) * step(alt, 1.0));
  float wRock = smoothstep(0.2, 0.36, slope + (nz2.r - 0.5) * 0.1 + smoothstep(300.0, 420.0, alt) * 0.12);
  float wSnow = smoothstep(372.0, 420.0, alt + nz.r * 60.0 - 30.0) * smoothstep(0.5, 0.25, slope + (nz2.g - 0.5) * 0.15);
  float lat = abs(field.b), hw = field.a;
  float fw = fwidth(field.b) + 0.01;
  float wAsphalt = hw > 0.5 ? 1.0 - smoothstep(hw - fw, hw + fw, lat + (nz2.b - 0.5) * 0.12) : 0.0;

  vec2 p = wp.xz;
  vec4 d = whLayer(uLayersD, 0.0, p, dist, 3.4, 23.0); vec4 n = whLayer(uLayersN, 0.0, p, dist, 3.4, 23.0);
  // L'herbe change de teinte avec la saison et selon de grandes plages de bruit.
  d.rgb *= mix(vec3(0.80, 1.12, 0.70), vec3(1.12, 1.18, 0.80), nz.g) * mix(vec3(1.0), vec3(1.5, 1.22, 0.8), uSeason.y);
  #define WH_MIX(idx, w, sn, sf) if ((w) > 0.004) { vec4 dd = whLayer(uLayersD, idx, p, dist, sn, sf); vec4 nn = whLayer(uLayersN, idx, p, dist, sn, sf); float ww = clamp(w, 0.0, 1.0); ww = smoothstep(0.0, 1.0, clamp((ww - 0.5) * 1.8 + 0.5 + (dot(dd.rgb, vec3(0.33)) - dot(d.rgb, vec3(0.33))) * 0.8 * (1.0 - abs(ww * 2.0 - 1.0)), 0.0, 1.0)); d = mix(d, dd, ww); n = mix(n, nn, ww); }
  WH_MIX(1.0, wForest, 3.1, 21.0)
  WH_MIX(2.0, wLeaves, 2.6, 17.0)
  WH_MIX(7.0, wMud, 3.0, 19.0)
  WH_MIX(3.0, wDirt, 3.2, 20.0)
  WH_MIX(5.0, wGravel, 2.4, 15.0)
  WH_MIX(6.0, wPebble, 2.2, 13.0)
  if (wRock > 0.004) {
    vec4 dd = whRock(uLayersD, wp, Nw, dist); vec4 nn = whRock(uLayersN, wp, Nw, dist);
    dd.rgb *= (0.78 + 0.4 * nz.b);
    float ww = clamp(wRock, 0.0, 1.0); ww = smoothstep(0.0, 1.0, clamp((ww - 0.5) * 1.8 + 0.5 + (dot(dd.rgb, vec3(0.33)) - dot(d.rgb, vec3(0.33))) * 0.8 * (1.0 - abs(ww * 2.0 - 1.0)), 0.0, 1.0));
    d = mix(d, dd, ww); n = mix(n, nn, ww);
  }
  WH_MIX(8.0, wSnow, 4.0, 26.0)
  if (wAsphalt > 0.004) {
    vec4 dd = whLayer(uLayersD, 9.0, p, dist, 4.2, 4.2); vec4 nn = whLayer(uLayersN, 9.0, p, dist, 4.2, 4.2);
    dd.rgb *= 0.62 + 0.14 * nz2.r;
    // Marquage : lignes de rive et pointillés d'axe, usés par endroits.
    float wear = smoothstep(0.25, 0.6, nz2.g + nz2.b * 0.4);
    float edge = 1.0 - smoothstep(0.055, 0.055 + fw, abs(lat - (hw - 0.3)));
    float dash = step(0.707, nt.b * 2.0 - 1.0) * (1.0 - smoothstep(0.06, 0.06 + fw, lat)) * step(3.0, hw);
    float paint = max(edge, dash) * (0.55 + 0.45 * wear);
    dd.rgb = mix(dd.rgb, vec3(0.78, 0.77, 0.72), paint * 0.92);
    nn.b = mix(nn.b, 0.6, paint);
    d = mix(d, dd, wAsphalt); n = mix(n, nn, wAsphalt);
  }
  // Variation à grande échelle, pour casser la répétition vue de loin.
  d.rgb *= 0.86 + 0.28 * nz.r;
  // Sous-bois lointain : la canopée fait de l'ombre que la carte d'ombres ne couvre plus.
  float canopy = ctrl.g * smoothstep(uShadowFade.x, uShadowFade.y, dist) * uShadowFade.z;
  d.rgb *= 1.0 - canopy * 0.55;
  // Rivage mouillé et flaques.
  float shore = smoothstep(0.5, 0.02, alt) * step(-0.3, alt);
  float flat_ = smoothstep(0.985, 0.998, Nw.y);
  float puddle = uWhWet.w * flat_ * smoothstep(0.52, 0.68, nz2.r * 0.6 + nz.b * 0.5) * max(max(wDirt, wAsphalt), wMud) ;
  float wetness = clamp(shore * 0.8 + puddle, 0.0, 1.0);
  d.rgb *= mix(1.0, 0.55, wetness);
  float rough = mix(n.b, 0.06, puddle);
  rough = mix(rough, 0.3, shore * 0.6);
  vec2 nxy = (n.rg * 2.0 - 1.0) * mix(1.0, 0.05, puddle) * mix(1.0, 0.55, smoothstep(40.0, 220.0, dist));
  whTN = normalize(Nw + vec3(nxy.x, 0.0, -nxy.y) * 0.9);
  whTRough = clamp(rough, 0.04, 1.0);
  diffuseColor.rgb = d.rgb;
}
`;

export class Terrain {
  constructor() { this.chunks = []; this.group = new THREE.Group(); this.group.name = 'Terrain'; this._geo = new Map(); }

  async init(game) {
    const world = game.world;
    this.world = world;
    game.scene.add(this.group);
    await this._loadLayers(game);
    this.material = this._makeMaterial(false);
    this.farMaterial = this._makeMaterial(true);
    const n = world.size / CHUNK;
    for (let cz = 0; cz < n; cz++) for (let cx = 0; cx < n; cx++) {
      const x0 = -world.half + cx * CHUNK, z0 = -world.half + cz * CHUNK;
      let minY = 1e9, maxY = -1e9;
      const i0 = cx * (CHUNK / world.cell), j0 = cz * (CHUNK / world.cell), m = CHUNK / world.cell;
      for (let j = 0; j <= m; j += 4) for (let i = 0; i <= m; i += 4) { const h = world.heights[(j0 + j) * world.res + i0 + i]; if (h < minY) minY = h; if (h > maxY) maxY = h; }
      const mesh = new THREE.Mesh(undefined, this.material);
      mesh.receiveShadow = true; mesh.castShadow = false; mesh.matrixAutoUpdate = false; mesh.frustumCulled = true;
      mesh.userData = { cx, cz, x0, z0, lod: -1, minY, maxY, center: new THREE.Vector3(x0 + CHUNK / 2, (minY + maxY) / 2, z0 + CHUNK / 2) };
      this.chunks.push(mesh); this.group.add(mesh);
    }
    this._buildFar(game);
    this._lastCam = new THREE.Vector3(1e9, 0, 0);
    this.update(0, 0, true);
    game.events.on('config:quality', () => this._applyQuality(game));
    this._applyQuality(game);
  }

  _applyQuality(game) {
    const a = game.assets.anisotropy;
    for (const t of [this.layersD, this.layersN]) if (t && t.anisotropy !== a) { t.anisotropy = a; t.needsUpdate = true; }
    const q = game.quality;
    this.material.uniforms_.uShadowFade.value.set(Math.max(20, q.shadowNear * 0.8), Math.max(40, q.shadowNear * 1.25), q.shadowSize ? 1 : 0.6);
  }

  async _loadLayers(game) {
    const size = game.quality.anisotropy >= 4 ? 1024 : 512;
    const L = LAYERS.length;
    const dData = new Uint8Array(size * size * 4 * L), nData = new Uint8Array(size * size * 4 * L);
    await Promise.all(LAYERS.map(async (name, i) => {
      const [dimg, nimg] = await Promise.all([game.assets.pixels(`textures/terrain/${name}_diff.webp`, size), game.assets.pixels(`textures/terrain/${name}_nr.webp`, size)]);
      dData.set(dimg.data, i * size * size * 4); nData.set(nimg.data, i * size * size * 4);
    }));
    const mk = (data, srgb) => {
      const t = new THREE.DataArrayTexture(data, size, size, L);
      t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
      t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter;
      t.generateMipmaps = true; t.anisotropy = game.assets.anisotropy; t.needsUpdate = true; return t;
    };
    this.layersD = mk(dData, true); this.layersN = mk(nData, false);
  }

  _makeMaterial(far) {
    const w = this.world;
    const mat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 1, metalness: 0, fog: true });
    const uniforms = {
      uLayersD: { value: this.layersD }, uLayersN: { value: this.layersN },
      uControl: { value: w.controlTex }, uBiome: { value: w.biomeTex }, uField: { value: w.fieldTex }, uNormalTex: { value: w.normalTex },
      uTerrain: { value: new THREE.Vector4(w.half, w.size, w.res, w.cell) },
      uSeason: this.material ? this.material.uniforms_.uSeason : { value: new THREE.Vector4(0.6, 0.3, 1, 0) },
      uShadowFade: this.material ? this.material.uniforms_.uShadowFade : { value: new THREE.Vector3(45, 70, 1) },
    };
    mat.uniforms_ = uniforms;
    mat.defines = far ? { WH_FAR: 1, WH_NO_WET: 1 } : {};
    mat.onBeforeCompile = (shader) => {
      injectGlobals(shader); Object.assign(shader.uniforms, uniforms);
      if (far) shader.vertexShader = shader.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWhNormal;').replace('#include <fog_vertex>', '#include <fog_vertex>\nvWhNormal = normal;');
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', '#include <common>\n' + (far ? 'varying vec3 vWhNormal;\n' : ''))
        .replace('#include <fog_pars_fragment>', '#include <fog_pars_fragment>\n' + TERRAIN_PARS)
        .replace('#include <map_fragment>', TERRAIN_MAP)
        .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = whTRough;')
        .replace('#include <normal_fragment_maps>', 'normal = normalize( ( viewMatrix * vec4( whTN, 0.0 ) ).xyz );');
    };
    mat.customProgramCacheKey = () => 'wh-terrain-' + (far ? 'far' : 'near');
    return mat;
  }

  // Géométrie d'une dalle pour un pas donné, avec une jupe qui masque les raccords.
  _geometry(mesh, lod) {
    const key = mesh.userData.cx + ',' + mesh.userData.cz + ',' + lod;
    let geo = this._geo.get(key);
    if (geo) return geo;
    const w = this.world, step = STEPS[lod], n = CHUNK / step, s = step / w.cell;
    const { x0, z0, cx, cz } = mesh.userData;
    const i0 = cx * (CHUNK / w.cell), j0 = cz * (CHUNK / w.cell);
    const side = n + 1, skirt = side * 4;
    const pos = new Float32Array((side * side + skirt) * 3);
    let k = 0;
    for (let j = 0; j <= n; j++) for (let i = 0; i <= n; i++) {
      pos[k++] = x0 + i * step; pos[k++] = w.heights[(j0 + j * s) * w.res + i0 + i * s]; pos[k++] = z0 + j * step;
    }
    const idx = [];
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
      const a = j * side + i, b = a + 1, c = a + side, d = c + 1;
      idx.push(a, c, b, b, c, d);
    }
    const drop = step * 1.6 + 0.5;
    const edge = (get, flip) => {
      const base = k / 3;
      for (let t = 0; t <= n; t++) { const v = get(t); pos[k++] = pos[v * 3]; pos[k++] = pos[v * 3 + 1] - drop; pos[k++] = pos[v * 3 + 2]; }
      for (let t = 0; t < n; t++) { const a = get(t), b = get(t + 1), c = base + t, d = base + t + 1; if (flip) idx.push(a, c, b, b, c, d); else idx.push(a, b, c, b, d, c); }
    };
    edge((t) => t, false); edge((t) => n * side + t, true); edge((t) => t * side, true); edge((t) => t * side + n, false);
    geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    geo.setIndex(side * side + skirt > 65535 ? new THREE.Uint32BufferAttribute(idx, 1) : new THREE.Uint16BufferAttribute(idx, 1));
    // Les normales viennent d'une texture : un attribut constant suffit.
    const nrm = new Float32Array(pos.length); for (let i = 1; i < nrm.length; i += 3) nrm[i] = 1;
    geo.setAttribute('normal', new THREE.BufferAttribute(nrm, 3));
    const u = mesh.userData;
    geo.boundingSphere = new THREE.Sphere(u.center, Math.hypot(CHUNK * 0.71, (u.maxY - u.minY) / 2 + 4));
    geo.boundingBox = new THREE.Box3(new THREE.Vector3(x0, u.minY - drop, z0), new THREE.Vector3(x0 + CHUNK, u.maxY, z0 + CHUNK));
    this._geo.set(key, geo);
    return geo;
  }

  _buildFar(game) {
    const w = this.world, n = FAR.res, step = (FAR.half * 2) / (n - 1);
    const geo = new THREE.PlaneGeometry(FAR.half * 2, FAR.half * 2, n - 1, n - 1);
    geo.rotateX(-Math.PI / 2);
    const pos = geo.attributes.position;
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) pos.setY(j * n + i, w.far[j * n + i]);
    geo.computeVertexNormals();
    const mesh = new THREE.Mesh(geo, this.farMaterial);
    mesh.receiveShadow = false; mesh.matrixAutoUpdate = false; mesh.frustumCulled = false; mesh.renderOrder = -5;
    mesh.name = 'ReliefLointain';
    this.far = mesh; this.group.add(mesh);
    this.farStep = step;
  }

  setSeason(leaves, yellow) { this.material.uniforms_.uSeason.value.set(leaves, yellow, 1, 0); }

  update(dt, rdt, force = false) {
    const cam = this.game.camera.position;
    if (!force && cam.distanceToSquared(this._lastCam) < 36) return;
    this._lastCam.copy(cam);
    const bias = this.game.quality.viewDistance < 2000 ? 0.7 : 1;
    for (const mesh of this.chunks) {
      const u = mesh.userData;
      const dx = Math.max(0, Math.abs(cam.x - u.center.x) - CHUNK / 2), dz = Math.max(0, Math.abs(cam.z - u.center.z) - CHUNK / 2);
      const dy = Math.max(0, cam.y - u.maxY);
      const d = Math.hypot(dx, dz, dy * 0.6);
      const lod = d < 90 * bias ? 0 : d < 300 * bias ? 1 : d < 700 * bias ? 2 : 3;
      if (lod !== u.lod) { u.lod = lod; mesh.geometry = this._geometry(mesh, lod); }
    }
  }
}
