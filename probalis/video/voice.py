"""Voix de la vidéo du jour (25/12/2026) : synthèse vocale Piper, gratuite, sans clé, sur la machine.

Voix « fr_FR-siwis-medium » (rhasspy/piper-voices sur huggingface.co), licence CC-BY 4.0 : une seule lectrice,
enregistrée en studio (corpus SIWIS), la plus nette des voix françaises de Piper à licence ouverte. Autre voix
possible, aussi en CC-BY : « fr_FR-mls-medium » (125 lecteurs de livres audio) avec PROBALIS_VOICE=fr_FR-mls-medium
et PROBALIS_VOICE_SPEAKER=<numéro>. Jamais tom, upmc, gilles ni tjiho (licences AGPL ou usage non commercial).

Le modèle (≈ 63 Mo) est téléchargé une fois dans data/cache/voix/ ; dans GitHub Actions, ce dossier est gardé par le
cache des données (actions/cache, chemin data/cache).

Voix ElevenLabs (choix du porteur du projet, 25/12/2026) : quand la clé ELEVENLABS_API_KEY est là (secret GitHub
du même nom), chaque phrase est dite par une voix ElevenLabs (par défaut « Hugo – Punchy French Creator », réglable
avec ELEVENLABS_VOICE_ID). Chaque phrase dite est gardée dans data/cache/voix-elevenlabs/phrases/ : une vidéo
refaite ne dépense pas deux fois. Si une seule phrase échoue (clé absente ou refusée, plus de caractères, réseau),
toute la vidéo est dite par Piper : jamais deux voix dans la même vidéo.

Chaque phrase est lue à part : on connaît sa durée exacte, la scène dure le temps de la phrase. Le moment de chaque
mot (pour les sous-titres) est estimé dans la phrase au prorata de ses sons (phonèmes), plus une petite pause après
chaque virgule ou point.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / "data" / "cache" / "voix"
VOICE = os.environ.get("PROBALIS_VOICE") or "fr_FR-siwis-medium"
SPEAKER = os.environ.get("PROBALIS_VOICE_SPEAKER")
SPEED = 0.88            # un peu plus vif que la lecture normale (< 1 : plus rapide), ton des vidéos courtes
CREDIT = "Voix de synthèse Piper « fr_FR-siwis-medium » (CC-BY 4.0)"
ELEVEN_CREDIT = "Voix : ElevenLabs (elevenlabs.io)"
ELEVEN_VOICE = os.environ.get("ELEVENLABS_VOICE_ID") or "3Tp5mYhT9wrfnry9pzvV"   # « Hugo – Punchy French Creator »
ELEVEN_MODEL = os.environ.get("ELEVENLABS_MODEL") or "eleven_multilingual_v2"
ELEVEN_DIR = ROOT / "data" / "cache" / "voix-elevenlabs" / "phrases"

_HOUR = re.compile(r"\b(\d{1,2})[:h](\d{2})\b")
_SCORE = re.compile(r"\b(\d{1,3}) ?[-–] ?(\d{1,3})\b")


def speakable(text: str) -> str:
    """Texte écrit -> texte à lire : heures, scores, signes. La voix ne lit jamais une adresse lettre par lettre."""
    s = text
    s = _HOUR.sub(lambda m: f"{int(m.group(1))} heures" + ("" if m.group(2) == "00" else f" {int(m.group(2))}"), s)
    s = _SCORE.sub(r"\1 à \2", s)
    s = re.sub(r"(?<![\w])[−-](?=\d)", "moins ", s)   # handicaps : « −9,5 » -> « moins 9,5 »
    s = re.sub(r"(?<![\w])\+(?=\d)", "plus ", s)      # « +10,5 » -> « plus 10,5 »
    s = s.replace(" – ", " contre ").replace("≈", "environ").replace("18+", "18 ans et plus")
    s = s.replace("probalis.pages.dev", "probalis point pages point dev").replace("·", ",")
    s = s.replace("«", "").replace("»", "").replace("’", "'").replace("\u00a0", " ")
    return re.sub(r"\s+", " ", s).strip()


def _model() -> Path:
    onnx = DIR / f"{VOICE}.onnx"
    if not onnx.is_file() or not (DIR / f"{VOICE}.onnx.json").is_file():
        DIR.mkdir(parents=True, exist_ok=True)
        from piper_tts.download_voices import download_voice  # noqa: PLC0415
        print(f"  voix {VOICE} : téléchargement (une seule fois)…")
        download_voice(VOICE, DIR)
    return onnx


class Voice:
    def __init__(self):
        from piper_tts import PiperVoice, SynthesisConfig  # noqa: PLC0415
        self.v = PiperVoice.load(str(_model()))
        self.sr = self.v.config.sample_rate
        self.cfg = SynthesisConfig(length_scale=SPEED, speaker_id=int(SPEAKER) if SPEAKER else None,
                                   noise_scale=0.6, noise_w_scale=0.75)

    def _n_sounds(self, word: str) -> float:
        ph = sum(self.v.phonemize(speakable(word)), [])
        n = sum(1 for p in ph if p not in "ˈˌː- ")
        return max(1.0, float(n))

    def say(self, text: str) -> dict:
        """{"audio": float32 mono, "sr", "dur", "words": [(mot écrit, début, fin)]} ; text : texte écrit."""
        spoken = speakable(text)
        chunks = list(self.v.synthesize(spoken, syn_config=self.cfg))
        audio = np.concatenate([c.audio_float_array for c in chunks]) if chunks else np.zeros(1, np.float32)
        return self._timed(text, _trim(audio, self.sr), self.sr)

    def recorded(self, text: str, path: Path) -> dict:
        """Comme say(), mais avec une phrase déjà enregistrée (voix ElevenLabs, fichier MP3) : les mots des sous-titres
        sont calés sur sa durée, comme pour la voix Piper."""
        audio, sr = load_audio(path)
        return self._timed(text, _trim(audio, sr), sr)

    def _timed(self, text: str, audio: np.ndarray, sr: int) -> dict:
        dur = len(audio) / sr
        words = [w for w in text.split(" ") if w]   # « 83\u00a0% » reste un seul mot
        weights = []
        for w in words:
            x = self._n_sounds(w)
            if w[-1:] in ",;:":
                x += 2.5
            elif w[-1:] in ".!?":
                x += 4.0
            weights.append(x)
        tot = sum(weights) or 1.0
        lead, tail = 0.04, 0.08
        span = max(0.1, dur - lead - tail)
        t, out = lead, []
        for w, x in zip(words, weights):
            d = span * x / tot
            out.append((w, round(t, 3), round(t + d, 3)))
            t += d
        return {"audio": audio, "sr": sr, "dur": dur, "words": out}


def load_audio(path: Path, sr: int = 44100) -> tuple[np.ndarray, int]:
    """Fichier audio (MP3…) -> float32 mono à sr, par le ffmpeg d'imageio-ffmpeg."""
    import subprocess  # noqa: PLC0415
    import imageio_ffmpeg  # noqa: PLC0415
    raw = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1",
                          "-ar", str(sr), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy(), sr


