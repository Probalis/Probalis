"""Tous les paris de basket à partir de l'écart et du total attendus (basket/model.py).

On construit la chance de chaque score du temps réglementaire (écart et total en lois normales, scores entiers),
puis le score final : en cas d'égalité, une prolongation de 5 minutes s'ajoute (re-prolongation tirée à pile ou
face). Les paris des bookmakers comptent les prolongations, sauf « 1X2 temps réglementaire » et la mi-temps.

Clés des marchés (toutes commencent par « bk_ » pour ne jamais être confondues avec celles du foot) :
- bk_ml : vainqueur, prolongations comprises (1 / 2) ;
- bk_1x2 : résultat du temps réglementaire (1 / X / 2) ;
- bk_hc : handicap de l'équipe à domicile (ligne), prolongations comprises (1 / 2) ;
- bk_ou : total de points (ligne), prolongations comprises (over / under) ;
- bk_tt1, bk_tt2 : points de l'équipe à domicile / à l'extérieur (ligne), prolongations comprises ;
- bk_oe : total pair ou impair (odd / even), prolongations comprises ;
- bk_1x2_1h, bk_ou_1h : résultat et total de la 1re mi-temps.
"""
from __future__ import annotations

import math

import numpy as np

from ..core.markets import Market
from ..core.value import Outcome
from .model import Expect, Params

S = Outcome.simple
HC_STEPS = (-6, -4, -2, 0, 2, 4, 6)     # lignes de handicap autour de la ligne principale
OU_STEPS = (-10, -5, 0, 5, 10)          # lignes de total autour de la ligne principale
TT_STEPS = (-4, 0, 4)                   # lignes de points d'une équipe
H1_STEPS = (-4, 0, 4)                   # lignes du total de la 1re mi-temps


def _grid(mu: float, tau: float, sm: float, st: float, boost: float = 1.0) -> tuple[np.ndarray, int]:
    """Chance de chaque score (domicile, extérieur) ; renvoie la matrice et le premier score de la grille.
    boost : les égalités (diagonale) sont plus fréquentes que la loi normale ne le dit (appris sur les matchs)."""
    sd = math.sqrt(st * st + sm * sm) / 2          # écart-type des points d'une équipe
    lo = max(int(min(tau + mu, tau - mu) / 2 - 5.5 * sd), 0)
    hi = int(max(tau + mu, tau - mu) / 2 + 5.5 * sd) + 1
    pts = np.arange(lo, hi + 1, dtype=float)
    H, A = np.meshgrid(pts, pts, indexing="ij")
    logp = -((H - A - mu) ** 2) / (2 * sm * sm) - ((H + A - tau) ** 2) / (2 * st * st)
    m = np.exp(logp - logp.max())
    if boost != 1.0:
        m[np.arange(len(pts)), np.arange(len(pts))] *= boost
    return m / m.sum(), lo


def _ot_kernel(p: Params, mu: float) -> np.ndarray:
    """K[x, y] : chance que la prolongation donne x points à domicile et y à l'extérieur, sans égalité
    (re-prolongation : pile ou face). Écart attendu réduit à la part d'une prolongation (5 minutes sur 48 ou 40)."""
    edge = mu * 5 / p.game_min
    mean = p.ot_total / 2
    xs = np.arange(0, int(mean + 5 * p.ot_sd) + 1, dtype=float)
    wh = np.exp(-((xs - mean - edge / 2) ** 2) / (2 * p.ot_sd ** 2))
    wa = np.exp(-((xs - mean + edge / 2) ** 2) / (2 * p.ot_sd ** 2))
    K = np.outer(wh, wa)
    np.fill_diagonal(K, 0.0)
    return K / K.sum()


def score_laws(e: Expect, p: Params) -> tuple[np.ndarray, np.ndarray, int]:
    """(temps réglementaire, score final avec prolongations, premier score de la grille)."""
    R, lo = _grid(e.mu, e.tau, e.sigma_m, e.sigma_t, p.tie_boost)
    n = R.shape[0]
    K = _ot_kernel(p, e.mu)
    pad = K.shape[0]
    F = np.zeros((n + pad, n + pad))
    F[:n, :n] = R
    for i in np.nonzero(np.diag(R) > 1e-12)[0]:
        t = R[i, i]
        F[i, i] = 0.0
        F[i:i + pad, i:i + pad] += t * K
    return R, F, lo


def _masks(M: np.ndarray, lo: int):
    idx = np.arange(M.shape[0]) + lo
    H, A = np.meshgrid(idx, idx, indexing="ij")
    return H, A


def _half_line(x: float) -> float:
    """Ligne en « ,5 » la plus proche (pas de remboursement)."""
    return math.floor(x) + 0.5


