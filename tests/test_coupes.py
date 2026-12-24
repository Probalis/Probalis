"""Coupes nationales, coupes des autres continents et nouveaux championnats (ajoutés le 04/12/2026)."""
import re
from datetime import date, timedelta
from pathlib import Path

import numpy as np

from probalis.football import coupes, espn, fixtures, oddsapi
from probalis.football.data import MatchRow, parse_extra_fixtures
from probalis.football.leagues import BY_CODE, LEAGUES, is_neutral, season_names
from probalis.football.model import Game, fit_linked
from probalis.site import build, history

ROOT = Path(__file__).resolve().parents[1]


# --- Liste des compétitions -----------------------------------------------------------------------------------

def test_codes_and_slugs_are_unique():
    assert len({lg.code for lg in LEAGUES}) == len(LEAGUES)
    assert len({lg.slug for lg in LEAGUES}) == len(LEAGUES)
    ids = [lg.tsdb_id for lg in LEAGUES if lg.tsdb_id]   # 0 : ESPN seul
    assert len(set(ids)) == len(ids)
    for lg in LEAGUES:
        assert re.fullmatch(r"[a-z0-9-]+", lg.slug), lg.slug


def test_every_new_competition_has_its_live_feed():
    """Direct ESPN pour toutes les nouvelles compétitions (vérifié le 04/12/2026)."""
    for code in ("SC0", "G1", "D2", "I2", "BRA", "ARG", "USA", "MEX", "USC", "FAC", "EFL", "CSH", "CDR", "SCE",
                 "CDF", "TDC", "CIT", "SCI", "DFB", "DFLS", "KNVB", "TACA", "SCOC", "AFCCL", "CAFCL", "CAFCC",
                 "LIB", "SUD"):
        assert code in BY_CODE, code
        assert code in espn.SLUGS, code


def test_odds_budget_stays_within_the_free_plan():
    """500 crédits par mois : 430 au plus pour les compétitions, le reste en réserve."""
    assert set(oddsapi.BUDGET) == set(oddsapi.SPORTS)
    assert all(code in BY_CODE for code in oddsapi.SPORTS)
    assert sum(oddsapi.BUDGET.values()) <= 430
    assert oddsapi.RESERVE >= 40


def test_neutral_grounds_and_season_names():
    assert is_neutral(BY_CODE["CDF"], "200") and not is_neutral(BY_CODE["CDF"], "64")
    assert is_neutral(BY_CODE["FAC"], 150)                 # demi-finales à Wembley
    assert is_neutral(BY_CODE["SCE"], "150")               # Supercoupe d'Espagne : tout sur terrain neutre
    assert not is_neutral(BY_CODE["DFLS"], "200")          # Supercoupe d'Allemagne : chez le champion
    assert not is_neutral(BY_CODE["CAFCL"], "200")         # finale aller-retour
    assert is_neutral(BY_CODE["UCL"], "200")               # inchangé
    today = date(2026, 12, 4)
    assert season_names(BY_CODE["CDF"], today, 3) == ["2026-2027", "2025-2026", "2024-2025"]
    assert season_names(BY_CODE["LIB"], today, 2) == ["2026", "2025"]
    assert season_names(BY_CODE["LIB"], today, 2, "2027") == ["2027", "2026"]


def test_sections_of_the_league_sheet():
    sections = dict(build.league_sections())
    assert [lg.code for lg in sections["national"]][:2] == ["FAC", "EFL"]
    assert {lg.code for lg in sections["continental"]} == {"AFCCL", "CAFCL", "CAFCC", "CAFSC", "LIB", "SUD"}
    assert {"SC0", "G1", "BRA", "ARG", "USA", "MEX"} <= {lg.code for lg in sections["others"]}
    assert {"D2", "I2"} <= {lg.code for lg in sections["lower"]}
    assert "USC" in {lg.code for lg in sections["europe"]}


