"""Calcul des matchs de basket des prochains jours : forces des équipes, cotes, puis tous les paris.

    python -m probalis.basket.pipeline      (aperçu dans le terminal)
"""
from __future__ import annotations

import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

from ..core.names import clean_team
from ..football.pipeline import slugify
from . import data
from .leagues import LEAGUES, League, season_of
from .markets import expected_points, markets, picks
from .model import expect, fit, load_params
from .odds import odds_for

HORIZON_DAYS = 4          # matchs montrés : aujourd'hui et les 4 jours suivants
# NBA, NCAA : cotes d'ESPN demandées pour tous les matchs montrés (23/12/2026 : avant, 36 h seulement ; au-delà, les
# matchs n'avaient que nos forces, moins justes que les cotes). Gratuites ; gardées 2 h entre deux calculs.
ODDS_AHEAD_H = 24 * HORIZON_DAYS + 3
FORM_N = 5
ENGINE = "basket-1"
RESULTS_DAYS = 10         # scores des matchs joués ces 10 derniers jours (pour régler l'historique)


def _form(games: list[data.Game], team: str, before: datetime) -> list[dict]:
    """5 derniers matchs d'une équipe : V/D, score, adversaire, à domicile ou non."""
    out = []
    for g in reversed(games):
        if not g.played or g.dt >= before or team not in (g.home, g.away):
            continue
        home = g.home == team
        us, them = (g.hs, g.as_) if home else (g.as_, g.hs)
        out.append({"res": "W" if us > them else "L", "score": f"{us}-{them}", "vs": clean_team(g.away if home else g.home),
                    "home": home, "date": g.date.isoformat(), "ot": g.ot > 0})
        if len(out) == FORM_N:
            break
    return out


def _record(games: list[data.Game], team: str, season: int, before: datetime) -> tuple[int, int]:
    w = l_ = 0
    for g in games:
        if g.played and g.season == season and g.dt < before and team in (g.home, g.away):
            won = (g.hs > g.as_) == (g.home == team)
            w, l_ = w + won, l_ + (not won)
    return w, l_


def results_of(lg: League, games: list[data.Game], now: datetime) -> dict[str, dict]:
    """Scores des matchs joués récemment : {n° Probalis du match: {"hs", "as", "hq", "aq"}}."""
    since = now - timedelta(days=RESULTS_DAYS)
    return {f"{lg.code.lower()}-{g.id}": {"hs": g.hs, "as": g.as_, "hq": g.hq, "aq": g.aq}
            for g in games if g.played and g.dt >= since}


def league_matches(lg: League, now: datetime, verbose: bool = True) -> tuple[list[dict], dict, dict]:
    today = now.date()
    season = season_of(today)
    data.prefetch(lg, [season - 1, season], today)  # premier passage : jours manquants lus quelques-uns à la fois
    games = data.history(lg, [season - 1, season], today)
    p = load_params(lg.code)
    upcoming = [g for g in games if not g.played and now - timedelta(hours=3) <= g.dt <= now + timedelta(days=HORIZON_DAYS)]
    report = {"games": len(games), "upcoming": len(upcoming), "odds": 0}
    results = results_of(lg, games, now)
    if not upcoming:
        return [], report, results
    r = fit(games, today, p)
    if lg.odds == "espn":
        soon = [g for g in upcoming if g.dt <= now + timedelta(hours=ODDS_AHEAD_H)]
        with ThreadPoolExecutor(4) as ex:  # NCAA : jusqu'à une centaine de matchs un samedi
            odds = dict(zip([g.id for g in soon], ex.map(lambda g: data.espn_odds(lg, g, final=False), soon)))
    elif lg.odds == "oddsapi":
        odds = odds_for(lg.code, [g for g in games if not g.played], now, verbose)
    else:
        odds = {}  # EuroCup : aucune cote gratuite
    out = []
    for g in upcoming:
        o = odds.get(g.id)
        if r is not None and not (r.knows(g.home) and r.knows(g.away)) and not o:
            continue  # équipe inconnue (tout début de saison) et pas de cotes : pas d'analyse
        e = expect(r, g.home, g.away, g.neutral, o, p)
        if e is None:
            continue
        ms = [m.to_dict() for m in markets(e, p)]
        hp, ap = expected_points(e, p)
        report["odds"] += bool(o)
        wh, lh = _record(games, g.home, season, g.dt)
        wa, la = _record(games, g.away, season, g.dt)
        hn, an = clean_team(g.home), clean_team(g.away)  # jamais de nom de bookmaker affiché (sponsors de clubs)
        out.append({
            "id": f"{lg.code.lower()}-{g.id}", "sport": "basket", "engine": ENGINE,
            "slug": f"basket-{g.date.isoformat()}-{slugify(hn)}-{slugify(an)}",
            "league": lg.code, "kickoff": g.kickoff, "round": g.phase, "neutral": g.neutral,
            "home": {"name": hn, "logo": g.home_logo, "record": [wh, lh], "power": round(r.power(g.home), 1) if r else None,
                     "form": _form(games, g.home, g.dt)},
            "away": {"name": an, "logo": g.away_logo, "record": [wa, la], "power": round(r.power(g.away), 1) if r else None,
                     "form": _form(games, g.away, g.dt)},
            "source": e.source, "odds": o,
            "expect": {"home_pts": round(hp, 1), "away_pts": round(ap, 1), "margin": round(hp - ap, 1),
                       "total": round(hp + ap, 1)},
            "markets": ms, "picks": picks(ms),
        })
    return out, report, results


def run(now: datetime | None = None, verbose: bool = True) -> dict:
    now = now or datetime.now(timezone.utc)
    matches, report, results = [], {}, {}
    for lg in LEAGUES:
        try:
            ms, rep, res = league_matches(lg, now, verbose)
        except Exception as e:  # une source en panne ne bloque pas le reste du site
            ms, rep, res = [], {"error": f"{type(e).__name__}: {e}"}, {}
        matches += ms
        results.update(res)
        report[lg.code] = rep
        if verbose:
            print(f"Basket {lg.name_fr} : {len(ms)} match(s) analysé(s)"
                  + (f", {rep['odds']} avec cotes" if "odds" in rep else f" ({rep.get('error')})"))
    matches.sort(key=lambda m: m["kickoff"])
    return {"generated_at": now.isoformat(timespec="seconds"), "matches": matches, "results": results,
            "report": report}


if __name__ == "__main__":
    res = run()
    for m in res["matches"][: int(sys.argv[1]) if len(sys.argv) > 1 else 12]:
        ml = next(x for x in m["markets"] if x["key"] == "bk_ml")
        print(f"{m['kickoff'][:16]} {m['league']} {m['home']['name']} – {m['away']['name']} : "
              f"{ml['sel']['1']['p']:.0%} / {ml['sel']['2']['p']:.0%}, score attendu "
              f"{m['expect']['home_pts']:.0f}-{m['expect']['away_pts']:.0f} ({m['source']})")
