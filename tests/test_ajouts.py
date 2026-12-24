"""Compétitions ajoutées le 24/12/2026 : liste sans doublon, rangement dans le site, chargement étalé."""
from collections import Counter

from probalis.football import linked
from probalis.football.leagues import LEAGUES, BY_CODE
from probalis.site.build import league_sections


def test_codes_numeros_et_adresses_uniques():
    for attr in ("code", "tsdb_id", "slug"):
        dup = [k for k, n in Counter(getattr(lg, attr) for lg in LEAGUES).items() if n > 1]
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
