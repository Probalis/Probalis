"""Coupes nationales (Coupe de France, Coupe du Roi, FA Cup…) et coupes des clubs des autres continents
(Ligue des champions de l'AFC et de la CAF, Copa Libertadores, Copa Sudamericana).

Le problème des coupes : des clubs de divisions différentes s'y croisent. On les situe avec un « modèle relié »
(football/model.py, fit_linked), comme pour les coupes d'Europe :

- Coupes nationales : un modèle par pays. Chaque club des divisions suivies (fichiers football-data.co.uk :
  5 divisions en Angleterre, 4 en Écosse, 2 en Espagne, France, Italie et Allemagne, 1 aux Pays-Bas et au
  Portugal) a sa force propre ; chaque division a sa force moyenne. Les matchs de championnat mesurent les écarts
  entre clubs d'une même division ; les matchs de coupe des 3 dernières saisons (TheSportsDB) et les montées et
  descentes mesurent l'écart entre divisions. Les clubs des divisions non suivies (3e division espagnole ou
  française, amateurs…) forment un groupe « hors » : ils reçoivent le niveau moyen de ces clubs en coupe, plus ce
  que leurs propres matchs de coupe disent d'eux. Leurs matchs ont une confiance « faible » (jamais dans les paris
  du jour).
- Coupes des autres continents : un modèle par continent. Les clubs des championnats suivis (Arabie saoudite par
  TheSportsDB ; Japon, Chine, Brésil, Argentine par les fichiers « new » de football-data.co.uk) ont leur force
  propre ; les autres pays ne sont situés que par les matchs de la coupe (groupe « pays : … »).

Les scores après prolongation ou tirs au but comptent comme un nul à 90 minutes (voir model.Game.extra_time).

Appels à TheSportsDB : chaque tour d'une coupe est une adresse (journée). Les tours finis sont gardés pour
toujours ; un calcul ne fait au plus que NEW_CALLS_PER_RUN demandes de tours jamais vus, pour que le premier
remplissage (environ 400 tours pour 3 saisons) s'étale sur plusieurs calculs au lieu d'en rallonger un seul.
"""
from __future__ import annotations

import math
from collections import Counter
from datetime import date, datetime, timedelta, timezone

from . import espn, fixtures
from .data import load_extra, load_history
from .fixtures import match_names, next_event, round_events, season_events
from .leagues import BY_CODE, CUP_ROUND_CODES, LEAGUES, League, current_season_start, season_codes, season_names
from .linked import (Linked, LinkedData, _first_half_share, _games_from_events, _group_table, country_key,
                     league_events, neutral_event)
from .model import Game, fit_linked

N_SEASONS = 3
NEW_CALLS_PER_RUN = 90          # tours jamais demandés, par calcul (environ 10 minutes au plus)
MIN_NAME = 0.6                  # ressemblance minimale des noms (plus stricte : beaucoup de clubs inconnus en coupe)
_budget = {"left": NEW_CALLS_PER_RUN}

# Divisions suivies de chaque pays (fichiers football-data.co.uk), de la 1re à la dernière
NATIONAL_SOURCES = {
    "england": ("E0", "E1", "E2", "E3", "EC"), "spain": ("SP1", "SP2"), "france": ("F1", "F2"),
    "italy": ("I1", "I2"), "germany": ("D1", "D2"), "netherlands": ("N1",), "portugal": ("P1",),
    "scotland": ("SC0", "SC1", "SC2", "SC3"),
    # 24/12/2026 : pays dont on ajoute les coupes (fichiers « new » de football-data, ou TheSportsDB seul pour
    # l'Arabie saoudite : mêmes numéros d'équipe que la coupe)
    "belgium": ("B1",), "turkey": ("T1",), "greece": ("G1",), "brazil": ("BRA",), "argentina": ("ARG",),
    "mexico": ("MEX",), "usa": ("USA",), "saudi arabia": ("SA",),
}
# 24/12/2026 : divisions TheSportsDB des pays déjà suivis (les clubs de 3e division ne sont plus « hors » en coupe)
for _c, _codes in {"england": ("ENN", "ENS"), "germany": ("D3",), "italy": ("I3A", "I3B", "I3C"),
                   "spain": ("SP3A", "SP3B"), "france": ("F3",), "netherlands": ("N2",), "portugal": ("P2",),
                   "belgium": ("B2",), "turkey": ("T2",), "greece": ("G2",), "saudi arabia": ("SA2",),
                   "brazil": ("BRA2", "BRA3"), "argentina": ("ARG2",), "mexico": ("MEX2",), "usa": ("USL",)}.items():
    NATIONAL_SOURCES[_c] = NATIONAL_SOURCES[_c] + _codes
