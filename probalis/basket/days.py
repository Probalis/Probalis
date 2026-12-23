"""Paris du jour du basket : les trois niveaux (Prudent, Équilibré, Audacieux) et les coupons, comme ceux du foot.

Mêmes niveaux de chance que le foot (site/picks.TIERS) et mêmes règles d'enregistrement (site/history.update) :
- les listes des jours à venir sont recalculées à chaque construction ; celle d'aujourd'hui est figée au premier
  calcul du jour, avec seulement les matchs pas encore commencés, et rien de ce qui est figé ne change ensuite ;
- un seul pari par match dans chaque liste ; si possible au plus deux du même type et trois du même championnat ;
- marchés : vainqueur (prolongations comprises), handicap, total de points, points d'une équipe et total de la
  1re mi-temps, sur toutes les lignes que le moteur calcule (les bookmakers proposent des lignes alternatives) ;
- le basket a des lignes presque continues : dans chaque niveau, on prend pour chaque match la ligne la plus proche
  du cœur du niveau (sinon tous les paris « Prudent » seraient à 80 %), puis on préfère les matchs où les cotes des
  bookmakers sont connues et les championnats les plus suivis (NBA, EuroLeague, EuroCup, puis NCAA).
Les jours sont rangés dans l'historique du basket (bhist["days"]) sous la même forme que ceux du foot
(hist["days"]) : l'onglet Paris, l'Historique et « Notre forme » les lisent avec le même code.
"""
from __future__ import annotations

from datetime import datetime

from ..site import history as fh
from ..site import picks
from .data import Game
from .leagues import BY_CODE, LEAGUES
from .markets import settle as settle_pick

ENGINE = "bk1"
KEYS = ("bk_ml", "bk_hc", "bk_ou", "bk_tt1", "bk_tt2", "bk_ou_1h")
FAMILY = {"bk_ml": "win", "bk_hc": "spread", "bk_ou": "total", "bk_tt1": "team", "bk_tt2": "team", "bk_ou_1h": "half"}
TARGET = {"safe": 0.76, "balanced": 0.615, "bold": 0.44}   # cœur de chaque niveau (fourchettes : picks.TIERS)
MAX_FAMILY, MAX_LEAGUE = 2, 3
COUPON_MATCHES = 12                                       # coupons : tirés des 12 meilleurs matchs du jour
COUPON_AIMS = (0.55, 0.65, 0.75)                          # pour chaque marché d'un match, les lignes proches de ces chances
ORDER = {lg.code: i for i, lg in enumerate(LEAGUES)}
# Filtres par type de l'onglet Paris (23/12/2026) : filtre -> familles (comme picks.FILTERS du foot)
FILTERS = {"bwin": ("win",), "bspread": ("spread",), "bpoints": ("total", "team", "half")}


def _ko(m: dict) -> datetime:
    return datetime.fromisoformat(m["kickoff"].replace("Z", "+00:00"))


def day_key(kickoff: str) -> str:
    return picks.day_key(_ko({"kickoff": kickoff}))


def _market(m: dict) -> bool:
    """Analyse appuyée sur les cotes des bookmakers (plus fiable que les forces seules)."""
    return m.get("source") == "market"


def eligible(m: dict, after: datetime | None) -> bool:
    return m.get("league") in BY_CODE and bool(m.get("markets")) and not (after and _ko(m) <= after)


def candidates(m: dict) -> list[dict]:
    """Tous les paris possibles d'un match (même forme que ceux du foot : site/picks.candidates)."""
    out = []
    for mk in m["markets"]:
        if mk["key"] not in KEYS:
            continue
        line = mk.get("line")
        for s, v in mk["sel"].items():
            p = v.get("p")
            if not p or p <= 0.01 or p >= 0.995:
                continue
            p = float(p)
            out.append({"id": picks.pick_id(m["id"], mk["key"], line, s), "mid": m["id"], "key": mk["key"],
                        "line": line, "sel": s, "p": round(p, 4), "fair": round(1 / p, 3)})
    return out


def _score(c: dict, m: dict, target: float) -> float:
    return (-abs(c["p"] - target) - 0.012 * ORDER.get(m["league"], 9) + (0.015 if _market(m) else 0.0)
            + (0.01 if c["key"] == "bk_ml" else 0.0) - (0.01 if c["key"] == "bk_ou_1h" else 0.0))


