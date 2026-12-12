"""Icônes des notifications : de vraies petites icônes dessinées, pas d'emojis (choix du porteur du projet, 05/12/2026).

- Petites icônes de la barre d'état d'Android (« badge ») : blanches sur fond transparent, 96 px. Android ne garde
  que la forme (le canal alpha). Une par type : horloge, sifflet, ballon, carton, pause, drapeau à damier…
- Ronds de couleur (192 px) avec l'icône en blanc : à droite des notifications qui ne parlent pas d'un match
  (analyses du jour, Premium, cadeau), et à la place du logo d'une équipe qui n'en a pas.
- Logo du club avec une pastille de couleur en bas à droite (192 px) : à droite des alertes d'un match. Un logo
  presque blanc est posé sur un rond bleu nuit, comme dans l'appli.

Les fichiers fixes (badges et ronds) sont rangés dans brand/png/ par brand/notifs.py ; les logos avec pastille sont
faits à la construction du site pour les équipes qui jouent bientôt (logos.py, build._alerts_data).
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw

SS = 8  # dessin 8 fois plus grand, puis réduit : bords lisses

NAVY = (11, 31, 58)
GREEN = (22, 163, 74)
RED = (220, 38, 38)
SLATE = (100, 116, 139)
AMBER = (217, 119, 6)

# Type d'alerte -> (icône, couleur de la pastille). Mêmes noms que les fichiers (<logo>-n-<type>.png, notif-<type>.png).
EVENTS = {
    "avant": ("horloge", NAVY),     # 1 h avant le match
    "envoi": ("sifflet", GREEN),    # coup d'envoi
    "but": ("ballon", GREEN),       # but
    "rouge": ("carton", RED),       # carton rouge
    "mitemps": ("pause", SLATE),    # mi-temps
    "fin": ("drapeau", NAVY),       # fin du match
    "penalty": ("ballon", AMBER),   # penalty accordé
    "annule": ("croix", SLATE),     # penalty raté, but, penalty ou carton rouge annulé
}
# Notifications qui ne parlent pas d'un match -> (icône, couleur du rond)
OTHERS = {
    "analyses": ("analyses", GREEN),
    "premium": ("etoile", AMBER),
    "cadeau": ("cadeau", GREEN),
    "ok": ("coche", GREEN),
}
# Petites icônes de la barre d'état (badge-<nom>.png). badge-96.png (le P de Probalis) reste l'icône par défaut.
BADGES = ("horloge", "sifflet", "ballon", "carton", "pause", "drapeau", "analyses", "etoile", "cadeau", "coche", "croix")


# ---------- Dessins (repère 24 × 24, comme les icônes d'interface) ----------
def _glyph(name: str, px: int) -> Image.Image:
    """L'icône en masque (L : 255 = dessin), px × px, avec la marge habituelle des icônes."""
    big = px * SS
    s = big / 24
    im = Image.new("L", (big, big), 0)
    d = ImageDraw.Draw(im)

    def P(x: float, y: float) -> tuple[float, float]:
        return x * s, y * s

    def line(pts, w, fill=255):
        pts = [P(*p) for p in pts]
        d.line(pts, fill=fill, width=round(w * s), joint="curve")
        for x, y in (pts[0], pts[-1]):  # bouts arrondis
            r = w * s / 2
            d.ellipse([x - r, y - r, x + r, y + r], fill=fill)

    def circle(cx, cy, r, fill=255):
        d.ellipse([*P(cx - r, cy - r), *P(cx + r, cy + r)], fill=fill)

    def ring(cx, cy, r, w):
        circle(cx, cy, r)
        circle(cx, cy, r - w, fill=0)

    def rrect(x0, y0, x1, y1, r, fill=255):
        d.rounded_rectangle([*P(x0, y0), *P(x1, y1)], radius=r * s, fill=fill)

    if name == "horloge":
        ring(12, 12, 9.5, 2.3)
        line([(12, 6.8), (12, 12), (15.6, 14.1)], 2.3)
    elif name == "ballon":
        # Ballon : pentagone au centre, coutures vers le bord et cinq pièces noires collées au bord
        ring(12, 12, 9.5, 1.9)

        def at(r, deg):
            return 12 + r * math.cos(math.radians(deg)), 12 + r * math.sin(math.radians(deg))

        d.polygon([P(*at(3.7, -90 + 72 * k)) for k in range(5)], fill=255)
        for k in range(5):
            a = -90 + 72 * k
            line([at(3.4, a), at(6.3, a)], 1.5)
            d.polygon([P(*at(6.0, a)), P(*at(8.9, a - 21)), P(*at(9.2, a)), P(*at(8.9, a + 21))], fill=255)
    elif name == "sifflet":
        circle(8.6, 14.6, 6.1)
        rrect(8.6, 8.5, 21.2, 13.6, 1.4)
        circle(8.6, 14.6, 2.1, fill=0)
        rrect(17.2, 8.5, 18.6, 10.6, 0.4, fill=0)  # fente du sifflet
        ring(3.6, 6.4, 2.1, 1.1)                   # anneau du cordon
    elif name == "carton":
        card = Image.new("L", (big, big), 0)
        ImageDraw.Draw(card).rounded_rectangle([*P(7.1, 4.6), *P(16.9, 19.4)], radius=1.8 * s, fill=255)
        im.paste(card.rotate(-14, resample=Image.BICUBIC, center=P(12, 12)), (0, 0))
    elif name == "pause":
        rrect(5.8, 4.8, 10.2, 19.2, 1.6)
        rrect(13.8, 4.8, 18.2, 19.2, 1.6)
    elif name == "drapeau":
        rrect(4.2, 2.8, 6.4, 21.4, 1.1)
        x0, y0, cw, ch = 6.4, 3.6, 3.4, 3.1
        rrect(x0, y0, x0 + 4 * cw, y0 + 3 * ch, 0.6)
        for i in range(4):
            for j in range(3):
                if (i + j) % 2:  # cases blanches du damier : évidées, avec un petit bord
                    rrect(x0 + i * cw + 0.45, y0 + j * ch + 0.45, x0 + (i + 1) * cw - 0.45, y0 + (j + 1) * ch - 0.45,
                          0.3, fill=0)
    elif name == "analyses":
        rrect(4.2, 12.6, 8.0, 20.2, 1.2)
        rrect(10.1, 7.8, 13.9, 20.2, 1.2)
        rrect(16.0, 3.8, 19.8, 20.2, 1.2)
    elif name == "etoile":
        pts = []
        for k in range(10):
            r = 9.8 if k % 2 == 0 else 4.2
            a = math.radians(-90 + 36 * k)
            pts.append(P(12 + r * math.cos(a), 12.8 + r * math.sin(a)))
        d.polygon(pts, fill=255)
    elif name == "cadeau":
        rrect(3.4, 8.4, 20.6, 12.4, 1.0)
        rrect(4.8, 13.4, 19.2, 20.8, 1.0)
        ring(9.0, 6.0, 2.9, 1.5)
        ring(15.0, 6.0, 2.9, 1.5)
        d.rectangle([*P(9.0, 8.0), *P(15.0, 8.4)], fill=0)
        rrect(11.0, 8.4, 13.0, 20.8, 0, fill=0)  # ruban : évidé
    elif name == "coche":
        line([(4.8, 12.6), (9.8, 17.6), (19.4, 7.0)], 2.9)
    elif name == "croix":
        line([(6.4, 6.4), (17.6, 17.6)], 3.0)
        line([(17.6, 6.4), (6.4, 17.6)], 3.0)
    else:
        raise ValueError(name)
    return im.resize((px, px), Image.LANCZOS)


