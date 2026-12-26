// Couvert au sol : fougères, arbustes, orties, rochers moussus, souches, branches mortes.
// Modèles photographiques (Poly Haven, CC0) instanciés autour de la caméra ; l'implantation
// est fixe (même monde à chaque partie) et les gros rochers et souches sont des obstacles.
import * as THREE from 'three';
import { Rng, Noise2D, smoothstep } from '../Core/MathUtil.js';

// kind : modèle, densité (par 100 m²), échelle, biome, obstacle
const KINDS = [
  { id: 'fern', model: 'nature/fern_02', per100: 5.2, scale: [0.7, 1.5], where: 'forest', alpha: true, cap: 1400 },
  { id: 'shrub1', model: 'nature/shrub_01', per100: 0.55, scale: [1.0, 2.0], where: 'edge', alpha: true, cap: 260 },
  { id: 'shrub3', model: 'nature/shrub_03', per100: 0.9, scale: [1.0, 2.2], where: 'edge', alpha: true, cap: 420 },
  { id: 'nettle', model: 'nature/nettle_plant', per100: 1.3, scale: [1.0, 1.9], where: 'wet', alpha: true, cap: 520 },
  { id: 'dandelion', model: 'nature/dandelion_01', per100: 1.6, scale: [1.0, 1.6], where: 'meadow', alpha: true, cap: 520, seasonal: true },
  { id: 'rocks1', model: 'nature/rock_moss_set_01', per100: 0.5, scale: [0.6, 1.9], where: 'rocky', cap: 260, solid: 0.38 },
  { id: 'rocks2', model: 'nature/rock_moss_set_02', per100: 0.42, scale: [0.6, 2.2], where: 'rocky', cap: 240, solid: 0.38 },
  { id: 'boulder', model: 'nature/boulder_01', per100: 0.07, scale: [0.8, 2.4], where: 'slope', cap: 60, solid: 0.42 },
  { id: 'stump1', model: 'nature/tree_stump_01', per100: 0.16, scale: [0.8, 1.3], where: 'forest', cap: 90, solid: 0.4 },
  { id: 'stump2', model: 'nature/tree_stump_02', per100: 0.14, scale: [0.8, 1.3], where: 'forest', cap: 80, solid: 0.4 },
  { id: 'branch', model: 'nature/dead_branch_01', per100: 0.5, scale: [0.7, 1.4], where: 'forest', cap: 260, flat: true },
  { id: 'branches', model: 'nature/dry_branches_01', per100: 0.3, scale: [0.6, 1.2], where: 'forest', cap: 160, flat: true },
];
const CELL = 32;

export class GroundCover {
  async init(game) {
    const world = game.world;
    this.group = new THREE.Group(); this.group.name = 'CouvertAuSol'; game.scene.add(this.group);
    const gltfs = await Promise.all(KINDS.map((k) => game.assets.gltf(`models/${k.model}.glb`)));
    this.kinds = KINDS.map((def, ki) => {
      const scene = gltfs[ki].scene; scene.updateMatrixWorld(true);
      const pieces = [];
      // Chaque maillage du modèle est une variante : recentrée, posée au sol.
      scene.traverse((o) => { if (o.isMesh) this._collect(o, pieces, def); });
      const meshes = pieces.map((p) => {
        const im = new THREE.InstancedMesh(p.geo, p.mat, def.cap);
        im.frustumCulled = false; im.count = 0; im.castShadow = !def.flat; im.receiveShadow = true; im.matrixAutoUpdate = false;
        im.instanceMatrix.setUsage(THREE.DynamicDrawUsage); if (def.alpha) im.layers.set(1);
        this.group.add(im);
        return { im, base: p.base, radius: p.radius, n: 0 };
      });
      return { def, meshes };
    });
    this._scatter(game, world);
    this._tmp = new THREE.Matrix4(); this._m = new THREE.Matrix4(); this._frustum = new THREE.Frustum(); this._sphere = new THREE.Sphere();
    this._q = new THREE.Quaternion(); this._p = new THREE.Vector3(); this._s = new THREE.Vector3(); this._e = new THREE.Euler();
  }

  _collect(mesh, pieces, def) {
    {
      const box = new THREE.Box3().setFromObject(mesh);
      const c = box.getCenter(new THREE.Vector3()), size = box.getSize(new THREE.Vector3());
      const base = new THREE.Matrix4().makeTranslation(-c.x, -box.min.y - (def.solid ? size.y * 0.12 : 0), -c.z).multiply(mesh.matrixWorld);
      const mat = mesh.material;
      if (def.alpha) { mat.alphaTest = 0.4; mat.transparent = false; mat.side = THREE.DoubleSide; mat.depthWrite = true; mat.alphaToCoverage = true; }
      mat.defines = { ...(mat.defines || {}), WH_SNOW_SCALE: def.alpha ? '0.7' : '1.0' };
      pieces.push({ src: mesh, geo: mesh.geometry, mat, base, radius: Math.max(size.x, size.z) * 0.5, height: size.y });
    }
  }

