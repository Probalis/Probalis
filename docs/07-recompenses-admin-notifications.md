# 07 · Récompenses, parrainage, administration, notifications et e-mails par Gmail

Ce guide accompagne la mise à jour « récompenses ». Tu n'as rien à programmer : il faut installer un petit
programme Google (5 minutes), puis enregistrer quelques réglages secrets dans Supabase et GitHub.

> Règle d'or, toujours : **aucun secret dans le code**. Les mots de passe et adresses secrètes vont dans les
> « secrets » de Supabase et de GitHub, et c'est **toi** qui les tapes.

---

## 1. Ce qui change dans l'appli

- **Bouton « Contacter +237 670375810 »** à la place du bouton Payer : il ouvre WhatsApp avec un message déjà
  écrit (formule choisie, prix, nom et e-mail du compte). Le jour où le paiement en ligne sera branché, il suffira
  de mettre la variable `PROBALIS_PAYMENTS` à `online` pour retrouver le bouton Payer.
- **Onglet « Récompenses »** dans Mon compte : les cadeaux et analyses offertes à activer, le lien d'invitation à
  partager (WhatsApp, copier, partager), l'historique.
- **Parrainage** : chaque membre a un lien court `https://probalis.pages.dev/i/CODE`. Le parrain gagne des
  **analyses de match** (jamais du Premium) ; l'ami en reçoit aussi à son arrivée.
- **Cadeaux de l'administrateur** : Premium (une des 5 formules) ou analyses de match. Le membre reçoit un e-mail
  avec le bouton « Activer la récompense », puis active son cadeau dans l'onglet Récompenses.
- **Notifications** (à activer par chaque membre dans Mon compte) : les paris du jour sont prêts (une fois par
  jour au plus), un cadeau ou une récompense est arrivé, ton Premium est activé, et depuis le 04/12/2026 les
  **alertes des équipes suivies** (partie 8). Depuis le 05/12/2026 : rappel « Ton Premium se termine » 3 jours
  avant puis le dernier jour, et des notifications dessinées, sans emoji (partie 8, « Présentation »).
- **Hors connexion**, l'appli affiche un écran « Pas de connexion » au lieu de pages dépassées.
- **Cartes de partage** : un lien Probalis collé dans WhatsApp montre une belle image (accueil ou invitation).

## 2. Le barème du parrainage (réglable dans l'administration)

| Action de l'ami | Le parrain gagne |
|---|---|
| Il crée son compte avec le lien (dans les 7 jours) | **+2** analyses |
| Il utilise Probalis **3 jours** différents | **+3** analyses |
| Il achète un pass Premium | **+4** (7 jours), **+5** (30 jours), **+6** (3 mois), **+8** (6 mois), **+10** (1 an) |

