"""Compétitions de basket suivies (22/12/2026 : NBA et EuroLeague ; 23/12/2026 : EuroCup et NCAA)."""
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
    ref: str                    # nom chez la source : « nba » (ESPN), « E » (EuroLeague), « U » (EuroCup)
    logo: str
    odds: str                   # "espn" (cotes du jour d'ESPN), "oddsapi" ou "none" (pas de cotes gratuites)
    oddsapi_key: str | None = None
    ot_minutes: int = 5         # une prolongation dure 5 minutes partout
    periods: int = 4            # périodes du temps réglementaire : 4 quart-temps, ou 2 mi-temps (NCAA)
    minutes: int = 48           # durée du temps réglementaire (NBA 48, Europe et NCAA 40)
    espn_query: str = ""        # NCAA : « groups=50 » = tous les matchs de 1re division, pas seulement les plus suivis
    d1_only: bool = False       # NCAA : on écarte les matchs contre des équipes hors 1re division (sans conférence)


NBA = League("NBA", "NBA", "NBA", "États-Unis", "USA", "espn", "nba",
             "https://a.espncdn.com/i/teamlogos/leagues/500/nba.png", "espn")
# Logos de l'EuroLeague (orange) et de l'EuroCup (bleu), 23/12/2026 : emblèmes de TheSportsDB (ligues 4546 et 4547),
# comme ceux des championnats de foot.
EUL = League("EUL", "EuroLeague", "EuroLeague", "Europe", "Europe", "euroleague", "E",
             "https://r2.thesportsdb.com/images/media/league/badge/7xjtuy1554397263.png", "oddsapi",
             "basketball_euroleague", minutes=40)
# EuroCup : même site officiel que l'EuroLeague ; aucune cote gratuite (ni ESPN, ni The Odds API) : forces seules
EUC = League("EUC", "EuroCup", "EuroCup", "Europe", "Europe", "euroleague", "U",
             "https://r2.thesportsdb.com/images/media/league/badge/w54nor1554757326.png", "none", minutes=40)
# NCAA (universités américaines, hommes, 1re division) : ESPN, cotes d'un bookmaker américain comme la NBA
NCAA = League("NCAA", "NCAA", "NCAA", "États-Unis · universités", "USA · college", "espn", "mens-college-basketball",
              "https://a.espncdn.com/redesign/assets/img/icons/NCAASports_MensBasketball.png", "espn",
              periods=2, minutes=40, espn_query="&groups=50&limit=500", d1_only=True)
LEAGUES = (NBA, EUL, EUC, NCAA)
BY_CODE = {lg.code: lg for lg in LEAGUES}


def season_of(d: date) -> int:
    """Année de début de la saison (octobre à juin) : le 22/12/2026 est dans la saison 2026 (2026/27).
    L'EuroLeague commence fin septembre : septembre compte déjà pour la nouvelle saison."""
    return d.year if d.month >= 9 else d.year - 1


def season_days(season: int) -> tuple[date, date]:
    """Premier et dernier jour où chercher des matchs d'une saison (présaison comprise, écartée plus loin)."""
    return date(season, 9, 20), date(season + 1, 6, 30)
