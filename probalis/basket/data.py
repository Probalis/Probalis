"""Matchs de basket : calendrier, scores (par quart-temps) et cotes, gardés dans data/cache/basket/.

- NBA et NCAA : tableau des matchs d'ESPN, un jour à la fois (ESPN refuse les périodes de plusieurs jours) ;
  cotes d'avant-match d'ESPN (DraftKings ou ESPN BET), un match à la fois.
- EuroLeague et EuroCup : liste officielle des matchs d'une saison, en une seule demande.
Réponses demandées compressées (une journée de NCAA : 167 Ko au lieu de 2 Mo).
Les jours et saisons terminés ne sont jamais redemandés.
"""
from __future__ import annotations

import gzip
import json
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta, timezone

from ..football.data import CACHE
from .leagues import BY_CODE, League, season_days

DIR = CACHE / "basket"
USER_AGENT = "Probalis/0.1"          # ESPN refuse les noms « Mozilla … Bot », pas celui-ci
ESPN_DAY = "https://site.api.espn.com/apis/site/v2/sports/basketball/{slug}/scoreboard?dates={day}{query}"
ESPN_ODDS = "https://sports.core.api.espn.com/v2/sports/basketball/leagues/{slug}/events/{id}/competitions/{id}/odds"
EL_GAMES = "https://api-live.euroleague.net/v2/competitions/{comp}/seasons/{comp}{season}/games"
_MIN_INTERVAL = 0.25                 # au moins 0,25 s entre deux demandes, même avec plusieurs en cours
_TIMEOUT = 25
_last = [0.0]
_lock = threading.Lock()
errors: dict[str, int] = {}


@dataclass
class Game:
    league: str
    id: str
    kickoff: str                      # heure UTC, format ISO
    season: int                       # année de début de la saison
    phase: str                        # « RS » saison régulière, « PO » phase finale, « PI » barrages…
    home: str
    away: str
    home_logo: str | None = None
    away_logo: str | None = None
    neutral: bool = False
    played: bool = False
    hs: int | None = None             # score final, prolongations comprises
    as_: int | None = None
    hq: list[int] = field(default_factory=list)   # points par quart-temps (puis prolongations)
    aq: list[int] = field(default_factory=list)
    odds: dict | None = None          # {"spread", "spread_h", "spread_a", "total", "over", "under", "ml_h", "ml_a", "book"}

    @property
    def date(self) -> date:
        return self.dt.date()

    @property
    def dt(self) -> datetime:
        return datetime.fromisoformat(self.kickoff.replace("Z", "+00:00"))

    @property
    def periods(self) -> int:
        """Périodes du temps réglementaire : 4 quart-temps, ou 2 mi-temps (NCAA)."""
        lg = BY_CODE.get(self.league)
        return lg.periods if lg else 4

    @property
    def reg(self) -> tuple[int, int] | None:
        """Score à la fin du temps réglementaire, sans les prolongations."""
        n = self.periods
        if len(self.hq) >= n and len(self.aq) >= n:
            return sum(self.hq[:n]), sum(self.aq[:n])
        return None

    @property
    def ot(self) -> int:
        return max(len(self.hq) - self.periods, 0)

    @property
    def half(self) -> tuple[int, int] | None:
        """Score de la 1re mi-temps (2 quart-temps, ou la 1re des deux mi-temps en NCAA)."""
        k = self.periods // 2
        if len(self.hq) >= k and len(self.aq) >= k:
            return sum(self.hq[:k]), sum(self.aq[:k])
        return None


