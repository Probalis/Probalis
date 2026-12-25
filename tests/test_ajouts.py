"""Compétitions ajoutées le 24/12/2026 : liste sans doublon, rangement dans le site, chargement étalé."""
from collections import Counter

from probalis.football import linked
from probalis.football.leagues import LEAGUES, BY_CODE
from probalis.site.build import league_sections


def test_codes_numeros_et_adresses_uniques():
    for attr in ("code", "tsdb_id", "slug"):
        dup = [k for k, n in Counter(getattr(lg, attr) for lg in LEAGUES).items() if n > 1 and k != 0]
        assert not dup, (attr, dup)


def test_coupes_et_divisions_ajoutees():
    for c in ("KSC", "SSC", "BCUP", "BSC", "TCUP", "GCUP", "GSC", "TDL", "SPT", "SLC", "SCC", "EFLT", "FAT",
              "CDB", "SCB", "CARG", "TCAR", "SCAR", "CDCM", "USOC"):
        assert BY_CODE[c].category == "national" and BY_CODE[c].cup
    for c in ("D3", "F3", "N2", "P2", "B2", "T2", "BRA2", "ARG2", "MEX2", "USL", "SC1", "SC2", "SC3"):
        assert BY_CODE[c].tier == 2


def test_divisions_rangees_dans_divisions_inferieures():
    sec = dict(league_sections())
    lower = {lg.code for lg in sec["lower"]}
    others = {lg.code for lg in sec["others"]}
    assert {"D3", "SC1", "BRA2", "USL"} <= lower
    assert "SA" in others and not (lower & others)


