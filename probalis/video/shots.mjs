// Vidéo de présentation de l'appli (25/12/2026) : vraies captures de l'appli à la taille d'un téléphone
// (412 × 892, image × 2), prises sur une copie du site en mode démo (compte Premium de démonstration : rien sous
// cadenas). Appelé par presentation.py :
//   node shots.mjs <chrome> <dossier-profil> <liste.json>
// Chaque élément de liste.json : {url, out, theme, h, from, until, marks, js}
//   theme : "light" ou "dark" (thème du système imité, en plus du choix gardé par la page d'aide)
//   h : hauteur la plus grande de la capture (pixels CSS) : la page défile ensuite dans le téléphone de la vidéo
//   from / until : sélecteurs : la capture commence au-dessus du premier, s'arrête au-dessus du second
//   marks : {nom: sélecteur} : position des boutons que la vidéo « touche » (thème, cloche, sport…)
// Sorties : out (la page, barre du bas cachée), out-nav.png (la barre du bas, prise sur le premier écran) et
// out.json (taille, position de la barre et des boutons, en pixels CSS depuis le haut de la capture).
import { spawn } from 'node:child_process';
import { readFileSync, writeFileSync } from 'node:fs';

const [browser, profile, listFile] = process.argv.slice(2);
const list = JSON.parse(readFileSync(listFile, 'utf-8'));
const W = 412, H = 892, DPR = 2;
const port = 9800 + Math.floor(Math.random() * 150);
const chrome = spawn(browser, ['--headless', '--disable-gpu', '--hide-scrollbars', '--no-first-run', '--mute-audio',
  '--no-default-browser-check', '--disable-extensions', '--force-color-profile=srgb', `--window-size=${W},${H}`,
  `--user-data-dir=${profile}`, `--remote-debugging-port=${port}`,
  ...(process.env.CI ? ['--no-sandbox', '--disable-dev-shm-usage'] : []), 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function target() {
  for (let i = 0; i < 80; i++) {
    try {
      const l = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
      const page = l.find((t) => t.type === 'page');
      if (page) return page.webSocketDebuggerUrl;
    } catch (e) { /* Chrome démarre encore */ }
    await sleep(250);
  }
  throw new Error('Chrome ne répond pas');
}

const rectJs = (sel) => `(function(){var e=document.querySelector(${JSON.stringify(sel)});if(!e)return null;
  var r=e.getBoundingClientRect();return {x:r.left,y:r.top+scrollY,w:r.width,h:r.height};})()`;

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
  const shot = async (clip) => {
    const r = await send('Page.captureScreenshot', { format: 'png', fromSurface: true, captureBeyondViewport: true,
      clip: { ...clip, scale: 1 } });
    if (!r.result) throw new Error('capture impossible');
    return Buffer.from(r.result.data, 'base64');
  };
  await send('Page.enable');
  for (const s of list) {
    const theme = s.theme || 'light';
    await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: DPR, mobile: true });
    await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: theme },
      { name: 'prefers-reduced-motion', value: 'reduce' }] });
    await send('Page.navigate', { url: s.url });
    const goal = (new URL(s.url).searchParams.get('go') || '').split('#')[0];
    for (let i = 0; i < 80; i++) {   // la page d'aide prépare le navigateur, puis ouvre la vraie page
      await sleep(250);
      const v = String(await evaluate('location.pathname + "|" + document.readyState') || '');
      const [path, state] = v.split('|');
      if ((!goal || path === goal || path === goal.replace(/\.html$/, '')) && state === 'complete') break;
    }
    await evaluate('document.fonts ? document.fonts.ready.then(() => 1) : 1');
    await sleep(2200);   // scripts de la page (blocs Premium, compte à rebours, direct)
    if (s.js) { await evaluate(s.js); await sleep(s.wait || 900); }
    if (s.post) { await evaluate(s.post); await sleep(200); }   // retire encore ce qui est arrivé après (direct)
    await evaluate('scrollTo(0, 0)');
    await sleep(200);
    const meta = { w: W, dpr: DPR, theme, marks: {} };
    const nav = await evaluate(rectJs('.tabbar'));
    if (nav && nav.h) {   // la barre du bas, prise sur le premier écran (elle reste en bas du téléphone)
      meta.nav = { x: nav.x, y: nav.y, w: nav.w, h: nav.h, ybot: H - nav.y - nav.h };
      writeFileSync(s.out.replace(/\.png$/, '-nav.png'), await shot({ x: nav.x, y: nav.y, width: nav.w, height: nav.h }));
      await evaluate("(function(){var st=document.createElement('style');st.textContent='.tabbar{visibility:hidden!important}';document.head.appendChild(st);return 1})()");
    }
    const full = await evaluate('Math.max(document.documentElement.scrollHeight, document.body.scrollHeight)');
    const from = s.from ? await evaluate(rectJs(s.from)) : null;
    const until = s.until ? await evaluate(rectJs(s.until)) : null;
    const y0 = from ? Math.max(0, Math.round(from.y - 14)) : 0;
    let y1 = until ? Math.round(until.y - 10) : full;
    y1 = Math.min(y1, y0 + (s.h || 2400), full);
    const h = Math.max(H, y1 - y0);
    for (const [k, sel] of Object.entries(s.marks || {})) {
      const r = await evaluate(rectJs(sel));
      if (r) meta.marks[k] = { x: r.x, y: r.y - y0, w: r.w, h: r.h };
    }
    // toute la hauteur voulue dans la fenêtre (pas d'élément « collant » au milieu de la capture)
    await send('Emulation.setDeviceMetricsOverride', { width: W, height: Math.max(H, y0 + h), deviceScaleFactor: DPR, mobile: true });
    await sleep(700);
    writeFileSync(s.out, await shot({ x: 0, y: y0, width: W, height: h }));
    Object.assign(meta, { h, y0 });
    writeFileSync(s.out.replace(/\.png$/, '.json'), JSON.stringify(meta));
    process.stdout.write(`  capture ${s.out.split(/[\\/]/).pop()} (${h} px)\n`);
  }
  ws.close();
} catch (e) {
  console.error(e.message || e);
  process.exitCode = 1;
} finally {
  chrome.kill();
}