def _trim(a: np.ndarray, sr: int, thr: float = 0.01) -> np.ndarray:
    """Enlève le silence du début et de la fin (garde 30 ms)."""
    idx = np.nonzero(np.abs(a) > thr)[0]
    if not len(idx):
        return a
    pad = int(0.03 * sr)
    return a[max(0, idx[0] - pad):min(len(a), idx[-1] + pad)]


def eleven_key() -> str | None:
    return (os.environ.get("ELEVENLABS_API_KEY") or "").strip() or None


def eleven_mp3(text: str, key: str | None = None) -> Path:
    """Une phrase dite par ElevenLabs (MP3), gardée en cache par texte et par voix. Lève une erreur si l'appel échoue."""
    import hashlib  # noqa: PLC0415
    import json  # noqa: PLC0415
    import urllib.request  # noqa: PLC0415
    spoken = speakable(text)
    h = hashlib.sha1(f"{ELEVEN_VOICE}|{ELEVEN_MODEL}|{spoken}".encode()).hexdigest()[:16]
    out = ELEVEN_DIR / f"{h}.mp3"
    if out.is_file() and out.stat().st_size > 1000:
        return out
    key = key or eleven_key()
    if not key:
        raise RuntimeError("pas de clé ElevenLabs")
    body = json.dumps({"text": spoken, "model_id": ELEVEN_MODEL,
                       "voice_settings": {"stability": 0.5, "similarity_boost": 0.75, "style": 0.2,
                                          "use_speaker_boost": True}}).encode()
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{ELEVEN_VOICE}?output_format=mp3_44100_128", data=body,
        headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"}, method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:  # noqa: S310 (adresse fixe d'ElevenLabs)
        data = r.read()
    if len(data) < 1000:
        raise RuntimeError("réponse ElevenLabs vide")
    ELEVEN_DIR.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    return out
