// Faune : population persistante de la carte, IA individuelle (besoins, groupe, sens, vigilance, fuite, mémoire),
// instances animées pour les animaux proches, tir et observation.
import * as THREE from 'three';
import { clone as cloneSkinned } from 'three/addons/utils/SkeletonUtils.js';
import { addFur } from '../Animals/Fur.js';
import { SPECIES, SPAWN_MODES } from '../Data/animals.js';
import { clamp, damp, dampAngle, angleDelta, lerp, mulberry32 } from '../Core/MathUtil.js';

// Vigilance de la faune selon la difficulté choisie.
const DIFFICULTY_WARY = { debutant: 0.72, normal: 1, simulation: 1.28 };

export async function register(game) { game.addSystem('wildlife', new Wildlife(), 22); }

const TAU = Math.PI * 2;
const VISIBLE = [8, 12, 18, 24, 32];           // instances animées selon le réglage « Animaux »
const DRAW = [160, 220, 300, 380, 460];        // distance d'affichage (m)
const _v = new THREE.Vector3(), _a = new THREE.Vector3(), _b = new THREE.Vector3(), _o = new THREE.Vector3(), _d = new THREE.Vector3();
const _frustum = new THREE.Frustum(), _pm = new THREE.Matrix4(), _sphere = new THREE.Sphere();
let NEXT_ID = 1;

export class Wildlife {
  constructor() {
    this.species = SPECIES; this.animals = []; this.models = new Map(); this.pools = new Map();
    this.cfg = { mode: 'natural', density: 1, seed: 483926, perSpecies: {} };
    this.mode = SPAWN_MODES.natural; this._vis = 0; this._carcasses = [];
  }

  async init(game) {
    // Modèles : un par espèce (les espèces dérivées partagent le fichier d'une autre).
    await Promise.all(Object.entries(SPECIES).map(async ([key, def]) => {
      try {
        const [gltf, sheet] = await Promise.all([game.assets.gltf(def.model + '.glb'), game.assets.json(def.model + '.json').catch(() => ({}))]);
        const speeds = {}, durations = {};
        const list = Array.isArray(sheet.animations) ? sheet.animations : Object.entries(sheet.animations || {}).map(([name, v]) => ({ name, ...(typeof v === 'object' ? v : {}) }));
        for (const c of list) { if (c.speed) speeds[c.name] = c.speed; if (c.duration) durations[c.name] = c.duration; }
        const clips = new Map(gltf.animations.map((c) => [c.name, c]));
        for (const c of gltf.animations) if (!durations[c.name]) durations[c.name] = c.duration;
        let materials = null;
        if (def.tint) materials = new Map();
        // Variantes de plumage : un matériau « <espèce>_<variante> » porté par le fichier (canne du colvert…).
        let variantMats = null;
        for (const v of def.variants) if (v.material) gltf.scene.traverse((o) => { if (o.isMesh && o.material && o.material.name === key + '_' + v.material) (variantMats || (variantMats = new Map())).set(v.material, o.material); });
        this.models.set(key, { gltf, clips, speeds, durations, materials, variantMats });
      } catch (err) { console.warn('[faune] modèle manquant pour ' + key + ' :', err && err.message ? err.message : err); }
    }));
    game.events.on('game:new', ({ options } = {}) => { if (options && options.spawn) this.configure(options.spawn); });
    game.events.on('config:quality', () => { this._vis = 0; });
    const url = new URLSearchParams(location.search);
    if (url.get('spawn')) this.cfg.mode = url.get('spawn');
    if (url.get('seed')) this.cfg.seed = Number(url.get('seed')) || this.cfg.seed;
    if (url.get('density')) this.cfg.density = Number(url.get('density')) || 1;
    this.configure(this.cfg);
  }

  // ---------------------------------------------------------------- population
  configure(cfg = {}) {
    const mode = SPAWN_MODES[cfg.mode] ? cfg.mode : 'natural';
    this.mode = SPAWN_MODES[mode];
    this.cfg = { mode, density: cfg.density > 0 ? cfg.density : (this.mode.defaultDensity || 1), seed: (cfg.seed | 0) || 483926, perSpecies: cfg.perSpecies || {} };
    this.populate();
    this.game.events.emit('wildlife:configured', { ...this.cfg, count: this.animals.length });
  }

  clear() {
    for (const a of this.animals) this._release(a);
    for (const c of this._carcasses) if (c.ix) this.game.interact.remove(c.ix);
    this.animals.length = 0; this._carcasses.length = 0;
  }

  populate() {
    this.clear();
    const world = this.game.world, rng = mulberry32(this.cfg.seed), mode = this.mode;
    const area = (world.size * world.size) / 1e6;
    for (const [key, def] of Object.entries(SPECIES)) {
      if (!this.models.has(key)) continue;
      const per = mode.perSpecies && this.cfg.perSpecies[key] !== undefined ? this.cfg.perSpecies[key] : 1;
      let left = Math.round(def.perKm2 * area * mode.density * this.cfg.density * per);
      let guard = 0;
      while (left > 0 && guard++ < 4000) {
        const x = (rng() - 0.5) * (world.size - 80), z = (rng() - 0.5) * (world.size - 80);
        if (!this._habitable(def, x, z, rng, mode)) continue;
        const n = Math.min(left, Math.max(1, Math.round(lerp(def.herd[0], def.herd[1], rng()) * mode.herd)));
        this.spawnHerd(key, x, z, n, { rng });
        left -= n;
      }
    }
  }

  _habitable(def, x, z, rng, mode) {
    const w = this.game.world;
    if (def.bird) return w.inside(x, z) && w.isLake(x, z) && w.lakeDistance(x, z) < -14;      // oiseaux d'eau : au large du lac
    if (!w.inside(x, z) || w.waterDepthAt(x, z) > 0.05 || w.slopeAt(x, z) > 0.55) return false;
    for (const p of w.pads) if (Math.hypot(x - p.x, z - p.z) < 70) return false;
    const road = w.roadAt(x, z); if (road && road.dist < 14) return false;
    const b = w.biomeAt(x, z), forest = w.forestAt(x, z);
    if (mode.forestOnly && forest < 0.45) return false;
    if (!mode.habitat) return true;
    const h = def.habitat, score = Math.max(h.forest * forest, h.grass * (b.grass || 0) * (1 - forest * 0.6), h.marsh * (b.marsh || 0));
    return rng() < 0.12 + score;
  }