def test_round_names():
    def txt(code, r, lang="fr"):
        return build._round_txt({"league": code, "round": r}, lang)  # noqa: SLF001
    assert txt("CDF", "64") == "32e de finale"
    assert txt("CDF", "32") == "16e de finale"
    assert txt("CDF", "16") == "8e de finale"
    assert txt("CDF", "125") == "Quart de finale"
    assert txt("CDF", "150") == "Demi-finale"
    assert txt("CDF", "200") == "Finale"
    assert txt("FAC", "3") == "Tour 3"
    assert txt("FAC", "3", "en") == "Round 3"
    assert txt("UCL", "16") == "8e de finale"   # avant : « J16 »
    assert txt("UCL", "32") == "Barrages"
    assert txt("UCL", "6") == "J6"
    assert txt("E0", "16") == "J16"             # championnat : journée 16
    assert txt("CDR", "0") is None
    assert txt("CIT", "400") == "Tour préliminaire"
    assert txt("EFL", "400", "en") == "Preliminary round"


# --- Données ------------------------------------------------------------------------------------------------

def test_extra_fixtures_with_1x2_odds():
    raw = ("﻿Country,League,Date,Time,Home,Away,PSH,PSD,PSA,MaxH,MaxD,MaxA,AvgH,AvgD,AvgA\n"
           "Argentina,Liga Profesional,06/12/2026,22:00,River Plate,Independiente,,,,1.53,4.25,7,1.46,4.05,6.51\n"
           "Peru,Liga 1,06/12/2026,05:00,Alianza,Sporting Cristal,,,,2,3.4,4,1.9,3.3,3.8\n").encode()
    rows = parse_extra_fixtures(raw)
    assert len(rows) == 1                       # le Pérou n'est pas suivi
    r = rows[0]
    assert (r.league, r.home, r.away, r.date) == ("ARG", "River Plate", "Independiente", date(2026, 12, 6))
    assert r.odds == {"MaxH": 1.53, "MaxD": 4.25, "MaxA": 7.0, "AvgH": 1.46, "AvgD": 4.05, "AvgA": 6.51}


def test_cup_rounds_fetched_up_to_the_next_round(monkeypatch, tmp_path):
    """Saison en cours : seulement les tours jusqu'au prochain annoncé (plus le suivant) ; budget de tours neufs."""
    lg = BY_CODE["CDF"]
    calls = []
    monkeypatch.setattr(fixtures, "CACHE", tmp_path)
    monkeypatch.setattr(coupes, "next_event", lambda lid: {"idEvent": "9", "strSeason": "2026-2027", "intRound": "64"})

    def fake_round(lid, season, rnd, past_season):
        calls.append((season, rnd))
        return []
    monkeypatch.setattr(coupes, "round_events", fake_round)
    coupes.reset_budget(1000)
    coupes.cup_events(lg, date(2026, 12, 4), 2)
    current = [r for s, r in calls if s == "2026-2027"]
    order = list(lg.rounds) if lg.rounds else list(coupes.CUP_ROUND_CODES)
    assert current == order[:order.index(64) + 2]
    assert [r for s, r in calls if s == "2025-2026"] == order
    calls.clear()
    coupes.reset_budget(3)
    coupes.cup_events(lg, date(2026, 12, 4), 2)
    assert len(calls) == 3                       # au plus 3 tours jamais demandés pendant ce calcul


# --- Modèle des coupes nationales -----------------------------------------------------------------------------

def _two_divisions(seed=3):
    rng = np.random.default_rng(seed)
    ref = date(2026, 12, 1)
    strength = {f"D1-{i}": 0.3 + rng.normal(0, 0.1) for i in range(10)}
    strength |= {f"D2-{i}": -0.2 + rng.normal(0, 0.1) for i in range(10)}
    strength |= {f"am{i}": -0.9 + rng.normal(0, 0.1) for i in range(12)}
    games = []

    def play(h, a, kind, d, extra=False):
        lam = np.exp(0.2 + 0.25 + strength[h] - strength[a] / 2)
        mu = np.exp(0.2 + strength[a] - strength[h] / 2)
        games.append(Game(d, h, a, int(rng.poisson(lam)), int(rng.poisson(mu)), kind, extra_time=extra))

    for div in ("D1", "D2"):
        names = [t for t in strength if t.startswith(div)]
        for k in range(3):
            for h in names:
                for a in names:
                    if h != a:
                        play(h, a, "dom", ref - timedelta(days=20 + 120 * k + int(rng.integers(0, 100))))
    pros = [t for t in strength if not t.startswith("am")]
    for _ in range(80):  # coupe : amateurs contre clubs des deux divisions, divisions entre elles
        a, b = rng.choice([t for t in strength if t.startswith("am")]), rng.choice(pros)
        play(str(a), str(b), "cup", ref - timedelta(days=int(rng.integers(10, 700))))
        h2, a2 = rng.choice(pros, 2, replace=False)
        play(str(h2), str(a2), "cup", ref - timedelta(days=int(rng.integers(10, 700))))
    group = {t: ("hors:x" if t.startswith("am") else t.split("-")[0]) for t in strength}
    return games, group, ref


