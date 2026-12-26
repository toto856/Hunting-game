// Son entièrement synthétisé (WebAudio) : ambiances continues pilotées par le monde, bruitages déclenchés par les évènements du jeu.
// Aucun fichier audio : chaque son est remplaçable plus tard par un enregistrement sans toucher aux autres systèmes.
import * as THREE from 'three';
import { clamp, lerp, damp } from '../Core/MathUtil.js';

export async function register(game) { game.addSystem('audio', new GameAudio(), 170); }

const _f = new THREE.Vector3(), _r = new THREE.Vector3(), _c = new THREE.Vector3();
const STEP = { grass: [900, 0.5, 0.11], forest: [700, 0.6, 0.12], dirt: [1100, 0.7, 0.12], gravel: [2600, 1.2, 0.16], asphalt: [1800, 0.9, 0.09], wood: [420, 1.6, 0.16], tile: [1500, 1.2, 0.1], concrete: [1300, 1.0, 0.1], mud: [500, 0.5, 0.15], snow: [1900, 0.4, 0.1], rock: [2100, 1.3, 0.11], water: [1500, 0.4, 0.2] };

export class GameAudio {
  constructor() { this.ctx = null; this.ready = false; this.loops = {}; this._bird = 2; this._night = 4; this._crackle = 0; this._music = 0; this._chord = 0; this.sources = []; }

