"""Construit le site PWA statique dans public/ (une version française et une version anglaise).

Usage : python -m probalis build      (récupère les données, calcule, génère le site)
        python -m probalis serve      (aperçu local sur http://localhost:8000)
"""
from __future__ import annotations

import gzip
import hashlib
import json
import math
import os
import secrets
import shutil
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup, escape

from ..core import mot
from ..core import verdicts as vd
from ..football import bsd, espn
from ..football.fixtures import normalize
from ..football.engine import load_params
from ..football.leagues import BY_CODE, LEAGUES
from ..basket import days as bdays
from ..basket.data import Game as BGame
from ..basket import history as bhistory
from . import basket_site, config, explain, history, i18n, picks, qr, site_text
from .today import message as today_message
from .logos import Logos
from .lock import Locker
from .icons import GOOGLE_G, icon, logo_mark
from .fete import dessins as fete_dessins, fete_script

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "public"
HERE = Path(__file__).resolve().parent
BRAND = ROOT / "brand"

CREST_COLORS = ("#1F2937", "#15803D", "#0E7490", "#7C3AED", "#B45309", "#BE123C", "#1D4ED8", "#4D7C0F")
COMPARE_MARKETS = (("1x2", None), ("dc", None), ("dnb", None), ("ou", 1.5), ("ou", 2.5), ("ou", 3.5), ("btts", None),
                   ("co", 8.5), ("co", 9.5), ("co", 10.5), ("ca", 3.5), ("ca", 4.5))
RING = 2 * math.pi * 23  # anneau de probabilité (rayon 23 px) sur la page Paris
# Sports de l'appli (23/12/2026) : chaque sport a sa page Matchs, Paris et Historique, avec les mêmes modèles et le
# même interrupteur (_sport.html). Un nouveau sport s'ajoute ici, avec son icône dans _sport.html.
SPORTS = ({"key": "foot", "pages": {"matches": "index.html", "bets": "paris.html", "historique": "historique.html"}},
          {"key": "basket", "pages": {"matches": "basket.html", "bets": "paris-basket.html",
                                      "historique": "historique-basket.html"}})


def sport_pages(sport: str) -> dict:
    return next(s["pages"] for s in SPORTS if s["key"] == sport)
LEGAL_PAGES = (("confidentialite", "privacy_title"), ("conditions", "terms_title"),
               ("jeu-responsable", "responsible_page_title"))


LOGOS: Logos | None = None   # logos servis par notre site (voir logos.py), préparés au début de build()
# Logo TheSportsDB de chaque club, par nom simplifié : sert aux clubs venus d'ESPN (premiers tours des coupes) ou
# enregistrés sans logo, pour qu'un club ait le même logo partout (voir _team_badge). Rempli au début de build().
TEAM_BADGES: dict[str, str] = {}


def _img(url: str | None, size: str) -> str | None:
    """Logo : notre copie (/logos/…, 64 ou 128 px), sinon TheSportsDB (/tiny = 100 px, /small = 200 px)."""
    if LOGOS is not None:
        return LOGOS.src(url, size)
    return f"{url}/{size}" if url else None


def _is_tsdb(url: str | None) -> bool:
    return bool(url) and "thesportsdb.com" in url


def _badge_registry(teams) -> dict[str, str]:
    """{nom simplifié: logo TheSportsDB} des clubs déjà vus avec un logo TheSportsDB. Un nom simplifié porté par
    deux logos différents (deux clubs homonymes) est écarté : on ne prend pas le risque du mauvais logo."""
    seen: dict[str, set] = {}
    for t in teams:
        b = t.get("badge")
        if _is_tsdb(b) and t.get("name"):
            seen.setdefault(normalize(t["name"]), set()).add(b)
    return {k: next(iter(v)) for k, v in seen.items() if len(v) == 1 and k}


def _team_badge(team: dict) -> str | None:
    """Logo d'un club : la table de remplacement, sinon son logo TheSportsDB (le sien, ou celui du même club vu ailleurs
    quand il n'a pas de logo ou un logo ESPN), sinon le logo ESPN, sinon rien (initiales)."""
    b = team.get("badge")
    if not _is_tsdb(b):
        b = TEAM_BADGES.get(normalize(team.get("name") or "")) or b
    return LOGOS.team_url(team["name"], b) if LOGOS is not None else b


def _crest(team: dict) -> dict:
    name = team["name"]
    words = [w for w in name.replace("-", " ").split() if w[0].isalnum()]
    initials = (words[0][:1] + (words[1][:1] if len(words) > 1 else words[0][1:2])).upper() if words else "?"
    color = CREST_COLORS[int(hashlib.md5(name.encode()).hexdigest(), 16) % len(CREST_COLORS)]
    badge = _team_badge(team)
    return {"initials": initials, "color": color, "img": _img(badge, "tiny"), "img_lg": _img(badge, "small"),
            "dark": bool(LOGOS is not None and LOGOS.light(badge))}


def _league_badge(code: str, info: dict) -> tuple[str | None, bool]:
    """(adresse du logo, à afficher sur fond foncé ?) d'un championnat."""
    e = info.get(code) or {}
    url = LOGOS.league_url(code, e.get("badge")) if LOGOS is not None else e.get("badge")
    return url, bool(e.get("badge_on_dark")) or bool(LOGOS is not None and LOGOS.light(url))


def _all_teams(data: dict, hist: dict) -> list[dict]:
    """Les équipes des matchs à venir et de l'historique ({name, badge})."""
    teams = [t for m in data["matches"] for t in (m["home"], m["away"])]
    teams += [t for e in (hist.get("days") or {}).values() for mt in (e.get("matches") or {}).values()
              for t in (mt["home"], mt["away"])]
    return teams


def _logo_urls(data: dict, hist: dict) -> set[str]:
    """Tous les logos dont les pages auront besoin (matchs à venir, historique, championnats)."""
    lg = Logos() if LOGOS is None else LOGOS
    urls = set()
    teams = _all_teams(data, hist)
    for t in teams:
        urls.add(_team_badge(t) if LOGOS is not None else lg.team_url(t["name"], t.get("badge")))
    for code, e in (data.get("leagues") or {}).items():
        urls.add(lg.league_url(code, (e or {}).get("badge")))
    return {u for u in urls if u}


# --- Championnats : rubriques de la feuille « Championnats » et ordre d'affichage --------------------------

def category(lg) -> str:
    return getattr(lg, "category", None) or "domestic"


# Championnats africains (24/12/2026) : leur propre rubrique, divisions comprises
AFRICA_LEAGUES = {"CMR", "NGA", "MAR", "MAR2", "SEN", "CIV", "GHA", "EGY", "ALG", "ALG2", "TUN", "RSA", "KEN", "ZAM"}


def league_sections() -> list[tuple[str, list]]:
    """Les plus suivis (5 premiers championnats), coupes d'Europe, coupes nationales, autres championnats, coupes
    des autres continents, divisions inférieures, féminin."""
    domestic = [lg for lg in LEAGUES if category(lg) == "domestic" and getattr(lg, "tier", 1) == 1]
    lower = [lg for lg in LEAGUES if category(lg) in ("domestic", "world") and getattr(lg, "tier", 1) != 1
             and lg.code not in AFRICA_LEAGUES]
    europe = [lg for lg in LEAGUES if category(lg) == "europe"]
    national = [lg for lg in LEAGUES if category(lg) == "national"]
    continental = [lg for lg in LEAGUES if category(lg) == "continental"]
    women = [lg for lg in LEAGUES if category(lg) == "women"]
    africa = [lg for lg in LEAGUES if category(lg) == "world" and lg.code in AFRICA_LEAGUES]
    other = [lg for lg in LEAGUES if category(lg) not in ("domestic", "europe", "national", "continental", "women")
             and lg not in lower and lg not in africa]
    return [("popular", domestic[:5]), ("europe", europe), ("national", national), ("others", domestic[5:] + other),
            ("africa", africa), ("continental", continental), ("lower", lower), ("women", women)]


def _section_of() -> dict[str, str]:
    return {lg.code: key for key, lgs in league_sections() for lg in lgs}


def _league_view(lg, lang: str, info: dict, count: int) -> dict:
    fr = lang == "fr"
    name = lg.name_fr if fr else lg.name_en
    country = lg.country_fr if fr else lg.country_en
    badge, dark = _league_badge(lg.code, info)
    words = [w for w in name.replace("-", " ").split() if w[:1].isalnum()]
    return {"code": lg.code, "name": name, "country": country, "logo": _img(badge, "tiny"),
            "on_dark": dark,
            "initials": "".join(w[0] for w in words[:2]).upper() or "?", "count": count,
            "search": i18n.fold(f"{name} {country} {lg.name_en} {lg.country_en} {lg.name_fr} {lg.country_fr}")}


# --- Vues d'un match ------------------------------------------------------------------------------------

def _level(p: float) -> str:
    return "hi" if p >= 0.7 else "mid" if p >= 0.5 else "lo"


def _sel_view(m: dict, mk: dict, key_sel: str, lang: str) -> dict:
    s = mk["sel"][key_sel]
    line = mk.get("line")
    return {
        "label": i18n.selection_label(mk["key"], key_sel, line, lang, m["home"]["name"], m["away"]["name"]),
        "p": s["p"], "pct": i18n.pct(s["p"], lang), "w": round(min(max(s["p"], 0), 1) * 100, 1), "level": _level(s["p"]),
        "fair": i18n.odds(s["fair"], lang) if s.get("fair") and s["fair"] < 1000 else "—",
        "push": i18n.pct(s["pu"], lang) if s.get("pu") else None,
    }


def _market_view(m: dict, mk: dict, lang: str) -> dict:
    sels = list(mk["sel"])
    is_score = mk["key"] in ("score", "score_1h", "score_2h")
    if is_score:
        sels = sorted((s for s in sels if s != "other"), key=lambda s: -mk["sel"][s]["p"])[:12] + ["other"]
    return {"title": i18n.market_title(mk["key"], mk.get("line"), lang, m["home"]["name"], m["away"]["name"]),
            "rows": [_sel_view(m, mk, s, lang) for s in sels], "tiles": is_score,
            "free": mk["key"] in config.FREE_MARKETS}


def _find(m: dict, key: str, line=None) -> dict | None:
    return next((mk for mk in m["markets"] if mk["key"] == key and mk.get("line") == line), None)


def _key_markets(m: dict, lang: str) -> list[dict]:
    """Les six marchés du résumé : double chance du favori, buts, les deux marquent, l'outsider marque, la pause."""
    t = i18n.UI[lang]
    home, away = m["home"]["name"], m["away"]["name"]
    x12 = _find(m, "1x2")["sel"]
    fav_home = x12["1"]["p"] >= x12["2"]["p"]
    out = []

    def add(key, line, sel, label=None, market=None):
        mk = _find(m, key, line)
        if not mk or sel not in mk["sel"]:
            return
        sv = _sel_view(m, mk, sel, lang)
        out.append({**sv, "label": label or sv["label"], "free": key in config.FREE_MARKETS,
                    "market": market or i18n.market_title(key, line, lang, home, away)})

    def most(key, line=None):
        sel = _find(m, key, line)["sel"]
        return max(sel, key=lambda k: sel[k]["p"])

    add("dc", None, "1X" if fav_home else "X2")
    for line, sel in ((1.5, "over"), (2.5, most("ou", 2.5))):
        add("ou", line, sel, label=f"{i18n.selection_label('ou', sel, line, lang, home, away)} {t['goals_word']}",
            market=t["total_goals"])
    add("btts", None, most("btts"))
    underdog = away if fav_home else home
    add("tt2" if fav_home else "tt1", 0.5, "over", label=t["team_scores"].format(team=underdog),
        market=t["goals_of"].format(team=underdog))
    ht = most("1x2_1h")
    add("1x2_1h", None, ht, market=t["first_half"],
        label=t["ht_draw"] if ht == "X" else t["ht_lead"].format(team=home if ht == "1" else away))
    return out


def _season_label(code: str | None) -> str:
    return f"20{code[:2]}/{code[2:]}" if code and len(code) == 4 else ""


def verdict_question(v: dict, lang: str, home: str, away: str) -> str:
    t = i18n.UI[lang]
    fam = v["fam"]
    if fam == "win":
        return t["vd_q_win"].format(team=home if v["sel"] == "1" else away)
    if fam == "dc":
        return t["vd_q_dc"].format(sel=i18n.selection_label("dc", v["sel"], None, lang, home, away))
    if fam.startswith("ou"):
        return t["vd_q_ou"].format(line=i18n.line_txt(v["line"], lang))
    if fam == "btts":
        return t["vd_q_btts"]
    if fam == "tt":
        return t["vd_q_tt"].format(team=home if v["key"] == "tt1" else away)
    if fam in ("co", "ca"):
        return t[f"vd_q_{fam}"].format(line=i18n.line_txt(v["line"], lang))
    return fam


def verdict_answer(v: dict, lang: str) -> tuple[str, str]:
    """(texte, classe) : OUI / NON / SERRÉ."""
    t = i18n.UI[lang]
    if v.get("open"):
        return t["vd_open"], "open"
    return (t["vd_yes"], "yes") if v["yes"] else (t["vd_no"], "no")


def _live_verdict(v: dict, live: tuple | None) -> str | None:
    """« won » / « lost » si le verdict est déjà joué pendant le match (score en direct), sinon None."""
    if not live or v.get("open") or v["key"] in ("co", "ca"):  # corners et cartons : pas de chiffres en direct
        return None
    return history.live_result(lambda h, a: vd.settle(v, h, a), *live)


def _picks_proof(lang: str) -> str | None:
    """Bilan des paris du match sur la saison de test (football/tune.py, « _picks » du tableau de fiabilité)."""
    params = load_params()
    pk = (params.reliability or {}).get("_picks")
    if not pk or not pk[0]:
        return None
    return i18n.UI[lang]["vd_picks_proof"].format(
        season=_season_label((params.meta or {}).get("test")), won=i18n.count(pk[1], lang), n=i18n.count(pk[0], lang),
        rate=i18n.pct(pk[1] / pk[0], lang), ann=i18n.pct(pk[2] / pk[0], lang), odds=i18n.odds(pk[3] / pk[0], lang))


def _verdicts_view(m: dict, lang: str, live: tuple | None = None) -> dict:
    """Les paris du match (au plus 3, cote estimée d'au moins 1,30 : core.verdicts.picks), le premier (le plus sûr)
    mis en avant avec sa preuve (verdicts comparables du passé). Les autres verdicts ne sont plus montrés (27/11/2026).
    live : score en direct du match en cours ; les verdicts déjà joués d'avance portent « Déjà validé / perdu »."""
    t = i18n.UI[lang]
    home, away = m["home"]["name"], m["away"]["name"]
    params = load_params()
    rel = params.reliability
    vs = vd.verdicts(m["markets"])
    chosen = [vs[i] for i in vd.picks(vs)]
    rows = []
    for v in chosen[1:]:
        ans, cls = verdict_answer(v, lang)
        rows.append({"q": verdict_question(v, lang, home, away), "ans": ans, "cls": cls,
                     "pct": i18n.pct(v["p"], lang), "w": round(min(max(v["p"], 0), 1) * 100, 1),
                     "odds": i18n.odds(vd.book_odds(v["p"]), lang),
                     "level": _level(v["p"]), "live": _live_verdict(v, live), "ip": _ip_code(v)})
    top = None
    if chosen:
        best = chosen[0]
        ans, cls = verdict_answer(best, lang)
        rec = vd.record(rel, best)
        if rec:
            proof = t["vd_proof"].format(won=i18n.count(rec[1], lang), n=i18n.count(rec[0], lang),
                                         rate=i18n.pct(rec[1] / rec[0], lang),
                                         season=_season_label((params.meta or {}).get("test")))
        else:
            proof = t["vd_proof_none"].format(pct=i18n.pct(best["p"], lang), miss=max(1, round((1 - best["p"]) * 10)))
        top = {"q": verdict_question(best, lang, home, away), "ans": ans, "cls": cls,
               "pct": i18n.pct(best["p"], lang), "odds": i18n.odds(vd.book_odds(best["p"]), lang),
               "proof": proof, "live": _live_verdict(best, live), "ip": _ip_code(best)}
    counts = m.get("counts") or {}
    counts_txt = None
    if counts.get("corners") and counts.get("cards"):
        counts_txt = t["counts_line"].format(h=i18n.num(counts["corners"][0], lang, 1),
                                             a=i18n.num(counts["corners"][1], lang, 1),
                                             ch=i18n.num(counts["cards"][0], lang, 1),
                                             ca=i18n.num(counts["cards"][1], lang, 1))
    lg = BY_CODE.get(m["league"])
    none_txt = t["counts_none_cup" if lg and lg.category in ("europe", "national") else "counts_none"]
    xg = m.get("xg")
    return {"rows": rows, "top": top, "counts_txt": counts_txt, "partial": bool(counts.get("partial")),
            "no_counts": not counts, "none_txt": none_txt, "picks_proof": _picks_proof(lang),
            # Chance en direct (dans le bloc Premium seulement : la page publique n'a pas ces chiffres)
            "xg": f"{xg[0]},{xg[1]}" if xg and len(xg) == 2 else None, "rho": RHO.get(m["league"], 0.0),
            "ip_proof": _ip_proof(lang) if chosen else None,
            "ip_counts": any(v["key"] in ("co", "ca") for v in chosen)}


