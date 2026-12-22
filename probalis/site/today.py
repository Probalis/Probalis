"""Notification du matin « Les analyses du jour sont prêtes » (22/12/2026).

Avant, la tâche GitHub « E-mails du jour » envoyait chaque matin des e-mails (grand choc de demain, rappel de fin de
Premium) puis demandait cette notification. Le porteur du projet ne veut plus d'e-mails quotidiens : tout ce qui part
chaque jour passe par les notifications, et la tâche GitHub est retirée.

Chaque construction du site écrit donc /data/today.json (public : aucun chiffre Premium, seulement le nombre de matchs
du jour et l'affiche). Chaque matin vers 10 h 05 (heure du Cameroun), la fonction Supabase « alerts », qui tourne au
moins tous les quarts d'heure, le lit et envoie la notification aux téléphones abonnés (supabase/functions/_shared/
notify.ts, morning), avec le rappel de fin de Premium et le ménage des cadeaux. Si le fichier n'est pas celui du jour
(construction en panne), ou s'il n'y a aucun match ce jour-là, la notification du jour ne part pas : on n'annonce
pas des analyses qui n'existent pas.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

LANGS = ("fr", "en")


def _parse(iso: str) -> datetime:
    d = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def message(data: dict | None, now: datetime) -> dict:
    """{"day": "AAAA-MM-JJ" (jour en heure universelle), "fr": {title, body, url}, "en": {…}}. Titre en mots, sans
    emoji ; l'icône (rond vert avec les barres) est ajoutée par la fonction qui envoie."""
    start = now.astimezone(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + timedelta(days=1)
    ms = [m for m in (data or {}).get("matches") or [] if m.get("kickoff") and start <= _parse(m["kickoff"]) < end]
    top = max(ms, key=lambda m: m.get("stature") or 0) if ms else None
    out: dict = {"day": f"{start:%Y-%m-%d}", "n": len(ms)}
    if not ms:
        return out  # aucun match aujourd'hui : pas de textes, donc pas de notification du jour
    n = len(ms)
    name = f"{top['home']['name']} – {top['away']['name']}"
    for lang in LANGS:
        body = (f"{n} match{'s' if n > 1 else ''} analysé{'s' if n > 1 else ''} aujourd'hui · À la une : {name}"
                if lang == "fr" else f"{n} match{'es' if n > 1 else ''} analysed today · Top match: {name}")
        out[lang] = {"title": "Les analyses du jour sont prêtes" if lang == "fr" else "Today's analyses are ready",
                     "body": body, "url": f"/{lang}/"}
    return out
