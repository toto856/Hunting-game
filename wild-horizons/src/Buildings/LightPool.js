// Éclairage artificiel : beaucoup de sources déclarées, peu de lumières réelles.
// Un nombre fixe de THREE.PointLight est attribué à chaque image aux sources les plus proches de la caméra
// (changer le nombre de lumières recompilerait tous les matériaux).
// Les sources d'intérieur (indoor: true) n'éclairent presque pas les matériaux d'extérieur : voir WorldShading.
import * as THREE from 'three';
import { damp } from '../Core/MathUtil.js';

const _c = new THREE.Vector3();
const SIZES = [2, 3, 4, 5, 6, 8, 8];

export class LightPool {
  constructor() { this.sources = []; this.pool = []; this.local = 0; }

  init(game) {
    const q = game.config.quality || {};
    const n = SIZES[Math.max(0, Math.min(SIZES.length - 1, (q.shadows | 0) + ((q.postfx | 0) > 2 ? 1 : 0)))];
    for (let i = 0; i < n; i++) { const l = new THREE.PointLight(0xffffff, 0, 10, 2); l.castShadow = false; l.userData.src = null; game.scene.add(l); this.pool.push(l); }
  }

  // def : { pos: Vector3, color: Color, intensity (cd), range (m), on, indoor, flicker (0..1) }
  add(def) {
    const s = { color: new THREE.Color(1, 0.85, 0.65), intensity: 8, range: 8, on: true, indoor: true, flicker: 0, level: 0, _w: 0, seed: Math.random() * 100, ...def };
    this.sources.push(s); return s;
  }
  remove(s) { const i = this.sources.indexOf(s); if (i >= 0) this.sources.splice(i, 1); }

  update(dt, rdt) {
    const game = this.game;
    _c.setFromMatrixPosition(game.camera.matrixWorld);
    let local = 0;
    for (const s of this.sources) {
      s.level = Math.abs(s.level - (s.on ? 1 : 0)) < 0.004 ? (s.on ? 1 : 0) : damp(s.level, s.on ? 1 : 0, 9, rdt);
      if (s.level <= 0) { s._w = 0; continue; }
      const d = s.pos.distanceTo(_c);
      const fade = d > 110 ? 0 : d > 70 ? 1 - (d - 70) / 40 : 1;
      s._fade = fade;
      s._w = s.level * fade * s.intensity / (1 + (d * d) / (s.range * s.range));
      if (d < s.range) local += s.level * s.intensity / Math.max(d * d, 2.5);
    }
    this.local = local;
    // Adaptation de l'œil : près d'une lumière artificielle, l'exposition de nuit redescend.
    if (game.env) game.env.artificial = damp(game.env.artificial || 0, Math.min(1, local / 1.4 + (game.env.lampAdapt || 0) + (game.env.headAdapt || 0)), 2.5, rdt);
    const order = this.sources.filter((s) => s._w > 0).sort((a, b) => b._w - a._w);
    for (let i = 0; i < this.pool.length; i++) {
      const l = this.pool[i], s = order[i];
      if (!s) { l.intensity = 0; continue; }
      let k = s.level * s._fade;
      if (s.flicker) k *= 1 - s.flicker * (0.5 + 0.3 * Math.sin(game.time * 11.3 + s.seed) + 0.2 * Math.sin(game.time * 23.7 + s.seed * 2.1));
      l.position.copy(s.pos); l.color.copy(s.color); l.intensity = s.intensity * k; l.distance = s.range;
      l.decay = s.indoor ? 2.002 : 2;      // marqueur lu par le shader
    }
  }
}
