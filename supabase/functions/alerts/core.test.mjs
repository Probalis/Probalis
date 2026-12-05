// Tests des alertes (core.mjs) : node supabase/functions/alerts/core.test.mjs (lancé aussi par tests/test_alerts.py).
import assert from "node:assert/strict";
import * as A from "./core.mjs";

const KO = Date.parse("2026-11-29T16:30:00Z");
const at = (min) => KO + min * 60000;
const M = {
  s: "2026-11-29-arsenal-manchester-city", e: "eng.1/740000", k: "2026-11-29T16:30:00+00:00", h: "Arsenal", a: "Manchester City",
  top: { fr: "Plus de 1,5 buts ? OUI · 72 %", en: "Over 1.5 goals? YES · 72%" },
  pk: [["ou", 1.5, "over", 1, { fr: "Plus de 1,5 buts ? OUI", en: "Over 1.5 goals? YES" }],
       ["btts", null, "yes", 0, { fr: "Les deux équipes marquent ? NON", en: "Both teams to score? NO" }],
       ["co", 9.5, "over", 1, { fr: "Plus de 9,5 corners ? OUI", en: "Over 9.5 corners? YES" }]],
};
const keys = (list) => list.map((e) => e.key);
const sent = (list) => list.filter((e) => e.send).map((e) => e.kind);

// Fenêtres : 1 h avant, puis le direct jusqu'à 3 h après le coup d'envoi
assert.equal(A.phase(M, at(-70)), null);
assert.equal(A.phase(M, at(-60)), "pre");
assert.equal(A.phase(M, at(-30)), null);
assert.equal(A.phase(M, at(-3)), "live");
assert.equal(A.phase(M, at(170)), "live");
assert.equal(A.phase(M, at(200)), null);
// Sans match à suivre : la base rappelle au début de la prochaine fenêtre, et au plus tard dans 15 minutes
assert.equal(A.nextCheck([M], at(-90)), at(-75));
assert.equal(A.nextCheck([M], at(-70)), at(-65));
assert.equal(A.nextCheck([], at(0)), at(15));

assert.equal(A.minuteOf("45'+2'"), 47);
assert.equal(A.minuteOf("67'"), 67);
assert.equal(A.minuteOf("HT"), null);
assert.equal(A.pgArray(['Arsenal', 'Nott"m']), '{"Arsenal","Nott\\"m"}');
assert.ok(A.follows({ favorite_teams: ["Manchester City"] }, M));
assert.ok(!A.follows({ favorite_teams: ["Chelsea"] }, M));
assert.ok(A.isPremium({ premium_until: "2027-01-01T00:00:00Z" }, at(0)));
assert.ok(!A.isPremium({ premium_until: null }, at(0)));

// Règle des paris (même que core/verdicts.py)
assert.equal(A.wins("dc", null, "X2", 1, 1), true);
assert.equal(A.wins("tt2", 0.5, "over", 2, 0), false);
assert.equal(A.wins("co", 9.5, "over", 2, 0), null);
assert.equal(A.decided(M.pk[0], 1, 0), null);
assert.equal(A.decided(M.pk[0], 2, 0), true);          // plus de 1,5 buts : joué au 2e but
assert.equal(A.decided(M.pk[1], 1, 1), false);         // « les deux marquent ? NON » : perdu dès 1-1
assert.equal(A.decided(["1x2", null, "1", 1], 3, 0), null); // une victoire n'est jamais jouée avant la fin
assert.deepEqual(A.tally(M.pk, 2, 0), { won: 2, n: 2, later: 1 });

// ---------- Messages (modèles du 05/12/2026 : titres en mots, logo avec pastille, une notification par match) ----------
const MM = { ...M, lg: { fr: "Premier League", en: "Premier League" }, hl: "/logos/a8fd26687f3dca-n1", al: "/logos/61f4f1dd0ad732-n1" };
const ARS = (k) => `/logos/a8fd26687f3dca-n1-${k}.png`;
const MCI = (k) => `/logos/61f4f1dd0ad732-n1-${k}.png`;
const EMOJI = /\p{Extended_Pictographic}/u;

