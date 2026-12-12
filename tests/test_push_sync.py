"""Abonnement aux notifications (12/12/2026) : le téléphone et le serveur ne se perdent plus de vue.

Le vrai code de l'appli (app.js, entre <push> et </push>) parle à la vraie fonction « member » ; seuls la base, le
service de notifications et le navigateur sont imités. Chaque scénario rejoue une façon de perdre un abonnement."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "probalis" / "site"
MEMBER = ROOT / "supabase" / "functions" / "member" / "index.ts"

HARNESS = r"""
// ---------- Serveur : la vraie fonction « member », avec une base et un service de notifications imités ----------
let handler = null;
globalThis.Deno = { serve: (f) => { handler = f; },
  env: { get: (k) => ({ SUPABASE_URL: 'https://sb.test', SUPABASE_SERVICE_ROLE_KEY: 'cle', SITE_URL: 'https://site.test' })[k] ?? '' } };
const db = { subs: [], secrets: {}, seq: 0 };
const dead = new Set();     // adresses que le service de notifications ne connaît plus
const pushed = [];
const b64u = (b) => Buffer.from(b).toString('base64url');
const answer = (x, status = 200) => new Response(x === null ? '' : JSON.stringify(x), { status });
globalThis.fetch = async (url, opt = {}) => {
  const u = new URL(String(url));
  const m = opt.method ?? 'GET';
  if (u.host === 'fcm.googleapis.com') {
    if (dead.has(u.href)) return new Response('', { status: 410 });
    pushed.push(u.href);
    return new Response('', { status: 201 });
  }
  if (u.pathname === '/auth/v1/user') return answer({ id: opt.headers.Authorization.slice(7) });
  const table = u.pathname.split('/').pop();
  const eq = (k) => { const v = u.searchParams.get(k); return v && v.startsWith('eq.') ? v.slice(3) : null; };
  if (table === 'app_secrets') {
    if (m === 'GET') { const v = db.secrets[eq('key')]; return answer(v ? [{ value: v }] : []); }
    for (const r of JSON.parse(opt.body)) db.secrets[r.key] ??= r.value;
    return answer(null);
  }
  if (table !== 'push_subs') throw new Error('table inattendue : ' + table);
  const ids = /^in\.\((.*)\)$/.exec(u.searchParams.get('id') ?? '')?.[1].split(',');
  const hit = (r) => (!ids || ids.includes(String(r.id))) && ['endpoint', 'user_id'].every((k) => eq(k) === null || r[k] === eq(k));
  if (m === 'POST') {
    for (const r of JSON.parse(opt.body)) {
      const old = db.subs.find((x) => x.endpoint === r.endpoint);
      if (old) Object.assign(old, r); else db.subs.push({ id: ++db.seq, ...r });
    }
  } else if (m === 'DELETE') db.subs = db.subs.filter((r) => !hit(r));
  else if (m === 'PATCH') db.subs.filter(hit).forEach((r) => Object.assign(r, JSON.parse(opt.body)));
  return answer(m === 'GET' ? db.subs.filter(hit) : null);
};
await import(process.argv[2]);