  // Fait apparaître un groupe autour d'un point. options : { rng, variant, calm } ; retourne les animaux créés.
  spawnHerd(species, x, z, n = 1, options = {}) {
    const def = SPECIES[species]; if (!def || !this.models.has(species)) return [];
    const rng = options.rng || Math.random, w = this.game.world, out = [];
    const herd = { id: NEXT_ID++, leader: null, members: [], home: { x, z }, avoid: null, avoidT: 0 };
    for (let i = 0; i < n; i++) {
      let px = x, pz = z;
      for (let k = 0; k < 8; k++) { const r = 2 + rng() * (4 + n * 1.5), ang = rng() * TAU; px = x + Math.cos(ang) * r; pz = z + Math.sin(ang) * r; if (def.bird ? w.isLake(px, pz) : w.waterDepthAt(px, pz) < 0.05) break; if (def.bird && k === 7) { px = x; pz = z; } }
      let variant = def.variants.find((v) => v.id === options.variant);
      if (!variant) { let t = rng(); variant = def.variants[def.variants.length - 1]; for (const v of def.variants) { if (t < v.share) { variant = v; break; } t -= v.share; } }
      if (i === 0 && n > 2 && def.variants[0].sex === 'm' && !options.variant && rng() < 0.7) variant = def.variants[0];   // un mâle mène souvent le groupe
      const scale = lerp(variant.scale[0], variant.scale[1], rng());
      const a = {
        id: NEXT_ID++, species, def, variant, sex: variant.sex, label: variant.label, age: Math.round(1 + rng() * 9), scale,
        weight: Math.round(lerp(variant.weight[0], variant.weight[1], rng()) * 10) / 10,
        pos: new THREE.Vector3(px, w.heightAt(px, pz), pz), yaw: rng() * TAU, speed: 0, pitch: 0,
        state: 'idle', timer: 1 + rng() * 6, target: null, herd, alive: true, wounded: 0, bleed: 0,
        needs: { hunger: rng() * 0.7, thirst: rng() * 0.6, fatigue: rng() * 0.5 }, awareness: 0, fear: 0, threat: null,
        distance: 1e9, visible: false, object: null, visual: null, anim: '', think: rng() * 1.2, acc: 0, swim: false, seed: rng() * 100,
      };
      herd.members.push(a); if (!herd.leader) herd.leader = a;
      a.offset = { x: (rng() - 0.5) * 2, z: (rng() - 0.5) * 2 };
      this.animals.push(a); out.push(a);
    }
    return out;
  }

  count(species) { let n = 0; for (const a of this.animals) if (a.alive && (!species || a.species === species)) n++; return n; }

  near(pos, r, out = []) {
    out.length = 0; const r2 = r * r;
    for (const a of this.animals) { const dx = a.pos.x - pos.x, dz = a.pos.z - pos.z; if (dx * dx + dz * dz < r2) out.push(a); }
    return out;
  }

  // Dérange les animaux autour d'un point (coup de feu, klaxon, chien…). intensity 0..1.
  scare(pos, radius, intensity = 1, cause = 'noise') {
    for (const a of this.animals) {
      if (!a.alive) continue;
      const d = Math.hypot(a.pos.x - pos.x, a.pos.z - pos.z); if (d > radius) continue;
      const k = intensity * (1 - 0.6 * d / radius);
      a.awareness = Math.max(a.awareness, clamp(k, 0, 1)); a.threat = { x: pos.x, z: pos.z, cause }; a.think = Math.min(a.think, 0.05 + Math.random() * 0.35);
    }
  }

  // ---------------------------------------------------------------- instances visibles
  _acquire(a) {
    const model = this.models.get(a.species); if (!model) return;
    let pool = this.pools.get(a.species); if (!pool) this.pools.set(a.species, pool = []);
    let v = pool.pop();
    if (!v) {
      const root = cloneSkinned(model.gltf.scene), group = new THREE.Group();
      group.add(root);
      const parts = {};
      root.traverse((o) => {
        if (o.name) parts[o.name] = o;
        if (!o.isMesh) return;
        o.castShadow = true; o.receiveShadow = true; o.frustumCulled = false;
        if (model.materials) {       // espèce dérivée : robe reteintée, matériaux propres à l'espèce
          let m = model.materials.get(o.material.uuid);
          if (!m) { m = o.material.clone(); m.color.multiply(new THREE.Color(...a.def.tint)); model.materials.set(o.material.uuid, m); }
          o.material = m;
        }
        if (!o.material.defines || !o.material.defines.WH_NO_WEATHER) { o.material.defines = { ...(o.material.defines || {}), WH_NO_WEATHER: 1 }; o.material.needsUpdate = true; }
      });
      const mixer = new THREE.AnimationMixer(root), actions = {};
      for (const [name, clip] of model.clips) actions[name] = mixer.clipAction(clip);
      const skins = [];
      root.traverse((o) => { if (o.isMesh && o.material && /_body$/.test(o.material.name)) skins.push({ mesh: o, base: o.material }); });
      // Pelage volumétrique sur la robe (jamais sur les yeux, les bois ni les oiseaux).
      const furs = [];
      if (a.def.fur) { const coats = []; root.traverse((o) => { if (o.isSkinnedMesh && o.material && /(_body|coat)$/.test(o.material.name)) coats.push(o); }); for (const o of coats) { const f = addFur(o, a.def.fur); if (f) furs.push(f); } }
      v = { group, root, mixer, actions, parts, skins, furs, current: null };
    }
    if (model.variantMats) for (const s of v.skins) s.mesh.material = (a.variant.material && model.variantMats.get(a.variant.material)) || s.base;
    for (const part of Object.values(v.parts)) if (part.isMesh || part.isSkinnedMesh) part.visible = true;
    for (const h of a.variant.hide || []) { const p = v.parts[h]; if (p) p.traverse((o) => { o.visible = false; }); }
    for (const f of v.furs) { f.sync(); f.set(0); }
    this._vis = Math.min(this._vis, 0.05);          // le pelage est réglé à la prochaine passe de visibilité
    v.group.scale.setScalar(a.scale); v.group.position.copy(a.pos); v.group.rotation.set(0, a.yaw, 0);
    v.mixer.stopAllAction(); v.current = null;
    this.game.scene.add(v.group);
    a.visual = v; a.object = v.group; a.anim = '';
    this._play(a, this._clipFor(a), 0);
    if (!a.alive) { const act = v.current; if (act) { act.time = act.getClip().duration; v.mixer.update(0); } }
  }

  _release(a) {
    const v = a.visual; if (!v) return;
    this.game.scene.remove(v.group); this.pools.get(a.species).push(v);
    a.visual = null; a.object = null; a.visible = false;
  }

