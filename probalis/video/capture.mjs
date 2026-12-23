// Vidéo du jour : photographie la page animée image par image (Chrome sans écran, protocole DevTools, aucun paquet à
// installer) et envoie chaque image à ffmpeg. Appelé par make.py :
//   node capture.mjs <chrome> <dossier-profil> <adresse> <ffmpeg> <sortie.mp4> <images/s> <durée> <photos.json>
// photos.json : [{"t": 7.5, "out": ".../1.jpg"}, …] (images fixes du carrousel, prises à la fin).
// Chaque image dépend seulement du temps (window.__seek) : la même seconde donne toujours la même image.
import { spawn } from 'node:child_process';
import { readFileSync, writeFileSync } from 'node:fs';

const [browser, profile, url, ffmpeg, out, fpsArg, durArg, stillsFile] = process.argv.slice(2);
const fps = +fpsArg, dur = +durArg, W = 1080, H = 1920;
const port = 9300 + Math.floor(Math.random() * 500);
const chrome = spawn(browser, ['--headless', '--disable-gpu', '--hide-scrollbars', '--no-first-run', '--mute-audio',
  '--no-default-browser-check', '--disable-extensions', '--force-color-profile=srgb', '--font-render-hinting=none',
  `--window-size=${W},${H}`, `--user-data-dir=${profile}`, `--remote-debugging-port=${port}`,
  // Machines Linux de GitHub (Ubuntu 24.04) : le bac à sable de Chrome n'y démarre pas ; notre propre page seulement
  ...(process.env.CI ? ['--no-sandbox', '--disable-dev-shm-usage'] : []), 'about:blank'],
  { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function target() {
  for (let i = 0; i < 80; i++) {
    try {
      const list = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
      const page = list.find((t) => t.type === 'page');
      if (page) return page.webSocketDebuggerUrl;
    } catch (e) { /* Chrome démarre encore */ }
    await sleep(250);
  }
  throw new Error('Chrome ne répond pas');
}

let enc = null;
try {
  const ws = new WebSocket(await target());
  await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
  let id = 0;
  const waiting = new Map();
  ws.onmessage = (ev) => {
    const msg = JSON.parse(ev.data);
    if (msg.id && waiting.has(msg.id)) { waiting.get(msg.id)(msg); waiting.delete(msg.id); }
  };
  const send = (method, params = {}) => new Promise((r) => { id += 1; waiting.set(id, r); ws.send(JSON.stringify({ id, method, params })); });
  const evaluate = async (expression) => (await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true })).result?.result?.value;
  await send('Page.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
  await send('Page.navigate', { url });
  let ok = false;
  for (let i = 0; i < 120 && !ok; i++) { await sleep(250); ok = await evaluate('window.__ready === true'); }
  if (!ok) throw new Error('page de la vidéo pas prête (polices ou logos)');

  const shot = async (t, format = 'jpeg', quality = 94) => {
    await evaluate(`window.__seek(${t.toFixed(5)}); 1`);
    const r = await send('Page.captureScreenshot', { format, quality, captureBeyondViewport: false, fromSurface: true });
    if (!r.result) throw new Error('capture impossible : ' + JSON.stringify(r.error || {}));
    return Buffer.from(r.result.data, 'base64');
  };

  // Images fixes du carrousel (avant la vidéo : si la vidéo casse, on sait déjà que la page s'affiche)
  const stills = stillsFile ? JSON.parse(readFileSync(stillsFile, 'utf-8')) : [];
  for (const s of stills) writeFileSync(s.out, await shot(s.t, 'jpeg', 92));

  enc = spawn(ffmpeg, ['-hide_banner', '-loglevel', 'error', '-y', '-f', 'image2pipe', '-framerate', String(fps),
    '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-maxrate', '14M', '-bufsize', '28M',
    '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-level:v', '4.2', '-r', String(fps), '-g', String(fps * 2),
    '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', out],
    { stdio: ['pipe', 'inherit', 'inherit'] });
  const done = new Promise((r, j) => enc.on('close', (code) => (code === 0 ? r() : j(new Error('ffmpeg : code ' + code)))));
  const n = Math.round(dur * fps);
  const t0 = Date.now();
  for (let f = 0; f < n; f++) {
    const img = await shot(f / fps);
    if (!enc.stdin.write(img)) await new Promise((r) => enc.stdin.once('drain', r));
    if (f % (fps * 5) === 0) process.stdout.write(`  image ${f}/${n} (${((Date.now() - t0) / 1000).toFixed(0)} s)\n`);
  }
  enc.stdin.end();
  await done;
  process.stdout.write(`  ${n} images en ${((Date.now() - t0) / 1000).toFixed(0)} s\n`);
  ws.close();
} catch (e) {
  if (enc) enc.kill();
  console.error(e.message || e);
  process.exitCode = 1;
} finally {
  chrome.kill();
}
