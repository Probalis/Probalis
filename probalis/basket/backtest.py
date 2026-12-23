"""Réglages et test de fiabilité du basket.

    python -m probalis.basket.backtest NBA      (ou EUL, EUC, NCAA)

1) Réglages appris sur une saison de validation (2024/25) : ancienneté des matchs (demi-vie), freins des forces,
   poids du marché, écarts-types, prolongations, mi-temps, égalités. Écrits dans basket/params.json.
2) Test sur des matchs jamais vus pendant les réglages (2025/26 entière, puis 2026/27 jusqu'à hier) : chaque match
   est prévu avec les seuls matchs joués avant lui, comme en vrai. On compare la chance annoncée à ce qui arrive.
   NBA et NCAA : contre les vraies cotes d'avant-match d'ESPN (DraftKings / ESPN BET). EuroLeague et EuroCup : pas
   d'anciennes cotes gratuites, le test porte sur les forces seules (pour l'EuroLeague, le site mélangera aussi les
   cotes de The Odds API ; l'EuroCup n'a de cotes nulle part).
Résumé écrit dans basket/fiabilite.json.
"""
from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from dataclasses import replace
from datetime import date, datetime, timezone
from pathlib import Path

import numpy as np

from . import data
from .leagues import BY_CODE, League, season_of
from .markets import markets, settle
from .model import Expect, Params, fit, load_params, market_view, save_params, tie_chance

REPORT = Path(__file__).with_name("fiabilite.json")
# Sans anciennes cotes gratuites (EuroLeague), le poids du marché ne peut pas être appris : on part de 0,8. En NBA, il
# vaut 1 (les cotes ont toujours fait mieux que nos forces), mais l'EuroLeague est moins suivie par les parieurs.
PRIOR_W = 0.8


def _played(games, season=None):
    return [g for g in games if g.played and g.reg and (season is None or g.season == season)]


def model_preds(games, tests, p: Params) -> dict[str, tuple[float, float]]:
    """(écart, total) des forces pour chaque match testé, avec les seuls matchs joués avant son jour."""
    by_day = defaultdict(list)
    for g in tests:
        by_day[g.date].append(g)
    out = {}
    for d in sorted(by_day):
        r = fit(games, d, p)
        if r is None:
            continue
        for g in by_day[d]:
            out[g.id] = (r.margin(g.home, g.away, g.neutral), r.total(g.home, g.away))
    return out


def _mse(pairs):
    return float(np.mean([(a - b) ** 2 for a, b in pairs])) if pairs else float("inf")


def tune_forces(games, val, p: Params, verbose=True) -> Params:
    """Demi-vie et freins qui prévoient le mieux l'écart et le total du temps réglementaire."""
    best = None
    for hl in (45, 70, 100, 150, 220):
        for rg in (0.5, 1, 2, 5, 10, 20):  # 0,5 et 1 ajoutés pour la NCAA (beaucoup de matchs par équipe)
            q = replace(p, half_life=hl, ridge_m=rg, ridge_t=rg)
            pr = model_preds(games, val, q)
            em = _mse([(pr[g.id][0], g.reg[0] - g.reg[1]) for g in val if g.id in pr])
            et = _mse([(pr[g.id][1], sum(g.reg)) for g in val if g.id in pr])
            if verbose:
                print(f"    demi-vie {hl:>3} j, frein {rg:>2} : écart {math.sqrt(em):.2f}, total {math.sqrt(et):.2f}")
            score = em + et / 2
            if best is None or score < best[0]:
                best = (score, hl, rg)
    _, hl, rg = best
    # Frein du total réglé à part, à demi-vie fixée
    bt = None
    for rt in (0.5, 1, 2, 5, 10, 20, 40):
        q = replace(p, half_life=hl, ridge_m=rg, ridge_t=rt)
        pr = model_preds(games, val, q)
        et = _mse([(pr[g.id][1], sum(g.reg)) for g in val if g.id in pr])
        if bt is None or et < bt[0]:
            bt = (et, rt)
    return replace(p, half_life=hl, ridge_m=rg, ridge_t=bt[1])


def _odds(lg: League, g) -> dict | None:
    if lg.odds != "espn":
        return None
    return data.espn_odds(lg, g, final=True)


