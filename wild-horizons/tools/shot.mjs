// Capture d'écran de contrôle :  node tools/shot.mjs <sortie.png> [query] [--w 1280 --h 720 --wait 3000 --eval "code"]
// Démarre le serveur local au besoin, ouvre le jeu dans Chromium sans écran, relève les erreurs.
import { createRequire } from 'node:module';
import { execSync } from 'node:child_process';
import { spawn } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

// Playwright est installé globalement sur la machine de test.
const require = createRequire(import.meta.url);
let chromium;
try { ({ chromium } = require('playwright')); } catch { ({ chromium } = require(execSync('npm root -g').toString().trim() + '/playwright')); }

const args = process.argv.slice(2);
const out = args[0] || 'shot.png';
const query = args[1] && !args[1].startsWith('--') ? args[1] : '';
const opt = (name, def) => { const i = args.indexOf('--' + name); return i >= 0 ? args[i + 1] : def; };
const W = Number(opt('w', 1280)), H = Number(opt('h', 720)), WAIT = Number(opt('wait', 3000)), PORT = Number(opt('port', 8137));
const evalCode = opt('eval', '');
const here = path.dirname(fileURLToPath(import.meta.url));

async function up() { try { const r = await fetch(`http://localhost:${PORT}/index.html`); return r.ok; } catch { return false; } }
let server = null;
if (!(await up())) {
  server = spawn(process.execPath, [path.join(here, 'serve.mjs'), String(PORT)], { stdio: 'ignore' });
  for (let i = 0; i < 40 && !(await up()); i++) await new Promise((r) => setTimeout(r, 100));
}
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl'] });
const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
const logs = [];
page.on('console', (m) => { const t = m.text(); if (m.type() === 'error' || m.type() === 'warning') logs.push(`[${m.type()}] ${t.slice(0, 1200)}`); });
page.on('pageerror', (e) => logs.push('[pageerror] ' + (e.stack || e.message).slice(0, 1500)));
const t0 = Date.now();
await page.goto(`http://localhost:${PORT}/index.html${query ? '?' + query : ''}`);
let ready = false;
try { await page.waitForFunction(() => window.game && (window.game.state === 'playing' || window.game.state === 'menu'), null, { timeout: 240000 }); ready = true; } catch { logs.push('[test] le jeu n’a pas atteint l’état jouable'); }
const loadMs = Date.now() - t0;
// La boucle est arrêtée puis avancée image par image : le rendu logiciel est lent, la capture reste nette.
let frameMs = 0, firstMs = 0, framesMs = 0;
if (ready) {
  await page.evaluate(() => window.game.stop());
  if (evalCode) { try { const r = await page.evaluate(evalCode); if (r !== undefined) console.log('eval:', JSON.stringify(r)); } catch (e) { logs.push('[eval] ' + e.message); } }
  const frames = Number(opt('frames', 6));
  const tf = Date.now();
  for (let i = 0; i < frames; i++) { frameMs = await page.evaluate(() => { const t = performance.now(); window.game.tick(1 / 30); window.game.renderer.getContext().finish(); return performance.now() - t; }); if (i === 0) firstMs = Date.now() - tf; }
  framesMs = Date.now() - tf;
  const after = opt('after', '');
  if (after) { try { const r = await page.evaluate(after); if (r !== undefined) console.log('after:', JSON.stringify(r)); } catch (e) { logs.push('[after] ' + e.message); } }
  await page.waitForTimeout(Math.min(WAIT, 300));
}
const info = ready ? await page.evaluate(() => { const g = window.game, i = g.renderer.info; return { state: g.state, fps: Math.round(g.fps), tris: i.render.triangles, calls: i.render.calls, geometries: i.memory.geometries, textures: i.memory.textures, programs: i.programs.length, errors: g.errors.slice(0, 6), gpu: g.gpu, pos: g.player ? [g.player.pos.x, g.player.pos.y, g.player.pos.z].map((v) => +v.toFixed(1)) : null, clock: g.env && g.env.clock }; }) : null;
await page.screenshot({ path: out, timeout: 120000 });
console.log(JSON.stringify({ out, loadMs, firstMs, framesMs, frameMs: Math.round(frameMs), info }));
if (logs.length) console.log(logs.slice(0, 25).join('\n'));
await browser.close();
if (server) server.kill();