def _mot_view(m: dict, lang: str) -> dict | None:
    """« Le mot de Probalis » (core/mot.py) : meilleur angle, risque principal, à éviter, en phrases."""
    t = i18n.UI[lang]
    home, away = m["home"]["name"], m["away"]["name"]
    w = mot.mot(m["markets"])
    team = {"1": home, "2": away}
    out = {}
    a = w["angle"]
    if a:
        ans, _ = verdict_answer(a, lang)
        out["angle"] = t["mot_angle_txt"].format(q=verdict_question(a, lang, home, away), ans=ans,
                                                 pct=i18n.pct(a["p"], lang), o=i18n.odds(vd.book_odds(a["p"]), lang))
    else:
        out["angle"] = t["mot_angle_none"]
    r = w["risk"]
    if r:
        k = "goals_max1" if r["k"] == "goals_max" and r["n"] == 1 else r["k"]
        what = t[f"mot_r_{k}"].format(team=team.get(r.get("side"), ""), n=r.get("n"))
        out["risk"] = t["mot_risk_txt"].format(what=what[:1].upper() + what[1:], pct=i18n.pct(r["p"], lang),
                                               times=_times(r["p"], lang))
    x = w["avoid"]
    if x and x["k"] == "fav":
        out["avoid"] = t["mot_a_fav_coin" if x["p"] >= mot.COIN[0] else "mot_a_fav_low"].format(
            sel=t["home_win"].format(team=team[x["side"]]), pct=i18n.pct(x["p"], lang))
    elif x and x["k"] == "coin":
        q = verdict_question({"fam": x["fam"], "key": x["key"], "line": x["line"], "sel": x["sel"]}, lang, home, away)
        out["avoid"] = t["mot_a_coin"].format(q=q, pct=i18n.pct(x["p"], lang))
    elif x and x["k"] == "score":
        out["avoid"] = t["mot_a_score"].format(score=x["score"], pct=i18n.pct(x["p"], lang))
    params = load_params()
    mt = (params.reliability or {}).get("_mot") or {}
    rk, av = mt.get("risk"), mt.get("avoid")
    if rk and av and rk[0] and av[0]:
        out["proof"] = t["mot_proof"].format(season=_season_label((params.meta or {}).get("test")),
                                             rr=i18n.pct(rk[1] / rk[0], lang), ra=i18n.pct(rk[2] / rk[0], lang),
                                             ar=i18n.pct(av[1] / av[0], lang))
    return out


def _compare_label(key: str, s: str, line, lang: str, home: str, away: str) -> str:
    """Libellé sans ambiguïté dans la liste déroulante (« Victoire Arsenal », « Plus de 2,5 buts »…)."""
    t = i18n.UI[lang]
    base = i18n.selection_label(key, s, line, lang, home, away)
    if key == "1x2":
        return t["draw_long"] if s == "X" else t["home_win"].format(team=base)
    if key == "dnb":
        return f"{base} ({t['dnb_short']})"
    if key == "ou":
        return f"{base} {t['goals_word']}"
    if key == "btts":
        return f"{t['btts_short']}{i18n.JS_COLON[lang]}{base.lower()}"
    if key in ("co", "ca"):
        return i18n.pick_label(key, s, line, lang, home, away)
    return base


def _compare(m: dict, lang: str, best: int) -> dict:
    """Sélections proposées dans « Compare ta cote » : probabilité et cote juste de chacune."""
    home, away = m["home"]["name"], m["away"]["name"]
    groups, items = [], {}
    for key, line in COMPARE_MARKETS:
        mk = _find(m, key, line)
        if not mk:
            continue
        opts = []
        for s, v in mk["sel"].items():
            if not v.get("fair"):
                continue
            sid = f"{key}|{line}|{s}"
            items[sid] = {"p": round(v["p"], 5), "fair": round(v["fair"], 4)}
            opts.append({"id": sid, "label": _compare_label(key, s, line, lang, home, away)})
        groups.append({"title": i18n.market_title(key, line, lang, home, away), "opts": opts})
    return {"groups": groups, "items": items, "default": f"1x2|None|{'1X2'[best]}", "source": m["source"]}


# Numérotation des tours de coupe chez TheSportsDB -> libellé (8es de finale, quarts…)
_KO_ROUNDS = {"200": "final", "150": "sf", "125": "qf", "16": "r16", "32": "r32", "64": "r64"}


def _round_txt(m: dict, lang: str) -> str | None:
    r = str(m.get("round") or "")
    t = i18n.UI[lang]
    lg = BY_CODE.get(m.get("league", ""))
    cup = bool(lg and lg.cup)
    if r == "200":  # TheSportsDB : 200 = finale des coupes
        return t["final"]
    if cup and r in _KO_ROUNDS:
        if r == "32" and lg.category == "europe":
            return t["playoff"]   # Ligue des champions : barrages (16 clubs) avant les 8es
        return t[_KO_ROUNDS[r]]
    if cup and r == "400" and lg.category in ("national", "continental"):
        return t["prelim"]    # TheSportsDB : 400 = tour préliminaire (Coppa Italia, Carabao Cup…)
    if cup and lg.category == "national":
        return t["cup_round"].format(n=int(r)) if r.isdigit() and 0 < int(r) <= 10 else None
    if r.isdigit() and 0 < int(r) <= 50:
        return t["round"].format(n=int(r))
    return None


def _match_view(m: dict, lang: str, info: dict, sections: dict, live: dict | None = None) -> dict:
    lg = BY_CODE[m["league"]]
    t = i18n.UI[lang]
    x12 = _find(m, "1x2")["sel"]
    ou = _find(m, "ou", 2.5)["sel"]
    btts = _find(m, "btts")["sel"]
    ps = [x12[k]["p"] for k in ("1", "X", "2")]
    best = ps.index(max(ps))
    groups = []
    for g in i18n.GROUP_ORDER:
        mks = [_market_view(m, mk, lang) for mk in m["markets"] if mk["group"] == g]
        if mks:
            groups.append({"key": g, "title": t["groups"][g], "markets": mks,
                           "locked": not any(mk["free"] for mk in mks)})
    priced = [dict(e, label=i18n.selection_label(e["key"], e["sel"], e["line"], lang, m["home"]["name"], m["away"]["name"]),
                   market=i18n.market_title(e["key"], e["line"], lang, m["home"]["name"], m["away"]["name"]),
                   pct=i18n.pct(e["p"], lang), fair_txt=i18n.odds(e["fair"], lang), best_txt=i18n.odds(e["best"], lang),
                   margin_txt=i18n.pct(e["margin"], lang), better=e["best"] > e["fair"])
              for e in (m.get("priced") or {}).values()]
    lam, mu = m["xg"]
    badge, dark = _league_badge(m["league"], info)
    ko = datetime.fromisoformat(m["kickoff"])
    has_picks = bool(vd.picks(vd.verdicts(m["markets"])))
    return {
        **m,
        # Liste des matchs : vraies cotes moyennes des bookmakers (None si on ne les a pas) et « Voir les paris » (sans
        # nombre : il change d'un match à l'autre ; « Voir l'analyse » quand le match n'a aucun pari proposé)
        "mk12": _market_1x2(m, lang),
        "see_txt": t["see_picks" if has_picks else "see_analysis"],
        "section": sections.get(m["league"], "others"),
        "league_name": lg.name_fr if lang == "fr" else lg.name_en,
        "country": lg.country_fr if lang == "fr" else lg.country_en,
        "league_logo": _img(badge, "tiny"),
        "league_on_dark": dark,  # logo blanc (coupes UEFA, Eredivisie…) : sur fond foncé
        "round_txt": _round_txt(m, lang),
        "home_crest": _crest(m["home"]), "away_crest": _crest(m["away"]),
        "p1": ps[0], "px": ps[1], "p2": ps[2], "best": best,
        "p1_txt": i18n.pct(ps[0], lang), "px_txt": i18n.pct(ps[1], lang), "p2_txt": i18n.pct(ps[2], lang),
        "over25": i18n.pct(ou["over"]["p"], lang), "btts_yes": i18n.pct(btts["yes"]["p"], lang),
        "xg_home": i18n.dec(lam, lang, 1), "xg_away": i18n.dec(mu, lang, 1), "xg_total": i18n.dec(lam + mu, lang, 1),
        "xg_share": round(100 * lam / (lam + mu), 1) if lam + mu > 0 else 50,
        "xg_txt": f"{i18n.num(lam, lang, 1)} – {i18n.num(mu, lang, 1)}",
        "top_scores": [(s.replace("-", " - "), i18n.pct(p, lang)) for s, p in m["top_score"]],
        "day_short": i18n.day_short(ko, lang), "day_med": i18n.day_med(ko, lang),
        "groups": groups, "priced_view": priced, "n_markets": len(m["markets"]),
        "odds_note": t[{"oddsapi": "odds_note_api", "bsd": "odds_note_bsd"}.get(m.get("odds_src"), "odds_note")],
        "key_markets": _key_markets(m, lang), "compare": _compare(m, lang, best),
        "vd": _verdicts_view(m, lang, (live or {}).get(m["id"])),
        "mot": _mot_view(m, lang),
        "tie": _tie_view(m, lang),
        "why": explain.render(m.get("factors"), lang, m["home"]["name"], m["away"]["name"]),
        "form": _form_view(m, lang),
    }


def _market_1x2(m: dict, lang: str) -> list[str] | None:
    """Cotes 1, X, 2 : moyenne réelle des bookmakers (football-data.co.uk ou The Odds API), jamais une estimation."""
    pr = m.get("priced") or {}
    avg = [(pr.get(f"1x2|None|{s}") or {}).get("avg") for s in ("1", "X", "2")]
    return [i18n.odds(o, lang) for o in avg] if all(avg) else None


def _tie_view(m: dict, lang: str) -> dict | None:
    """Match retour : score de l'aller, ce qu'il faut à chaque club, chances de qualification à la 90e."""
    leg = m.get("leg1")
    if not leg:
        return None
    t = i18n.UI[lang]
    h, a = m["home"]["name"], m["away"]["name"]
    sa, sh = leg["sc"]            # à l'aller, l'équipe à l'extérieur ce soir recevait
    ko = datetime.fromisoformat(m["kickoff"])
    first = t["tie_first"].format(date=_date_short(leg["date"], lang, ko.year), a=a, sa=sa, sh=sh, h=h)
    d = sa - sh                   # avance de l'équipe à l'extérieur ce soir
    if d == 0:
        need = t["tie_level"]
    else:
        lead, other = (a, h) if d > 0 else (h, a)
        n = abs(d)
        need = t["tie_need"].format(lead=lead, other=other, n=_plural(n, t["goal_word"], lang),
                                    n1=_plural(n + 1, t["goal_word"], lang))
    q = leg["q"]
    best = q.index(max(q))
    return {"first": first, "need": need,
            "q": [(i18n.pct(q[0], lang), t["tie_q_team"].format(team=h), best == 0),
                  (i18n.pct(q[1], lang), t["tie_q_x"], best == 1),
                  (i18n.pct(q[2], lang), t["tie_q_team"].format(team=a), best == 2)]}


def _date_short(iso: str, lang: str, ref_year: int) -> str:
    """« 7 nov. » (« 25 avr. 2025 » quand ce n'est pas l'année du match)."""
    d = date.fromisoformat(iso)
    s = f"{d.day} {i18n._MONTHS[lang][d.month - 1]}"  # noqa: SLF001
    return s if d.year == ref_year else f"{s} {d.year}"


def _comp_name(code: str, lang: str) -> str:
    lg = BY_CODE.get(code)
    if lg:
        return lg.name_fr if lang == "fr" else lg.name_en
    return i18n.UI[lang]["form_comp_other"] if code else ""


def _plural(n: int, word: str, lang: str) -> str:
    """« 0 victoire », « 2 victoires » (le français ne met pas de « s » à 0 ou 1) ; « 1 win », « 0 wins »."""
    many = n > 1 if lang == "fr" else n != 1
    return f"{n} {word}{'s' if many else ''}"


# Les deux équipes comparées en barres sur leurs derniers matchs (mise à niveau 2) :
# (clé, taux par match ou compte « 3/5 », mieux = plus grand 1, plus petit -1, ni l'un ni l'autre 0)
DUEL = (("pts", "rate", 1), ("gf", "rate", 1), ("ga", "rate", -1), ("cs", "count", 1), ("btts", "count", 0), ("o25", "count", 0))


def _duel_view(raw: dict, m: dict, lang: str) -> dict:
    t = i18n.UI[lang]
    rows = []
    for k, kind, better in DUEL:
        rate = {s: raw[s][k] / raw[s]["n"] for s in ("home", "away")}
        val = {s: i18n.dec(rate[s], lang, 1) if kind == "rate" else f"{raw[s][k]}/{raw[s]['n']}" for s in ("home", "away")}
        tot = rate["home"] + rate["away"]
        w = 50.0 if tot <= 0 else round(100 * rate["home"] / tot, 1)
        lead = None
        if better and abs(rate["home"] - rate["away"]) > 1e-9:
            lead = "home" if (rate["home"] > rate["away"]) == (better > 0) else "away"
        rows.append({"label": t["duel_" + k], "h": val["home"], "a": val["away"], "w": w, "wa": round(100 - w, 1),
                     "lead": lead, "neutral": not better})
    nh, na = raw["home"]["n"], raw["away"]["n"]
    lead_txt = t["duel_lead"].format(n=nh) if nh == na else \
        t["duel_lead_mixed"].format(nh=nh, na=na, h=m["home"]["name"], a=m["away"]["name"])
    return {"rows": rows, "lead": lead_txt}


