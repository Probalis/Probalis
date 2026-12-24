"""Championnats suivis par ESPN seul (accès ouvert, sans clé ni abonnement), ajoutés le 24/12/2026.

TheSportsDB gratuit ne donne qu'une journée par demande, une demande toutes les 6,5 s : trop lent pour des centaines
de championnats. ESPN donne, en une demande, toute la saison d'une équipe dans son championnat (« schedule ») :
une vingtaine de demandes suffisent pour une saison entière, plus une par équipe pour les matchs à venir.

Les matchs sont rendus sous la forme de ceux de TheSportsDB (idEvent, strHomeTeam, intHomeScore, dateEvent…), pour
que le reste du calcul (modèle relié, matchs à venir, pages) n'ait rien à changer. Les numéros d'équipe et de match
portent le préfixe « e » : ils ne se mélangent jamais avec ceux de TheSportsDB.
Une compétition ESPN seule a tsdb_id = 0 dans leagues.py et son adresse ESPN dans espn.SLUGS.
"""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta, timezone

from . import espn
from .leagues import BY_CODE, League

TEAMS_FRESH_H = 24 * 7      # liste des équipes d'un championnat
CURRENT_FRESH_H = 12        # saison en cours : matchs joués redemandés toutes les 12 h
NEXT_FRESH_H = 6            # matchs à venir (heures, reports) : toutes les 6 h
_STATUS = {"STATUS_FULL_TIME": "FT", "STATUS_FINAL": "FT", "STATUS_FINAL_AET": "AET", "STATUS_FINAL_PEN": "PEN",
           "STATUS_POSTPONED": "Postponed", "STATUS_CANCELED": "Cancelled", "STATUS_ABANDONED": "Abandoned",
           "STATUS_SCHEDULED": "NS", "STATUS_FIRST_HALF": "1H", "STATUS_HALFTIME": "HT", "STATUS_SECOND_HALF": "2H",
           "STATUS_IN_PROGRESS": "LIVE"}


def is_espn(lg: League) -> bool:
    return not lg.tsdb_id and lg.code in espn.SLUGS


def season_year(lg: League, today: date) -> int:
    """Année de la saison en cours chez ESPN (année de début de la saison)."""
    if lg.calendar:
        return today.year
    return today.year if today.month >= 7 else today.year - 1


def season_name(lg: League, year: int) -> str:
    return str(year) if lg.calendar else f"{year}-{year + 1}"


def _goals(c: dict) -> int | None:
    s = c.get("score")
    if isinstance(s, dict):
        s = s.get("displayValue", s.get("value"))
    try:
        return int(float(s))
    except (TypeError, ValueError):
        return None


def ref_of(mid: str, code: str, kickoff: str) -> list | None:
    """N° ESPN d'un match d'un championnat suivi par ESPN seul (son id « e<n°> ») : [championnat ESPN, n°, jour]."""
    lg = BY_CODE.get(code)
    if not (lg and is_espn(lg) and re.fullmatch(r"e\d+", str(mid))):
        return None
    return [espn.SLUGS[lg.code], str(mid)[1:], espn.espn_day(espn._dt(kickoff)).strftime("%Y%m%d")]  # noqa: SLF001


