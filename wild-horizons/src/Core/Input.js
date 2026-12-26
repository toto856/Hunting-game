// Entrées clavier / souris / manette.
// Les touches sont reliées à des *actions* par contexte (à pied, véhicule, interface).
// Les raccourcis sont exprimés en codes physiques : la disposition AZERTY ou QWERTY
// ne change que les étiquettes affichées (et la touche « M » de la carte).

const AZERTY_LABEL = { KeyQ: 'A', KeyW: 'Z', KeyA: 'Q', KeyZ: 'W', Semicolon: 'M', KeyM: ',' };
const NAMED = {
  Space: 'Espace', ShiftLeft: 'Maj', ShiftRight: 'Maj', ControlLeft: 'Ctrl', ControlRight: 'Ctrl', AltLeft: 'Alt', AltRight: 'Alt Gr',
  Tab: 'Tab', Escape: 'Échap', Enter: 'Entrée', Backspace: 'Retour', ArrowUp: '↑', ArrowDown: '↓', ArrowLeft: '←', ArrowRight: '→',
  Mouse0: 'Clic gauche', Mouse1: 'Clic molette', Mouse2: 'Clic droit', Semicolon: ';', Comma: ',', Period: '.', Backquote: '²',
};

export function defaultBindings(layout = 'azerty') {
  const mapKey = layout === 'azerty' ? 'Semicolon' : 'KeyM';
  return {
    global: {
      pause: ['Escape'], inventory: ['Tab'], map: [mapKey], phone: ['KeyP'], journal: ['KeyJ'], help: ['F1'], photo: ['F2'], hud: ['F3'],
      quicksave: ['F5'],
    },
    foot: {
      forward: ['KeyW', 'ArrowUp'], back: ['KeyS', 'ArrowDown'], left: ['KeyA', 'ArrowLeft'], right: ['KeyD', 'ArrowRight'],
      run: ['ShiftLeft'], crouch: ['ControlLeft', 'KeyC'], prone: ['KeyZ'], jump: ['Space'], freelook: ['AltLeft'],
      interact: ['KeyE'], secondary: ['KeyF'], camera: ['KeyV'], skills: ['KeyK'],
      binoculars: ['KeyB'], lamp: ['KeyL'], reload: ['KeyR'], fire: ['Mouse0'], aim: ['Mouse2'],
      slot1: ['Digit1'], slot2: ['Digit2'], slot3: ['Digit3'], slot4: ['Digit4'], slot5: ['Digit5'],
      slot6: ['Digit6'], slot7: ['Digit7'], slot8: ['Digit8'], slot9: ['Digit9'],
      dogCome: ['KeyG'], dogMenu: ['KeyT'],
    },
    vehicle: {
      throttle: ['KeyW', 'ArrowUp'], brake: ['KeyS', 'ArrowDown'], steerLeft: ['KeyA', 'ArrowLeft'], steerRight: ['KeyD', 'ArrowRight'],
      interact: ['KeyE'], engine: ['KeyI'], horn: ['KeyH'], headlights: ['KeyL'], wipers: ['KeyK'],
      blinkLeft: ['KeyQ'], blinkRight: ['KeyR'], hazards: ['KeyX'], handbrake: ['Space'], camera: ['KeyC', 'KeyV'],
      awd: ['KeyG'], trailer: ['KeyT'], freelook: ['AltLeft'], radio: ['KeyF'], gearUp: ['ShiftLeft'], gearDown: ['ControlLeft'],
    },
    ui: { confirm: ['Enter'], back: ['Backspace'] },
  };
}

// Manette (disposition standard Xbox / PlayStation).
const PAD_BUTTONS = {
  foot: { 0: 'jump', 1: 'crouch', 2: 'interact', 3: 'camera', 4: 'binoculars', 5: 'aim', 7: 'fire', 10: 'run', 12: 'lamp', 13: 'dogCome', 14: 'secondary', 15: 'reload' },
  vehicle: { 0: 'handbrake', 2: 'interact', 3: 'camera', 4: 'blinkLeft', 5: 'blinkRight', 10: 'horn', 12: 'headlights', 13: 'wipers', 14: 'engine', 15: 'awd' },
  global: { 9: 'pause', 8: 'map' },
};

export class Input {
  constructor(canvas, events) {
    this.canvas = canvas;
    this.events = events;
    this.layout = (navigator.language || 'fr').toLowerCase().startsWith('fr') ? 'azerty' : 'qwerty';
    this.bindings = defaultBindings(this.layout);
    this.context = 'ui';
    this.keys = new Set();
    this._pressed = new Set();
    this._released = new Set();
    this._actionPressed = new Set();
    this._padPrev = [];
    this.padAxes = { lx: 0, ly: 0, rx: 0, ry: 0, lt: 0, rt: 0 };
    this.padConnected = false;
    this.mouse = { dx: 0, dy: 0, wheel: 0, x: 0, y: 0 };
    this.locked = false;
    this.lockAvailable = true;
    this.dragLook = false;
    this.sensitivity = 1;
    this.invertY = false;
    this.enabled = true;
    this._layoutMap = null;
    this._bind();
    this._detectLayout();
  }

