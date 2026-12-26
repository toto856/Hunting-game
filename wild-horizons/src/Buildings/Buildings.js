// Bâtiments : chargement des modèles, collisions, sols, pièces, portes, lumières, points d'intérêt, mobilier.
// Tout est déduit du contrat de nommage des nœuds (docs/CONVENTIONS_ASSETS.md) et de la fiche JSON du modèle.
import * as THREE from 'three';
import { BUILDINGS, IX, DOOR_LABELS, FUEL_PRICES } from '../Data/buildings.js';
import { damp, clamp } from '../Core/MathUtil.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { LightPool } from './LightPool.js';
import { makeFire, makeSmoke, makeStream, drawTv, drawComputer, drawPrices, drawPump } from './Effects.js';
import { buildArmoury, ARMOURY_SIZE } from './Armoury.js';

export async function register(game) {
  game.addSystem('lights', new LightPool(), 18);
  game.addSystem('buildings', new Buildings(), 16);
}

const BULB = 46;            // intensité (cd) d'une ampoule de référence : « intensity: 1 » dans les modèles
const _box = new THREE.Box3(), _v = new THREE.Vector3(), _s = new THREE.Vector3();
const _v2 = new THREE.Vector3();
const rad = (d) => (d * Math.PI) / 180;
const ease = (t) => t * t * (3 - 2 * t);

export class Buildings {
  constructor() {
    this.list = []; this.byId = new Map();
    this.doors = new Map(); this.anchors = new Map(); this.spawns = new Map();
    this.rooms = []; this.groups = new Map(); this.states = new Map(); this.screens = [];
    this._effects = []; this._tick = 0; this._room = null;
  }

  async init(game) {
    const only = new URLSearchParams(location.search).get('b');     // test : ne charger qu'un bâtiment
    for (const def of BUILDINGS) {
      if (only && only !== def.id) continue;
      try { await this._load(game, def); }
      catch (err) { console.warn('[bâtiment ' + def.id + '] non chargé :', err && err.message ? err.message : err); }
    }
    this._autoLights(true);
    game.camera.layers.enable(1);           // couche des intérieurs
  }

