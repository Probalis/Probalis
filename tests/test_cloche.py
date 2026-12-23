"""Cloche d'un match, championnats favoris et moments clés (12/12/2026).

Trois bancs d'essai : le relais du direct (live.mjs) sur de vrais matchs ESPN ; la vraie fonction « alerts » avec une base
imitée (qui est prévenu, avec quels mots) ; la vraie cloche de l'appli (app.js, entre <bells> et </bells>)."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from probalis.site import i18n, notif_icons

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "probalis" / "site"
FN = ROOT / "supabase" / "functions"
MOMENTS = ROOT / "tests" / "fixtures" / "espn_moments.json"
NODE = pytest.mark.skipif(not shutil.which("node"), reason="node absent")


def _node(tmp_path, code: str, *args) -> dict:
    f = tmp_path / "essai.mjs"
    f.write_text(code, encoding="utf-8")
    out = subprocess.run(["node", str(f), *args], capture_output=True, text=True, encoding="utf-8")
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


# ---------- Relais du direct ----------
@NODE
def test_key_moments_from_real_matches(tmp_path):
    """Penalty accordé, raté, arrêté, annulé, but annulé : lus dans les vrais matchs, à leur place, sans doublon."""
    live = tmp_path / "live.mjs"
    live.write_text((SITE / "live.mjs").read_text(encoding="utf-8"), encoding="utf-8")
    got = _node(tmp_path, f"""
import fs from 'node:fs';
import {{ compactSummary }} from {json.dumps(live.as_uri())};
const d = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const out = {{}};
for (const [k, s] of Object.entries(d)) out[k] = compactSummary(s);
console.log(JSON.stringify(out));
""", str(MOMENTS))

    def seq(k, *kinds):
        return [(e["k"], e["m"], e["e"], (e["n"] or [""])[0]) for e in got[k]["ev"] if e["k"] in kinds]

    # Fulham 1-2 Bournemouth : penalty accordé à Fulham, marqué, puis but de Kroupi annulé (dit deux fois par ESPN)
    assert seq("eng.1/401879228", "b", "pw", "x", "jr", "r") == [
        ("b", "21'", "a", "Marcus Tavernier"), ("pw", "27'", "h", ""), ("b", "28'", "h", "Rodrigo Muniz"),
        ("x", "50'", "a", "Junior Kroupi"), ("b", "62'", "a", "Justin Kluivert"), ("jr", "90'+6'", "a", "Justin Kluivert")]
    # Real Madrid 1-2 Alavés : penalty annulé par la VAR, juste avant l'expulsion de Bellingham
    assert seq("esp.1/401882789", "px", "jr") == [("px", "87'", "h", ""), ("jr", "88'", "h", "Jude Bellingham")]
    # Penalty arrêté (Napoli) et penalty raté (Lorient)
    assert seq("ita.1/401874788", "pw", "pm", "b") == [
        ("pw", "8'", "h", ""), ("pm", "9'", "h", "Scott McTominay"), ("b", "10'", "a", "Willem Geubbels")]
    assert [e["x"] for e in got["ita.1/401874788"]["ev"] if e["k"] == "pm"] == ["arr"]
    assert seq("fra.1/401876387", "pw", "pm") == [("pw", "84'", "a", ""), ("pm", "85'", "a", "Ibrahima Baldé")]
    # Le repère de temps interne ne part pas au téléphone
    assert all("v" not in e for s in got.values() for e in s["ev"])


# ---------- Fonction « alerts » ----------
ALERTS = r"""
let handler = null;
globalThis.Deno = { serve: (f) => { handler = f; },
  env: { get: (k) => ({ SUPABASE_URL: 'https://sb.test', SUPABASE_SERVICE_ROLE_KEY: 'cle-de-service-cle-de-service', SITE_URL: 'https://site.test' })[k] ?? '' } };
const uid = (n) => '00000000-0000-4000-8000-' + String(n).padStart(12, '0');
const b64u = (b) => Buffer.from(b).toString('base64url');
const KO = Date.now() - 41 * 60e3;
const iso = (t) => new Date(t).toISOString();
const PK = [['ou', 1.5, 'over', 1, { fr: 'Plus de 1,5 buts ? OUI', en: 'Over 1.5 goals? YES' }],
            ['btts', null, 'yes', 0, { fr: 'Les deux équipes marquent ? NON', en: 'Both teams to score? NO' }]];
const match = (n, l, h, a) => ({ s: 'match-' + n, e: 'eng.1/' + n, l, k: iso(KO), h, a, top: null, pk: PK });
const MATCHES = [match('740001', 'E0', 'Arsenal', 'Chelsea'), match('740002', 'E0', 'Everton', 'Fulham'), match('740003', 'SP1', 'Betis', 'Getafe')];
const base = { favorite_teams: [], favorite_leagues: [], match_alerts: [], push_teams: true, push_leagues: true,
  premium_until: null, free_day: null, free_match: null, extra_matches: [] };
