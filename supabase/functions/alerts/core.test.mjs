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
// 30/12/2026 : score officiel en retard sur le fil (encore 0-0) : « But pour… » 0-1, jamais « Égalisation » à 0-0
ev = A.events(AM, "live", live("35'", [haaland], [0, 0], "in", "STATUS_FIRST_HALF"), at(36));
goal = ev.find((e) => e.kind === "goal");
assert.deepEqual(goal.score, [0, 1]);
msg = A.message(AM, goal, "fr", false);
assert.equal(msg.title, "But pour Manchester City");
assert.equal(msg.body, "Arsenal 0-1 Manchester City · Erling Haaland 34'");
// Fil en retard (le but d'Arsenal n'y est pas encore) : le score officiel 1-1 sert, et c'est bien une égalisation
const havertz50 = g("50'", "a", "Erling Haaland");
ev = A.events(AM, "live", live("51'", [havertz50], [1, 1], "in", "STATUS_SECOND_HALF"), at(52));
goal = ev.find((e) => e.kind === "goal");
assert.deepEqual(goal.score, [1, 1]);
assert.equal(A.message(AM, goal, "fr", false).title, "Égalisation pour Manchester City");
// Le 2-1 n'est pas une égalisation, le 1-0 non plus
ev = A.events(AM, "live", live("60'", [havertz, haaland, g("59'", "h", "Bukayo Saka")], [2, 1], "in", "STATUS_SECOND_HALF"), at(60));
assert.deepEqual(ev.filter((e) => e.kind === "goal").map((e) => A.message(AM, e, "fr", false).title),
  ["But pour Arsenal", "Égalisation pour Manchester City", "But pour Arsenal"]);
// Tirs au but : jamais d'alerte « But »
ev = A.events(AM, "live", live("120'", [havertz, { ...g("121'", "a", "X"), p: 5 }], [1, 0], "in", "STATUS_SHOOTOUT"), at(150));
assert.equal(ev.filter((e) => e.kind === "goal").length, 1);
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