def _get(url: str) -> dict | None:
    """Réponse JSON, ou None (panne, adresse inconnue). Demandes espacées, un seul nouvel essai."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json",
                                               "Accept-Encoding": "gzip"})
    for attempt in range(2):
        with _lock:
            wait = _MIN_INTERVAL - (time.time() - _last[0])
            if wait > 0:
                time.sleep(wait)
            _last[0] = time.time()
        try:
            with urllib.request.urlopen(req, timeout=_TIMEOUT) as r:
                body = r.read()
                if r.headers.get("Content-Encoding") == "gzip" or body[:2] == b"\x1f\x8b":
                    body = gzip.decompress(body)
                return json.loads(body.decode("utf-8"))
        except urllib.error.HTTPError as e:
            errors[f"HTTP {e.code}"] = errors.get(f"HTTP {e.code}", 0) + 1
            if e.code in (400, 404):
                return None
        except Exception as e:  # coupure, délai dépassé, réponse illisible
            errors[type(e).__name__] = errors.get(type(e).__name__, 0) + 1
        if attempt == 0:
            time.sleep(5)
    return None


def _read(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _write(path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def _game(d: dict) -> Game:
    return Game(**d)


def _int(v) -> int | None:
    try:
        return int(round(float(v)))
    except (TypeError, ValueError):
        return None


# --- NBA et NCAA (ESPN) -------------------------------------------------------------------------------------

def _espn_games(lg: League, raw: dict) -> list[Game]:
    out = []
    for e in raw.get("events") or []:
        stype = (e.get("season") or {}).get("type")
        if stype not in (2, 3, 5):          # 1 : présaison ; 4 : match des étoiles
            continue
        c = (e.get("competitions") or [{}])[0]
        teams = {t.get("homeAway"): t for t in c.get("competitors") or []}
        h, a = teams.get("home"), teams.get("away")
        if not h or not a:
            continue
        if lg.d1_only and not all((t.get("team") or {}).get("conferenceId") for t in (h, a)):
            continue  # NCAA : adversaire hors 1re division (aucune conférence), trop peu de matchs pour l'estimer
        st = ((e.get("status") or {}).get("type") or {})
        done = bool(st.get("completed")) and st.get("name") in ("STATUS_FINAL", "STATUS_FINAL_OT")
        hq = [_int(x.get("value")) for x in h.get("linescores") or []]
        aq = [_int(x.get("value")) for x in a.get("linescores") or []]
        if None in hq or None in aq:
            hq, aq = [], []
        team = lambda t: t.get("team") or {}  # noqa: E731
        out.append(Game(
            league=lg.code, id=str(e.get("id")), kickoff=e.get("date"),
            season=int((e.get("season") or {}).get("year", 0)) - 1,
            phase={2: "RS", 3: "PO", 5: "PI"}[stype],
            home=team(h).get("displayName") or "?", away=team(a).get("displayName") or "?",
            home_logo=team(h).get("logo"), away_logo=team(a).get("logo"),
            neutral=bool(c.get("neutralSite")), played=done,
            hs=_int(h.get("score")) if done else None, as_=_int(a.get("score")) if done else None,
            hq=hq if done else [], aq=aq if done else []))
    return out


def espn_day(lg: League, day: date, today: date | None = None) -> list[Game]:
    """Matchs d'un jour (date des États-Unis chez ESPN). Jour fini depuis plus de 2 jours : gardé pour toujours ;
    sinon redemandé au plus toutes les heures."""
    today = today or datetime.now(timezone.utc).date()
    path = DIR / lg.code / "days" / f"{day:%Y%m%d}.json"
    cached = _read(path)
    old = (today - day).days > 2
    if cached is not None and (old or time.time() - path.stat().st_mtime < 3600):
        return [_game(g) for g in cached]
    raw = _get(ESPN_DAY.format(slug=lg.ref, day=f"{day:%Y%m%d}", query=lg.espn_query))
    if raw is None:
        return [_game(g) for g in cached or []]
    games = _espn_games(lg, raw)
    _write(path, [asdict(g) for g in games])
    return games


def _decimal(american) -> float | None:
    a = _int(american) if american not in (None, "") else None
    if not a or a == 0 or abs(a) < 100:
        return None
    return round(1 + (a / 100 if a > 0 else 100 / -a), 4)


def _espn_odds(raw: dict) -> dict | None:
    """Cotes d'avant-match : premier bookmaker qui n'est pas « en direct » ; valeurs de clôture si elles existent."""
    for it in raw.get("items") or []:
        name = ((it.get("provider") or {}).get("name") or "")
        if "live" in name.lower():
            continue
        h, a = it.get("homeTeamOdds") or {}, it.get("awayTeamOdds") or {}
        o = {"book": name, "spread": it.get("spread"), "total": it.get("overUnder"),
             "spread_h": _decimal(h.get("spreadOdds")), "spread_a": _decimal(a.get("spreadOdds")),
             "over": _decimal(it.get("overOdds")), "under": _decimal(it.get("underOdds")),
             "ml_h": _decimal(h.get("moneyLine")), "ml_a": _decimal(a.get("moneyLine"))}
        if o["spread"] is None and o["total"] is None and o["ml_h"] is None:
            continue
        return o
    return None


def espn_odds(lg: League, g: Game, final: bool) -> dict | None:
    """Cotes d'un match (ESPN). Match joué (final) : gardées pour toujours ; sinon redemandées au plus toutes les 2 h."""
    path = DIR / lg.code / "odds" / f"{g.id}.json"
    cached = _read(path)
    if cached is not None and (final or time.time() - path.stat().st_mtime < 7200):
        return cached.get("odds")
    raw = _get(ESPN_ODDS.format(slug=lg.ref, id=g.id))
    if raw is None:
        return (cached or {}).get("odds")
    odds = _espn_odds(raw)
    _write(path, {"odds": odds})
    return odds


