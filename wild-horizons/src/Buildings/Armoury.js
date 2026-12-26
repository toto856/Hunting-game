// Armurerie du chalet : vitrine à fusils en bois (porte vitrée, râtelier, tiroirs à munitions, éclairage intérieur).
// Les armes exposées sont celles réellement rangées dans le rangement « storage_armoury » : elles disparaissent de la
// vitrine quand le joueur les prend, et y reviennent quand il les range.
import * as THREE from 'three';
import { loadRifle, buildShotgun, displayCopy, ammoBox } from '../Weapons/Models.js';

export const ARMOURY_SIZE = { w: 0.62, d: 0.34, h: 2.02 };   // largeur, profondeur, hauteur (m)
const W = ARMOURY_SIZE.w, D = ARMOURY_SIZE.d, H = ARMOURY_SIZE.h;

// Planche avec coordonnées de texture en mètres : la texture de bois (1 × 2 m) suit le fil, donné par grain = 'x' | 'y' | 'z'.
function board(mat, sx, sy, sz, x, y, z, grain = 'y') {
  const geo = new THREE.BoxGeometry(sx, sy, sz), uv = geo.attributes.uv;
  const size = { x: sx, y: sy, z: sz }, faces = [['z', 'y'], ['z', 'y'], ['x', 'z'], ['x', 'z'], ['x', 'y'], ['x', 'y']];
  const ou = Math.random(), ov = Math.random();
  for (let f = 0; f < 6; f++) {
    const [au, av] = faces[f], along = au === grain;
    for (let i = f * 4; i < f * 4 + 4; i++) {
      const u = uv.getX(i) * size[au], v = uv.getY(i) * size[av];
      uv.setXY(i, (along ? v : u) / 1.0 + ou, (along ? u : v) / 2.0 + ov);
    }
  }
  const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.castShadow = true; m.receiveShadow = true;
  return m;
}

