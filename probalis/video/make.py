"""Vidéo du jour (23/12/2026), choix du porteur du projet : « preuve + mystère ».

1. Accroche : « Ce qu'on avait dit. Ce qui s'est passé. »
2. La preuve : les choix « Prudent » du dernier jour entièrement réglé, chacun gagné ou perdu, avec le score ;
   puis la même chose pour le basket (23/12/2026), dans une deuxième scène.
3. Notre forme sur 7 jours : un point par choix, chances annoncées contre choix gagnés.
4. Les matchs du jour (foot, puis basket) en billets : le match, l'heure, le championnat, mais le choix reste caché,
   « gratuit avec un compte » (même règle que la vitrine : rien de pas encore joué montré sans compte).
5. Fin : logo, phrase de marque, adresse, « 18+ · Des chances, pas des certitudes ».

Tout vient des vraies analyses (data/cache/video-fr.json, écrit par la construction du site). Une page HTML animée,
calculée image par image (video.html), est photographiée par Chrome sans écran (capture.mjs) ; ffmpeg (paquet
imageio-ffmpeg) en fait un MP4 1080 × 1920 à 60 images/s avec le son fabriqué par sound.py.

Sorties (data/cache/video/<jour>/, recopiées dans public/video/ à chaque construction) : la vidéo, les images du
carrousel, la légende à coller (mots-clés autorisés par TikTok, voir docs/strategie-reseaux.md).

  python -m probalis video              fabrique la vidéo du jour si elle n'existe pas encore (à partir de 6 h,
                                        heure du Cameroun), puis la recopie dans public/video/
  python -m probalis video --force      la refait même si elle existe
  python -m probalis video --out DOSSIER --fps 30   essai : écrit seulement dans DOSSIER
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

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PUBLIC = ROOT / "public"
CACHE = ROOT / "data" / "cache"
SITE = "probalis.pages.dev"
FPS = 60
HOUR = 6            # pas avant 6 h (heure du Cameroun) : les matchs de la nuit sont réglés
KEEP_DAYS = 3
MAX_MB = 22         # Cloudflare Pages refuse les fichiers de plus de 25 Mio : au-delà, l'image est recompressée
BROWSERS = [os.environ.get("PROBALIS_CHROME") or "",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            "/usr/bin/google-chrome", "/usr/bin/google-chrome-stable", "/usr/bin/chromium", "/usr/bin/chromium-browser"]

# Mots de la vidéo : « choix » et « chances », jamais « pari sûr », « mise », bookmakers ni codes (règles TikTok)
TX = {
    "hooks": (("Ce qu'on", "avait dit.", "Ce qui", "s'est passé."),
              ("Nos chances", "annoncées.", "Nos vrais", "résultats."),
              ("On montre", "tout.", "Même quand", "on perd.")),
    "hook_chip": "{d} · Le bilan",
    "proof_chip": "{d} · Choix prudents",
    "proof_chip_sp": "{sport} · {d} · Choix prudents",
    "won": "gagnés", "on_n": "sur {n}",
    "forme_chip": "Notre forme · 7 jours",
    "announced": "Chances annoncées", "real": "Choix gagnés",
    "page_chip": "{sport} · {d}",
    "foot": "Foot", "basket": "Basket",
    "first_title": ("{sport} : les choix", "du jour sont prêts."),
    "second_title": ("Et en basket,", "{n} à suivre."),
    "tz": "Heures du Cameroun",
    "hidden1": "Notre choix : <b>gratuit avec un compte</b>",
    "hiddenN": "{n} choix : <b>gratuits avec un compte</b>",
    "motto": ("La vraie chance de chaque match.", "Et notre bilan, même les jours ratés."),
    "cta": ("Nos choix du jour :", "gratuits avec un compte"),
    "bio": "Lien dans la bio",
    "legal": "Des chances, pas des certitudes.",
}
BEAT = 0.5          # 120 battements par minute : les changements de scène et les coches tombent sur le temps


# Sponsors qui sont des bookmakers, dans certains noms d'équipes (« Crvena Zvezda Meridianbet Belgrade ») : jamais
# de nom de bookmaker dans une vidéo (règles TikTok, docs/strategie-reseaux.md).
_JOURS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
_MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre",
         "décembre")


def clean(name: str) -> str:
    return clean_team(name)


def long_day(d: date) -> str:
    return f"{_JOURS[d.weekday()]} {d.day} {_MOIS[d.month - 1]}"


def _n(pct: str) -> str:
    m = re.search(r"\d+", pct or "")
    return m.group(0) if m else "?"


def _matches_word(n: int) -> str:
    return f"{n} match" if n == 1 else f"{n} matchs"


# --- Ce qu'on montre ------------------------------------------------------------------------------------------

def _proof(pr: dict | None, sport: str | None) -> dict | None:
    """Scène « preuve » d'un sport (sport : « Foot » ou « Basket » écrit dans la pastille quand il y a les deux)."""
    if not pr or not pr.get("picks"):
        return None
    lst = pr["picks"][:6]
    n = len(lst)
    gap = 18 if n <= 5 else 14
    h = min(170, int((880 - gap * (n - 1)) / n))
    dd = i18n.day_med(date.fromisoformat(pr["day"]), "fr")
    return {
        "day": pr["day"], "n": n, "won": sum(1 for c in lst if c["res"] == "won"), "h": h, "gap": gap,
        "rs": min(112, h - 44),
        "chip": TX["proof_chip_sp"].format(sport=sport, d=dd) if sport else TX["proof_chip"].format(d=dd),
        "picks": [{**c, "home": clean(c["home"]), "away": clean(c["away"]), "label": clean(c["label"]),
                   "p": int(_n(c["pct"])) / 100, "pct_n": _n(c["pct"]),
                   "score": "-".join(str(x) for x in c["score"]) if c.get("score") else ""} for c in lst]}


