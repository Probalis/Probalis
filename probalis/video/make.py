"""Vidéo du jour pour TikTok / Reels (1080 × 1920), refaite le 25/12/2026 : une voix explique, sous-titres en gros.

Calendrier (window.py, décisions du 25/12/2026) :
- 25/12/2026 : la vidéo du jour est la présentation de l'appli (presentation.py), pas de pronostics.
- Du 26/12/2026 au 8/1/2027, pronostics en clair (toujours tirés des vraies analyses, data/cache/video-fr.json écrit
  par la construction du site) :
  1. « Hier, on avait annoncé N choix : X gagnés, Y perdus » (les choix dits par la vidéo de la veille, à partir du
     27/12 ; « en attente » s'ils ne sont pas réglés).
  2. Accroche : « Voici nos choix d'aujourd'hui » (le 26/12) ou « Et aujourd'hui, … voici nos choix », et les matchs.
  3. Chaque match du jour : le match, l'heure du Cameroun, le choix (n° 1 de chaque niveau que porte le match), notre
     chance en %, puis une ou deux raisons courtes tirées de l'analyse (facteurs du moteur, buts ou points attendus,
     forme, bilan de la saison).
  4. Fin : lien dans la bio, « 18+ · Des chances, pas des certitudes ».
- Avant et après (« preuve + mystère » du 23/12/2026, comme la vitrine) : bilan du dernier jour réglé (foot puis
  basket), notre forme sur 7 jours, puis les matchs du jour avec le choix caché, « gratuit avec un compte ».

Mode « nouveauté » (à la main, nouveau championnat ou nouveau sport) : « Du nouveau chez Probalis », le nom, une ou
deux phrases, les prochains matchs réels de la compétition s'il y en a, puis la fin. Même voix, même style.

Fabrication : chaque phrase est lue par la voix de synthèse (voice.py, Piper) ; chaque scène dure le temps de ses
phrases. Une page HTML animée, calculée image par image (video.html), est photographiée par Chrome sans écran
(capture.mjs) ; ffmpeg (paquet imageio-ffmpeg) en fait un MP4 avec la voix, la musique (sound.py, baissée sous la voix)
et les bruitages.

Mots : « choix », « chances », « analyse » ; jamais « pari sûr », « mise », gains promis, noms de bookmakers ni codes
(règles TikTok, docs/strategie-reseaux.md).

  python -m probalis video              fabrique la vidéo du jour si elle n'existe pas encore (à partir de 6 h,
                                        heure du Cameroun), puis la recopie dans public/video/
  python -m probalis video --force      la refait même si elle existe
  python -m probalis video --out DOSSIER --fps 30   essai : écrit seulement dans DOSSIER
  python -m probalis video --nouveau "Elite One du Cameroun" [--ligue CODE] [--texte "Phrase. Autre phrase."]
                                        [--out DOSSIER]  vidéo d'annonce (dans data/cache/video/nouveau-<jour>/)
  python -m probalis video --presentation [--demo DOSSIER] [--serveur ADRESSE] [--out DOSSIER] [--memes-captures]
                                        présentation de l'appli (presentation.py), gardée dans
                                        probalis/video/presentation/ ; le 25/12/2026, elle est la vidéo du jour
"""
from __future__ import annotations

import functools
import http.server
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from datetime import date, datetime, timezone
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup

from ..core.names import clean_team
from ..site import i18n, picks
from ..site.icons import PATHS, logo_mark
from . import window
from .window import unlocked

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PUBLIC = ROOT / "public"
CACHE = ROOT / "data" / "cache"
SITE = "probalis.pages.dev"
FPS = 30          # 30 images/s : la norme de TikTok, et deux fois moins de captures que 60
HOUR = 6            # pas avant 6 h (heure du Cameroun) : les matchs de la nuit sont réglés
KEEP_DAYS = 3
MAX_MB = 22         # Cloudflare Pages refuse les fichiers de plus de 25 Mio : au-delà, l'image est recompressée
MAX_MATCHES = 6     # au plus 6 matchs dans la vidéo (≈ 12 s chacun)
BROWSERS = [os.environ.get("PROBALIS_CHROME") or "",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            "/usr/bin/google-chrome", "/usr/bin/google-chrome-stable", "/usr/bin/chromium", "/usr/bin/chromium-browser"]

GAP_LINE = 0.22     # silence entre deux phrases d'une scène
GAP_SCENE = 0.42    # entre deux scènes (la nouvelle entre pendant ce temps)
LEAD = 0.55         # première phrase : après le coup d'ouverture

# Textes écrits à l'écran (les phrases dites sont fabriquées dans script()) ; jamais d'anglais
TX = {
    "won": "gagnés", "on_n": "sur {n}",
    "proof_chip": "Bilan · {d}", "proof_chip_sp": "{sport} · Bilan · {d}",
    "forme_chip": "Notre forme · 7 jours",
    "announced": "Chances annoncées", "real": "Choix gagnés",
    "foot": "Foot", "basket": "Basket",
    "tz": "Heure du Cameroun",
    "today_chip": "{d}",
    "hook_t1": "Les affiches", "hook_t2": "du jour",
    "locked": "Notre choix : <b>gratuit avec un compte</b>",
    "why": "Pourquoi",
    "chance": "de chances",
    "bio": "Lien dans la bio",
    "legal": "Des chances, pas des certitudes.",
    "outro_t": ("Toutes les stats,", "match par match."),
    "outro_locked": ("Nos choix du jour :", "gratuits avec un compte"),
    "news_chip": "Du nouveau",
    "news_t": "Du nouveau chez",
}

_JOURS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
_MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre",
         "décembre")
_NUM = {1: "un", 2: "deux", 3: "trois", 4: "quatre", 5: "cinq", 6: "six"}
_ORD = {1: "Premier", 2: "Deuxième", 3: "Troisième", 4: "Quatrième", 5: "Cinquième", 6: "Sixième"}


def clean(name: str) -> str:
    """Nom d'équipe sans sponsor bookmaker (« Crvena Zvezda Meridianbet » -> « Crvena Zvezda »)."""
    return clean_team(name)


def long_day(d: date) -> str:
    return f"{_JOURS[d.weekday()]} {d.day} {_MOIS[d.month - 1]}"


def _n(pct: str) -> str:
    m = re.search(r"\d+", pct or "")
    return m.group(0) if m else "?"


def _dec(x: float, digits: int = 1) -> str:
    return f"{x:.{digits}f}".replace(".", ",")


def _cap(s: str) -> str:
    return s[:1].upper() + s[1:]


