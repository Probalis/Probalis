// Tests du relais du match en direct :  node probalis/site/live.test.mjs
// (lancés aussi par tests/test_espn.py, donc à chaque calcul et à chaque envoi sur GitHub)
// Données : un vrai match ESPN allégé (Hull City 2-0 Brighton, 22/11/2026), dans tests/fixtures/.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { bsEvents, bsLineups, bsState, bsStats, compactBsd, compactScoreboard, compactSummary, compactTsdb, onRequest, route, tsState, ttl, SLUGS } from './live.mjs';

const FIX = new URL('../../tests/fixtures/', import.meta.url);
const load = (name) => JSON.parse(readFileSync(fileURLToPath(new URL(name, FIX)), 'utf-8'));
const summary = load('espn_summary_hull_brighton.json');
const board = load('espn_scoreboard_eng1_20261122.json');

// 1. Adresses : seulement nos championnats, et des numéros
assert.equal(route('/live/sb/eng.1/20261122.json').url,
  'https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/scoreboard?dates=20261122');
assert.equal(route('/live/ev/uefa.champions/401915380.json').url,
  'https://site.api.espn.com/apis/site/v2/sports/soccer/uefa.champions/summary?event=401915380');
for (const bad of ['/live/sb/xyz.1/20261122.json', '/live/ev/eng.1/12ab.json', '/live/sb/eng.1/2026112.json',
  '/live/ev/eng.1/401915380', '/live/ev/../401915380.json', '/live/xx/eng.1/20261122.json', '/lk/fr/free.json']) {
  assert.equal(route(bad), null, bad);
}
assert.equal(SLUGS.length, 120);
// Noms ESPN avec tiret bas (coupes nationales) acceptés
assert.equal(route('/live/sb/esp.copa_del_rey/20261216.json').url,
  'https://site.api.espn.com/apis/site/v2/sports/soccer/esp.copa_del_rey/scoreboard?dates=20261216');

// 2. Garde : 30 s pendant le match, 1 h une fois fini, 2 min sinon
assert.equal(ttl(['post', 'in']), 30);
assert.equal(ttl(['post', 'post']), 3600);
assert.equal(ttl(['pre', 'post']), 120);
assert.equal(ttl([]), 120);

// 3. Liste des matchs du jour
const sb = compactScoreboard(board, 1);
assert.deepEqual(Object.keys(sb.ev).length, 2);
const hull = Object.values(sb.ev).find((e) => e.sc && e.sc[0] === 2 && e.sc[1] === 0);
assert.ok(hull, 'Hull 2-0 Brighton');
assert.equal(hull.s, 'post');
assert.equal(hull.d, 'FT');

// 4. Un match : score, état, temps forts, statistiques, compositions
const m = compactSummary(summary, 1);
assert.deepEqual(m.sc, [2, 0]);
assert.equal(m.s, 'post');
assert.equal(m.sn, 'STATUS_FULL_TIME');
const goals = m.ev.filter((e) => e.k === 'b');
assert.equal(goals.length, 2);
assert.ok(goals.every((g) => g.e === 'h' && g.n.length >= 1), 'deux buts de Hull');
assert.equal(m.ev.filter((e) => e.k === 'j').length, 5, 'cinq jaunes');
const red = m.ev.filter((e) => e.k === 'jr');
assert.equal(red.length, 1, 'rouge sur deuxième jaune');
assert.deepEqual([red[0].n[0], red[0].e, red[0].m], ['Costinha', 'a', "89'"]);
const sub = m.ev.find((e) => e.k === 'c');
assert.deepEqual(sub.n, ['Lucas Gourna-Douath', 'Tim Iroegbunam']);  // [entre, sort]
assert.equal(sub.e, 'h');
const st = Object.fromEntries(m.st.map(([k, h, a]) => [k, [h, a]]));
assert.deepEqual(st.possessionPct, ['29.8', '70.2']);
assert.deepEqual(st.wonCorners, ['3', '5']);
assert.ok(m.st[0][0] === 'possessionPct');
assert.equal(m.lu.h.xi.length, 11);
assert.equal(m.lu.a.xi.length, 11);
assert.ok(m.lu.h.f.includes('-'), 'schéma de jeu');
assert.ok(m.lu.h.xi.some((p) => p[1] === 'Tim Iroegbunam' && p[3] === 1), 'sorti');
assert.ok(m.lu.h.sub.some((p) => p[1] === 'Lucas Gourna-Douath' && p[3] === 2), 'entré');
const size = JSON.stringify(m).length;
assert.ok(size < 8000, `réponse légère (${size} octets)`);

