# Lancement à 0 $ : les sources gratuites

État au 19/11/2026. Les sources marquées « testé » ont été appelées pour de vrai ce jour-là.

---

## 1. Les sources retenues

| Besoin | Source gratuite | Ce qu'on obtient | Limite |
|---|---|---|---|
| Calendrier, résultats, classements, **logos** | **football-data.org** (clé gratuite, inscription par e-mail) | 12 compétitions : Premier League, Championship, Liga, Serie A, Bundesliga, Ligue 1, Eredivisie, Primeira Liga, Brasileirão, Ligue des champions, Euro, Coupe du monde. Chaque équipe a son logo (`crest`). | 10 appels par minute, scores en différé, pas de données joueurs. Testé : sans clé, l'API répond « accès refusé » (normal, il faut la clé gratuite). |
| Historique + statistiques pour les moteurs | **football-data.co.uk** (aucune inscription) | Fichiers CSV par saison : scores (mi-temps et fin), tirs, tirs cadrés, **corners, fautes, cartons, arbitre**, cotes 1X2, plus/moins 2,5 et handicap asiatique (Bet365, Betfair, BetVictor, Betway, Paddy Power, Sky Bet…), cotes d'ouverture et de clôture. | Testé : saison 2026/27 à jour (100 matchs de Premier League au 08/11/2026). Le fichier des matchs à venir n'est mis à jour qu'une ou deux fois par semaine. |
| Logos de secours, couleurs des clubs | **TheSportsDB** (clé publique « 123 ») | Logo, écusson et couleur principale de chaque équipe. Testé : Arsenal → logo et couleur #EF0107. | Très limité en calendrier (1 seul match à venir renvoyé en gratuit). D'après des sites tiers, l'offre gratuite serait réservée à un usage non commercial. |
| Compositions, blessures, stats détaillées | **API-Football**, offre gratuite (inscription) | Tous les championnats du monde, y compris africains, plus les logos. | 100 requêtes par jour, saisons récentes peut-être restreintes (à tester avec la clé). À réserver aux gros matchs. |
| Cotes des coupes d'Europe, **dont 1xBet** | **The Odds API**, offre gratuite (inscription) | 500 crédits par mois. Bookmakers européens (1xBet, Pinnacle, Unibet, Betclic…). **Branché le 22/11/2026** (`probalis/football/oddsapi.py`), clé posée le même jour. | 1 crédit par marché et par appel (2 pour 1X2 + plus/moins), réponse vide gratuite. Réservé aux compétitions sans cotes football-data (voir plus bas). |
| Cotes betPawa | Aucune API | — | L'utilisateur saisit sa cote dans le constructeur de ticket, et l'appli calcule la valeur. |

### Coupes d'Europe et football féminin (ajoutés le 19/11/2026, testé)

| Compétition | Calendrier et résultats | Comment on calcule les chances |
|---|---|---|
| Ligue des champions, Ligue Europa, Ligue Conférence | **TheSportsDB** (clé « 123 ») : tous les tours, phase de ligue (journées 1 à 8), barrages, 8es, quarts, demies, finale et qualifications, sur 3 saisons. | Un **modèle relié** : chaque club a sa force propre + la force moyenne de son pays. Les championnats nationaux (football-data.co.uk : 11 pays dans les fichiers habituels + Autriche, Suisse, Danemark, Norvège, Suède, Pologne, Roumanie, Irlande, Finlande) mesurent les écarts entre clubs d'un même pays ; les matchs européens mesurent l'écart entre pays. |
| Ligue des champions féminine, WSL, Frauen-Bundesliga, Arkema Première Ligue, Liga F, Serie A féminine | **TheSportsDB** : résultats journée par journée sur 2 saisons. | Même modèle relié : un groupe par championnat, la Ligue des champions féminine relie les championnats entre eux. |

