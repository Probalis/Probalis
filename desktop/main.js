// Probalis pour ordinateur (Windows, 29/12/2026) : une vraie appli (.exe), fabriquée par GitHub
// (.github/workflows/ordinateur.yml), sur le même principe que l'appli Android :
// - la fenêtre affiche probalis.online (les analyses viennent d'internet) ;
// - connexion Google : la page de Google s'ouvre dans le navigateur de l'ordinateur, puis revient toute seule dans
//   l'appli (adresse online.probalis.app://auth?code=…, comme sur Android) ;
// - SasPay et les pages de la banque restent dans l'appli, jusqu'au retour sur Probalis ;
// - les autres liens (WhatsApp, sites extérieurs) s'ouvrent dans le navigateur ;
// - mises à jour : l'appli regarde à chaque ouverture s'il y a une nouvelle version, la télécharge et l'installe.
// Une seule fabrication pour deux applis : flavor.json (écrit au moment de fabriquer) dit laquelle (membres ou Office).
'use strict';
const { app, BrowserWindow, shell, Menu, dialog, nativeTheme } = require('electron');
const path = require('path');
const flavor = require('./flavor.json');

const SITE = flavor.site;                 // https://probalis.online
const SCHEME = flavor.id;                 // online.probalis.app ou online.probalis.office
const START = SITE + flavor.start;        // /app/?src=pc ou /office/?src=pc
const BG = '#0F1113';
let win = null;

const hostOf = (u) => { try { return new URL(u).hostname.toLowerCase(); } catch (e) { return ''; } };
const ME = hostOf(SITE);
const ours = (h) => h === ME || h.endsWith('.' + ME);

if (!app.requestSingleInstanceLock()) { app.quit(); }
else {
  // Windows : l'adresse de retour (online.probalis.app://…) rouvre l'appli déjà ouverte
  if (process.defaultApp && process.argv.length >= 2) {
    app.setAsDefaultProtocolClient(SCHEME, process.execPath, [path.resolve(process.argv[1])]);
  } else {
    app.setAsDefaultProtocolClient(SCHEME);
  }
  app.on('second-instance', (e, argv) => {
    const link = argv.find((a) => a.startsWith(SCHEME + '://'));
    if (link) back(link);
    if (win) { if (win.isMinimized()) win.restore(); win.show(); win.focus(); }
  });
  app.whenReady().then(start);
  app.on('window-all-closed', () => app.quit());
}

function start() {
  Menu.setApplicationMenu(null);
  win = new BrowserWindow({
    width: 1280, height: 820, minWidth: 380, minHeight: 560, show: false, backgroundColor: BG,
    title: flavor.name, icon: path.join(__dirname, 'icone.png'), autoHideMenuBar: true,
    webPreferences: { contextIsolation: true, sandbox: true, spellcheck: false },
  });
  win.once('ready-to-show', () => win.show());
  setTimeout(() => { if (win && !win.isVisible()) win.show(); }, 6000);
  const ua = win.webContents.getUserAgent().replace(/Electron\/\S+\s?/, '').replace(/probalis\S*\s?/i, '');
  win.webContents.setUserAgent(ua + ' ProbalisPC/' + app.getVersion());

  // Où ouvrir chaque adresse : dans la fenêtre, ou ailleurs (navigateur)
  win.webContents.on('will-navigate', (e, url) => { if (route(url)) e.preventDefault(); });
  win.webContents.on('will-redirect', (e, url) => { if (route(url)) e.preventDefault(); });
  win.webContents.setWindowOpenHandler(({ url }) => {
    if (!route(url)) win.loadURL(url);
    return { action: 'deny' };
  });
  // Pas de connexion : petite page d'attente, l'appli réessaie toute seule
  win.webContents.on('did-fail-load', (e, code, desc, url, main) => {
    if (!main || code === -3) return;  // -3 : chargement remplacé, pas une erreur
    win.loadFile(path.join(__dirname, 'hors-ligne.html'), { query: { retour: url && url.startsWith('http') ? url : START } });
  });

  const link = process.argv.find((a) => a.startsWith(SCHEME + '://'));
  if (link) back(link); else win.loadURL(START);
  updates();
}

/** true = ne pas ouvrir dans la fenêtre (déjà envoyé ailleurs). */
function route(url) {
  let u;
  try { u = new URL(url); } catch (e) { return true; }
  if (u.protocol === 'file:') return false;
  if (u.protocol !== 'http:' && u.protocol !== 'https:') { shell.openExternal(url); return true; }
  const h = u.hostname.toLowerCase();
  if (h.endsWith('.supabase.co') && u.pathname.startsWith('/auth/v1/authorize')) { signIn(u); return true; }
  if (h === 'accounts.google.com') { shell.openExternal(url); return true; }
  if (ours(h)) return false;
  // Paiement : SasPay et les pages de la banque restent dans l'appli, jusqu'au retour sur Probalis
  const cur = win ? hostOf(win.webContents.getURL()) : ME;
  if (h === 'saspay.me' || h.endsWith('.saspay.me') || (cur && !ours(cur))) return false;
  shell.openExternal(url);
  return true;
}

/** Connexion Google : la page part dans le navigateur, avec un retour vers l'appli (online.probalis.app://auth?to=…). */
function signIn(u) {
  const backTo = u.searchParams.get('redirect_to');
  let to = '/';
  if (backTo && ours(hostOf(backTo))) { const b = new URL(backTo); to = b.pathname + b.search; }
  u.searchParams.set('redirect_to', SCHEME + '://auth?to=' + encodeURIComponent(to));
  shell.openExternal(u.toString());
}

/** Retour de connexion : online.probalis.app://auth?code=…&to=/app/ → la page, avec le code. */
function back(link) {
  let d;
  try { d = new URL(link); } catch (e) { return; }
  if (d.hostname !== 'auth') return;
  let to = d.searchParams.get('to') || '/';
  if (!to.startsWith('/') || to.startsWith('//')) to = '/';
  const q = new URLSearchParams();
  for (const [k, v] of d.searchParams) if (k !== 'to') q.append(k, v);
  const qs = q.toString();
  const url = SITE + to + (qs ? (to.includes('?') ? '&' : '?') + qs : '') + (d.hash || '');
  if (win) win.loadURL(url);
}

/** Mises à jour : nouvelle version téléchargée en arrière-plan, puis installée (tout de suite ou à la fermeture). */
function updates() {
  if (!app.isPackaged) return;
  let au;
  try { au = require('electron-updater').autoUpdater; } catch (e) { return; }
  au.autoDownload = true;
  au.autoInstallOnAppQuit = true;
  au.on('error', () => {});
  au.on('update-downloaded', (info) => {
    dialog.showMessageBox(win, {
      type: 'info', buttons: ['Redémarrer maintenant', 'Plus tard'], defaultId: 0, cancelId: 1,
      title: flavor.name, message: 'Mise à jour prête',
      detail: flavor.name + ' ' + info.version + ' est téléchargé. Redémarre pour l\'installer (sinon, il s\'installera à la fermeture).',
    }).then((r) => { if (r.response === 0) au.quitAndInstall(false, true); });
  });
  au.checkForUpdates().catch(() => {});
  setInterval(() => au.checkForUpdates().catch(() => {}), 6 * 3600 * 1000);
}

nativeTheme.themeSource = 'system';