// ---------- Cloche, championnats favoris et moments clés (12/12/2026) ----------
// Qui est prévenu, et pourquoi
const W = { ...AM, l: "E0" };
const fan = (x) => ({ favorite_teams: [], favorite_leagues: [], match_alerts: [], push_teams: true, push_leagues: true, ...x });
assert.equal(A.wants(fan({}), W), null);
assert.equal(A.wants(fan({ favorite_teams: ["Arsenal"] }), W), "team");
assert.equal(A.wants(fan({ favorite_teams: ["Arsenal"], push_teams: false }), W), null);
assert.equal(A.wants(fan({ favorite_leagues: ["E0"] }), W), "league");
assert.equal(A.wants(fan({ favorite_leagues: ["E0"], push_leagues: false }), W), null);
assert.equal(A.wants(fan({ favorite_leagues: ["E0"] }), AM), null);       // ancien fichier des alertes, sans championnat
assert.equal(A.wants(fan({ match_alerts: ["401878753"], push_teams: false, push_leagues: false }), W), "bell");
assert.equal(A.wants(fan({ match_alerts: ["-401878753"], favorite_teams: ["Arsenal"], favorite_leagues: ["E0"] }), W), null);
assert.equal(A.wants({ favorite_teams: ["Arsenal"] }, W), "team");        // réglages absents : allumés
// Qui voit les paris
assert.ok(A.sees(fan({ premium_until: "2027-01-01T00:00:00Z" }), W, at(0)));
assert.ok(A.sees(fan({ extra_matches: [W.s] }), W, at(0)));
assert.ok(A.sees(fan({ free_match: W.s, free_day: "2026-11-29" }), W, at(0)));
assert.ok(!A.sees(fan({ free_match: W.s, free_day: "2026-11-20" }), W, at(0)));
assert.ok(!A.sees(fan({ free_match: "autre", free_day: "2026-11-29" }), W, at(0)));
// Le nom du pari, sans question
const nm = (fr, en) => [A.pickName({ fr }, "fr"), A.pickName({ en }, "en")];
assert.deepEqual(nm("Plus de 2,5 buts ? OUI", "Over 2.5 goals? YES"), ["Plus de 2,5 buts", "Over 2.5 goals"]);
assert.deepEqual(nm("Plus de 3,5 buts ? NON", "Over 3.5 goals? NO"), ["Moins de 3,5 buts", "Under 3.5 goals"]);
assert.deepEqual(nm("Paris SG marque ? NON", "Paris SG to score? NO"), ["Paris SG ne marque pas", "Paris SG not to score"]);
assert.deepEqual(nm("Les deux équipes marquent ? NON", "Both teams to score? NO"), ["Les deux équipes marquent (non)", "Both teams to score (no)"]);
assert.deepEqual(nm("Arsenal ou nul ? OUI", "Arsenal or draw? YES"), ["Arsenal ou nul", "Arsenal or draw"]);
// Cloche : un but qui règle un pari donne le pari dans le titre (le même match Arsenal 2-2 Manchester City)
ev = A.events(AM, "live", live("35'", [haaland], [0, 1], "in", "STATUS_FIRST_HALF"), at(36));
goal = ev.find((e) => e.kind === "goal");
msg = A.message(AM, goal, "fr", true, "h", true);
assert.equal(msg.title, "Pari validé");
assert.equal(msg.body, "Manchester City marque\nArsenal 0-1 Manchester City · Erling Haaland 34'");
assert.equal(msg.icon, "/icons/notif-ok.png");
assert.equal(msg.badge, "/icons/badge-coche.png");
assert.equal(msg.url, "/fr/match/2026-11-29-arsenal-manchester-city.html#p-match");
msg = A.message(AM, goal, "en", true, "h", true);
assert.equal(msg.title, "Pick won");
assert.equal(msg.body, "Manchester City to score\nArsenal 0-1 Manchester City · Erling Haaland 34'");
// Sans l'analyse ouverte : combien, jamais lesquels
msg = A.message(AM, goal, "fr", false, "h", true);
assert.equal(msg.title, "But pour Manchester City");
assert.equal(msg.body, "Arsenal 0-1 Manchester City · Erling Haaland 34'\nParis du match : 1 validé");
// Deux paris d'un coup, pari perdu, et un but qui ne règle rien
const LOSE = { ...AM, pk: [["ou", 1.5, "over", 0, { fr: "Plus de 1,5 buts ? NON", en: "Over 1.5 goals? NO" }]] };
const TWO = { ...AM, pk: [PK[2], ["btts", null, "yes", 1, { fr: "Les deux équipes marquent ? OUI", en: "Both teams to score? YES" }],
  ["ou", 1.5, "over", 1, { fr: "Plus de 1,5 buts ? OUI", en: "Over 1.5 goals? YES" }]] };
const second = A.events(AM, "live", live("41'", [haaland, havertz], [1, 1], "in", "STATUS_FIRST_HALF"), at(42)).filter((e) => e.kind === "goal").pop();
msg = A.message(TWO, second, "fr", true, "h", true);
assert.equal(msg.title, "2 paris validés");
assert.equal(msg.body, "Les deux équipes marquent\nPlus de 1,5 buts\nArsenal 1-1 Manchester City · Kai Havertz 40'");
msg = A.message(LOSE, second, "fr", true, "h", true);
assert.equal(msg.title, "Pari perdu");
assert.equal(msg.body, "Moins de 1,5 buts\nArsenal 1-1 Manchester City · Kai Havertz 40'");
assert.equal(msg.icon, ARS("but"));                   // pas de coche verte pour un pari perdu
assert.equal(A.message({ ...AM, pk: [PK[1]] }, second, "fr", true, "h", true).title, "Égalisation pour Arsenal");
// Fin du match : la liste des paris avec leur résultat
msg = A.message(AM, ft, "fr", true, "h", true);
assert.equal(msg.body, "Arsenal 2-2 Manchester City\nParis du match : 2 gagnés sur 2 · corners et cartons réglés plus tard\n" +
  "Plus de 1,5 buts : validé\nManchester City marque : validé");