  async _detectLayout() {
    try {
      if (navigator.keyboard && navigator.keyboard.getLayoutMap) {
        const map = await navigator.keyboard.getLayoutMap();
        this._layoutMap = map;
        const detected = map.get('KeyQ') === 'a' ? 'azerty' : 'qwerty';
        if (!this._layoutForced && detected !== this.layout) this.setLayout(detected, false);
      }
    } catch { /* API indisponible : on garde la valeur par défaut */ }
  }

  setLayout(layout, forced = true) {
    this.layout = layout;
    if (forced) this._layoutForced = true;
    const custom = this._custom || {};
    this.bindings = defaultBindings(layout);
    for (const ctx of Object.keys(custom)) for (const act of Object.keys(custom[ctx])) this.bindings[ctx][act] = custom[ctx][act];
    this.events.emit('input:layout', layout);
  }

  // Raccourcis personnalisés : { contexte: { action: [codes] } }
  applyCustom(custom) {
    this._custom = custom || {};
    this.setLayout(this.layout, this._layoutForced);
  }

  rebind(context, action, code) {
    this._custom = this._custom || {};
    (this._custom[context] = this._custom[context] || {})[action] = [code];
    this.bindings[context][action] = [code];
    this.events.emit('input:rebind', { context, action, code, custom: this._custom });
  }

  resetBindings() { this._custom = {}; this.bindings = defaultBindings(this.layout); this.events.emit('input:rebind', { custom: {} }); }

  codeLabel(code) {
    if (!code) return '—';
    if (NAMED[code] && !(this.layout === 'azerty' && AZERTY_LABEL[code])) return NAMED[code];
    if (this.layout === 'azerty' && AZERTY_LABEL[code]) return AZERTY_LABEL[code];
    if (code.startsWith('Key')) return code.slice(3);
    if (code.startsWith('Digit')) return code.slice(5);
    return code;
  }

  // Étiquette de la touche d'une action, pour les invites « [E] Ouvrir la porte ».
  label(action, context = this.context) {
    const b = (this.bindings[context] && this.bindings[context][action]) || this.bindings.global[action] || this.bindings.foot[action];
    return b ? this.codeLabel(b[0]) : '?';
  }

  setContext(ctx) {
    if (ctx === this.context) return;
    this.context = ctx;
    this._actionPressed.clear();
    this.events.emit('input:context', ctx);
  }

  _codesFor(action) {
    const c = this.bindings[this.context];
    return (c && c[action]) || this.bindings.global[action] || null;
  }

  down(action) {
    if (!this.enabled) return false;
    const codes = this._codesFor(action);
    if (codes) for (const c of codes) if (this.keys.has(c)) return true;
    return this._padDown && this._padDown.has(action);
  }

  pressed(action) {
    if (!this.enabled) return false;
    const codes = this._codesFor(action);
    if (codes) for (const c of codes) if (this._pressed.has(c)) return true;
    return this._actionPressed.has(action);
  }

  anyPressed() { return this._pressed.size > 0; }

  // Vecteur de déplacement (-1..1) : clavier + stick gauche.
  moveVector() {
    let x = 0, y = 0;
    const f = this.context === 'vehicle' ? 'throttle' : 'forward', b = this.context === 'vehicle' ? 'brake' : 'back';
    const l = this.context === 'vehicle' ? 'steerLeft' : 'left', r = this.context === 'vehicle' ? 'steerRight' : 'right';
    if (this.down(f)) y += 1; if (this.down(b)) y -= 1; if (this.down(r)) x += 1; if (this.down(l)) x -= 1;
    x += this.padAxes.lx; y -= this.padAxes.ly;
    const len = Math.hypot(x, y);
    if (len > 1) { x /= len; y /= len; }
    return { x, y };
  }

  // Rotation de caméra demandée pendant cette image (radians).
  lookDelta(dt) {
    const s = 0.0022 * this.sensitivity;
    let dx = this.mouse.dx * s, dy = this.mouse.dy * s;
    dx += this.padAxes.rx * 2.6 * dt * this.sensitivity;
    dy += this.padAxes.ry * 1.9 * dt * this.sensitivity;
    if (this.invertY) dy = -dy;
    return { x: dx, y: dy };
  }

  requestLock() {
    if (this.locked || !this.lockAvailable) return;
    try {
      const p = this.canvas.requestPointerLock();
      if (p && p.catch) p.catch((err) => this._lockFailed(err));
    } catch (err) { this._lockFailed(err); }
  }

