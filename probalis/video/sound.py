"""Son de la vidéo du jour (23/12/2026) : une petite musique originale à 120 battements par minute et des bruitages
calés sur l'image (cartes, coches, points, cadenas), tout fabriqué ici avec numpy : aucun fichier, aucun droit
d'auteur. Depuis le 25/12/2026, la voix (voice.py) passe par-dessus : la musique baisse pendant qu'elle parle. Sur TikTok, on peut baisser ce son et ajouter une musique de la bibliothèque.

events : liste de (nom, temps en s, réglage). Noms : impact, riser, drop, whoosh, swish, win, loss, tick, swell,
flip, lock, shimmer, logo, pop, end.
"""
from __future__ import annotations

import wave
from pathlib import Path

import numpy as np

SR = 48000
BPM = 120
BEAT = 60 / BPM
_RNG = np.random.default_rng(23122026)   # même graine : le même son à chaque fabrication

# Am - F - C - G (une mesure chacun) ; fondamentales de la basse et notes de la nappe
CHORDS = [(55.00, (220.00, 261.63, 329.63)), (43.65, (174.61, 220.00, 261.63)),
          (65.41, (196.00, 261.63, 329.63)), (49.00, (196.00, 246.94, 293.66))]
PENTA = (659.25, 783.99, 880.00, 1046.50, 1174.66, 1318.51, 1567.98, 1760.00, 2093.00)  # do majeur pentatonique


def _t(dur: float) -> np.ndarray:
    return np.arange(int(dur * SR)) / SR


def _noise(n: int) -> np.ndarray:
    return _RNG.standard_normal(n)


def _svf(x: np.ndarray, fc, q: float = 0.8, mode: str = "band") -> np.ndarray:
    """Filtre à variable d'état (Chamberlin) ; fc peut changer à chaque échantillon (balayages)."""
    fc = np.broadcast_to(np.minimum(np.asarray(fc, dtype=float), 7000.0), x.shape)
    f = 2 * np.sin(np.pi * fc / SR)
    low = band = 0.0
    out = np.empty_like(x)
    damp = 1 / q
    for i in range(len(x)):
        high = x[i] - low - damp * band
        band += f[i] * high
        low += f[i] * band
        out[i] = band if mode == "band" else (low if mode == "low" else high)
    return out


def _hp(x: np.ndarray, a: float = 0.9) -> np.ndarray:
    """Passe-haut très simple (différence) : enlève le grave d'un bruit."""
    y = np.empty_like(x)
    prev_x = prev_y = 0.0
    for i in range(len(x)):
        prev_y = a * (prev_y + x[i] - prev_x)
        prev_x = x[i]
        y[i] = prev_y
    return y


def _lp1(x: np.ndarray, fc: float) -> np.ndarray:
    """Passe-bas d'ordre 1 (vectorisé par scipy si présent)."""
    from scipy.signal import lfilter  # noqa: PLC0415
    a = np.exp(-2 * np.pi * fc / SR)
    return lfilter([1 - a], [1, -a], x)


def _sine_sweep(f0: float, f1: float, dur: float, curve: float = 30.0) -> np.ndarray:
    t = _t(dur)
    f = f1 + (f0 - f1) * np.exp(-t * curve)
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


# --- Instruments ---------------------------------------------------------------------------------------------

def kick() -> np.ndarray:
    t = _t(0.42)
    body = _sine_sweep(160, 46, 0.42, 26) * np.exp(-t * 7.5)
    click = _lp1(_noise(len(t)), 5000) * np.exp(-t * 500) * 0.5
    return np.tanh(1.6 * (body + click)) * 0.95


def hat(open_: bool = False) -> np.ndarray:
    d = 0.16 if open_ else 0.045
    t = _t(d)
    return _hp(_noise(len(t)), 0.6) * np.exp(-t * (22 if open_ else 90)) * 0.5


def clap() -> np.ndarray:
    t = _t(0.3)
    env = sum(np.exp(-np.clip(t - o, 0, None) * 160) * (t >= o) for o in (0, 0.011, 0.023)) + 0.5 * np.exp(-t * 16)
    return _svf(_noise(len(t)), 1500, 0.9) * env * 0.9