// Moments clés : d'après Fulham – Bournemouth, Real Madrid – Alavés et Napoli – Lecce (temps forts ESPN)
const PX = (k, m, e, n, x = "") => ({ k, m, e, n: n ? [n] : [], x, p: 1 });
const moment = (m, e, sc = [0, 0], cl = "30'", t = 33) => A.events(MM, "live", live(cl, [].concat(e), sc, "in", "STATUS_FIRST_HALF"), at(t)).filter((x) => x.send && x.kind !== "ko").pop();
let mo = moment(MM, PX("pw", "29'", "h"));
msg = A.message(MM, mo, "fr", true, "a", true);
assert.equal(msg.title, "Penalty pour Arsenal");
assert.equal(msg.body, "Arsenal 0-0 Manchester City · 29'");
assert.equal(msg.icon, ARS("penalty"));               // l'équipe qui a le penalty, pas celle qu'il suit
assert.equal(msg.urgency, "high");
mo = moment(MM, PX("pm", "29'", "a", "Erling Haaland", "arr"));
msg = A.message(MM, mo, "fr", false);
assert.equal(msg.title, "Penalty raté par Manchester City");
assert.equal(msg.body, "Arsenal 0-0 Manchester City · Erling Haaland 29' (arrêté par le gardien)");
assert.equal(msg.icon, MCI("annule"));
assert.equal(msg.badge, "/icons/badge-croix.png");
assert.equal(A.message(MM, moment(MM, PX("pm", "29'", "a", "Erling Haaland")), "en", false).title, "Manchester City miss a penalty");
mo = moment(MM, PX("x", "29'", "h", "Bukayo Saka"));
msg = A.message(MM, mo, "fr", true);
assert.equal(msg.title, "But annulé pour Arsenal");
assert.equal(msg.body, "Arsenal 0-0 Manchester City · Bukayo Saka 29' (VAR)");
// But annulé alors qu'un pari venait d'être validé : on le dit
msg = A.message({ ...MM, pk: [["ou", 0.5, "over", 1, { fr: "Plus de 0,5 buts ? OUI", en: "Over 0.5 goals? YES" }]] }, mo, "fr", true, "h", true);
assert.equal(msg.body, "Arsenal 0-0 Manchester City · Bukayo Saka 29' (VAR)\n« Plus de 0,5 buts » : toujours en jeu");
assert.equal(A.message(MM, moment(MM, PX("px", "29'", "a")), "fr", false).title, "Penalty annulé pour Manchester City");
assert.equal(A.message(MM, moment(MM, PX("rx", "29'", "a", "Rodri")), "fr", false).title, "Carton rouge annulé");
assert.equal(A.message(MM, moment(MM, PX("x", "29'", null)), "fr", false).title, "But annulé");   // équipe pas reconnue
// Penalty accordé puis déjà marqué dans le même passage : une seule alerte, le but
ev = A.events(MM, "live", live("31'", [PX("pw", "28'", "h"), { ...g("30'", "h", "Bukayo Saka", "pen") }], [1, 0], "in", "STATUS_FIRST_HALF"), at(33));
assert.deepEqual(sent(ev), ["goal"]);
// Un moment trop vieux n'est pas annoncé
assert.equal(moment(MM, PX("pw", "12'", "h"), [0, 0], "40'", 43), undefined);
for (const k of ["pw", "pm", "x", "px", "rx"]) for (const l of ["fr", "en"]) {
  const x = A.message(MM, moment(MM, PX(k, "29'", "h", "Bukayo Saka")), l, true, "h", true);
  assert.ok(!EMOJI.test(x.title + x.body) && x.title.length <= 45, x.title);
}


