"""Textes du site vitrine (page d'accueil publique), en français et en anglais.

Règles : tutoiement, mots de parieur, aucun gain promis, jamais « 100 % », bookmakers jamais nommés.
Les clés finissant par « _html » contiennent un peu de HTML écrit ici (jamais de texte venu de l'extérieur).
"""
from __future__ import annotations

from ..basket.leagues import LEAGUES as BK_LEAGUES
from ..football.leagues import LEAGUES

N = len(LEAGUES)  # compétitions de foot suivies (53 le 04/12/2026, 96 puis 182 le 24/12/2026)
NB = len(BK_LEAGUES)  # basket (23/12/2026) : NBA, EuroLeague, EuroCup, NCAA

SITE = {
    "fr": {
        "title": "Probalis · La vraie chance de chaque pari de foot et de basket",
        "description": f"Probalis calcule la vraie chance de chaque pari de foot ({N} compétitions) et de basket ({NB} compétitions) "
                       "et te la dit en mots simples, "
                       "pour la comparer à la cote de ton bookmaker. Gratuit, sans promesse de gain.",
        "og_locale": "fr_FR",
        "skip": "Aller au contenu",
        "nav_label": "Sur cette page",
        "nav_tour": "L'appli", "nav_proof": "Les résultats", "nav_price": "Prix", "nav_install": "Installer",
        "open_app": "Ouvrir l'appli", "get_app": "Télécharger",
        "get_android": "Le fichier de l'appli (APK), installé en 1 minute.", "get_ios": "L'appli sur ton écran d'accueil, en plein écran.",
        "get_desk_h": "Ordinateur", "get_desk": "Windows : un vrai programme, dans sa propre fenêtre.", "get_btn": "Télécharger",
        "other_lang_label": "English version", "other_lang_short": "EN",
        "lang_banner": "Probalis is also available in English.", "lang_banner_link": "Read in English",
        "close": "Fermer",

        "hero_kicker": "La science du pari",
        "hero_h1_html": "«&nbsp;8&nbsp;fois sur&nbsp;10&nbsp;», <span>vraiment</span> 8&nbsp;fois sur&nbsp;10.",
        "hero_lead": f"Probalis calcule la vraie chance de chaque pari de foot et de basket, sur {N + NB} compétitions, et te la dit "
                     "en mots simples. "
                     "Tu la compares à la cote de ton bookmaker avant de remplir ton coupon.",
        "hero_cta": "Télécharger l'appli",
        "hero_cta2": "Voir comment ça marche",
        "hero_trust": "Gratuit avec un compte (Google ou e-mail) · Android, iPhone et ordinateur · 18+",
        "chip_chance": "Chance calculée", "chip_chance_v": "≈ 8 fois sur 10",
        "chip_weak": "Ticket scanné", "chip_weak_v": "Maillon faible repéré",
        "shot_alt_bets": "L'onglet Paris de Probalis : les paris les plus sûrs du jour, avec leur chance et leur cote juste",
        "shot_alt_match": "L'analyse d'un match dans Probalis : les paris du match, OUI ou NON, avec leur chance et leur cote estimée",
        "shot_alt_ticket": "Le constructeur de coupons de Probalis : chance du ticket et maillon faible",
        "shot_alt_matches": "L'onglet Matchs de Probalis : notre forme des 7 derniers jours, le prochain match et les paris du jour",
        "shot_alt_history": "L'historique public de Probalis : les listes enregistrées avant les matchs",
        "shot_alt_live": "Le match en direct dans Probalis : temps forts, statistiques et compositions",

        "proof_h2": "On a vérifié sur une saison entière.",
        "proof_lead": "Saison {season}, {n} matchs de {leagues} championnats. Chaque semaine, le modèle ne connaissait que les matchs déjà "
                      "joués, exactement comme en vrai. Résultat : ce qu'il annonce, c'est ce qui arrive.",
        "proof_announced": "Annoncé", "proof_real": "Réel",
        "proof_n": "{n} paris", "proof_coupon": "Coupons à cote ≈ 2",
        "proof_note": "Avoir raison sur la chance ne veut pas dire gagner de l'argent : le bookmaker garde une marge sur chaque cote. "
                      "À ses cotes estimées, les paris des trois niveaux auraient perdu entre {lo} et {hi} des mises. On préfère te le dire.",
        "proof_note_link": "Comprendre la marge",
        "proof_caption": "Chance annoncée et réussite réelle, saison {season}",

        "carnet_h2": "La liste du jour est enregistrée avant le premier match.",
        "carnet_lead": "Chaque jour, les paris du jour sont figés, puis réglés tout seuls : pendant le match dès qu'un pari "
                       "est déjà gagné ou perdu, sinon avec le score final. "
                       "Rien n'est effacé, même les jours perdus.",
        "carnet_title": "Paris du jour",
        "carnet_saved": "Enregistré le",
        "carnet_locked": "Visible avec un compte gratuit",
        "carnet_more": "+ {n} autres paris et {c} coupons dans l'appli",
        "carnet_more_parts": ("autre pari", "autres paris", "coupon", "coupons", " et ", " dans l'appli"),
        "carnet_cta": "Voir les paris du jour",
        "carnet_history": "Voir tout l'historique",
        "carnet_empty": "Pas de liste aujourd'hui : trop peu de matchs fiables. Les paris reviennent dès qu'il y a de quoi faire.",
        "carnet_record": "Historique public depuis le {since} : {won} paris passés sur {n} réglés.",
        "carnet_record_early": "Historique public depuis le {since} : encore trop tôt pour juger, tout s'affichera ici, gagné comme perdu.",
        "res_won": "Gagné", "res_lost": "Perdu", "res_void": "Remboursé", "res_wait": "En attente",

        "tour_h2": "Tout ce qu'il faut savoir avant de remplir un coupon.",
        "tour_note": "Vraies captures de l'appli, prises le {day} : de vrais matchs et leurs vraies analyses.",
        "tour_note_plain": "Vraies captures de l'appli : de vrais matchs et leurs vraies analyses.",
        "tour": [
            {"tab": "Onglet Matchs", "shot": "matches",
             "h3": "Ta journée en un coup d'œil",
             "p": "En haut, notre forme des 7 derniers jours : un point par pari, gagné ou perdu, rien de caché. Puis le prochain "
                  "match et son compte à rebours, les paris du jour en tickets, et tous les matchs d'aujourd'hui et des 8 jours "
                  "qui viennent, rangés par championnat, avec la moyenne des cotes des bookmakers. Touche la cloche d'un match : "
                  "ton téléphone te prévient des buts, des cartons rouges, et dès qu'un pari du match est validé."},
            {"tab": "Onglet Matchs · Analyse", "shot": "match",
             "h3": "Chaque match, décortiqué",
             "p": "En premier, au plus 3 paris par match, de types différents et à une cote d'au moins 1,30 (« Plus de 2,5 buts ? OUI, "
                  "64 % »), le plus sûr mis en avant. Puis les chances de chaque équipe, « Le mot de Probalis » (le meilleur angle, le "
                  "risque principal et ce qu'il vaut mieux éviter) et les raisons chiffrées du calcul. Plus de 90 paris par match, corners et cartons compris quand les chiffres existent, chacun avec "
                  "sa chance en mots simples et sa cote juste, un onglet « Cotes » pour savoir si la cote de ton bookmaker est un "
                  "bon prix. Et pour tout le monde : la forme des deux équipes, comparées en barres, et leurs derniers face-à-face. "
                  "En coupe, pour un match retour : le score de l'aller et ce qu'il faut à chaque équipe pour se qualifier. "
                  "Touche « Suivre » sous une équipe : ses matchs passent en haut de la liste, sur tous tes appareils."},
            {"tab": "Onglet Matchs · Match", "shot": "live",
             "h3": "Le match en direct",
             "p": "Minute et score sur la liste des matchs. Dans la fiche, l'onglet « Match » : les temps forts (buts, cartons, "
                  "remplacements), les statistiques des deux équipes face à face et les compositions, mis à jour chaque minute. "
                  "Gratuit pour tout le monde. En Premium, la chance de chaque pari du match est recalculée chaque minute selon "
                  "le score et la minute. Exemple réel, Arsenal – Manchester City : « Plus de 1,5 buts » à 72 % avant le match, "
                  "86 % si un but tombe à la 20e, « Déjà validé » au deuxième. Et les paris sur les corners et les cartons sont jugés environ 2 h après le match."},
            {"tab": "Onglet Paris", "shot": "bets",
             "h3": "Les plus sûrs du jour, en trois niveaux",
             "p": "Prudent, Équilibré ou Audacieux : chaque jour, les paris les plus probables de chaque niveau (5, jusqu'à 15 les jours chargés), sur des marchés "
                  "que tous les bookmakers proposent. Tu ne joues que les buts, ou le résultat ? Un filtre te donne les plus sûrs "
                  "de ce type. Plus trois coupons tout prêts, à cote 2, 3 et 5. Pareil pour le basket."},
            {"tab": "Onglet Ticket", "shot": "ticket",
             "h3": "Ton coupon, passé au scanner",
             "p": "Ajoute tes matchs : Probalis calcule la vraie chance que ton ticket passe, repère le maillon faible et te propose "
                  "un remplaçant. Entre la cote de ton bookmaker : tu sais tout de suite si elle vaut le coup. Ou laisse le "
                  "générateur faire ton coupon : aujourd'hui, demain, sur 3 ou 7 jours ou aux dates de ton choix, avec le nombre "
                  "de matchs ou la cote que tu veux, et seulement tes compétitions ou tes types de pari si tu le souhaites. "
                  "Tu l'as joué ? Garde-le dans ton carnet, et modifie-le tant qu'il est en cours : il se règle tout seul avec "
                  "les vrais scores. Chaque mois, tu vois ce que tu as dépensé, ce que tu as récupéré et ton bénéfice, avec un budget "
                  "à ne pas dépasser."},
            {"tab": "Onglet Historique", "shot": "history",
             "h3": "Nos résultats, sans maquillage",
             "p": "Les analyses et les listes sont enregistrées avant les matchs, puis jugées pendant le match dès que c'est joué, "
                  "sinon avec le score final. Hier, avant-hier, "
                  "la semaine : tu vois chaque verdict juste ou faux, les jours gagnés comme les jours perdus. Et la réussite "
                  "des paris du jour sur hier, 7 jours, 30 jours ou depuis le début."},
        ],

        "odds_h2": "Ta cote cache une chance. Tape-la.",
        "odds_lead": "Chaque cote dit combien de fois un pari doit passer pour que tu ne perdes pas d'argent. "
                     "Essaie avec la cote de ton bookmaker.",
        "odds_label": "Cote de ton bookmaker",
        "odds_examples": "Exemples",
        "odds_need": "Pour ne pas perdre d'argent, ce pari doit passer",
        "odds_need_pct": "au moins {p} fois sur 100",
        "odds_times10": "≈ {n} fois sur 10", "odds_times100": "≈ {n} fois sur 100",
        "odds_margin": "Mais le bookmaker garde une marge (environ 5 %) : d'après sa propre cote, la vraie chance tourne plutôt "
                       "autour de {f}. C'est pour ça qu'à long terme, la maison gagne.",
        "odds_cta": "Dans Probalis, compare avec la chance calculée de chaque pari.",
        "odds_cta_link": "Voir les paris du jour",
        "odds_error": "Entre une cote entre 1,01 et 100, par exemple 1,50.",

        "honest_h2": "Ce qu'on ne te promettra jamais.",
        "honest_lead": "Aucun site ne peut te faire gagner à coup sûr. Probalis te donne des chances justes ; le bookmaker, lui, paie un "
                       "peu moins que ce qu'il devrait. Voici le test complet de la saison {season}, à ses cotes estimées "
                       "(cote juste moins 5 %).",
        "honest_caption": "Test sur la saison {season} : chaque pari misé à la cote estimée du bookmaker",
        "th_list": "Liste", "th_announced": "Chance annoncée", "th_real": "Réussite réelle", "th_roi": "Gain ou perte",
        "coupon_row": "Coupon cote ≈ {n}",
        "promises": [
            ("Jamais « 100 % »", "Rien n'est certain dans le foot. Même un pari à 90 % perd 1 fois sur 10."),
            ("Jamais « gain garanti »", "Pas d'étiquette « pari en or », pas de « coup sûr ». Juste des chances, bien calculées."),
            ("Toujours la liste d'avant-match", "Elle est figée avant le premier match, puis réglée avec le score. Gagné ou perdu, elle reste."),
        ],
        "responsible_html": "Le jeu d'argent peut créer une dépendance. Fixe-toi une limite et ne mise jamais l'argent du loyer, de la "
                            "nourriture ou de l'école. <b>Interdit aux moins de 18 ans.</b>",
        "responsible_link": "Jeu responsable",

        "comp_h2": f"{N} compétitions suivies.",
        "comp_lead": "Les grands championnats et leurs divisions inférieures, l'Écosse, la Grèce, le Brésil, l'Argentine, la MLS, "
                     "la Liga MX et la Ligue saoudienne, l'Autriche, la Suisse, les pays nordiques, la Pologne, la Roumanie, "
                     "la Russie, le Japon, la Chine, la Corée, l'Australie, toute l'Amérique du Sud et l'Amérique centrale, "
                     "l'Inde, 14 championnats africains (Cameroun, Nigeria, Maroc, Sénégal, Côte d'Ivoire, Égypte…), les 3es divisions (3. Liga, National, Serie C, Primera Federación…), les coupes "
                     "d'Europe, toutes les coupes et supercoupes de ces pays (FA Cup, Coupe du Roi saoudienne, Coupe du Brésil…), les Ligues des champions d'Asie et d'Afrique, la Copa Libertadores "
                     "et le football féminin. Les paris du jour gardent seulement les matchs les plus fiables : le football "
                     "féminin, le football africain et les matchs de coupe face à un club amateur ont leur analyse, mais "
                     "n'entrent pas dans les listes. Nouveau : le basket, avec la NBA, l'EuroLeague, l'EuroCup et la NCAA "
                     "(universités américaines) : vainqueur, handicap, total de points, points de chaque équipe, "
                     "1re mi-temps. Comme au foot : les paris du jour en trois niveaux, les coupons et l'historique public.",

        "price_h2": "Gratuit pour commencer. Premium pour tout voir.",
        "price_cur_label": "Monnaie",
        "free_name": "Gratuit", "free_price": "0", "free_unit": "avec un compte gratuit",
        "free_items": ["1 analyse complète par jour, sur le match de ton choix", "Le n° 1 de chaque liste du jour",
                       "Ton coupon analysé jusqu'à 3 matchs", "La forme et les face-à-face de chaque match",
                       "Les alertes de tes matchs, équipes et championnats", "Tout l'historique", "Ton carnet de paris : tes coupons joués, modifiables, réglés tout seuls, ton bilan du mois et ton budget",
                       "Des analyses en plus quand tu invites tes amis", "Quelques pubs"],
        "free_cta": "Créer mon compte gratuit",
        "prem_name": "Premium", "prem_from": "Dès", "prem_from_unit": "pour 1 jour",
        "passes_label": "Les 6 durées du pass Premium",
        "pass_names": {"day": "1 jour", "week": "7 jours", "month": "30 jours", "quarter": "3 mois", "half": "6 mois", "year": "1 an"},
        "pass_best": "Le plus avantageux",
        "save_note": "Remises calculées par jour, par rapport au pass 30 jours.",
        "prem_items": ["Tous les matchs, avec le mot de Probalis et leurs paris du match (OUI / NON), recalculés en direct",
                       "Tous les paris de chaque niveau et les coupons du jour",
                       "Ton coupon analysé, nombre de matchs illimité", "Le générateur de coupons, sur un ou plusieurs jours",
                       "« Pari validé » sur ton téléphone, pour tous les matchs", "Sans pub"],
        "prem_note": "Pass sans abonnement : tu paies une fois, rien ne se renouvelle tout seul. "
                     "Paiement par mobile money (Orange Money, MTN MoMo, Wave…), et essai gratuit de 7 jours dans l'appli.",
        "prem_note_wa": "Pass sans abonnement : tu paies une fois, rien ne se renouvelle tout seul. "
                        "Pour l'instant, le paiement se fait avec nous sur WhatsApp, au {n} : ton pass est activé dès réception.",
        "prem_cta": "Découvrir Premium",

        "inst_h2": "Télécharge l'appli Probalis.",
        "inst_all": "Télécharger : Android (APK), iPhone, ordinateur",
        "inst_lead": "Gratuite, légère et en plein écran, comme les autres applis de ton téléphone. Choisis ton appareil.",
        "inst_prompt_btn": "Installer Probalis",
        "inst_prompt_help": "Une petite fenêtre s'ouvre : touche « Installer ».",
        "inst_android_h": "Sur Android",
        "inst_android": ["Touche le menu ⋮ en haut à droite de Chrome.",
                         "Choisis « Installer l'application » ou « Ajouter à l'écran d'accueil ».",
                         "Probalis apparaît avec tes autres applis."],
        "inst_ios_h": "Sur iPhone",
        "inst_ios": ["Ouvre cette page dans Safari.",
                     "Touche le bouton Partager (le carré avec une flèche vers le haut).",
                     "Choisis « Sur l'écran d'accueil », puis « Ajouter »."],
        "inst_inapp_h": "Ouvre d'abord la page dans ton navigateur",
        "inst_inapp": "Tu es dans le navigateur d'une autre appli (Facebook, Instagram, TikTok…) : il ne peut pas installer Probalis. "
                      "Touche ⋮ ou ··· puis « Ouvrir dans le navigateur ».",
        "inst_copy": "Copier le lien", "inst_copied": "Lien copié : colle-le dans Chrome ou Safari.",
        "inst_desk_h": "Sur ton téléphone",
        "inst_desk": "Scanne ce code avec l'appareil photo de ton téléphone : Probalis s'ouvre, et tu l'installes en deux touches.",
        "inst_desk_install": "Installer aussi sur cet ordinateur",
        "inst_done_h": "C'est fait !",
        "inst_done": "Probalis est sur ton écran d'accueil. Tu peux l'ouvrir comme tes autres applis.",
        "inst_done_open": "Ouvrir maintenant",
        "inst_nothing": "Tu préfères ne rien installer ?",
        "inst_nothing_link": "Utiliser Probalis dans le navigateur",
        "qr_label": "QR code qui ouvre Probalis",

        "faq_h2": "Questions fréquentes",
        # Sources citées dans la FAQ ; The Odds API seulement quand ses cotes sont vraiment utilisées.
        "data_src": "football-data.co.uk, de TheSportsDB, d'ESPN (match en direct, corners et cartons ; résultats et "
                    "cotes de la NBA et de la NCAA) et du site officiel de l'EuroLeague (EuroLeague et EuroCup)",
        "data_src_api": "football-data.co.uk, de TheSportsDB, de The Odds API et de BSD (cotes des coupes, de l'EuroLeague et des matchs absents des fichiers ; match en direct au Maroc, en Tunisie, en Pologne et en Corée du Sud), d'ESPN "
                        "(match en direct, corners et cartons ; résultats et cotes de la NBA et de la NCAA) et du site officiel de "
                        "l'EuroLeague (EuroLeague et EuroCup)",
        "faq": [
            ("Puis-je choisir mes équipes et mes compétitions ?",
             "Oui. À la première ouverture, Probalis te demande tes sports, tes compétitions, tes équipes, ta façon de jouer "
             "et ton budget : ton accueil se range selon tes choix. Tu peux tout refaire dans « Mon compte »."),
            ("Probalis est-il un bookmaker ?",
             "Non. Probalis ne prend aucun pari et ne touche pas à ton argent. Tu joues où tu veux ; on t'aide seulement à choisir "
             "avec de vrais chiffres."),
            ("Est-ce que je vais gagner de l'argent ?",
             "Personne ne peut te le promettre. Nos chances sont justes, mais le bookmaker garde une marge sur chaque cote : à long "
             "terme, parier fait perdre un peu d'argent, même avec de bons chiffres. Probalis t'aide à éviter les mauvais paris et à "
             "miser en connaissant tes vraies chances."),
            ("D'où viennent les chances ?",
             "D'un moteur fait maison qui pèse plusieurs indices : la force de chaque équipe sur trois saisons, les occasions "
             "créées (tirs et tirs cadrés), la forme récente, l'avantage du terrain, puis les cotes moyennes du marché quand elles "
             "existent. Ses réglages sont appris sur la saison 2024/25, puis vérifiés sur 2025/26, une saison qu'il n'avait jamais "
             "vue. Les données viennent de {data_src}."),
            ("C'est quoi, les paris du match ?",
             "Dans chaque match, au plus 3 paris de types différents (résultat, buts, les deux équipes marquent, corners ou "
             "cartons…), choisis parmi ceux qui ont au moins 60 % de chance et une cote d'au moins 1,30 chez le bookmaker : pas "
             "de pari à 1,10 qui ne rapporte presque rien. Le premier est le plus sûr. Sur la saison 2025/26, testée sans que le "
             "moteur l'ait vue, ces paris ont réussi 68 % du temps pour 68 % annoncés, à une cote de 1,41 en moyenne : environ "
             "2 fois sur 3, jamais une certitude. Chaque jour, l'historique montre lesquels sont passés."),
            ("C'est quoi, le mot de Probalis ?",
             "Trois phrases dans chaque fiche, sous les paris du match, tirées des chiffres de l'analyse : le meilleur angle (le plus sûr des paris "
             "du match), le risque principal (la façon la plus probable dont il peut perdre, avec sa chance) et ce qu'il vaut "
             "mieux éviter (le pari tentant qui est presque pile ou face, comme la victoire d'un favori à 48 %). Rien d'inventé : "
             "sur la saison 2025/26, testée sans que le moteur l'ait vue, le risque annoncé est arrivé 29 % du temps pour 29 % "
             "annoncés, et les paris « à éviter » n'ont réussi que 43 % du temps."),
            ("Je peux suivre le match en direct ?",
             "Oui, gratuitement : dans la fiche du match, l'onglet « Match » donne la minute et le score, les temps forts (buts, "
             "cartons, remplacements), les statistiques des deux équipes et les compositions, mis à jour chaque minute. La liste "
             "des matchs montre aussi la minute et le score des matchs en cours. En Premium, la chance de chaque pari du match "
             "est recalculée pendant le match selon le score et la minute (testée minute par minute sur 1 525 matchs de 2026/27). "
             "Les paris sur les corners et les cartons sont jugés environ 2 h après le match."),
            ("Pourquoi jamais 100 % ?",
             "Parce que rien n'est certain dans le foot. Même un pari à 90 % perd 1 fois sur 10 : on préfère te le rappeler."),
            ("C'est quoi, la cote juste ?",
             "C'est la cote qu'un pari mériterait sans marge : 1 divisé par sa chance. Un pari à 80 % a une cote juste de 1,25. "
             "Si ton bookmaker paie moins, c'est sa marge."),
            ("Et sur ordinateur ou tablette ?",
             "Oui, la même appli s'adapte à ton écran. Sur tablette, les onglets passent dans un rail à gauche. Sur ordinateur, "
             "une barre latérale, une recherche d'équipe (« / » pour y aller tout de suite), les matchs en tableau et, à côté, "
             "ton ticket en cours, le pari le plus sûr de chaque niveau et le bilan d'hier. Tu peux aussi l'installer sur ton "
             "ordinateur, comme sur ton téléphone."),
            ("Ça marche avec une petite connexion ?",
             "Oui. L'appli est légère et charge l'essentiel d'abord. Il faut quand même Internet : sans connexion, elle te demande "
             "de te reconnecter, pour ne jamais te montrer une analyse dépassée."),
            ("Comment avoir des analyses en plus, gratuitement ?",
             "Invite tes amis avec ton lien (dans Mon compte → Récompenses). Tu gagnes {signup} analyses de match quand un ami "
             "s'inscrit, {active} de plus quand il utilise Probalis {active_days} jours, et de {buy_min} à {buy_max} s'il prend un pass "
             "Premium. Ton ami reçoit {welcome} analyses à son arrivée. Tu les utilises sur les matchs de ton choix."),
            ("Probalis m'envoie-t-il des notifications ?",
             "Seulement si tu les actives : touche la cloche d'un match, suis une équipe, ou mets un championnat en favori "
             "pour tous ses matchs. Tu reçois : 1 h avant, coup d'envoi, buts, penaltys accordés ou ratés, buts annulés, "
             "cartons rouges, mi-temps et fin du match, avec le logo du club. Avec la cloche, dès qu'un but règle un pari du "
             "match, tu reçois « Pari validé » avec le nom du pari (en Premium, ou si tu as ouvert le match avec ton analyse "
             "gratuite). Et aussi : chaque matin vers 10 h, les analyses du jour avec l'affiche à la une, un message "
             "quand tu reçois un cadeau et un rappel avant la fin de ton Premium. Une seule notification par match, qui se "
             "met à jour, et un bouton « Couper ce match » sur Android et sur ordinateur. Sur iPhone, ajoute d'abord "
             "Probalis à ton écran d'accueil. Tu les coupes quand tu veux, d'un geste. Pas d'e-mails chaque jour : par "
             "e-mail, seulement l'essentiel (bienvenue, achats, cadeaux)."),
            ("Combien coûte Premium ?",
             "Dès {day} pour 1 jour, {month} pour 30 jours, et jusqu'à {year} pour un an : plus le pass est long, "
             "moins le jour coûte cher. Essai gratuit de 7 jours, sans abonnement, et le compte gratuit reste gratuit."),
        ],

        "final_line": "Choisis tes paris avec de vrais chiffres.",
        "foot_tagline": "La science du pari",
        "foot_app": "L'appli", "foot_more": "Probalis", "foot_contact": "Contact",
        "foot_matches": "Matchs du jour", "foot_bets": "Paris du jour", "foot_ticket": "Ticket", "foot_history": "Historique",
        "foot_premium": "Premium",
    },
    "en": {
        "title": "Probalis · The real chance of every football and basketball bet",
        "description": f"Probalis works out the real chance of every football ({N} competitions) and basketball ({NB} competitions) "
                       "bet and says it in plain words, "
                       "so you can compare it with your bookmaker's odds. Free, with no promise of winnings.",
        "og_locale": "en_GB",
        "skip": "Skip to content",
        "nav_label": "On this page",
        "nav_tour": "The app", "nav_proof": "Results", "nav_price": "Pricing", "nav_install": "Install",
        "open_app": "Open the app", "get_app": "Download",
        "get_android": "The app file (APK), installed in 1 minute.", "get_ios": "The app on your home screen, full screen.",
        "get_desk_h": "Computer", "get_desk": "Windows: a real program, in its own window.", "get_btn": "Download",
        "other_lang_label": "Version française", "other_lang_short": "FR",
        "lang_banner": "Probalis existe aussi en français.", "lang_banner_link": "Lire en français",
        "close": "Close",

        "hero_kicker": "The science of betting",
        "hero_h1_html": "“8 in 10” that <span>really</span> means 8&nbsp;in&nbsp;10.",
        "hero_lead": f"Probalis works out the real chance of every football and basketball bet, across {N + NB} competitions, and "
                     "says it in plain words. "
                     "Compare it with your bookmaker's odds before you fill in your slip.",
        "hero_cta": "Get the app",
        "hero_cta2": "See how it works",
        "hero_trust": "Free with an account (Google or e-mail) · Android, iPhone and computer · 18+",
        "chip_chance": "Calculated chance", "chip_chance_v": "≈ 8 in 10",
        "chip_weak": "Slip scanned", "chip_weak_v": "Weakest link found",
        "shot_alt_bets": "The Probalis Bets tab: today's safest bets, with their chance and fair odds",
        "shot_alt_match": "A match analysis in Probalis: the match picks, YES or NO, with their chance and estimated odds",
        "shot_alt_ticket": "The Probalis slip builder: the slip's chance and its weakest link",
        "shot_alt_matches": "The Probalis Matches tab: our form over the last 7 days, the next match and today's bets",
        "shot_alt_history": "The Probalis public history: lists saved before kick-off",
        "shot_alt_live": "The match live in Probalis: key events, stats and line-ups",

        "proof_h2": "We checked it over a whole season.",
        "proof_lead": "Season {season}, {n} matches in {leagues} leagues. Each week, the model only knew the matches already played, "
                      "exactly like in real life. The result: what it announces is what happens.",
        "proof_announced": "Announced", "proof_real": "Actual",
        "proof_n": "{n} bets", "proof_coupon": "Accumulators at odds ≈ 2",
        "proof_note": "Being right about the chance doesn't mean making money: the bookmaker keeps a margin on every price. "
                      "At its estimated odds, the bets of the three levels would have lost between {lo} and {hi} of the stakes. We'd rather tell you.",
        "proof_note_link": "Understand the margin",
        "proof_caption": "Announced chance and actual hit rate, season {season}",

        "carnet_h2": "Today's list is saved before the first kick-off.",
        "carnet_lead": "Every day, the bets of the day are locked, then settled automatically: during the match as soon as "
                       "a bet is already won or lost, otherwise with the final score. "
                       "Nothing is deleted, not even the losing days.",
        "carnet_title": "Today's bets",
        "carnet_saved": "Saved on",
        "carnet_locked": "Visible with a free account",
        "carnet_more": "+ {n} more bets and {c} accumulators in the app",
        "carnet_more_parts": ("more bet", "more bets", "accumulator", "accumulators", " and ", " in the app"),
        "carnet_cta": "See today's bets",
        "carnet_history": "See the full history",
        "carnet_empty": "No list today: too few reliable matches. Bets come back as soon as there's something worth it.",
        "carnet_record": "Public history since {since}: {won} bets won out of {n} settled.",
        "carnet_record_early": "Public history since {since}: too early to judge yet. Everything will show here, wins and losses.",
        "res_won": "Won", "res_lost": "Lost", "res_void": "Void", "res_wait": "Pending",

        "tour_h2": "Everything you need to know before filling in a slip.",
        "tour_note": "Real screenshots of the app, taken on {day}: real matches and their real analyses.",
        "tour_note_plain": "Real screenshots of the app: real matches and their real analyses.",
        "tour": [
            {"tab": "Matches tab", "shot": "matches",
             "h3": "Your day at a glance",
             "p": "At the top, our form over the last 7 days: one dot per bet, won or lost, nothing hidden. Then the next match "
                  "and its countdown, today's bets as tickets, and all of today's matches and the next 8 days, sorted by "
                  "competition, with the bookmakers' average odds. Tap a match's bell: your phone tells you about goals, red "
                  "cards, and as soon as one of its picks is won."},
            {"tab": "Matches tab · Analysis", "shot": "match",
             "h3": "Every match, broken down",
             "p": "First, up to 3 picks per match, of different kinds and at odds of at least 1.30 (“Over 2.5 goals? YES, 64%”), "
                  "the most reliable one up front. Then each team's chances, “Probalis's take” (the best angle, the main risk and what "
                  "to avoid) and the reasons behind the numbers. More than 90 bets per match, corners and cards included when the figures exist, each with its "
                  "chance in plain words and its fair odds, plus an “Odds” tab to see if your bookmaker's price is a good one. "
                  "And for everyone: both teams' form, compared in bars, and their latest head-to-heads. "
                  "In cups, for a second leg: the first-leg score and what each team needs to go through. "
                  "Tap “Follow” under a team: its matches go to the top of the list, on all your devices."},
            {"tab": "Matches tab · Match", "shot": "live",
             "h3": "The match, live",
             "p": "Minute and score on the match list. On the match page, the “Match” tab: key events (goals, cards, "
                  "substitutions), both teams' stats side by side and the line-ups, updated every minute. Free for everyone. "
                  "With Premium, the chance of each match pick is recalculated every minute from the score and the minute: "
                  "real example, Arsenal – Manchester City: “Over 1.5 goals” at 72% before the match, 86% if a goal comes in the "
                  "20th minute, “Already won” at the second. "
                  "And corners and cards bets are judged about 2 hours after the match."},
            {"tab": "Bets tab", "shot": "bets",
             "h3": "Today's safest bets, in three levels",
             "p": "Safe, Balanced or Bold: every day, the most likely bets of each level (5, up to 15 on busy days), on markets every bookmaker offers. "
                  "Only bet on goals, or on the result? A filter gives you the safest of that type. "
                  "Plus three ready-made accumulators, at odds 2, 3 and 5. Same for basketball."},
            {"tab": "Slip tab", "shot": "ticket",
             "h3": "Your slip, scanned",
             "p": "Add your matches: Probalis works out the real chance your slip wins, finds the weakest link and suggests a "
                  "replacement. Enter your bookmaker's odds: you know at once whether they're worth it. Or let the generator "
                  "build your accumulator: today, tomorrow, over 3 or 7 days or on the dates you pick, with the number of matches "
                  "or the odds you want, and only your competitions or bet types if you like. Played it? Keep it in your "
                  "record and edit it while it is pending: it settles by itself with the real scores. Each month, you see what you spent, what you got back and your profit, "
                  "with a budget not to exceed."},
            {"tab": "History tab", "shot": "history",
             "h3": "Our results, unvarnished",
             "p": "Analyses and lists are saved before kick-off, then judged during the match once it's decided, otherwise "
                  "with the final score. Yesterday, the day before, "
                  "the week: you see every verdict right or wrong, the winning days and the losing days. And the daily bets' "
                  "record over yesterday, 7 days, 30 days or all time."},
        ],

        "odds_h2": "Your odds hide a chance. Type them in.",
        "odds_lead": "Every price tells you how often a bet must win for you not to lose money. Try it with your bookmaker's odds.",
        "odds_label": "Your bookmaker's odds",
        "odds_examples": "Examples",
        "odds_need": "Not to lose money, this bet must win",
        "odds_need_pct": "at least {p} times out of 100",
        "odds_times10": "≈ {n} in 10", "odds_times100": "≈ {n} in 100",
        "odds_margin": "But the bookmaker keeps a margin (about 5%): going by its own price, the real chance is closer to {f}. "
                       "That's why, in the long run, the house wins.",
        "odds_cta": "In Probalis, compare it with the calculated chance of every bet.",
        "odds_cta_link": "See today's bets",
        "odds_error": "Enter odds between 1.01 and 100, for example 1.50.",

        "honest_h2": "What we'll never promise you.",
        "honest_lead": "No website can make you win for sure. Probalis gives you fair chances; the bookmaker pays a little less than "
                       "it should. Here's the full test of season {season}, at its estimated odds (fair odds minus 5%).",
        "honest_caption": "Test over season {season}: every bet staked at the estimated bookmaker odds",
        "th_list": "List", "th_announced": "Announced chance", "th_real": "Actual hit rate", "th_roi": "Profit or loss",
        "coupon_row": "Accumulator odds ≈ {n}",
        "promises": [
            ("Never “100%”", "Nothing is certain in football. Even a 90% bet loses 1 time in 10."),
            ("Never “guaranteed win”", "No “golden bet” label, no “sure thing”. Just chances, carefully calculated."),
            ("Always the pre-match list", "It's locked before the first kick-off, then settled with the score. Won or lost, it stays."),
        ],
        "responsible_html": "Gambling can be addictive. Set yourself a limit and never stake money meant for rent, food or school. "
                            "<b>Over 18s only.</b>",
        "responsible_link": "Responsible gambling",

        "comp_h2": f"{N} competitions covered.",
        "comp_lead": "The big leagues and their lower divisions, Scotland, Greece, Brazil, Argentina, MLS, Liga MX and the Saudi "
                     "Pro League, Austria, Switzerland, the Nordic countries, Poland, Romania, Russia, Japan, China, Korea, "
                     "Australia, all of South and Central America, India, 14 African leagues (Cameroon, Nigeria, Morocco, "
                     "Senegal, Ivory Coast, Egypt…), third tiers (3. Liga, National, Serie C, Primera Federación…), the European cups, every "
                     "cup and super cup of these countries (FA Cup, Saudi King's Cup, Copa do Brasil…), the Asian and African Champions Leagues, the Copa Libertadores and women's football. Today's "
                     "bets only keep the most reliable matches: women's football, African football and cup ties against an "
                     "amateur club get their analysis but stay out of the lists. New: basketball, with the NBA, the "
                     "EuroLeague, the EuroCup and the NCAA (US college): winner, handicap, total points, each team's "
                     "points, 1st half. Just like football: today's bets in three levels, the accumulators and the public history.",

        "price_h2": "Free to start. Premium to see everything.",
        "price_cur_label": "Currency",
        "free_name": "Free", "free_price": "0", "free_unit": "with a free account",
        "free_items": ["1 full analysis a day, on the match of your choice", "The no. 1 of each daily list",
                       "Your slip analysed up to 3 matches", "Form and head-to-head for every match",
                       "Alerts for your matches, teams and competitions", "The full history", "Your betting record: the accumulators you played, editable, settled by themselves, your monthly results and budget",
                       "Extra analyses when you invite friends", "A few ads"],
        "free_cta": "Create my free account",
        "prem_name": "Premium", "prem_from": "From", "prem_from_unit": "for 1 day",
        "passes_label": "The 6 Premium pass lengths",
        "pass_names": {"day": "1 day", "week": "7 days", "month": "30 days", "quarter": "3 months", "half": "6 months", "year": "1 year"},
        "pass_best": "Best value",
        "save_note": "Discounts worked out per day, compared with the 30-day pass.",
        "prem_items": ["Every match, with Probalis's take and its match picks (YES / NO), recalculated live",
                       "All the bets of each level and today's accumulators",
                       "Your slip analysed, unlimited matches", "The accumulator generator, over one or more days",
                       "“Pick won” on your phone, for every match", "No ads"],
        "prem_note": "A pass, not a subscription: you pay once and nothing renews by itself. "
                     "Mobile money payment (Orange Money, MTN MoMo, Wave…), and a 7-day free trial in the app.",
        "prem_note_wa": "A pass, not a subscription: you pay once and nothing renews by itself. "
                        "For now, payment is done with us on WhatsApp, at {n}: your pass is switched on as soon as it arrives.",
        "prem_cta": "Discover Premium",

        "inst_h2": "Download the Probalis app.",
        "inst_all": "Download: Android (APK), iPhone, computer",
        "inst_lead": "Free, light and full screen, like the other apps on your phone. Pick your device.",
        "inst_prompt_btn": "Install Probalis",
        "inst_prompt_help": "A small window opens: tap “Install”.",
        "inst_android_h": "On Android",
        "inst_android": ["Tap the ⋮ menu at the top right of Chrome.",
                         "Choose “Install app” or “Add to Home screen”.",
                         "Probalis shows up with your other apps."],
        "inst_ios_h": "On iPhone",
        "inst_ios": ["Open this page in Safari.",
                     "Tap the Share button (the square with an arrow pointing up).",
                     "Choose “Add to Home Screen”, then “Add”."],
        "inst_inapp_h": "Open the page in your browser first",
        "inst_inapp": "You're in another app's browser (Facebook, Instagram, TikTok…): it can't install Probalis. "
                      "Tap ⋮ or ··· then “Open in browser”.",
        "inst_copy": "Copy the link", "inst_copied": "Link copied: paste it into Chrome or Safari.",
        "inst_desk_h": "On your phone",
        "inst_desk": "Scan this code with your phone's camera: Probalis opens, and you install it in two taps.",
        "inst_desk_install": "Also install on this computer",
        "inst_done_h": "Done!",
        "inst_done": "Probalis is on your home screen. Open it like any other app.",
        "inst_done_open": "Open it now",
        "inst_nothing": "Rather not install anything?",
        "inst_nothing_link": "Use Probalis in the browser",
        "qr_label": "QR code that opens Probalis",

        "faq_h2": "Frequently asked questions",
        "data_src": "football-data.co.uk, TheSportsDB, ESPN (live match, corners and cards; NBA and NCAA results and "
                    "odds) and the official EuroLeague site (EuroLeague and EuroCup)",
        "data_src_api": "football-data.co.uk, TheSportsDB, The Odds API and BSD (odds for cups, the EuroLeague and matches missing from the files; live match in Morocco, Tunisia, Poland and South Korea), ESPN (live match, "
                        "corners and cards; NBA and NCAA results and odds) and the official EuroLeague site (EuroLeague and "
                        "EuroCup)",
        "faq": [
            ("Can I pick my teams and competitions?",
             "Yes. The first time you open it, Probalis asks for your sports, competitions, teams, playing style and budget: "
             "your home screen is arranged around your choices. You can redo it any time in “My account”."),
            ("Is Probalis a bookmaker?",
             "No. Probalis takes no bets and never touches your money. You play wherever you like; we just help you choose with "
             "real numbers."),
            ("Will I make money?",
             "Nobody can promise you that. Our chances are fair, but the bookmaker keeps a margin on every price: in the long run, "
             "betting loses a little money, even with good numbers. Probalis helps you avoid bad bets and stake knowing your real "
             "chances."),
            ("Where do the chances come from?",
             "From a home-made engine that weighs several clues: each team's strength over three seasons, the chances they create "
             "(shots and shots on target), recent form, home advantage, then the average market odds when they exist. Its "
             "settings are learnt on the 2024/25 season, then checked on 2025/26, a season it had never seen. Data comes from "
             "{data_src}."),
            ("What are the match picks?",
             "In every match, up to 3 bets of different kinds (result, goals, both teams to score, corners or cards…), chosen "
             "among those with at least a 60% chance and odds of at least 1.30 at the bookmaker: no 1.10 bet that pays almost "
             "nothing. The first one is the most reliable. Over the 2025/26 season, tested without the engine having seen it, "
             "these picks came true 68% of the time for 68% announced, at odds of 1.41 on average: about 2 times in 3, never a "
             "certainty. Every day, the history shows which ones came true."),
            ("What is Probalis's take?",
             "Three lines on every match page, under the match picks, taken from the analysis figures: the best angle (the most reliable "
             "of the match picks), the main risk (the likeliest way it can lose, with its chance) and what to avoid (the "
             "tempting bet that is close to a coin flip, like a favourite's win at 48%). Nothing made up: over the 2025/26 "
             "season, tested without the engine having seen it, the announced risk happened 29% of the time for 29% "
             "announced, and the bets to avoid only won 43% of the time."),
            ("Can I follow the match live?",
             "Yes, for free: on the match page, the “Match” tab shows the minute and score, key events (goals, cards, "
             "substitutions), both teams' stats and the line-ups, updated every minute. The match list also shows the minute "
             "and score of matches in play. With Premium, the chance of each match pick is recalculated during the match from "
             "the score and the minute (tested minute by minute on 1,525 matches from 2026/27). Corners and cards bets are judged about "
             "2 hours after the match."),
            ("Why never 100%?",
             "Because nothing is certain in football. Even a 90% bet loses 1 time in 10: we'd rather remind you."),
            ("What are fair odds?",
             "The odds a bet would deserve with no margin: 1 divided by its chance. An 80% bet has fair odds of 1.25. If your "
             "bookmaker pays less, that's its margin."),
            ("What about a computer or tablet?",
             "Yes, the same app fits your screen. On a tablet, the tabs move into a rail on the left. On a computer, you get a "
             "sidebar, a team search (press “/” to jump to it), matches in a table and, alongside, your current ticket, the "
             "safest bet of each level and yesterday's results. You can also install it on your computer, just like on your phone."),
            ("Does it work on a slow connection?",
             "Yes. The app is light and loads the essentials first. It still needs the internet: with no connection it asks you to "
             "reconnect, so it never shows you an outdated analysis."),
            ("How do I get extra analyses for free?",
             "Invite your friends with your link (in My account → Rewards). You earn {signup} match analyses when a friend signs up, "
             "{active} more when they use Probalis on {active_days} days, and {buy_min} to {buy_max} if they buy a Premium pass. "
             "Your friend gets {welcome} analyses when they join. Use them on the matches you choose."),
            ("Does Probalis send notifications?",
             "Only if you turn them on: tap a match's bell, follow a team, or add a competition to your favourites for all "
             "its matches. You get: 1 hour before, kick-off, goals, penalties given or missed, disallowed goals, red cards, "
             "half-time and full time, with the club's crest. With the bell, as soon as a goal settles one of the match "
             "picks, you get “Pick won” with its name (with Premium, or if you opened the match with your free analysis). "
             "Plus: every morning around 10 am, today's analyses with the top match, a message when you receive a gift "
             "and a reminder before your Premium ends. One notification per match that updates itself, and a “Mute this "
             "match” button on Android and computers. On iPhone, first add Probalis to your Home Screen. Turn them off "
             "whenever you like. No daily emails: by email, only the essentials (welcome, purchases, gifts)."),
            ("How much is Premium?",
             "From {day} for 1 day, {month} for 30 days, up to {year} for a year: the longer the pass, the less each "
             "day costs. 7-day free trial, no subscription, and the free account stays free."),
        ],

        "final_line": "Pick your bets with real numbers.",
        "foot_tagline": "The science of betting",
        "foot_app": "The app", "foot_more": "Probalis", "foot_contact": "Contact",
        "foot_matches": "Today's matches", "foot_bets": "Today's bets", "foot_ticket": "Slip", "foot_history": "History",
        "foot_premium": "Premium",
    },
}

