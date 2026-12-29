/* Relais du match en direct (ESPN) : Cloudflare Pages Function, copiée par probalis/site/build.py dans
   functions/live/[[path]].js (ne pas modifier le fichier copié : il est refait à chaque construction).

   Les téléphones des membres ne parlent jamais à ESPN : ils demandent à notre site, qui demande à ESPN, garde la
   réponse quelques secondes et n'en renvoie que l'utile (quelques Ko au lieu de 420 Ko pour un match).
   - /live/sb/<championnat>/<AAAAMMJJ>.json : les matchs d'un jour (état, minute, score) pour la liste des matchs ;
   - /live/ev/<championnat>/<n° du match>.json : un match (état, minute, score, temps forts, statistiques des deux
     équipes, compositions) pour l'onglet « Match » de la fiche.
   - /live/bk/<nba|ncaa>/<AAAAMMJJ>.json : basket (23/12/2026), les matchs d'un jour d'ESPN (jour de New York) ;
   - /live/bk/<eul|euc>/<n°>.json : basket, un match d'EuroLeague ou d'EuroCup (site de l'EuroLeague ; n° = 8, 1 pour
     l'EuroLeague ou 2 pour l'EuroCup, la saison, le n° du match sur 4 chiffres : « 8120260187 »).
     Basket : { t, ev: { n° : { s, sn, cl, d, per, sc, q } } } (q : points de chaque quart-temps, ou mi-temps en NCAA).
   - /live/sb/ts/<n°>.json et /live/ev/ts/<n°>.json : un match qu'ESPN ne suit pas (Maroc, Égypte, Corée…, 24/12/2026),
     état et score de TheSportsDB (clé gratuite « 123 » : pas de minute, de temps forts ni de compositions) ;
     n° = n° TheSportsDB du match. sb : { t, ev: { n° : état } } ; ev : état, avec ev, st et lu vides.
   Seuls nos championnats sont acceptés (SLUGS, mêmes noms que probalis/football/espn.py, vérifié par les tests).
   Tests : node probalis/site/live.test.mjs (lancés aussi par tests/test_espn.py). */

export const SLUGS = [
  'eng.1', 'esp.1', 'ita.1', 'ger.1', 'fra.1', 'eng.2', 'ned.1', 'por.1', 'bel.1', 'tur.1', 'fra.2', 'esp.2',
  'eng.3', 'eng.4', 'eng.5', 'ksa.1', 'uefa.champions', 'uefa.europa', 'uefa.europa.conf', 'uefa.wchampions',
  'eng.w.1', 'fra.w.1', 'esp.w.1',
  // Ajoutés le 04/12/2026 : championnats, coupes nationales et coupes des autres continents
  'sco.1', 'gre.1', 'ger.2', 'ita.2', 'bra.1', 'arg.1', 'usa.1', 'mex.1', 'uefa.super_cup', 'eng.fa',
  'eng.league_cup', 'eng.charity', 'esp.copa_del_rey', 'esp.super_cup', 'fra.coupe_de_france', 'fra.super_cup',
  'ita.coppa_italia', 'ita.super_cup', 'ger.dfb_pokal', 'ger.super_cup', 'ned.cup', 'por.taca.portugal',
  'sco.tennents', 'afc.champions', 'caf.champions', 'caf.confed', 'conmebol.libertadores', 'conmebol.sudamericana',
  // Ajoutés le 24/12/2026 : divisions et coupes de tous les pays suivis
  'sco.2', 'sco.3', 'sco.4', 'eng.trophy', 'sco.cis', 'sco.challenge', 'ksa.kings.cup', 'bra.copa_do_brazil',
  'bra.supercopa_do_brazil', 'arg.copa', 'arg.trofeo_de_la_campeones', 'arg.supercopa.internacional', 'mex.campeon',
  'usa.open', 'ned.2', 'tur.2', 'bra.2', 'bra.3', 'arg.2', 'mex.2', 'usa.usl.1', 'ita.3',
  // 24/12/2026 : autres pays et Afrique
  'aut.1', 'sui.1', 'den.1', 'nor.1', 'swe.1', 'rou.1', 'irl.1', 'fin.1', 'jpn.1', 'chn.1', 'rus.1', 'aus.1', 'chi.1', 'aut.2', 'sui.2', 'den.2', 'nor.2', 'swe.2', 'rsa.1', 'nga.1', 'gha.1', 'ken.1', 'zam.1',
  // ESPN seul
  'uru.1', 'col.1', 'per.1', 'par.1', 'ecu.1', 'ven.1', 'bol.1', 'hon.1', 'crc.1', 'gua.1', 'slv.1', 'ind.1', 'arg.3', 'usa.usl.l1', 'bra.camp.paulista', 'bra.camp.carioca', 'bra.camp.gaucho', 'bra.camp.mineiro', 'usa.nwsl', 'aus.w.1', 'mex.w.1', 'ned.w.1', 'usa.w.usl.1', 'can.w.nsl'
];
const API = 'https://site.api.espn.com/apis/site/v2/sports/soccer/';
const PATH = /^\/live\/(sb|ev)\/([a-z0-9._]{3,32})\/(\d{5,12})\.json$/;
const TS_PATH = /^\/live\/(sb|ev)\/ts\/(\d{4,10})\.json$/;
const TSDB = 'https://www.thesportsdb.com/api/v1/json/123/lookupevent.php?id=';
// Direct complet de BSD (Maroc, Tunisie, Pologne, Corée ; 25/12/2026) : /live/(sb|ev)/bs/<n° BSD>t<n° TheSportsDB>.json
const BS_PATH = /^\/live\/(sb|ev)\/bs\/(\d{3,10})t(\d{4,10})\.json$/;
const BSD = 'https://sports.bzzoiro.com/api/v2/';
// Basket (23/12/2026) : NBA et NCAA chez ESPN (tous les matchs d'un jour), EuroLeague et EuroCup sur le site de l'EuroLeague
export const BK_ESPN = { nba: 'nba', ncaa: 'mens-college-basketball' };
const BK_QUERY = { ncaa: '&groups=50&limit=500' };
const BK_EL = { eul: '1', euc: '2' };
const BK_PATH = /^\/live\/bk\/(nba|ncaa|eul|euc)\/(\d{8}|8[12]\d{8})\.json$/;
// Nom simple et honnête : ESPN refuse les noms « Mozilla … Bot », pas celui-ci.
const UA = 'Probalis/0.1';