def content(d: dict) -> dict:
    """Données de la construction -> textes et blocs de la vidéo."""
    today = date.fromisoformat(d["today"])
    out = {"today": d["today"], "proof": None, "proof_bk": None, "forme": None, "pages": []}
    both = bool(d.get("proof") and d.get("proof_bk"))
    out["proof"] = _proof(d.get("proof"), TX["foot"] if both else None)
    out["proof_bk"] = _proof(d.get("proof_bk"), TX["basket"])
    fm = d.get("forme")
    if fm and fm.get("n"):
        days, i0 = [], 0
        for x in fm["days"]:
            days.append({"label": i18n.day_short(date.fromisoformat(x["d"]), "fr"), "lost": x["lost"], "won": x["won"],
                         "n": x["n"], "i0": i0})
            i0 += x["n"]
        rate = fm["won"] / fm["n"]
        ann = fm.get("ann") or rate
        v = fm["verdict"]
        out["forme"] = {"n": fm["n"], "won": fm["won"], "days": days, "rate": rate, "ann": ann,
                        "rate_n": f"{rate * 100:.0f}", "ann_n": f"{ann * 100:.0f}",
                        "verdict": (v[:1].upper() + v[1:] + ".").replace("..", "."),
                        "dense": len(days) > 5 or max(x["n"] for x in days) > 5}
    tix = d.get("tickets") or []
    by_sport = [("foot", [x for x in tix if x["sport"] == "foot"]), ("basket", [x for x in tix if x["sport"] == "basket"])]
    first = True
    for sport, xs in by_sport:
        if not xs:
            continue
        xs = sorted(xs[:3], key=lambda x: x["kickoff"])
        n = len(xs)
        dd = i18n.day_med(today, "fr")
        if first:
            title = tuple(s.format(sport=TX[sport]) for s in TX["first_title"])
        else:
            title = tuple(s.format(n=_matches_word(n)) for s in TX["second_title"])
        h, bot, cs, tf, tg, rs = {1: (500, 96, 92, 56, 22, 156), 2: (330, 84, 64, 42, 12, 120),
                                  3: (268, 74, 52, 36, 8, 104)}[n]
        rows = []
        for x in xs:
            ko = datetime.fromisoformat(x["kickoff"]).astimezone(picks.DAY_TZ)
            k = len(x.get("tiers") or []) or 1
            rows.append({**x, "home": clean(x["home"]), "away": clean(x["away"]), "time": ko.strftime("%H:%M"),
                         "hidden": TX["hidden1"] if k == 1 else TX["hiddenN"].format(n=k)})
        # Un seul match de foot qui porte plusieurs niveaux du jour : les niveaux, chacun sous cadenas
        tiers = [i18n.UI["fr"]["tier_" + k] for k in rows[0].get("tiers") or []] if n == 1 else []
        out["pages"].append({"sport": sport, "chip": TX["page_chip"].format(sport=TX[sport], d=dd), "title": title,
                             "tiers": tiers if len(tiers) > 1 else [],
                             "tix": rows, "h": h, "cut": h - bot, "cs": cs, "tf": tf, "tg": tg, "rs": rs,
                             "hf": {1: 34, 2: 31, 3: 29}[n]})
        first = False
    # Accroche du jour : tournante, « Même quand on perd » seulement s'il y a eu un choix perdu
    hooks = list(TX["hooks"][:2])
    if any(p and p["won"] < p["n"] for p in (out["proof"], out["proof_bk"])):
        hooks.append(TX["hooks"][2])
    out["hook"] = hooks[today.toordinal() % len(hooks)]
    out["hook_chip"] = TX["hook_chip"].format(d=i18n.day_med(today, "fr"))
    return out