def _form_view(m: dict, lang: str) -> dict | None:
    """Forme récente des deux équipes et leurs dernières rencontres (rappel des résultats, gratuit)."""
    f = m.get("form")
    if not f:
        return None
    t = i18n.UI[lang]
    year = int(m["kickoff"][:4])
    teams = []
    raw = {}
    for side in ("home", "away"):
        rows = []
        gf = ga = 0
        st = raw[side] = {"n": 0, "pts": 0, "gf": 0, "ga": 0, "cs": 0, "btts": 0, "o25": 0}
        for r in f.get(side) or []:
            home = bool(r["h"])
            a, b = (r["s"][0], r["s"][1]) if home else (r["s"][1], r["s"][0])
            gf, ga = gf + a, ga + b
            st["n"] += 1
            st["pts"] += {"W": 3, "D": 1}.get(r["r"], 0)
            st["gf"] += a
            st["ga"] += b
            st["cs"] += b == 0
            st["btts"] += a > 0 and b > 0
            st["o25"] += a + b > 2
            sub = " · ".join(x for x in (_date_short(r["d"], lang, year), _comp_name(r.get("c", ""), lang),
                                         t["form_home" if home else "form_away"]) if x)
            rows.append({"r": r["r"], "l": t["form_r_" + r["r"]], "rl": t["form_rl_" + r["r"]], "o": r["o"],
                         "sub": sub, "score": f"{a}-{b}",
                         "tip": f"{t['form_rl_' + r['r']]} {a}-{b} · {r['o']} · {_date_short(r['d'], lang, year)}"})
        team = m[side]
        teams.append({"name": team["name"], "crest": _crest(team), "rows": rows,
                      "chips": list(reversed(rows)),  # pastilles : du plus ancien au plus récent
                      "aria": ", ".join(r["rl"] for r in reversed(rows)),
                      "goals": t["form_goals"].format(gf=gf, ga=ga) if rows else "",
                      "see": t["form_see"].format(n=len(rows))})
    h2h = m.get("h2h") or []
    meetings = []
    wins = {"home": 0, "draw": 0, "away": 0}
    for r in h2h:
        hn, an = (m["home"]["name"], m["away"]["name"]) if r["x"] else (m["away"]["name"], m["home"]["name"])
        wins[r["w"]] += 1
        meetings.append({"date": _date_short(r["d"], lang, year), "home": hn, "away": an,
                         "score": f"{r['s'][0]}-{r['s'][1]}", "comp": _comp_name(r.get("c", ""), lang),
                         "w": r["w"], "hw": r["s"][0] > r["s"][1], "aw": r["s"][1] > r["s"][0]})
    n = len(h2h)
    win_word = "victoire" if lang == "fr" else "win"
    summary = None
    if n:
        summary = {"lead": t["h2h_last1"] if n == 1 else t["h2h_last"].format(n=n),
                   "home": _plural(wins["home"], win_word, lang), "draw": _plural(wins["draw"], t["h2h_draws"], lang),
                   "away": _plural(wins["away"], win_word, lang),
                   "w": [round(100 * wins[k] / n, 1) for k in ("home", "draw", "away")]}
    duel = _duel_view(raw, m, lang) if raw["home"]["n"] and raw["away"]["n"] else None
    return {"teams": teams, "h2h": meetings, "sum": summary, "duel": duel}


def _money(amount: float, cur: str, decimals: int, lang: str) -> str:
    """Prix affiché sans JavaScript (le téléphone le remplace ensuite par celui de son pays)."""
    n = f"{amount:,.{decimals}f}"
    n = n.replace(",", " ").replace(".", ",") if lang == "fr" else n
    sym = {"EUR": "€", "USD": "$", "GBP": "£"}.get(cur)
    if not sym:
        return f"{n} {cur}"
    return f"{n} {sym}" if lang == "fr" else f"{sym}{n}"


def _save_pct(prices: dict, c: dict, plan: str) -> int:
    """Remise par jour d'un pass, par rapport au pass 30 jours (0 si moins de 5 %)."""
    days = prices["plans"]
    n = round((1 - (c[plan] / days[plan]["days"]) / (c["month"] / days["month"]["days"])) * 100)
    return n if n >= 5 else 0


def _save_txt(prices: dict, c: dict, plan: str, lang: str) -> str:
    n = _save_pct(prices, c, plan)
    if not n:
        return ""
    return f"\u2212{n}\u00a0%" if lang == "fr" else f"\u2212{n}%"


def _featured(views: list[dict]) -> tuple[list[dict], str | None]:
    """Candidats « à la une » : la plus belle affiche de chaque championnat, chaque jour.

    Le téléphone choisit ensuite selon le jour et les championnats affichés, en préférant les grands
    championnats et les coupes d'Europe. Sans JavaScript, on montre la plus belle affiche du premier jour.
    """
    best: dict[tuple, dict] = {}
    for v in views:
        k = (v["kickoff"][:10], v["league"])
        if k not in best or (v.get("stature") or 0) > (best[k].get("stature") or 0):
            best[k] = v
    cands = sorted(best.values(), key=lambda v: v["kickoff"])
    if not cands:
        return [], None
    first = [v for v in cands if v["kickoff"][:10] == cands[0]["kickoff"][:10]]
    lead = max([v for v in first if v["section"] in ("popular", "europe")] or first, key=lambda v: v.get("stature") or 0)
    return cands, lead["id"]


# --- Paris du jour, historique, ticket -------------------------------------------------------------------

def _mini_match(mt: dict, lang: str, slugs: set) -> dict:
    """Ce qu'il faut pour afficher un match dans une liste de paris (aussi pour les matchs déjà joués)."""
    ko = datetime.fromisoformat(mt["kickoff"])
    lg = BY_CODE.get(mt["league"])
    return {"slug": mt["slug"] if mt["slug"] in slugs else None, "kickoff": mt["kickoff"],
            "home": mt["home"]["name"], "away": mt["away"]["name"],
            "home_crest": _crest(mt["home"]), "away_crest": _crest(mt["away"]),
            "day_short": i18n.day_short(ko, lang), "score": mt.get("score"), "void": mt.get("void"),
            "live": bool(mt.get("live")) and not mt.get("score") and not mt.get("void"),  # match en cours
            "league_name": (lg.name_fr if lang == "fr" else lg.name_en) if lg else ""}


def _times(p: float, lang: str) -> str:
    return i18n.UI[lang]["times_ten"].format(n=max(1, min(9, round(p * 10))))


def _pick_view(c: dict, mt: dict, lang: str, slugs: set, why: dict | None = None) -> dict:
    home, away = mt["home"]["name"], mt["away"]["name"]
    p = c["p"]
    shown = min(p, 0.99)  # jamais « 100 % » : rien n'est certain
    label = i18n.pick_label(c["key"], c["sel"], c["line"], lang, home, away)
    market = i18n.market_title(c["key"], c["line"], lang, home, away)
    mm = _mini_match(mt, lang, slugs)
    return {"id": c["id"], "label": label, "market": market, "p": p, "pct": i18n.pct(shown, lang),
            "dash": f"{RING * shown:.1f} {RING:.1f}", "fair": i18n.odds(c["fair"], lang),
            "book": i18n.odds(picks.book_odds(c["fair"]), lang), "times": _times(p, lang),
            "res": c.get("res"), "match": mm, "why": None if c.get("res") else (why or {}).get(c["mid"]),
            "add": {"id": c["id"], "mid": c["mid"], "key": c["key"], "line": c["line"], "sel": c["sel"], "p": p,
                    "fair": c["fair"], "l": label, "m": market, "h": home, "a": away, "ko": mt["kickoff"],
                    "s": mm["slug"]}}


def _coupon_view(cp: dict, ms: dict, lang: str, slugs: set, pv=None) -> dict:
    """pv : vue d'un pari du sport (celle du foot par défaut ; basket : basket_site.pick_view)."""
    t = i18n.UI[lang]
    legs = [(pv or _pick_view)(c, ms[c["mid"]], lang, slugs) for c in cp["legs"]]
    p = min(cp["p"], 0.99)
    # Coupon dévoilé seulement quand chacun de ses paris est réglé : un coupon déjà perdu ne montre pas
    # les paris de ses matchs encore à jouer (réservés au Premium).
    return {"target": cp["target"], "n": len(legs), "legs": legs, "res": history.coupon_shown(cp),
            "title": t["coupon_target"].format(n=cp["target"]),
            "meta": t["coupon_meta"].format(n=len(legs), p=i18n.pct(p, lang)), "times": _times(p, lang),
            "book": i18n.odds(cp["book"], lang), "fair": t["coupon_fair"].format(o=i18n.odds(cp["fair"], lang)),
            "add": [leg["add"] for leg in legs] if all(leg["add"] for leg in legs) else None}


def _day_view(day: str, e: dict, lang: str, slugs: set, why: dict | None = None, fams: bool = False, pv=None,
              filters: dict | None = None) -> dict:
    """fams : avec les listes des filtres par type (onglet Paris) ; None pour un jour d'avant les filtres.
    pv : vue d'un pari du sport (foot par défaut). Les jours du basket ont la même forme que ceux du foot."""
    pv = pv or _pick_view
    ms = e.get("matches", {})
    tiers = {tier: [pv(c, ms[c["mid"]], lang, slugs, why) for c in e.get("tiers", {}).get(tier, [])]
             for tier in picks.TIERS}
    coupons = [_coupon_view(cp, ms, lang, slugs, pv) for cp in e.get("coupons", [])]
    fam = None
    if fams and "fam" in e:  # listes par type (Premium) : filtre -> niveau -> cartes
        fam = {f: {tier: [pv(c, ms[c["mid"]], lang, slugs, why) for c in (e["fam"].get(f) or {}).get(tier, [])]
                   for tier in picks.TIERS} for f in (filters or picks.FILTERS)}
    d = date.fromisoformat(day)
    return {"key": day, "label": i18n.day_med(d, lang), "wd": i18n.weekday_short(d, lang), "dnum": d.day,
            "tiers": tiers, "coupons": coupons, "fam": fam, "empty": not any(tiers.values())}


def _paris_days(hist: dict, today: str, lang: str, slugs: set, horizon: int = 7, why: dict | None = None,
                pv=None, filters: dict | None = None) -> list[dict]:
    """Jours affichés dans l'onglet Paris : aujourd'hui (liste figée) et les jours suivants."""
    last = (date.fromisoformat(today) + timedelta(days=horizon)).isoformat()
    return [_day_view(day, e, lang, slugs, why, fams=True, pv=pv, filters=filters)
            for day, e in sorted(hist.get("days", {}).items())
            if today <= day <= last and (any(e.get("tiers", {}).values()) or e.get("coupons"))]


def _tops_today(days: list[dict], today: str) -> list[tuple[str, dict]]:
    """Colonne de droite de la page Matchs (ordinateur) : le n° 1 de chaque niveau du jour (offert à tout compte connecté)."""
    d = next((d for d in days if d.get("key") == today), None)
    if not d or d.get("empty"):
        return []
    return [(k, d["tiers"][k][0]) for k in picks.TIERS if d.get("tiers", {}).get(k)]


TIX_C = 2 * math.pi * 34   # tour complet de la jauge des tickets de l'accueil (rayon 34)


def _tix_dash(p: float) -> str:
    return f"{TIX_C * min(p, 0.99):.1f} 999"


def _tickets_foot(tops: list[tuple[str, dict]], lang: str) -> list[dict]:
    """Tickets de l'accueil (23/12/2026) : le n° 1 de chaque niveau du jour (offert à tout compte connecté)."""
    t = i18n.UI[lang]
    out = []
    for k, e in tops:
        m = e["match"]
        if not m.get("slug"):
            continue
        out.append({"tag": t["tier_" + k], "league": m["league_name"], "slug": m["slug"], "kickoff": m["kickoff"],
                    "home": m["home"], "away": m["away"], "home_crest": m["home_crest"], "away_crest": m["away_crest"],
                    "label": e["label"], "pct": e["pct"], "dash": _tix_dash(e["p"]), "fair": e["fair"],
                    "res": e["res"], "free": True})
    return out


def _forme(hist: dict, today: str, lang: str, sport: str = "foot") -> dict | None:
    """« Notre forme · 7 jours » (accueil, 23/12/2026) : un point par pari « Prudent » réglé des 7 jours avant
    aujourd'hui, la réussite et ce qu'on avait annoncé. Rien s'il y a moins de 3 paris réglés.
    sport : « basket » lit l'historique du basket (mêmes jours, même forme), avec sa propre légende."""
    t = i18n.UI[lang]
    pre = "" if sport == "foot" else "bk_"
    td = date.fromisoformat(today)
    days, empty, i = [], [], 0
    for k in range(7, 0, -1):
        d = td - timedelta(days=k)
        e = (hist.get("days") or {}).get(d.isoformat()) or {}
        lst = [c for c in (e.get("tiers") or {}).get("safe", []) if c.get("res") in ("won", "lost")]
        if not lst:
            # jour sans pari réglé : dit en clair sous les points (25/12/2026 : « il n'y a pas la journée d'hier »)
            if not any(c.get("res") not in ("won", "lost") for c in (e.get("tiers") or {}).get("safe", [])):
                empty.append(d)
            continue
        dots = []
        for c in lst:
            dots.append({"lost": c["res"] == "lost", "i": i})
            i += 1
        days.append({"d": d, "label": i18n.day_med(d, lang), "dots": dots,
                     "won": sum(1 for c in lst if c["res"] == "won"), "n": len(lst), "p": sum(c["p"] for c in lst)})
    n = sum(x["n"] for x in days)
    if n < 3:
        return None
    won = sum(x["won"] for x in days)
    rate, ann = won / n, sum(x["p"] for x in days) / n
    diff = rate - ann
    key = ("forme_above" if diff >= 0.02 else "forme_near" if diff > -0.02
           else "forme_below" if diff > -0.10 else "forme_far_below")
    r = i18n.pct(rate, lang)
    # Toujours les 7 jours entiers jusqu'à hier, même quand le premier ou le dernier n'a pas de pari
    cap = t[pre + "forme_cap"].format(a=i18n.day_med(td - timedelta(days=7), lang),
                                      b=i18n.day_med(td - timedelta(days=1), lang)).replace("..", ".")
    if len(empty) == 1 or (empty and empty[-1] == td - timedelta(days=1) and len(empty) <= 2):
        cap += " " + t["forme_none"].format(d=i18n.join_and([i18n.day_med(d, lang) for d in empty], lang))
    elif empty:
        cap += " " + t["forme_none_n"].format(n=len(empty))
    return {"won": won, "n": n, "rate": t["forme_rate"].format(r=r), "verdict": t[key].format(a=i18n.pct(ann, lang)),
            "cap": cap, "aria": t["forme_aria"].format(won=won, n=n, r=r), "days": days}


def _video_tix(pdays: list[dict], today: str, soon: datetime, sport: str) -> list[dict]:
    """Matchs des tickets du jour d'un sport (n° 1 de chaque niveau), sans leur pari ; un match qui porte plusieurs
    niveaux ne fait qu'une carte. Seulement les matchs qui commencent après « soon »."""
    tix, by_mid = [], {}
    for k, e in _tops_today(pdays, today):
        m = e["match"]
        if datetime.fromisoformat(m["kickoff"]) < soon:
            continue
        mid = e["id"].split("|")[0]
        if mid in by_mid:
            by_mid[mid]["tiers"].append(k)
            continue
        x = {"sport": sport, "mid": mid, "tiers": [k], "league": m["league_name"], "kickoff": m["kickoff"], "home": m["home"],
             "away": m["away"], "home_crest": m["home_crest"], "away_crest": m["away_crest"]}
        by_mid[mid] = x
        tix.append(x)
    return tix


def _video_proof(hist: dict, today: str, lang: str, slugs: set, pv=None) -> dict | None:
    """Les paris « Prudent » du dernier jour réglé en entier (avant aujourd'hui), pour la scène « preuve » de la vidéo :
    au moins deux réglés, aucun encore en attente. pv : vue d'un pari du sport (basket : basket_site.pick_view)."""
    days = hist.get("days") or {}
    for day in sorted((d for d, e in days.items() if d < today and e.get("frozen")), reverse=True):
        v = _day_view(day, days[day], lang, slugs, pv=pv)
        allp = v["tiers"].get("safe", [])
        lst = [c for c in allp if c["res"] in ("won", "lost")]
        if len(lst) >= 2 and all(c["res"] in ("won", "lost", "void") for c in allp):  # jour entièrement réglé
            return {"day": day, "won": sum(1 for c in lst if c["res"] == "won"), "n": len(lst),
                    "picks": [{"label": c["label"], "home": c["match"]["home"], "away": c["match"]["away"],
                               "home_crest": c["match"]["home_crest"], "away_crest": c["match"]["away_crest"],
                               "score": c["match"]["score"], "pct": c["pct"], "res": c["res"]} for c in lst]}
    return None


