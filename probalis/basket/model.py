"""Moteur basket : forces des équipes, cotes du marché, puis la loi des scores.

1) Forces : deux régressions pondérées par l'ancienneté des matchs (demi-vie en jours), avec un frein (« ridge »)
   qui ramène les équipes peu vues vers la moyenne :
   - écart de points du temps réglementaire = avantage du terrain + force(domicile) - force(extérieur) ;
   - total de points du temps réglementaire = moyenne + rythme(domicile) + rythme(extérieur).
2) Marché : l'écart de points (handicap) et le total proposés par les bookmakers donnent l'écart et le total
   attendus ; à défaut, la cote du vainqueur donne l'écart. Les lignes des bookmakers comptent les prolongations.
3) Mélange : écart = p x marché + (1 - p) x forces ; idem pour le total (poids appris sur les saisons passées,
   basket/params.json).
4) Loi des scores : écart et total suivent des lois normales ; on en tire la chance de chaque score du temps
   réglementaire, puis on ajoute les prolongations quand il y a égalité (basket/markets.py).
"""
from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path

import numpy as np

from ..core.value import devig
from .data import Game

PARAMS_FILE = Path(__file__).with_name("params.json")


@dataclass
class Params:
    half_life: float = 90.0          # jours : un match vieux de 90 jours compte moitié moins
    ridge_m: float = 6.0             # frein des forces (écart)
    ridge_t: float = 6.0             # frein des rythmes (total)
    sigma_m: float = 12.5            # écart-type de l'écart de points (temps réglementaire) autour de l'attendu
    sigma_t: float = 18.0            # écart-type du total de points (temps réglementaire)
    model_sigma_m: float = 13.5      # mêmes chiffres quand on n'a que les forces (sans cotes) : plus d'incertitude
    model_sigma_t: float = 19.5
    ot_total: float = 20.0           # points marqués pendant une prolongation (les deux équipes)
    ot_sd: float = 4.5               # écart-type des points de chaque équipe en prolongation
    h1_m: float = 0.5                # part de l'écart attendu réalisée à la mi-temps
    h1_t: float = 0.5                # part du total attendu marquée en 1re mi-temps
    h1_sigma_m: float = 9.0
    h1_sigma_t: float = 12.0
    w_m: float = 0.85                # poids du marché dans l'écart attendu
    w_t: float = 0.85                # poids du marché dans le total attendu
    tie_boost: float = 1.0           # égalités à la fin du temps réglementaire : plus fréquentes que la loi normale
    h1_tie_boost: float = 1.0        # même chose à la mi-temps (fins de match « serrées » volontairement)
    game_min: float = 48.0           # durée d'un match (NBA 48 minutes, EuroLeague 40)
    notes: dict = field(default_factory=dict)


def load_params(code: str) -> Params:
    try:
        raw = json.loads(PARAMS_FILE.read_text(encoding="utf-8")).get(code) or {}
    except (OSError, ValueError):
        raw = {}
    known = {k: v for k, v in raw.items() if k in Params.__dataclass_fields__}
    return Params(**known)