// Statistiques montrées, dans l'ordre (noms ESPN). Les libellés sont traduits par l'appli.
export const STATS = ['possessionPct', 'totalShots', 'shotsOnTarget', 'wonCorners', 'foulsCommitted', 'yellowCards',
  'redCards', 'offsides', 'saves', 'totalPasses', 'accuratePasses', 'passPct'];

// Durée de garde d'une réponse, en secondes : courte pendant le match, longue une fois fini.
export const ttl = (states) => (states.includes('in') ? 30 : states.length && states.every((s) => s === 'post') ? 3600 : 120);

export const route = (pathname) => {
  const b = BK_PATH.exec(pathname);
  if (b) {
    const [, lg, id] = b;
    if (BK_ESPN[lg]) {
      if (id.length !== 8) return null;
      return { kind: 'bks', slug: lg, id, url: 'https://site.api.espn.com/apis/site/v2/sports/basketball/' + BK_ESPN[lg] +
        '/scoreboard?dates=' + id + (BK_QUERY[lg] || '') };
    }
    const e = /^8([12])(\d{4})(\d{4})$/.exec(id);
    if (!e || e[1] !== BK_EL[lg]) return null;
    return { kind: 'bke', slug: lg, id, url: 'https://live.euroleague.net/api/Header?gamecode=' + (+e[3]) + '&seasoncode=' +
      (e[1] === '1' ? 'E' : 'U') + e[2] };
  }
  const bs = BS_PATH.exec(pathname);
  if (bs) return { kind: 'bs' + bs[1], slug: 'bs', id: bs[2] + 't' + bs[3], bid: bs[2], tid: bs[3], url: TSDB + bs[3] };
  const t = TS_PATH.exec(pathname);
  if (t) return { kind: 'ts' + t[1], slug: 'ts', id: t[2], url: TSDB + t[2] };
  const m = PATH.exec(pathname);
  if (!m || !SLUGS.includes(m[2])) return null;
  if (m[1] === 'sb' && !/^\d{8}$/.test(m[3])) return null;
  return {
    kind: m[1], slug: m[2], id: m[3],
    url: API + m[2] + (m[1] === 'sb' ? '/scoreboard?dates=' + m[3] : '/summary?event=' + m[3])
  };
};

const int = (v) => {
  const n = parseInt(v, 10);
  return Number.isFinite(n) ? n : null;
};

const status = (st) => {
  const t = (st && st.type) || {};
  return { s: t.state || null, sn: t.name || null, cl: (st && st.displayClock) || null, d: t.shortDetail || null };
};