// Suivi incomplet (petit championnat) : pas de statistiques montrées
const thin = structuredClone(summary);
for (const t of thin.boxscore.teams) for (const s of t.statistics) s.displayValue = '0';
assert.deepEqual(compactSummary(thin).st, []);

// 5. Le relais : demande à ESPN une seule fois, garde la réponse, refuse le reste
const store = new Map();
globalThis.caches = {
  default: {
    match: async (req) => (store.has(req.url) ? store.get(req.url).clone() : undefined),
    put: async (req, res) => { store.set(req.url, res); }
  }
};
let calls = 0;
let seenUA = null;
globalThis.fetch = async (url, init) => {
  calls++;
  seenUA = init.headers['User-Agent'];
  return new Response(JSON.stringify(url.includes('summary') ? summary : board), { status: 200 });
};
const req = (path, method = 'GET') => ({ request: new Request('https://probalis.example' + path, { method }) });
let res = await onRequest(req('/live/ev/eng.1/401878999.json'));
assert.equal(res.status, 200);
assert.equal(res.headers.get('Cache-Control'), 'public, max-age=3600');
assert.deepEqual((await res.json()).sc, [2, 0]);
res = await onRequest(req('/live/ev/eng.1/401878999.json?x=1'));
assert.equal(res.status, 200);
assert.equal(calls, 1, 'deuxième demande servie par la garde');
assert.equal(seenUA, 'Probalis/0.1');
res = await onRequest(req('/live/sb/eng.1/20261122.json'));
assert.equal(Object.keys((await res.json()).ev).length, 2);
assert.equal((await onRequest(req('/live/sb/xyz.1/20261122.json'))).status, 404);
assert.equal((await onRequest(req('/live/ev/eng.1/401878999.json', 'POST'))).status, 405);
globalThis.fetch = async () => { throw new Error('panne'); };
assert.equal((await onRequest(req('/live/ev/eng.1/1234567.json'))).status, 502);
let misses = 0;
globalThis.fetch = async () => { misses++; return new Response('Not found', { status: 404 }); };
assert.equal((await onRequest(req('/live/ev/eng.1/7654321.json'))).status, 404);
assert.equal((await onRequest(req('/live/ev/eng.1/7654321.json'))).status, 404);
assert.equal(misses, 1, 'match inconnu gardé aussi');

console.log('Relais du direct : tous les tests réussis');