def _fr_typo(x):
    """Espaces insécables du français (avant ? ! : ; et dans « »), pour qu'aucun signe ne reste seul en début de ligne."""
    if isinstance(x, str):
        for a, b in ((" ?", "\u00a0?"), (" !", "\u00a0!"), (" :", "\u00a0:"), (" ;", "\u00a0;"),
                     ("« ", "«\u00a0"), (" »", "\u00a0»")):
            x = x.replace(a, b)
        return x
    if isinstance(x, list):
        return [_fr_typo(v) for v in x]
    if isinstance(x, tuple):
        return tuple(_fr_typo(v) for v in x)
    if isinstance(x, dict):
        return {k: _fr_typo(v) for k, v in x.items()}
    return x


SITE["fr"] = _fr_typo(SITE["fr"])

# Monnaies proposées dans le bloc des prix (la première est celle affichée sans JavaScript)
CURRENCIES = {"fr": ["XAF", "EUR"], "en": ["USD", "NGN", "GHS", "KES"]}
CURRENCY_LABEL = {"XAF": "FCFA", "XOF": "FCFA", "EUR": "€", "USD": "$", "NGN": "₦", "GHS": "GH₵", "KES": "KSh"}

# Page « Télécharger » (27/12/2026) : appli Android (APK), iPhone (profil qui pose l'icône) et ordinateur
DOWNLOAD = {
    "fr": {
        "title": "Télécharger Probalis : Android, iPhone et ordinateur",
        "description": "Installe l'appli Probalis gratuitement : fichier APK pour Android, icône pour iPhone et appli pour "
                       "ordinateur. Sans Play Store ni App Store.",
        "h1": "Télécharge Probalis",
        "lead": "Choisis ton appareil. L'installation prend moins d'une minute, et l'appli se met ensuite à jour toute seule.",
        "for_you": "Ton appareil", "open_app": "Ouvrir l'appli", "other_short": "EN",
        "android_p": "L'appli Probalis pour Android, en plein écran, avec son icône et ses notifications.",
        "android_btn": "Télécharger l'APK",
        "android_meta": "Version {v} · {mb} Mo · Android 5 ou plus récent",
        "android_steps": ["Touche « Télécharger l'APK », puis ouvre le fichier téléchargé.",
                          "Si ton téléphone le demande, autorise l'installation depuis ton navigateur (Chrome, Opera…).",
                          "Touche « Installer » : l'icône Probalis arrive sur ton écran."],
        "android_soon": "Le fichier APK arrive très bientôt. En attendant, tu peux déjà installer Probalis depuis Chrome :",
        "android_pwa": ["Ouvre probalis.online dans Chrome.", "Touche le menu ⋮ en haut à droite.",
                        "Touche « Installer l'application »."],
        "ios_p": "Apple ne permet pas d'installer un fichier comme sur Android : sur iPhone, Probalis s'ajoute à ton "
                 "écran d'accueil depuis Safari. Elle s'ouvre alors en plein écran, comme une appli, avec ses "
                 "notifications.",
        "ios_safari": "Ouvre cette page dans Safari : les autres navigateurs (Chrome, WhatsApp, Facebook…) ne "
                      "permettent pas les notifications.",
        "ios_copy": "Copier le lien de cette page",
        "ios_copied": "Lien copié : colle-le dans Safari.",
        "ios_steps": ["Dans Safari, touche Partager (le carré avec une flèche vers le haut), en bas de l'écran.",
                      "Fais défiler et touche « Sur l'écran d'accueil », puis « Ajouter ».",
                      "Ouvre Probalis depuis sa nouvelle icône (pas depuis Safari) et connecte-toi.",
                      "Touche « Activer » sur la carte qui s'affiche, puis « Autoriser »."],
        "ios_req": "Notifications : iPhone avec iOS 16.4 ou plus récent (Réglages → Général → Informations).",
        "ios_alt": "Autre façon, sans les notifications : un profil qui pose l'icône pour toi.",
        "ios_btn": "Installer avec le profil",
        "desk_h": "Ordinateur",
        "desk_p": "Un vrai programme pour Windows : Probalis s'ouvre dans sa propre fenêtre, avec son icône sur le bureau, "
                  "et se met à jour tout seul.",
        "desk_btn": "Télécharger pour Windows",
        "desk_meta": "Version {v} · Windows 10 ou 11",
        "desk_steps": ["Clique sur « Télécharger pour Windows », puis ouvre le fichier Probalis-Setup.exe.",
                       "Si Windows affiche « Windows a protégé votre ordinateur », clique sur « Informations "
                       "complémentaires », puis « Exécuter quand même ».",
                       "Probalis s'installe et s'ouvre : son icône est sur ton bureau."],
        "desk_alt": "Mac et Linux : l'appli arrive bientôt.",
        "ver_h": "Nouveautés de la version {v}",
        "ver_auto": "Les analyses et les pages se mettent à jour toutes seules. Pour une nouvelle version de l'appli "
                    "Android, l'appli te prévient elle-même.",
    },
    "en": {
        "title": "Download Probalis: Android, iPhone and computer",
        "description": "Install the Probalis app for free: APK file for Android, home-screen icon for iPhone and an app "
                       "for your computer. No Play Store or App Store needed.",
        "h1": "Download Probalis",
        "lead": "Pick your device. Installing takes less than a minute, and the app then updates itself.",
        "for_you": "Your device", "open_app": "Open the app", "other_short": "FR",
        "android_p": "The Probalis app for Android, full screen, with its icon and notifications.",
        "android_btn": "Download the APK",
        "android_meta": "Version {v} · {mb} MB · Android 5 or newer",
        "android_steps": ["Tap “Download the APK”, then open the downloaded file.",
                          "If your phone asks, allow installs from your browser (Chrome, Opera…).",
                          "Tap “Install”: the Probalis icon appears on your screen."],
        "android_soon": "The APK file is coming very soon. Meanwhile you can already install Probalis from Chrome:",
        "android_pwa": ["Open probalis.online in Chrome.", "Tap the ⋮ menu at the top right.", "Tap “Install app”."],
        "ios_p": "Apple doesn't allow installing a file like on Android: on iPhone, Probalis is added to your Home "
                 "Screen from Safari. It then opens full screen, like an app, with its notifications.",
        "ios_safari": "Open this page in Safari: other browsers (Chrome, WhatsApp, Facebook…) don't allow "
                      "notifications.",
        "ios_copy": "Copy this page's link",
        "ios_copied": "Link copied: paste it into Safari.",
        "ios_steps": ["In Safari, tap Share (the square with an up arrow) at the bottom of the screen.",
                      "Scroll and tap “Add to Home Screen”, then “Add”.",
                      "Open Probalis from its new icon (not from Safari) and sign in.",
                      "Tap “Turn on” on the card that shows up, then “Allow”."],
        "ios_req": "Notifications: iPhone with iOS 16.4 or newer (Settings → General → About).",
        "ios_alt": "Another way, without notifications: a profile that adds the icon for you.",
        "ios_btn": "Install with the profile",
        "desk_h": "Computer",
        "desk_p": "A real Windows program: Probalis opens in its own window, with its icon on your desktop, and "
                  "updates itself.",
        "desk_btn": "Download for Windows",
        "desk_meta": "Version {v} · Windows 10 or 11",
        "desk_steps": ["Click “Download for Windows”, then open the Probalis-Setup.exe file.",
                       "If Windows shows “Windows protected your PC”, click “More info”, then “Run anyway”.",
                       "Probalis installs and opens: its icon is on your desktop."],
        "desk_alt": "Mac and Linux: the app is coming soon.",
        "ver_h": "What's new in version {v}",
        "ver_auto": "Analyses and pages update themselves. When a new Android app version is out, the app tells you.",
    },
}
DOWNLOAD["fr"] = _fr_typo(DOWNLOAD["fr"])