def bass(f: float, dur: float = 0.22) -> np.ndarray:
    t = _t(dur)
    env = np.minimum(1, t / 0.006) * np.exp(-t * 6) * np.clip((dur - t) / 0.02, 0, 1)
    y = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t) + 0.12 * np.sin(2 * np.pi * 3 * f * t)
    return np.tanh(1.4 * y) * env


def pad(freqs, dur: float, detune: float = 0.0) -> np.ndarray:
    """Nappe douce : dents de scie à harmoniques limitées (pas de crénelage), un peu désaccordées."""
    t = _t(dur)
    y = np.zeros_like(t)
    for f in freqs:
        for k in range(1, 9):
            y += np.sin(2 * np.pi * k * f * (1 + detune) * t + k) / (k ** 1.35)
    env = np.minimum(1, t / 0.35) * np.clip((dur - t) / 0.5, 0, 1)
    return y * env / len(freqs)


def bell(f: float, dur: float = 1.3, bright: float = 1.0) -> np.ndarray:
    t = _t(dur)
    y = np.zeros_like(t)
    for ratio, amp, dec in ((1, 1, 2.6), (2.0, 0.42 * bright, 4.5), (3.01, 0.2 * bright, 7), (4.17, 0.1 * bright, 11)):
        y += amp * np.sin(2 * np.pi * f * ratio * t) * np.exp(-t * dec)
    return y * np.minimum(1, t / 0.002)


# --- Bruitages ----------------------------------------------------------------------------------------------

def impact() -> np.ndarray:
    t = _t(1.6)
    boom = _sine_sweep(110, 38, 1.6, 9) * np.exp(-t * 2.6)
    crash = _hp(_noise(len(t)), 0.85) * np.exp(-t * 3.2) * 0.35
    return np.tanh(1.3 * (boom + crash))


def riser(dur: float) -> np.ndarray:
    t = _t(dur)
    x = t / dur
    noise = _svf(_noise(len(t)), 300 + 6500 * x ** 2, 1.6) * x ** 2.2
    tone = np.sin(2 * np.pi * np.cumsum(180 + 900 * x ** 2) / SR) * 0.12 * x ** 3
    return (noise * 0.8 + tone) * np.clip((dur - t) / 0.03, 0, 1)


def whoosh(dur: float = 0.55) -> np.ndarray:
    t = _t(dur)
    x = t / dur
    fc = 500 + 4200 * np.sin(np.pi * x) ** 2
    env = np.sin(np.pi * x) ** 2.4
    return _svf(_noise(len(t)), fc, 1.2) * env


def swish() -> np.ndarray:
    t = _t(0.22)
    x = t / 0.22
    return _svf(_noise(len(t)), 2500 + 3000 * x, 1.6) * np.sin(np.pi * x) ** 2 * 0.6


def win(k: int) -> np.ndarray:
    f = PENTA[min(k, len(PENTA) - 1)]
    t = _t(0.03)
    click = _hp(_noise(len(t)), 0.7) * np.exp(-t * 300) * 0.3
    y = bell(f, 1.4)
    h = 0.5 * bell(f * 1.5, 1.0, 0.6)  # plus courte : ajoutée au début (longueurs différentes)
    y[:len(h)] += h
    y[:len(click)] += click
    return y


def loss() -> np.ndarray:
    t = _t(0.34)
    body = _sine_sweep(230, 105, 0.34, 14) * np.exp(-t * 11)
    dull = _lp1(_noise(len(t)), 700) * np.exp(-t * 26) * 0.7
    return np.tanh(1.5 * (body + dull)) * 0.9


def tick(k: int, lost: bool) -> np.ndarray:
    t = _t(0.09)
    f = 330 if lost else PENTA[k % 5] * (2 if k >= 10 else 1) * 0.75
    return np.sin(2 * np.pi * f * t) * np.exp(-t * (60 if lost else 45)) * (0.8 if lost else 1)


def swell() -> np.ndarray:
    t = _t(1.1)
    x = t / 1.1
    return _svf(_noise(len(t)), 400 + 2500 * x, 2) * np.sin(np.pi * x) ** 2 * 0.5


