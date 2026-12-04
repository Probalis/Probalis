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

// Avant-match
let ev = A.events(M, "pre", null, at(-60));
assert.deepEqual(keys(ev), ["pre"]);
let msg = A.message(M, ev[0], "fr", true);
assert.equal(msg.title, "Dans 1 h : Arsenal – Manchester City");
assert.equal(msg.body, "Le pari le plus sûr : Plus de 1,5 buts ? OUI · 72 %");
assert.equal(msg.url, "/fr/match/2026-11-29-arsenal-manchester-city.html");
assert.equal(msg.tag, "m-2026-11-29-arsenal-manchester-city");
assert.equal(A.message(M, ev[0], "fr", false).body, "L'analyse du match est prête sur Probalis.");
assert.equal(A.message(M, ev[0], "en", true).body, "Safest pick: Over 1.5 goals? YES · 72%");

// En direct : coup d'envoi, buts, rouge
const live = (cl, evs, sc, s = "in", sn = "STATUS_SECOND_HALF") => ({ s, sn, cl, sc, ev: evs });
const g = (m, e, n, x = "", p = 1) => ({ k: "b", m, e, n: [n], x, p });
ev = A.events(M, "live", live("3'", [], [0, 0], "in", "STATUS_FIRST_HALF"), at(3));
assert.deepEqual(sent(ev), ["ko"]);
assert.deepEqual(A.message(M, ev[0], "en", false).title, "Kick-off: Arsenal – Manchester City");
ev = A.events(M, "live", live("24'", [g("12'", "h", "Bukayo Saka"), g("23'", "h", "Declan Rice")], [2, 0]), at(26));
assert.deepEqual(sent(ev), ["goal"]);                  // le 1er but (12e) est trop vieux pour une alerte, le coup d'envoi aussi
const second = ev.find((e) => e.kind === "goal" && e.send);
assert.deepEqual(second.score, [2, 0]);
msg = A.message(M, second, "fr", true);
assert.equal(msg.title, "But ! Arsenal 2-0 Manchester City");
assert.equal(msg.body, "23' · Declan Rice · « Plus de 1,5 buts ? OUI » : déjà validé");
assert.equal(msg.url, "/fr/match/2026-11-29-arsenal-manchester-city.html#p-match");
assert.equal(A.message(M, second, "fr", false).body, "23' · Declan Rice");
// Les clés ne bougent pas d'un passage à l'autre
const again = A.events(M, "live", live("30'", [g("12'", "h", "Bukayo Saka"), g("23'", "h", "Declan Rice")], [2, 0]), at(32));
assert.deepEqual(keys(again), keys(ev));
// Contre son camp rangé du côté du joueur : retourné pour coller au score
ev = A.events(M, "live", live("40'", [g("38'", "a", "Gabriel", "csc")], [1, 0]), at(42));
const og = ev.find((e) => e.kind === "goal");
assert.equal(og.side, "h");
assert.equal(A.message(M, og, "en", false).body, "38' · Gabriel (own goal)");
// Carton rouge
ev = A.events(M, "live", live("56'", [g("23'", "h", "Declan Rice"), { k: "r", m: "55'", e: "a", n: ["Rodri"], p: 2 }], [1, 0]), at(60));
const red = ev.find((e) => e.kind === "red");
assert.ok(red.send);
assert.deepEqual(A.message(M, red, "fr", false), {
  url: "/fr/match/2026-11-29-arsenal-manchester-city.html#p-match", tag: "m-2026-11-29-arsenal-manchester-city",
  title: "Carton rouge pour Manchester City", body: "55' · Rodri · Arsenal 1-0 Manchester City",
});

// Fin du match : bilan des paris (Premium), corners réglés plus tard
const end = [g("23'", "h", "Declan Rice"), g("70'", "h", "Bukayo Saka", "pen", 2)];
ev = A.events(M, "live", live("90'+4'", end, [2, 0], "post", "STATUS_FULL_TIME"), at(115));
const ft = ev.find((e) => e.kind === "ft");
assert.ok(ft.send);
msg = A.message(M, ft, "fr", true);
assert.equal(msg.title, "Fin du match : Arsenal 2-0 Manchester City");
assert.equal(msg.body, "Paris du match : 2 gagnés sur 2 (corners et cartons réglés plus tard).");
assert.equal(A.message(M, ft, "en", true).body, "Match picks: 2 won out of 2 (corners and cards settled later).");
assert.equal(A.message(M, ft, "fr", false).body, "Revois le match et l'analyse sur Probalis.");
// Fin vue trop tard (fonction en panne) : notée, sans alerte
assert.ok(!A.events(M, "live", live("90'", end, [2, 0], "post", "STATUS_FULL_TIME"), at(170)).find((e) => e.kind === "ft").send);
// Après prolongation : les paris se règlent sur le score à 90 minutes
const aet = [g("23'", "h", "Declan Rice"), g("105'", "a", "Erling Haaland", "", 3)];
ev = A.events(M, "live", live("120'", aet, [1, 1], "post", "STATUS_FINAL_AET"), at(140));
const fe = ev.find((e) => e.kind === "ft");
assert.deepEqual(fe.s90, [1, 0]);
assert.ok(fe.aet);
msg = A.message(M, fe, "fr", true);
assert.equal(msg.title, "Fin du match : Arsenal 1-1 Manchester City (après prolongation)");
assert.equal(msg.body, "Paris du match : 1 gagné sur 2 (corners et cartons réglés plus tard).");
// Match reporté : rien
assert.deepEqual(A.events(M, "live", live("0'", [], [0, 0], "post", "STATUS_POSTPONED"), at(0)), []);
// Pas encore commencé : rien
assert.deepEqual(A.events(M, "live", live("0'", [], [0, 0], "pre", "STATUS_SCHEDULED"), at(-2)), []);

console.log("alertes : tous les tests sont passés");
