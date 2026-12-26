// Petits effets des bâtiments : filet d'eau, douche, feu du poêle, fumée de cheminée, et dessin des écrans.
import * as THREE from 'three';

// ---------------------------------------------------------------- eau
export function makeStream(height, shower) {
  const g = new THREE.Group();
  if (!shower) {
    const geo = new THREE.CylinderGeometry(0.0045, 0.0065, height, 8, 6, true); geo.translate(0, -height / 2, 0);
    const mat = new THREE.MeshStandardMaterial({ color: 0xdfeef5, roughness: 0.08, metalness: 0, transparent: true, opacity: 0.6, depthWrite: false });
    mat.defines = { WH_INDOOR: 1 };
    const m = new THREE.Mesh(geo, mat); g.add(m);
    g.userData.tick = (t) => { const k = 1 + Math.sin(t * 31) * 0.12; m.scale.set(k, 1, 2 - k); };
    return g;
  }
  const N = 90, pos = new Float32Array(N * 6), seed = new Float32Array(N * 2);
  for (let i = 0; i < N; i++) {
    const a = Math.random() * Math.PI * 2, r = Math.sqrt(Math.random());
    const x = Math.cos(a) * r, z = Math.sin(a) * r, s = Math.random();
    pos.set([x, 0, z, x, 1, z], i * 6); seed[i * 2] = s; seed[i * 2 + 1] = s;
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('aSeed', new THREE.BufferAttribute(seed, 1));
  const mat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, uniforms: { uTime: { value: 0 }, uH: { value: height } },
    vertexShader: /* glsl */`
      attribute float aSeed; uniform float uTime; uniform float uH; varying float vA;
      void main() {
        float ph = fract(uTime * 1.7 + aSeed);                // chute
        float y = -(ph + position.y * 0.07) * uH;
        float spread = 0.035 + (ph + position.y * 0.07) * 0.2;
        vec3 p = vec3(position.x * spread + 0.25 * (ph + position.y * 0.07) * 0.6, y, position.z * spread);
        vA = 0.55 * smoothstep(0.0, 0.08, ph) * (1.0 - smoothstep(0.85, 1.0, ph));
        gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0);
      }`,
    fragmentShader: /* glsl */`varying float vA; void main() { gl_FragColor = vec4(0.86, 0.92, 0.96, vA); }`,
  });
  const lines = new THREE.LineSegments(geo, mat); lines.frustumCulled = false; g.add(lines);
  g.userData.tick = (t) => { mat.uniforms.uTime.value = t; };
  return g;
}

// ---------------------------------------------------------------- feu
const FLAME_FS = /* glsl */`
  uniform float uTime; uniform float uLevel; varying vec2 vUv;
  float h(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
  float n(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y); }
  void main() {
    vec2 uv = vUv; float t = uTime;
    float f = n(vec2(uv.x * 4.0, uv.y * 3.0 - t * 2.2)) * 0.6 + n(vec2(uv.x * 9.0 + 3.0, uv.y * 6.0 - t * 3.6)) * 0.4;
    float shape = (1.0 - uv.y) * (1.0 - pow(abs(uv.x - 0.5) * 2.0, 1.6));
    float v = smoothstep(0.32, 0.75, f * 0.75 + shape * 0.75 - uv.y * 0.35) * uLevel;
    vec3 col = mix(vec3(1.0, 0.28, 0.04), vec3(1.0, 0.82, 0.38), smoothstep(0.3, 0.95, v + shape * 0.3));
    gl_FragColor = vec4(col * v * 2.2, v);
  }`;
export function makeFire() {
  const g = new THREE.Group();
  const mat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
    uniforms: { uTime: { value: 0 }, uLevel: { value: 0 } },
    vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }', fragmentShader: FLAME_FS });
  const geo = new THREE.PlaneGeometry(0.34, 0.32); geo.translate(0, 0.16, 0);
  for (let i = 0; i < 3; i++) { const m = new THREE.Mesh(geo, mat); m.rotation.y = (i / 3) * Math.PI; m.position.z = (i - 1) * 0.03; g.add(m); }
  g.userData.on = false; g.visible = false;
  g.userData.tick = (t, dt) => {
    const u = mat.uniforms; u.uTime.value = t; u.uLevel.value += ((g.userData.on ? 1 : 0) - u.uLevel.value) * Math.min(1, dt * 0.9);
    g.visible = u.uLevel.value > 0.01;
  };
  return g;
}

