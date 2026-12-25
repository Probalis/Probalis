"""Cotes de BSD (Bzzoiro Sports Data), relais gratuit quand football-data.co.uk et The Odds API n'ont pas le match.

- Offre gratuite (lue le 24/12/2026) : 7 500 demandes par jour, « cote consensus » (moyenne des bookmakers que BSD
  suit) pour 1X2, plus/moins de buts et les deux équipes marquent ; pas de nom de bookmaker. Licence (version 4.0
  du 1/10/2026) : affichage dans notre appli et calculs dérivés permis ; revente des données brutes interdite.
- Clé : variable PROBALIS_BSD_TOKEN (secret GitHub ; sur le PC, fichier cotes.env du dossier des secrets).
  Sans clé, rien n'est demandé : le relais passe à la source suivante (ou au modèle seul).
- Économie : une liste des matchs à venir (quelques pages, gardée 6 h), puis une demande par match retenu, seulement
  dans les 3 jours avant le coup d'envoi, au plus toutes les 6 h ; plafond quotidien DAILY_CAP bien sous la limite.
- La clé n'est jamais écrite dans un message ni dans le cache.
- Direct complet (25/12/2026) : pour les championnats de LIVE_LEAGUES (absents d'ESPN), live_refs() relie nos matchs
  aux matchs BSD ; le relais du direct (probalis/site/live.mjs) lit ensuite score, minute, buts, cartons,
  remplacements, statistiques et compositions chez BSD, avec la même clé enregistrée dans Cloudflare Pages.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

from .data import CACHE, USER_AGENT
from .fixtures import Fixture, match_names

KEY_ENV = "PROBALIS_BSD_TOKEN"
BASE = "https://sports.bzzoiro.com/api/v2"
AHEAD_H = 72            # cotes demandées seulement pour un match dans les 3 jours
LIST_FRESH_H = 6        # liste des matchs à venir redemandée au plus toutes les 6 h
ODDS_FRESH_H = 6        # cotes d'un match redemandées au plus toutes les 6 h
KEEP_H = 30             # cotes gardées au plus 30 h sans nouvel appel
DAILY_CAP = 2500        # demandes par jour du calcul (offre gratuite : 7 500) ; le reste pour le direct (live.mjs)
MAX_PAGES = 40          # 200 matchs par page : 8 000 matchs au plus dans la liste
MATCH_WINDOW_H = 6      # écart d'horaire toléré entre BSD et TheSportsDB
DIR = CACHE / "bsd"
STATE = DIR / "quota.json"
EVENTS = DIR / "events.json"
ODDS = DIR / "odds.json"


class Stop(Exception):
    """Clé refusée, quota du jour épuisé ou BSD injoignable : on n'insiste pas pendant ce lancement."""


def _key() -> str:
    return (os.environ.get(KEY_ENV) or "").strip()


