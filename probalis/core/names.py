"""Noms affichés : jamais de nom de bookmaker sur le site ni dans les vidéos (règle de Probalis).

Certains clubs européens portent le nom d'un sponsor de paris (« Crvena Zvezda Meridianbet Belgrade ») :
on l'enlève de ce qu'on affiche. Les autres sponsors (Armani, Kosner…) font partie du nom officiel et restent.
"""
from __future__ import annotations

import re

BOOKMAKERS = re.compile(
    r"\s*\b(meridian ?bet|mozzart(?: ?bet)?|bet ?365|betway|1x ?bet|betano|stoiximan|bwin|unibet|betclic|"
    r"winamax|admiral ?bet|superbet|tipico|novibet|pinnacle|bet ?pawa|sporty ?bet|pari ?match|betsson|"
    r"betfair|interwetten|efbet|sisal|snai|codere|fonbet|olimp ?bet|melbet|1win|22bet|betwinner|"
    r"premier ?bet|draft ?kings|fan ?duel|caesars|bet ?mgm|espn ?bet)\b", re.I)


def clean_team(name: str | None) -> str:
    """Nom d'équipe sans sponsor de paris (le nom d'origine s'il ne resterait rien)."""
    if not name:
        return name or ""
    out = re.sub(r"\s{2,}", " ", BOOKMAKERS.sub("", name)).strip(" -")
    return out or name