def _low(s: str) -> str:
    """Libellé dans une phrase : « Plus de 1,5 buts » -> « plus de 1,5 buts », mais « Victoire Arsenal » garde sa
    majuscule s'il commence par un nom propre (rien à baisser après le premier mot)."""
    first = s.split(" ", 1)[0]
    if first in ("Plus", "Moins", "Victoire", "Match", "Les", "Une", "Égalité", "Nul", "Pas"):
        return s[:1].lower() + s[1:]
    return s


def _ko(iso: str) -> datetime:
    return datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(picks.DAY_TZ)


def _hour_said(ko: datetime) -> str:
    return f"{ko.hour} heures" if ko.minute == 0 else f"{ko.hour} heures {ko.minute}"


# --- Les raisons d'un choix (vraies données de l'analyse, jamais inventées) -----------------------------------------

def _rank(kind: str, team: str, f: dict) -> str | None:
    r, n = int(f.get("rank") or 0), int(f.get("n") or 0)
    if not r or not n:
        return None
    noun = "attaque" if kind == "att" else "défense"
    top, bottom = max(1, round(n / 3)), n - max(1, round(n / 3)) + 1
    if r == 1:
        return f"{team} a la meilleure {noun}, sur {n} équipes"
    if r <= top:
        return f"{team} a la {r}e meilleure {noun}, sur {n} équipes"
    if r >= bottom:
        return f"{team} a l'une des {noun}s les plus faibles : {r}e sur {n}"
    return None


def _form_line(team: str, res: list, unbeaten: bool = False) -> str | None:
    res = [r for r in res or [] if r in ("W", "D", "L")]
    n = len(res)
    if n < 4:
        return None
    w, lost = res.count("W"), res.count("L")
    if unbeaten and lost == 0:
        return f"{team} n'a perdu aucun de ses {n} derniers matchs"
    if w >= 3:
        return f"{team} a gagné {w} de ses {n} derniers matchs"
    return None


def reasons_foot(pk: dict, f: dict, home: str, away: str) -> list[str]:
    """Une ou deux raisons courtes pour un choix du foot, dans l'ordre où on les dit."""
    key, sel, line = pk.get("key") or "", pk.get("sel") or "", pk.get("line")
    names = {"h": home, "a": away}
    xg = f.get("xg") or []
    lam, mu = (float(xg[0]), float(xg[1])) if len(xg) == 2 else (None, None)
    side, goals = None, None             # équipe soutenue ; « up » plus de buts, « down » moins
    if key in ("1x2", "dnb") or key == "dc":
        side = "h" if sel.startswith("1") and sel != "12" else ("a" if sel in ("2", "X2") else None)
    elif key in ("tt1", "tt2"):
        side, goals = ("h" if key == "tt1" else "a"), ("up" if sel == "over" else "down")
    elif key == "ou":
        goals = "up" if sel == "over" else "down"
    elif key == "btts":
        goals = "up" if sel == "yes" else "down"

    def good(fx: dict) -> bool:
        k, s, d = fx.get("k"), fx.get("side"), float(fx.get("d") or 0)
        r, n = int(fx.get("rank") or 0), int(fx.get("n") or 0)
        strong = bool(r and n and r <= max(1, round(n / 3)))
        weak = bool(r and n and r >= n - max(1, round(n / 3)) + 1)
        if side and goals is None:
            opp = "a" if side == "h" else "h"
            return ((k in ("att", "def") and s == side and strong) or (k in ("att", "def") and s == opp and weak)
                    or (k == "home" and side == "h" and d >= 0.2) or (k == "form" and s == side and d > 0))
        if goals == "up":
            ok_side = side is None or (k == "att" and s == side) or (k == "def" and s != side)
            return ok_side and ((k == "att" and strong) or (k == "def" and weak) or (k == "shots" and d > 0))
        if goals == "down":
            ok_side = side is None or (k == "att" and s == side) or (k == "def" and s != side)
            return ok_side and ((k == "def" and strong) or (k == "att" and weak))
        return False

    def say(fx: dict) -> str | None:
        k, team = fx.get("k"), names.get(fx.get("side"), home)
        if k in ("att", "def"):
            return _rank(k, team, fx)
        if k == "home":
            return f"L'avantage du terrain compte pour {home}"
        if k == "form":
            return f"{team} est en forme en ce moment"
        if k == "shots":
            return f"{team} se crée plus d'occasions que ses buts ne le montrent"
        return None

    facts = [s for fx in (f.get("factors") or []) if fx.get("k") != "market" and good(fx) if (s := say(fx))]
    out: list[str] = []
    if goals and lam is not None:
        if side:
            x = lam if side == "h" else mu
            out.append(f"On attend {_dec(x)} but{'s' if x >= 2 else ''} pour {names[side]}")
        else:
            out.append(f"On attend {_dec(lam + mu)} buts dans ce match")
        out += facts[:1]
    elif side:
        out += facts[:1]
        fl = _form_line(names[side], (f.get("form") or {}).get(side), unbeaten=key == "dc")
        if fl:
            out.append(fl)
        if lam is not None and len(out) < 2:
            x, y = (lam, mu) if side == "h" else (mu, lam)
            if x > y:
                out.append(f"On attend {_dec(x)} buts pour {names[side]}, contre {_dec(y)}")
        out += facts[1:2]
    else:
        out += facts[:2]
    if not out:  # corners, cartons… : la raison principale de l'analyse du match
        why = (f.get("why") or [])
        if why and "bookmaker" not in why[0].lower() and len(why[0]) < 110:
            out.append(why[0])
    if any(fx.get("k") in ("data", "fragile", "lowdiv") for fx in f.get("factors") or []) and len(out) < 2:
        out.append("Attention : moins de données que d'habitude sur ces équipes")
    seen, res = set(), []
    for s in out:
        if s and s not in seen:
            seen.add(s)
            res.append(s)
    return res[:2]


def reasons_basket(pk: dict, f: dict, home: str, away: str) -> list[str]:
    key, sel = pk.get("key") or "", pk.get("sel") or ""
    e = f.get("expect") or {}
    names = {"1": home, "2": away}
    out: list[str] = []
    hp, ap, tot = e.get("home_pts"), e.get("away_pts"), e.get("total")
    if key in ("bk_ml", "bk_hc", "bk_1x2_1h") and sel in ("1", "2") and hp is not None:
        x, y = (hp, ap) if sel == "1" else (ap, hp)
        team = names[sel]
        if x > y:
            out.append(f"On attend {round(x)} points pour {team}, contre {round(y)}")
        side = "h" if sel == "1" else "a"
        rec = (f.get("record") or {}).get(side)
        if rec and len(rec) == 2 and rec[0] > rec[1]:
            out.append(f"{team} : {rec[0]} victoires et {rec[1]} défaites cette saison")
        fl = _form_line(team, (f.get("form") or {}).get(side))
        if fl:
            out.insert(1, fl)
    elif key in ("bk_ou", "bk_ou_1h") and tot is not None:
        out.append(f"On attend {round(tot)} points sur le match")
    elif key in ("bk_tt1", "bk_tt2") and hp is not None:
        team, x = (home, hp) if key == "bk_tt1" else (away, ap)
        out.append(f"On attend {round(x)} points pour {team}")
    return out[:2]