def _video_data(hist: dict, today: str, lang: str, slugs: set, pdays: list[dict], forme: dict | None,
                views: list[dict], bdata: dict, now: datetime, bhist: dict | None = None) -> dict:
    """Données de la vidéo du jour (23/12/2026, choix « preuve + mystère ») : les paris « Prudent » du dernier jour
    réglé en entier, notre forme, puis les matchs des tickets du jour SANS leur pari (réservé aux comptes, comme sur
    la vitrine). Écrit dans data/cache, jamais publié tel quel : la vidéo est fabriquée juste après.
    Du 26/12/2026 au 8/1/2027 (probalis/video/window.py), les tickets portent aussi leurs paris et leurs raisons, et
    « yday » donne le résultat des choix de la vidéo d'hier."""
    proof = _video_proof(hist, today, lang, slugs)
    # Basket (23/12/2026) : son bilan aussi, dans une deuxième scène « preuve » juste après celle du foot
    proof_bk = _video_proof(bhist or {}, today, lang, set(), pv=basket_site.pick_view)
    soon = now + timedelta(minutes=30)  # la vidéo ne montre que des matchs encore à jouer
    tix = _video_tix(pdays, today, soon, "foot")
    bviews = [basket_site.match_view(m, lang) for m in bdata.get("matches") or [] if m["league"] in basket_site.BY_CODE]
    if bhist:  # basket (23/12/2026) : le n° 1 de chaque niveau du jour, comme le foot
        tix += _video_tix(_paris_days(bhist, today, lang, set(), pv=basket_site.pick_view), today, soon, "basket")
    fm = None
    if forme:
        fm = {k: forme[k] for k in ("won", "n", "rate", "verdict")}
        fm["ann"] = sum(x["p"] for x in forme["days"]) / forme["n"]
        fm["days"] = [{"d": x["d"].isoformat(), "won": x["won"], "n": x["n"], "lost": [dt["lost"] for dt in x["dots"]]}
                      for x in forme["days"]]
    # Vidéo « stats » (25/12/2026, règles TikTok sur les jeux d'argent) : pour chaque match, qui peut gagner (en %) et
    # les faits de l'analyse (buts ou points attendus, attaque, défense, forme, bilan), jamais le pari.
    fv = {v["id"]: v for v in views}
    bv = {v["id"]: v for v in bviews}
    braw = {m["id"]: m for m in bdata.get("matches") or []}
    for x in tix:
        mid = x.get("mid")
        if x["sport"] == "foot" and mid in fv:
            v = fv[mid]
            fo = v.get("form") or {}
            x["probs"] = {"p1": v["p1"], "px": v["px"], "p2": v["p2"]}
            x["facts"] = {"xg": v.get("xg"), "factors": v.get("factors") or [],
                          "form": {"h": [y.get("r") for y in fo.get("home") or []],
                                   "a": [y.get("r") for y in fo.get("away") or []]}}
        elif x["sport"] == "basket" and mid in bv:
            v, m = bv[mid], braw.get(mid) or bv[mid]
            x["probs"] = {"p1": v["p1"], "p2": v["p2"]}
            x["facts"] = {"expect": m.get("expect"), "record": {"h": m["home"].get("record"), "a": m["away"].get("record")},
                          "form": {"h": [y.get("res") for y in m["home"].get("form") or []],
                                   "a": [y.get("res") for y in m["away"].get("form") or []]}}
    # Du 26/12/2026 au 8/1/2027 (probalis/video/window.py) : la vidéo dit les pronostics du jour en clair. Chaque
    # match reçoit ses paris (n° 1 de chaque niveau qu'il porte), leur chance et les faits de l'analyse d'où la vidéo
    # tire ses raisons (facteurs du moteur, buts attendus, forme ; basket : points attendus, bilan, forme).
    from ..video.window import unlocked  # noqa: PLC0415
    if unlocked(today):
        fview = {v["id"]: v for v in views}
        bmatch = {m["id"]: m for m in bdata.get("matches") or []}

        def _facts(sport: str, mid: str) -> dict | None:
            if sport == "foot":
                m = fview.get(mid)
                if not m:
                    return None
                fo = m.get("form") or {}
                return {"xg": m.get("xg"), "factors": m.get("factors") or [], "conf": m.get("confidence"),
                        "form": {"h": [x.get("r") for x in fo.get("home") or []],
                                 "a": [x.get("r") for x in fo.get("away") or []]},
                        "why": [w["text"] for w in (m.get("why") or [])[:3]]}
            m = bmatch.get(mid)
            if not m:
                return None
            return {"expect": m.get("expect"), "record": {"h": m["home"].get("record"), "a": m["away"].get("record")},
                    "form": {"h": [x.get("res") for x in m["home"].get("form") or []],
                             "a": [x.get("res") for x in m["away"].get("form") or []]}}

        bp = _paris_days(bhist, today, lang, set(), pv=basket_site.pick_view) if bhist else []
        for sport, days in (("foot", pdays), ("basket", bp)):
            for k, e in _tops_today(days, today):
                mm = e["match"]
                x = next((t for t in tix if t["sport"] == sport and t["home"] == mm["home"] and t["away"] == mm["away"]
                          and t["kickoff"] == mm["kickoff"]), None)
                if x is None:  # match déjà commencé : pas dans la vidéo
                    continue
                a = e.get("add") or {}
                x.setdefault("picks", []).append({"id": e["id"], "tier": k, "label": e["label"], "market": e["market"], "p": e["p"],
                                                  "pct": e["pct"], "key": a.get("key"), "sel": a.get("sel"),
                                                  "line": a.get("line")})
                if "facts" not in x:
                    x["facts"] = _facts(sport, e["id"].split("|")[0])
    # « Hier, nous avons fait ceci » (choix du porteur du projet, 25/12/2026) : les choix qu'a montrés la vidéo d'hier
    # (n° 1 de chaque niveau, foot puis basket) avec leur résultat ; la vidéo garde ceux qu'elle avait vraiment dits
    # (liste « shown » de data/cache/video/<hier>/jour.json).
    yday = []
    yd = (date.fromisoformat(today) - timedelta(days=1)).isoformat()
    if unlocked(yd):
        for sport, h, pv in (("foot", hist, None), ("basket", bhist or {}, basket_site.pick_view)):
            e = (h.get("days") or {}).get(yd)
            if not e:
                continue
            v = _day_view(yd, e, lang, slugs if sport == "foot" else set(), pv=pv)
            for k in picks.TIERS:
                if not v["tiers"].get(k):
                    continue
                c = v["tiers"][k][0]
                yday.append({"id": c["id"], "sport": sport, "tier": k, "label": c["label"], "pct": c["pct"],
                             "res": c["res"], "home": c["match"]["home"], "away": c["match"]["away"],
                             "home_crest": c["match"]["home_crest"], "away_crest": c["match"]["away_crest"],
                             "score": c["match"].get("score")})
    return {"lang": lang, "today": today, "built": now.isoformat(), "proof": proof, "proof_bk": proof_bk, "forme": fm,
            "tickets": tix, "unlocked": unlocked(today), "yday": {"day": yd, "picks": yday} if yday else None,
            "n_foot": sum(1 for v in views if picks.day_key(v["kickoff"]) == today),
            "n_basket": sum(1 for v in bviews if picks.day_key(v["kickoff"]) == today)}


def _why_map(matches: list[dict], lang: str) -> dict:
    """Raison principale de chaque match (premier « pourquoi » du moteur)."""
    out = {}
    for m in matches:
        r = explain.render(m.get("factors"), lang, m["home"]["name"], m["away"]["name"])
        if r:
            out[m["id"]] = r[0]["text"]
    return out


def _yesterday(hist: dict, today: str, lang: str) -> dict | None:
    """Bilan des paris du jour d'hier (onglet Paris)."""
    day = (date.fromisoformat(today) - timedelta(days=1)).isoformat()
    e = (hist.get("days") or {}).get(day)
    if not e:
        return None
    res = [c.get("res") for lst in (e.get("tiers") or {}).values() for c in lst]
    done = [r for r in res if r in ("won", "lost")]
    if not done:
        return None
    won = sum(1 for r in done if r == "won")
    t = i18n.UI[lang]
    return {"txt": t["yesterday_line"].format(won=won, n=len(done), rate=i18n.pct(won / len(done), lang)),
            "wait": len(res) - len(done) - sum(1 for r in res if r == "void"), "rate": won / len(done),
            "label": i18n.day_med(date.fromisoformat(day), lang)}


def _reliability(lang: str) -> dict:
    """Chiffres de la carte « fiabilité » de l'onglet Paris, tirés du test du moteur (saison jamais vue)."""
    p = load_params()
    meta = p.meta or {}
    # Depuis le 27/11/2026 : bilan des paris du match (ceux de la fiche), plus celui de l'ancien « le plus sûr »
    b = (p.reliability or {}).get("_picks") or [0, 0, 0]
    n = (meta.get("matches") or {}).get("test") or b[0]
    out = {"n": i18n.count(n, lang) if n else None, "season": _season_label(meta.get("test"))}
    if b[0]:
        out["best"] = i18n.pct(b[1] / b[0], lang)
        out["best_ann"] = i18n.pct(b[2] / b[0], lang)
    return out


def _rate_view(r: dict, lang: str) -> dict:
    return {**r, "rate_txt": i18n.pct(r["rate"], lang) if r["rate"] is not None else "—",
            "announced_txt": i18n.pct(r["announced"], lang) if r["announced"] is not None else "—"}


# Réussite de l'Historique par période (mise à niveau 3) : hier, les 7 et 30 derniers jours (aujourd'hui compris),
# depuis le début. Seuls les paris réglés comptent.
PERIODS = (("yday", 1), ("d7", 7), ("d30", 30), ("all", None))


def _period(days: dict, today: str, key: str, n: int | None, lang: str, since: str | None,
            filters: dict | None = None) -> dict:
    t = i18n.UI[lang]
    td = date.fromisoformat(today)
    if n is None:
        sub, rng = days, (t["hist_since"].format(d=since) if since else None)
    elif key == "yday":
        y = td - timedelta(days=1)
        sub, rng = {d: e for d, e in days.items() if d == y.isoformat()}, i18n.day_med(y, lang)
    else:
        a = td - timedelta(days=n - 1)
        sub = {d: e for d, e in days.items() if a.isoformat() <= d <= today}
        rng = t["per_range"].format(a=i18n.day_med(a, lang), b=i18n.day_med(td, lang))
    s = history.summary(sub, filters)
    return {"key": key, "label": t["per_" + key], "range": rng, "short": n is not None and n <= 7,
            "tiers": [{"key": k, "name": t["tier_" + k], **_rate_view(r, lang)} for k, r in s["tiers"].items()],
            "coupons": [{"target": k, "title": t["coupon_target"].format(n=k), **_rate_view(r, lang)}
                        for k, r in s["coupons"].items()],
            "fams": [{"key": f, "name": t["fam_" + f], **_rate_view(r, lang)} for f, r in s["fams"].items()],
            "settled": sum(r["n"] for r in s["tiers"].values())}


def _history_view(hist: dict, today: str, lang: str, slugs: set, n_days: int = 30, pv=None,
                  filters: dict | None = None) -> dict:
    t = i18n.UI[lang]
    s = history.summary(hist.get("days", {}), filters)
    frozen = sorted((d for d, e in hist.get("days", {}).items()
                     if e.get("frozen") and (any((e.get("tiers") or {}).values()) or e.get("coupons"))), reverse=True)
    days = []
    for day in frozen[:n_days]:
        v = _day_view(day, hist["days"][day], lang, slugs, pv=pv)
        items = [c for lst in v["tiers"].values() for c in lst]
        v["won"] = sum(1 for c in items if c["res"] == "won")
        v["lost"] = sum(1 for c in items if c["res"] == "lost")
        v["wait"] = sum(1 for c in items if not c["res"])
        v["is_today"] = day == today
        v["old_engine"] = "eng" not in hist["days"][day] and bool(items)
        days.append(v)
    since = i18n.day_med(date.fromisoformat(frozen[-1]), lang) if frozen else None
    return {"tiers": [{"key": k, "name": t["tier_" + k], **_rate_view(r, lang)} for k, r in s["tiers"].items()],
            "coupons": [{"target": k, "title": t["coupon_target"].format(n=k), **_rate_view(r, lang)}
                        for k, r in s["coupons"].items()],
            "periods": [_period(hist.get("days", {}), today, k, n, lang, since, filters) for k, n in PERIODS],
            "has_fam": s["has_fam"], "days": days, "since": since,
            "settled": sum(r["n"] for r in s["tiers"].values())}


PAST_DAYS = 3   # matchs terminés qui gardent leur page (aujourd'hui, hier, avant-hier) ; plus vieux : page 404


def _an_rows(rec: dict, lang: str, home: str, away: str) -> list[dict]:
    """Verdicts d'une analyse enregistrée : ses paris du match (depuis le 27/11/2026), sinon tous ses verdicts."""
    vs = rec.get("v", [])
    res = rec.get("r") or [None] * len(vs)
    rows = []
    for i in history.shown(rec):
        if i >= len(vs):
            continue
        d, r = vs[i], (res[i] if i < len(res) else None)
        v = history.verdict_of(d)
        ans, cls = verdict_answer(v, lang)
        rows.append({"q": verdict_question(v, lang, home, away), "ans": ans, "cls": cls, "pct": i18n.pct(v["p"], lang),
                     "res": "open" if v["open"] and r in ("won", "lost") else r, "best": i == rec.get("b"),
                     "open": v["open"], "k": v["key"],
                     "odds": i18n.odds(vd.book_odds(v["p"]), lang) if "pk" in rec else None})
    return rows


def _an_match(e: dict, mid: str, rec: dict, lang: str, links: set) -> dict:
    """Un match terminé de l'historique des analyses : score, le plus sûr, et ses verdicts justes / faux."""
    mt = e["matches"][mid]
    mm = _mini_match(mt, lang, links)
    rows = _an_rows(rec, lang, mm["home"], mm["away"])
    done = [r for r in rows if r["res"] in ("won", "lost")]
    best = next((r for r in rows if r["best"]), None)
    status = "void" if mt.get("void") else ("done" if mt.get("score") else ("live" if mm["live"] else "wait"))
    if status == "live":  # match en cours : seulement les verdicts déjà joués d'avance (les autres restent Premium)
        rows = [r for r in rows if r["res"] in ("won", "lost")]
        done = rows
        best = next((r for r in rows if r["best"]), None)
    return {**mm, "id": mid, "league": mt["league"], "rows": rows, "best": best, "status": status,
            "ok": sum(1 for r in done if r["res"] == "won"), "n": len(done),
            "nv": any(r["res"] == history.NV for r in rows),
            # Match fini, corners ou cartons pas encore publiés (ESPN ~2 h, football-data 2 à 4 jours) : on l'explique
            "wait_st": status == "done" and any(r["res"] is None and r["k"] in ("co", "ca") for r in rows),
            "score_txt": f"{mt['score'][0]} - {mt['score'][1]}" if mt.get("score") else None,
            "x": [i18n.pct(p, lang) for p in rec.get("x") or []], "ts": (rec.get("ts") or "").replace("-", " - "),
            "st": mt.get("st"), "eng_old": rec.get("eng") == "v1", "picks": "pk" in rec}


def _an_sum_txt(s: dict, lang: str) -> dict:
    t = i18n.UI[lang]
    out = {"n": s["n"], "won": s["won"], "rate": s["won"] / s["n"] if s["n"] else None}
    out["txt"] = t["ha_day"].format(won=i18n.num(s["won"], lang, 0), n=i18n.num(s["n"], lang, 0),
                                    rate=i18n.pct(out["rate"], lang), ann=i18n.pct(s["ann"], lang)) if s["n"] else None
    out["best"] = t["ha_best"].format(won=s["bw"], n=s["bn"], rate=i18n.pct(s["bw"] / s["bn"], lang)) if s["bn"] else None
    out["rate_txt"] = i18n.pct(out["rate"], lang) if out["rate"] is not None else "—"
    return out


