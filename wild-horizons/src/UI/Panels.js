// Pile de panneaux d'interface (inventaire, téléphone, carte, menus…).
// Un seul gestionnaire : il fige les commandes du personnage, gère Échap et l'ordre d'empilement.
import { el } from './Dom.js';

export class Panels {
  constructor() { this.stack = []; this.escapeFrame = -1; }

  async init(game) {
    this.root = el('div', { class: 'panels' });
    document.getElementById('ui').append(this.root);
  }

  isOpen(id) { return this.stack.some((p) => p.id === id); }
  get top() { return this.stack[this.stack.length - 1] || null; }
  get any() { return this.stack.length > 0; }

  // Ouvre un panneau. opts : { onClose(), dim = true, locked = false (Échap ne le ferme pas), keepWorld = false }
  open(id, node, opts = {}) {
    if (this.isOpen(id)) return null;
    const wrap = el('div', { class: 'overlay' + (opts.dim === false ? ' overlay-clear' : ''), 'data-panel': id }, [node]);
    this.root.append(wrap);
    const panel = { id, node, wrap, opts };
    this.stack.push(panel);
    this.game.openUI();
    this.game.events.emit('panel:open', { id });
    return panel;
  }

  close(id) {
    const i = id === undefined ? this.stack.length - 1 : this.stack.findIndex((p) => p.id === id);
    if (i < 0) return false;
    const [panel] = this.stack.splice(i, 1);
    panel.wrap.remove();
    this.game.closeUI();
    if (this.stack.length) this.game.input.setContext('ui');
    else if (this.game.state === 'playing') this.game.input.setContext(this.game.player && this.game.player.driving ? 'vehicle' : 'foot');
    this.game.events.emit('panel:close', { id: panel.id });
    if (panel.opts.onClose) { try { panel.opts.onClose(); } catch (err) { console.error('[panneau ' + panel.id + ']', err); } }
    return true;
  }

  closeAll() { while (this.stack.length) this.close(); }

  // Ouvre le panneau s'il est fermé (build() fournit son contenu), le ferme sinon.
  toggle(id, build, opts) { if (this.isOpen(id)) { this.close(id); return false; } this.open(id, build(), opts); return true; }

  update() {
    const input = this.game.input, top = this.top;
    if (top && !top.opts.locked && (input.pressed('pause') || input.pressed('back'))) { this.escapeFrame = this.game.frame; this.close(); }
  }
}
