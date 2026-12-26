"""Carnet « Mes paris » (05/12/2026) : scores publiés pour le règlement, règles de app.js, table Supabase."""
from __future__ import annotations

import itertools
import json
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import pytest

from probalis.site import build, picks

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "probalis" / "site"
MIGRATION = ROOT / "supabase" / "migrations" / "20261205130000_carnet_paris.sql"
ALERTS = ROOT / "supabase" / "functions" / "alerts"


def test_results_data_keeps_recent_scores_void_and_missing_stats():
    now = datetime(2026, 12, 5, 12, 0, tzinfo=timezone.utc)
    hist = {"days": {
        "2026-11-01": {"matches": {"old": {"score": [1, 0]}}},                     # plus de 21 jours : pas publié
        "2026-12-03": {"matches": {"a": {"score": [2, 1], "st": {"corners": [6, 4], "cards": [2, 3]}},
                                   "b": {"score": [0, 0], "nost": True},
                                   "c": {"void": True},
                                   "d": {}}},                                       # pas encore joué
        "2026-12-04": {"matches": {"e": {"score": [3, 3], "st": {"corners": [5, 5]}}}},
    }}
    out = build._results_data(hist, now)
    assert out["m"] == {"a": [2, 1, 6, 4, 2, 3], "b": [0, 0, None, None, None, None], "e": [3, 3, 5, 5, None, None]}
    assert out["v"] == ["c"] and out["n"] == ["b"]
    assert "old" not in out["m"] and "d" not in out["m"]
    assert out["built"].startswith("2026-12-05T12:00")


def _book_calc() -> str:
    js = (SITE / "static" / "app.js").read_text(encoding="utf-8")
    return re.search(r"// <book-calc>.*?\n(.*?)// </book-calc>", js, re.S).group(1)


@pytest.mark.skipif(not shutil.which("node"), reason="node absent")
def test_app_js_settles_like_python():
    """Le règlement du carnet dans app.js donne les mêmes résultats que picks.settle (et les corners/cartons
    comme verdicts.settle : total des deux équipes) ; le coupon suit picks.coupon_result."""
    legs = []
    for key, line, sels in picks.STANDARD + picks.COUNTS + (("dnb", None, ("1", "2")),):
        legs += [{"mid": "m", "key": key, "line": line, "sel": s} for s in sels]
    scores = [(h, a) for h in range(5) for a in range(5)]
    counts = [(4, 3, 1, 1), (6, 5, 3, 2), (2, 2, None, None)]
    cases = [(lg, sc, co) for lg in legs for sc in scores for co in counts]
    states = [list(c) for n in (1, 2, 3) for c in itertools.product(["won", "lost", "void", None, "nv"], repeat=n)]
    script = (_book_calc() + "\nvar cases = " + json.dumps(cases) + ", states = " + json.dumps(states) + ";\n"
              "console.log(JSON.stringify({ legs: cases.map(function (c) {"
              " var m = [c[1][0], c[1][1], c[2][0], c[2][1], c[2][2], c[2][3]];"
              " return legState(c[0], { m: { m: m }, v: {}, n: {} }); }),"
              " nost: cases.map(function (c) {"
              " var m = [c[1][0], c[1][1], c[2][0], c[2][1], c[2][2], c[2][3]];"
              " return legState(c[0], { m: { m: m }, v: {}, n: { m: 1 } }); }),"
              " coupons: states.map(couponState),"
              " none: legState(cases[0][0], { m: {}, v: {}, n: {} }), voided: legState(cases[0][0], { m: {}, v: { m: 1 }, n: {} }) }));")
    out = json.loads(subprocess.run(["node"], input=script, capture_output=True, text=True, check=True,
                                    encoding="utf-8").stdout)  # par l'entrée : la ligne de commande serait trop longue
    for (lg, (hg, ag), (ch, ca_, kh, ka)), got, nost in zip(cases, out["legs"], out["nost"]):
        if lg["key"] in ("co", "ca"):
            pair = (ch, ca_) if lg["key"] == "co" else (kh, ka)
            if None in pair:
                # pas encore là (environ 2 h après le match) ; « nv » seulement s'ils ne viendront jamais
                assert got is None and nost == "nv"
                continue
            assert nost == got
            over = sum(pair) > lg["line"]
            assert got == ("won" if over == (lg["sel"] == "over") else "lost"), (lg, pair)
        else:
            assert got == nost == picks.settle(lg["key"], lg["line"], lg["sel"], hg, ag), (lg, hg, ag)
    for st, got in zip(states, out["coupons"]):
        assert got == picks.coupon_result([None if s == "nv" else s for s in st]), st
    assert out["none"] is None and out["voided"] == "void"