const PEOPLE = {
  rien: {}, equipe: { favorite_teams: ['Chelsea'] }, equipe_coupee: { favorite_teams: ['Chelsea'], push_teams: false },
  championnat: { favorite_leagues: ['E0'] }, championnat_coupe: { favorite_leagues: ['E0'], push_leagues: false },
  championnat_sauf_un: { favorite_leagues: ['E0'], match_alerts: ['-740001'] },
  cloche: { match_alerts: ['740001'], push_teams: false, push_leagues: false }, cloche_premium: { match_alerts: ['740001'], premium_until: '2099-01-01T00:00:00Z' },
  cloche_ouverte: { match_alerts: ['740001'], free_match: 'match-740001', free_day: iso(Date.now()).slice(0, 10) },
  cloche_offerte: { match_alerts: ['740001'], extra_matches: ['match-740001'] }, muet: { match_alerts: ['740001'] } };
const NAMES = Object.keys(PEOPLE);
const profiles = NAMES.map((n, i) => ({ id: uid(i + 1), ...base, ...PEOPLE[n] }));
const kp = await crypto.subtle.generateKey({ name: 'ECDH', namedCurve: 'P-256' }, true, ['deriveBits']);
const p256dh = b64u(new Uint8Array(await crypto.subtle.exportKey('raw', kp.publicKey)));
const subs = NAMES.map((n, i) => ({ id: i + 1, user_id: uid(i + 1), endpoint: 'https://fcm.googleapis.com/fcm/send/' + n, p256dh,
  auth: b64u(crypto.getRandomValues(new Uint8Array(16))), lang: 'fr', fails: 0 }));