# --- Quand ça se passe (et les bruitages qui vont avec) --------------------------------------------------------

def timeline(c: dict) -> tuple[dict, list[tuple]]:
    ev: list[tuple] = [("impact", 0.0)]
    tl: dict = {"hook": {"s": 0.0, "l2": 0.55}}
    m0 = 2.75                                       # premier temps de la musique (« drop »)

    def q(x: float) -> float:                      # prochain temps de la musique
        return round(m0 + math.ceil((x - m0) / BEAT - 1e-6) * BEAT, 3)

    ev.append(("riser", 0.35, m0 - 0.35))
    t = m0
    order = []
    for key in ("proof", "proof_bk"):  # le foot, puis le basket
        p = c.get(key)
        if not p:
            continue
        s = t
        cards = [round(s + 0.35 + 0.17 * i, 3) for i in range(p["n"])]
        st0 = q(cards[-1] + 0.7)
        stamps = [round(st0 + BEAT * i, 3) for i in range(p["n"])]
        wins = [stamps[i] for i, x in enumerate(p["picks"]) if x["res"] == "won"]
        tl[key] = {"s": s, "cards": cards, "stamps": stamps, "wins": wins}
        for a in cards:
            ev.append(("swish", a))
        for a, x in zip(stamps, p["picks"]):
            ev.append(("win" if x["res"] == "won" else "loss", a))
        t = q(stamps[-1] + 1.6)
        order.append(key)
    if c["forme"]:
        f = c["forme"]
        s = t
        rows = [round(s + 0.3 + 0.07 * i, 3) for i in range(len(f["days"]))]
        d0 = q(s + 0.6)
        flat = [lost for dd in f["days"] for lost in dd["lost"]]
        step = 0.125 if len(flat) <= 24 else 0.0625
        dots = [round(d0 + step * i, 4) for i in range(len(flat))]
        wins = [dots[i] for i, lost in enumerate(flat) if not lost]
        bars = q(dots[-1] + 0.4)
        tl["forme"] = {"s": s, "rows": rows, "dots": dots, "wins": wins, "bars": bars, "verdict": round(bars + 1.0, 3)}
        for i, (a, lost) in enumerate(zip(dots, flat)):
            ev.append(("tick", a, i, lost))
        ev.append(("swell", bars))
        t = q(bars + 2.6)
        order.append("forme")
    tl["pages"] = []
    for pg in c["pages"]:
        s = t
        n = len(pg["tix"])
        tix = [round(s + 0.45 + 0.26 * i, 3) for i in range(n)]
        tiers = [round(tix[-1] + 0.55 + 0.16 * i, 3) for i in range(len(pg["tiers"]))]
        sheen = round((tiers[-1] if tiers else tix[-1]) + 0.7, 3)
        tl["pages"].append({"s": s, "tix": tix, "tiers": tiers, "sheen": sheen})
        for a in tix:
            ev.append(("flip", a + 0.05))
            ev.append(("lock", a + 0.42))
        for a in tiers:
            ev.append(("pop", a))
            ev.append(("lock", a + 0.2))
        ev.append(("shimmer", sheen))
        t = q(sheen + 2.1)
        order.append("page")
    s = t
    tl["outro"] = {"s": s, "e": round(s + 5.0, 3)}
    ev += [("logo", s + 0.25), ("pop", s + 1.35)]
    order.append("outro")
    tl["end"] = tl["outro"]["e"]
    # Fin de chaque scène : un peu après le début de la suivante (fondu enchaîné)
    starts = [tl[k]["s"] for k in ("proof", "proof_bk", "forme") if k in tl] + [p["s"] for p in tl["pages"]] + [s]
    starts.sort()
    tl["hook"]["e"] = round(starts[0] + 0.12, 3)
    for k in ("proof", "proof_bk", "forme"):
        if k in tl:
            nxt = min(x for x in starts if x > tl[k]["s"])
            tl[k]["e"] = round(nxt + 0.12, 3)
    for p in tl["pages"]:
        nxt = min(x for x in starts if x > p["s"])
        p["e"] = round(nxt + 0.12, 3)
    for x in starts:
        ev.append(("whoosh", x))
    ev.append(("drop", m0))
    tl["groove"] = (m0, s)
    return tl, ev