def tier_picks(matches: list[dict], tier: str, n: int = picks.N_PICKS, after: datetime | None = None,
               fams: tuple | None = None) -> list[dict]:
    """Les n paris d'un niveau, du plus sûr au moins sûr : un par match ; au plus 2 du même type et 3 du même
    championnat tant que d'autres matchs le permettent. fams : seulement ces familles (un filtre de FILTERS) ; la
    limite de deux par type ne compte plus."""
    lo, hi = picks.TIERS[tier]
    pool = []
    for m in matches:
        if not eligible(m, after):
            continue
        for c in candidates(m):
            if lo <= c["p"] <= hi and (fams is None or FAMILY[c["key"]] in fams):
                pool.append((_score(c, m, TARGET[tier]), c, m["league"]))
    pool.sort(key=lambda x: -x[0])
    used, fam, lg, out = set(), {}, {}, []
    # 1er passage : de la variété (types de pari, championnats) ; 2e : on complète la liste avec un pari par match
    for strict in (True, False):
        for _, c, league in pool:
            if len(out) == n:
                break
            f = FAMILY[c["key"]]
            if c["mid"] in used or (strict and ((fams is None and fam.get(f, 0) >= MAX_FAMILY)
                                                or lg.get(league, 0) >= MAX_LEAGUE)):
                continue
            used.add(c["mid"])
            fam[f] = fam.get(f, 0) + 1
            lg[league] = lg.get(league, 0) + 1
            out.append(c)
    return sorted(out, key=lambda c: -c["p"])


def day_coupons(matches: list[dict], after: datetime | None = None) -> list[dict]:
    """Coupons du jour (cote ≈ 2, 3 et 5), avec la même recherche que ceux du foot (picks.coupons_from)."""
    ms = [m for m in matches if eligible(m, after)]
    ms.sort(key=lambda m: (not _market(m), ORDER.get(m["league"], 9), m["kickoff"]))
    pool, conf, kos = [], {}, {}
    for m in ms[:COUPON_MATCHES]:
        conf[m["id"]] = "high" if _market(m) else "medium"
        kos[m["id"]] = _ko(m).isoformat()
        keep: dict[tuple, dict] = {}
        for c in candidates(m):
            if not 0.4 <= c["p"] <= 0.9:
                continue
            for aim in COUPON_AIMS:
                k = (c["key"], aim)
                if k not in keep or abs(c["p"] - aim) < abs(keep[k]["p"] - aim):
                    keep[k] = c
        pool += list({c["id"]: c for c in keep.values()}.values())
    return picks.coupons_from(pool, conf, kos)


def _slim(c: dict) -> dict:
    return {k: c[k] for k in ("id", "mid", "key", "line", "sel", "p", "fair")}


def match_info(m: dict) -> dict:
    return {"slug": m["slug"], "league": m["league"], "kickoff": _ko(m).isoformat(),
            "conf": "high" if _market(m) else "medium",
            "home": {"name": m["home"]["name"], "logo": m["home"].get("logo")},
            "away": {"name": m["away"]["name"], "logo": m["away"].get("logo")}}


def _fam_picks(e: dict) -> list[dict]:
    return [c for f in (e.get("fam") or {}).values() for lst in f.values() for c in lst]


def _used(e: dict) -> set:
    return ({c["mid"] for lst in (e.get("tiers") or {}).values() for c in lst} | {c["mid"] for c in _fam_picks(e)}
            | {c["mid"] for cp in e.get("coupons") or [] for c in cp["legs"]})


def fam_lists(matches: list[dict], after: datetime | None) -> dict:
    """Listes des filtres de l'onglet Paris : filtre -> niveau -> les 5 plus sûrs de ce type."""
    return {f: {t: [_slim(c) for c in tier_picks(matches, t, after=after, fams=fs)] for t in picks.TIERS}
            for f, fs in FILTERS.items()}


def day_lists(matches: list[dict], after: datetime | None) -> dict:
    out = {"tiers": {t: [_slim(c) for c in tier_picks(matches, t, after=after)] for t in picks.TIERS},
           "fam": fam_lists(matches, after),
           "coupons": [{"target": cp["target"], "p": cp["p"], "fair": cp["fair"], "book": cp["book"],
                        "legs": [_slim(c) for c in cp["legs"]]} for cp in day_coupons(matches, after=after)]}
    by_id = {m["id"]: m for m in matches}
    out["matches"] = {mid: match_info(by_id[mid]) for mid in sorted(_used(out))}
    return out