def tune_rest(lg, games, val, p: Params) -> Params:
    """Poids du marché, écarts-types, prolongations, mi-temps et égalités."""
    pr = model_preds(games, val, p)
    rows = []
    for g in val:
        if g.id not in pr:
            continue
        mm, tm = pr[g.id]
        mk_mu, mk_tau = market_view(_odds(lg, g), p)
        rows.append((g, mm, tm, mk_mu, mk_tau))
    notes = {"validation": len(rows)}
    ym = np.array([g.reg[0] - g.reg[1] for g, *_ in rows], float)
    yt = np.array([sum(g.reg) for g, *_ in rows], float)
    mm = np.array([r[1] for r in rows], float)
    tm = np.array([r[2] for r in rows], float)
    p = replace(p, model_sigma_m=float(np.std(ym - mm)), model_sigma_t=float(np.std(yt - tm)))
    # Poids du marché (moindres carrés), seulement si les cotes existent
    mk = [(i, r[3]) for i, r in enumerate(rows) if r[3] is not None]
    if len(mk) > 100:
        i = np.array([a for a, _ in mk])
        k = np.array([b for _, b in mk], float)
        d = k - mm[i]
        w = float(np.clip(((ym[i] - mm[i]) * d).sum() / (d * d).sum(), 0, 1))
        blend = w * k + (1 - w) * mm[i]
        p = replace(p, w_m=round(w, 3), sigma_m=float(np.std(ym[i] - blend)))
        notes["odds_share"] = round(len(mk) / len(rows), 3)
    else:
        p = replace(p, w_m=PRIOR_W, sigma_m=p.model_sigma_m)
    mkt = [(j, r[4]) for j, r in enumerate(rows) if r[4] is not None]
    if len(mkt) > 100:
        j = np.array([a for a, _ in mkt])
        # Total du temps réglementaire déduit de la ligne (part des prolongations retirée)
        mu = [rows[x][3] if rows[x][3] is not None else mm[x] for x in j]
        k = np.array([b for _, b in mkt], float)
        k = k - np.array([tie_chance(m, p.sigma_m, p.tie_boost) for m in mu]) * p.ot_total
        d = k - tm[j]
        w = float(np.clip(((yt[j] - tm[j]) * d).sum() / (d * d).sum(), 0, 1))
        blend = w * k + (1 - w) * tm[j]
        p = replace(p, w_t=round(w, 3), sigma_t=float(np.std(yt[j] - blend)))
    else:
        p = replace(p, w_t=PRIOR_W, sigma_t=p.model_sigma_t)

    # Prolongations : points par période, toutes saisons connues
    ots = [g for g in _played(games) if g.ot >= 1]
    per = [(g.hq[g.periods], g.aq[g.periods]) for g in ots if len(g.hq) > g.periods and len(g.aq) > g.periods]
    if len(per) > 20:
        tot = np.array([a + b for a, b in per], float)
        team = np.array([x for pair in per for x in pair], float)
        p = replace(p, ot_total=float(tot.mean()), ot_sd=float(team.std()))
    # Égalités à la fin du temps réglementaire
    mus = []
    for g, m1, _, k1, _ in rows:
        mus.append(m1 if k1 is None else p.w_m * k1 + (1 - p.w_m) * m1)
    obs = float(np.mean([g.reg[0] == g.reg[1] for g, *_ in rows]))
    p = replace(p, tie_boost=_solve_boost(mus, p.sigma_m, obs))
    notes["ties"] = round(obs, 4)

    # Mi-temps
    hrows = [(g, mu) for (g, *_), mu in zip(rows, mus) if g.half]
    hm = np.array([g.half[0] - g.half[1] for g, _ in hrows], float)
    ht = np.array([sum(g.half) for g, _ in hrows], float)
    mu_arr = np.array([mu for _, mu in hrows], float)
    tau_arr = np.array([sum(g.reg) for g, _ in hrows], float)  # proportion du total réellement marqué
    a_m = float((hm * mu_arr).sum() / (mu_arr * mu_arr).sum())
    a_t = float(ht.sum() / tau_arr.sum())
    # Écart-type du total de mi-temps autour de la part du total ATTENDU (pas du total réel)
    tau_exp = []
    for (g, m1, t1, k1, kt), mu in zip(rows, mus):
        if g.half:
            reg_k = None if kt is None else kt - tie_chance(mu, p.sigma_m, p.tie_boost) * p.ot_total
            tau_exp.append(t1 if reg_k is None else p.w_t * reg_k + (1 - p.w_t) * t1)
    tau_exp = np.array(tau_exp, float)
    p = replace(p, h1_m=a_m, h1_t=a_t, h1_sigma_m=float(np.std(hm - a_m * mu_arr)),
                h1_sigma_t=float(np.std(ht - a_t * tau_exp)))
    hobs = float(np.mean(hm == 0))
    p = replace(p, h1_tie_boost=_solve_boost(list(a_m * mu_arr), p.h1_sigma_m, hobs))
    notes["half_ties"] = round(hobs, 4)
    return replace(p, notes=notes)