// Avant-match
let ev = A.events(MM, "pre", null, at(-60));
assert.deepEqual(keys(ev), ["pre"]);
let msg = A.message(MM, ev[0], "fr", true);
assert.equal(msg.title, "Coup d'envoi dans 1 h");
assert.equal(msg.body, "Arsenal – Manchester City · Premier League\nLe plus sûr : Plus de 1,5 buts ? OUI · 72 %");
assert.equal(msg.url, "/fr/match/2026-11-29-arsenal-manchester-city.html");
assert.equal(msg.tag, "m-740000");
assert.equal(msg.icon, ARS("avant"));                 // l'équipe suivie (h par défaut)
assert.equal(msg.badge, "/icons/badge-horloge.png");
assert.deepEqual(msg.actions, [{ action: "mute", title: "Couper ce match" }]);
assert.equal(msg.mute, "740000");
assert.equal(msg.urgency, "normal");
assert.equal(A.message(MM, ev[0], "fr", true, "a").icon, MCI("avant"));  // il suit Manchester City
assert.equal(A.message(MM, ev[0], "fr", false).body, "Arsenal – Manchester City · Premier League\nL'analyse du match est prête.");
msg = A.message(MM, ev[0], "en", true);
assert.equal(msg.title, "Kick-off in 1 hour");
assert.equal(msg.body, "Arsenal – Manchester City · Premier League\nSafest pick: Over 1.5 goals? YES · 72%");
assert.deepEqual(msg.actions, [{ action: "mute", title: "Mute this match" }]);
// Sans logo (équipe sans image, ou adresse inattendue) : le rond de couleur du type
assert.equal(A.message(M, ev[0], "fr", false).icon, "/icons/notif-avant.png");
assert.equal(A.message({ ...MM, hl: "https://evil.example/x" }, ev[0], "fr", false).icon, "/icons/notif-avant.png");
// Sans numéro ESPN : pas de bouton « Couper »
assert.equal(A.message({ ...MM, e: "" }, ev[0], "fr", false).actions, undefined);

// En direct, d'après le vrai Arsenal 2-2 Manchester City du 29/11/2026 (temps forts ESPN, vrais paris Probalis)
const live = (cl, evs, sc, s = "in", sn = "STATUS_SECOND_HALF") => ({ s, sn, cl, sc, ev: evs });
const g = (m, e, n, x = "", p = 1) => ({ k: "b", m, e, n: [n], x, p });
ev = A.events(MM, "live", live("3'", [], [0, 0], "in", "STATUS_FIRST_HALF"), at(3));
assert.deepEqual(sent(ev), ["ko"]);
msg = A.message(MM, ev[0], "fr", false);
assert.equal(msg.title, "C'est parti");
assert.equal(msg.body, "Arsenal 0-0 Manchester City");
assert.equal(msg.icon, ARS("envoi"));
assert.equal(msg.badge, "/icons/badge-sifflet.png");
assert.equal(msg.url, "/fr/match/2026-11-29-arsenal-manchester-city.html#p-match");
assert.equal(msg.urgency, "high");
assert.equal(msg.ttl, 900);
assert.equal(A.message(MM, ev[0], "en", false).title, "Kick-off");

const PK = [["ou", 1.5, "over", 1, { fr: "Plus de 1,5 buts ? OUI", en: "Over 1.5 goals? YES" }],
            ["ca", 4.5, "over", 0, { fr: "Plus de 4,5 cartons ? NON", en: "Over 4.5 cards? NO" }],
            ["tt2", 0.5, "over", 1, { fr: "Manchester City marque ? OUI", en: "Manchester City to score? YES" }]];
