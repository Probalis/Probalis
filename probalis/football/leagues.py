"""Compétitions couvertes (sources gratuites, voir docs/03-sources-gratuites.md)."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class League:
    code: str          # code interne ; pour les championnats masculins, code football-data.co.uk (fichiers CSV)
    tsdb_id: int       # identifiant TheSportsDB (calendrier, résultats, logos)
    name_fr: str
    name_en: str
    country_fr: str
    country_en: str
    slug: str
    # "domestic" : championnat masculin avec fichiers football-data.co.uk ; "extra" : championnat des fichiers
    # « new » de football-data (résultats et cote 1-N-2 seulement : Brésil, Argentine…) ; "europe" : coupe d'Europe
    # masculine ; "national" : coupe ou supercoupe d'un pays ; "continental" : coupe des clubs d'un autre continent
    # (Asie, Afrique, Amérique du Sud) ; "women" : football féminin ; "world" : championnat masculin suivi par
    # TheSportsDB seul (sans cotes)
    category: str = "domestic"
    cup: bool = False  # compétition à tours de coupe (Ligue des champions, Coupe de France, etc.)
    logo_on_dark: bool = False  # logo officiel blanc : à afficher sur un fond foncé
    tier: int = 1      # 2 : division inférieure (rubrique « Divisions inférieures »)
    # Tours joués sur terrain neutre (numérotation TheSportsDB : 150 demi-finale, 200 finale ; "*" : tous)
    neutral: tuple[str, ...] = ("200",)
    calendar: bool = False  # saisons sur l'année civile, nommées « 2026 » chez TheSportsDB (sinon « 2026-2027 »)
    rounds: tuple[int, ...] = ()  # tours connus chez TheSportsDB (coupes ; vide : on les cherche tous)
    # Supercoupes : 1 à 3 matchs par saison, rangés tantôt en tour 0, tantôt en 200 chez TheSportsDB : on lit la saison
    # entière en une demande (eventsseason, 15 matchs au plus avec la clé gratuite : assez) au lieu de tour par tour.
    by_season: bool = False


# Tours possibles chez TheSportsDB (coupes), dans l'ordre où ils se jouent : 400 (tour préliminaire : Coppa Italia,
# Carabao Cup, Coupe du Roi…), 0 (tour mal rangé : 1er tour de la Coupe des Pays-Bas, mais aussi quarts, demies et
# finale de la Coupe de France certaines saisons : toujours lu), 1 à 8 (tours ou journées), 64 (32es de finale),
# 32 (16es), 16 (8es), 125 (quarts), 150 (demies), 200 (finale). Vérifié sur 3 saisons de 8 coupes (4/12/2026).
CUP_ROUND_CODES = (400, 0, 1, 2, 3, 4, 5, 6, 7, 8, 64, 32, 16, 125, 150, 200)


LEAGUES: tuple[League, ...] = (
    League("E0", 4328, "Premier League", "Premier League", "Angleterre", "England", "premier-league"),
    League("SP1", 4335, "LaLiga", "LaLiga", "Espagne", "Spain", "liga"),
    League("I1", 4332, "Serie A", "Serie A", "Italie", "Italy", "serie-a"),
    League("D1", 4331, "Bundesliga", "Bundesliga", "Allemagne", "Germany", "bundesliga"),
    League("F1", 4334, "Ligue 1", "Ligue 1", "France", "France", "ligue-1"),
    League("E1", 4329, "Championship", "Championship", "Angleterre", "England", "championship"),
    League("N1", 4337, "Eredivisie", "Eredivisie", "Pays-Bas", "Netherlands", "eredivisie"),
    League("P1", 4344, "Liga Portugal", "Liga Portugal", "Portugal", "Portugal", "liga-portugal"),
    League("B1", 4338, "Pro League", "Pro League", "Belgique", "Belgium", "pro-league"),
    League("T1", 4339, "Süper Lig", "Süper Lig", "Turquie", "Turkey", "super-lig"),
    League("SC0", 4330, "Premiership", "Premiership", "Écosse", "Scotland", "premiership-ecosse"),
    League("G1", 4336, "Super League", "Super League", "Grèce", "Greece", "super-league-grece"),
    # Divisions inférieures (fichiers football-data.co.uk, avec cotes ; la National League n'a ni tirs ni corners)
    League("D2", 4399, "2. Bundesliga", "2. Bundesliga", "Allemagne", "Germany", "2-bundesliga", tier=2),
    League("I2", 4394, "Serie B", "Serie B", "Italie", "Italy", "serie-b", tier=2),
    League("F2", 4401, "Ligue 2", "Ligue 2", "France", "France", "ligue-2", tier=2),
    League("SP2", 4400, "LaLiga 2", "LaLiga 2", "Espagne", "Spain", "laliga-2", tier=2),
    League("E2", 4396, "League One", "League One", "Angleterre", "England", "league-one", tier=2),
    League("E3", 4397, "League Two", "League Two", "Angleterre", "England", "league-two", tier=2),
    League("EC", 4590, "National League", "National League", "Angleterre", "England", "national-league", tier=2),
    # Championnats suivis par TheSportsDB seul (pas de fichier football-data.co.uk, donc pas de cotes)
    League("SA", 4668, "Saudi Pro League", "Saudi Pro League", "Arabie saoudite", "Saudi Arabia",
           "saudi-pro-league", "world"),
    # Championnats des fichiers « new » de football-data.co.uk : résultats et cote 1-N-2 (pas de mi-temps, de tirs,
    # de corners ni de cartons, pas de cote plus/moins de buts)
    League("BRA", 4351, "Brasileirão", "Brasileirão", "Brésil", "Brazil", "brasileirao", "extra", calendar=True),
    League("ARG", 4406, "Liga Profesional", "Liga Profesional", "Argentine", "Argentina", "liga-profesional",
           "extra", calendar=True),
    League("USA", 4346, "MLS", "MLS", "États-Unis", "USA", "mls", "extra"),
    League("MEX", 4350, "Liga MX", "Liga MX", "Mexique", "Mexico", "liga-mx", "extra"),
    # Coupes d'Europe : un modèle commun relie les forces des différents pays (voir football/linked.py)
    League("UCL", 4480, "Ligue des champions", "Champions League", "Europe", "Europe", "ligue-des-champions",
           "europe", True, logo_on_dark=True),
    League("UEL", 4481, "Ligue Europa", "Europa League", "Europe", "Europe", "ligue-europa", "europe", True,
           logo_on_dark=True),
    League("UECL", 5071, "Ligue Conférence", "Conference League", "Europe", "Europe", "ligue-conference",
           "europe", True, logo_on_dark=True),
    League("USC", 4512, "Supercoupe de l'UEFA", "UEFA Super Cup", "Europe", "Europe", "supercoupe-uefa", "europe",
           True, neutral=("*",), calendar=True, by_season=True),
    # Coupes nationales : un modèle relié par pays (toutes ses divisions suivies + ses matchs de coupe, voir
    # football/coupes.py). Les clubs de divisions non suivies (amateurs…) n'ont que le niveau moyen de ces clubs.
    League("FAC", 4482, "FA Cup", "FA Cup", "Angleterre", "England", "fa-cup", "national", True,
           neutral=("150", "200")),
    League("EFL", 4570, "Carabao Cup", "Carabao Cup", "Angleterre", "England", "carabao-cup", "national", True),
    League("CSH", 4571, "Community Shield", "Community Shield", "Angleterre", "England", "community-shield",
           "national", True, neutral=("*",), calendar=True, by_season=True),
    League("CDR", 4483, "Coupe du Roi", "Copa del Rey", "Espagne", "Spain", "coupe-du-roi", "national", True),
    League("SCE", 4511, "Supercoupe d'Espagne", "Spanish Super Cup", "Espagne", "Spain", "supercoupe-espagne",
           "national", True, neutral=("*",), by_season=True),
    League("CDF", 4484, "Coupe de France", "Coupe de France", "France", "France", "coupe-de-france", "national",
           True),
    League("TDC", 4901, "Trophée des champions", "Trophée des Champions", "France", "France",
           "trophee-des-champions", "national", True, neutral=("*",), calendar=True, by_season=True),
    League("CIT", 4506, "Coupe d'Italie", "Coppa Italia", "Italie", "Italy", "coupe-d-italie", "national", True),
    League("SCI", 4507, "Supercoupe d'Italie", "Italian Super Cup", "Italie", "Italy", "supercoupe-italie",
           "national", True, neutral=("*",), calendar=True, by_season=True),
    League("DFB", 4485, "DFB-Pokal", "DFB-Pokal", "Allemagne", "Germany", "dfb-pokal", "national", True),
    League("DFLS", 4903, "Supercoupe d'Allemagne", "German Super Cup", "Allemagne", "Germany",
           "supercoupe-allemagne", "national", True, neutral=(), calendar=True, by_season=True),
    League("KNVB", 4902, "Coupe des Pays-Bas", "KNVB Cup", "Pays-Bas", "Netherlands", "coupe-des-pays-bas",
           "national", True),
    League("TACA", 4510, "Coupe du Portugal", "Taça de Portugal", "Portugal", "Portugal", "coupe-du-portugal",
           "national", True),
    League("SCOC", 4723, "Coupe d'Écosse", "Scottish Cup", "Écosse", "Scotland", "coupe-d-ecosse", "national",
           True, neutral=("150", "200")),
    # Coupes des clubs des autres continents : modèle relié par continent (championnats suivis du continent +
    # matchs de la coupe). Pas de cotes gratuites pour l'Asie et l'Afrique.
    League("AFCCL", 4719, "Ligue des champions de l'AFC", "AFC Champions League Elite", "Asie", "Asia",
           "ligue-des-champions-afc", "continental", True, neutral=("125", "150", "200")),
    League("CAFCL", 4720, "Ligue des champions de la CAF", "CAF Champions League", "Afrique", "Africa",
           "ligue-des-champions-caf", "continental", True, neutral=()),
    League("CAFCC", 5057, "Coupe de la Confédération", "CAF Confederation Cup", "Afrique", "Africa",
           "coupe-de-la-confederation", "continental", True, neutral=()),
    League("LIB", 4501, "Copa Libertadores", "Copa Libertadores", "Amérique du Sud", "South America",
           "copa-libertadores", "continental", True, calendar=True),
    League("SUD", 4724, "Copa Sudamericana", "Copa Sudamericana", "Amérique du Sud", "South America",
           "copa-sudamericana", "continental", True, calendar=True),
    # Football féminin : résultats TheSportsDB, un modèle commun à tous ces championnats
    League("UWCL", 4889, "Ligue des champions féminine", "Women's Champions League", "Europe", "Europe",
           "ligue-des-champions-feminine", "women", True),
    League("WSL", 4849, "Women's Super League", "Women's Super League", "Angleterre", "England",
           "womens-super-league", "women"),
    League("FBL", 5204, "Frauen-Bundesliga", "Frauen-Bundesliga", "Allemagne", "Germany", "frauen-bundesliga",
           "women"),
    League("WD1", 5203, "Arkema Première Ligue (D1)", "Arkema Première Ligue (D1)", "France", "France",
           "premiere-ligue", "women"),
    League("LIGAF", 5106, "Liga F", "Liga F", "Espagne", "Spain", "liga-f", "women"),
    League("SAW", 5205, "Serie A féminine", "Serie A Women", "Italie", "Italy", "serie-a-femminile", "women"),
)

BY_CODE = {lg.code: lg for lg in LEAGUES}


def season_codes(start_year: int, n: int) -> list[str]:
    """Codes de saison football-data.co.uk, du plus récent au plus ancien : 2026 -> '2627', '2526', ..."""
    return [f"{(y) % 100:02d}{(y + 1) % 100:02d}" for y in range(start_year, start_year - n, -1)]


def tsdb_seasons(start_year: int, n: int) -> list[str]:
    """Saisons au format TheSportsDB, de la plus récente à la plus ancienne : 2026 -> '2026-2027', ..."""
    return [f"{y}-{y + 1}" for y in range(start_year, start_year - n, -1)]


def current_season_start(today) -> int:
    """Une saison commence en juillet."""
    return today.year if today.month >= 7 else today.year - 1


def season_names(lg: League, today, n: int, current: str | None = None) -> list[str]:
    """Saisons TheSportsDB d'une compétition, de la plus récente à la plus ancienne.

    current : saison en cours annoncée par TheSportsDB (« 2026-2027 » ou « 2026 »), sinon calculée."""
    if current and current[:4].isdigit():
        y = int(current[:4])
    else:
        y = today.year if lg.calendar else current_season_start(today)
    return [str(y - k) if lg.calendar else f"{y - k}-{y - k + 1}" for k in range(n)]


def is_neutral(lg: League, rnd) -> bool:
    """Le match se joue-t-il sur terrain neutre (finale, supercoupe…) ?"""
    return "*" in lg.neutral or str(rnd) in lg.neutral
