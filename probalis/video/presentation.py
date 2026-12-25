"""Vidéo de présentation de l'appli (vidéo du jour du 25/12/2026, à épingler sur le profil TikTok).

Choix de l'utilisateur (25/12/2026) : pas de pronostics ce jour-là, mais une présentation complète de l'appli,
expliquée et détaillée, avec le mode sombre et le passage du clair au sombre. Même voix, même style que la vidéo du
jour (make.py, video.html).

Les écrans montrés sont de VRAIES captures de l'appli (vrais matchs, vraies analyses), prises à la taille d'un
téléphone sur une copie du site en mode démo (site/shots.py : compte Premium de démonstration, rien sous cadenas),
par shots.mjs. La vidéo est fabriquée une fois sur l'ordinateur de l'utilisateur, puis gardée dans
probalis/video/presentation/ (MP4, images, légende) : la construction en ligne n'a qu'à la recopier dans la vidéo du
jour le 25/12 (window.SPECIAL), sans refaire de captures.

  python -m probalis video --presentation [--demo DOSSIER] [--out DOSSIER] [--fps 30] [--html]
     --demo : copie du site en mode démo déjà prête (sinon elle est construite par site/shots.py --prepare)
"""
from __future__ import annotations

import functools
import http.server
import json
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup

from ..site.icons import PATHS, logo_mark
from . import make

HERE = Path(__file__).resolve().parent
KEEP = HERE / "presentation"     # la vidéo gardée dans le dépôt (MP4, images, légende)
NAME = "probalis-presentation"
K = 720 / 412                    # échelle du téléphone : écran de 720 px de large pour une page de 412 px
TOP_STATUS = 30                  # barre d'état du téléphone (pixels CSS de la page)

# Captures : nom → page, thème, hauteur, début / fin, boutons à « toucher », réglages de la page d'aide
SHOTS = {
    "home": {"go": "index.html", "h": 2600, "marks": {
        "theme": ".top .theme", "lang": ".top .lang", "bell": "[data-bell]", "leagues": "section.lg"}},
    "home_dark": {"go": "index.html", "theme": "dark", "h": 2600, "marks": {"theme": ".top .theme"}},
    "home_en": {"go": "index.html", "lang": "en", "h": 2600, "marks": {"lang": ".top .lang"}},
    "match": {"go": "match/{big}.html", "h": 3600, "until": "#fm-title", "marks": {
        "chances": "#ch-title", "why": ".rs-main .card-head h2"}},
    "live": {"go": "match/{live}.html", "h": 2000, "wait": 6000,
             "js": "document.querySelector('#tab-match').click()",
             "marks": {"stats": "[data-lv='st']"}},
}


# --- Ce qui est dit -------------------------------------------------------------------------------------------------

# Voix ElevenLabs (choix du porteur du projet, 25/12/2026) : chaque phrase est enregistrée une fois par le connecteur
# ElevenLabs de Claude (voix « Hugo – Punchy French Creator », modèle eleven_multilingual_v2), dans l'ordre des
# phrases : 00.mp3, 01.mp3… Si une phrase manque, toute la vidéo garde la voix Piper (jamais deux voix mélangées).
REC = make.CACHE / "voix-elevenlabs" / "presentation"
ELEVEN_CREDIT = "Voix : ElevenLabs (elevenlabs.io)"

DAY = "2026-12-25"   # jour où elle est la vidéo du jour (Noël : présentée comme un cadeau du Père Noël)


def facts(day: str = DAY) -> dict:
    """Chiffres dits dans la vidéo, tirés du code (jamais écrits à la main), et la fête du jour (window.FETES)."""
    from ..football.leagues import LEAGUES  # noqa: PLC0415
    from .window import fete  # noqa: PLC0415
    return {"n_foot": len(LEAGUES), "basket": ["NBA", "EuroLeague", "EuroCup", "NCAA"], "fete": fete(day)}


