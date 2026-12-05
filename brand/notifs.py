"""Dessine les icônes fixes des notifications dans brand/png/ (copiées dans /icons/ à la construction du site) :
badge-<nom>.png (petites icônes blanches de la barre d'état d'Android, 96 px) et notif-<type>.png (ronds de couleur
avec l'icône en blanc, 192 px). Les dessins sont dans probalis/site/notif_icons.py.

Lancer depuis le dossier du dépôt : python brand/notifs.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from probalis.site.notif_icons import make_static  # noqa: E402

if __name__ == "__main__":
    for p in make_static(Path(__file__).parent / "png"):
        print(p.name)