// Basket (23/12/2026) : NBA et NCAA (ESPN, un jour), EuroLeague et EuroCup (site de l'EuroLeague, un match)
{
  const { compactBasket, compactEuroleague } = await import('./live.mjs');
  assert.equal(route('/live/bk/nba/20261222.json').url,
    'https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates=20261222');
  assert.equal(route('/live/bk/ncaa/20261222.json').url,
    'https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/scoreboard?dates=20261222&groups=50&limit=500');
  assert.equal(route('/live/bk/eul/8120260187.json').url, 'https://live.euroleague.net/api/Header?gamecode=187&seasoncode=E2026');
  assert.equal(route('/live/bk/euc/8220260045.json').url, 'https://live.euroleague.net/api/Header?gamecode=45&seasoncode=U2026');
  for (const bad of ['/live/bk/nba/8120260187.json', '/live/bk/eul/20261222.json', '/live/bk/eul/8220260187.json',
    '/live/bk/euc/8120260045.json', '/live/bk/wnba/20261222.json', '/live/bk/nba/2026122.json']) {
    assert.equal(route(bad), null, bad);
  }
  const nba = compactBasket(load('espn_scoreboard_nba_20261222.json'), 1);
  const g = nba.ev['401910169'];
  assert.deepEqual([g.s, g.sn, g.per, g.sc], ['post', 'STATUS_FINAL', 4, [109, 102]]);
  assert.deepEqual(g.q, [[29, 25, 24, 31], [21, 35, 27, 19]]);
  const raw = readFileSync(fileURLToPath(new URL('euroleague_header_e2026_180.json', FIX)), 'utf-8');
  const el = compactEuroleague(raw, '8120260180', 1).ev['8120260180'];
  assert.deepEqual([el.s, el.sn, el.sc], ['post', 'STATUS_FINAL', [80, 71]]);
  assert.deepEqual(el.q, [[18, 17, 18, 27], [18, 20, 16, 17]]);
  assert.deepEqual(compactEuroleague('', '8120260187', 1).ev['8120260187'].s, 'pre');
  // En cours : 2e quart-temps, 5:32 à jouer ; puis la pause
  const live = JSON.stringify({ Live: true, ScoreA: '40', ScoreB: '38', Quarter: '2', RemainingPartialTime: '05:32', GameTime: '14:28',
    ScoreQuarter1A: 22, ScoreQuarter2A: 40, ScoreQuarter3A: 0, ScoreQuarter4A: 0, ScoreQuarter1B: 20, ScoreQuarter2B: 38,
    ScoreQuarter3B: 0, ScoreQuarter4B: 0, ScoreExtraTimeA: 0, ScoreExtraTimeB: 0 });
  const lv = compactEuroleague(live, '8120260187', 1).ev['8120260187'];
  assert.deepEqual([lv.s, lv.sn, lv.per, lv.cl, lv.sc], ['in', 'STATUS_IN_PROGRESS', 2, '5:32', [40, 38]]);
  assert.deepEqual(lv.q, [[22, 18], [20, 18]]);
  const ht = compactEuroleague(live.replace('"05:32"', '"00:00"'), '8120260187', 1).ev['8120260187'];
  assert.equal(ht.sn, 'STATUS_HALFTIME');
  console.log('relais du basket : ok');
}

// Matchs qu'ESPN ne suit pas : état et score de TheSportsDB (24/12/2026)
{
  const r = route('/live/sb/ts/2533345.json');
  assert.equal(r.kind, 'tssb');
  assert.equal(r.url, 'https://www.thesportsdb.com/api/v1/json/123/lookupevent.php?id=2533345');
  assert.equal(route('/live/ev/ts/2533345.json').kind, 'tsev');
  assert.equal(route('/live/ev/ts/abc.json'), null);
  assert.deepEqual(tsState({ strStatus: '2H', intHomeScore: '3', intAwayScore: '0', strProgress: '67' }),
    { s: 'in', sn: 'STATUS_IN_PROGRESS', cl: "67'", d: null, sc: [3, 0] });
  assert.equal(tsState({ strStatus: 'HT', intHomeScore: '1', intAwayScore: '1' }).sn, 'STATUS_HALFTIME');
  assert.equal(tsState({ strStatus: 'Match Finished', intHomeScore: '2', intAwayScore: '1' }).s, 'post');
  assert.equal(tsState({ strStatus: 'PST' }).sn, 'STATUS_POSTPONED');
  assert.equal(tsState({ strStatus: 'NS', intHomeScore: null }).s, 'pre');
  const data = { events: [{ idEvent: '2533345', strStatus: 'FT', intHomeScore: '3', intAwayScore: '0' }] };
  assert.deepEqual(compactTsdb(data, '2533345', 'tssb', 1).ev['2533345'].sc, [3, 0]);
  const one = compactTsdb(data, '2533345', 'tsev', 1);
  assert.deepEqual([one.s, one.ev, one.st, one.lu], ['post', [], [], null]);
  console.log('relais TheSportsDB : ok');
}
{
  const e = { strStatus: '2H', intHomeScore: '1', intAwayScore: '0', strTimestamp: '2026-12-24T17:30:00' };
  assert.equal(tsState(e, Date.parse('2026-12-24T19:00:00Z')).s, 'in');
  assert.equal(tsState(e, Date.parse('2026-12-24T21:00:00Z')).sn, 'STATUS_FULL_TIME');
  console.log('relais TheSportsDB (oubli du « FT ») : ok');
}