def stills(tl: dict) -> list[float]:
    """Images du carrousel : la fin de chaque scène, juste avant qu'elle parte."""
    ts = [tl["hook"]["e"] - 0.5]
    for k in ("proof", "proof_bk", "forme"):
        if k in tl:
            ts.append(tl[k]["e"] - 0.5)
    ts += [p["e"] - 0.5 for p in tl["pages"]]
    ts.append(tl["end"] - 0.05)
    return [round(x, 3) for x in ts]


# --- Page, légende ----------------------------------------------------------------------------------------------

def page_html(c: dict, tl: dict) -> str:
    env = Environment(loader=FileSystemLoader(str(HERE)), autoescape=select_autoescape(["html"]))
    icons = {k: Markup(PATHS[k]) for k in ("lock", "check", "x")}
    return env.get_template("video.html").render(
        tl=tl, tx={**TX, "hook": c["hook"], "hook_chip": c["hook_chip"]}, proof=c["proof"], proof_bk=c["proof_bk"],
        forme=c["forme"],
        pages=c["pages"], icons=icons, mark=logo_mark(50, bare=True), site=SITE)


def caption(c: dict, d: dict) -> str:
    lines = []
    if c["proof"]:
        p = c["proof"]
        day = long_day(date.fromisoformat(p["day"]))
        lines.append(f"Ce qu'on avait dit, ce qui s'est passé : nos choix prudents de {day} → {p['won']} sur {p['n']}.")
    if c["proof_bk"]:
        p = c["proof_bk"]
        day = long_day(date.fromisoformat(p["day"]))
        lines.append(f"En basket, nos choix prudents de {day} → {p['won']} sur {p['n']}.")
    if c["forme"]:
        f = c["forme"]
        lines.append(f"Sur 7 jours : {f['won']} sur {f['n']} ({f['rate_n']} % gagnés pour {f['ann_n']} % de chances "
                     "annoncées). Même les jours ratés, tout est publié.")
    if c["pages"]:
        ms = []
        for pg in c["pages"]:
            for x in pg["tix"]:
                ms.append(f"{x['home']} – {x['away']} ({x['time']})")
        lines.append("Aujourd'hui : " + ", ".join(ms) + ". Heures du Cameroun.")
        lines.append("Le choix de chaque match est dans l'appli, gratuit avec un compte. Lien dans la bio.")
    lines.append("18+ · Des chances, pas des certitudes.")
    tags = ["#football", "#foot", "#analysefoot", "#statsfoot"]
    leagues = {x["league"] for pg in c["pages"] for x in pg["tix"] if x["sport"] == "basket"}
    if c["pages"] and any(pg["sport"] == "basket" for pg in c["pages"]):
        tags.append("#basket")
        for lg, tag in (("NBA", "#NBA"), ("EuroLeague", "#EuroLeague"), ("EuroCup", "#EuroCup"), ("NCAA", "#NCAA")):
            if any(lg.lower() in x.lower() for x in leagues):
                tags.append(tag)
    tags.append("#probalis")
    return "\n\n".join(lines) + "\n\n" + " ".join(tags) + "\n"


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


def _serve(html: str) -> tuple[http.server.ThreadingHTTPServer, int]:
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
            else:
                super().do_GET()

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=str(PUBLIC)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1]


