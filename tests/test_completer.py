"""Matchs complétés et corrigés avec ESPN (5/12/2026) : heures et dates d'ESPN pour la même affiche, matchs reportés
retirés, matchs absents de TheSportsDB ajoutés (jamais en double), club nommé autrement reconnu par son adversaire.
Aussi : les journées de championnat lues même quand le « prochain match » de TheSportsDB est un vieux match reporté."""
from datetime import date, datetime, timedelta, timezone

import pytest

from probalis.football import completer, espn, fixtures
from probalis.football.leagues import BY_CODE

TODAY = date(2026, 12, 5)
NOW = datetime(2026, 12, 5, 9, 0, tzinfo=timezone.utc)
BADGE = "https://r2.thesportsdb.com/images/media/team/badge/{}.png"


@pytest.fixture(autouse=True)
def no_logo_search(monkeypatch):
    """Jamais d'appel à TheSportsDB dans les tests : la recherche de logo répond « rien » et note les demandes."""
    asked = []
    monkeypatch.setattr(fixtures, "search_badge", lambda names, country=None: asked.append((list(names), country)))
    return asked


def _tsdb(eid, ko, h, a, hid, aid, status="Not Started", score=(None, None)):
    return {"idEvent": eid, "strTimestamp": ko, "dateEvent": ko[:10], "strTime": ko[11:], "strStatus": status,
            "strHomeTeam": h, "strAwayTeam": a, "idHomeTeam": hid, "idAwayTeam": aid, "intRound": "14",
            "strSeason": "2026-2027", "intHomeScore": score[0], "intAwayScore": score[1],
            "strHomeTeamBadge": BADGE.format(hid), "strAwayTeamBadge": BADGE.format(aid)}


def _espn(eid, ko, h, a, st="pre", sn="STATUS_SCHEDULED", **extra):
    return {"id": eid, "ko": ko, "st": st, "sn": sn, "h": h, "a": a, "sc": [None, None], "hl": None, "al": None, **extra}


def _board(monkeypatch, slug, events):
    by_day = {}
    for ev in events:
        by_day.setdefault(espn.espn_day(espn._dt(ev["ko"])), []).append(ev)  # noqa: SLF001
    monkeypatch.setattr(espn, "scoreboard", lambda s, d, now=None: by_day.get(d, []) if s == slug else [])


GREECE = [
    _tsdb("1", "2026-12-06T16:00:00", "OFI", "Iraklis 1908", "10", "11"),
    _tsdb("2", "2026-12-06T18:00:00", "Olympiacos", "AEK Athens", "12", "13"),
    _tsdb("3", "2026-12-12T19:00:00", "Iraklis 1908", "Aris", "11", "14"),
    _tsdb("4", "2026-12-12T17:30:00", "Panathinaikos", "Olympiacos", "15", "12"),
    _tsdb("5", "2026-11-29T17:00:00", "Aris", "Olympiacos", "14", "12", "Match Finished", (1, 1)),
]


def test_espn_time_and_date_replace_ours_for_the_same_fixture(monkeypatch):
    _board(monkeypatch, "gre.1", [
        _espn("90", "2026-12-06T16:00Z", ["OFI Crete", "OFI"], ["Iraklis"]),
        _espn("91", "2026-12-06T18:00Z", ["Olympiacos"], ["AEK Athens"], sn="STATUS_POSTPONED"),
        _espn("92", "2026-12-12T15:30Z", ["Iraklis"], ["Aris"]),                    # « Iraklis 1908 » chez nous
        _espn("93", "2026-12-13T17:30Z", ["Panathinaikos"], ["Olympiacos"]),        # déplacé au lendemain
    ])
    out, info = completer.complete(BY_CODE["G1"], GREECE, TODAY, NOW)
    by_id = {e["idEvent"]: e for e in out}
    assert by_id["3"]["strTimestamp"] == "2026-12-12T15:30:00" and by_id["3"]["dateEvent"] == "2026-12-12"
    assert by_id["4"]["strTimestamp"] == "2026-12-13T17:30:00"
    assert by_id["2"]["strStatus"] == "Postponed"                                  # plus proposé
    assert by_id["1"]["strTimestamp"] == "2026-12-06T16:00:00"                     # même heure : rien ne change
    assert by_id["5"] == GREECE[4]                                                 # match joué : jamais touché
    assert len(out) == len(GREECE) and not info["added"]                           # aucun doublon
    assert info["off"] == ["Olympiacos - AEK Athens"] and len(info["moved"]) == 2
    shown = fixtures.upcoming_fixtures(BY_CODE["G1"], TODAY, TODAY + timedelta(days=8), out)
    assert "2" not in {f.event_id for f in shown}