  _play(a, name, fade = 0.3, once = false) {
    const v = a.visual; if (!v || !name || a.anim === name) return;
    const act = v.actions[name] || v.actions[a.def.clips.idle]; if (!act) return;
    act.reset(); act.setLoop(once ? THREE.LoopOnce : THREE.LoopRepeat, Infinity); act.clampWhenFinished = once;
    act.time = once ? 0 : Math.random() * act.getClip().duration * 0.5;
    if (v.current && v.current !== act && fade > 0) { act.play(); v.current.crossFadeTo(act, fade, false); } else { if (v.current && v.current !== act) v.current.stop(); act.play(); }
    v.current = act; a.anim = name;
  }

  _clipFor(a) {
    const c = a.def.clips, model = this.models.get(a.species);
    const has = (n) => n && model.clips.has(n);
    if (!a.alive) return has(c.death) ? c.death : c.idle;
    if (a.fly > 0.15 && has(c.run)) return c.run;
    if (a.swim && has(c.swim)) return c.swim;
    switch (a.state) {
      case 'graze': return has(c.eat) ? c.eat : c.idle;
      case 'drink': return has(c.drink) ? c.drink : (has(c.eat) ? c.eat : c.idle);
      case 'alert': return has(c.alert) ? c.alert : c.idle;
      case 'rest': return a.phase === 'down' && has(c.lieDown) ? c.lieDown : a.phase === 'up' && has(c.getUp) ? c.getUp : (has(c.lie) ? c.lie : c.idle);
      case 'walk': case 'flee': case 'trot': {
        if (a.speed < 0.12) return c.idle;
        const s = a.def.speed;
        if (a.speed > (s.trot + s.run) * 0.42 && has(c.run)) return c.run;
        if (a.speed > s.walk * 1.5 && has(c.trot)) return c.trot;
        return has(c.walk) ? c.walk : c.idle;
      }
      default: return c.idle;
    }
  }

  // ---------------------------------------------------------------- mise à jour
  update(dt, rdt) {
    const game = this.game; if (!game.simulating || dt <= 0) return;
    const cam = game.camera, player = game.player;
    _o.setFromMatrixPosition(cam.matrixWorld);
    _pm.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); _frustum.setFromProjectionMatrix(_pm);
    const q = clamp((game.config.quality && game.config.quality.animals) | 0, 0, 4), draw = DRAW[q];

    // Attribution des instances animées aux animaux les plus proches.
    this._vis -= dt;
    if (this._vis <= 0) {
      this._vis = 0.5;
      for (const a of this.animals) a.distance = Math.hypot(a.pos.x - _o.x, a.pos.z - _o.z);
      const order = this.animals.filter((a) => a.distance < draw).sort((x, y) => x.distance - y.distance).slice(0, VISIBLE[q]);
      const keep = new Set(order);
      for (const a of this.animals) if (a.visual && !keep.has(a)) this._release(a);
      for (const a of order) if (!a.visual) this._acquire(a);
      // Pelage : couches pleines de près, réduites puis absentes au loin (la distance compte le grossissement de la lunette).
      const fq = game.quality.furShells | 0, fr = game.quality.furRange || 0, zoom = Math.tan(cam.fov * Math.PI / 360) / Math.tan((game.config.data.fov || 68) * Math.PI / 360);
      for (const a of order) if (a.visual && a.visual.furs.length) {
        const d = a.distance * Math.min(1, zoom), n = !fq || d > fr ? 0 : d < fr * 0.5 ? fq : Math.max(6, Math.round(fq * 0.6));
        for (const f of a.visual.furs) f.set(n, clamp((fr - d) / (fr * 0.3), 0.4, 1));
      }
      this._decay(0.5);
    }