def test_chargement_etale_sur_plusieurs_calculs(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(linked.fixtures, "_cache_path", lambda ep, q: tmp_path / f"{q['s']}_{q['r']}.json")

    def fake_round(lid, s, r, past_season):
        calls.append(r)
        (tmp_path / f"{s}_{r}.json").write_text("{}")   # journée gardée en cache
        return [{"idEvent": f"{s}{r}"}]

    monkeypatch.setattr(linked, "round_events", fake_round)
    lg = BY_CODE["D3"]
    linked.reset_budget(5)
    assert len(linked.league_events(lg, ["2026-2027"], "2026-2027", 18)) == 5
    linked.reset_budget(5)   # calcul suivant : les 5 premières journées sont en cache, gratuites
    assert len(linked.league_events(lg, ["2026-2027"], "2026-2027", 18)) == 10
    assert calls == list(range(1, 6)) + list(range(1, 11))   # 1 à 5 relues dans le cache, 6 à 10 nouvelles


def test_division_en_preparation_ne_bloque_pas_le_calcul(monkeypatch, capsys):
    from probalis.football import pipeline

    class Fake:
        report, games, names = {}, [], {}

    def fake_matches(lg, linked, today, report, league_models=None):
        report["leagues"][lg.code] = "en préparation (40 matchs chargés)"
        return [], {}

    monkeypatch.setattr(pipeline, "_linked_matches", fake_matches)
    report, info, matches = {"leagues": {}}, {}, []
    pipeline._run_linked("world", lambda lgs, today, verbose: Fake(), [BY_CODE["D3"]], None, matches, report,
                         info, True)
    assert "en préparation" in capsys.readouterr().out and matches == []


def test_rubrique_afrique_et_confiance_faible():
    from probalis.football import coupes
    sec = dict(league_sections())
    africa = {lg.code for lg in sec["africa"]}
    assert {"CMR", "NGA", "MAR", "MAR2", "EGY", "RSA"} <= africa
    assert not africa & {lg.code for k, lgs in sec.items() if k != "africa" for lg in lgs}
    assert coupes.confidence_cap(BY_CODE["CMR"], "high", ("CMR", "CMR")) == "low"
    assert {"AUT", "SWZ", "JPN"} <= {lg.code for lg in sec["others"]}


def test_cle_payante_thesportsdb(monkeypatch):
    from probalis.football import fixtures
    monkeypatch.delenv(fixtures.KEY_ENV, raising=False)
    assert not fixtures.premium() and fixtures._key() == "123"
    monkeypatch.setenv(fixtures.KEY_ENV, "cle-de-test")
    assert fixtures.premium()
    seen = []
    monkeypatch.setattr(linked, "season_events", lambda lid, s, past_season: seen.append(s) or [{"idEvent": s}])
    out = linked.league_events(BY_CODE["D3"], ["2026-2027", "2025-2026"], "2026-2027", 18)
    assert seen == ["2026-2027", "2025-2026"] and len(out) == 2   # une demande par saison
    assert "cle-de-test" not in str(fixtures._cache_path("eventsseason", {"id": 1, "s": "2026"}))


def test_championnat_espn_seul(monkeypatch):
    """Un championnat ESPN seul : matchs rendus au format TheSportsDB, numéros préfixés « e »."""
    from datetime import date
    from probalis.football import espn, espn_saison, fixtures
    lg = BY_CODE["COL"]
    assert espn_saison.is_espn(lg) and lg.tsdb_id == 0
    ev = {"id": "1", "date": "2026-11-14T20:30Z", "competitions": [{
        "status": {"type": {"name": "STATUS_FULL_TIME", "completed": True}},
        "competitors": [{"homeAway": "home", "score": {"displayValue": "2"}, "team": {"id": "10", "displayName": "Millonarios"}},
                        {"homeAway": "away", "score": {"displayValue": "0"}, "team": {"id": "11", "displayName": "Alianza FC"}}]}]}
    nxt = {"id": "2", "date": "2026-12-27T20:30Z", "competitions": [{
        "status": {"type": {"name": "STATUS_SCHEDULED"}},
        "competitors": [{"homeAway": "home", "team": {"id": "11", "displayName": "Alianza FC"}},
                        {"homeAway": "away", "team": {"id": "10", "displayName": "Millonarios"}}]}]}
    monkeypatch.setattr(espn_saison, "teams", lambda slug: ["10", "11"])
    monkeypatch.setattr(espn_saison, "_team_schedule", lambda slug, tid, year, past: [ev] if year else [nxt])
    out = espn_saison.season_events(lg, 2026, date(2026, 12, 24))
    assert len(out) == 2
    e = out[0]
    assert (e["idHomeTeam"], e["idAwayTeam"], fixtures.score(e), e["strSeason"]) == ("e10", "e11", (2, 0), "2026")
    up = fixtures.upcoming_fixtures(lg, date(2026, 12, 24), date(2026, 12, 31), out)
    assert [(f.home_tsdb, f.away_tsdb) for f in up] == [("Alianza FC", "Millonarios")]
    assert linked._current_season(lg, date(2026, 12, 24)) == ("2026", None)


def test_reglement_championnat_espn_seul(monkeypatch):
    """Match d'un championnat ESPN seul (n° « e… ») : score du moment puis score final pris chez ESPN, sans TheSportsDB."""
    from datetime import datetime, timedelta, timezone
    from probalis.football import espn
    from probalis.site import history
    ko = datetime(2026, 12, 20, 19, 0, tzinfo=timezone.utc)
    assert history.espn_saison.ref_of("e401", "COL", ko.isoformat()) == ["col.1", "401", "20261220"]
    assert history.espn_saison.ref_of("12345", "COL", ko.isoformat()) is None
    assert history.espn_saison.ref_of("e401", "E0", ko.isoformat()) is None
    box = {"st": "in", "now": [1, 0]}
    monkeypatch.setattr(espn, "event_box", lambda slug, eid: box)
    monkeypatch.setattr(history, "_scores_from_cache", lambda: {})
    hist = {"days": {"2026-12-20": {"frozen": True, "matches": {"e401": {
        "league": "COL", "kickoff": ko.isoformat(), "home": {"name": "A"}, "away": {"name": "B"}}}}}}
    history.settle(hist, ko + timedelta(minutes=50), lookups=0)
    mt = hist["days"]["2026-12-20"]["matches"]["e401"]
    assert mt["live"] == [1, 0] and mt["espn"][0] == "col.1" and "score" not in mt
    box.clear()
    box.update({"st": "post", "sn": "STATUS_FULL_TIME", "reg": [2, 1]})
    history.settle(hist, ko + timedelta(hours=3), lookups=0)
    assert mt["score"] == [2, 1] and "live" not in mt


def test_direct_bsd_relie_les_matchs(tmp_path, monkeypatch):
    """Direct complet de BSD (25/12/2026) : nos matchs du Maroc reliés aux numéros BSD, par les noms et l'horaire."""
    from datetime import datetime, timezone
    from probalis.football import bsd
    monkeypatch.setattr(bsd, "DIR", tmp_path)
    monkeypatch.setattr(bsd, "STATE", tmp_path / "quota.json")
    monkeypatch.setenv(bsd.KEY_ENV, "cle-de-test")
    now = datetime(2026, 12, 24, 12, tzinfo=timezone.utc)
    calls = []

    def getter(path, params, key):
        calls.append((path, params.get("league_id")))
        return {"results": [{"id": 657397, "home_team": "Raja Club Athletic", "away_team": "Wydad Casablanca",
                             "event_date": "2026-12-24T18:00:00+00:00"},
                            {"id": 657398, "home_team": "FAR Rabat", "away_team": "RS Berkane",
                             "event_date": "2026-12-25T18:00:00+00:00"}]}

    matches = [
        {"id": "2533001", "league": "MAR", "kickoff": "2026-12-24T18:00:00+00:00",
         "home": {"name": "Raja Casablanca"}, "away": {"name": "Wydad Casablanca"}},
        {"id": "2533002", "league": "MAR", "kickoff": "2026-12-25T18:00:00+00:00",   # annoncé à l'envers : laissé
         "home": {"name": "RS Berkane"}, "away": {"name": "FAR Rabat"}},
        {"id": "2533003", "league": "ENG", "kickoff": "2026-12-24T18:00:00+00:00",
         "home": {"name": "Arsenal"}, "away": {"name": "Chelsea"}},
    ]
    assert bsd.live_refs(matches, now, verbose=False, getter=getter) == {"2533001": 657397}
    assert calls == [("/events/", 53)]
    bsd.live_refs(matches, now, verbose=False, getter=getter)   # liste gardée 6 h : pas de nouvelle demande
    assert len(calls) == 1
    monkeypatch.delenv(bsd.KEY_ENV)
    assert bsd.live_refs(matches, now, verbose=False, getter=getter) == {}


def test_direct_bsd_journee_reportee(tmp_path, monkeypatch):
    """Tunisie (25/12/2026) : BSD reporte une journée au 2/1 (l'ancienne date marquée « postponed »), TheSportsDB
    garde le 29/12. Le match est relié au nouveau numéro BSD, jamais à l'ancien."""
    from datetime import datetime, timezone
    from probalis.football import bsd
    monkeypatch.setattr(bsd, "DIR", tmp_path)
    monkeypatch.setattr(bsd, "STATE", tmp_path / "quota.json")
    monkeypatch.setenv(bsd.KEY_ENV, "cle-de-test")
    now = datetime(2026, 12, 25, 12, tzinfo=timezone.utc)

    def getter(path, params, key):
        return {"results": [
            {"id": 657172, "home_team": "JS Omrane", "away_team": "ES Zarzis",
             "event_date": "2026-12-29T13:00:00+00:00", "status": "postponed"},
            {"id": 657542, "home_team": "JS Omrane", "away_team": "ES Zarzis",
             "event_date": "2027-01-02T13:00:00+00:00", "status": "notstarted"},
            {"id": 657161, "home_team": "Stade Tunisien", "away_team": "JS Omrane",
             "event_date": "2026-12-25T13:00:00+00:00", "status": "notstarted"}]}

    matches = [
        {"id": "2653901", "league": "TUN", "kickoff": "2026-12-29T14:00:00+00:00",
         "home": {"name": "JS El Omrane"}, "away": {"name": "ES Zarzis"}},
        {"id": "2653806", "league": "TUN", "kickoff": "2026-12-25T14:00:00+00:00",
         "home": {"name": "Stade Tunisien"}, "away": {"name": "JS El Omrane"}},
    ]
    assert bsd.live_refs(matches, now, verbose=False, getter=getter) == {"2653901": 657542, "2653806": 657161}