def test_missing_matches_are_added_with_thesportsdb_clubs(monkeypatch, no_logo_search):
    _board(monkeypatch, "gre.1", [
        _espn("92", "2026-12-12T15:30Z", ["Iraklis"], ["Aris"]),
        _espn("94", "2026-12-09T18:00Z", ["AEK Athens"], ["Iraklis"]),              # absent chez nous
        _espn("95", "2026-12-09T18:00Z", ["Volos NFC", "Volos"], ["Aris"]),          # Volos inconnu de TheSportsDB
        _espn("99", "2026-12-10T18:00Z", ["Lamia"], ["Kifisia"]),                   # aucun club connu : noms d'ESPN
    ])
    out, info = completer.complete(BY_CODE["G1"], GREECE, TODAY, NOW)
    added = {e["idEvent"]: e for e in out if e["idEvent"].startswith("espn-")}
    aek = added["espn-94"]
    # Iraklis reconnu grâce à son match contre Aris : même club, même numéro, même logo que chez TheSportsDB
    assert (aek["strHomeTeam"], aek["idHomeTeam"], aek["strAwayTeam"], aek["idAwayTeam"]) == \
        ("AEK Athens", "13", "Iraklis 1908", "11")
    assert aek["strAwayTeamBadge"] == BADGE.format("11")
    assert aek["espn"] == ["gre.1", "94", "20261209"] and aek["strTimestamp"] == "2026-12-09T18:00:00"
    volos = added["espn-95"]                                                       # championnat : noms d'ESPN gardés
    assert (volos["strHomeTeam"], volos["idHomeTeam"], volos["idAwayTeam"]) == ("Volos NFC", "espn:volos-nfc", "14")
    assert info["added"] == ["AEK Athens - Iraklis 1908", "Volos NFC - Aris", "Lamia - Kifisia"]
    assert added["espn-99"]["idHomeTeam"] == "espn:lamia" and added["espn-99"]["idAwayTeam"] == "espn:kifisia"
    assert not info["skipped"]
    assert no_logo_search[0] == (["Volos NFC", "Volos"], "Greece")    # pas de logo ESPN pour Volos : cherché ailleurs
    shown = fixtures.upcoming_fixtures(BY_CODE["G1"], TODAY, TODAY + timedelta(days=8), out)
    assert {"espn-94", "espn-95"} <= {f.event_id for f in shown}


def test_never_a_duplicate(monkeypatch):
    _board(monkeypatch, "gre.1", [
        # TheSportsDB a OFI – Iraklis 1908 le 6 à 16 h ; ESPN l'a sous des noms trop différents à une autre heure
        _espn("96", "2026-12-06T12:00Z", ["OFI Crete"], ["Heraklis Thessaloniki"]),
        # Olympiacos joue déjà le 6 à 18 h ; Kifisia ne ressemble pas à AEK : pas pris pour le même match non plus
        _espn("97", "2026-12-07T10:00Z", ["Olympiacos"], ["Kifisia"]),
    ])
    out, info = completer.complete(BY_CODE["G1"], GREECE, TODAY, NOW)
    assert out == GREECE
    assert info["skipped"] == ["OFI Crete - Heraklis Thessaloniki (doublon possible)",
                               "Olympiacos - Kifisia (doublon possible)"]


def test_playoffs_only_espn_knows_are_added(monkeypatch):
    """MLS, 5/12/2026 : TheSportsDB range les phases finales en journée 0 et n'en donne qu'un match sur quatre."""
    lg = BY_CODE["USA"]
    events = [_tsdb("40", "2026-12-06T17:00:00", "Charlotte FC", "FC Cincinnati", "30", "31")]
    _board(monkeypatch, "usa.1", [
        _espn("70", "2026-12-06T17:00Z", ["Charlotte FC", "Charlotte"], ["FC Cincinnati", "Cincinnati"]),
        _espn("71", "2026-12-06T20:30Z", ["FC Dallas", "Dallas"], ["St. Louis CITY SC", "St. Louis"]),
        _espn("72", "2026-12-07T00:00Z", ["New England Revolution"], ["Columbus Crew"]),
    ])
    out, info = completer.complete(lg, events, TODAY, NOW)
    assert info["added"] == ["FC Dallas - St. Louis CITY SC", "New England Revolution - Columbus Crew"]
    assert len(out) == 3 and not info["skipped"]


def test_time_not_fixed_at_espn_changes_nothing(monkeypatch):
    _board(monkeypatch, "gre.1", [
        _espn("92", "2026-12-12T05:00Z", ["Iraklis"], ["Aris"], tbd=True),
        _espn("98", "2026-12-11T05:00Z", ["AEK Athens"], ["Kifisia"], tbd=True),
    ])
    out, info = completer.complete(BY_CODE["G1"], GREECE, TODAY, NOW)
    assert out == GREECE and completer.summary(info) == {}