    const threatPos = player.driving && player.driving.pos ? player.driving.pos : player.pos;
    for (const a of this.animals) {
      if (!a.alive) {
        if (a.def.bird) {
          const w = this.game.world;
          if (a.fly > 0) { a.fly = Math.max(0, a.fly - 16 * dt); a.pos.y = Math.max(w.heightAt(a.pos.x, a.pos.z), w.waterAt(a.pos.x, a.pos.z)) + a.fly; }      // abattu en vol : il tombe
          else if (w.isLake(a.pos.x, a.pos.z)) {                                                          // sur l'eau : il dérive lentement vers la berge
            const d0 = w.lakeDistance(a.pos.x, a.pos.z);
            if (d0 < -1.2) { const gx = w.lakeDistance(a.pos.x + 1, a.pos.z) - d0, gz = w.lakeDistance(a.pos.x, a.pos.z + 1) - d0, gl = Math.hypot(gx, gz) || 1; a.pos.x += gx / gl * 0.45 * dt; a.pos.z += gz / gl * 0.45 * dt; }
          }
          if (a.visual) a.visual.group.position.copy(a.pos);
        }
        if (a.visual && a.deathT < 4) { a.deathT += dt; a.visual.mixer.update(dt); } continue;
      }
      // Réflexion : fréquente de près, rare au loin.
      a.acc += dt; a.think -= dt;
      if (a.think <= 0) {
        const step = a.acc; a.acc = 0;
        a.think = a.distance < 160 ? 0.14 + Math.random() * 0.06 : a.distance < 420 ? 0.45 : 1.2;
        this._perceive(a, step, threatPos, player);
        if (a.def.bird) this._birdDecide(a, step);
        else { this._decide(a, step); if (!a.visual) this._move(a, step, false); }
      }
      if (a.def.bird) this._birdMove(a, dt);
      if (a.visual) {
        if (!a.def.bird) this._move(a, dt, true);
        const v = a.visual;
        v.group.position.copy(a.pos); v.group.rotation.set(a.pitch, a.yaw, 0, 'YXZ');
        _sphere.center.copy(a.pos); _sphere.center.y += a.def.body.back * a.scale * 0.6; _sphere.radius = a.def.body.length * a.scale * 1.4 + 0.4;
        a.visible = _frustum.intersectsSphere(_sphere);
        v.group.visible = a.visible || a.distance < 25;
        this._play(a, this._clipFor(a), 0.28, a.state === 'alert' || a.phase === 'down' || a.phase === 'up');
        if (v.group.visible || a.distance < 60) {
          const act = v.current, name = a.anim, sp = this.models.get(a.species).speeds[name];
          if (act) act.timeScale = sp && a.speed > 0.1 ? clamp(a.speed / (sp * a.scale), a.fly > 0.15 ? 0.9 : 0.5, 2.4) : 1;
          v.mixer.update(dt);
        }
      }
    }
  }

  _decay(dt) {
    for (const a of this.animals) {
      if (a.fear > 0) a.fear = Math.max(0, a.fear - dt / 420);
      const h = a.herd; if (h.avoidT > 0 && a === h.leader) { h.avoidT -= dt; if (h.avoidT <= 0) h.avoid = null; }
    }
    for (let i = this._carcasses.length - 1; i >= 0; i--) {
      const c = this._carcasses[i]; c.t -= dt;
      if (c.t <= 0) { this.game.interact.remove(c.ix); this._release(c.a); const k = this.animals.indexOf(c.a); if (k >= 0) this.animals.splice(k, 1); this._carcasses.splice(i, 1); }
    }
  }

  // Sens : vue (champ, lumière, brouillard, couvert, posture), ouïe (bruit du joueur, pluie), odorat (sous le vent).
  _perceive(a, dt, tp, player) {
    const game = this.game, env = game.env, w = game.world, s = a.def.senses, wary = this.mode.wary * (DIFFICULTY_WARY[game.config.gameplay.difficulty] || 1) * (1 + a.fear * 0.8);
    const dx = tp.x - a.pos.x, dz = tp.z - a.pos.z, d = Math.hypot(dx, dz) || 0.01;
    let stim = 0, cause = null;
    const driving = !!player.driving;
    if (d < 420 && !player.hidden) {
      // Vue
      const ang = Math.abs(angleDelta(a.yaw, Math.atan2(dx, dz)));
      if (ang < 2.6) {
        const light = env.isNight ? 0.3 : env.isDay ? 1 : 0.65;
        const cover = 1 - 0.5 * w.forestAt(tp.x, tp.z);
        const vis = (driving ? 1.25 : player.visibility) * light * (1 - 0.7 * (env.fogAmount || 0)) * cover * (ang > 1.6 ? 0.6 : 1);
        const range = s.sight * vis * wary;
        if (d < range) {
          _a.set(a.pos.x, a.pos.y + a.def.head[1] * a.scale, a.pos.z); _b.set(tp.x, tp.y + (driving ? 1.2 : player.stance === 'prone' ? 0.3 : player.stance === 'crouch' ? 0.9 : 1.6), tp.z);
          if (d < 14 || w.lineOfSight(_a, _b)) { stim = 1.15 * (1 - d / range) + (d < 10 ? 1 : 0); cause = 'sight'; }
        }
      }
      // Ouïe
      const noise = driving ? 0.45 + Math.min(1, Math.abs(player.driving.speed || 0) / 22) * 0.6 : player.noise;
      const rh = s.hearing * noise * (1 - 0.5 * (env.rain || 0)) * wary * (driving ? 0.75 : 1);
      if (d < rh) { const k = 0.9 * (1 - d / rh); if (k > stim) { stim = k; cause = 'sound'; } }
      // Odorat : l'animal est-il sous le vent du joueur ?
      if (!driving) {
        const wind = env.wind, wl = Math.hypot(wind.x, wind.z) || 1, wx = wind.x / wl, wz = wind.z / wl;
        const along = -(dx * wx + dz * wz), lat = Math.abs(-dx * wz + dz * wx), rs = s.smell * (0.35 + (wind.strength || 0.2) * 1.3) * wary * (player.scentMod || 1);
        if (along > 0 && along < rs && lat < along * 0.32 + 5) { const k = 0.75 * (1 - along / rs); if (k > stim) { stim = k; cause = 'scent'; } }
      }
    }
    if (stim > 0.02) { a.awareness = clamp(a.awareness + stim * 1.5 * dt, 0, 1); if (stim > 1) a.awareness = 1; a.threat = { x: tp.x, z: tp.z, cause }; }
    else a.awareness = Math.max(0, a.awareness - dt * (a.state === 'flee' ? 0.05 : 0.11));
  }

  _activity(a) { const t = this.game.env.time / 3, i = Math.floor(t) % 8, f = t - Math.floor(t), c = a.def.activity; return lerp(c[i], c[(i + 1) % 8], f); }

  _decide(a, dt) {
    const game = this.game, def = a.def, n = a.needs, herd = a.herd, leader = herd.leader && herd.leader.alive ? herd.leader : (herd.leader = herd.members.find((m) => m.alive) || a);
    n.hunger = Math.min(1, n.hunger + dt / 900); n.thirst = Math.min(1, n.thirst + dt / 1500); n.fatigue = Math.min(1, n.fatigue + dt / (a.state === 'flee' ? 90 : 1400));
    a.timer -= dt;
    // Blessure : affaiblissement, puis l'animal se couche.
    if (a.wounded) { a.bleed -= dt; if (a.bleed <= 0 && a.fatal) { this._down(a, a.fatal === 'clean'); return; } }
    const fleeAt = 0.78 - a.fear * 0.3;
    if ((a.awareness > fleeAt || (a.wounded && a.state !== 'flee' && a.bleed > 0)) && a.state !== 'flee') {
      this._startFlee(a); return;
    }
    if (a.state === 'flee') {
      const t = a.threat || herd.home, d = Math.hypot(a.pos.x - t.x, a.pos.z - t.z);
      a.fleeT += dt;
      if ((d > def.fleeDist * (1 + a.fear * 0.6) && a.awareness < 0.45) || a.fleeT > 38) { a.state = 'walk'; a.gait = 'trot'; a.timer = 6 + Math.random() * 6; a.target = this._wanderTarget(a, 60); herd.home = { x: leader.pos.x, z: leader.pos.z }; }
      else if (a.timer <= 0) { a.timer = 0.5; a.heading = this._fleeHeading(a, t); }
      return;
    }
    if (a.awareness > 0.3) {
      if (a.state === 'rest') { if (a.phase !== 'up') { a.phase = 'up'; a.timer = 0.7; } else if (a.timer <= 0) { a.state = 'alert'; a.phase = null; a.timer = 2; } return; }
      if (a.state !== 'alert') { a.state = 'alert'; a.timer = 2 + Math.random() * 2; game.events.emit('animal:alert', { animal: a, cause: a.threat && a.threat.cause }); for (const m of herd.members) if (m !== a && m.alive) m.awareness = Math.max(m.awareness, a.awareness * 0.8); }
      if (a.threat) a.face = Math.atan2(a.threat.x - a.pos.x, a.threat.z - a.pos.z);
      return;
    }
    if (a.state === 'alert') { if (a.timer > 0) return; a.state = 'idle'; a.timer = 1 + Math.random() * 3; a.face = null; }
    if (a.state === 'rest') {
      n.fatigue = Math.max(0, n.fatigue - dt / 120);
      if (a.phase === 'down' && a.timer <= 0) { a.phase = 'lie'; a.timer = 40 + Math.random() * 120; }
      else if (a.phase === 'lie' && a.timer <= 0) { a.phase = 'up'; a.timer = (this.models.get(a.species).durations[def.clips.getUp] || 1.2); }
      else if (a.phase === 'up' && a.timer <= 0) { a.state = 'idle'; a.phase = null; a.timer = 2; }
      return;
    }
    if (a.state === 'graze') { n.hunger = Math.max(0, n.hunger - dt / 60); }
    if (a.state === 'drink') { n.thirst = Math.max(0, n.thirst - dt / 14); }
    // Les suiveurs restent près du meneur.
    if (a !== leader) {
      const lx = leader.pos.x + a.offset.x * (3 + herd.members.length), lz = leader.pos.z + a.offset.z * (3 + herd.members.length);
      const dl = Math.hypot(a.pos.x - lx, a.pos.z - lz);
      if (dl > 9 + herd.members.length * 2 && a.state !== 'walk') { a.state = 'walk'; a.gait = dl > 30 ? 'trot' : 'walk'; a.target = { x: lx, z: lz }; a.timer = 20; return; }
    }
    if (a.state === 'walk') {
      const t = a.target; if (!t || Math.hypot(a.pos.x - t.x, a.pos.z - t.z) < 1.6 || a.timer <= 0) { a.state = a.goal === 'drink' ? 'drink' : 'idle'; a.goal = null; a.timer = a.state === 'drink' ? 8 + Math.random() * 8 : 1 + Math.random() * 3; a.target = null; }
      return;
    }
    if (a.timer > 0) return;
    // Nouveau comportement, selon les besoins et l'heure.
    const act = this._activity(a), r = Math.random();
    if (a !== leader && leader.state === 'rest' && r < 0.7) return this._rest(a);
    if (n.thirst > 0.75 && a === leader) { const w = this._findWater(a); if (w) { a.state = 'walk'; a.gait = 'walk'; a.goal = 'drink'; a.target = w; a.timer = 240; return; } n.thirst = 0.3; }
    if (n.fatigue > 0.8 || (act < 0.4 && r < 0.5 - act)) return this._rest(a);
    if (n.hunger > 0.35 && r < 0.6) { a.state = 'graze'; a.timer = 8 + Math.random() * 18; return; }
    if (r < 0.25 + act * 0.5) { a.state = 'walk'; a.gait = 'walk'; a.target = a === leader ? this._wanderTarget(a, 25 + Math.random() * 60 * act) : { x: a.pos.x + (Math.random() - 0.5) * 12, z: a.pos.z + (Math.random() - 0.5) * 12 }; a.timer = 60; return; }
    if (a.def.clips.special && r > 0.93 && a.visual) { this._play(a, a.def.clips.special, 0.2, true); a.state = 'idle'; a.timer = 1.6; return; }
    a.state = 'idle'; a.timer = 2 + Math.random() * 6;
    if (a.def.call && a.distance < 500 && Math.random() < 0.02 * act) game.events.emit('animal:call', { animal: a, kind: a.def.call, pos: a.pos });
  }

  _rest(a) {
    a.state = 'rest'; const has = a.def.clips.lieDown && this.models.get(a.species).clips.has(a.def.clips.lieDown);
    a.phase = has ? 'down' : 'lie'; a.timer = has ? (this.models.get(a.species).durations[a.def.clips.lieDown] || 1.4) : 30 + Math.random() * 90;
  }

  _startFlee(a) {
    if (a.def.bird) { this._takeOff(a); return; }
    const herd = a.herd, game = this.game;
    a.state = 'flee'; a.phase = null; a.fleeT = 0; a.timer = 0; a.face = null; a.goal = null;
    a.fear = Math.min(1, a.fear + 0.35);
    const t = a.threat || { x: game.player.pos.x, z: game.player.pos.z };
    a.threat = t; a.heading = this._fleeHeading(a, t);
    herd.avoid = { x: t.x, z: t.z }; herd.avoidT = 600;             // mémoire : le groupe évite l'endroit une dizaine de minutes
    game.events.emit('animal:flee', { animal: a, cause: t.cause });
    for (const m of herd.members) if (m !== a && m.alive && m.state !== 'flee' && Math.hypot(m.pos.x - a.pos.x, m.pos.z - a.pos.z) < 70) { m.awareness = Math.max(m.awareness, 0.95); m.threat = t; m.think = Math.min(m.think, 0.1 + Math.random() * 0.4); }
  }

  _passable(a, x, z) {
    const w = this.game.world;
    if (Math.abs(x) > w.half - 25 || Math.abs(z) > w.half - 25) return false;
    const depth = w.waterDepthAt(x, z);
    if (depth > (a.def.swims ? 1e9 : 0.25)) return false;
    return w.slopeAt(x, z) < 0.85;
  }

  _fleeHeading(a, t) {
    const away = Math.atan2(a.pos.x - t.x, a.pos.z - t.z), look = 14;
    for (const off of [0, 0.45, -0.45, 0.9, -0.9, 1.5, -1.5, 2.3, -2.3]) {
      const h = away + off + (Math.sin(a.seed + a.fleeT * 0.7) * 0.18);
      if (this._passable(a, a.pos.x + Math.sin(h) * look, a.pos.z + Math.cos(h) * look) && (a.def.swims ? this.game.world.waterDepthAt(a.pos.x + Math.sin(h) * look, a.pos.z + Math.cos(h) * look) < 0.6 || off !== 0 || true : true)) return h;
    }
    return away;
  }

  _wanderTarget(a, r) {
    const h = a.herd.home, w = this.game.world, def = a.def, act = this._activity(a);
    let best = null, bestS = -1;
    for (let i = 0; i < 6; i++) {
      const ang = Math.random() * TAU, x = a.pos.x + Math.sin(ang) * r, z = a.pos.z + Math.cos(ang) * r;
      if (!this._passable(a, x, z) || w.waterDepthAt(x, z) > 0.05) continue;
      if (Math.hypot(x - h.x, z - h.z) > def.home) continue;
      if (a.herd.avoid && Math.hypot(x - a.herd.avoid.x, z - a.herd.avoid.z) < 140) continue;
      const road = w.roadAt(x, z); if (road && road.dist < 8) continue;
      const forest = w.forestAt(x, z), open = 1 - forest;
      const s = Math.random() * 0.5 + (act > 0.6 ? open * def.habitat.grass + forest * def.habitat.forest * 0.5 : forest * def.habitat.forest + open * 0.2);
      if (s > bestS) { bestS = s; best = { x, z }; }
    }
    return best || { x: lerp(a.pos.x, h.x, 0.3), z: lerp(a.pos.z, h.z, 0.3) };
  }

  _findWater(a) {
    const w = this.game.world;
    for (let r = 20; r < 420; r += 30) for (let i = 0; i < 8; i++) {
      const ang = Math.random() * TAU, x = a.pos.x + Math.sin(ang) * r, z = a.pos.z + Math.cos(ang) * r;
      if (!w.inside(x, z)) continue;
      const d = w.waterDepthAt(x, z);
      if (d > 0.02 && d < 0.3) return { x, z };
    }
    return null;
  }

  // Déplacement : cap, allure, relief, eau, obstacles.
  _move(a, dt, full) {
    const w = this.game.world, def = a.def, s = def.speed;
    let want = 0, heading = a.yaw;
    if (a.state === 'flee') { want = s.run * (a.wounded ? 0.62 : 1) * (1 - 0.25 * a.needs.fatigue); heading = a.heading ?? a.yaw; }
    else if (a.state === 'walk' && a.target) { want = a.gait === 'trot' ? s.trot : s.walk; heading = Math.atan2(a.target.x - a.pos.x, a.target.z - a.pos.z); }
    else if (a.face != null) heading = a.face;
    a.speed = damp(a.speed, want, want > a.speed ? 3.2 : 4.5, dt);
    a.yaw = dampAngle(a.yaw, heading, def.turn * (a.state === 'flee' ? 1.6 : 1), dt);
    if (a.speed > 0.02) {
      const nx = a.pos.x + Math.sin(a.yaw) * a.speed * dt, nz = a.pos.z + Math.cos(a.yaw) * a.speed * dt;
      if (this._passable(a, nx, nz)) { a.pos.x = nx; a.pos.z = nz; }
      else if (a.state === 'walk') { a.target = null; a.timer = 0; a.speed = 0; }
      else { a.timer = 0; a.speed *= 0.5; }
      if (full && a.distance < 120) { _v.copy(a.pos); if (w.resolve(_v, def.body.radius * a.scale + 0.15, a.pos.y, a.pos.y + 1, null)) { a.pos.x = _v.x; a.pos.z = _v.z; } }
    }
    const ground = w.heightAt(a.pos.x, a.pos.z), water = w.waterAt(a.pos.x, a.pos.z), draft = def.body.back * a.scale * 0.72;
    a.swim = water - ground > draft;
    a.pos.y = a.swim ? water - draft : ground;
    if (full) {
      const f = def.body.length * a.scale * 0.5, dy = w.heightAt(a.pos.x + Math.sin(a.yaw) * f, a.pos.z + Math.cos(a.yaw) * f) - w.heightAt(a.pos.x - Math.sin(a.yaw) * f, a.pos.z - Math.cos(a.yaw) * f);
      a.pitch = damp(a.pitch, a.swim ? 0 : clamp(-Math.atan2(dy, f * 2), -0.5, 0.5), 6, dt);
    }
  }

  // ---------------------------------------------------------------- oiseaux d'eau
  // Point du lac, au large, dans un rayon r autour de (cx, cz).
  _lakePoint(cx, cz, r) {
    const w = this.game.world;
    for (let i = 0; i < 12; i++) {
      const ang = Math.random() * TAU, d = Math.sqrt(Math.random()) * r, x = cx + Math.sin(ang) * d, z = cz + Math.cos(ang) * d;
      if (w.inside(x, z) && w.isLake(x, z) && w.lakeDistance(x, z) < -12) return { x, z };
    }
    return null;
  }

  _birdDecide(a, dt) {
    const game = this.game, def = a.def;
    a.timer -= dt;
    if (a.wounded) { a.bleed -= dt; if (a.bleed <= 0 && a.fatal) { this._down(a, a.fatal === 'clean'); return; } }
    if (a.state === 'flee') return;                                   // en vol : _birdMove mène jusqu'à l'amerrissage
    if (a.awareness > 0.7 - a.fear * 0.3 || (a.wounded && a.bleed > 0)) { this._takeOff(a); return; }
    if (a.awareness > 0.3) {
      if (a.state !== 'alert') { a.state = 'alert'; a.timer = 3 + Math.random() * 3; a.target = null; game.events.emit('animal:alert', { animal: a, cause: a.threat && a.threat.cause }); }
      return;
    }
    if (a.state === 'alert') { a.state = 'idle'; a.timer = 1 + Math.random() * 3; }
    if (a.timer > 0) return;
    const r = Math.random(), act = this._activity(a);
    if (r < 0.25 + 0.35 * act) { a.state = 'graze'; a.timer = 5 + Math.random() * 9; a.target = null; }
    else if (r < 0.75) {
      const t = this._lakePoint(a.herd.home.x, a.herd.home.z, def.home);
      if (t) { a.state = 'walk'; a.target = t; a.timer = 40; } else { a.state = 'idle'; a.timer = 4; }
    } else {
      a.state = 'idle'; a.timer = 4 + Math.random() * 8; a.target = null;
      if (def.call && a.distance < 400 && Math.random() < 0.25) game.events.emit('animal:call', { animal: a, kind: def.call, pos: a.pos });
    }
  }

  // Envol : le groupe part ensemble vers un point du lac éloigné de la menace et s'y repose.
  _takeOff(a) {
    const game = this.game, herd = a.herd, tx = a.threat ? a.threat.x : a.pos.x, tz = a.threat ? a.threat.z : a.pos.z;
    if (!herd.flyTo || game.time - herd.flyAt > 6) {
      let best = null, bd = -1;
      for (let i = 0; i < 16; i++) { const p = this._lakePoint(a.pos.x, a.pos.z, 460); if (!p) continue; const d = Math.hypot(p.x - tx, p.z - tz); if (d > bd) { bd = d; best = p; } }
      herd.flyTo = best || { x: a.pos.x, z: a.pos.z }; herd.flyAt = game.time; herd.home = { x: herd.flyTo.x, z: herd.flyTo.z };
    }
    a.state = 'flee'; a.target = { x: herd.flyTo.x + a.offset.x * 5, z: herd.flyTo.z + a.offset.z * 5 };
    a.flyT = 0; a.cruise = 9 + Math.random() * 13; a.fear = Math.min(1, a.fear + 0.3);
    game.events.emit('animal:flee', { animal: a, cause: a.threat && a.threat.cause });
    if (a.def.call && a.distance < 500 && Math.random() < 0.4) game.events.emit('animal:call', { animal: a, kind: a.def.call, pos: a.pos });
    for (const m of herd.members) if (m !== a && m.alive && m.state !== 'flee') { m.awareness = 1; m.threat = a.threat; m.think = Math.min(m.think, 0.1 + Math.random() * 0.6); }
  }

  _birdMove(a, dt) {
    const w = this.game.world, s = a.def.speed;
    let want = 0, heading = a.yaw, alt = a.fly || 0;
    if (a.state === 'flee') {
      a.flyT = (a.flyT || 0) + dt;
      const t = a.target || a.pos, d = Math.hypot(t.x - a.pos.x, t.z - a.pos.z);
      if (d > 1) heading = Math.atan2(t.x - a.pos.x, t.z - a.pos.z);
      const landing = d < 60 && a.flyT > 4;
      want = landing ? Math.max(2.5, s.run * d / 60) : s.run;
      alt = damp(alt, landing ? Math.max(0, (a.cruise || 12) * (d - 5) / 60) : (a.cruise || 12), landing ? 2.2 : 0.6, dt);
      if ((landing && d < 6 && alt < 0.5) || a.flyT > 70) {           // amerrissage
        if (a.flyT > 70) { a.pos.x = t.x; a.pos.z = t.z; }
        a.state = 'idle'; a.timer = 6 + Math.random() * 8; a.target = null; a.awareness = Math.min(a.awareness, 0.2); want = 0.6;
      }
    } else if (alt > 0) { alt = damp(alt, 0, 6, dt); if (alt < 0.02) alt = 0; }
    if (a.state === 'walk' && a.target) {
      want = s.walk; heading = Math.atan2(a.target.x - a.pos.x, a.target.z - a.pos.z);
      if (Math.hypot(a.target.x - a.pos.x, a.target.z - a.pos.z) < 1.5) { a.target = null; a.state = 'idle'; a.timer = 3 + Math.random() * 6; }
    }
    a.speed = damp(a.speed, want, a.state === 'flee' ? 1.8 : 3, dt);
    a.yaw = dampAngle(a.yaw, heading, a.def.turn, dt);
    if (a.speed > 0.02) {
      const nx = a.pos.x + Math.sin(a.yaw) * a.speed * dt, nz = a.pos.z + Math.cos(a.yaw) * a.speed * dt;
      if (alt > 0.3 || w.isLake(nx, nz)) { a.pos.x = nx; a.pos.z = nz; } else { a.target = null; a.timer = 0; a.speed = 0; }
    }
    const ground = w.heightAt(a.pos.x, a.pos.z), water = w.waterAt(a.pos.x, a.pos.z), floor = water > ground ? water : ground;
    const climb = (alt - (a.fly || 0)) / Math.max(dt, 1e-3);
    a.fly = alt; a.swim = false;
    a.pos.y = floor + alt + (alt > 0.05 ? 0.05 : Math.sin(this.game.time * 1.3 + a.seed) * 0.012);
    a.pitch = damp(a.pitch, alt > 0.3 ? clamp(-Math.atan2(climb, Math.max(a.speed, 3)), -0.5, 0.5) : 0, 4, dt);
  }

  // ---------------------------------------------------------------- tir et observation
  // Rayon contre les animaux : zone touchée 'vital' | 'head' | 'body' | 'limb'.
  raycast(origin, dir, max = 600) {
    let best = null;
    for (const a of this.animals) {
      _v.subVectors(a.pos, origin); const along = _v.dot(dir);
      const def = a.def, sc = a.scale, reach = def.body.length * sc + 0.5;
      if (along < -reach || along > max + reach) continue;
      if (_v.lengthSq() - along * along > (reach + 0.6) * (reach + 0.6)) continue;
      // Rayon dans le repère de l'animal (mètres du modèle).
      const c = Math.cos(-a.yaw), s = Math.sin(-a.yaw);
      const lo = _a.set((origin.x - a.pos.x) * c + (origin.z - a.pos.z) * s, origin.y - a.pos.y, -(origin.x - a.pos.x) * s + (origin.z - a.pos.z) * c).divideScalar(sc);
      const ld = _b.set(dir.x * c + dir.z * s, dir.y, -dir.x * s + dir.z * c);
      if (!a.alive) { const t = raySphere(lo, ld, 0, def.body.radius, 0, def.body.length * 0.55); if (t !== null && t * sc < max && (!best || t * sc < best.distance)) best = { animal: a, distance: t * sc, zone: 'body' }; continue; }
      const b = def.body, r = b.radius, y = b.back - r, half = b.length * 0.5 - r * 0.6;
      let t = rayCapsuleZ(lo, ld, y, -half, half, r), zone = 'body';
      const th = raySphere(lo, ld, def.head[0], def.head[1], def.head[2], def.head[3] * 1.15);
      const tn = rayCapsule(lo, ld, 0, y + r * 0.4, half, def.head[0], def.head[1], def.head[2], r * 0.55);     // encolure
      if (tn !== null && (t === null || tn < t)) { t = tn; zone = 'body'; }
      if (th !== null && (t === null || th < t + 0.05)) { t = th; zone = 'head'; }
      if (zone === 'body' && t !== null && raySphere(lo, ld, def.vitals[0], def.vitals[1], def.vitals[2], def.vitals[3]) !== null) zone = 'vital';
      if (t === null && !def.bird) { for (const lz of [half * 0.85, -half * 0.85]) { const tl = rayCapsule(lo, ld, 0, 0.05, lz, 0, y, lz, r * 0.42); if (tl !== null && (t === null || tl < t)) { t = tl; zone = 'limb'; } } }
      if (t === null) continue;
      const dist = t * sc; if (dist > max) continue;
      if (!best || dist < best.distance) best = { animal: a, distance: dist, zone };
    }
    if (best) best.point = new THREE.Vector3().copy(origin).addScaledVector(dir, best.distance);
    return best;
  }

  // Applique un tir. Sobre : l'animal réagit, s'enfuit ou se couche, sans effet sanglant.
  hit(a, { zone = 'body', energy = 1, from = null } = {}) {
    const game = this.game;
    if (!a || !a.alive) return { ignored: true };
    if (this.mode.protect || this.protect) { this.scare(a.pos, 120, 1, 'shot'); return { protected: true }; }
    a.threat = from ? { x: from.x, z: from.z, cause: 'shot' } : a.threat; a.awareness = 1; a.wounded = 1;
    game.events.emit('animal:hit', { animal: a, zone });
    if (zone === 'head' || (zone === 'vital' && energy > 1.6) || a.def.bird) { this._down(a, true); return { down: true, clean: true }; }
    if (zone === 'vital') { a.fatal = 'clean'; a.bleed = 2 + Math.random() * 3.5; }
    else if (zone === 'body') { if (energy > 0.55) { a.fatal = 'slow'; a.bleed = 25 + Math.random() * 50; } else a.bleed = 30; }
    else { a.bleed = 20; }
    this._startFlee(a);
    return { down: false, zone };
  }

  _down(a, clean) {
    const game = this.game;
    a.alive = false; a.state = 'dead'; a.speed = 0; a.deathT = 0; a.swim = false;
    if (a.visual) this._play(a, this._clipFor(a), 0.15, true);
    const ix = game.interact.add({ pos: () => a.pos, radius: 2.6, aim: 0.7, label: () => `Examiner — ${a.label.toLowerCase()}`, action: () => game.events.emit('animal:inspect', { animal: a }) });
    this._carcasses.push({ a, ix, t: 1500 });
    game.events.emit('animal:down', { animal: a, clean });
    for (const m of a.herd.members) if (m !== a && m.alive) { m.awareness = 1; m.threat = a.threat; }
  }

  // Retire un animal abattu du monde (prélèvement validé par le jeu).
  collect(a) {
    const i = this._carcasses.findIndex((c) => c.a === a); if (i < 0) return false;
    this.game.interact.remove(this._carcasses[i].ix); this._carcasses.splice(i, 1);
    this._release(a); const k = this.animals.indexOf(a); if (k >= 0) this.animals.splice(k, 1);
    return true;
  }

  // Animaux présents dans le cadre de la caméra, non masqués par le relief : pour la photo et les jumelles.
  inView(camera, maxDist = 400) {
    const out = [], game = this.game;
    _pm.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse); _frustum.setFromProjectionMatrix(_pm);
    _o.setFromMatrixPosition(camera.matrixWorld);
    const tanHalf = Math.tan((camera.fov * Math.PI) / 360);
    for (const a of this.animals) {
      if (!a.visual) continue;
      const h = a.def.body.back * a.scale;
      _a.set(a.pos.x, a.pos.y + h * 0.7, a.pos.z);
      const d = _a.distanceTo(_o); if (d > maxDist) continue;
      _sphere.center.copy(_a); _sphere.radius = h * 0.4;
      if (!_frustum.intersectsSphere(_sphere)) continue;
      if (!game.world.lineOfSight(_o, _a)) continue;
      _d.copy(_a).project(camera);
      out.push({ animal: a, distance: d, x: _d.x, y: _d.y, size: (h * 1.3) / (2 * d * tanHalf), centered: 1 - Math.min(1, Math.hypot(_d.x, _d.y)) });
    }
    return out.sort((p, q2) => q2.size - p.size);
  }

  // ---------------------------------------------------------------- sauvegarde
  serialize() {
    const data = { cfg: this.cfg };
    if (this.mode.persistent) data.animals = this.animals.filter((a) => a.alive).map((a) => ({ s: a.species, v: a.variant.id, x: +a.pos.x.toFixed(1), z: +a.pos.z.toFixed(1), h: a.herd.id, hx: +a.herd.home.x.toFixed(0), hz: +a.herd.home.z.toFixed(0), age: a.age, w: a.weight, sc: +a.scale.toFixed(3), f: +a.fear.toFixed(2) }));
    return data;
  }

  deserialize(data) {
    if (!data || !data.cfg) return;
    this.configure(data.cfg);
    if (!data.animals || !this.mode.persistent) return;
    this.clear();
    const herds = new Map();
    for (const r of data.animals) {
      if (!SPECIES[r.s] || !this.models.has(r.s)) continue;
      const [a] = this.spawnHerd(r.s, r.x, r.z, 1, { variant: r.v });
      if (!a) continue;
      a.pos.set(r.x, this.game.world.heightAt(r.x, r.z), r.z); a.age = r.age; a.weight = r.w; a.scale = r.sc || a.scale; a.fear = r.f || 0;
      let h = herds.get(r.h); if (!h) { h = a.herd; h.home = { x: r.hx, z: r.hz }; herds.set(r.h, h); } else { h.members.push(a); a.herd = h; }
    }
  }
}