def script(f: dict) -> list[dict]:
    """Les scènes et leurs phrases. `stop` : bouton (marque de capture) à amener en haut de l'écran pendant la phrase ;
    `tap` : bouton touché pendant la phrase ; `show` : écran affiché à partir de la phrase.
    Version « stats » d'une minute (25/12/2026) : la première version, qui montrait les choix, le ticket, les coupons et
    le Premium, a été retirée par TikTok (règle sur les jeux d'argent). Ici : rien sur les paris, les cotes ou le prix,
    seulement les stats et les chances de chaque match."""
    bk = f["basket"]
    noel = (f.get("fete") or {}).get("deco") == "noel"
    if noel:   # choix du porteur du projet (25/12/2026) : la présentation, cadeau du Père Noël
        intro = {"kind": "p_intro", "lines": [
            {"text": "Joyeux Noël !", "beat": "xmas"},
            {"text": "Voici ton cadeau du Père Noël : Probalis, l'appli des stats de chaque match.", "beat": "name"}]}
    else:
        intro = {"kind": "p_intro", "lines": [
            {"text": "Voici Probalis.", "beat": "name"},
            {"text": "L'appli des stats de chaque match.", "beat": "line"}]}
    out = [
        intro,
        {"kind": "p_count", "lines": [
            {"text": f"{f['n_foot']} compétitions de foot.", "beat": "foot"},
            {"text": f"Et le basket : {', '.join(bk[:-1])} et {bk[-1]}.", "beat": "basket"}]},
        {"kind": "app", "chip": "Accueil", "n": 1, "screens": ["home"], "lines": [
            {"text": "Tous les matchs des huit prochains jours, rangés par championnat.", "beat": "a",
             "stop": "leagues"}]},
        {"kind": "app", "chip": "Fiche d'un match", "n": 2, "screens": ["match"], "lines": [
            {"text": "Touche un match : qui peut gagner, en pourcentage.", "beat": "a", "stop": "chances"},
            {"text": "Et pourquoi : l'attaque, la défense, la forme.", "beat": "b", "stop": "why"}]},
        {"kind": "app", "chip": "En direct", "n": 3, "screens": ["live"], "lines": [
            {"text": "Pendant le match : la minute, les temps forts, les stats et les compositions.", "beat": "a"}]},
        {"kind": "app", "chip": "Sombre, clair, FR / EN", "n": 4, "screens": ["home", "home_dark", "home_en"],
         "lines": [
            {"text": "Un appui sur la lune, et tout passe en mode sombre.", "beat": "a", "tap": "theme", "show": 1},
            {"text": "Et l'appli parle aussi anglais.", "beat": "b", "tap": "lang", "show": 2}]},
        {"kind": "app", "chip": "Alertes", "n": 5, "screens": ["home"], "lines": [
            {"text": "Touche la cloche : ton téléphone te prévient des buts et des cartons rouges.", "beat": "a",
             "stop": "bell", "tap": "bell"}]},
        {"kind": "outro", "lines": [
            {"text": "C'est gratuit, avec un compte Google.", "beat": "cta"},
            {"text": "Joyeux Noël ! Le lien est dans la bio." if noel else "Le lien est dans la bio.",
             "beat": "sub"}]},
    ]
    for sc in out:
        sc["of"] = sum(1 for x in out if x["kind"] == "app")
    return out


TX_PRES = {
    "count_foot": ("compétitions", "de foot"), "count_bk": ("ligues", "de basket"),
    "foot_eg": ["Elite One", "Premier League", "LaLiga", "Ligue 1", "Serie A", "Bundesliga", "CAF"],
    "free": "Gratuit", "free_sub": "avec un compte Google",
    "free_items": ["1 analyse complète par jour", "Le n° 1 de chaque liste", "Les alertes de tes matchs",
                   "Tout l'historique"],
    "prem": "Premium", "prem_sub": "un pass, sans abonnement",
    "prem_items": ["Tous les matchs, tous les choix", "Les chances en direct", "Le générateur de coupons",
                   "Sans pub"],
    "inst_t": ("Pas besoin", "du Play Store."),
    "inst_steps": ["Ouvre probalis.pages.dev dans ton navigateur", "Menu ⋮, puis « Ajouter à l'écran d'accueil »",
                   "Probalis s'ouvre comme tes autres applis"],
    "outro": ("Les stats", "de chaque match."),
    "intro_line": ("Les stats", "de chaque match."),
}