// Carnet « Mes paris » réglé par le serveur : mêmes règles que l'appli (le bloc <book-calc> est une copie de app.js)
{
  const R = A.bookResults({ m: { "1": [2, 1, 6, 4, 2, 3], "2": [0, 0, null, null, null, null], "3": [1, 1, null, null, null, null] },
    v: ["9"], n: ["3"] });
  assert.deepEqual(R.v, { "9": 1 });
  assert.deepEqual(R.n, { "3": 1 });
  assert.deepEqual(A.bookResults(null), { m: {}, b: {}, v: {}, n: {} });
  const leg = (mid, key, line, sel) => ({ mid, key, line, sel });
  {
    const RB = A.bookResults({ m: {}, b: { "nba-1": [109, 102, 54, 56], "eul-2": [80, 78, null, null] } });
    assert.equal(A.legState(leg("nba-1", "bk_ml", null, "1"), RB), "won");
    assert.equal(A.legState(leg("nba-1", "bk_hc", -7.0, "1"), RB), "void");        // 109 - 102 - 7 = 0 : remboursé
    assert.equal(A.legState(leg("nba-1", "bk_ou", 210.5, "over"), RB), "won");
    assert.equal(A.legState(leg("nba-1", "bk_tt2", 102.5, "under"), RB), "won");
    assert.equal(A.legState(leg("nba-1", "bk_ou_1h", 111.5, "under"), RB), "won");
    assert.equal(A.legState(leg("eul-2", "bk_ou_1h", 80.5, "over"), RB), "void");  // pause inconnue : remboursé
    assert.equal(A.legState(leg("nba-9", "bk_ml", null, "1"), RB), null);          // pas encore joué
    assert.deepEqual(A.settleSlips([{ id: "k", legs: [leg("nba-1", "bk_ml", null, "2")] }], RB), { won: [], lost: ["k"], void: [] });
  }
  const slips = [
    { id: "a", legs: [leg("1", "1x2", null, "1"), leg("1", "ou", 2.5, "over")] },          // 2-1 : les deux passent
    { id: "b", legs: [leg("1", "1x2", null, "1"), leg("2", "btts", null, "yes")] },         // 0-0 : perdu
    { id: "c", legs: [leg("9", "1x2", null, "1")] },                                        // match annulé : remboursé
    { id: "d", legs: [leg("1", "1x2", null, "1"), leg("7", "ou", 1.5, "over")] },           // un match pas encore joué
    { id: "e", legs: [leg("1", "co", 9.5, "over")] },                                       // 10 corners : gagné
    { id: "f", legs: [leg("2", "co", 9.5, "over")] },                                       // corners pas encore connus
    { id: "g", legs: [leg("3", "ca", 3.5, "under")] },                                      // jamais connus : à la main
    { id: "h", legs: [leg("2", "dnb", null, "1"), leg("9", "dc", null, "1X")] },            // nul + annulé : remboursé
    { id: "i", res: "won", legs: [leg("2", "1x2", null, "1")] },                            // déjà réglé : on n'y touche pas
    { id: "j", legs: [leg("7", "1x2", null, "1"), leg("2", "1x2", null, "2")] },            // un perdu suffit, même si l'autre attend
    { id: "k", legs: [] },
  ];
  assert.deepEqual(A.settleSlips(slips, R), { won: ["a", "e"], lost: ["b", "j"], void: ["c", "h"] });
  assert.deepEqual(A.settleSlips([], R), { won: [], lost: [], void: [] });
  assert.ok(A.BOOK_EVERY >= 15 && A.BOOK_DAYS > 21);
}

// Le matin : dû dès 9 h 05 UTC (10 h 05 au Cameroun), avec les textes du bon jour seulement
{
  assert.equal(A.morningDay(Date.parse("2026-12-23T09:04:59Z")), null);
  assert.equal(A.morningDay(Date.parse("2026-12-23T09:05:00Z")), "2026-12-23");
  assert.equal(A.morningDay(Date.parse("2026-12-23T12:59:00Z")), "2026-12-23");
  assert.equal(A.morningDay(Date.parse("2026-12-23T13:00:00Z")), null);       // 14 h au Cameroun : trop tard
  assert.equal(A.morningDay(Date.parse("2026-12-22T20:40:00Z")), null);       // le soir de la mise en ligne : rien
  assert.equal(A.morningDay(Date.parse("2026-12-24T00:30:00Z")), null);
  const f = { day: "2026-12-23", n: 12, fr: { title: "Les analyses du jour sont prêtes", body: "12 matchs", url: "/fr/" },
    en: { title: "Today's analyses are ready", body: "12 matches", url: "/en/" } };
  assert.deepEqual(A.todayTexts(f, "2026-12-23"), { fr: f.fr, en: f.en });
  assert.equal(A.todayTexts(f, "2026-12-24"), null);          // fichier d'hier : rien n'est annoncé
  assert.equal(A.todayTexts(null, "2026-12-23"), null);
  assert.equal(A.todayTexts({ day: "2026-12-23", fr: f.fr }, "2026-12-23"), null);
}