def markets(e: Expect, p: Params) -> list[Market]:
    R, F, lo = score_laws(e, p)
    out: list[Market] = []

    def add(key, group, sel, line=None):
        out.append(Market(key, group, sel, line))

    HF, AF = _masks(F, lo)
    HR, AR = _masks(R, lo)
    DF, TF = HF - AF, HF + AF
    PF = lambda mask: float(F[mask].sum())  # noqa: E731
    PR = lambda mask: float(R[mask].sum())  # noqa: E731

    add("bk_ml", "main", {"1": S(PF(DF > 0)), "2": S(PF(DF < 0))})
    DR = HR - AR
    add("bk_1x2", "main", {"1": S(PR(DR > 0)), "X": S(PR(DR == 0)), "2": S(PR(DR < 0))})

    # Écart et total attendus, prolongations comprises (pour placer les lignes)
    mu_f = float((F * DF).sum())
    tau_f = float((F * TF).sum())
    base_hc = _half_line(-mu_f)
    for k in HC_STEPS:
        line = base_hc + k
        add("bk_hc", "handicap", {"1": S(PF(DF + line > 0)), "2": S(PF(DF + line < 0))}, line)
    base_ou = _half_line(tau_f)
    for k in OU_STEPS:
        line = base_ou + k
        add("bk_ou", "points", {"over": S(PF(TF > line)), "under": S(PF(TF < line))}, line)
    for key, X in (("bk_tt1", HF), ("bk_tt2", AF)):
        base = _half_line(float((F * X).sum()))
        for k in TT_STEPS:
            line = base + k
            add(key, "team", {"over": S(PF(X > line)), "under": S(PF(X < line))}, line)
    add("bk_oe", "points", {"odd": S(PF(TF % 2 == 1)), "even": S(PF(TF % 2 == 0))})

    # 1re mi-temps : même construction, avec la part de l'écart et du total attendus
    h = Expect(e.mu * p.h1_m, e.tau * p.h1_t, p.h1_sigma_m, p.h1_sigma_t, e.source)
    G, glo = _grid(h.mu, h.tau, h.sigma_m, h.sigma_t, p.h1_tie_boost)
    HG, AG = _masks(G, glo)
    DG, TG = HG - AG, HG + AG
    PG = lambda mask: float(G[mask].sum())  # noqa: E731
    add("bk_1x2_1h", "half", {"1": S(PG(DG > 0)), "X": S(PG(DG == 0)), "2": S(PG(DG < 0))})
    base = _half_line(h.tau)
    for k in H1_STEPS:
        line = base + k
        add("bk_ou_1h", "half", {"over": S(PG(TG > line)), "under": S(PG(TG < line))}, line)
    return out


def expected_points(e: Expect, p: Params) -> tuple[float, float]:
    """Points attendus de chaque équipe, prolongations comprises."""
    R, F, lo = score_laws(e, p)
    HF, AF = _masks(F, lo)
    return float((F * HF).sum()), float((F * AF).sum())


# --- Règlement d'un pari et paris du match ------------------------------------------------------------------

def settle(key: str, sel: str, line, g) -> float | None:
    """1 gagné, 0 perdu, None si le pari ne se règle pas avec ce score (ou ligne entière remboursée)."""
    hs, as_ = g.hs, g.as_
    reg, half = g.reg, g.half
    if key == "bk_ml":
        return float((hs > as_) == (sel == "1"))
    if key == "bk_1x2" and reg:
        d = reg[0] - reg[1]
        return float({"1": d > 0, "X": d == 0, "2": d < 0}[sel])
    if key == "bk_hc":
        v = hs - as_ + line
        return None if v == 0 else float((v > 0) == (sel == "1"))
    if key == "bk_ou":
        t = hs + as_
        return None if t == line else float((t > line) == (sel == "over"))
    if key in ("bk_tt1", "bk_tt2"):
        t = hs if key == "bk_tt1" else as_
        return None if t == line else float((t > line) == (sel == "over"))
    if key == "bk_oe":
        return float(((hs + as_) % 2 == 1) == (sel == "odd"))
    if key == "bk_1x2_1h" and half:
        d = half[0] - half[1]
        return float({"1": d > 0, "X": d == 0, "2": d < 0}[sel])
    if key == "bk_ou_1h" and half:
        t = sum(half)
        return None if t == line else float((t > line) == (sel == "over"))
    return None


PICK_TARGET = 0.72      # ligne retenue : celle dont la chance est la plus proche de 72 %
PICK_MIN, PICK_MAX = 0.58, 0.88
PICK_KEYS = ("bk_hc", "bk_ou", "bk_tt1", "bk_tt2", "bk_ou_1h")
MAX_PICKS = 4          # au plus 4 paris par match (choix de l'utilisateur, 22/12/2026)


def picks(ms: list[dict]) -> list[dict]:
    """Les paris du match (format {"k", "s", "l", "p"}), du plus sûr au moins sûr : le vainqueur, puis pour le
    handicap, le total de points, les points de chaque équipe et le total de la 1re mi-temps, la ligne dont la chance
    est la plus proche de 72 % ; tous entre 58 et 88 % (23/12/2026 : un favori à 99 %, fréquent en NCAA, ferait un
    pari à cote 1,01 sans intérêt ; c'est alors le handicap qui est proposé). On garde les 4 plus sûrs."""
    out = []
    ml = next((m for m in ms if m["key"] == "bk_ml"), None)
    if ml:
        s = max(ml["sel"], key=lambda k: ml["sel"][k]["p"])
        if PICK_MIN <= ml["sel"][s]["p"] <= PICK_MAX:
            out.append({"k": "bk_ml", "s": s, "l": None, "p": ml["sel"][s]["p"]})
    for key in PICK_KEYS:
        best = None
        for m in ms:
            if m["key"] != key:
                continue
            for s, v in m["sel"].items():
                if PICK_MIN <= v["p"] <= PICK_MAX and (best is None or abs(v["p"] - PICK_TARGET) < abs(best["p"] - PICK_TARGET)):
                    best = {"k": key, "s": s, "l": m.get("line"), "p": v["p"]}
        if best:
            out.append(best)
    out.sort(key=lambda x: -x["p"])
    return out[:MAX_PICKS]
