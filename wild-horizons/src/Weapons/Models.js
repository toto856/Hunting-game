// Modèles d'armes, communs à la vue à la première personne et à l'armurerie du chalet.
//   carabine : modèle Poly Haven CC0 « bolt_action_rifle_7_62 » (assets/models/props/hunting_rifle.glb), avec sa lunette ;
//   fusil superposé calibre 12 : procédural (canons, bande ventilée, bascule, crosse en noyer), remplaçable.
// Convention : la bouche du canon pointe vers −Z, le dessus de l'arme vers +Y, la détente près de l'origine.
import * as THREE from 'three';

let _walnut = null;
// Veinage de noyer : dégradé brun et stries sombres dans le sens de la longueur (texture U).
function walnutTexture() {
  if (_walnut) return _walnut;
  const c = document.createElement('canvas'); c.width = 512; c.height = 128;
  const g = c.getContext('2d');
  const grad = g.createLinearGradient(0, 0, 512, 0); grad.addColorStop(0, '#5a3418'); grad.addColorStop(0.5, '#6b3f1f'); grad.addColorStop(1, '#4e2c14');
  g.fillStyle = grad; g.fillRect(0, 0, 512, 128);
  let s = 7; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < 150; i++) {
    const y = rnd() * 128, w = 0.5 + rnd() * 2.2, a = 0.08 + rnd() * 0.28;
    g.strokeStyle = rnd() > 0.25 ? `rgba(28,13,5,${a})` : `rgba(150,96,50,${a * 0.6})`; g.lineWidth = w;
    g.beginPath(); g.moveTo(0, y);
    for (let x = 0; x <= 512; x += 32) g.lineTo(x, y + Math.sin(x * 0.012 + i) * (3 + rnd() * 5));
    g.stroke();
  }
  _walnut = new THREE.CanvasTexture(c); _walnut.colorSpace = THREE.SRGBColorSpace; _walnut.wrapS = _walnut.wrapT = THREE.RepeatWrapping; _walnut.anisotropy = 8;
  return _walnut;
}

// Profil 2D (z de l'arme, y) extrudé dans l'épaisseur, arêtes adoucies.
function slab(points, thick, bevel, mat) {
  const sh = new THREE.Shape(); points.forEach(([z, y], i) => (i ? sh.lineTo(z, y) : sh.moveTo(z, y))); sh.closePath();
  const geo = new THREE.ExtrudeGeometry(sh, { depth: thick - bevel * 2, bevelEnabled: bevel > 0, bevelThickness: bevel, bevelSize: bevel, bevelSegments: 3, curveSegments: 8 });
  geo.translate(0, 0, -(thick - bevel * 2) / 2); geo.rotateY(-Math.PI / 2);
  // Coordonnées de texture d'après la position : veinage le long de l'arme.
  const p = geo.attributes.position, uv = geo.attributes.uv;
  for (let i = 0; i < p.count; i++) uv.setXY(i, p.getZ(i) * 2.2, p.getY(i) * 6 + p.getX(i) * 3);
  return new THREE.Mesh(geo, mat);
}
const tube = (mat, r, l, x, y, z, r2 = r, seg = 18) => { const o = new THREE.Mesh(new THREE.CylinderGeometry(r2, r, l, seg), mat); o.rotation.x = Math.PI / 2; o.position.set(x, y, z); return o; };
const block = (mat, w, h, d, x, y, z) => { const o = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat); o.position.set(x, y, z); return o; };

