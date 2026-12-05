"""Contrôle des matchs : à chaque calcul, nos matchs des prochains jours sont comparés à ceux d'ESPN.

Demande du porteur du projet (5/12/2026, « une bonne vérification en profondeur … pour éviter ce genre d'erreur
maintenant et à l'avenir ») : TheSportsDB gratuit oublie parfois des matchs (premiers tours des coupes : 1 match sur
18 au 2e tour de FA Cup). Chaque compétition suivie chez ESPN est donc vérifiée : un match pas encore commencé
qu'ESPN annonce dans les 3 jours et que nous n'avons pas est signalé (rapport du calcul, « gaps », affiché dans
Probalis Office avec les matchs annoncés, analysés et les équipes non reconnues). Les matchs que nous avons et
qu'ESPN ne connaît pas sont signalés comme douteux (souvent reportés). Avant ce contrôle, completer.py a déjà
corrigé et complété ce qu'il pouvait avec ESPN : ce qui reste ici est ce qu'il n'a pas su faire.

Aucun appel en plus dans la plupart des cas : les journées ESPN sont déjà lues (et gardées en cache) pour le direct.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from . import espn

DAYS = 3                       # jours contrôlés : aujourd'hui et les deux suivants
SKIP = ("STATUS_POSTPONED", "STATUS_CANCELED", "STATUS_ABANDONED", "STATUS_SUSPENDED")


def compare(code: str, fixtures: list, today: date, now: datetime | None = None) -> tuple[list[dict], list[dict]]:
    """(manquants, douteux) sur les DAYS prochains jours.
    manquants : matchs pas encore commencés qu'ESPN annonce et que nous n'avons pas ;
    douteux : nos matchs pas encore commencés qu'ESPN ne connaît pas, un jour où il donne d'autres matchs de la même
    compétition (souvent un match reporté que TheSportsDB annonce encore).
    Chaque match : {"ko": heure ISO, "h": domicile, "a": extérieur}. Rien si la compétition n'est pas chez ESPN."""
    slug = espn.SLUGS.get(code)
    if not slug:
        return [], []
    start = datetime.combine(today, datetime.min.time(), timezone.utc)
    end = start + timedelta(days=DAYS)
    now = now or datetime.now(timezone.utc)
    theirs, seen, covered_days = [], set(), set()
    for k in range(-1, DAYS):  # la veille aussi : ESPN range les matchs du soir à l'heure de New York
        day = today + timedelta(days=k)
        evs = espn.scoreboard(slug, day, now)
        if evs:
            covered_days.add(day)
        for ev in evs:
            if (ev["id"] in seen or not ev.get("ko") or ev.get("st") != "pre" or (ev.get("sn") or "") in SKIP
                    or ev.get("tbd")):
                continue
            ko = espn._dt(ev["ko"])  # noqa: SLF001
            if start <= ko < end and ev.get("h") and ev.get("a"):
                seen.add(ev["id"])
                theirs.append(ev)
    if not covered_days:
        return [], []
    margin = timedelta(hours=12)
    ours = [f for f in fixtures if start - margin <= f.kickoff_utc < end + margin]
    items = [{"key": f.event_id, "league": code, "kickoff": f.kickoff_utc.isoformat(), "home": f.home_tsdb,
              "away": f.away_tsdb} for f in ours]
    linked = espn.link(items, now) if items else {}
    covered = {ref[1] for ref in linked.values()}
    gaps = [{"ko": ev["ko"], "h": ev["h"][0], "a": ev["a"][0]}
            for ev in sorted(theirs, key=lambda e: e["ko"]) if ev["id"] not in covered]
    doubtful = [{"ko": f.kickoff_utc.strftime("%Y-%m-%dT%H:%MZ"), "h": f.home_tsdb, "a": f.away_tsdb}
                for f in sorted(ours, key=lambda f: f.kickoff_utc)
                if f.event_id not in linked and now < f.kickoff_utc < end and espn.espn_day(f.kickoff_utc) in covered_days]
    return gaps, doubtful


def espn_gaps(code: str, fixtures: list, today: date, now: datetime | None = None) -> list[dict]:
    """Matchs pas encore commencés qu'ESPN annonce d'ici DAYS jours et qui manquent chez nous (voir compare)."""
    return compare(code, fixtures, today, now)[0]


def check(code: str, fixtures: list, today: date, report: dict) -> None:
    """Range les manques et les matchs douteux d'une compétition dans le rapport du calcul (« gaps », « doubtful ») ;
    une panne ne bloque jamais le calcul."""
    try:
        gaps, doubtful = compare(code, fixtures, today)
    except Exception as e:  # noqa: BLE001
        report.setdefault("gaps_errors", {})[code] = f"{type(e).__name__}: {e}"
        return
    if gaps:
        report.setdefault("gaps", {})[code] = gaps
    if doubtful:
        report.setdefault("doubtful", {})[code] = doubtful
