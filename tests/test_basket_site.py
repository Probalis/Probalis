"""Basket dans l'appli : textes des paris, historique (paris figés, réglés), fiche d'un match et chiffres protégés.
Depuis le 23/12/2026, le basket a les mêmes pages que le foot : Paris (niveaux, coupons) et Historique (bilan, analyses)."""
import json
from datetime import datetime, timezone

from jinja2 import Environment, FileSystemLoader, select_autoescape

from probalis.basket import history as bh
from probalis.basket.markets import markets, picks
from probalis.basket.model import Expect, Params
from probalis.site import basket_site as bs
from probalis.site import build, i18n
from probalis.site.icons import GOOGLE_G, icon, logo_mark
from probalis.site.lock import Locker

NOW = datetime(2026, 12, 22, 20, 0, tzinfo=timezone.utc)


def _match(slug="basket-2026-12-23-boston-celtics-portland-trail-blazers", ko="2026-12-23T00:30Z"):
    p = Params()
    ms = [m.to_dict() for m in markets(Expect(6.0, 220.0, 12.5, 17.0, "market"), p)]
    form = [{"res": "W", "score": "120-110", "vs": "Miami Heat", "home": True, "date": "2026-12-20", "ot": True}]
    return {"id": "nba-1", "sport": "basket", "slug": slug, "league": "NBA", "kickoff": ko, "round": "RS",
            "neutral": False, "source": "market",
            "home": {"name": "Boston Celtics", "logo": None, "record": [20, 8], "power": 5.0, "form": form},
            "away": {"name": "Portland Trail Blazers", "logo": None, "record": [8, 20], "power": -4.0, "form": []},
            "odds": {"book": "DraftKings", "spread": -8.5, "spread_h": 1.87, "spread_a": 1.95, "total": 224.5,
                     "over": 1.91, "under": 1.91, "ml_h": 1.26, "ml_a": 3.9},
            "expect": {"home_pts": 113.0, "away_pts": 107.0, "margin": 6.0, "total": 220.0},
            "markets": ms, "picks": picks(ms)}


def _env(lk):
    env = Environment(loader=FileSystemLoader(build.HERE / "templates"), autoescape=select_autoescape(["html"]),
                      trim_blocks=True, lstrip_blocks=True)
    env.globals.update(icon=icon, logo_mark=logo_mark, google_g=GOOGLE_G, lk=lk)
    return env


def _common(lang="fr"):
    return {"lang": lang, "t": i18n.UI[lang], "other_lang": "en", "version": "1", "generated": NOW,
            "generated_iso": NOW.isoformat(), "js": i18n.js_strings(lang), "cfg": {}, "site": {},
            "site_url": "https://probalis.pages.dev", "credit": "", "free_markets": [], "sports": build.SPORTS}


def test_labels():
    assert bs.selection_label("bk_hc", "1", -8.5, "fr", "Boston", "Portland") == "Boston −8,5"
    assert bs.selection_label("bk_hc", "2", -8.5, "fr", "Boston", "Portland") == "Portland +8,5"
    assert bs.selection_label("bk_ou", "over", 224.5, "en", "A", "B") == "Over 224.5 points"
    assert bs.selection_label("bk_1x2", "X", None, "fr", "A", "B") == "Égalité (prolongation)"
    assert bs.market_title("bk_tt2", 107.5, "fr", "A", "Portland") == "Points de Portland : 107,5"
    for lang in i18n.LANGS:  # textes ajoutés sans remplacer ceux du foot
        assert i18n.UI[lang]["sport_basket"] and i18n.UI[lang]["bk_hist_lead"] and i18n.UI[lang]["bk_bets_lead"]


def test_picks_are_sorted_and_near_72_percent():
    ps = _match()["picks"]
    assert [p["p"] for p in ps] == sorted((p["p"] for p in ps), reverse=True)
    assert all(0.58 <= p["p"] <= 0.88 for p in ps) and len(ps) == 4  # au plus 4 paris par match (ici le match en a assez pour 4)


def test_huge_favourite_is_not_a_pick():
    """NCAA : un favori à plus de 95 % ferait un pari à cote 1,0x ; on propose alors le handicap, pas le vainqueur."""
    ms = [m.to_dict() for m in markets(Expect(30.0, 150.0, 11.0, 17.0, "market"), Params(game_min=40.0))]
    ml = next(m for m in ms if m["key"] == "bk_ml")
    assert max(v["p"] for v in ml["sel"].values()) > 0.95
    ps = picks(ms)
    assert ps and all(p["k"] != "bk_ml" and 0.58 <= p["p"] <= 0.88 for p in ps)
    assert "bk_hc" in [p["k"] for p in ps]


