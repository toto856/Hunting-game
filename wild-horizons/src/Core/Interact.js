// Interactions contextuelles : « [E] Ouvrir la porte ».
// Tout système peut déclarer un point d'interaction ; celui que le joueur vise de près
// est proposé à l'écran et déclenché par la touche d'interaction.
import * as THREE from 'three';

export class Interact {
  constructor() { this.items = new Set(); this.current = null; this.holdT = 0; this.enabled = true; }

  // def : { pos: Vector3 | () => Vector3, radius (portée, m), label: string | () => string, action(ctx),
  //         hold (s, optionnel), enabled: () => bool, secondaryLabel, secondary(ctx), aim (tolérance d'angle, rad), priority, context: 'foot' | 'vehicle' | 'any' }
  add(def) {
    const it = { radius: 2.3, aim: 0.42, priority: 0, context: 'foot', ...def };
    this.items.add(it);
    return it;
  }
  remove(it) { this.items.delete(it); if (this.current === it) this.current = null; }

  update(dt, rdt) {
    const game = this.game;
    const prev = this.current;
    this.current = null;
    if (!this.enabled || !game.controlling) { if (prev) game.events.emit('interact:target', null); return; }
    const cam = game.camera, ctx = game.input.context;
    _o.setFromMatrixPosition(cam.matrixWorld); _d.set(0, 0, -1).transformDirection(cam.matrixWorld);
    const ref = game.player && game.player.mode === 'tp' && !game.player.driving ? game.player.headPosition(_h) : _o;
    let best = null, bestScore = Infinity;
    for (const it of this.items) {
      if (it.context !== 'any' && it.context !== ctx) continue;
      if (it.enabled && !it.enabled()) continue;
      const p = typeof it.pos === 'function' ? it.pos() : it.pos;
      if (!p) continue;
      const dist = p.distanceTo(ref);
      if (dist > it.radius) continue;
      _t.subVectors(p, _o); const len = _t.length();
      const ang = len < 0.35 ? 0 : Math.acos(Math.min(1, Math.max(-1, _t.dot(_d) / len)));
      if (ang > it.aim + 0.25 / Math.max(0.4, len)) continue;
      const score = ang * 2.2 + dist * 0.25 - it.priority;
      if (score < bestScore) { bestScore = score; best = it; }
    }
    this.current = best;
    if (best !== prev) { this.holdT = 0; game.events.emit('interact:target', best); }
    if (!best) return;
    const input = game.input, key = ctx === 'vehicle' ? 'interact' : 'interact';
    if (best.hold) {
      if (input.down(key)) { this.holdT += rdt; if (this.holdT >= best.hold) { this.holdT = 0; this._fire(best, 'action'); } }
      else this.holdT = 0;
    } else if (input.pressed(key)) this._fire(best, 'action');
    if (best.secondary && ctx === 'foot' && input.pressed('secondary')) this._fire(best, 'secondary');
  }

  _fire(it, which) {
    try { it[which]({ game: this.game, player: this.game.player, item: it }); }
    catch (e) { console.error('[interaction]', e); }
    this.game.events.emit('interact:done', { item: it, which });
  }

  labelOf(it) { return typeof it.label === 'function' ? it.label() : it.label; }
  secondaryLabelOf(it) { return it.secondary ? (typeof it.secondaryLabel === 'function' ? it.secondaryLabel() : it.secondaryLabel) : null; }
}
const _o = new THREE.Vector3(), _d = new THREE.Vector3(), _t = new THREE.Vector3(), _h = new THREE.Vector3();
