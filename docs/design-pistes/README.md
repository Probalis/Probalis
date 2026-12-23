# Pistes de nouveau design (23/12/2026)

Demande du porteur du projet : l'appli est « un peu trop statique, un peu trop vieille » à côté de HALL30 ; il veut
un design plus attirant pour la campagne, « peut-être même aussi les couleurs ». Rien n'est décidé ni codé dans
l'appli : ce sont trois maquettes du même écran (les matchs du jour), avec de vrais matchs et notre vrai bilan.

Chaque piste garde le logo tel quel, la règle « rouge seulement pour les erreurs et les paris perdus », le texte
lisible, un poids léger (pas d'image lourde, motifs dessinés en code) et le mouvement coupé pour qui l'a demandé
dans son téléphone.

| Piste | Fichier | Idée | Couleurs | Ce qu'elle change |
|---|---|---|---|---|
| A · Le pagne du supporter | `piste-a-pagne.html` | Le monde du supporter africain : bande de wax en tête, lisière jaune qui défile avec le bilan, jauge du logo pour chaque chance | Blanc dominant, bleu nuit, vert du logo, + indigo, safran, corail du wax | Reste clair et net comme demandé au départ, mais avec une vraie identité, unique dans la catégorie |
| B · Le tableau des coups d'envoi | `piste-b-tableau.html` | Les matchs comme un tableau des départs d'aéroport ; le pari du jour comme une carte d'embarquement ; le bilan comme un compteur à palettes | Anthracite, blanc, une seule couleur vive : le vert (direct, chance) | Très lisible, sérieux, « horaires » ; met la preuve en chiffres en haut |
| C · Le standard des applis de sport | `piste-c-classique.html` | Ce que font les meilleures applis (proche de HALL30) : nuit bleu-vert, gros titres condensés, cartes inclinées, bandeau défilant | Bleu-vert nuit, vert menthe lumineux, or | Effet « waouh » immédiat, mais ressemble aux concurrents |

Données utilisées (toutes réelles) : bilan Prudent du 20/11 au 20/12/2026 (104 paris, 81,7 % gagnés pour 79,0 %
annoncés) ; 497 matchs de foot et 102 de basket au calcul du 23/12 ; La Laguna Tenerife – Skyliners Frankfurt
(EuroCup, 85 %, cote juste 1,17) ; California – Northeastern (NCAA, cotes 1,06 / 12,00) ; Washington – Toronto
(2,02 / 1,83) et Oklahoma City – Detroit (1,88 / 1,96) en NBA ; Tofas Bursa – Napoli (EuroCup). Heures du Cameroun.
Seul le statut « En direct » de la piste B est mis en scène (heure fixée à 00:40).

Images au format téléphone : `piste-a-pagne.png`, `piste-b-tableau.png`, `piste-c-classique.png`.

## Choix du 23/12/2026 : piste C, avec des couleurs à nous (fusion C + B)

Le porteur du projet préfère la piste C (il aime aussi la B), mais ses couleurs (vert d'eau, menthe lumineuse)
ressemblent à HALL30 et à beaucoup d'applis et sites de pronostics. Proposition : garder la mise en page de C (gros
titres condensés, carte à la une penchée, bandeau qui défile, barre du bas flottante) et changer les couleurs, avec
trois idées de B (le ticket du jour en carte d'embarquement, les chiffres du bilan en palettes, la seule couleur vive
réservée à la chance et au direct).

| Mode | Fichier | Fond | Texte | Couleur vive |
|---|---|---|---|---|
| Sombre · « Nuit et craie » | `piste-cb-nuit-craie.html` | Bleu nuit du logo (#07101D → #10213B), éclairé en haut comme un stade | Craie blanc cassé #F4F1EA ; le ticket du jour est une carte craie | Vert du logo #22C55E, seulement pour la chance, le direct et le trait sous le titre |
| Clair · « Papier » | `piste-cb-papier.html` | Papier blanc cassé #F3EFE6 | Encre bleu nuit #0B1F3A ; le ticket du jour est une carte bleu nuit | Même vert (texte vert foncé #15803D pour rester lisible) |

Pourquoi c'est différent : plus de fond vert, plus de lueur menthe ; le vert du logo devient rare, donc il attire
l'œil là où il compte (la chance). Le bleu nuit et la craie sont nos couleurs (logo, mode sombre choisi au départ).
Les deux modes existent déjà dans l'appli (clair et sombre) : ils changeraient ensemble.

Polices : Anton (gros titres), Inter (texte), JetBrains Mono (heures, cotes, chiffres). À héberger dans l'appli
(fichiers légers), comme les polices actuelles.

Images : `piste-cb-nuit-craie.png`, `piste-cb-papier.png`.

## Version 2 de C + B (23/12/2026) : plus vivante, sans grand slogan ni bilan figé

Demande : « plus beau, plus fun », toujours en mélangeant C et B ; le grand titre « Les chances, pas les
promesses » prend trop de place pour rien ; le bandeau « depuis le 20 novembre… 79 % » ne bougera pas pendant un
mois, donc il n'a pas sa place. Fichier `piste-cb2.html` (ajouter `?clair` à l'adresse pour le mode clair), images
`piste-cb2-sombre.png` et `piste-cb2-clair.png`.

De haut en bas :
1. **La forme de Probalis** (remplace le grand titre) : les paris « Prudent » des 7 derniers jours réglés, un point
   par pari (vert gagné, rond rouge perdu), comme la forme d'une équipe au foot ; le total (18/24, 75 % réels pour
   79 % annoncés) et le dernier jour réglé (dim. 20 déc. : 10 paris gagnés sur 15, tous niveaux). Change chaque jour,
   y compris les mauvais jours.