# --- EuroLeague et EuroCup (site officiel) ------------------------------------------------------------------

def _el_games(lg: League, season: int, raw: dict) -> list[Game]:
    out = []
    for g in raw.get("data") or []:
        loc, road = g.get("local") or {}, g.get("road") or {}

        def parts(side):
            p = side.get("partials") or {}
            q = [p.get(f"partials{i}") for i in range(1, 5)]
            extra = p.get("extraPeriods") or {}
            q += [extra[k] for k in sorted(extra, key=lambda k: int(k))]
            return [_int(x) for x in q]

        hq, aq = parts(loc), parts(road)
        done = bool(g.get("played"))
        if not done or None in hq or None in aq:
            hq, aq = [], []
        phase = ((g.get("phaseType") or {}).get("code")) or "RS"
        club = lambda s: s.get("club") or {}  # noqa: E731
        out.append(Game(
            league=lg.code, id=str(g.get("identifier") or g.get("id")), kickoff=g.get("utcDate"), season=season,
            phase=phase, home=club(loc).get("name") or "?", away=club(road).get("name") or "?",
            home_logo=(club(loc).get("images") or {}).get("crest"),
            away_logo=(club(road).get("images") or {}).get("crest"),
            neutral=bool(g.get("isNeutralVenue")) or phase == "FF", played=done,
            hs=_int(loc.get("score")) if done else None, as_=_int(road.get("score")) if done else None,
            hq=hq, aq=aq))
    return out


def el_season(lg: League, season: int, today: date | None = None) -> list[Game]:
    """Tous les matchs d'une saison d'EuroLeague. Saison finie : gardée pour toujours ; en cours : redemandée au plus
    toutes les heures."""
    today = today or datetime.now(timezone.utc).date()
    path = DIR / lg.code / f"{season}.json"
    cached = _read(path)
    finished = today > season_days(season)[1]
    if cached is not None and (finished or time.time() - path.stat().st_mtime < 3600):
        return [_game(g) for g in cached]
    raw = _get(EL_GAMES.format(comp=lg.ref, season=season))
    if raw is None:
        return [_game(g) for g in cached or []]
    games = _el_games(lg, season, raw)
    _write(path, [asdict(g) for g in games])
    return games


# --- Ensemble ------------------------------------------------------------------------------------------------

def season_games(lg: League, season: int, today: date | None = None, verbose: bool = False) -> list[Game]:
    """Matchs d'une saison (joués et à venir), triés par heure."""
    today = today or datetime.now(timezone.utc).date()
    if lg.source == "euroleague":
        games = el_season(lg, season, today)
    else:
        first, last = season_days(season)
        last = min(last, today + timedelta(days=8))
        games, d, n = [], first, 0
        while d <= last:
            games += espn_day(lg, d, today)
            d += timedelta(days=1)
            n += 1
            if verbose and n % 30 == 0:
                print(f"  {lg.code} {season} : {d:%d/%m/%Y}, {len(games)} matchs")
    seen, out = set(), []
    for g in sorted(games, key=lambda g: g.kickoff):
        if g.id not in seen:
            seen.add(g.id)
            out.append(g)
    return out


def prefetch(lg: League, seasons: list[int], today: date | None = None, workers: int = 4) -> None:
    """Remplit le cache des jours ESPN de plusieurs saisons, quelques demandes à la fois (premier remplissage)."""
    if lg.source != "espn":
        return
    today = today or datetime.now(timezone.utc).date()
    days = []
    for s in seasons:
        d, last = season_days(s)
        last = min(last, today + timedelta(days=8))
        while d <= last:
            if not (DIR / lg.code / "days" / f"{d:%Y%m%d}.json").exists():
                days.append(d)
            d += timedelta(days=1)
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(lambda d: espn_day(lg, d, today), days))


def prefetch_odds(lg: League, games: list[Game], workers: int = 4) -> None:
    """Remplit le cache des cotes ESPN de matchs joués (test de fiabilité)."""
    todo = [g for g in games if not (DIR / lg.code / "odds" / f"{g.id}.json").exists()]
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(lambda g: espn_odds(lg, g, final=True), todo))


def history(lg: League, seasons: list[int], today: date | None = None, verbose: bool = False) -> list[Game]:
    out: list[Game] = []
    for s in seasons:
        out += season_games(lg, s, today, verbose)
    return out