def reasons_stats(sport: str, f: dict | None, home: str, away: str, fav: str) -> list[str]:
    """Vidéo « stats » (25/12/2026) : deux faits de l'analyse, sans aucun pari. fav : « h » ou « a », l'équipe que
    l'analyse voit devant."""
    if not f:
        return []
    names = {"h": home, "a": away}
    team = names[fav]
    out: list[str] = []
    if sport == "foot":
        xg = f.get("xg") or []
        if len(xg) == 2:
            out.append(f"On attend {_dec(float(xg[0]) + float(xg[1]))} buts dans ce match")
        for fx in f.get("factors") or []:
            if fx.get("k") in ("att", "def") and fx.get("side") == fav:
                r = _rank(fx["k"], team, fx)
                if r and "faibles" not in r:
                    out.append(r)
                    break
        fl = _form_line(team, (f.get("form") or {}).get(fav), unbeaten=True)
        if fl:
            out.append(fl)
    else:
        e = f.get("expect") or {}
        hp, ap = e.get("home_pts"), e.get("away_pts")
        if hp is not None and ap is not None:
            x, y = (hp, ap) if fav == "h" else (ap, hp)
            out.append(f"On attend {round(x)} points pour {team}, contre {round(y)}")
        rec = (f.get("record") or {}).get(fav)
        if rec and len(rec) == 2:
            out.append(f"{team} : {rec[0]} victoires et {rec[1]} défaites cette saison")
        fl = _form_line(team, (f.get("form") or {}).get(fav))
        if fl:
            out.insert(1, fl)
    return out[:2]


# --- Ce qu'on montre ------------------------------------------------------------------------------------------

def _proof(pr: dict | None, sport: str | None) -> dict | None:
    if not pr or not pr.get("picks"):
        return None
    lst = pr["picks"][:6]
    n = len(lst)
    gap = 14 if n <= 5 else 10
    h = min(132, int((600 - gap * (n - 1)) / n))
    dd = i18n.day_med(date.fromisoformat(pr["day"]), "fr")
    return {
        "day": pr["day"], "n": n, "won": sum(1 for c in lst if c["res"] == "won"), "h": h, "gap": gap,
        "rs": min(92, h - 26), "sport": sport,
        "chip": TX["proof_chip_sp"].format(sport=sport, d=dd) if sport else TX["proof_chip"].format(d=dd),
        "picks": [{**c, "home": clean(c["home"]), "away": clean(c["away"]), "label": clean(c["label"]),
                   "p": int(_n(c["pct"])) / 100, "pct_n": _n(c["pct"]),
                   "score": "-".join(str(x) for x in c["score"]) if c.get("score") else ""} for c in lst]}


def _forme(fm: dict | None) -> dict | None:
    if not fm or not fm.get("n"):
        return None
    days, i0 = [], 0
    for x in fm["days"]:
        days.append({"label": i18n.day_short(date.fromisoformat(x["d"]), "fr"), "lost": x["lost"], "won": x["won"],
                     "n": x["n"], "i0": i0})
        i0 += x["n"]
    rate = fm["won"] / fm["n"]
    ann = fm.get("ann") or rate
    return {"n": fm["n"], "won": fm["won"], "days": days, "rate": rate, "ann": ann,
            "rate_n": f"{rate * 100:.0f}", "ann_n": f"{ann * 100:.0f}",
            "dense": len(days) > 5 or max(x["n"] for x in days) > 6}


def _match(x: dict, show: bool = True) -> dict:
    """Un match du jour pour sa scène (vidéo « stats », 25/12/2026) : qui peut gagner, en %, et deux faits."""
    ko = _ko(x["kickoff"])
    home, away = clean(x["home"]), clean(x["away"])
    pr = x.get("probs") or {}
    pks = []
    if pr.get("p1") is not None and pr.get("p2") is not None:
        rows = [("Domicile", home, pr["p1"])] + ([("Nul", "Match nul", pr["px"])] if pr.get("px") is not None else []) \
            + [("Extérieur", away, pr["p2"])]
        for i, (tag, lab, p) in enumerate(rows):
            p = min(max(float(p), 0.0), 0.99)
            pks.append({"tier": tag, "label": lab, "p": p, "pct_n": f"{round(p * 100)}"})
    fav = "h" if float(pr.get("p1") or 0) >= float(pr.get("p2") or 0) else "a"
    why = reasons_stats(x["sport"], x.get("facts"), home, away, fav) if pks else []
    return {"sport": x["sport"], "league": x["league"], "home": home, "away": away, "home_crest": x["home_crest"],
            "away_crest": x["away_crest"], "time": ko.strftime("%H:%M"), "ko": ko, "picks": pks, "why": why,
            "n_tiers": len(x.get("tiers") or []) or 1}


def content(d: dict) -> dict:
    """Données de la construction -> blocs de la vidéo. Toujours la version « stats » depuis le 25/12/2026 : TikTok
    a retiré la vidéo qui parlait de paris (règle sur les jeux d'argent). Plus de choix, de bilan de nos paris, de
    forme de nos paris, de « hier on avait annoncé » ni de « 18+ » : seulement les matchs du jour et leurs stats."""
    today = date.fromisoformat(d["today"])
    out = {"today": d["today"], "show": True, "stats": True, "yday": None, "fete": window.fete(today),
           "proof": None, "proof_bk": None, "forme": None}
    tix = d.get("tickets") or []
    ms = []
    for sport in ("foot", "basket"):
        xs = sorted((x for x in tix if x["sport"] == sport), key=lambda x: x["kickoff"])
        ms += [_match(x) for x in xs]
    out["matches"] = [m for m in ms if m["picks"]][:MAX_MATCHES]
    return out


def _yday(y: dict | None, today: str) -> dict | None:
    """« Hier, nous avons fait ceci » : les choix montrés par la vidéo d'hier et leur résultat. On garde ceux que la
    vidéo avait vraiment dits (« shown » de son jour.json) quand on l'a ; un choix pas encore réglé est « en attente »."""
    if not y or not y.get("picks"):
        return None
    lst = list(y["picks"])
    meta = CACHE / "video" / y["day"] / "jour.json"
    if meta.is_file():
        try:
            shown = set(json.loads(meta.read_text(encoding="utf-8")).get("shown") or [])
        except (OSError, ValueError):
            shown = set()
        if shown:
            lst = [x for x in lst if x["id"] in shown]
    lst = [x for x in lst if x.get("res") != "void"][:6]
    if not lst:
        return None
    tiers = i18n.UI["fr"]
    pr = _proof({"day": y["day"], "picks": [{**x, "res": x.get("res") or "wait",
                                             "label": x["label"]} for x in lst]}, None)
    pr["chip"] = f"Hier · {i18n.day_med(date.fromisoformat(y['day']), 'fr')}"
    pr["done"] = sum(1 for x in pr["picks"] if x["res"] in ("won", "lost"))
    for x, src in zip(pr["picks"], lst):
        x["tier"] = tiers["tier_" + src["tier"]]
    return pr


