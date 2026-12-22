"""Compétitions de basket suivies (22/12/2026 : NBA et EuroLeague, d'autres plus tard si on trouve leurs cotes)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class League:
    code: str
    name_fr: str
    name_en: str
    country_fr: str
    country_en: str
    source: str                 # "espn" ou "euroleague"
    ref: str                    # nom chez la source : « nba » (ESPN), « E » (EuroLeague)
    logo: str
    odds: str                   # "espn" (cotes du jour d'ESPN) ou "oddsapi"
    oddsapi_key: str | None = None
    ot_minutes: int = 5         # une prolongation dure 5 minutes dans les deux


NBA = League("NBA", "NBA", "NBA", "États-Unis", "USA", "espn", "nba",
             "https://a.espncdn.com/i/teamlogos/leagues/500/nba.png", "espn")
EUL = League("EUL", "EuroLeague", "EuroLeague", "Europe", "Europe", "euroleague", "E",
             "", "oddsapi", "basketball_euroleague")  # logo : lu sur le site officiel (data.league_logo)
LEAGUES = (NBA, EUL)
BY_CODE = {lg.code: lg for lg in LEAGUES}


def season_of(d: date) -> int:
    """Année de début de la saison (octobre à juin) : le 22/12/2026 est dans la saison 2026 (2026/27).
    L'EuroLeague commence fin septembre : septembre compte déjà pour la nouvelle saison."""
    return d.year if d.month >= 9 else d.year - 1


def season_days(season: int) -> tuple[date, date]:
    """Premier et dernier jour où chercher des matchs d'une saison (présaison comprise, écartée plus loin)."""
    return date(season, 9, 20), date(season + 1, 6, 30)