def test_cups_and_linked_leagues_need_known_clubs(monkeypatch):
    lg = BY_CODE["CAFCL"]
    events = [_tsdb("7", "2026-12-06T13:00:00", "Wiliete", "Simba", "20", "21"),
              _tsdb("8", "2026-11-29T13:00:00", "Atlético Petróleos", "Simba", "22", "21", "Match Finished", (0, 0))]
    _board(monkeypatch, espn.SLUGS["CAFCL"], [
        _espn("80", "2026-12-06T16:00Z", ["Petro de Luanda"], ["Wiliete SC"]),       # Petro : nom trop différent
        _espn("81", "2026-12-06T13:00Z", ["Wiliete SC"], ["Simba SC", "Simba"]),
    ])
    out, info = completer.complete(lg, events, TODAY, NOW)
    assert len(out) == 2 and info["skipped"] == ["Petro de Luanda - Wiliete SC"]   # signalé dans Probalis Office


def test_espn_down_keeps_our_matches(monkeypatch):
    monkeypatch.setattr(espn, "scoreboard", lambda s, d, now=None: [])
    out, info = completer.complete(BY_CODE["G1"], GREECE, TODAY, NOW)
    assert out == GREECE and completer.summary(info) == {}
    assert completer.complete(BY_CODE["SAW"], GREECE, TODAY, NOW)[0] == GREECE      # compétition absente d'ESPN


def test_rounds_read_past_an_old_rescheduled_next_match(monkeypatch):
    """League Two, 5/12/2026 : le « prochain match » annoncé était un match reporté de la 9e journée."""
    lg = BY_CODE["E3"]
    nxt = [{"idEvent": "old", "strSeason": "2026-2027", "intRound": "9", "strTimestamp": "2026-12-08T19:45:00",
            "strHomeTeam": "Tranmere Rovers", "strAwayTeam": "Salford City"}]
    start = datetime(2026, 9, 26, 15, 0)

    def rounds(tsdb_id, season, r, past_season=False):
        ko = start + timedelta(days=7 * (r - 9))
        return [{"idEvent": f"r{r}", "strTimestamp": ko.strftime("%Y-%m-%dT%H:%M:%S"), "intRound": str(r),
                 "strHomeTeam": f"H{r}", "strAwayTeam": f"A{r}"}]
    monkeypatch.setattr(fixtures, "_get", lambda endpoint, query, max_age: {"events": nxt})
    monkeypatch.setattr(fixtures, "round_events", rounds)
    events = fixtures.league_rounds(lg, TODAY + timedelta(days=8))
    ids = {e["idEvent"] for e in events}
    # 9e journée le 26/09 … 19e le 05/12, 20e le 12/12 ; la 21e (19/12), lue pour le savoir, dépasse l'horizon
    assert {"old", "r18", "r19", "r20", "r21"} <= ids and "r22" not in ids
    shown = fixtures.upcoming_fixtures(lg, TODAY, TODAY + timedelta(days=8), events)
    assert [f.event_id for f in shown] == ["r19", "old", "r20"]


def test_women_clubs_and_short_names(monkeypatch):
    """Liga F, WSL : TheSportsDB écrit « Everton FC Women », ESPN « Everton » ; LaLiga : « Alavés » pour
    « Deportivo Alavés », reconnu parce que l'adversaire est sûr. Leurs heures de remplissage sont corrigées."""
    wsl = [_tsdb("50", "2026-12-13T14:00:00", "Everton FC Women", "Arsenal WFC", "60", "61"),
           _tsdb("51", "2026-12-13T14:00:00", "Manchester City WFC", "Manchester United WFC", "62", "63")]
    _board(monkeypatch, "eng.w.1", [
        _espn("52", "2026-12-14T12:00Z", ["Everton "], ["Arsenal"]),
        _espn("53", "2026-12-12T12:30Z", ["Manchester City"], ["Manchester United"]),
    ])
    out, info = completer.complete(BY_CODE["WSL"], wsl, TODAY, NOW)
    assert [e["strTimestamp"] for e in out] == ["2026-12-14T12:00:00", "2026-12-12T12:30:00"]
    assert not info["added"] and not info["skipped"]
    liga = [_tsdb("54", "2026-12-13T16:00:00", "Levante", "Deportivo Alavés", "64", "65"),
            _tsdb("55", "2026-12-05T15:15:00", "Rayo Vallecano", "Levante", "66", "64")]
    _board(monkeypatch, "esp.1", [
        _espn("56", "2026-12-12T13:00Z", ["Levante"], ["Alavés"]),
        _espn("57", "2026-12-05T15:15Z", ["Rayo Vallecano", "Rayo"], ["Levante"]),
    ])
    out, info = completer.complete(BY_CODE["SP1"], liga, TODAY, NOW)
    assert out[0]["strTimestamp"] == "2026-12-12T13:00:00" and not info["added"] and not info["skipped"]