def test_national_model_places_divisions_and_unknown_clubs():
    games, group, ref = _two_divisions()
    group["new-amateur"] = "hors:x"            # club jamais vu : premier tour de coupe
    m = fit_linked(games, group, ref, extra_teams={"new-amateur"})
    q = {g: m.group_attack[g] - m.group_defence[g] for g in m.group_attack}
    assert q["D1"] > q["D2"] > q["hors:x"]
    assert m.knows("new-amateur") and m.weight_by_team["new-amateur"] == 0
    i = m.teams.index("new-amateur")
    assert abs(m.attack[i] - m.group_attack["hors:x"]) < 1e-6    # niveau moyen de son groupe
    lam, mu = m.view("cup").rates("new-amateur", "D1-0")
    assert mu > lam                                                # le club de 1re division est favori


def test_extra_time_counts_as_a_draw_after_90_minutes():
    ref = date(2026, 12, 1)
    base = [Game(ref - timedelta(days=d), f"A{d % 5}", f"B{d % 7}", 1, 1, "dom") for d in range(1, 60)]
    aet = Game(ref - timedelta(days=2), "A0", "B0", 3, 4, "cup", extra_time=True)
    win = Game(ref - timedelta(days=2), "A0", "B0", 3, 4, "cup")
    g = {t: "x" for t in [f"A{i}" for i in range(5)] + [f"B{i}" for i in range(7)]}
    m_aet = fit_linked(base + [aet] * 10, g, ref)
    m_win = fit_linked(base + [win] * 10, g, ref)
    # Compté nul (3-3) : B0 ne gagne pas en force comme s'il avait gagné 4-3
    i = m_aet.teams.index("B0")
    assert m_aet.attack[i] - m_aet.defence[i] < m_win.attack[i] - m_win.defence[i]


def test_confidence_rules_for_cups():
    cdf, caf, ucl = BY_CODE["CDF"], BY_CODE["CAFCL"], BY_CODE["UCL"]
    assert coupes.confidence_cap(cdf, "high", ("F1", "F2")) == "medium"
    assert coupes.confidence_cap(cdf, "medium", ("F1", "hors:france")) == "low"
    assert coupes.confidence_cap(caf, "medium", ("pays:egypt", "pays:morocco")) == "low"
    assert coupes.confidence_cap(ucl, "medium", ("hors:england", "spain")) == "medium"   # inchangé en Europe
    w = coupes.warnings(cdf, ("F1", "hors:france"))
    assert w == [{"k": "lowdiv", "side": "a", "d": 0.0}]
    assert coupes.warnings(caf, ("pays:egypt", "pays:morocco"))[0]["k"] == "fragile"


# --- Score à 90 minutes ---------------------------------------------------------------------------------------

def _summary(status, home, away):
    """Mirandés 5-4 Leganés après prolongation (Coupe du Roi, 02/12/2026) : 4-4 à 90 minutes."""
    def side(where, score, lines):
        return {"homeAway": where, "score": str(score), "linescores": [{"displayValue": str(x)} for x in lines]}
    return {"header": {"competitions": [{"status": {"type": {"state": "post", "name": status}},
                                         "competitors": [side("home", *home), side("away", *away)]}]}}


def test_regulation_score_from_espn():
    b = espn.box(_summary("STATUS_FINAL_AET", (5, [1, 3, 1, 0]), (4, [3, 1, 0, 0])))
    assert b["reg"] == [4, 4]
    b = espn.box(_summary("STATUS_FULL_TIME", (2, []), (1, [])))
    assert b["reg"] == [2, 1]
    assert "reg" not in espn.box(_summary("STATUS_FINAL_PEN", (1, []), (1, [])))