def test_migration_keeps_each_member_to_their_own_slips():
    sql = MIGRATION.read_text(encoding="utf-8")
    assert "enable row level security" in sql
    for verb in ("select", "insert", "update", "delete"):
        assert re.search(rf"for {verb} to authenticated (using|with check) \(\(select auth\.uid\(\)\) = user_id\)", sql), verb
    assert "revoke all on public.slips from anon, authenticated" in sql
    assert "grant insert (legs, odds, stake, cur)" in sql            # user_id vient toujours de auth.uid()
    assert "user_id" not in re.search(r"grant update \(([^)]*)\)", sql).group(1)
    assert "on delete cascade" in sql                                 # compte supprimé : carnet supprimé
    assert "slips_full" in sql and ">= 500" in sql
    # Dépôt public : ni adresse de projet, ni clé, ni jeton
    assert not re.search(r"supabase\.co|eyJ[a-zA-Z0-9]|service_role|sk_live|@gmail", sql)


def test_ticket_page_and_texts_have_the_carnet():
    tpl = (SITE / "templates" / "ticket.html").read_text(encoding="utf-8")
    for needle in ('data-mode="book"', 'data-panel="book"', 'id="tk-play"', 'id="tk-play-odds"', 'id="tk-play-stake"', 'id="bk"'):
        assert needle in tpl, needle
    from probalis.site import i18n
    for lang in ("fr", "en"):
        js = i18n.js_strings(lang)
        for k in ("bk_saved", "bk_won", "bk_lost", "bk_void", "bk_pending", "bk_sum_title", "bk_manual", "bk_profit"):
            assert js.get(k), (lang, k)
        assert i18n.UI[lang]["mode_book"] and i18n.UI[lang]["play_btn"]


def _block(text: str) -> list[str]:
    m = re.search(r"// <book-calc>.*?\n(.*?)// </book-calc>", text, re.S)
    assert m, "bloc <book-calc> introuvable"
    return [line.strip() for line in m.group(1).splitlines() if line.strip()]


def test_server_settles_with_the_same_rules_as_the_app():
    """22/12/2026 : la fonction alerts règle aussi les coupons du carnet (un coupon jamais rouvert dans les 21 jours
    restait en attente pour toujours). Ses règles sont une copie exacte de celles de l'appli."""
    app = _block((SITE / "static" / "app.js").read_text(encoding="utf-8"))
    core = (ALERTS / "core.mjs").read_text(encoding="utf-8")
    assert _block(core) == app, "le bloc <book-calc> de core.mjs doit rester une copie exacte de celui de app.js"
    assert "export { legState, couponState };" in core


def test_server_settling_never_overwrites_and_runs_rarely():
    ts = (ALERTS / "index.ts").read_text(encoding="utf-8")
    fn = ts[ts.index("async function settleBook"):ts.index("Deno.serve(")]
    assert "slips?res=is.null&created_at=gte." in fn                          # seulement les coupons en attente, récents
    assert re.search(r'rest\("PATCH", `slips\?id=in\.\(.*?\)&res=is\.null`', fn)  # jamais un résultat donné à la main
    assert "slips_next" in fn and "BOOK_EVERY" in fn                         # au plus toutes les 30 minutes
    assert "if (dry) continue;" in fn                                        # l'essai n'écrit rien
    assert "/data/results.json" in fn
    body = ts[ts.index("Deno.serve("):]
    # Une panne du carnet n'empêche jamais les alertes, et il passe après le contrôle de la clé
    assert body.index("allowed(req)") < body.index("settleBook(now, dry)")
    assert re.search(r"try \{\s*book = await settleBook\(now, dry\);\s*\} catch", body)