const secrets = { ['al:mute:740001:' + (NAMES.indexOf('muet') + 1)]: {} };
let lives = {};
let asked = [];
let pushed = [];
const answer = (x, status = 200) => new Response(x === null ? '' : JSON.stringify(x), { status });
const list = (v) => [...v.slice(1, -1).matchAll(/"((?:[^"\\]|\\.)*)"/g)].map((m) => m[1]);
globalThis.fetch = async (url, opt = {}) => {
  const u = new URL(String(url));
  const m = opt.method ?? 'GET';
  if (u.host === 'site.test') {
    if (u.pathname === '/lk/data/alerts.json') return answer({ matches: MATCHES });
    const id = u.pathname.split('/').pop().replace('.json', '');
    asked.push(id);
    return lives[id] ? answer(lives[id]) : answer(null, 404);
  }
  if (u.host === 'fcm.googleapis.com') { pushed.push(u.pathname.split('/').pop()); return new Response('', { status: 201 }); }
  const table = u.pathname.split('/').pop();
  const q = (k) => u.searchParams.get(k);
  if (table === 'profiles') {
    let rows = profiles;
    for (const k of ['push_teams', 'push_leagues']) if (q(k) === 'is.true') rows = rows.filter((r) => r[k]);
    for (const k of ['favorite_teams', 'favorite_leagues', 'match_alerts']) {
      if (q(k)) { const w = list(q(k).slice(3)); rows = rows.filter((r) => r[k].some((x) => w.includes(x))); }
    }
    return answer(rows);
  }
  if (table === 'push_subs') {
    if (m !== 'GET') return answer(null);
    const ids = q('user_id').slice(4, -1).split(',');
    return answer(subs.filter((s) => ids.includes(s.user_id)));
  }
  if (table !== 'app_secrets') throw new Error('table inattendue : ' + table);
  if (m === 'POST') {
    const fresh = JSON.parse(opt.body).filter((r) => !(r.key in secrets));
    for (const r of fresh) secrets[r.key] = r.value;
    return answer(fresh.map((r) => ({ key: r.key })));
  }
  const k = q('key');
  if (k.startsWith('eq.')) return answer(secrets[k.slice(3)] ? [{ value: secrets[k.slice(3)] }] : []);
  if (k.startsWith('in.')) { const w = list(k.slice(3)); return answer(Object.keys(secrets).filter((x) => w.includes(x)).map((key) => ({ key }))); }
  const like = new RegExp('^' + k.slice(5).replaceAll('*', '.*') + '$');
  return answer(Object.keys(secrets).filter((x) => like.test(x)).map((key) => ({ key })));
};
await import(process.argv[2]);
const call = async (body = {}) => {
  asked = []; pushed = [];
  const r = await handler(new Request('https://sb.test/functions/v1/alerts', { method: 'POST',
    headers: { 'x-probalis-key': 'cle-de-service-cle-de-service' }, body: JSON.stringify(body) }));
  return { ...(await r.json()), pushed: pushed.slice().sort(), asked: asked.slice().sort() };
};
const g = (m, e, n) => ({ k: 'b', m, e, n: [n], x: '', p: 1 });
const live = (cl, ev, sc, sn = 'STATUS_FIRST_HALF', s = 'in') => ({ s, sn, cl, sc, ev });
const quiet = live("40'", [], [0, 0]);
const out = {};
// 1er passage : rien à envoyer (coup d'envoi trop vieux), les marques sont posées
lives = { 740001: live("39'", [g("38'", 'h', 'Saka')], [1, 0]), 740002: quiet, 740003: quiet };
await call();
// But de l'égalisation de Chelsea à la 40e : les deux paris du match se règlent
lives[740001] = live("41'", [g("38'", 'h', 'Saka'), g("40'", 'a', 'Palmer')], [1, 1]);
const dry = await call({ dry: true });
out.preview = dry.preview.map((x) => [x.picks, x.bell, x.side, x.phones, x.fr.title, x.fr.body, x.fr.icon]);
out.goal = await call();
out.again = (await call()).pushed;
// Un autre match du championnat : penalty arrêté
lives[740002] = live("42'", [{ k: 'pm', m: "41'", e: 'h', n: ['Beto'], x: 'arr', p: 1 }], [0, 0]);
out.miss = (await call()).pushed;
// Match fini : noté, annoncé une fois, puis plus jamais demandé au direct
MATCHES[0].k = iso(Date.now() - 112 * 60e3);
lives[740001] = live("90'+4'", lives[740001].ev, [1, 1], 'STATUS_FULL_TIME', 'post');
out.end = (await call()).pushed;
out.later = (await call()).asked;
console.log(JSON.stringify(out));
"""


@pytest.fixture(scope="module")
def alerts(tmp_path_factory):
    if not shutil.which("node"):
        pytest.skip("node absent")
    return _node(tmp_path_factory.mktemp("alerts"), ALERTS, (FN / "alerts" / "index.ts").as_uri())


BELLS = ["cloche", "cloche_offerte", "cloche_ouverte", "cloche_premium"]


def test_who_gets_the_alert(alerts):
    # Cloche, équipe suivie, championnat favori ; jamais : réglage éteint, cloche éteinte, match coupé, personne sans favori
    assert alerts["goal"]["pushed"] == sorted(["championnat", "equipe", *BELLS])
    assert alerts["again"] == []                                            # un but n'est annoncé qu'une fois
    # Championnat favori : tous ses matchs, même pour celui qui a éteint la cloche d'un autre match
    assert alerts["miss"] == ["championnat", "championnat_sauf_un"]
    assert "740003" not in alerts["goal"]["asked"]                          # personne ne suit l'Espagne : rien n'est demandé


def test_words_of_the_alert(alerts):
    got = {(p, b, side): (n, title, body, icon) for p, b, side, n, title, body, icon in alerts["preview"]}
    score = "Arsenal 1-1 Chelsea · Palmer 40'"
    # Cloche + analyse ouverte (Premium, gratuite du jour ou offerte) : le pari réglé passe dans le titre
    assert got[(True, True, "h")] == (3, "Paris du match", "Plus de 1,5 buts : validé\nLes deux équipes marquent (non) : perdu\n" + score,
                                      "/icons/notif-but.png")
    # Cloche sans l'analyse : combien, jamais lesquels
    assert got[(False, True, "h")] == (1, "Égalisation pour Chelsea", score + "\nParis du match : 1 validé, 1 perdu", "/icons/notif-but.png")
    # Équipe suivie (Chelsea) et championnat : le but seul
    assert got[(False, False, "a")][:3] == (1, "Égalisation pour Chelsea", score)
    assert got[(False, False, "h")][:3] == (1, "Égalisation pour Chelsea", score)


def test_finished_match_is_not_asked_again(alerts):
    assert "cloche" in alerts["end"] and "championnat" in alerts["end"]
    assert "740001" not in alerts["later"] and "740002" in alerts["later"]


# ---------- Cloche de l'appli ----------
@NODE
def test_bell_button_rules(tmp_path):
    js = (SITE / "static" / "app.js").read_text(encoding="utf-8")
    src = re.search(r"// <bells>\n(.*?)// </bells>", js, re.S).group(1)
    got = _node(tmp_path, f"const SRC = {json.dumps(src)};" + r"""
const prof = { favorite_teams: ['Arsenal'], favorite_leagues: ['E0'], push_teams: true, push_leagues: true, match_alerts: [] };
let net = true; const calls = []; let who = prof;
const Favs = { prof: () => who, teams: () => prof.favorite_teams, leagues: () => prof.favorite_leagues };
const Acct = { demo: false, api: { update: async (p) => { if (!net) throw new Error('réseau'); Object.assign(prof, p); },
  member: async (b) => { calls.push(b); } } };
