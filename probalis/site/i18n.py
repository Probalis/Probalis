"""Textes de l'interface et noms des marchés, en français et en anglais."""
from __future__ import annotations

import unicodedata

LANGS = ("fr", "en")

UI = {
    "fr": {
        "tagline": "La science du pari",
        "tab_matches": "Matchs", "tab_bets": "Paris", "tab_ticket": "Ticket", "tab_history": "Historique",
        "soon": "Bientôt disponible",
        "ticket_soon": "Le constructeur de ticket arrive : ajoute tes sélections, l'appli calcule la vraie chance que ton ticket passe et s'il vaut le coup.",
        "history_soon": "Chaque pronostic sera enregistré ici avec son résultat, pour que tu puisses vérifier notre fiabilité.",
        "upcoming": "Matchs à venir", "no_matches": "Aucun match à venir pour l'instant.",
        "xg": "Buts attendus", "confidence": "Confiance",
        "conf_high": "Élevée", "conf_medium": "Moyenne", "conf_low": "Faible",
        "probability": "Probabilité", "fair_odds": "Cote juste", "best_odds": "Meilleure cote", "margin": "Marge",
        "push": "remboursé",
        "source": "Source",
        "src_market": "Cotes du marché + modèle", "src_model": "Modèle statistique seul",
        "src_market_help": "Les buts attendus sont calés sur les cotes des bookmakers, puis tous les marchés en sont déduits.",
        "src_model_help": "Pas encore de cotes pour ce match : estimation par notre modèle seul, moins précise.",
        "odds_note": "Cotes relevées sur football-data.co.uk (meilleure cote et marge moyenne des bookmakers). Vérifie toujours la cote chez ton bookmaker avant de parier.",
        "odds_note_api": "Cotes relevées sur The Odds API (moyenne d'au moins deux bookmakers européens). Vérifie toujours la cote chez ton bookmaker avant de parier.",
        "odds_note_bsd": "Cotes relevées sur BSD (Bzzoiro Sports Data : moyenne des bookmakers qu'il suit). Vérifie toujours la cote chez ton bookmaker avant de parier.",
        "no_odds": "Pas encore de cotes bookmaker pour ce match : compare toi-même la cote juste à celle de ton bookmaker.",
        "fair_help": "Cote juste = la cote sans la marge du bookmaker. Si ton bookmaker propose plus, c'est un meilleur prix que la moyenne, pas une garantie de gain.",
        "reliability": "Notre fiabilité, sans maquillage",
        "reliability_text": "Nous avons rejoué toute la saison 2025/26 (3 276 matchs, 10 championnats). Résultat : aucune méthode simple ne bat les cotes des bookmakers juste avant le match. Les « coups sûrs » et « paris en or » promis ailleurs n'existent pas. Probalis te donne donc les vraies probabilités de chaque pari, calées sur le marché, pour que tu saches exactement ce que tu joues.",
        "likely": "Les plus probables", "likely_help": "Les issues les plus probables des prochains matchs. Probable ne veut pas dire rentable : compare toujours ta cote avec la cote juste.",
        "no_likely": "Aucun match à venir pour l'instant.",
        "see_analysis": "Voir l'analyse", "all_markets": "Tous les marchés",
        "draw": "Nul", "kickoff": "Coup d'envoi",
        "responsible": "18+ · Les probabilités ne sont pas des certitudes. Ne mise jamais plus que ce que tu peux perdre.",
        "data_credit": "Données : football-data.co.uk, TheSportsDB, ESPN, EuroLeague.",
        "data_credit_api": "Données : football-data.co.uk, TheSportsDB, The Odds API, BSD, ESPN, EuroLeague.",
        "updated": "Mis à jour le",
        "theme": "Changer de thème", "lang_switch": "English", "lang_version": "English version",
        "groups": {"main": "Principaux", "goals": "Buts", "teams": "Équipes", "handicaps": "Handicaps",
                   "scores": "Score exact", "halves": "Mi-temps", "combos": "Combinés",
                   "corners": "Corners & cartons"},
        # Accueil
        "nav_label": "Navigation principale", "site_link": "Découvrir Probalis",
        "this_week": "Cette semaine", "matches_title": "Les matchs du jour", "choose_day": "Choisir le jour",
        "all_week": "Toute la semaine", "all_leagues": "Toutes", "leagues_title": "Championnats",
        "leagues_filter": "Choisir les championnats", "reset": "Réinitialiser",
        "search_league": "Rechercher un championnat ou un pays",
        "sec_popular": "Les plus suivis", "sec_europe": "Coupes d'Europe", "sec_others": "Autres championnats",
        "sec_lower": "Divisions inférieures", "sec_national": "Coupes nationales",
        "sec_continental": "Coupes des autres continents", "sec_africa": "Afrique",
        "sec_women": "Féminin",
        "n_matches": "{n} matchs", "one_match": "1 match", "no_match_week": "Pas de match cette semaine",
        "see_all": "Tout voir", "featured": "À la une", "vs": "VS",
        "btts_short": "Les 2 marquent",
        "empty_filter": "Aucun match pour ces championnats ce jour-là.", "show_all_leagues": "Voir tous les championnats",
        "no_league_found": "Aucun championnat trouvé.",
        # Page match
        "back": "Retour aux matchs", "share": "Partager ce match", "round": "J{n}", "final": "Finale",
        "sf": "Demi-finale", "qf": "Quart de finale", "r16": "8e de finale", "r32": "16e de finale",
        "r64": "32e de finale", "playoff": "Barrages", "cup_round": "Tour {n}", "prelim": "Tour préliminaire",
        "home_win": "Victoire {team}", "draw_long": "Match nul",
        "chip_market": "Calé sur les cotes", "chip_model": "Modèle statistique",
        "conf_chip_high": "Confiance élevée", "conf_chip_medium": "Confiance moyenne", "conf_chip_low": "Confiance faible",
        "summary": "Résumé", "market_tabs": "Catégories de marchés", "xg_total": "Total attendu : {x} buts",
        "top_scores_title": "Scores les plus probables", "key_markets": "Marchés clés", "chance": "Chance",
        "see_n_markets": "Voir les {n} marchés", "n_markets": "{n} marchés",
        "total_goals": "Total de buts", "goals_word": "buts", "team_scores": "{team} marque", "goals_of": "Buts de {team}",
        "ht_lead": "{team} mène à la pause", "ht_draw": "Nul à la pause", "first_half": "1re mi-temps",
        "compare_title": "Compare ta cote",
        "compare_pick": "Ton pari", "compare_odds": "Ta cote", "compare_placeholder": "ex. 1,95",
        "dnb_short": "remboursé si nul",
        "market_odds": "Cotes du marché", "ours": "Nous",
        # Paris
        "bets_title": "Paris", "rel_matches": "matchs rejoués (2025/26)", "rel_gold": "pour les « paris en or »",
        "rel_short": "Personne ne bat les bookmakers à coup sûr. On te donne les vraies chances de chaque pari, pour que tu saches ce que tu joues.",
        # Bientôt
        "ticket_title": "Ticket", "history_title": "Historique",
        "ticket_features": ["Ajoute tes sélections depuis n'importe quel match",
                            "La vraie chance que ton ticket passe",
                            "La cote juste du combiné, à comparer à celle de ton bookmaker"],
        "history_features": ["Chaque pronostic enregistré avant le coup d'envoi",
                             "Le vrai résultat juste à côté",
                             "Notre taux de réussite, sans rien cacher"],
    },
    "en": {
        "tagline": "The science of betting",
        "tab_matches": "Matches", "tab_bets": "Bets", "tab_ticket": "Slip", "tab_history": "History",
        "soon": "Coming soon",
        "ticket_soon": "The bet slip builder is on its way: add your picks and the app works out the real chance your slip wins and whether it's worth it.",
        "history_soon": "Every prediction will be recorded here with its result, so you can check how reliable we are.",
        "upcoming": "Upcoming matches", "no_matches": "No upcoming matches yet.",
        "xg": "Expected goals", "confidence": "Confidence",
        "conf_high": "High", "conf_medium": "Medium", "conf_low": "Low",
        "probability": "Probability", "fair_odds": "Fair odds", "best_odds": "Best odds", "margin": "Margin",
        "push": "refund",
        "source": "Source",
        "src_market": "Market odds + model", "src_model": "Statistical model only",
        "src_market_help": "Expected goals are calibrated on bookmaker odds, then every market is derived from them.",
        "src_model_help": "No odds for this match yet: estimate from our model alone, less precise.",
        "odds_note": "Odds collected from football-data.co.uk (best price and average bookmaker margin). Always check the price at your bookmaker before betting.",
        "odds_note_api": "Odds collected from The Odds API (average of at least two European bookmakers). Always check the price at your bookmaker before betting.",
        "odds_note_bsd": "Odds collected from BSD (Bzzoiro Sports Data: average of the bookmakers it follows). Always check the price at your bookmaker before betting.",
        "no_odds": "No bookmaker odds for this match yet: compare the fair odds with your bookmaker's price yourself.",
        "fair_help": "Fair odds = the price without the bookmaker's margin. If your bookmaker offers more, it's a better price than average, not a guaranteed win.",
        "reliability": "Our track record, no make-up",
        "reliability_text": "We replayed the whole 2025/26 season (3,276 matches, 10 leagues). Result: no simple method beats bookmaker odds just before kick-off. The \"sure bets\" promised elsewhere don't exist. So Probalis gives you the real probability of every bet, calibrated on the market, so you know exactly what you're playing.",
        "likely": "Most likely", "likely_help": "The most likely outcomes of the next matches. Likely doesn't mean profitable: always compare your price with the fair odds.",
        "no_likely": "No upcoming matches yet.",
        "see_analysis": "See analysis", "all_markets": "All markets",
        "draw": "Draw", "kickoff": "Kick-off",
        "responsible": "18+ · Probabilities are not certainties. Never stake more than you can afford to lose.",
        "data_credit": "Data: football-data.co.uk, TheSportsDB, ESPN, EuroLeague.",
        "data_credit_api": "Data: football-data.co.uk, TheSportsDB, The Odds API, BSD, ESPN, EuroLeague.",
        "updated": "Updated",
        "theme": "Switch theme", "lang_switch": "Français", "lang_version": "Version française",
        "groups": {"main": "Main", "goals": "Goals", "teams": "Teams", "handicaps": "Handicaps",
                   "scores": "Correct score", "halves": "Halves", "combos": "Combos",
                   "corners": "Corners & cards"},
        # Home
        "nav_label": "Main navigation", "site_link": "About Probalis",
        "this_week": "This week", "matches_title": "Matches of the day", "choose_day": "Pick a day",
        "all_week": "All week", "all_leagues": "All", "leagues_title": "Competitions",
        "leagues_filter": "Choose competitions", "reset": "Reset",
        "search_league": "Search a competition or country",
        "sec_popular": "Most followed", "sec_europe": "European cups", "sec_others": "Other leagues",
        "sec_lower": "Lower divisions", "sec_national": "Domestic cups",
        "sec_continental": "Club cups, other continents", "sec_africa": "Africa",
        "sec_women": "Women",
        "n_matches": "{n} matches", "one_match": "1 match", "no_match_week": "No match this week",
        "see_all": "See all", "featured": "Featured", "vs": "VS",
        "btts_short": "BTTS",
        "empty_filter": "No matches for these competitions that day.", "show_all_leagues": "Show all competitions",
        "no_league_found": "No competition found.",
        # Match page
        "back": "Back to matches", "share": "Share this match", "round": "MD{n}", "final": "Final",
        "sf": "Semi-final", "qf": "Quarter-final", "r16": "Round of 16", "r32": "Round of 32",
        "r64": "Round of 64", "playoff": "Play-offs", "cup_round": "Round {n}", "prelim": "Preliminary round",
        "home_win": "{team} win", "draw_long": "Draw",
        "chip_market": "Market-calibrated", "chip_model": "Statistical model",
        "conf_chip_high": "High confidence", "conf_chip_medium": "Medium confidence", "conf_chip_low": "Low confidence",
        "summary": "Summary", "market_tabs": "Market categories", "xg_total": "Expected total: {x} goals",
        "top_scores_title": "Most likely scores", "key_markets": "Key markets", "chance": "Chance",
        "see_n_markets": "See all {n} markets", "n_markets": "{n} markets",
        "total_goals": "Total goals", "goals_word": "goals", "team_scores": "{team} to score", "goals_of": "{team} goals",
        "ht_lead": "{team} ahead at half-time", "ht_draw": "Level at half-time", "first_half": "1st half",
        "compare_title": "Check your odds",
        "compare_pick": "Your bet", "compare_odds": "Your odds", "compare_placeholder": "e.g. 1.95",
        "dnb_short": "draw no bet",
        "market_odds": "Market odds", "ours": "Us",
        # Bets
        "bets_title": "Bets", "rel_matches": "matches replayed (2025/26)", "rel_gold": "for so-called \"sure bets\"",
        "rel_short": "Nobody beats the bookmakers for sure. We give you the real chance of every bet, so you know exactly what you're playing.",
        # Coming soon
        "ticket_title": "Bet slip", "history_title": "History",
        "ticket_features": ["Add picks from any match",
                            "The real chance your slip wins",
                            "The fair price of the accumulator, to compare with your bookmaker's"],
        "history_features": ["Every prediction recorded before kick-off",
                             "The real result right next to it",
                             "Our hit rate, nothing hidden"],
    },
}

# Textes utilisés par app.js (formatage côté téléphone)
_JS = {
    "fr": {
        "today": "Auj.", "all_week": "Toute la semaine", "show_n": "Afficher {n} matchs", "show_one": "Afficher 1 match",
        "show_none": "Aucun match ce jour", "n_matches": "{n} matchs", "one_match": "1 match", "no_match_day": "Pas de match ce jour",
        "link_copied": "Lien copié", "colon": " : ", "chance": "Chance estimée : {p} · cote juste {fair}",
        "v_good": "Bon prix", "v_good_txt": "{odds} est au-dessus de la cote juste ({fair}).",
        "v_fair": "Prix correct", "v_fair_txt": "{odds} est proche de la cote juste ({fair}).",
        "v_bad": "Prix trop bas", "v_bad_txt": "{odds} est en dessous de la cote juste ({fair}) : le bookmaker garde environ {m} de marge.",
        "v_note": "Ce n'est pas une garantie de gain.",
        "v_model": "Pas encore de cotes pour ce match : estimation de notre modèle seul, moins précise.",
        "v_invalid": "Cote invalide", "v_invalid_txt": "Entre une cote supérieure à 1, par exemple 1,85.",
    },
    "en": {
        "today": "Today", "all_week": "All week", "show_n": "Show {n} matches", "show_one": "Show 1 match",
        "show_none": "No match that day", "n_matches": "{n} matches", "one_match": "1 match", "no_match_day": "No match that day",
        "link_copied": "Link copied", "colon": ": ", "chance": "Estimated chance: {p} · fair odds {fair}",
        "v_good": "Good price", "v_good_txt": "{odds} is above the fair odds ({fair}).",
        "v_fair": "Fair price", "v_fair_txt": "{odds} is close to the fair odds ({fair}).",
        "v_bad": "Price too low", "v_bad_txt": "{odds} is below the fair odds ({fair}): the bookmaker keeps about {m} margin.",
        "v_note": "It's not a guaranteed win.",
        "v_model": "No odds for this match yet: estimate from our model alone, less precise.",
        "v_invalid": "Invalid odds", "v_invalid_txt": "Enter odds above 1, for example 1.85.",
    },
}

JS_COLON = {lang: _JS[lang]["colon"] for lang in _JS}