L'ami reçoit **+2** analyses en bienvenue. Un parrain gagne au plus **10** analyses par mois. Un compte ne peut
utiliser qu'un seul code, jamais le sien, et seulement dans ses 3 premiers jours. Une analyse offerte ouvre un match
au choix (en plus de l'analyse gratuite du jour).

## 3. E-mails par Gmail (Google Apps Script)

Le programme `probalis/site/emails/gmail_script.js` envoie les e-mails depuis ton adresse Gmail (environ 100 par
jour, gratuit). Il ne lit pas ta boîte mail.

1. **Invente un long mot de passe** pour Probalis (au moins 24 caractères, lettres et chiffres). Pour en fabriquer
   un, lance dans PowerShell :

   ```powershell
   -join ((48..57) + (65..90) + (97..122) | Get-Random -Count 32 | ForEach-Object { [char]$_ })
   ```

   Garde-le pour toi : il sert aux étapes 3 et 6, et dans la partie 4.
2. Connecté au compte Gmail qui enverra les e-mails, ouvre **script.google.com** → **Nouveau projet**. Efface tout
   le contenu, colle tout le fichier `gmail_script.js`, puis **Enregistrer** (nomme le projet « Probalis e-mails »).
3. **Paramètres du projet** (roue dentée à gauche) → **Propriétés du script** → **Ajouter une propriété** :
   nom `SECRET`, valeur = ton mot de passe de l'étape 1 → **Enregistrer**.
4. Reviens à l'éditeur, choisis la fonction **testEnvoi** en haut, puis **Exécuter**. Google demande ton accord
   pour « envoyer des e-mails en ton nom » : accepte (c'est toi qui décides). Tu reçois un e-mail de test.
5. **Déployer** → **Nouveau déploiement** → type **Application Web** :
   - *Exécuter en tant que* : **Moi** ;
   - *Qui a accès* : **Tout le monde** (le mot de passe protège l'envoi) ;
   - **Déployer**, puis copie l'**URL de l'application Web** (elle finit par `/exec`).
6. Tu as maintenant deux valeurs : l'adresse `/exec` (`GMAIL_SCRIPT_URL`) et le mot de passe
   (`GMAIL_SCRIPT_SECRET`). Elles vont dans Supabase et GitHub (parties 4 et 5).

> Si tu changes un jour le programme, fais **Déployer → Gérer les déploiements → Modifier → Nouvelle version** :
> l'adresse `/exec` reste la même.

## 4. Les secrets de Supabase

Dans Supabase : **Edge Functions** → **Secrets** (ou **Project Settings → Edge Functions**), puis **Add new
secret** pour chacun :

| Nom | Valeur |
|---|---|
| `GMAIL_SCRIPT_URL` | l'adresse `/exec` de la partie 3 |
| `GMAIL_SCRIPT_SECRET` | le mot de passe de la partie 3 |
| `ADMIN_EMAILS` | ton adresse Google de connexion à Probalis (plusieurs adresses : séparées par des virgules) |
| `SITE_URL` | `https://probalis.pages.dev` (ou ton futur domaine) |
| `CONTACT_EMAIL` | `probalis-support@googlegroups.com` |

Les clés des notifications sont créées toutes seules au premier usage et gardées dans la base : rien à faire.

## 5. Le travail du matin (plus de secrets GitHub à poser)

Depuis le 22/12/2026, plus aucun e-mail quotidien : la tâche GitHub « E-mails du jour » est retirée, et il n'y a plus
de secret à poser dans GitHub pour elle. Chaque matin, au premier passage entre 9 h 05 et 13 h UTC (10 h 05 – 14 h au
Cameroun ; jamais le soir), la
fonction `alerts` (appelée par la base au moins tous les quarts d'heure) fait le travail du matin, une seule fois par
jour (marque `al:morning:<jour>` dans `app_secrets`) :

1. les cadeaux jamais ouverts passent en « expirés » ;
2. les récompenses du parrainage pas encore annoncées le sont ;
3. la notification « Les analyses du jour sont prêtes » part aux téléphones abonnés (sauf pour qui l'a éteinte), avec
   les textes de `/data/today.json`, écrits à chaque construction du site (`probalis/site/today.py`) : nombre de
   matchs du jour et l'affiche « À la une ». Si ce fichier n'est pas celui du jour (construction en panne), elle ne
   part pas ;
4. le rappel « Ton Premium se termine » (3 jours avant, puis le dernier jour).

La fonction `notify` fait le même travail à la main (avec la clé secrète), pour un essai.

## 6. Probalis Office (l'appli de l'administrateur)

Il y a deux applis : **Probalis** pour les membres, et **Probalis Office** pour toi. Office vit à part, à l'adresse
**https://probalis.pages.dev/office/** : aucun lien public n'y mène, les moteurs de recherche ne la voient pas, et
elle a son propre nom et son icône (le P doré au lieu de vert).

1. Une fois `ADMIN_EMAILS` enregistré et la mise à jour en ligne, ouvre **https://probalis.pages.dev/office/** et
   touche **Se connecter avec Google** avec cette adresse. Tu reviens directement dans Office.
   Ensuite, un lien « Ouvrir Probalis Office » apparaît aussi dans ton onglet Mon compte (et chez toi seulement).
   - **Installer Office** : sur Android ou sur ordinateur (Chrome, Edge), le bouton ⬇ en haut d'Office l'installe.
     Sur iPhone : Safari → bouton Partager → **Sur l'écran d'accueil**. L'icône dorée « Office » se range à côté
     de l'icône verte de Probalis.
   - Un compte qui n'est pas dans `ADMIN_EMAILS` voit « Ce compte n'a pas accès » et peut changer de compte.
2. **Tableau de bord** : membres, actifs, Premium, notifications, parrainages, paiements, inscriptions des 14 derniers
   jours. Un clic sur un chiffre ouvre la liste qui va avec.
3. **Membres** : cherche par nom, e-mail ou code. Le bouton **⋮** d'un membre propose :
   - **Offrir le Premium** (7 jours, 30 jours, 3 mois, 6 mois, 1 an) ou **Offrir des analyses** ; un petit mot est
     possible. Si l'e-mail ne part pas, la fenêtre donne le lien du cadeau à envoyer sur WhatsApp ;
   - **Paiement WhatsApp reçu** : choisis la formule, la monnaie et le montant reçu. Le Premium s'active tout de
     suite, le reçu part par e-mail et le parrain reçoit ses analyses ;
   - **Voir la fiche**, **Arrêter le Premium**.
4. **Récompenses** : renvoyer un cadeau (nouveau lien, l'ancien ne marche plus) ou annuler une récompense.
5. **E-mails** : la liste des envois et un bouton pour t'envoyer un e-mail de test.
6. **Journal** : tout ce qui a été fait depuis Office.
7. **Réglages** : le barème du parrainage, et une **annonce** par notification à tous les téléphones abonnés.

> Seules les adresses de `ADMIN_EMAILS` passent : le serveur vérifie à chaque action. La page elle-même ne
> contient aucune donnée.

## 7. Essayer sans rien brancher

Tant que Supabase n'est pas branché sur le site (mode démo), tout s'essaie sur le téléphone : onglet Récompenses
avec un cadeau d'exemple, analyses offertes, et Probalis Office (`/office/`) avec de **faux membres** (rien n'est
envoyé ni enregistré).

## 8. Alertes des équipes suivies (mise à niveau 5, 04/12/2026)

**Ce que reçoit le membre**, sur chaque téléphone abonné aux notifications, pour les équipes qu'il suit (bouton
« Suivre » de la fiche) : 1 h avant le match, coup d'envoi, chaque but, chaque carton rouge et la fin du match. En
Premium, en plus : le pari le plus sûr dans l'alerte d'avant-match, « déjà validé » ou « déjà perdu » quand un but
règle un pari du match, et le bilan des paris du match à la fin (sur le score à 90 minutes ; corners et cartons
réglés plus tard). Réglage « Alertes de mes équipes » dans Mon compte (colonne `profiles.push_teams`, allumé par
défaut). Toucher l'alerte ouvre la fiche du match (onglet « Match » pendant le match). Les alertes d'un même match
se remplacent l'une l'autre au lieu de s'empiler. Seulement les matchs reliés à ESPN (23 compétitions sur 25).

**Présentation (refaite le 05/12/2026, sur le modèle de Scouter, sans aucun emoji)**

| Moment | Titre | Texte (exemple, Premium) |
|---|---|---|
| 1 h avant | Coup d'envoi dans 1 h | Arsenal – Manchester City · Premier League<br>Le plus sûr : Plus de 1,5 buts ? OUI · 72 % |
| Coup d'envoi | C'est parti | Arsenal 0-0 Manchester City |
| But | But pour Manchester City (ou « Égalisation pour… ») | Arsenal 0-1 Manchester City · Erling Haaland 34'<br>« Manchester City marque ? OUI » : déjà validé |
| Carton rouge | Carton rouge pour Sunderland | Sunderland 0-0 Tottenham Hotspur · Thomas Meunier 12' |
| Mi-temps (nouveau) | Mi-temps | Arsenal 1-1 Manchester City<br>Paris du match : 2 déjà validés, 1 encore en jeu |
| Fin du match | Fin du match | Arsenal 2-2 Manchester City<br>Paris du match : 2 gagnés sur 2 · corners et cartons réglés plus tard |
| Analyses du jour | Les analyses du jour sont prêtes | &lt;nombre&gt; matchs analysés aujourd'hui · À la une : &lt;grand match&gt; |
| Fin du Premium (nouveau) | Ton Premium se termine dans 3 jours / Dernier jour de ton Premium | Il reste jusqu'au &lt;date&gt;. Prolonge-le depuis la page Premium. |
| Cadeau | Un cadeau t'attend | Pass Premium 30 jours · touche pour l'activer. |

En gratuit, la 2e ligne (paris) n'apparaît pas ; avant le match elle devient « L'analyse du match est prête. ».

- **Icônes dessinées** (`probalis/site/notif_icons.py`) : une petite icône blanche pour la barre du téléphone
  (horloge, sifflet, ballon, carton, pause, drapeau, barres, étoile, cadeau, coche) et une grande icône. Pour un
  match, la grande icône est le **logo du club** avec une pastille en bas à droite (vert pour le coup d'envoi et
  les buts, rouge pour le carton, gris pour la mi-temps, bleu nuit pour 1 h avant et la fin) : le club qui marque
  ou prend le carton, sinon l'équipe suivie. Sans logo : un rond de couleur avec le dessin. Les icônes fixes se
  refont avec `python brand/notifs.py` (fichiers `brand/png/badge-*.png` et `notif-*.png`, copiés dans `/icons/`) ;
  les logos avec pastille sont faits pendant la construction (`/logos/<nom>-n1-<type>.png`).
- **Bouton « Couper ce match »** (sauf à la fin du match) : le téléphone demande à la fonction `alerts` de ne plus
  lui envoyer ce match (marque `al:mute:<match>:<abonnement>` dans `app_secrets`, effacée après 3 jours). L'équipe
  reste suivie.
- **Une seule notification par match** (remplacée à chaque nouvelle), qui ne reste en attente que le temps utile :
  1 h avant le match, 15 min pendant, 6 h pour la fin ; urgence haute pendant le match.
- **Selon le téléphone** : Android montre tout. iPhone (appli sur l'écran d'accueil) : titre et texte seulement,
  avec l'icône de Probalis, sans logo ni bouton. Mac : bouton sous « Options ». Firefox : pas de bouton.
- **Rappel de fin de Premium** : 3 jours avant puis le dernier jour, seulement si le membre a gardé « Rappel avant
  la fin du Premium » (dans la carte des notifications de Mon compte, colonne `email_reminders`). Il part avec le
  travail du matin (partie 5).
- **Pas encore possible** : « coupon gagné / perdu » (les coupons ne sont pas encore enregistrés dans le compte).

**Comment ça marche**

- À chaque construction, le site écrit `data/alerts.json` (matchs de 4 h avant à 30 h après, avec leurs paris du
  match) dans le dossier protégé. Le gardien (`probalis/site/guard.js`) ne le donne qu'à la clé secrète du projet
  (même pas à un compte Premium).
- Chaque minute, la base elle-même (extensions `pg_cron` et `pg_net`, fonction SQL `alerts_tick`) appelle la
  fonction **`alerts`** avec la clé `alerts_key`, tirée au hasard dans la base (table `app_secrets`) : aucune clé à
  poser à la main. Quand aucun match n'est à suivre, la fonction note dans `alerts_next` quand revenir (15 min au
  plus) et la base ne l'appelle pas d'ici là.
- La fonction lit le direct sur notre relais `/live/ev/` (ESPN, gardé 30 s), repère ce qui est nouveau, et
  n'envoie chaque alerte qu'une fois (marques `al:…` dans `app_secrets`, effacées après 3 jours). Pas de vieille
  nouvelle : un but vu plus de 8 minutes de jeu après coup est noté sans alerte, « c'est parti » s'arrête à la
  10e minute, la fin du match à 2 h 30 après le coup d'envoi.
- Le calcul est dans `supabase/functions/alerts/core.mjs`, testé avec Node (`core.test.mjs`, lancé aussi par
  `tests/test_alerts.py`). Coût : au plus un appel par minute pendant les matchs (offre gratuite : 500 000 par mois).

**Mise en marche (une fois, depuis le PC relié à Supabase, avec l'accord du porteur du projet)**

```
npx supabase@3.2.0 db query --remote --yes -f supabase/migrations/20261204120000_alertes_equipes.sql
npx supabase@3.2.0 functions deploy alerts --use-api --no-verify-jwt
```

Puis donner à la base l'adresse de la fonction (elle n'est pas dans le dépôt, qui est public) : dans le SQL Editor
de Supabase, ou avec `db query --remote --yes` :

```sql
insert into public.app_secrets (key, value)
values ('alerts_url', jsonb_build_object('u', 'https://<référence du projet>.supabase.co/functions/v1/alerts'))
on conflict (key) do update set value = excluded.value;
```

**Vérifier** : essai sans rien envoyer, puis lire la réponse (quelques secondes plus tard) :

```sql
select net.http_post(
  url := (select value->>'u' from public.app_secrets where key = 'alerts_url'),
  headers := jsonb_build_object('Content-Type', 'application/json',
                                'x-probalis-key', (select value->>'k' from public.app_secrets where key = 'alerts_key')),
  body := '{"dry": true}'::jsonb);
select status_code, content from net._http_response order by id desc limit 1;
select status, start_time from cron.job_run_details order by start_time desc limit 5;
```

**Arrêter** : `select cron.unschedule('probalis-alertes');` (les membres ne reçoivent plus d'alertes ; le reste
de l'appli ne change pas).