def flip() -> np.ndarray:
    t = _t(0.14)
    paper = _svf(_noise(len(t)), 3800, 1.4) * np.exp(-t * 35)
    thump = np.sin(2 * np.pi * 95 * t) * np.exp(-t * 28) * 0.8
    return paper * 0.6 + thump


def lock() -> np.ndarray:
    out = np.zeros(int(0.12 * SR))
    for off, f in ((0.0, 2400), (0.048, 3100)):
        t = _t(0.03)
        y = _hp(_noise(len(t)), 0.5) * np.exp(-t * 600) * 0.7 + np.sin(2 * np.pi * f * t) * np.exp(-t * 220) * 0.5
        i = int(off * SR)
        out[i:i + len(y)] += y
    return out


def shimmer() -> np.ndarray:
    out = np.zeros(int(1.2 * SR))
    for j, f in enumerate((2093.0, 2637.0, 3136.0, 3520.0, 4186.0)):
        y = bell(f, 0.8, 0.3) * 0.18
        i = int(j * 0.06 * SR)
        out[i:i + len(y)] += y[:len(out) - i]
    return out


def logo() -> np.ndarray:
    out = np.zeros(int(2.6 * SR))
    for j, f in enumerate((523.25, 659.25, 783.99, 1046.50)):
        y = bell(f, 2.0, 0.8) * 0.55
        i = int(j * 0.09 * SR)
        out[i:i + len(y)] += y
    return out


def pop() -> np.ndarray:
    t = _t(0.12)
    return np.sin(2 * np.pi * np.cumsum(300 + 1400 * (t / 0.12)) / SR) * np.exp(-t * 32)


# --- Mixage ---------------------------------------------------------------------------------------------------

def _add(buf: np.ndarray, y: np.ndarray, at: float, gain: float, pan: float = 0.0) -> None:
    i = int(round(at * SR))
    if i >= buf.shape[1] or i + len(y) <= 0:
        return
    if i < 0:
        y, i = y[-i:], 0
    y = y[:buf.shape[1] - i]
    buf[0, i:i + len(y)] += y * gain * np.sqrt(0.5 * (1 - pan))
    buf[1, i:i + len(y)] += y * gain * np.sqrt(0.5 * (1 + pan))


