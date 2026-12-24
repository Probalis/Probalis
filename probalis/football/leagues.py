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
    League("SC1", 4395, "Championship écossais", "Scottish Championship", "Écosse", "Scotland",
           "championship-ecosse", tier=2),
    League("SC2", 4669, "League One écossaise", "Scottish League One", "Écosse", "Scotland", "league-one-ecosse",
           tier=2),
    League("SC3", 4670, "League Two écossaise", "Scottish League Two", "Écosse", "Scotland", "league-two-ecosse",
           tier=2),
    # Championnats suivis par TheSportsDB seul (pas de fichier football-data.co.uk, donc pas de cotes)
    League("SA", 4668, "Saudi Pro League", "Saudi Pro League", "Arabie saoudite", "Saudi Arabia",
           "saudi-pro-league", "world"),
    # Divisions inférieures suivies par TheSportsDB seul (ajoutées le 24/12/2026) : modèle sans cotes, calé sur
    # les cotes de BSD quand il les a (voir relais.py) ; chargées sur plusieurs calculs (linked.NEW_ROUNDS_PER_RUN)
    League("D3", 4639, "3. Liga", "3. Liga", "Allemagne", "Germany", "3-liga", "world", tier=2),
    League("I3A", 5340, "Serie C (groupe A)", "Serie C (Group A)", "Italie", "Italy", "serie-c-groupe-a", "world", tier=2),
    League("I3B", 5339, "Serie C (groupe B)", "Serie C (Group B)", "Italie", "Italy", "serie-c-groupe-b", "world", tier=2),
    League("I3C", 4398, "Serie C (groupe C)", "Serie C (Group C)", "Italie", "Italy", "serie-c-groupe-c", "world", tier=2),
    League("SP3A", 5086, "Primera Federación (groupe 1)", "Primera Federación (Group 1)", "Espagne", "Spain", "primera-federacion-groupe-1", "world", tier=2),
    League("SP3B", 5088, "Primera Federación (groupe 2)", "Primera Federación (Group 2)", "Espagne", "Spain", "primera-federacion-groupe-2", "world", tier=2),
    League("F3", 4637, "National", "National", "France", "France", "national", "world", tier=2),
    League("N2", 4641, "Eerste Divisie", "Eerste Divisie", "Pays-Bas", "Netherlands", "eerste-divisie", "world", tier=2),
    League("P2", 4662, "Liga Portugal 2", "Liga Portugal 2", "Portugal", "Portugal", "liga-portugal-2", "world", tier=2),
    League("B2", 4623, "Challenger Pro League", "Challenger Pro League", "Belgique", "Belgium", "challenger-pro-league", "world", tier=2),
    League("T2", 4676, "1. Lig", "1. Lig", "Turquie", "Turkey", "1-lig", "world", tier=2),
    League("G2", 4640, "Super League 2", "Super League 2", "Grèce", "Greece", "super-league-2-grece", "world", tier=2),
    League("SA2", 5627, "First Division saoudienne", "Saudi First Division", "Arabie saoudite", "Saudi Arabia", "first-division-saoudienne", "world", tier=2),
    League("BRA2", 4404, "Série B brésilienne", "Brasileirão Série B", "Brésil", "Brazil", "serie-b-bresil", "world", tier=2, calendar=True),
    League("BRA3", 4625, "Série C brésilienne", "Brasileirão Série C", "Brésil", "Brazil", "serie-c-bresil", "world", tier=2, calendar=True),
    League("ARG2", 4616, "Primera Nacional", "Primera Nacional", "Argentine", "Argentina", "primera-nacional", "world", tier=2, calendar=True),
    League("MEX2", 4654, "Liga de Expansión", "Liga de Expansión MX", "Mexique", "Mexico", "liga-de-expansion", "world", tier=2),
    League("USL", 4684, "USL Championship", "USL Championship", "États-Unis", "USA", "usl-championship", "world", tier=2, calendar=True),
    League("ENN", 4681, "National League North", "National League North", "Angleterre", "England", "national-league-north", "world", tier=2),
    League("ENS", 4682, "National League South", "National League South", "Angleterre", "England", "national-league-south", "world", tier=2),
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
    # Ajoutées le 24/12/2026 (« tout doit être là ») : toutes les coupes et supercoupes des pays suivis que
    # TheSportsDB connaît (la Johan Cruyff Schaal et la Supercoupe de Turquie n'y sont pas)
    League("EFLT", 4847, "EFL Trophy", "EFL Trophy", "Angleterre", "England", "efl-trophy", "national", True),
    League("FAT", 4788, "FA Trophy", "FA Trophy", "Angleterre", "England", "fa-trophy", "national", True),
    League("SLC", 4888, "Coupe de la Ligue écossaise", "Scottish League Cup", "Écosse", "Scotland",
           "coupe-de-la-ligue-ecossaise", "national", True, neutral=("150", "200")),
    League("SCC", 5939, "Challenge Cup écossaise", "Scottish Challenge Cup", "Écosse", "Scotland",
           "challenge-cup-ecossaise", "national", True),
    League("TDL", 4509, "Coupe de la Ligue portugaise", "Taça da Liga", "Portugal", "Portugal",
           "coupe-de-la-ligue-portugaise", "national", True, neutral=("150", "200")),
    League("SPT", 5924, "Supercoupe du Portugal", "Portuguese Super Cup", "Portugal", "Portugal",
           "supercoupe-portugal", "national", True, neutral=("*",), calendar=True, by_season=True),
    League("BCUP", 5831, "Coupe de Belgique", "Belgian Cup", "Belgique", "Belgium", "coupe-de-belgique",
           "national", True),
    League("BSC", 5923, "Supercoupe de Belgique", "Belgian Super Cup", "Belgique", "Belgium",
           "supercoupe-belgique", "national", True, neutral=(), calendar=True, by_season=True),
    League("TCUP", 4960, "Coupe de Turquie", "Turkish Cup", "Turquie", "Turkey", "coupe-de-turquie", "national",
           True),
    League("GCUP", 5830, "Coupe de Grèce", "Greek Cup", "Grèce", "Greece", "coupe-de-grece", "national", True),
    League("GSC", 5916, "Supercoupe de Grèce", "Greek Super Cup", "Grèce", "Greece", "supercoupe-grece",
           "national", True, neutral=("*",), calendar=True, by_season=True),
    League("KSC", 5649, "Coupe du Roi saoudienne", "Saudi King's Cup", "Arabie saoudite", "Saudi Arabia",
           "coupe-du-roi-saoudienne", "national", True),
    League("SSC", 5650, "Supercoupe d'Arabie saoudite", "Saudi Super Cup", "Arabie saoudite", "Saudi Arabia",
           "supercoupe-arabie-saoudite", "national", True, neutral=("*",), calendar=True, by_season=True),
    League("CDB", 4725, "Coupe du Brésil", "Copa do Brasil", "Brésil", "Brazil", "coupe-du-bresil", "national",
           True, neutral=(), calendar=True),
    League("SCB", 5776, "Supercoupe du Brésil", "Brazilian Super Cup", "Brésil", "Brazil", "supercoupe-bresil",
           "national", True, neutral=("*",), calendar=True, by_season=True),
    League("CARG", 4500, "Coupe d'Argentine", "Copa Argentina", "Argentine", "Argentina", "coupe-d-argentine",
           "national", True, neutral=("*",)),
    League("TCAR", 5664, "Trophée des champions d'Argentine", "Trofeo de Campeones", "Argentine", "Argentina",
           "trophee-des-champions-argentine", "national", True, neutral=("*",), calendar=True, by_season=True),
    League("SCAR", 5663, "Supercoupe internationale d'Argentine", "Supercopa Internacional", "Argentine",
           "Argentina", "supercoupe-argentine", "national", True, neutral=("*",), calendar=True, by_season=True),
    League("CDCM", 5662, "Campeón de Campeones", "Campeón de Campeones", "Mexique", "Mexico",
           "campeon-de-campeones", "national", True, neutral=("*",), calendar=True, by_season=True),
    League("USOC", 5199, "US Open Cup", "US Open Cup", "États-Unis", "USA", "us-open-cup", "national", True,
           neutral=(), calendar=True),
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
