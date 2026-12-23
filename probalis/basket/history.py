"""Historique du basket : les paris de chaque match analysé, puis leur résultat.

Gardé à trois endroits, comme celui du foot (probalis/site/history.py) :
- data/cache/basket-history.json (cache de GitHub, d'une construction à l'autre) ;
- /data/basket-history.json sur le site : seulement les matchs terminés (les paris à venir sont réservés au Premium) ;
- /data/basket-history.bin : copie complète chiffrée avec la même clé que l'historique du foot (PROBALIS_HISTORY_KEY).
Les paris d'un match sont figés au coup d'envoi : ceux de la dernière analyse avant le match.
Depuis le 23/12/2026, il garde aussi les paris du jour par niveau et les coupons (« days », voir basket/days.py).
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

from ..football.data import CACHE, USER_AGENT
from ..site import history as fh
from . import days as bdays
from .data import Game
from .markets import settle as settle_pick

LOCAL = CACHE / "basket-history.json"
PUBLIC_NAME = "basket-history.json"
FULL_NAME = "basket-history.bin"
VERSION = 1
SETTLE_AFTER = timedelta(hours=2, minutes=45)    # un match de basket dure environ 2 h 15
GIVE_UP_AFTER = timedelta(days=4)                # sans score au bout de 4 jours (reporté) : annulé
KEEP_DAYS = 60


def empty() -> dict:
    return {"version": VERSION, "matches": {}, "days": {}}


def _ko(rec: dict) -> datetime:
    return datetime.fromisoformat(rec["kickoff"].replace("Z", "+00:00"))


def over(rec: dict, now: datetime | None) -> bool:
    if rec.get("score") or rec.get("void"):
        return True
    return now is not None and now >= _ko(rec) + SETTLE_AFTER


def _get(url: str) -> bytes | None:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body, ctype = r.read(), r.headers.get("Content-Type", "")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    return None if "html" in ctype else body


def _unseal(blob: bytes, key: str) -> dict:
    """Copie chiffrée -> historique (même chiffrement que celui du foot : fh.seal)."""
    import gzip

    from cryptography.fernet import Fernet
    return json.loads(gzip.decompress(Fernet(key.encode("ascii")).decrypt(blob)).decode("utf-8"))


def _valid(d) -> bool:
    return isinstance(d, dict) and isinstance(d.get("matches"), dict)


def merge(*versions: dict | None) -> dict:
    """Par match : la version réglée d'abord, puis la plus récente analyse ; à égalité, la première donnée."""
    out = empty()
    for v in versions:
        for mid, rec in ((v or {}).get("matches") or {}).items():
            cur = out["matches"].get(mid)
            rank = (bool(rec.get("score") or rec.get("void")), rec.get("at") or "")
            if cur is None or rank > (bool(cur.get("score") or cur.get("void")), cur.get("at") or ""):
                out["matches"][mid] = rec
    out["days"] = bdays.merge(*versions)
    return out


def load(site_url: str | None) -> dict:
    """Copie locale + version publique en ligne + copie complète chiffrée. Une source en panne n'arrête rien :
    le basket ne doit jamais empêcher le site du foot d'être mis à jour."""
    local = remote = full = None
    if LOCAL.exists():
        try:
            local = json.loads(LOCAL.read_text(encoding="utf-8"))
        except ValueError:
            local = None
    if site_url:
        try:
            body = _get(f"{site_url}/data/{PUBLIC_NAME}")
            remote = json.loads(body.decode("utf-8")) if body else None
        except Exception as e:  # réseau, fichier abîmé
            print(f"  (historique basket en ligne illisible : {e})")
        key = fh._key()
        if key:
            try:
                blob = _get(f"{site_url}/data/{FULL_NAME}")
                full = _unseal(blob, key) if blob else None
            except Exception as e:
                print(f"  (copie complète de l'historique basket illisible : {e})")
    return merge(*(x for x in (local, full, remote) if _valid(x)))


def record(m: dict, now: datetime) -> dict:
    return {"id": m["id"], "slug": m["slug"], "league": m["league"], "kickoff": m["kickoff"],
            "home": m["home"]["name"], "away": m["away"]["name"], "hl": m["home"].get("logo"),
            "al": m["away"].get("logo"), "picks": m.get("picks") or [], "exp": [m["expect"]["home_pts"],
            m["expect"]["away_pts"]], "src": m.get("source"), "at": now.isoformat(timespec="seconds")}


def update(hist: dict, matches: list[dict], now: datetime) -> int:
    """Enregistre la dernière analyse de chaque match pas encore commencé. Renvoie le nombre de matchs enregistrés."""
    n = 0
    for m in matches:
        if datetime.fromisoformat(m["kickoff"].replace("Z", "+00:00")) <= now:
            continue  # commencé : les paris restent ceux d'avant le match
        hist["matches"][m["id"]] = record(m, now)
        n += 1
    return n


def settle(hist: dict, results: dict[str, dict], now: datetime) -> int:
    """Règle les matchs terminés avec les scores (basket/pipeline.results_of). Renvoie le nombre de matchs réglés."""
    n = 0
    for mid, rec in hist["matches"].items():
        if rec.get("score") or rec.get("void") or now < _ko(rec) + SETTLE_AFTER:
            continue
        r = results.get(mid)
        if r and r.get("hs") is not None:
            g = Game(rec["league"], mid, rec["kickoff"], 0, "", rec["home"], rec["away"], played=True,
                     hs=r["hs"], as_=r["as"], hq=r.get("hq") or [], aq=r.get("aq") or [])
            rec["score"] = [r["hs"], r["as"]]
            rec["hq"], rec["aq"] = g.hq, g.aq
            for pk in rec["picks"]:
                res = settle_pick(pk["k"], pk["s"], pk["l"], g)
                pk["r"] = None if res is None else ("won" if res else "lost")
            n += 1
        elif now >= _ko(rec) + GIVE_UP_AFTER:
            rec["void"] = True
            n += 1
    return n


def compact(hist: dict, now: datetime) -> None:
    limit = now - timedelta(days=KEEP_DAYS)
    hist["matches"] = {k: v for k, v in hist["matches"].items() if _ko(v) >= limit}


def public_copy(hist: dict, now: datetime) -> dict:
    return {"version": VERSION, "matches": {k: v for k, v in hist["matches"].items() if over(v, now)},
            "days": bdays.public_days(hist)}


def save(hist: dict, public: Path, now: datetime) -> None:
    LOCAL.parent.mkdir(parents=True, exist_ok=True)
    LOCAL.write_text(json.dumps(hist, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    out = public / "data"
    out.mkdir(parents=True, exist_ok=True)
    (out / PUBLIC_NAME).write_text(json.dumps(public_copy(hist, now), ensure_ascii=False, separators=(",", ":")),
                                   encoding="utf-8")
    key = fh._key()
    if key:
        (out / FULL_NAME).write_bytes(fh.seal(hist, key))