def to_tsdb(ev: dict, lg: League, season: str) -> dict | None:
    """Un match ESPN au format TheSportsDB."""
    comp = (ev.get("competitions") or [{}])[0]
    sides = {c.get("homeAway"): c for c in comp.get("competitors") or []}
    if "home" not in sides or "away" not in sides or not ev.get("date"):
        return None
    st_type = ((comp.get("status") or ev.get("status") or {}).get("type") or {})
    status = _STATUS.get(st_type.get("name") or "", "FT" if st_type.get("completed") else "NS")
    ko = espn._dt(ev["date"])  # noqa: SLF001
    h, a = sides["home"].get("team") or {}, sides["away"].get("team") or {}
    done = status in ("FT", "AET", "PEN")
    return {
        "idEvent": f"e{ev.get('id')}", "idLeague": f"e{lg.code}", "strLeague": lg.name_en, "strSeason": season,
        "strHomeTeam": h.get("displayName") or "", "strAwayTeam": a.get("displayName") or "",
        "idHomeTeam": f"e{h.get('id')}" if h.get("id") else None, "idAwayTeam": f"e{a.get('id')}" if a.get("id") else None,
        "intHomeScore": _goals(sides["home"]) if done else None, "intAwayScore": _goals(sides["away"]) if done else None,
        "dateEvent": ko.date().isoformat(), "strTime": ko.strftime("%H:%M:%S"),
        "strTimestamp": ko.strftime("%Y-%m-%dT%H:%M:%S"), "strStatus": status, "intRound": None,
        "strVenue": ((comp.get("venue") or {}).get("fullName")), "strCountry": lg.country_en,
        "strHomeTeamBadge": espn._logo(h), "strAwayTeamBadge": espn._logo(a),  # noqa: SLF001
        "strLeagueBadge": None,
    }


def teams(slug: str) -> list[str]:
    def make():
        d = espn._fetch(espn.API.format(slug=slug, what="teams"))  # noqa: SLF001
        if not d:
            return None
        lgs = (d.get("sports") or [{}])[0].get("leagues") or [{}]
        return [str(t["team"]["id"]) for t in lgs[0].get("teams") or [] if (t.get("team") or {}).get("id")]
    return espn._cached(f"teams_{slug}.json", TEAMS_FRESH_H, make) or []  # noqa: SLF001


def _team_schedule(slug: str, tid: str, year: int | None, past: bool) -> list[dict]:
    q = f"?season={year}" if year else "?fixture=true"
    name = f"sched_{slug}_{tid}_{year or 'next'}.json"

    def make():
        d = espn._fetch(espn.API.format(slug=slug, what=f"teams/{tid}/schedule") + q)  # noqa: SLF001
        return None if d is None else d.get("events") or []
    age = None if past else (CURRENT_FRESH_H if year else NEXT_FRESH_H)
    return espn._cached(name, age, make) or []  # noqa: SLF001


def season_events(lg: League, year: int, today: date) -> list[dict]:
    """Tous les matchs d'une saison (joués et, pour la saison en cours, à venir), sans doublon."""
    slug = espn.SLUGS[lg.code]
    past = year < season_year(lg, today)
    season = season_name(lg, year)
    seen, out = set(), []
    for tid in teams(slug):
        raw = _team_schedule(slug, tid, year, past)
        if not past:
            raw = raw + _team_schedule(slug, tid, None, False)
        for ev in raw:
            e = to_tsdb(ev, lg, season)
            if e and e["idEvent"] not in seen:
                seen.add(e["idEvent"])
                out.append(e)
    out.sort(key=lambda e: e["strTimestamp"])
    return out


def upcoming_events(lg: League, today: date, horizon_end: date) -> list[dict]:
    """Matchs récents et à venir (de 9 jours avant aujourd'hui jusqu'à horizon_end), comme league_rounds."""
    year = season_year(lg, today)
    ev = season_events(lg, year, today)
    lo = (today - timedelta(days=9)).isoformat()
    return [e for e in ev if lo <= e["dateEvent"] <= horizon_end.isoformat()]


def league_logo(lg: League) -> str | None:
    def make():
        d = espn._fetch(espn.API.format(slug=espn.SLUGS[lg.code], what="scoreboard"))  # noqa: SLF001
        if not d:
            return None
        logos = ((d.get("leagues") or [{}])[0].get("logos") or [])
        return {"logo": next((x.get("href") for x in logos if x.get("href")), None)}
    return (espn._cached(f"logo_{lg.code}.json", 24 * 30, make) or {}).get("logo")  # noqa: SLF001


def now_utc() -> datetime:
    return datetime.now(timezone.utc)