def test_cup_settled_on_the_90_minute_score(monkeypatch):
    mt = {"espn": ["esp.copa_del_rey", "401936403", "20261202"]}
    ev = {"strStatus": "AET"}
    monkeypatch.setattr(espn, "regulation", lambda ref: [4, 4])
    assert history._ninety(mt, ev, (5, 4)) == (4, 4)                      # noqa: SLF001
    monkeypatch.setattr(espn, "regulation", lambda ref: None)
    assert history._ninety(mt, ev, (5, 4)) is None                        # on attend ESPN
    assert history._ninety(mt, {"strStatus": "FT"}, (2, 1)) == (2, 1)     # fin normale : TheSportsDB suffit
    assert history._ninety({}, ev, (5, 4)) is None                        # pas de lien ESPN : on attend


def test_extra_league_rows_are_goals_only():
    r = MatchRow(league="BRA", date=date(2026, 12, 3), home="Vasco", away="Vitoria", fthg=3, ftag=0)
    assert r.played and r.hthg is None and not r.stats


def test_ameriques_total_de_buts_rapproche_de_la_moyenne():
    """Sans cote plus/moins, le total de buts tiré du 1-N-2 est rapproché de la moyenne du championnat."""
    from probalis.core.value import devig_by
    from probalis.football.engine import load_params, market_rates, shrunk_over
    p = load_params()
    o12 = [1.3, 5.5, 9.0]
    seul = market_rates(o12, None, -0.05, p, start=(2.0, 0.7))
    o_ou = shrunk_over(o12, -0.05, p, 2.2, start=(2.0, 0.7))
    over = devig_by(p.devig, o_ou)[0]
    cale = market_rates(o12, o_ou, -0.05, p, start=(2.0, 0.7))
    assert 0 < over < 1
    assert sum(seul) > sum(cale) > 2.2   # total moins sûr de lui, entre le match et la moyenne
    plat = shrunk_over(o12, -0.05, p, 2.2, start=(2.0, 0.7), w=1.0)
    assert abs(market_rates(o12, plat, -0.05, p, start=(2.0, 0.7))[0] - seul[0]) < 0.05  # w = 1 : rien ne change


def test_match_retour_score_aller_et_chances():
    """Match retour : on retrouve l'aller (équipes inversées, même coupe, tour à élimination directe) et on en tire
    ce qu'il faut à chaque club, sans rien changer au calcul du match."""
    from datetime import date
    from probalis.football.model import Game
    from probalis.football.pipeline import first_leg, tie
    from probalis.football.predict import predict_from_rates
    from probalis.football.model import TeamModel
    from probalis.site import build
    games = [Game(date(2027, 2, 18), "B", "A", 2, 0, "cup", comp="UCL"),
             Game(date(2027, 2, 18), "B", "A", 1, 1, "cup", comp="UEL"),
             Game(date(2026, 10, 1), "B", "A", 3, 0, "cup", comp="UCL")]
    day = date(2027, 2, 25)
    assert first_leg(games, "UCL", "A", "B", day, "3") is None          # phase de ligue : pas de cumul
    assert first_leg(games, "UCL", "A", "B", day, "200") is None        # finale sur terrain neutre : un seul match
    caf = [Game(date(2027, 5, 18), "B", "A", 1, 0, "cup", comp="CAFCL")]
    assert first_leg(caf, "CAFCL", "A", "B", day + timedelta(days=90), "200").hg == 1  # finale africaine aller-retour
    leg = first_leg(games, "UCL", "A", "B", day, "16")
    assert (leg.hg, leg.ag, leg.comp) == (2, 0, "UCL")
    model = TeamModel.__new__(TeamModel)
    model.rho, model.first_half_share = 0.0, 0.45
    pred = predict_from_rates(model, "A", "B", 1.6, 1.0)
    t = tie(leg, pred)
    assert t["sc"] == [2, 0] and abs(sum(t["q"]) - 1) < 1e-3
    assert t["q"][2] > t["q"][0]                    # B mène de 2 buts : favori pour passer
    m = {"home": {"name": "A"}, "away": {"name": "B"}, "kickoff": "2027-02-25T20:00:00+00:00", "leg1": t}
    v = build._tie_view(m, "fr")
    assert v["first"] == "Match aller le 18 févr. : B 2 – 0 A."
    assert "B mène de 2 buts au cumul" in v["need"] and "par 3 buts pour se qualifier" in v["need"]
    assert build._tie_view({**m, "leg1": {**t, "sc": [1, 1]}}, "en")["need"].startswith("Level on aggregate")