# --- Décor des jours de fête (window.FETES) --------------------------------------------------------------------

_BULBS = ("#EF4444", "#FACC15", "#22C55E", "#60A5FA", "#F8FAFC")
_CONF = {"nouvel_an": ("#FACC15", "#FDE68A", "#F8FAFC", "#EAB308", "#22C55E"),
         "fete": ("#22C55E", "#FACC15", "#F472B6", "#60A5FA", "#F8FAFC")}


def decor(kind: str | None) -> dict | None:
    """Éléments du décor de fête, tirés toujours de la même façon (même image à chaque calcul) :
    « noel » : guirlande lumineuse en haut et neige ; « nouvel_an » / « fete » : confettis qui tombent."""
    if not kind:
        return None
    import random  # noqa: PLC0415
    rnd = random.Random(2512)
    out: dict = {"kind": kind, "flakes": [], "conf": [], "bulbs": [], "hat": kind == "noel"}
    if kind == "noel":
        for _ in range(64):
            sz = rnd.uniform(5, 15)
            out["flakes"].append({"x": round(rnd.uniform(0, 1080), 1), "y": round(rnd.uniform(0, 2000), 1),
                                  "v": round(30 + sz * 5 + rnd.uniform(0, 25), 1), "l": round(rnd.uniform(8, 34), 1),
                                  "d": round(rnd.uniform(0, 6.28), 2), "s": round(sz, 1),
                                  "o": round(rnd.uniform(0.35, 0.85), 2)})
        # guirlande : deux arcs qui pendent au-dessus de l'en-tête (zone sans texte de TikTok)
        arcs = [((-20, 40), (270, 175), (540, 52)), ((540, 52), (810, 175), (1100, 40))]
        k = 0
        for p0, p1, p2 in arcs:
            for i in range(1, 9):
                t = i / 9
                x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
                y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
                out["bulbs"].append({"x": round(x, 1), "y": round(y + 14, 1), "c": _BULBS[k % len(_BULBS)],
                                     "d": round(rnd.uniform(0, 6.28), 2)})
                k += 1
        out["wire"] = "M-20 40 Q270 175 540 52 Q810 175 1100 40"
    else:
        pal = _CONF.get(kind, _CONF["fete"])
        for _ in range(56):
            out["conf"].append({"x": round(rnd.uniform(0, 1080), 1), "y": round(rnd.uniform(0, 2000), 1),
                                "v": round(rnd.uniform(70, 170), 1), "l": round(rnd.uniform(10, 40), 1),
                                "d": round(rnd.uniform(0, 6.28), 2), "c": rnd.choice(pal),
                                "w": round(rnd.uniform(9, 16), 1), "h": round(rnd.uniform(16, 28), 1),
                                "r": round(rnd.uniform(-240, 240), 1)})
    return out


# --- Le texte dit (et écrit en sous-titres) -----------------------------------------------------------------------

def _and(r: str) -> str:
    """Deuxième raison : « Et on attend… », « Et Olympiacos a… » ; « Attention : … » reste tel quel."""
    if r.startswith("Attention"):
        return r
    first = r.split(" ", 1)[0]
    if first in ("On", "L'avantage"):
        return "Et " + r[:1].lower() + r[1:]
    return "Et " + r


def _when(day: str, today: str) -> str:
    dd, td = date.fromisoformat(day), date.fromisoformat(today)
    if (td - dd).days == 1:
        return "d'hier"
    return f"de {_JOURS[dd.weekday()]}"


def script(c: dict) -> list[dict]:
    """Scènes et leurs phrases : [{"kind", "lines": [{"text", "beat"}], ...}]. Le texte des phrases est aussi le
    sous-titre : la voix dit exactement ce qui est écrit."""
    today = c["today"]
    td = date.fromisoformat(today)
    ms = c["matches"]
    sports = {m["sport"] for m in ms}
    scenes: list[dict] = []
    n = len(ms)
    what = ", foot et basket," if sports == {"foot", "basket"} else (" de basket," if sports == {"basket"} else " de foot,")
    if c.get("fete"):   # jour de fête (window.FETES) : la vidéo s'ouvre sur les vœux
        scenes.append({"kind": "fete", "lines": [{"text": c["fete"]["voeux"], "beat": "t"}]})
    if ms:
        hook = [{"text": f"Les affiches d'aujourd'hui, {long_day(td)}, en stats.", "beat": "title"},
                {"text": f"{_cap(_NUM.get(n, str(n)))} match{'s' if n > 1 else ''}{what} analysé{'s' if n > 1 else ''} un par un.",
                 "beat": "list"}]
    else:
        hook = [{"text": f"Aujourd'hui, {long_day(td)}.", "beat": "title"},
                {"text": "Toutes les stats des matchs sont dans l'appli.", "beat": "list"}]
    scenes.append({"kind": "hook", "lines": hook})
    for i, m in enumerate(ms):
        lines = [{"text": f"{_ORD.get(i + 1, str(i + 1))} match : {m['home']} contre {m['away']}, à {_hour_said(m['ko'])}.",
                  "beat": "match"}]
        parts = [f"{'match nul' if pk['tier'] == 'Nul' else pk['label']} : {pk['pct_n']}\u00a0%" for pk in m["picks"]]
        lines.append({"text": "Qui peut gagner ? " + ", ".join(parts) + ".", "beat": "pick0"})
        for j, r in enumerate(m["why"][:2 if len(ms) <= 3 else 1]):
            first = (r[:1].lower() + r[1:]) if r.startswith(("On ", "L'")) else r
            lines.append({"text": f"À savoir : {first}." if j == 0 else _and(r) + ".", "beat": f"why{j}"})
        scenes.append({"kind": "match", "i": i, "lines": lines})
    scenes.append({"kind": "outro", "lines": [
        {"text": "Toutes les stats, match par match : lien dans la bio.", "beat": "cta"}]})
    return scenes


# --- Quand ça se passe ------------------------------------------------------------------------------------------

