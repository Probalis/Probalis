"""Matchs à venir complétés et corrigés avec ESPN (5/12/2026).

Vérification demandée par le porteur du projet : TheSportsDB (gratuit) oublie des matchs et garde parfois de vieilles
dates. Constaté le 5/12/2026 en comparant les 53 compétitions à ESPN : League Two (Tranmere – Salford annoncé au
1er décembre, joué le 5), Serie B (6 matchs mis le mardi à 14 h, joués mardi 18 h 30 et mercredi soir), Arabie
saoudite (match reporté d'une vieille journée), MLS (phases finales), coupes africaines (matchs de poule absents).

Pour chaque compétition suivie chez ESPN, sur les jours à venir :
1. même affiche (mêmes clubs, à PAIR_DAYS jours près) : la date et l'heure d'ESPN remplacent les nôtres (sauf
   heure pas encore fixée chez ESPN) ; un match qu'ESPN donne reporté ou annulé n'est plus proposé. Un club nommé
   autrement chez ESPN (« Iraklis » pour « Iraklis 1908 ») est reconnu par son adversaire (même affiche, à
   ONE_SIDE_DAYS jours près, noms encore un peu proches), et son nom ESPN sert ensuite pour ses autres matchs ;
2. match annoncé par ESPN et absent chez nous : ajouté, avec les clubs de TheSportsDB quand on les reconnaît (le match
   est alors analysé comme les autres) ; sinon, en championnat seulement, avec les noms d'ESPN (reliés ensuite aux noms
   football-data comme ceux de TheSportsDB : phases finales de la MLS, que TheSportsDB range en journée 0). Numéro « espn-… » : réglé avec le score à 90 minutes d'ESPN. Jamais
   de doublon : pas d'ajout si un des deux clubs a déjà un match à moins de TWICE_HOURS heures, ni, pour un club pas
   reconnu, si un de nos matchs inconnus d'ESPN tombe à moins de TWICE_HOURS heures (peut-être le même, autrement nommé).
Les coupes nationales ont déjà leurs matchs ESPN (coupes.espn_missing) : ils sont reconnus et jamais ajoutés deux fois.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from . import espn, fixtures

DAYS_AHEAD = 8               # jours à venir regardés (comme pipeline.HORIZON_DAYS)
PAIR_DAYS = 10               # même affiche à 10 jours près : c'est le même match, déplacé
ONE_SIDE_DAYS = 3            # un seul club reconnu (l'autre nommé autrement chez ESPN) : à 3 jours près seulement
TWICE_HOURS = 36             # un club ne joue pas deux fois en 36 heures : sinon c'est un doublon, pas un match en plus
NEAR = 0.5                   # ressemblance qui suffit quand l'adversaire est sûr (« Alavés » / « Deportivo Alavés »),
                             # et pour soupçonner un doublon
WOMEN = {"women", "woman", "ladies", "wfc", "lfc", "w", "fem", "femenino", "femenina", "feminin", "feminine",
         "femminile", "frauen"}  # mots que TheSportsDB ajoute aux clubs féminins et qu'ESPN n'écrit pas
MOVED_MINUTES = 10           # écart au-delà duquel l'heure d'ESPN remplace la nôtre
SAME_TEAM = 0.85             # ressemblance minimale pour reconnaître un club de TheSportsDB sous son nom ESPN
OFF = ("STATUS_POSTPONED", "STATUS_CANCELED", "STATUS_ABANDONED", "STATUS_SUSPENDED")
PREFIX = "espn-"             # numéro d'un match pris chez ESPN (même règle que coupes.ESPN_PREFIX)
TEAM_PREFIX = "espn:"        # numéro d'un club vu seulement chez ESPN
NAMES_LATER = ("domestic", "extra")  # catégories où un club non reconnu peut garder son nom ESPN


def _played(e: dict) -> bool:
    return fixtures.score(e) is not None or (e.get("strStatus") or "").strip().lower() in fixtures._PLAYED  # noqa: SLF001


def _teams(events: list[dict]) -> dict[str, dict]:
    """Clubs TheSportsDB vus dans les matchs : {nom: {"id", "badge"}}."""
    out: dict[str, dict] = {}
    for e in events:
        for side in ("Home", "Away"):
            name, tid = e.get(f"str{side}Team"), e.get(f"id{side}Team")
            if not name or (tid and str(tid).startswith(TEAM_PREFIX)):
                continue
            t = out.setdefault(name, {"id": tid, "badge": None})
            t["id"] = t["id"] or tid
            t["badge"] = t["badge"] or e.get(f"str{side}TeamBadge")
    return out


def _bare(name: str) -> str:
    """Nom sans les mots « Women », « WFC »… (« Everton FC Women » -> « everton »)."""
    return " ".join(w for w in fixtures.normalize(name).split() if w not in WOMEN)


def _sim(a: str, b: str) -> float:
    return max(fixtures._similarity(a, b), fixtures._similarity(_bare(a), _bare(b)))  # noqa: SLF001


def resolve(names: list[str], teams: dict[str, dict]) -> str | None:
    """Nom TheSportsDB du club qu'ESPN appelle names (plusieurs formes), seulement s'il est sûr et sans rival."""
    scores = []
    for t in teams:
        s = max((_sim(n, t) for n in names if n), default=0.0)
        if s >= SAME_TEAM:
            scores.append((s, t))
    if not scores:
        return None
    scores.sort(reverse=True)
    if len(scores) > 1 and scores[1][0] >= scores[0][0] - 0.05:
        return None  # deux clubs possibles : on ne choisit pas
    return scores[0][1]


def _espn_events(slug: str, today: date) -> dict[str, dict]:
    """Matchs ESPN de la veille à J+DAYS_AHEAD+1 : un jour de plus que l'horizon, pour qu'un de nos matchs que ESPN
    met le lendemain sorte de l'horizon au lieu de rester au mauvais jour."""
    out: dict[str, dict] = {}
    for k in range(-1, DAYS_AHEAD + 2):
        for ev in espn.scoreboard(slug, today + timedelta(days=k)):
            if ev.get("ko") and ev.get("h") and ev.get("a"):
                out.setdefault(ev["id"], ev)
    return out


