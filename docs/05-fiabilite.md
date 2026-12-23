# 05 · Fiabilité : ce que dit le test sur la saison 2025/26

Test refait le 19 novembre 2026 avec `python -m probalis backtest --season 2526`.

## Méthode

On rejoue la saison passée semaine par semaine, sur 10 championnats (3 276 matchs). Chaque semaine, le modèle n'apprend que sur les matchs d'avant, puis prédit ceux de la semaine. On compare ensuite aux vrais résultats et aux **cotes de clôture**, c'est-à-dire les cotes juste avant le coup d'envoi. Ce sont les plus difficiles à battre.

La mesure principale est la *log-loss* : plus elle est basse, plus les probabilités sont justes.

## Résultats

| Mesure | Notre modèle seul | Cotes du marché |
|---|---|---|
| Résultat 1X2 (log-loss) | 1,0062 | **0,9874** |
| Plus/moins 2,5 buts (log-loss) | 0,6884 | **0,6743** |
| Plus/moins 2,5 déduit des cotes 1X2 | 0,6845 | 0,6743 |

| Stratégie de paris (1 unité par pari, cote de clôture) | Paris | Rendement |
|---|---|---|
| « Value bets » du modèle (mélange 50/50, seuil +5 %) | 1 933 | **−11,9 %** |
| Meilleure cote au-dessus de la cote juste du consensus (+2 %) | 1 072 | **−12,1 %** |

Ce qui ne change rien de notable : le mélange modèle + marché (25 %, 50 %, 75 %), et les réglages d'oubli et de prudence du modèle (grille dans `data/backtest/resultats-2526.json`).

## Ce qu'on en conclut

1. **Le marché est plus précis que notre modèle seul.** C'est normal : les cotes de clôture intègrent les compositions, les blessures et l'argent des parieurs professionnels.
2. **Afficher « Valeur » sur la base de notre modèle tromperait l'utilisateur.** Ces paris auraient perdu environ 12 % sur la saison. On ne les affiche donc plus.
3. **Quand des cotes existent, l'appli se cale dessus.** On calcule les buts attendus qui reproduisent les cotes 1X2 et plus/moins 2,5 (sans la marge), puis on en déduit tous les autres marchés : handicaps, scores exacts, mi-temps, combinés. Ces marchés dérivés sont plus justes que ceux du modèle seul.
4. **Sans cotes, le modèle seul sert de base**, avec l'étiquette « Modèle statistique seul ». Les coupes d'Europe, la Ligue des champions féminine, la Frauen-Bundesliga et la Ligue saoudienne prennent les cotes de The Odds API quand la clé gratuite est posée (depuis le 22/11/2026).

## Ce qui pourrait battre le marché plus tard (à tester, rien de promis)

- Les cotes **tôt dans la semaine**, avant que le marché ne se corrige, plutôt que la clôture.
- Les **petits marchés** des bookmakers grand public (1xBet, betPawa) : buteurs, corners, cartons. Ils sont souvent moins bien réglés que le 1X2.
- Une meilleure façon d'enlever la marge (méthodes « puissance » ou « Shin »), parce que la méthode proportionnelle surestime les outsiders.
- Les compositions d'équipe et les blessures, une heure avant le match.

Chacune de ces pistes devra passer le même test avant d'être affichée dans l'appli.

## Coupes d'Europe (test du 19/11/2026)

Pas de cotes gratuites pour ces matchs : on compare le modèle à un repère simple, qui donne à chaque match
les fréquences moyennes de victoire à domicile, de nul et de victoire à l'extérieur. Le modèle est
réentraîné toutes les deux semaines, uniquement sur les matchs d'avant (`python -m probalis.football.backtest_linked`).

| Période | Matchs | Log-loss modèle | Log-loss repère | Bon pronostic (modèle / repère) | Favoris à 60 % ou plus : chances annoncées / gagnés |
|---|---|---|---|---|---|
| Saison 2025/26 (qualifications comprises) | 652 | 0,965 | 1,032 | 55,4 % / 49,1 % | 72,0 % / 70,4 % (230 matchs) |
| Saison 2026/27 jusqu'au 18/11 | 389 | 0,934 | 1,029 | 59,1 % / 49,4 % | 72,5 % / 72,3 % (112 matchs) |

- Le modèle fait nettement mieux que le repère, et **ses pourcentages sont fiables** : quand il annonce
  environ 72 % pour un favori, celui-ci gagne environ 71-72 % du temps.
- Il n'est pas comparé aux bookmakers (pas de cotes gratuites) : on ne prétend donc pas les battre.

## Football féminin (test du 19/11/2026)

Même méthode (repère = fréquences moyennes), sur la saison 2026/27 jusqu'au 18/11, modèle entraîné sur les
matchs d'avant (`python -m probalis.football.backtest_linked --women`).