def timeline(scenes: list[dict], durs: list[list[float]]) -> tuple[dict, list[tuple]]:
    """Place chaque phrase et chaque scène dans le temps. durs[i][j] : durée de la phrase j de la scène i.
    Renvoie tl (scènes avec début s, fin e, moments « at » de chaque battement ; débuts des phrases) et les bruitages."""
    ev: list[tuple] = [("impact", 0.0)]
    t = LEAD
    out = []
    for i, (sc, ds) in enumerate(zip(scenes, durs)):
        s = 0.0 if i == 0 else round(t - GAP_SCENE, 3)
        at, lines = {}, []
        for ln, d in zip(sc["lines"], ds):
            at[ln["beat"]] = round(t, 3)
            lines.append((round(t, 3), round(t + d, 3)))
            t += d + GAP_LINE
        t += GAP_SCENE - GAP_LINE
        out.append({"s": s, "at": at, "lines": lines, "kind": sc["kind"]})
    end = round(t + 1.4, 3)
    for i, sc in enumerate(out):
        sc["e"] = round(out[i + 1]["s"] + 0.14, 3) if i + 1 < len(out) else end
        sc["v_end"] = sc["lines"][-1][1] if sc["lines"] else sc["s"]
        if i:
            ev.append(("whoosh", sc["s"] + 0.1))
    tl = {"scenes": out, "end": end, "voice_start": LEAD}
    return tl, ev


def captions(scenes: list[dict], tl: dict, said: list[list[dict]]) -> list[dict]:
    """Sous-titres : groupes de 1 à 3 mots (16 lettres au plus), coupés après la ponctuation ; le mot dit est surligné."""
    out = []
    for sc, T, ss in zip(scenes, tl["scenes"], said):
        for (t0, t1), info in zip(T["lines"], ss):
            words = [(w, t0 + a, t0 + b) for w, a, b in info["words"]]
            grp: list[tuple] = []
            for w in words:
                chars = sum(len(x[0]) + 1 for x in grp) + len(w[0])
                if grp and (len(grp) >= 3 or chars > 17):
                    out.append(grp)
                    grp = []
                grp.append(w)
                if w[0][-1:] in ",.:;?!":
                    out.append(grp)
                    grp = []
            if grp:
                out.append(grp)
    res = []
    for i, g in enumerate(out):
        a = g[0][1]
        nxt = out[i + 1][0][1] if i + 1 < len(out) else g[-1][2] + 0.3
        b = min(nxt, g[-1][2] + 0.45)
        res.append({"a": round(a, 3), "b": round(b, 3),
                    "w": [{"t": w.strip("«»"), "a": round(x, 3), "b": round(y, 3)} for w, x, y in g]})
    return res


def stills(tl: dict) -> list[float]:
    """Images du carrousel : la fin de chaque scène (après sa dernière phrase)."""
    return [round(min(sc["e"] - 0.3, sc["v_end"] + 0.4), 3) for sc in tl["scenes"]]


# --- Page, légende ----------------------------------------------------------------------------------------------

def page_html(c: dict, scenes: list[dict], tl: dict, caps: list[dict]) -> str:
    env = Environment(loader=FileSystemLoader(str(HERE)), autoescape=select_autoescape(["html"]))
    icons = {k: Markup(PATHS[k]) for k in ("lock", "check", "x")}
    return env.get_template("video.html").render(
        c=c, scenes=list(zip(scenes, tl["scenes"])), tl=tl, caps=caps, tx=TX, icons=icons,
        mark=logo_mark(50, bare=True), site=SITE, today_label=_cap(long_day(date.fromisoformat(c["today"]))),
        deco=decor((c.get("fete") or {}).get("deco")))


def caption(c: dict) -> str:
    """Légende TikTok de la vidéo « stats » : aucun mot de pari, ni cote, ni « 18+ » (règles TikTok, 25/12/2026)."""
    from .voice import CREDIT  # noqa: PLC0415
    lines = [c["fete"]["voeux"]] if c.get("fete") else []
    td = date.fromisoformat(c["today"])
    if c["matches"]:
        lines.append(f"Les affiches du {long_day(td)}, en stats :")
        for m in c["matches"]:
            pk = " · ".join(f"{'nul' if p['tier'] == 'Nul' else p['label']} {p['pct_n']} %" for p in m["picks"])
            lines.append(f"• {m['home']} – {m['away']} ({m['time']}) : {pk}")
        lines.append("Heures du Cameroun. Toutes les stats de chaque match dans l'appli : lien dans la bio.")
    else:
        lines.append("Toutes les stats des matchs du jour dans l'appli : lien dans la bio.")
    lines.append(_credit() + ".")
    tags = ["#football", "#foot", "#statsfoot"]
    leagues = {m["league"] for m in c["matches"] if m["sport"] == "basket"}
    if any(m["sport"] == "basket" for m in c["matches"]):
        tags.append("#basket")
        for lg, tag in (("NBA", "#NBA"), ("EuroLeague", "#EuroLeague"), ("EuroCup", "#EuroCup"), ("NCAA", "#NCAA")):
            if any(lg.lower() in x.lower() for x in leagues):
                tags.append(tag)
    tags.append("#probalis")
    return "\n\n".join(lines) + "\n\n" + " ".join(tags) + "\n"


# --- Vidéo « nouveauté » -------------------------------------------------------------------------------------------

def news_content(title: str, league: str | None = None, text: str | None = None, now: datetime | None = None) -> dict:
    """Annonce d'un nouveau championnat ou d'un nouveau sport. Les matchs montrés sont les vrais prochains matchs de la
    compétition (data/cache/site-matches.json), jamais inventés ; sans code de compétition, aucun match."""
    now = now or datetime.now(timezone.utc)
    ms = []
    if league:
        src = CACHE / "site-matches.json"
        data = json.loads(src.read_text(encoding="utf-8")) if src.is_file() else {}
        pool = list(data.get("matches") or []) + list((data.get("basket") or {}).get("matches") or [])
        for m in pool:
            if m.get("league") != league:
                continue
            ko = datetime.fromisoformat(m["kickoff"].replace("Z", "+00:00"))
            if ko < now:
                continue
            ms.append({"home": clean(m["home"]["name"]), "away": clean(m["away"]["name"]), "ko": ko.astimezone(picks.DAY_TZ)})
        ms.sort(key=lambda x: x["ko"])
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text or "") if s.strip()]
    return {"title": title, "league": league, "matches": ms[:3], "text": sentences[:3],
            "today": picks.day_key(now)}