def update(bhist: dict, matches: list[dict], now: datetime) -> int:
    """Recalcule les listes des jours à venir, fige celles d'aujourd'hui et des jours passés.
    Renvoie le nombre de jours (re)calculés."""
    today = picks.day_key(now)
    days = bhist.setdefault("days", {})
    for day, e in days.items():
        if day <= today:
            e["frozen"] = True
    by_day: dict[str, list[dict]] = {}
    for m in matches:
        by_day.setdefault(day_key(m["kickoff"]), []).append(m)
    n = 0
    for day, ms in sorted(by_day.items()):
        cur = days.get(day)
        if day == today and cur and cur.get("frozen") and "fam" not in cur:
            # Jour figé d'avant les filtres (23/12/2026) : listes par type ajoutées une fois, matchs pas encore commencés
            cur["fam"] = fam_lists(ms, after=now)
            by_id = {m["id"]: m for m in ms}
            for c in _fam_picks(cur):
                cur.setdefault("matches", {}).setdefault(c["mid"], match_info(by_id[c["mid"]]))
        if day < today or (cur and cur.get("frozen")):
            continue
        lists = day_lists(ms, after=now)
        if not lists["matches"]:
            continue
        days[day] = {"built": now.isoformat(timespec="seconds"), "frozen": day == today, "eng": ENGINE, **lists}
        n += 1
    return n


def _result(mt: dict, c: dict) -> str | None:
    if mt.get("void"):
        return "void"
    sc = mt.get("score")
    if not sc:
        return None
    g = Game(mt["league"], c["mid"], mt["kickoff"], 0, "", mt["home"]["name"], mt["away"]["name"], played=True,
             hs=sc[0], as_=sc[1], hq=mt.get("hq") or [], aq=mt.get("aq") or [])
    r = settle_pick(c["key"], c["sel"], c["line"], g)
    return "void" if r is None else ("won" if r else "lost")  # ligne qui ne se règle pas (rare) : remboursée


def settle(bhist: dict) -> None:
    """Résultat de chaque pari et coupon des jours enregistrés, avec les scores de l'historique des matchs."""
    recs = bhist.get("matches") or {}
    for e in (bhist.get("days") or {}).values():
        ms = e.get("matches") or {}
        for mid, mt in ms.items():
            rec = recs.get(mid) or {}
            for k in ("score", "void", "hq", "aq"):
                if rec.get(k) and not mt.get(k):
                    mt[k] = rec[k]
        for lst in (e.get("tiers") or {}).values():
            for c in lst:
                c["res"] = _result(ms.get(c["mid"]) or {}, c)
        for c in _fam_picks(e):
            c["res"] = _result(ms.get(c["mid"]) or {}, c)
        for cp in e.get("coupons") or []:
            for c in cp["legs"]:
                c["res"] = _result(ms.get(c["mid"]) or {}, c)
            cp["res"] = picks.coupon_result([c["res"] for c in cp["legs"]])


def merge(*versions: dict | None) -> dict:
    """Pour chaque jour : la liste figée d'abord, complète ensuite, puis la plus réglée (comme celles du foot)."""
    out: dict = {}
    for src in versions:
        for day, e in ((src or {}).get("days") or {}).items():
            cur = out.get(day)
            if cur is None or fh._rank(e) > fh._rank(cur):
                out[day] = e
    return out


def public_days(bhist: dict) -> dict:
    """Ce qui est publié : seulement les paris et coupons déjà réglés (les autres sont réservés au Premium)."""
    out = {}
    for day, e in (bhist.get("days") or {}).items():
        tiers = {t: [c for c in lst if c.get("res")] for t, lst in (e.get("tiers") or {}).items()}
        fam = {f: {t: [c for c in lst if c.get("res")] for t, lst in d.items()} for f, d in (e.get("fam") or {}).items()}
        coupons = [cp for cp in e.get("coupons") or [] if fh.coupon_shown(cp)]
        hidden = sum(len(lst) for lst in (e.get("tiers") or {}).values()) + len(e.get("coupons") or []) \
            - sum(len(lst) for lst in tiers.values()) - len(coupons) \
            + len(_fam_picks(e)) - len(_fam_picks({"fam": fam}))
        used = _used({"tiers": tiers, "fam": fam, "coupons": coupons})
        d = {k: v for k, v in e.items() if k not in ("tiers", "fam", "coupons", "matches")}
        d.update(tiers=tiers, coupons=coupons,
                 matches={mid: mt for mid, mt in (e.get("matches") or {}).items() if mid in used})
        if "fam" in e:
            d["fam"] = fam
        if hidden:
            d["sealed"] = hidden
        out[day] = d
    return out