def test_results_data_has_basket_scores():
    """23/12/2026 : scores du basket dans results.json (« b ») pour régler les coupons de basket du carnet."""
    now = datetime(2026, 12, 23, 12, 0, tzinfo=timezone.utc)
    bhist = {"matches": {
        "nba-1": {"league": "NBA", "kickoff": "2026-12-23T00:00Z", "home": "A", "away": "B", "score": [109, 102],
                  "hq": [29, 25, 24, 31], "aq": [21, 35, 27, 19]},
        "ncaa-2": {"league": "NCAA", "kickoff": "2026-12-22T19:00Z", "home": "C", "away": "D", "score": [70, 60],
                   "hq": [30, 40], "aq": [28, 32]},
        "eul-3": {"league": "EUL", "kickoff": "2026-12-22T19:00Z", "home": "E", "away": "F", "score": [80, 78]},
        "nba-4": {"league": "NBA", "kickoff": "2026-12-22T19:00Z", "home": "G", "away": "H", "void": True},
        "nba-5": {"league": "NBA", "kickoff": "2026-11-01T19:00Z", "home": "I", "away": "J", "score": [1, 0]},
        "nba-6": {"league": "NBA", "kickoff": "2026-12-24T01:00Z", "home": "K", "away": "L"}}}
    out = build._results_data({"days": {}}, now, bhist)
    assert out["b"] == {"nba-1": [109, 102, 54, 56], "ncaa-2": [70, 60, 30, 28], "eul-3": [80, 78, None, None]}
    assert out["v"] == ["nba-4"]


@pytest.mark.skipif(not shutil.which("node"), reason="node absent")
def test_app_js_settles_basket_like_python():
    """Les paris de basket du carnet sont réglés dans app.js comme basket/markets.settle (ligne exacte : remboursé ;
    1re mi-temps inconnue : remboursé, comme l'historique du basket)."""
    from probalis.basket.data import Game
    from probalis.basket.markets import settle as bsettle
    legs = [{"mid": "m", "key": "bk_ml", "line": None, "sel": s} for s in ("1", "2")]
    for key, lines in (("bk_hc", (-6.5, -5.0, 3.5)), ("bk_ou", (150.5, 152.0)), ("bk_tt1", (80.5, 81.0)),
                       ("bk_tt2", (70.5, 71.0)), ("bk_ou_1h", (75.5, 76.0))):
        sels = ("1", "2") if key == "bk_hc" else ("over", "under")
        legs += [{"mid": "m", "key": key, "line": ln, "sel": s} for ln in lines for s in sels]
    games = [(81, 71, [20, 18, 20, 23], [17, 20, 16, 18]), (76, 76, [], []), (70, 81, [10, 66], [40, 41]),
             (86, 66, [19, 19, 19, 19], [17, 17, 16, 16])]
    cases = [(lg, g) for lg in legs for g in games]
    script = (_book_calc() + "\nvar cases = " + json.dumps(cases) + ";\n"
              "console.log(JSON.stringify(cases.map(function (c) { var g = c[1], k = g[2].length ? (g[2].length === 2 ? 1 : 2) : 0;"
              " var h1 = k ? [g[2].slice(0, k).reduce(function (a, b) { return a + b; }, 0),"
              " g[3].slice(0, k).reduce(function (a, b) { return a + b; }, 0)] : [null, null];"
              " return legState(c[0], { m: {}, b: { m: [g[0], g[1], h1[0], h1[1]] }, v: {}, n: {} }); })));")
    out = json.loads(subprocess.run(["node"], input=script, capture_output=True, text=True, check=True,
                                    encoding="utf-8").stdout)
    for (lg, (hs, as_, hq, aq)), got in zip(cases, out):
        league = "NCAA" if len(hq) == 2 else "NBA"
        g = Game(league, "m", "2026-12-23T00:00Z", 0, "", "A", "B", played=True, hs=hs, as_=as_, hq=hq, aq=aq)
        r = bsettle(lg["key"], lg["sel"], lg["line"], g)
        want = "void" if r is None else ("won" if r else "lost")
        assert got == want, (lg, hs, as_, hq, aq)