def news_script(n: dict) -> list[dict]:
    sc = [{"kind": "news_hook", "lines": [{"text": "Du nouveau chez Probalis !", "beat": "title"}]},
          {"kind": "news_title", "lines": [{"text": f"{n['title']} arrive dans l'appli.", "beat": "name"}]
           + [{"text": s if s[-1:] in ".!?" else s + ".", "beat": f"t{i}"} for i, s in enumerate(n["text"])]}]
    if n["matches"]:
        m0 = n["matches"]
        lines = [{"text": "Les prochains matchs analysés :", "beat": "list"}]
        for i, m in enumerate(m0):
            lines.append({"text": f"{m['home']} contre {m['away']}, {_JOURS[m['ko'].weekday()]} à {_hour_said(m['ko'])}.",
                          "beat": f"m{i}"})
        sc.append({"kind": "news_matches", "lines": lines})
    sc.append({"kind": "outro", "lines": [
        {"text": "Les stats de chaque match sont dans l'appli : lien dans la bio.", "beat": "cta"}]})
    return sc


def news_caption(n: dict) -> str:
    from .voice import CREDIT  # noqa: PLC0415
    lines = [f"Du nouveau chez Probalis : {n['title']} arrive dans l'appli."] + n["text"]
    if n["matches"]:
        lines.append("Prochains matchs analysés : " + ", ".join(
            f"{m['home']} – {m['away']} ({_JOURS[m['ko'].weekday()]} {m['ko'].strftime('%H:%M')})" for m in n["matches"])
            + ". Heures du Cameroun.")
    lines += ["Les stats de chaque match sont dans l'appli. Lien dans la bio.", _credit() + "."]
    return "\n\n".join(lines) + "\n\n#football #foot #statsfoot #probalis\n"


# --- Fabrication --------------------------------------------------------------------------------------------------

def _chrome() -> str:
    for b in BROWSERS:
        if b and Path(b).is_file():
            return b
    for name in ("google-chrome", "chromium", "chrome", "msedge"):
        p = shutil.which(name)
        if p:
            return p
    raise SystemExit("Vidéo : Chrome introuvable (réglage PROBALIS_CHROME).")


def _serve(html: str, extra_dir: Path | None = None) -> tuple[http.server.ThreadingHTTPServer, int]:
    """Sert la page de la vidéo, public/ (polices, logos) et, pour la présentation, les captures sous /__shots/."""
    body = html.encode("utf-8")

    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):  # noqa: D401
            pass

        def do_GET(self):  # noqa: N802
            if self.path.split("?")[0] == "/__video.html":
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif extra_dir and self.path.startswith("/__shots/"):
                f = extra_dir / Path(self.path.split("?")[0]).name
                data = f.read_bytes() if f.is_file() else b""
                self.send_response(200 if data else 404)
                self.send_header("Content-Type", "image/png")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            else:
                super().do_GET()

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=str(PUBLIC)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1]


def _speak(scenes: list[dict], rec_dir: Path | None = None) -> list[list[dict]]:
    """Voix de chaque phrase. rec_dir : phrases déjà enregistrées (ElevenLabs), 00.mp3, 01.mp3… dans l'ordre des
    phrases de la vidéo ; une phrase sans fichier est dite par Piper."""
    from . import voice as vc  # noqa: PLC0415
    v = vc.Voice()
    global VOICE_USED
    if not rec_dir and vc.eleven_key():   # voix ElevenLabs (clé ELEVENLABS_API_KEY) : toutes les phrases ou aucune
        try:
            files = [[vc.eleven_mp3(ln["text"]) for ln in sc["lines"]] for sc in scenes]
            VOICE_USED = "elevenlabs"
            return [[v.recorded(ln["text"], f) for ln, f in zip(sc["lines"], fs)] for sc, fs in zip(scenes, files)]
        except Exception as e:  # noqa: BLE001
            print(f"  voix ElevenLabs impossible ({type(e).__name__}: {str(e)[:120]}) : voix Piper pour toute la vidéo")
    out, k = [], 0
    for sc in scenes:
        row = []
        for ln in sc["lines"]:
            f = rec_dir / f"{k:02d}.mp3" if rec_dir else None
            row.append(v.recorded(ln["text"], f) if f and f.is_file() else v.say(ln["text"]))
            k += 1
        out.append(row)
    VOICE_USED = "elevenlabs" if rec_dir else "piper"
    return out


VOICE_USED = "piper"   # voix de la dernière vidéo fabriquée (pour le crédit de la légende)


def _credit() -> str:
    from .voice import CREDIT, ELEVEN_CREDIT  # noqa: PLC0415
    return ELEVEN_CREDIT if VOICE_USED == "elevenlabs" else CREDIT


