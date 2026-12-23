"""Basket : lecture des sources, lecture des cotes, loi des scores, règlement des paris."""
from datetime import date, datetime, timezone

import pytest

from probalis.basket import data
from probalis.basket.markets import settle
from probalis.basket.leagues import EUC, EUL, NBA, NCAA, season_of
from probalis.basket.markets import markets, score_laws
from probalis.basket.model import Expect, Params, expect, fit, market_view, tie_chance
from probalis.basket.odds import consensus


def _espn_event(**kw):
    e = {"id": "401", "date": "2026-12-23T00:30Z", "season": {"year": 2027, "type": 2},
         "status": {"type": {"completed": True, "name": "STATUS_FINAL_OT"}},
         "competitions": [{"neutralSite": False, "competitors": [
             {"homeAway": "home", "score": "120", "team": {"displayName": "Boston Celtics", "logo": "b.png"},
              "linescores": [{"value": 30}, {"value": 25}, {"value": 28}, {"value": 25}, {"value": 12}]},
             {"homeAway": "away", "score": "115", "team": {"displayName": "Portland Trail Blazers", "logo": "p.png"},
              "linescores": [{"value": 27}, {"value": 30}, {"value": 26}, {"value": 25}, {"value": 7}]}]}]}
    e.update(kw)
    return e


def test_espn_game_with_overtime():
    [g] = data._espn_games(NBA, {"events": [_espn_event()]})
    assert (g.home, g.away, g.hs, g.as_) == ("Boston Celtics", "Portland Trail Blazers", 120, 115)
    assert g.season == 2026 and g.phase == "RS" and g.played
    assert g.reg == (108, 108) and g.ot == 1 and g.half == (55, 57)


def _ncaa_event(eid="501", home_conf="7", away_conf="8"):
    """Match NCAA : deux mi-temps de 20 minutes, puis une prolongation."""
    return {"id": eid, "date": "2025-12-06T17:00Z", "season": {"year": 2026, "type": 2},
            "status": {"type": {"completed": True, "name": "STATUS_FINAL_OT"}},
            "competitions": [{"neutralSite": True, "competitors": [
                {"homeAway": "home", "score": "80", "team": {"displayName": "Purdue Boilermakers", "conferenceId": home_conf},
                 "linescores": [{"value": 31}, {"value": 40}, {"value": 9}]},
                {"homeAway": "away", "score": "76", "team": {"displayName": "Iowa State Cyclones", "conferenceId": away_conf},
                 "linescores": [{"value": 35}, {"value": 36}, {"value": 5}]}]}]}


def test_ncaa_two_halves_and_division_one_only():
    games = data._espn_games(NCAA, {"events": [_ncaa_event(), _ncaa_event("502", away_conf=None)]})
    [g] = games  # le 2e match oppose une équipe hors 1re division (sans conférence) : écarté
    assert g.league == "NCAA" and g.season == 2025 and g.neutral and g.periods == 2
    assert g.reg == (71, 71) and g.ot == 1 and g.half == (31, 35)
    assert settle("bk_1x2", "X", None, g) == 1.0 and settle("bk_ml", "1", None, g) == 1.0
    assert settle("bk_ou_1h", "under", 66.5, g) == 1.0  # 1re mi-temps = 1re des deux mi-temps (31 + 35)
    # La NBA garde ses quatre quart-temps
    assert data.Game("NBA", "1", "2026-12-23T00:30Z", 2026, "RS", "A", "B", played=True, hs=1, as_=0,
                     hq=[1, 1, 1, 1], aq=[1, 1, 1, 0]).half == (2, 2)


def test_euroleague_and_eurocup_from_same_site():
    assert EUC.source == EUL.source == "euroleague" and (EUL.ref, EUC.ref) == ("E", "U")
    assert EUC.odds == "none" and EUC.minutes == EUL.minutes == 40 and NBA.minutes == 48


def test_espn_skips_preseason_and_keeps_future_games_empty():
    pre = _espn_event(season={"year": 2027, "type": 1})
    fut = _espn_event(id="402", status={"type": {"completed": False, "name": "STATUS_SCHEDULED"}})
    games = data._espn_games(NBA, {"events": [pre, fut]})
    assert [g.id for g in games] == ["402"]
    assert not games[0].played and games[0].hs is None and games[0].hq == []


def test_espn_odds_skip_live_and_convert_american():
    raw = {"items": [
        {"provider": {"name": "ESPN Bet - Live Odds"}, "spread": -2.5, "overUnder": 230},
        {"provider": {"name": "DraftKings"}, "spread": -8.5, "overUnder": 224.5, "overOdds": -110, "underOdds": -110,
         "homeTeamOdds": {"moneyLine": -380, "spreadOdds": -115}, "awayTeamOdds": {"moneyLine": 290, "spreadOdds": -105}}]}
    o = data._espn_odds(raw)
    assert o["book"] == "DraftKings" and o["spread"] == -8.5 and o["total"] == 224.5
    assert o["ml_h"] == pytest.approx(1.2632, abs=1e-3) and o["ml_a"] == pytest.approx(3.9)
    assert o["over"] == pytest.approx(1.9091, abs=1e-3)


