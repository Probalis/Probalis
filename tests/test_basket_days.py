"""Paris du jour du basket par niveau (23/12/2026) : Prudent, Équilibré, Audacieux et coupons, comme au foot.
Listes figées le jour même, réglées avec le score final, et seuls les paris réglés sont publiés."""
from datetime import datetime, timezone

from probalis.basket import days as bdays
from probalis.basket import history as bh
from probalis.basket.markets import markets, picks
from probalis.basket.model import Expect, Params
from probalis.core.names import clean_team
from probalis.site import picks as fpicks

NOW = datetime(2026, 12, 23, 8, 0, tzinfo=timezone.utc)
TEAMS = [("Boston Celtics", "Portland Trail Blazers"), ("Miami Heat", "Utah Jazz"), ("Denver Nuggets", "Chicago Bulls"),
         ("Real Madrid", "Paris Basketball"), ("Fenerbahce Istanbul", "ALBA Berlin"), ("Duke Blue Devils", "Ohio State")]


def _game(i: int, league: str, margin: float, total: float, ko: str = "2026-12-23T19:30Z", source: str = "market"):
    h, a = TEAMS[i]
    ms = [m.to_dict() for m in markets(Expect(margin, total, 12.5, 17.0, source), Params())]
    return {"id": f"g{i}", "sport": "basket", "slug": f"basket-2026-12-23-g{i}", "league": league, "kickoff": ko,
            "source": source, "home": {"name": h, "logo": None}, "away": {"name": a, "logo": None},
            "markets": ms, "picks": picks(ms)}


def _day():
    return [_game(0, "NBA", 7.0, 224.0), _game(1, "NBA", 2.0, 216.0), _game(2, "NBA", -3.5, 230.0),
            _game(3, "EUL", 5.0, 164.0), _game(4, "EUL", 1.0, 158.0), _game(5, "NCAA", 9.0, 146.0, source="model")]


def test_tiers_stay_in_their_range_one_bet_per_match():
    ms = _day()
    for tier, (lo, hi) in fpicks.TIERS.items():
        lst = bdays.tier_picks(ms, tier)
        assert 1 <= len(lst) <= fpicks.N_PICKS
        assert all(lo <= c["p"] <= hi for c in lst)
        assert len({c["mid"] for c in lst}) == len(lst)  # un seul pari par match
        assert [c["p"] for c in lst] == sorted((c["p"] for c in lst), reverse=True)
        assert all(c["key"] in bdays.KEYS for c in lst)


def test_started_matches_are_left_out():
    ms = _day()
    ms[0]["kickoff"] = "2026-12-23T07:00Z"  # déjà commencé à 8 h
    assert all(c["mid"] != "g0" for t in fpicks.TIERS for c in bdays.tier_picks(ms, t, after=NOW))


def test_coupons_target_2_3_5():
    cps = bdays.day_coupons(_day())
    assert cps and {cp["target"] for cp in cps} <= set(fpicks.COUPON_TARGETS)
    for cp in cps:
        assert len({c["mid"] for c in cp["legs"]}) == len(cp["legs"]) >= 2  # un pari par match
        assert abs(cp["book"] - cp["target"]) / cp["target"] < 0.35


def test_update_freezes_today_then_settles():
    h = bh.empty()
    ms = _day()
    assert bdays.update(h, ms, NOW) == 1
    e = h["days"]["2026-12-23"]
    assert e["frozen"] and e["eng"] == bdays.ENGINE and e["tiers"]["safe"]
    before = [c["id"] for c in e["tiers"]["safe"]]
    ms2 = [dict(m, markets=[]) for m in ms]  # nouvelles cotes dans la journée : la liste d'aujourd'hui ne bouge plus
    assert bdays.update(h, ms2, NOW) == 0 and [c["id"] for c in h["days"]["2026-12-23"]["tiers"]["safe"]] == before
    assert bh.public_copy(h, NOW)["days"]["2026-12-23"]["tiers"]["safe"] == []  # à venir : rien de publié
    for m in ms:  # tous les matchs finissent 100-90 pour l'équipe à domicile
        h["matches"][m["id"]] = {"id": m["id"], "score": [100, 90], "hq": [25] * 4, "aq": [22, 23, 22, 23]}
    bdays.settle(h)
    res = [c["res"] for lst in e["tiers"].values() for c in lst]
    assert res and all(r in ("won", "lost", "void") for r in res)
    pub = bh.public_copy(h, NOW)["days"]["2026-12-23"]
    assert len(pub["tiers"]["safe"]) == len(before) and "sealed" not in pub


def test_sponsor_names_are_removed():
    assert clean_team("Crvena Zvezda Meridianbet Belgrade") == "Crvena Zvezda Belgrade"
    assert clean_team("Real Madrid") == "Real Madrid"
    assert clean_team("Bet365") == "Bet365"  # rien ne resterait : on garde le nom


def test_type_filters_like_football():
    """23/12/2026 : filtres par type dans l'onglet Paris du basket (Vainqueur, Handicap, Points), comme au foot."""
    ms = _day()
    fam = bdays.fam_lists(ms, None)
    assert set(fam) == set(bdays.FILTERS) and set(fam["bpoints"]) == set(fpicks.TIERS)
    for f, fs in bdays.FILTERS.items():
        for tier, (lo, hi) in fpicks.TIERS.items():
            lst = fam[f][tier]
            assert all(bdays.FAMILY[c["key"]] in fs and lo <= c["p"] <= hi for c in lst), (f, tier)
            assert len({c["mid"] for c in lst}) == len(lst)
    assert any(fam["bpoints"][t] for t in fpicks.TIERS)
    h = bh.empty()
    bdays.update(h, ms, NOW)
    e = h["days"]["2026-12-23"]
    assert "fam" in e and all(c["mid"] in e["matches"] for f in e["fam"].values() for lst in f.values() for c in lst)
    assert bh.public_copy(h, NOW)["days"]["2026-12-23"]["fam"]["bpoints"]["safe"] == []  # à venir : rien de publié
    for m in ms:
        h["matches"][m["id"]] = {"id": m["id"], "score": [100, 90], "hq": [25] * 4, "aq": [22, 23, 22, 23]}
    bdays.settle(h)
    pub = bh.public_copy(h, NOW)["days"]["2026-12-23"]["fam"]
    assert all(c["res"] in ("won", "lost", "void") for f in pub.values() for lst in f.values() for c in lst)


def test_frozen_day_without_filters_gets_them_once():
    h = bh.empty()
    ms = _day()
    bdays.update(h, ms, NOW)
    e = h["days"]["2026-12-23"]
    del e["fam"]  # jour figé avant la mise en ligne des filtres
    safe = [c["id"] for c in e["tiers"]["safe"]]
    bdays.update(h, ms, NOW)
    assert "fam" in e and [c["id"] for c in e["tiers"]["safe"]] == safe  # rien d'autre ne bouge