_WEEKDAYS = {"fr": ("Lun.", "Mar.", "Mer.", "Jeu.", "Ven.", "Sam.", "Dim."),
             "en": ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")}
_MONTHS = {"fr": ("janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."),
           "en": ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")}


def js_strings(lang: str) -> dict:
    from .site_text import ONBOARD  # noqa: PLC0415 (textes du lien « mot de passe oublié », page Mon compte)
    o = ONBOARD[lang]
    me = {k: UI[lang][k] for k in ("me_title", "me_save", "me_cancel", "pm_none")}
    return {"lang": lang, **_JS[lang], **me, "onb": {k: o[k] for k in ("mdp_h", "mdp_btn", "mdp_ok", "mdp_bad", "au_pw", "au_e_pw", "ps_bad", "ps_free", "ps_taken")}}


def fold(s: str) -> str:
    """Texte sans accents ni majuscules, pour la recherche."""
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


def dec(x: float, lang: str, digits: int = 1) -> str:
    s = f"{x:.{digits}f}"
    return s.replace(".", ",") if lang == "fr" else s


def day_short(d, lang: str) -> str:
    """« Sam. 21 » / « Sat 21 » (heure UTC : le téléphone affiche ensuite son heure locale)."""
    return f"{_WEEKDAYS[lang][d.weekday()]} {d.day}"


def weekday_short(d, lang: str) -> str:
    return _WEEKDAYS[lang][d.weekday()]


def day_med(d, lang: str) -> str:
    return f"{_WEEKDAYS[lang][d.weekday()]} {d.day} {_MONTHS[lang][d.month - 1]}"


def join_and(items: list[str], lang: str) -> str:
    """« a, b et c » (fr) / « a, b and c » (en)."""
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + (" et " if lang == "fr" else " and ") + items[-1]

GROUP_ORDER = ("main", "goals", "teams", "corners", "halves", "handicaps", "scores", "combos")


def num(x: float, lang: str, digits: int = 2) -> str:
    s = f"{x:.{digits}f}".rstrip("0").rstrip(".") if digits else f"{x:.0f}"
    return s.replace(".", ",") if lang == "fr" else s


def count(n: int, lang: str) -> str:
    """Nombre entier lisible : 10 557 (fr, espace fine insécable) / 10,557 (en)."""
    s = f"{int(n):,}"
    return s.replace(",", " ") if lang == "fr" else s


def odds(x: float, lang: str) -> str:
    """Cote affichée comme chez les bookmakers : toujours deux décimales."""
    s = f"{x:.2f}"
    return s.replace(".", ",") if lang == "fr" else s


def line_txt(x: float, lang: str, signed: bool = False) -> str:
    s = num(abs(x), lang)
    if signed:
        return ("+" if x > 0 else "−" if x < 0 else "") + s
    return s


def pct(p: float, lang: str) -> str:
    v = round(p * 100)
    if 0 < p < 0.005:
        return "<1 %" if lang == "fr" else "<1%"
    return f"{v} %" if lang == "fr" else f"{v}%"


def market_title(key: str, line: float | None, lang: str, home: str, away: str) -> str:
    fr = lang == "fr"
    L = line_txt(line, lang) if line is not None else ""
    Ls = line_txt(line, lang, signed=True) if line is not None else ""
    t = {
        "1x2": ("Résultat du match (1X2)", "Match result (1X2)"),
        "dc": ("Double chance", "Double chance"),
        "dnb": ("Remboursé si match nul", "Draw no bet"),
        "btts": ("Les deux équipes marquent", "Both teams to score"),
        "ou": (f"Plus / moins de {L} buts", f"Over / under {L} goals"),
        "aou": (f"Total asiatique {L}", f"Asian total {L}"),
        "exact": ("Nombre exact de buts", "Exact total goals"),
        "multigoals": ("Multibuts", "Multigoals"),
        "oe": ("Total de buts pair ou impair", "Total goals odd or even"),
        "tt1": (f"{home} : plus / moins de {L} buts", f"{home}: over / under {L} goals"),
        "tt2": (f"{away} : plus / moins de {L} buts", f"{away}: over / under {L} goals"),
        "oe1": (f"{home} : buts pair ou impair", f"{home}: goals odd or even"),
        "oe2": (f"{away} : buts pair ou impair", f"{away}: goals odd or even"),
        "clean1": (f"{home} n'encaisse pas de but", f"{home} clean sheet"),
        "clean2": (f"{away} n'encaisse pas de but", f"{away} clean sheet"),
        "wtn": ("Gagne sans encaisser de but", "Win to nil"),
        "score4": ("Qui va marquer ?", "Teams to score"),
        "margin": ("Écart de victoire", "Winning margin"),
        "ah": (f"Handicap asiatique {home} {Ls}", f"Asian handicap {home} {Ls}"),
        "eh": (f"Handicap européen {home} {Ls}", f"European handicap {home} {Ls}"),
        "score": ("Score exact", "Correct score"),
        "1x2_ou": (f"Résultat + plus / moins de {L} buts", f"Result + over / under {L} goals"),
        "1x2_btts": ("Résultat + les deux équipes marquent", "Result + both teams to score"),
        "dc_btts": ("Double chance + les deux équipes marquent", "Double chance + both teams to score"),
        "dc_ou": (f"Double chance + plus / moins de {L} buts", f"Double chance + over / under {L} goals"),
        "ou_btts": (f"Plus / moins de {L} buts + les deux marquent", f"Over / under {L} + both teams to score"),
        "res_or_ou": (f"Résultat OU plus / moins de {L} buts", f"Result OR over / under {L} goals"),
        "htft": ("Mi-temps / fin de match", "Half-time / full-time"),
        "most_goals_half": ("Mi-temps la plus prolifique", "Highest scoring half"),
        "win_both1": (f"{home} gagne les deux mi-temps", f"{home} to win both halves"),
        "win_both2": (f"{away} gagne les deux mi-temps", f"{away} to win both halves"),
        "win_either1": (f"{home} gagne au moins une mi-temps", f"{home} to win either half"),
        "win_either2": (f"{away} gagne au moins une mi-temps", f"{away} to win either half"),
        "score_both_halves1": (f"{home} marque dans les deux mi-temps", f"{home} to score in both halves"),
        "score_both_halves2": (f"{away} marque dans les deux mi-temps", f"{away} to score in both halves"),
        "both_halves_over": (f"Plus de {L} but(s) dans chaque mi-temps", f"Over {L} goals in both halves"),
        "both_halves_under": (f"Moins de {L} but(s) dans chaque mi-temps", f"Under {L} goals in both halves"),
        "co": (f"Corners : plus / moins de {L}", f"Corners: over / under {L}"),
        "co1x2": ("Équipe qui obtient le plus de corners", "Team with the most corners"),
        "cot1": (f"Corners de {home} : plus / moins de {L}", f"{home} corners: over / under {L}"),
        "cot2": (f"Corners de {away} : plus / moins de {L}", f"{away} corners: over / under {L}"),
        "ca": (f"Cartons : plus / moins de {L}", f"Cards: over / under {L}"),
        "ca1x2": ("Équipe qui reçoit le plus de cartons", "Team with the most cards"),
        "cat1": (f"Cartons de {home} : plus / moins de {L}", f"{home} cards: over / under {L}"),
        "cat2": (f"Cartons de {away} : plus / moins de {L}", f"{away} cards: over / under {L}"),
    }
    for half, (fr_h, en_h) in (("1h", ("1re mi-temps", "1st half")), ("2h", ("2e mi-temps", "2nd half"))):
        t[f"1x2_{half}"] = (f"{fr_h} : résultat", f"{en_h}: result")
        t[f"dc_{half}"] = (f"{fr_h} : double chance", f"{en_h}: double chance")
        t[f"btts_{half}"] = (f"{fr_h} : les deux équipes marquent", f"{en_h}: both teams to score")
        t[f"ou_{half}"] = (f"{fr_h} : plus / moins de {L} buts", f"{en_h}: over / under {L} goals")
        t[f"score_{half}"] = (f"{fr_h} : score exact", f"{en_h}: correct score")
    pair = t.get(key, (key, key))
    return pair[0] if fr else pair[1]


def _atom(tok: str, lang: str, home: str, away: str, line: float | None) -> str:
    fr = lang == "fr"
    L = line_txt(line, lang) if line is not None else ""
    return {
        "1": home, "2": away, "X": "nul" if fr else "draw",
        "1X": f"{home} ou nul" if fr else f"{home} or draw",
        "12": f"{home} ou {away}" if fr else f"{home} or {away}",
        "X2": f"nul ou {away}" if fr else f"draw or {away}",
        "over": f"plus de {L}" if fr else f"over {L}",
        "under": f"moins de {L}" if fr else f"under {L}",
        "yes": "les deux marquent" if fr else "both score",
        "no": "pas les deux" if fr else "not both",
    }.get(tok, tok)


def selection_label(key: str, sel: str, line: float | None, lang: str, home: str, away: str) -> str:
    fr = lang == "fr"
    L = line_txt(line, lang) if line is not None else ""
    if "&" in sel or "|" in sel:
        sep, word = ("&", " et " if fr else " and ") if "&" in sel else ("|", " ou " if fr else " or ")
        parts = [_atom(p, lang, home, away, line) for p in sel.split(sep)]
        txt = word.join(parts)
        return txt[0].upper() + txt[1:]
    if key == "htft":
        a, b = sel.split("/")
        m = {"1": home, "X": "Nul" if fr else "Draw", "2": away}
        return f"{m[a]} / {m[b]}"
    if sel in ("over", "under"):
        return (f"Plus de {L}" if fr else f"Over {L}") if sel == "over" else (f"Moins de {L}" if fr else f"Under {L}")
    if sel in ("yes", "no"):
        return ("Oui" if fr else "Yes") if sel == "yes" else ("Non" if fr else "No")
    if sel in ("odd", "even"):
        return ("Impair" if fr else "Odd") if sel == "odd" else ("Pair" if fr else "Even")
    if key == "score4":
        return {"none": "Aucune équipe" if fr else "Neither",
                "1": f"{home} seulement" if fr else f"{home} only",
                "2": f"{away} seulement" if fr else f"{away} only",
                "both": "Les deux" if fr else "Both"}[sel]
    if key == "margin":
        if sel == "X":
            return "Nul" if fr else "Draw"
        side, n = sel.split("+")
        team = home if side == "1" else away
        if n == "3":
            return f"{team} par 3 buts ou plus" if fr else f"{team} by 3+"
        return (f"{team} par {n} but{'s' if n != '1' else ''}") if fr else f"{team} by {n}"
    if key == "multigoals":
        a, b = sel.split("-")
        return f"{a} à {b} buts" if fr else f"{a}–{b} goals"
    if key == "exact":
        return (f"{sel} but{'s' if sel not in ('0', '1') else ''}") if fr else f"{sel} goal{'s' if sel != '1' else ''}"
    if key == "most_goals_half":
        return {"1h": "1re mi-temps" if fr else "1st half", "2h": "2e mi-temps" if fr else "2nd half",
                "equal": "Égalité" if fr else "Equal"}[sel]
    if key.startswith("score"):
        return ("Autre score" if fr else "Any other score") if sel == "other" else sel
    if key in ("ah", "eh"):
        if sel == "X":
            return "Nul (handicap)" if fr else "Handicap draw"
        if sel == "1":
            return f"{home} {line_txt(line, lang, True)}"
        return f"{away} {line_txt(-line, lang, True)}" if key == "ah" else away
    if sel == "X":
        return "Nul" if fr else "Draw"
    if sel == "1":
        return home
    if sel == "2":
        return away
    txt = _atom(sel, lang, home, away, line)
    return txt[:1].upper() + txt[1:]


# --- Comptes, Premium, publicités, pages légales, chargement (ajoutés le 19/11/2026) ----------------------
_EXTRA = {
    "fr": {
        "tab_account": "Compte",
        "legal_privacy": "Confidentialité", "legal_terms": "Conditions", "legal_responsible": "Jeu responsable",
        "premium": "Premium", "loading": "Chargement…",
        # Publicité maison
        "ad_label": "Publicité", "ad_title": "Probalis Premium",
        "ad_text": "Toutes les analyses de chaque match, sans pub.", "ad_cta": "Découvrir",
        # Marchés verrouillés
        "lock_pill": "Premium", "lock_title": "Analyse verrouillée",
        "lock_text": "Les {n} marchés de ce match (1X2, buts, handicaps, score exact, mi-temps…) sont dans Premium, ou dans ton analyse gratuite du jour.",
        "lock_cta": "Passer Premium", "lock_free": "Avec un compte gratuit : 1 analyse complète par jour, sur le match de ton choix.",
        # Gratuit : 1 analyse complète par jour
        "free_title": "Ton analyse gratuite du jour",
        "free_text": "Avec ton compte gratuit, tu as droit à 1 analyse complète par jour, sur le match de ton choix. Tu l'utilises sur ce match ?",
        "free_signin_text": "Crée ton compte gratuit (Google ou e-mail, en quelques secondes) : tu débloques 1 analyse complète par jour, sur le match de ton choix.",
        "free_signin_btn": "Me connecter gratuitement",
        "free_use": "Voir l'analyse de ce match",
        "free_used_title": "Analyse gratuite du jour déjà utilisée",
        "free_used_text": "Tu l'as utilisée sur",
        "free_next": "Prochaine analyse gratuite demain. Avec Premium, tous les matchs sont débloqués.",
        "free_this": "Analyse gratuite du jour : ce match. La prochaine sera disponible demain.",
        # Récompenses, parrainage, notifications
        "tab_account_short": "Mon compte", "tab_rewards": "Récompenses",
        "rw_title": "Récompenses",
        "rw_lead": "Tes cadeaux et tes analyses offertes. Invite tes amis pour en gagner d'autres.",
        "rw_signin": "Connecte-toi pour voir tes récompenses et ton lien d'invitation.",
        "rw_signin_btn": "Me connecter",
        "rw_balance": "Analyses offertes",
        "rw_balance_help": "Chacune ouvre l'analyse complète d'un match de ton choix : sur la page du match, touche « Utiliser une analyse offerte ».",
        "rw_waiting": "À activer", "rw_history": "Historique",
        "rw_empty": "Pas encore de récompense. Invite un ami : tu gagnes des analyses dès son inscription.",
        "inv_title": "Invite tes amis",
        "inv_lead": "Partage ton lien. Tu gagnes des analyses offertes à chaque étape de ton ami :",
        "inv_signup": "Il crée son compte", "inv_active": "Il utilise Probalis {d} jours différents",
        "inv_buy": "Il prend un pass Premium", "inv_buy_detail": "selon la durée du pass",
        "inv_welcome": "Et ton ami reçoit {n} analyses offertes en bienvenue.",
        "inv_cap": "Inscriptions et activité : jusqu'à {n} amis récompensés par mois. Achats : sans limite.",
        "inv_link": "Ton lien d'invitation", "inv_copy": "Copier", "inv_share_wa": "WhatsApp", "inv_share": "Partager",
        "push_title": "Notifications",
        "push_device": "Notifications sur ce téléphone",
        "push_device_help": "Les analyses du jour chaque matin, les alertes de tes matchs, tes récompenses, tes cadeaux et ton Premium.",
        "pm_title": "Me prévenir pour", "pm_help": "Touche un moment pour l'allumer ou l'éteindre (toutes tes alertes de match).",
        "pm_pre": "1 h avant", "pm_ko": "Coup d'envoi", "pm_goal": "Buts et penaltys", "pm_red": "Cartons rouges",
        "pm_ht": "Mi-temps", "pm_ft": "Fin du match", "pm_none": "Garde au moins un moment.",
        "push_teams": "Alertes de mes équipes",
        "push_teams_help": "Pour les équipes que tu suis : 1 h avant le match, coup d'envoi, buts, cartons rouges, mi-temps "
                           "et fin du match, avec le logo du club. En Premium, en plus : le pari le plus sûr, « déjà validé » "
                           "quand un but règle un pari, et le bilan des paris du match. Pour un seul match, touche sa cloche dans "
                           "la liste (elle marche même si ce réglage est éteint).",
        "push_daily": "Analyses du jour prêtes", "push_daily_help": "Une notification par jour, le matin.",
        "push_ios": "Sur iPhone : ajoute d'abord Probalis à ton écran d'accueil (bouton Partager, puis « Sur l'écran d'accueil »), ouvre-le depuis là, puis reviens ici.",
        "push_unsupported": "Ce navigateur ne permet pas les notifications. Essaie avec Chrome.",
        "push_blocked": "Les notifications sont bloquées pour Probalis. Autorise-les dans les réglages du navigateur, puis réessaie.",
        "push_lost": "Ce téléphone a retiré l'autorisation des notifications. Touche le bouton pour les rallumer.",
        "ask_push_title": "Reçois ses alertes",
        "ask_push_text": "Buts, mi-temps et score final.",
        "ask_push_lost_title": "Tes alertes sont coupées",
        "ask_push_lost_text": "Ce téléphone a retiré l'autorisation.",
        "ask_push_go": "Activer", "ask_push_no": "Pas maintenant",
        "admin_link": "Ouvrir Probalis Office",
        "bonus_use": "Utiliser une analyse offerte",
        "free_extra": "Analyse offerte utilisée sur ce match : il reste ouvert pour toi.",
        "invp_kicker": "Invitation",
        "invp_title": "Ton ami t'invite sur Probalis",
        "invp_lead": "Les vraies probabilités de chaque match de foot, calculées à partir des cotes du marché. Pas de « coup sûr », juste des chiffres honnêtes.",
        "invp_gift": "{n} analyses offertes à ton inscription",
        "invp_gift_help": "En plus de ton analyse gratuite de chaque jour. Tu les utilises sur les matchs de ton choix.",
        "invp_perks": ["1 analyse complète gratuite par jour", "Les paris du jour classés par niveau de risque",
                       "Ton coupon analysé : sa vraie chance de passer", "L'historique de nos résultats, sans filtre"],
        "invp_cta": "Créer mon compte gratuit",
        "invp_have": "Tu as déjà un compte ? Le cadeau d'invitation est réservé aux nouveaux comptes, mais tu peux inviter tes amis à ton tour.",
        "invp_have_btn": "Voir mes récompenses",
        "invp_bad": "Ce lien d'invitation est incomplet. Tu peux quand même créer ton compte gratuit.",
        "meta_match": "probabilités 1X2, buts, les deux marquent, score exact et cotes justes.",
        "bk_meta_match": "chances de victoire, handicap, total de points et cotes justes.",
        "lk_label": "Pari verrouillé", "lk_times": "Chance et marché verrouillés", "lk_coupon_meta": "{n} matchs",
        "picks_lock": "Les paris les plus probables de la semaine sont réservés à Premium (sauf ceux du match de ton analyse gratuite du jour).",
        # Compte
        "account_title": "Mon compte",
        "signin_title": "Crée ton compte gratuit",
        "signin_text": "Débloque 1 analyse gratuite par jour, garde tes championnats favoris et passe Premium quand tu veux.",
        "signin_perks": ["1 analyse complète gratuite chaque jour, sur le match de ton choix",
                         "Tes championnats favoris, sur tous tes appareils",
                         "Des notifications : les analyses du jour chaque matin, les alertes de tes équipes et de tes matchs",
                         "Le Premium : toutes les analyses, sans pub"],
        "adult_confirm": "J'ai 18 ans ou plus.",
        "google_btn": "Continuer avec Google",
        "signin_legal_a": "En continuant, tu acceptes nos", "signin_legal_b": "et notre",
        "terms_link": "conditions d'utilisation", "privacy_link": "politique de confidentialité",
        "demo_banner": "Mode démo : la connexion Google, le Premium et les paiements sont simulés sur ce téléphone. Rien n'est envoyé.",
        "plan_title": "Ton offre", "plan_free": "Gratuit", "plan_premium": "Premium",
        "free_plan_text": "1 analyse complète par jour, sur le match de ton choix, avec quelques pubs.",
        "go_premium": "Passer Premium", "extend": "Prolonger",
        "email_reminders": "Rappel avant la fin du Premium",
        "email_reminders_help": "Une notification trois jours avant la fin de ton pass, puis le dernier jour.",
        "email_note": "Par e-mail, tu ne reçois que l'essentiel : la bienvenue, tes achats et ton Premium, tes cadeaux. Tout le reste passe par les notifications.",
        "prefs_title": "Préférences", "language": "Langue",
        "fav_title": "Championnats favoris",
        "fav_help": "Les alertes des grands chocs ne concerneront que ces championnats. Aucun choisi : tous.",
        "signout": "Se déconnecter", "delete_account": "Supprimer mon compte",
        "app_version_web": "Probalis · version web",
        "responsible_title": "Jeu responsable",
        "responsible_text": "Parier doit rester un loisir. Fixe-toi un budget, ne cherche jamais à te refaire et fais une pause si ça devient une source de stress.",
        "responsible_link": "Conseils et numéros d'aide",
        "demo_premium": "Simuler le Premium (démo)",
        # Offres
        "premium_kicker": "Plus d'analyses, zéro pub",
        "premium_lead": "Premium ne rend aucun pari sûr : il te donne toutes nos probabilités, pour décider en connaissance de cause.",
        "cmp_free": "Gratuit", "cmp_premium": "Premium",
        "cmp_rows": [["Analyse complète d'un match : plus de 90 marchés, cotes justes, compare ta cote (gratuit : avec un compte)", "1 par jour", "Tous les matchs"],
                     ["Notification chaque matin : les analyses du jour sont prêtes, avec l'affiche à la une", 1, 1],
                     ["Aucune publicité", 0, 1],
                     ["De 5 à 15 paris les plus sûrs par niveau selon le jour (3 niveaux), coupons du jour, constructeur de coupons complet", "N°1 de chaque liste", "Tout"],
                     ["Générateur de coupons : un ou plusieurs jours, nombre de matchs ou cote visée, filtres", 0, 1],
                     ["Chance des paris du match recalculée en direct (score et minute)", 0, 1],
                     ["Alertes de tes équipes et des matchs où tu touches la cloche : 1 h avant, buts, cartons rouges, mi-temps, fin du match", 1, 1],
                     ["Dans ces alertes : « Pari validé » avec le nom du pari, le pari le plus sûr et le bilan des paris du match", "Ton match gratuit", "Tous les matchs"],
                     ["Équipes suivies et championnats favoris, sur tous tes appareils (avec un compte)", 1, 1],
                     ["Carnet de paris : tes coupons joués, réglés tout seuls avec les vrais scores, et ton bilan (avec un compte)", 1, 1]],
        "plans_title": "Choisis ton pass",
        "plan_day": "Pass 1 jour", "plan_week": "Pass 7 jours", "plan_month": "Pass 30 jours", "plan_quarter": "Pass 3 mois", "plan_half": "Pass 6 mois",
        "plan_year": "Pass 1 an", "best_value": "Le plus avantageux",
        "save_note": "Les remises sont calculées par jour, par rapport au pass 30 jours.",
        "no_renewal": "Paiement unique, sans abonnement : rien n'est prélevé tout seul. Même la demande de fin d'essai attend ton code secret.",
        "country": "Ton pays", "other_country": "Autre pays",
        "methods_stripe": "Carte bancaire, Apple Pay, Google Pay",
        "methods_flutterwave": "Mobile money (Orange Money, MTN, Wave, M-Pesa…) ou carte",
        "secure_stripe": "Paiement sécurisé par Stripe", "secure_flutterwave": "Paiement sécurisé par Flutterwave",
        "methods_saspay": "Mobile money : Orange Money, MTN MoMo, Wave, Moov…",
        "secure_saspay": "Paiement sécurisé par SasPay. Les frais de l'opérateur s'ajoutent au prix, affichés avant de payer.",
        "wa_methods": "Mobile money ou autre moyen : on t'explique comment payer sur WhatsApp.",
        "wa_btn": "Contacter {n}",
        "wa_secure": "Ton pass est activé sur ton compte dès que le paiement est reçu.",
        "faq_pay_wa": ["Comment payer Premium ?",
                       "Pour l'instant, le paiement se fait avec nous sur WhatsApp, au {n}. Touche « Contacter » : ton message est déjà prêt avec le pass choisi. "
                       "On t'explique comment payer (mobile money ou autre) et ton pass est activé sur ton compte dès réception. Le paiement en ligne arrive bientôt."],
        "faq_title": "Questions fréquentes",
        "faq": [["Que comprend la version gratuite ?",
                 "Avec un compte gratuit (connexion Google), une analyse complète par jour, sur le match de ton choix : toutes les probabilités, les cotes justes et « Compare ta cote ». Le match choisi ne change plus de la journée, même sur un autre appareil. Le compteur repart chaque jour à minuit (heure de ton téléphone)."],
                ["Puis-je payer avec mon mobile money ?",
                 "Oui, dans une vingtaine de pays d'Afrique (Orange Money, MTN, Wave, M-Pesa…), grâce à SasPay. Choisis ton pays ci-dessus : l'appli affiche le prix dans ta monnaie. Les frais de l'opérateur s'ajoutent au prix. Ailleurs, on règle le paiement ensemble sur WhatsApp."],
                ["Est-ce un abonnement ?",
                 "Non. Tu achètes un pass de 1 jour, 7 jours, 30 jours, 3 mois, 6 mois ou 1 an. Plus il est long, moins le jour coûte cher. À la fin, tu repasses en gratuit, sauf si tu reprends un pass. Un nouveau pass s'ajoute à la suite du précédent. Seul l'essai gratuit envoie, à sa fin, une demande de paiement sur ton téléphone : rien n'est payé tant que tu ne tapes pas ton code secret."],
                ["Premium m'aide-t-il à gagner ?",
                 "Personne ne peut garantir un gain. Premium te donne plus d'informations, la décision reste la tienne. Mise seulement ce que tu peux te permettre de perdre."]],
        "adult_only": "Réservé aux 18 ans et plus.",
        # Pages légales
        "privacy_title": "Politique de confidentialité", "terms_title": "Conditions d'utilisation",
        "responsible_page_title": "Jeu responsable",
        "legal_updated": "Dernière mise à jour : 19 novembre 2026",
        "to_complete": "à compléter",
    },
    "en": {
        "tab_account": "Account",
        "legal_privacy": "Privacy", "legal_terms": "Terms", "legal_responsible": "Responsible gambling",
        "premium": "Premium", "loading": "Loading…",
        "ad_label": "Ad", "ad_title": "Probalis Premium",
        "ad_text": "Every analysis of every match, ad-free.", "ad_cta": "See offer",
        "lock_pill": "Premium", "lock_title": "Analysis locked",
        "lock_text": "All {n} markets of this match (1X2, goals, handicaps, correct score, halves…) are in Premium, or in your free analysis of the day.",
        "lock_cta": "Go Premium", "lock_free": "With a free account: 1 full analysis a day, on the match of your choice.",
        "free_title": "Your free analysis of the day",
        "free_text": "With your free account you get 1 full analysis a day, on the match of your choice. Use it on this match?",
        "free_signin_text": "Create your free account (Google or e-mail, in a few seconds) to unlock 1 full analysis a day, on the match of your choice.",
        "free_signin_btn": "Sign in for free",
        "free_use": "See this match's analysis",
        "free_used_title": "Today's free analysis already used",
        "free_used_text": "You used it on",
        "free_next": "Next free analysis tomorrow. With Premium, every match is unlocked.",
        "free_this": "Free analysis of the day: this match. The next one will be available tomorrow.",
        # Rewards, referrals, notifications
        "tab_account_short": "My account", "tab_rewards": "Rewards",
        "rw_title": "Rewards",
        "rw_lead": "Your gifts and free analyses. Invite your friends to earn more.",
        "rw_signin": "Sign in to see your rewards and your invitation link.",
        "rw_signin_btn": "Sign in",
        "rw_balance": "Free analyses",
        "rw_balance_help": "Each one opens the full analysis of a match you choose: on the match page, tap “Use a free analysis”.",
        "rw_waiting": "To activate", "rw_history": "History",
        "rw_empty": "No rewards yet. Invite a friend: you earn analyses as soon as they sign up.",
        "inv_title": "Invite your friends",
        "inv_lead": "Share your link. You earn free analyses at every step your friend takes:",
        "inv_signup": "They create their account", "inv_active": "They use Probalis on {d} different days",
        "inv_buy": "They get a Premium pass", "inv_buy_detail": "depending on the pass length",
        "inv_welcome": "And your friend gets {n} free analyses as a welcome gift.",
        "inv_cap": "Sign-ups and activity: up to {n} friends rewarded per month. Purchases: no limit.",
        "inv_link": "Your invitation link", "inv_copy": "Copy", "inv_share_wa": "WhatsApp", "inv_share": "Share",
        "push_title": "Notifications",
        "push_device": "Notifications on this phone",
        "push_device_help": "Today's analyses every morning, your match alerts, your rewards, your gifts and your Premium.",
        "pm_title": "Notify me for", "pm_help": "Tap a moment to turn it on or off (all your match alerts).",
        "pm_pre": "1 h before", "pm_ko": "Kick-off", "pm_goal": "Goals and penalties", "pm_red": "Red cards",
        "pm_ht": "Half-time", "pm_ft": "Full time", "pm_none": "Keep at least one moment.",
        "push_teams": "My teams' alerts",
        "push_teams_help": "For the teams you follow: 1 hour before the match, kick-off, goals, red cards, half-time and "
                           "full time, with the club's crest. With Premium, also: the safest pick, “already won” when a goal "
                           "settles a pick, and how the match picks did. For a single match, tap its bell in the list (it works even "
                           "when this setting is off).",
        "push_daily": "Today's analyses are ready", "push_daily_help": "One notification a day, in the morning.",
        "push_ios": "On iPhone: first add Probalis to your Home Screen (Share button, then “Add to Home Screen”), open it from there, then come back here.",
        "push_unsupported": "This browser doesn't support notifications. Try Chrome.",
        "push_blocked": "Notifications are blocked for Probalis. Allow them in your browser settings, then try again.",
        "push_lost": "This phone removed the permission for notifications. Tap the switch to turn them back on.",
        "ask_push_title": "Get its alerts",
        "ask_push_text": "Goals, half-time and final score.",
        "ask_push_lost_title": "Your alerts are off",
        "ask_push_lost_text": "This phone removed the permission.",
        "ask_push_go": "Turn on", "ask_push_no": "Not now",
        "admin_link": "Open Probalis Office",
        "bonus_use": "Use a free analysis",
        "free_extra": "Free analysis used on this match: it stays open for you.",
        "invp_kicker": "Invitation",
        "invp_title": "Your friend invites you to Probalis",
        "invp_lead": "The real probability of every football match, worked out from market odds. No “sure bets”, just honest numbers.",
        "invp_gift": "{n} free analyses when you sign up",
        "invp_gift_help": "On top of your free analysis every day. Use them on the matches you choose.",
        "invp_perks": ["1 free full analysis a day", "Today's bets ranked by risk level",
                       "Your slip analysed: its real chance of winning", "Our full track record, unfiltered"],
        "invp_cta": "Create my free account",
        "invp_have": "Already have an account? The invitation gift is for new accounts, but you can invite your friends in turn.",
        "invp_have_btn": "See my rewards",
        "invp_bad": "This invitation link is incomplete. You can still create your free account.",
        "meta_match": "1X2, goals, both teams to score, correct score probabilities and fair odds.",
        "bk_meta_match": "win chances, handicap, total points and fair odds.",
        "lk_label": "Locked bet", "lk_times": "Chance and market locked", "lk_coupon_meta": "{n} matches",
        "picks_lock": "The week's most likely bets are for Premium members (except those from your free analysis of the day).",
        "account_title": "My account",
        "signin_title": "Create your free account",
        "signin_text": "Unlock 1 free analysis a day, keep your favourite competitions and go Premium whenever you like.",
        "signin_perks": ["1 free full analysis every day, on the match of your choice",
                         "Your favourite competitions, on all your devices",
                         "Notifications: today's analyses every morning, alerts for your teams and matches",
                         "Premium: every analysis, no ads"],
        "adult_confirm": "I'm 18 or older.",
        "google_btn": "Continue with Google",
        "signin_legal_a": "By continuing, you accept our", "signin_legal_b": "and our",
        "terms_link": "terms of use", "privacy_link": "privacy policy",
        "demo_banner": "Demo mode: Google sign-in, Premium and payments are simulated on this device. Nothing is sent.",
        "plan_title": "Your plan", "plan_free": "Free", "plan_premium": "Premium",
        "free_plan_text": "1 full analysis a day, on the match of your choice, with a few ads.",
        "go_premium": "Go Premium", "extend": "Extend",
        "email_reminders": "Reminder before Premium ends",
        "email_reminders_help": "A notification three days before your pass ends, then on the last day.",
        "email_note": "By email you only get the essentials: welcome, your purchases and Premium, your gifts. Everything else comes as notifications.",
        "prefs_title": "Preferences", "language": "Language",
        "fav_title": "Favourite competitions",
        "fav_help": "Big-match alerts will only cover these competitions. None selected: all of them.",
        "signout": "Sign out", "delete_account": "Delete my account",
        "app_version_web": "Probalis · web version",
        "responsible_title": "Responsible gambling",
        "responsible_text": "Betting should stay fun. Set yourself a budget, never chase your losses and take a break if it becomes stressful.",
        "responsible_link": "Advice and helplines",
        "demo_premium": "Simulate Premium (demo)",
        "premium_kicker": "More analysis, zero ads",
        "premium_lead": "Premium doesn't make any bet a sure thing: it gives you all our probabilities, so you decide with full knowledge.",
        "cmp_free": "Free", "cmp_premium": "Premium",
        "cmp_rows": [["Full match analysis: 90+ markets, fair odds, check your odds (free: with an account)", "1 a day", "Every match"],
                     ["Notification every morning: today's analyses are ready, with the top match", 1, 1],
                     ["No ads", 0, 1],
                     ["5 to 15 safest bets per level depending on the day (3 levels), daily accumulators, full accumulator builder", "#1 of each list", "Everything"],
                     ["Accumulator generator: one or more days, number of matches or target odds, filters", 0, 1],
                     ["Match picks' chance recalculated live (score and minute)", 0, 1],
                     ["Alerts for your teams and for the matches whose bell you tap: 1 hour before, goals, red cards, half-time, full time", 1, 1],
                     ["In those alerts: “Pick won” with the name of the pick, the safest pick and how the match picks did", "Your free match", "Every match"],
                     ["Followed teams and favourite competitions, on all your devices (with an account)", 1, 1],
                     ["Betting record: the accumulators you played, settled by themselves with the real scores, and your results (with an account)", 1, 1]],
        "plans_title": "Pick your pass",
        "plan_day": "1-day pass", "plan_week": "7-day pass", "plan_month": "30-day pass", "plan_quarter": "3-month pass", "plan_half": "6-month pass",
        "plan_year": "1-year pass", "best_value": "Best value",
        "save_note": "Discounts are worked out per day, compared with the 30-day pass.",
        "no_renewal": "One-off payment, no subscription: nothing is ever taken by itself. Even the end-of-trial request waits for your PIN.",
        "country": "Your country", "other_country": "Other country",
        "methods_stripe": "Card, Apple Pay, Google Pay",
        "methods_flutterwave": "Mobile money (Orange Money, MTN, Wave, M-Pesa…) or card",
        "secure_stripe": "Secure payment by Stripe", "secure_flutterwave": "Secure payment by Flutterwave",
        "methods_saspay": "Mobile money: Orange Money, MTN MoMo, Wave, Moov…",
        "secure_saspay": "Secure payment by SasPay. Operator fees are added to the price, shown before you pay.",
        "wa_methods": "Mobile money or another way: we explain how to pay on WhatsApp.",
        "wa_btn": "Contact {n}",
        "wa_secure": "Your pass is switched on for your account as soon as the payment arrives.",
        "faq_pay_wa": ["How do I pay for Premium?",
                       "For now, payment is done with us on WhatsApp, at {n}. Tap “Contact”: your message is already written with the pass you chose. "
                       "We explain how to pay (mobile money or another way) and your pass is switched on for your account as soon as it arrives. Online payment is coming soon."],
        "faq_title": "FAQ",
        "faq": [["What does the free plan include?",
                 "With a free account (Google sign-in), one full analysis a day, on the match of your choice: every probability, fair odds and \"Check your odds\". The chosen match stays the same all day, even on another device. The counter resets every day at midnight (your phone's time)."],
                ["Can I pay with mobile money?",
                 "Yes, in about twenty African countries (Orange Money, MTN, Wave, M-Pesa…), through SasPay. Pick your country above: the app shows the price in your currency. Operator fees are added to the price. Elsewhere, we sort out payment together on WhatsApp."],
                ["Is it a subscription?",
                 "No. You buy a 1-day, 7-day, 30-day, 3-month, 6-month or 1-year pass. The longer it is, the less each day costs. When it ends, you're back on the free plan unless you buy another pass. A new pass is added after the current one. Only the free trial sends, when it ends, a payment request to your phone: nothing is paid until you enter your PIN."],
                ["Does Premium help me win?",
                 "Nobody can guarantee a win. Premium gives you more information; the decision is yours. Only stake what you can afford to lose."]],
        "adult_only": "18+ only.",
        "privacy_title": "Privacy policy", "terms_title": "Terms of use",
        "responsible_page_title": "Responsible gambling",
        "legal_updated": "Last updated: 19 November 2026",
        "to_complete": "to be completed",
    },
}

_JS_EXTRA = {
    "fr": {
        "app_version_android": "Probalis {v} · appli Android",
        "net_slow": "Connexion lente : on charge l'essentiel d'abord.",
        "net_offline": "Pas de connexion Internet.",
        "off_title": "Pas de connexion Internet",
        "off_text": "Probalis a besoin d'Internet pour afficher les analyses du jour. Vérifie ta connexion (données mobiles ou Wi-Fi), puis réessaie.",
        "off_retry": "Réessayer",
        "off_wait": "La page se rechargera toute seule dès que le réseau revient.",
        "net_online": "De nouveau en ligne", "net_close": "Fermer",
        "lk_miss": "Les chiffres n'arrivent pas. Vérifie ta connexion.",
        "nav_error": "Impossible de charger la page. Réessaie.", "loaded": "Page chargée : {t}",
        "plan_free": "Gratuit", "plan_premium": "Premium", "premium_until": "Premium jusqu'au {d}",
        "welcome": "Bienvenue, {n} !", "signed_out": "Tu es déconnecté.", "saved": "Enregistré",
        "adult_required": "Coche la case 18+ pour continuer.",
        "need_signin": "Connecte-toi d'abord : ton Premium sera lié à ton compte.",
        "already_premium": "Tu es Premium jusqu'au {d}. Un nouveau pass s'ajoute à la suite.",
        "pay_btn": "Payer {p}", "per_day": "soit {p} par jour", "from_price": "Dès {p}", "save": "−{n} %",
        "pay_redirect": "Redirection vers le paiement sécurisé…",
        "wa_btn": "Contacter {n}", "wa_open": "Ouverture de WhatsApp…",
        "promo_on": "{name} : −{n} % sur tous les pass", "promo_until": "{name} : −{n} % sur tous les pass, jusqu'au {d}",
        "promo_name": "Promotion",
        "pass_week": "pass 7 jours", "pass_month": "pass 30 jours", "pass_quarter": "pass 3 mois", "pass_half": "pass 6 mois",
        "pass_year": "pass 1 an",
        "trial_title": "Essai gratuit de {n} jours",
        "trial_terms": "Tout le Premium pendant {n} jours, gratuit. La veille de la fin, on te prévient. Le dernier jour, une demande de paiement de {p} ({pass}) arrive sur ton téléphone : tu tapes ton code secret pour continuer, ou tu l'ignores et ton compte repasse en gratuit. Tu peux arrêter l'essai quand tu veux. Frais de l'opérateur en plus.",
        "trial_ok": "J'ai compris : à la fin de l'essai, je reçois une demande de paiement que je peux refuser.",
        "trial_go": "Commencer l'essai gratuit", "trial_phone_bad": "Écris ton numéro mobile money.",
        "trial_need_ok": "Coche la case pour confirmer que tu as compris.",
        "trial_started": "Ton essai Premium a commencé : tout est ouvert jusqu'au {d}.",
        "trial_running": "Essai gratuit en cours jusqu'au {d}. Ce jour-là, une demande de paiement de {p} ({pass}) arrivera sur ton téléphone.",
        "trial_running_card": "Essai gratuit en cours jusqu'au {d}. Ce jour-là, tu recevras un lien pour payer {p} ({pass}).",
        "trial_stopped": "Essai arrêté : tu gardes le Premium jusqu'au {d}, puis ton compte repasse en gratuit. Aucune demande de paiement ne sera envoyée.",
        "trial_cancel": "Arrêter l'essai", "trial_cancel_confirm": "Arrêter l'essai ? Tu gardes le Premium jusqu'à la fin de l'essai, et aucune demande de paiement ne sera envoyée.",
        "trial_cancelled": "Essai arrêté. Aucune demande de paiement ne sera envoyée.",
        "trial_pay_now": "Ton essai gratuit est en cours. Payer maintenant ajoute ce pass après l'essai, et la demande de fin d'essai ne sera pas envoyée. Continuer ?",
        "trial_err_trial_used": "Tu as déjà profité de l'essai gratuit.", "trial_err_phone_used": "Ce numéro a déjà servi pour un essai gratuit.",
        "trial_err_phone": "Ce numéro ne semble pas valide.", "trial_err_trial_off": "L'essai gratuit n'est pas ouvert en ce moment.",
        "trial_err_already_premium": "Tu as déjà le Premium.", "trial_err_adult_required": "Le Premium est réservé aux 18 ans et plus.",
        "trial_err_country": "L'essai gratuit n'est pas encore ouvert dans ce pays.",
        "trial_err_saspay_not_configured": "L'essai gratuit arrive très bientôt.",
        "choice_label": "Comment veux-tu commencer ?", "choice_trial": "Essai gratuit {n} jours",
        "choice_trial_sub": "Rien à payer aujourd'hui", "choice_pay": "Payer maintenant", "choice_pay_sub": "Premium tout de suite, sans essai",
        "trial_after": "Choisis le forfait qui suivra l'essai",
        "trial_card": "Carte bancaire", "trial_momo": "Mobile money", "trial_net": "Réseau", "trial_phone": "Numéro mobile money",
        "wa_msg": "Bonjour Probalis ! Je veux le {plan} ({price}).\nMon compte : {who}\nComment puis-je payer ?",
        "wa_need_signin": "Connecte-toi d'abord : on activera le pass sur ton compte.",
        "pay_pending": "Paiement reçu, activation de ton Premium…",
        "pay_ok": "Premium activé jusqu'au {d}. Merci !",
        "pay_cancel": "Paiement annulé : rien n'a été prélevé.",
        "pay_slow": "Ton paiement est en cours de confirmation. Le Premium s'activera dans quelques minutes.",
        "demo_paid": "Paiement simulé (démo) : Premium activé jusqu'au {d}. Un reçu aurait été envoyé par e-mail.",
        "demo_welcome": "Connexion simulée (démo). Un e-mail de bienvenue aurait été envoyé.",
        "error": "Une erreur est survenue. Réessaie dans un instant.",
        "delete_confirm": "Supprimer ton compte ? Ton profil et tes préférences seront effacés, et un Premium en cours sera perdu. C'est définitif.",
        "deleted": "Ton compte a été supprimé.", "demo_name": "Joueur démo", "other_country": "Autre pays",
        "unsub_news": "C'est fait : tu ne recevras plus les alertes des grands chocs. Tu peux les réactiver ici quand tu veux.",
        "unsub_reminders": "C'est fait : tu ne recevras plus le rappel avant la fin du Premium.",
        "unsub_bad": "Ce lien de désinscription n'est plus valide. Connecte-toi pour régler tes e-mails ici.",
        "free_unlocked": "Analyse débloquée. Bonne lecture !", "free_other": "un autre match",
        "rw_src": {"gift": "Cadeau de Probalis", "referral_signup": "Un ami s'est inscrit", "referral_active": "Un ami utilise Probalis",
                   "referral_purchase": "Un ami a pris un pass", "welcome_bonus": "Bienvenue (invitation)"},
        "rw_dur": {"day": "1 jour", "week": "7 jours", "month": "30 jours", "quarter": "3 mois", "half": "6 mois", "year": "1 an"},
        "rw_premium": "Pass Premium {d}", "rw_an1": "1 analyse de match", "rw_anN": "{n} analyses de match",
        "rw_act_premium": "Activer mon Premium", "rw_act_analyses": "Ajouter à mes analyses",
        "rw_used": "Utilisée le {d}", "rw_expired": "Expirée", "rw_cancelled": "Annulée", "rw_until": "Lien valable jusqu'au {d}",
        "rw_done_premium": "Premium activé jusqu'au {d} !", "rw_done_analyses": "+{n} analyses offertes ajoutées.",
        "rw_claim_wait": "Validation de ton cadeau…",
        "rw_claim_ok": "C'est validé : ta récompense est activée ! Elle t'attend juste en dessous.",
        "rw_claim_other": "Ce cadeau est pour un autre compte. Connecte-toi avec le compte qui a reçu l'e-mail.",
        "rw_claim_bad": "Ce lien n'est plus valide. Demande un nouveau lien à Probalis.",
        "rw_claim_expired": "Ce cadeau a expiré. Écris-nous sur WhatsApp si tu penses que c'est une erreur.",
        "rw_claim_signin": "Connecte-toi pour activer ton cadeau.",
        "inv_copied": "Lien copié",
        "inv_msg": "Je t'invite sur Probalis : les vraies probabilités de chaque match de foot. Inscris-toi avec mon lien, tu reçois {n} analyses offertes : {u}",
        "inv_friends1": "1 ami inscrit grâce à toi", "inv_friendsN": "{n} amis inscrits grâce à toi",
        "bonus_left1": "1 analyse offerte disponible", "bonus_leftN": "{n} analyses offertes disponibles",
        "bonus_done": "Analyse offerte utilisée : ce match est ouvert.", "bonus_none": "Plus d'analyse offerte disponible.",
        "push_on": "Notifications activées sur ce téléphone.", "push_off": "Notifications coupées sur ce téléphone.",
        "push_blocked": "Les notifications sont bloquées pour Probalis. Autorise-les dans les réglages du navigateur.",
        "push_lost": "Tes alertes se sont coupées sur ce téléphone. Rallume-les dans Mon compte.",
        "ios_push_title": "Reçois tes alertes sur cet iPhone",
        "ios_push_text": "Début des matchs que tu suis, résultats et nouvelles analyses : touche « Activer », puis « Autoriser ».",
        "ios_push_go": "Activer", "ios_push_later": "Plus tard",
        "ref_ok": "Invitation prise en compte : tes analyses de bienvenue t'attendent dans Récompenses.",
    },
    "en": {
        "app_version_android": "Probalis {v} · Android app",
        "net_slow": "Slow connection: loading the essentials first.",
        "net_offline": "No internet connection.",
        "off_title": "No internet connection",
        "off_text": "Probalis needs the internet to show today's analyses. Check your connection (mobile data or Wi-Fi), then try again.",
        "off_retry": "Try again",
        "off_wait": "The page will reload by itself as soon as you're back online.",
        "net_online": "Back online", "net_close": "Close",
        "lk_miss": "The figures aren't loading. Check your connection.",
        "nav_error": "Couldn't load the page. Try again.", "loaded": "Page loaded: {t}",
        "plan_free": "Free", "plan_premium": "Premium", "premium_until": "Premium until {d}",
        "welcome": "Welcome, {n}!", "signed_out": "You're signed out.", "saved": "Saved",
        "adult_required": "Tick the 18+ box to continue.",
        "need_signin": "Sign in first: your Premium will be linked to your account.",
        "already_premium": "You're Premium until {d}. A new pass is added after the current one.",
        "pay_btn": "Pay {p}", "per_day": "{p} per day", "from_price": "From {p}", "save": "−{n}%",
        "pay_redirect": "Taking you to the secure payment page…",
        "wa_btn": "Contact {n}", "wa_open": "Opening WhatsApp…",
        "promo_on": "{name}: −{n}% on every pass", "promo_until": "{name}: −{n}% on every pass, until {d}",
        "promo_name": "Sale",
        "pass_week": "7-day pass", "pass_month": "30-day pass", "pass_quarter": "3-month pass", "pass_half": "6-month pass",
        "pass_year": "1-year pass",
        "trial_title": "{n}-day free trial",
        "trial_terms": "All of Premium for {n} days, free. We'll remind you the day before it ends. On the last day, a {p} payment request ({pass}) reaches your phone: enter your PIN to continue, or ignore it and your account goes back to free. You can stop the trial anytime. Operator fees extra.",
        "trial_ok": "I understand: when the trial ends, I get a payment request I can decline.",
        "trial_go": "Start the free trial", "trial_phone_bad": "Enter your mobile money number.",
        "trial_need_ok": "Tick the box to confirm you understand.",
        "trial_started": "Your Premium trial has started: everything is open until {d}.",
        "trial_running": "Free trial until {d}. That day, a {p} payment request ({pass}) will reach your phone.",
        "trial_running_card": "Free trial until {d}. That day, you'll get a link to pay {p} ({pass}).",
        "trial_stopped": "Trial stopped: you keep Premium until {d}, then your account goes back to free. No payment request will be sent.",
        "trial_cancel": "Stop the trial", "trial_cancel_confirm": "Stop the trial? You keep Premium until the trial ends, and no payment request will be sent.",
        "trial_cancelled": "Trial stopped. No payment request will be sent.",
        "trial_pay_now": "Your free trial is running. Paying now adds this pass after the trial, and no end-of-trial request will be sent. Continue?",
        "trial_err_trial_used": "You've already used the free trial.", "trial_err_phone_used": "This number was already used for a free trial.",
        "trial_err_phone": "This number doesn't look valid.", "trial_err_trial_off": "The free trial isn't open right now.",
        "trial_err_already_premium": "You already have Premium.", "trial_err_adult_required": "Premium is for adults (18+) only.",
        "trial_err_country": "The free trial isn't open in this country yet.",
        "trial_err_saspay_not_configured": "The free trial is coming very soon.",
        "choice_label": "How do you want to start?", "choice_trial": "{n}-day free trial",
        "choice_trial_sub": "Nothing to pay today", "choice_pay": "Pay now", "choice_pay_sub": "Premium right away, no trial",
        "trial_after": "Pick the plan that follows the trial",
        "trial_card": "Bank card", "trial_momo": "Mobile money", "trial_net": "Network", "trial_phone": "Mobile money number",
        "wa_msg": "Hello Probalis! I'd like the {plan} ({price}).\nMy account: {who}\nHow can I pay?",
        "wa_need_signin": "Sign in first: we'll switch the pass on for your account.",
        "pay_pending": "Payment received, activating your Premium…",
        "pay_ok": "Premium active until {d}. Thank you!",
        "pay_cancel": "Payment cancelled: you haven't been charged.",
        "pay_slow": "Your payment is being confirmed. Premium will be active within a few minutes.",
        "demo_paid": "Simulated payment (demo): Premium active until {d}. A receipt would have been emailed.",
        "demo_welcome": "Simulated sign-in (demo). A welcome email would have been sent.",
        "error": "Something went wrong. Try again in a moment.",
        "delete_confirm": "Delete your account? Your profile and preferences will be erased, and any running Premium will be lost. This can't be undone.",
        "deleted": "Your account has been deleted.", "demo_name": "Demo player", "other_country": "Other country",
        "unsub_news": "Done: you won't get big-match alerts any more. You can turn them back on here at any time.",
        "unsub_reminders": "Done: you won't get the reminder before your Premium ends any more.",
        "unsub_bad": "This unsubscribe link is no longer valid. Sign in to manage your emails here.",
        "free_unlocked": "Analysis unlocked. Enjoy!", "free_other": "another match",
        "rw_src": {"gift": "Gift from Probalis", "referral_signup": "A friend signed up", "referral_active": "A friend uses Probalis",
                   "referral_purchase": "A friend got a pass", "welcome_bonus": "Welcome (invitation)"},
        "rw_dur": {"day": "1-day", "week": "7-day", "month": "30-day", "quarter": "3-month", "half": "6-month", "year": "1-year"},
        "rw_premium": "{d} Premium pass", "rw_an1": "1 match analysis", "rw_anN": "{n} match analyses",
        "rw_act_premium": "Activate my Premium", "rw_act_analyses": "Add to my analyses",
        "rw_used": "Used on {d}", "rw_expired": "Expired", "rw_cancelled": "Cancelled", "rw_until": "Link valid until {d}",
        "rw_done_premium": "Premium on until {d}!", "rw_done_analyses": "+{n} free analyses added.",
        "rw_claim_wait": "Validating your gift…",
        "rw_claim_ok": "Done: your reward is activated! It's waiting for you just below.",
        "rw_claim_other": "This gift is for another account. Sign in with the account that received the email.",
        "rw_claim_bad": "This link is no longer valid. Ask Probalis for a new one.",
        "rw_claim_expired": "This gift has expired. Message us on WhatsApp if you think it's a mistake.",
        "rw_claim_signin": "Sign in to activate your gift.",
        "inv_copied": "Link copied",
        "inv_msg": "Join me on Probalis: the real probability of every football match. Sign up with my link and you get {n} free analyses: {u}",
        "inv_friends1": "1 friend signed up thanks to you", "inv_friendsN": "{n} friends signed up thanks to you",
        "bonus_left1": "1 free analysis available", "bonus_leftN": "{n} free analyses available",
        "bonus_done": "Free analysis used: this match is open.", "bonus_none": "No free analysis left.",
        "push_on": "Notifications on for this phone.", "push_off": "Notifications off for this phone.",
        "push_blocked": "Notifications are blocked for Probalis. Allow them in your browser settings.",
        "push_lost": "Your alerts went off on this phone. Turn them back on in My account.",
        "ios_push_title": "Get your alerts on this iPhone",
        "ios_push_text": "Kick-offs of the matches you follow, results and new analyses: tap “Turn on”, then “Allow”.",
        "ios_push_go": "Turn on", "ios_push_later": "Later",
        "ref_ok": "Invitation received: your welcome analyses are waiting in Rewards.",
    },
}

# --- Paris du jour, ticket, historique (ajoutés le 19/11/2026) ---------------------------------------------
_BETS = {
    "fr": {
        "bets_kicker": "Paris du jour", "bets_h1": "Les plus sûrs du jour",
        "bets_lead": "Pour chaque niveau de risque, nos paris les plus probables du jour (5, jusqu'à 15 les jours chargés), sur des marchés classiques que tous les bookmakers proposent. Ils sont enregistrés avant les matchs : les résultats arrivent dans l'Historique.",
        "tiers_label": "Niveau de risque",
        "tier_safe": "Prudent", "tier_balanced": "Équilibré", "tier_bold": "Audacieux",
        "tier_safe_help": "Environ 7 à 8 chances sur 10 · cotes justes de 1,25 à 1,45",
        "tier_balanced_help": "Environ 6 chances sur 10 · cotes justes de 1,45 à 1,80",
        "tier_bold_help": "Environ 4 à 5 chances sur 10 · cotes justes de 2 à 2,80",
        "times_ten": "≈ {n} fois sur 10",
        "pct_explain": "80 % veut dire : sur 10 paris comme celui-ci, environ 8 passent et 2 perdent. Jamais 10 sur 10.",
        "book_est": "≈ {o} chez un bookmaker", "add_coupon": "Ajouter au ticket", "started": "Commencé",
        "res_won": "Gagné", "res_lost": "Perdu", "res_void": "Remboursé", "res_wait": "En attente",
        "res_live": "en cours", "vd_live_won": "Déjà validé", "vd_live_lost": "Déjà perdu",
        "no_picks_day": "Pas de pari retenu ce jour-là : trop peu de matchs fiables (le football féminin est mis de côté).",
        "no_picks": "Pas encore de paris du jour : reviens quand les prochains matchs seront annoncés.",
        "coupons_title": "Coupons du jour",
        "coupons_lead": "Des combinés tout prêts pour une cote d'environ 2, 3 ou 5, avec le moins de matchs possible : chaque match en plus te fait payer une marge de plus au bookmaker.",
        "coupon_target": "Cote ≈ {n}", "coupon_meta": "{n} matchs · chance {p}",
        "coupon_book": "Cote estimée chez un bookmaker", "coupon_fair": "cote juste {o}",
        "coupon_load": "Mettre dans mon ticket", "no_coupons": "Pas de coupon ce jour-là.",
        "lock_anon": "Connecte-toi gratuitement pour voir le n°1 de chaque liste.",
        "lock_signed": "Gratuit : le n°1 de chaque liste. Premium : tous les paris de chaque niveau et les coupons du jour.",
        "signin_cta": "Se connecter", "coupons_lock": "Coupons du jour réservés à Premium.",
        "est_note": "Cote bookmaker estimée = cote juste moins une marge d'environ 5 %. Vérifie toujours la vraie cote chez ton bookmaker.",
        "see_history": "Voir l'historique",
        "tk_swap_btn": "Remplacer", "tk_today": "Aujourd'hui",
        "team_scores2": "{team} marque 2 buts ou plus",
        "btts_yes_long": "Les deux équipes marquent", "btts_no_long": "Au moins une équipe ne marque pas",
        # Ticket
        "ticket_kicker": "Constructeur de coupons", "ticket_h1": "Mon ticket",
        "ticket_lead": "Construis ton coupon : Probalis calcule la vraie chance qu'il passe, repère le match le plus risqué et te dit si la cote de ton bookmaker vaut le coup.",
        "mode_label": "Mode", "mode_mine": "Mon coupon", "mode_target": "Cote cible", "mode_count": "Nb de matchs",
        "mode_mine_help": "Ajoute tes paris (bouton + dans l'onglet Paris, sur la page d'un match, ou ci-dessous).",
        "mode_target_help": "Donne la cote que tu veux : l'appli construit le coupon le plus solide pour l'atteindre.",
        "mode_count_help": "Choisis le nombre de matchs et le niveau : l'appli prend les paris les plus sûrs du jour.",
        "mine_empty": "Ton ticket est vide. Ajoute des paris avec le bouton + de l'onglet Paris, depuis la page d'un match, ou ici.",
        "add_match": "Ajouter un pari", "pick_day": "Jour", "pick_match": "Match", "pick_bet": "Pari",
        "add_btn": "Ajouter au ticket", "clear_all": "Tout effacer",
        "an_your_odds": "Cote totale chez ton bookmaker (facultatif)",
        "target_label": "Cote voulue", "count_label": "Nombre de matchs", "level_label": "Niveau", "build_btn": "Construire",
        "same_odds_title": "Même cote, plus ou moins de matchs",
        "same_odds_text": "À cote égale, moins de matchs = plus de chance : le bookmaker prend sa marge sur chaque sélection.",
        "use_this": "Mettre dans mon ticket", "share_ticket": "Partager",
        "ticket_note": "Les chances viennent de notre modèle : ce sont des estimations, pas des certitudes. Un combiné perd dès qu'une seule sélection perd.",
        "auto_lock": "Les modes « Cote cible » et « Nombre de matchs » sont réservés à Premium.",
        "mine_lock_anon": "Connecte-toi gratuitement pour analyser ton ticket (jusqu'à 3 matchs). Premium : nombre de matchs illimité.",
        "mine_lock_free": "Gratuit : analyse jusqu'à 3 matchs. Premium : nombre de matchs illimité.",
        # Historique
        "hist_kicker": "Nos résultats, sans maquillage", "hist_h1": "Historique",
        "hist_lead": "Chaque jour, les paris du jour et les coupons sont enregistrés avant les matchs, puis réglés automatiquement : pendant le match dès qu'un pari est déjà gagné ou perdu, sinon avec le score final. Rien n'est effacé.",
        "hist_since": "Depuis le {d}", "hist_empty": "Le suivi commence aujourd'hui : les premiers résultats arriveront après les matchs.",
        "hist_rate": "réussite", "hist_announced": "annoncé {p} en moyenne", "hist_n": "{won} gagnés sur {n}",
        "hist_calib": "Annoncé {a} → réel {r}", "hist_too_few": "Pas encore assez de paris réglés pour juger : il en faut au moins 30 par niveau.",
        "hist_days": "Jour par jour", "hist_coupons": "Coupons du jour", "hist_pending": "en attente",
        "sim_title": "Simulation sur la saison 2025/26",
        "sim_lead": "Les mêmes règles appliquées après coup à toute la saison 2025/26 ({n} matchs, {leagues} championnats), sans connaître les résultats à l'avance. C'est une simulation, pas un historique réel.",
        "sim_rate": "{r} de réussite pour {a} annoncés ({n} paris)",
        "sim_coupon": "Coupon cote ≈ {t} : {r} de réussite pour {a} annoncés ({n} coupons)",
        "sim_roi": "Gain ou perte à la cote estimée du bookmaker : {r}",
        "sim_note": "Les chances viennent du modèle calé sur les cotes moyennes d'avant-match. Le gain ou la perte est calculé comme si chaque pari avait été joué à la cote estimée du bookmaker (cote juste moins 5 %) : même quand la réussite colle à la chance annoncée, cette marge fait perdre un peu d'argent à long terme.",
    },
    "en": {
        "bets_kicker": "Today's bets", "bets_h1": "Today's safest bets",
        "bets_lead": "For each risk level, our most likely bets of the day (5, up to 15 on busy days), on standard markets every bookmaker offers. They're recorded before kick-off: results show up in History.",
        "tiers_label": "Risk level",
        "tier_safe": "Safe", "tier_balanced": "Balanced", "tier_bold": "Bold",
        "tier_safe_help": "About 7 to 8 chances in 10 · fair odds 1.25 to 1.45",
        "tier_balanced_help": "About 6 chances in 10 · fair odds 1.45 to 1.80",
        "tier_bold_help": "About 4 to 5 chances in 10 · fair odds 2.00 to 2.80",
        "times_ten": "≈ {n} in 10",
        "pct_explain": "80% means: out of 10 bets like this one, about 8 win and 2 lose. Never 10 out of 10.",
        "book_est": "≈ {o} at a bookmaker", "add_coupon": "Add to slip", "started": "Started",
        "res_won": "Won", "res_lost": "Lost", "res_void": "Void", "res_wait": "Pending",
        "res_live": "in play", "vd_live_won": "Already won", "vd_live_lost": "Already lost",
        "no_picks_day": "No pick that day: too few reliable matches (women's football is left out).",
        "no_picks": "No bets of the day yet: come back when the next matches are announced.",
        "coupons_title": "Accumulators of the day",
        "coupons_lead": "Ready-made accas at odds of about 2, 3 or 5, with as few matches as possible: every extra match makes you pay the bookmaker's margin once more.",
        "coupon_target": "Odds ≈ {n}", "coupon_meta": "{n} matches · {p} chance",
        "coupon_book": "Estimated bookmaker odds", "coupon_fair": "fair odds {o}",
        "coupon_load": "Load into my slip", "no_coupons": "No accumulator that day.",
        "lock_anon": "Sign in for free to see the #1 of each list.",
        "lock_signed": "Free: the #1 of each list. Premium: all the bets of each level and the daily accumulators.",
        "signin_cta": "Sign in", "coupons_lock": "Daily accumulators are for Premium members.",
        "est_note": "Estimated bookmaker odds = fair odds minus a margin of about 5%. Always check the real price at your bookmaker.",
        "see_history": "See history",
        "tk_swap_btn": "Swap it", "tk_today": "Today",
        "team_scores2": "{team} to score 2+",
        "btts_yes_long": "Both teams to score", "btts_no_long": "At least one team fails to score",
        "ticket_kicker": "Accumulator builder", "ticket_h1": "My slip",
        "ticket_lead": "Build your accumulator: Probalis works out the real chance it wins, spots the riskiest match and tells you whether your bookmaker's price is worth it.",
        "mode_label": "Mode", "mode_mine": "My slip", "mode_target": "Target odds", "mode_count": "No. of matches",
        "mode_mine_help": "Add your bets (+ button in the Bets tab, on a match page, or below).",
        "mode_target_help": "Enter the odds you want: the app builds the most solid accumulator to reach them.",
        "mode_count_help": "Pick the number of matches and the level: the app takes the day's safest bets.",
        "mine_empty": "Your slip is empty. Add bets with the + button in the Bets tab, from a match page, or here.",
        "add_match": "Add a bet", "pick_day": "Day", "pick_match": "Match", "pick_bet": "Bet",
        "add_btn": "Add to slip", "clear_all": "Clear all",
        "an_your_odds": "Total odds at your bookmaker (optional)",
        "target_label": "Target odds", "count_label": "Number of matches", "level_label": "Level", "build_btn": "Build",
        "same_odds_title": "Same odds, more or fewer matches",
        "same_odds_text": "At equal odds, fewer matches = more chance: the bookmaker takes its margin on every selection.",
        "use_this": "Load into my slip", "share_ticket": "Share",
        "ticket_note": "Chances come from our model: they're estimates, not certainties. An accumulator loses as soon as one selection loses.",
        "auto_lock": "“Target odds” and “Number of matches” are for Premium members.",
        "mine_lock_anon": "Sign in for free to analyse your slip (up to 3 matches). Premium: unlimited matches.",
        "mine_lock_free": "Free: analysis of up to 3 matches. Premium: unlimited matches.",
        "hist_kicker": "Our results, no make-up", "hist_h1": "History",
        "hist_lead": "Every day, the bets of the day and the accumulators are recorded before kick-off, then settled automatically: during the match as soon as a bet is already won or lost, otherwise with the final score. Nothing is deleted.",
        "hist_since": "Since {d}", "hist_empty": "Tracking starts today: the first results will come in after the matches.",
        "hist_rate": "won", "hist_announced": "{p} announced on average", "hist_n": "{won} won out of {n}",
        "hist_calib": "Announced {a} → actual {r}", "hist_too_few": "Not enough settled bets to judge yet: we need at least 30 per level.",
        "hist_days": "Day by day", "hist_coupons": "Accumulators of the day", "hist_pending": "pending",
        "sim_title": "Simulation on the 2025/26 season",
        "sim_lead": "The same rules applied afterwards to the whole 2025/26 season ({n} matches, {leagues} leagues), without knowing the results in advance. It's a simulation, not a real track record.",
        "sim_rate": "{r} won for {a} announced ({n} bets)",
        "sim_coupon": "Accumulator at odds ≈ {t}: {r} won for {a} announced ({n} accas)",
        "sim_roi": "Profit or loss at the estimated bookmaker odds: {r}",
        "sim_note": "The chances come from the model calibrated on the average pre-match odds. Profit or loss is computed as if each bet had been placed at the estimated bookmaker odds (fair odds minus 5%): even when the hit rate matches the announced chance, that margin loses a little money in the long run.",
    },
}

_BETS_JS = {
    "fr": {
        "tk_added": "Ajouté au ticket ({n})", "tk_replaced": "Pari remplacé pour ce match ({n})",
        "tk_started": "Ce match a déjà commencé.",
        "tk_loaded": "Coupon mis dans ton ticket", "tk_removed": "Retiré du ticket",
        "tk_chance": "Chance que le ticket passe", "tk_times": "≈ {n} fois sur 10", "tk_times100": "≈ {n} fois sur 100",
        "tk_times_low": "Moins de 1 fois sur 100",
        "tk_fair": "Cote juste", "tk_book": "Cote estimée chez un bookmaker",
        "tk_weak": "Maillon faible : {l} ({p}).",
        "tk_swap": "Remplace-le par « {l} » ({p}) : ta chance passe à {c}, pour une cote d'environ {o}.",
        "tk_drop": "Sans ce match : chance {c}, cote d'environ {o}.",
        "tk_n": "{n} matchs", "tk_1": "1 match", "tk_k": "{k} matchs", "tk_kc": "chance {p}",
        "tk_share_head": "Mon ticket Probalis", "tk_share_chance": "Chance estimée : {p} · cote juste {f}",
        "tk_none": "Pas assez de matchs ce jour-là pour ce coupon. Essaie un autre jour ou une autre cote.",
        "tk_low": "peu de données", "tk_grp_foot": "Foot", "tk_grp_basket": "Basket", "tk_lock_more": "Gratuit : analyse jusqu'à 3 matchs. Passe Premium pour un nombre de matchs illimité.",
        "tk_choose": "Choisir…", "tk_today": "Aujourd'hui", "tk_tomorrow": "Demain",
        "tk_verdict_none": "Entre la cote totale de ton bookmaker pour savoir si elle vaut le coup.",
        "tk_loading": "Chargement des matchs…", "tk_load_err": "Impossible de charger les matchs. Réessaie.",
        "tk_lim_anon": "Connecte-toi gratuitement : tu pourras ajouter ici les paris de ton analyse gratuite du jour. Premium : tous les matchs.",
        "tk_lim_none": "Choisis d'abord ton analyse gratuite du jour sur la page d'un match : ses paris s'ajouteront ici. Premium : tous les matchs.",
        "tk_lim_free": "Gratuit : les paris du match de ton analyse gratuite du jour. Premium : tous les matchs.",
        "tk_cleared": "Ticket vidé", "tk_started_short": "commencé", "tk_remove": "Retirer",
        "tk_use": "Mettre dans mon ticket", "tk_same_title": "Même cote, plus ou moins de matchs",
        "tk_same_text": "À cote égale, moins de matchs = plus de chance : le bookmaker prend sa marge sur chaque sélection.",
        "tk_bad_target": "Entre une cote entre 1,5 et 100, par exemple 3.",
        "tk_explain10": "Sur 10 tickets comme celui-ci, environ {w} {wv} et {l} {lv}. Jamais 10 sur 10.",
        "tk_explain100": "Sur 100 tickets comme celui-ci, environ {w} {wv} : c'est un coup de chance, pas un calcul sûr.",
        "tk_explain_low": "Sur 100 tickets comme celui-ci, il est probable qu'aucun ne passe. Moins de matchs = plus de chance.",
        "tk_win1": "passe", "tk_winN": "passent", "tk_lose1": "perd", "tk_loseN": "perdent",
    },
    "en": {
        "tk_added": "Added to slip ({n})", "tk_replaced": "Bet replaced for this match ({n})",
        "tk_started": "This match has already started.",
        "tk_loaded": "Accumulator loaded into your slip", "tk_removed": "Removed from slip",
        "tk_chance": "Chance the slip wins", "tk_times": "≈ {n} in 10", "tk_times100": "≈ {n} in 100",
        "tk_times_low": "Less than 1 in 100",
        "tk_fair": "Fair odds", "tk_book": "Estimated bookmaker odds",
        "tk_weak": "Weakest link: {l} ({p}).",
        "tk_swap": "Swap it for “{l}” ({p}): your chance goes up to {c}, at odds of about {o}.",
        "tk_drop": "Without this match: {c} chance, odds of about {o}.",
        "tk_n": "{n} matches", "tk_1": "1 match", "tk_k": "{k} matches", "tk_kc": "{p} chance",
        "tk_share_head": "My Probalis slip", "tk_share_chance": "Estimated chance: {p} · fair odds {f}",
        "tk_none": "Not enough matches that day for this accumulator. Try another day or other odds.",
        "tk_low": "little data", "tk_grp_foot": "Football", "tk_grp_basket": "Basketball", "tk_lock_more": "Free: analysis of up to 3 matches. Go Premium for unlimited matches.",
        "tk_choose": "Choose…", "tk_today": "Today", "tk_tomorrow": "Tomorrow",
        "tk_verdict_none": "Enter your bookmaker's total odds to see whether they're worth it.",
        "tk_loading": "Loading matches…", "tk_load_err": "Couldn't load the matches. Try again.",
        "tk_lim_anon": "Sign in for free to add the bets of your free daily analysis here. Premium: every match.",
        "tk_lim_none": "First pick your free daily analysis on a match page: its bets can then be added here. Premium: every match.",
        "tk_lim_free": "Free: the bets of your free daily analysis match. Premium: every match.",
        "tk_cleared": "Slip cleared", "tk_started_short": "started", "tk_remove": "Remove",
        "tk_use": "Load into my slip", "tk_same_title": "Same odds, more or fewer matches",
        "tk_same_text": "At equal odds, fewer matches = more chance: the bookmaker takes its margin on every selection.",
        "tk_bad_target": "Enter odds between 1.5 and 100, for example 3.",
        "tk_explain10": "Out of 10 slips like this one, about {w} {wv} and {l} {lv}. Never 10 out of 10.",
        "tk_explain100": "Out of 100 slips like this one, about {w} {wv}: that's luck, not a safe bet.",
        "tk_explain_low": "Out of 100 slips like this one, probably none will win. Fewer matches = more chance.",
        "tk_win1": "wins", "tk_winN": "win", "tk_lose1": "loses", "tk_loseN": "lose",
    },
}

# --- Verdicts, « pourquoi », corners et cartons, historique des analyses (ajoutés le 21/11/2026) ----------
_V2 = {
    "fr": {
        "corners_word": "corners", "cards_word": "cartons", "more_corners": "Plus de corners",
        "more_cards": "Plus de cartons", "equal_word": "{what} : égalité",
        "vd_title": "Les paris du match", "vd_title_old": "Verdicts",
        "vd_lead": "OUI ou NON, avec la chance que ce soit la bonne réponse. Jamais une certitude.",
        "how_title": "Comment c'est calculé ?", "fair_title": "C'est quoi, la cote juste ?", "chances_title": "Qui peut gagner ?",
        "vd_rules": "Au plus 3 paris de types différents, avec au moins 60 % de chance et une cote d'au moins 1,30.",
        "vd_odds": "cote ≈ {o}",
        "vd_none": "Aucun pari assez sûr à une cote de 1,30 ou plus sur ce match : il faut au moins 60 % de chance. Les chances de chaque marché restent dans les autres onglets.",
        "vd_picks_proof": "Sur la saison {season}, testée sans que le moteur l'ait vue, ces paris ont réussi {won} fois sur {n} ({rate}) pour {ann} annoncés, à une cote estimée de {odds} en moyenne.",
        "vd_best": "Le plus sûr", "vd_yes": "OUI", "vd_no": "NON", "vd_open": "SERRÉ",
        "vd_open_help": "Trop serré pour trancher : ni oui ni non à plus de 55 %.",
        "vd_proof": "Ce type de pari a réussi {won} fois sur {n} ({rate}) sur la saison {season}.",
        "vd_proof_none": "Aucun verdict n'est une certitude : sur 10 verdicts à {pct}, environ {miss} ne passent pas.",
        "vd_note": "Le pourcentage est la chance que la réponse (OUI ou NON) soit la bonne. La cote est une estimation : la cote juste moins la marge habituelle d'un bookmaker (environ 5 %) ; compare-la à celle du tien.",
        "vd_q_win": "{team} gagne ?", "vd_q_dc": "{sel} ?", "vd_q_ou": "Plus de {line} buts ?",
        "vd_q_btts": "Les deux équipes marquent ?", "vd_q_tt": "{team} marque ?",
        "vd_q_co": "Plus de {line} corners ?", "vd_q_ca": "Plus de {line} cartons ?",
        "vd_partial": "Corners et cartons estimés à partir du championnat de chaque club (un des deux sans données : estimation moins sûre).",
        "why_title": "Pourquoi", "why_lead": "Les raisons de cette analyse, en buts attendus.",
        "mot_title": "Le mot de Probalis",
        "tie_title": "Match retour", "tie_first": "Match aller le {date} : {a} {sa} – {sh} {h}.",
        "tie_level": "Égalité au cumul : le vainqueur de ce match se qualifie. Un nul mène à la prolongation ou aux tirs au but, selon le règlement de la coupe.",
        "tie_need": "{lead} mène de {n} au cumul : un nul lui suffit. {other} doit gagner par {n} d'écart pour égaliser au cumul (prolongation ou tirs au but), par {n1} pour se qualifier directement.",
        "tie_q_title": "Chances de qualification à la fin du temps réglementaire",
        "tie_q_team": "{team} qualifié", "tie_q_x": "Égalité au cumul", "goal_word": "but",
        "mot_angle": "Meilleur angle", "mot_risk": "Risque principal", "mot_avoid": "À éviter",
        "mot_angle_txt": "« {q} » {ans} à {pct}, cote ≈ {o}.",
        "mot_angle_none": "Aucun pari assez sûr à une cote de 1,30 ou plus sur ce match.",
        "mot_risk_txt": "{what} : {pct}, {times}.",
        "mot_r_draw": "un match nul", "mot_r_win": "victoire {team}", "mot_r_goals_max1": "1 but au plus",
        "mot_r_goals_max": "{n} buts au plus", "mot_r_goals_min": "{n} buts ou plus",
        "mot_r_btts": "les deux équipes marquent", "mot_r_btts_no": "une des deux équipes ne marque pas",
        "mot_r_blank": "{team} ne marque pas", "mot_r_scores": "{team} marque",
        "mot_r_corners_max": "{n} corners au plus", "mot_r_corners_min": "{n} corners ou plus",
        "mot_r_cards_max": "{n} cartons au plus", "mot_r_cards_min": "{n} cartons ou plus",
        "mot_a_fav_coin": "{sel} : seulement {pct}, presque pile ou face.",
        "mot_a_fav_low": "{sel} : seulement {pct}, moins d'une chance sur deux.",
        "mot_a_coin": "« {q} » : presque pile ou face ({pct} pour le OUI).",
        "mot_a_score": "Le score exact : même le plus probable ({score}) n'arrive que {pct} du temps.",
        "mot_proof": "Rien d'inventé : chaque phrase reprend un chiffre de l'analyse. Sur la saison {season}, testée sans que le moteur l'ait vue, le risque principal est arrivé {rr} du temps pour {ra} annoncés, et les paris « à éviter » n'ont réussi que {ar} du temps.",
        "counts_none": "Pas de chiffres de corners ni de cartons gratuits pour cette compétition.",
        "counts_none_cup": "Pas de corners ni de cartons pour ce match : aucun des deux clubs n'a de chiffres gratuits dans son championnat.",
        "counts_title": "Corners et cartons attendus",
        "counts_line": "{h} – {a} corners · {ch} – {ca} cartons",
        # Historique des analyses
        "ha_title": "Analyses des derniers jours", "ha_lead": "Chaque match analysé, son score final et ses verdicts : justes ou faux.",
        "ha_yesterday": "Hier", "ha_before": "Avant-hier", "ha_week": "7 jours",
        "ha_none": "Pas encore d'analyse terminée pour ce jour.",
        "ha_day": "{won} verdicts justes sur {n} ({rate}) pour {ann} annoncés",
        "ha_best": "Verdict « le plus sûr » : {won} sur {n} ({rate})",
        "ha_pending": "En attente du résultat", "ha_void": "Match reporté ou annulé",
        "ha_unverif": "Non vérifiable (pas de chiffres gratuits)",
        "ha_pending_st": "En attente des chiffres de corners et cartons",
        "ha_wait_st": "Corners et cartons : en attente des chiffres, publiés en général environ 2 h après la fin du match (2 à 4 jours pour quelques petits championnats). Ces verdicts seront jugés tout seuls dès leur publication.",
        "ha_engine_v1": "Ancien moteur", "ha_open_match": "Voir les verdicts",
        "ha_past_match": "Ce match est terminé. Voici ce que disait notre analyse.",
        "rel_title": "Fiabilité vérifiée",
        "pk_why": "Pourquoi",
        "rel_tested": "matchs testés sur la saison {season}, que le moteur n'avait jamais vue",
        "rel_best": "des paris du match (3 au plus, cote de 1,30 ou plus) justes sur ce test ({a} annoncés)",
        "tk_same_match": "Deux choix viennent du même match : ils sont liés, la vraie chance du ticket peut être différente.",
        "yesterday_title": "Hier",
        "yesterday_line": "{won} paris gagnés sur {n} ({rate})",
        "vd_res_won": "Juste", "vd_res_lost": "Faux", "vd_res_void": "Match reporté ou annulé",
        "vd_res_nv": "Non vérifiable (pas de chiffres gratuits)",
        "vd_res_open": "Serré : ne compte pas dans le bilan",
        # Forme et face-à-face (fiche match, gratuit)
        "form_title": "Forme et face-à-face",
        "form_lead": "Les 5 derniers matchs de chaque équipe, dans les compétitions que nous suivons.",
        "form_order": "Du plus ancien au plus récent",
        "form_r_W": "V", "form_r_D": "N", "form_r_L": "D",
        "form_rl_W": "Victoire", "form_rl_D": "Nul", "form_rl_L": "Défaite",
        "form_goals": "{gf} buts marqués, {ga} encaissés",
        "form_home": "domicile", "form_away": "extérieur",
        "form_see": "Voir les {n} matchs",
        "form_none": "Pas de match récent dans nos données.",
        "form_comp_other": "Championnat",
        "h2h_title": "Face-à-face",
        "h2h_last": "Sur leurs {n} dernières rencontres",
        "h2h_last1": "Sur leur dernière rencontre",
        "h2h_draws": "nul",
        "h2h_none": "Pas de rencontre entre ces deux équipes ces dernières saisons.",
        "form_note": "Simple rappel des résultats : ils sont déjà pris en compte dans le calcul.",
        "duel_title": "Les deux équipes en chiffres",
        "duel_lead": "Sur leurs {n} derniers matchs. En vert, la meilleure des deux.",
        "duel_lead_mixed": "Sur leurs derniers matchs ({nh} pour {h}, {na} pour {a}). En vert, la meilleure des deux.",
        "duel_pts": "Points par match", "duel_gf": "Buts marqués par match", "duel_ga": "Buts encaissés par match",
        "duel_cs": "Matchs sans encaisser", "duel_btts": "Les deux équipes ont marqué", "duel_o25": "Plus de 2,5 buts",
        "tab_odds": "Cotes",
        "odds_lead": "Entre la cote de ton bookmaker pour savoir si c'est un bon prix, et compare notre chance aux cotes du marché.",
        "ha_void_short": "Reporté", "ha_ok": "justes", "ha_pending_short": "En attente", "ha_live": "déjà joués · en cours",
        "ha_old_day": "Ce jour-là, seules les listes de paris étaient enregistrées (ancien moteur) : pas encore de verdicts par match.",
        "ha_note": "Chaque verdict est enregistré avant le coup d'envoi, puis jugé avec le score final (ou pendant le match, dès qu'il est déjà joué). Les verdicts « serré » ne comptent pas. Corners et cartons : jugés dès que les chiffres sont publiés (environ 2 h après le match, 2 à 4 jours pour quelques petits championnats) ; non vérifiables après une prolongation et pour la Frauen-Bundesliga et la Serie A féminine.",
        "ha_past_title": "ce que disait l'analyse", "ha_final": "Match terminé",
        "ha_said": "Ce que donnait l'analyse", "ha_top_score": "Score le plus probable : {s}",
        "ha_see_today": "Voir les matchs à venir",
        "hist_old_engine": "Ancien moteur", "hist_bets_title": "Paris du jour : le bilan",
        "fam_label": "Type de pari", "fam_all": "Tous", "fam_result": "Résultat", "fam_goals": "Buts",
        "fam_btts": "Les deux marquent", "fam_team": "Une équipe marque",
        "fam_empty": "Pas de pari de ce type à ce niveau ce jour-là. Essaie un autre niveau, ou « Tous ».",
        "fam_none_day": "Les filtres par type de pari n'existaient pas encore ce jour-là.",
        "fam_lock": "Filtre réservé au Premium : les paris les plus sûrs de ce type, à chaque niveau.",
        "per_label": "Période", "per_yday": "Hier", "per_d7": "7 jours", "per_d30": "30 jours", "per_all": "Depuis le début",
        "per_range": "Du {a} au {b}",
        "per_short": "Sur si peu de jours, le hasard pèse lourd : juge plutôt sur 30 jours ou depuis le début.",
        "hist_fams": "Par type de pari",
        "hist_fams_lead": "Les listes des filtres de l'onglet Paris (Résultat, Buts…), enregistrées avant les matchs et réglées comme les autres.",
        "nf_title": "Page introuvable", "nf_text": "Cette page n'existe pas ou plus. Les matchs terminés sont dans l'historique des analyses.",
        "nf_back": "Accueil de l'appli",
    },
    "en": {
        "corners_word": "corners", "cards_word": "cards", "more_corners": "More corners",
        "more_cards": "More cards", "equal_word": "{what}: level",
        "vd_title": "Match picks", "vd_title_old": "Verdicts",
        "vd_lead": "YES or NO, with the chance that it is the right answer. Never a certainty.",
        "how_title": "How is this worked out?", "fair_title": "What are fair odds?", "chances_title": "Who can win?",
        "vd_rules": "Up to 3 bets of different kinds, with at least a 60% chance and odds of at least 1.30.",
        "vd_odds": "odds ≈ {o}",
        "vd_none": "No bet safe enough at odds of 1.30 or more in this match: at least a 60% chance is needed. The chances of every market are still in the other tabs.",
        "vd_picks_proof": "In the {season} season, tested without the engine having seen it, these picks came true {won} times out of {n} ({rate}) for {ann} announced, at estimated odds of {odds} on average.",
        "vd_best": "Most reliable", "vd_yes": "YES", "vd_no": "NO", "vd_open": "CLOSE",
        "vd_open_help": "Too close to call: neither yes nor no above 55%.",
        "vd_proof": "This kind of bet came true {won} times out of {n} ({rate}) in the {season} season.",
        "vd_proof_none": "No verdict is a certainty: out of 10 verdicts at {pct}, about {miss} fail.",
        "vd_note": "The percentage is the chance that the answer (YES or NO) is right. The odds are an estimate: the fair odds minus a bookmaker's usual margin (about 5%); compare them with your own bookmaker's.",
        "vd_q_win": "{team} to win?", "vd_q_dc": "{sel}?", "vd_q_ou": "Over {line} goals?",
        "vd_q_btts": "Both teams to score?", "vd_q_tt": "{team} to score?",
        "vd_q_co": "Over {line} corners?", "vd_q_ca": "Over {line} cards?",
        "vd_partial": "Corners and cards estimated from each club's league (one of them has no data: less reliable estimate).",
        "why_title": "Why", "why_lead": "The reasons behind this analysis, in expected goals.",
        "mot_title": "Probalis's take",
        "tie_title": "Second leg", "tie_first": "First leg on {date}: {a} {sa}–{sh} {h}.",
        "tie_level": "Level on aggregate: the winner of this match goes through. A draw means extra time or penalties, depending on the cup's rules.",
        "tie_need": "{lead} lead by {n} on aggregate: a draw is enough. {other} must win by {n} to level the tie (extra time or penalties), by {n1} to go through outright.",
        "tie_q_title": "Chances of going through after 90 minutes",
        "tie_q_team": "{team} through", "tie_q_x": "Level on aggregate", "goal_word": "goal",
        "mot_angle": "Best angle", "mot_risk": "Main risk", "mot_avoid": "Avoid",
        "mot_angle_txt": "“{q}” {ans} at {pct}, odds ≈ {o}.",
        "mot_angle_none": "No bet safe enough at odds of 1.30 or more in this match.",
        "mot_risk_txt": "{what}: {pct}, {times}.",
        "mot_r_draw": "a draw", "mot_r_win": "{team} win", "mot_r_goals_max1": "1 goal at most",
        "mot_r_goals_max": "{n} goals at most", "mot_r_goals_min": "{n} goals or more",
        "mot_r_btts": "both teams score", "mot_r_btts_no": "one of the teams fails to score",
        "mot_r_blank": "{team} fail to score", "mot_r_scores": "{team} score",
        "mot_r_corners_max": "{n} corners at most", "mot_r_corners_min": "{n} corners or more",
        "mot_r_cards_max": "{n} cards at most", "mot_r_cards_min": "{n} cards or more",
        "mot_a_fav_coin": "{sel}: only {pct}, close to a coin flip.",
        "mot_a_fav_low": "{sel}: only {pct}, less than a one-in-two chance.",
        "mot_a_coin": "“{q}”: close to a coin flip ({pct} for YES).",
        "mot_a_score": "The exact score: even the likeliest one ({score}) only comes up {pct} of the time.",
        "mot_proof": "Nothing made up: each line uses a figure from the analysis. Over the {season} season, tested without the engine having seen it, the main risk happened {rr} of the time for {ra} announced, and the bets to avoid only won {ar} of the time.",
        "counts_none": "No free corner or card figures for this competition.",
        "counts_none_cup": "No corners or cards for this match: neither club has free figures in its league.",
        "counts_title": "Expected corners and cards",
        "counts_line": "{h} – {a} corners · {ch} – {ca} cards",
        "ha_title": "Recent analyses", "ha_lead": "Every match we analysed, its final score and its verdicts: right or wrong.",
        "ha_yesterday": "Yesterday", "ha_before": "Day before", "ha_week": "Last 7 days",
        "ha_none": "No finished analysis for this day yet.",
        "ha_day": "{won} correct verdicts out of {n} ({rate}) for {ann} announced",
        "ha_best": "“Most reliable” verdict: {won} out of {n} ({rate})",
        "ha_pending": "Waiting for the result", "ha_void": "Match postponed or cancelled",
        "ha_unverif": "Not verifiable (no free figures)",
        "ha_pending_st": "Waiting for the corner and card figures",
        "ha_wait_st": "Corners and cards: waiting for the figures, usually out about 2 hours after the final whistle (2 to 4 days for a few smaller leagues). These verdicts will be judged automatically once they are out.",
        "ha_engine_v1": "Previous engine", "ha_open_match": "See the verdicts",
        "ha_past_match": "This match is over. Here is what our analysis said.",
        "rel_title": "Verified reliability",
        "pk_why": "Why",
        "rel_tested": "matches tested on the {season} season, which the engine had never seen",
        "rel_best": "of match picks (up to 3, odds of 1.30 or more) right in that test ({a} announced)",
        "tk_same_match": "Two picks come from the same match: they are linked, so the slip's real chance may differ.",
        "yesterday_title": "Yesterday",
        "yesterday_line": "{won} bets won out of {n} ({rate})",
        "vd_res_won": "Right", "vd_res_lost": "Wrong", "vd_res_void": "Match postponed or cancelled",
        "vd_res_nv": "Not verifiable (no free figures)",
        "vd_res_open": "Too close: not counted in the record",
        # Form and head-to-head (match page, free)
        "form_title": "Form and head-to-head",
        "form_lead": "Each team's last 5 matches, in the competitions we follow.",
        "form_order": "Oldest to most recent",
        "form_r_W": "W", "form_r_D": "D", "form_r_L": "L",
        "form_rl_W": "Win", "form_rl_D": "Draw", "form_rl_L": "Loss",
        "form_goals": "{gf} scored, {ga} conceded",
        "form_home": "home", "form_away": "away",
        "form_see": "See the {n} matches",
        "form_none": "No recent match in our data.",
        "form_comp_other": "League",
        "h2h_title": "Head-to-head",
        "h2h_last": "Over their last {n} meetings",
        "h2h_last1": "In their last meeting",
        "h2h_draws": "draw",
        "h2h_none": "These two teams have not met in recent seasons.",
        "form_note": "Just a reminder of past results: they are already part of the calculation.",
        "duel_title": "Both teams in numbers",
        "duel_lead": "Over their last {n} matches. In green, the better of the two.",
        "duel_lead_mixed": "Over their last matches ({nh} for {h}, {na} for {a}). In green, the better of the two.",
        "duel_pts": "Points per match", "duel_gf": "Goals scored per match", "duel_ga": "Goals conceded per match",
        "duel_cs": "Clean sheets", "duel_btts": "Both teams scored", "duel_o25": "Over 2.5 goals",
        "tab_odds": "Odds",
        "odds_lead": "Enter your bookmaker's price to see if it's a good one, and compare our chance with the market odds.",
        "ha_void_short": "Postponed", "ha_ok": "right", "ha_pending_short": "Pending", "ha_live": "settled · in play",
        "ha_old_day": "On that day only the bet lists were recorded (previous engine): no per-match verdicts yet.",
        "ha_note": "Every verdict is recorded before kick-off, then judged with the final score (or during the match, as soon as it's decided). “Close” verdicts don't count. Corners and cards: judged once the figures are out (about 2 hours after the match, 2 to 4 days for a few smaller leagues); not verifiable after extra time and for the Frauen-Bundesliga and Serie A Women.",
        "ha_past_title": "what the analysis said", "ha_final": "Full time",
        "ha_said": "What the analysis gave", "ha_top_score": "Most likely score: {s}",
        "ha_see_today": "See upcoming matches",
        "hist_old_engine": "Previous engine", "hist_bets_title": "Daily bets: the record",
        "fam_label": "Bet type", "fam_all": "All", "fam_result": "Result", "fam_goals": "Goals",
        "fam_btts": "Both teams score", "fam_team": "A team scores",
        "fam_empty": "No bet of this type at this level that day. Try another level, or “All”.",
        "fam_none_day": "Bet-type filters didn't exist yet on that day.",
        "fam_lock": "Filter for Premium members: the safest bets of this type, at every level.",
        "per_label": "Period", "per_yday": "Yesterday", "per_d7": "7 days", "per_d30": "30 days", "per_all": "All time",
        "per_range": "From {a} to {b}",
        "per_short": "Over so few days, luck weighs heavily: judge over 30 days or all time instead.",
        "hist_fams": "By bet type",
        "hist_fams_lead": "The filtered lists from the Bets tab (Result, Goals…), recorded before kick-off and settled like the others.",
        "nf_title": "Page not found", "nf_text": "This page doesn't exist (any more). Finished matches are in the analysis history.",
        "nf_back": "App home",
    },
}

# Le match en direct (ESPN) : onglet « Match » de la fiche, score et minute sur la liste des matchs
_LIVE = {
    "fr": {
        "tab_match": "Match", "lv_title": "Le match", "lv_events": "Temps forts", "lv_stats": "Statistiques",
        "lv_lineups": "Compositions", "lv_loading": "Chargement du match…",
        "lv_src": "Score, temps forts, statistiques et compositions : ESPN, mis à jour chaque minute pendant le match.",
        "bk_lv_src": "Score : ESPN, mis à jour chaque minute pendant le match.",
        "bk_lv_src_el": "Score : site de l'EuroLeague, mis à jour chaque minute pendant le match.",
        "lv_src_ts": "Score et mi-temps : TheSportsDB, mis à jour chaque minute pendant le match. Pas de temps forts, "
                     "statistiques ni compositions pour ce championnat.",
        "lv_src_bs": "Score, minute, temps forts, statistiques et compositions : BSD (Bzzoiro Sports Data), mis à jour "
                     "chaque minute pendant le match. Statistiques parfois incomplètes pour ce championnat.",
    },
    "en": {
        "tab_match": "Match", "lv_title": "The match", "lv_events": "Key events", "lv_stats": "Stats",
        "lv_lineups": "Line-ups", "lv_loading": "Loading the match…",
        "lv_src": "Score, key events, stats and line-ups: ESPN, updated every minute during the match.",
        "bk_lv_src": "Score: ESPN, updated every minute during the match.",
        "bk_lv_src_el": "Score: EuroLeague website, updated every minute during the match.",
        "lv_src_ts": "Score and half-time: TheSportsDB, updated every minute during the match. No key events, stats or "
                     "line-ups for this league.",
        "lv_src_bs": "Score, minute, key events, stats and line-ups: BSD (Bzzoiro Sports Data), updated every minute "
                     "during the match. Stats are sometimes incomplete for this league.",
    },
}

_LIVE_JS = {
    "fr": {
        "lv_live": "En direct", "lv_ht": "MT", "lv_ht_long": "Mi-temps", "lv_ft": "Fin", "lv_ft_long": "Match terminé",
        "lv_aet": "Ap. prol.", "lv_pen": "T.a.b.", "lv_postponed": "Reporté", "lv_canceled": "Annulé",
        "lv_abandoned": "Arrêté", "lv_delayed": "Retardé", "lv_et": "Prolongation",
        "lv_pre": "Le direct commence au coup d'envoi.", "lv_pre_lu": "Les compositions arrivent en général 1 h avant le match.",
        "lv_no_ev": "Pas encore de temps fort.", "lv_no_st": "Pas de statistiques pour ce match.",
        "lv_no_lu": "Compositions pas encore annoncées.", "lv_err": "Le direct ne répond pas pour l'instant. Nouvel essai dans une minute.",
        "lv_gone": "Ce match n'est plus suivi en direct.",
        "lv_pen_goal": "sur penalty", "lv_og": "contre son camp", "lv_2y": "2e jaune", "lv_assist": "passe : {n}",
        "lv_in": "Entre", "lv_out": "Sort", "lv_subs": "Remplaçants", "lv_coach_formation": "Schéma {f}",
        "lv_updated": "Mis à jour à {t}",
        "bk_q": "QT{n}", "bk_h": "MT{n}", "bk_ot": "Prol.", "bk_end": "Fin {p}", "bk_total": "Total",
        "bk_lv_pre": "Le score en direct arrive au début du match.",
        "st_possessionPct": "Possession", "st_totalShots": "Tirs", "st_shotsOnTarget": "Tirs cadrés",
        "st_wonCorners": "Corners", "st_foulsCommitted": "Fautes", "st_yellowCards": "Cartons jaunes",
        "st_redCards": "Cartons rouges", "st_offsides": "Hors-jeu", "st_saves": "Arrêts du gardien",
        "st_totalPasses": "Passes", "st_passPct": "Passes réussies",
        "pos_g": "G", "pos_d": "D", "pos_m": "M", "pos_a": "A",
    },
    "en": {
        "lv_live": "Live", "lv_ht": "HT", "lv_ht_long": "Half-time", "lv_ft": "FT", "lv_ft_long": "Full time",
        "lv_aet": "AET", "lv_pen": "Pens", "lv_postponed": "Postponed", "lv_canceled": "Cancelled",
        "lv_abandoned": "Abandoned", "lv_delayed": "Delayed", "lv_et": "Extra time",
        "lv_pre": "Live updates start at kick-off.", "lv_pre_lu": "Line-ups usually come out 1 hour before the match.",
        "lv_no_ev": "No key events yet.", "lv_no_st": "No stats for this match.",
        "lv_no_lu": "Line-ups not announced yet.", "lv_err": "Live data isn't responding right now. Trying again in a minute.",
        "lv_gone": "This match is no longer covered live.",
        "lv_pen_goal": "penalty", "lv_og": "own goal", "lv_2y": "2nd yellow", "lv_assist": "assist: {n}",
        "lv_in": "On", "lv_out": "Off", "lv_subs": "Substitutes", "lv_coach_formation": "Formation {f}",
        "lv_updated": "Updated at {t}",
        "bk_q": "Q{n}", "bk_h": "H{n}", "bk_ot": "OT", "bk_end": "End of {p}", "bk_total": "Total",
        "bk_lv_pre": "The live score starts at tip-off.",
        "st_possessionPct": "Possession", "st_totalShots": "Shots", "st_shotsOnTarget": "Shots on target",
        "st_wonCorners": "Corners", "st_foulsCommitted": "Fouls", "st_yellowCards": "Yellow cards",
        "st_redCards": "Red cards", "st_offsides": "Offsides", "st_saves": "Saves",
        "st_totalPasses": "Passes", "st_passPct": "Pass accuracy",
        "pos_g": "GK", "pos_d": "DF", "pos_m": "MF", "pos_a": "FW",
    },
}

# Interface tablette et ordinateur (refonte du 27/11/2026) : barre latérale, colonne de droite, recherche
_DESK = {
    "fr": {
        "tb_prem_title": "Passe Premium", "tb_prem_text": "Tous les matchs, tous les paris, sans pub.",
        "tb_prem_on": "Premium actif", "tb_prem_on_text": "Merci : tout est ouvert.",
        "q_placeholder": "Chercher une équipe", "q_label": "Chercher une équipe dans les matchs de la semaine",
        "side_label": "En bref", "side_tk_title": "Mon ticket", "side_open": "Ouvrir",
        "side_tk_empty": "Ton ticket est vide. Ajoute des paris avec le bouton + des onglets Paris et Matchs.",
        "side_tk_chance": "Chance de passer", "side_tk_odds": "Cote estimée",
        "side_tops_title": "Le n° 1 de chaque niveau", "side_tops_lead": "Aujourd'hui, le pari le plus sûr de chaque niveau.",
        "side_tops_anon": "Connecte-toi (gratuit) pour voir le n° 1 de chaque niveau.",
        "side_yday": "Hier",
        "q_none": "Aucun match à venir pour « {q} » cette semaine. Vérifie l'orthographe du nom de l'équipe.",
        "q_clear": "Effacer la recherche",
    },
    "en": {
        "tb_prem_title": "Go Premium", "tb_prem_text": "Every match, every bet, no ads.",
        "tb_prem_on": "Premium active", "tb_prem_on_text": "Thank you: everything is open.",
        "q_placeholder": "Search a team", "q_label": "Search a team in this week's matches",
        "side_label": "At a glance", "side_tk_title": "My ticket", "side_open": "Open",
        "side_tk_empty": "Your ticket is empty. Add bets with the + button in the Bets and Matches tabs.",
        "side_tk_chance": "Chance to win", "side_tk_odds": "Estimated odds",
        "side_tops_title": "Number 1 of each level", "side_tops_lead": "Today, the safest bet of each level.",
        "side_tops_anon": "Sign in (free) to see the number 1 of each level.",
        "side_yday": "Yesterday",
        "q_none": "No upcoming match for “{q}” this week. Check the spelling of the team's name.",
        "q_clear": "Clear the search",
    },
}
_DESK_JS = ("side_tk_empty", "side_tk_chance", "side_tk_odds", "q_placeholder", "q_none", "q_clear")

# Mise à niveau 4 (27/11/2026) : générateur de coupons sur un ou plusieurs jours, équipes suivies, favoris
_MN4 = {
    "fr": {
        "mode_gen": "Générateur",
        "mode_gen_help": "Choisis la période, le nombre de matchs ou la cote : l'appli construit le coupon le plus solide, sur un ou plusieurs jours.",
        "auto_lock": "Le générateur de coupons (un ou plusieurs jours, nombre de matchs ou cote visée) est réservé à Premium.",
        "tk_tomorrow": "Demain", "gen_period": "Période", "gen_3d": "3 jours", "gen_7d": "7 jours", "gen_custom": "Dates au choix",
        "gen_from": "Du", "gen_to": "Au", "gen_goal": "Objectif", "gen_odds": "Cote visée",
        "gen_odds_note": "À cote égale, moins de matchs = plus de chance : l'appli prend le moins de matchs possible.",
        "gen_more": "Plus de réglages", "gen_leagues": "Compétitions", "gen_types": "Types de pari",
        "gen_none_f": "aucune choisie : toutes", "gen_none_m": "aucun choisi : tous",
        "fam_corners": "Corners", "fam_cards": "Cartons",
        "gen_sport": "Sport", "gen_sport_all": "Les deux",
        "fam_bwin": "Vainqueur", "fam_bspread": "Handicap", "fam_bpoints": "Points",
        "gen_min": "Cote minimale par match (bookmaker)", "gen_min_none": "Aucune",
        "gen_favs": "Seulement mes favoris", "gen_favs_help": "Tes équipes suivies et tes championnats favoris.",
        "gen_btn": "Générer le coupon",
        "follow": "Suivre", "fav_chip": "Mes favoris", "fav_lg": "Championnat favori : {n}",
        "my_teams": "Mes équipes", "my_teams_manage": "Gérer",
        "teams_title": "Équipes suivies",
        "teams_help": "Leurs matchs passent en haut de la page Matchs, sur tous tes appareils. Pour suivre une équipe : le bouton « Suivre » sous son nom, sur la page d'un match.",
        "teams_none": "Aucune équipe suivie pour l'instant.",
        "fav_help": "Ils passent en premier sur la page Matchs. Les alertes des grands chocs ne concernent qu'eux (aucun choisi : tous les championnats).",
    },
    "en": {
        "mode_gen": "Generator",
        "mode_gen_help": "Pick the period, the number of matches or the odds: the app builds the most solid accumulator, over one or more days.",
        "auto_lock": "The accumulator generator (one or more days, number of matches or target odds) is for Premium members.",
        "tk_tomorrow": "Tomorrow", "gen_period": "Period", "gen_3d": "3 days", "gen_7d": "7 days", "gen_custom": "Pick dates",
        "gen_from": "From", "gen_to": "To", "gen_goal": "Goal", "gen_odds": "Target odds",
        "gen_odds_note": "At equal odds, fewer matches = more chance: the app uses as few matches as possible.",
        "gen_more": "More settings", "gen_leagues": "Competitions", "gen_types": "Bet types",
        "gen_none_f": "none selected: all", "gen_none_m": "none selected: all",
        "fam_corners": "Corners", "fam_cards": "Cards",
        "gen_sport": "Sport", "gen_sport_all": "Both",
        "fam_bwin": "Winner", "fam_bspread": "Handicap", "fam_bpoints": "Points",
        "gen_min": "Minimum odds per match (bookmaker)", "gen_min_none": "None",
        "gen_favs": "Only my favourites", "gen_favs_help": "Your followed teams and favourite competitions.",
        "gen_btn": "Generate the accumulator",
        "follow": "Follow", "fav_chip": "My favourites", "fav_lg": "Favourite competition: {n}",
        "my_teams": "My teams", "my_teams_manage": "Manage",
        "teams_title": "Followed teams",
        "teams_help": "Their matches go to the top of the Matches page, on all your devices. To follow a team: the “Follow” button under its name, on a match page.",
        "teams_none": "No team followed yet.",
        "fav_help": "They come first on the Matches page. Big-match alerts only cover them (none selected: every competition).",
    },
}
_MN4_JS = {
    "fr": {
        "followed": "Suivie", "follow_team": "Suivre {n}", "unfollow_team": "Ne plus suivre {n}",
        "fav_signin": "Connecte-toi (gratuit) pour suivre tes équipes et tes championnats.",
        "fav_full": "50 favoris au maximum.", "fav_team_on": "Tu suis maintenant {n} : ses matchs en haut de la liste, et ses alertes si les notifications sont activées (Mon compte)",
        "fav_lg_on": "Championnat ajouté à tes favoris : tu reçois les alertes de tous ses matchs si les notifications sont activées (Mon compte)", "fav_off": "Retiré de tes favoris",
        "gen_range": "Du {a} au {b}", "gen_zero": "aucun match à venir",
        "gen_few0": "Aucun pari ne correspond à ces réglages. Allonge la période, change de niveau ou enlève un filtre.",
        "gen_few": "Avec ces réglages, on ne trouve que {k} des {n} paris demandés. Allonge la période, change de niveau ou enlève un filtre.",
        "gen_none_odds": "Impossible d'atteindre cette cote avec ces réglages. Allonge la période, enlève un filtre ou essaie une autre cote.",
        "gen_no_match": "Aucun match à venir sur cette période avec ces réglages.",
        "gen_favs_empty": "Suis d'abord des équipes (bouton « Suivre » sur la page d'un match) ou choisis des championnats favoris dans ton compte.",
        "gen_calc": "Calcul du coupon…",
    },
    "en": {
        "followed": "Following", "follow_team": "Follow {n}", "unfollow_team": "Unfollow {n}",
        "fav_signin": "Sign in (free) to follow your teams and competitions.",
        "fav_full": "50 favourites at most.", "fav_team_on": "You now follow {n}: its matches at the top of the list, and its alerts if notifications are on (My account)",
        "fav_lg_on": "Competition added to your favourites: you get the alerts of all its matches if notifications are on (My account)", "fav_off": "Removed from your favourites",
        "gen_range": "{a} to {b}", "gen_zero": "no upcoming match",
        "gen_few0": "No bet matches these settings. Widen the period, change the level or remove a filter.",
        "gen_few": "With these settings, only {k} of the {n} bets you asked for can be found. Widen the period, change the level or remove a filter.",
        "gen_none_odds": "These odds can't be reached with these settings. Widen the period, remove a filter or try other odds.",
        "gen_no_match": "No upcoming match in this period with these settings.",
        "gen_favs_empty": "First follow some teams (“Follow” button on a match page) or pick favourite competitions in your account.",
        "gen_calc": "Building the accumulator…",
    },
}
_MN4_UI_JS = ("follow", "gen_favs_help")

# Mise à niveau 5 (27/11/2026) : chance des paris du match recalculée pendant le match (score et minute)
_MN5 = {
    "fr": {
        "ip_proof": "Pendant le match, la chance est recalculée chaque minute selon le score et la minute. Testé sur "
                    "{n} paris de la saison {season} à 7 moments du match : {ann} annoncé, {rate} réel.",
        "ip_proof_counts": "Corners et cartons : le compte en direct, sans nouvelle chance.",
    },
    "en": {
        "ip_proof": "During the match, the chance is recalculated every minute from the score and the minute. Tested on "
                    "{n} bets from the {season} season at 7 moments of the match: {ann} announced, {rate} actual.",
        "ip_proof_counts": "Corners and cards: the live count, without a new chance.",
    },
}
_MN5_JS = {
    "fr": {
        "ip_live": "En direct : {p}",
        "ip_up": "en hausse",
        "ip_down": "en baisse",
        "ip_now_won": "Déjà validé",
        "ip_now_lost": "Déjà perdu",
        "ip_won": "Gagné",
        "ip_lost": "Perdu",
        "ip_count_co": "{n} corner(s) pour l'instant",
        "ip_count_ca": "{n} carton(s) pour l'instant",
        "ip_hero": "Chances en direct · {m}",
        "ip_ht": "mi-temps",
        "ip_et": "Prolongation : les paris se règlent sur le score à 90 minutes.",
    },
    "en": {
        "ip_live": "Live: {p}",
        "ip_up": "going up",
        "ip_down": "going down",
        "ip_now_won": "Already won",
        "ip_now_lost": "Already lost",
        "ip_won": "Won",
        "ip_lost": "Lost",
        "ip_count_co": "{n} corner(s) so far",
        "ip_count_ca": "{n} card(s) so far",
        "ip_hero": "Live chances · {m}",
        "ip_ht": "half-time",
        "ip_et": "Extra time: bets are settled on the 90-minute score.",
    },
}

# Carnet « Mes paris » (05/12/2026) : les coupons vraiment joués, gardés dans le compte, réglés tout seuls, et le bilan
_CARNET = {
    "fr": {
        "mode_book": "Mon carnet",
        "book_help": "Les coupons que tu as vraiment joués, gardés dans ton compte. Ils se règlent tout seuls avec les vrais "
                     "scores, et ton bilan montre ce qu'ils t'ont rapporté.",
        "book_lock_t": "Ton carnet de paris",
        "book_lock": "Connecte-toi gratuitement pour garder les coupons que tu joues, les voir réglés tout seuls avec les "
                     "vrais scores et suivre ton bilan.",
        "play_btn": "Je l'ai joué",
        "play_title": "Garder ce coupon dans mon carnet",
        "play_odds": "Cote obtenue chez ton bookmaker",
        "play_stake": "Ta mise (facultatif)",
        "play_save": "Garder dans mon carnet",
        "edit_help": "Ajoute des matchs depuis les onglets Paris et Matchs ou avec « Ajouter un pari », retire-en avec la croix, puis enregistre.",
        "edit_save": "Enregistrer les changements",
        "edit_cancel": "Annuler la modification",
        "play_name": "Nom du coupon (facultatif)", "play_name_ph": "Par exemple : Coupon du week-end",
        "play_cancel": "Annuler",
        "play_note": "Ta mise reste privée : elle sert seulement à calculer ton bilan.",
    },
    "en": {
        "mode_book": "My bets",
        "book_help": "The accumulators you actually played, kept in your account. They settle by themselves with the real "
                     "scores, and your record shows what they brought you.",
        "book_lock_t": "Your betting record",
        "book_lock": "Sign in for free to keep the accumulators you play, see them settled by themselves with the real "
                     "scores and follow your record.",
        "play_btn": "I played it",
        "play_title": "Keep this accumulator in my record",
        "play_odds": "Odds you got from your bookmaker",
        "play_stake": "Your stake (optional)",
        "play_save": "Keep in my record",
        "edit_help": "Add matches from the Bets and Matches tabs or with “Add a bet”, remove them with the cross, then save.",
        "edit_save": "Save changes",
        "edit_cancel": "Cancel editing",
        "play_name": "Accumulator name (optional)", "play_name_ph": "For example: Weekend accumulator",
        "play_cancel": "Cancel",
        "play_note": "Your stake stays private: it is only used to work out your record.",
    },
}
_CARNET_JS = {
    "fr": {
        "bk_saved": "Coupon gardé dans ton carnet", "bk_dup": "Ce coupon est déjà dans ton carnet.",
        "bk_need_signin": "Connecte-toi gratuitement pour garder tes coupons dans ton carnet.",
        "bk_err": "Impossible d'enregistrer. Réessaie.", "bk_load_err": "Impossible de charger ton carnet. Réessaie.",
        "bk_full": "Ton carnet est plein (500 coupons) : efface les plus anciens.",
        "bk_empty": "Aucun coupon pour l'instant. Construis un coupon dans « Mon coupon », puis touche « Je l'ai joué ».",
        "bk_loading": "Chargement de ton carnet…",
        "bk_won": "Gagné", "bk_lost": "Perdu", "bk_void": "Remboursé", "bk_pending": "En cours",
        "bk_played": "Joué le {d}", "bk_odds": "Cote", "bk_stake": "Mise", "bk_back": "Retour", "bk_chance": "Chance annoncée",
        "bk_del": "Effacer", "bk_del_q": "Effacer ce coupon de ton carnet ?", "bk_deleted": "Coupon effacé",
        "bk_edit": "Modifier", "bk_edit_on": "Tu modifies ton coupon joué le {d}",
        "bk_edit_kept": "{n} match(s) déjà commencé(s) : gardé(s) tel(s) quel(s).",
        "bk_edit_title": "Nouvelle cote et nouvelle mise", "bk_edited": "Coupon modifié",
        "bk_edit_gone": "Ce coupon n'est plus dans ton carnet.", "bk_edit_empty": "Garde au moins un match dans le coupon.",
        "bk_edit_done": "Ce coupon est déjà réglé : il ne peut plus être modifié.",
        "bk_share": "Partager", "bk_replay": "Rejouer", "bk_replayed": "{n} match(s) remis dans ton coupon",
        "bk_replay_none": "Tous les matchs de ce coupon ont déjà commencé.",
        "bk_f_label": "Filtrer mes coupons", "bk_f_all": "Tous", "bk_f_pend": "En cours", "bk_f_won": "Gagnés",
        "bk_f_lost": "Perdus", "bk_f_void": "Remboursés",
        "bk_m_title": "Mon mois", "bk_m_prev": "Mois d'avant", "bk_m_next": "Mois d'après",
        "bk_m_none": "Aucun coupon joué ce mois-ci.", "bk_m_profit": "Bénéfice du mois", "bk_m_roi": "Rendement : {r} de ce que tu as misé",
        "bk_m_spent": "Dépensé", "bk_m_back": "Récupéré", "bk_m_play": "Encore en jeu",
        "bk_m_count": "{n} coupon(s) : {w} gagné(s), {l} perdu(s), {p} en cours",
        "bk_m_rate": "réussite {r} pour une chance annoncée de {a}", "bk_m_best": "Meilleur gain : {g} (coupon du {d})",
        "bk_m_trend": "Bénéfice des 6 derniers mois", "bk_m_note": "Dépensé : toutes les mises du mois, réglées ou encore en jeu. "
        "Bénéfice et rendement : seulement les coupons réglés qui ont une mise. Les montants d'une autre monnaie ne sont pas comptés ici.",
        "bk_b_title": "Mon budget du mois", "bk_b_none": "Fixe-toi un budget par mois : l'appli te prévient quand tu t'en approches.",
        "bk_b_label": "Budget du mois ({c})", "bk_b_save": "Enregistrer", "bk_b_saved": "Budget enregistré sur ce téléphone",
        "bk_b_cleared": "Budget retiré", "bk_b_left": "Il te reste {m} ce mois-ci.",
        "bk_b_near": "Attention : il ne te reste que {m} ce mois-ci.",
        "bk_b_over": "Budget dépassé de {m}. Fais une pause : ne cherche pas à te refaire.",
        "bk_risk_title": "Selon le risque du coupon", "bk_risk_low": "Coupons solides (chance de 50 % ou plus)",
        "bk_risk_mid": "Coupons moyens (de 20 à 50 %)", "bk_risk_high": "Coupons risqués (moins de 20 %)",
        "bk_risk_line": "{n} joué(s) · {w} gagné(s) sur {d} réglé(s)",
        "bk_manual": "Résultat introuvable pour au moins un match : dis comment ce coupon a fini.",
        "bk_mark_won": "Il a gagné", "bk_mark_lost": "Il a perdu",
        "bk_leg_wait": "à venir", "bk_leg_unknown": "résultat introuvable",
        "bk_sum_title": "Mon bilan", "bk_sum_n1": "1 coupon joué", "bk_sum_n": "{n} coupons joués",
        "bk_rate": "Réussite", "bk_rate_txt": "{w} gagné(s) sur {n}", "bk_ann": "Chance annoncée en moyenne",
        "bk_rate_note": "Si ta réussite reste proche de la chance annoncée, les chances de l'appli sont justes. Sur peu de "
                        "coupons, le hasard pèse beaucoup.",
        "bk_staked": "Misé", "bk_returned": "Récupéré", "bk_profit": "Bénéfice", "bk_in_play": "En jeu : {m}",
        "bk_money_note": "Coupons réglés qui ont une mise et une cote. Un match remboursé compte pour une cote de 1 (cote "
                         "estimée).",
        "bk_more": "Voir plus", "bk_bad_odds": "Entre la cote de ton bookmaker, par exemple 3,40.",
        "bk_bad_stake": "Entre une mise valable, par exemple 1000.",
        "bk_co": "{n} corners", "bk_ca": "{n} cartons", "bk_n_won": "Gagnés", "bk_n_lost": "Perdus",
        "bk_n_void": "Remboursés", "bk_n_pend": "En cours",
    },
    "en": {
        "bk_saved": "Accumulator kept in your record", "bk_dup": "This accumulator is already in your record.",
        "bk_need_signin": "Sign in for free to keep your accumulators in your record.",
        "bk_err": "Couldn't save. Try again.", "bk_load_err": "Couldn't load your record. Try again.",
        "bk_full": "Your record is full (500 accumulators): delete the oldest ones.",
        "bk_empty": "No accumulator yet. Build one in “My slip”, then tap “I played it”.",
        "bk_loading": "Loading your record…",
        "bk_won": "Won", "bk_lost": "Lost", "bk_void": "Refunded", "bk_pending": "Pending",
        "bk_played": "Played on {d}", "bk_odds": "Odds", "bk_stake": "Stake", "bk_back": "Return", "bk_chance": "Announced chance",
        "bk_del": "Delete", "bk_del_q": "Delete this accumulator from your record?", "bk_deleted": "Accumulator deleted",
        "bk_edit": "Edit", "bk_edit_on": "You are editing your accumulator played on {d}",
        "bk_edit_kept": "{n} match(es) already started: kept as they are.",
        "bk_edit_title": "New odds and new stake", "bk_edited": "Accumulator updated",
        "bk_edit_gone": "This accumulator is no longer in your record.", "bk_edit_empty": "Keep at least one match in the accumulator.",
        "bk_edit_done": "This accumulator is already settled: it can no longer be edited.",
        "bk_share": "Share", "bk_replay": "Play again", "bk_replayed": "{n} match(es) put back in your slip",
        "bk_replay_none": "All the matches of this accumulator have already started.",
        "bk_f_label": "Filter my accumulators", "bk_f_all": "All", "bk_f_pend": "Pending", "bk_f_won": "Won",
        "bk_f_lost": "Lost", "bk_f_void": "Refunded",
        "bk_m_title": "My month", "bk_m_prev": "Previous month", "bk_m_next": "Next month",
        "bk_m_none": "No accumulator played this month.", "bk_m_profit": "Profit this month", "bk_m_roi": "Return: {r} of what you staked",
        "bk_m_spent": "Spent", "bk_m_back": "Returned", "bk_m_play": "Still in play",
        "bk_m_count": "{n} accumulator(s): {w} won, {l} lost, {p} pending",
        "bk_m_rate": "hit rate {r} for an announced chance of {a}", "bk_m_best": "Best win: {g} (accumulator of {d})",
        "bk_m_trend": "Profit over the last 6 months", "bk_m_note": "Spent: all the stakes of the month, settled or still in play. "
        "Profit and return: only settled accumulators with a stake. Amounts in another currency are not counted here.",
        "bk_b_title": "My monthly budget", "bk_b_none": "Set yourself a monthly budget: the app warns you when you get close.",
        "bk_b_label": "Monthly budget ({c})", "bk_b_save": "Save", "bk_b_saved": "Budget saved on this phone",
        "bk_b_cleared": "Budget removed", "bk_b_left": "You have {m} left this month.",
        "bk_b_near": "Careful: only {m} left this month.",
        "bk_b_over": "Budget exceeded by {m}. Take a break: don't chase your losses.",
        "bk_risk_title": "By accumulator risk", "bk_risk_low": "Solid accumulators (50% chance or more)",
        "bk_risk_mid": "Medium accumulators (20 to 50%)", "bk_risk_high": "Risky accumulators (under 20%)",
        "bk_risk_line": "{n} played · {w} won out of {d} settled",
        "bk_manual": "No result found for at least one match: tell us how this accumulator ended.",
        "bk_mark_won": "It won", "bk_mark_lost": "It lost",
        "bk_leg_wait": "upcoming", "bk_leg_unknown": "result not found",
        "bk_sum_title": "My record", "bk_sum_n1": "1 accumulator played", "bk_sum_n": "{n} accumulators played",
        "bk_rate": "Hit rate", "bk_rate_txt": "{w} won out of {n}", "bk_ann": "Average announced chance",
        "bk_rate_note": "If your hit rate stays close to the announced chance, the app's chances are right. Over few "
                        "accumulators, luck weighs a lot.",
        "bk_staked": "Staked", "bk_returned": "Returned", "bk_profit": "Profit", "bk_in_play": "In play: {m}",
        "bk_money_note": "Settled accumulators with a stake and odds. A refunded match counts as odds of 1 (estimated odds).",
        "bk_more": "Show more", "bk_bad_odds": "Enter your bookmaker's odds, for example 3.40.",
        "bk_bad_stake": "Enter a valid stake, for example 10.",
        "bk_co": "{n} corners", "bk_ca": "{n} cards", "bk_n_won": "Won", "bk_n_lost": "Lost",
        "bk_n_void": "Refunded", "bk_n_pend": "Pending",
    },
}

for _lang in LANGS:
    UI[_lang].update(_CARNET[_lang])
    _JS[_lang].update(_CARNET_JS[_lang])
    UI[_lang].update(_DESK[_lang])
    _JS[_lang].update({k: _DESK[_lang][k] for k in _DESK_JS})
    UI[_lang].update(_EXTRA[_lang])
    UI[_lang].update(_BETS[_lang])
    UI[_lang].update(_V2[_lang])
    _JS[_lang].update(_JS_EXTRA[_lang])
    UI[_lang].update({k: _JS_EXTRA[_lang][k] for k in ("choice_label", "choice_trial_sub", "choice_pay", "choice_pay_sub", "trial_go", "trial_momo", "trial_card", "trial_net", "trial_phone", "trial_ok", "trial_cancel")})
    _JS[_lang].update(_BETS_JS[_lang])
    UI[_lang].update(_LIVE[_lang])
    _JS[_lang].update(_LIVE_JS[_lang])
    UI[_lang].update(_MN4[_lang])
    _JS[_lang].update({k: _MN4[_lang][k] for k in _MN4_UI_JS})
    _JS[_lang].update(_MN4_JS[_lang])
    UI[_lang].update(_MN5[_lang])
    _JS[_lang].update(_MN5_JS[_lang])


def pick_label(key: str, sel: str, line: float | None, lang: str, home: str, away: str) -> str:
    """Libellé clair d'un pari classique : « Victoire Arsenal », « Plus de 1,5 buts », « Chelsea marque »…"""
    t = UI[lang]
    if key == "1x2":
        return t["draw_long"] if sel == "X" else t["home_win"].format(team=home if sel == "1" else away)
    if key in ("tt1", "tt2") and sel == "over" and line in (0.5, 1.5):
        return t["team_scores" if line == 0.5 else "team_scores2"].format(team=home if key == "tt1" else away)
    if key == "ou":
        return f"{selection_label(key, sel, line, lang, home, away)} {t['goals_word']}"
    if key == "btts":
        return t["btts_yes_long"] if sel == "yes" else t["btts_no_long"]
    if key == "dnb":
        return f"{selection_label(key, sel, line, lang, home, away)} ({t['dnb_short']})"
    if key in ("co", "ca", "cot1", "cot2", "cat1", "cat2"):
        word = t["corners_word" if key.startswith("co") else "cards_word"]
        txt = f"{selection_label(key, sel, line, lang, home, away)} {word}"
        if key[-1] in "12":
            return f"{home if key[-1] == '1' else away}{JS_COLON[lang]}{txt[:1].lower() + txt[1:]}"
        return txt
    if key in ("co1x2", "ca1x2"):
        word = t["more_corners" if key == "co1x2" else "more_cards"]
        return t["equal_word"].format(what=word) if sel == "X" else f"{word}{JS_COLON[lang]}{home if sel == '1' else away}"
    return selection_label(key, sel, line, lang, home, away)


# ---------- Liste des matchs sans pourcentages, cloche par match (12/12/2026) ----------
_BELL = {
    "fr": {
        "matches_lead": "Touche un match pour voir ses paris. La cloche te prévient dès qu'un pari est validé.",
        "mk12_label": "Cotes moyennes des bookmakers",
        "mk12_note": "1 X 2 : cotes moyennes des bookmakers au dernier calcul. Vérifie celle de ton bookmaker avant de jouer.",
        "see_picks": "Voir les paris",
        "bell_title": "Me prévenir pour ce match", "bell_on_label": "Me prévenir pour {m}",
        "lg_fold": "Plier ou déplier : {n}",
        "push_teams_help": "Toutes les alertes des matchs des équipes que tu suis : 1 h avant, coup d'envoi, buts, penaltys, "
                           "penaltys ratés, buts annulés, cartons rouges, mi-temps et fin du match.",
        "push_leagues": "Alertes de mes championnats",
        "push_leagues_help": "Les mêmes alertes pour tous les matchs de tes championnats favoris, même s'il y en a beaucoup. "
                             "Trop de messages ? Éteins ce réglage, ou la cloche d'un match dans la liste.",
        "push_picks_help": "Pour un seul match : touche sa cloche dans la liste. Dès qu'un but règle un pari, tu reçois "
                           "« Pari validé » avec le nom du pari (Premium, ou match ouvert avec ton analyse gratuite).",
        "fav_help": "Ils passent en premier sur la page Matchs, et tu reçois les alertes de tous leurs matchs si les "
                    "notifications sont allumées.",
    },
    "en": {
        "matches_lead": "Tap a match to see its picks. The bell tells you as soon as a pick is won.",
        "mk12_label": "Average bookmaker odds",
        "mk12_note": "1 X 2: average bookmaker odds at the last update. Check your own bookmaker's before you bet.",
        "see_picks": "See the picks",
        "bell_title": "Alert me about this match", "bell_on_label": "Alert me about {m}",
        "lg_fold": "Fold or unfold: {n}",
        "push_teams_help": "Every alert for the matches of the teams you follow: 1 hour before, kick-off, goals, penalties, "
                           "missed penalties, disallowed goals, red cards, half-time and full time.",
        "push_leagues": "My competitions' alerts",
        "push_leagues_help": "The same alerts for every match of your favourite competitions, even when there are many. "
                             "Too many messages? Turn this off, or the bell of a match in the list.",
        "push_picks_help": "For a single match: tap its bell in the list. As soon as a goal settles a pick, you get "
                           "“Pick won” with its name (Premium, or a match opened with your free analysis).",
        "fav_help": "They come first on the Matches page, and you get the alerts of all their matches if notifications are "
                    "on.",
    },
}
_BELL_JS = {
    "fr": {
        "bell_on": "C'est noté : tu seras prévenu des buts, des paris validés et de la fin du match.",
        "bell_off": "Alertes de ce match coupées.",
        "bell_signin": "Connecte-toi (gratuit) pour être prévenu de ce match.",
        "bell_blocked": "Match noté, mais les notifications sont bloquées sur ce téléphone. Autorise-les dans les réglages du navigateur.",
        "bell_ios": "Match noté. Sur iPhone, ajoute d'abord Probalis à ton écran d'accueil pour recevoir les alertes (voir Mon compte).",
        "bell_none": "Match noté, mais ce navigateur ne permet pas les notifications. Essaie avec Chrome.",
        "lv_pen_miss": "Penalty raté", "lv_pen_saved": "Penalty arrêté", "lv_nogoal": "But annulé (VAR)",
        "lv_nored": "Carton rouge annulé (VAR)",
    },
    "en": {
        "bell_on": "Done: we'll tell you about the goals, the picks won and full time.",
        "bell_off": "Alerts off for this match.",
        "bell_signin": "Sign in (free) to get alerts for this match.",
        "bell_blocked": "Match saved, but notifications are blocked on this phone. Allow them in your browser settings.",
        "bell_ios": "Match saved. On iPhone, first add Probalis to your Home Screen to get the alerts (see My account).",
        "bell_none": "Match saved, but this browser doesn't support notifications. Try Chrome.",
        "lv_pen_miss": "Penalty missed", "lv_pen_saved": "Penalty saved", "lv_nogoal": "Goal disallowed (VAR)",
        "lv_nored": "Red card overturned (VAR)",
    },
}
for _l in LANGS:
    UI[_l].update(_BELL[_l])
    _JS[_l].update(_BELL_JS[_l])


# ---------- Nouveau design de l'accueil (23/12/2026) : forme, prochain match, tickets du jour ----------
_HOME3 = {
    "fr": {
        "forme_title": "Notre forme · 7 jours", "forme_more": "Bilan", "forme_won": "gagnés", "forme_of": "sur {n}",
        "forme_rate": "{r} réussis",
        "forme_above": "au-dessus de nos {a} annoncés", "forme_near": "comme nos {a} annoncés",
        "forme_below": "un peu sous nos {a} annoncés", "forme_far_below": "sous nos {a} annoncés",
        "forme_cap": "Un point par pari « Prudent » du foot, du {a} au {b}.",
        "forme_cap1": "Un point par pari « Prudent » du foot, le {a}.",
        "forme_none": "Aucun pari le {d} (trop peu de matchs fiables).",
        "forme_none_n": "Aucun pari {n} de ces jours (trop peu de matchs fiables).",
        "forme_aria": "{won} paris gagnés sur {n}, {r} réussis",
        "next_match": "Prochain match", "all_matches": "Tous les matchs",
        "tix_title": "Les paris du jour", "tix_title_bk": "Les plus sûrs du jour",
        "tix_lead": "Le n° 1 de chaque niveau, offert dès que tu as un compte.",
        "tix_lead_bk": "Le pari le plus sûr des trois meilleurs matchs du jour.",
        "bk_wins": "{team} gagne", "tix_pager": "Ticket {i} sur {n}",
    },
    "en": {
        "forme_title": "Our form · 7 days", "forme_more": "Record", "forme_won": "won", "forme_of": "out of {n}",
        "forme_rate": "{r} won",
        "forme_above": "above our {a} forecast", "forme_near": "in line with our {a} forecast",
        "forme_below": "a little under our {a} forecast", "forme_far_below": "under our {a} forecast",
        "forme_cap": "One dot per “Safe” football bet, from {a} to {b}.",
        "forme_cap1": "One dot per “Safe” football bet, on {a}.",
        "forme_none": "No bet on {d} (too few reliable matches).",
        "forme_none_n": "No bet on {n} of these days (too few reliable matches).",
        "forme_aria": "{won} bets won out of {n}, {r} won",
        "next_match": "Next match", "all_matches": "All matches",
        "tix_title": "Today's bets", "tix_title_bk": "Today's safest",
        "tix_lead": "Number 1 of each level, free as soon as you have an account.",
        "tix_lead_bk": "The safest bet of today's three best matches.",
        "bk_wins": "{team} to win", "tix_pager": "Ticket {i} of {n}",
    },
}
_HOME3_JS = {
    "fr": {"next_in": "Prochain match dans {t}", "next_live": "En cours", "today_long": "Aujourd'hui"},
    "en": {"next_in": "Next match in {t}", "next_live": "Live", "today_long": "Today"},
}
for _l in LANGS:
    UI[_l].update(_HOME3[_l])
    _JS[_l].update(_HOME3_JS[_l])

# Référencement Google (27/12/2026) : un titre et une description propres à chaque page principale de l'appli
# (avant : le même slogan partout). Clé : nom de la page, plus « _basket » pour les pages du basket.
_SEO = {
    "fr": {
        "matches": ("Pronostics foot du jour : la vraie chance de chaque match",
                    "Les matchs de foot du jour et la vraie chance de chaque résultat : 1X2, buts, les deux "
                    "marquent, score exact. Ligue des champions, Premier League, Elite One, CAN…"),
        "matches_basket": ("Pronostics basket du jour : NBA, EuroLeague, NCAA",
                           "Les matchs de basket du jour avec la vraie chance de chaque pari : vainqueur, handicap, "
                           "total de points. NBA, EuroLeague, EuroCup et NCAA."),
        "bets": ("Paris du jour : les meilleurs paris foot classés par chance",
                 "Les paris de foot du jour classés du plus sûr au plus risqué, avec la vraie chance et la cote juste "
                 "de chacun."),
        "bets_basket": ("Paris basket du jour classés par chance",
                        "Les paris de basket du jour classés du plus sûr au plus risqué, avec la vraie chance de chacun."),
        "ticket": ("Constructeur de coupon : la vraie chance de ton ticket",
                   "Construis ton coupon de paris : Probalis calcule la chance qu'il passe, repère le match le plus "
                   "risqué et te dit si la cote vaut le coup."),
        "historique": ("Historique des pronostics : nos résultats vérifiés",
                       "Tous les pronostics passés de Probalis avec leur résultat réel : réussite par niveau de "
                       "confiance, jour après jour."),
        "historique_basket": ("Historique des pronostics basket : résultats vérifiés",
                              "Les pronostics basket passés de Probalis avec leur résultat réel."),
    },
    "en": {
        "matches": ("Today's football predictions: the real chance of every match",
                    "Today's football matches with the real probability of every outcome: 1X2, goals, both teams to "
                    "score, correct score. Champions League, Premier League, AFCON and more."),
        "matches_basket": ("Today's basketball predictions: NBA, EuroLeague, NCAA",
                           "Today's basketball games with the real chance of every bet: winner, handicap, total points."),
        "bets": ("Today's bets: the best football bets ranked by chance",
                 "Today's football bets ranked from safest to riskiest, with the real chance and fair odds of each."),
        "bets_basket": ("Today's basketball bets ranked by chance",
                        "Today's basketball bets ranked from safest to riskiest, with the real chance of each."),
        "ticket": ("Accumulator builder: the real chance of your bet slip",
                   "Build your accumulator: Probalis works out the chance it wins, spots the riskiest match and tells "
                   "you if the odds are worth it."),
        "historique": ("Prediction history: our verified results",
                       "Every past Probalis prediction with its real result: success rate by confidence level."),
        "historique_basket": ("Basketball prediction history: verified results",
                              "Past Probalis basketball predictions with their real result."),
    },
}
for _l in LANGS:
    UI[_l]["seo"] = {k: {"title": v[0], "description": v[1]} for k, v in _SEO[_l].items()}

# Accueil guidé (27/12/2026) : lien « Refaire » dans Mon compte
UI["fr"]["onb_redo"] = "Refaire mon accueil personnalisé"
UI["en"]["onb_redo"] = "Redo my personalised home"
# Mon compte refait (28/12/2026) : profil (pseudo, avatar), chiffres, équipes et compétitions avec leurs logos
UI["fr"].update({"me_edit": "Modifier", "me_since": "Membre depuis", "me_teams": "Équipes", "me_leagues": "Compétitions",
                 "me_change": "Changer", "me_no_leagues": "Aucune compétition favorite pour l'instant.",
                 "me_save": "Enregistrer", "me_cancel": "Annuler", "me_title": "Mon profil"})
UI["en"].update({"me_edit": "Edit", "me_since": "Member since", "me_teams": "Teams", "me_leagues": "Competitions",
                 "me_change": "Change", "me_no_leagues": "No favourite competition yet.",
                 "me_save": "Save", "me_cancel": "Cancel", "me_title": "My profile"})