| Compétition | Matchs | Log-loss modèle | Log-loss repère | Bon pronostic (modèle / repère) | Favoris à 60 % ou plus : annoncés / gagnés |
|---|---|---|---|---|---|
| Championnats (WSL, Frauen-Bundesliga, Première Ligue, Liga F, Serie A) | 310 | 0,862 | 1,061 | 61,9 % / 44,8 % | 75,4 % / 82,6 % (115 matchs) |
| Ligue des champions féminine | 54 | 0,875 | 1,113 | 61,1 % / 42,6 % | 77,9 % / 69,4 % (36 matchs) |

- En championnat, le modèle est plutôt **prudent** : ses gros favoris gagnent un peu plus souvent qu'annoncé.
  Un réglage plus « audacieux » a été essayé : légèrement meilleur en championnat, moins bon en Ligue des
  champions, donc on garde le réglage prudent.
- Peu de matchs testés (une demi-saison) : ces chiffres seront refaits en fin de saison.

## « Les premiers matchs donnent la tendance du jour » ? (test du 19/11/2026)

Idée testée : si les premiers matchs d'une journée donnent beaucoup de buts, ou si les favoris y perdent,
les matchs suivants du même championnat iraient-ils dans le même sens ?

Méthode (`python -m probalis.football.tendance`) : 10 championnats, 4 saisons (2022/23 à 2025/26), 14 320 matchs.
Pour chaque match, la « surprise » = le résultat réel moins ce que prévoyaient les cotes. On compare la surprise
des premiers matchs du jour à celle des 7 269 matchs qui commencent au moins 2 heures plus tard, donc quand les
premiers résultats sont connus.

| Ce qu'on compare | Corrélation | Intervalle à 95 % |
|---|---|---|
| Buts en plus ou en moins que prévu | −0,005 | −0,028 à +0,018 |
| Plus de 2,5 buts plus ou moins souvent que prévu | −0,022 | −0,043 à 0,000 |
| Favori qui gagne plus ou moins souvent que prévu | −0,006 | −0,031 à +0,018 |

- Quand les premiers matchs ont donné au moins 1 but de plus que prévu, les matchs suivants en ont donné
  **−0,01 but** de plus que prévu (1 774 matchs) : rien.
- Quand les favoris ont été battus dans les premiers matchs, les favoris suivants ont gagné **un peu plus**
  souvent que prévu (+1,6 point, 2 436 matchs), pas moins.

**Conclusion : il n'y a pas de tendance du jour.** Un résultat ne change pas les chances d'un autre match entre
d'autres équipes. Ce que l'appli fait des résultats du jour : ils mettent à jour la force des **deux équipes qui
viennent de jouer**, pour leurs matchs suivants. Les analyses sont recalculées plusieurs fois par jour (6 fois en
semaine, toutes les heures le week-end) pour intégrer
ces résultats, les changements d'horaire, les reports et les nouvelles cotes dès qu'elles sont publiées.

## Nouveau moteur « fait maison » (test du 21/11/2026)

Commande : `python -m probalis.football.tune --train 2425 --test 2526 --write` (15 championnats avec fichiers
football-data, y compris les 5 nouvelles divisions). Les réglages sont appris sur 2024/25 (5 522 matchs), puis
mesurés sur 2025/26 (5 484 matchs), une saison que le moteur n'a jamais vue, semaine par semaine (le moteur ne
connaît que les matchs déjà joués). Réglages enregistrés dans `probalis/football/engine_params.json`.

Indices combinés : force des équipes sur 3 saisons (buts), buts « mérités » tirés des tirs et tirs cadrés (part 0,185),
forme récente à mémoire courte (part 0,457, mesurée sur les buts mérités), écart entre équipes un peu accentué
(t = 1,313), total de buts presque inchangé (s = 0,992). Avec des cotes : marge retirée par la méthode « puissance »,
puis cotes seules (part apprise : 1,0, le modèle ne fait pas mieux que le marché juste avant le match).

