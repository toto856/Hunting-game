// Chargement et cache des ressources (textures, modèles glTF, JSON) avec suivi de progression.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

const ASSET_ROOT = new URL('../../assets/', import.meta.url).href;

export class Assets {
  constructor(renderer, events) {
    this.renderer = renderer;
    this.events = events;
    this.total = 0;
    this.loaded = 0;
    this.failed = [];
    this._cache = new Map();
    this._pending = new Set();
    this._texLoader = new THREE.TextureLoader();
    this._gltf = new GLTFLoader();
    this._gltf.setMeshoptDecoder(MeshoptDecoder);
    this.maxAnisotropy = renderer.capabilities.getMaxAnisotropy();
    this.anisotropy = Math.min(8, this.maxAnisotropy);
  }

  url(p) { return /^(https?:|data:|blob:)/.test(p) ? p : ASSET_ROOT + p; }

  _track(promise, label) {
    this.total++;
    this.events.emit('assets:progress', this.progress());
    const tracked = promise.then(
      (v) => { this.loaded++; this.events.emit('assets:progress', this.progress()); return v; },
      (err) => { this.loaded++; this.failed.push(label); console.warn('[assets] échec :', label, err && err.message); this.events.emit('assets:progress', this.progress()); throw err; },
    );
    this._pending.add(tracked);
    const off = () => this._pending.delete(tracked);
    tracked.then(off, off);
    return tracked;
  }

  // Attend la fin de tous les chargements en cours (réussis ou non).
  async settled() { while (this._pending.size) await Promise.allSettled([...this._pending]); }

  progress() { return { loaded: this.loaded, total: this.total, ratio: this.total ? this.loaded / this.total : 1 }; }

  // Texture renvoyée immédiatement, remplie au chargement.
  // opts : { srgb, repeat: [u,v] | n, wrap, flipY, aniso, mipmaps }
  texture(p, opts = {}) {
    const key = 'tex:' + p + JSON.stringify(opts);
    if (this._cache.has(key)) return this._cache.get(key);
    let done, fail;
    const promise = new Promise((res, rej) => { done = res; fail = rej; });
    const tex = this._texLoader.load(this.url(p), () => done(), undefined, () => fail(new Error('image introuvable')));
    this._applyTexOpts(tex, opts);
    this._cache.set(key, tex);
    this._track(promise, p).catch(() => {});
    return tex;
  }

  textureAsync(p, opts = {}) {
    const key = 'texa:' + p + JSON.stringify(opts);
    if (!this._cache.has(key)) {
      this._cache.set(key, this._track(new Promise((res, rej) => {
        this._texLoader.load(this.url(p), (tex) => { this._applyTexOpts(tex, opts); res(tex); }, undefined, rej);
      }), p));
    }
    return this._cache.get(key);
  }

  _applyTexOpts(tex, opts) {
    if (opts.srgb) tex.colorSpace = THREE.SRGBColorSpace;
    const wrap = opts.wrap === 'clamp' ? THREE.ClampToEdgeWrapping : THREE.RepeatWrapping;
    tex.wrapS = tex.wrapT = wrap;
    if (opts.repeat) { const r = Array.isArray(opts.repeat) ? opts.repeat : [opts.repeat, opts.repeat]; tex.repeat.set(r[0], r[1]); }
    if (opts.flipY !== undefined) tex.flipY = opts.flipY;
    tex.anisotropy = opts.aniso || this.anisotropy;
    if (opts.mipmaps === false) { tex.generateMipmaps = false; tex.minFilter = THREE.LinearFilter; }
    return tex;
  }

  // Image décodée (pour composer des textures sur canvas ou lire des pixels).
  image(p) {
    const key = 'img:' + p;
    if (!this._cache.has(key)) {
      this._cache.set(key, this._track(new Promise((res, rej) => {
        const img = new Image();
        img.onload = () => res(img); img.onerror = () => rej(new Error('image introuvable : ' + p));
        img.src = this.url(p);
      }), p));
    }
    return this._cache.get(key);
  }

  // Pixels RGBA d'une image, redimensionnée si besoin.
  async pixels(p, size) {
    const img = await this.image(p);
    const w = size || img.naturalWidth, h = size || img.naturalHeight;
    const c = document.createElement('canvas'); c.width = w; c.height = h;
    const ctx = c.getContext('2d', { willReadFrequently: true });
    ctx.drawImage(img, 0, 0, w, h);
    return ctx.getImageData(0, 0, w, h);
  }

  gltf(p) {
    const key = 'gltf:' + p;
    if (!this._cache.has(key)) {
      this._cache.set(key, this._track(new Promise((res, rej) => this._gltf.load(this.url(p), (g) => { softenSheen(g.scene); res(g); }, undefined, rej)), p));
    }
    return this._cache.get(key);
  }

  json(p) {
    const key = 'json:' + p;
    if (!this._cache.has(key)) this._cache.set(key, this._track(fetch(this.url(p)).then((r) => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }), p));
    return this._cache.get(key);
  }
}

// Pelages : le lobe de duvet (sheen) du moteur est plus vif en plein soleil que dans le rendu de référence ;
// on l'adoucit une fois pour toutes au chargement, sinon les robes claires virent au blanc.
const SHEEN_GAIN = 0.45;
function softenSheen(root) {
  const seen = new Set();
  root.traverse((o) => {
    const m = o.material;
    if (!m || seen.has(m) || !(m.sheen > 0)) return;
    seen.add(m); m.sheen = SHEEN_GAIN;
  });
}