def _analyses_view(hist: dict, now: datetime, lang: str, links: set) -> dict:
    """Onglets Aujourd'hui (matchs déjà finis) / Hier / Avant-hier / 7 derniers jours."""
    t = i18n.UI[lang]
    days = hist.get("days") or {}
    td = date.fromisoformat(picks.day_key(now))
    order = {lg.code: i for i, lg in enumerate(LEAGUES)}
    tabs = []
    for off, label in ((0, t["tk_today"]), (1, t["ha_yesterday"]), (2, t["ha_before"])):
        d = td - timedelta(days=off)
        e = days.get(d.isoformat()) or {}
        ms = e.get("matches") or {}
        shown = {mid: rec for mid, rec in (e.get("an") or {}).items()
                 if history.match_over(ms.get(mid) or {}, now) or history.live_decided(ms.get(mid) or {}, rec)}
        if off == 0 and not shown:
            continue
        items = sorted((_an_match(e, mid, rec, lang, links) for mid, rec in shown.items()),
                       key=lambda x: (order.get(x["league"], 99), x["kickoff"]))
        leagues = []
        for it in items:
            if not leagues or leagues[-1]["code"] != it["league"]:
                leagues.append({"code": it["league"], "name": it["league_name"], "matches": []})
            leagues[-1]["matches"].append(it)
        s = history.an_stats({"an": shown})
        tabs.append({"key": f"d{off}", "label": label, "date": i18n.day_med(d, lang), "leagues": leagues,
                     "n_matches": len(items), "sum": _an_sum_txt(s, lang), "old": bool(e) and "an" not in e})
    week, tot = [], {"n": 0, "won": 0, "ann": 0.0, "bn": 0, "bw": 0}
    for off in range(1, 8):
        d = td - timedelta(days=off)
        e = days.get(d.isoformat())
        if not e:
            continue
        s = history.an_stats(e)
        if not s["n"] and "an" not in e and "an_sum" not in e:
            week.append({"label": i18n.day_med(d, lang), "old": True})
            continue
        for k in ("n", "won", "bn", "bw"):
            tot[k] += s[k]
        tot["ann"] += (s["ann"] or 0) * s["n"]
        week.append({"label": i18n.day_med(d, lang), "old": False, **_an_sum_txt(s, lang), "m": s.get("m", 0)})
    tot["ann"] = tot["ann"] / tot["n"] if tot["n"] else None
    return {"tabs": tabs, "week": week, "week_sum": _an_sum_txt(tot, lang)}


def past_matches(hist: dict, now: datetime, live: set) -> list[tuple[dict, str, dict]]:
    """(jour, id, analyse) des matchs terminés des PAST_DAYS derniers jours qui n'ont plus de fiche à jour."""
    td = date.fromisoformat(picks.day_key(now))
    out = []
    for off in range(PAST_DAYS):
        e = (hist.get("days") or {}).get((td - timedelta(days=off)).isoformat()) or {}
        for mid, rec in (e.get("an") or {}).items():
            mt = (e.get("matches") or {}).get(mid) or {}
            if mt.get("slug") and mt["slug"] not in live and history.match_over(mt, now):
                out.append((e, mid, rec))
    return out


def _past_view(e: dict, mid: str, rec: dict, lang: str, links: set) -> dict:
    v = _an_match(e, mid, rec, lang, links)
    mt = e["matches"][mid]
    lg = BY_CODE.get(mt["league"])
    ko = datetime.fromisoformat(mt["kickoff"])
    t = i18n.UI[lang]
    st = mt.get("st") or {}
    stats = []
    if st.get("corners"):
        stats.append(f"{st['corners'][0]} – {st['corners'][1]} {t['corners_word']}")
    if st.get("cards"):
        stats.append(f"{st['cards'][0]} – {st['cards'][1]} {t['cards_word']}")
    return {**v, "slug": mt["slug"], "day_med": i18n.day_med(ko, lang), "stats": " · ".join(stats),
            "espn": "/".join(mt["espn"]) if mt.get("espn") else None, "kickoff": mt["kickoff"],
            "league_name": (lg.name_fr if lang == "fr" else lg.name_en) if lg else ""}


def _ticket_data(matches: list[dict], lang: str, now: datetime) -> dict:
    """Matchs à venir et leurs paris classiques, pour le constructeur de coupons (chargé à la demande)."""
    out = []
    for m in sorted(matches, key=lambda m: m["kickoff"]):
        lg = BY_CODE.get(m["league"])
        if not lg or datetime.fromisoformat(m["kickoff"]) <= now:
            continue
        home, away = m["home"]["name"], m["away"]["name"]
        hc, ac = _crest(m["home"]), _crest(m["away"])
        out.append({"id": m["id"], "s": m["slug"], "k": m["kickoff"], "d": picks.day_key(m["kickoff"]),
                    "lg": lg.name_fr if lang == "fr" else lg.name_en, "lc": m["league"], "h": home, "a": away,
                    "hc": [hc["initials"], hc["color"], hc["img"]], "ac": [ac["initials"], ac["color"], ac["img"]],
                    "q": m.get("confidence"), "e": 1 if picks.eligible(m) else 0,
                    "c": [[c["key"], c["line"], c["sel"], c["p"], c["fair"],
                           i18n.pick_label(c["key"], c["sel"], c["line"], lang, home, away),
                           i18n.market_title(c["key"], c["line"], lang, home, away)]
                          for c in picks.candidates(m, counts=True)]})
    return {"built": now.isoformat(timespec="seconds"), "margin": picks.BOOK_MARGIN,
            "tiers": {k: list(v) for k, v in picks.TIERS.items()}, "matches": out}


def _push_logo(team: dict) -> str | None:
    """Logos avec pastille d'une équipe, pour les notifications (« /logos/<nom>-n1 »), ou None."""
    return LOGOS.push_base(_team_badge(team)) if LOGOS is not None else None


RESULTS_DAYS = 21  # jours de scores publiés pour le carnet « Mes paris »


def _results_data(hist: dict, now: datetime, bhist: dict | None = None) -> dict:
    """Scores des matchs finis des RESULTS_DAYS derniers jours, pour régler les coupons du carnet « Mes paris » dans
    l'appli du membre (public : les scores le sont, et l'historique les publie déjà). « m » : n° du match -> [buts
    domicile, buts extérieur, corners domicile, corners extérieur, cartons domicile, cartons extérieur] (corners et
    cartons : None tant qu'on ne les connaît pas) ; « v » : matchs reportés ou annulés (paris remboursés) ; « n » :
    matchs dont les corners et cartons ne seront jamais connus (« non vérifiables »)."""
    lo = picks.day_key(now - timedelta(days=RESULTS_DAYS))
    m, v, n = {}, [], []
    for day, e in sorted((hist.get("days") or {}).items()):
        if day < lo:
            continue
        for mid, mt in (e.get("matches") or {}).items():
            if mt.get("void"):
                v.append(mid)
                continue
            sc = mt.get("score")
            if not sc:
                continue
            st = mt.get("st") or {}
            co, ca = st.get("corners") or [None, None], st.get("cards") or [None, None]
            m[mid] = [int(sc[0]), int(sc[1]), co[0], co[1], ca[0], ca[1]]
            if mt.get("nost"):
                n.append(mid)
    b = {}  # basket (23/12/2026) : [points domicile, points extérieur, 1re mi-temps domicile, 1re mi-temps extérieur]
    for mid, rec in ((bhist or {}).get("matches") or {}).items():
        if rec.get("kickoff", "")[:10] < lo:
            continue
        if rec.get("void"):
            v.append(mid)
        elif rec.get("score"):
            g = BGame(rec["league"], mid, rec["kickoff"], 0, "", rec["home"], rec["away"], played=True,
                      hs=rec["score"][0], as_=rec["score"][1], hq=rec.get("hq") or [], aq=rec.get("aq") or [])
            half = g.half
            b[mid] = [int(g.hs), int(g.as_), half[0] if half else None, half[1] if half else None]
    return {"built": now.isoformat(timespec="seconds"), "m": m, "b": b, "v": sorted(set(v)), "n": sorted(set(n))}


ALERTS_WINDOW = (4, 30)  # heures : des matchs commencés il y a 4 h au plus à ceux qui commencent dans 30 h


def _alerts_data(matches: list[dict], refs: dict, now: datetime) -> dict:
    """Matchs reliés à ESPN, pour les alertes (équipes suivies, championnats favoris, cloches ; fonction « alerts » de
    Supabase, chaque minute :
    supabase/functions/alerts/core.mjs). Dans le dossier protégé, servi à cette seule fonction (guard.js) : le pari
    le plus sûr et les paris du match sont Premium. Noms d'équipe tels que l'appli les affiche (« Suivre »). Pour les
    notifications : nom de la compétition (lg) et logos des deux équipes avec la pastille de chaque type d'alerte
    (hl, al : « /logos/<nom>-n1 », voir logos.push_base et notif_icons.py)."""
    out = []
    lo, hi = now - timedelta(hours=ALERTS_WINDOW[0]), now + timedelta(hours=ALERTS_WINDOW[1])
    for m in sorted(matches, key=lambda m: m["kickoff"]):
        if m["league"] not in BY_CODE or m["id"] not in refs or not lo <= datetime.fromisoformat(m["kickoff"]) <= hi:
            continue
        home, away = m["home"]["name"], m["away"]["name"]
        vs = vd.verdicts(m["markets"]) if m.get("markets") else []
        chosen = [vs[i] for i in vd.picks(vs)] if vs else []

        def label(v, lang):
            return f"{verdict_question(v, lang, home, away)} {verdict_answer(v, lang)[0]}"

        top = ({lang: f"{label(chosen[0], lang)} · {i18n.pct(chosen[0]['p'], lang)}" for lang in i18n.LANGS}
               if chosen else None)
        lg = BY_CODE[m["league"]]
        out.append({"s": m["slug"], "e": "/".join(refs[m["id"]][:2]), "l": m["league"], "k": m["kickoff"], "h": home, "a": away, "top": top,
                    "lg": {"fr": lg.name_fr, "en": lg.name_en}, "hl": _push_logo(m["home"]), "al": _push_logo(m["away"]),
                    "pk": [[v["key"], v["line"], v["sel"], 1 if v["yes"] else 0, {lang: label(v, lang) for lang in i18n.LANGS}]
                           for v in chosen]})
    return {"built": now.isoformat(timespec="seconds"), "matches": out}


def _alerts_url(cfg: dict) -> str:
    """Adresse de la fonction « alerts » pour le bouton « Couper ce match » des notifications (vide en mode démo)."""
    url = ((cfg.get("sb") or {}).get("url") or "").rstrip("/")
    return f"{url}/functions/v1/alerts" if url.startswith("https://") else ""