  // ---------------------------------------------------------------- chargement
  async _load(game, def) {
    const pad = game.world.padById[def.pad];
    if (!pad) throw new Error('parcelle inconnue : ' + def.pad);
    const [gltf, sheet] = await Promise.all([game.assets.gltf(def.model + '.glb'), game.assets.json(def.model + '.json').catch(() => ({}))]);
    const theta = -(pad.rot || 0);
    const b = { id: def.id, def, pad, sheet, theta, cos: Math.cos(theta), sin: Math.sin(theta), group: new THREE.Group(), doors: [], rooms: [], anchors: [] };
    b.group.name = 'building_' + def.id;
    b.toWorld = (x, y, z, out = new THREE.Vector3()) => out.set(pad.x + x * b.cos + z * b.sin, pad.y + y, pad.z - x * b.sin + z * b.cos);
    b.dirToWorld = (x, z) => ({ x: x * b.cos + z * b.sin, z: -x * b.sin + z * b.cos });
    b.group.add(gltf.scene);
    b.group.updateMatrixWorld(true);       // repère local = repère monde tant que le groupe n'est pas posé
    const meta = {};                       // fiche JSON indexée par nom de nœud
    for (const key of ['doors', 'windows', 'lights', 'switches', 'interactions', 'anchors', 'spawns', 'markers', 'rooms', 'floors'])
      for (const e of sheet[key] || []) if (e.node) meta[e.node] = { ...e, _list: key };

    const helpers = [], materials = new Set(), nodes = [];
    for (const o of gltf.scene.children) nodes.push(o);               // nœuds du contrat : toujours à la racine
    const markers = {};
    for (const o of nodes) {
      const n = o.name || '';
      const ud = { ...(meta[n] || {}), ...(o.userData || {}) };
      if (/^col_\d+/.test(n)) { this._collider(game, b, o); helpers.push(o); }
      else if (/^floor_\d+/.test(n)) { this._floor(game, b, o, ud); helpers.push(o); }
      else if (/^ramp_\d+/.test(n)) helpers.push(o);
      else if (/^room_/.test(n)) { this._room_(b, o, n.slice(5)); helpers.push(o); }
      else if (/^light_/.test(n)) this._light(game, b, o, ud);
      else if (/^(water|fire|smoke)_/.test(n)) markers[n] = o.position.clone();
    }
    for (const r of sheet.ramps || []) this._ramp(game, b, r);
    for (const h of helpers) h.removeFromParent();

    // Matériaux et ombres.
    gltf.scene.traverse((o) => {
      if (!o.isMesh) return;
      o.castShadow = true; o.receiveShadow = true;
      for (const m of [].concat(o.material)) materials.add(m);
      if (/^(collision)/.test(o.material.name || '')) o.visible = false;
    });
    for (const m of materials) this._material(game, b, m);

    // Portes, interrupteurs, points d'intérêt, points d'apparition.
    for (const o of nodes) {
      const n = o.name || '';
      if (!o.parent) continue;
      const ud = { ...(meta[n] || {}), ...(o.userData || {}) };
      if (/^(door_|window_)/.test(n) || n === 'garage_door') this._door(game, b, o, ud);
      else if (/^switch_/.test(n)) this._switch(game, b, o, ud, n.slice(7));
      else if (/^ix_/.test(n)) this._anchor(game, b, o, ud, n.slice(3), markers);
      else if (/^spawn_/.test(n)) this.spawns.set(n.slice(6), { pos: b.toWorld(o.position.x, o.position.y, o.position.z), yaw: this._yaw(b, o, ud), building: b.id });
    }
    b.markers = markers;

    // Mobilier (modèles séparés, placés d'après la fiche), puis fusion de tout ce qui ne bouge pas : un maillage par matériau.
    b.interior = new THREE.Group(); b.interior.name = 'interior'; b.group.add(b.interior);
    await this._furniture(game, b, sheet.furniture || []);
    for (const ex of def.extras || []) if (ex.type === 'armoury') await this._armoury(game, b, ex, materials, markers);
    this._merge(b, gltf.scene, b.group, true);
    this._merge(b, b.interior, b.interior, false);

    // Pose dans le monde.
    b.group.position.set(pad.x, pad.y, pad.z); b.group.rotation.y = theta;
    b.group.updateMatrixWorld(true);
    game.scene.add(b.group);
    for (const r of def.roofs || []) {
      const cx = (r.min[0] + r.max[0]) / 2, cz = (r.min[1] + r.max[1]) / 2, w = b.toWorld(cx, r.top, cz);
      if (game.weather) game.weather.roofs.push({ x: w.x, z: w.z, hx: (r.max[0] - r.min[0]) / 2, hz: (r.max[1] - r.min[1]) / 2, rot: pad.rot || 0, top: w.y });
    }
    for (const [g, mode] of Object.entries(def.lights || {})) { const grp = this.groups.get(b.id + ':' + g); if (grp) { grp.mode = mode; grp.on = mode === 'on'; } }
    this.list.push(b); this.byId.set(b.id, b);
  }

  // Fusionne les maillages fixes de root (hors portes) par matériau et les remplace par un maillage unique dans target.
  _merge(b, root, target, shadows) {
    root.updateMatrixWorld(true);
    const buckets = new Map(), gone = [];
    const visit = (o) => {
      if (o.userData.whMoving || o.visible === false) return;
      if (o.isMesh && !o.isSkinnedMesh && !Array.isArray(o.material)) {
        const g = o.geometry, names = Object.keys(g.attributes).sort().join(',');
        const key = o.material.uuid + '|' + names + '|' + (o.castShadow ? 1 : 0);
        let bk = buckets.get(key); if (!bk) buckets.set(key, bk = { material: o.material, cast: o.castShadow, geos: [] });
        bk.geos.push(floatGeometry(g, o.matrixWorld)); gone.push(o);
      }
      for (const c of o.children) visit(c);
    };
    visit(root);
    for (const o of gone) { o.removeFromParent(); o.geometry.dispose(); }
    for (const bk of buckets.values()) {
      const geo = bk.geos.length === 1 ? bk.geos[0] : mergeGeometries(bk.geos, false);
      if (!geo) continue;
      const m = new THREE.Mesh(geo, bk.material); m.name = 'static_' + (bk.material.name || 'mat');
      // L'enveloppe extérieure porte les ombres ; l'intérieur n'en projette pas et n'apparaît pas dans les reflets du lac (couche 1).
      const inside = !shadows || !!(bk.material.defines && bk.material.defines.WH_INDOOR) || /^(glass|screen_|emit_|mirror|decal)/.test(bk.material.name || '');
      m.castShadow = !inside; m.receiveShadow = true; m.matrixAutoUpdate = false;
      if (inside && !/^glass|^emit_|^decal/.test(bk.material.name || '')) m.layers.set(1);
      target.add(m);
    }
  }