def test_prolongation_comptee_nul_seulement_en_coupes_nationales_et_autres_continents():
    """Test du 4/12/2026 : mieux en coupes nationales, pas mieux en coupes d'Europe (score de fin de match gardé)."""
    from probalis.football import linked
    ev = {"idEvent": "1", "strStatus": "AET", "intRound": "64", "dateEvent": "2026-01-10", "strTimestamp": "",
          "intHomeScore": "2", "intAwayScore": "1", "idHomeTeam": "10", "idAwayTeam": "20"}
    cdf, ucl, lib = ({**ev, "idLeague": str(BY_CODE[c].tsdb_id)} for c in ("CDF", "UCL", "LIB"))
    assert linked._draw_at_90(cdf) and linked._draw_at_90(lib)  # noqa: SLF001
    assert not linked._draw_at_90(ucl)  # noqa: SLF001
    assert linked.extra_time(ucl)        # le règlement des paris, lui, voit toujours la prolongation


def test_petit_club_ecart_reduit_meme_total():
    """Face à un club d'une division non suivie : écart réduit (k = 0,7), même moyenne géométrique des buts."""
    import math
    lam, mu = coupes.small_club_rates(2.4, 0.6)
    assert math.isclose(lam * mu, 2.4 * 0.6, rel_tol=1e-9)
    assert 0.6 < mu < lam < 2.4
    assert math.isclose(math.log(lam / mu), 0.7 * math.log(2.4 / 0.6), rel_tol=1e-9)
    assert coupes.small_club_rates(1.3, 1.3) == (1.3, 1.3)


def test_ecart_reduit_par_coupe():
    """Part de l'écart gardée : petit club en coupe nationale, coupes des autres continents ; ailleurs tel quel."""
    assert coupes.spread_k(BY_CODE["CDF"], ("france|F1", "hors:france")) == coupes.SMALL_CLUB_K
    assert coupes.spread_k(BY_CODE["CDF"], ("france|F1", "france|F2")) is None
    assert coupes.spread_k(BY_CODE["SUD"], ("BRA", "ARG")) == 0.7
    assert coupes.spread_k(BY_CODE["LIB"], ("BRA", "ARG")) is None
    assert coupes.spread_k(BY_CODE["UCL"], ("england", "spain")) is None


def test_supercoupes_lues_saison_par_saison(monkeypatch, tmp_path):
    """Supercoupes : une demande par saison (nommée « 2026 » chez TheSportsDB), pas 16 tours ; budget compté."""
    from probalis.football import linked
    calls = []
    monkeypatch.setattr(fixtures, "CACHE", tmp_path)
    monkeypatch.setattr(coupes, "next_event", lambda lid: {"idEvent": "9", "strSeason": "2026-2027", "intRound": "0"})
    monkeypatch.setattr(coupes, "season_events", lambda lid, s, past_season: calls.append((s, past_season)) or [])
    monkeypatch.setattr(coupes, "round_events", lambda *a, **k: calls.append(("tour",)) or [])
    coupes.reset_budget(10)
    coupes.cup_events(BY_CODE["DFLS"], date(2026, 12, 4), 3)
    assert calls == [("2026", False), ("2025", True), ("2024", True)]
    calls.clear()
    monkeypatch.setattr(linked, "season_events", lambda lid, s, past_season: calls.append((s, past_season)) or [])
    monkeypatch.setattr(linked, "round_events", lambda *a, **k: calls.append(("tour",)) or [])
    linked.cup_events(BY_CODE["USC"], ["2026-2027", "2025-2026"], "2026-2027")
    assert calls == [("2026", False), ("2025", True)]
    assert not BY_CODE["SCE"].calendar and BY_CODE["SCE"].by_season   # Espagne : saisons « 2025-2026 »