def caption(f: dict) -> str:
    from .voice import CREDIT  # noqa: PLC0415
    bk = ", ".join(f["basket"])
    noel = (f.get("fete") or {}).get("deco") == "noel"
    lines = [
        "🎄 Joyeux Noël ! Ton cadeau du Père Noël : Probalis, l'appli des stats de chaque match." if noel
        else "Probalis : l'appli des stats de chaque match.",
        f"⚽ {f['n_foot']} compétitions de foot · 🏀 {bk}",
        "Qui peut gagner, et pourquoi. Le direct minute par minute, les alertes de buts, le mode sombre.",
        "Gratuit avec un compte Google. Lien dans la bio.",
        ELEVEN_CREDIT + "." if f.get("eleven") else CREDIT + ".",
    ]
    tags = "#football #foot #statsfoot #basket #NBA #probalis" + (" #Noël #JoyeuxNoël" if noel else "")
    return "\n\n".join(lines) + "\n\n" + tags + "\n"


# Règles TikTok (jeux d'argent interdits : la première présentation a été retirée le 25/12/2026). Avant chaque
# capture, la page perd tout ce qui touche au pari : les blocs « Les paris du match », « Le mot de Probalis » (il donne
# un pari et sa cote), la forme de nos paris, les coupons, la comparaison de cotes, et chaque petit bloc qui dit
# pari, cote, ticket, coupon, mise ou bookmaker (« Voir les paris », onglet « Cotes », « Calé sur les cotes »…).
BET_WORDS = r"\\b(paris?(?!\\s*(saint|sg|fc))|parier|cotes?|tickets?|coupons?|mises?|bookmakers?|1xbet|betpawa|jeu responsable)\\b"
HIDE_BET = """(function(){var n=0,re=new RegExp('%s','i');
  ['section[aria-labelledby=vd-title]','section.mot-card','section.forme','section.dcoupons','#compare',
   '[data-p=cotes]','.panel-head'].forEach(function(q){[].forEach.call(document.querySelectorAll(q),function(e){
     if(q!=='.panel-head'||re.test(e.textContent)){e.style.display='none';n++;}});});
  [].forEach.call(document.querySelectorAll('body *'),function(e){
  if(e.offsetParent===null||!re.test(e.textContent))return;
  if([].some.call(e.children,function(c){return re.test(c.textContent);}))return;
  var t=e;while(t.parentElement&&t.parentElement.textContent.length<90)t=t.parentElement;t.style.display='none';n++;});
  return n})()""" % BET_WORDS
HIDE_BOOK = HIDE_BET   # ancien nom

# --- Captures -----------------------------------------------------------------------------------------------------

def _serve_dir(root: Path) -> tuple[http.server.ThreadingHTTPServer, int]:
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):  # noqa: D401
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=str(root)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1]