// Liste des matchs d'un jour : { t, ev: { n° : { s, sn, cl, d, sc } } }
export const compactScoreboard = (data, now = Date.now()) => {
  const ev = {};
  for (const e of (data && data.events) || []) {
    const comp = (e.competitions || [])[0] || {};
    const side = {};
    for (const c of comp.competitors || []) side[c.homeAway] = c;
    const st = status(e.status || comp.status);
    ev[String(e.id)] = { ...st, sc: side.home && side.away ? [int(side.home.score), int(side.away.score)] : null };
  }
  return { t: now, ev };
};

// ---------- Matchs suivis par TheSportsDB seul ----------
// Statuts TheSportsDB -> état au format ESPN (s : pre, in, post ; sn : nom du statut ESPN que l'appli connaît).
const TS_IN = new Set(['1H', '2H', 'ET', 'P', 'BT', 'LIVE', 'INT']);
const TS_POST = { FT: 'STATUS_FULL_TIME', 'MATCH FINISHED': 'STATUS_FULL_TIME', AET: 'STATUS_FINAL_AET', PEN: 'STATUS_FINAL_PEN',
  AP: 'STATUS_FINAL_PEN' };
const TS_BAD = { PST: 'STATUS_POSTPONED', POSTPONED: 'STATUS_POSTPONED', CANC: 'STATUS_CANCELED', CANCELLED: 'STATUS_CANCELED',
  ABD: 'STATUS_ABANDONED', ABANDONED: 'STATUS_ABANDONED', SUSP: 'STATUS_SUSPENDED', AWD: 'STATUS_FORFEIT', WO: 'STATUS_FORFEIT' };
export const tsState = (e, now = Date.now()) => {
  let code = String((e && e.strStatus) || '').trim().toUpperCase();
  // Encore « en cours » plus de 3 h après le coup d'envoi : TheSportsDB a oublié de le passer à « FT »
  const ko = Date.parse(String((e && e.strTimestamp) || '').replace(/(T\d\d:\d\d(:\d\d)?)$/, '$1Z'));
  if ((TS_IN.has(code) || code === 'HT') && ko && now - ko > 3 * 3600e3) code = 'FT';
  const sc = e && int(e.intHomeScore) != null && int(e.intAwayScore) != null ? [int(e.intHomeScore), int(e.intAwayScore)] : null;
  const prog = int(e && e.strProgress);
  if (TS_BAD[code]) return { s: TS_BAD[code] === 'STATUS_SUSPENDED' ? 'in' : 'post', sn: TS_BAD[code], cl: null, d: null, sc };
  if (code === 'HT') return { s: 'in', sn: 'STATUS_HALFTIME', cl: null, d: null, sc };
  if (TS_IN.has(code)) return { s: 'in', sn: 'STATUS_IN_PROGRESS', cl: prog ? prog + "'" : null, d: null, sc };
  if (TS_POST[code]) return { s: 'post', sn: TS_POST[code], cl: null, d: null, sc };
  return { s: 'pre', sn: 'STATUS_SCHEDULED', cl: null, d: null, sc: null };
};
export const compactTsdb = (data, id, kind, now = Date.now()) => {
  const e = ((data && data.events) || []).find((x) => String(x.idEvent) === String(id)) || null;
  const st = tsState(e, now);
  return kind === 'tssb' ? { t: now, ev: { [id]: st } } : { t: now, ...st, ev: [], st: [], lu: null };
};

// ---------- Matchs suivis par BSD (Bzzoiro Sports Data) ----------
// Champs lus le 25/12/2026 sur de vraies réponses (Raja 3-2 Wydad, Botola Pro) : status, period, current_minute,
// home_score, away_score, event_date, penalty_shootout, extra_time_score ; incidents, stats, lineups.
const BS_IN = new Set(['inprogress', '1st_half', '2nd_half', 'extratime', 'penalties', 'live']);
const BS_BAD = { postponed: 'STATUS_POSTPONED', cancelled: 'STATUS_CANCELED', canceled: 'STATUS_CANCELED',
  abandoned: 'STATUS_ABANDONED', delayed: 'STATUS_DELAYED', suspended: 'STATUS_SUSPENDED', interrupted: 'STATUS_SUSPENDED' };
