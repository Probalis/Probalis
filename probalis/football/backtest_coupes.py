"""Test de fiabilité des coupes nationales et des coupes des autres continents (ajoutées le 4/12/2026).

Rejoué deux semaines par deux semaines : le modèle relié n'apprend que sur les matchs d'avant.
- Vérité : résultat à 90 minutes (un match fini après prolongation ou aux tirs au but compte comme un nul).
- Repère : fréquences 1-N-2 des matchs de coupe de l'année d'avant.
- Indice coupe : écart entre les deux équipes multiplié par k dans tous les matchs de coupe ; indice petit club :
  seulement face à un club d'une division non suivie. k appris sur 2024/25, testé sur 2025/26 (jamais vue).
- Prolongation comptée comme un nul pour apprendre : avec et sans.
Aucun appel nouveau à TheSportsDB : seuls les tours déjà gardés en cache sont lus (data/cache/tsdb).
Résultats du 4/12/2026 : docs/05-fiabilite.md.

Usage : python -m probalis.football.backtest_coupes                      (coupes nationales et autres continents)
        python -m probalis.football.backtest_coupes national:France,Spain (quelques pays seulement)
"""
from __future__ import annotations

import dataclasses
import math
import sys
from datetime import date, timedelta

import numpy as np

from ..core.scores import score_matrix
from . import coupes, fixtures
from .leagues import CUP_ROUND_CODES
from .model import fit_linked

KS = (0.7, 0.8, 0.9, 1.0, 1.1)


def outcome(g):
    if g.extra_time:
        return 1
    return 0 if g.hg > g.ag else 1 if g.hg == g.ag else 2


def cached(lg, seasons):
    out = []
    for s in seasons:
        for r in sorted(set(CUP_ROUND_CODES) | {400}):
            if fixtures._cache_path("eventsround", {"id": lg.tsdb_id, "r": r, "s": s}).exists():
                out += fixtures.round_events(lg.tsdb_id, s, r, past_season=True)
    return out


def run(data, comps, start, end, step=14, clear_et=False):
    games = [dataclasses.replace(g, extra_time=False) for g in data.games] if clear_et else data.games
    tests = sorted((g for g in data.games if g.kind == "cup" and g.comp in comps and start <= g.date < end),
                   key=lambda g: g.date)
    rows = []   # (outcome, base probs, {k: probs}, known, lowdiv)
    t = start
    while t < end:
        window = [g for g in tests if t <= g.date < t + timedelta(days=step)]
        if window:
            extra = {g.home for g in window} | {g.away for g in window}
            try:
                model = fit_linked(games, data.group_of, t, first_half_share=data.first_half_share, extra_teams=extra)
            except ValueError:
                t += timedelta(days=step)
                continue
            past = [outcome(g) for g in data.games if g.kind == "cup" and g.date < t and (t - g.date).days <= 365]
            base = np.bincount(past, minlength=3) / len(past) if len(past) >= 30 else np.array([0.45, 0.26, 0.29])
            views = {}
            for g in window:
                if g.home not in model.teams or g.away not in model.teams:
                    continue
                key = ("cup", g.neutral)
                views.setdefault(key, model.view(*key))
                lam, mu = views[key].rates(g.home, g.away)
                L = (math.log(lam) + math.log(mu)) / 2
                ps = {}
                for k in KS:
                    lk, mk = math.exp(L + k * (math.log(lam) - L)), math.exp(L + k * (math.log(mu) - L))
                    m = score_matrix(lk, mk, model.rho)
                    p = np.array([np.tril(m, -1).sum(), np.trace(m), np.triu(m, 1).sum()])
                    ps[k] = p / p.sum()
                known = model.weight_by_team.get(g.home, 0) > 0 and model.weight_by_team.get(g.away, 0) > 0
                low = any(str(data.group_of.get(x, "")).startswith("hors:") for x in (g.home, g.away))
                rows.append((outcome(g), base, ps, known, low))
        t += timedelta(days=step)
    return rows


def ll(rows, k=1.0, sel=lambda r: True):
    rs = [r for r in rows if sel(r)]
    if not rs:
        return None, None, 0
    m = float(np.mean([-math.log(max(r[2][k][r[0]], 1e-12)) for r in rs]))
    b = float(np.mean([-math.log(max(r[1][r[0]], 1e-12)) for r in rs]))
    return m, b, len(rs)


def ll_low(rows, k):
    """k appliqué seulement aux matchs avec un club peu ou pas connu (les autres tels quels)."""
    return float(np.mean([-math.log(max(r[2][k if not (r[3] and not r[4]) else 1.0][r[0]], 1e-12)) for r in rows]))


def fav(rows, k=1.0, sel=lambda r: True):
    f = [(r[2][k].max(), int(np.argmax(r[2][k]) == r[0])) for r in rows if r[2][k].max() >= 0.6 and sel(r)]
    return (len(f), np.mean([p for p, _ in f]), np.mean([w for _, w in f])) if f else (0, 0, 0)


