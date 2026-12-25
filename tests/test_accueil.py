"""Accueil du nouveau design (23/12/2026) : « Notre forme · 7 jours », tickets du jour sous cadenas, prochain match."""
from datetime import datetime, timezone

from probalis.basket import days as bdays
from probalis.basket import history as bh
from probalis.site import basket_site as bs
from probalis.site import build, i18n
from probalis.site.lock import Locker

from test_basket_site import _common, _env, _match


def _hist(results: dict[str, str]) -> dict:
    """Historique minimal : pour chaque jour, les paris « Prudent » (V gagné, X perdu, . en attente)."""
    days = {}
    for day, rs in results.items():
        safe = [{"id": f"{day}-{i}", "mid": "m", "key": "1x2", "line": None, "sel": "1", "p": 0.8, "fair": 1.25,
                 "res": {"V": "won", "X": "lost", ".": None}[r]} for i, r in enumerate(rs)]
        days[day] = {"tiers": {"safe": safe, "balanced": [], "bold": []}, "matches": {}}
    return {"days": days}


def test_forme_counts_the_7_days_before_today():
    h = _hist({"2026-12-15": "XXXX",            # 8 jours avant : hors de la fenêtre
               "2026-12-16": "V", "2026-12-17": "VXVXV", "2026-12-18": "VXVVV", "2026-12-19": "VVVVV",
               "2026-12-20": "VVXVX", "2026-12-23": "VV."})  # aujourd'hui : pas encore compté
    f = build._forme(h, "2026-12-23", "fr")
    assert (f["won"], f["n"]) == (16, 21)
    assert f["rate"] == "76\u00a0% réussis"
    assert f["verdict"] == "un peu sous nos 80\u00a0% annoncés"  # 76 % contre 80 % annoncés : on le dit
    # toujours les 7 jours jusqu'à hier, jours sans pari dits en clair (25/12/2026)
    assert f["cap"] == ("Un point par pari « Prudent » du foot, du Mer. 16 déc. au Mar. 22 déc. "
                        "Aucun pari le Lun. 21 déc. et Mar. 22 déc. (trop peu de matchs fiables).")
    dots = [d for day in f["days"] for d in day["dots"]]
    assert [d["i"] for d in dots] == list(range(21)) and sum(d["lost"] for d in dots) == 5


def test_forme_honest_verdicts_and_too_few_bets():
    assert build._forme(_hist({"2026-12-22": "VV"}), "2026-12-23", "fr") is None  # moins de 3 paris : rien
    up = build._forme(_hist({"2026-12-22": "VVVVV"}), "2026-12-23", "en")
    assert up["verdict"] == "above our 80% forecast" and up["cap"] == ("One dot per “Safe” football bet, from Wed 16 Dec to Tue 22 Dec. "
                                                                   "No bet on 6 of these days (too few reliable matches).")
    down = build._forme(_hist({"2026-12-22": "VXXXX"}), "2026-12-23", "fr")
    assert down["verdict"] == "sous nos 80\u00a0% annoncés"


def _home(tickets, forme=None):
    lk = Locker()
    lk.start("fr/index")
    html = _env(lk).get_template("matches.html").render(
        **_common(), page="matches", root="", path="index.html", groups=[], chips=[], sheet=[], featured=[], lead=None,
        n_matches=0, tickets=tickets, yday=None, forme=forme, sport="foot", sp=build.sport_pages("foot"), n_foot=0,
        n_basket=0)
    return html, lk


def test_home_tickets_are_locked_and_form_is_public():
    crest = {"img": None, "color": "#123456", "initials": "AR", "dark": False}
    tix = [{"tag": "Prudent", "league": "Premier League", "slug": "arsenal-chelsea", "kickoff": "2026-12-23T20:00:00+00:00",
            "home": "Arsenal", "away": "Chelsea", "home_crest": crest, "away_crest": crest,
            "label": "Arsenal ou nul", "pct": "84\u00a0%", "dash": "179.4 999", "fair": "1,19", "res": None, "free": True}]
    forme = build._forme(_hist({"2026-12-21": "VVXV"}), "2026-12-23", "fr")
    html, lk = _home(tix, forme)
    assert "Arsenal ou nul" not in html and "84<small>%" not in html and "1,19" not in html  # sous cadenas
    assert 'class="tix t1"' in html and "Arsenal" in html and "Pari verrouillé" in html
    free = lk.free_of()["fr/index"]
    assert any("Arsenal ou nul" in b for b in free.values()) and any("84<small>%</small>" in b for b in free.values())  # « % » plus petit dans le cercle (23/12/2026)
    assert "Notre forme · 7 jours" in html and "<b>3</b>" in html and "sur 4" in html  # forme : publique
    assert 'id="nextm"' in html and "featured" not in html


def test_home_settled_ticket_is_public():
    crest = {"img": None, "color": "#123456", "initials": "AR", "dark": False}
    tix = [{"tag": "Audacieux", "league": "Liga", "slug": "a-b", "kickoff": "2026-12-23T12:00:00+00:00", "home": "A",
            "away": "B", "home_crest": crest, "away_crest": crest, "label": "Plus de 2,5 buts", "pct": "52\u00a0%",
            "dash": "111.1 999", "fair": "1,92", "res": "won", "free": True}]
    html, lk = _home(tix)
    assert "Plus de 2,5 buts" in html and "Gagné" in html and "res-won" in html and lk.all_of("fr/index") == {}


def test_basket_tickets_today_like_football(tmp_path):
    """Depuis le 23/12/2026 : comme au foot, le n° 1 de chaque niveau du basket, sous cadenas, offert avec un compte."""
    lk = Locker()
    (tmp_path / "match").mkdir()
    now = datetime(2026, 12, 23, 8, 0, tzinfo=timezone.utc)
    m = _match(ko="2026-12-23T19:30Z")
    h = bh.empty()
    bh.update(h, [m], now)
    assert bdays.update(h, [m], now) >= 1  # paris du jour par niveau, calculés comme pendant la construction
    bs.write_pages(_env(lk), lk, {**_common(), "n_foot": 3, "forme": None}, "fr", tmp_path, {"matches": [m]}, h, now)
    page = (tmp_path / "basket.html").read_text(encoding="utf-8")
    top = h["days"]["2026-12-23"]["tiers"]["safe"][0]
    pct = i18n.pct(min(top["p"], 0.99), "fr").replace("%", "").strip() + "<small>%</small>"  # « 61<small>%</small> » dans le cercle
    assert "Les paris du jour" in page and 'class="tix t1"' in page and pct not in page
    free = lk.free_of()["fr/basket"]
    assert any(pct in b for b in free.values())  # offert dès qu'on a un compte, comme au foot
    bets = (tmp_path / "paris-basket.html").read_text(encoding="utf-8")
    assert 'data-fam="bwin"' in bets and 'data-fam="goals"' not in bets and "Prudent" in bets and 'href="paris.html"' in bets  # niveaux + bascule vers le foot
    hist = (tmp_path / "historique-basket.html").read_text(encoding="utf-8")
    assert 'href="historique.html"' in hist and 'aria-current="page"' in hist