def render(lang: str = "fr", out_dir: Path | None = None, fps: int = FPS, html_only: bool = False) -> dict | None:
    src = CACHE / f"video-{lang}.json"
    if not src.is_file():
        print("Vidéo : pas de données (lancer d'abord la construction du site).")
        return None
    d = json.loads(src.read_text(encoding="utf-8"))
    c = content(d)
    if not c["proof"] and not c["proof_bk"] and not c["pages"]:
        print("Vidéo : rien à montrer aujourd'hui (ni bilan réglé, ni match à venir).")
        return None
    tl, ev = timeline(c)
    html = page_html(c, tl)
    day = d["today"]
    out_dir = out_dir or CACHE / "video" / day
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "page.html").write_text(html, encoding="utf-8")
    if html_only:
        return {"day": day, "dir": out_dir, "tl": tl}
    import imageio_ffmpeg  # noqa: PLC0415
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    node = shutil.which("node")
    if not node:
        raise SystemExit("Vidéo : Node.js introuvable.")
    name = f"probalis-{day}"
    ts = stills(tl)
    shots = [{"t": t, "out": str(out_dir / f"{name}-{i + 1}.jpg")} for i, t in enumerate(ts)]
    t0 = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "stills.json").write_text(json.dumps(shots), encoding="utf-8")
        srv, port = _serve(html)
        try:
            silent = tmp / "image.mp4"
            r = subprocess.run([node, str(HERE / "capture.mjs"), _chrome(), str(tmp / "profil"),
                                f"http://127.0.0.1:{port}/__video.html", ffmpeg, str(silent), str(fps), str(tl["end"]),
                                str(tmp / "stills.json")], timeout=1800)
        finally:
            srv.shutdown()
        if r.returncode != 0 or not silent.is_file():
            raise SystemExit("Vidéo : capture des images impossible.")
        if silent.stat().st_size > (MAX_MB - 1.5) * 1e6:  # place gardée pour le son (192 kbit/s)
            kbps = int((MAX_MB - 1.5) * 8e3 * 0.92 / tl["end"])
            small = tmp / "image-petite.mp4"
            subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", str(silent), "-c:v", "libx264",
                            "-preset", "slow", "-b:v", f"{kbps}k", "-maxrate", f"{kbps}k", "-bufsize", f"{2 * kbps}k",
                            "-pix_fmt", "yuv420p", "-profile:v", "high", "-r", str(fps), "-g", str(fps * 2),
                            "-movflags", "+faststart", str(small)], check=True)
            print(f"  image recompressée à {kbps} kbit/s (limite de {MAX_MB} Mo)")
            silent = small
        from .sound import render as sound  # noqa: PLC0415
        wav = sound(ev, tl["end"], tmp / "son.wav", tl["groove"])
        mp4 = out_dir / f"{name}.mp4"
        subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", str(silent), "-i", str(wav),
                        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                        "-shortest", "-movflags", "+faststart", str(mp4)], check=True)
    cap = caption(c, d)
    (out_dir / f"{name}.txt").write_text(cap, encoding="utf-8")
    meta = {"day": day, "built": datetime.now(timezone.utc).isoformat(timespec="seconds"), "duration": tl["end"],
            "fps": fps, "mp4": mp4.name, "mb": round(mp4.stat().st_size / 1e6, 1),
            "images": [Path(s["out"]).name for s in shots], "caption": cap,
            "proof": c["proof"] and f"{c['proof']['won']}/{c['proof']['n']}",
            "proof_bk": c["proof_bk"] and f"{c['proof_bk']['won']}/{c['proof_bk']['n']}",
            "matches": [f"{x['home']} – {x['away']}" for pg in c["pages"] for x in pg["tix"]]}
    (out_dir / "jour.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Vidéo du jour : {mp4.name} ({meta['mb']} Mo, {tl['end']:.1f} s) et {len(shots)} images "
          f"en {time.time() - t0:.0f} s.")
    return meta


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
        if f.suffix in (".mp4", ".jpg", ".txt", ".json"):
            shutil.copy2(f, dst / f.name)
    return True


def _clean(today: str) -> None:
    base = CACHE / "video"
    if not base.is_dir():
        return
    for p in base.iterdir():
        try:
            old = (date.fromisoformat(today) - date.fromisoformat(p.name)).days > KEEP_DAYS
        except ValueError:
            continue
        if old:
            shutil.rmtree(p, ignore_errors=True)


def main(argv: list[str]) -> None:
    force = "--force" in argv
    fps = int(argv[argv.index("--fps") + 1]) if "--fps" in argv else FPS
    out = Path(argv[argv.index("--out") + 1]) if "--out" in argv else None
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
    have = (CACHE / "video" / today / "jour.json").is_file()
    hour = now.astimezone(picks.DAY_TZ).hour
    if force or (not have and hour >= HOUR):
        try:
            render(fps=fps)
        except (SystemExit, subprocess.SubprocessError, OSError) as e:  # une vidéo ratée n'arrête jamais le site
            print(f"Vidéo du jour : pas fabriquée ({e}).")
            if os.environ.get("PROBALIS_STRICT"):
                raise
    elif not have:
        print(f"Vidéo du jour : fabriquée à partir de {HOUR} h (heure du Cameroun).")
    _clean(today)
    if publish(today):
        print("Vidéo du jour recopiée dans public/video/.")


if __name__ == "__main__":
    main(sys.argv[1:])