def capture(demo: Path, out: Path, only: list[str] | None = None, base: str | None = None) -> dict:
    """Prend les captures (PNG + -nav.png + .json) de SHOTS dans `out` ; renvoie leurs métadonnées.
    base : adresse d'un serveur qui sert déjà `demo` avec le relais du direct (site/shots.py --serve), pour que
    l'écran « En direct » montre un vrai match ; sinon un petit serveur local (sans le direct)."""
    from ..site import shots as site_shots  # noqa: PLC0415
    out.mkdir(parents=True, exist_ok=True)
    big = site_shots._big_match(demo)
    live = site_shots._live_match(demo)
    day = big["kickoff"][:10]
    helper = demo / "__shot.html"
    helper.write_text(site_shots.HELPER, encoding="utf-8")
    srv, port = (None, 0) if base else _serve_dir(demo)
    root = base.rstrip("/") if base else f"http://127.0.0.1:{port}"
    items = []
    try:
        for name, s in SHOTS.items():
            if only and name not in only:
                continue
            if name == "live" and not live:
                print("  pas de match fini relié au direct : écran « En direct » pris sur le grand match")
            go = s["go"].format(big=big["slug"], live=(live or big)["slug"])
            lang = s.get("lang", "fr")
            q = {"lang": lang, "theme": s.get("theme", "light"),
                 **{k: v.format(day=day) for k, v in (s.get("extra") or {}).items()}}
            url = f"{root}/__shot.html?" + "&".join(f"{k}={v}" for k, v in q.items()) + \
                  f"&go=/{lang}/{go}"
            items.append({"url": url, "out": str(out / f"{name}.png"), "theme": q["theme"], "h": s["h"],
                          "js": ((s.get("js") or "") + ";" + HIDE_BET).strip(";"),
                          "from": s.get("from"), "until": s.get("until"), "wait": s.get("wait"), "post": HIDE_BET, "marks": s.get("marks") or {}})
        lst = out / "liste.json"
        lst.write_text(json.dumps(items), encoding="utf-8")
        with tempfile.TemporaryDirectory() as prof:
            subprocess.run(["node", str(HERE / "shots.mjs"), make._chrome(), prof, str(lst)], check=True, timeout=900)
    finally:
        if srv:
            srv.shutdown()
        helper.unlink(missing_ok=True)
    return load_meta(out)


def load_meta(out: Path) -> dict:
    meta = {}
    for name in SHOTS:
        j = out / f"{name}.json"
        if j.is_file():
            m = json.loads(j.read_text(encoding="utf-8"))
            m["src"] = f"/__shots/{name}.png"
            m["nav_src"] = f"/__shots/{name}-nav.png" if (out / f"{name}-nav.png").is_file() else None
            meta[name] = m
    return meta


# --- Mise en scène ------------------------------------------------------------------------------------------------

VIEW_H = (1920 - 400 - 14) / K - TOP_STATUS  # hauteur de page visible dans le téléphone (pixels CSS)


SAME = ("home", "home_dark", "home_en")   # même page, autre thème ou autre langue : même défilement


