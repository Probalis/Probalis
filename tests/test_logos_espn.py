"""Logos des clubs venus d'ESPN (premiers tours des coupes, 5/12/2026) : avant, ces matchs n'avaient que les initiales.
Ordre : table de remplacement, logo TheSportsDB du club (le sien ou celui du même club vu ailleurs), logo ESPN,
sinon initiales."""
from datetime import date

from probalis.football import coupes, espn, fixtures
from probalis.football.leagues import BY_CODE
from probalis.site import build

TSDB = "https://r2.thesportsdb.com/images/media/team/badge/abc.png"
ESPN_LOGO = "https://a.espncdn.com/i/teamlogos/soccer/500/123.png"


def test_scoreboard_keeps_espn_logos():
    ev = {"id": "7", "date": "2026-12-05T15:00Z", "status": {"type": {"state": "pre", "name": "STATUS_SCHEDULED"}},
          "competitions": [{"competitors": [
              {"homeAway": "home", "team": {"displayName": "Grimsby Town", "logo": ESPN_LOGO}},
              {"homeAway": "away", "team": {"displayName": "Salisbury FC"}}]}]}
    s = espn._slim_event(ev)  # noqa: SLF001
    assert s["hl"] == ESPN_LOGO and s["al"] is None


def test_espn_cup_match_carries_the_logo(monkeypatch):
    sb = {date(2026, 12, 5): [{"id": "2", "ko": "2026-12-05T15:00Z", "st": "pre", "sn": "STATUS_SCHEDULED",
                               "h": ["Grimsby Town"], "a": ["Oldham Athletic"], "sc": [None, None],
                               "hl": ESPN_LOGO, "al": None}]}
    monkeypatch.setattr(espn, "scoreboard", lambda slug, d, now=None: sb.get(d, []) if slug == "eng.fa" else [])
    asked = []
    # Pas de logo ESPN pour Oldham : recherché chez TheSportsDB (ici sans réponse, puis avec)
    monkeypatch.setattr(fixtures, "search_badge", lambda names, country=None: asked.append((names, country)))
    nxt = {"idEvent": "900", "idLeague": "4482", "strTimestamp": "2026-12-05T15:00:00", "intRound": "2",
           "strSeason": "2026-2027", "strHomeTeam": "Reading", "strAwayTeam": "Stockport County"}
    out = coupes.espn_missing(BY_CODE["FAC"], date(2026, 12, 4), [nxt], nxt)
    assert out[0]["strHomeTeamBadge"] == ESPN_LOGO and out[0]["strAwayTeamBadge"] is None
    assert asked == [(["Oldham Athletic"], "England")]                     # Grimsby a son logo ESPN : pas cherché
    f = fixtures.upcoming_fixtures(BY_CODE["FAC"], date(2026, 12, 4), date(2026, 12, 12), out)[0]
    assert f.home_badge == ESPN_LOGO and f.away_badge is None
    monkeypatch.setattr(fixtures, "search_badge", lambda names, country=None: TSDB)
    out = coupes.espn_missing(BY_CODE["FAC"], date(2026, 12, 4), [nxt], nxt)
    assert out[0]["strAwayTeamBadge"] == TSDB


def test_search_badge_takes_only_a_sure_football_club(monkeypatch, tmp_path):
    answers = {
        "Salisbury": [{"strTeam": "Salisbury", "strSport": "Soccer", "strCountry": "England", "strBadge": TSDB},
                      {"strTeam": "Salisbury", "strSport": "Soccer", "strCountry": "Zimbabwe",
                       "strBadge": TSDB.replace("abc", "zw")}],
        "Plymouth": [{"strTeam": "Plymouth Argyle", "strSport": "Soccer", "strCountry": "England", "strBadge": TSDB}],
        "Barnet": [{"strTeam": "Barnet", "strSport": "Rugby", "strCountry": "England", "strBadge": TSDB}]}
    calls = []

    def fake_get(endpoint, query, max_age):
        calls.append(query["t"])
        return {"teams": answers.get(query["t"])}
    monkeypatch.setattr(fixtures, "_get", fake_get)
    monkeypatch.setattr(fixtures, "_cache_path", lambda endpoint, query: tmp_path / f"{query['t']}.json")
    monkeypatch.setattr(fixtures, "_badge_budget", [3])
    assert fixtures.search_badge(["Salisbury FC", "Salisbury"], "England") == TSDB      # celui d'Angleterre
    assert fixtures.search_badge(["Plymouth"], "England") is None    # Plymouth Argyle n'est pas Plymouth Parkway
    assert fixtures.search_badge(["Barnet"], "England") is None      # pas un club de football
    assert fixtures.search_badge(["Kidderminster"], "England") is None  # plus de recherches permises dans ce calcul
    assert calls == ["Salisbury", "Plymouth", "Barnet"]


def test_espn_time_not_fixed_is_marked():
    ev = {"id": "8", "date": "2026-12-20T05:00Z", "status": {"type": {"state": "pre", "name": "STATUS_SCHEDULED"}},
          "competitions": [{"timeValid": False, "competitors": [
              {"homeAway": "home", "team": {"displayName": "Panathinaikos"}},
              {"homeAway": "away", "team": {"displayName": "Iraklis"}}]}]}
    assert espn._slim_event(ev)["tbd"] is True  # noqa: SLF001
    ev["competitions"][0]["timeValid"] = True
    assert "tbd" not in espn._slim_event(ev)  # noqa: SLF001


def test_same_club_gets_its_thesportsdb_logo_everywhere(monkeypatch):
    teams = [{"name": "Grimsby Town", "badge": TSDB},               # vu en League Two, logo TheSportsDB
             {"name": "Grimsby Town", "badge": ESPN_LOGO},          # le même club en FA Cup, venu d'ESPN
             {"name": "Oldham Athletic", "badge": None},            # enregistré sans logo
             {"name": "Oldham Athletic FC", "badge": TSDB.replace("abc", "old")},
             {"name": "Salisbury FC", "badge": ESPN_LOGO.replace("123", "9")},
             {"name": "Plymouth", "badge": TSDB.replace("abc", "p1")},  # deux logos pour un même nom : écarté
             {"name": "Plymouth", "badge": TSDB.replace("abc", "p2")}]
    monkeypatch.setattr(build, "LOGOS", None)
    monkeypatch.setattr(build, "TEAM_BADGES", build._badge_registry(teams))  # noqa: SLF001
    tb = build._team_badge  # noqa: SLF001
    assert tb({"name": "Grimsby Town", "badge": ESPN_LOGO}) == TSDB
    assert tb({"name": "Oldham Athletic", "badge": None}) == TSDB.replace("abc", "old")   # « FC » ne compte pas
    assert tb({"name": "Salisbury FC", "badge": ESPN_LOGO.replace("123", "9")}) == ESPN_LOGO.replace("123", "9")
    assert tb({"name": "Plymouth", "badge": None}) is None
    assert tb({"name": "Inconnu", "badge": None}) is None
    assert build._crest({"name": "Inconnu", "badge": None})["img"] is None                # initiales  # noqa: SLF001