// Direct complet de BSD (25/12/2026) : formes tirées d'une vraie réponse (Raja 3-2 Wydad, Botola Pro, 24/12/2026)
{
  const r = route('/live/ev/bs/657397t2533345.json');
  assert.deepEqual([r.kind, r.id, r.bid, r.tid], ['bsev', '657397t2533345', '657397', '2533345']);
  assert.equal(route('/live/sb/bs/657397t2533345.json').kind, 'bssb');
  assert.equal(route('/live/sb/bs/657397.json'), null);
  const ev = { id: 657397, status: 'finished', period: 'FT', current_minute: 90, event_date: '2026-12-24T18:00:00+00:00',
    home_score: 3, away_score: 2, penalty_shootout: null, extra_time_score: null };
  assert.deepEqual(bsState(ev), { s: 'post', sn: 'STATUS_FULL_TIME', cl: null, d: null, sc: [3, 2] });
  const ko = Date.parse('2026-12-24T18:00:00Z');
  assert.deepEqual(bsState({ ...ev, status: '2nd_half', period: '2H', current_minute: 67 }, ko + 3600e3).cl, "67'");
  assert.equal(bsState({ ...ev, status: '2nd_half', current_minute: 93 }, ko + 7000e3).cl, "90'+3'");
  assert.equal(bsState({ ...ev, status: '1st_half', current_minute: 47 }, ko + 2900e3).cl, "45'+2'");
  assert.equal(bsState({ ...ev, status: 'halftime', period: 'HT' }, ko + 3000e3).sn, 'STATUS_HALFTIME');
  assert.equal(bsState({ ...ev, status: '2nd_half' }, ko + 4 * 3600e3).sn, 'STATUS_FULL_TIME');   // fin oubliée
  assert.equal(bsState({ ...ev, status: 'notstarted', period: '', home_score: null, away_score: null }).s, 'pre');
  assert.equal(bsState({ ...ev, status: 'postponed' }).sn, 'STATUS_POSTPONED');
  assert.equal(bsState({ ...ev, penalty_shootout: { home: 4, away: 3 } }).sn, 'STATUS_FINAL_PEN');
  const inc = { incidents: [
    { text: 'FT', type: 'period', minute: 90 },
    { type: 'goal', minute: 90, player: 'A. E. Amloud', is_home: true, goal_type: 'penalty', added_time: 1 },
    { type: 'card', minute: 89, player: 'C. Salaheddine', is_home: false, card_type: 'yellow', added_time: null },
    { type: 'substitution', minute: 88, is_home: true, player_in: 'O. Chraibi', player_out: 'A. Ennafati', player_in_id: 49983, player_out_id: 49692 },
    { type: 'penalty_missed', minute: 86, player: 'Y. Jabrane', reason: 'miss', is_home: false },
    { type: 'card', minute: 61, player: 'Unknown', is_home: true, card_type: 'yellow' },
    { type: 'card', minute: 30, player: 'X', is_home: true, card_type: 'red', rescinded: true },
    { type: 'goal', minute: 12, player: 'B. Benoun', is_home: false, goal_type: 'own' }
  ] };
  const e = bsEvents(inc);
  assert.deepEqual(e.map((x) => x.k), ['b', 'j', 'pm', 'c', 'j', 'b']);
  assert.deepEqual(e[0], { m: "12'", p: 1, e: 'a', k: 'b', n: ['B. Benoun'], x: 'csc' });
  assert.deepEqual(e[3].n, ['O. Chraibi', 'A. Ennafati']);
  assert.deepEqual(e[1].n, []);
  assert.deepEqual(e[5], { m: "90'+1'", p: 2, e: 'h', k: 'b', n: ['A. E. Amloud'], x: 'pen' });
  const stats = { stats: { home: { red_cards: 0, yellow_cards: 5, ball_possession: null }, away: { red_cards: 0, yellow_cards: 2, ball_possession: null } } };
  assert.deepEqual(bsStats(stats), [['yellowCards', '5', '2'], ['redCards', '0', '0']]);
  const lu = { lineup_status: 'confirmed', lineups: {
    home: { formation: '4-2-3-1', players: [{ id: 49692, name: 'Adam Ennafati', position: 'M', jersey_number: 77 }],
      substitutes: [{ id: 49983, name: 'Othmane Chraibi', position: 'M', jersey_number: 19 }] },
    away: { formation: '4-3-3', players: [{ id: 1, name: 'Y', position: 'G', jersey_number: 1 }], substitutes: [] } } };
  const l = bsLineups(lu, inc);
  assert.deepEqual(l.h, { f: '4-2-3-1', xi: [['77', 'Adam Ennafati', 'M', 1]], sub: [['19', 'Othmane Chraibi', 'M', 2]] });
  assert.equal(bsLineups({ ...lu, lineup_status: 'predicted' }, inc), null);
  const sb = compactBsd({ kind: 'bssb', id: '657397t2533345' }, ev, null, null, null, 1);
  assert.deepEqual(sb.ev['657397t2533345'].sc, [3, 2]);
  const one = compactBsd({ kind: 'bsev', id: '657397t2533345' }, ev, inc, stats, lu, 1);
  assert.equal(one.ev.length, 6);
  assert.ok(one.lu && one.st.length === 2);
  console.log('relais BSD : ok');
}
// Chaque cas a sa propre adresse : le faux cache des tests plus haut garde les réponses.
// Sans clé BSD dans Cloudflare : le relais repasse au score de TheSportsDB, rangé sous le numéro demandé
{
  const real = globalThis.fetch;
  const seen = [];
  globalThis.fetch = async (u) => {
    seen.push(String(u));
    return new Response(JSON.stringify({ events: [{ idEvent: '2533345', strStatus: 'FT', intHomeScore: '3', intAwayScore: '0' }] }), { status: 200 });
  };
  try {
    const res = await onRequest({ request: new Request('https://x.dev/live/sb/bs/657397t2533345.json'), env: {} });
    const d = await res.json();
    assert.deepEqual(d.ev['657397t2533345'].sc, [3, 0]);
    assert.ok(seen.length === 1 && seen[0].includes('thesportsdb'));
    // Avec une clé : BSD d'abord
    seen.length = 0;
    globalThis.fetch = async (u, o) => {
      seen.push(String(u));
      assert.ok(o.headers.Authorization.startsWith('Token '));
      return new Response(JSON.stringify({ id: 657397, status: 'finished', home_score: 3, away_score: 2 }), { status: 200 });
    };
    const r2 = await onRequest({ request: new Request('https://x.dev/live/sb/bs/657397t2533346.json'), env: { PROBALIS_BSD_TOKEN: 'k' } });
    assert.deepEqual((await r2.json()).ev['657397t2533346'].sc, [3, 2]);
    assert.ok(seen[0].startsWith('https://sports.bzzoiro.com/api/v2/events/657397/'));
    // BSD refuse (quota) : retour à TheSportsDB
    globalThis.fetch = async (u) => String(u).includes('bzzoiro') ? new Response('{}', { status: 429 })
      : new Response(JSON.stringify({ events: [{ idEvent: '2533345', strStatus: '2H', intHomeScore: '1', intAwayScore: '0' }] }), { status: 200 });
    const r3 = await onRequest({ request: new Request('https://x.dev/live/ev/bs/657399t2533345.json'), env: { PROBALIS_BSD_TOKEN: 'k' } });
    const d3 = await r3.json();
    assert.deepEqual([d3.s, d3.sc], ['in', [1, 0]]);
  } finally {
    globalThis.fetch = real;
  }
  console.log('relais BSD (repli sur TheSportsDB) : ok');
}