def _decorate(scenes: list[dict], tl: dict, meta: dict) -> None:
    """Pour chaque scène « app » : défilement de chaque écran (arrêts calés sur les phrases), doigt qui touche un
    bouton, écran suivant révélé (cercle depuis le bouton, même page) ou glissé depuis la droite (autre page)."""
    for sc, T in zip(scenes, tl["scenes"]):
        if sc["kind"] == "p_intro" and "xmas" in T["at"]:   # le cadeau s'ouvre sur « la nouvelle appli Probalis »
            t0, t1 = T["lines"][1]
            T["open"] = round(t0 + (t1 - t0) * 0.62, 3)
        if sc["kind"] != "app":
            continue
        names = sc["screens"]
        shots = [meta[n] for n in names]
        cur, y = 0, 0.0
        lstops = [[] for _ in names]
        T["taps"], T["shows"] = [], []
        for ln, (t0, _t1) in zip(sc["lines"], T["lines"]):
            nxt = ln.get("show")
            mk = shots[cur]["marks"].get(ln.get("tap") or "")
            moved = False
            stop = shots[cur]["marks"].get(ln.get("stop") or "")
            if stop and not nxt:
                y = min(max(0.0, shots[cur]["h"] - VIEW_H), max(0.0, stop["y"] - 110))
                lstops[cur].append([round(t0 + 0.15, 3), round(y, 1)])
                moved = True
            t_tap = round(t0 + (1.05 if moved else 0.5), 3)
            if mk:  # position sur l'écran du téléphone (px de la vidéo), la page ayant fini de défiler
                x, yy = mk["x"] + mk["w"] / 2, mk["y"] + mk["h"] / 2
                T["taps"].append({"t": t_tap, "cx": round(x * K, 1), "cy": round((TOP_STATUS + yy - y) * K, 1)})
            if nxt:
                tap = T["taps"][-1] if mk else {"cx": 360.0, "cy": 700.0}
                same = names[nxt] in SAME and names[cur] in SAME
                t_show = round(t_tap + 0.22, 3) if mk else round(t0 + 0.3, 3)
                T["shows"].append({"i": nxt, "t": t_show, "cx": tap["cx"], "cy": tap["cy"], "slide": not same})
                cur = nxt
                if not same:
                    y = 0.0
                if y:
                    lstops[cur].append([0.0, round(y, 1)])
                stop = shots[cur]["marks"].get(ln.get("stop") or "")
                if stop:
                    y = min(max(0.0, shots[cur]["h"] - VIEW_H), max(0.0, stop["y"] - 110))
                    lstops[cur].append([round(t_show + 0.6, 3), round(y, 1)])
        # une page sans rien à viser descend doucement pendant la dernière phrase, pour montrer la suite
        top = max(0.0, shots[cur]["h"] - VIEW_H)
        if top > 200 and not sc["lines"][-1].get("stop") and not sc["lines"][-1].get("tap"):
            t_last = T["lines"][-1][0]
            lstops[cur].append([round(t_last + 0.3, 3), round(min(top, y + 600.0), 1)])
        T["lstops"] = lstops


def _events(scenes: list[dict], tl: dict) -> list[tuple]:
    ev = []
    for sc, T in zip(scenes, tl["scenes"]):
        k, at = sc["kind"], T["at"]
        if k == "p_intro" and "open" in T:
            ev.append(("riser", 0.0, 0.5))
            ev.append(("pop", at["xmas"] + 0.25))
            ev.append(("shimmer", T["open"]))
            ev.append(("logo", T["open"] + 0.1))
        elif k == "p_intro":
            ev.append(("logo", at["name"] - 0.2))
        elif k == "p_count":
            ev.append(("swell", at["foot"]))
            ev.append(("pop", at["basket"] + 0.1))
        elif k == "app":
            for tp in T.get("taps", []):
                ev.append(("tick", tp["t"], 3, False))
            for sh in T.get("shows", []):
                ev.append(("swish", sh["t"]))
        elif k == "p_price":
            ev.append(("flip", at["free"] + 0.1))
            ev.append(("flip", at["prem"] + 0.1))
            ev.append(("shimmer", at["prem"] + 0.3))
        elif k == "p_install":
            for b in ("s1", "s2"):
                ev.append(("pop", at[b] + 0.1))
        elif k == "outro":
            ev.append(("logo", T["s"] + 0.25))
    return ev


def page(scenes: list[dict], tl: dict, caps: list[dict], meta: dict, f: dict) -> str:
    env = Environment(loader=FileSystemLoader(str(HERE)), autoescape=select_autoescape(["html"]))
    icons = {k: Markup(PATHS[k]) for k in ("lock", "check", "x")}
    c = {"today": DAY, "show": False, "matches": [], "pres": True, "fete": f.get("fete")}
    return env.get_template("video.html").render(
        c=c, scenes=list(zip(scenes, tl["scenes"])), tl=tl, caps=caps, tx=make.TX, icons=icons,
        mark=logo_mark(50, bare=True), site=make.SITE, today_label="", px=TX_PRES, shots=meta, f=f, K=K,
        TOP_STATUS=TOP_STATUS, deco=make.decor((f.get("fete") or {}).get("deco")))