def save_params(code: str, p: Params) -> None:
    try:
        allp = json.loads(PARAMS_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        allp = {}
    allp[code] = asdict(p)
    PARAMS_FILE.write_text(json.dumps(allp, ensure_ascii=False, indent=1), encoding="utf-8")


# --- Forces des équipes --------------------------------------------------------------------------------------

@dataclass
class Ratings:
    teams: dict[str, int]
    hca: float                        # avantage du terrain (points)
    force: np.ndarray                 # force de chaque équipe (écart)
    t0: float                         # total moyen
    pace: np.ndarray                  # rythme de chaque équipe (total)
    n: int                            # matchs utilisés

    def margin(self, home: str, away: str, neutral: bool = False) -> float:
        f = lambda t: self.force[self.teams[t]] if t in self.teams else 0.0  # noqa: E731
        return (0.0 if neutral else self.hca) + f(home) - f(away)

    def total(self, home: str, away: str) -> float:
        p = lambda t: self.pace[self.teams[t]] if t in self.teams else 0.0  # noqa: E731
        return self.t0 + p(home) + p(away)

    def knows(self, team: str) -> bool:
        return team in self.teams

    def power(self, team: str) -> float:
        return float(self.force[self.teams[team]]) if team in self.teams else 0.0


def fit(games: list[Game], day: date, p: Params) -> Ratings | None:
    """Forces au jour donné, à partir des matchs joués avant ce jour (temps réglementaire)."""
    rows = [g for g in games if g.played and g.reg and g.date < day]
    if len(rows) < 30:
        return None
    teams: dict[str, int] = {}
    for g in rows:
        for t in (g.home, g.away):
            teams.setdefault(t, len(teams))
    n, k = len(rows), len(teams)
    age = np.array([(day - g.date).days for g in rows], dtype=float)
    w = 0.5 ** (age / p.half_life)
    hi = 1 + np.array([teams[g.home] for g in rows])
    ai = 1 + np.array([teams[g.away] for g in rows])
    reg = np.array([g.reg for g in rows], dtype=float)
    m, t = reg[:, 0] - reg[:, 1], reg[:, 0] + reg[:, 1]
    home = np.array([0.0 if g.neutral else 1.0 for g in rows])

    # Équations normales construites directement (chaque match ne touche que 3 colonnes) : même résultat qu'avec la
    # grande matrice des matchs, mais bien plus rapide avec les ~360 équipes de la NCAA.
    def solve(col0, sign, y, ridge):
        """Colonnes [col0, équipes…] ; équipe à domicile +1, équipe à l'extérieur « sign »."""
        A = np.zeros((k + 1, k + 1))
        b = np.zeros(k + 1)
        A[0, 0] = float((w * col0 * col0).sum())
        for idx, s in ((hi, 1.0), (ai, sign)):
            np.add.at(A[0], idx, w * col0 * s)
            np.add.at(A[:, 0], idx, w * col0 * s)
            np.add.at(A, (idx, idx), w)
            np.add.at(b, idx, w * y * s)
        np.add.at(A, (hi, ai), w * sign)
        np.add.at(A, (ai, hi), w * sign)
        b[0] = float((w * col0 * y).sum())
        pen = np.full(k + 1, ridge)
        pen[0] = 1e-6
        return np.linalg.solve(A + np.diag(pen), b)

    beta = solve(home, -1.0, m, p.ridge_m)                 # écart : avantage du terrain + force(dom.) - force(ext.)
    gamma = solve(np.ones(n), 1.0, t, p.ridge_t)           # total : moyenne + rythme(dom.) + rythme(ext.)
    return Ratings(teams, float(beta[0]), beta[1:], float(gamma[0]), gamma[1:], n)


# --- Lecture des cotes ----------------------------------------------------------------------------------------

def _phi_inv(p: float) -> float:
    """Inverse de la loi normale (méthode d'Acklam, précision ~1e-9)."""
    p = min(max(p, 1e-9), 1 - 1e-9)
    a = [-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02, 1.383577518672690e+02,
         -3.066479806614716e+01, 2.506628277459239e+00]
    b = [-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02, 6.680131188771972e+01,
         -1.328068155288572e+01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00, -2.549732539343734e+00,
         4.374664141464968e+00, 2.938163982698783e+00]
    d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00, 3.754408661907416e+00]
    lo = 0.02425
    if p < lo:
        q = math.sqrt(-2 * math.log(p))
        return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / \
            ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1)
    if p > 1 - lo:
        return -_phi_inv(1 - p)
    q = p - 0.5
    r = q * q
    return (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / \
        (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1)


def _pair(o1, o2) -> float | None:
    """Chance de la 1re issue, marge retirée ; None si une cote manque. Cotes absentes du handicap : 50/50."""
    if not o1 or not o2 or o1 <= 1 or o2 <= 1:
        return None
    return devig([o1, o2])[0]


def market_view(odds: dict | None, p: Params) -> tuple[float | None, float | None]:
    """(écart attendu, total attendu) lus dans les cotes, prolongations comprises ; None quand la cote manque.

    odds : {"spread": handicap de l'équipe à domicile (-8.5 = favorite de 8,5 points), "spread_h", "spread_a",
            "total", "over", "under", "ml_h", "ml_a"} (cotes décimales)."""
    if not odds:
        return None, None
    mu = tau = None
    s = odds.get("spread")
    if s is not None:
        pc = _pair(odds.get("spread_h"), odds.get("spread_a"))
        pc = 0.5 if pc is None else pc
        # L'équipe à domicile couvre si écart final > -s : écart attendu = -s + sigma x Phi^-1(chance de couvrir)
        mu = -float(s) + p.sigma_m * _phi_inv(pc)
    else:
        ph = _pair(odds.get("ml_h"), odds.get("ml_a"))
        if ph is not None:
            mu = p.sigma_m * _phi_inv(ph)
    tot = odds.get("total")
    if tot is not None:
        po = _pair(odds.get("over"), odds.get("under"))
        po = 0.5 if po is None else po
        tau = float(tot) + p.sigma_t * _phi_inv(po)
    return mu, tau


def tie_chance(mu: float, sigma: float, boost: float = 1.0) -> float:
    """Chance d'égalité à la fin du temps réglementaire (écart entier, loi normale, corrigée par boost)."""
    z = lambda x: 0.5 * (1 + math.erf(x / (sigma * math.sqrt(2))))  # noqa: E731
    t = z(0.5 - mu) - z(-0.5 - mu)
    return boost * t / (1 - t + boost * t)


@dataclass
class Expect:
    mu: float                         # écart attendu (temps réglementaire)
    tau: float                        # total attendu (temps réglementaire)
    sigma_m: float
    sigma_t: float
    source: str                       # « market » (cotes mélangées aux forces), « model » (forces seules)
    mu_model: float | None = None
    tau_model: float | None = None
    mu_market: float | None = None    # prolongations comprises, comme les bookmakers
    tau_market: float | None = None


def expect(r: Ratings | None, home: str, away: str, neutral: bool, odds: dict | None, p: Params) -> Expect | None:
    """Écart et total attendus du temps réglementaire, en mélangeant forces et cotes."""
    mm = r.margin(home, away, neutral) if r else None
    tm = r.total(home, away) if r else None
    mk_mu, mk_tau = market_view(odds, p)
    if mm is None and mk_mu is None:
        return None
    mu = mk_mu if mm is None else mm if mk_mu is None else p.w_m * mk_mu + (1 - p.w_m) * mm
    if tm is None and mk_tau is None:
        return None
    if mk_tau is not None:
        # Les lignes de total comptent les prolongations : on retire leur part pour le temps réglementaire
        reg_tau = mk_tau - tie_chance(mu, p.sigma_m, p.tie_boost) * p.ot_total
        tau = reg_tau if tm is None else p.w_t * reg_tau + (1 - p.w_t) * tm
    else:
        tau = tm
    market = mk_mu is not None or mk_tau is not None
    sm = p.sigma_m if mk_mu is not None else p.model_sigma_m
    st = p.sigma_t if mk_tau is not None else p.model_sigma_t
    return Expect(mu, tau, sm, st, "market" if market else "model", mm, tm, mk_mu, mk_tau)