def _dump(path: Path, obj, gz: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if gz:
        path.with_name(path.name + ".gz").write_bytes(gzip.compress(raw, compresslevel=9, mtime=0))
    else:
        path.write_bytes(raw)


def full_data_file() -> Path:
    """Copie des données complètes (toutes les probabilités) gardée sur l'ordinateur qui construit le site, jamais
    publiée : elle sert aux captures de la vitrine."""
    return ROOT / "data" / "cache" / "site-matches.json"


def _lk_dir(cfg: dict) -> str:
    """Nom du dossier des chiffres protégés, dans public/. En ligne (Supabase configuré) : un nom tiré au hasard à
    chaque construction, que seul le gardien connaît. Cloudflare sert n'importe quel fichier du site à qui connaît
    son adresse, et certaines façons d'écrire une adresse (//lk/…, /%6ck/…) arrivent aux fichiers sans passer par
    le gardien : un nom impossible à deviner ferme cette porte. En mode démo (appli servie en local, sans
    Supabase) : lk/, lu directement par l'appli."""
    sb = cfg.get("sb") or {}
    return "lk-" + secrets.token_hex(20) if sb.get("url") and sb.get("key") else "lk"


def locked_dir(public: Path | None = None) -> Path:
    """Dossier des chiffres protégés d'un site construit (pour les outils qui lisent les données complètes)."""
    public = public or PUBLIC
    found = [public / "lk"] if (public / "lk").is_dir() else sorted(public.glob("lk-*"))
    return found[0] if found else public / "lk"


def _write_locked(lk: Locker, tk: dict, version: str, data: dict, base: Path) -> None:
    """Dans `base` (voir _lk_dir) : les vrais blocs de chaque page (Premium), ceux offerts à tout compte
    (free.json), ceux de chaque match (analyse gratuite du jour) et les données du constructeur de coupons. Rien de
    tout ça n'est envoyé sans vérification du compte par le gardien. En ligne, les fichiers sont compressés (.gz,
    dix fois plus légers à envoyer sur Cloudflare) : le gardien les décompresse avant de répondre. Les données
    complètes ne sont pas publiées (full_data_file), sauf en mode démo pour les captures."""
    gz = base.name != "lk"
    pages = [p for p in lk.pages if "/" in p and p.split("/", 1)[0] in i18n.LANGS]
    for page in pages:
        blocks = lk.all_of(page)
        if blocks:
            _dump(base / f"{page}.json", {"v": version, "b": blocks}, gz)
    for lang in i18n.LANGS:
        free = {p.split("/", 1)[1]: b for p, b in lk.free_of().items() if p.startswith(lang + "/")}
        _dump(base / lang / "free.json", {"v": version, "p": free}, gz)
        _dump(base / "data" / f"ticket-{lang}.json", tk[lang], gz)
    by_slug = {lang: {m["s"]: m for m in tk[lang]["matches"]} for lang in i18n.LANGS}
    per: dict[tuple[str, str], dict] = {}
    for slug, by_page in lk.by_match().items():
        for page, blocks in by_page.items():
            lang, rest = page.split("/", 1)
            if lang in i18n.LANGS:
                per.setdefault((lang, slug), {})[rest] = blocks
    for (lang, slug), p in per.items():
        _dump(base / lang / "m" / f"{slug}.json", {"v": version, "p": p, "tk": by_slug[lang].get(slug)}, gz)
    _dump(full_data_file(), data)
    if not gz:
        _dump(base / "data" / "matches.json", data)


GUARD = HERE / "guard.js"
LIVE_FN = HERE / "live.mjs"


def _write_guard(cfg: dict, lk_dir: str) -> None:
    """Le gardien des adresses /lk/ (Cloudflare Pages Function), avec l'adresse et la clé publique de Supabase et le
    nom du dossier protégé. Sans Supabase (mode démo), il refuse tout."""
    sb = cfg.get("sb") or {}
    js = GUARD.read_text(encoding="utf-8").replace("__LK_DIR__", lk_dir)
    js = js.replace("__SB_URL__", json.dumps(sb.get("url") or "")[1:-1])
    js = js.replace("__SB_KEY__", json.dumps(sb.get("key") or "")[1:-1])
    dst = ROOT / "functions" / "lk" / "[[path]].js"
    if dst.parent.exists():
        shutil.rmtree(dst.parent)
    dst.parent.mkdir(parents=True)
    dst.write_text(js, encoding="utf-8")


def _write_live() -> None:
    """Le relais du match en direct (Cloudflare Pages Function, adresses /live/), copié tel quel."""
    dst = ROOT / "functions" / "live" / "[[path]].js"
    if dst.parent.exists():
        shutil.rmtree(dst.parent)
    dst.parent.mkdir(parents=True)
    shutil.copy2(LIVE_FN, dst)


SIMULATION = HERE / "simulation.json"
INPLAY = HERE / "inplay.json"   # chance en direct : profil des buts minute par minute (football/endirect.py)
RHO: dict[str, float] = {}      # correction des petits scores de chaque championnat (rapport du calcul)


def _inplay() -> dict | None:
    """Réglages de la chance en direct et leur test (football/endirect.py), si le fichier existe."""
    if not INPLAY.exists():
        return None
    try:
        return json.loads(INPLAY.read_text(encoding="utf-8"))
    except ValueError:
        return None


def _inplay_cfg(ip: dict | None) -> dict | None:
    """Pour l'appli (pb-config) : part des buts qui reste à marquer après 0, 1, … 90 minutes, poids des buts déjà
    marqués (kappa) et effet d'un rouge."""
    if not ip or not ip.get("profile"):
        return None
    prof = ip["profile"]
    rest = [round(sum(prof[k:]) / sum(prof), 5) for k in range(91)]
    return {"r": rest, "red": ip.get("reds"), "kap": ip.get("kappa"), "km": ip.get("kmode") or "total"}


def _ip_code(v: dict) -> str:
    """Pari du match pour le calcul en direct (app.js, InPlay) : marché|ligne|sélection|réponse OUI (1) ou NON (0)|chance."""
    line = "" if v.get("line") is None else v["line"]
    return f"{v['key']}|{line}|{v['sel']}|{1 if v['yes'] else 0}|{v['p']}"


def _ip_proof(lang: str) -> str | None:
    ip = _inplay()
    tested = (ip or {}).get("tested")
    if not tested or not tested.get("bets"):
        return None
    return i18n.UI[lang]["ip_proof"].format(n=i18n.count(tested.get("picks") or tested["bets"], lang), season=tested["season"],
                                           ann=i18n.pct(tested["announced"], lang), rate=i18n.pct(tested["rate"], lang))


def _simulation() -> dict | None:
    """Résultats de la simulation 2025/26 (mêmes règles que les paris du jour), si le fichier existe."""
    if not SIMULATION.exists():
        return None
    try:
        return json.loads(SIMULATION.read_text(encoding="utf-8"))
    except ValueError:
        return None


def _clear(folder: Path, tries: int = 8) -> None:
    """Vide le dossier du site. Sous Windows, un fichier que l'aperçu local ou l'antivirus vient d'ouvrir peut rester
    verrouillé un court instant : on réessaie au lieu d'échouer (sans effet sur GitHub, sous Linux)."""
    def retry(func, path, _exc):
        for i in range(tries):
            time.sleep(0.15 * (i + 1))
            try:
                func(path)
                return
            except FileNotFoundError:
                return
            except PermissionError:
                continue
        func(path)

    if folder.exists():
        shutil.rmtree(folder, onexc=retry) if sys.version_info >= (3, 12) else shutil.rmtree(folder, onerror=retry)


# --- Site vitrine (page d'accueil publique) ------------------------------------------------------------------

SITE_PAGES = {"fr": "/", "en": "/welcome/"}   # l'appli reste dans /fr/ et /en/
DEFAULT_SITE_URL = "https://probalis.online"


def _shot_fn(lang: str):
    """Balise <img> d'une capture de l'appli (deux tailles : le téléphone choisit la plus légère qui suffit)."""
    def shot(name: str, alt: str, lazy: bool = True, cls: str = "", idx: int | None = None) -> Markup:
        base = f"/assets/shots/{lang}-{name}"
        attrs = [f'src="{base}-600.jpg"', f'srcset="{base}-360.jpg 360w, {base}-600.jpg 600w"',
                 'sizes="(max-width: 699px) 64vw, 300px"', 'width="600" height="1298"', f'alt="{escape(alt)}"',
                 'decoding="async"', 'loading="lazy"' if lazy else 'fetchpriority="high"']
        if cls:
            attrs.append(f'class="{cls}"')
        if idx is not None:
            attrs.append(f'data-i="{idx}"')
        return Markup("<img " + " ".join(attrs) + ">")
    return shot


def _site_money(amount: float, cur: str, decimals: int, lang: str) -> str:
    n = f"{amount:,.{decimals}f}"
    if lang == "fr":
        n = n.replace(",", "\u00a0").replace(".", ",")
    label = site_text.CURRENCY_LABEL.get(cur, cur)
    if lang == "fr":
        return f"{n}\u00a0{label}"
    return f"{label}\u00a0{n}" if label[-1].isalpha() else f"{label}{n}"


def _site_prices(cfg: dict, lang: str) -> dict:
    cur_cfg = cfg["prices"]["currencies"]
    table, lst = {}, []
    for code in site_text.CURRENCIES[lang]:
        c = cur_cfg.get(code)
        if not c:
            continue
        row = {"free": _site_money(0, code, 0, lang)}
        for k in cfg["prices"]["plans"]:
            row[k] = _site_money(c[k], code, c["decimals"], lang)
            row[k + "_save"] = _save_txt(cfg["prices"], c, k, lang)
        table[code] = row
        lst.append({"code": code, "label": site_text.CURRENCY_LABEL.get(code, code)})
    return {"list": lst, "table": table, "first": table[lst[0]["code"]], "plans": list(cfg["prices"]["plans"])}


def _site_sim(sim: dict | None, lang: str) -> dict | None:
    """Chiffres de la simulation 2025/26 pour le site : annoncé, réel, et gain ou perte à la cote du bookmaker."""
    if not sim:
        return None
    t, s = i18n.UI[lang], site_text.SITE[lang]

    def row(r: dict, key: str | None, name: str) -> dict:
        return {"key": key, "name": name, "ann": r["announced"], "real": r["rate"],
                "ann_txt": r["announced_txt"][lang], "real_txt": r["rate_txt"][lang],
                "ann_int": round(r["announced"] * 100), "real_int": round(r["rate"] * 100),
                "n_txt": r["n_txt"][lang], "roi": r["roi"], "roi_txt": r["roi_txt"][lang]}

    tiers = [row(sim["tiers"][k], k, t["tier_" + k]) for k in picks.TIERS if k in sim["tiers"]]
    coupons = [row(c, None, s["coupon_row"].format(n=c["target"])) for c in sim["coupons"]]
    first = [row(c, None, s["proof_coupon"]) for c in sim["coupons"] if c["target"] == 2]
    losses = sorted(abs(r["roi"]) for r in tiers)
    return {"season": sim["season"], "n_txt": sim["matches_txt"][lang], "rows": tiers + first[:1],
            "n_leagues": len(sim.get("leagues") or []) or 10,
            "table": tiers + coupons, "lo": i18n.pct(losses[0], lang), "hi": i18n.pct(losses[-1], lang)}


_MONTHS_LONG = {"fr": ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
                        "novembre", "décembre"),
                 "en": ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
                        "November", "December")}


def _shots_day(lang: str) -> str | None:
    """Jours où les captures de la vitrine ont été prises (écrits par shots.py), ex. « 21 novembre 2026 », ou
    « 27 novembre et le 12 décembre 2026 » quand elles n'ont pas toutes été refaites le même jour."""
    try:
        info = json.loads((HERE / "static" / "shots" / "shots.json").read_text(encoding="utf-8"))
        ds = sorted({date.fromisoformat(x) for x in (info.get("taken") or {}).values()} or {date.fromisoformat(info["day"])})
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
    txt = [f"{d.day} {_MONTHS_LONG[lang][d.month - 1]}" + (f" {d.year}" if d is ds[-1] or d.year != ds[-1].year else "")
           for d in ds]
    sep = {"fr": " et le ", "en": " and "}[lang]
    return sep.join([", ".join(txt[:-1]), txt[-1]]) if len(txt) > 1 else txt[0]


def _site_when(iso: str, lang: str) -> str:
    dt = datetime.fromisoformat(iso).astimezone(timezone.utc)
    return f"{i18n.day_med(dt.date(), lang)}, {dt.strftime('%H:%M')} UTC"


def _site_carnet(hist: dict, today: str, lang: str, slugs: set) -> dict | None:
    """La dernière liste figée (aujourd'hui en général) : le n° 1 de chaque niveau, comme pour un compte gratuit."""
    days = hist.get("days", {})
    frozen = sorted(d for d, e in days.items() if e.get("frozen") and d <= today)
    if not frozen:
        return None
    day = frozen[-1]
    e = days[day]
    v = _day_view(day, e, lang, slugs)
    t, s = i18n.UI[lang], site_text.SITE[lang]
    rows = []
    for tier in picks.TIERS:
        lst = v["tiers"].get(tier) or []
        if lst:
            c = lst[0]
            res = c["res"] or "wait"
            # Pari pas encore réglé : réservé aux comptes (n° 1 de chaque liste), donc caché sur la vitrine
            hide = res == "wait"
            rows.append({"tier": tier, "tier_name": t["tier_" + tier], "locked": hide,
                         "label": None if hide else c["label"],
                         "match": f'{c["match"]["home"]} – {c["match"]["away"]}',
                         "pct": None if hide else c["pct"], "times": None if hide else c["times"],
                         "res": res, "res_txt": s["res_" + res]})
    total = sum(len(lst) for lst in v["tiers"].values())
    return {"day": i18n.day_med(date.fromisoformat(day), lang), "built": e.get("built", ""),
            "when": _site_when(e["built"], lang) if e.get("built") else "", "rows": rows,
            "more": total - len(rows), "coupons": len(v["coupons"])}


def _site_record(hist: dict, lang: str) -> str | None:
    days = hist.get("days", {})
    frozen = sorted(d for d, e in days.items() if e.get("frozen"))
    if not frozen:
        return None
    s = site_text.SITE[lang]
    summ = history.summary(days)
    since = i18n.day_med(date.fromisoformat(frozen[0]), lang)
    tiers = list(summ["tiers"].values())
    if any(r["n"] < 30 for r in tiers):
        return s["carnet_record_early"].format(since=since)
    return s["carnet_record"].format(since=since, won=sum(r["won"] for r in tiers), n=sum(r["n"] for r in tiers))


def _site_odds(lang: str, o: float = 1.5) -> dict:
    """État de départ du décodeur de cote (le même calcul est refait dans site.js quand on tape une cote)."""
    s = site_text.SITE[lang]
    b = 1 / o
    n10 = max(1, min(9, round(b * 10)))
    return {"value": i18n.odds(o, lang), "examples": [i18n.odds(x, lang) for x in (1.3, 1.5, 2.0, 3.0, 5.0)],
            "big": s["odds_times10"].format(n=n10), "pct": s["odds_need_pct"].format(p=round(b * 100)),
            "margin": s["odds_margin"].format(f=i18n.pct(b / (1 + picks.BOOK_MARGIN), lang).replace(" %", " %")),
            "fills": [f"{max(0.0, min(1.0, b * 10 - i)):.2f}" for i in range(10)]}


CAMEROUN = timezone(timedelta(hours=1))  # heure de l'administrateur (Cameroun, sans heure d'été)


def _local_time(iso: str | None, with_day: bool = True) -> str:
    """« 05/12 à 15 h 00 » à l'heure du Cameroun, à partir d'une heure ISO (UTC)."""
    if not iso:
        return "?"
    try:
        t = datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(CAMEROUN)
    except ValueError:
        return iso
    return t.strftime("%d/%m à %H h %M" if with_day else "%H h %M")


def _controle_view(data: dict) -> dict:
    """Carte « Contrôle des matchs » de Probalis Office (voir football/controle.py et completer.py) : pour le dernier
    calcul, ce qu'ESPN a permis de corriger (heures, matchs ajoutés, matchs reportés retirés), puis les compétitions
    où un match manque encore (annoncé par ESPN, absent chez nous), où un de nos matchs est inconnu d'ESPN (souvent
    reporté), où un match n'a pas pu être analysé, où une équipe n'est pas reconnue, ou qui n'ont pas pu être calculées."""
    rep = data.get("report") or {}
    leagues, gaps, unmatched = rep.get("leagues") or {}, rep.get("gaps") or {}, rep.get("unmatched") or []
    doubtful, fixes = rep.get("doubtful") or {}, rep.get("espn_fix") or {}

    def label(m: dict) -> str:
        return f"{_local_time(m.get('ko'))} : {m.get('h')} – {m.get('a')}"
    rows, fixed, announced, analysed = [], [], 0, 0
    totals = {"moved": 0, "added": 0, "off": 0}
    for lg in LEAGUES:
        r = leagues.get(lg.code)
        missing = [label(m) for m in gaps.get(lg.code) or []]
        unsure = [label(m) for m in doubtful.get(lg.code) or []]
        unknown = [u.split(": ", 1)[1] for u in unmatched if u.startswith(f"{lg.code}: ")]
        fx = fixes.get(lg.code) or {}
        if any(fx.get(k) for k in totals):
            for k in totals:
                totals[k] += len(fx.get(k) or [])
            parts, moved, added, off = [], len(fx.get("moved") or []), fx.get("added") or [], fx.get("off") or []
            if moved:
                parts.append(f"{moved} heure{'s' if moved > 1 else ''} corrigée{'s' if moved > 1 else ''}")
            if added:
                parts.append(f"ajouté{'s' if len(added) > 1 else ''} : {', '.join(added)}")
            if off:
                parts.append(f"reporté{'s' if len(off) > 1 else ''} : {', '.join(off)}")
            fixed.append({"name": lg.name_fr, "parts": parts})
        status = None
        if isinstance(r, dict):
            a, n = int(r.get("fixtures") or 0), int(r.get("predicted") or 0)
            announced, analysed = announced + a, analysed + n
        else:
            a = n = 0
            status = str(r) if r else "absente du dernier calcul"
        if missing or unsure or unknown or n < a or status:
            rows.append({"name": lg.name_fr, "country": lg.country_fr, "announced": a, "analysed": n,
                         "status": status, "missing": missing, "doubtful": unsure, "unknown": unknown})
    errors = sorted(set(rep.get("gaps_errors") or {}) | set(rep.get("espn_fix_errors") or {}))
    return {"when": _local_time(data.get("generated_at")), "n": len(LEAGUES), "announced": announced,
            "analysed": analysed, "rows": rows, "errors": errors, "fixed": fixed, "totals": totals}


