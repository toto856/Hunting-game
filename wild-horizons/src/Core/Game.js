// Cœur du jeu : moteur de rendu, boucle, registre des systèmes, états.
import * as THREE from 'three';
import { Events } from './Events.js';
import { Input } from './Input.js';
import { Config, qualityValues } from './Config.js';
import { Assets } from './Assets.js';

export const FIXED_STEP = 1 / 60;

export class Game {
  constructor(canvas) {
    this.canvas = canvas;
    this.events = new Events();
    this.config = new Config(this.events);
    this.quality = qualityValues(this.config.quality);

    const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, powerPreference: 'high-performance', stencil: false });
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.NoToneMapping; // le tone mapping est fait en post-traitement
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    renderer.info.autoReset = false;
    this.renderer = renderer;
    this.gpu = this._gpuName();

    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(this.config.data.fov, 16 / 9, 0.12, 12000);
    this.camera.rotation.order = 'YXZ';
    this.scene.add(this.camera);

    this.input = new Input(canvas, this.events);
    this.input.sensitivity = this.config.controls.sensitivity;
    this.input.invertY = this.config.controls.invertY;
    if (this.config.controls.layout !== 'auto') this.input.setLayout(this.config.controls.layout);
    this.input.applyCustom(this.config.controls.custom);
    this.assets = new Assets(renderer, this.events);
    this.assets.anisotropy = Math.min(this.quality.anisotropy, this.assets.maxAnisotropy);

    this.systems = new Map();
    this._ordered = [];
    this.state = 'loading'; // loading | menu | playing | paused
    this.uiOpen = 0;        // nombre de panneaux d'interface ouverts (téléphone, inventaire…)
    this.time = 0;          // secondes réelles de jeu écoulées
    this.frame = 0;
    this.timeScale = 1;     // 0 = monde figé (mode photo)
    this._acc = 0;
    this._last = 0;
    this.fps = 60;
    this.errors = [];
    this.pipeline = null;   // post-traitement (Lighting/PostFX)

    this.events.on('config:quality', (q) => { this.quality = qualityValues(q); this.assets.anisotropy = Math.min(this.quality.anisotropy, this.assets.maxAnisotropy); this.resize(); });
    this.events.on('config:controls', (c) => { this.input.sensitivity = c.sensitivity; this.input.invertY = c.invertY; });
    this.events.on('input:rebind', ({ custom }) => this.config.set('controls.custom', custom));
    window.addEventListener('resize', () => this.resize());
    window.addEventListener('error', (e) => this._reportError(e.error || e.message));
    window.addEventListener('unhandledrejection', (e) => this._reportError(e.reason));
    this.resize();
  }

  _gpuName() {
    try {
      const gl = this.renderer.getContext();
      const ext = gl.getExtension('WEBGL_debug_renderer_info');
      return ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : 'inconnu';
    } catch { return 'inconnu'; }
  }

  _reportError(err) {
    const msg = err && err.stack ? err.stack : String(err);
    if (this.errors.length < 50) this.errors.push(msg);
    this.events.emit('game:error', msg);
  }

  // Ajoute un système. Méthodes optionnelles : init(game) asynchrone, update(dt),
  // fixedUpdate(h), lateUpdate(dt), serialize(), deserialize(data), onQuality(q).
  addSystem(name, system, order = 100) {
    system.game = this;
    this.systems.set(name, system);
    this._ordered.push({ name, system, order });
    this._ordered.sort((a, b) => a.order - b.order);
    this[name] = this[name] || system;
    return system;
  }

  sys(name) { return this.systems.get(name); }

  async initSystems(onStep) {
    for (const { name, system } of [...this._ordered]) {
      if (system._inited || !system.init) { system._inited = true; continue; }
      if (onStep) onStep(name);
      await system.init(this);
      system._inited = true;
      await new Promise((r) => setTimeout(r, 0));
    }
  }

  resize() {
    const w = window.innerWidth, h = window.innerHeight;
    this.width = w; this.height = h;
    const pr = Math.min(window.devicePixelRatio || 1, 2) * (this.quality.pixelRatio || 1) * (this.dynamicScale || 1);
    this.renderer.setPixelRatio(Math.max(0.35, Math.min(pr, 3)));
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    this.events.emit('game:resize', { w, h, pixelRatio: this.renderer.getPixelRatio() });
  }

  setState(state) {
    if (state === this.state) return;
    const prev = this.state;
    this.state = state;
    this.events.emit('game:state', { state, prev });
  }

  get playing() { return this.state === 'playing'; }
  // Le monde avance-t-il ? (pas en pause, pas dans le menu de pause)
  get simulating() { return this.state === 'playing' || this.state === 'menu'; }
  // Le joueur contrôle-t-il son personnage ? (pas de panneau ouvert)
  get controlling() { return this.state === 'playing' && this.uiOpen === 0; }

  openUI() { this.uiOpen++; this.input.setContext('ui'); this.input.exitLock(); this.events.emit('ui:open', this.uiOpen); }
  closeUI() {
    this.uiOpen = Math.max(0, this.uiOpen - 1);
    if (this.uiOpen === 0 && this.state === 'playing') { this.events.emit('ui:allclosed'); this.input.requestLock(); }
    this.events.emit('ui:close', this.uiOpen);
  }

  start() {
    this._last = performance.now();
    const loop = (now) => {
      this._raf = requestAnimationFrame(loop);
      let dt = (now - this._last) / 1000;
      this._last = now;
      if (dt > 0.1) dt = 0.1; // onglet en arrière-plan, gros à-coup
      this.tick(dt);
    };
    this._raf = requestAnimationFrame(loop);
  }

  stop() { cancelAnimationFrame(this._raf); }

  tick(dt) {
    this.frame++;
    this.fps += (1 / Math.max(dt, 1e-4) - this.fps) * 0.05;
    this.input.beginFrame();
    const sim = this.simulating;
    const sdt = sim ? dt * this.timeScale : 0;
    try {
      if (sim) {
        this.time += sdt;
        this._acc += sdt;
        let steps = 0;
        while (this._acc >= FIXED_STEP && steps < 5) {
          for (const { system } of this._ordered) if (system._inited && system.fixedUpdate) system.fixedUpdate(FIXED_STEP);
          this._acc -= FIXED_STEP; steps++;
        }
        if (steps === 5) this._acc = 0;
      }
      for (const { system } of this._ordered) if (system._inited && system.update) system.update(sdt, dt);
      for (const { system } of this._ordered) if (system._inited && system.lateUpdate) system.lateUpdate(sdt, dt);
      this.renderer.info.reset();
      if (this.pipeline) this.pipeline.render(dt);
      else this.renderer.render(this.scene, this.camera);
    } catch (err) {
      this._reportError(err);
    }
    this.input.endFrame();
  }

  // Sauvegarde : chaque système fournit son état.
  serialize() {
    const out = {};
    for (const { name, system } of this._ordered) if (system.serialize) { try { out[name] = system.serialize(); } catch (e) { console.warn('[sauvegarde]', name, e); } }
    return out;
  }

  deserialize(data) {
    for (const { name, system } of this._ordered) if (system.deserialize && data && data[name] !== undefined) { try { system.deserialize(data[name]); } catch (e) { console.warn('[chargement]', name, e); } }
  }
}