Règle d'adoption : le nouveau moteur ne remplace l'ancien que si son log-loss est au moins aussi bon sur le 1X2 et sur
plus/moins de 2,5 buts, avec et sans cotes (borne haute à 95 % de l'écart, bootstrap par journée, ≤ +0,0005).

| Chemin | Marché | Ancien | Nouveau | Brier ancien → nouveau | Décision |
|---|---|---|---|---|---|
| Modèle seul | 1X2 | 1,01977 | 1,01339 | 0,6111 → 0,6071 | adopté |
| Modèle seul | Plus/moins 2,5 | 0,69088 | 0,68369 | 0,2487 → 0,2454 | adopté |
| Avec cotes | 1X2 | 1,00251 | 1,00144 | 0,5995 → 0,5990 | adopté |
| Avec cotes | Plus/moins 2,5 | 0,67898 | 0,67892 | 0,2431 → 0,2431 | adopté (égalité) |

Corners et cartons (loi binomiale négative, écart propre aux équipes réduit vers la moyenne du championnat :
0,748 pour les corners, 0,65 pour les cartons). Comparés à « la moyenne du championnat pour tout le monde » :

| Marché | Matchs | Lignes : moteur (moyenne) | Décision |
|---|---|---|---|
| Corners | 4 988 | 8,5 : 0,6600 (0,6627) · 9,5 : 0,6905 (0,6921) · 10,5 : 0,6651 (0,6676) | adopté |
| Cartons | 5 484 | 3,5 : 0,6607 (0,6677) · 4,5 : 0,6511 (0,6595) | adopté |

Le gain sur les corners est petit : les corners sont difficiles à prévoir. On le dit dans la fiche (pourcentages modestes).

### Verdicts OUI / NON : annoncé contre réussi (2025/26)

| Verdict | Nombre | Réussis | Annoncés |
|---|---|---|---|
| « Le plus sûr » du match | 5 484 | 82,5 % | 82,3 % |
| Double chance | 5 484 | 77,8 % | 77,9 % |
| Plus de 1,5 but | 5 484 | 75,8 % | 75,6 % |
| Chaque équipe marque | 10 968 | 74,0 % | 72,6 % |
| Plus de 3,5 buts | 5 484 | 71,1 % | 70,4 % |
| Cartons | 5 484 | 67,5 % | 68,8 % |
| Corners | 4 988 | 65,7 % | 66,6 % |
| Victoire du favori | 5 484 | 58,5 % | 59,2 % |
| Plus de 2,5 buts | 5 484 | 56,1 % | 56,9 % |
| Les deux équipes marquent | 5 484 | 55,0 % | 55,2 % |

Les pourcentages annoncés tiennent : l'écart reste sous 1,5 point partout. Le tableau de fiabilité complet (par famille
et par tranche de 5 points) est dans `engine_params.json` (clé `reliability`) ; la fiche d'un match l'utilise pour la
phrase de preuve du verdict « le plus sûr ».

Ce qui n'est pas vérifiable gratuitement : corners et cartons des coupes d'Europe (estimés à partir du championnat de
chaque club ; aucune source gratuite ne publie leurs chiffres). Ligue saoudienne et football féminin : ni corners ni
cartons (pas de données). Ces verdicts n'entrent pas dans les taux de l'historique.

### Simulation des paris du jour avec le nouveau moteur (2025/26, 15 championnats)

`python -m probalis.football.simulation --season 2526` (calée sur les cotes, comme le site). Résultat repris par le site
(`probalis/site/simulation.json`) :

| Liste | Paris | Réussite | Annoncé | Gain ou perte à la cote estimée du bookmaker |
|---|---|---|---|---|
| Prudent | 1 043 | 77,6 % | 78,6 % | −6,0 % |
| Équilibré | 1 045 | 65,6 % | 66,3 % | −5,6 % |
| Audacieux | 1 049 | 49,9 % | 48,9 % | −2,9 % |
| Coupon cote ≈ 2 | 216 | 49,5 % | 43,6 % | +3,0 % |
| Coupon cote ≈ 3 | 216 | 32,9 % | 29,1 % | +2,4 % |
| Coupon cote ≈ 5 | 213 | 18,3 % | 16,7 % | −4,7 % |