  // Boîte locale d'un nœud « cube unité mis à l'échelle ».
  _localBox(o) { _box.makeEmpty(); o.updateWorldMatrix(true, true); _box.setFromObject(o); return _box; }

  _collider(game, b, o) {
    const bx = this._localBox(o); if (bx.isEmpty()) return;
    const c = bx.getCenter(_v), s = bx.getSize(_s), w = b.toWorld(c.x, 0, c.z);
    game.world.addBox(w.x, w.z, s.x / 2, s.z / 2, b.pad.rot || 0, b.pad.y + bx.min.y, b.pad.y + bx.max.y, 'building');
  }

  _floor(game, b, o, ud) {
    const bx = this._localBox(o); if (bx.isEmpty()) return;
    const c = bx.getCenter(_v), s = bx.getSize(_s), w = b.toWorld(c.x, 0, c.z);
    game.world.addPlatform({ x: w.x, z: w.z, w: s.x, d: s.z, rot: b.pad.rot || 0, y: b.pad.y + bx.max.y, surface: ud.surface || 'wood', thickness: 0.22 });
    this._clearGrass(game.world, b, bx.min.x, bx.max.x, bx.min.z, bx.max.z);
  }

  // Pas d'herbe sous les planchers : la carte de biome (2 m par texel) est remise à zéro sous l'emprise, marge comprise.
  _clearGrass(w, b, x0, x1, z0, z1, margin = 2.3) {
    const N = Math.round(Math.sqrt(w.biome.length / 4)), cell = w.size / N, r = Math.hypot(x1 - x0, z1 - z0) / 2 + margin + cell;
    const c = b.toWorld((x0 + x1) / 2, 0, (z0 + z1) / 2, _v2);
    const i0 = Math.max(0, Math.floor((c.x - r + w.half) / cell)), i1 = Math.min(N - 1, Math.ceil((c.x + r + w.half) / cell));
    const j0 = Math.max(0, Math.floor((c.z - r + w.half) / cell)), j1 = Math.min(N - 1, Math.ceil((c.z + r + w.half) / cell));
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
      const dx = -w.half + (i + 0.5) * cell - b.pad.x, dz = -w.half + (j + 0.5) * cell - b.pad.z, lx = dx * b.cos - dz * b.sin, lz = dx * b.sin + dz * b.cos;
      if (lx > x0 - margin && lx < x1 + margin && lz > z0 - margin && lz < z1 + margin) w.biome[(j * N + i) * 4] = 0;
    }
    if (w.biomeTex) w.biomeTex.needsUpdate = true;
  }

  _ramp(game, b, r) {
    if (!r.low || !r.high) return;
    const lo = b.toWorld(r.low[0], r.low[1], r.low[2]), hi = b.toWorld(r.high[0], r.high[1], r.high[2]);
    const dx = hi.x - lo.x, dz = hi.z - lo.z, len = Math.hypot(dx, dz) || 1e-3;
    game.world.addPlatform({ x: (lo.x + hi.x) / 2, z: (lo.z + hi.z) / 2, w: r.width || 1.2, d: len + 0.06, rot: Math.atan2(-dx / len, dz / len), y: lo.y, y2: hi.y, axis: 'z', surface: r.surface || 'wood', thickness: 0.2 });
  }

  _room_(b, o, name) {
    const bx = this._localBox(o); if (bx.isEmpty()) return;
    const room = { name, building: b, min: bx.min.clone(), max: bx.max.clone() };
    b.rooms.push(room); this.rooms.push(room);
  }

  _group(b, name) {
    const key = b.id + ':' + name;
    let g = this.groups.get(key);
    if (!g) { g = { key, name, building: b, on: false, mode: 'off', lights: [], mats: [] }; this.groups.set(key, g); }
    return g;
  }

  _light(game, b, o, ud) {
    const g = this._group(b, ud.group || o.name.slice(6));
    const col = ud.color || [1, 0.85, 0.65];
    const src = game.lights.add({ pos: b.toWorld(o.position.x, o.position.y, o.position.z), color: new THREE.Color(col[0], col[1], col[2]), intensity: BULB * (ud.intensity || 1), range: (ud.range || 7) * 1.5, on: false });
    g.lights.push(src);
  }

  _material(game, b, m) {
    const name = m.name || '';
    if (/^glass/.test(name)) {
      m.transparent = true; m.depthWrite = false; m.side = THREE.DoubleSide;
      if (name === 'glass_frosted') { m.opacity = 0.82; m.roughness = 0.75; } else { m.opacity = Math.min(m.opacity, 0.3); m.roughness = Math.min(m.roughness, 0.08); m.metalness = 0; m.envMapIntensity = 1.4; }
    } else if (name === 'mirror') { m.metalness = 1; m.roughness = 0.03; m.color.set(0xf4f6f6); }
    else if (/^emit_/.test(name)) { const g = this._group(b, name.slice(5)); g.mats.push({ m, base: m.emissiveIntensity || 1 }); }
    else if (/^screen_/.test(name)) this._screen(game, b, m, name.slice(7));
    else if (/^decal/.test(name)) { m.polygonOffset = true; m.polygonOffsetFactor = -2; m.polygonOffsetUnits = -2; m.depthWrite = false; }
    if (b.def.indoor && b.def.indoor(name) && !/^glass/.test(name)) { m.defines = { ...(m.defines || {}), WH_INDOOR: 1 }; m.needsUpdate = true; }
  }

  // Écrans : texture dessinée par le jeu (télévision, ordinateur, totem des prix, afficheur de pompe).
  _screen(game, b, m, id) {
    const canvas = document.createElement('canvas'); canvas.width = 512; canvas.height = id === 'tv' ? 288 : id === 'computer' ? 320 : 512;
    const tex = new THREE.CanvasTexture(canvas); tex.colorSpace = THREE.SRGBColorSpace; tex.flipY = false; tex.anisotropy = 4;
    m.map = tex; m.emissiveMap = tex; m.emissive = new THREE.Color(1, 1, 1); m.color.set(0xffffff); m.roughness = 0.25; m.metalness = 0;
    const always = id === 'prices' || id === 'pump';
    const scr = { id, building: b, canvas, ctx: canvas.getContext('2d'), tex, m, on: always, always, t: 99, level: always ? 1 : 0 };
    m.emissiveIntensity = always ? 0.9 : 0; if (!always) m.color.set(0x050607);
    this.screens.push(scr);
  }

  _yaw(b, o, ud) {
    let fx = 0, fz = -1;
    const f = ud.facing || null;
    if (f) { fx = f[0]; fz = f[2]; }
    else if (typeof ud.heading_deg === 'number') { fx = Math.sin(rad(ud.heading_deg)); fz = Math.cos(rad(ud.heading_deg)); }
    else { _v.set(0, 0, -1).applyQuaternion(o.quaternion); fx = _v.x; fz = _v.z; }
    const w = b.dirToWorld(fx, fz);
    return Math.atan2(-w.x, -w.z);
  }

  // ---------------------------------------------------------------- portes
  _door(game, b, o, ud) {
    const id = o.name.replace(/^door_/, '');
    const kind = ud.kind || 'swing';
    const furniture = /fridge|cabinet|wardrobe|stove/.test(id);
    const bx = this._localBox(o);
    const c = bx.getCenter(new THREE.Vector3()), s = bx.getSize(new THREE.Vector3());
    const door = { id, key: b.id + ':' + id, building: b, node: o, kind, furniture, t: 0, target: 0, angle: rad(ud.open_angle || 90), travel: ud.travel || 2, baseRot: o.rotation.y, baseY: o.position.y,
      center: b.toWorld(c.x, c.y, c.z), auto: 0, collider: null, speed: kind === 'lift' ? 0.42 : furniture ? 2.2 : 1.35 };
    o.userData.whMoving = true;
    if (!furniture && !/^window_/.test(o.name)) {
      const w = b.toWorld(c.x, 0, c.z);
      door.collider = game.world.addBox(w.x, w.z, Math.max(s.x / 2, 0.04), Math.max(s.z / 2, 0.04), b.pad.rot || 0, b.pad.y + bx.min.y, b.pad.y + bx.max.y, 'door');
    }
    b.doors.push(door); this.doors.set(door.key, door); if (!this.doors.has(id)) this.doors.set(id, door);
    if (furniture) return;
    const what = DOOR_LABELS[id] || DOOR_LABELS[o.name] || 'la porte';
    game.interact.add({
      pos: door.center, radius: kind === 'lift' ? 3.4 : 2.1, aim: kind === 'lift' ? 0.6 : 0.5,
      label: () => (this._closedNow(door) ? this._hoursLabel(b) : (door.target ? 'Fermer ' : 'Ouvrir ') + what),
      action: () => { if (this._closedNow(door)) { game.events.emit('hud:toast', { text: this._hoursLabel(b), kind: 'warn', time: 3 }); return; } this.setDoor(door.key, !door.target); },
    });
  }

  // Commerce fermé la nuit : ses portes d'accès ne s'ouvrent pas.
  _closedNow(door) {
    const open = door.building.def.open;
    if (!open || !/^(shop_front|garage_office|garage_bay)/.test(door.id) || door.target) return false;
    const h = this.game.env.time;
    return h < open[0] || h >= open[1];
  }
  _hoursLabel(b) { return `Fermé — ouvert de ${b.def.open[0]} h à ${b.def.open[1]} h`; }

  setDoor(id, open, quiet) {
    const d = this.doors.get(id); if (!d) return false;
    const target = open ? 1 : 0; if (d.target === target) return true;
    d.target = target;
    if (!quiet) this.game.events.emit(open ? 'door:open' : 'door:close', { id: d.id, building: d.building.id, pos: d.center, kind: d.kind, furniture: d.furniture });
    return true;
  }
  isOpen(id) { const d = this.doors.get(id); return !!(d && d.target); }

  // ---------------------------------------------------------------- lumières
  _switch(game, b, o, ud, name) {
    const g = this._group(b, ud.group || name);
    const pos = b.toWorld(o.position.x, o.position.y, o.position.z);
    game.interact.add({ pos, radius: 1.7, aim: 0.34, priority: 0.2, label: () => (g.on ? 'Éteindre la lumière' : 'Allumer la lumière'), action: () => this.setLights(g.key, !g.on) });
  }

  setLights(group, on, quiet) {
    let g = this.groups.get(group);
    if (!g) for (const x of this.groups.values()) if (x.name === group) { g = x; break; }
    if (!g) return false;
    g.on = !!on; g.mode = 'manual';
    if (!quiet) this.game.events.emit('light:switch', { group: g.name, on: g.on, building: g.building.id, pos: g.lights[0] ? g.lights[0].pos : g.building.group.position });
    return true;
  }

  _autoLights(force) {
    const dark = this.game.env.sunDir ? this.game.env.sunDir.y < 0.06 : this.game.env.isNight;
    for (const g of this.groups.values()) {
      if (g.mode === 'night') g.on = dark;
      else if (g.mode === 'on' && g.building.def.open) { const h = this.game.env.time, o = g.building.def.open; g.on = h >= o[0] - 0.5 && h < o[1] + 0.25; }
      if (force) for (const l of g.lights) l.level = g.on ? 1 : 0;
    }
  }

  // ---------------------------------------------------------------- points d'intérêt
  _anchor(game, b, o, ud, name, markers) {
    const cfg = IX[name] || { kind: name.split('_')[0], label: 'Utiliser' };
    const pos = b.toWorld(o.position.x, o.position.y, o.position.z);
    const tu = ud.toward_user ? b.dirToWorld(ud.toward_user[0], ud.toward_user[2]) : null;
    const a = { id: name, kind: cfg.kind, cfg, building: b, pos, yaw: tu ? Math.atan2(tu.x, tu.z) : this._yaw(b, o, ud), stand: tu ? new THREE.Vector3(pos.x + tu.x * 0.85, 0, pos.z + tu.z * 0.85) : null, key: b.id + ':' + name };
    if (cfg.marker && markers[cfg.marker]) { const m = markers[cfg.marker]; a.marker = b.toWorld(m.x, m.y, m.z); }
    b.anchors.push(a); this.anchors.set(a.key, a); if (!this.anchors.has(name)) this.anchors.set(name, a);
    game.interact.add({
      pos, radius: 2.1, aim: 0.42, hold: cfg.hold,
      label: () => (Array.isArray(cfg.label) ? cfg.label[this.states.get(a.key) ? 1 : 0] : cfg.label),
      action: () => this.use(a.key),
    });
  }

  // Utilise un point d'intérêt : effet visible géré ici, conséquences de jeu par l'événement ix:use.
  use(id) {
    const a = this.anchors.get(id); if (!a) return;
    const cfg = a.cfg;
    for (const d of cfg.opens || []) { this.setDoor(a.building.id + ':' + d, true); const door = this.doors.get(a.building.id + ':' + d); if (door && cfg.kind !== 'fireplace') door.auto = 6; }
    let state;
    if (cfg.toggle) { state = !this.states.get(a.key); this.states.set(a.key, state); this._apply(a, state); }
    if (cfg.kind === 'shower' && a.marker) this._stream(a, 9);
    this.game.events.emit('ix:use', { kind: cfg.kind, id: a.id, building: a.building.id, pos: a.pos, yaw: a.yaw, state, anchor: a, shelf: cfg.shelf });
  }

  state(id) { const a = this.anchors.get(id); return a ? !!this.states.get(a.key) : false; }

  _stream(a, seconds) {
    if (!a.stream) { a.stream = makeStream(a.kind === 'shower' ? 1.9 : 0.24, a.kind === 'shower'); a.stream.position.copy(a.marker); this.game.scene.add(a.stream); }
    a.stream.visible = true; a.streamT = seconds;
  }

  _apply(a, on) {
    const cfg = a.cfg, game = this.game, b = a.building;
    if (cfg.toggle === 'water' && a.marker) { if (on) this._stream(a, 1e9); else if (a.stream) { a.stream.visible = false; a.streamT = 0; } }
    else if (cfg.toggle === 'screen') { const s = this.screens.find((x) => x.building === b && x.id === cfg.screen); if (s) { s.on = on; s.t = 99; } if (!a.glow) a.glow = game.lights.add({ pos: a.pos.clone().add(new THREE.Vector3(Math.sin(a.yaw) * 0.6, 0, Math.cos(a.yaw) * 0.6)), color: new THREE.Color(0.55, 0.68, 1), intensity: 16, range: 7, on: false, flicker: 0.25 }); a.glow.on = on; }
    else if (cfg.toggle === 'fire') {
      if (!a.fire && b.markers.fire_stove) {
        const m = b.markers.fire_stove, p = b.toWorld(m.x, m.y, m.z);
        a.fire = makeFire(); a.fire.position.copy(p); a.fire.rotation.y = b.theta; game.scene.add(a.fire);
        a.fireLight = game.lights.add({ pos: p.clone().add(new THREE.Vector3(Math.sin(a.yaw) * 0.5, 0.25, Math.cos(a.yaw) * 0.5)), color: new THREE.Color(1, 0.5, 0.2), intensity: 60, range: 9, on: false, flicker: 0.5 });
        if (b.markers.smoke_chimney) { const s = b.markers.smoke_chimney; a.smoke = makeSmoke(); a.smoke.position.copy(b.toWorld(s.x, s.y, s.z)); game.scene.add(a.smoke); }
      }
      if (a.fire) { a.fire.userData.on = on; a.fireLight.on = on; if (a.smoke) a.smoke.userData.on = on; }
      if (!on) this.setDoor(b.id + ':stove', false);
    }
  }

  anchor(id) { return this.anchors.get(id) || null; }
  spawn(id) { return this.spawns.get(id) || null; }

  // ---------------------------------------------------------------- pièces
  roomAt(x, y, z) {
    for (const r of this.rooms) {
      const b = r.building, dx = x - b.pad.x, dz = z - b.pad.z;
      const lx = dx * b.cos - dz * b.sin, lz = dx * b.sin + dz * b.cos, ly = y - b.pad.y;
      if (lx > r.min.x && lx < r.max.x && lz > r.min.z && lz < r.max.z && ly > r.min.y - 0.4 && ly < r.max.y) return r;
    }
    return null;
  }
  isIndoor(x, y, z) { return !!this.roomAt(x, y, z); }

  // ---------------------------------------------------------------- mobilier
  async _furniture(game, b, list) {
    if (!list.length) return;
    const models = [...new Set(list.map((f) => f.model))];
    const loaded = new Map();
    await Promise.all(models.map(async (m) => { try { loaded.set(m, await game.assets.gltf('models/' + m + '.glb')); } catch { console.warn('[mobilier] modèle manquant :', m); } }));
    const outdoor = new Set(list.filter((f) => /^(deck|porch|yard)$/.test(f.room)).map((f) => f.model));
    for (const f of list) {
      const g = loaded.get(f.model); if (!g) continue;
      const inst = g.scene.clone(true);
      inst.position.set(f.pos[0], f.pos[1], f.pos[2]); inst.rotation.y = rad(f.rotY_deg || 0); inst.scale.setScalar(f.scale || 1);
      inst.updateMatrixWorld(true);
      const big = _box.setFromObject(inst).getSize(_s).length() > 0.75;
      inst.traverse((o) => {
        if (!o.isMesh) return;
        o.castShadow = big; o.receiveShadow = true;
        if (!outdoor.has(f.model)) for (const m of [].concat(o.material)) if (!m.defines || !m.defines.WH_INDOOR) { m.defines = { ...(m.defines || {}), WH_INDOOR: 1 }; m.needsUpdate = true; }
      });
      inst.name = 'prop_' + f.model.split('/').pop();
      b.interior.add(inst);
    }
  }

  // Armurerie : meuble construit à l'exécution, posé d'après la fiche du bâtiment (extras), avec son point d'intérêt et sa collision.
  async _armoury(game, b, ex, materials, markers) {
    try {
      const find = (n) => [...materials].find((m) => m.name === n);
      const a = this.armoury = await buildArmoury(game, b, ex, { timber: find('timber') });
      b.interior.add(a.root);
      const S = ARMOURY_SIZE, c = b.toWorld(ex.pos[0], 0, ex.pos[2] + S.d / 2);
      game.world.addBox(c.x, c.z, S.w / 2, S.d / 2, b.pad.rot || 0, b.pad.y + ex.pos[1], b.pad.y + ex.pos[1] + S.h, 'building');
      this._anchor(game, b, { position: new THREE.Vector3(ex.pos[0], ex.pos[1] + 1.2, ex.pos[2] + S.d), userData: {} }, { toward_user: [0, 0, 1] }, 'armoury_main', markers);
      game.lights.add({ pos: b.toWorld(ex.pos[0], ex.pos[1] + S.h - 0.12, ex.pos[2] + S.d * 0.6), color: new THREE.Color(1, 0.86, 0.64), intensity: BULB * 0.09, range: 1.9, on: true });
      game.events.on('inventory:change', () => a.refresh());
      for (const ev of ['game:new', 'game:enter', 'save:loaded']) game.events.on(ev, () => a.refresh());
    } catch (err) { console.warn('[armurerie] non construite :', err && err.message ? err.message : err); }
  }

  // ---------------------------------------------------------------- mise à jour
  update(dt, rdt) {
    const game = this.game;
    if (this.armoury) { this.armoury.setOpen(game.panels && game.panels.isOpen('armoury')); this.armoury.update(rdt); }
    // Portes.
    for (const d of this.doors.values()) {
      if (d._seen === game.frame) continue; d._seen = game.frame;
      if (d.auto > 0 && d.target) { d.auto -= dt; if (d.auto <= 0) this.setDoor(d.key, false); }
      if (d.t === d.target) continue;
      d.t = d.target > d.t ? Math.min(d.target, d.t + rdt * d.speed) : Math.max(d.target, d.t - rdt * d.speed);
      const k = ease(d.t);
      if (d.kind === 'lift') d.node.position.y = d.baseY + d.travel * k; else d.node.rotation.y = d.baseRot + d.angle * k;
      d.node.updateMatrixWorld(true);
      if (d.collider) d.collider.enabled = d.t < 0.2;
    }
    // Groupes de lumières et matériaux émissifs.
    this._tick -= rdt;
    if (this._tick <= 0) {
      this._tick = 0.5; this._autoLights(false); this._whereIsPlayer(); if (this.armoury) this.armoury.refresh();
      const cam = game.camera.position;
      for (const b of this.list) b.interior.visible = Math.hypot(cam.x - b.pad.x, cam.z - b.pad.z) < 95;
    }
    for (const g of this.groups.values()) {
      for (const l of g.lights) l.on = g.on;
      const lvl = g.lights[0] ? g.lights[0].level : (g.level = damp(g.level || 0, g.on ? 1 : 0, 10, rdt));
      for (const e of g.mats) e.m.emissiveIntensity = e.base * lvl;
    }
    // Écrans.
    for (const s of this.screens) {
      s.level = damp(s.level, s.on ? 1 : 0, 9, rdt);
      if (!s.always) { s.m.emissiveIntensity = 1.15 * s.level; }
      if (!s.on) continue;
      s.t += rdt;
      if (s.t < (s.id === 'tv' ? 0.5 : 4)) continue;
      s.t = 0;
      if (s.id === 'tv') drawTv(s.ctx, game); else if (s.id === 'computer') drawComputer(s.ctx, game); else if (s.id === 'prices') drawPrices(s.ctx, FUEL_PRICES); else drawPump(s.ctx, FUEL_PRICES, game);
      s.tex.needsUpdate = true;
    }
    // Effets : eau, feu, fumée.
    for (const a of this.anchors.values()) {
      if (a._seen === game.frame) continue; a._seen = game.frame;
      if (a.stream && a.stream.visible) { a.streamT -= dt; a.stream.userData.tick(game.time); if (a.streamT <= 0) a.stream.visible = false; }
      if (a.fire) a.fire.userData.tick(game.time, rdt);
      if (a.smoke) a.smoke.userData.tick(game.time, rdt, game.env.wind);
    }
  }

  _whereIsPlayer() {
    const p = this.game.player; if (!p) return;
    const r = this.roomAt(p.pos.x, p.pos.y + 0.9, p.pos.z);
    if (r === this._room) return;
    const prev = this._room; this._room = r;
    p.indoors = r ? { building: r.building.id, room: r.name } : null;
    if (prev && (!r || r.building !== prev.building)) this.game.events.emit('building:exit', { building: prev.building.id, room: prev.name });
    if (r) this.game.events.emit('building:enter', { building: r.building.id, room: r.name, first: !prev || prev.building !== r.building });
  }

  // ---------------------------------------------------------------- sauvegarde
  serialize() {
    const doors = {}, groups = {}, states = {};
    for (const d of this.doors.values()) if (d.target) doors[d.key] = 1;
    for (const g of this.groups.values()) groups[g.key] = { on: g.on, mode: g.mode };
    for (const [k, v] of this.states) if (v) states[k] = 1;
    return { doors, groups, states };
  }

  deserialize(data) {
    for (const d of this.doors.values()) { const open = !!(data.doors && data.doors[d.key]); d.target = open ? 1 : 0; }
    for (const g of this.groups.values()) { const s = data.groups && data.groups[g.key]; if (s) { g.on = s.on; g.mode = s.mode; } }
    for (const a of this.anchors.values()) { const on = !!(data.states && data.states[a.key]); if (!!this.states.get(a.key) !== on && a.cfg.toggle) { this.states.set(a.key, on); this._apply(a, on); } }
  }
}

// Copie d'une géométrie en attributs flottants (les modèles optimisés sont quantifiés), transformée par une matrice.
function floatGeometry(src, matrix) {
  const g = new THREE.BufferGeometry();
  for (const [name, a] of Object.entries(src.attributes)) {
    const n = a.itemSize, arr = new Float32Array(a.count * n);
    for (let i = 0; i < a.count; i++) for (let k = 0; k < n; k++) arr[i * n + k] = a.getComponent(i, k);
    g.setAttribute(name, new THREE.BufferAttribute(arr, n));
  }
  if (src.index) g.setIndex(new THREE.BufferAttribute(new Uint32Array(src.index.array), 1));
  else { const idx = new Uint32Array(src.attributes.position.count); for (let i = 0; i < idx.length; i++) idx[i] = i; g.setIndex(new THREE.BufferAttribute(idx, 1)); }
  g.applyMatrix4(matrix);
  return g;
}