def _solve_boost(mus, sigma, obs) -> float:
    lo, hi = 0.3, 6.0
    for _ in range(50):
        b = (lo + hi) / 2
        pred = float(np.mean([tie_chance(m, sigma, b) for m in mus]))
        lo, hi = (b, hi) if pred < obs else (lo, b)
    return round((lo + hi) / 2, 3)


# --- Test sur des matchs jamais vus --------------------------------------------------------------------------

def _bins(rows, width=0.1):
    """Par tranche de chance annoncée : nombre, chance moyenne annoncée, part réellement arrivée."""
    out = []
    for k in range(int(round(1 / width))):
        lo, hi = k * width, (k + 1) * width
        sel = [(pp, y) for pp, y in rows if lo <= pp < hi or (k == int(round(1 / width)) - 1 and pp == 1)]
        if len(sel) >= 15:
            out.append({"from": round(lo, 2), "to": round(hi, 2), "n": len(sel),
                        "said": round(float(np.mean([a for a, _ in sel])), 3),
                        "real": round(float(np.mean([b for _, b in sel])), 3)})
    return out


def _brier(rows):
    return round(float(np.mean([(pp - y) ** 2 for pp, y in rows])), 4) if rows else None


def _logloss(rows):
    eps = 1e-6
    return round(float(-np.mean([y * math.log(max(pp, eps)) + (1 - y) * math.log(max(1 - pp, eps)) for pp, y in rows])),
                 4) if rows else None


def evaluate(lg, games, tests, p: Params) -> dict:
    from .markets import _masks, score_laws  # noqa: PLC0415
    pr = model_preds(games, tests, p)
    win = {"blend": [], "model": [], "market": []}
    spread_rows, total_rows, sure = [], [], []
    for g in tests:
        if g.id not in pr:
            continue
        odds = _odds(lg, g)
        y_home = 1.0 if g.hs > g.as_ else 0.0
        for kind in ("blend", "model", "market"):
            if kind == "market" and not odds:
                continue
            q = replace(p, w_m=1.0, w_t=1.0) if kind == "market" else p
            e = _expect(pr[g.id], None if kind == "model" else odds, q, g)
            if e is None:
                continue
            allm = markets(e, q)
            ml = next(m for m in allm if m.key == "bk_ml")
            win[kind].append((ml.selections["1"].prob, y_home))
            if kind != "blend":
                continue
            for m in allm:  # toutes les chances de 50 % ou plus, pour le tableau « annoncé contre réel »
                for s, o2 in m.selections.items():
                    res = settle(m.key, s, m.line, g)
                    if res is not None and o2.prob >= 0.5:
                        sure.append((o2.prob, res, m.key))
            if odds and (odds.get("spread") is not None or odds.get("total") is not None):
                R, F, lo = score_laws(e, q)
                H, A = _masks(F, lo)
                if odds.get("spread") is not None:
                    line = float(odds["spread"])
                    if (g.hs - g.as_) + line != 0:
                        spread_rows.append((float(F[(H - A) + line > 0].sum()),
                                            1.0 if (g.hs - g.as_) + line > 0 else 0.0))
                if odds.get("total") is not None:
                    line = float(odds["total"])
                    if g.hs + g.as_ != line:
                        total_rows.append((float(F[(H + A) > line].sum()), 1.0 if g.hs + g.as_ > line else 0.0))
    rep = {"games": len(pr)}
    for kind, rows in win.items():
        if rows:
            rep[f"win_{kind}"] = {"n": len(rows), "brier": _brier(rows), "logloss": _logloss(rows), "bins": _bins(rows)}
    if spread_rows:
        rep["spread_line"] = {"n": len(spread_rows), "brier": _brier(spread_rows), "bins": _bins(spread_rows)}
    if total_rows:
        rep["total_line"] = {"n": len(total_rows), "brier": _brier(total_rows), "bins": _bins(total_rows)}
    rep["all_markets"] = {"n": len(sure), "bins": _bins([(a, b) for a, b, _ in sure], 0.05)}
    by_key = defaultdict(list)
    for a, b, k in sure:
        by_key[k].append((a, b))
    rep["by_market"] = {k: {"n": len(v), "said": round(float(np.mean([a for a, _ in v])), 3),
                            "real": round(float(np.mean([b for _, b in v])), 3)} for k, v in sorted(by_key.items())}
    return rep