export const bsState = (e, now = Date.now()) => {
  let code = String((e && e.status) || '').trim().toLowerCase();
  const per = String((e && e.period) || '').trim().toUpperCase();
  const ko = Date.parse((e && e.event_date) || '');
  const sc = e && int(e.home_score) != null && int(e.away_score) != null ? [int(e.home_score), int(e.away_score)] : null;
  if ((BS_IN.has(code) || code === 'halftime') && ko && now - ko > 3 * 3600e3) code = 'finished';  // fin oubliée
  if (BS_BAD[code]) {
    const sn = BS_BAD[code];
    return { s: sn === 'STATUS_DELAYED' || sn === 'STATUS_SUSPENDED' ? 'in' : 'post', sn, cl: null, d: null, sc };
  }
  if (code === 'halftime' || (BS_IN.has(code) && per === 'HT')) return { s: 'in', sn: 'STATUS_HALFTIME', cl: null, d: null, sc };
  if (BS_IN.has(code)) {
    const m = int(e.current_minute);
    const cl = m == null ? null : code === '1st_half' && m > 45 ? `45'+${m - 45}'` : code === '2nd_half' && m > 90 ? `90'+${m - 90}'` : m + "'";
    return { s: 'in', sn: 'STATUS_IN_PROGRESS', cl, d: null, sc };
  }
  if (code === 'finished' || code === 'aet' || code === 'ended' || per === 'FT' || per === 'AET' || per === 'AP') {
    const sn = e.penalty_shootout || per === 'AP' ? 'STATUS_FINAL_PEN' : e.extra_time_score || code === 'aet' || per === 'AET'
      ? 'STATUS_FINAL_AET' : 'STATUS_FULL_TIME';
    return { s: 'post', sn, cl: null, d: null, sc };
  }
  return { s: 'pre', sn: 'STATUS_SCHEDULED', cl: null, d: null, sc: null };
};

const who2 = (x) => (x && x !== 'Unknown' ? String(x) : null);
// Temps forts au format de l'appli (voir events() plus bas), dans l'ordre du match
export const bsEvents = (inc) => {
  const list = ((inc && inc.incidents) || []).map((k, i) => ({ k, i, mn: int(k.minute) || 0, ad: int(k.added_time) || 0 }));
  list.sort((a, b) => a.mn - b.mn || a.ad - b.ad || b.i - a.i);   // BSD donne le plus récent d'abord
  const out = [];
  for (const { k, mn, ad } of list) {
    const base = { m: ad ? `${mn}'+${ad}'` : mn + "'", p: mn <= 45 ? 1 : mn <= 90 ? 2 : mn <= 105 ? 3 : 4,
      e: k.is_home === true ? 'h' : k.is_home === false ? 'a' : null };
    const type = String(k.type || '');
    if (type === 'goal') {
      const gt = String(k.goal_type || '').toLowerCase();
      const own = gt.includes('own');
      out.push({ ...base, k: 'b', n: [who2(k.player), own ? null : who2(k.assist || k.assist_name)].filter(Boolean),
        x: own ? 'csc' : gt.includes('pen') ? 'pen' : '' });
    } else if (type === 'card' && !k.rescinded) {
      const ct = String(k.card_type || '').toLowerCase();
      out.push({ ...base, k: /yellow.?red|second/.test(ct) ? 'jr' : ct.includes('red') ? 'r' : 'j', n: [who2(k.player)].filter(Boolean) });
    } else if (type === 'substitution') {
      out.push({ ...base, k: 'c', n: [who2(k.player_in), who2(k.player_out)] });   // [entre, sort]
    } else if (type === 'penalty_missed' && mn <= 120) {
      out.push({ ...base, k: 'pm', n: [who2(k.player)].filter(Boolean), x: k.reason === 'saved' ? 'arr' : '' });
    }
  }
  return out;
};

// Statistiques BSD -> noms ESPN (l'appli les traduit) ; une valeur inconnue est null chez BSD : la ligne est sautée
const BS_STATS = [['ball_possession', 'possessionPct'], ['total_shots', 'totalShots'], ['shots_on_target', 'shotsOnTarget'],
  ['corner_kicks', 'wonCorners'], ['fouls', 'foulsCommitted'], ['yellow_cards', 'yellowCards'], ['red_cards', 'redCards'],
  ['offsides', 'offsides']];
export const bsStats = (data) => {
  const h = data && data.stats && data.stats.home;
  const a = data && data.stats && data.stats.away;
  if (!h || !a) return [];
  return BS_STATS.filter(([k]) => h[k] != null && a[k] != null).map(([k, n]) => [n, String(h[k]), String(a[k])]);
};

export const bsLineups = (data, inc) => {
  const lu = data && data.lineup_status === 'confirmed' && data.lineups;
  if (!lu || !lu.home || !lu.away) return null;
  const subs = ((inc && inc.incidents) || []).filter((k) => k.type === 'substitution');
  const side = (t, home) => {
    const ins = new Set(subs.filter((k) => k.is_home === home).map((k) => k.player_in_id));
    const outs = new Set(subs.filter((k) => k.is_home === home).map((k) => k.player_out_id));
    const slim = (p) => [p.jersey_number != null ? String(p.jersey_number) : '', p.name || p.short_name || '', p.position || '',
      outs.has(p.id) ? 1 : ins.has(p.id) ? 2 : 0];
    return { f: t.formation || '', xi: (t.players || []).map(slim), sub: (t.substitutes || []).map(slim) };
  };
  const out = { h: side(lu.home, true), a: side(lu.away, false) };
  return out.h.xi.length && out.a.xi.length ? out : null;
};