# et pays ajoutés le même jour
NATIONAL_SOURCES.update({
    "austria": ("AUT", "AUT2"), "switzerland": ("SWZ", "SWZ2"), "denmark": ("DNK", "DNK2"), "norway": ("NOR", "NOR2"),
    "sweden": ("SWE", "SWE2"), "poland": ("POL", "POL2"), "romania": ("ROU", "ROU2"), "ireland": ("IRL", "IRL2"),
    "finland": ("FIN",), "japan": ("JPN", "JPN2"), "china": ("CHN", "CHN2"), "russia": ("RUS", "RUS2"),
    "australia": ("AUS",), "south korea": ("KOR", "KOR2"), "chile": ("CHI", "CHI2"), "egypt": ("EGY",),
    "south africa": ("RSA",),
})
# Championnats qui situent les clubs des coupes des autres continents : pays -> (source, code)
CONTINENT_SOURCES = {
    "Asia": {"saudi arabia": ("tsdb", "SA"), "japan": ("extra", "JPN"), "china": ("extra", "CHN"),
             "south korea": ("tsdb", "KOR"), "australia": ("tsdb", "AUS")},
    # Championnats africains suivis depuis le 24/12/2026 (TheSportsDB seul)
    "Africa": {"egypt": ("tsdb", "EGY"), "morocco": ("tsdb", "MAR"), "south africa": ("tsdb", "RSA"),
               "nigeria": ("tsdb", "NGA"), "algeria": ("tsdb", "ALG"), "tunisia": ("tsdb", "TUN"),
               "ghana": ("tsdb", "GHA"), "cameroon": ("tsdb", "CMR"), "senegal": ("tsdb", "SEN"),
               "ivory coast": ("tsdb", "CIV"), "kenya": ("tsdb", "KEN"), "zambia": ("tsdb", "ZAM")},
    "South America": {"brazil": ("extra", "BRA"), "argentina": ("extra", "ARG"), "chile": ("tsdb", "CHI")},
}
_COUNTRY = {"china pr": "china", "korea republic": "south korea", "republic of korea": "south korea",
            "ir iran": "iran", "uae": "united arab emirates", "cote d'ivoire": "ivory coast"}
ALWAYS_LOW = {"CAFCL", "CAFCC", "CAFSC",
              # championnats africains (24/12/2026) : sans cotes, résultats moins complets, jamais testés
              "CMR", "NGA", "MAR", "MAR2", "SEN", "CIV", "GHA", "EGY", "ALG", "ALG2", "TUN", "RSA", "KEN", "ZAM",
              "EGYL", "RSA8"}  # aucun championnat africain suivi : estimation fragile, confiance « faible »


def reset_budget(n: int = NEW_CALLS_PER_RUN) -> None:
    _budget["left"] = n


def _country(name: str | None) -> str | None:
    c = country_key(name)
    return _COUNTRY.get(c, c) if c else None


# --- Tours des coupes (TheSportsDB) --------------------------------------------------------------------------