- **Cotes : The Odds API** (code prêt et clé posée le 22/11/2026 ; en ligne après le commit du code). football-data.co.uk ne couvre que les championnats nationaux masculins. Avec la clé `PROBALIS_ODDS_API_KEY`, la Ligue des champions, la Ligue Europa, la Ligue Conférence, la Ligue des champions féminine, la Frauen-Bundesliga et la Ligue saoudienne sont **calées sur les cotes** (moyenne d'au moins deux bookmakers, marge retirée, même calage que les grands championnats ; étiquette « Calé sur les cotes »). La WSL et les autres championnats féminins ne sont pas proposés : ils restent au modèle seul (« Modèle statistique seul », confiance plafonnée à « moyenne »), comme tout match sans cotes.
- **Quota gratuit gardé (500 crédits par mois) :** une compétition n'est redemandée que si elle a un match dans les 3 jours, au plus toutes les 12 h (24 h si le match est à plus d'un jour) ; budget par compétition (depuis le 4/12/2026 : UCL 60, UEL 50, UECL 50, UWCL 40, Frauen-Bundesliga 60, Ligue saoudienne 80, FA Cup 15, Carabao Cup 10, Coupe du Roi 15, Coupe de France 15, Coupe d'Italie 10, DFB-Pokal 10, Libertadores 8, Sudamericana 7 crédits, soit toujours 430) ; plus aucun appel sous 40 crédits restants ; cotes gardées 30 h au plus. Une semaine de Ligue des champions coûte environ 14 crédits.
### Coupes nationales, autres continents, nouveaux championnats (ajoutés le 4/12/2026, testé)

| Compétition | Calendrier et résultats | Cotes | Comment on calcule les chances |
|---|---|---|---|
| Écosse, Grèce, 2. Bundesliga, Serie B | football-data.co.uk (fichiers habituels : tirs, corners, cartons, cotes) | Oui | Moteur complet, comme les autres championnats. |
| Brésil, Argentine, MLS, Liga MX | football-data.co.uk, fichiers « new » (buts et cote 1-N-2) + `new_league_fixtures.csv` | 1-N-2 seulement | Calé sur la cote 1-N-2 ; total de buts rapproché de la moyenne du championnat. |
| FA Cup, Carabao Cup, Coupe du Roi, Coupe de France, Coupe d'Italie, DFB-Pokal, Coupe des Pays-Bas, Coupe du Portugal, Coupe d'Écosse, 5 supercoupes | TheSportsDB (tour par tour, 3 saisons) ; score à 90 minutes chez ESPN | The Odds API pour les 6 premières | Un modèle par pays : toutes les divisions suivies du pays + ses coupes. Club d'une division non suivie : force moyenne des clubs « hors divisions suivies » du pays, confiance « faible ». |
| Libertadores, Sudamericana, Ligue des champions de l'AFC, de la CAF, Coupe de la Confédération | TheSportsDB | The Odds API pour les deux premières | Un modèle par continent, relié par les championnats suivis (Brésil, Argentine ; Ligue saoudienne, Japon, Chine). Afrique : aucun championnat suivi, confiance « faible ». |

- **Écartés :** Coupe de la Ligue française (supprimée), coupes de Turquie et de Belgique (absentes d'ESPN), Coupe du monde des clubs et Coupe intercontinentale (trop peu de matchs), championnats d'Égypte, du Maroc et du Cameroun (pas de source gratuite fiable).

- **Conditions de The Odds API (lues le 22/11/2026) :** affichage et calculs dérivés permis, y compris sur un site payant ; revente des cotes brutes interdite. La source est citée sur la page du match et en bas des pages.
- **Sportradar (regardé le 22/11/2026) :** essai gratuit de 30 jours (1 000 requêtes, 1 par seconde, un produit),
  mais réservé à un test interne : interdit de publier ou d'afficher les données. Ensuite, contrat payant sans prix
  public. Pas retenu.
- **Recherche sur GitHub (23/11/2026, demandée par le porteur du projet)** : 244 projets passés en revue (API, jeux de
  données, programmes de collecte). Aucun n'est à la fois récent, complet et gratuit pour un site payant : les plus
  complets sont payants ou récupèrent les données de sites sans leur accord.
  - **À retenir : `martj42/international_results`** (domaine public, CC0) : tous les matchs internationaux masculins
    depuis 1872, plus de 49 000, à jour au 17/11/2026, avec la CAN et ses qualifications, les tirs au but et les
    buteurs. Base possible pour les équipes nationales (voir le cahier des charges, partie 10).
  - **Gratuits sous conditions :** SportScore (`Backspace-me/sportscore-mcp`, sans clé, environ 1 000 appels par jour,
    scores en direct et compositions, lien « Powered by SportScore » obligatoire, couverture à vérifier) ; Football Charts
    (`ddevetak/footballcharts-mcp`, 98 championnats dont féminins, xG d'équipe pour environ 60 championnats, mais la clé
    gratuite est réservée à un usage personnel : offre payante pour un site) ; `rezarahiminia/livescoreFootball`
    (worldcup26.ir, sans clé, mais service d'un particulier sans licence) ; odds.adamgabor.eu (cotes passées, dont Ligue
    des champions 2026/27 et football féminin, citées par `xgabora/Club-Football-Match-Data` : prix et conditions à vérifier).
  - **Libres, à tester plus tard :** `withqwerty/reep` (CC0 : correspondance des noms d'équipes et de joueurs entre
    Transfermarkt, FBref, UEFA, Sofascore…, pourrait aider à relier les noms entre nos sources ; seul son résumé a été lu) ;
    `martineastwood/penaltyblog` (MIT : outils de calcul, Dixon-Coles, retrait de la marge des bookmakers, classements Elo
    et Pi, pour comparer avec notre moteur ; pas une source de données) ; `openfootball/worldcup.json` (CC0, Coupes du monde).
  - **Risqués pour un site payant :** les programmes qui récupèrent Sofascore, FotMob, Flashscore, WhoScored, FBref ou
    Understat (`probberechts/soccerdata`, `manucabral/EasySoccerData`, `oseymour/ScraperFC`…) ; leurs conditions
    l'interdisent ou ne le permettent pas, et ils cassent quand ces sites changent. De même : la documentation FotMob
    (`pseudo-r/Public-FotMob-API`, dont le texte rappelle que les conditions de FotMob interdisent la collecte
    automatique), les programmes de cotes OddsPortal, bet365 et Flashscore, les paquets Understat (xG), `n-eq/kooora-unofficial-api`
    (football arabe et africain, abandonné depuis 2023), `Johnserf-Seed/SportteryAPI` (cotes de la loterie sportive
    chinoise, conditions inconnues), `Ryzellx/football-live-api` et `holoduke/livescore-mcp` (sources pas claires). L'adresse ouverte d'ESPN donne les
    corners juste après le match (essai du 23/11/2026 : Manchester City – Fulham, 8 et 6), mais sans conditions
    officielles : à ne pas utiliser sans accord écrit d'ESPN.
  - **Sans intérêt ici :** `transfermarkt-datasets` (mises à jour arrêtées depuis juillet 2026), StatsBomb Open Data
    (anciens matchs seulement), openfootball (moins que ce qu'on a déjà), `rezarahiminia/livescoreFootball` (Angleterre
    et Espagne seulement, service d'un particulier), `xgabora/Club-Football-Match-Data` (copie de football-data et ClubElo,
    arrêtée au 3/09/2026), American Soccer Analysis (championnats des États-Unis, pas suivis), l'API du championnat de
    Tanzanie (pas suivi), `FPL-Core-Insights` (joueurs de Premier League pour le jeu Fantasy), les SDK d'API payantes
    (Sportmonks, API-Football, GOAL API, AllSportsAPI et FootAPI sur RapidAPI, Lumify, ScrapingBee).
- **Sélection du 23/11/2026 (direct, compositions, statistiques, xG, cotes)** : le porteur du projet veut les meilleures
  sources, avec ou sans autorisation officielle. Rien n'est encore branché (voir le cahier des charges, partie 10,
  « Version 2 proposée »).
  - **ESPN** (`site.api.espn.com/apis/site/v2/sports/soccer/{code}/scoreboard` et `/summary?event=`) : essai du 23/11/2026,
    23 de nos 25 compétitions (`eng.1`, `esp.1`, `ita.1`, `ger.1`, `fra.1`, `eng.2`, `ned.1`, `por.1`, `bel.1`, `tur.1`, `fra.2`,
    `esp.2`, `eng.3`, `eng.4`, `eng.5`, `ksa.1`, `uefa.champions`, `uefa.europa`, `uefa.europa.conf`, `uefa.wchampions`, `eng.w.1`,
    `fra.w.1`, `esp.w.1` ; pas trouvées : `ger.w.1`, `ita.w.1`). Compositions avec schéma, statistiques (possession, tirs, tirs
    cadrés, corners, fautes, cartons, hors-jeu, arrêts, passes, centres), événements, cotes DraftKings (1-N-2, plus/moins,
    handicap, format américain), CORS ouvert (le navigateur peut lire directement). National League : cartons seulement.
    Pas d'xG. Pas d'autorisation officielle d'ESPN.
    **Branché le 26/11/2026** (mise à niveau 1, choix du porteur du projet) : `probalis/football/espn.py` (rapprochement des
    matchs, corners et cartons des matchs finis) et le relais `/live/` (`probalis/site/live.mjs`, direct des téléphones).
    Nom envoyé : `Probalis/0.1` (ESPN refuse « Mozilla … Bot ») ; au plus une demande toutes les 0,6 s. Détails dans le
    cahier des charges (5.2, 5.6, 5.8).
    **Élargi le 4/12/2026** (coupes et nouveaux championnats) : 51 de nos 53 compétitions. Ajouts vérifiés : `sco.1`, `gre.1`,
    `ger.2`, `ita.2`, `bra.1`, `arg.1`, `usa.1`, `mex.1`, `uefa.super_cup`, `eng.fa`, `eng.league_cup`, `eng.charity`,
    `esp.copa_del_rey`, `esp.super_cup`, `fra.coupe_de_france`, `fra.super_cup`, `ita.coppa_italia`, `ita.super_cup`,
    `ger.dfb_pokal`, `ger.super_cup`, `ned.cup`, `por.taca.portugal`, `sco.tennents`, `afc.champions`, `caf.champions`,
    `caf.confed`, `conmebol.libertadores`, `conmebol.sudamericana`. Pour les coupes, ESPN donne aussi le score de chaque
    mi-temps (`linescores`) : on en tire le score à la fin du temps réglementaire, qui sert à régler les paris (une
    prolongation ne compte pas). Pas trouvées : coupes de Turquie et de Belgique (écartées).
    **Depuis le 5/12/2026**, ESPN sert aussi de seconde source de **calendrier** pour les premiers tours des coupes
    nationales, que TheSportsDB gratuit coupe à 50 matchs par tour (`coupes.espn_missing`) : 18 matchs du 2e tour de
    FA Cup trouvés au lieu de 1.
  - **Understat** pour les vrais xG des 5 grands championnats (historique depuis 2014) : à tester, et à garder seulement si
    le moteur s'améliore sur une saison jamais vue.
  - **TheSportsDB payant** en secours : 9 $ par mois (20 $ pour une petite entreprise), direct toutes les 2 minutes,
    compositions, statistiques et déroulé complets (la version gratuite s'arrête à 5 lignes).
  - **Absents et blessures** : aucune source gratuite fiable (payant : API-Football, Sportmonks).
  - **Pas utilisés :** Sofascore, FotMob, Flashscore, OddsPortal, qui se protègent contre les programmes automatiques.
- **Sources écartées :** ClubElo (son service de calendrier est fermé et son API ne répondait plus le 19/11/2026) ; API-Football gratuit (100 appels par jour et, à vérifier avec une clé, saisons en cours peut-être réservées aux offres payantes).
- **Premier lancement plus long** (environ 30 minutes : TheSportsDB bloque au-delà d'une dizaine d'appels par minute) : il faut télécharger toutes les anciennes journées. Elles sont ensuite gardées en cache pour toujours, les lancements suivants ne demandent que les journées en cours.

**Affichage des équipes :** chaque match montre les deux logos, le nom des équipes et la compétition. Si un logo manque, l'appli affiche un **badge avec les initiales du club dans ses couleurs**, donc jamais d'image cassée.

---

## 2. Héberger et faire tourner l'appli à 0 $

| Élément | Solution gratuite | Pourquoi |
|---|---|---|
| Site PWA | **Cloudflare Pages** | Gratuit, rapide en Afrique comme en Europe, et d'après les comparatifs l'usage commercial est autorisé (à confirmer dans les conditions de Cloudflare). On écarte **Vercel Hobby** : réservé à l'usage non commercial, donc incompatible avec la pub et le Premium. |
| Calcul des analyses | **GitHub Actions** (tâches programmées) | Toutes les 2 heures pendant la journée, les moteurs Python récupèrent les données, recalculent les analyses des 8 prochains jours et remettent le site en ligne (voir partie 5). Pas besoin de serveur. |
| Base de données | Aucune au début | Les analyses sont des fichiers statiques. Une base gratuite (Supabase) viendra avec les comptes et le Premium. |
| Textes d'analyse | Générés par des modèles de phrases | Gratuit. L'IA pourra être ajoutée plus tard. |
| Adresse du site | Sous-domaine gratuit `….pages.dev` | Un vrai nom de domaine coûte environ 10 $ par an, en option. |

---

## 3. Ce qu'on accepte en lançant à 0 $

1. **12 compétitions au départ.** Ce sont celles où se placent la majorité des paris. Les autres championnats arriveront avec un budget, ou via le quota gratuit d'API-Football pour quelques matchs.
2. **Analyses avant-match uniquement**, pas de direct.
3. **Cotes rafraîchies environ une fois par jour**, et pas pour tous les bookmakers.
4. **Compositions et blessures** seulement pour les gros matchs (100 requêtes par jour).
5. **Conditions d'utilisation à vérifier avant de gagner de l'argent.** Les offres gratuites de certaines sources sont peut-être réservées à un usage non commercial. Une bêta gratuite ne pose pas de problème. Au moment d'activer la pub ou le Premium, il faudra peut-être passer une source en payant (environ 9 à 19 $ par mois). On le fera à ce moment-là, payé par les premiers revenus.
6. **Les logos appartiennent aux clubs.** Les afficher pour identifier une équipe est la pratique courante des applis de sport, mais ce n'est pas un droit garanti. Le badge à initiales sert de solution de repli.

---

## 4. Comptes gratuits à créer (par le porteur du projet, le moment venu)

1. GitHub : stockage du code et calculs automatiques.
2. Cloudflare : hébergement du site.
3. football-data.org : calendrier et logos.
4. API-Football : compositions et blessures.
5. The Odds API : cotes des coupes d'Europe. Compte gratuit, puis la clé dans `D:\Projets\Probalis-secrets\cotes.env`
   (`PROBALIS_ODDS_API_KEY=…`) et dans le secret GitHub `PROBALIS_ODDS_API_KEY`.

Les clés d'accès ne seront jamais écrites dans le code. Elles seront rangées dans les « secrets » de GitHub.

### Activer la relance automatique (une fois les comptes GitHub et Cloudflare créés)

1. Mettre le projet dans un dépôt GitHub (Claude peut s'en charger une fois le compte créé). Dépôt privé conseillé.
2. Sur Cloudflare : *My Profile → API Tokens → Create Token*, modèle personnalisé avec le droit
   **Account · Cloudflare Pages · Edit**. Noter aussi l'**Account ID** (affiché dans le tableau de bord).
3. Dans le dépôt GitHub : *Settings → Secrets and variables → Actions*, ajouter deux secrets :
   `CLOUDFLARE_API_TOKEN` et `CLOUDFLARE_ACCOUNT_ID`.
4. Onglet *Actions* → « Analyses et site » → *Run workflow*. Ce premier lancement crée le site (adresse en `….pages.dev`)
   et dure environ 30 minutes (tout l'historique est téléchargé). Ensuite, GitHub relance tout seul.

Sans les secrets Cloudflare, les analyses tournent quand même, mais le site n'est pas mis en ligne.

---

## 5. Rythme des analyses (depuis le 19/11/2026)

- **Fenêtre glissante de 8 jours.** Chaque lancement analyse les matchs d'aujourd'hui jusqu'à J+8 : le 19, du 19
  au 27 ; le 20, du 20 au 28, etc. L'appli avance journée par journée dans le calendrier jusqu'à couvrir les 8 jours,
  même quand un championnat joue trois journées en une semaine (fêtes de fin d'année).
- **Rythme des relances (depuis le 22/11/2026, heure du Cameroun = UTC+1)** : du lundi au vendredi à 0 h 05, 6 h 05,
  12 h 05, 18 h 05, 21 h 05 et 23 h 05 (les deux du soir pour les coupes d'Europe de 18 h 45 et 21 h) ; le samedi et
  le dimanche toutes les heures.
- **Qui lance le calcul :** un minuteur Cloudflare gratuit, `probalis-horloge` (dossier `cloudflare/horloge/`), qui
  appuie sur le bouton « Run workflow » de `.github/workflows/build.yml` aux heures ci-dessus. L'horloge de GitHub
  (`schedule`) a été retirée : sur ce dépôt, elle n'a lancé qu'un calcul sur 9 prévus (22/11/2026). Le minuteur a
  besoin d'une clé GitHub (secret `GITHUB_TOKEN` dans Cloudflare, droit « Actions : lecture et écriture » sur
  `Probalis/Probalis` seulement) ; si elle expire, plus rien ne se lance tout seul (voir `cloudflare/horloge/README.md`).
- **Pendant un match :** le score en direct de TheSportsDB (gratuit, dans les journées) sert à régler tout de suite
  les paris et verdicts déjà joués d'avance (voir `probalis/site/history.py`).
- **À chaque relance :**
  - les matchs déjà commencés ou terminés disparaissent des listes ;
  - les résultats déjà connus, **y compris ceux du jour même**, mettent à jour la force des équipes qui viennent de
    jouer. Les fichiers football-data.co.uk n'étant complétés qu'environ deux fois par semaine, les derniers scores
    sont repris de TheSportsDB (testé : 95 résultats sur 95 identiques au fichier officiel) ;
  - les changements d'horaire et les reports sont pris en compte ;
  - les nouvelles cotes sont reprises dès que football-data.co.uk les publie.
- **Pas de « tendance du jour » :** sur 14 320 matchs, les premiers résultats d'une journée n'annoncent rien pour
  les matchs suivants (voir `docs/05-fiabilite.md`). Un résultat compte seulement pour les deux équipes qui ont joué.
- **Limite des cotes gratuites :** le fichier de cotes de football-data.co.uk n'est mis à jour que le mardi et le
  vendredi. Entre deux, les chances des championnats calés sur les cotes bougent peu. The Odds API (clé gratuite,
  500 crédits par mois) est réservée aux coupes d'Europe et aux autres compétitions sans cotes : ses cotes sont
  relues au plus toutes les 12 h la veille et le jour du match. Suivre aussi les grands championnats en continu
  demanderait une offre payante.
- **Coût : 0 $.** Un lancement mesuré le 19/11/2026 : 3 minutes de calcul (27 appels à TheSportsDB, limité à un
  appel toutes les 6,5 secondes), soit environ 5 minutes avec l'installation et la mise en ligne. Depuis le
  22/11/2026 : 78 lancements par semaine (environ 340 par mois), 1 à 4 minutes chacun avec les données gardées.
  Illimité pour un dépôt public ; en privé, en général sous les 2 000 minutes gratuites. Côté Cloudflare, environ
  340 mises en ligne par mois (limite gratuite : 500).