def build(demo: Path | None = None, out: Path | None = None, fps: int = make.FPS, html_only: bool = False,
          reuse_shots: bool = False, base: str | None = None) -> dict:
    """Captures (sauf reuse_shots), voix, page, MP4 et légende dans `out` (par défaut probalis/video/presentation/).
    base : serveur du site de démo avec le relais du direct (site/shots.py --serve), pour l'écran « En direct »."""
    out = out or KEEP
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="probalis-pres-"))
    shots_dir = make.CACHE / "presentation-captures"   # grandes images : gardées hors du dépôt
    try:
        if reuse_shots and (shots_dir / "home.json").is_file():
            meta = load_meta(shots_dir)
        else:
            if demo is None:
                from ..site import shots as site_shots  # noqa: PLC0415
                demo = work / "demo"
                site_shots.prepare(make.PUBLIC, demo)
            meta = capture(demo, shots_dir, base=base)
        f = facts()
        scenes = script(f)
        n_lines = sum(len(sc["lines"]) for sc in scenes)
        rec = REC if REC.is_dir() and all((REC / f"{k:02d}.mp3").is_file() for k in range(n_lines)) else None
        if REC.is_dir() and not rec:
            print("  voix ElevenLabs incomplète : voix Piper pour toute la vidéo")
        f["eleven"] = bool(rec)
        missing = {n for sc in scenes for n in sc.get("screens", []) if n not in meta}
        if missing:
            raise SystemExit(f"Présentation : captures manquantes : {', '.join(sorted(missing))}")
        r = make.build_video(None, scenes, out, NAME, fps, html_only,
                             html_fn=lambda sc, tl, caps: page(sc, tl, caps, meta, f),
                             decorate=lambda sc, tl: _decorate(sc, tl, meta),
                             events=_events, extra_dir=shots_dir, rec_dir=rec)
        if not html_only:
            (out / f"{NAME}.txt").write_text(caption(f), encoding="utf-8")
            (out / "info.json").write_text(json.dumps({"duration": r["tl"]["end"], "fps": fps,
                                                       "built": make.datetime.now(make.timezone.utc).isoformat(timespec="seconds"),
                                                       "images": [Path(x["out"]).name for x in r["shots"]]},
                                                      ensure_ascii=False, indent=1), encoding="utf-8")
            (out / "page.html").unlink(missing_ok=True)   # page de travail (adresses locales) : pas dans le dépôt
            print(f"Présentation : {r['mp4']} ({r['tl']['end']:.1f} s, {r['mp4'].stat().st_size / 1e6:.1f} Mo).")
        return r
    finally:
        shutil.rmtree(work, ignore_errors=True)


def install(day: str) -> dict | None:
    """Vidéo du jour du 25/12/2026 : recopie la présentation gardée dans le dépôt (aucune capture en ligne)."""
    mp4 = KEEP / f"{NAME}.mp4"
    if not mp4.is_file():
        print("Présentation : pas de vidéo dans probalis/video/presentation/ (à fabriquer avec --presentation).")
        return None
    dst = make.CACHE / "video" / day
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True)
    imgs = []
    for p in sorted(KEEP.iterdir()):
        if p.suffix in (".mp4", ".jpg", ".txt") and p.name != "texte.txt":
            shutil.copy2(p, dst / p.name)
            if p.suffix == ".jpg":
                imgs.append(p.name)
    cap = (KEEP / f"{NAME}.txt").read_text(encoding="utf-8") if (KEEP / f"{NAME}.txt").is_file() else ""
    meta = {"day": day, "kind": "presentation", "mp4": mp4.name, "mb": round(mp4.stat().st_size / 1e6, 1),
            "images": imgs, "caption": cap, "unlocked": False, "shown": [], "matches": []}
    info = KEEP / "info.json"
    if info.is_file():
        meta.update({k: v for k, v in json.loads(info.read_text(encoding="utf-8")).items() if k in ("duration", "fps", "built")})
    (dst / "jour.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Vidéo du jour : présentation de l'appli ({meta['mb']} Mo).")
    return meta