def _round(lg: League, season: str, rnd: int, current: bool) -> list[dict]:
    """Matchs d'un tour ; un tour jamais demandé consomme le budget du calcul (sinon : vide pour cette fois)."""
    path = fixtures._cache_path("eventsround", {"id": lg.tsdb_id, "r": rnd, "s": season})  # noqa: SLF001
    if not path.exists():
        if _budget["left"] <= 0:
            return []
        _budget["left"] -= 1
    return round_events(lg.tsdb_id, season, rnd, past_season=not current)


def _season(lg: League, season: str, current: bool) -> list[dict]:
    """Saison entière d'une supercoupe ; une saison jamais demandée consomme le budget du calcul."""
    path = fixtures._cache_path("eventsseason", {"id": lg.tsdb_id, "s": season})  # noqa: SLF001
    if not path.exists():
        if _budget["left"] <= 0:
            return []
        _budget["left"] -= 1
    return season_events(lg.tsdb_id, season, past_season=not current)


def _order(lg: League) -> list[int]:
    return list(lg.rounds or CUP_ROUND_CODES)


def cup_events(lg: League, today: date, n: int = N_SEASONS) -> list[dict]:
    """Matchs d'une coupe (joués ou à venir) sur n saisons. Saison en cours : les tours déjà commencés et ceux
    jusqu'au prochain tour annoncé (plus le suivant) ; saisons passées : tous les tours connus de la coupe."""
    nxt = next_event(lg.tsdb_id)
    seasons = season_names(lg, today, n, (nxt or {}).get("strSeason"))
    order = _order(lg)
    try:
        nxt_round = int((nxt or {}).get("intRound"))
    except (TypeError, ValueError):
        nxt_round = None
    out: list[dict] = []
    for i, s in enumerate(seasons):
        current = i == 0
        if lg.by_season:
            out += _season(lg, s, current)
            continue
        rounds = order
        if current:
            if nxt_round in order:
                rounds = order[:order.index(nxt_round) + 2]
            elif nxt_round is not None:
                rounds = order + [nxt_round]
            else:  # rien d'annoncé : seulement les tours déjà connus (résultats en attente)
                rounds = [r for r in order if fixtures._cache_path(  # noqa: SLF001
                    "eventsround", {"id": lg.tsdb_id, "r": r, "s": s}).exists()]
        for r in rounds:
            out += _round(lg, s, r, current)
    if nxt and nxt.get("idEvent") and all(e.get("idEvent") != nxt["idEvent"] for e in out):
        out.append(nxt)
    if lg.category == "national" and not lg.by_season:
        out += espn_missing(lg, today, out, nxt)
    return out


# --- Matchs à venir pris chez ESPN ---------------------------------------------------------------------------
# TheSportsDB gratuit renvoie au plus 50 matchs par tour (et 3 par jour) : les premiers tours des coupes, plus
# chargés, y sont incomplets (FA Cup : qualifications et premiers tours proprement dits sous le même numéro ;
# 4/12/2026 : 1 match sur 18 au 2e tour). ESPN donne la liste complète du jour : les matchs qui manquent sont ajoutés
# comme des matchs TheSportsDB, avec un numéro « espn-… » (réglés ensuite avec le score à 90 minutes d'ESPN).
ESPN_PREFIX = "espn-"
ESPN_TEAM = "espn:"      # numéro d'un club vu seulement chez ESPN (relié par son nom dans national_data)
ESPN_DAYS = 4            # jours lus chez ESPN à partir du prochain match annoncé (un tour s'étale sur un week-end)
ESPN_HORIZON = 8         # jours à venir analysés (comme pipeline.HORIZON_DAYS)
ESPN_SAME_TEAM = 0.85    # ressemblance minimale pour reconnaître un club déjà connu de TheSportsDB


def is_espn_match(mid: str | None) -> bool:
    return bool(mid) and str(mid).startswith(ESPN_PREFIX)


def _longest(names: list[str]) -> str:
    return max(names, key=len) if names else ""


