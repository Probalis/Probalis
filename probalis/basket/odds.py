"""Cotes de l'EuroLeague : The Odds API, même clé et même quota mensuel que le foot (football/oddsapi.py).

- 2 crédits par appel (vainqueur + total de points), bookmakers européens (1xBet, Pinnacle, Unibet, Betclic…).
- Un appel au plus toutes les 24 h, seulement si un match est prévu dans les 48 h : environ 4 appels par semaine de
  matchs, soit 30 à 40 crédits par mois (BUDGET), jamais sous la réserve du foot (RESERVE).
- Sans clé, rien n'est demandé : les matchs sont calculés avec les forces des équipes seules.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone

from ..football import oddsapi as oa
from ..football.fixtures import match_names
from .data import Game

SPORTS = {"EUL": "basketball_euroleague"}
MARKETS = ("h2h", "totals")
COST = len(MARKETS)
BUDGET = {"EUL": 40}
AHEAD_H = 48
FRESH_H = 24
KEEP_H = 36
WINDOW_H = 6


def _get(sport: str, key: str, now: datetime) -> tuple[list[dict], dict]:
    q = {"apiKey": key, "regions": oa.REGION, "markets": ",".join(MARKETS), "oddsFormat": "decimal",
         "dateFormat": "iso", "commenceTimeFrom": (now - timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ"),
         "commenceTimeTo": (now + timedelta(hours=AHEAD_H + 24)).strftime("%Y-%m-%dT%H:%M:%SZ")}
    req = urllib.request.Request(oa.URL.format(sport=sport) + "?" + urllib.parse.urlencode(q),
                                 headers={"User-Agent": oa.USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = json.loads(resp.read().decode("utf-8"))
        h = {k.lower(): v for k, v in resp.headers.items()}
    return (body if isinstance(body, list) else []), h


def fetch(code: str, next_ko: datetime | None, now: datetime, verbose: bool = True, getter=_get) -> list[dict]:
    sport = SPORTS.get(code)
    if not sport:
        return []
    path = oa.DIR / f"basket-{code}.json"
    cached = oa._read(path, {})
    at = datetime.fromisoformat(cached["at"]) if cached.get("at") else None
    key = oa._key()
    ahead = None if next_ko is None else (next_ko - now).total_seconds() / 3600
    want = ahead is not None and -2 <= ahead <= AHEAD_H and (at is None or (now - at).total_seconds() >= FRESH_H * 3600)
    if key and want:
        state = oa._state(now)
        ok = (state.get("remaining") is None or state["remaining"] - COST >= oa.RESERVE) and \
            state.get("used", {}).get(f"basket-{code}", 0) + COST <= BUDGET.get(code, 0)
        if ok:
            try:
                events, headers = getter(sport, key, now)
            except urllib.error.HTTPError as e:
                if verbose:
                    print(f"  Cotes basket {code} : The Odds API a refusé la demande (erreur {e.code})")
                if e.code in (401, 429):
                    state["remaining"] = 0
                    oa._save_state(state)
                events = None
            except (urllib.error.URLError, TimeoutError, ValueError) as e:
                if verbose:
                    print(f"  Cotes basket {code} : The Odds API injoignable ({type(e).__name__})")
                events = None
            if events is not None:
                last = oa._int(headers.get("x-requests-last"))
                used = state.setdefault("used", {})
                used[f"basket-{code}"] = used.get(f"basket-{code}", 0) + (COST if last is None else last)
                rem = oa._int(headers.get("x-requests-remaining"))
                if rem is not None:
                    state["remaining"] = rem
                oa._save_state(state)
                cached = {"at": now.isoformat(timespec="seconds"), "events": events}
                oa.DIR.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(cached, ensure_ascii=False), encoding="utf-8")
                at = now
                if verbose:
                    print(f"  Cotes basket {code} : {len(events)} matchs reçus (crédits restants ce mois : "
                          f"{state.get('remaining', '?')})")
        elif verbose:
            print(f"  Cotes basket {code} : budget du mois atteint, cotes gardées réutilisées")
    if at is None or (now - at).total_seconds() > KEEP_H * 3600:
        return []
    return cached.get("events") or []


def consensus(e: dict) -> dict | None:
    """Moyenne des bookmakers : vainqueur et total de points (ligne la plus proposée)."""
    home, away = e.get("home_team"), e.get("away_team")
    mh, ma, totals = [], [], []
    for b in e.get("bookmakers") or []:
        for mk in b.get("markets") or []:
            outs = mk.get("outcomes") or []
            if mk.get("key") == "h2h":
                price = {o.get("name"): o.get("price") for o in outs}
                h, a = price.get(home), price.get(away)
                if all(isinstance(x, (int, float)) and x > 1 for x in (h, a)):
                    mh.append(float(h))
                    ma.append(float(a))
            elif mk.get("key") == "totals":
                d = {o.get("name"): (o.get("point"), o.get("price")) for o in outs}
                if "Over" in d and "Under" in d and d["Over"][0] == d["Under"][0]:
                    totals.append((float(d["Over"][0]), float(d["Over"][1]), float(d["Under"][1])))
    if len(mh) < oa.MIN_BOOKS:
        return None
    out = {"book": f"{len(mh)} bookmakers", "spread": None, "spread_h": None, "spread_a": None,
           "ml_h": round(sum(mh) / len(mh), 3), "ml_a": round(sum(ma) / len(ma), 3),
           "total": None, "over": None, "under": None}
    if totals:
        line = Counter(t[0] for t in totals).most_common(1)[0][0]
        at = [t for t in totals if t[0] == line]
        if len(at) >= oa.MIN_BOOKS or len(totals) == len(at):
            out.update(total=line, over=round(sum(t[1] for t in at) / len(at), 3),
                       under=round(sum(t[2] for t in at) / len(at), 3))
    return out


def odds_for(code: str, games: list[Game], now: datetime | None = None, verbose: bool = True) -> dict[str, dict]:
    """N° du match -> cotes (format de basket/model.py), pour les prochains matchs d'une compétition."""
    now = now or datetime.now(timezone.utc)
    if code not in SPORTS:
        return {}
    upcoming = sorted(g.dt for g in games if g.dt >= now - timedelta(hours=2))
    events = fetch(code, upcoming[0] if upcoming else None, now, verbose)
    if not events:
        return {}
    names = match_names(sorted({n for e in events for n in (e.get("home_team"), e.get("away_team")) if n}),
                        sorted({n for g in games for n in (g.home, g.away)}))
    out: dict[str, dict] = {}
    for e in events:
        h, a = names.get(e.get("home_team") or ""), names.get(e.get("away_team") or "")
        try:
            ko = datetime.fromisoformat((e.get("commence_time") or "").replace("Z", "+00:00"))
        except ValueError:
            continue
        if not (h and a):
            continue
        for g in games:
            if abs((g.dt - ko).total_seconds()) > WINDOW_H * 3600:
                continue
            c = consensus(e)
            if not c:
                continue
            if (g.home, g.away) == (h, a):
                out[g.id] = c
            elif (g.home, g.away) == (a, h):  # annoncé à l'envers
                c["ml_h"], c["ml_a"] = c["ml_a"], c["ml_h"]
                out[g.id] = c
    return out