def test_history_freezes_settles_and_hides_upcoming():
    h = bh.empty()
    m = _match()
    assert bh.update(h, [m], NOW) == 1
    assert bh.public_copy(h, NOW)["matches"] == {}  # paris à venir : réservés au Premium
    later = datetime(2026, 12, 23, 1, 0, tzinfo=timezone.utc)
    m2 = dict(m, picks=[{"k": "bk_ml", "s": "2", "l": None, "p": 0.9}])
    assert bh.update(h, [m2], later) == 0  # match commencé : paris figés
    assert h["matches"]["nba-1"]["picks"][0]["s"] == m["picks"][0]["s"]
    done = datetime(2026, 12, 23, 4, 0, tzinfo=timezone.utc)
    res = {"nba-1": {"hs": 118, "as": 104, "hq": [30, 28, 30, 30], "aq": [25, 27, 26, 26]}}
    assert bh.settle(h, res, done) == 1
    rec = h["matches"]["nba-1"]
    assert rec["score"] == [118, 104] and all(p.get("r") in ("won", "lost", None) for p in rec["picks"])
    assert "nba-1" in bh.public_copy(h, done)["matches"]
    old = {"version": 1, "matches": {"nba-1": dict(rec, score=None, at="2026-12-22T19:00:00+00:00")}}
    assert bh.merge(old, h)["matches"]["nba-1"]["score"] == [118, 104]  # la version réglée l'emporte
    an = bs.analyses_view(h, done, "fr", {m["slug"]})  # bloc « Analyses » de l'Historique du basket
    mt = an["tabs"][0]["leagues"][0]["matches"][0]
    assert mt["status"] == "done" and mt["slug"] == m["slug"] and mt["rows"][0]["best"]
    assert mt["n"] == len([p for p in rec["picks"] if p.get("r")]) and an["tabs"][0]["sum"]["n"] == mt["n"]


def test_match_page_numbers_are_locked():
    lk = Locker()
    env = _env(lk)
    v = bs.match_view(_match(), "fr")
    lk.start(f"fr/match/{v['slug']}")
    html = env.get_template("match_basket.html").render(**_common(), page="matches", m=v, root="../",
                                                       path=f"match/{v['slug']}.html")
    assert 'id="free-card"' in html and "Boston Celtics" in html and "Saison : 20 V – 8 D" in html
    assert v["top"]["pct"] not in html  # la chance du pari le plus sûr n'est pas dans la page publique
    assert "1,26" in html and "DraftKings" not in html  # vraies cotes : publiques, sans nommer le bookmaker
    blocks = lk.by_match()[v["slug"]][f"fr/match/{v['slug']}"]
    assert any(v["top"]["pct"] in b for b in blocks.values())
    assert [g["key"] for g in v["groups"]] == ["bmain", "bhandicap", "bpoints", "bteam", "bhalf"]


def test_past_page_is_public():
    h = bh.empty()
    bh.update(h, [_match()], NOW)
    bh.settle(h, {"nba-1": {"hs": 100, "as": 110, "hq": [25, 25, 25, 25], "aq": [30, 30, 25, 25]}},
              datetime(2026, 12, 23, 6, 0, tzinfo=timezone.utc))
    lk = Locker()
    pv = bs.past_view(h["matches"]["nba-1"], "en")
    lk.start("en/match/x")
    html = _env(lk).get_template("match_basket.html").render(**_common("en"), page="matches", m=pv, root="../",
                                                            path="match/x.html")
    assert "100–110" in html and "Final" in html and pv["top"]["pct"] in html and "free-card" not in html
    assert lk.all_of("en/match/x") == {}


def test_write_pages(tmp_path):
    """Liste des matchs de basket, fiche à venir et fiche d'un match terminé, écrites comme pendant la construction."""
    lk = Locker()
    (tmp_path / "match").mkdir()
    h = bh.empty()
    old = _match(slug="basket-2026-12-20-a-b", ko="2026-12-20T00:30Z")
    old["id"] = "nba-0"
    bh.update(h, [old], datetime(2026, 12, 19, tzinfo=timezone.utc))
    bh.settle(h, {"nba-0": {"hs": 99, "as": 98, "hq": [25] * 4, "aq": [24, 25, 25, 24]}}, NOW)
    written = bs.write_pages(_env(lk), lk, {**_common(), "n_foot": 12}, "fr", tmp_path, {"matches": [_match()]}, h, NOW)
    assert written == {"basket-2026-12-23-boston-celtics-portland-trail-blazers", "basket-2026-12-20-a-b"}
    page = (tmp_path / "basket.html").read_text(encoding="utf-8")
    assert 'data-store="b"' in page and 'href="basket.html" aria-current="page"' in page
    assert "<small>12</small>" in page and "Les matchs de basket" in page and "1,26" in page
    assert "lg-fav" not in page  # pas d'étoile « championnat favori » pour le basket (alertes : foot seulement)
    assert "99–98" in (tmp_path / "match" / "basket-2026-12-20-a-b.html").read_text(encoding="utf-8")