  init(game) {
    this.game = game;
    const unlock = () => { this._start(); if (this.ctx && this.ctx.state === 'suspended') this.ctx.resume().catch(() => {}); };
    for (const ev of ['pointerdown', 'keydown', 'touchend']) window.addEventListener(ev, unlock, { passive: true });
    const on = (name, fn) => game.events.on(name, (e) => { if (this.ready && this.ctx.state === 'running') { try { fn(e || {}); } catch (err) { console.warn('[audio]', name, err); } } });
    on('player:step', (e) => this.step(e.wading > 0.3 ? 'water' : e.surface || game.player.surface, e.stance !== 'stand' ? 0.5 : e.speed > 3.4 ? 1.3 : 1));
    on('player:jump', () => this.step(game.player.surface, 0.8)); on('player:land', () => this.step(game.player.surface, 1.7));
    on('door:open', (e) => this.door(e, true)); on('door:close', (e) => this.door(e, false));
    on('light:switch', () => this.click(2400, 0.05, 0.25)); on('ui:open', () => this.click(1500, 0.03, 0.12, 'ui')); on('ui:close', () => this.click(1100, 0.03, 0.1, 'ui'));
    on('vehicle:engine', (e) => { if (e.starting) this.starter(); else if (!e.on) this.thump(90, 0.25, 0.3); });
    on('vehicle:horn', (e) => this.horn(e.vehicle)); on('vehicle:blink', (e) => this.click(e.on ? 1900 : 1500, 0.025, 0.12));
    on('vehicle:door', (e) => this.at(e.vehicle.pos, (g, pan) => { this.thump(e.open ? 150 : 95, e.open ? 0.12 : 0.2, 0.5 * g, pan); if (!e.open) this.noise(700, 1, 0.07, 0.35 * g, pan); }));
    on('vehicle:crash', (e) => this.at(e.vehicle.pos, (g, pan) => { this.noise(900, 0.6, 0.35, clamp(e.speed / 9, 0.3, 1) * g, pan); this.thump(60, 0.4, 0.9 * g, pan); }));
    on('vehicle:land', (e) => this.thump(55, 0.3, clamp(e.speed / 6, 0.3, 1))); on('vehicle:shift', () => this.thump(140, 0.06, 0.12)); on('vehicle:switch', () => this.click(2100, 0.03, 0.15));
    on('fuel:start', () => this.noise(1800, 0.8, 0.5, 0.12)); on('fuel:done', () => this.click(900, 0.06, 0.3));
    on('weapon:fire', (e) => this.shot(e && e.weapon === 'shotgun')); on('weapon:bolt', () => { this.click(1700, 0.04, 0.3); this.later(0.16, () => this.click(1200, 0.05, 0.3)); }); on('weapon:empty', () => this.click(2600, 0.02, 0.25));
    on('weapon:reload', (e) => { for (let i = 0; i <= (e.rounds || 0); i++) this.later(0.25 + i * 0.42, () => this.click(1500 + i * 90, 0.035, 0.25)); });
    on('camera:shutter', () => { this.click(3200, 0.012, 0.35); this.later(0.07, () => this.click(2500, 0.016, 0.3)); });
    on('dog:bark', (e) => this.at(e.pos, (g, pan) => this.bark(g, pan))); on('dog:whistle', () => this.tone('sine', 1900, 2700, 0.28, 0.2)); on('dog:pet', () => this.at(game.dog.pos, (g, pan) => this.tone('triangle', 520, 640, 0.18, 0.05 * g, pan)));
    on('animal:call', (e) => this.at(e.pos, (g, pan) => this.animal(e.kind, g, pan), 520)); on('player:call', () => this.animal('deer', 0.5, 0));
    on('weather:thunder', (e) => { const g = e && e.distance ? clamp(1.4 - e.distance / 3000, 0.25, 1) : 0.8; this.noise(120, 0.7, 2.8, g, 0, 'ambience', 0.25); this.later(0.25, () => this.thump(48, 1.6, g)); });
    on('mission:complete', () => { this.tone('sine', 523, 523, 0.5, 0.12, 0, 'ui'); this.later(0.16, () => this.tone('sine', 659, 659, 0.5, 0.12, 0, 'ui')); this.later(0.32, () => this.tone('sine', 784, 784, 0.9, 0.12, 0, 'ui')); });
    on('mission:objective', () => this.tone('sine', 880, 880, 0.25, 0.09, 0, 'ui')); on('mission:start', () => this.tone('triangle', 440, 660, 0.35, 0.09, 0, 'ui'));
    on('phone:message', () => { this.thump(150, 0.12, 0.25, 0, 'ui'); this.later(0.22, () => this.thump(150, 0.12, 0.25, 0, 'ui')); });
    on('shop:buy', () => this.tone('sine', 1320, 1760, 0.14, 0.07, 0, 'ui')); on('economy:change', (e) => { if (e.delta > 0) this.tone('sine', 990, 1320, 0.18, 0.06, 0, 'ui'); });
    on('player:consume', () => this.noise(600, 0.8, 0.25, 0.12)); on('house:flush', () => this.noise(700, 0.5, 1.8, 0.25, 0, 'effects', 0.6));
    on('ix:use', (e) => { if (e.kind === 'coffee_machine') this.noise(380, 2, 1.6, 0.16, 0, 'effects', 0.5); if (e.kind === 'woodpile') this.thump(220, 0.08, 0.3); });
    on('sleep:end', () => this.tone('sine', 392, 523, 1.2, 0.05, 0, 'ui')); on('save:done', () => this.click(1400, 0.04, 0.08, 'ui'));
    game.events.on('config:audio', () => this._volumes());
  }