  // Un refus n'est pas toujours définitif : le navigateur rejette un verrouillage demandé trop tôt après Échap.
  // On ne bascule sur le regard « cliquer-glisser » que si le verrouillage est interdit ou échoue plusieurs fois de suite.
  _lockFailed(err) {
    this._lockFails = (this._lockFails || 0) + 1;
    const name = err && err.name;
    if (name === 'NotSupportedError' || name === 'SecurityError' || this._lockFails >= 4) { this.lockAvailable = false; this.events.emit('input:nolock'); }
  }

  exitLock() { if (document.pointerLockElement) document.exitPointerLock(); }

  _bind() {
    const gameKeys = /^(Tab|Space|F1|F2|F3|F5|Arrow|AltLeft|Slash|Quote|Backquote)/;
    window.addEventListener('keydown', (e) => {
      const tag = e.target && e.target.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;
      if (this._capture) { e.preventDefault(); const cb = this._capture; this._capture = null; cb(e.code); return; }
      if (gameKeys.test(e.code) || (e.ctrlKey && this.context !== 'ui')) e.preventDefault();
      if (e.repeat) return;
      this.keys.add(e.code); this._pressed.add(e.code);
    });
    window.addEventListener('keyup', (e) => { this.keys.delete(e.code); this._released.add(e.code); });
    window.addEventListener('blur', () => { this.keys.clear(); });
    const c = this.canvas;
    c.addEventListener('mousedown', (e) => {
      if (this._capture) { const cb = this._capture; this._capture = null; cb('Mouse' + e.button); return; }
      this.keys.add('Mouse' + e.button); this._pressed.add('Mouse' + e.button);
      if (this.context !== 'ui') { if (this.lockAvailable && !this.locked) this.requestLock(); if (!this.locked) this.dragLook = true; }
    });
    window.addEventListener('mouseup', (e) => { this.keys.delete('Mouse' + e.button); this.dragLook = false; });
    c.addEventListener('contextmenu', (e) => e.preventDefault());
    window.addEventListener('mousemove', (e) => {
      this.mouse.x = e.clientX; this.mouse.y = e.clientY;
      if (this.locked || this.dragLook) { this.mouse.dx += e.movementX || 0; this.mouse.dy += e.movementY || 0; }
    });
    c.addEventListener('wheel', (e) => { this.mouse.wheel += Math.sign(e.deltaY); e.preventDefault(); }, { passive: false });
    document.addEventListener('pointerlockchange', () => {
      this.locked = document.pointerLockElement === this.canvas;
      if (this.locked) this._lockFails = 0;
      this.events.emit('input:lock', this.locked);
    });
    document.addEventListener('pointerlockerror', () => this._lockFailed(null));
    window.addEventListener('gamepadconnected', () => { this.padConnected = true; this.events.emit('input:gamepad', true); });
    window.addEventListener('gamepaddisconnected', () => { this.padConnected = false; this.events.emit('input:gamepad', false); });
  }

  // Attend la prochaine touche (écran de configuration des commandes).
  captureNext(cb) { this._capture = cb; }

  _pollPad() {
    const pads = navigator.getGamepads ? navigator.getGamepads() : [];
    let pad = null;
    for (const p of pads) if (p && p.connected && p.mapping === 'standard') { pad = p; break; }
    const ax = this.padAxes;
    if (!pad) { ax.lx = ax.ly = ax.rx = ax.ry = ax.lt = ax.rt = 0; this._padDown = null; return; }
    const dz = (v) => (Math.abs(v) < 0.14 ? 0 : (v - Math.sign(v) * 0.14) / 0.86);
    ax.lx = dz(pad.axes[0]); ax.ly = dz(pad.axes[1]); ax.rx = dz(pad.axes[2]); ax.ry = dz(pad.axes[3]);
    ax.lt = pad.buttons[6] ? pad.buttons[6].value : 0; ax.rt = pad.buttons[7] ? pad.buttons[7].value : 0;
    const down = new Set();
    const maps = [PAD_BUTTONS[this.context] || {}, PAD_BUTTONS.global];
    pad.buttons.forEach((b, i) => {
      const was = this._padPrev[i] || false;
      for (const m of maps) if (m[i]) { if (b.pressed) down.add(m[i]); if (b.pressed && !was) this._actionPressed.add(m[i]); }
      this._padPrev[i] = b.pressed;
    });
    if (this.context === 'vehicle') { if (ax.rt > 0.05) down.add('throttle'); if (ax.lt > 0.05) down.add('brake'); }
    this._padDown = down;
  }

  // À appeler au début de chaque image.
  beginFrame() { this._pollPad(); }

  // À appeler en fin d'image : efface les fronts et les déplacements accumulés.
  endFrame() {
    this._pressed.clear(); this._released.clear(); this._actionPressed.clear();
    this.mouse.dx = 0; this.mouse.dy = 0; this.mouse.wheel = 0;
  }
}