// ---------------------------------------------------------------- intersections (repère du modèle)
function raySphere(o, d, cx, cy, cz, r) {
  const ox = o.x - cx, oy = o.y - cy, oz = o.z - cz, b = ox * d.x + oy * d.y + oz * d.z, c = ox * ox + oy * oy + oz * oz - r * r, h = b * b - c;
  if (h < 0) return null; const t = -b - Math.sqrt(h); return t > 0 ? t : (c < 0 ? 0 : null);
}
// Capsule entre deux points quelconques.
function rayCapsule(o, d, ax, ay, az, bx, by, bz, r) {
  const bax = bx - ax, bay = by - ay, baz = bz - az, oax = o.x - ax, oay = o.y - ay, oaz = o.z - az;
  const baba = bax * bax + bay * bay + baz * baz, bard = bax * d.x + bay * d.y + baz * d.z, baoa = bax * oax + bay * oay + baz * oaz;
  const rdoa = d.x * oax + d.y * oay + d.z * oaz, oaoa = oax * oax + oay * oay + oaz * oaz;
  const A = baba - bard * bard, B = baba * rdoa - baoa * bard, C = baba * oaoa - baoa * baoa - r * r * baba;
  let h = B * B - A * C;
  if (h >= 0 && A > 1e-9) {
    const t = (-B - Math.sqrt(h)) / A, y = baoa + t * bard;
    if (y > 0 && y < baba) return t > 0 ? t : null;
    const ex = y <= 0 ? oax : o.x - bx, ey = y <= 0 ? oay : o.y - by, ez = y <= 0 ? oaz : o.z - bz;
    const b2 = d.x * ex + d.y * ey + d.z * ez, c2 = ex * ex + ey * ey + ez * ez - r * r; h = b2 * b2 - c2;
    if (h > 0) { const t2 = -b2 - Math.sqrt(h); return t2 > 0 ? t2 : null; }
  }
  return null;
}
const rayCapsuleZ = (o, d, y, z0, z1, r) => rayCapsule(o, d, 0, y, z0, 0, y, z1, r);