def espn_missing(lg: League, today: date, events: list[dict], nxt: dict | None) -> list[dict]:
    """Matchs à venir de la coupe qu'ESPN connaît et que TheSportsDB ne donne pas, au format de TheSportsDB."""
    slug = espn.SLUGS.get(lg.code)
    first = fixtures._kickoff(nxt) if nxt else None  # noqa: SLF001
    if not slug or first is None or not (today <= first.date() <= today + timedelta(days=ESPN_HORIZON)):
        return []
    last = min(first.date() + timedelta(days=ESPN_DAYS - 1), today + timedelta(days=ESPN_HORIZON))
    days, d = [], first.date()
    while d <= last:
        days.append(d)
        d += timedelta(days=1)
    seen, theirs = set(), []
    for d in days:
        for ev in espn.scoreboard(slug, d):
            if ev["id"] not in seen and ev.get("st") == "pre" and ev.get("ko") and ev.get("h") and ev.get("a"):
                seen.add(ev["id"])
                theirs.append(ev)
    if not theirs:
        return []
    # Matchs ESPN déjà connus de TheSportsDB (mêmes équipes, même heure à 3 h près) : on ne les ajoute pas
    start = datetime.combine(days[0], datetime.min.time(), timezone.utc) - timedelta(hours=12)
    end = datetime.combine(last, datetime.min.time(), timezone.utc) + timedelta(days=1, hours=12)
    ours = []
    for e in events:
        ko = fixtures._kickoff(e)  # noqa: SLF001
        if e.get("idEvent") and ko and start <= ko <= end:
            ours.append({"key": str(e["idEvent"]), "league": lg.code, "kickoff": ko.isoformat(),
                         "home": e.get("strHomeTeam") or "", "away": e.get("strAwayTeam") or ""})
    covered = {ref[1] for ref in espn.link(ours).values()} if ours else set()
    # Clubs : numéro « espn:<nom> » ; national_data les relie ensuite aux clubs déjà connus (même nom chez TheSportsDB,
    # ou nom football-data), en un seul endroit pour que le modèle et la liste des matchs disent la même chose.
    out = []
    for ev in theirs:
        if ev["id"] in covered:
            continue
        ko = espn._dt(ev["ko"])  # noqa: SLF001
        side = {}
        for k, key in (("h", "Home"), ("a", "Away")):
            name = _longest(ev[k])
            side[key] = (f"{ESPN_TEAM}{fixtures.normalize(name).replace(' ', '-')}", name, sorted(set(ev[k])))
        out.append({"idEvent": f"{ESPN_PREFIX}{ev['id']}", "idLeague": str(lg.tsdb_id), "strSport": "Soccer",
                    "strTimestamp": ko.strftime("%Y-%m-%dT%H:%M:%S"), "dateEvent": ko.strftime("%Y-%m-%d"),
                    "strTime": ko.strftime("%H:%M:%S"), "strStatus": "Not Started", "intHomeScore": None,
                    "intAwayScore": None, "intRound": (nxt or {}).get("intRound"), "strSeason": (nxt or {}).get("strSeason"),
                    "idHomeTeam": side["Home"][0], "strHomeTeam": side["Home"][1],
                    "idAwayTeam": side["Away"][0], "strAwayTeam": side["Away"][1], "strVenue": None,
                    # Logo ESPN du club, sinon recherché chez TheSportsDB (la construction du site préfère celui de
                    # TheSportsDB s'il connaît déjà le club)
                    "strHomeTeamBadge": ev.get("hl") or fixtures.search_badge(ev["h"], lg.country_en),
                    "strAwayTeamBadge": ev.get("al") or fixtures.search_badge(ev["a"], lg.country_en),
                    "strCountry": None, "espn": [slug, ev["id"], espn.espn_day(ko).strftime("%Y%m%d")],
                    "espnNames": {side["Home"][0]: side["Home"][2], side["Away"][0]: side["Away"][2]}})
    return out


# --- Coupes nationales -----------------------------------------------------------------------------------------