def test_premiers_tours_completes_par_espn(monkeypatch):
    """Tour de plus de 50 matchs : ceux qu'ESPN connaît et pas TheSportsDB sont ajoutés (numéro « espn-… ») ; un
    club déjà connu de TheSportsDB garde son numéro (et ses matchs de coupe), un club nouveau reçoit « espn:… »."""
    lg = BY_CODE["FAC"]
    sb = {date(2026, 12, 5): [
        {"id": "1", "ko": "2026-12-05T15:00Z", "st": "pre", "sn": "STATUS_SCHEDULED",
         "h": ["Reading", "Reading FC"], "a": ["Stockport County", "Stockport"], "sc": [None, None]},
        {"id": "2", "ko": "2026-12-05T15:00Z", "st": "pre", "sn": "STATUS_SCHEDULED",
         "h": ["Grimsby Town", "Grimsby"], "a": ["Oldham Athletic", "Oldham"], "sc": [None, None]}],
        date(2026, 12, 6): [
        {"id": "3", "ko": "2026-12-06T12:15Z", "st": "pre", "sn": "STATUS_SCHEDULED",
         "h": ["Salisbury FC", "Salisbury"], "a": ["Blackpool"], "sc": [None, None]}]}
    monkeypatch.setattr(espn, "scoreboard", lambda slug, d, now=None: sb.get(d, []) if slug == "eng.fa" else [])
    nxt = {"idEvent": "900", "idLeague": "4482", "strTimestamp": "2026-12-05T15:00:00", "intRound": "2",
           "strSeason": "2026-2027", "strHomeTeam": "Reading", "strAwayTeam": "Stockport County",
           "idHomeTeam": "10", "idAwayTeam": "11"}
    old = {"idEvent": "500", "idLeague": "4482", "strTimestamp": "2026-10-04T14:00:00", "intRound": "4",
           "strHomeTeam": "Grimsby Town", "strAwayTeam": "Salisbury", "idHomeTeam": "12", "idAwayTeam": "13",
           "intHomeScore": "2", "intAwayScore": "0", "strStatus": "FT"}
    out = coupes.espn_missing(lg, date(2026, 12, 4), [old, nxt], nxt)
    assert [e["idEvent"] for e in out] == ["espn-2", "espn-3"]          # Reading – Stockport déjà là
    grimsby = out[0]
    assert (grimsby["idHomeTeam"], grimsby["strHomeTeam"]) == ("espn:grimsby-town", "Grimsby Town")
    assert grimsby["idAwayTeam"] == "espn:oldham-athletic" and grimsby["intRound"] == "2"
    assert grimsby["espn"] == ["eng.fa", "2", "20261205"]
    assert fixtures.score(grimsby) is None
    f = fixtures.upcoming_fixtures(lg, date(2026, 12, 4), date(2026, 12, 12), out)
    assert {x.event_id for x in f} == {"espn-2", "espn-3"}
    assert coupes.is_espn_match("espn-3") and not coupes.is_espn_match("2384111")
    assert coupes.espn_missing(lg, date(2026, 11, 20), [old, nxt], nxt) == []   # prochain tour trop loin
    assert coupes.espn_missing(BY_CODE["CSH"], date(2026, 12, 4), [], nxt) == []  # supercoupes : non


def test_match_pris_chez_espn_regle_avec_espn(monkeypatch):
    """Historique : un match « espn-… » n'est jamais demandé à TheSportsDB ; il est réglé au score à 90 minutes."""
    from datetime import datetime, timezone
    calls = []
    monkeypatch.setattr(fixtures, "_get", lambda *a, **k: calls.append(a) or {})
    monkeypatch.setattr(history, "_scores_from_cache", lambda: {})
    monkeypatch.setattr(espn, "regulation", lambda ref: [1, 1] if ref[1] == "3" else None)
    hist = {"days": {"2026-12-06": {"frozen": True, "matches": {
        "espn-3": {"league": "FAC", "kickoff": "2026-12-06T12:15:00+00:00", "espn": ["eng.fa", "3", "20261206"],
                   "home": {"name": "Salisbury FC"}, "away": {"name": "Blackpool"}}}, "an": {}, "picks": {}}}}
    history.settle(hist, datetime(2026, 12, 6, 18, 0, tzinfo=timezone.utc))
    assert hist["days"]["2026-12-06"]["matches"]["espn-3"]["score"] == [1, 1]
    assert not [c for c in calls if c and c[0] == "lookupevent"]