// Un match BSD : { t, ev: { id: état } } (liste) ou { t, s, sn, cl, d, sc, ev, st, lu } (fiche)
export const compactBsd = (r, event, inc, stats, lu, now = Date.now()) => {
  const st = bsState(event, now);
  if (r.kind === 'bssb') return { t: now, ev: { [r.id]: st } };
  return { t: now, ...st, ev: bsEvents(inc), st: bsStats(stats), lu: bsLineups(lu, inc) };
};

// ---------- Basket ----------
// Matchs d'un jour d'ESPN (NBA, NCAA) : { t, ev: { n° : { s, sn, cl, d, per, sc, q } } }
export const compactBasket = (data, now = Date.now()) => {
  const ev = {};
  for (const e of (data && data.events) || []) {
    const comp = (e.competitions || [])[0] || {};
    const side = {};
    for (const c of comp.competitors || []) side[c.homeAway] = c;
    const st = e.status || comp.status || {};
    const q = (c) => ((c && c.linescores) || []).map((x) => int(x.value != null ? x.value : x.displayValue));
    ev[String(e.id)] = {
      ...status(st), per: int(st.period),
      sc: side.home && side.away ? [int(side.home.score), int(side.away.score)] : null,
      q: side.home && side.away ? [q(side.home), q(side.away)] : null
    };
  }
  return { t: now, ev };
};

// Un match d'EuroLeague ou d'EuroCup (« Header » du site de l'EuroLeague ; vide tant que le match n'a pas commencé).
// Les points de chaque quart-temps y sont cumulés : on les remet quart par quart.
export const compactEuroleague = (raw, id, now = Date.now()) => {
  let g = null;
  try { g = raw && String(raw).trim() ? JSON.parse(raw) : null; } catch (e) { g = null; }
  const pre = { s: 'pre', sn: 'STATUS_SCHEDULED', cl: null, d: null, per: null, sc: null, q: null };
  if (!g || typeof g !== 'object') return { t: now, ev: { [id]: pre } };
  const h = int(g.ScoreA);
  const a = int(g.ScoreB);
  const per = int(g.Quarter);
  const clock = String(g.RemainingPartialTime || '').trim().replace(/^0(\d:)/, '$1');
  const cum = (side) => [1, 2, 3, 4].map((i) => int(g['ScoreQuarter' + i + side]));
  const ot = (side) => int(g['ScoreExtraTime' + side]);
  const parts = (side, total, upto) => {
    const c = cum(side);
    const out = [];
    let prev = 0;
    for (let i = 0; i < Math.min(upto, 4); i++) {
      const v = c[i] == null ? prev : c[i];
      out.push(Math.max(0, v - prev));
      prev = v;
    }
    if (upto > 4 && total != null) out.push(Math.max(0, total - prev));  // prolongations, toutes ensemble
    return out;
  };
  const played = h != null && a != null && (h > 0 || a > 0);
  const live = g.Live === true || g.Live === 'true';
  let s = 'pre';
  let sn = 'STATUS_SCHEDULED';
  if (live) {
    s = 'in';
    const end = clock === '0:00' || clock === '00:00';
    sn = end && per === 2 ? 'STATUS_HALFTIME' : end ? 'STATUS_END_PERIOD' : 'STATUS_IN_PROGRESS';
  } else if (played && String(g.GameTime || '').trim() !== '') {
    s = 'post';
    sn = 'STATUS_FINAL';
  }
  const upto = s === 'post' ? (ot('A') || ot('B') ? 5 : 4) : s === 'in' ? Math.max(1, per || 1) : 0;
  return {
    t: now,
    ev: { [id]: { s, sn, cl: s === 'in' ? clock || null : null, d: null, per: s === 'in' ? per : s === 'post' ? upto : null,
      sc: s === 'pre' ? null : [h, a], q: upto ? [parts('A', h, upto), parts('B', a, upto)] : null } }
  };
};

const who = (k, i) => {
  const p = (k.participants || [])[i];
  return (p && p.athlete && p.athlete.displayName) || null;
};