def _read(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _write(path, data) -> None:
    DIR.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def _get(path: str, params: dict, key: str) -> dict:
    url = f"{BASE}{path}" + ("?" + urllib.parse.urlencode(params) if params else "")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Authorization": f"Token {key}",
                                               "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


class Client:
    """Demandes à BSD avec compteur du jour ; s'arrête net à la première erreur grave (clé, quota)."""

    def __init__(self, now: datetime, getter=_get, verbose: bool = True):
        self.now, self.getter, self.verbose = now, getter, verbose
        self.key = _key()
        day = now.strftime("%Y-%m-%d")
        s = _read(STATE, {})
        self.state = s if s.get("day") == day else {"day": day, "used": 0, "stopped": False}
        self.stopped = not self.key or self.state.get("stopped", False)

    def get(self, path: str, params: dict | None = None) -> dict:
        if self.stopped or self.state["used"] >= DAILY_CAP:
            raise Stop("arrêt")
        self.state["used"] += 1
        try:
            return self.getter(path, params or {}, self.key)
        except urllib.error.HTTPError as e:
            if e.code in (401, 402, 403, 429):   # clé refusée, offre insuffisante, quota du jour épuisé
                self.state["stopped"] = True
            if self.verbose:
                try:
                    detail = e.read().decode("utf-8", "replace")[:200].replace("\n", " ")
                except Exception:  # noqa: BLE001
                    detail = ""
                print(f"  Cotes BSD : demande {path} refusée (erreur {e.code}) {detail}")
            self.stopped = True
            raise Stop(str(e.code)) from e
        except (urllib.error.URLError, TimeoutError, ValueError) as e:
            self.stopped = True
            if self.verbose:
                print(f"  Cotes BSD : injoignable ({type(e).__name__})")
            raise Stop(type(e).__name__) from e
        finally:
            _write(STATE, self.state)


def _hours(a: datetime, b: datetime) -> float:
    return (a - b).total_seconds() / 3600


def _ts(s: str | None) -> datetime | None:
    try:
        d = datetime.fromisoformat((s or "").replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def upcoming(client: Client) -> list[dict]:
    """Matchs BSD des 4 prochains jours : [{id, home, away, ko}], depuis le cache ou une nouvelle liste."""
    now = client.now
    cached = _read(EVENTS, {})
    at = _ts(cached.get("at"))
    if at and _hours(now, at) < LIST_FRESH_H:
        return cached.get("events") or []
    out, params = [], {"date_from": now.date().isoformat(), "date_to": (now + timedelta(days=4)).date().isoformat(),
                       "limit": 200, "offset": 0}
    try:
        for _ in range(MAX_PAGES):
            page = client.get("/events/", params)
            for e in page.get("results") or []:
                ko = _ts(e.get("event_date"))
                if e.get("id") and ko and e.get("home_team") and e.get("away_team"):
                    out.append({"id": e["id"], "home": e["home_team"], "away": e["away_team"],
                                "ko": ko.isoformat(), "league_id": e.get("league_id")})
            if not page.get("next"):
                break
            params = dict(params, offset=params["offset"] + 200)
    except Stop:
        return cached.get("events") or []   # liste d'avant si BSD refuse
    _write(EVENTS, {"at": now.isoformat(timespec="seconds"), "events": out})
    return out


def markets(o: dict) -> dict:
    """Cotes consensus d'un match (11 clés BSD) rangées comme celles de football-data :
    {(clé, ligne): {sélection: {best, avg}}} ; la meilleure cote n'est pas connue : best = moyenne."""
    def ok(*xs):
        return all(isinstance(x, (int, float)) and x > 1 for x in xs)

    out = {}
    h, d, a = o.get("home_win"), o.get("draw"), o.get("away_win")
    if ok(h, d, a):
        out[("1x2", None)] = {s: {"best": float(x), "avg": float(x)} for s, x in zip(("1", "X", "2"), (h, d, a))}
    ov, un = o.get("over_25_goals"), o.get("under_25_goals")
    if ok(ov, un):
        out[("ou", 2.5)] = {"over": {"best": float(ov), "avg": float(ov)}, "under": {"best": float(un), "avg": float(un)}}
    return out


def _swap(mk: dict) -> dict:
    out = dict(mk)
    if ("1x2", None) in out:
        m = dict(out[("1x2", None)])
        m["1"], m["2"] = m["2"], m["1"]
        out[("1x2", None)] = m
    return out


# Noms TheSportsDB -> noms BSD trop différents pour être reliés seuls (relevés le 25/12/2026 dans le compte rendu)
ALIASES = {
    "Raja Casablanca": "Raja Club Athletic", "FAR Rabat": "AS FAR Rabat", "FUS Rabat": "Fath Union Sport",
    "IR Tanger": "Ittihad Tanger", "RCA Zemamra": "Renaissance Zemamra", "Widad Temara": "Wydad Sportive Témara",
    "Moghreb Tétouan": "Moghreb Atlético Tetuán", "Kawkab Marrakech": "Kawkab Athletic Club Marrakech",
    "Maghreb Fez": "Maghreb Fes", "Amal Tiznit": "Union Sportive Amal Tiznit", "CODM de Meknès": "CODM Meknès",
    "Espérance de Tunis": "Espérance Sportive De Tunis", "Étoile du Sahel": "Etoile Sportive Du Sahel",
    "AS Marsa": "Avenir Sportif De La Marsa", "Hammam-Sousse": "ES Hammam-Sousse", "JS El Omrane": "JS Omrane",
    "Sakiet Eddaïer": "PS Sakiet Eddaïer",
}


def pair(fixtures: list[Fixture], events: list[dict], window_h: float = MATCH_WINDOW_H) -> dict[str, tuple[dict, bool]]:
    """Numéro TheSportsDB du match -> (match BSD, à l'envers ?), en reliant les noms et l'horaire (le plus proche d'abord)."""
    out: dict[str, tuple[dict, bool]] = {}
    for f in fixtures:
        fh, fa = ALIASES.get(f.home_tsdb, f.home_tsdb), ALIASES.get(f.away_tsdb, f.away_tsdb)
        near = sorted((e for e in events if (ko := _ts(e["ko"])) and abs(_hours(f.kickoff_utc, ko)) <= window_h),
                      key=lambda e: abs(_hours(f.kickoff_utc, _ts(e["ko"]))))
        if not near:
            continue
        names = match_names([fh, fa], sorted({n for e in near for n in (e["home"], e["away"])}), min_score=0.6)
        h, a = names.get(fh), names.get(fa)
        if not (h and a):
            continue
        for e in near:
            if (e["home"], e["away"]) == (h, a):
                out[f.event_id] = (e, False)
                break
            if (e["home"], e["away"]) == (a, h):   # annoncé à l'envers (terrain neutre)
                out[f.event_id] = (e, True)
                break
    return out


def odds_for(fixtures: list[Fixture], now: datetime | None = None, verbose: bool = True, getter=_get,
             code: str = "") -> dict[str, dict]:
    """Cotes BSD des matchs donnés (ceux qu'aucune autre source n'a cotés). Vide sans clé."""
    now = now or datetime.now(timezone.utc)
    want = [f for f in fixtures if -2 <= _hours(f.kickoff_utc, now) <= AHEAD_H]
    if not want or not _key():
        return {}
    client = Client(now, getter, verbose)
    if client.stopped:
        return {}
    cache = _read(ODDS, {})
    out: dict[str, dict] = {}
    events = upcoming(client)
    pairs = pair(want, events)
    for fid, (e, flipped) in pairs.items():
        k = str(e["id"])
        c = cache.get(k) or {}
        at = _ts(c.get("at"))
        if not at or _hours(now, at) >= ODDS_FRESH_H:
            try:
                body = client.get(f"/events/{e['id']}/odds/")
                c = {"at": now.isoformat(timespec="seconds"), "odds": body.get("odds") or {}}
                cache[k] = c
                at = now
            except Stop:
                pass
        if at and _hours(now, at) <= KEEP_H:
            mk = markets(c.get("odds") or {})
            if ("1x2", None) in mk:
                out[fid] = _swap(mk) if flipped else mk
    # cache allégé : on ne garde que les cotes de moins de KEEP_H
    cache = {k: v for k, v in cache.items() if (t := _ts(v.get("at"))) and _hours(now, t) <= KEEP_H}
    _write(ODDS, cache)
    if verbose:   # compte rendu : sans lui, impossible de savoir pourquoi un match reste sans cotes
        print(f"  Cotes BSD {code} : {len(want)} matchs à coter, {len(events)} matchs dans la liste BSD, "
              f"{len(pairs)} reliés, {len(out)} cotés (demandes du jour : {client.state['used']})")
    return out


# Championnats suivis en direct complet chez BSD (numéros BSD lus le 25/12/2026 sur /leagues/?country=…)
LIVE_LEAGUES = {"MAR": 53, "TUN": 47, "POL": 25, "KOR": 50}
LIVE_FRESH_H = 6        # liste des matchs d'un championnat redemandée au plus toutes les 6 h


class _Fx:
    """Ce que pair() lit d'un match (même forme que fixtures.Fixture)."""

    def __init__(self, m: dict):
        self.event_id, self.kickoff_utc = str(m["id"]), _ts(m["kickoff"])
        self.home_tsdb, self.away_tsdb = m["home"]["name"], m["away"]["name"]


def live_refs(matches: list[dict], now: datetime | None = None, verbose: bool = True, getter=_get) -> dict[str, int]:
    """Numéro TheSportsDB -> numéro du match BSD, pour les matchs des championnats de LIVE_LEAGUES. Vide sans clé."""
    now = now or datetime.now(timezone.utc)
    if not _key():
        return {}
    by_lg: dict[str, list[_Fx]] = {}
    for m in matches:
        if m.get("league") in LIVE_LEAGUES and str(m.get("id", "")).isdigit():
            f = _Fx(m)
            if f.kickoff_utc and -30 <= _hours(f.kickoff_utc, now) <= 24 * 9:
                by_lg.setdefault(m["league"], []).append(f)
    client, out = Client(now, getter, verbose), {}
    for code, fx in by_lg.items():
        path = DIR / f"live-{LIVE_LEAGUES[code]}.json"
        cached = _read(path, {})
        at = _ts(cached.get("at"))
        events = cached.get("events") or []
        if not at or _hours(now, at) >= LIVE_FRESH_H:
            try:
                page = client.get("/events/", {"league_id": LIVE_LEAGUES[code], "limit": 200,
                                               "date_from": (now - timedelta(days=2)).date().isoformat(),
                                               "date_to": (now + timedelta(days=10)).date().isoformat()})
                events = [{"id": e["id"], "home": e["home_team"], "away": e["away_team"], "ko": ko.isoformat(),
                           "st": e.get("status") or ""}
                          for e in page.get("results") or []
                          if e.get("id") and e.get("home_team") and e.get("away_team") and (ko := _ts(e.get("event_date")))]
                _write(path, {"at": now.isoformat(timespec="seconds"), "events": events})
            except Stop:
                pass
        # Journée reportée (25/12/2026, Tunisie) : BSD déplace les matchs à une autre date et marque l'ancienne
        # « postponed », TheSportsDB garde parfois l'ancienne. D'abord les matchs non reportés à l'horaire, puis la
        # même affiche à 7 jours près, et enfin seulement l'ancienne date reportée (le direct dira « Reporté »).
        live = [e for e in events if e.get("st") != "postponed"]
        found = pair(fx, live)
        for evs, win in ((live, 24 * 7), (events, MATCH_WINDOW_H)):
            rest = [f for f in fx if f.event_id not in found]
            if rest:
                found.update(pair(rest, evs, window_h=win))
        for fid, (e, flipped) in found.items():
            if not flipped:      # annoncé à l'envers : score inversé, on reste sur TheSportsDB
                out[fid] = int(e["id"])
        if verbose:
            n = sum(1 for f in fx if f.event_id in out)
            print(f"  Direct BSD {code} : {n} matchs sur {len(fx)} reliés à BSD")
            miss = sorted({x for f in fx if f.event_id not in out for x in (f.home_tsdb, f.away_tsdb)})
            if miss:   # noms à comparer, pour améliorer la liaison
                print(f"    non reliés (TheSportsDB) : {', '.join(miss)}")
                print(f"    noms BSD : {', '.join(sorted({x for e in events for x in (e['home'], e['away'])}))}")
    return out
