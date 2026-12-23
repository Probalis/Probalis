# DESIGN.md · Probalis

Choisi par le porteur du projet le 23/12/2026 : fusion des pistes C et B, version 3, « sobre, nette et fun ».
Maquettes et historique du choix : `docs/design-pistes/` (fichier de référence `piste-cb3.html`).

## Idée

Une appli de sport claire comme un tableau d'affichage : beaucoup d'air, peu de cadres, des chiffres qui claquent,
et trois petits moments amusants. En haut de l'accueil, seulement ce qui change chaque jour (jamais de grand
slogan ni de total figé « depuis le… »). La preuve (le bilan réel) reste notre différence.

## Couleurs

Le logo ne change jamais (« P » blanc ou gris foncé, jauge verte à 70 %, carré bleu nuit pour l'icône).

| Rôle | Clair « Blanc net » | Sombre « Anthracite » |
|---|---|---|
| Fond de page | #FFFFFF | #0F1113 |
| Blocs (cartes, listes, champs) | #F4F6F8 | #181B1F |
| Traits | #E7EAEE | #262A30 |
| Texte | #0B1F3A (encre bleu nuit) | #F3F4F6 |
| Texte secondaire | #5E6E84 | #9AA3AE |
| Petites légendes (pied de page, « Publicité », « Cote juste ») | #627084 (4,6:1 même sur #F4F6F8) | #9AA3AE |
| Bloc fort (ticket du jour, en-tête de match, barre du bas) | #0B1F3A | #1C1F24 |
| Choix actif (interrupteur, pastille) | #0B1F3A, texte blanc | #F3F4F6, texte #0F1113 |
| Vert du logo | #22C55E (texte vert : #15803D en clair, #4ADE80 en sombre) | |

- Le **vert** est réservé à la chance, au direct, au choix du jour et aux paris gagnés.
- Le **rouge** est réservé aux erreurs et aux paris perdus (rond rouge vide dans la forme).
- Pas de fond vert d'eau ni de vert menthe lumineux (couleurs des concurrents).

## Polices (hébergées dans `probalis/site/static/fonts/`)

- **Plus Jakarta Sans** : texte et titres (gras, en lettres normales, jamais tout en majuscules sauf petites étiquettes).
- **Anton** : gros chiffres seulement (forme « 18 », pourcentages des tickets et des paris, scores).
- **JetBrains Mono** : heures, cotes, compte à rebours (chiffres alignés).

## Composants clés

- **Notre forme · 7 jours** (accueil) : les paris « Prudent » des 7 derniers jours réglés ; « 18 gagnés sur 24 » ;
  une phrase honnête qui compare au pourcentage annoncé ; une ligne de points, un par pari (plein vert gagné, rond
  rouge vide perdu), groupés par jour.
- **Prochain match** : petit bloc gris ; « Prochain match · championnat » sur toute la largeur, puis les deux équipes
  l'une sous l'autre (logo + nom, deux lignes pour un nom long) et le compte à rebours en palettes à droite (cases bleu nuit en clair, #2C3138 en
  sombre). Sur tablette, sous « Notre forme » ; côte à côte dès 1 100 px.
- **Interrupteur Foot / Basket** (en haut des pages Matchs, Paris et Historique, même macro `sport_nav` de `_sport.html`) et **jours soulignés de vert** (pas de bulles).
- **Les plus sûrs du jour** : tickets d'embarquement (bloc fort, encoches, trait pointillé, jauge du logo pour la
  chance, cote juste), le premier légèrement penché. Chiffres protégés par le cadenas habituel (`lk`).
  En haut du ticket : « PRUDENT · 19:00 », puis le championnat sur sa propre ligne (jamais coupé en « SUPER L… »).
  Dans le cercle : le nombre en Anton et un « % » plus petit à côté (le « % » d'Anton est presque aussi large que
  deux chiffres) ; l'ensemble est centré à moins d'un pixel près.
- **Liste des matchs** : lignes fines dans un seul bloc par championnat ; heure en JetBrains Mono ; cotes ; « Voir les
  paris ». **Aucun pourcentage dans la liste** (décision du 12/12/2026 : les gens doivent ouvrir le match).
- **Barre du bas** (téléphone) : bloc fort flottant, icônes, point vert sous l'onglet actif.
- **Cartes de paris** (onglet Paris, Historique) : jauge, pari et « ≈ 8 fois sur 10 », cote juste à droite en haut ;
  la raison sur toute la largeur ; puis le match sur toute la largeur (deux lignes au besoin, jamais coupé à
  « Olympiacos – AEK Ath… ») avec « + » à sa droite. L'étiquette « Gagné / Perdu » est posée sur le bord haut.
- **Alerte** (maillon faible d'un coupon) : contour orange complet, jamais une bande sur un seul côté.

## Mouvement

Points de forme qui s'allument un par un, jauges qui se remplissent, palettes du compte à rebours qui tournent. Tout
s'arrête si le téléphone demande moins d'animations (`prefers-reduced-motion`) ou en connexion lente (classe `lite`).

## Règles

- Léger pour la 2G/3G : pas d'image décorative, motifs et icônes en code, polices limitées à l'alphabet latin pour
  Anton et JetBrains Mono.
- Contraste lisible (texte secondaire au moins 4,5:1 sur son fond).
- Rien ne déborde de 320 px (petit téléphone) à 1 920 px : la page ne glisse jamais de côté ; seules les rangées
  prévues pour ça (jours, filtres, tickets) défilent, bord à bord. Zones à toucher d'au moins 24 px (liens courts
  agrandis par une marge invisible).
- Tout en français (et anglais), tutoiement, jamais « Valeur », jamais 100 %, jamais de promesse de gain.
