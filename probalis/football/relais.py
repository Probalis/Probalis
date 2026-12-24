"""Relais des cotes : chaque match prend les cotes de la première source qui les a, dans cet ordre.

1. football-data.co.uk (championnats ; fichier lu avant, passé ici dans `have`) ;
2. The Odds API (compétitions de oddsapi.SPORTS, quota mensuel) ;
3. BSD (toutes les compétitions qu'il suit, quota quotidien).

Une source sans clé, en panne, qui refuse (quota épuisé) ou qui n'a pas le match laisse simplement la main à la
suivante ; si aucune n'a de cotes, le match est calculé par le modèle seul, comme avant. Pour ajouter une source :
une fonction (code, matchs sans cotes) -> {numéro du match: cotes} dans SOURCES, à sa place dans l'ordre.
"""
from __future__ import annotations

from datetime import datetime

from . import bsd, oddsapi
from .fixtures import Fixture

# (nom affiché dans le rapport et la fiche, fonction)
SOURCES = (
    ("oddsapi", lambda code, fx, now, verbose: oddsapi.odds_for(code, fx, now, verbose)),
    ("bsd", lambda code, fx, now, verbose: bsd.odds_for(fx, now, verbose, code=code)),
)


def cotes(code: str, fixtures: list[Fixture], have: dict[str, dict] | None = None, now: datetime | None = None,
          verbose: bool = True, sources=SOURCES) -> tuple[dict[str, dict], dict[str, str]]:
    """(cotes par match, source par match). `have` : cotes déjà trouvées (football-data), source « fd »."""
    odds = {k: v for k, v in (have or {}).items() if ("1x2", None) in v}
    src = {k: "fd" for k in odds}
    for name, fn in sources:
        missing = [f for f in fixtures if f.event_id not in odds]
        if not missing:
            break
        try:
            got = fn(code, missing, now, verbose) or {}
        except Exception as e:  # noqa: BLE001 — une source en panne ne bloque jamais le calcul
            if verbose:
                print(f"  Cotes {code} : source {name} en panne ({type(e).__name__}), on passe à la suivante")
            continue
        for k, v in got.items():
            if k not in odds and ("1x2", None) in v:
                odds[k], src[k] = v, name
    return odds, src