Les chances annoncées tiennent (écart d'environ 1 point sur les listes). Le petit gain des coupons à cote 2 et 3 vient
d'un petit nombre de coupons (216) : ce n'est pas un avantage durable, on ne le présente jamais comme tel.

## « Quand les grandes équipes peinent en journée, elles peinent aussi le soir » ? (test du 21/11/2026)

Idée reprise de façon plus précise que le test du 19/11 : toute la journée, **tous championnats confondus**, et
seulement les matchs avec un **vrai favori** (au moins 55 % de chances d'après les cotes). La référence est celle des
cotes moyennes relevées **avant** la journée : si une tendance existait, elles ne pouvaient pas encore la connaître.

Méthode (`python -m probalis.football.tendance_grands`) : 17 championnats, 6 saisons (2021/22 à 2026/27 en cours),
10 216 matchs avec un vrai favori, 393 journées avec au moins 3 matchs en journée (coup d'envoi jusqu'à 15 h, heure
anglaise), 2 430 matchs du soir (à partir de 17 h 30, quand les matchs de 15 h sont finis).

| Ce qu'on compare (journée → soir) | Corrélation | Intervalle à 95 % |
|---|---|---|
| Le favori gagne plus ou moins souvent que prévu | −0,001 | −0,041 à +0,038 |
| Buts de l'outsider en plus ou en moins que prévu | +0,009 | −0,026 à +0,046 |
| L'outsider marque plus ou moins souvent que prévu | +0,014 | −0,022 à +0,053 |

- Journées où les favoris ont **peiné** (au moins 15 points sous les cotes en moyenne) : le soir, les favoris ont gagné
  **+1,6 point plus souvent** que prévu (468 matchs, intervalle −1,8 à +5,0), pas moins. Les outsiders n'ont pas marqué
  plus (−0,03 but).
- Journées où les favoris ont bien tenu : +2,7 points le soir (423 matchs). Pas de différence nette entre les deux.

**Conclusion : même ciblée sur les grandes équipes et sur toute la journée, la tendance du jour n'apparaît pas.** Avec
une trentaine de matchs par jour, certaines journées ressemblent par hasard à des « journées de surprises » ; on s'en
souvient, mais le soir n'en dépend pas. Rien n'est ajouté au calcul.

À tester ensuite, parce que ce sont des effets connus et mesurables avec nos données : le **calendrier** (jours de
repos, match de Ligue des champions ou de Ligue Europa juste avant ou juste après, équipes qui font tourner) et
l'**enjeu** (course au titre, maintien, fin de saison sans rien à jouer). Même règle : adopté seulement s'il améliore
les prédictions sur une saison que le moteur n'a pas vue.

## Le calendrier : rotation avant la Ligue des champions, fatigue, repos court (test du 21/11/2026)

Idée du porteur du projet : une équipe qui joue une coupe d'Europe en semaine ne joue pas « à fond » le week-end
d'avant (elle fait tourner), et elle est fatiguée le week-end d'après.

Méthode (`python -m probalis.football.calendrier --check 2627`) : 15 championnats, matchs de championnat des
tableaux « semaine par semaine » du moteur (2024/25 : 5 522, 2025/26 : 5 484, 2026/27 jusqu'au 21/11 : 1 378) et
2 160 matchs européens (Ligue des champions, Ligue Europa, Ligue Conférence) de clubs reliés à ces championnats.
Pour chaque équipe : match européen dans les 4 jours d'après (rotation), dans les 4 jours d'avant (fatigue), repos de
3 jours ou moins. Comparaison avec les cotes d'avant-match (moyenne du marché, marge retirée).

| Indice | 2024/25 : victoires réelles / annoncées | 2025/26 | 2026/27 (en cours) |
|---|---|---|---|
| Match européen juste après (rotation) | 55,4 % / 55,2 % (413) | 52,9 % / 53,4 % (465) | 61,0 % / 57,3 % (123) |
| Match européen juste avant (fatigue) | 46,5 % / 53,2 % (482) | 50,6 % / 51,4 % (532) | 61,8 % / 54,2 % (152) |
| Repos de 3 jours ou moins | 39,1 % / 40,0 % (1 708) | 38,6 % / 39,6 % (1 653) | 42,3 % / 41,6 % (392) |

- **Rotation :** aucune trace. Avant un match européen, les équipes gagnent leur match de championnat aussi souvent
  que prévu par les cotes (et même un peu plus cette saison).
- **Fatigue :** l'écart change de sens d'une saison à l'autre (−6,7 points, puis −0,8, puis +7,6) : c'est du hasard,
  pas un effet sur lequel on peut compter.
- **Corrections apprises puis testées** (5 variantes, moteur seul et calé sur les cotes) : apprises sur 2024/25 et
  mesurées sur 2025/26, puis apprises sur 2024/25 + 2025/26 et mesurées sur 2026/27. **Aucune ne passe** : la plupart
  rendent même les prédictions moins justes sur la saison jamais vue (écart de log-loss jusqu'à +0,002).

**Conclusion : rien n'est ajouté au calcul.** Les bookmakers connaissent le calendrier et l'ont déjà mis dans leurs
cotes ; ce qui reste est trop petit et trop changeant pour être utile. Limites : les coupes nationales et les matchs
de sélection ne sont pas dans nos données. Test à refaire en fin de saison 2026/27 avec plus de matchs.

## L'enjeu : rien à jouer, maintien, course aux places (test du 22/11/2026)

Idée du porteur du projet : une équipe qui n'a plus rien à jouer en fin de saison lève le pied ; une équipe qui lutte
pour le maintien ou pour une place du haut joue « à fond ».

Méthode (`python -m probalis.football.enjeu`) : 14 championnats (la Belgique, avec ses play-offs, n'est pas testée),
saisons 2024/25 (5 234 matchs) et 2025/26 (5 197 matchs). Le classement est recalculé avant chaque match. Dans les
8 dernières journées de chaque équipe, on note : **plus rien à jouer** (ne peut plus atteindre les places du haut :
titre, Europe, montée ou barrages, et ne peut plus tomber en zone de relégation, ou y est déjà condamnée), **maintien**
(peut encore finir en zone de relégation ou en sortir), **course** (peut encore gagner ou perdre une place du haut).

| Indice (victoires réelles / annoncées) | Cotes 2024/25 | Cotes 2025/26 | Moteur seul 2024/25 | Moteur seul 2025/26 |
|---|---|---|---|---|
| Plus rien à jouer | 25,6 % / 28,9 % (344) | 27,1 % / 27,5 % (317) | 25,6 % / 31,7 % | 27,1 % / 30,2 % |
| Maintien | 32,4 % / 32,2 % (1 068) | 31,0 % / 32,6 % (1 120) | 32,4 % / 32,1 % | 31,0 % / 32,2 % |
| Course aux places du haut | 38,8 % / 39,2 % (1 243) | 39,3 % / 39,6 % (1 215) | 38,8 % / 38,5 % | 39,3 % / 38,6 % |

- **Calé sur les cotes** (le cas de la plupart des matchs de championnat du site) : **aucun effet**. Les bookmakers
  tiennent déjà compte de l'enjeu ; aucune correction n'améliore les prédictions sur la saison jamais vue (écarts de
  log-loss entre −0,00005 et +0,0009).
- **Moteur seul** (matchs sans cotes) : les équipes qui n'ont plus rien à jouer gagnent moins et encaissent plus que
  prévu (1,74 but encaissé pour 1,49 annoncé en 2024/25, 1,72 pour 1,54 en 2025/26). La correction apprise (environ
  −12 % de buts marqués et +15 % de buts encaissés pour l'équipe sans enjeu) améliore l'autre saison dans les deux
  sens (−0,0005 et −0,0009), mais la borne à 95 % ne passe que dans un sens sur deux (+0,0008 quand on apprend sur
  2024/25 et qu'on mesure sur 2025/26).

**Conclusion : rien n'est ajouté au calcul pour l'instant.** Avec des cotes, l'enjeu est déjà dedans. Sans cotes, la
piste « plus rien à jouer » est sérieuse (même sens, même taille, deux saisons de suite) mais pas encore assez sûre
selon notre règle. Elle ne concerne de toute façon que les 8 dernières journées : **test à refaire en avril 2027**
avec la fin de la saison 2026/27 comme troisième saison, avant que l'enjeu ne compte.

## Classement Elo et mélange de modèles pour les matchs sans cotes (test du 22/11/2026)

Compétitions concernées : coupes d'Europe, football féminin, Ligue saoudienne (pas de cotes gratuites, le site les
calcule avec le modèle relié de `linked.py`). Méthode (`python -m probalis.football.elo`) : calcul figé toutes les
deux semaines (il ne connaît que les matchs d'avant), réglages appris sur une période et jugés sur l'autre, **dans les
deux sens**, puis les deux sens réunis (chaque match prédit par des réglages appris sans lui).

- **Elo testé** : « Elo à deux étages » (niveau du pays + niveau du club ; en coupe d'Europe le pays entier gagne ou
  perd des points), victoire large qui rapporte plus, avantage du terrain, nouveau club au niveau moyen de son pays.
  K, K du pays et terrain choisis parmi 18 combinaisons.
- **Mélange testé** : 1X2 = w × modèle relié + (1 − w) × Elo, puis buts attendus recalculés pour coller à ce 1X2.

| Compétition | Matchs (2 sens) | Elo seul contre modèle relié | Mélange : 1X2 (borne 95 %) | Mélange : plus/moins 2,5 (borne 95 %) | Décision |
|---|---|---|---|---|---|
| Coupes d'Europe (w = 0,65 dans les deux sens) | 1 041 | moins bon (+0,014 et +0,015) | −0,0042 (+0,0019) | −0,0014 (−0,0008) | pas adopté |
| Championnats féminins (w = 0,70 et 0,85) | 746 | moins bon (+0,021 et +0,013) | −0,0011 (+0,0018) | −0,0009 (−0,0002) | pas adopté |
| Ligue des champions féminine | 80 | moins bon | trop peu de matchs pour apprendre (21) | | pas adopté |
| Ligue saoudienne (w = 0 puis 0,10) | 309 | à peu près égal | −0,0126 (+0,0072) | −0,0013 (−0,0004) | pas adopté |

**Écart entre équipes accentué** (`python -m probalis.football.relie`, comme le t = 1,313 du moteur des championnats) :
t appris entre 0,83 et 1,23 selon le sens, aucun gain sur la période jamais vue (coupes : +0,002 sur le 1X2). Le
modèle relié est déjà bien réglé.

**Conclusion : rien n'est changé dans le calcul pour l'instant.**
- Elo seul est moins précis que le modèle relié partout où il y a assez de matchs.
- Le mélange (environ 2/3 modèle relié, 1/3 Elo) améliore les coupes d'Europe et les championnats féminins dans les
  deux sens, avec les mêmes réglages : le plus/moins 2,5 est nettement meilleur, mais le gain sur le 1X2 n'est pas
  encore assez sûr pour notre règle (borne à 95 % au-dessus de +0,0005). **Piste n° 1, à refaire en juin 2027** avec
  une saison complète de coupes d'Europe en plus (environ 1 700 matchs).
- Le plus gros progrès possible pour ces compétitions reste les **vraies cotes** (The Odds API, clé gratuite) : là où
  il y a des cotes, elles battent tous nos modèles. **Branché le 22/11/2026** (clé posée, premier relevé : 18 matchs de Ligue des champions sur 18) : avec la clé, les coupes
  d'Europe, la Ligue des champions féminine, la Frauen-Bundesliga et la Ligue saoudienne se calent sur les cotes ; le
  modèle relié (et ce test Elo) ne sert plus qu'aux matchs sans cotes.

## Nouveaux championnats et coupes (tests du 4/12/2026)

Même règle que pour le reste : un indice n'entre dans le calcul que s'il améliore les prédictions sur une saison jamais
vue. Chaque saison est rejouée semaine par semaine (deux semaines pour les coupes) ; le moteur ne connaît que les matchs
d'avant.

**Écosse, Grèce, 2. Bundesliga, Serie B** (saison 2025/26, 1 087 matchs, réglages actuels du moteur) : le moteur actuel
fait mieux que l'ancien, comme dans les autres championnats.

| Chemin | Marché | Ancien moteur | Moteur actuel |
|---|---|---|---|
| Modèle seul | 1X2 | 1,0139 | 1,0075 |
| Modèle seul | Plus/moins 2,5 | 0,6927 | 0,6880 |
| Avec cotes | 1X2 | 0,9999 | 0,9974 |
| Avec cotes | Plus/moins 2,5 | 0,6829 | 0,6832 (égalité) |

Verdicts : « le plus sûr » réussi 83,3 % pour 82,8 % annoncés ; paris du match 67,4 % pour 68,1 % annoncés. Corners
dans la moyenne, cartons un peu mieux que la moyenne. **Adoptés avec le moteur complet.**

**Brésil, Argentine, MLS, Liga MX** (fichiers « new » : buts et cote 1-N-2 seulement ; dernière saison complète,
1 748 matchs avec cote de clôture) :

| Marché | Repère (fréquences) | Moteur seul | Calé sur la cote 1-N-2 | Calé + total de buts rapproché |
|---|---|---|---|---|
| 1X2 | 1,0659 | 1,0362 | 1,0031 | 1,0036 |
| Plus/moins 1,5 | | | 0,5414 | 0,5401 |
| Plus/moins 2,5 | 0,6750 | 0,6807 | 0,6733 | 0,6705 |
| Plus/moins 3,5 | | | 0,5774 | 0,5750 |
| Les deux marquent | | | 0,6864 | 0,6834 |

- Sans cote plus/moins, le total de buts tiré de la seule cote 1-N-2 est trop sûr de lui (au Brésil et au Mexique, il
  fait moins bien que la simple moyenne du championnat). On le rapproche de la moyenne du championnat : 70 % match,
  30 % moyenne (part apprise sur 2025, Liga MX 2024/25 ; testée sur 2026, Liga MX 2025/26). Tous les paris sur les buts
  s'améliorent ; le 1-N-2 reste calé sur la cote (0,0005 d'écart). **Adopté** (`engine.shrunk_over`, catégorie « extra »).

**Coupes d'Europe : un match fini après prolongation compté comme un nul à 90 minutes ?** (2025/26, 679 matchs, dont 45
finis après prolongation) : 0,9666 avec, 0,9663 sans. **Pas adopté** pour les coupes d'Europe (pas mieux). Le moteur
y garde 0,967 contre 1,052 pour le repère ; favoris annoncés à 60 % ou plus : 71,9 % annoncés, 69,3 % gagnés à 90 minutes
(238 matchs). Les paris des coupes, eux, se règlent toujours sur le score à 90 minutes.

**Coupes nationales** (saison 2025/26, 984 matchs de 9 pays ; repère : fréquences 1-N-2 des matchs de coupe de
l'année d'avant ; vérité : résultat à 90 minutes, une prolongation compte comme un nul). Modèle seul (les cotes, quand
elles existent, passent avant) :

| Pays | Matchs | Moteur | Repère | Favoris à 60 % ou plus : annoncés / gagnés |
|---|---|---|---|---|
| Angleterre (FA Cup, Carabao Cup) | 361 | 1,021 | 1,063 | 74,6 % / 67,2 % (64) |
| Espagne (Coupe du Roi) | 53 | 0,973 | 1,205 | 83,2 % / 77,8 % (9) |
| France (Coupe de France) | 114 | 0,895 | 1,040 | 75,8 % / 77,8 % (27) |
| Italie (Coupe d'Italie) | 46 | 0,858 | 1,020 | 69,1 % / 83,3 % (18) |
| Allemagne (DFB-Pokal) | 63 | 0,762 | 1,144 | 75,7 % / 84,2 % (38) |
| Pays-Bas (KNVB) | 74 | 1,099 | 1,384 | 75,4 % / 52,4 % (21) |
| Portugal (Taça) | 150 | 1,052 | 1,119 | 71,9 % / 55,6 % (36) |
| Écosse (Scottish Cup) | 123 | 1,002 | 1,056 | 74,4 % / 68,0 % (25) |
| **Toutes** | **984** | **0,988** | **1,103** | **74,5 % / 69,7 % (238)** |

- Le moteur bat le repère dans les 9 pays.
- **Entre clubs connus** (les deux dans une division suivie), ses chances tiennent : favoris annoncés 73,1 %,
  gagnés 72,4 % (105 matchs).
- **Face à un club d'une division non suivie**, il était trop sûr du favori : 75,6 % annoncés, 67,7 % gagnés (133
  matchs). **Indice petit club** : l'écart entre les deux équipes est réduit à 70 % dans ces matchs-là ; part apprise
  sur 2024/25 (644 matchs), testée sur 2025/26 : 0,9878 → 0,9858. **Adopté** (`coupes.small_club_rates`). Ces matchs
  gardent la confiance « faible » et n'entrent jamais dans les paris du jour.
- **Indice coupe** (favoris moins sûrs dans TOUS les matchs de coupe) : appris sur 2024/25 (k = 0,7, 0,977 → 0,962),
  mais moins bon sur 2025/26 (0,9878 → 0,9888). **Pas adopté.**
- **Prolongation comptée comme un nul à 90 minutes** pour apprendre : 0,9878 avec, 0,9880 sans. **Adopté** pour les
  coupes nationales (et celles des autres continents, même logique), pas pour les coupes d'Europe (voir plus haut).
- Méthode : `python -m probalis.football.backtest_coupes` (modèle relié réentraîné toutes les deux semaines, seulement sur les
  tours déjà gardés en cache, sans nouvel appel à TheSportsDB).

**Coupes des autres continents** (modèle seul ; saison 2025/26, ou 2025 pour l'Amérique du Sud). Écart entre les deux
équipes réduit (part k apprise sur la saison d'avant, testée sur la saison jamais vue) :

| Coupe | Matchs | Moteur | Repère | Favoris à 60 % ou plus : annoncés / gagnés | k appris | Moteur avec k | Décision |
|---|---|---|---|---|---|---|---|
| Ligue des champions de l'AFC | 117 | 1,0267 | 1,0764 | 72,3 % / 61,5 % (52) | 0,8 | 1,0125 | adopté |
| Ligue des champions de la CAF | 102 | 0,9833 | 1,0585 | 73,2 % / 74,2 % (31) | 0,8 | 0,9800 | adopté |
| Coupe de la Confédération | 105 | 1,0419 | 1,0685 | 74,7 % / 76,5 % (34) | 0,9 | 1,0306 | adopté |
| Copa Libertadores | 154 | 0,9717 | 1,0505 | 70,8 % / 66,7 % (42) | 1,0 | 0,9717 | rien ne change |
| Copa Sudamericana | 137 | 1,0853 | 1,0839 | 70,3 % / 52,8 % (36) | 0,7 | 1,0602 | adopté |

- Sans correction, la Sudamericana n'était pas meilleure que le repère ; corrigée, elle l'est. Les échantillons
  d'apprentissage sont petits (47 à 148 matchs) : à refaire en juin 2027. Avec des cotes (Libertadores, Sudamericana),
  le calage sur les cotes passe avant tout cela.
- Confiance inchangée : au plus « moyenne » sans cotes, « faible » pour les coupes africaines (jamais dans les paris du jour).

## Basket : NBA et EuroLeague (test du 22/12/2026)

Moteur `probalis/basket/` : forces des équipes (écart et total de points du temps réglementaire, matchs récents
comptés davantage), mélangées aux cotes ; puis chance de chaque score, prolongations ajoutées en cas d'égalité.
Réglages appris sur 2024/25, test sur des matchs jamais vus (2025/26 entière et 2026/27 jusqu'au 21/12/2026), chaque
match prévu avec les seuls matchs joués avant lui. Commande : `python -m probalis.basket.backtest NBA` (ou `EUL`).

| | NBA | EuroLeague |
|---|---|---|
| Matchs testés | 1 747 | 582 |
| Cotes d'avant-match | ESPN (ESPN BET, DraftKings), gratuites | pas d'anciennes cotes gratuites |
| Vainqueur, cotes seules (Brier, plus petit = meilleur) | 0,2009 | — |
| Vainqueur, forces seules | 0,2096 | 0,2231 |
| Vainqueur, Probalis | 0,2009 (poids des cotes appris : 100 %) | 0,2231 |

Tous les paris à 50 % ou plus (vainqueur, 1-N-2 du temps réglementaire, handicaps, totaux, points d'une équipe,
pair/impair, 1re mi-temps) : chance annoncée contre part réellement gagnée.

| Chance annoncée | NBA : paris | annoncé / arrivé | EuroLeague : paris | annoncé / arrivé |
|---|---|---|---|---|
| 50-55 % | 12 098 | 51,3 % / 51,3 % | 3 996 | 51,4 % / 51,9 % |
| 55-60 % | 4 308 | 57,0 % / 57,3 % | 1 398 | 57,1 % / 56,5 % |
| 60-65 % | 16 577 | 62,7 % / 62,8 % | 3 839 | 63,2 % / 62,2 % |
| 65-70 % | 5 503 | 66,7 % / 67,3 % | 3 389 | 66,9 % / 66,1 % |
| 70-75 % | 4 136 | 71,7 % / 71,7 % | 1 689 | 72,9 % / 71,2 % |
| 75-80 % | 415 | 77,3 % / 78,3 % | 89 | 77,2 % / 82,0 % |
| 80-90 % | 479 | 84,2 % / 88,3 % | 39 | 82,3 % / 82,1 % |

- **NBA** : les cotes font toujours mieux que nos forces ; le moteur les suit entièrement (poids 1). Les chances
  annoncées tiennent à moins d'un point près jusqu'à 75 %. Au-delà, il en arrive un peu plus qu'annoncé : le moteur
  est prudent sur les très gros favoris, jamais l'inverse.
- **EuroLeague** : forces seules, un peu trop sûres entre 60 et 75 % (1 à 1,7 point). Sur le site, les cotes de The Odds
  API (vainqueur et total) comptent pour 80 % : poids fixé d'avance, faute d'anciennes cotes pour l'apprendre. À
  vérifier sur les vrais matchs, une fois quelques semaines d'analyses gardées.
- Égalités à la fin du temps réglementaire : NBA 5,0 %, EuroLeague 3,6 %, plus que ce que donne une loi normale (corrigé
  par `tie_boost`). Points d'une prolongation (les deux équipes) : NBA 21,9, EuroLeague 23,1.
- Avoir raison sur la chance ne veut pas dire gagner de l'argent : en NBA surtout, les cotes des bookmakers sont déjà
  très justes.

## Basket : EuroCup et NCAA (test du 23/12/2026)

Même moteur et même méthode que la NBA et l'EuroLeague (réglages sur 2024/25, test sur 2025/26 entière et 2026/27
jusqu'à la veille). Commande : `python -m probalis.basket.backtest EUC` (ou `NCAA`).

- **NCAA** (universités américaines, hommes, 1re division) : ESPN, deux mi-temps de 20 minutes. Les matchs contre une
  équipe hors 1re division (sans conférence chez ESPN) sont écartés. Anciennes cotes gratuites d'ESPN (ESPN BET,
  DraftKings) pour tous les matchs. Environ 360 équipes : frein des forces plus faible (0,5), demi-vie 100 jours.
- **EuroCup** : site officiel de l'EuroLeague (code « U »). Aucune cote gratuite, ni ESPN ni The Odds API : forces seules,
  sur le site aussi. Environ 195 matchs par saison seulement : petits échantillons au-delà de 75 %.

| | NCAA | EuroCup |
|---|---|---|
| Matchs testés | 7 924 | 355 |
| Vainqueur, cotes seules (Brier) | 0,1677 | — |
| Vainqueur, forces seules | 0,1743 | 0,2089 |
| Vainqueur, Probalis | 0,1677 (poids des cotes appris : 100 %) | 0,2089 |

| Chance annoncée | NCAA : paris | annoncé / arrivé | EuroCup : paris | annoncé / arrivé |
|---|---|---|---|---|
| 50-55 % | 51 456 | 51,2 % / 50,8 % | 2 526 | 51,3 % / 50,0 % |
| 55-60 % | 18 561 | 57,3 % / 56,8 % | 854 | 57,0 % / 56,3 % |
| 60-65 % | 42 891 | 63,3 % / 63,0 % | 3 127 | 62,9 % / 63,4 % |
| 65-70 % | 47 172 | 66,8 % / 66,0 % | 1 357 | 66,8 % / 66,0 % |
| 70-75 % | 28 126 | 72,6 % / 72,2 % | 826 | 72,2 % / 73,1 % |
| 75-80 % | 2 581 | 76,8 % / 76,4 % | 47 | 77,2 % / 74,5 % |
| 80-90 % | 2 902 | 84,8 % / 86,4 % | 45 | 83,7 % / 84,4 % |
| 90-100 % | 3 845 | 96,3 % / 96,4 % | — | — |

- **NCAA** : les chances tiennent à moins d'un point près, de 50 à 98 %. Beaucoup de matchs très déséquilibrés (favoris
  à plus de 95 %) : depuis le 23/12/2026, un pari n'est proposé dans « Les paris du match » que s'il a entre 58 et 88 %
  de chance (vainqueur compris), sinon ce serait une cote de 1,01 sans intérêt.
- **EuroCup** : forces seules, justes à 1 point près jusqu'à 75 % ; au-delà, trop peu de paris pour conclure.
- Égalités à la fin du temps réglementaire : NCAA 5,6 %, EuroCup 6,1 %. Points d'une prolongation : NCAA 20,4,
  EuroCup 22,1.