// Décisions données seulement par le fil du match (« commentary », grands championnats et coupes d'Europe) : but annulé
// par la VAR (x), penalty accordé (pw), penalty annulé (px), carton rouge annulé (rx). L'équipe est celle qui marquait,
// qui a le penalty, ou dont le joueur était exclu ; null si on ne la reconnaît pas.
const words = (s) => String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase()
  .split(/[^a-z0-9]+/).filter((w) => w.length > 1 && !/^(fc|cf|ac|as|sc|afc|the|and|de|of)$/.test(w));
const sideNamed = (comp, name) => {
  const w = words(name);
  const n = { h: 0, a: 0 };
  for (const c of comp.competitors || []) {
    const t = c.team || {};
    const own = new Set([t.displayName, t.shortDisplayName, t.name, t.nickname, t.location].flatMap(words));
    n[c.homeAway === 'home' ? 'h' : 'a'] = w.filter((x) => own.has(x)).length;
  }
  return n.h > n.a ? 'h' : n.a > n.h ? 'a' : null;
};
const decisions = (data, comp) => {
  const out = [];
  let period = 1;
  const near = (k, e, m) => out.some((x) => x.k === k && x.e === e && Math.abs(min(x.m) - min(m)) <= 4);
  const min = (m) => { const r = /^(\d+)'?(?:\+(\d+))?/.exec(String(m || '')); return r ? +r[1] + (+r[2] || 0) : 0; };
  for (const k of data.commentary || []) {
    const play = k.play || {};
    const type = ((play.type && play.type.type) || '').toLowerCase();
    const text = String(k.text || '');
    if (play.period && play.period.number) period = play.period.number;
    if (period >= 5) break;  // tirs au but
    const at = { m: (k.time && k.time.displayValue) || '', p: period, v: k.time && k.time.value };
    const team = play.team && play.team.displayName ? sideNamed(comp, play.team.displayName) : null;
    const name = who(play, 0);
    const given = /^penalty conceded by .*\(([^()]+)\)/i.exec(text);
    if (/^goal overturned by var/i.test(text)) out.push({ ...at, e: team, k: 'x', n: [name].filter(Boolean) });
    else if (/^var decision: no goal/i.test(text)) { if (!near('x', team, at.m)) out.push({ ...at, e: team, k: 'x', n: [name].filter(Boolean) }); }
    else if (given) {
      const by = sideNamed(comp, given[1]);
      const e = by === 'h' ? 'a' : by === 'a' ? 'h' : null;
      if (!near('pw', e, at.m)) out.push({ ...at, e, k: 'pw', n: [] });
    } else if (/^var decision: penalty /i.test(text)) { if (!near('pw', team, at.m)) out.push({ ...at, e: team, k: 'pw', n: [] }); }
    else if (type === 'var---referee-decision-cancelled' && /^var decision: no penalty/i.test(text)) out.push({ ...at, e: team, k: 'px', n: [] });
    else if (type === 'var---referee-decision-cancelled' && /^var decision: no red card/i.test(text)) out.push({ ...at, e: team, k: 'rx', n: [name].filter(Boolean) });
  }
  return out;
};

// Temps forts : buts (b), penaltys ratés ou arrêtés (pm), cartons jaunes (j), rouges (r), rouges sur deuxième jaune (jr),
// remplacements (c), et les décisions ci-dessus, à leur place dans le match.
const events = (data, sideOf, comp) => {
  const out = [];
  const booked = new Set();
  for (const k of data.keyEvents || []) {
    const type = ((k.type && k.type.type) || '').toLowerCase();
    const text = ((k.type && k.type.text) || '') + ' ' + (k.text || '');
    const side = sideOf[String((k.team && k.team.id) || '')] || null;
    const base = { m: (k.clock && k.clock.displayValue) || '', p: (k.period && k.period.number) || null, e: side, v: k.clock && k.clock.value };
    if (k.shootout || base.p >= 5) {
      // Tirs au but : pas des buts du match (30/12/2026)
    } else if (k.scoringPlay || type.startsWith('goal') || type.includes('penalty---scored') || type.includes('own-goal')) {
      const own = type.includes('own') || /own goal/i.test(text);
      const pen = type.includes('penalty') || /penalty/i.test(k.type && k.type.text || '');
      out.push({ ...base, k: 'b', n: [who(k, 0), own ? null : who(k, 1)].filter(Boolean), x: own ? 'csc' : pen ? 'pen' : '' });
    } else if (/^penalty---(missed|saved)/.test(type)) {
      out.push({ ...base, k: 'pm', n: [who(k, 0)].filter(Boolean), x: type.includes('saved') ? 'arr' : '' });
    } else if (type === 'yellow-card') {
      booked.add(side + '|' + who(k, 0));
      out.push({ ...base, k: 'j', n: [who(k, 0)].filter(Boolean) });
    } else if (type === 'red-card') {
      out.push({ ...base, k: booked.has(side + '|' + who(k, 0)) ? 'jr' : 'r', n: [who(k, 0)].filter(Boolean) });
    } else if (type === 'substitution') {
      out.push({ ...base, k: 'c', n: [who(k, 0), who(k, 1)] });  // [entre, sort]
    }
  }
  // Chaque décision juste après le dernier temps fort qui la précède (l'ordre d'ESPN n'est jamais changé)
  for (const d of decisions(data, comp)) {
    let i = out.length;
    while (i > 0 && ((out[i - 1].p || 1) > d.p || ((out[i - 1].p || 1) === d.p && (out[i - 1].v || 0) > (d.v || 0)))) i--;
    out.splice(i, 0, d);
  }
  return out.map(({ v, ...e }) => e);
};

const stats = (teams) => {
  const val = (t, name) => {
    const s = ((t && t.statistics) || []).find((x) => x.name === name);
    return s ? s.displayValue : null;
  };
  const out = [];
  for (const name of STATS) {
    const h = val(teams.home, name);
    const a = val(teams.away, name);
    if (h != null && a != null) out.push([name, h, a]);
  }
  // Suivi incomplet (petits championnats) : possession et tirs à zéro des deux côtés, rien de fiable à montrer
  const poss = out.find((s) => s[0] === 'possessionPct');
  return poss && parseFloat(poss[1]) > 0 ? out : [];
};

const lineup = (r) => {
  const players = (r.roster || []).map((p) => ({
    j: p.jersey || '', n: (p.athlete && p.athlete.displayName) || '', po: (p.position && p.position.abbreviation) || '',
    xi: !!p.starter, in: !!p.subbedIn, out: !!p.subbedOut, fp: int(p.formationPlace)
  }));
  const xi = players.filter((p) => p.xi).sort((a, b) => (a.fp ?? 99) - (b.fp ?? 99));
  const sub = players.filter((p) => !p.xi);
  const slim = (p) => [p.j, p.n, p.po, p.out ? 1 : p.in ? 2 : 0];
  return { f: r.formation || '', xi: xi.map(slim), sub: sub.map(slim) };
};

// Un match : { t, s, sn, cl, d, sc, ev, st, lu }
export const compactSummary = (data, now = Date.now()) => {
  const comp = (((data && data.header) || {}).competitions || [])[0] || {};
  const side = {};
  const sideOf = {};
  for (const c of comp.competitors || []) {
    side[c.homeAway] = c;
    sideOf[String(c.id || (c.team && c.team.id) || '')] = c.homeAway === 'home' ? 'h' : 'a';
  }
  const teams = {};
  for (const t of ((data && data.boxscore) || {}).teams || []) teams[t.homeAway] = t;
  const lu = {};
  for (const r of (data && data.rosters) || []) {
    if ((r.roster || []).length) lu[r.homeAway === 'home' ? 'h' : 'a'] = lineup(r);
  }
  return {
    t: now,
    ...status(comp.status),
    sc: side.home && side.away ? [int(side.home.score), int(side.away.score)] : null,
    ev: events(data || {}, sideOf, comp),
    st: stats(teams),
    lu: lu.h && lu.a ? lu : null
  };
};

const reply = (body, status, maxAge) => new Response(body, {
  status,
  headers: {
    'Content-Type': 'application/json; charset=utf-8',
    'Cache-Control': maxAge ? `public, max-age=${maxAge}` : 'no-store',
    'X-Robots-Tag': 'noindex',
    'X-Content-Type-Options': 'nosniff'
  }
});

// Réponse TheSportsDB rangée sous le numéro demandé (« bs/…t… » quand c'est le relais de BSD)
const rekey = (out, r) => (r.tid && out.ev && !Array.isArray(out.ev) ? { ...out, ev: { [r.id]: out.ev[r.tid] } } : out);

// Une demande à BSD, gardée dans le cache de Cloudflare (life : durée de garde selon la réponse). Économie de la limite
// gratuite (7 500 demandes par jour, dont environ 200 pour les cotes) : match en cours, 50 s pour l'état et les
// temps forts, 4 min pour les statistiques, 10 min pour les compositions ; match fini, 1 h.
const bsdGet = async (path, key, url, cache, ctx, life) => {
  const ck = new Request(url.origin + '/live/_bsd/' + path, { method: 'GET' });
  if (cache) {
    const hit = await cache.match(ck);
    if (hit) return hit.json();
  }
  const res = await fetch(BSD + path, { headers: { 'User-Agent': UA, Accept: 'application/json', Authorization: 'Token ' + key } });
  if (!res.ok) throw new Error('BSD ' + res.status);
  const data = await res.json();
  if (cache) {
    const put = cache.put(ck, reply(JSON.stringify(data), 200, life(data)));
    if (ctx.waitUntil) ctx.waitUntil(put); else await put;
  }
  return data;
};
const bsdMatch = async (r, ctx, url, cache) => {
  const key = String((ctx.env && ctx.env.PROBALIS_BSD_TOKEN) || '').trim();
  if (!key) return null;
  const get = (path, life) => bsdGet(path, key, url, cache, ctx, life);
  const event = await get(`events/${r.bid}/`, (d) => ({ in: 50, post: 3600 })[bsState(d).s] || 120);
  if (!event || String(event.id) !== r.bid) return null;
  const now = Date.now();
  const st = bsState(event, now);
  if (r.kind === 'bssb') return compactBsd(r, event, null, null, null, now);
  const done = st.s === 'post' ? 3600 : 0;
  const soft = (p) => p.catch(() => null);   // une partie manquante n'empêche pas le reste
  const [inc, stats, lu] = await Promise.all([
    st.s === 'pre' ? null : soft(get(`events/${r.bid}/incidents/`, () => done || 50)),
    st.s === 'pre' ? null : soft(get(`events/${r.bid}/stats/`, () => done || 240)),
    soft(get(`events/${r.bid}/lineups/`, () => done || 600))
  ]);
  return compactBsd(r, event, inc, stats, lu, now);
};

export async function onRequest(ctx) {
  const { request } = ctx;
  if (request.method !== 'GET' && request.method !== 'HEAD') return reply('{}', 405, 0);
  const url = new URL(request.url);
  const r = route(url.pathname);
  if (!r) return reply('{}', 404, 0);
  const cache = typeof caches !== 'undefined' ? caches.default : null;
  const key = new Request(url.origin + url.pathname, { method: 'GET' });
  if (cache) {
    const hit = await cache.match(key);
    if (hit) return hit;
  }
  const keep = async (res) => {
    if (cache) {
      const put = cache.put(key, res.clone());
      if (ctx.waitUntil) ctx.waitUntil(put); else await put;
    }
    return request.method === 'HEAD' ? new Response(null, { status: res.status, headers: res.headers }) : res;
  };
  if (r.slug === 'bs') {
    const out = await bsdMatch(r, ctx, url, cache).catch(() => null);
    if (out) return keep(reply(JSON.stringify(out), 200, ttl(r.kind === 'bsev' ? [out.s] : Object.values(out.ev).map((e) => e.s))));
    r.kind = r.kind === 'bssb' ? 'tssb' : 'tsev';   // BSD muet (clé absente, quota, panne) : score de TheSportsDB
  }
  let data;
  try {
    // TheSportsDB garde ses réponses jusqu'à 4 min dans son cache (vu le 24/12/2026 : 3 min 33 de retard) : la minute
    // en cours dans l'adresse donne le score du moment, au plus une demande par match et par minute (notre cache : 30 s)
    const src = r.slug === 'ts' || r.slug === 'bs' ? r.url + '&m=' + Math.floor(Date.now() / 60e3) : r.url;
    const hdr = { headers: { 'User-Agent': UA, Accept: 'application/json' } };
    let res = await fetch(src, hdr);
    // TheSportsDB refuse parfois l'adresse avec la minute (vu le 25/12/2026 : erreur depuis Cloudflare) : sa copie
    // en cache, au pire quelques minutes de retard, vaut mieux que rien
    if (!res.ok && src !== r.url) res = await fetch(r.url, hdr);
    // Match ou jour inconnu d'ESPN : gardé 10 min aussi, pour ne pas lui renvoyer la même demande à chaque visite
    if (res.status === 404 || res.status === 400) return keep(reply('{}', 404, 600));
    if (!res.ok) return reply(JSON.stringify({ err: res.status }), 502, 0);   // code de la source, pour comprendre
    data = r.kind === 'bke' ? await res.text() : await res.json();  // EuroLeague : réponse vide avant le match
  } catch (e) {
    return reply('{}', 502, 0);
  }
  const out = r.kind === 'tssb' || r.kind === 'tsev' ? rekey(compactTsdb(data, r.tid || r.id, r.kind), r)
    : r.kind === 'sb' ? compactScoreboard(data) : r.kind === 'bks' ? compactBasket(data)
    : r.kind === 'bke' ? compactEuroleague(data, r.id) : compactSummary(data);
  const states = r.kind === 'ev' || r.kind === 'tsev' ? [out.s] : Object.values(out.ev).map((e) => e.s);
  return keep(reply(JSON.stringify(out), 200, ttl(states)));
}