const AM = { ...MM, pk: PK, e: "eng.1/401878753" };
const haaland = g("34'", "a", "Erling Haaland");
const havertz = g("40'", "h", "Kai Havertz");
ev = A.events(AM, "live", live("35'", [haaland], [0, 1], "in", "STATUS_FIRST_HALF"), at(36));
let goal = ev.find((e) => e.kind === "goal");
assert.ok(goal.send);
msg = A.message(AM, goal, "fr", true);
assert.equal(msg.title, "But pour Manchester City");
assert.equal(msg.body, "Arsenal 0-1 Manchester City · Erling Haaland 34'\n« Manchester City marque ? OUI » : déjà validé");
assert.equal(msg.icon, MCI("but"));                   // logo de l'équipe qui marque
assert.equal(msg.badge, "/icons/badge-ballon.png");
assert.equal(msg.tag, "m-401878753");
assert.equal(A.message(AM, goal, "fr", false).body, "Arsenal 0-1 Manchester City · Erling Haaland 34'");
assert.equal(A.message(AM, goal, "en", true).body, "Arsenal 0-1 Manchester City · Erling Haaland 34'\n“Manchester City to score? YES”: already won");
ev = A.events(AM, "live", live("41'", [haaland, havertz], [1, 1], "in", "STATUS_FIRST_HALF"), at(42));
goal = ev.filter((e) => e.kind === "goal" && e.send).pop();
msg = A.message(AM, goal, "fr", true);
assert.equal(msg.title, "Égalisation pour Arsenal");
assert.equal(msg.body, "Arsenal 1-1 Manchester City · Kai Havertz 40'\n« Plus de 1,5 buts ? OUI » : déjà validé");
assert.equal(msg.icon, ARS("but"));
assert.equal(A.message(AM, goal, "en", false).title, "Equaliser for Arsenal");
// Mi-temps : où en sont les paris du match (Premium)
ev = A.events(AM, "live", live("HT", [haaland, havertz], [1, 1], "in", "STATUS_HALFTIME"), at(50));
const ht = ev.find((e) => e.kind === "ht");
assert.ok(ht.send);
msg = A.message(AM, ht, "fr", true);
assert.equal(msg.title, "Mi-temps");
assert.equal(msg.body, "Arsenal 1-1 Manchester City\nParis du match : 2 déjà validés, 1 encore en jeu");
assert.equal(msg.icon, ARS("mitemps"));
assert.equal(msg.badge, "/icons/badge-pause.png");
assert.equal(A.message(AM, ht, "fr", false).body, "Arsenal 1-1 Manchester City");
assert.equal(A.message(AM, ht, "en", true).body, "Arsenal 1-1 Manchester City\nMatch picks: 2 already won, 1 still open");
assert.equal(A.events(AM, "live", live("HT", [], [0, 0], "in", "STATUS_HALFTIME_ET"), at(50)).find((e) => e.kind === "ht"), undefined);
// Fin du match
const full = [haaland, havertz, g("48'", "a", "Enzo Fernández", "", 2), g("83'", "h", "Jurriën Timber", "", 2)];
ev = A.events(AM, "live", live("90'+6'", full, [2, 2], "post", "STATUS_FULL_TIME"), at(115));
const ft = ev.find((e) => e.kind === "ft");
assert.ok(ft.send);
msg = A.message(AM, ft, "fr", true);
assert.equal(msg.title, "Fin du match");
assert.equal(msg.body, "Arsenal 2-2 Manchester City\nParis du match : 2 gagnés sur 2 · corners et cartons réglés plus tard");
assert.equal(msg.icon, ARS("fin"));
assert.equal(msg.badge, "/icons/badge-drapeau.png");
assert.equal(msg.actions, undefined);                 // plus rien à couper
assert.equal(msg.ttl, 6 * 3600);
assert.equal(msg.url, "/fr/match/2026-11-29-arsenal-manchester-city.html");
assert.equal(A.message(AM, ft, "en", true).body, "Arsenal 2-2 Manchester City\nMatch picks: 2 won out of 2 · corners and cards settled later");
assert.equal(A.message(AM, ft, "fr", false).body, "Arsenal 2-2 Manchester City");
// Aucun emoji, dans aucune langue
for (const e of [...ev, ...A.events(AM, "pre", null, at(-60))]) {
  for (const l of ["fr", "en"]) for (const p of [true, false]) {
    const x = A.message(AM, e, l, p);
    assert.ok(!EMOJI.test(x.title + x.body + JSON.stringify(x.actions || [])), x.title + x.body);
  }
}