def _stamp(e: dict, ko: datetime) -> dict:
    return {**e, "strTimestamp": ko.strftime("%Y-%m-%dT%H:%M:%S"), "dateEvent": ko.strftime("%Y-%m-%d"),
            "strTime": ko.strftime("%H:%M:%S")}


def complete(lg, events: list[dict], today: date, now: datetime | None = None) -> tuple[list[dict], dict]:
    """(matchs corrigés et complétés, résumé {"moved": [...], "off": [...], "added": [...], "skipped": [...]})."""
    info: dict[str, list] = {"moved": [], "off": [], "added": [], "skipped": []}
    slug = espn.SLUGS.get(lg.code)
    if not slug:
        return events, info
    theirs = _espn_events(slug, today)
    if not theirs:
        return events, info
    now = now or datetime.now(timezone.utc)
    teams = _teams(events)
    alias: dict[str, str] = {}   # nom ESPN (simplifié) -> nom TheSportsDB, appris d'une affiche reconnue par un seul club

    def res(espn_names: list[str]) -> str | None:
        hit = next((alias[k] for k in map(fixtures.normalize, espn_names) if k in alias), None)
        return hit or resolve(espn_names, teams)

    def ko_of(i: str) -> datetime:
        return espn._dt(theirs[i]["ko"])  # noqa: SLF001

    names = {i: (res(ev["h"]), res(ev["a"])) for i, ev in theirs.items()}
    used = {str(e["idEvent"])[len(PREFIX):] for e in events if str(e.get("idEvent") or "").startswith(PREFIX)}
    used |= {str(e["espn"][1]) for e in events if isinstance(e.get("espn"), list) and len(e["espn"]) > 1}

    # 1) Même affiche : date et heure d'ESPN, ou match reporté
    todo = {k: ko for k, e in enumerate(events)
            if (ko := fixtures._kickoff(e)) is not None and not _played(e)  # noqa: SLF001
            and not str(e.get("idEvent") or "").startswith(PREFIX)}
    pairs: dict[int, str] = {}
    # les deux clubs reconnus ; puis un seul, l'autre inconnu d'ESPN sous ce nom ; puis les deux, avec les noms appris
    for one_side in (False, True, False):
        known = {t for pair in names.values() for t in pair if t}
        for k, ko in todo.items():
            if k in pairs:
                continue
            h, a = events[k].get("strHomeTeam"), events[k].get("strAwayTeam")
            if one_side:
                cands = [i for i, (rh, ra) in names.items() if i not in used
                         and abs(ko_of(i) - ko) <= timedelta(days=ONE_SIDE_DAYS)
                         and ((rh == h and ra is None and a not in known and _near(theirs[i]["a"], a))
                              or (ra == a and rh is None and h not in known and _near(theirs[i]["h"], h)))]
            else:
                cands = [i for i, (rh, ra) in names.items() if i not in used and rh == h and ra == a
                         and abs(ko_of(i) - ko) <= timedelta(days=PAIR_DAYS)]
            if not cands:
                continue
            i = min(cands, key=lambda x: abs(ko_of(x) - ko))
            used.add(i)
            pairs[k] = i
            if one_side:  # le nom ESPN de l'autre club désigne désormais ce club de TheSportsDB
                other, tsdb = (theirs[i]["a"], a) if names[i][0] == h else (theirs[i]["h"], h)
                alias.update({fixtures.normalize(n): tsdb for n in other if n})
        if one_side and alias:
            names = {i: (res(ev["h"]), res(ev["a"])) for i, ev in theirs.items()}
    out = []
    for k, e in enumerate(events):
        if k in pairs:
            ko, i = todo[k], pairs[k]
            ev, new = theirs[i], ko_of(i)
            h, a = e.get("strHomeTeam"), e.get("strAwayTeam")
            if (ev.get("sn") or "") in OFF:
                if abs(new - ko) <= timedelta(days=1):
                    e = {**e, "strStatus": "Postponed"}
                    info["off"].append(f"{h} - {a}")
            elif ev.get("st") == "pre" and not ev.get("tbd") and abs(new - ko) > timedelta(minutes=MOVED_MINUTES):
                e = _stamp(e, new)
                info["moved"].append(f"{h} - {a} : {ko:%d/%m %H:%M} -> {new:%d/%m %H:%M} UTC")
        out.append(e)

    # 2) Matchs annoncés par ESPN et absents chez nous
    end = datetime.combine(today, datetime.min.time(), timezone.utc) + timedelta(days=DAYS_AHEAD + 1)
    left = [ev for i, ev in theirs.items() if i not in used and ev.get("st") == "pre"
            and (ev.get("sn") or "") not in OFF and now - timedelta(hours=1) <= ko_of(i) < end]
    pending = [(e, k) for e in out if (k := fixtures._kickoff(e)) and not _played(e)  # noqa: SLF001
               and (e.get("strStatus") or "") != "Postponed"]
    orphans: list[tuple[dict, datetime]] = []
    if left:  # déjà là sous d'autres noms, à la même heure (« Köln » / « FC Cologne ») : espn.link les reconnaît
        start = now - timedelta(days=1)
        items = [{"key": str(e["idEvent"]), "league": lg.code, "kickoff": k.isoformat(), "home": e.get("strHomeTeam") or "",
                  "away": e.get("strAwayTeam") or ""} for e, k in pending if e.get("idEvent") and start <= k < end]
        refs = espn.link(items, now) if items else {}
        covered = {ref[1] for ref in refs.values()}
        left = [ev for ev in left if ev["id"] not in covered]
        # Nos matchs qu'ESPN ne donne pas, dont un club au moins n'est reconnu dans aucun match ESPN : peut-être le même
        # match sous d'autres noms et à une autre heure. Un match ESPN aux clubs pas tous reconnus, à moins de
        # TWICE_HOURS heures de l'un d'eux, n'est donc pas ajouté.
        paired = {str(events[k].get("idEvent")) for k in pairs}
        known = {t for pair in names.values() for t in pair if t}
        orphans = [(e, k) for e, k in pending if str(e.get("idEvent")) not in refs and str(e.get("idEvent")) not in paired
                   and not {e.get("strHomeTeam"), e.get("strAwayTeam")} <= known]
    season = next((e.get("strSeason") for e in events if e.get("strSeason")), None)
    country = getattr(lg, "country_en", None)
    for ev in sorted(left, key=lambda x: x["ko"]):
        rh, ra = names[ev["id"]]
        ko = ko_of(ev["id"])
        label = f"{ev['h'][0]} - {ev['a'][0]}"
        if ev.get("tbd"):
            continue  # heure pas encore fixée chez ESPN : ajouté quand elle le sera
        if not (rh and ra) and lg.category not in NAMES_LATER:
            info["skipped"].append(label)
            continue
        if _busy(pending, ko, rh or ev["h"], ra or ev["a"]) or not (rh and ra) and any(
                abs(k - ko) < timedelta(hours=TWICE_HOURS) for _, k in orphans):
            info["skipped"].append(f"{label} (doublon possible)")
            continue
        side = {}
        for key, tsdb, esp, logo in (("Home", rh, ev["h"], ev.get("hl")), ("Away", ra, ev["a"], ev.get("al"))):
            if tsdb:
                side[key] = (teams[tsdb]["id"], tsdb, teams[tsdb]["badge"] or logo)
            else:
                name = max(esp, key=len)
                side[key] = (f"{TEAM_PREFIX}{fixtures.normalize(name).replace(' ', '-')}", name,
                             logo or fixtures.search_badge(esp, country))
        new = _stamp({
            "idEvent": f"{PREFIX}{ev['id']}", "idLeague": str(lg.tsdb_id), "strSport": "Soccer",
            "strStatus": "Not Started", "intHomeScore": None, "intAwayScore": None, "intRound": None,
            "strSeason": season, "idHomeTeam": side["Home"][0], "strHomeTeam": side["Home"][1],
            "idAwayTeam": side["Away"][0], "strAwayTeam": side["Away"][1], "strVenue": None, "strCountry": None,
            "strHomeTeamBadge": side["Home"][2], "strAwayTeamBadge": side["Away"][2],
            "espn": [slug, ev["id"], espn.espn_day(ko).strftime("%Y%m%d")]}, ko)
        out.append(new)
        pending.append((new, ko))
        info["added"].append(f"{side['Home'][1]} - {side['Away'][1]}")
    return out, info


def _near(espn_names: list[str], name: str) -> bool:
    """Noms assez proches pour désigner le même club, quand son adversaire est déjà sûr (« Iraklis » / « Iraklis 1908 »)."""
    return max((_sim(n, name or "") for n in espn_names if n), default=0.0) >= NEAR


def _busy(pending: list[tuple[dict, datetime]], ko: datetime, home, away) -> bool:
    """Un des deux clubs a-t-il déjà un match à moins de TWICE_HOURS heures ? home, away : nom TheSportsDB reconnu,
    ou liste des noms ESPN (comparés de plus loin, NEAR)."""
    def same(team, name: str) -> bool:
        if isinstance(team, str):
            return team == name
        return _near(team, name)
    for e, k in pending:
        if abs(k - ko) < timedelta(hours=TWICE_HOURS):
            teams_e = (e.get("strHomeTeam") or "", e.get("strAwayTeam") or "")
            if any(same(t, n) for t in (home, away) for n in teams_e):
                return True
    return False


def summary(info: dict) -> dict:
    """Nombres à garder dans le rapport du calcul (et à montrer dans Probalis Office)."""
    return {k: v for k, v in info.items() if v}
