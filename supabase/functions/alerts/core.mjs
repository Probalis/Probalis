// Alertes des équipes suivies : la partie « calcul », sans base ni réseau. Utilisée par index.ts (fonction
// « alerts » de Supabase, appelée chaque minute par la base) et testée telle quelle avec Node (core.test.mjs, lancé
// aussi par tests/test_alerts.py).
//
// Un match (fichier /lk/data/alerts.json écrit à chaque construction du site, voir build._alerts_data) :
//   { s: adresse de la fiche, e: « championnat ESPN/n° du match », l: championnat Probalis (favorite_leagues),
//     k: coup d'envoi (ISO), h, a: équipes,
//     top: { fr, en } le pari le plus sûr avec sa chance (Premium), pk: [[marché, ligne, sélection, OUI=1/NON=0, { fr, en }], …],
//     lg: { fr, en } nom de la compétition, hl / al: début de l'adresse des logos avec pastille (« /logos/<nom>-n1 »,
//     suivi de « -but.png »…) ou null }
// Le direct : la réponse du relais /live/ev/ de notre site (probalis/site/live.mjs, compactSummary).

export const PRE = [65, 45];   // alerte « dans 1 h » : envoyée entre 65 et 45 minutes avant le coup d'envoi
export const LIVE = [-5, 180]; // direct lu de 5 minutes avant à 3 heures après le coup d'envoi
export const KO_MAX = 10;      // « c'est parti » annoncé jusqu'à la 10e minute (pas plus tard)
export const STALE = 8;        // but ou rouge vu plus de 8 minutes de jeu après coup : noté, sans alerte
export const FT_MAX = 150;     // fin du match annoncée jusqu'à 2 h 30 après le coup d'envoi
export const IDLE = 15;        // aucun match à suivre : la base attend au plus 15 minutes avant de rappeler
export const MORNING = 9 * 60 + 5; // travail du matin dès 9 h 05 UTC (10 h 05 au Cameroun), une fois par jour…
export const MORNING_END = 13 * 60; // …et seulement jusqu'à 13 h UTC (14 h au Cameroun) : jamais « analyses du jour » le soir
// Basket (23/12/2026) : un match dure plus longtemps (arrêts du chrono, prolongations), le direct est lu plus tard
export const BK_LIVE_END = 270;  // direct lu jusqu'à 4 h 30 après l'heure prévue
export const BK_FT_MAX = 240;    // fin du match annoncée jusqu'à 4 h après

const MIN = 60000;
const ko = (m) => Date.parse(m.k);

/** « pre » (avant-match), « live » (match à lire en direct) ou null, à cet instant. */
export function phase(m, now) {
  const d = (now - ko(m)) / MIN;
  if (d >= -PRE[0] && d <= -PRE[1]) return "pre";
  if (d >= LIVE[0] && d <= (m.sp === "b" ? BK_LIVE_END : LIVE[1])) return "live";
  return null;
}

/** Prochain moment utile quand aucun match n'est à suivre : le début d'une fenêtre, et au plus IDLE minutes. */
export function nextCheck(matches, now) {
  let best = now + IDLE * MIN;
  for (const m of matches) {
    const start = ko(m) - PRE[0] * MIN;
    if (start > now && start < best) best = start;
  }
  return best;
}

/** « 45'+2' » → 47, « 67' » → 67, « HT » → null. */
export function minuteOf(txt) {
  const m = /^(\d{1,3})'?(?:\s*\+\s*(\d{1,2}))?/.exec(String(txt ?? "").trim());
  return m ? Number(m[1]) + (Number(m[2]) || 0) : null;
}

/** Le membre suit-il une des deux équipes ? */
export const follows = (fan, m) => {
  const t = fan.favorite_teams || [];
  return t.includes(m.h) || t.includes(m.a);
};

/** Pourquoi ce membre est prévenu de ce match : « bell » (cloche touchée dans la liste), « team » (équipe suivie),
 *  « league » (championnat favori : tous ses matchs), ou null. Une cloche éteinte (« -n° ») passe avant le reste. */
export function wants(fan, m) {
  const id = espnId(m);
  const bells = fan.match_alerts || [];
  if (id && bells.includes("-" + id)) return null;
  if (id && bells.includes(id)) return "bell";
  if (fan.push_teams !== false && follows(fan, m)) return "team";
  if (fan.push_leagues !== false && !!m.l && (fan.favorite_leagues || []).includes(m.l)) return "league";
  return null;
}

/** Moments choisis par le membre (Mon compte, 28/12/2026) : push_moments null = tous. Les penaltys, ratés et buts
 *  annulés vont avec « buts », un carton rouge annulé avec « cartons rouges ». */
export const MOMENT_OF = { pre: "pre", ko: "ko", goal: "goal", pen: "goal", miss: "goal", nogoal: "goal", nopen: "goal",
  red: "red", nored: "red", ht: "ht", ft: "ft" };
export function momentOn(fan, kind) {
  const list = fan.push_moments;
  if (!Array.isArray(list)) return true;
  return list.includes(MOMENT_OF[kind] || kind);
}

/** Voit-il le nom des paris de ce match ? Premium, ou match qu'il a ouvert (analyse gratuite du jour, analyse offerte). */
export function sees(fan, m, now) {
  if (isPremium(fan, now)) return true;
  if ((fan.extra_matches || []).includes(m.s)) return true;
  return fan.free_match === m.s && !!fan.free_day && now - Date.parse(fan.free_day) < 3 * 864e5;
}

