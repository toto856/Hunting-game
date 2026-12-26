// Combiné d'instruments et plaques : dessinés sur un canvas appliqué au quad « screen_* » du modèle (les aiguilles sont de vraies pièces 3D).
const TAU = Math.PI * 2, RAD = Math.PI / 180;
const INK = '#e9e4d4', DIM = '#8f8a7c', FACE = '#111315';

function dir(deg) { const a = deg * RAD; return [Math.sin(a), -Math.cos(a)]; }
function tick(ctx, cx, cy, deg, r0, r1, w, color) {
  const [x, y] = dir(deg); ctx.strokeStyle = color; ctx.lineWidth = w; ctx.beginPath(); ctx.moveTo(cx + x * r0, cy + y * r0); ctx.lineTo(cx + x * r1, cy + y * r1); ctx.stroke();
}
function label(ctx, cx, cy, deg, r, text, size, color) {
  const [x, y] = dir(deg); ctx.fillStyle = color; ctx.font = `600 ${size}px "Inter", "Helvetica Neue", Arial, sans-serif`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(text, cx + x * r, cy + y * r + 1);
}
function face(ctx, cx, cy, R) {
  ctx.fillStyle = FACE; ctx.beginPath(); ctx.arc(cx, cy, R * 1.05, 0, TAU); ctx.fill();
  ctx.strokeStyle = '#34373a'; ctx.lineWidth = 3; ctx.stroke();
}
function arrow(ctx, x, y, s, on) {
  ctx.fillStyle = on ? '#35d06a' : '#12261a'; ctx.beginPath();
  ctx.moveTo(x - 16 * s, y); ctx.lineTo(x, y - 13); ctx.lineTo(x, y - 6); ctx.lineTo(x + 14 * s, y - 6); ctx.lineTo(x + 14 * s, y + 6); ctx.lineTo(x, y + 6); ctx.lineTo(x, y + 13); ctx.closePath(); ctx.fill();
}
function pill(ctx, x, y, text, on, color, off = '#1a1b1c') {
  ctx.font = '700 15px "Inter", Arial, sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  const w = Math.max(40, ctx.measureText(text).width + 16);
  ctx.fillStyle = on ? color : off; ctx.beginPath(); ctx.roundRect(x - w / 2, y - 12, w, 24, 6); ctx.fill();
  ctx.fillStyle = on ? '#0b0c0d' : '#2c2e30'; ctx.fillText(text, x, y + 1);
}

export function drawCluster(ctx, W, H, sheet, def, st) {
  const s = W / sheet.quad.width, lit = st.ignition;
  ctx.fillStyle = '#090a0b'; ctx.fillRect(0, 0, W, H);
  const ink = lit ? INK : '#77736a';
  for (const k of ['speed', 'rpm', 'fuel', 'temp']) {
    const dl = sheet.dials[k], r = def.dials[k], cx = dl.uv[0] * W, cy = (1 - dl.uv[1]) * H, R = dl.radius_m * s;
    face(ctx, cx, cy, R);
    const at = (v) => r[2] + (r[3] - r[2]) * (v - r[0]) / (r[1] - r[0]);
    if (k === 'speed') {
      for (let v = 0; v <= 160; v += 10) { const major = v % 20 === 0; tick(ctx, cx, cy, at(v), R * (major ? 0.8 : 0.87), R * 0.96, major ? 4 : 2, ink); if (major) label(ctx, cx, cy, at(v), R * 0.62, String(v), 23, ink); }
      label(ctx, cx, cy, 180, R * 0.42, 'km/h', 17, DIM);
    } else if (k === 'rpm') {
      ctx.strokeStyle = '#a3261c'; ctx.lineWidth = 8; ctx.beginPath(); ctx.arc(cx, cy, R * 0.92, (at(def.engine.redline) - 90) * RAD, (at(6000) - 90) * RAD); ctx.stroke();
      for (let v = 0; v <= 6000; v += 500) { const major = v % 1000 === 0; tick(ctx, cx, cy, at(v), R * (major ? 0.8 : 0.87), R * 0.96, major ? 4 : 2, v >= def.engine.redline ? '#d8452f' : ink); if (major) label(ctx, cx, cy, at(v), R * 0.62, String(v / 1000), 25, ink); }
      label(ctx, cx, cy, 180, R * 0.42, '×1000 tr/min', 14, DIM);
    } else {
      for (let i = 0; i <= 4; i++) tick(ctx, cx, cy, at(i / 4), R * (i % 2 ? 0.84 : 0.74), R * 0.95, i % 2 ? 2 : 4, i === 0 && k === 'fuel' ? '#d8452f' : i === 4 && k === 'temp' ? '#d8452f' : ink);
      label(ctx, cx, cy, at(0) - 6, R * 0.5, k === 'fuel' ? 'E' : 'C', 19, ink); label(ctx, cx, cy, at(1) + 6, R * 0.5, k === 'fuel' ? 'F' : 'H', 19, ink);
      label(ctx, cx, cy, 180, R * 0.55, k === 'fuel' ? 'ESSENCE' : 'TEMP.', 12, DIM);
    }
  }
  // Colonne centrale : clignotants, voyants, rapport, compteur kilométrique.
  const cx = W / 2;
  arrow(ctx, cx - 30, 44, 1, st.left); arrow(ctx, cx + 30, 44, -1, st.right);
  pill(ctx, cx, 84, st.head === 2 ? 'ROUTE' : 'FEUX', st.head > 0, st.head === 2 ? '#4a8dff' : '#35d06a');
  pill(ctx, cx - 27, 116, '(P)', st.handbrake, '#e0392b'); pill(ctx, cx + 27, 116, '4×4', st.awd, '#35d06a');
  pill(ctx, cx - 27, 146, 'ESS.', st.fuelLow && lit, '#e8892b'); pill(ctx, cx + 27, 146, st.hot ? 'TEMP' : 'MOT.', lit && (st.engineWarn || st.hot || !st.running), '#e0392b');
  ctx.fillStyle = lit ? INK : '#55524b'; ctx.font = '700 46px "Inter", Arial, sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(st.gear, cx, 214);
  ctx.fillStyle = '#050606'; ctx.fillRect(cx - 62, 262, 124, 34); ctx.strokeStyle = '#2f3234'; ctx.lineWidth = 2; ctx.strokeRect(cx - 62, 262, 124, 34);
  const km = Math.floor(st.odo), tenth = Math.floor(st.odo * 10) % 10;
  ctx.fillStyle = lit ? INK : '#55524b'; ctx.font = '600 22px "Courier New", monospace'; ctx.fillText(String(km).padStart(6, '0') + ' ' + tenth, cx, 280);
  ctx.fillStyle = DIM; ctx.font = '600 12px "Inter", Arial, sans-serif'; ctx.fillText('KM', cx, 312);
  ctx.fillText('TIMBERLINE', cx, 350);
}

export function drawPlate(ctx, W, H, text) {
  ctx.fillStyle = '#e8e3d0'; ctx.fillRect(0, 0, W, H);
  ctx.strokeStyle = '#1f3a2a'; ctx.lineWidth = 8; ctx.beginPath(); ctx.roundRect(6, 6, W - 12, H - 12, 10); ctx.stroke();
  ctx.fillStyle = '#1f3a2a'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.font = '800 62px "Inter", "Helvetica Neue", Arial, sans-serif'; ctx.fillText(text, W / 2, H / 2 - 6);
  ctx.font = '700 13px "Inter", Arial, sans-serif'; ctx.fillText('BLACK PINE VALLEY', W / 2, H - 22);
}