export async function buildArmoury(game, b, def, mats) {
  const root = new THREE.Group(); root.name = 'armoury';
  root.position.set(def.pos[0], def.pos[1], def.pos[2]); root.rotation.y = def.rotY || 0;
  const wood = mats.timber || new THREE.MeshStandardMaterial({ color: 0x6b4a2e, roughness: 0.6, defines: { WH_INDOOR: 1 } });
  const felt = new THREE.MeshStandardMaterial({ color: 0x18261c, roughness: 0.97, defines: { WH_INDOOR: 1 } }); felt.name = 'armoury_felt';
  const brass = new THREE.MeshStandardMaterial({ color: 0xb8924a, roughness: 0.38, metalness: 1, defines: { WH_INDOOR: 1 } }); brass.name = 'armoury_brass';
  // Vitre claire : presque invisible de face, un simple reflet (la vitre des fenêtres du chalet est trop laiteuse pour une vitrine).
  const glass = new THREE.MeshStandardMaterial({ color: 0xeaf4f4, transparent: true, opacity: 0.07, roughness: 0.03, metalness: 0, envMapIntensity: 0.35, depthWrite: false, defines: { WH_INDOOR: 1 } }); glass.name = 'armoury_glass';
  const led = new THREE.MeshBasicMaterial({ color: new THREE.Color(1.0, 0.86, 0.62).multiplyScalar(3.0) }); led.name = 'armoury_led';
  const t = 0.022, iw = W - 2 * t;         // épaisseur des panneaux, largeur intérieure

  // Caisse : socle, côtés, fond feutré, tablettes, chapeau et corniche.
  root.add(board(wood, W - 0.03, 0.08, D - 0.04, 0, 0.04, (D - 0.04) / 2, 'x'));
  root.add(board(wood, t, H - 0.08, D, -(W - t) / 2, 0.08 + (H - 0.08) / 2, D / 2), board(wood, t, H - 0.08, D, (W - t) / 2, 0.08 + (H - 0.08) / 2, D / 2));
  root.add(board(felt, iw, H - 0.1, 0.008, 0, 0.08 + (H - 0.1) / 2, 0.006));
  root.add(board(wood, iw, 0.02, D - 0.012, 0, 0.09, D / 2 + 0.006, 'x'));                 // fond de caisse
  root.add(board(wood, iw, 0.024, D - 0.03, 0, 0.412, D / 2 - 0.003, 'x'));                // tablette des crosses
  root.add(board(felt, iw - 0.03, 0.004, D - 0.09, 0, 0.426, D / 2 - 0.01));               // tapis de feutre
  root.add(board(wood, iw, 0.02, D - 0.1, 0, 1.72, (D - 0.1) / 2 + 0.01, 'x'));            // tablette haute (munitions)
  root.add(board(wood, W + 0.04, 0.03, D + 0.03, 0, H - 0.015, D / 2 + 0.005, 'x'));       // chapeau
  root.add(board(wood, W + 0.02, 0.045, 0.02, 0, H - 0.052, D + 0.004, 'x'));              // corniche
  // Tiroirs à munitions.
  for (const y of [0.175, 0.325]) {
    root.add(board(wood, iw - 0.008, 0.138, 0.02, 0, y, D - 0.01, 'x'));
    for (const x of [-0.13, 0.13]) { const k = new THREE.Mesh(new THREE.SphereGeometry(0.011, 12, 8), brass); k.position.set(x, y, D + 0.008); root.add(k); }
  }
  // Râtelier : traverse et ergots de part et d'autre de chaque canon.
  const slotX = [-0.13, 0.13];
  root.add(board(wood, iw, 0.034, 0.05, 0, 1.3, 0.04, 'x'));
  for (const x of slotX) for (const s of [-1, 1]) {
    const peg = new THREE.Mesh(new THREE.CylinderGeometry(0.007, 0.007, 0.075, 10), wood); peg.rotation.x = Math.PI / 2; peg.position.set(x + s * 0.03, 1.3, 0.1); peg.castShadow = true; root.add(peg);
  }
  // Réglette lumineuse sous le chapeau.
  const strip = board(led, iw - 0.08, 0.008, 0.014, 0, H - 0.034, D - 0.05); strip.castShadow = false; root.add(strip);

  // Porte vitrée (charnières à gauche) : cadre, vitre, bouton et entrée de serrure.
  const door = new THREE.Group(); door.name = 'armoury_door'; door.userData.whMoving = true;
  const dw = W - 0.004, dy0 = 0.405, dh = H - 0.075 - dy0, st = 0.05;
  door.position.set(-W / 2 + 0.002, 0, D + 0.011);
  door.add(board(wood, st, dh, 0.02, st / 2, dy0 + dh / 2, 0), board(wood, st, dh, 0.02, dw - st / 2, dy0 + dh / 2, 0));
  door.add(board(wood, dw - 2 * st, st, 0.02, dw / 2, dy0 + st / 2, 0, 'x'), board(wood, dw - 2 * st, st, 0.02, dw / 2, dy0 + dh - st / 2, 0, 'x'));
  const pane = new THREE.Mesh(new THREE.BoxGeometry(dw - 2 * st + 0.01, dh - 2 * st + 0.01, 0.004), glass); pane.position.set(dw / 2, dy0 + dh / 2, 0); pane.renderOrder = 3; door.add(pane);
  const knob = new THREE.Mesh(new THREE.SphereGeometry(0.013, 12, 8), brass); knob.position.set(dw - st / 2, 1.12, 0.02); door.add(knob);
  const lock = new THREE.Mesh(new THREE.CylinderGeometry(0.011, 0.011, 0.004, 14), brass); lock.rotation.x = Math.PI / 2; lock.position.set(dw - st / 2, 1.04, 0.011); door.add(lock);
  root.add(door);

  // Armes exposées : debout, crosse sur la tablette, canon dans le râtelier, vues de profil et légèrement tournées.
  const shown = {};
  const stand = (model, x, butt, turn) => {              // butt : distance de l'origine de l'arme au talon de crosse
    const pivot = new THREE.Group(); pivot.userData.whMoving = true;
    model.rotation.x = Math.PI / 2;                       // bouche vers le haut
    pivot.add(model); pivot.rotation.y = Math.PI / 2 + turn; // profil face à la porte
    pivot.position.set(x, 0.43 + butt, 0.13);
    root.add(pivot); return pivot;
  };
  let rifle = null;
  try { rifle = displayCopy(await loadRifle(game)); } catch (err) { console.warn('[armurerie] carabine non chargée :', err && err.message ? err.message : err); }
  if (rifle) shown.rifle = stand(rifle, slotX[0], 0.305, 0.22);
  shown.shotgun = stand(displayCopy(buildShotgun()), slotX[1], 0.376, -0.22);
  // Boîtes de cartouches sur la tablette haute.
  const boxes = { ammo_308: [], ammo_12: [] };
  for (let i = 0; i < 3; i++) {
    const a = ammoBox('.308 WIN', '20 cartouches · 11,7 g', '#51602e'); a.position.set(-0.2 + (i % 2) * 0.105, 1.7525 + Math.floor(i / 2) * 0.046, 0.1 + (i === 2 ? 0.01 : 0)); a.rotation.y = (i - 1) * 0.06;
    const s = ammoBox('CAL. 12', '25 cartouches · plomb n° 6', '#8a2a20', 0.11, 0.07, 0.07); s.position.set(0.075 + (i % 2) * 0.118, 1.765 + Math.floor(i / 2) * 0.071, 0.1); s.rotation.y = (1 - i) * 0.05;
    for (const m of [a, s]) { m.userData.whMoving = true; root.add(m); }
    boxes.ammo_308.push(a); boxes.ammo_12.push(s);
  }

  const armoury = {
    root, door, shown, boxes, open: 0, target: 0,
    // Reflète le contenu réel du rangement.
    refresh() {
      const c = game.inventory ? game.inventory.container('storage_armoury').items : {};
      for (const id in shown) shown[id].visible = (c[id] || 0) > 0;
      const n308 = Math.min(3, Math.ceil((c.ammo_308 || 0) / 20)), n12 = Math.min(3, Math.ceil((c.ammo_12 || 0) / 25));
      boxes.ammo_308.forEach((m, i) => { m.visible = i < n308; }); boxes.ammo_12.forEach((m, i) => { m.visible = i < n12; });
    },
    setOpen(on) { this.target = on ? 1 : 0; },
    update(rdt) {
      if (this.open === this.target) return;
      this.open = this.target > this.open ? Math.min(1, this.open + rdt * 1.8) : Math.max(0, this.open - rdt * 1.8);
      const k = this.open * this.open * (3 - 2 * this.open);
      door.rotation.y = -k * 1.75;
    },
  };
  armoury.refresh();
  return armoury;
}