// Le 1er but trop vieux pour une alerte, les clés stables d'un passage à l'autre
ev = A.events(M, "live", live("24'", [g("12'", "h", "Bukayo Saka"), g("23'", "h", "Declan Rice")], [2, 0]), at(26));
assert.deepEqual(sent(ev), ["goal"]);
const again = A.events(M, "live", live("30'", [g("12'", "h", "Bukayo Saka"), g("23'", "h", "Declan Rice")], [2, 0]), at(32));
assert.deepEqual(keys(again), keys(ev));
// Penalty, contre son camp (rangé du côté du joueur : retourné pour coller au score)
ev = A.events(M, "live", live("71'", [g("70'", "h", "Bukayo Saka", "pen", 2)], [1, 0]), at(75));
assert.equal(A.message(M, ev.find((e) => e.kind === "goal"), "fr", false).body, "Arsenal 1-0 Manchester City · Bukayo Saka 70' (penalty)");
ev = A.events(M, "live", live("40'", [g("38'", "a", "Gabriel", "csc")], [1, 0]), at(42));
const og = ev.find((e) => e.kind === "goal");
assert.equal(og.side, "h");
msg = A.message(M, og, "en", false);
assert.equal(msg.title, "Goal for Arsenal");
assert.equal(msg.body, "Arsenal 1-0 Manchester City · Gabriel 38' (own goal)");
// Carton rouge, d'après le vrai Sunderland – Tottenham Hotspur du 29/11/2026 (Thomas Meunier, 12e)
const SU = { s: "2026-11-29-sunderland-tottenham-hotspur", e: "eng.1/401879224", k: "2026-11-29T16:30:00+00:00", h: "Sunderland",
  a: "Tottenham Hotspur", top: null, pk: [], hl: "/logos/8b16332c05f354-n1", al: "/logos/8aed430d873f4b-n1" };
ev = A.events(SU, "live", live("13'", [{ k: "r", m: "12'", e: "h", n: ["Thomas Meunier"], p: 1 }], [0, 0], "in", "STATUS_FIRST_HALF"), at(14));
const red = ev.find((e) => e.kind === "red");
assert.ok(red.send);
msg = A.message(SU, red, "fr", false, "a");
assert.equal(msg.title, "Carton rouge pour Sunderland");
assert.equal(msg.body, "Sunderland 0-0 Tottenham Hotspur · Thomas Meunier 12'");
assert.equal(msg.icon, "/logos/8b16332c05f354-n1-rouge.png");  // l'équipe qui prend le rouge, même pour un fan de Tottenham
assert.equal(msg.badge, "/icons/badge-carton.png");
ev = A.events(SU, "live", live("61'", [{ k: "jr", m: "60'", e: "a", n: ["Rodrigo Bentancur"], p: 2 }], [0, 0]), at(64));
assert.equal(A.message(SU, ev.find((e) => e.kind === "red"), "fr", false).body,
  "Sunderland 0-0 Tottenham Hotspur · Rodrigo Bentancur 60' (deuxième jaune)");

// Fin vue trop tard (fonction en panne) : notée, sans alerte
const end = [g("23'", "h", "Declan Rice"), g("70'", "h", "Bukayo Saka", "pen", 2)];
assert.ok(!A.events(M, "live", live("90'", end, [2, 0], "post", "STATUS_FULL_TIME"), at(170)).find((e) => e.kind === "ft").send);
// Après prolongation : les paris se règlent sur le score à 90 minutes
const aet = [g("23'", "h", "Declan Rice"), g("105'", "a", "Erling Haaland", "", 3)];
ev = A.events(M, "live", live("120'", aet, [1, 1], "post", "STATUS_FINAL_AET"), at(140));
const fe = ev.find((e) => e.kind === "ft");
assert.deepEqual(fe.s90, [1, 0]);
assert.ok(fe.aet);
msg = A.message(M, fe, "fr", true);
assert.equal(msg.body, "Arsenal 1-1 Manchester City (après prolongation)\nParis du match : 1 gagné sur 2 · corners et cartons réglés plus tard");
// Match reporté : rien
assert.deepEqual(A.events(M, "live", live("0'", [], [0, 0], "post", "STATUS_POSTPONED"), at(0)), []);
// Pas encore commencé : rien
assert.deepEqual(A.events(M, "live", live("0'", [], [0, 0], "pre", "STATUS_SCHEDULED"), at(-2)), []);

console.log("alertes : tous les tests sont passés");