def test_clubs_vus_chez_espn_relies_une_seule_fois(monkeypatch):
    """national_data relie les clubs « espn:… » : même club que chez TheSportsDB (garde ses matchs de coupe), sinon
    club football-data, sinon nouveau club hors des divisions suivies. Le nom TheSportsDB garde sa place."""
    rows = [MatchRow(league="E3", date=date(2026, 9, 1) + timedelta(days=i), home=h, away=a, fthg=1, ftag=0)
            for i, (h, a) in enumerate([("Grimsby", "Oldham"), ("Oldham", "Colchester"), ("Colchester", "Grimsby")] * 4)]
    monkeypatch.setattr(coupes, "load_history", lambda code, seasons: rows if code == "E3" else [])
    tsdb = {"idEvent": "500", "idLeague": "4482", "strTimestamp": "2026-10-04T14:00:00", "intRound": "4",
            "strHomeTeam": "Colchester", "strAwayTeam": "Salisbury", "idHomeTeam": "12", "idAwayTeam": "13",
            "intHomeScore": "2", "intAwayScore": "0", "strStatus": "FT"}
    pseudo = {"idEvent": "espn-2", "idLeague": "4482", "strTimestamp": "2026-12-05T15:00:00", "intRound": "2",
              "strHomeTeam": "Grimsby Town", "strAwayTeam": "Salisbury", "idHomeTeam": "espn:grimsby-town",
              "idAwayTeam": "espn:salisbury", "strStatus": "Not Started"}
    pseudo2 = {**pseudo, "idEvent": "espn-3", "strHomeTeam": "Colchester United", "idHomeTeam": "espn:colchester-united",
               "strAwayTeam": "Guiseley", "idAwayTeam": "espn:guiseley"}
    d = coupes.national_data([BY_CODE["FAC"]], date(2026, 12, 4), events=[tsdb, pseudo, pseudo2])
    n = d.node_of_id
    assert n["12"] == "england|Colchester"                     # nom TheSportsDB : place gardée
    assert n["espn:colchester-united"] == "england|Colchester" # même club, nom ESPN
    assert n["espn:grimsby-town"] == "england|Grimsby"         # club football-data
    assert n["espn:salisbury"] == n["13"] == "t13"             # club amateur déjà vu chez TheSportsDB
    assert n["espn:guiseley"] == "tespn:guiseley" and d.group_of["tespn:guiseley"] == "hors:england"


def test_nom_court_espn_seulement_sans_ambiguite(monkeypatch):
    """« Wigan Athletic » est reconnu par son nom court « Wigan » ; « Plymouth Parkway » (nom court « Plymouth »,
    déjà pris par Plymouth Argyle) reste un club hors des divisions suivies."""
    rows = [MatchRow(league="E2", date=date(2026, 9, 1) + timedelta(days=i), home=h, away=a, fthg=1, ftag=1)
            for i, (h, a) in enumerate([("Wigan", "Plymouth"), ("Plymouth", "Barnsley"), ("Barnsley", "Wigan")] * 4)]
    monkeypatch.setattr(coupes, "load_history", lambda code, seasons: rows if code == "E2" else [])
    tsdb = {"idEvent": "1", "idLeague": "4482", "strTimestamp": "2026-11-01T15:00:00", "intRound": "1",
            "strHomeTeam": "Plymouth Argyle", "strAwayTeam": "Barnsley", "idHomeTeam": "20", "idAwayTeam": "21",
            "intHomeScore": "1", "intAwayScore": "0", "strStatus": "FT"}
    pseudo = {"idEvent": "espn-9", "idLeague": "4482", "strTimestamp": "2026-12-05T15:00:00", "intRound": "2",
              "strHomeTeam": "Wigan Athletic", "idHomeTeam": "espn:wigan-athletic",
              "strAwayTeam": "Plymouth Parkway", "idAwayTeam": "espn:plymouth-parkway", "strStatus": "Not Started",
              "espnNames": {"espn:wigan-athletic": ["Wigan", "Wigan Athletic"],
                            "espn:plymouth-parkway": ["Plymouth", "Plymouth Parkway"]}}
    d = coupes.national_data([BY_CODE["FAC"]], date(2026, 12, 4), events=[tsdb, pseudo])
    assert d.node_of_id["20"] == "england|Plymouth"
    assert d.node_of_id["espn:wigan-athletic"] == "england|Wigan"
    assert d.group_of[d.node_of_id["espn:plymouth-parkway"]] == "hors:england"