def _voice_track(said: list[list[dict]], tl: dict, sr_out: int) -> tuple:
    """Piste de la voix (mono, sr_out) et les moments où elle parle (pour baisser la musique)."""
    import numpy as np  # noqa: PLC0415
    from scipy.signal import resample_poly  # noqa: PLC0415
    n = int(tl["end"] * sr_out) + 1
    buf = np.zeros(n, dtype=np.float64)
    spans = []
    for ss, T in zip(said, tl["scenes"]):
        for info, (t0, t1) in zip(ss, T["lines"]):
            g = math.gcd(sr_out, info["sr"])
            y = resample_poly(info["audio"].astype(np.float64), sr_out // g, info["sr"] // g)
            i = int(round(t0 * sr_out))
            y = y[:max(0, n - i)]
            buf[i:i + len(y)] += y
            spans.append((t0, t0 + len(y) / sr_out))
    return buf, spans


def _ev_from_beats(scenes: list[dict], tl: dict, c: dict | None) -> list[tuple]:
    """Bruitages calés sur les battements des scènes."""
    ev = []
    for sc, T in zip(scenes, tl["scenes"]):
        at = T["at"]
        k = sc["kind"]
        if k == "proof" and c:
            p = c[sc["key"]]
            for i, x in enumerate(p["picks"]):
                if x["res"] in ("won", "lost"):
                    ev.append(("win" if x["res"] == "won" else "loss", T["stamps"][i]))
        elif k == "forme":
            for i, (a, lost) in enumerate(T["dot_ts"]):
                ev.append(("tick", a, i, lost))
            ev.append(("swell", at["bars"]))
        elif k == "match":
            for b in at:
                if b.startswith("pick"):
                    ev.append(("pop", at[b] + 0.1))
                    ev.append(("swish", at[b] + 0.05))
                elif b.startswith("why"):
                    ev.append(("tick", at[b] + 0.05, 3, False))
        elif k == "locked":
            for a in T.get("rows", []):
                ev.append(("flip", a))
            ev.append(("lock", at["lock"] + 0.1))
            ev.append(("shimmer", at["lock"] + 0.3))
        elif k == "outro":
            ev.append(("logo", T["s"] + 0.25))
        elif k == "fete":
            ev.append(("riser", 0.0, 0.5))
            ev.append(("shimmer", at["t"] + 0.2))
        elif k in ("news_hook",):
            ev.append(("riser", 0.0, 0.5))
        elif k == "news_title":
            ev.append(("shimmer", at["name"]))
    return ev


def _decorate(scenes: list[dict], tl: dict, c: dict | None) -> None:
    """Moments propres à chaque scène (cartes, coches, points), calés sur ses phrases."""
    for sc, T in zip(scenes, tl["scenes"]):
        at, k = T["at"], sc["kind"]
        if k == "proof" and c:
            p = c[sc["key"]]
            T["cards"] = [round(T["s"] + 0.35 + 0.09 * i, 3) for i in range(p["n"])]
            a0, a1 = at["count"] + 0.5, max(at["stamps"] + 0.6, at["count"] + 0.5 + 0.3 * p["n"])
            step = (a1 - a0) / max(1, p["n"] - 1) if p["n"] > 1 else 0
            step = min(step, 0.45)
            T["stamps"] = [round(a0 + step * i, 3) for i in range(p["n"])]
            T["wins"] = [T["stamps"][i] for i, x in enumerate(p["picks"]) if x["res"] == "won"]
        elif k == "forme" and c and c.get("forme"):
            f = c["forme"]
            flat = [lost for dd in f["days"] for lost in dd["lost"]]
            span = max(0.8, T["lines"][0][1] - at["dots"] - 0.2)
            step = min(0.12, span / max(1, len(flat)))
            dots = [round(at["dots"] + 0.15 + step * i, 3) for i in range(len(flat))]
            T["dots"] = dots
            T["dot_ts"] = list(zip(dots, flat))
            T["wins"] = [dots[i] for i, lost in enumerate(flat) if not lost]
            T["rows"] = [round(T["s"] + 0.3 + 0.06 * i, 3) for i in range(len(f["days"]))]
        elif k == "locked":
            T["rows"] = [round(at["list"] + 0.2 + 0.3 * i, 3) for i in range(len(sc["idx"]))]
        elif k == "hook" and c:
            T["rows"] = [round(at["list"] + 0.1 + 0.16 * i, 3) for i in range(len(c["matches"]))]
        elif k == "match" and c:   # vidéo « stats » : les pourcentages apparaissent l'un après l'autre
            for j in range(1, len(c["matches"][sc["i"]]["picks"])):
                at.setdefault(f"pick{j}", round(at["pick0"] + 0.45 * j, 3))
        elif k == "news_matches":
            T["rows"] = [at[f"m{i}"] for i in range(len(sc["lines"]) - 1)]


def _encode(html: str, tl: dict, ev: list[tuple], voice: tuple | None, out_dir: Path, name: str, fps: int,
            extra_dir: Path | None = None) -> tuple[Path, list]:
    import imageio_ffmpeg  # noqa: PLC0415
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    node = shutil.which("node")
    if not node:
        raise SystemExit("Vidéo : Node.js introuvable.")
    ts = stills(tl)
    shots = [{"t": t, "out": str(out_dir / f"{name}-{i + 1}.jpg")} for i, t in enumerate(ts)]
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "stills.json").write_text(json.dumps(shots), encoding="utf-8")
        srv, port = _serve(html, extra_dir)
        try:
            silent = tmp / "image.mp4"
            r = subprocess.run([node, str(HERE / "capture.mjs"), _chrome(), str(tmp / "profil"),
                                f"http://127.0.0.1:{port}/__video.html", ffmpeg, str(silent), str(fps), str(tl["end"]),
                                str(tmp / "stills.json")], timeout=2400)
        finally:
            srv.shutdown()
        if r.returncode != 0 or not silent.is_file():
            raise SystemExit("Vidéo : capture des images impossible.")
        if silent.stat().st_size > (MAX_MB - 2) * 1e6:  # place gardée pour le son
            kbps = int((MAX_MB - 2) * 8e3 * 0.92 / tl["end"])
            small = tmp / "image-petite.mp4"
            subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", str(silent), "-c:v", "libx264",
                            "-preset", "slow", "-b:v", f"{kbps}k", "-maxrate", f"{kbps}k", "-bufsize", f"{2 * kbps}k",
                            "-pix_fmt", "yuv420p", "-profile:v", "high", "-r", str(fps), "-g", str(fps * 2),
                            "-movflags", "+faststart", str(small)], check=True)
            print(f"  image recompressée à {kbps} kbit/s (limite de {MAX_MB} Mo)")
            silent = small
        from .sound import render as sound  # noqa: PLC0415
        wav = sound(ev, tl["end"], tmp / "son.wav", (tl["voice_start"] - 0.05, tl["scenes"][-1]["s"]), voice=voice)
        mp4 = out_dir / f"{name}.mp4"
        subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", str(silent), "-i", str(wav),
                        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                        "-shortest", "-movflags", "+faststart", str(mp4)], check=True)
    return mp4, shots


def build_video(c: dict | None, scenes: list[dict], out_dir: Path, name: str, fps: int, html_only: bool = False,
                news: dict | None = None, html_fn=None, decorate=None, events=None,
                extra_dir: Path | None = None, rec_dir: Path | None = None) -> dict:
    """Voix, minutage, page, puis (sauf html_only) capture et MP4. html_fn / decorate / events / extra_dir : pour la
    présentation de l'appli (presentation.py) ; rec_dir : phrases enregistrées par ElevenLabs (voir _speak)."""
    from .sound import SR  # noqa: PLC0415
    said = _speak(scenes, rec_dir)
    durs = [[x["dur"] for x in ss] for ss in said]
    tl, ev = timeline(scenes, durs)
    _decorate(scenes, tl, c)
    if decorate:
        decorate(scenes, tl)
    ev += _ev_from_beats(scenes, tl, c)
    if events:
        ev += events(scenes, tl)
    caps = captions(scenes, tl, said)
    out_dir.mkdir(parents=True, exist_ok=True)
    if html_fn:
        html = html_fn(scenes, tl, caps)
    elif news:
        html = news_html(news, scenes, tl, caps)
    else:
        html = page_html(c or {"today": "", "show": False, "matches": []}, scenes, tl, caps)
    (out_dir / "page.html").write_text(html, encoding="utf-8")
    (out_dir / "texte.txt").write_text("\n".join(ln["text"] for sc in scenes for ln in sc["lines"]) + "\n",
                                       encoding="utf-8")
    if html_only:
        return {"dir": out_dir, "tl": tl}
    t0 = time.time()
    voice = _voice_track(said, tl, SR)
    mp4, shots = _encode(html, tl, ev, voice, out_dir, name, fps, extra_dir)
    return {"mp4": mp4, "shots": shots, "tl": tl, "secs": time.time() - t0}