def _teams(events: list[dict]) -> dict[str, str]:
    names: dict[str, str] = {}
    for e in events:
        for side in ("Home", "Away"):
            tid = e.get(f"id{side}Team")
            if tid:
                names[str(tid)] = e.get(f"str{side}Team") or names.get(str(tid), "")
    return names


def _tsdb_league(lg: League, today: date, games: list[Game], group_of: dict[str, str]) -> set[str]:
    """Championnat suivi par TheSportsDB seul (Ligue saoudienne…) : ses matchs, clubs nommés par leur numéro."""
    nxt = next_event(lg.tsdb_id)
    seasons = season_names(lg, today, 2, (nxt or {}).get("strSeason"))
    try:
        nr = int((nxt or {}).get("intRound"))
    except (TypeError, ValueError):
        nr = None
    ev = league_events(lg, seasons, seasons[0], nr)
    games += _games_from_events(ev, lambda t: f"t{t}" if t else None, "dom")
    ids = set(_teams(ev))
    for t in ids:
        group_of[f"t{t}"] = lg.code
    return ids


def national_data(cups: list[League], today: date, events: list[dict] | None = None) -> LinkedData:
    """Matchs (toutes les divisions suivies du pays + ses coupes) et correspondance des clubs."""
    country = country_key(cups[0].country_en) or "?"
    start = current_season_start(today)
    games: list[Game] = []
    group_of: dict[str, str] = {}
    last_div: dict[str, tuple[date, str]] = {}
    fd_names: set[str] = set()
    tsdb_ids: set[str] = set()   # clubs d'un championnat suivi par TheSportsDB seul (numéro de la coupe)
    for code in NATIONAL_SOURCES.get(country, ()):
        src = BY_CODE.get(code)
        if src is not None and src.category == "world":
            tsdb_ids |= _tsdb_league(src, today, games, group_of)
            continue
        if src is not None and src.category == "extra":
            rows = load_extra(code)
        else:
            rows = load_history(code, season_codes(start, N_SEASONS))
        for m in rows:
            if not m.played or (today - m.date).days > N_SEASONS * 365:
                continue
            games.append(Game(m.date, f"{country}|{m.home}", f"{country}|{m.away}", m.fthg, m.ftag, "dom",
                              comp=code))
            for t in (m.home, m.away):
                fd_names.add(t)
                if t not in last_div or m.date > last_div[t][0]:
                    last_div[t] = (m.date, code)
    for t, (_, code) in last_div.items():
        group_of[f"{country}|{t}"] = code
    if events is None:
        events = [e for lg in cups for e in cup_events(lg, today)]
    all_names = _teams(events)
    names = {t: n for t, n in all_names.items() if not t.startswith(ESPN_TEAM)}
    mapping = match_names(sorted(set(names.values())), sorted(fd_names), min_score=MIN_NAME)
    node_of_id: dict[str, str] = {}
    display: dict[str, str] = {}
    unmatched: list[str] = []
    for tid, name in names.items():
        fd = mapping.get(name)
        if fd:
            node_of_id[tid] = f"{country}|{fd}"
        elif tid in tsdb_ids:
            node_of_id[tid] = f"t{tid}"
        else:
            node_of_id[tid] = f"t{tid}"
            group_of[f"t{tid}"] = f"hors:{country}"
            unmatched.append(name)
        display[node_of_id[tid]] = name
    # Clubs vus seulement chez ESPN (premiers tours) : même club que chez TheSportsDB si le nom est sûr (il garde
    # ses matchs de coupe), sinon club football-data, sinon nouveau club hors des divisions suivies.
    espn_names = {t: n for t, n in all_names.items() if t.startswith(ESPN_TEAM)}
    if espn_names:
        _link_espn_teams(espn_names, events, names, mapping, fd_names, country, node_of_id, group_of, display,
                         unmatched)
    games += _games_from_events(events, node_of_id.get, "cup")
    return LinkedData(games, group_of, node_of_id, display, sorted(unmatched), _first_half_share(start))