# Accueil guidé (27/12/2026) : écrans montrés une fois sur chaque appareil, aux nouveaux comme aux membres déjà inscrits
ONBOARD = {
    "fr": {
        "skip": "Passer", "next": "Continuer", "back": "Retour", "later": "Plus tard", "done": "C'est parti",
        "intro": [
            {"h": "La vraie chance de chaque match", "p": "Probalis calcule la probabilité de chaque résultat, à partir des cotes et des derniers matchs."},
            {"h": "Tes tickets du jour, prêts à jouer", "p": "Chaque jour, des coupons calculés pour toi : prudents, équilibrés ou audacieux."},
            {"h": "Suis tes paris et ton budget", "p": "Note tes coupons, vois ton bilan du mois et garde la main sur ton budget."},
        ],
        "acct_h": "Ton compte", "acct_p": "Avec un compte, tes choix sont gardés sur tous tes appareils et tu reçois ton analyse gratuite du jour.",
        "acct_btn": "Créer mon compte ou me connecter",
        "acct_in_h": "Vérifie tes choix", "acct_in_p": "Tu es connecté. Les écrans suivants reprennent ce que tu suis déjà : garde, ajoute ou retire.",
        "sport_h": "Tes sports", "sport_p": "Choisis un ou deux sports.", "foot": "Football", "basket": "Basket",
        "lg_h": "Tes compétitions", "lg_p": "Elles passent en premier sur ton accueil.", "lg_search": "Chercher une compétition ou un pays",
        "lg_n": "{n} choisie(s)",
        "tm_h": "Tes équipes", "tm_p": "Leurs prochains matchs s'affichent en haut de ton accueil.", "tm_search": "Chercher une équipe",
        "tm_none": "Choisis d'abord des compétitions pour voir leurs équipes, ou cherche une équipe.", "tm_n": "{n} suivie(s)",
        "style_h": "Ta façon de jouer", "style_p": "On ouvre l'onglet Paris sur le niveau qui te ressemble. Tu peux le changer à tout moment.",
        "styles": {"safe": ["Prudent", "Des paris plus sûrs, des cotes plus petites."],
                   "balanced": ["Équilibré", "Un bon mélange de chance et de gain."],
                   "bold": ["Audacieux", "Des cotes plus grandes, plus de risque."]},
        "bud_h": "Ton budget du mois", "bud_p": "Combien veux-tu miser au plus ce mois-ci ? On te prévient quand tu t'en approches. Facultatif.",
        "bud_ph": "Montant", "bud_none": "Sans budget",
        "push_h": "Tes alertes", "push_p": "Reçois les tickets du jour et les matchs de tes équipes, directement sur ton téléphone.",
        "push_btn": "Activer les alertes", "push_on": "Alertes activées", "push_no": "Les alertes ne sont pas possibles ici.",
        "push_signin": "Crée d'abord ton compte pour recevoir des alertes.",
        "end_h": "Ton accueil est prêt", "end_p": "Tes compétitions et tes équipes passent en premier. Tu peux tout changer dans « Mon compte ».",
        "saved": "Tes choix sont enregistrés.", "saved_local": "Tes choix sont gardés sur ce téléphone : connecte-toi pour les garder partout.",
        "redo": "Refaire mon accueil personnalisé",
        "au_h": "Bienvenue sur Probalis", "au_p": "Crée ton compte gratuit pour entrer. Ça prend 30 secondes.",
        "au_new": "Créer un compte", "au_old": "Me connecter", "au_google": "Continuer avec Google", "au_or": "ou avec ton e-mail",
        "au_email": "Adresse e-mail", "au_pw": "Mot de passe (8 caractères min.)", "au_pw_old": "Mot de passe",
        "au_show": "Voir", "au_hide": "Cacher", "au_create": "Créer mon compte", "au_login": "Me connecter",
        "au_forgot": "Mot de passe oublié ?", "au_send": "Recevoir le lien", "au_sent": "C'est envoyé : ouvre l'e-mail et touche le lien pour choisir un nouveau mot de passe.",
        "au_adult": "J'ai 18 ans ou plus et j'accepte les conditions d'utilisation.", "au_adult_req": "Coche d'abord la case « 18 ans ou plus ».",
        "au_e_email": "Cette adresse e-mail ne semble pas juste.", "au_e_pw": "Le mot de passe doit avoir 8 caractères au moins.",
        "au_e_exists": "Cette adresse a déjà un compte : connecte-toi.", "au_e_invalid": "E-mail ou mot de passe incorrect.",
        "au_e_rate": "Trop d'essais. Attends quelques minutes.", "au_e_net": "Connexion impossible. Vérifie ta connexion internet et réessaie.",
        "au_admin": "Ce compte est un compte administrateur : il sert seulement dans Probalis Office. Utilise un autre compte pour l'appli.",
        "ps_h": "Choisis ton pseudo", "ps_p": "C'est ton nom dans Probalis : il s'affichera dans les concours et les classements de pronostics.",
        "ps_ph": "Ton pseudo", "ps_rule": "3 à 20 caractères : lettres, chiffres, point ou tiret bas.", "ps_av": "Ton avatar",
        "ps_free": "Disponible", "ps_taken": "Déjà pris, essaie un autre.", "ps_bad": "3 à 20 caractères : lettres, chiffres, . ou _",
        "ps_wait": "Vérification…",
        "mdp_h": "Choisis ton nouveau mot de passe", "mdp_btn": "Enregistrer", "mdp_ok": "Mot de passe changé. Tu es connecté.", "mdp_bad": "Ce lien ne marche plus. Demande un nouveau lien.",
    },
    "en": {
        "skip": "Skip", "next": "Continue", "back": "Back", "later": "Later", "done": "Let's go",
        "intro": [
            {"h": "The real chance of every match", "p": "Probalis works out the probability of every result, from the odds and recent games."},
            {"h": "Your daily tickets, ready to play", "p": "Every day, coupons worked out for you: safe, balanced or bold."},
            {"h": "Track your bets and your budget", "p": "Log your coupons, see your month and stay in control of your budget."},
        ],
        "acct_h": "Your account", "acct_p": "With an account, your choices follow you on every device and you get your free daily analysis.",
        "acct_btn": "Sign up or sign in",
        "acct_in_h": "Check your choices", "acct_in_p": "You're signed in. The next screens show what you already follow: keep, add or remove.",
        "sport_h": "Your sports", "sport_p": "Pick one or both.", "foot": "Football", "basket": "Basketball",
        "lg_h": "Your competitions", "lg_p": "They come first on your home screen.", "lg_search": "Search a competition or country",
        "lg_n": "{n} chosen",
        "tm_h": "Your teams", "tm_p": "Their next matches show at the top of your home screen.", "tm_search": "Search a team",
        "tm_none": "Pick competitions first to see their teams, or search for a team.", "tm_n": "{n} followed",
        "style_h": "How you play", "style_p": "We open the Bets tab on the level that suits you. You can change it any time.",
        "styles": {"safe": ["Safe", "Safer bets, smaller odds."],
                   "balanced": ["Balanced", "A good mix of chance and return."],
                   "bold": ["Bold", "Bigger odds, more risk."]},
        "bud_h": "Your monthly budget", "bud_p": "What's the most you want to stake this month? We'll warn you as you get close. Optional.",
        "bud_ph": "Amount", "bud_none": "No budget",
        "push_h": "Your alerts", "push_p": "Get the daily tickets and your teams' matches straight on your phone.",
        "push_btn": "Turn on alerts", "push_on": "Alerts on", "push_no": "Alerts aren't available here.",
        "push_signin": "Create your account first to get alerts.",
        "end_h": "Your home screen is ready", "end_p": "Your competitions and teams come first. You can change everything in “My account”.",
        "saved": "Your choices are saved.", "saved_local": "Your choices are kept on this phone: sign in to keep them everywhere.",
        "redo": "Redo my personalised home",
        "au_h": "Welcome to Probalis", "au_p": "Create your free account to get in. It takes 30 seconds.",
        "au_new": "Sign up", "au_old": "Sign in", "au_google": "Continue with Google", "au_or": "or with your e-mail",
        "au_email": "E-mail address", "au_pw": "Password (8+ characters)", "au_pw_old": "Password",
        "au_show": "Show", "au_hide": "Hide", "au_create": "Create my account", "au_login": "Sign in",
        "au_forgot": "Forgot your password?", "au_send": "Send me the link", "au_sent": "Sent: open the e-mail and tap the link to choose a new password.",
        "au_adult": "I am 18 or older and I accept the terms of use.", "au_adult_req": "First tick the “18 or older” box.",
        "au_e_email": "This e-mail address doesn't look right.", "au_e_pw": "The password needs at least 8 characters.",
        "au_e_exists": "This address already has an account: sign in.", "au_e_invalid": "Wrong e-mail or password.",
        "au_e_rate": "Too many tries. Wait a few minutes.", "au_e_net": "Can't connect. Check your internet and try again.",
        "au_admin": "This is an administrator account: it only works in Probalis Office. Use another account for the app.",
        "ps_h": "Pick your username", "ps_p": "It's your name in Probalis: it will show in prediction contests and leaderboards.",
        "ps_ph": "Your username", "ps_rule": "3 to 20 characters: letters, digits, dot or underscore.", "ps_av": "Your avatar",
        "ps_free": "Available", "ps_taken": "Already taken, try another.", "ps_bad": "3 to 20 characters: letters, digits, . or _",
        "ps_wait": "Checking…",
        "mdp_h": "Choose your new password", "mdp_btn": "Save", "mdp_ok": "Password changed. You're signed in.", "mdp_bad": "This link no longer works. Ask for a new one.",
    },
}
ONBOARD["fr"] = _fr_typo(ONBOARD["fr"])
