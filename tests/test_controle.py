"""Contrôle des matchs (5/12/2026) : à chaque calcul, nos matchs des 3 prochains jours sont comparés à ceux d'ESPN ;
les manques, les matchs non analysés et les équipes non reconnues s'affichent dans Probalis Office."""
from datetime import date, datetime, timezone
from pathlib import Path

from probalis.football import controle, espn
from probalis.football.fixtures import Fixture
from probalis.site import build

ROOT = Path(__file__).resolve().parents[1]


def _fx(eid, ko, h, a):
    return Fixture(league="F2", event_id=eid, kickoff_utc=datetime.fromisoformat(ko).replace(tzinfo=timezone.utc),
                   home_tsdb=h, away_tsdb=a, home_badge=None, away_badge=None, round="14", venue=None)


def test_gaps_are_espn_matches_we_do_not_have(monkeypatch):
    sb = {date(2026, 12, 5): [
        {"id": "1", "ko": "2026-12-05T13:00Z", "st": "pre", "sn": "STATUS_SCHEDULED", "h": ["Dunkerque"], "a": ["Red Star"]},
        {"id": "2", "ko": "2026-12-05T19:45Z", "st": "pre", "sn": "STATUS_SCHEDULED", "h": ["Saint-Etienne"], "a": ["Nancy"]},
        {"id": "3", "ko": "2026-12-05T19:00Z", "st": "pre", "sn": "STATUS_POSTPONED", "h": ["Metz"], "a": ["Pau"]},
        {"id": "4", "ko": "2026-12-05T10:00Z", "st": "in", "sn": "STATUS_FIRST_HALF", "h": ["Laval"], "a": ["Annecy"]}],
        date(2026, 12, 9): [
        {"id": "5", "ko": "2026-12-09T19:00Z", "st": "pre", "sn": "STATUS_SCHEDULED", "h": ["Guingamp"], "a": ["Dijon"]}]}
    monkeypatch.setattr(espn, "scoreboard", lambda slug, d, now=None: sb.get(d, []) if slug == "fra.2" else [])
    ours = [_fx("100", "2026-12-05T13:00:00", "Dunkerque", "Red Star")]
    monkeypatch.setattr(espn, "link", lambda items, now=None: {"100": ["fra.2", "1", "20261205"]})
    gaps = controle.espn_gaps("F2", ours, date(2026, 12, 5))
    # Saint-Étienne – Nancy manque ; le match reporté, celui déjà commencé et celui dans 4 jours ne comptent pas
    assert gaps == [{"ko": "2026-12-05T19:45Z", "h": "Saint-Etienne", "a": "Nancy"}]
    assert controle.espn_gaps("XX", ours, date(2026, 12, 5)) == []           # compétition absente d'ESPN
    report = {}
    controle.check("F2", ours, date(2026, 12, 5), report)
    assert report["gaps"]["F2"] == gaps


def test_our_matches_unknown_at_espn_are_doubtful(monkeypatch):
    """Grèce, 5/12/2026 : TheSportsDB annonçait Olympiacos – AEK, absent d'ESPN ce jour-là (reporté)."""
    sb = {date(2026, 12, 6): [
        {"id": "1", "ko": "2026-12-06T16:00Z", "st": "pre", "sn": "STATUS_SCHEDULED", "h": ["OFI"], "a": ["Iraklis"]}]}
    monkeypatch.setattr(espn, "scoreboard", lambda slug, d, now=None: sb.get(d, []) if slug == "gre.1" else [])
    ours = [_fx("10", "2026-12-06T16:00:00", "OFI", "Iraklis 1908"),
            _fx("11", "2026-12-06T18:00:00", "Olympiacos", "AEK Athens"),
            _fx("12", "2026-12-07T18:00:00", "Aris", "PAOK")]          # ESPN ne donne rien le 7 : pas jugé
    monkeypatch.setattr(espn, "link", lambda items, now=None: {"10": ["gre.1", "1", "20261206"]})
    now = datetime(2026, 12, 5, 9, 0, tzinfo=timezone.utc)
    gaps, doubtful = controle.compare("G1", ours, date(2026, 12, 5), now)
    assert gaps == [] and doubtful == [{"ko": "2026-12-06T18:00Z", "h": "Olympiacos", "a": "AEK Athens"}]


def test_check_never_breaks_the_calculation(monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("ESPN en panne")
    monkeypatch.setattr(espn, "scoreboard", boom)
    report = {}
    controle.check("F2", [], date(2026, 12, 5), report)
    assert "gaps" not in report and "F2" in report["gaps_errors"]


def test_office_card_lists_only_problems():
    data = {"generated_at": "2026-12-05T11:05:00+00:00", "report": {
        "leagues": {"F1": {"fixtures": 17, "predicted": 17}, "F2": {"fixtures": 11, "predicted": 10},
                    "E3": "indisponible (TimeoutError: x)"},
        "unmatched": ["F2: Nancy Lorraine - Clermont Foot"],
        "gaps": {"FAC": [{"ko": "2026-12-06T12:15Z", "h": "Salisbury FC", "a": "Blackpool"}]},
        "doubtful": {"G1": [{"ko": "2026-12-06T18:00Z", "h": "Olympiacos", "a": "AEK Athens"}]},
        "espn_fix": {"I2": {"moved": ["a", "b"]}, "SA": {"added": ["Abha - Al-Kholood"]},
                     "CAFCL": {"skipped": ["Petro de Luanda - Wiliete SC"]}},
        "espn_fix_errors": {"USA": "TimeoutError: x"}}}
    v = build._controle_view(data)  # noqa: SLF001
    assert v["when"] == "05/12 à 12 h 05" and v["announced"] == 28 and v["analysed"] == 27
    rows = {r["name"]: r for r in v["rows"]}
    assert "Ligue 1" not in rows
    assert rows["Ligue 2"]["unknown"] == ["Nancy Lorraine - Clermont Foot"] and rows["Ligue 2"]["analysed"] == 10
    assert rows["FA Cup"]["missing"] == ["06/12 à 13 h 15 : Salisbury FC – Blackpool"]
    assert rows["League Two"]["status"].startswith("indisponible")
    assert rows["Super League"]["doubtful"] == ["06/12 à 19 h 00 : Olympiacos – AEK Athens"]
    assert v["totals"] == {"moved": 2, "added": 1, "off": 0}
    assert v["fixed"] == [{"name": "Serie B", "parts": ["2 heures corrigées"]},       # rien de corrigé pour la CAF
                          {"name": "Saudi Pro League", "parts": ["ajouté : Abha - Al-Kholood"]}]
    assert v["errors"] == ["USA"]
    tpl = (ROOT / "probalis" / "site" / "templates" / "office.html").read_text(encoding="utf-8")
    assert "Contrôle des matchs" in tpl and "check.rows" in tpl and "check.fixed" in tpl and "r.doubtful" in tpl
    src = (ROOT / "probalis" / "football" / "pipeline.py").read_text(encoding="utf-8")
    assert src.count("controle.check(lg.code, fixtures, today, report)") == 2