def _unique_hits(cands: dict[str, list[str]], targets: list[str], taken: set[str]) -> dict[str, str]:
    """Club ESPN -> cible, par ses noms (long, puis courts), seulement si la cible est sûre (ressemblance
    ESPN_SAME_TEAM) et ne vaut que pour un seul club ESPN ; jamais une cible déjà prise."""
    claims: dict[str, set[str]] = {}
    for key, names in cands.items():
        for n in names:
            hit = match_names([n], targets, min_score=ESPN_SAME_TEAM).get(n)
            if hit and hit not in taken and fixtures._similarity(n, hit) >= ESPN_SAME_TEAM:  # noqa: SLF001
                claims.setdefault(hit, set()).add(key)
                break
    return {next(iter(who)): hit for hit, who in claims.items() if len(who) == 1}


def _link_espn_teams(espn_names: dict[str, str], events: list[dict], names: dict[str, str], mapping: dict[str, str],
                     fd_names: set[str], country: str, node_of_id: dict, group_of: dict, display: dict,
                     unmatched: list) -> None:
    """Clubs vus seulement chez ESPN (premiers tours) : 1) même club que chez TheSportsDB (il garde ses matchs de
    coupe) ; 2) club football-data pas déjà pris par un autre club ; 3) sinon nouveau club hors des divisions
    suivies. Un nom court (« Wigan » pour « Wigan Athletic ») ne sert que s'il ne désigne qu'un club (« Plymouth »
    vaut pour Plymouth Argyle et Plymouth Parkway)."""
    alt = {t: n for e in events for t, n in (e.get("espnNames") or {}).items()}
    tid_of: dict[str, str] = {}
    for tid, name in names.items():
        tid_of.setdefault(name, tid)
    # 1) même club que chez TheSportsDB : nom long, puis noms courts
    same = _unique_hits({t: [n] + [x for x in alt.get(t, []) if x != n] for t, n in espn_names.items()},
                        sorted(tid_of), set())
    # 1 bis) club de division suivie déjà vu chez TheSportsDB sous un nom voisin (« Colchester United » / « Colchester »)
    pros = sorted(n for n in tid_of if n in mapping)
    left1 = sorted({n for t, n in espn_names.items() if t not in same})
    near = match_names(left1, pros, min_score=MIN_NAME) if left1 and pros else {}
    same.update({t: near[n] for t, n in espn_names.items() if t not in same and n in near})
    # 2) club football-data : nom long (affectation optimale, ressemblance MIN_NAME), puis noms courts
    taken = set(mapping.values())
    free = sorted(set(fd_names) - taken)
    rest = {t: n for t, n in espn_names.items() if t not in same}
    by_long = match_names(sorted(set(rest.values())), free, min_score=MIN_NAME) if rest and free else {}
    fd_of = {t: by_long[n] for t, n in rest.items() if n in by_long}
    left = {t: [x for x in alt.get(t, []) if x != n] for t, n in rest.items() if t not in fd_of}
    fd_of.update(_unique_hits(left, free, set(fd_of.values())))
    for tid, name in espn_names.items():
        if tid in same:
            node_of_id[tid] = node_of_id[tid_of[same[tid]]]
        elif tid in fd_of:
            node_of_id[tid] = f"{country}|{fd_of[tid]}"
            display.setdefault(node_of_id[tid], name)
        else:
            node_of_id[tid] = f"t{tid}"
            group_of[f"t{tid}"] = f"hors:{country}"
            display[node_of_id[tid]] = name
            unmatched.append(name)


def national(cups: list[League], today: date, verbose: bool = True) -> Linked | None:
    """Modèle d'un pays pour ses coupes (Coupe de France et Trophée des champions, par exemple)."""
    if not cups:
        return None
    d = national_data(cups, today)
    model = fit_linked(d.games, d.group_of, today, first_half_share=d.first_half_share, include_ref_day=True,
                       extra_teams=set(d.node_of_id.values()))
    if verbose:
        n_cup = sum(g.kind == "cup" for g in d.games)
        print(f"  Coupes ({cups[0].country_fr}) : {n_cup} matchs de coupe + {len(d.games) - n_cup} matchs de "
              f"championnat, {len(model.teams)} équipes, {len(d.unmatched)} clubs hors des divisions suivies")
    return Linked(model, d.node_of_id, d.names, {"unmatched_teams": d.unmatched[:200],
                                                  "groups": _group_table(model)}, d.games)