def badge(name: str, px: int = 96) -> Image.Image:
    """Petite icône blanche de la barre d'état (fond transparent)."""
    out = Image.new("RGBA", (px, px), (255, 255, 255, 0))
    out.putalpha(_glyph(name, px))
    return out


def _plain_disc(px: int, color) -> Image.Image:
    big = px * SS
    mask = Image.new("L", (big, big), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, big - 1, big - 1], fill=255)
    out = Image.new("RGBA", (px, px), (*color, 0))
    out.putalpha(mask.resize((px, px), Image.LANCZOS))
    return out


def _disc(px: int, color, glyph: str, share: float) -> Image.Image:
    """Rond de couleur plein avec l'icône blanche au centre."""
    out = _plain_disc(px, color)
    g = round(px * share)
    white = Image.new("RGBA", (g, g), (255, 255, 255, 255))
    white.putalpha(_glyph(glyph, g))
    out.alpha_composite(white, ((px - g) // 2, (px - g) // 2))
    return out


def medal(kind: str, px: int = 192) -> Image.Image:
    """Rond de couleur d'une notification (analyses, premium, cadeau, ok) ou d'une alerte sans logo d'équipe."""
    glyph, color = OTHERS.get(kind) or EVENTS[kind]
    return _disc(px, color, glyph, 0.56)


def crest(logo: Image.Image, kind: str, light: bool, px: int = 192) -> Image.Image:
    """Logo du club avec la pastille du type d'alerte en bas à droite."""
    glyph, color = EVENTS[kind]
    out = Image.new("RGBA", (px, px), (0, 0, 0, 0))
    area = round(px * 0.80)  # place du logo, en haut à gauche
    logo = logo.convert("RGBA")
    room = area
    if light:  # logo presque blanc : sur un rond bleu nuit, comme dans l'appli
        out.alpha_composite(_plain_disc(area, NAVY), (0, 0))
        room = round(area * 0.68)
    k = room / max(logo.width, logo.height)
    lg = logo.resize((max(1, round(logo.width * k)), max(1, round(logo.height * k))), Image.LANCZOS)
    out.alpha_composite(lg, ((area - lg.width) // 2, (area - lg.height) // 2))
    pd = round(px * 0.44)  # pastille, avec un liseré blanc
    ringw = round(px * 0.035)
    x = px - pd
    out.alpha_composite(_plain_disc(pd, (255, 255, 255)), (x, x))
    out.alpha_composite(_disc(pd - 2 * ringw, color, glyph, 0.62), (x + ringw, x + ringw))
    return out


def make_static(folder: Path) -> list[Path]:
    """Dessine les icônes fixes dans `folder` : badge-<nom>.png (96 px) et notif-<type>.png (192 px)."""
    folder.mkdir(parents=True, exist_ok=True)
    out = []
    for name in BADGES:
        p = folder / f"badge-{name}.png"
        badge(name).save(p, optimize=True)
        out.append(p)
    for kind in (*OTHERS, *EVENTS):
        p = folder / f"notif-{kind}.png"
        medal(kind).save(p, optimize=True)
        out.append(p)
    return out