export function buildShotgun() {
  const blued = new THREE.MeshStandardMaterial({ color: 0x16181c, roughness: 0.3, metalness: 0.92 });
  const coin = new THREE.MeshStandardMaterial({ color: 0x8d9096, roughness: 0.36, metalness: 0.9 });
  const wood = new THREE.MeshStandardMaterial({ map: walnutTexture(), color: 0xffffff, roughness: 0.42, metalness: 0 });
  const rubber = new THREE.MeshStandardMaterial({ color: 0x0d0d0e, roughness: 0.85 });
  const brass = new THREE.MeshStandardMaterial({ color: 0xc9a24a, roughness: 0.35, metalness: 1 });
  const bore = new THREE.MeshBasicMaterial({ color: 0x020202 });
  const g = new THREE.Group(); g.name = 'shotgun';
  // Canons superposés, bande ventilée, guidon.
  g.add(tube(blued, 0.0112, 0.71, 0, 0.0125, -0.5, 0.0106), tube(blued, 0.0112, 0.71, 0, -0.0105, -0.5, 0.0106));
  g.add(tube(bore, 0.0092, 0.002, 0, 0.0125, -0.8556), tube(bore, 0.0092, 0.002, 0, -0.0105, -0.8556));
  g.add(block(blued, 0.005, 0.014, 0.69, 0.0085, 0.001, -0.5), block(blued, 0.005, 0.014, 0.69, -0.0085, 0.001, -0.5));
  g.add(block(blued, 0.0075, 0.0022, 0.7, 0, 0.0292, -0.5));
  for (let i = 0; i < 16; i++) g.add(block(blued, 0.004, 0.0052, 0.008, 0, 0.0256, -0.165 - i * 0.0445));
  const bead = new THREE.Mesh(new THREE.SphereGeometry(0.0024, 10, 8), brass); bead.position.set(0, 0.0318, -0.846); g.add(bead);
  // Bascule (acier gris), clé d'ouverture, pontet et détente.
  g.add(slab([[-0.148, 0.026], [-0.03, 0.026], [-0.012, 0.016], [-0.012, -0.03], [-0.04, -0.036], [-0.148, -0.03]], 0.043, 0.004, coin));
  g.add(slab([[-0.075, 0.0262], [-0.035, 0.0262], [-0.022, 0.03], [-0.03, 0.034], [-0.075, 0.0295]], 0.011, 0.0015, blued));
  const ring = new THREE.TorusGeometry(0.021, 0.0022, 8, 20, Math.PI); ring.rotateZ(Math.PI); ring.rotateY(Math.PI / 2);   // demi-anneau sous la bascule, dans le plan de l'arme
  const guard = new THREE.Mesh(ring, blued); guard.position.set(0, -0.034, -0.045); g.add(guard);
  g.add(slab([[-0.05, -0.034], [-0.043, -0.034], [-0.047, -0.05], [-0.053, -0.05]], 0.005, 0.001, brass));
  // Devant et crosse en noyer, plaque de couche.
  g.add(slab([[-0.42, 0.002], [-0.152, 0.004], [-0.152, -0.034], [-0.2, -0.04], [-0.4, -0.03]], 0.046, 0.009, wood));
  g.add(slab([[-0.012, 0.02], [0.05, 0.006], [0.355, -0.012], [0.36, -0.135], [0.335, -0.14], [0.15, -0.078], [0.085, -0.088], [0.05, -0.07], [0.02, -0.045], [-0.012, -0.03]], 0.044, 0.01, wood));
  g.add(slab([[0.357, -0.012], [0.372, -0.014], [0.376, -0.136], [0.36, -0.137]], 0.043, 0.004, rubber));
  return g;
}

// Carabine à verrou : le modèle a sa longueur sur X, bouche vers +X ; on la ramène à la convention commune.
export async function loadRifle(game) {
  const gltf = await game.assets.gltf('models/props/hunting_rifle.glb');
  const inner = gltf.scene.clone(true);
  inner.rotation.y = Math.PI / 2; inner.position.set(0, -0.02, -0.33);
  const g = new THREE.Group(); g.name = 'rifle'; g.add(inner);
  return g;
}

// Copie indépendante (matériaux clonés) pour une arme exposée à l'intérieur.
export function displayCopy(model, indoor = true) {
  const c = model.clone(true);
  c.traverse((o) => {
    if (!o.isMesh) return;
    o.material = o.material.clone();
    if (indoor && !o.material.isMeshBasicMaterial) o.material.defines = { ...(o.material.defines || {}), WH_INDOOR: 1 };
    o.castShadow = false; o.receiveShadow = true; o.frustumCulled = true;
  });
  return c;
}

// Boîte de cartouches étiquetée (dessus et face avant imprimés).
export function ammoBox(label, sub, color, w = 0.1, h = 0.045, d = 0.065) {
  const c = document.createElement('canvas'); c.width = 256; c.height = 128;
  const g = c.getContext('2d');
  g.fillStyle = color; g.fillRect(0, 0, 256, 128);
  g.fillStyle = 'rgba(0,0,0,0.28)'; g.fillRect(0, 92, 256, 36);
  g.strokeStyle = 'rgba(255,255,255,0.55)'; g.lineWidth = 3; g.strokeRect(8, 8, 240, 112);
  g.fillStyle = '#f2ead8'; g.textAlign = 'center'; g.font = '700 44px Georgia, serif'; g.fillText(label, 128, 62);
  g.font = '600 20px Georgia, serif'; g.fillText(sub, 128, 116);
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
  const printed = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.75, defines: { WH_INDOOR: 1 } }), plain = new THREE.MeshStandardMaterial({ color, roughness: 0.75, defines: { WH_INDOOR: 1 } });
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), [plain, plain, printed, plain, printed, plain]);
  m.receiveShadow = true;
  return m;
}