# --- Coupes des autres continents ------------------------------------------------------------------------------

def _home_countries(events: list[dict]) -> dict[str, str]:
    """Pays de chaque club : pays du stade quand il reçoit, hors terrain neutre."""
    seen: dict[str, Counter] = {}
    for e in events:
        tid, c = e.get("idHomeTeam"), _country(e.get("strCountry"))
        if tid and c and not neutral_event(e):
            seen.setdefault(str(tid), Counter())[c] += 1
    return {t: cnt.most_common(1)[0][0] for t, cnt in seen.items()}


def continental_data(cups: list[League], today: date, events: list[dict] | None = None) -> LinkedData:
    zone = cups[0].country_en
    if events is None:
        events = [e for lg in cups for e in cup_events(lg, today)]
    names = _teams(events)
    country_of = _home_countries(events)
    games: list[Game] = []
    group_of: dict[str, str] = {}
    node_of_id: dict[str, str] = {}
    display: dict[str, str] = {}
    unmatched: list[str] = []
    for c, (kind, code) in CONTINENT_SOURCES.get(zone, {}).items():
        ids = sorted(t for t, cc in country_of.items() if cc == c)
        if kind == "tsdb":  # championnat suivi par TheSportsDB : mêmes numéros d'équipe que la coupe
            lg = BY_CODE[code]
            nxt = next_event(lg.tsdb_id)
            seasons = season_names(lg, today, 2, (nxt or {}).get("strSeason"))
            try:
                nr = int((nxt or {}).get("intRound"))
            except (TypeError, ValueError):
                nr = None
            ev = league_events(lg, seasons, seasons[0], nr)
            games += _games_from_events(ev, lambda t: f"t{t}" if t else None, "dom")
            for t, n in _teams(ev).items():
                group_of[f"t{t}"] = c
                display[f"t{t}"] = n
            for t in ids:
                node_of_id[t] = f"t{t}"
            continue
        rows = [m for m in load_extra(code) if m.played and (today - m.date).days <= N_SEASONS * 365]
        fd = sorted({m.home for m in rows} | {m.away for m in rows})
        for m in rows:
            games.append(Game(m.date, f"{c}|{m.home}", f"{c}|{m.away}", m.fthg, m.ftag, "dom", comp=code))
        for t in fd:
            group_of[f"{c}|{t}"] = c
        mapping = match_names(sorted({names[t] for t in ids}), fd, min_score=MIN_NAME)
        for t in ids:
            if mapping.get(names[t]):
                node_of_id[t] = f"{c}|{mapping[names[t]]}"
            else:
                unmatched.append(f"{c}: {names[t]}")
    for t, name in names.items():
        if t not in node_of_id:
            node_of_id[t] = f"t{t}"
            c = country_of.get(t, "?")
            group_of.setdefault(f"t{t}", c if c in CONTINENT_SOURCES.get(zone, {}) else f"pays:{c}")
        display[node_of_id[t]] = name
    games += _games_from_events(events, node_of_id.get, "cup")
    start = current_season_start(today)
    return LinkedData(games, group_of, node_of_id, display, sorted(unmatched), _first_half_share(start))


def continental(cups: list[League], today: date, verbose: bool = True) -> Linked | None:
    if not cups:
        return None
    d = continental_data(cups, today)
    model = fit_linked(d.games, d.group_of, today, first_half_share=d.first_half_share, include_ref_day=True,
                       extra_teams=set(d.node_of_id.values()))
    if verbose:
        n_cup = sum(g.kind == "cup" for g in d.games)
        print(f"  Coupes ({cups[0].country_fr}) : {n_cup} matchs de coupe + {len(d.games) - n_cup} matchs de "
              f"championnat, {len(model.teams)} équipes")
    return Linked(model, d.node_of_id, d.names, {"unmatched_teams": d.unmatched[:200],
                                                  "groups": _group_table(model)}, d.games)