def _expect(pred, odds, p: Params, g) -> Expect | None:
    mm, tm = pred

    class _R:  # forces déjà calculées pour ce match
        def margin(self, *a, **k):
            return mm

        def total(self, *a, **k):
            return tm
    from .model import expect  # noqa: PLC0415
    return expect(_R(), g.home, g.away, g.neutral, odds, p)


def run(code: str, verbose: bool = True) -> dict:
    lg = BY_CODE[code]
    today = datetime.now(timezone.utc).date()
    now_season = season_of(today)
    seasons = list(range(now_season - 3, now_season + 1))
    data.prefetch(lg, seasons, today)
    games = data.history(lg, seasons, today)
    val_season, test_seasons = now_season - 2, [now_season - 1, now_season]
    val = _played(games, val_season)
    tests = [g for s in test_seasons for g in _played(games, s) if g.date < today]
    if verbose:
        print(f"{lg.name_fr} : {len(_played(games))} matchs joués ; réglages sur {val_season}/{val_season + 1} "
              f"({len(val)} matchs), test sur {len(tests)} matchs jamais vus")
    if lg.odds == "espn" and verbose:
        print("  Cotes d'avant-match d'ESPN (lues une fois, puis gardées)…")
    if lg.odds == "espn":
        data.prefetch_odds(lg, val + tests)
    p = load_params(code)
    p = replace(p, game_min=float(lg.minutes))
    p = tune_forces(games, val, p, verbose)
    p = tune_rest(lg, games, val, p)
    save_params(code, p)
    if verbose:
        print("  Réglages :", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in p.__dict__.items()})
    rep = {"league": code, "built": today.isoformat(), "validation": f"{val_season}/{val_season + 1}",
           "test": [f"{s}/{s + 1}" for s in test_seasons], "test_until": today.isoformat(),
           **evaluate(lg, games, tests, p)}
    try:
        allr = json.loads(REPORT.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        allr = {}
    allr[code] = rep
    REPORT.write_text(json.dumps(allr, ensure_ascii=False, indent=1), encoding="utf-8")
    if verbose:
        _print(rep)
    return rep


def _print(rep: dict) -> None:
    print(f"\n  Test sur {rep['games']} matchs jamais vus ({', '.join(rep['test'])})")
    for kind, name in (("win_market", "cotes seules"), ("win_model", "forces seules"), ("win_blend", "Probalis")):
        r = rep.get(kind)
        if r:
            print(f"  Vainqueur, {name:<13}: {r['n']} matchs, Brier {r['brier']}, log-loss {r['logloss']}")
    for key, name in (("spread_line", "Handicap à la ligne du marché"), ("total_line", "Total à la ligne du marché")):
        r = rep.get(key)
        if r:
            print(f"  {name} : {r['n']} matchs, Brier {r['brier']}")
    print("  Annoncé contre réel (tous les paris à 50 % ou plus) :")
    for b in rep["all_markets"]["bins"]:
        print(f"    {b['from']:.0%}-{b['to']:.0%} : {b['n']:>6} paris, annoncé {b['said']:.1%}, arrivé {b['real']:.1%}")


if __name__ == "__main__":
    for c in sys.argv[1:] or ["NBA", "EUL", "EUC", "NCAA"]:
        run(c.upper())