// ---------- Basket (23/12/2026) : début, mi-temps, fin du match et bilan des paris ----------
// D'après le vrai 109-102 du 22/12/2026 (quart-temps 29-25-24-31 contre 21-35-27-19 : 54-56 à la pause)
{
  const bk = { s: "basket-2026-12-23-boston-portland", e: "nba/401910169", bd: "20261222", sp: "b", l: "NBA",
    k: "2026-12-23T00:30:00+00:00", h: "Boston Celtics", a: "Portland Trail Blazers", lg: { fr: "NBA", en: "NBA" },
    top: { fr: "Plus de 210,5 points · 72 %", en: "Over 210.5 points · 72%" },
    pk: [["bk_ou", 210.5, "over", 1, { fr: "Plus de 210,5 points", en: "Over 210.5 points" }],
      ["bk_ml", null, "1", 1, { fr: "Boston Celtics gagne", en: "Boston Celtics win" }],
      ["bk_hc", -7.0, "1", 1, { fr: "Boston Celtics -7", en: "Boston Celtics -7" }],
      ["bk_ou_1h", 108.5, "under", 1, { fr: "Moins de 108,5 points en 1re mi-temps", en: "Under 108.5 first-half points" }]] };
  const KO = Date.parse(bk.k);
  // Le direct : un fichier par jour pour la NBA, un par match pour l'EuroLeague
  assert.equal(A.livePath(bk), "bk/nba/20261222");
  assert.equal(A.livePath({ ...bk, e: "eul/8120260187", bd: null, l: "EUL" }), "bk/eul/8120260187");
  assert.equal(A.livePath({ ...bk, bd: null }), null);
  assert.equal(A.livePath({ e: "eng.1/740000" }), "ev/eng.1/740000");
  const day = { ev: { "401910169": { s: "post", sn: "STATUS_FINAL", per: 4, sc: [109, 102], q: [[29, 25, 24, 31], [21, 35, 27, 19]] } } };
  assert.deepEqual(A.liveOf(bk, day), day.ev["401910169"]);
  assert.equal(A.liveOf(bk, { ev: {} }), null);
  // Un match dure plus longtemps : direct lu jusqu'à 4 h 30 après l'heure prévue
  assert.equal(A.phase(bk, KO + 200 * 60000), "live");
  assert.equal(A.phase({ k: bk.k }, KO + 200 * 60000), null);
  // Début : seulement pendant le 1er quart-temps
  const ko1 = A.events(bk, "live", { s: "in", sn: "STATUS_IN_PROGRESS", per: 1, cl: "10:12", sc: [4, 2], q: [[4], [2]] }, KO + 5 * 60000);
  assert.deepEqual(ko1.map((e) => [e.kind, e.send]), [["ko", true]]);
  assert.equal(A.events(bk, "live", { s: "in", per: 3, cl: "5:00", sc: [70, 72] }, KO + 80 * 60000)[0].send, false);
  // Mi-temps : 54-56 ; le pari de la 1re mi-temps (moins de 108,5) est perdu, le total déjà dépassé ? pas encore
  const ht = A.events(bk, "live", { s: "in", sn: "STATUS_HALFTIME", per: 2, cl: "0:00", sc: [54, 56], q: [[29, 25], [21, 35]] }, KO + 70 * 60000);
  assert.deepEqual(ht.map((e) => e.kind), ["ko", "ht"]);
  const mh = A.message(bk, ht[1], "fr", true);
  assert.equal(mh.title, "Mi-temps");
  assert.equal(mh.body, "Boston Celtics 54-56 Portland Trail Blazers\nParis du match : 1 déjà perdu, 3 encore en jeu");
  // Fin : 109-102 ; Boston -7 : remboursé (écart de 7 tout juste)
  const ft = A.events(bk, "live", day.ev["401910169"], KO + 150 * 60000).find((e) => e.kind === "ft");
  assert.deepEqual([ft.send, ft.score, ft.h1, ft.aet], [true, [109, 102], [54, 56], false]);
  const mf = A.message(bk, ft, "fr", true, "h", true);
  assert.equal(mf.title, "Fin du match");
  assert.equal(mf.body, "Boston Celtics 109-102 Portland Trail Blazers\nParis du match : 2 gagnés sur 3 · 1 remboursé\n" +
    "Plus de 210,5 points : validé\nBoston Celtics gagne : validé\nBoston Celtics -7 : remboursé\n" +
    "Moins de 108,5 points en 1re mi-temps : perdu");
  const free = A.message(bk, ft, "fr", false);
  assert.equal(free.body, "Boston Celtics 109-102 Portland Trail Blazers");  // sans les paris : le score seulement
  // Avant le match : le titre du basket
  const pre = A.message(bk, { key: "pre", kind: "pre" }, "fr", true);
  assert.equal(pre.title, "Début du match dans 1 h");
  assert.equal(pre.body, "Boston Celtics – Portland Trail Blazers · NBA\nLe plus sûr : Plus de 210,5 points · 72 %");
  assert.equal(A.message(bk, { key: "pre", kind: "pre" }, "en", false).title, "Tip-off in 1 hour");
  // Après prolongation ; fin vue trop tard : notée, sans alerte
  const ot = A.events(bk, "live", { s: "post", sn: "STATUS_FINAL", per: 5, sc: [120, 118], q: [[30, 25, 24, 31, 10], [21, 35, 27, 27, 8]] }, KO + 300 * 60000);
  assert.deepEqual([ot[1].aet, ot[1].send], [true, false]);
  assert.match(A.message(bk, ot[1], "fr", false).body, /\(après prolongation\)$/);
  // Cloche et « Couper ce match » : n° ESPN ; EuroLeague : n° à 10 chiffres
  assert.equal(A.espnId(bk), "401910169");
  assert.equal(A.espnId({ e: "eul/8120260187" }), "8120260187");
  assert.equal(A.wants({ match_alerts: ["401910169"] }, bk), "bell");
  assert.equal(A.wants({ favorite_teams: ["Boston Celtics"] }, bk), "team");
  // Règles des paris (comme probalis/basket/markets.settle)
  assert.equal(A.bkWins("bk_tt2", 102.0, "over", 109, 102, null), "void");
  assert.equal(A.bkWins("bk_hc", 3.5, "2", 100, 104, null), true);   // domicile +3,5, battu de 4 : extérieur gagnant
  assert.equal(A.bkWins("bk_hc", 3.5, "2", 100, 103, null), false);  // battu de 3 seulement
  assert.equal(A.bkDecided(["bk_ou", 210.5, "under"], 110, 101, null), false);  // 211 : « moins » déjà perdu
  assert.equal(A.bkDecided(["bk_ml", null, "1"], 110, 101, null), null);
}

console.log("alertes : tous les tests sont passés");

// Moments choisis par le membre (push_moments)
{
  const momentOn = A.momentOn;
  assert.equal(momentOn({}, "goal"), true);
  assert.equal(momentOn({ push_moments: null }, "ft"), true);
  const f = { push_moments: ["goal", "ft"] };
  assert.equal(momentOn(f, "goal"), true);
  assert.equal(momentOn(f, "pen"), true);
  assert.equal(momentOn(f, "nogoal"), true);
  assert.equal(momentOn(f, "ft"), true);
  assert.equal(momentOn(f, "ht"), false);
  assert.equal(momentOn(f, "red"), false);
  assert.equal(momentOn(f, "nored"), false);
  assert.equal(momentOn(f, "pre"), false);
  assert.equal(momentOn({ push_moments: [] }, "ko"), false);
}
