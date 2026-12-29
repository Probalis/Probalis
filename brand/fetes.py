"""Icônes de fête (30/12/2026) : le logo change tout seul aux grandes fêtes.

- Noël (1er au 30 décembre) : bonnet du Père Noël sur le « P ».
- Nouvel An (31 décembre au 6 janvier) : étincelles et confettis.
- Saint-Valentin (12 au 14 février) : cœurs.
- Pâques (Vendredi saint au lundi de Pâques) : œuf décoré.
- Aïd el-Fitr et Tabaski (veille au surlendemain) : croissant et étoile.
- Halloween (25 au 31 octobre) : toile d'araignée et araignée.

Ce fichier est la seule source : il dessine les icônes (Probalis vert, Office doré), écrit le calendrier des fêtes
(probalis/fetes.json, copié dans l'appli Android et l'appli ordinateur) et les petits dessins que le site pose sur
son logo (probalis/site/fetes_svg.json).
Lancer : python brand/fetes.py   (il faut Chrome ou Edge pour dessiner les PNG)
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PNG = HERE / "png" / "fete"

FIRST_YEAR, LAST_YEAR = 2026, 2035

# Aïd el-Fitr et Tabaski (Aïd el-Kébir) : dates prévues (calendrier lunaire, à un jour près ; la fête dure 4 jours,
# de la veille au surlendemain, pour couvrir l'écart). À compléter après 2031.
AID_FITR = ["2027-03-10", "2028-02-27", "2029-02-15", "2030-02-05", "2031-01-25"]
TABASKI = ["2027-05-17", "2028-05-05", "2029-04-24", "2030-04-13", "2031-04-02"]

ORDER = ["noel", "nouvel_an", "halloween", "paques", "aid", "saint_valentin"]
NAMES = {"noel": "Noël", "nouvel_an": "Nouvel An", "halloween": "Halloween", "paques": "Pâques",
         "aid": "Aïd", "saint_valentin": "Saint-Valentin"}


# ---------------------------------------------------------------------------------------------------- calendrier
def easter(y: int) -> dt.date:
    """Dimanche de Pâques (calendrier grégorien, méthode de Meeus)."""
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l_ = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l_) // 451
    month = (h + l_ - 7 * m + 114) // 31
    day = (h + l_ - 7 * m + 114) % 31 + 1
    return dt.date(y, month, day)


def calendar() -> list[dict]:
    """Toutes les périodes de fête, triées : [{"du": "2026-12-01", "au": "2026-12-30", "fete": "noel"}, …]."""
    out = []
    for y in range(FIRST_YEAR, LAST_YEAR + 1):
        out.append((dt.date(y, 2, 12), dt.date(y, 2, 14), "saint_valentin"))
        e = easter(y)
        out.append((e - dt.timedelta(days=2), e + dt.timedelta(days=1), "paques"))
        out.append((dt.date(y, 10, 25), dt.date(y, 10, 31), "halloween"))
        out.append((dt.date(y, 12, 1), dt.date(y, 12, 30), "noel"))
        out.append((dt.date(y, 12, 31), dt.date(y + 1, 1, 6), "nouvel_an"))
    out.append((dt.date(FIRST_YEAR, 1, 1), dt.date(FIRST_YEAR, 1, 6), "nouvel_an"))
    for s in AID_FITR + TABASKI:
        d = dt.date.fromisoformat(s)
        out.append((d - dt.timedelta(days=1), d + dt.timedelta(days=2), "aid"))
    out.sort(key=lambda t: (t[0], ORDER.index(t[2])))
    return [{"du": a.isoformat(), "au": b.isoformat(), "fete": f} for a, b, f in out]


def fete_du(day: dt.date, cal: list[dict] | None = None) -> str | None:
    """La fête du jour (la première trouvée dans l'ordre ORDER si deux se chevauchent), ou None."""
    s = day.isoformat()
    found = [p["fete"] for p in (cal or calendar()) if p["du"] <= s <= p["au"]]
    return min(found, key=ORDER.index) if found else None


# ---------------------------------------------------------------------------------------------------- dessins
def _crescent(cx: float, cy: float, r: float, dx: float, dy: float, r2: float) -> str:
    """Croissant : cercle (cx, cy, r) moins le cercle décalé (cx+dx, cy+dy, r2)."""
    d = math.hypot(dx, dy)
    a = (r * r - r2 * r2 + d * d) / (2 * d)
    h = math.sqrt(r * r - a * a)
    ux, uy = dx / d, dy / d
    mx, my = cx + a * ux, cy + a * uy
    p1 = (mx + h * uy, my - h * ux)
    p2 = (mx - h * uy, my + h * ux)
    f = lambda p: f"{p[0]:.2f} {p[1]:.2f}"
    return f"M{f(p1)} A{r} {r} 0 1 0 {f(p2)} A{r2} {r2} 0 1 1 {f(p1)} Z"


def _star(cx: float, cy: float, R: float, r: float, n: int = 5, rot: float = -90) -> str:
    pts = []
    for i in range(2 * n):
        rad = R if i % 2 == 0 else r
        a = math.radians(rot + i * 180 / n)
        pts.append(f"{cx + rad * math.cos(a):.2f},{cy + rad * math.sin(a):.2f}")
    return "M" + " L".join(pts) + " Z"


def _sparkle(cx: float, cy: float, s: float) -> str:
    """Étincelle à quatre branches."""
    k = s * 0.22
    return (f"M{cx} {cy - s} Q{cx + k} {cy - k} {cx + s} {cy} Q{cx + k} {cy + k} {cx} {cy + s} "
            f"Q{cx - k} {cy + k} {cx - s} {cy} Q{cx - k} {cy - k} {cx} {cy - s} Z")


def _web() -> str:
    """Toile d'araignée accrochée au coin haut droit, et une araignée orange au bout d'un fil."""
    ax, ay = 112.4, 7.6
    angles = [98, 116, 134, 152, 170]
    L = 46
    parts = []
    for a in angles:
        r = math.radians(a)
        parts.append(f"M{ax} {ay} L{ax + L * math.cos(r):.1f} {ay + L * math.sin(r):.1f}")
    for k in (13, 25, 37):
        pts = [(ax + k * math.cos(math.radians(a)), ay + k * math.sin(math.radians(a))) for a in angles]
        seg = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            qx, qy = mx + (ax - mx) * 0.16, my + (ay - my) * 0.16   # le fil fléchit vers le coin
            seg += f" Q{qx:.1f} {qy:.1f} {x1:.1f} {y1:.1f}"
        parts.append(seg)
    web = (f'<path d="{" ".join(parts)}" fill="none" stroke="#E2E8F0" stroke-opacity=".75" stroke-width="1.6" '
           'stroke-linecap="round"/>')
    sx, sy = 107, 56
    legs = []
    for side in (-1, 1):
        for i, (dy0, dy1) in enumerate(((-3, -8), (-1, -2), (1, 4), (3, 9))):
            legs.append(f"M{sx} {sy + dy0} Q{sx + side * 7} {sy + dy0 - 3 + i} {sx + side * 10} {sy + dy1}")
    spider = (f'<path d="M{ax - 9} 15 L{sx} {sy - 6}" stroke="#E2E8F0" stroke-opacity=".75" stroke-width="1.2"/>'
              f'<path d="{" ".join(legs)}" fill="none" stroke="#F97316" stroke-width="2" stroke-linecap="round"/>'
              f'<ellipse cx="{sx}" cy="{sy + 1}" rx="5" ry="6" fill="#F97316"/>'
              f'<circle cx="{sx}" cy="{sy - 6}" r="3.4" fill="#F97316"/>'
              f'<circle cx="{sx - 1.3}" cy="{sy - 6.4}" r=".9" fill="#0B1F3A"/>'
              f'<circle cx="{sx + 1.3}" cy="{sy - 6.4}" r=".9" fill="#0B1F3A"/>')
    return web + spider


def _hat() -> str:
    """Bonnet du Père Noël posé de travers sur le haut du « P », pompon à droite."""
    body = ("M-19 0 C-17 -16 -6 -30 10 -33 C20 -35 30 -31 33 -20 "
            "C27 -24 21 -23 18 -19 C15 -13 16 -6 19 0 Z")
    return ('<g transform="translate(43 22) rotate(10) scale(.92)">'
            f'<path d="{body}" fill="#DC2626"/>'
            '<path d="M10 -33 C20 -35 30 -31 33 -20 C27 -24 21 -23 18 -19 C17 -24 14 -29 10 -33 Z" fill="#B91C1C"/>'
            '<rect x="-24" y="-7" width="48" height="13" rx="6.5" fill="#F8FAFC"/>'
            '<circle cx="33" cy="-19" r="7" fill="#F8FAFC"/></g>')


def _heart(cx: float, cy: float, s: float, color: str) -> str:
    return (f'<path transform="translate({cx} {cy}) scale({s})" fill="{color}" '
            'd="M0 9 C-9 3 -11 -3 -8 -6.5 C-5.5 -9.5 -1.5 -8.5 0 -5 C1.5 -8.5 5.5 -9.5 8 -6.5 C11 -3 9 3 0 9 Z"/>')


def _egg() -> str:
    egg = "M96 78 C105 78 111 92 111 100 C111 109 104 114 96 114 C88 114 81 109 81 100 C81 92 87 78 96 78 Z"
    zig = "M82.5 96 L86 92 L90 96 L94 92 L98 96 L102 92 L106 96 L109.8 92.5"
    return (f'<path d="{egg}" fill="#FDE68A"/>'
            f'<path d="{zig}" fill="none" stroke="#EC4899" stroke-width="2.6" stroke-linejoin="round"/>'
            '<path d="M81.6 104 H110.4" stroke="#38BDF8" stroke-width="3"/>'
            '<circle cx="91" cy="86" r="1.8" fill="#22C55E"/><circle cx="100" cy="85" r="1.8" fill="#38BDF8"/>'
            '<circle cx="90" cy="110" r="1.6" fill="#EC4899"/><circle cx="101" cy="110" r="1.6" fill="#22C55E"/>')


def _confetti() -> str:
    bits = [(84, 30, 20, "#F472B6"), (110, 40, 70, "#38BDF8"), (88, 6, -30, "#22C55E"), (116, 22, 40, "#F472B6"),
            (76, 16, 60, "#38BDF8"), (102, 48, -20, "#FACC15")]
    rects = "".join(f'<rect x="-3" y="-1.4" width="6" height="2.8" rx="1" fill="{c}" '
                    f'transform="translate({x} {y}) rotate({r})"/>' for x, y, r, c in bits)
    return (rects + f'<path d="{_sparkle(98, 20, 13)}" fill="#FACC15"/>'
            f'<path d="{_sparkle(113, 7, 5)}" fill="#F8FAFC"/><path d="{_sparkle(80, 40, 4)}" fill="#F8FAFC"/>')


ACCESSORIES = {
    "noel": _hat(),
    "nouvel_an": _confetti(),
    "saint_valentin": _heart(98, 20, 1.45, "#F43F5E") + _heart(83, 8, .7, "#FB7185"),
    "paques": _egg(),
    "aid": (f'<path d="{_crescent(97, 21, 14, 6, -4, 12)}" fill="#FACC15"/>'
            f'<path d="{_star(108, 14, 5.4, 2.3)}" fill="#FACC15"/>'),
    "halloween": _web(),
}
# Le bonnet dépasse en haut : sur l'icône, le « P » est un peu réduit et descendu pour lui laisser la place.
SHRINK = {"noel": "translate(0 7) translate(60 60) scale(.84) translate(-60 -60)"}

MARK = ('<path d="M37.5 26 H59.5 A24 24 0 0 1 59.5 74 H37.5" fill="none" stroke="#FFFFFF" stroke-opacity="0.18" '
        'stroke-width="12" stroke-linecap="round"/>'
        '<path d="M37.5 26 H59.5 A24 24 0 0 1 59.5 74 H37.5" fill="none" stroke="{accent}" stroke-width="12" '
        'stroke-linecap="round" stroke-dasharray="83.6 200"/>'
        '<rect x="30.5" y="20" width="14" height="80" rx="7" fill="#FFFFFF"/>')
ACCENT = {"probalis": "#22C55E", "office": "#FACC15"}


def icon_svg(fete: str, appli: str = "probalis", *, rounded: bool = True, scale: float = 1.0) -> str:
    """L'icône complète (carré bleu nuit, « P », dessin de la fête), repère 120 × 120.

    rounded=False : fond carré plein (icônes masquables, iPhone). scale : part du carré occupée par le dessin.
    """
    bg = '<rect width="120" height="120" rx="26" fill="#0B1F3A"/>' if rounded else \
        '<rect width="120" height="120" fill="#0B1F3A"/>'
    inner = f'<g transform="{SHRINK.get(fete, "")}">{MARK.replace("{accent}", ACCENT[appli])}{ACCESSORIES[fete]}</g>'
    if scale != 1.0:
        inner = f'<g transform="translate(60 60) scale({scale}) translate(-60 -60)">{inner}</g>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120" width="512" height="512">{bg}{inner}</svg>'


# ---------------------------------------------------------------------------------------------------- PNG
def _browser() -> str:
    for p in (r"C:\Program Files\Google\Chrome\Application\chrome.exe",
              r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              shutil.which("chromium") or "", shutil.which("google-chrome") or ""):
        if p and Path(p).exists():
            return p
    raise SystemExit("Chrome ou Edge introuvable : il faut un navigateur pour dessiner les icônes.")


def render(svg: str, out: Path, size: int = 1024) -> None:
    """Dessine le SVG en PNG transparent avec Chrome (sans fenêtre)."""
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "i.html"
        page.write_text('<!doctype html><html><body style="margin:0;background:transparent">'
                        + svg.replace('width="512" height="512"', f'width="{size}" height="{size}" style="display:block"')
                        + "</body></html>", encoding="utf-8")
        shot = Path(tmp) / "i.png"
        subprocess.run([_browser(), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                        "--default-background-color=00000000", f"--window-size={size},{size}",
                        f"--user-data-dir={Path(tmp) / 'profil'}", f"--screenshot={shot}", page.as_uri()],
                       check=True, capture_output=True, timeout=120)
        Image.open(shot).convert("RGBA").crop((0, 0, size, size)).save(out)


def main() -> None:
    PNG.mkdir(parents=True, exist_ok=True)
    cal = calendar()
    (ROOT / "probalis" / "fetes.json").write_text(json.dumps(cal, ensure_ascii=False, indent=0), encoding="utf-8")
    raw = ROOT / "android" / "app" / "src" / "main" / "res" / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    (raw / "fetes.json").write_text(json.dumps(cal, separators=(",", ":")), encoding="utf-8")
    (ROOT / "desktop" / "fetes.json").write_text(json.dumps(cal, separators=(",", ":")), encoding="utf-8")
    (ROOT / "probalis" / "site" / "fetes_svg.json").write_text(
        json.dumps({"dessins": ACCESSORIES, "reduit": SHRINK}, ensure_ascii=False, indent=1), encoding="utf-8")

    dens = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
    desk = ROOT / "desktop" / "fetes"
    desk.mkdir(exist_ok=True)
    for appli in ("probalis", "office"):
        res = ROOT / "android" / "app" / "src" / ("main" if appli == "probalis" else "office") / "res"
        for fete in ACCESSORIES:
            big = PNG / f"{appli}-{fete}-1024.png"
            render(icon_svg(fete, appli), big)
            im = Image.open(big)
            im.resize((512, 512), Image.LANCZOS).save(PNG / f"{appli}-{fete}-512.png", optimize=True)
            im.resize((192, 192), Image.LANCZOS).save(PNG / f"{appli}-{fete}-192.png", optimize=True)
            for d, px in dens.items():
                folder = res / f"mipmap-{d}"
                folder.mkdir(exist_ok=True)
                im.resize((px, px), Image.LANCZOS).save(folder / f"ic_fete_{fete}.png", optimize=True)
            # Ordinateur : PNG pour la fenêtre, .ico pour les raccourcis (bureau, menu Démarrer)
            im.resize((256, 256), Image.LANCZOS).save(desk / f"{appli}-{fete}.png", optimize=True)
            im.save(desk / f"{appli}-{fete}.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128),
                                                         (256, 256)])
            (PNG / f"{appli}-{fete}.svg").write_text(icon_svg(fete, appli), encoding="utf-8")
            big.unlink()
        # Icône normale aussi en .ico, pour remettre les raccourcis après la fête
        base = Image.open(HERE / "png" / ("icone-512.png" if appli == "probalis" else "office-512.png")).convert("RGBA")
        base.save(desk / f"{appli}-normal.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128),
                                                      (256, 256)])
        base.resize((256, 256), Image.LANCZOS).save(desk / f"{appli}-normal.png", optimize=True)
    print("Aujourd'hui :", fete_du(dt.date.today(), cal) or "pas de fête")


if __name__ == "__main__":
    os.chdir(ROOT)
    main()