2. **Prochain coup d'envoi** (remplace le bandeau figé) : logos, équipes et compte à rebours en palettes d'aéroport
   qui tournent chaque seconde.
3. Choix du sport (Foot / Basket, avec dessin du ballon et nombre de matchs) et des jours (hier, aujourd'hui, demain…).
4. **Les plus sûrs du jour** : tickets d'embarquement inclinés à faire glisser, logos des équipes, jauge du logo qui
   se remplit, cote juste.
5. **Le tableau du jour** : heure en chiffres d'aéroport, « direct » et « dans 20 min », logos, et notre pari le plus
   sûr de chaque match à droite.
6. Barre du bas avec icônes.

Données : historique Prudent du 13 au 20/12/2026 (pas de liste le 15) ; matchs, logos et paris du calcul du
23/12/2026. Le compte à rebours et le « direct » sont mis en scène à 00:40.

## Version 3 de C + B (23/12/2026) : sobre, nette et fun

Demande : retoucher tout (couleurs, haut de l'écran, tickets, tableau), « plus sobre, net et fun ». Fichier
`piste-cb3.html` (ajouter `?anthracite` à l'adresse pour le mode sombre), images `piste-cb3-blanc.png` et
`piste-cb3-anthracite.png`.

- **Couleurs neuves** : « Blanc net » en clair (blanc pur #FFFFFF, gris très clair #F4F6F8 pour les blocs, encre bleu
  nuit #0B1F3A, vert du logo) ; « Anthracite » en sombre, l'ambiance de la piste B (gris presque noir neutre #0F1113,
  blocs #181B1F, blanc #F3F4F6, vert du logo). Plus de fond bleuté ni de craie.
- **Plus sobre** : presque plus de cadres ; une seule boîte grise pour le prochain match, une seule pour la liste ;
  titres en lettres normales ; les gros chiffres condensés de C seulement pour les nombres (18, 85 %, 74 %).
- **Le haut** : « Notre forme · 7 jours » tient en 3 lignes : « 18 gagnés sur 24 », « 75 % réussis, un peu sous nos
  79 % annoncés » (phrase honnête qui change chaque jour), puis une seule ligne de 24 points, un par pari, groupés par
  jour.
- **Prochain match** : une petite boîte avec logos et compte à rebours en palettes.
- **Sport et jours** : un seul interrupteur Foot / Basket ; les jours soulignés de vert, sans bulles.
- **Tickets** : plus simples (compétition et heure, deux équipes, le pari, la jauge, la cote juste) ; le premier
  reste penché.
- **Tableau** : une seule liste à lignes fines, l'heure et la compétition à gauche, notre pari à droite.
- **Fun** : les points de forme s'allument un par un, la jauge se remplit, les palettes tournent, le ballon de basket
  en couleur.

Après l'accord : écrire `DESIGN.md` (couleurs, polices, règles), refaire `probalis/site/static/style.css` et les
modèles de pages, la vitrine dans le même envoi, puis le générateur de vidéos du jour dans le même style.