const Bells = new Function('Favs', 'Acct', 'noop', SRC + '\nreturn Bells;')(Favs, Acct, () => {});
const M = (bell, h, a, lg) => ({ bell, h, a, lg });
const fav = M('740001', 'Arsenal', 'Chelsea', 'E0'), lg = M('740002', 'Everton', 'Fulham', 'E0'), other = M('740003', 'Betis', 'Getafe', 'SP1');
const out = { start: [Bells.on(fav), Bells.on(lg), Bells.on(other)] };
await Bells.set(other, true); await Bells.set(lg, false);
out.saved = [...prof.match_alerts]; out.after = [Bells.on(lg), Bells.on(other)]; out.calls = [...calls];
await Bells.set(lg, true); out.back = [...prof.match_alerts];
await Bells.set(lg, false); await Bells.set(other, false); out.off = [...prof.match_alerts];
prof.push_leagues = false; out.switched = [Bells.on(fav), Bells.auto(lg)]; prof.push_leagues = true;
await Promise.all(['1', '2', '3'].map((n) => Bells.set(M('75000' + n, 'x', 'y', 'SP1'), true))); out.fast = [...prof.match_alerts];
net = false; out.net = [await Bells.set(other, true), prof.match_alerts.includes('740003')]; net = true;
for (let i = 0; i < 70; i++) await Bells.set(M(String(760000 + i), 'x', 'y', 'SP1'), true);
out.cap = prof.match_alerts.length;
who = null; out.guest = [await Bells.set(other, true), Bells.on(other)];
console.log(JSON.stringify(out));
""")
    assert got["start"] == [True, True, False]           # équipe suivie et championnat favori : déjà allumée
    assert got["saved"] == ["740003", "-740002"] and got["after"] == [False, True]
    assert got["calls"] == [{"action": "unmute", "m": "740003"}]
    assert got["back"] == ["740003", "740002"] and got["off"] == ["-740002"]
    assert got["switched"] == [True, False]
    assert got["fast"] == ["-740002", "750001", "750002", "750003"]  # trois touches rapides : rien ne se perd
    assert got["net"] == [False, False] and got["cap"] == 60 and got["guest"] == [False, False]


# ---------- Base, pages et textes ----------
def test_migration_opens_only_the_new_settings():
    sql = (ROOT / "supabase" / "migrations" / "20261212120000_cloche_matchs.sql").read_text(encoding="utf-8")
    assert "add column if not exists push_leagues boolean not null default true" in sql
    assert "add column if not exists match_alerts text[] not null default '{}'" in sql
    assert re.findall(r"grant \w+ \(([^)]*)\)", sql) == ["push_leagues, match_alerts"]
    assert not re.search(r"https?://|eyJ|sb_secret_|drop table|delete from", sql)


def test_match_list_shows_odds_not_percentages():
    home = (SITE / "templates" / "matches.html").read_text(encoding="utf-8")
    card = (SITE / "templates" / "_card.html").read_text(encoding="utf-8")
    listing = card[card.index("{% macro match_card"):]
    for tpl in (home, listing[:listing.index("{% endmacro %}")]):
        assert "bar_1x2" not in tpl and "| pct" not in tpl and "p1x2" not in tpl
    # Depuis le 23/12/2026 l'accueil n'a plus de carte « à la une » : les cotes sont dans chaque ligne de la liste
    assert "data-bell=" in card and "odds3(" in listing[:listing.index("{% endmacro %}")] and "match_card(" in home
    assert 'data-pref="push_leagues"' in (SITE / "templates" / "account.html").read_text(encoding="utf-8")


def test_texts_and_icons():
    for lang in i18n.LANGS:
        ui, js = i18n.UI[lang], i18n._JS[lang]
        assert all(ui.get(k) for k in ("push_leagues", "push_leagues_help", "push_picks_help", "matches_lead")), lang
        assert all(js.get(k) for k in ("bell_on", "bell_off", "bell_ios", "bell_blocked", "bell_none", "bell_signin",
                                       "lv_pen_miss", "lv_pen_saved", "lv_nogoal", "lv_nored")), lang
    core = (FN / "alerts" / "core.mjs").read_text(encoding="utf-8")
    looks = set(re.findall(r'\["(\w+)", "(\w+)"\]', core[core.index("export const LOOK"):core.index("const ONSIDE")]))
    assert {k for k, _ in looks} <= set(notif_icons.EVENTS) and {b for _, b in looks} <= set(notif_icons.BADGES)
    for kind, glyph in looks:
        assert (ROOT / "brand" / "png" / f"notif-{kind}.png").exists() and (ROOT / "brand" / "png" / f"badge-{glyph}.png").exists()