  _scatter(game, world) {
    const rng = new Rng(world.def.seed + 4242), noise = new Noise2D(world.def.seed + 31);
    const n = Math.ceil(world.size / CELL);
    this.cellsPerSide = n; this.cells = Array.from({ length: n * n }, () => []);
    const half = world.half;
    let solids = 0;
    this.kinds.forEach((kind, ki) => {
      const def = kind.def, count = Math.floor(def.per100 * (world.size * world.size) / 100);
      for (let i = 0; i < count; i++) {
        const x = -half + 4 + rng.next() * (world.size - 8), z = -half + 4 + rng.next() * (world.size - 8);
        const r1 = rng.next(), r2 = rng.next(), r3 = rng.next(), r4 = rng.next();
        const b = world.biomeAt(x, z);
        if (b.bare > 0.3 || b.dirt > 0.45 || b.gravel > 0.6) continue;
        const y = world.heightAt(x, z);
        if (y < 0.25) continue;
        const slope = world.slopeAt(x, z);
        const clump = noise.noise(x * 0.03, z * 0.03) * 0.5 + 0.5;
        let p = 0;
        if (def.where === 'forest') p = smoothstep(0.3, 0.7, b.forest) * (0.3 + clump);
        else if (def.where === 'edge') p = smoothstep(0.1, 0.35, b.forest) * (1 - smoothstep(0.5, 0.8, b.forest)) * 1.6 + b.grass * 0.25 * clump;
        else if (def.where === 'wet') p = Math.max(b.wet * 0.9, b.marsh) * (y < 12 ? 1 : 0.2) + smoothstep(0.2, 0.5, b.forest) * 0.15 * clump;
        else if (def.where === 'meadow') p = b.grass * (1 - b.forest) * (0.4 + clump);
        else if (def.where === 'rocky') p = 0.25 + smoothstep(0.25, 0.6, slope) * 1.2 + (world.riverDistance(x, z) < 9 ? 1.5 : 0) + smoothstep(220, 330, y) * 0.8;
        else if (def.where === 'slope') p = smoothstep(0.3, 0.6, slope) * 2 + (world.riverDistance(x, z) < 12 ? 2 : 0) + smoothstep(240, 340, y) * 1.5;
        if (r1 > p) continue;
        if (def.where !== 'rocky' && def.where !== 'slope' && slope > 0.8) continue;
        const s = def.scale[0] + r2 * r2 * (def.scale[1] - def.scale[0]);
        const variant = Math.floor(r3 * kind.meshes.length);
        const item = { k: ki, v: variant, x, y, z, s, rot: r4 * 6.283, tilt: def.solid || def.flat ? slope : 0 };
        if (def.solid) {
          const rad = kind.meshes[variant].radius * s * def.solid * 2;
          if (rad > 0.28 && world.roadAt(x, z) && world.roadAt(x, z).dist < 2.5) continue;
          if (rad > 0.28) { world.addCircle(x, z, rad, y - 1, y + rad * 1.6, 'rock'); solids++; }
        }
        const cx = Math.floor((x + half) / CELL), cz = Math.floor((z + half) / CELL);
        this.cells[cz * n + cx].push(item);
      }
    });
    this.solidCount = solids;
  }

  update() {
    const game = this.game, cam = game.camera, cp = cam.position, world = game.world;
    const R = game.quality.coverRadius, R2 = R * R, n = this.cellsPerSide, half = world.half;
    for (const kind of this.kinds) for (const m of kind.meshes) m.n = 0;
    this._m.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); this._frustum.setFromProjectionMatrix(this._m);
    const autumnOff = game.env.season >= 2;
    const up = _up;
    for (let cz = Math.max(0, Math.floor((cp.z - R + half) / CELL)); cz <= Math.min(n - 1, Math.floor((cp.z + R + half) / CELL)); cz++)
      for (let cx = Math.max(0, Math.floor((cp.x - R + half) / CELL)); cx <= Math.min(n - 1, Math.floor((cp.x + R + half) / CELL)); cx++) {
        for (const it of this.cells[cz * n + cx]) {
          const dx = it.x - cp.x, dz = it.z - cp.z, dy = it.y - cp.y, d2 = dx * dx + dz * dz + dy * dy;
          const kind = this.kinds[it.k], def = kind.def;
          const far = def.solid ? R2 * 2.6 : R2;
          if (d2 > far) continue;
          if (def.seasonal && autumnOff) continue;
          const m = kind.meshes[it.v];
          if (m.n >= def.cap) continue;
          this._sphere.center.set(it.x, it.y, it.z); this._sphere.radius = m.radius * it.s + 3;
          if (!this._frustum.intersectsSphere(this._sphere)) continue;
          const fade = 1 - smoothstep(far * 0.72, far, d2);
          const s = it.s * (def.solid ? 1 : fade);
          this._q.setFromAxisAngle(up, it.rot);
          this._tmp.compose(this._p.set(it.x, it.y, it.z), this._q, this._s.set(s, s, s)).multiply(m.base);
          this._tmp.toArray(m.im.instanceMatrix.array, m.n * 16); m.n++;
        }
      }
    for (const kind of this.kinds) for (const m of kind.meshes) {
      m.im.count = m.n; m.im.visible = m.n > 0;
      if (m.n) { m.im.instanceMatrix.clearUpdateRanges(); m.im.instanceMatrix.addUpdateRange(0, m.n * 16); m.im.instanceMatrix.needsUpdate = true; }
    }
  }
}
const _up = new THREE.Vector3(0, 1, 0);
