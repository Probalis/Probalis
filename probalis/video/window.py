"""Calendrier de la vidéo du jour (décisions du porteur du projet, 25/12/2026).

- Vendredi 25/12/2026 : pas de pronostics. La vidéo du jour est la présentation complète de l'appli (make.py,
  « presentation ») ; elle remplace celle déjà faite ce matin-là.
- Du samedi 26/12/2026 au vendredi 8/1/2027 inclus : les pronostics du jour sont dits et montrés en clair, avec leur
  chance et leurs raisons, « histoire d'avoir la visibilité ». Le 26/12, premier jour, seulement les choix du jour ;
  à partir du 27/12 : « Hier, nous avons fait ceci » (résultat des choix de la vidéo de la veille), puis « Aujourd'hui,
  voici ».
- Le 9/1/2027, la vidéo revient d'elle-même à la règle d'avant (« preuve + mystère » : choix caché, « gratuit avec un
  compte »), sauf nouvelle décision. L'appli, elle, garde toujours « pas de pari offert sans compte ».

Fêtes (demande du porteur du projet, 25/12/2026) : à chaque grande date fêtée dans le monde, la vidéo du jour s'ouvre
sur les vœux du jour (une scène, dite par la voix) avec un décor de fête (« noel » : guirlande, neige, bonnet de Père
Noël sur le logo ; « nouvel_an » : confettis dorés ; « fete » : confettis). Dates fixes dans FETES (chaque année),
dates qui bougent (Pâques, Aïd el-Fitr, Tabaski) dans FETES_DATES, à compléter chaque année : les deux Aïd suivent la
lune, leur date peut glisser d'un jour (à confirmer quelques jours avant).

Pour changer une date : UNLOCK, SPECIAL, FETES ou FETES_DATES ci-dessous (et tests/test_video.py qui les vérifie).
Ce fichier ne dépend de rien d'autre : la construction du site le lit aussi (build._video_data).
"""
from __future__ import annotations

from datetime import date

UNLOCK = (date(2026, 12, 26), date(2027, 1, 8))   # premier et dernier jour inclus des pronostics en clair
SPECIAL = {date(2026, 12, 25): "presentation"}     # jours où la vidéo du jour est une autre vidéo


def _d(day: str | date) -> date:
    return date.fromisoformat(day) if isinstance(day, str) else day


def unlocked(day: str | date) -> bool:
    """Vrai si les pronostics de ce jour (« AAAA-MM-JJ ») passent en clair dans la vidéo."""
    return UNLOCK[0] <= _d(day) <= UNLOCK[1]


def kind(day: str | date) -> str:
    """Sorte de vidéo du jour : « presentation », « pronostics » (en clair) ou « mystere » (choix cachés)."""
    d = _d(day)
    return SPECIAL.get(d) or ("pronostics" if unlocked(d) else "mystere")


# Fêtes à date fixe (mois, jour) -> (nom, titre écrit en grand, vœux dits par la voix, décor). {an} : l'année.
FETES = {
    (1, 1): ("Nouvel An", "Bonne année {an} !", "Bonne année {an} à toutes et à tous !", "nouvel_an"),
    (2, 14): ("Saint-Valentin", "Joyeuse Saint-Valentin !", "Joyeuse Saint-Valentin !", "fete"),
    (3, 8): ("Journée internationale des droits des femmes", "Bonne fête, mesdames !",
             "Bonne fête à toutes les femmes, en ce 8 mars !", "fete"),
    (5, 1): ("Fête du Travail", "Bonne fête du Travail !", "Bonne fête du Travail à toutes et à tous !", "fete"),
    (12, 24): ("Réveillon de Noël", "Joyeux réveillon !", "Joyeux réveillon de Noël !", "noel"),
    (12, 25): ("Noël", "Joyeux Noël !", "Joyeux Noël à toutes et à tous !", "noel"),
    (12, 31): ("Saint-Sylvestre", "Bon réveillon !", "Bon réveillon de la Saint-Sylvestre !", "nouvel_an"),
}
# Fêtes qui changent de date chaque année (à compléter) : jour -> (nom, titre, vœux, décor)
FETES_DATES = {
    date(2027, 3, 10): ("Aïd el-Fitr", "Aïd Moubarak !", "Bonne fête de l'Aïd el-Fitr à toutes et à tous !", "fete"),     # environ (lune)
    date(2027, 3, 28): ("Pâques", "Joyeuses Pâques !", "Joyeuses Pâques à toutes et à tous !", "fete"),
    date(2027, 5, 17): ("Tabaski", "Bonne fête de Tabaski !", "Bonne fête de la Tabaski à toutes et à tous !", "fete"),          # environ (lune)
}


def fete(day: str | date) -> dict | None:
    """La fête de ce jour : {"nom", "titre", "voeux", "deco"}, ou None."""
    d = _d(day)
    x = FETES_DATES.get(d) or FETES.get((d.month, d.day))
    if not x:
        return None
    return {"nom": x[0], "titre": x[1].format(an=d.year), "voeux": x[2].format(an=d.year), "deco": x[3]}