// ---------- Téléphone : un navigateur imité, et le vrai code de l'appli ----------
const ua = crypto.getRandomValues(new Uint8Array(16));
let made = 0;
const phone = async (user) => {
  const kp = await crypto.subtle.generateKey({ name: 'ECDH', namedCurve: 'P-256' }, true, ['deriveBits']);
  const p256dh = b64u(new Uint8Array(await crypto.subtle.exportKey('raw', kp.publicKey)));
  const ph = { user, sub: null, calls: [], toasts: [], store: {}, net: true, old: false, answerTo: 'granted', day: '2026-12-12', now: 1e12 };
  const pm = {
    getSubscription: async () => ph.sub,
    subscribe: async () => {
      if (ph.gesture) throw Object.assign(new Error('geste'), { name: 'NotAllowedError' });
      const endpoint = 'https://fcm.googleapis.com/fcm/send/' + String(++made).padStart(30, '0');
      const s = { endpoint, toJSON: () => ({ endpoint, keys: { p256dh, auth: b64u(ua) } }),
        unsubscribe: async () => { dead.add(endpoint); ph.sub = null; return true; } };
      return (ph.sub = s);
    } };
  const Notification = { permission: 'default', requestPermission: async () => (Notification.permission = ph.answerTo) };
  ph.Notification = Notification;
  const navigator = { serviceWorker: { ready: Promise.resolve({ pushManager: pm }) }, userAgent: 'Android', platform: 'Linux' };
  const win = { Notification, PushManager: class {} };
  const local = { get: (k) => ph.store[k] ?? null, set: (k, v) => { ph.store[k] = v; }, del: (k) => { delete ph.store[k]; } };
  const Acct = { demo: false, get: () => (ph.user ? { user: { id: ph.user } } : null), api: { member: async (body) => {
    ph.calls.push(body.action);
    if (!ph.net) throw new Error('réseau');
    const r = await handler(new Request('https://sb.test/functions/v1/member', { method: 'POST',
      headers: { Authorization: 'Bearer ' + ph.user }, body: JSON.stringify(body) }));
    const d = await r.json();
    if (!r.ok) throw new Error(d.error);
    if (ph.old) delete d.known;    // ancienne fonction encore en ligne
    return d;
  } } };
  const Clock = class extends Date { static now() { return ph.now; } };
  ph.push = new Function('navigator', 'win', 'Notification', 'Acct', 'local', 'lang', 'dayKey', 'toast', 'T', 'noop', 'Date', 'atob',
    SRC + '\nreturn Push;')(navigator, win, Notification, Acct, local, 'fr', () => ph.day, (t) => ph.toasts.push(t), { push_lost: 'perdu' },
    () => {}, Clock, atob);
  ph.tomorrow = () => { ph.day = '2026-12-13'; ph.now += 864e5; ph.calls.length = 0; };
  ph.on = async () => { await ph.push.enable(); await tick(); ph.calls.length = 0; };
  return ph;
};
// L'essai part sans être attendu par l'appli : on laisse au PC le temps de le chiffrer (15 ms ne suffisaient pas quand il est chargé)
const tick = () => new Promise((r) => setTimeout(r, 250));
const rows = (id) => db.subs.filter((r) => r.user_id === id).map((r) => r.endpoint);
const uid = (n) => '00000000-0000-4000-8000-' + String(n).padStart(12, '0');
const out = {};