  // ------------------------------------------------------------------ moteur
  _start() {
    if (this.ctx) return;
    const AC = window.AudioContext || window.webkitAudioContext; if (!AC) return;
    try {
      const ctx = this.ctx = new AC(), mk = () => ctx.createGain();
      this.master = mk(); this.comp = ctx.createDynamicsCompressor(); this.comp.threshold.value = -14; this.comp.ratio.value = 5; this.master.connect(this.comp); this.comp.connect(ctx.destination);
      this.bus = { ambience: mk(), effects: mk(), ui: mk(), music: mk() };
      this.muffle = ctx.createBiquadFilter(); this.muffle.type = 'lowpass'; this.muffle.frequency.value = 18000; this.bus.ambience.connect(this.muffle); this.muffle.connect(this.master);
      for (const k of ['effects', 'ui', 'music']) this.bus[k].connect(this.master);
      const len = ctx.sampleRate * 2, buf = this.white = ctx.createBuffer(1, len, ctx.sampleRate), d = buf.getChannelData(0); for (let i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
      // Réverbération courte de vallée pour les coups de feu et les appels lointains.
      const dl = this.echo = ctx.createDelay(1.5), fb = mk(), lp = ctx.createBiquadFilter(); dl.delayTime.value = 0.42; fb.gain.value = 0.38; lp.type = 'lowpass'; lp.frequency.value = 1300; dl.connect(lp); lp.connect(fb); fb.connect(dl); lp.connect(this.bus.effects);
      this._loops(); this._volumes(); this.ready = true;
    } catch (err) { console.warn('[audio] indisponible :', err); this.ctx = null; }
  }
  _volumes() { if (!this.ctx) return; const a = this.game.config.audio, t = this.ctx.currentTime; this.master.gain.setTargetAtTime(a.master ?? 0.8, t, 0.05); for (const k in this.bus) this.bus[k].gain.setTargetAtTime(a[k] ?? 0.8, t, 0.05); }
  _noiseLoop(type, freq, q, bus = 'ambience') {
    const ctx = this.ctx, src = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain(); src.buffer = this.white; src.loop = true; src.playbackRate.value = 0.8 + Math.random() * 0.4;
    f.type = type; f.frequency.value = freq; f.Q.value = q; g.gain.value = 0; src.connect(f); f.connect(g); g.connect(this.bus[bus]); src.start(); return { f, g };
  }
  _loops() {
    const ctx = this.ctx, L = this.loops;
    L.wind = this._noiseLoop('bandpass', 380, 0.6); L.leaves = this._noiseLoop('highpass', 2800, 0.4); L.rain = this._noiseLoop('highpass', 1700, 0.3); L.roof = this._noiseLoop('lowpass', 900, 0.8);
    L.water = this._noiseLoop('lowpass', 520, 0.7); L.road = this._noiseLoop('bandpass', 300, 0.5, 'effects'); L.skid = this._noiseLoop('bandpass', 1900, 5, 'effects'); L.tap = this._noiseLoop('highpass', 2400, 0.5, 'effects'); L.fire = this._noiseLoop('lowpass', 260, 0.5, 'effects');
    // Moteur : deux dents de scie désaccordées et un sous-grave, filtrés selon la charge.
    const eng = L.engine = { o1: ctx.createOscillator(), o2: ctx.createOscillator(), o3: ctx.createOscillator(), f: ctx.createBiquadFilter(), g: ctx.createGain() };
    eng.o1.type = 'sawtooth'; eng.o2.type = 'sawtooth'; eng.o3.type = 'triangle'; eng.f.type = 'lowpass'; eng.f.frequency.value = 300; eng.g.gain.value = 0;
    const g3 = ctx.createGain(); g3.gain.value = 1.4; eng.o1.connect(eng.f); eng.o2.connect(eng.f); eng.o3.connect(g3); g3.connect(eng.f); eng.f.connect(eng.g); eng.g.connect(this.bus.effects); eng.o1.start(); eng.o2.start(); eng.o3.start();
    // Grillons : porteuse aiguë hachée.
    const cr = L.crickets = { o: ctx.createOscillator(), lfo: ctx.createOscillator(), am: ctx.createGain(), g: ctx.createGain() };
    cr.o.frequency.value = 4300; cr.lfo.type = 'square'; cr.lfo.frequency.value = 22; cr.am.gain.value = 0; cr.g.gain.value = 0; cr.lfo.connect(cr.am.gain); cr.o.connect(cr.am); cr.am.connect(cr.g); cr.g.connect(this.bus.ambience); cr.o.start(); cr.lfo.start();
    // Radio et musique d'accueil : nappe de trois notes.
    const mu = L.music = { g: ctx.createGain(), f: ctx.createBiquadFilter(), o: [0, 1, 2].map(() => ctx.createOscillator()) }; mu.g.gain.value = 0; mu.f.type = 'lowpass'; mu.f.frequency.value = 900;
    for (const o of mu.o) { o.type = 'triangle'; o.connect(mu.f); o.start(); } mu.f.connect(mu.g); mu.g.connect(this.bus.music);
  }
  later(s, fn) { setTimeout(() => { if (this.ready) { try { fn(); } catch { /* son facultatif */ } } }, s * 1000); }
  _env(g, peak, attack, dur) { const t = this.ctx.currentTime; g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(Math.max(0.0002, peak), t + attack); g.gain.exponentialRampToValueAtTime(0.0001, t + dur); return t; }
  _out(node, pan, bus, echo) { const ctx = this.ctx; let n = node; if (pan && ctx.createStereoPanner) { const p = ctx.createStereoPanner(); p.pan.value = clamp(pan, -1, 1); n.connect(p); n = p; } n.connect(this.bus[bus] || this.bus.effects); if (echo) { const s = ctx.createGain(); s.gain.value = echo; n.connect(s); s.connect(this.echo); } }
  noise(freq, q, dur, gain, pan = 0, bus = 'effects', attack = 0.004, type = 'bandpass', echo = 0) {
    const ctx = this.ctx, src = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain(); src.buffer = this.white; src.loop = true; f.type = type; f.frequency.value = freq; f.Q.value = q;
    src.connect(f); f.connect(g); const t = this._env(g, gain, Math.min(attack, dur * 0.5), dur); this._out(g, pan, bus, echo); src.start(t, Math.random() * 1.5); src.stop(t + dur + 0.05);
  }
  tone(wave, f0, f1, dur, gain, pan = 0, bus = 'effects', echo = 0) {
    const ctx = this.ctx, o = ctx.createOscillator(), g = ctx.createGain(); o.type = wave; const t = this._env(g, gain, Math.min(0.02, dur * 0.3), dur);
    o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(Math.max(20, f1), t + dur); o.connect(g); this._out(g, pan, bus, echo); o.start(t); o.stop(t + dur + 0.05);
  }
  click(freq, dur, gain, bus = 'effects') { this.noise(freq, 2.5, dur + 0.02, gain, 0, bus, 0.001); }
  thump(freq, dur, gain, pan = 0, bus = 'effects') { this.tone('sine', freq * 1.6, freq * 0.6, dur, gain, pan, bus); }
  // Atténuation et panoramique d'une source située dans le monde.
  at(pos, fn, range = 90) {
    const cam = this.game.camera; cam.getWorldPosition(_c); _f.set(pos.x - _c.x, pos.y - _c.y, pos.z - _c.z); const d = _f.length(); if (d > range) return;
    _r.set(1, 0, 0).applyQuaternion(cam.quaternion); const pan = d > 0.5 ? clamp(_f.dot(_r) / d, -1, 1) * 0.8 : 0;
    fn(clamp(1 / (1 + (d / (range * 0.12)) ** 2), 0, 1), pan, d);
  }

  // ------------------------------------------------------------------ bruitages
  step(surface, k = 1) { const s = STEP[surface] || STEP.grass, v = 0.85 + Math.random() * 0.3; this.noise(s[0] * v, s[1], s[2], 0.16 * k, (Math.random() - 0.5) * 0.2, 'effects', 0.004, surface === 'gravel' ? 'highpass' : 'bandpass'); if (surface === 'wood') this.thump(95, 0.09, 0.14 * k); }
  door(e, open) { const p = e.pos || (e.door && e.door.pos); const play = (g, pan) => { if (open) { this.noise(1500, 6, 0.3, 0.08 * g, pan); this.thump(170, 0.07, 0.2 * g, pan); } else { this.thump(105, 0.16, 0.5 * g, pan); this.noise(600, 1, 0.08, 0.25 * g, pan); } }; if (p) this.at(p, play, 40); else play(0.8, 0); }
  starter() { for (let i = 0; i < 7; i++) this.later(i * 0.115, () => { this.noise(480, 3, 0.09, 0.22); this.thump(70, 0.08, 0.2); }); }
  horn(v) { const play = (g, pan) => { this.tone('square', 415, 415, 0.55, 0.12 * g, pan, 'effects', 0.3); this.tone('square', 524, 524, 0.55, 0.1 * g, pan); }; if (v && this.game.vehicles.current !== v) this.at(v.pos, play, 300); else play(0.8, 0); }
  shot(heavy) { this.noise(heavy ? 900 : 1400, 0.4, heavy ? 0.3 : 0.22, 1.0, 0, 'effects', 0.001, 'bandpass', 0.7); this.noise(4000, 0.5, 0.06, 0.7, 0, 'effects', 0.001, 'highpass'); this.thump(70, 0.35, 1.0); this.later(0.05, () => this.noise(380, 0.5, 1.6, 0.35, 0, 'effects', 0.02, 'lowpass', 0.6)); }
  bark(g = 1, pan = 0) { const one = () => { this.tone('sawtooth', 460, 300, 0.13, 0.3 * g, pan); this.noise(1100, 3, 0.12, 0.2 * g, pan); }; one(); this.later(0.24, one); }
  animal(kind, g, pan) {
    if (kind === 'deer' || kind === 'roar') { this.tone('sawtooth', 130, 82, 1.5, 0.22 * g, pan, 'effects', 0.5); this.noise(420, 2, 1.4, 0.12 * g, pan, 'effects', 0.2, 'bandpass', 0.4); }
    else if (kind === 'roe' || kind === 'bark') { for (let i = 0; i < 3; i++) this.later(i * 0.5, () => { this.tone('sawtooth', 380, 260, 0.2, 0.2 * g, pan, 'effects', 0.4); this.noise(900, 3, 0.18, 0.12 * g, pan); }); }
    else if (kind === 'boar') { for (let i = 0; i < 3; i++) this.later(i * 0.28 + Math.random() * 0.06, () => { this.tone('sawtooth', 95 + Math.random() * 20, 70, 0.16, 0.2 * g, pan); this.noise(300, 2, 0.15, 0.14 * g, pan); }); }
    else if (kind === 'duck') { const n = 3 + Math.floor(Math.random() * 4); for (let i = 0; i < n; i++) this.later(i * (0.2 + i * 0.012), () => { this.tone('sawtooth', 520 - i * 18, 400 - i * 14, 0.13, 0.16 * g * (1 - i * 0.1), pan, 'effects', 0.35); this.noise(1500, 4, 0.1, 0.07 * g, pan, 'effects', 0.01, 'bandpass', 0.5); }); }
    else if (kind === 'fox') { this.tone('sawtooth', 900, 1500, 0.35, 0.14 * g, pan, 'effects', 0.5); this.later(0.5, () => this.tone('sawtooth', 950, 1400, 0.3, 0.12 * g, pan, 'effects', 0.5)); }
    else this.tone('sine', 2200, 2600, 0.12, 0.08 * g, pan);
  }
  _birdsong() {
    const pan = Math.random() * 1.6 - 0.8, g = 0.03 + Math.random() * 0.05, kind = Math.random();
    if (kind < 0.45) { const n = 3 + Math.floor(Math.random() * 4), f = 2600 + Math.random() * 2200; for (let i = 0; i < n; i++) this.later(i * (0.09 + Math.random() * 0.03), () => this.tone('sine', f * (1 + Math.random() * 0.12), f * 0.8, 0.07, g, pan, 'ambience')); }
    else if (kind < 0.8) { const f = 1900 + Math.random() * 1400; this.tone('sine', f, f * 1.5, 0.22, g, pan, 'ambience'); this.later(0.3, () => this.tone('sine', f * 1.4, f * 0.9, 0.3, g, pan, 'ambience')); }
    else { const f = 760 + Math.random() * 200; for (let i = 0; i < 2; i++) this.later(i * 0.45, () => this.tone('triangle', f, f * 0.78, 0.3, g * 1.3, pan, 'ambience')); }   // coucou lointain
  }
  _owl() { const pan = Math.random() * 1.6 - 0.8, f = 330 + Math.random() * 60; this.tone('sine', f, f * 0.95, 0.5, 0.06, pan, 'ambience'); this.later(0.75, () => this.tone('sine', f * 0.92, f * 0.85, 0.9, 0.07, pan, 'ambience')); }

  // ------------------------------------------------------------------ ambiances continues
  update(dt, rdt) {
    if (!this.ready || this.ctx.state !== 'running') return;
    const game = this.game, ctx = this.ctx, t = ctx.currentTime, L = this.loops, env = game.env, p = game.player, w = game.world, set = (param, v, tc = 0.25) => param.setTargetAtTime(v, t, tc);
    const playing = game.state === 'playing', menu = game.state === 'menu';
    const v = game.vehicles ? game.vehicles.current : null, cab = v && game.vehicles.camMode === 'interior', inside = !!p.indoors || cab;
    set(this.muffle.frequency, inside ? (cab ? 1500 : 1000) : 18000, 0.3);
    const amb = playing ? 1 : menu ? 0.6 : 0.3, wind = env.wind ? env.wind.strength || 0 : 0, rain = env.rain || 0, forest = w.forestAt ? w.forestAt(p.pos.x, p.pos.z) : 0;
    const gust = 0.75 + 0.25 * Math.sin(game.time * 0.37) + 0.12 * Math.sin(game.time * 1.3);
    set(L.wind.g.gain, amb * (0.035 + wind * 0.3) * gust + (v ? clamp(Math.abs(v.speed) / 30, 0, 1) * 0.12 : 0)); set(L.wind.f.frequency, 300 + wind * 500 + (v ? Math.abs(v.speed) * 12 : 0));
    set(L.leaves.g.gain, amb * forest * (0.01 + wind * 0.11) * gust);
    set(L.rain.g.gain, amb * rain * (inside ? 0.08 : 0.26)); set(L.roof.g.gain, amb * rain * (inside ? 0.3 : 0));
    const shore = w.lakeDistance ? clamp(1 - Math.abs(w.lakeDistance(p.pos.x, p.pos.z)) / 28, 0, 1) : 0;
    set(L.water.g.gain, amb * shore * (0.05 + 0.03 * Math.sin(game.time * 0.9)) + (p.swimming ? 0.12 : 0));
    const sun = env.sunDir ? env.sunDir.y : 1, night = clamp(0.5 - sun * 5, 0, 1), warm = clamp((env.temperature - 4) / 10, 0, 1);
    L.crickets.am.gain.setTargetAtTime(0.5, t, 0.2); set(L.crickets.g.gain, amb * night * warm * (1 - rain) * 0.018 * (inside ? 0.3 : 1), 1);
    if (playing && !inside && rain < 0.3) {
      if ((this._bird -= rdt) <= 0) { const dawn = clamp(1 - Math.abs(sun - 0.12) * 4, 0, 1); this._bird = night > 0.5 ? 6 : lerp(7, 1.3, dawn) * (0.5 + Math.random()) / (0.4 + forest); if (night < 0.5) this._birdsong(); }
      if (night > 0.6 && (this._night -= rdt) <= 0) { this._night = 18 + Math.random() * 30; this._owl(); }
    }
    // Véhicule conduit : moteur, roulement, crissement.
    const eng = L.engine;
    if (v && (v.engineOn || v.starting > 0)) {
      const f = Math.max(18, v.rpm / 60 * 2), load = clamp(v.throttle * 0.8 + 0.2, 0, 1), ext = cab ? 0.75 : 1;
      eng.o1.frequency.setTargetAtTime(f, t, 0.04); eng.o2.frequency.setTargetAtTime(f * 1.006 * 2, t, 0.04); eng.o3.frequency.setTargetAtTime(f * 0.5, t, 0.04);
      set(eng.f.frequency, 160 + v.rpm * 0.16 + load * 900, 0.08); set(eng.g.gain, v.engineOn ? (0.035 + load * 0.075 + v.rpm / 5000 * 0.04) * ext : 0.02, 0.08);
    } else {
      // Moteur d'un véhicule à l'arrêt, entendu de l'extérieur.
      const o = game.vehicles ? game.vehicles.list.find((x) => x.engineOn) : null; let g = 0;
      if (o) { const d = o.pos.distanceTo(p.pos); g = 0.05 / (1 + (d / 6) ** 2); eng.o1.frequency.setTargetAtTime(25, t, 0.1); eng.o2.frequency.setTargetAtTime(50.3, t, 0.1); eng.o3.frequency.setTargetAtTime(12.5, t, 0.1); set(eng.f.frequency, 320, 0.2); }
      set(eng.g.gain, g, 0.15);
    }
    const sp = v ? Math.abs(v.speed) : 0, loose = v && /gravel|dirt|mud|forest|grass/.test(v.surface);
    set(L.road.g.gain, v ? clamp(sp / 28, 0, 1) * (loose ? 0.2 : 0.11) * (cab ? 0.8 : 1) : 0, 0.15); set(L.road.f.frequency, loose ? 900 + sp * 30 : 240 + sp * 14, 0.2);
    set(L.skid.g.gain, v ? clamp(v.skid * 0.25 + v.slip * 0.1, 0, 0.3) * (loose ? 0.3 : 1) : 0, 0.05);
    // Chalet : robinets, douche, feu, radio.
    const b = game.buildings; let tap = 0, fire = 0, radio = v && v.radio ? 0.5 : 0;
    if (b && b.states && p.indoors) for (const [key, st] of b.states) {
      if (!st) continue; const a = b.anchors.get(key); if (!a) continue; const d = a.pos.distanceTo(p.pos), k = 1 / (1 + (d / 3.5) ** 2);
      if (a.kind === 'sink' || a.kind === 'shower') tap = Math.max(tap, k * (a.kind === 'shower' ? 0.2 : 0.12)); else if (a.kind === 'fireplace' || a.kind === 'stove') fire = Math.max(fire, k); else if (a.kind === 'radio' || a.kind === 'tv') radio = Math.max(radio, k * 0.6);
    }
    set(L.tap.g.gain, tap, 0.1); set(L.fire.g.gain, fire * 0.06, 0.3);
    if (fire > 0.05 && (this._crackle -= rdt) <= 0) { this._crackle = 0.08 + Math.random() * 0.5; this.noise(2200 + Math.random() * 2500, 4, 0.03, 0.12 * fire, Math.random() - 0.5); }
    const mus = menu ? 0.5 : radio;
    set(L.music.g.gain, mus * 0.09, 0.6);
    if (mus > 0.01 && (this._music -= rdt) <= 0) {
      this._music = 3.6; const chords = [[220, 277.2, 329.6], [196, 246.9, 293.7], [174.6, 220, 261.6], [164.8, 207.7, 246.9]], c = chords[this._chord++ % chords.length];
      L.music.o.forEach((o, i) => o.frequency.setTargetAtTime(c[i] * (radio > 0.01 && !menu ? 2 : 1), t, 0.5));
    }
    set(this.master.gain, (game.config.audio.master ?? 0.8) * (game.state === 'paused' ? 0.35 : 1), 0.2);
  }
}
