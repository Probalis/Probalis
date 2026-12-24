"""Relais des cotes : ordre des sources, passage à la suivante (panne, quota, match absent), BSD."""
import urllib.error
from datetime import datetime, timedelta, timezone

import pytest

from probalis.football import bsd, relais
from probalis.football.fixtures import Fixture

NOW = datetime(2026, 12, 26, 12, 0, tzinfo=timezone.utc)
KO = NOW + timedelta(hours=8)


def _fx(eid, home, away, ko=KO):
    return Fixture("SA", eid, ko, home, away, None, None, "10", None)


def _mk(h):
    return {("1x2", None): {"1": {"best": h, "avg": h}, "X": {"best": 3.4, "avg": 3.4}, "2": {"best": 4.0, "avg": 4.0}}}


def test_relais_ordre_et_relais():
    fx = [_fx("1", "A", "B"), _fx("2", "C", "D"), _fx("3", "E", "F"), _fx("4", "G", "H")]
    vus = []

    def src1(code, missing, now, verbose):
        vus.append(("s1", [f.event_id for f in missing]))
        return {"2": _mk(2.0), "1": _mk(9.9)}          # le match 1 a déjà ses cotes : pas remplacé

    def panne(code, missing, now, verbose):
        raise RuntimeError("quota")

    def src3(code, missing, now, verbose):
        vus.append(("s3", [f.event_id for f in missing]))
        return {"3": _mk(1.8), "4": {}}                 # le match 4 sans 1X2 : ignoré

    odds, src = relais.cotes("SA", fx, {"1": _mk(1.5)}, NOW, False,
                             sources=(("s1", src1), ("panne", panne), ("s3", src3)))
    assert src == {"1": "fd", "2": "s1", "3": "s3"}
    assert odds["1"][("1x2", None)]["1"]["avg"] == 1.5
    assert vus == [("s1", ["2", "3", "4"]), ("s3", ["3", "4"])]   # chaque source ne voit que les matchs manquants


def test_relais_s_arrete_quand_tout_est_cote():
    appels = []
    odds, src = relais.cotes("SA", [_fx("1", "A", "B")], {"1": _mk(1.5)}, NOW, False,
                             sources=(("s1", lambda *a: appels.append(1) or {}),))
    assert appels == [] and src == {"1": "fd"}


@pytest.fixture
def bsd_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(bsd, "DIR", tmp_path)
    monkeypatch.setattr(bsd, "STATE", tmp_path / "quota.json")
    monkeypatch.setattr(bsd, "EVENTS", tmp_path / "events.json")
    monkeypatch.setattr(bsd, "ODDS", tmp_path / "odds.json")
    monkeypatch.setenv(bsd.KEY_ENV, "jeton-de-test")
    return tmp_path


def _getter(calls, fail_odds=None, ko=KO):
    def get(path, params, key):
        calls.append(path)
        if path == "/events/":
            return {"next": None, "results": [
                {"id": 11, "home_team": "Al Nassr", "away_team": "Al Ahli", "event_date": ko.isoformat()},
                {"id": 12, "home_team": "Al Hilal", "away_team": "Al Ittihad", "event_date": ko.isoformat()}]}
        if fail_odds:
            raise urllib.error.HTTPError(path, fail_odds, "x", {}, None)
        return {"event_id": 11, "odds": {"home_win": 1.9, "draw": 3.6, "away_win": 4.1,
                                         "over_25_goals": 1.7, "under_25_goals": 2.1}}
    return get


def test_bsd_sans_cle_ne_demande_rien(bsd_dir, monkeypatch):
    monkeypatch.delenv(bsd.KEY_ENV)
    calls = []
    assert bsd.odds_for([_fx("1", "Al-Nassr", "Al-Ahli")], NOW, False, _getter(calls)) == {}
    assert calls == []


def test_bsd_cotes_reliees_et_gardees(bsd_dir):
    calls = []
    fx = [_fx("1", "Al-Nassr", "Al-Ahli"), _fx("2", "Al Ittihad", "Al Hilal")]   # le 2 annoncé à l'envers
    out = bsd.odds_for(fx, NOW, False, _getter(calls))
    assert out["1"][("1x2", None)]["1"]["avg"] == 1.9 and out["1"][("ou", 2.5)]["over"]["avg"] == 1.7
    assert out["2"][("1x2", None)]["1"]["avg"] == 4.1          # domicile et extérieur échangés
    assert calls.count("/events/") == 1
    calls.clear()
    bsd.odds_for(fx, NOW + timedelta(hours=1), False, _getter(calls))
    assert calls == []                                          # liste et cotes réutilisées (moins de 6 h)


def test_bsd_quota_epuise_suspend_la_journee(bsd_dir):
    calls = []
    assert bsd.odds_for([_fx("1", "Al-Nassr", "Al-Ahli")], NOW, False, _getter(calls, fail_odds=429)) == {}
    calls.clear()
    assert bsd.odds_for([_fx("1", "Al-Nassr", "Al-Ahli")], NOW + timedelta(hours=7), False, _getter(calls)) == {}
    assert calls == []                                          # plus rien demandé ce jour-là
    demain = NOW + timedelta(days=1)
    out = bsd.odds_for([_fx("1", "Al-Nassr", "Al-Ahli", ko=demain + timedelta(hours=8))], demain, False,
                       _getter(calls, ko=demain + timedelta(hours=8)))
    assert "1" in out                                           # le lendemain, BSD reprend


def test_bsd_match_lointain_pas_demande(bsd_dir):
    calls = []
    assert bsd.odds_for([_fx("1", "Al-Nassr", "Al-Ahli", ko=NOW + timedelta(days=5))], NOW, False,
                        _getter(calls)) == {}
    assert calls == []


def test_bsd_la_cle_n_est_pas_dans_le_cache(bsd_dir):
    bsd.odds_for([_fx("1", "Al-Nassr", "Al-Ahli")], NOW, False, _getter([]))
    for f in bsd_dir.iterdir():
        assert "jeton-de-test" not in f.read_text(encoding="utf-8")