def news_html(n: dict, scenes: list[dict], tl: dict, caps: list[dict]) -> str:
    env = Environment(loader=FileSystemLoader(str(HERE)), autoescape=select_autoescape(["html"]))
    icons = {k: Markup(PATHS[k]) for k in ("lock", "check", "x")}
    c = {"today": n["today"], "show": False, "matches": [], "news": n}
    return env.get_template("video.html").render(
        c=c, scenes=list(zip(scenes, tl["scenes"])), tl=tl, caps=caps, tx=TX, icons=icons,
        mark=logo_mark(50, bare=True), site=SITE, today_label="")


def render(lang: str = "fr", out_dir: Path | None = None, fps: int = FPS, html_only: bool = False) -> dict | None:
    src = CACHE / f"video-{lang}.json"
    if not src.is_file():
        print("Vidéo : pas de données (lancer d'abord la construction du site).")
        return None
    d = json.loads(src.read_text(encoding="utf-8"))
    c = content(d)
    if not c["proof"] and not c["proof_bk"] and not c["matches"]:
        print("Vidéo : rien à montrer aujourd'hui (ni bilan réglé, ni match à venir).")
        return None
    scenes = script(c)
    day = d["today"]
    out_dir = out_dir or CACHE / "video" / day
    name = f"probalis-{day}"
    r = build_video(c, scenes, out_dir, name, fps, html_only)
    if html_only:
        return {"day": day, **r}
    mp4, tl = r["mp4"], r["tl"]
    cap = caption(c)
    (out_dir / f"{name}.txt").write_text(cap, encoding="utf-8")
    meta = {"day": day, "built": datetime.now(timezone.utc).isoformat(timespec="seconds"), "duration": tl["end"],
            "fps": fps, "voice": VOICE_USED, "mp4": mp4.name, "mb": round(mp4.stat().st_size / 1e6, 1),
            "images": [Path(s["out"]).name for s in r["shots"]], "caption": cap, "unlocked": False,
            "kind": "stats", "shown": [],
            "proof": c["proof"] and f"{c['proof']['won']}/{c['proof']['n']}",
            "proof_bk": c["proof_bk"] and f"{c['proof_bk']['won']}/{c['proof_bk']['n']}",
            "matches": [f"{m['home']} – {m['away']}" for m in c["matches"]]}
    (out_dir / "jour.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Vidéo du jour : {mp4.name} ({meta['mb']} Mo, {tl['end']:.1f} s) et {len(r['shots'])} images "
          f"en {r['secs']:.0f} s.")
    return meta


def render_news(title: str, league: str | None, text: str | None, out_dir: Path | None = None, fps: int = FPS,
                html_only: bool = False) -> dict:
    n = news_content(title, league, text)
    scenes = news_script(n)
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:40] or "annonce"
    out_dir = out_dir or CACHE / "video" / f"nouveau-{n['today']}"
    name = f"probalis-nouveau-{slug}"
    r = build_video(None, scenes, out_dir, name, fps, html_only, news=n)
    if not html_only:
        (out_dir / f"{name}.txt").write_text(news_caption(n), encoding="utf-8")
        print(f"Vidéo « nouveauté » : {r['mp4']} ({r['tl']['end']:.1f} s).")
    return r


def publish(day: str) -> bool:
    """Recopie la vidéo du jour (et rien d'autre) dans public/video/, lue par Probalis Office."""
    src = CACHE / "video" / day
    if not (src / "jour.json").is_file() or not PUBLIC.is_dir():
        return False
    dst = PUBLIC / "video"
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True)
    for f in src.iterdir():
        if f.suffix == ".mp4" and f.stat().st_size > 25 * 2**20:  # refusée par Cloudflare : le site ne partirait pas
            print(f"Vidéo du jour : {f.name} trop lourde pour le site ({f.stat().st_size / 1e6:.1f} Mo), pas recopiée.")
            continue
        if f.suffix in (".mp4", ".jpg", ".txt", ".json") and f.name != "texte.txt":
            shutil.copy2(f, dst / f.name)
    return True


def _clean(today: str) -> None:
    base = CACHE / "video"
    if not base.is_dir():
        return
    for p in base.iterdir():
        try:
            old = (date.fromisoformat(today) - date.fromisoformat(p.name.removeprefix("nouveau-"))).days > KEEP_DAYS
        except ValueError:
            continue
        if old:
            shutil.rmtree(p, ignore_errors=True)


def _arg(argv: list[str], name: str) -> str | None:
    return argv[argv.index(name) + 1] if name in argv and argv.index(name) + 1 < len(argv) else None


def main(argv: list[str]) -> None:
    force = "--force" in argv
    fps = int(_arg(argv, "--fps") or FPS)
    out = Path(_arg(argv, "--out")) if _arg(argv, "--out") else None
    if "--presentation" in argv:
        from . import presentation  # noqa: PLC0415
        demo = _arg(argv, "--demo")
        presentation.build(Path(demo) if demo else None, out, fps, html_only="--html" in argv,
                           reuse_shots="--memes-captures" in argv, base=_arg(argv, "--serveur"))
        return
    if "--nouveau" in argv:
        render_news(_arg(argv, "--nouveau") or "Nouveau championnat", _arg(argv, "--ligue"), _arg(argv, "--texte"),
                    out_dir=out, fps=fps, html_only="--html" in argv)
        return
    if out:
        render(out_dir=out, fps=fps, html_only="--html" in argv)
        return
    now = datetime.now(timezone.utc)
    today = picks.day_key(now)
    src = CACHE / "video-fr.json"
    data_day = json.loads(src.read_text(encoding="utf-8")).get("today") if src.is_file() else None
    if data_day != today:
        print(f"Vidéo : données du {data_day}, pas d'aujourd'hui ({today}) : rien fabriqué.")
        return
    want = window.kind(today)
    meta = CACHE / "video" / today / "jour.json"
    have = meta.is_file()
    if have and want == "presentation":  # vidéo du matin d'une autre sorte (25/12/2026) : on la remplace
        try:
            have = json.loads(meta.read_text(encoding="utf-8")).get("kind") == want
        except (OSError, ValueError):
            have = False
    hour = now.astimezone(picks.DAY_TZ).hour
    if force or (not have and (hour >= HOUR or want == "presentation")):
        try:
            if want == "presentation":
                from . import presentation  # noqa: PLC0415
                presentation.install(today)
            else:
                render(fps=fps)
        except Exception as e:  # noqa: BLE001  une vidéo ratée n'arrête jamais le site
            print(f"Vidéo du jour : pas fabriquée ({type(e).__name__}: {e}).")
            if os.environ.get("PROBALIS_STRICT"):
                raise
    elif not have:
        print(f"Vidéo du jour : fabriquée à partir de {HOUR} h (heure du Cameroun).")
    _clean(today)
    if publish(today):
        print("Vidéo du jour recopiée dans public/video/.")


if __name__ == "__main__":
    main(sys.argv[1:])