def _office(env, lk, common: dict, cfg: dict, check: dict | None = None) -> None:
    """Probalis Office : l'appli de l'administrateur, à part (/office/), avec son propre manifeste et ses icônes.

    Aucun lien public n'y mène ; le lien n'apparaît que dans « Mon compte » d'un administrateur. Les données ne
    viennent que de la fonction Supabase « admin », qui vérifie l'adresse (secret ADMIN_EMAILS).
    """
    out = PUBLIC / "office"
    out.mkdir()
    lk.start("office")
    (out / "index.html").write_text(env.get_template("office.html").render(
        **common, page="office", root="/fr/", path="", noindex=True, no_lang=True,
        plans=list(cfg["prices"]["plans"]), currencies=sorted(cfg["prices"]["currencies"]), check=check),
        encoding="utf-8")
    (out / "manifest.webmanifest").write_text(json.dumps({
        "name": "Probalis Office", "short_name": "Office", "description": "L'espace de l'administrateur de Probalis",
        "id": "/office/", "start_url": "/office/", "scope": "/office/", "display": "standalone", "lang": "fr",
        "background_color": "#0B1F3A", "theme_color": "#0B1F3A",
        "icons": [{"src": "/icons/office-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
                  {"src": "/icons/office-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
                  {"src": "/icons/office-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}],
    }, ensure_ascii=False, indent=2), encoding="utf-8")


def _site_pages(env: Environment, hist: dict, today: str, slugs: set, sim: dict | None, cfg: dict, site: dict,
                version: str, now: datetime, odds_api: bool = False) -> None:
    """Le site vitrine : / en français, /welcome/ en anglais, et /app/ (point d'entrée de l'appli installée)."""
    site_url = site["site_url"] or DEFAULT_SITE_URL
    code = qr.svg(site_url + "/", label="QR")
    for lang in i18n.LANGS:
        s, other = site_text.SITE[lang], ("en" if lang == "fr" else "fr")
        here = SITE_PAGES[lang]
        out = PUBLIC / "index.html" if here == "/" else PUBLIC / here.strip("/") / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        groups = [{"title": i18n.UI[lang]["sec_" + key],
                   "leagues": [{"name": lg.name_fr if lang == "fr" else lg.name_en,
                                "country": lg.country_fr if lang == "fr" else lg.country_en} for lg in lgs]}
                  for key, lgs in league_sections() if lgs]
        # Basket (22/12/2026) : sa propre rubrique
        groups.append({"title": i18n.UI[lang]["sport_basket"],
                       "leagues": [{"name": lg.name_fr if lang == "fr" else lg.name_en,
                                    "country": lg.country_fr if lang == "fr" else lg.country_en} for lg in basket_site.LEAGUES]})
        # Fiche « marque » pour Google (27/12/2026) : le nom du site (Probalis), son logo, l'appli et son contact
        org = {"@type": "Organization", "@id": site_url + "/#org", "name": "Probalis", "url": site_url + "/",
               "logo": site_url + "/icons/icone-512.png"}
        if site.get("contact_email"):
            org["email"] = site["contact_email"]
        ld = {"@context": "https://schema.org", "@graph": [
            org,
            {"@type": "WebSite", "@id": site_url + "/#site", "name": "Probalis", "alternateName": ["Probalis.online"],
             "url": site_url + "/", "inLanguage": ["fr", "en"], "publisher": {"@id": site_url + "/#org"}},
            {"@type": "WebApplication", "name": "Probalis", "url": site_url + here,
             "applicationCategory": "SportsApplication", "operatingSystem": "Android, iOS, Windows, macOS",
             "inLanguage": lang, "description": s["description"], "publisher": {"@id": site_url + "/#org"},
             "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"}}]}
        js = {"lang": lang, "margin": picks.BOOK_MARGIN, "app": f"/{lang}/",
              **{k: s[k] for k in ("odds_times10", "odds_times100", "odds_need_pct", "odds_margin", "odds_error",
                                   "inst_copied")}}
        page = env.get_template("site.html").render(
            lang=lang, s=s, t=i18n.UI[lang], version=version, site_url=site_url, here=here, other=other,
            other_url=SITE_PAGES[other], app=f"/{lang}/", sim=_site_sim(sim, lang),
            carnet=_site_carnet(hist, today, lang, slugs), record=_site_record(hist, lang), groups=groups,
            prices=_site_prices(cfg, lang), odds=_site_odds(lang), shots_day=_shots_day(lang),
            qr=Markup(code.replace('aria-label="QR"', f'aria-label="{escape(s["qr_label"])}"')),
            contact=site.get("contact_email"), year=now.year, ld=ld, js=js, shot=_shot_fn(lang), cfg=cfg,
            credit=i18n.UI[lang]["data_credit_api" if odds_api else "data_credit"], odds_api=odds_api,
            ref=config.referral_view(), dl_url=DOWNLOAD_PAGES[lang])
        out.write_text(page, encoding="utf-8")
    app_dir = PUBLIC / "app"
    app_dir.mkdir(exist_ok=True)
    (app_dir / "index.html").write_text(env.get_template("launch.html").render(), encoding="utf-8")
    _write_download(env, site_url, version)
    # Lien d'invitation court, à partager : /i/CODE → page d'invitation (Cloudflare Pages, fichier _redirects)
    (PUBLIC / "_redirects").write_text("/i/:code  /fr/invite.html?c=:code  302\n", encoding="utf-8")
    # Probalis Office (l'appli de l'administrateur) : jamais dans les moteurs de recherche
    # L'ancienne adresse (probalis.pages.dev et ses essais) n'est jamais montrée par Google : seule probalis.online
    (PUBLIC / "_headers").write_text("https://:project.pages.dev/*\n  X-Robots-Tag: noindex\n"
                                     "https://:version.:project.pages.dev/*\n  X-Robots-Tag: noindex\n"
                                     "/office/*\n  X-Robots-Tag: noindex, nofollow\n"
                                     "/telecharger/probalis.apk\n  Content-Type: application/vnd.android.package-archive\n"
                                     "  Content-Disposition: attachment; filename=Probalis.apk\n  Cache-Control: no-cache\n"
                                     "/telecharger/probalis.mobileconfig\n  Content-Type: application/x-apple-aspen-config\n"
                                     "/.well-known/assetlinks.json\n  Content-Type: application/json\n"
                                     "/app-version.json\n  Cache-Control: no-cache\n"
                                     "/office/version.json\n  Cache-Control: no-cache\n"
                                     "/office/probalis-office.apk\n  Content-Type: application/vnd.android.package-archive\n"
                                     "  Cache-Control: no-cache\n"
                                     "/logos/*\n  Cache-Control: public, max-age=31536000, immutable\n", encoding="utf-8")


APP_VERSION = ROOT / "probalis" / "app_version.json"   # version de l'appli à installer (Android, iPhone, ordinateur)
APK = ROOT / "data" / "android" / "probalis.apk"          # posé par la construction (dernière « release » android-v*)
# Appli Windows (29/12/2026, dossier desktop/) : installateur publié par .github/workflows/ordinateur.yml
PC_URL = "https://github.com/Probalis/Probalis/releases/download/pc-probalis/Probalis-Setup.exe"
OFFICE_VERSION = ROOT / "probalis" / "office_version.json"   # version de Probalis Office (appli de l'administrateur)
OFFICE_APK = APK.parent / "probalis-office.apk"
DOWNLOAD_PAGES = {"fr": "/telecharger/", "en": "/download/"}


def _mobileconfig(site_url: str) -> str:
    """Profil iPhone (« web clip ») : pose l'icône Probalis sur l'écran d'accueil, ouverte en plein écran.
    Méthode permise par Apple (pas une appli signée) ; le profil n'installe rien d'autre et se retire dans Réglages."""
    import base64
    icon_b64 = base64.b64encode((ROOT / "brand" / "png" / "apple-touch-icon-180.png").read_bytes()).decode()
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>PayloadContent</key>
  <array>
    <dict>
      <key>FullScreen</key><true/>
      <key>IgnoreManifestScope</key><false/>
      <key>Icon</key><data>{icon_b64}</data>
      <key>IsRemovable</key><true/>
      <key>Label</key><string>Probalis</string>
      <key>Precomposed</key><true/>
      <key>URL</key><string>{site_url}/app/?src=ios</string>
      <key>PayloadType</key><string>com.apple.webClip.managed</string>
      <key>PayloadVersion</key><integer>1</integer>
      <key>PayloadIdentifier</key><string>online.probalis.webclip</string>
      <key>PayloadUUID</key><string>7E0C1B52-2F7A-4C55-9C41-6B1F0E2D9A11</string>
      <key>PayloadDisplayName</key><string>Probalis</string>
    </dict>
  </array>
  <key>PayloadDisplayName</key><string>Probalis</string>
  <key>PayloadDescription</key><string>Ajoute l'icône Probalis sur ton écran d'accueil / Adds the Probalis icon to your home screen.</string>
  <key>PayloadOrganization</key><string>Probalis</string>
  <key>PayloadIdentifier</key><string>online.probalis.profile</string>
  <key>PayloadType</key><string>Configuration</string>
  <key>PayloadUUID</key><string>3B6F2C84-8D1E-4A0B-B7E2-5C9A1D4F6E20</string>
  <key>PayloadVersion</key><integer>1</integer>
  <key>PayloadRemovalDisallowed</key><false/>
</dict>
</plist>
"""


def _write_download(env, site_url: str, version: str) -> None:
    """Page « Télécharger » (/telecharger/ et /download/), APK, profil iPhone, version publiée et lien appli ↔ site."""
    ver = json.loads(APP_VERSION.read_text(encoding="utf-8"))
    dl = PUBLIC / "telecharger"
    dl.mkdir(exist_ok=True)
    apk = None
    if APK.exists() and APK.stat().st_size > 100_000:
        shutil.copyfile(APK, dl / "probalis.apk")
        apk = {"mb": f"{APK.stat().st_size / 1_048_576:.1f}".replace(".", ",")}
    # Lu par l'appli Android à chaque ouverture (28/12/2026) : si « code » dépasse sa version, elle se met à jour
    # avant de s'ouvrir (téléchargement de « apk » avec une barre de progression, puis installation).
    pub = {"name": ver["name"], "code": ver["code"], "date": ver["date"],
           "notes_fr": ver.get("notes_fr", []), "notes_en": ver.get("notes_en", [])}
    tag = APK.parent / "tag.txt"
    same = not tag.exists() or tag.read_text(encoding="utf-8").strip() == f"android-v{ver['name']}"
    if apk and same:
        pub["apk"] = "/telecharger/probalis.apk"
        pub["size"] = APK.stat().st_size
    (PUBLIC / "app-version.json").write_text(json.dumps(pub, ensure_ascii=False), encoding="utf-8")
    # Probalis Office (29/12/2026) : même mise à jour automatique, avec sa propre version (probalis/office_version.json),
    # sous /office/ (jamais dans les moteurs de recherche). L'APK vient de la même « release » que celle des membres.
    over = json.loads(OFFICE_VERSION.read_text(encoding="utf-8"))
    opub = {"name": over["name"], "code": over["code"], "date": over["date"], "notes_fr": over.get("notes_fr", []),
            "notes_en": over.get("notes_en", over.get("notes_fr", []))}
    office_dir = PUBLIC / "office"
    office_dir.mkdir(exist_ok=True)
    if same and OFFICE_APK.exists() and OFFICE_APK.stat().st_size > 100_000:
        shutil.copyfile(OFFICE_APK, office_dir / "probalis-office.apk")
        opub["apk"] = "/office/probalis-office.apk"
        opub["size"] = OFFICE_APK.stat().st_size
    (office_dir / "version.json").write_text(json.dumps(opub, ensure_ascii=False), encoding="utf-8")
    (dl / "probalis.mobileconfig").write_text(_mobileconfig(site_url), encoding="utf-8")
    # Lien appli Android ↔ site (sans lui, une barre d'adresse s'affiche en haut de l'appli) : empreinte publique de la clé
    sha = os.environ.get("ANDROID_CERT_SHA256", "").strip()
    if sha:
        wk = PUBLIC / ".well-known"
        wk.mkdir(exist_ok=True)
        # Deux applis Android signées avec la même clé : Probalis (membres) et Probalis Office (administrateur).
        # Sans cette déclaration, l'appli s'ouvrirait comme un site (barre d'adresse en haut).
        prints = [x.strip() for x in sha.split(",") if x.strip()]
        (wk / "assetlinks.json").write_text(json.dumps([{
            "relation": ["delegate_permission/common.handle_all_urls"],
            "target": {"namespace": "android_app", "package_name": pkg, "sha256_cert_fingerprints": prints}}
            for pkg in ("online.probalis.app", "online.probalis.office")], indent=2),
            encoding="utf-8")
    for lang, here in DOWNLOAD_PAGES.items():
        other = "en" if lang == "fr" else "fr"
        d = site_text.DOWNLOAD[lang]
        if lang == "en" and apk:
            apk_l = {"mb": apk["mb"].replace(",", ".")}
        else:
            apk_l = apk
        ld = {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": "Probalis",
              "operatingSystem": "Android, iOS, Windows, macOS", "applicationCategory": "SportsApplication",
              "softwareVersion": ver["name"], "url": site_url + here, "inLanguage": lang,
              "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"}}
        if apk:
            ld["downloadUrl"] = site_url + "/telecharger/probalis.apk"
        out = PUBLIC / here.strip("/") / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(env.get_template("download.html").render(
            lang=lang, d=d, site_url=site_url, here=here, other=other, other_url=DOWNLOAD_PAGES[other],
            home=SITE_PAGES[lang], version=version, apk=apk_l, ld=ld, pc_url=PC_URL,
            ver={"name": ver["name"], "notes": ver["notes_" + lang]}), encoding="utf-8")


def _write_onboard(lang: str, sheet: list, views: list, bdata: dict | None, hist: dict | None = None,
                   bhist: dict | None = None) -> None:
    """Accueil guidé (27/12/2026) : compétitions (par rubrique) et équipes des prochains matchs, pour chaque sport,
    avec les textes des écrans. Lu par l'appli à la première ouverture (et par « Refaire mon accueil »)."""
    from ..core.names import clean_team  # noqa: PLC0415

    # Chaque équipe avec son logo (28/12/2026) : {n: nom, i: logo, c: initiales, k: couleur, d: logo clair}
    def tm(name: str, crest: dict | None) -> dict:
        c = crest or {}
        o = {"n": name, "c": c.get("initials") or name[:2].upper(), "k": c.get("color") or ""}
        if c.get("img"):
            o["i"] = c["img"]
        if c.get("dark"):
            o["d"] = 1
        return o

    def add(store: dict, league: str, name: str, crest: dict | None) -> None:
        lst = store.setdefault(league, {})
        if name not in lst or ("i" not in lst[name] and (crest or {}).get("img")):
            lst[name] = tm(name, crest)

    teams: dict[str, dict] = {}
    for v in views:
        for side in ("home", "away"):
            add(teams, v["league"], v[side]["name"], v.get(f"{side}_crest"))
    # Aussi les équipes des matchs déjà joués (28/12/2026) : pendant une trêve (Bundesliga en hiver…), un club sans
    # match à venir manquait à la liste, et ses logos dans Mon compte et l'accueil (ex. le Bayern).
    for e in ((hist or {}).get("days") or {}).values():
        for mt in (e.get("matches") or {}).values():
            for side in ("home", "away"):
                t = mt.get(side) or {}
                if t.get("name") and mt.get("league"):
                    add(teams, mt["league"], t["name"], _crest(t))

    def listed(store: dict, code: str) -> list[dict]:
        return sorted((store.get(code) or {}).values(), key=lambda o: o["n"])

    foot = []
    for sec in sheet:
        lgs = [{"code": lv["code"], "name": lv["name"], "country": lv["country"], "logo": lv["logo"],
                "dark": lv["on_dark"], "ini": lv["initials"], "teams": listed(teams, lv["code"])}
               for lv in sec["leagues"]]
        if lgs:
            foot.append({"title": sec["title"], "key": sec["key"], "leagues": lgs})
    bteams: dict[str, dict] = {}
    for m in (bdata or {}).get("matches") or []:
        for side in ("home", "away"):
            nm = clean_team(m[side]["name"])
            add(bteams, m["league"], nm, basket_site._crest(nm, m[side].get("logo")))
    for r in ((bhist or {}).get("matches") or {}).values():
        for side, lk_ in (("home", "hl"), ("away", "al")):
            if r.get(side) and r.get("league"):
                nm = clean_team(r[side])
                add(bteams, r["league"], nm, basket_site._crest(nm, r.get(lk_)))
    basket = [{"code": lv["code"], "name": lv["name"], "country": lv["country"], "logo": lv["logo"], "dark": lv["on_dark"],
               "ini": lv["initials"], "teams": listed(bteams, lv["code"])}
              for lv in (basket_site.league_view(lg, lang, 0) for lg in basket_site.LEAGUES)]
    out = PUBLIC / "data"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"onb-{lang}.json").write_text(json.dumps(
        {"t": site_text.ONBOARD[lang], "foot": foot, "basket": basket}, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8")


GOOGLE_VERIFY = "googledda737b8c4b527af"   # fichier donné par Google Search Console (public, pas un secret)
SEO_SKIP = ("office/", "app/", "404.html", "lk")   # jamais proposés à Google


def _write_seo(site_url: str, now: datetime) -> None:
    """Référencement Google (27/12/2026) : robots.txt et plan du site (sitemap.xml) avec les pages publiques.
    Les pages marquées « noindex » n'y sont pas : depuis le 30/12/2026, ce sont aussi toutes les pages de l'appli
    (/fr/, /en/, fiches des matchs), qui renvoient vers Télécharger dans un navigateur. Restent la vitrine,
    Télécharger et les pages légales."""
    pages = []
    for f in sorted(PUBLIC.rglob("*.html")):
        rel = f.relative_to(PUBLIC).as_posix()
        if rel.startswith(SEO_SKIP):
            continue
        head = f.read_text(encoding="utf-8", errors="ignore")[:6000]
        if 'name="robots" content="noindex' in head:
            continue
        # Adresse finale, sans « .html » : Cloudflare Pages renvoie /fr/paris.html vers /fr/paris
        url = "/" + (rel[:-len("index.html")] if rel.endswith("index.html") else rel[:-len(".html")])
        pages.append(url)
    day = now.strftime("%Y-%m-%d")
    prio = {"/": "1.0", "/welcome/": "0.9", "/telecharger/": "0.9", "/download/": "0.8"}
    rows = "".join(f"<url><loc>{escape(site_url + u)}</loc><lastmod>{day}</lastmod>"
                   f"<priority>{prio.get(u, '0.7' if '/match/' not in u else '0.5')}</priority></url>\n" for u in pages)
    (PUBLIC / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
                                        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                        + rows + "</urlset>\n", encoding="utf-8")
    # Preuve que le site est à nous pour Google Search Console (27/12/2026) : à garder, même après la vérification
    (PUBLIC / f"{GOOGLE_VERIFY}.html").write_text(f"google-site-verification: {GOOGLE_VERIFY}.html", encoding="utf-8")
    (PUBLIC / "robots.txt").write_text("User-agent: *\nAllow: /\nDisallow: /office/\nDisallow: /data/\n"
                                       "Disallow: /lk\nDisallow: /live/\n\n"
                                       f"Sitemap: {site_url}/sitemap.xml\n", encoding="utf-8")


def build(data: dict) -> Path:
    env = Environment(loader=FileSystemLoader(HERE / "templates"), autoescape=select_autoescape(["html"]),
                      trim_blocks=True, lstrip_blocks=True)
    lk = Locker()
    env.globals.update(icon=icon, logo_mark=logo_mark, google_g=GOOGLE_G, lk=lk, fete_script=fete_script)
    _clear(PUBLIC)
    shutil.copytree(HERE / "static", PUBLIC / "assets")
    icons = PUBLIC / "icons"
    icons.mkdir()
    for f in (BRAND / "png").iterdir():
        if f.is_file():
            shutil.copy2(f, icons / f.name)
    # Logo de fête (30/12/2026, brand/fetes.py) : icônes d'onglet et dessins posés sur le logo
    (icons / "fete").mkdir()
    for f in (BRAND / "png" / "fete").glob("*.svg"):
        shutil.copy2(f, icons / "fete" / f.name)
    (icons / "fete" / "dessins.json").write_text(json.dumps(fete_dessins(), ensure_ascii=False, separators=(",", ":")),
                                                 encoding="utf-8")
    shutil.copy2(BRAND / "probalis-icone.svg", icons / "probalis-icone.svg")
    # Logo dans les résultats de Google (28/12/2026) : /favicon.ico à la racine et une icône de 48 px (multiple de 48)
    shutil.copy2(BRAND / "favicon.ico", PUBLIC / "favicon.ico")
    # Images de partage (WhatsApp, Facebook…), dessinées par brand/og.py
    shutil.copytree(BRAND / "og", PUBLIC / "og")

    version = datetime.now().strftime("%Y%m%d%H%M%S")
    generated = datetime.fromisoformat(data["generated_at"])
    info = data.get("leagues") or {}
    sections = _section_of()
    cfg, site = config.public_config(), config.site()
    cfg["ip"] = _inplay_cfg(_inplay())
    RHO.clear()
    RHO.update({k: float(v.get("rho") or 0.0) for k, v in ((data.get("report") or {}).get("leagues") or {}).items()
                if isinstance(v, dict)})
    now = datetime.now(timezone.utc)
    today = picks.day_key(now)
    hist = history.load(site["site_url"])
    history.update(hist, data["matches"], now)
    n_espn = history.link_espn(hist, now)  # n° ESPN des matchs : direct des fiches, corners et cartons
    settled = history.settle(hist, now)
    refs = history.espn_refs(hist)
    print(f"ESPN : {n_espn} match(s) relié(s) ce calcul, {len(refs)} en tout"
          + (f" (erreurs : {', '.join(f'{k} ×{n}' for k, n in espn.errors.items())})" if espn.errors else "") + ".")
    if settled:
        print(f"Historique : {settled} résultat(s) de match ajouté(s).")
    live = history.live_scores(hist)  # matchs en cours : paris et verdicts déjà joués d'avance
    if live:
        print(f"Matchs en cours : {len(live)} (paris déjà gagnés ou perdus réglés tout de suite).")
    # Basket (22/12/2026) : historique des paris réglé avec les scores ; une panne du basket n'arrête jamais le foot
    bdata = data.get("basket") or {}
    n_basket = len(bdata.get("matches") or [])
    try:
        bhist = bhistory.load(site["site_url"])
        bhistory.update(bhist, bdata.get("matches") or [], now)
        b_settled = bhistory.settle(bhist, bdata.get("results") or {}, now)
        bhistory.compact(bhist, now)
        b_days = bdays.update(bhist, bdata.get("matches") or [], now)  # paris du jour par niveau, coupons
        bdays.settle(bhist)
        print(f"Basket : {n_basket} match(s) à venir, {b_settled} résultat(s) ajouté(s) à l'historique, "
              f"{b_days} jour(s) de paris calculé(s).")
    except Exception as e:  # noqa: BLE001
        bhist = None
        print(f"Basket : historique non mis à jour ({type(e).__name__}: {e}).")
    global LOGOS, TEAM_BADGES
    LOGOS = Logos()
    TEAM_BADGES = _badge_registry(_all_teams(data, hist))
    added = LOGOS.prepare(_logo_urls(data, hist) | basket_site.logo_urls(bdata, bhist))
    if added:
        print(f"Logos : {added} logo(s) ajouté(s) à notre copie.")
    slugs = {m["slug"] for m in data["matches"] if m["league"] in BY_CODE}
    past = past_matches(hist, now, slugs)
    links = slugs | {e["matches"][mid]["slug"] for e, mid, _ in past}
    sim = _simulation()
    try:   # direct complet chez BSD (Maroc, Tunisie, Pologne, Corée) : numéros BSD des matchs, pour live.mjs
        bsd_refs = bsd.live_refs(data["matches"])
    except Exception as e:  # noqa: BLE001
        bsd_refs = {}
        print(f"Direct BSD : matchs non reliés ({type(e).__name__}: {e}).")
    odds_api = any(m.get("odds_src") in ("oddsapi", "bsd") for m in data["matches"])  # mention de la source des cotes
    for lang in i18n.LANGS:
        t = i18n.UI[lang]
        views = [_match_view(m, lang, info, sections, live) for m in data["matches"] if m["league"] in BY_CODE]
        for v in views:
            v["espn"] = "/".join(refs[v["id"]]) if v["id"] in refs else None
            if not v["espn"] and str(v["id"]).isdigit():   # pas chez ESPN : score du moment de TheSportsDB (live.mjs)
                # BSD d'abord (direct complet) ; le relais repasse à TheSportsDB si BSD ne répond pas
                v["espn"] = f"bs/{bsd_refs[str(v['id'])]}t{v['id']}/0" if str(v["id"]) in bsd_refs else f"ts/{v['id']}/0"
        common = {"lang": lang, "t": t, "other_lang": "en" if lang == "fr" else "fr", "version": version,
                  "generated": generated, "generated_iso": data["generated_at"], "js": i18n.js_strings(lang),
                  "cfg": cfg, "site": site, "free_markets": sorted(config.FREE_MARKETS),
                  "site_url": site["site_url"] or DEFAULT_SITE_URL,
                  "credit": t["data_credit_api" if odds_api else "data_credit"], "sports": SPORTS}
        out = PUBLIC / lang
        (out / "match").mkdir(parents=True)

        counts: dict[str, int] = {}
        for v in views:
            counts[v["league"]] = counts.get(v["league"], 0) + 1
        sheet, groups, chips = [], [], []
        for key, lgs in league_sections():
            if not lgs:
                continue
            lviews = [_league_view(lg, lang, info, counts.get(lg.code, 0)) for lg in lgs]
            sheet.append({"key": key, "title": t["sec_" + key], "leagues": lviews})
            for lv in lviews:
                if lv["count"]:
                    chips.append(lv)
                    groups.append({**lv, "matches": [v for v in views if v["league"] == lv["code"]]})

        featured, lead = _featured(views)
        pdays = _paris_days(hist, today, lang, slugs, why=_why_map(data["matches"], lang))
        yday = _yesterday(hist, today, lang)
        forme = _forme(hist, today, lang)
        try:  # vidéo du jour : une panne ici n'arrête jamais le site
            vd_path = ROOT / "data" / "cache" / f"video-{lang}.json"
            vd_path.parent.mkdir(parents=True, exist_ok=True)
            vd_path.write_text(json.dumps(_video_data(hist, today, lang, slugs, pdays, forme, views, bdata, now, bhist),
                                          ensure_ascii=False, default=str), encoding="utf-8")
        except Exception as e:  # noqa: BLE001
            print(f"Vidéo du jour : données non écrites ({type(e).__name__}: {e}).")
            if os.environ.get("PROBALIS_STRICT"):
                raise
        lk.start(f"{lang}/index")
        (out / "index.html").write_text(env.get_template("matches.html").render(
            **common, page="matches", root="", path="index.html", groups=groups, chips=chips, sheet=sheet,
            featured=featured, lead=lead, n_matches=len(views), tickets=_tickets_foot(_tops_today(pdays, today), lang),
            yday=yday, forme=forme, sport="foot", sp=sport_pages("foot"), n_foot=len(views), n_basket=n_basket),
            encoding="utf-8")
        try:
            bpages = basket_site.write_pages(env, lk, {**common, "n_foot": len(views)}, lang, out, bdata, bhist, now)
        except Exception as e:  # noqa: BLE001
            bpages = set()
            print(f"Basket : pages non écrites ({type(e).__name__}: {e}).")
            if os.environ.get("PROBALIS_STRICT"):
                raise
        try:
            _write_onboard(lang, sheet, views, bdata, hist, bhist)
        except Exception as e:  # noqa: BLE001
            print(f"Accueil guidé : données non écrites ({type(e).__name__}: {e}).")
            if os.environ.get("PROBALIS_STRICT"):
                raise
        lk.start(f"{lang}/paris")
        (out / "paris.html").write_text(env.get_template("bets.html").render(fams=list(picks.FILTERS),
            **common, page="bets", sport="foot", sp=sport_pages("foot"), root="", path="paris.html", days=pdays,
            today=today, tiers=list(picks.TIERS), yday=yday, rel=_reliability(lang)),
            encoding="utf-8")
        lk.start(f"{lang}/ticket")
        (out / "ticket.html").write_text(env.get_template("ticket.html").render(
            **common, page="ticket", root="", path="ticket.html", tiers=list(picks.TIERS)), encoding="utf-8")
        lk.start(f"{lang}/historique")
        (out / "historique.html").write_text(env.get_template("history.html").render(
            **common, page="historique", sport="foot", sp=sport_pages("foot"), root="", path="historique.html",
            h=_history_view(hist, today, lang, links), an=_analyses_view(hist, now, lang, links), sim=sim,
            tiers=list(picks.TIERS)), encoding="utf-8")
        # Compte, offres Premium, pages légales
        lk.start(f"{lang}/compte")
        (out / "compte.html").write_text(env.get_template("account.html").render(
            **common, page="compte", root="", path="compte.html", sheet=sheet), encoding="utf-8")
        # Récompenses (onglet du compte) et page d'invitation (lien /i/CODE)
        ref = config.referral_view()
        lk.start(f"{lang}/recompenses")
        (out / "recompenses.html").write_text(env.get_template("rewards.html").render(
            **common, page="compte", root="", path="recompenses.html", ref=ref), encoding="utf-8")
        lk.start(f"{lang}/invite")
        (out / "invite.html").write_text(env.get_template("invite.html").render(
            **common, page="compte", root="", path="invite.html", ref=ref, noindex=True), encoding="utf-8")
        if lang == "fr":
            _office(env, lk, common, cfg, _controle_view(data))
        cur = cfg["prices"]["default_currency"][lang]
        cp = cfg["prices"]["currencies"][cur]
        lk.start(f"{lang}/premium")
        (out / "premium.html").write_text(env.get_template("premium.html").render(
            **common, page="premium", root="", path="premium.html",
            plans=[{"key": k, "price": _money(cp[k], cur, cp["decimals"], lang),
                    "save": _save_txt(cfg["prices"], cp, k, lang)} for k in cfg["prices"]["plans"]]), encoding="utf-8")
        for doc, key in LEGAL_PAGES:
            lk.start(f"{lang}/{doc}")
            (out / f"{doc}.html").write_text(env.get_template("legal.html").render(
                **common, page="legal", root="", path=f"{doc}.html", doc=doc, title=t[key]), encoding="utf-8")
        for v in views:
            lk.start(f"{lang}/match/{v['slug']}")
            (out / "match" / f"{v['slug']}.html").write_text(env.get_template("match.html").render(
                **common, page="matches", sport="foot", sp=sport_pages("foot"), m=v, root="../",
                path=f"match/{v['slug']}.html"), encoding="utf-8")
        # Matchs terminés : leur ancienne adresse (lien partagé) montre ce que disait l'analyse
        tpl = env.get_template("match_past.html")
        for e, mid, rec in past:
            pv = _past_view(e, mid, rec, lang, links)
            lk.start(f"{lang}/match/{pv['slug']}")
            (out / "match" / f"{pv['slug']}.html").write_text(tpl.render(
                **common, page="historique", m=pv, root="../", path=f"match/{pv['slug']}.html", noindex=True),
                encoding="utf-8")

    if bhist is not None:
        bhistory.save(bhist, PUBLIC, now)
    lk.start("site")
    _site_pages(env, hist, today, slugs, sim, cfg, site, version, now, odds_api)
    # Adresse inconnue (vieux lien de match…) : page 404 qui renvoie vers l'historique ou l'accueil
    (PUBLIC / "404.html").write_text(env.get_template("404.html").render(
        lang="fr", t=i18n.UI["fr"], t_en=i18n.UI["en"], version=version), encoding="utf-8")
    fonts = sorted(f"/assets/fonts/{f.name}" for f in (HERE / "static" / "fonts").glob("*.woff2"))
    (PUBLIC / "sw.js").write_text((HERE / "sw.template.js").read_text(encoding="utf-8")
                                  .replace("__VERSION__", version).replace("'__FONTS__'", json.dumps(fonts)[1:-1])
                                  .replace("__ALERTS__", _alerts_url(cfg)),
                                  encoding="utf-8")
    (PUBLIC / "manifest.webmanifest").write_text(json.dumps({
        "name": "Probalis", "short_name": "Probalis", "description": "La science du pari · The science of betting",
        "id": "/", "start_url": "/app/", "scope": "/", "display": "standalone", "background_color": "#FFFFFF", "theme_color": "#FFFFFF",
        "icons": [{"src": "/icons/icone-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
                  {"src": "/icons/icone-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
                  {"src": "/icons/icone-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}],
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    # Données complètes (probabilités) : seulement dans le dossier protégé, envoyé après vérification du compte
    tk = {lang: _ticket_data(data["matches"], lang, now) for lang in i18n.LANGS}
    for lang in i18n.LANGS:  # basket dans le même constructeur de coupons (23/12/2026)
        tk[lang]["matches"] = sorted(tk[lang]["matches"] + basket_site.ticket_matches(bdata, lang, now),
                                     key=lambda x: x["k"])
    lk_dir = _lk_dir(cfg)
    _write_locked(lk, tk, version, data, PUBLIC / lk_dir)
    al = _alerts_data(data["matches"], refs, now)
    # Basket dans les mêmes alertes (23/12/2026) : cloche, équipes suivies, début, mi-temps et fin du match
    al["matches"] = sorted(al["matches"] + basket_site.alerts_matches(bdata, now, ALERTS_WINDOW), key=lambda x: x["k"])
    _dump(PUBLIC / lk_dir / "data" / "alerts.json", al, lk_dir != "lk")
    _write_guard(cfg, lk_dir)
    _write_live()
    history.save(hist, PUBLIC / "data", now)
    _dump(PUBLIC / "data" / "results.json", _results_data(hist, now, bhist))  # carnet « Mes paris » (foot et basket)
    _dump(PUBLIC / "data" / "today.json", today_message(data, now))  # notification du matin (fonction alerts)
    _write_seo(site["site_url"] or DEFAULT_SITE_URL, now)
    n_logos = LOGOS.publish(PUBLIC)
    print(f"Logos : {n_logos // 2} publiés sur notre site" + (f", {len(LOGOS.missing)} encore chez TheSportsDB"
                                                              if LOGOS.missing else ""))
    return PUBLIC