def test_ticket_compare_and_add_like_football():
    """23/12/2026 : matchs de basket dans le constructeur de coupons (onglet Ticket), « Compare ta cote » et
    « Ajouter au ticket » sur la fiche, bouton d'ajout sur les cartes de l'onglet Paris."""
    m = _match(ko="2026-12-24T00:30Z")
    tm = bs.ticket_match(m, "fr")
    assert tm["sp"] == "b" and tm["id"] == "nba-1" and tm["lc"] == "NBA" and tm["k"].endswith("+00:00")
    assert tm["h"] == "Boston Celtics" and len(tm["hc"]) == 3 and tm["e"] == 1
    keys = {c[0] for c in tm["c"]}
    assert keys <= set(bs.bdays.KEYS) and "bk_ml" in keys
    assert all(0 < c[3] < 1 and c[4] > 1 and c[5] and c[6] for c in tm["c"])
    assert "DraftKings" not in json.dumps(tm)
    assert bs.ticket_matches({"matches": [m]}, "fr", NOW) == [tm]
    assert bs.ticket_matches({"matches": [_match(ko="2026-12-22T19:30Z")]}, "fr", NOW) == []  # déjà commencé
    cv = bs.compare_view(m, "fr")
    assert cv["default"] == "bk_ml|None|1" and cv["default"] in cv["items"]  # Boston favori
    assert all(o["id"] in cv["items"] for g in cv["groups"] for o in g["opts"])
    assert all(k.split("|")[0] in bs.bdays.KEYS for k in cv["items"])
    c = {"id": "nba-1|bk_ml|None|1", "mid": "nba-1", "key": "bk_ml", "line": None, "sel": "1", "p": 0.72, "fair": 1.39}
    mt = {"home": {"name": "Boston Celtics", "logo": None}, "away": {"name": "Portland Trail Blazers", "logo": None},
          "kickoff": "2026-12-24T00:30Z", "slug": m["slug"], "league": "NBA"}
    add = bs.pick_view(c, mt, "fr", {m["slug"]})["add"]
    assert add["key"] == "bk_ml" and add["mid"] == "nba-1" and add["l"] and add["m"] and add["s"] == m["slug"]


def test_live_refs_and_alerts():
    """23/12/2026 : direct (relais /live/bk/) et alertes du basket (cloche, équipes suivies)."""
    assert bs.live_ref("nba-401910169", "2026-12-23T00:30Z") == "nba/401910169/20261222"  # jour de New York
    assert bs.live_ref("eul-E2026_187", "2026-12-23T16:00Z") == "eul/8120260187/20261223"
    assert bs.live_ref("euc-U2026_45", "2026-12-23T18:00Z") == "euc/8220260045/20261223"
    assert bs.live_ref("eul-U2026_45", "2026-12-23T18:00Z") is None
    m = _match(ko="2026-12-23T00:30Z")
    v = bs.match_view(m, "fr")
    assert v["bk"] == "nba/1/20261222" or v["bk"] is None  # n° d'essai trop court : pas de direct
    m["id"] = "nba-401910169"
    al = bs.alerts_matches({"matches": [m]}, NOW, (4, 30))
    assert len(al) == 1
    a = al[0]
    assert a["e"] == "nba/401910169" and a["bd"] == "20261222" and a["sp"] == "b" and a["l"] == "NBA"
    assert a["h"] == "Boston Celtics" and a["k"] == "2026-12-23T00:30:00+00:00"
    assert 1 <= len(a["pk"]) <= 4 and all(p[3] == 1 and p[4]["fr"] and p[4]["en"] for p in a["pk"])
    assert a["top"]["fr"].endswith("%") and "DraftKings" not in json.dumps(a)
    assert bs.alerts_matches({"matches": [m]}, datetime(2026, 12, 25, tzinfo=timezone.utc), (4, 30)) == []  # trop tard
    v = bs.match_view(m, "fr")
    assert v["bk"] == "nba/401910169/20261222"