export const isPremium = (fan, now) => !!fan.premium_until && Date.parse(fan.premium_until) > now;

/** Liste PostgreSQL pour « favorite_teams=ov.{…} ». */
export const pgArray = (names) => "{" + names.map((n) => '"' + String(n).replace(/\\/g, "\\\\").replace(/"/g, '\\"') + '"').join(",") + "}";

// ---------- Paris ----------

/** La sélection gagne-t-elle avec ce score ? (même règle que core/verdicts.py : _outcome) */
export function wins(key, line, sel, h, a) {
  const d = h - a;
  const t = h + a;
  switch (key) {
    case "1x2": return sel === "1" ? d > 0 : sel === "X" ? d === 0 : d < 0;
    case "dc": return sel === "1X" ? d >= 0 : sel === "12" ? d !== 0 : d <= 0;
    case "ou": return sel === "over" ? t > line : t < line;
    case "btts": return sel === "yes" ? h > 0 && a > 0 : !(h > 0 && a > 0);
    case "tt1": return sel === "over" ? h > line : h < line;
    case "tt2": return sel === "over" ? a > line : a < line;
    default: return null;  // corners, cartons : pas réglés avec le score
  }
}

/** Le pari du match est-il gagné (true) ou perdu (false) quoi qu'il arrive ensuite ? null tant que rien n'est joué. */
export function decided(pk, h, a) {
  const [key, line, sel, yes] = pk;
  const r = wins(key, line, sel, h, a);
  if (r === null) return null;
  // Les buts ne font que s'ajouter : si plus aucun but ne change rien, c'est joué
  const later = [[h + 10, a], [h, a + 10], [h + 10, a + 10]].map(([x, y]) => wins(key, line, sel, x, y));
  return later.every((v) => v === r) ? r === !!yes : null;
}

/** Bilan des paris du match au score final (score à 90 minutes) : { won, n, later } ; corners et cartons à part. */
export function tally(pks, h, a) {
  let won = 0;
  let n = 0;
  let later = 0;
  for (const pk of pks || []) {
    const r = wins(pk[0], pk[1], pk[2], h, a);
    if (r === null) { later++; continue; }
    n++;
    if (r === !!pk[3]) won++;
  }
  return { won, n, later };
}

// ---------- Direct ----------

const FINAL = /^STATUS_(FULL_TIME|FINAL)/;
/** Moments clés en plus des buts et des rouges (temps forts de live.mjs) : penalty raté ou arrêté, penalty accordé, but
 *  annulé, penalty annulé, carton rouge annulé (VAR). */
const MOMENTS = { pm: "miss", pw: "pen", x: "nogoal", px: "nopen", rx: "nored" };

/** Buts du direct avec le camp qui marque. Un but contre son camp est parfois rangé du côté du joueur : on garde la
 *  lecture qui colle au score. Si aucune ne colle (temps forts en retard sur le score), odd = true. */
export function goals(ev, sc) {
  const raw = (ev || []).filter((x) => x.k === "b");
  for (const flip of [false, true]) {
    const sides = raw.map((g) => (flip && g.x === "csc" ? (g.e === "h" ? "a" : g.e === "a" ? "h" : g.e) : g.e));
    const h = sides.filter((s) => s === "h").length;
    const a = sides.filter((s) => s === "a").length;
    if (!sc || (h === sc[0] && a === sc[1])) return { list: raw.map((g, i) => ({ ...g, side: sides[i] })), odd: false };
    if (!raw.some((g) => g.x === "csc")) break;
  }
  return { list: raw.map((g) => ({ ...g, side: g.e })), odd: true };
}

/** Ce qui s'est passé dans un match : liste d'alertes { key, kind, send, … }. `key` est stable d'un passage à
 *  l'autre (marque « déjà vue ») ; `send` dit si l'alerte part encore (pas de vieille nouvelle). */
export function events(m, ph, d, now) {
  if (m.sp === "b") return bkEvents(m, ph, d, now);
  if (ph === "pre") return [{ key: "pre", kind: "pre", send: true }];
  if (ph !== "live" || !d || !d.s || d.s === "pre") return [];
  const out = [];
  const sc = Array.isArray(d.sc) ? d.sc : null;
  const ev = Array.isArray(d.ev) ? d.ev : [];
  const fin = d.s === "post" && FINAL.test(d.sn || "");
  if (d.s === "post" && !fin) return [];  // reporté, arrêté, annulé : rien à annoncer
  const mins = ev.map((x) => minuteOf(x.m)).filter((x) => x != null);
  const clock = d.s === "in" ? minuteOf(d.cl) : Math.max(90, ...mins);
  const fresh = (min) => clock == null || min == null || clock - min <= STALE;

  out.push({ key: "ko", kind: "ko", send: d.s === "in" && clock != null && clock <= KO_MAX, score: sc || [0, 0] });

  // Tirs au but (5e période) : pas des buts du match (ni alerte « But », ni score)
  const evm = ev.filter((x) => !(x.k === "b" && (x.p ?? 1) >= 5));
  const g = goals(evm, sc);
  let gi = 0;
  let h = 0;
  let a = 0;
  // 30/12/2026 : le score d'une alerte est celui des buts comptés un par un dans le fil (avant, quand le fil et le score
  // officiel ne collaient pas, on prenait le score officiel, parfois en retard : « Égalisation » à 0-0). Le score
  // officiel ne sert que s'il a de l'avance (but pas encore dans le fil) : max(compté, officiel), côté par côté.
  const nGoals = g.list.length;
  const nX = evm.filter((x) => x.k === "x").length;
  // But annulé par la VAR resté dans le fil : on le retire du compte au moment de l'annulation
  const keptX = !!sc && nX > 0 && nGoals - nX === sc[0] + sc[1];
  const lastGoal = evm.reduce((i, x, j) => (x.k === "b" ? j : i), -1);
  const shown = () => (g.odd && sc ? [Math.max(h, sc[0]), Math.max(a, sc[1])] : [h, a]);
  const seen = new Map();
  const uid = (base) => {
    const n = (seen.get(base) || 0) + 1;
    seen.set(base, n);
    return `${base}:${n}`;
  };
  evm.forEach((x, j) => {
    if (x.k === "b") {
      const s = g.list[gi++].side;
      let before = [h, a];
      if (s === "h") h++;
      else if (s === "a") a++;
      let after = [h, a];
      // Dernier but du fil alors que le score officiel en compte plus (un but plus ancien manque encore au fil)
      if (j === lastGoal && g.odd && sc && s && sc[0] >= h && sc[1] >= a && (sc[0] > h || sc[1] > a)) {
        after = [sc[0], sc[1]];
        before = [sc[0] - (s === "h" ? 1 : 0), sc[1] - (s === "a" ? 1 : 0)];
      }
      out.push({
        key: uid(`g:${x.p ?? ""}:${minuteOf(x.m) ?? ""}:${x.e ?? ""}`), kind: "goal", send: fresh(minuteOf(x.m)) && (!!s),
        min: x.m, who: (x.n || [])[0] || null, x: x.x || "", side: s,
        before, score: after, p: x.p ?? null,
      });
    } else if (x.k === "r" || x.k === "jr") {
      out.push({
        key: uid(`r:${x.p ?? ""}:${minuteOf(x.m) ?? ""}:${x.e ?? ""}`), kind: "red", send: fresh(minuteOf(x.m)) && (x.e === "h" || x.e === "a"),
        min: x.m, who: (x.n || [])[0] || null, side: x.e, score: shown(), second: x.k === "jr",
      });
    } else if (MOMENTS[x.k]) {
      if (x.k === "x" && keptX) {
        if (x.e === "h" && h > 0) h--;
        else if (x.e === "a" && a > 0) a--;
      }
      const now2 = shown();
      const before = [now2[0] + (x.e === "h" ? 1 : 0), now2[1] + (x.e === "a" ? 1 : 0)];  // but annulé : le score qu'il avait donné
      out.push({
        key: uid(`${x.k}:${x.p ?? ""}:${minuteOf(x.m) ?? ""}:${x.e ?? ""}`), kind: MOMENTS[x.k], send: fresh(minuteOf(x.m)),
        min: x.m, who: (x.n || [])[0] || null, x: x.x || "", side: x.e, before, score: now2,
      });
    }
  });
  // Penalty accordé puis déjà tiré ou annulé dans le même passage : seule la suite est annoncée
  out.forEach((e, i) => {
    if (e.kind === "pen" && out.slice(i + 1).some((n) => n.side === e.side && minuteOf(n.min) - minuteOf(e.min) <= 6 &&
      ((n.kind === "goal" && n.x === "pen") || n.kind === "miss" || n.kind === "nopen"))) e.send = false;
  });

  // Mi-temps (pas celle de la prolongation) : tant que le match est à la pause, l'alerte part (une seule fois)
  if (d.s === "in" && d.sn === "STATUS_HALFTIME") {
    out.push({ key: "ht", kind: "ht", send: true, score: sc || [h, a] });
  }

  if (fin && sc) {
    const extra = /AET|EXTRA|PEN|SHOOTOUT/.test(d.sn || "");
    // Les paris se règlent sur le score à 90 minutes : après prolongation, on le refait avec les buts des deux mi-temps
    let s90 = sc;
    if (extra) {
      if (g.odd) s90 = null;
      else {
        const reg = g.list.filter((x) => (x.p ?? 1) <= 2);
        s90 = [reg.filter((x) => x.side === "h").length, reg.filter((x) => x.side === "a").length];
      }
    }
    out.push({
      key: "ft", kind: "ft", send: (now - ko(m)) / MIN <= FT_MAX, score: sc, s90,
      aet: extra && !/PEN|SHOOTOUT/.test(d.sn || ""), pen: /PEN|SHOOTOUT/.test(d.sn || ""),
    });
  }
  return out;
}

// ---------- Basket (23/12/2026) ----------
// Pas de but ni de carton : début du match, mi-temps (où en sont les paris), fin du match (bilan des paris). Le direct
// vient du relais /live/bk/ du site : { s, sn, cl, per, sc, q } (q : points de chaque quart-temps, mi-temps en NCAA).
const bkReg = (m) => (m.l === "NCAA" ? 2 : 4);

/** Adresse du direct d'un match sous /live/ (sans « .json »), ou null. Basket : NBA et NCAA, un fichier par jour. */
export function livePath(m) {
  const e = String(m.e || "");
  if (m.sp === "b") {
    const [lg, id] = e.split("/");
    if (!/^\d{5,12}$/.test(id || "")) return null;
    if (lg === "nba" || lg === "ncaa") return /^\d{8}$/.test(String(m.bd || "")) ? `bk/${lg}/${m.bd}` : null;
    return lg === "eul" || lg === "euc" ? `bk/${lg}/${id}` : null;
  }
  return /^[a-z0-9._]{3,24}\/\d{5,12}$/.test(e) ? `ev/${e}` : null;
}

/** Le direct de ce match dans la réponse du relais (basket : le match dans la liste du jour). */
export function liveOf(m, data) {
  if (!data || m.sp !== "b") return data || null;
  return (data.ev && data.ev[espnId(m)]) || null;
}

/** Points de la 1re mi-temps [domicile, extérieur] d'après les quart-temps du direct, ou null. */
export function bkHalf(m, d) {
  const k = bkReg(m) / 2;
  const q = d && Array.isArray(d.q) ? d.q : null;
  if (!q || !Array.isArray(q[0]) || !Array.isArray(q[1]) || q[0].length < k || q[1].length < k) return null;
  const sum = (a) => a.slice(0, k).reduce((x, y) => x + (Number(y) || 0), 0);
  return [sum(q[0]), sum(q[1])];
}

/** Un pari du basket au score final (h1 : 1re mi-temps) : true, false, « void » (ligne exacte, remboursé), null (pas
 *  connu). Mêmes règles que probalis/basket/markets.settle (prolongations comprises, sauf pour la 1re mi-temps). */
export function bkWins(key, line, sel, h, a, h1) {
  const over = (t) => (t === line ? "void" : (t > line) === (sel === "over"));
  switch (key) {
    case "bk_ml": return h === a ? null : (h > a) === (sel === "1");
    case "bk_hc": {
      const v = h - a + line;
      return v === 0 ? "void" : (v > 0) === (sel === "1");
    }
    case "bk_ou": return over(h + a);
    case "bk_tt1": return over(h);
    case "bk_tt2": return over(a);
    case "bk_ou_1h": return h1 ? over(h1[0] + h1[1]) : null;
    default: return null;
  }
}

/** Pendant le match : un pari de points déjà joué (les points ne font que s'ajouter : ligne dépassée, « plus » gagné et
 *  « moins » perdu), ou celui de la 1re mi-temps une fois à la pause (h1). null s'il est encore en jeu. */
export function bkDecided(pk, h, a, h1) {
  const [key, line, sel] = pk;
  if (key === "bk_ou_1h") {
    const r = h1 ? bkWins(key, line, sel, 0, 0, h1) : null;
    return r === "void" ? null : r;
  }
  const t = key === "bk_ou" ? h + a : key === "bk_tt1" ? h : key === "bk_tt2" ? a : null;
  return t == null || !(t > line) ? null : sel === "over";
}

/** Bilan des paris du match au score final : { won, n, voids } (remboursés à part). */
export function bkTally(pks, h, a, h1) {
  let won = 0;
  let n = 0;
  let voids = 0;
  for (const pk of pks || []) {
    const r = bkWins(pk[0], pk[1], pk[2], h, a, h1);
    if (r === "void") voids++;
    else if (r !== null) { n++; if (r) won++; }
  }
  return { won, n, voids };
}

export function bkEvents(m, ph, d, now) {
  if (ph === "pre") return [{ key: "pre", kind: "pre", send: true }];
  if (ph !== "live" || !d || !d.s || d.s === "pre") return [];
  const sc = Array.isArray(d.sc) && d.sc[0] != null && d.sc[1] != null ? d.sc : null;
  const fin = d.s === "post" && FINAL.test(d.sn || "");
  if (d.s === "post" && !fin) return [];  // reporté, annulé : rien à annoncer
  const out = [{ key: "ko", kind: "ko", send: d.s === "in" && (d.per || 1) === 1 && d.sn !== "STATUS_END_PERIOD", score: sc || [0, 0] }];
  if (d.s === "in" && d.sn === "STATUS_HALFTIME" && sc) out.push({ key: "ht", kind: "ht", send: true, score: sc, h1: sc });
  if (fin && sc) {
    out.push({ key: "ft", kind: "ft", send: (now - ko(m)) / MIN <= BK_FT_MAX, score: sc, s90: sc, h1: bkHalf(m, d),
      aet: (d.per || 0) > bkReg(m), pen: false });
  }
  return out;
}

// ---------- Messages ----------
// Modèles validés par le porteur du projet le 05/12/2026 : titre court en mots (pas d'emojis), le score dans le texte,
// le logo du club avec une pastille de couleur à droite (horloge, sifflet, ballon, carton, pause, drapeau : voir
// probalis/site/notif_icons.py), une petite icône blanche par type dans la barre d'état d'Android, une seule
// notification par match qui se met à jour (tag), et un bouton « Couper ce match » (Android et ordinateur).

/** Type d'alerte -> [nom de l'image (pastille), petite icône de la barre d'état]. */
export const LOOK = {
  pre: ["avant", "horloge"], ko: ["envoi", "sifflet"], goal: ["but", "ballon"],
  red: ["rouge", "carton"], ht: ["mitemps", "pause"], ft: ["fin", "drapeau"],
  pen: ["penalty", "ballon"], miss: ["annule", "croix"], nogoal: ["annule", "croix"], nopen: ["annule", "croix"], nored: ["annule", "croix"],
};
const ONSIDE = new Set(["goal", "red", "pen", "miss", "nogoal", "nopen", "nored"]);  // alertes au nom d'une équipe
const LIVE_TTL = 15 * 60;  // but, rouge, mi-temps, coup d'envoi : pas livrés plus de 15 minutes après coup
const FT_TTL = 6 * 3600;
const PRE_TTL = 3600;

const line = (m, s) => `${m.h} ${s ? s[0] : "?"}-${s ? s[1] : "?"} ${m.a}`;
const plural = (n, w) => `${n} ${w}${n > 1 ? "s" : ""}`;

/** Numéro ESPN du match (« eng.1/740000 » -> « 740000 »), ou null. */
export const espnId = (m) => {
  const id = String(m.e || "").split("/")[1] || "";
  return /^\d{5,12}$/.test(id) ? id : null;
};

/** Image à droite : le logo de l'équipe (h ou a) avec la pastille du type, sinon le rond de couleur du type. */
export function iconOf(m, side, kind) {
  const base = side === "a" ? m.al : m.hl;
  const name = LOOK[kind][0];
  return typeof base === "string" && /^\/logos\/[a-z0-9]{6,20}-n\d{0,2}$/.test(base) ? `${base}-${name}.png` : `/icons/notif-${name}.png`;
}

/** Paris du match tout juste joués par ce but (Premium) : [« libellé », gagné ?]. */
export function newlyDecided(m, e) {
  if (e.kind !== "goal" || !e.before || !e.score) return [];
  const out = [];
  for (const pk of m.pk || []) {
    const was = decided(pk, e.before[0], e.before[1]);
    const now = decided(pk, e.score[0], e.score[1]);
    if (was === null && now !== null) out.push([pk[4] || {}, now]);
  }
  return out;
}

/** Le pari en clair, sans question : « Plus de 2,5 buts ? OUI » -> « Plus de 2,5 buts », « … ? NON » -> « Moins de 2,5
 *  buts » ; « Arsenal marque ? NON » -> « Arsenal ne marque pas » ; sinon « Les deux équipes marquent (non) ».
 *  Phrases des paris : build.verdict_question (textes vd_q_*). */
export function pickName(lbl, l) {
  const r = /^(.*?)\s*\?\s*(OUI|YES|NON|NO)$/.exec(String((lbl || {})[l === "en" ? "en" : "fr"] || ""));
  if (!r) return String((lbl || {})[l === "en" ? "en" : "fr"] || "");
  const [, q, a] = r;
  if (a === "OUI" || a === "YES") return q;
  if (/^Plus de [\d,]+ /.test(q)) return q.replace("Plus", "Moins");
  if (/^Over [\d.]+ /.test(q)) return q.replace("Over", "Under");
  if (a === "NON" && / (gagne|marque)$/.test(q)) return q.replace(/ (gagne|marque)$/, " ne $1 pas");
  if (a === "NO" && !/^Both /.test(q) && / to (win|score)$/.test(q)) return q.replace(/ to (win|score)$/, " not to $1");
  return `${q} (${a.toLowerCase()})`;
}

/** Titre d'une alerte de paris : « Pari validé », « 2 paris validés », « Pari perdu », ou « Paris du match » (mélange). */
function picksTitle(done, fr) {
  const won = done.filter((x) => x[1]).length;
  const n = done.length;
  if (won && won < n) return fr ? "Paris du match" : "Match picks";
  if (won) return n > 1 ? (fr ? `${n} paris validés` : `${n} picks won`) : fr ? "Pari validé" : "Pick won";
  return n > 1 ? (fr ? `${n} paris perdus` : `${n} picks lost`) : fr ? "Pari perdu" : "Pick lost";
}

/** Où en sont les paris du match à ce score : { won, lost, open } (corners et cartons : encore en jeu). */
export function standing(pks, h, a) {
  let won = 0;
  let lost = 0;
  let open = 0;
  for (const pk of pks || []) {
    const r = decided(pk, h, a);
    if (r === true) won++;
    else if (r === false) lost++;
    else open++;
  }
  return { won, lost, open };
}

/** La notification d'une alerte, dans la langue du téléphone. prem : le membre voit les paris de ce match (sees).
 *  mine : l'équipe qu'il suit (« h » ou « a » ; « h » s'il suit les deux). bell : il a touché la cloche de ce match, sans
 *  doute parce qu'il a joué dessus : un pari réglé passe dans le titre (« Pari validé »). Champs : title, body, url, tag, icon, badge, actions, mute (lus par
 *  le service worker du site), ttl et urgency (pour le service de notifications, pas envoyés au téléphone). */
export function message(m, e, l, prem, mine = "h", bell = false) {
  const fr = l !== "en";
  const L = fr ? "fr" : "en";
  const page = `/${L}/match/${m.s}.html`;
  const live = ONSIDE.has(e.kind) || e.kind === "ko" || e.kind === "ht";
  const id = espnId(m);
  const side = ONSIDE.has(e.kind) && e.side ? (e.side === "a" ? "a" : "h") : (mine === "a" ? "a" : "h");
  const out = {
    url: page + (live ? "#p-match" : ""), tag: `m-${id || m.s}`.slice(0, 32),
    icon: iconOf(m, side, e.kind), badge: `/icons/badge-${LOOK[e.kind][1]}.png`,
    ttl: e.kind === "ft" ? FT_TTL : e.kind === "pre" ? PRE_TTL : LIVE_TTL,
    urgency: live ? "high" : "normal",
  };
  if (id && e.kind !== "ft") {
    out.actions = [{ action: "mute", title: fr ? "Couper ce match" : "Mute this match" }];
    out.mute = id;
  }
  const team = side === "a" ? m.a : m.h;
  const lines = [];

  const bk = m.sp === "b";
  if (e.kind === "pre") {
    const lg = m.lg && typeof m.lg === "object" ? m.lg[L] : m.lg;
    const top = prem && m.top ? m.top[L] : null;
    out.title = bk ? (fr ? "Début du match dans 1 h" : "Tip-off in 1 hour") : fr ? "Coup d'envoi dans 1 h" : "Kick-off in 1 hour";
    lines.push(`${m.h} – ${m.a}` + (lg ? ` · ${lg}` : ""));
    lines.push(top ? (fr ? `Le plus sûr : ${top}` : `Safest pick: ${top}`)
      : (fr ? "L'analyse du match est prête." : "The match analysis is ready."));
  } else if (e.kind === "ko") {
    out.title = fr ? "C'est parti" : bk ? "Tip-off" : "Kick-off";
    lines.push(line(m, e.score || [0, 0]));
  } else if (e.kind === "goal") {
    // Égalisation : l'équipe qui marque était menée d'un but et le score est à égalité (jamais à 0-0)
    const b4 = e.before;
    const level = !!(e.score && b4 && e.score[0] === e.score[1] && e.score[0] > 0 &&
      (e.side === "h" ? b4[0] === b4[1] - 1 : e.side === "a" ? b4[1] === b4[0] - 1 : false));
    out.title = level ? (fr ? `Égalisation pour ${team}` : `Equaliser for ${team}`) : (fr ? `But pour ${team}` : `Goal for ${team}`);
    const how = e.x === "pen" ? (fr ? " (penalty)" : " (pen.)") : e.x === "csc" ? (fr ? " (contre son camp)" : " (own goal)") : "";
    const who = [e.who, e.min].filter(Boolean).join(" ") + how;
    lines.push(line(m, e.score) + (who.trim() ? ` · ${who.trim()}` : ""));
    const done = newlyDecided(m, e).filter(([lbl]) => lbl[L]);
    if (prem && bell && done.length) {
      out.title = picksTitle(done, fr);
      if (done.every((x) => x[1])) {
        out.icon = "/icons/notif-ok.png";
        out.badge = "/icons/badge-coche.png";
      }
      const mixed = out.title === "Paris du match" || out.title === "Match picks";
      lines.unshift(...done.map(([lbl, won]) => pickName(lbl, L) +
        (mixed ? (fr ? ` : ${won ? "validé" : "perdu"}` : `: ${won ? "won" : "lost"}`) : "")));
    } else if (prem) {
      for (const [lbl, won] of done) {
        lines.push(fr ? `« ${lbl[L]} » : ${won ? "déjà validé" : "déjà perdu"}` : `“${lbl[L]}”: ${won ? "already won" : "already lost"}`);
      }
    } else if (bell && done.length) {
      // Sans les paris (compte gratuit, match pas ouvert) : combien, jamais lesquels
      const won = done.filter((x) => x[1]).length;
      const parts = [won && (fr ? plural(won, "validé") : `${won} won`), done.length - won && (fr ? plural(done.length - won, "perdu") : `${done.length - won} lost`)];
      lines.push((fr ? "Paris du match : " : "Match picks: ") + parts.filter(Boolean).join(", "));
    }
  } else if (e.kind === "red") {
    out.title = fr ? `Carton rouge pour ${team}` : `Red card for ${team}`;
    const who = [e.who, e.min].filter(Boolean).join(" ") + (e.second ? (fr ? " (deuxième jaune)" : " (second yellow)") : "");
    lines.push(line(m, e.score) + (who.trim() ? ` · ${who.trim()}` : ""));
  } else if (e.kind === "pen" || e.kind === "miss" || e.kind === "nogoal" || e.kind === "nopen" || e.kind === "nored") {
    const t = e.side ? team : null;  // équipe pas reconnue dans le fil du match : titre sans nom
    out.title = {
      pen: t ? (fr ? `Penalty pour ${t}` : `Penalty for ${t}`) : "Penalty",
      miss: t ? (fr ? `Penalty raté par ${t}` : `${t} miss a penalty`) : fr ? "Penalty raté" : "Penalty missed",
      nogoal: t ? (fr ? `But annulé pour ${t}` : `Goal disallowed for ${t}`) : fr ? "But annulé" : "Goal disallowed",
      nopen: t ? (fr ? `Penalty annulé pour ${t}` : `Penalty overturned for ${t}`) : fr ? "Penalty annulé" : "Penalty overturned",
      nored: fr ? "Carton rouge annulé" : "Red card overturned",
    }[e.kind];
    const how = e.kind === "pen" ? "" : e.kind !== "miss" ? " (VAR)" : e.x === "arr" ? (fr ? " (arrêté par le gardien)" : " (saved)") : "";
    const who = [e.who, e.min].filter(Boolean).join(" ") + how;
    lines.push(line(m, e.score) + (who.trim() ? ` · ${who.trim()}` : ""));
    // But annulé : un pari annoncé « validé » par ce but ne l'est plus
    if (e.kind === "nogoal" && prem && e.side && e.score) {
      for (const pk of m.pk || []) {
        const q = pickName(pk[4], L);
        if (q && decided(pk, e.before[0], e.before[1]) !== null && decided(pk, e.score[0], e.score[1]) === null) {
          lines.push(fr ? `« ${q} » : toujours en jeu` : `“${q}”: still open`);
        }
      }
    }
  } else if (e.kind === "ht" && bk) {
    out.title = fr ? "Mi-temps" : "Half-time";
    lines.push(line(m, e.score));
    if (prem && e.score && (m.pk || []).length) {
      let won = 0;
      let lost = 0;
      for (const pk of m.pk) {
        const r = bkDecided(pk, e.score[0], e.score[1], e.h1);
        if (r === true) won++;
        else if (r === false) lost++;
      }
      const open = m.pk.length - won - lost;
      const parts = fr
        ? [won && plural(won, "déjà validé"), lost && plural(lost, "déjà perdu"), open && `${open} encore en jeu`]
        : [won && `${won} already won`, lost && `${lost} already lost`, open && `${open} still open`];
      lines.push((fr ? "Paris du match : " : "Match picks: ") + parts.filter(Boolean).join(", "));
    }
  } else if (e.kind === "ht") {
    out.title = fr ? "Mi-temps" : "Half-time";
    lines.push(line(m, e.score));
    if (prem && e.score && (m.pk || []).length) {
      const s = standing(m.pk, e.score[0], e.score[1]);
      const parts = fr
        ? [s.won && plural(s.won, "déjà validé"), s.lost && plural(s.lost, "déjà perdu"), s.open && `${s.open} encore en jeu`]
        : [s.won && `${s.won} already won`, s.lost && `${s.lost} already lost`, s.open && `${s.open} still open`];
      lines.push((fr ? "Paris du match : " : "Match picks: ") + parts.filter(Boolean).join(", "));
    }
  } else if (bk) {
    out.title = fr ? "Fin du match" : "Full time";
    lines.push(line(m, e.score) + (e.aet ? (fr ? " (après prolongation)" : " (after overtime)") : ""));
    if (prem && e.score && (m.pk || []).length) {
      const t = bkTally(m.pk, e.score[0], e.score[1], e.h1);
      if (t.n) {
        let s = fr ? `Paris du match : ${t.won} gagné${t.won > 1 ? "s" : ""} sur ${t.n}` : `Match picks: ${t.won} won out of ${t.n}`;
        if (t.voids) s += fr ? ` · ${plural(t.voids, "remboursé")}` : ` · ${t.voids} void`;
        lines.push(s);
      }
      if (bell) {
        for (const pk of m.pk) {
          const r = bkWins(pk[0], pk[1], pk[2], e.score[0], e.score[1], e.h1);
          const q = pickName(pk[4], L);
          if (r === null || !q) continue;
          lines.push(fr ? `${q} : ${r === "void" ? "remboursé" : r ? "validé" : "perdu"}` : `${q}: ${r === "void" ? "void" : r ? "won" : "lost"}`);
        }
      }
    }
  } else {
    out.title = fr ? "Fin du match" : "Full time";
    const after = e.aet ? (fr ? " (après prolongation)" : " (after extra time)") : e.pen ? (fr ? " (tirs au but)" : " (penalties)") : "";
    lines.push(line(m, e.score) + after);
    if (prem && e.s90 && (m.pk || []).length) {
      const t = tally(m.pk, e.s90[0], e.s90[1]);
      if (t.n) {
        let s = fr ? `Paris du match : ${t.won} gagné${t.won > 1 ? "s" : ""} sur ${t.n}` : `Match picks: ${t.won} won out of ${t.n}`;
        if (t.later) s += fr ? " · corners et cartons réglés plus tard" : " · corners and cards settled later";
        lines.push(s);
        if (bell) {
          for (const pk of m.pk) {
            const r = wins(pk[0], pk[1], pk[2], e.s90[0], e.s90[1]);
            const q = pickName(pk[4], L);
            if (r === null || !q) continue;
            const won = r === !!pk[3];
            lines.push(fr ? `${q} : ${won ? "validé" : "perdu"}` : `${q}: ${won ? "won" : "lost"}`);
          }
        }
      }
    }
  }
  out.body = lines.join("\n");
  return out;
}

// ---------- Carnet « Mes paris » : coupons réglés par le serveur ----------
// Avant le 22/12/2026, un coupon du carnet ne se réglait que quand son membre ouvrait « Mon carnet », avec les scores
// des 21 derniers jours (data/results.json) : un coupon jamais rouvert à temps restait « en attente » pour toujours.
// La fonction les règle aussi elle-même (index.ts, settleBook), avec exactement les mêmes règles que l'appli : le bloc
// ci-dessous est une copie du bloc <book-calc> de probalis/site/static/app.js (tests/test_carnet.py vérifie qu'ils
// restent identiques).
export const BOOK_EVERY = 30; // minutes entre deux règlements du carnet
export const BOOK_DAYS = 60;  // coupons enregistrés depuis 60 jours au plus (au-delà, plus aucun de leurs scores n'est publié)

// <book-calc> (testé contre picks.settle et picks.coupon_result : tests/test_carnet.py)
// Basket (23/12/2026, comme basket/markets.settle) : b = [points domicile, points extérieur, 1re mi-temps domicile,
// 1re mi-temps extérieur], prolongations comprises sauf pour la 1re mi-temps ; ligne exacte : remboursé
var bkState = function (l, b) {
  if (!b) return null;
  var hs = b[0], as = b[1], line = l.line == null ? null : +l.line, t, v, ok;
  switch (l.key) {
    case 'bk_ml': ok = (hs > as) === (l.sel === '1'); break;
    case 'bk_hc': v = hs - as + line; if (v === 0) return 'void'; ok = (v > 0) === (l.sel === '1'); break;
    case 'bk_ou': t = hs + as; if (t === line) return 'void'; ok = (t > line) === (l.sel === 'over'); break;
    case 'bk_tt1': case 'bk_tt2':
      t = l.key === 'bk_tt1' ? hs : as;
      if (t === line) return 'void';
      ok = (t > line) === (l.sel === 'over');
      break;
    case 'bk_ou_1h':
      if (b[2] == null || b[3] == null) return 'void';  // score de la pause inconnu : remboursé (comme l'historique)
      t = b[2] + b[3];
      if (t === line) return 'void';
      ok = (t > line) === (l.sel === 'over');
      break;
    default: return null;
  }
  return ok ? 'won' : 'lost';
};
// Un pari : won, lost, void ; nv si les corners ou cartons ne seront jamais connus ; null si rien n'est (encore) connu
// (corners et cartons : environ 2 h après le match)
var legState = function (l, R) {
  if (!R) return null;
  if (R.v[l.mid]) return 'void';
  if (String(l.key || '').indexOf('bk_') === 0) return bkState(l, R.b && R.b[l.mid]);
  var m = R.m[l.mid];
  if (!m) return null;
  var hg = m[0], ag = m[1], tot = hg + ag, line = l.line == null ? null : +l.line, ok, g;
  switch (l.key) {
    case '1x2': ok = l.sel === '1' ? hg > ag : l.sel === 'X' ? hg === ag : ag > hg; break;
    case 'dc': ok = l.sel === '1X' ? hg >= ag : l.sel === 'X2' ? ag >= hg : hg !== ag; break;
    case 'dnb': if (hg === ag) return 'void'; ok = l.sel === '1' ? hg > ag : ag > hg; break;
    case 'ou': if (tot === line) return 'void'; ok = l.sel === 'over' ? tot > line : tot < line; break;
    case 'btts': ok = (hg > 0 && ag > 0) === (l.sel === 'yes'); break;
    case 'tt1': case 'tt2':
      g = l.key === 'tt1' ? hg : ag;
      if (g === line) return 'void';
      ok = l.sel === 'over' ? g > line : g < line;
      break;
    case 'co': case 'ca':
      var a = l.key === 'co' ? m[2] : m[4], b = l.key === 'co' ? m[3] : m[5];
      if (a == null || b == null) return R.n[l.mid] ? 'nv' : null;
      ok = (a + b > line) === (l.sel === 'over');
      break;
    default: return null;
  }
  return ok ? 'won' : 'lost';
};
// Un coupon est perdu dès qu'un pari perd, gagné quand tous sont gagnés ou remboursés (picks.coupon_result)
var couponState = function (states) {
  if (states.indexOf('lost') >= 0) return 'lost';
  if (states.some(function (s) { return s !== 'won' && s !== 'void'; })) return null;
  return states.every(function (s) { return s === 'void'; }) ? 'void' : 'won';
};
// </book-calc>
export { legState, couponState };

/** Scores publiés par le site (data/results.json) → la forme lue par legState (comme Book.results dans app.js). */
export function bookResults(d) {
  const o = { m: (d && d.m) || {}, b: (d && d.b) || {}, v: {}, n: {} };
  for (const id of (d && d.v) || []) o.v[id] = 1;
  for (const id of (d && d.n) || []) o.n[id] = 1;
  return o;
}

/** Coupons du carnet en attente → ceux qu'on peut régler, rangés par résultat : { won: [n°…], lost: [n°…], void: [n°…] }.
 *  Un coupon dont un pari n'est pas encore connu (ou ne le sera jamais : corners et cartons « non vérifiables ») reste en
 *  attente, comme dans l'appli : le membre le règle alors à la main. */
export function settleSlips(slips, R) {
  const out = { won: [], lost: [], void: [] };
  for (const s of slips || []) {
    if (!s || s.res || !Array.isArray(s.legs) || !s.legs.length) continue;
    const st = couponState(s.legs.map((l) => legState(l || {}, R)));
    if (st) out[st].push(s.id);
  }
  return out;
}

// ---------- Le matin (22/12/2026) ----------
/** Jour (« AAAA-MM-JJ », heure universelle) dont le travail du matin est dû, ou null en dehors de 9 h 05 – 13 h UTC
 *  (10 h 05 – 14 h au Cameroun). La fonction ne le lance qu'une fois par jour (marque « al:morning:<jour> » dans
 *  app_secrets). Si elle n'a pas tourné dans cette plage (panne), le travail attend le lendemain matin. */
export function morningDay(now) {
  const d = new Date(now);
  const m = d.getUTCHours() * 60 + d.getUTCMinutes();
  return m >= MORNING && m < MORNING_END ? d.toISOString().slice(0, 10) : null;
}

/** Textes de la notification du jour lus dans /data/today.json : seulement ceux du bon jour (sinon null : on
 *  n'annonce pas des analyses d'hier). */
export function todayTexts(file, day) {
  if (!file || file.day !== day || !file.fr || !file.en) return null;
  return { fr: file.fr, en: file.en };
}