// ---------------------------------------------------------------- fumée
export function makeSmoke() {
  const N = 26, pos = new Float32Array(N * 3), seed = new Float32Array(N);
  for (let i = 0; i < N; i++) seed[i] = i / N + Math.random() * 0.03;
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('aSeed', new THREE.BufferAttribute(seed, 1));
  const mat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, uniforms: { uTime: { value: 0 }, uLevel: { value: 0 }, uWind: { value: new THREE.Vector2() }, uScale: { value: 600 } },
    vertexShader: /* glsl */`
      attribute float aSeed; uniform float uTime; uniform float uLevel; uniform vec2 uWind; uniform float uScale; varying float vA;
      void main() {
        float ph = fract(uTime * 0.085 + aSeed);
        float h = ph * 9.0;
        vec3 p = vec3(sin(aSeed * 91.0 + uTime * 0.6) * 0.25 * ph + uWind.x * h * h * 0.16, h, cos(aSeed * 57.0 + uTime * 0.5) * 0.25 * ph + uWind.y * h * h * 0.16);
        vec4 mv = modelViewMatrix * vec4(p, 1.0);
        gl_PointSize = uScale * (0.35 + ph * 1.9) / max(0.1, -mv.z);
        vA = uLevel * 0.3 * smoothstep(0.0, 0.08, ph) * (1.0 - ph);
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: /* glsl */`varying float vA; void main() { float d = length(gl_PointCoord - 0.5) * 2.0; float a = vA * smoothstep(1.0, 0.1, d); if (a < 0.004) discard; gl_FragColor = vec4(vec3(0.62, 0.63, 0.65), a); }`,
  });
  const pts = new THREE.Points(geo, mat); pts.frustumCulled = false; pts.userData.on = false; pts.visible = false;
  pts.userData.tick = (t, dt, wind) => {
    const u = mat.uniforms; u.uTime.value = t; u.uLevel.value += ((pts.userData.on ? 1 : 0) - u.uLevel.value) * Math.min(1, dt * 0.25);
    if (wind) u.uWind.value.set(wind.x * wind.strength, wind.z * wind.strength);
    pts.visible = u.uLevel.value > 0.01;
  };
  return pts;
}

// ---------------------------------------------------------------- écrans
const pad2 = (n) => String(n).padStart(2, '0');
const clock = (h) => `${pad2(Math.floor(h) % 24)}:${pad2(Math.floor((h % 1) * 60))}`;

function weatherIcon(ctx, name, x, y) {
  const cloud = (cx, cy, c) => { ctx.fillStyle = c; ctx.beginPath(); ctx.arc(cx - 14, cy + 4, 12, 0, 7); ctx.arc(cx, cy - 4, 16, 0, 7); ctx.arc(cx + 15, cy + 4, 12, 0, 7); ctx.fill(); ctx.fillRect(cx - 14, cy + 4, 29, 12); };
  const sun = (cx, cy, r) => { ctx.fillStyle = '#ffcb52'; ctx.beginPath(); ctx.arc(cx, cy, r, 0, 7); ctx.fill(); };
  ctx.save(); ctx.lineCap = 'round';
  if (name === 'sun') sun(x, y, 20);
  else if (name === 'partly') { sun(x + 10, y - 8, 15); cloud(x - 4, y + 4, '#e8eef1'); }
  else if (name === 'fog') { ctx.strokeStyle = '#d5e0e4'; ctx.lineWidth = 5; for (let i = -1; i <= 1; i++) { ctx.beginPath(); ctx.moveTo(x - 24, y + i * 12); ctx.lineTo(x + 24, y + i * 12); ctx.stroke(); } }
  else {
    cloud(x, y - 6, /storm|thunder/.test(name) ? '#8996a0' : '#dfe6ea');
    if (/rain|storm|thunder|drizzle|shower/.test(name)) { ctx.strokeStyle = '#7fc4ee'; ctx.lineWidth = 3; for (let i = -1; i <= 1; i++) { ctx.beginPath(); ctx.moveTo(x + i * 13 + 3, y + 16); ctx.lineTo(x + i * 13 - 3, y + 28); ctx.stroke(); } }
    if (/snow/.test(name)) { ctx.fillStyle = '#fff'; for (let i = -1; i <= 1; i++) { ctx.beginPath(); ctx.arc(x + i * 13, y + 22, 3, 0, 7); ctx.fill(); } }
    if (/storm|thunder/.test(name)) { ctx.fillStyle = '#ffd34d'; ctx.beginPath(); ctx.moveTo(x + 2, y + 10); ctx.lineTo(x - 7, y + 26); ctx.lineTo(x, y + 24); ctx.lineTo(x - 3, y + 36); ctx.lineTo(x + 8, y + 19); ctx.lineTo(x + 1, y + 21); ctx.closePath(); ctx.fill(); }
  }
  ctx.restore();
}

// Télévision : la chaîne locale donne l'heure et les prévisions réelles du jeu.
export function drawTv(ctx, game) {
  const W = ctx.canvas.width, H = ctx.canvas.height, env = game.env;
  const g = ctx.createLinearGradient(0, 0, 0, H); g.addColorStop(0, '#10283a'); g.addColorStop(1, '#1d4a5a');
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  ctx.fillStyle = '#c96a1f'; ctx.fillRect(0, 0, W, 44);
  ctx.fillStyle = '#f4f1e8'; ctx.font = '600 24px system-ui, sans-serif'; ctx.textBaseline = 'middle'; ctx.textAlign = 'left';
  ctx.fillText('VALLEY TV — MÉTÉO', 16, 23);
  ctx.textAlign = 'right'; ctx.fillText(clock(env.time), W - 16, 23);
  const fc = game.weather && game.weather.forecast ? game.weather.forecast().slice(0, 4) : [];
  ctx.textAlign = 'center';
  const cw = (W - 32) / Math.max(1, fc.length);
  fc.forEach((f, i) => {
    const x = 16 + cw * i + cw / 2;
    ctx.fillStyle = 'rgba(255,255,255,0.09)'; ctx.fillRect(16 + cw * i + 4, 60, cw - 8, 168);
    ctx.fillStyle = '#cfe3ea'; ctx.font = '500 17px system-ui, sans-serif';
    ctx.fillText(i === 0 ? 'Maintenant' : '+ ' + Math.round(f.inHours) + ' h', x, 82);
    weatherIcon(ctx, f.icon || 'cloud', x, 130);
    ctx.font = '600 30px system-ui, sans-serif'; ctx.fillText((f.temp ?? Math.round(env.temperature)) + '°', x, 180);
    ctx.font = '500 14px system-ui, sans-serif'; ctx.fillStyle = '#cfe3ea'; ctx.fillText(String(f.label || f.type || '').slice(0, 16), x, 210);
  });
  ctx.fillStyle = '#0c1c26'; ctx.fillRect(0, H - 40, W, 40);
  ctx.fillStyle = '#f4f1e8'; ctx.font = '500 16px system-ui, sans-serif'; ctx.textAlign = 'left';
  const wind = Math.round((env.wind ? env.wind.strength : 0) * 60);
  ctx.fillText(`Black Pine Valley  ·  ${Math.round(env.temperature)} °C  ·  vent ${wind} km/h`, 16, H - 20);
}

// Ordinateur : bureau du portail de la réserve.
export function drawComputer(ctx, game) {
  const W = ctx.canvas.width, H = ctx.canvas.height;
  ctx.fillStyle = '#16241c'; ctx.fillRect(0, 0, W, H);
  ctx.fillStyle = '#22382b'; ctx.fillRect(0, 0, W, 40);
  ctx.fillStyle = '#e9e6da'; ctx.font = '600 19px system-ui, sans-serif'; ctx.textBaseline = 'middle'; ctx.textAlign = 'left';
  ctx.fillText('Réserve de Black Pine Valley', 14, 21);
  ctx.textAlign = 'right'; ctx.fillText(clock(game.env.time), W - 14, 21);
  const rows = [
    ['Solde', game.economy && typeof game.economy.balance === 'number' ? Math.round(game.economy.balance).toLocaleString('fr-FR') + ' cr' : '—'],
    ['Mission', (game.missions && game.missions.active && (game.missions.active.title || game.missions.active.name)) || 'Aucune mission en cours'],
    ['Météo', (game.weather && game.weather.info && game.weather.info.label) || '—'],
  ];
  ctx.textAlign = 'left';
  rows.forEach((r, i) => {
    const y = 74 + i * 62;
    ctx.fillStyle = 'rgba(255,255,255,0.07)'; ctx.fillRect(14, y - 24, W - 28, 52);
    ctx.fillStyle = '#9fb6a5'; ctx.font = '500 14px system-ui, sans-serif'; ctx.fillText(r[0].toUpperCase(), 26, y - 9);
    ctx.fillStyle = '#f1efe6'; ctx.font = '500 19px system-ui, sans-serif'; ctx.fillText(String(r[1]).slice(0, 40), 26, y + 13);
  });
  ctx.fillStyle = '#c96a1f'; ctx.fillRect(14, H - 50, 190, 34);
  ctx.fillStyle = '#fff'; ctx.font = '600 16px system-ui, sans-serif'; ctx.textAlign = 'center'; ctx.fillText('Ouvrir le portail', 109, H - 32);
}

function led(ctx, text, x, y, size, color) {
  ctx.font = `700 ${size}px "Courier New", monospace`; ctx.textAlign = 'right'; ctx.textBaseline = 'middle';
  ctx.shadowColor = color; ctx.shadowBlur = size * 0.35; ctx.fillStyle = color; ctx.fillText(text, x, y); ctx.shadowBlur = 0;
}

// Totem des prix.
export function drawPrices(ctx, prices) {
  const W = ctx.canvas.width, H = ctx.canvas.height;
  ctx.fillStyle = '#0b0d0c'; ctx.fillRect(0, 0, W, H);
  const rows = [['SANS PLOMB', prices.petrol, '#ffb13a'], ['GAZOLE', prices.diesel, '#ffb13a'], ['SUPER 98', prices.premium, '#ffb13a']];
  rows.forEach((r, i) => {
    const y = H * (0.18 + i * 0.32);
    ctx.fillStyle = '#e8e4d8'; ctx.font = '700 40px system-ui, sans-serif'; ctx.textAlign = 'left'; ctx.textBaseline = 'middle'; ctx.fillText(r[0], 24, y);
    led(ctx, r[1].toFixed(2), W - 24, y + 4, 92, r[2]);
  });
}

// Afficheur de pompe : volume et montant de la distribution en cours.
export function drawPump(ctx, prices, game) {
  const W = ctx.canvas.width, H = ctx.canvas.height;
  const p = (game.buildings && game.buildings.pump) || { litres: 0, total: 0 };
  ctx.fillStyle = '#10140f'; ctx.fillRect(0, 0, W, H);
  const rows = [['MONTANT  cr', (p.total || 0).toFixed(2)], ['VOLUME  L', (p.litres || 0).toFixed(2)], ['PRIX / L', (p.price || prices.petrol).toFixed(2)]];
  rows.forEach((r, i) => {
    const y = H * (0.2 + i * 0.3);
    ctx.fillStyle = '#9aa39a'; ctx.font = '600 30px system-ui, sans-serif'; ctx.textAlign = 'left'; ctx.textBaseline = 'middle'; ctx.fillText(r[0], 22, y - 44);
    led(ctx, r[1], W - 24, y + 8, 96, '#bfe9c4');
  });
}