{ // Activation : un abonnement, une notification d'essai
  const p = await phone(uid(1));
  out.before = [await p.push.state(), await p.push.sync(), p.calls.length];
  await p.push.enable(); await tick();
  out.enable = { state: await p.push.state(), rows: rows(uid(1)).length, same: rows(uid(1))[0] === p.sub.endpoint, pushed: pushed.length };
  p.calls.length = 0;
  p.now += 11 * 60e3;
  out.today = [await p.push.sync(), await p.push.sync(), p.calls.length];   // déjà vérifié aujourd'hui : aucun appel
  const ep = p.sub.endpoint;
  p.tomorrow();
  out.tomorrow = [await p.push.sync(), p.calls, p.sub.endpoint === ep];     // le lendemain : vérifié, rien ne change
}
{ // Deux cloches touchées coup sur coup (12/12/2026) : une seule activation, une seule notification d'essai
  const p = await phone(uid(40));
  pushed.length = 0;
  const r = await Promise.all([p.push.enable(), p.push.enable()]); await tick();
  out.twice = { r, tests: p.calls.filter((a) => a === 'push_test').length, subs: p.calls.filter((a) => a === 'push_sub').length,
    pushed: pushed.length, rows: rows(uid(40)).length, free: p.push.going === null };
  pushed.length = 0;
}
{ // Le serveur a effacé l'abonnement (« n'existe plus ») mais le téléphone le croit encore bon : le cas du 22/11/2026
  const p = await phone(uid(2)); await p.on();
  const ep = p.sub.endpoint;
  dead.add(ep);
  await p.push.state().then(() => handler(new Request('https://sb.test/x', { method: 'POST', headers: { Authorization: 'Bearer ' + uid(2) },
    body: JSON.stringify({ action: 'push_test' }) })));
  out.lost_rows = rows(uid(2)).length;
  p.tomorrow();
  const r = await p.push.sync();
  pushed.length = 0;
  await handler(new Request('https://sb.test/x', { method: 'POST', headers: { Authorization: 'Bearer ' + uid(2) }, body: JSON.stringify({ action: 'push_test' }) }));
  out.healed = { r, fresh: p.sub.endpoint !== ep, known: rows(uid(2)).includes(p.sub.endpoint), arrives: pushed.includes(p.sub.endpoint),
    clean: rows(uid(2)).length };
}
{ // Le navigateur a perdu l'abonnement, l'autorisation est toujours là
  const p = await phone(uid(3)); await p.on();
  p.sub = null; p.tomorrow();
  out.browser = [await p.push.sync(), !!p.sub && rows(uid(3)).includes(p.sub.endpoint), p.toasts.length];
}
{ // Le téléphone a retiré l'autorisation : dit une seule fois, puis rallumé d'un geste
  const p = await phone(uid(4)); await p.on();
  p.sub = null; p.Notification.permission = 'default'; p.tomorrow();
  out.lost = [await p.push.sync(), await p.push.sync(true), p.toasts, p.calls.length, await p.push.state()];
  await p.push.enable(); await tick();
  out.relit = [await p.push.state(), p.store['pb-push']];
}
{ // Bloquées dans les réglages : on ne dit rien de plus ; débloquées : ça repart tout seul
  const p = await phone(uid(5)); await p.on();
  p.sub = null; p.Notification.permission = 'denied'; p.tomorrow();
  const a = [await p.push.sync(), await p.push.state(), p.toasts.length];
  p.Notification.permission = 'granted'; p.now += 864e5;
  out.blocked = [...a, await p.push.sync(), await p.push.state()];
}
{ // Coupées par le membre : jamais rallumées
  const p = await phone(uid(6)); await p.on();
  await p.push.disable();
  p.tomorrow();
  out.off = [await p.push.sync(), await p.push.sync(true), await p.push.state(), rows(uid(6)).length, p.sub, p.calls.length];
}
{ // Coupées pendant une vérification : la vérification ne les rallume pas
  const p = await phone(uid(7)); await p.on(); p.tomorrow();
  const s = p.push.sync();
  await Promise.all([s, p.push.disable()]);
  out.race = [p.store['pb-push'], p.sub, rows(uid(7)).length];
}
{ // Autre compte sur le même téléphone : l'abonnement passe au nouveau compte
  const p = await phone(uid(8)); await p.on();
  const ep = p.sub.endpoint;
  p.user = uid(9);
  out.account = [await p.push.sync(true), p.sub.endpoint === ep, rows(uid(8)).length, rows(uid(9)).length];
  p.user = null;
  out.signed_out = await p.push.sync(true);
}
{ // Abonné avant cette version (aucune marque pb-push) : repris en compte
  const p = await phone(uid(10)); await p.on();
  delete p.store['pb-push']; delete p.store['pb-push-ok'];
  db.subs = db.subs.filter((r) => r.user_id !== uid(10));
  out.legacy = [await p.push.sync(), p.store['pb-push'], rows(uid(10)).length > 0];
}
{ // Clé du serveur changée : abonnement refait
  const p = await phone(uid(11)); await p.on();
  const ep = p.sub.endpoint;
  p.store['pb-push-key'] = 'ancienne'; p.tomorrow();
  out.key = [await p.push.sync(), p.sub.endpoint !== ep];
}
{ // Ancienne fonction encore en ligne (pas de « known ») : réenregistré, sans boucle
  const p = await phone(uid(12)); await p.on(); p.old = true; p.tomorrow();
  db.subs = db.subs.filter((r) => r.user_id !== uid(12));
  out.old = [await p.push.sync(), p.calls, rows(uid(12)).length];
}
{ // iPhone qui refuse un abonnement sans geste : proposé de nouveau au membre
  const p = await phone(uid(14)); await p.on();
  p.sub = null; p.gesture = true; p.tomorrow();
  out.gesture = [await p.push.sync(), await p.push.sync(true), p.toasts.length, await p.push.state()];
  p.gesture = false;
  await p.push.enable();
  out.gesture.push(await p.push.state());
}
{ // Pas de réseau : le choix est gardé, pas de rafale d'appels, réparé plus tard
  const p = await phone(uid(13)); await p.on(); p.sub = null; p.tomorrow(); p.net = false;
  const fail = await p.push.sync().then(() => 'ok', () => 'erreur');
  const n = p.calls.length;
  const soon = await p.push.sync();
  out.net = [fail, soon, p.calls.length === n, p.store['pb-push']];
  p.net = true; p.now += 11 * 60e3;
  out.net.push(await p.push.sync(), rows(uid(13)).includes(p.sub.endpoint));
}
console.log(JSON.stringify(out));
"""


@pytest.fixture(scope="module")
def res(tmp_path_factory):
    if not shutil.which("node"):
        pytest.skip("node absent")
    js = (SITE / "static" / "app.js").read_text(encoding="utf-8")
    src = re.search(r"// <push>\n(.*?)// </push>", js, re.S).group(1)
    f = tmp_path_factory.mktemp("push") / "push.mjs"
    f.write_text(f"const SRC = {json.dumps(src)};\n" + HARNESS, encoding="utf-8")
    out = subprocess.run(["node", str(f), MEMBER.as_uri()], capture_output=True, text=True, encoding="utf-8")
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def test_two_bells_in_a_row_turn_on_once(res):
    assert res["twice"] == {"r": ["on", "on"], "tests": 1, "subs": 1, "pushed": 1, "rows": 1, "free": True}


def test_turning_on_registers_the_phone_once(res):
    assert res["before"] == ["off", None, 0]                              # jamais activées : rien n'est demandé
    assert res["enable"] == {"state": "on", "rows": 1, "same": True, "pushed": 1}
    assert res["today"] == ["on", None, 0]                                # la 2e fois en 10 minutes : même pas regardé
    assert res["tomorrow"] == ["on", ["push_key", "push_sub"], True]


def test_subscription_erased_on_the_server_is_rebuilt(res):
    assert res["lost_rows"] == 0
    # L'ancienne adresse, morte, est effacée à l'envoi suivant ; la neuve reçoit bien
    assert res["healed"] == {"r": "on", "fresh": True, "known": True, "arrives": True, "clean": 1}


def test_subscription_lost_by_the_browser_is_rebuilt(res):
    assert res["browser"] == ["on", True, 0]
    assert res["key"] == ["on", True]


def test_permission_removed_is_said_once_and_comes_back_in_one_tap(res):
    assert res["lost"] == ["lost", "lost", ["perdu"], 0, "lost"]
    assert res["relit"] == ["on", "on"]
    assert res["gesture"] == ["lost", "lost", 1, "lost", "on"]
    assert res["blocked"] == ["blocked", "blocked", 0, "on", "on"]


def test_member_choice_is_respected(res):
    assert res["off"] == [None, None, "off", 0, None, 0]
    assert res["race"] == ["off", None, 0]


def test_phone_follows_the_account(res):
    assert res["account"] == ["on", True, 0, 1]
    assert res["signed_out"] is None
    assert res["legacy"] == ["on", "on", True]


def test_old_function_and_no_network(res):
    assert res["old"] == ["on", ["push_key", "push_sub"], 1]
    assert res["net"] == ["erreur", None, True, "on", "on", True]


def test_texts_and_offer_on_the_match_page():
    tpl = (SITE / "templates" / "match.html").read_text(encoding="utf-8")
    js = (SITE / "static" / "app.js").read_text(encoding="utf-8")
    for i in ("ask-push", "ask-push-go", "ask-push-no"):
        assert f'id="{i}"' in tpl and f"#{i}" in js
    assert 'data-msg="lost"' in (SITE / "templates" / "account.html").read_text(encoding="utf-8")