def test_euroleague_game_final_four_neutral():
    raw = {"data": [{"identifier": "E2025_406", "utcDate": "2026-05-22T16:00:00Z", "played": True,
                     "phaseType": {"code": "FF"}, "isNeutralVenue": False,
                     "local": {"club": {"name": "Real Madrid", "images": {"crest": "rm.png"}}, "score": 90,
                               "partials": {"partials1": 20, "partials2": 25, "partials3": 20, "partials4": 15,
                                            "extraPeriods": {"1": 10}}},
                     "road": {"club": {"name": "Fenerbahce"}, "score": 87,
                              "partials": {"partials1": 22, "partials2": 18, "partials3": 25, "partials4": 15,
                                           "extraPeriods": {"1": 7}}}}]}
    [g] = data._el_games(EUL, 2025, raw)
    assert g.neutral and g.phase == "FF" and g.reg == (80, 80) and g.ot == 1 and g.home_logo == "rm.png"


def test_season_of():
    assert season_of(date(2026, 12, 22)) == 2026 and season_of(date(2027, 4, 1)) == 2026
    assert season_of(date(2026, 8, 1)) == 2025


def test_market_view_reads_spread_and_total():
    p = Params()
    mu, tau = market_view({"spread": -6.5, "spread_h": 1.91, "spread_a": 1.91, "total": 220.5,
                           "over": 1.91, "under": 1.91}, p)
    assert mu == pytest.approx(6.5) and tau == pytest.approx(220.5)
    mu, _ = market_view({"ml_h": 1.5, "ml_a": 2.7}, p)
    assert mu > 3  # favori à domicile sans handicap : écart déduit du vainqueur


def test_markets_are_coherent():
    p = Params(tie_boost=1.5)
    e = Expect(5.0, 218.0, 12.0, 17.0, "market")
    R, F, _ = score_laws(e, p)
    assert R.sum() == pytest.approx(1) and F.sum() == pytest.approx(1)
    assert F.diagonal().sum() == pytest.approx(0, abs=1e-9)  # jamais d'égalité au score final
    ms = {(m.key, m.line): m for m in markets(e, p)}
    for m in ms.values():
        assert sum(o.prob for o in m.selections.values()) == pytest.approx(1, abs=1e-6)
    ml, x = ms[("bk_ml", None)].selections, ms[("bk_1x2", None)].selections
    assert ml["1"].prob > x["1"].prob  # les prolongations ajoutent des victoires
    assert x["X"].prob == pytest.approx(tie_chance(5.0, 12.0, 1.5), abs=0.004)
    hcs = sorted((k[1], m.selections["1"].prob) for k, m in ms.items() if k[0] == "bk_hc")
    assert all(a[1] < b[1] for a, b in zip(hcs, hcs[1:]))  # plus la ligne est haute, plus il est facile de couvrir


def test_expect_blends_market_and_model():
    class R:
        def margin(self, *a, **k):
            return 2.0

        def total(self, *a, **k):
            return 210.0
    p = Params(w_m=0.75, w_t=0.5)
    e = expect(R(), "A", "B", False, {"spread": -10.0, "spread_h": 1.9, "spread_a": 1.9, "total": 230.0,
                                       "over": 1.9, "under": 1.9}, p)
    assert e.mu == pytest.approx(0.75 * 10 + 0.25 * 2) and e.source == "market"
    assert 210 < e.tau < 230
    e2 = expect(R(), "A", "B", False, None, p)
    assert (e2.mu, e2.tau, e2.source) == (2.0, 210.0, "model")


def test_fit_finds_the_stronger_team():
    games = []
    for i in range(60):
        d = datetime(2026, 11, 1 + i % 28, 1, tzinfo=timezone.utc).isoformat()
        h, a = ("A", "B") if i % 2 else ("B", "A")
        hs, as_ = (110, 100) if h == "A" else (100, 106)
        games.append(data.Game("NBA", str(i), d, 2026, "RS", h, a, played=True, hs=hs, as_=as_,
                               hq=[hs // 4] * 3 + [hs - 3 * (hs // 4)], aq=[as_ // 4] * 3 + [as_ - 3 * (as_ // 4)]))
    r = fit(games, date(2026, 12, 1), Params())
    assert r.power("A") > r.power("B") and r.margin("A", "B") > 0


def test_settle():
    g = data.Game("NBA", "1", "2026-12-23T00:30Z", 2026, "RS", "A", "B", played=True, hs=120, as_=115,
                  hq=[30, 25, 28, 25, 12], aq=[27, 30, 26, 25, 7])
    assert settle("bk_ml", "1", None, g) == 1 and settle("bk_1x2", "X", None, g) == 1
    assert settle("bk_hc", "1", -4.5, g) == 1 and settle("bk_hc", "1", -5.0, g) is None
    assert settle("bk_ou", "over", 234.5, g) == 1 and settle("bk_oe", "odd", None, g) == 1
    assert settle("bk_1x2_1h", "2", None, g) == 1 and settle("bk_tt2", "under", 115.5, g) == 1


def test_oddsapi_consensus_main_total_line():
    e = {"home_team": "Real Madrid", "away_team": "Olympiacos", "bookmakers": [
        {"markets": [{"key": "h2h", "outcomes": [{"name": "Real Madrid", "price": 1.6}, {"name": "Olympiacos", "price": 2.4}]},
                     {"key": "totals", "outcomes": [{"name": "Over", "point": 165.5, "price": 1.9},
                                                    {"name": "Under", "point": 165.5, "price": 1.9}]}]},
        {"markets": [{"key": "h2h", "outcomes": [{"name": "Real Madrid", "price": 1.7}, {"name": "Olympiacos", "price": 2.2}]},
                     {"key": "totals", "outcomes": [{"name": "Over", "point": 165.5, "price": 1.85},
                                                    {"name": "Under", "point": 165.5, "price": 1.95}]}]}]}
    c = consensus(e)
    assert c["ml_h"] == pytest.approx(1.65) and c["total"] == 165.5 and c["over"] == pytest.approx(1.875)