def groups_of(category: str, leagues=LEAGUES) -> list[list[League]]:
    """Compétitions regroupées par modèle : un pays (coupes nationales) ou un continent (autres continents)."""
    out: dict[str, list[League]] = {}
    for lg in leagues:
        if lg.category == category:
            out.setdefault(lg.country_en, []).append(lg)
    return list(out.values())


def unknown_club(lg: League, groups: tuple[str, str]) -> bool:
    """Coupe nationale avec un club hors des divisions suivies (amateurs, 3e division…) : confiance « faible »,
    même avec des cotes (promesse faite au porteur du projet : jamais dans les paris du jour)."""
    return lg.category == "national" and any(g.startswith("hors:") for g in groups)


# Face à un club d'une division non suivie, le modèle seul était trop sûr du favori (2025/26 : 75,6 % annoncés,
# 67,7 % gagnés à 90 minutes). L'écart entre les deux équipes y est réduit à 70 % (part apprise sur 2024/25, testée
# sur 2025/26 jamais vue : 984 matchs de coupe, log-loss 0,9878 -> 0,9858). Entre clubs connus, rien ne change
# (73,1 % annoncés, 72,4 % gagnés). Un écart réduit pour TOUS les matchs de coupe, lui, n'était pas mieux.
SMALL_CLUB_K = 0.7


def small_club_rates(lam: float, mu: float, k: float = SMALL_CLUB_K) -> tuple[float, float]:
    """Buts attendus rapprochés l'un de l'autre (même total « moyen », écart multiplié par k)."""
    mid = (math.log(lam) + math.log(mu)) / 2
    return math.exp(mid + k * (math.log(lam) - mid)), math.exp(mid + k * (math.log(mu) - mid))


# Coupes des autres continents : écart entre équipes réduit, part apprise sur la saison d'avant et testée sur la
# saison jamais vue (4/12/2026, log-loss du modèle seul) : AFC 1,0267 -> 1,0125 ; CAF 0,9833 -> 0,9800 ; Coupe de la
# Confédération 1,0419 -> 1,0306 ; Sudamericana 1,0853 -> 1,0602 (sans cela, pas meilleure que le repère 1,0839).
# Libertadores : part apprise 1 (rien ne change).
CONTINENTAL_K = {"AFCCL": 0.8, "CAFCL": 0.8, "CAFCC": 0.9, "SUD": 0.7}


def spread_k(lg: League, groups: tuple[str, str]) -> float | None:
    """Part de l'écart entre les deux équipes gardée par le modèle seul (None : tel quel)."""
    if unknown_club(lg, groups):
        return SMALL_CLUB_K
    return CONTINENTAL_K.get(lg.code)


def confidence_cap(lg: League, conf: str, groups: tuple[str, str]) -> str:
    """Confiance d'un match de coupe sans cotes : « moyenne » au plus ; « faible » si un club n'est situé que par
    le niveau moyen de son groupe (coupes nationales) ou pour les coupes africaines."""
    if conf == "high":
        conf = "medium"
    if lg.code in ALWAYS_LOW or unknown_club(lg, groups):
        return "low"
    return conf


def warnings(lg: League, groups: tuple[str, str]) -> list[dict]:
    """Raisons à afficher en tête du « pourquoi » : club d'une division non suivie, coupe africaine."""
    out = []
    if lg.category == "national":
        out += [{"k": "lowdiv", "side": side, "d": 0.0} for side, g in zip(("h", "a"), groups)
                if g.startswith("hors:")]
    if lg.code in ALWAYS_LOW:
        out.append({"k": "fragile", "side": "both", "d": 0.0})
    return out
