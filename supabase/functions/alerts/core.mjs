// Alertes des équipes suivies : la partie « calcul », sans base ni réseau. Utilisée par index.ts (fonction
// « alerts » de Supabase, appelée chaque minute par la base) et testée telle quelle avec Node (core.test.mjs, lancé
// aussi par tests/test_alerts.py).
//
// Un match (fichier /lk/data/alerts.json écrit à chaque construction du site, voir build._alerts_data) :
//   { s: adresse de la fiche, e: « championnat ESPN/n° du match », k: coup d'envoi (ISO), h, a: équipes,
//     top: { fr, en } le pari le plus sûr avec sa chance (Premium), pk: [[marché, ligne, sélection, OUI=1/NON=0, { fr, en }], …] }
// Le direct : la réponse du relais /live/ev/ de notre site (probalis/site/live.mjs, compactSummary).

export const PRE = [65, 45];   // alerte « dans 1 h » : envoyée entre 65 et 45 minutes avant le coup d'envoi
export const LIVE = [-5, 180]; // direct lu de 5 minutes avant à 3 heures après le coup d'envoi
export const KO_MAX = 10;      // « c'est parti » annoncé jusqu'à la 10e minute (pas plus tard)
export const STALE = 8;        // but ou rouge vu plus de 8 minutes de jeu après coup : noté, sans alerte
export const FT_MAX = 150;     // fin du match annoncée jusqu'à 2 h 30 après le coup d'envoi
export const IDLE = 15;        // aucun match à suivre : la base attend au plus 15 minutes avant de rappeler

const MIN = 60000;
const ko = (m) => Date.parse(m.k);

/** « pre » (avant-match), « live » (match à lire en direct) ou null, à cet instant. */
export function phase(m, now) {
  const d = (now - ko(m)) / MIN;
  if (d >= -PRE[0] && d <= -PRE[1]) return "pre";
  if (d >= LIVE[0] && d <= LIVE[1]) return "live";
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

  out.push({ key: "ko", kind: "ko", send: d.s === "in" && clock != null && clock <= KO_MAX });

  const g = goals(ev, sc);
  let gi = 0;
  let h = 0;
  let a = 0;
  const seen = new Map();
  const uid = (base) => {
    const n = (seen.get(base) || 0) + 1;
    seen.set(base, n);
    return `${base}:${n}`;
  };
  for (const x of ev) {
    if (x.k === "b") {
      const s = g.list[gi++].side;
      const before = [h, a];
      if (s === "h") h++;
      else if (s === "a") a++;
      out.push({
        key: uid(`g:${x.p ?? ""}:${minuteOf(x.m) ?? ""}:${x.e ?? ""}`), kind: "goal", send: fresh(minuteOf(x.m)) && (!!s),
        min: x.m, who: (x.n || [])[0] || null, x: x.x || "", side: s,
        before, score: g.odd ? sc : [h, a], p: x.p ?? null,
      });
    } else if (x.k === "r" || x.k === "jr") {
      out.push({
        key: uid(`r:${x.p ?? ""}:${minuteOf(x.m) ?? ""}:${x.e ?? ""}`), kind: "red", send: fresh(minuteOf(x.m)) && (x.e === "h" || x.e === "a"),
        min: x.m, who: (x.n || [])[0] || null, side: x.e, score: g.odd ? sc : [h, a],
      });
    }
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

// ---------- Messages ----------

const line = (m, s) => `${m.h} ${s ? s[0] : "?"}-${s ? s[1] : "?"} ${m.a}`;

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

/** La notification d'une alerte, dans la langue du téléphone. prem : le membre a Premium. */
export function message(m, e, l, prem) {
  const fr = l !== "en";
  const page = `/${fr ? "fr" : "en"}/match/${m.s}.html`;
  const live = e.kind === "goal" || e.kind === "red" || e.kind === "ko";
  const base = { url: page + (live ? "#p-match" : ""), tag: `m-${m.s}` };
  const vs = `${m.h} – ${m.a}`;
  if (e.kind === "pre") {
    const top = prem && m.top ? m.top[fr ? "fr" : "en"] : null;
    return {
      ...base, title: fr ? `Dans 1 h : ${vs}` : `In 1 hour: ${vs}`,
      body: top ? (fr ? `Le pari le plus sûr : ${top}` : `Safest pick: ${top}`)
        : (fr ? "L'analyse du match est prête sur Probalis." : "The match analysis is ready on Probalis."),
    };
  }
  if (e.kind === "ko") {
    return {
      ...base, title: fr ? `C'est parti : ${vs}` : `Kick-off: ${vs}`,
      body: fr ? "Suis le match en direct sur Probalis." : "Follow the match live on Probalis.",
    };
  }
  if (e.kind === "goal") {
    const how = e.x === "pen" ? (fr ? " (penalty)" : " (pen.)") : e.x === "csc" ? (fr ? " (contre son camp)" : " (own goal)") : "";
    const parts = [[e.min, e.who ? e.who + how : how.trim()].filter(Boolean).join(" · ")];
    if (prem) {
      for (const [lbl, won] of newlyDecided(m, e)) {
        const q = lbl[fr ? "fr" : "en"] || "";
        if (q) parts.push(fr ? `« ${q} » : ${won ? "déjà validé" : "déjà perdu"}` : `“${q}”: ${won ? "already won" : "already lost"}`);
      }
    }
    return { ...base, title: (fr ? "But ! " : "Goal! ") + line(m, e.score), body: parts.filter(Boolean).join(" · ") };
  }
  if (e.kind === "red") {
    const team = e.side === "h" ? m.h : m.a;
    return {
      ...base, title: fr ? `Carton rouge pour ${team}` : `Red card for ${team}`,
      body: [e.min, e.who, line(m, e.score)].filter(Boolean).join(" · "),
    };
  }
  // Fin du match
  const after = e.aet ? (fr ? " (après prolongation)" : " (after extra time)") : e.pen ? (fr ? " (tirs au but)" : " (penalties)") : "";
  let body = fr ? "Revois le match et l'analyse sur Probalis." : "See the match and the analysis on Probalis.";
  if (prem && e.s90 && (m.pk || []).length) {
    const t = tally(m.pk, e.s90[0], e.s90[1]);
    if (t.n) {
      body = fr ? `Paris du match : ${t.won} gagné${t.won > 1 ? "s" : ""} sur ${t.n}` : `Match picks: ${t.won} won out of ${t.n}`;
      if (t.later) body += fr ? " (corners et cartons réglés plus tard)" : " (corners and cards settled later)";
      body += ".";
    }
  }
  return { ...base, title: (fr ? "Fin du match : " : "Full time: ") + line(m, e.score) + after, body };
}