def test_ticket_has_no_match_limit():
    """Demande du 25/12/2026 : nombre de matchs illimité dans un ticket (appli, générateur et carnet)."""
    js = (SITE / "static" / "app.js").read_text(encoding="utf-8")
    assert "MAX_LEGS" not in js and "tk_full" not in js
    tpl = (SITE / "templates" / "ticket.html").read_text(encoding="utf-8")
    assert re.search(r'<input id="gg-n"[^>]*inputmode="numeric"', tpl)
    # La dernière règle posée sur slips.legs ne compte plus les paris
    rules = [sql for f in sorted((ROOT / "supabase" / "migrations").glob("*.sql"))
             if "constraint slips_legs_check" in (sql := f.read_text(encoding="utf-8"))]
    assert "jsonb_array_length(legs) >= 1" in rules[-1] and "between 1 and" not in rules[-1]
    from probalis.site import i18n
    for lang in ("fr", "en"):
        strings = i18n.js_strings(lang)
        assert strings["tk_times_low"] and strings["tk_explain_low"]


def test_slip_can_be_edited():
    """Demande du 26/12/2026 : un coupon gardé dans le carnet peut être modifié (ajouter ou retirer des matchs)."""
    js = (SITE / "static" / "app.js").read_text(encoding="utf-8")
    assert "data-edit=" in js and "pb-bk-edit" in js
    # Les matchs déjà commencés restent ; un coupon réglé ne se modifie plus
    assert "keep: keep" in js and "T.bk_edit_done" in js
    tpl = (SITE / "templates" / "ticket.html").read_text(encoding="utf-8")
    assert 'id="tk-edit"' in tpl and 'id="tk-edit-save"' in tpl and 'id="tk-edit-cancel"' in tpl
    # La base laisse le membre changer les paris de ses propres coupons
    sql = "".join(f.read_text(encoding="utf-8") for f in sorted((ROOT / "supabase" / "migrations").glob("*.sql")))
    assert "grant update (legs) on public.slips to authenticated" in sql
    from probalis.site import i18n
    for lang in ("fr", "en"):
        s, ui = i18n.js_strings(lang), i18n.UI[lang]
        assert s["bk_edit"] and s["bk_edit_on"] and s["bk_edited"] and ui["edit_save"] and ui["edit_cancel"]


def test_carnet_suivi_du_mois():
    """Demande du 26/12/2026 : filtrer, partager, rejouer, nommer un coupon, et suivre ses paris mois par mois
    (dépensé, récupéré, bénéfice, rendement, budget, 6 derniers mois, risque du coupon)."""
    js = (SITE / "static" / "app.js").read_text(encoding="utf-8")
    for bit in ("data-filter=", "data-share=", "data-replay=", "data-month=", "pb-budget", "bkm-bud-save", "monthHtml"):
        assert bit in js, bit
    assert "name" in js.split("var SLIP_COLS = ")[1].split(";")[0]
    tpl = (SITE / "templates" / "ticket.html").read_text(encoding="utf-8")
    assert 'id="tk-play-name"' in tpl and 'maxlength="40"' in tpl
    sql = "".join(f.read_text(encoding="utf-8") for f in sorted((ROOT / "supabase" / "migrations").glob("*.sql")))
    assert "add column if not exists name text" in sql and "grant insert (name)" in sql and "grant update (name)" in sql
    from probalis.site import i18n
    for lang in ("fr", "en"):
        s = i18n.js_strings(lang)
        for k in ("bk_m_title", "bk_m_profit", "bk_m_spent", "bk_b_over", "bk_risk_low", "bk_f_won", "bk_replay", "bk_share"):
            assert s[k], (lang, k)