def music(dur: float, start: float, stop: float) -> np.ndarray:
    """Le groove : grosse caisse sur chaque temps, claps sur 2 et 4, charleston à contretemps, basse, nappe."""
    n = int(dur * SR)
    drums = np.zeros((2, n))
    tonal = np.zeros((2, n))
    k, h_c, h_o, cl = kick(), hat(), hat(True), clap()
    side = np.ones(n)
    t = start
    beat = 0
    while t < stop - 1e-6:
        _add(drums, k, t, 0.95)
        i = int(t * SR)
        tt = np.arange(min(n - i, int(0.3 * SR))) / SR
        side[i:i + len(tt)] = np.minimum(side[i:i + len(tt)], 1 - 0.7 * np.exp(-tt / 0.11))
        if beat % 4 in (1, 3):
            _add(drums, cl, t, 0.42, 0.05)
        _add(drums, h_o, t + BEAT / 2, 0.16, 0.3)
        for s in (0.25, 0.75):
            _add(drums, h_c, t + BEAT * s, 0.06, -0.3)
        root, notes = CHORDS[(beat // 4) % 4]
        _add(tonal, bass(root * 2), t + BEAT / 2, 0.36)
        if beat % 4 == 0:
            bar = min(4 * BEAT, stop - t) + 0.4
            _add(tonal, pad(notes, bar, -0.0025), t, 0.16, -0.6)
            _add(tonal, pad(notes, bar, 0.0025), t, 0.16, 0.6)
        t += BEAT
        beat += 1
    tonal *= side
    return drums + tonal


def duck(spans: list[tuple[float, float]], n: int, low: float = 0.35, att: float = 0.08, rel: float = 0.35) -> np.ndarray:
    """Gain de la musique : 1 hors de la voix, « low » pendant qu'elle parle, avec une descente (att) et une remontée
    (rel) douces ; les petits silences entre deux phrases ne font pas remonter la musique."""
    g = np.ones(n)
    merged: list[list[float]] = []
    for a, b in sorted(spans):
        if merged and a - merged[-1][1] < 0.6:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    for a, b in merged:
        i0, i1 = int((a - att) * SR), int(b * SR)
        i0c, i1c = max(0, i0), min(n, i1)
        g[i0c:i1c] = np.minimum(g[i0c:i1c], low)
        k = np.arange(int(att * SR))
        j = i0 + k
        ok = (j >= 0) & (j < n)
        g[j[ok]] = np.minimum(g[j[ok]], 1 - (1 - low) * (k[ok] / len(k)))
        k = np.arange(int(rel * SR))
        j = i1 + k
        ok = (j >= 0) & (j < n)
        g[j[ok]] = np.minimum(g[j[ok]], low + (1 - low) * (k[ok] / len(k)))
    return g


def render(events: list[tuple], dur: float, out: Path, groove: tuple[float, float],
           voice: tuple | None = None) -> Path:
    """voice : (piste mono à SR, [(début, fin)] des phrases) ; la musique et les bruitages baissent sous la voix."""
    n = int(dur * SR)
    fx = np.zeros((2, n))
    mus = np.zeros((2, n))
    # Accroche : nappe qui monte, puis la musique part au premier coup (« drop »)
    _add(mus, pad(CHORDS[0][1], groove[0] + 0.3, -0.003), 0, 0.12, -0.5)
    _add(mus, pad(CHORDS[0][1], groove[0] + 0.3, 0.003), 0, 0.12, 0.5)
    mus += music(dur, *groove) * 0.55
    # Fin : accord de do majeur qui résonne
    for f, p in ((261.63, -0.4), (329.63, 0.4), (392.0, 0.0), (523.25, 0.2)):
        _add(mus, pad((f,), dur - groove[1] + 0.2), groove[1], 0.10, p)
    wins = 0
    for name, at, *opt in events:
        if name == "impact":
            _add(fx, impact(), at, 0.75)
        elif name == "riser":
            _add(fx, riser(opt[0]), at, 0.30)
        elif name == "drop":
            _add(fx, impact(), at, 0.45)
        elif name == "whoosh":
            y = whoosh()
            _add(fx, y, at - 0.3, 0.30, -0.2)
        elif name == "swish":
            _add(fx, swish(), at, 0.16, 0.2)
        elif name == "win":
            _add(fx, win(wins), at, 0.30, 0.1)
            wins += 1
        elif name == "loss":
            _add(fx, loss(), at, 0.55)
        elif name == "tick":
            _add(fx, tick(opt[0], opt[1]), at, 0.20 if not opt[1] else 0.26)
        elif name == "swell":
            _add(fx, swell(), at, 0.25)
        elif name == "flip":
            _add(fx, flip(), at, 0.32)
        elif name == "lock":
            _add(fx, lock(), at, 0.30, 0.15)
        elif name == "shimmer":
            _add(fx, shimmer(), at, 0.5, 0.25)
        elif name == "logo":
            _add(fx, logo(), at, 0.42)
        elif name == "pop":
            _add(fx, pop(), at, 0.30)
    if voice is not None:
        vt, spans = voice
        g = duck(spans, n)
        mus *= g
        fx *= 0.55 + 0.45 * g
        v = np.zeros(n)
        v[:min(n, len(vt))] = vt[:n]
        peak = np.max(np.abs(v)) or 1.0
        v *= 0.9 / peak
        # voix un peu plus présente : légère compression douce
        v = np.tanh(v * 1.6) / np.tanh(1.6)
        mix = mus * 0.62 + fx * 0.8 + np.vstack([v, v]) * 1.0
    else:
        mix = mus + fx
    # Fondu de fin, niveau (~ -14 LUFS une fois limité), limiteur doux, crête à -1 dBFS
    fade = int(0.6 * SR)
    mix[:, -fade:] *= np.linspace(1, 0, fade) ** 2
    rms = np.sqrt(np.mean(mix ** 2)) or 1.0
    mix *= 10 ** (-15 / 20) / rms
    mix = np.tanh(mix * 1.15) / 1.15
    peak = np.max(np.abs(mix)) or 1.0
    mix *= min(1.0, 10 ** (-1 / 20) / peak)
    pcm = (np.clip(mix, -1, 1) * 32767).astype("<i2").T.copy()
    with wave.open(str(out), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return out