def show(name, rows, k=1.0):
    m, b, n = ll(rows, k)
    if not n:
        print(f"[{name}] aucun match")
        return
    mk, bk, nk = ll(rows, k, lambda r: r[3] and not r[4])
    ml, bl, nl = ll(rows, k, lambda r: not (r[3] and not r[4]))
    nf, pf, wf = fav(rows, k)
    print(f"[{name}] {n} matchs | moteur {m:.4f} | repère {b:.4f} | {'mieux' if m < b else 'MOINS BIEN'}")
    if nk:
        print(f"     clubs connus des deux côtés : {nk} | moteur {mk:.4f} | repère {bk:.4f}")
    if nl:
        print(f"     avec un club peu ou pas connu : {nl} | moteur {ml:.4f} | repère {bl:.4f}")
    if nf:
        print(f"     favoris à 60 % ou plus : {nf}, annoncés {pf * 100:.1f} %, gagnés à 90 min {wf * 100:.1f} %")
    for lab, sel in (("connus", lambda r: r[3] and not r[4]), ("peu connus", lambda r: not (r[3] and not r[4]))):
        nf, pf, wf = fav(rows, k, sel)
        if nf:
            print(f"        dont clubs {lab} : {nf}, annoncés {pf * 100:.1f} %, gagnés {wf * 100:.1f} %")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    coupes.reset_budget(0)
    what = sys.argv[1:] or ["national", "continental"]
    learn, test, noet = [], [], []
    only = [w.split(":", 1)[1].split(",") for w in what if w.startswith("national:")]
    if "national" in what or only:
        for cups in coupes.groups_of("national"):
            name = cups[0].country_en
            if only and name not in only[0]:
                continue
            comps = {lg.code for lg in cups}
            ev_te = [e for lg in cups for e in cached(lg, ["2025-2026", "2024-2025", "2025", "2024"])]
            ev_lr = [e for lg in cups for e in cached(lg, ["2024-2025", "2024"])]
            d_te = coupes.national_data(cups, date(2026, 7, 1), events=ev_te)
            d_lr = coupes.national_data(cups, date(2025, 7, 1), events=ev_lr)
            r_te = run(d_te, comps, date(2025, 7, 1), date(2026, 6, 30))
            r_no = run(d_te, comps, date(2025, 7, 1), date(2026, 6, 30), clear_et=True)
            r_lr = run(d_lr, comps, date(2024, 7, 1), date(2025, 6, 30))
            show(f"{name} 2025/26", r_te)
            learn += r_lr
            test += r_te
            noet += r_no
    if "continental" in what:
        for cups in coupes.groups_of("continental"):
            for lg in cups:
                cal = lg.calendar
                s_te, s_lr = (["2025"], ["2024"]) if cal else (["2025-2026"], ["2024-2025"])
                ev_te, ev_lr = cached(lg, s_te + s_lr), cached(lg, s_lr)
                st, en = (date(2025, 1, 1), date(2025, 12, 31)) if cal else (date(2025, 7, 1), date(2026, 6, 30))
                d_te = coupes.continental_data([lg], date(2026, 7, 1) if not cal else date(2026, 1, 1), events=ev_te)
                r_te = run(d_te, {lg.code}, st, en)
                show(f"{lg.code} {s_te[0]}", r_te)
                # Écart entre équipes réduit (k) : appris sur la saison d'avant, testé sur la saison jamais vue
                d_lr = coupes.continental_data([lg], date(2025, 7, 1) if not cal else date(2025, 1, 1), events=ev_lr)
                st_l, en_l = (date(2024, 1, 1), date(2024, 12, 31)) if cal else (date(2024, 7, 1), date(2025, 6, 30))
                r_lr = run(d_lr, {lg.code}, st_l, en_l)
                if r_lr and r_te:
                    kb = min(KS, key=lambda k: ll(r_lr, k)[0])
                    print(f"     écart réduit : k appris = {kb} sur {len(r_lr)} matchs ; test {ll(r_te, 1.0)[0]:.4f} -> "
                          f"{ll(r_te, kb)[0]:.4f} | {'mieux' if ll(r_te, kb)[0] < ll(r_te, 1.0)[0] else 'pas mieux'}")
    if learn and test:
        best = min(KS, key=lambda k: ll(learn, k)[0])
        print(f"[Indice coupe] appris sur 2024/25 ({len(learn)} matchs) : k = {best} "
              f"({ll(learn, 1.0)[0]:.4f} -> {ll(learn, best)[0]:.4f})")
        print(f"   test 2025/26 ({len(test)} matchs) : sans {ll(test, 1.0)[0]:.4f} | avec k={best} {ll(test, best)[0]:.4f}"
              f" | {'mieux' if ll(test, best)[0] < ll(test, 1.0)[0] else 'pas mieux : non gardé'}")
        bl = min(KS, key=lambda k: ll_low(learn, k))
        print(f"[Indice petit club] appris sur 2024/25 : k = {bl} ({ll_low(learn, 1.0):.4f} -> {ll_low(learn, bl):.4f})"
              f" | test 2025/26 : {ll_low(test, 1.0):.4f} -> {ll_low(test, bl):.4f}"
              f" | {'mieux' if ll_low(test, bl) < ll_low(test, 1.0) else 'pas mieux : non gardé'}")
        show("Toutes coupes nationales 2025/26", test)
        print(f"[Prolongation = nul à 90 min, coupes nationales] après {ll(test)[0]:.4f} | avant {ll(noet)[0]:.4f}"
              f" | {len(test)} matchs")


if __name__ == "__main__":
    main()
