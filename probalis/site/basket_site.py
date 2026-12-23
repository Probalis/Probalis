"""Pages du basket : liste des matchs (basket.html), fiche de chaque match (match/basket-….html), fiches des matchs
terminés, paris du jour par niveau (paris-basket.html) et Historique (historique-basket.html). Depuis le 23/12/2026,
le basket a tout ce qu'a le foot : les trois niveaux, les coupons, « Notre forme », le bilan par période et les
analyses des derniers jours, avec les mêmes modèles de pages et les mêmes vues (build._day_view…).
Les chiffres sont protégés comme ceux du foot (lock.py) : un compte gratuit voit le n° 1 de chaque niveau et le
match de son analyse gratuite du jour, le Premium tout.

Données : probalis/basket/pipeline.py (matchs à venir), probalis/basket/history.py (paris figés, résultats) et
probalis/basket/days.py (paris du jour par niveau, coupons).
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from . import i18n
from .picks import book_odds, day_key
from .lock import Locker
from ..basket import days as bdays
from ..basket.history import over as rec_over
from ..basket.leagues import BY_CODE, LEAGUES
from ..core.names import clean_team

PAST_DAYS = 30            # fiches des matchs terminés gardées 30 jours (liens partagés)
FIABILITE = Path(__file__).resolve().parents[1] / "basket" / "fiabilite.json"   # test du moteur (basket/backtest.py)
GROUPS = (("main", ("bk_ml", "bk_1x2")), ("handicap", ("bk_hc",)), ("points", ("bk_ou", "bk_oe")),
          ("team", ("bk_tt1", "bk_tt2")), ("half", ("bk_1x2_1h", "bk_ou_1h")))

TEXT = {
    "fr": {
        "sport_label": "Choisir le sport", "sport_foot": "Foot", "sport_basket": "Basket",
        "bk_matches_title": "Les matchs de basket", "bk_matches_lead": "NBA, EuroLeague, EuroCup et NCAA. Touche un match pour voir ses paris.",
        "bk_no_matches": "Aucun match de basket à venir pour l'instant.",
        "bk_odds_note": "1 2 : cotes des bookmakers au dernier calcul, prolongations comprises. Vérifie celle de ton bookmaker avant de jouer.",
        "bk_odds_label": "Cotes des bookmakers",
        "bk_vd_lead": "Les paris les plus sûrs de ce match, avec la chance qu'ils passent. Jamais une certitude.",
        "bk_ot_note": "Prolongations comprises.",
        "bk_exp_title": "Score attendu", "bk_exp_total": "Total attendu : {x} points",
        "bk_form_title": "Forme", "bk_form_lead": "Les 5 derniers matchs de chaque équipe dans cette compétition.",
        "bk_record": "Saison : {w} V – {l} D", "bk_home": "à domicile", "bk_away": "à l'extérieur", "bk_ot_short": "a.p.",
        "bk_book_title": "Cotes des bookmakers", "bk_book_lead": "Les cotes que nous avons lues pour ce match ({b}). Vérifie toujours celles de ton bookmaker.",
        "bk_book_win": "Vainqueur", "bk_book_hc": "Handicap", "bk_book_tot": "Total de points", "bk_over": "plus", "bk_under": "moins",
        "bk_books": "moyenne de {n}",
        "bk_src_market_help": "Les chances sont calées sur les cotes des bookmakers, puis tous les paris en sont déduits.",
        "bk_src_model_help": "Pas encore de cotes pour ce match : estimation par la force des équipes seule, moins précise.",
        "bk_how": "On mesure la force de chaque équipe (écart de points et rythme de jeu) sur ses matchs récents, on la mélange aux cotes des bookmakers quand on les a, puis on calcule la chance de chaque score, prolongations comprises. Testé sur des matchs jamais vus (7 924 de NCAA, 1 747 de NBA, 582 d'EuroLeague, 355 d'EuroCup) : les chances annoncées sont arrivées à 1 ou 2 points près.",
        "bk_g_main": "Vainqueur", "bk_g_handicap": "Handicap", "bk_g_points": "Points", "bk_g_team": "Équipes", "bk_g_half": "1re mi-temps",
        "bk_q_ml": "Qui gagne le match ?", "bk_q_hc": "Handicap", "bk_q_ou": "Points dans le match", "bk_q_tt": "Points de {team}",
        "bk_q_ou_1h": "Points en 1re mi-temps", "bk_q_1x2_1h": "Qui mène à la mi-temps ?",
        "bk_final": "Terminé", "bk_past_lead": "Ce match est terminé. Voici les paris que donnait notre analyse avant le match.",
        "bk_res_won": "Gagné", "bk_res_lost": "Perdu", "bk_void": "Match annulé ou reporté : paris remboursés.",
        # Paris du jour, Historique et analyses du basket (23/12/2026)
        "bk_bets_lead": "Pour chaque niveau de risque, nos 5 paris de basket les plus probables du jour : vainqueur, handicap, total de points. Ils sont enregistrés avant les matchs : les résultats arrivent dans l'Historique.",
        "bk_pct_note": "Au basket, tous les paris comptent les prolongations, sauf ceux de la 1re mi-temps.",
        "bk_hist_lead": "Chaque jour, les paris du jour et les coupons du basket sont enregistrés avant les matchs, puis réglés automatiquement avec le score final, prolongations comprises. Rien n'est effacé.",
        "bk_ha_lead": "Chaque match de basket analysé, son score final et ses paris : justes ou faux.",
        "bk_ha_day": "{won} paris justes sur {n} ({rate}) pour {ann} annoncés",
        "bk_ha_best": "Pari « le plus sûr » : {won} sur {n} ({rate})",
        "bk_ha_note": "Chaque pari est enregistré avant le match, puis jugé avec le score final, prolongations comprises (1re mi-temps : avec le score à la pause).",
        "bk_forme_cap": "Un point par pari « Prudent » du basket, du {a} au {b}.",
        "bk_forme_cap1": "Un point par pari « Prudent » du basket, le {a}.",
        "bk_rel_tested": "matchs testés sur les saisons {season}, que le moteur n'avait jamais vues",
        "bk_rel_best": "des paris annoncés entre 60 et 90 % justes sur ce test ({a} annoncés)",
        "bk_m_ml": "Vainqueur", "bk_m_hc": "Handicap", "bk_m_ou": "Total de points", "bk_m_ou_1h": "1re mi-temps",
        "bk_book_us": "un bookmaker américain", "bk_and": "et",
    },
    "en": {
        "sport_label": "Choose the sport", "sport_foot": "Football", "sport_basket": "Basketball",
        "bk_matches_title": "Basketball games", "bk_matches_lead": "NBA, EuroLeague, EuroCup and NCAA. Tap a game to see its picks.",
        "bk_no_matches": "No upcoming basketball games yet.",
        "bk_odds_note": "1 2: bookmaker odds at the last update, overtime included. Check your own bookmaker's before you bet.",
        "bk_odds_label": "Bookmaker odds",
        "bk_vd_lead": "The most reliable picks of this game, with the chance that they win. Never a certainty.",
        "bk_ot_note": "Overtime included.",
        "bk_exp_title": "Expected score", "bk_exp_total": "Expected total: {x} points",
        "bk_form_title": "Form", "bk_form_lead": "Each team's last 5 games in this competition.",
        "bk_record": "Season: {w} W – {l} L", "bk_home": "home", "bk_away": "away", "bk_ot_short": "OT",
        "bk_book_title": "Bookmaker odds", "bk_book_lead": "The odds we read for this game ({b}). Always check your own bookmaker's.",
        "bk_book_win": "Winner", "bk_book_hc": "Handicap", "bk_book_tot": "Total points", "bk_over": "over", "bk_under": "under",
        "bk_books": "average of {n}",
        "bk_src_market_help": "Chances are calibrated on bookmaker odds, then every pick is derived from them.",
        "bk_src_model_help": "No odds for this game yet: estimate from team strength alone, less precise.",
        "bk_how": "We measure each team's strength (point margin and pace) over its recent games, blend it with bookmaker odds when we have them, then work out the chance of every score, overtime included. Tested on games never seen before (7,924 NCAA, 1,747 NBA, 582 EuroLeague, 355 EuroCup): the announced chances came true within 1 or 2 points.",
        "bk_g_main": "Winner", "bk_g_handicap": "Handicap", "bk_g_points": "Points", "bk_g_team": "Teams", "bk_g_half": "1st half",
        "bk_q_ml": "Who wins the game?", "bk_q_hc": "Handicap", "bk_q_ou": "Points in the game", "bk_q_tt": "{team} points",
        "bk_q_ou_1h": "1st-half points", "bk_q_1x2_1h": "Who leads at half-time?",
        "bk_final": "Final", "bk_past_lead": "This game is over. Here are the picks our analysis gave before the game.",
        "bk_res_won": "Won", "bk_res_lost": "Lost", "bk_void": "Game cancelled or postponed: picks refunded.",
        # Daily bets, History and analyses for basketball (23/12/2026)
        "bk_bets_lead": "For each risk level, our 5 most likely basketball bets of the day: winner, handicap, total points. They're recorded before tip-off: results show up in History.",
        "bk_pct_note": "In basketball, every bet includes overtime, except 1st-half bets.",
        "bk_hist_lead": "Every day, the basketball bets of the day and accumulators are recorded before tip-off, then settled automatically with the final score, overtime included. Nothing is deleted.",
        "bk_ha_lead": "Every basketball game we analysed, its final score and its picks: right or wrong.",
        "bk_ha_day": "{won} correct picks out of {n} ({rate}) for {ann} announced",
        "bk_ha_best": "“Most reliable” pick: {won} out of {n} ({rate})",
        "bk_ha_note": "Every pick is recorded before tip-off, then judged with the final score, overtime included (1st half: with the half-time score).",
        "bk_forme_cap": "One dot per “Safe” basketball bet, from {a} to {b}.",
        "bk_forme_cap1": "One dot per “Safe” basketball bet, on {a}.",
        "bk_rel_tested": "games tested on the {season} seasons, which the engine had never seen",
        "bk_rel_best": "of picks announced between 60 and 90% right in that test ({a} announced)",
        "bk_m_ml": "Winner", "bk_m_hc": "Handicap", "bk_m_ou": "Total points", "bk_m_ou_1h": "1st half",
        "bk_book_us": "a US bookmaker", "bk_and": "and",
    },
}
for _lang, _txt in TEXT.items():  # textes ajoutés à ceux de l'appli (aucune clé du foot n'est remplacée)
    for _k, _v in _txt.items():
        i18n.UI[_lang].setdefault(_k, _v)


# --- Textes des paris ----------------------------------------------------------------------------------------

def _L(x, lang, signed=False) -> str:
    return i18n.line_txt(float(x), lang, signed) if x is not None else ""


def market_title(key: str, line, lang: str, home: str, away: str) -> str:
    fr = lang == "fr"
    L = _L(line, lang)
    return {
        "bk_ml": "Vainqueur (prolongations comprises)" if fr else "Winner (overtime included)",
        "bk_1x2": "Résultat à la fin du temps réglementaire" if fr else "Result at the end of regulation",
        "bk_hc": (f"Handicap : {home} {_L(line, lang, True)}" if fr else f"Handicap: {home} {_L(line, lang, True)}"),
        "bk_ou": (f"Total de points : {L}" if fr else f"Total points: {L}"),
        "bk_tt1": (f"Points de {home} : {L}" if fr else f"{home} points: {L}"),
        "bk_tt2": (f"Points de {away} : {L}" if fr else f"{away} points: {L}"),
        "bk_oe": "Total de points : pair ou impair" if fr else "Total points: odd or even",
        "bk_1x2_1h": "1re mi-temps : résultat" if fr else "1st half: result",
        "bk_ou_1h": (f"1re mi-temps : total de points {L}" if fr else f"1st half: total points {L}"),
    }.get(key, key)


def selection_label(key: str, sel: str, line, lang: str, home: str, away: str) -> str:
    fr = lang == "fr"
    if key in ("bk_ml", "bk_1x2", "bk_1x2_1h"):
        if sel == "X":
            return ("Égalité (prolongation)" if key == "bk_1x2" else "Égalité") if fr else \
                ("Tie (overtime)" if key == "bk_1x2" else "Tie")
        return home if sel == "1" else away
    if key == "bk_hc":
        return f"{home} {_L(line, lang, True)}" if sel == "1" else f"{away} {_L(-float(line), lang, True)}"
    if key in ("bk_ou", "bk_ou_1h", "bk_tt1", "bk_tt2"):
        L = _L(line, lang)
        if fr:
            return f"Plus de {L} points" if sel == "over" else f"Moins de {L} points"
        return f"Over {L} points" if sel == "over" else f"Under {L} points"
    if key == "bk_oe":
        return ("Impair" if sel == "odd" else "Pair") if fr else ("Odd" if sel == "odd" else "Even")
    return sel


def _question(pk: dict, lang: str, home: str, away: str) -> str:
    t = i18n.UI[lang]
    k = pk["k"]
    if k in ("bk_tt1", "bk_tt2"):
        return t["bk_q_tt"].format(team=home if k == "bk_tt1" else away)
    return t.get("bk_q_" + k[3:], market_title(k, pk.get("l"), lang, home, away))


# --- Petits outils -------------------------------------------------------------------------------------------

def _crest(name: str, logo: str | None) -> dict:
    """Logo d'une équipe de basket : celui de la source (ESPN, site de l'EuroLeague), jamais celui d'un club de foot homonyme."""
    from . import build as B  # noqa: PLC0415 (évite l'import circulaire)
    words = [w for w in name.replace("-", " ").split() if w[:1].isalnum()]
    initials = (words[0][:1] + (words[1][:1] if len(words) > 1 else words[0][1:2])).upper() if words else "?"
    color = B.CREST_COLORS[int(hashlib.md5(name.encode()).hexdigest(), 16) % len(B.CREST_COLORS)]
    return {"initials": initials, "color": color, "img": B._img(logo, "tiny"), "img_lg": B._img(logo, "small"),
            "dark": bool(B.LOGOS is not None and B.LOGOS.light(logo))}


def league_view(lg, lang: str, count: int) -> dict:
    from . import build as B  # noqa: PLC0415
    fr = lang == "fr"
    name = lg.name_fr if fr else lg.name_en
    country = lg.country_fr if fr else lg.country_en
    words = [w for w in name.replace("-", " ").split() if w[:1].isalnum()]
    return {"code": lg.code, "name": name, "country": country, "logo": B._img(lg.logo or None, "tiny"),
            "on_dark": bool(lg.logo and B.LOGOS is not None and B.LOGOS.light(lg.logo)),
            "initials": ("".join(w[0] for w in words[:2]).upper() or "?") if len(words) > 1 else name[:2].upper(),
            "count": count, "search": i18n.fold(f"{name} {country} {lg.name_en} {lg.country_en}")}


def logo_urls(bdata: dict | None, bhist: dict | None) -> set[str]:
    urls = {lg.logo for lg in LEAGUES if lg.logo}
    for m in (bdata or {}).get("matches") or []:
        urls |= {m["home"].get("logo"), m["away"].get("logo")}
    for r in ((bhist or {}).get("matches") or {}).values():
        urls |= {r.get("hl"), r.get("al")}
    return {u for u in urls if u}


def _level(p: float) -> str:
    return "hi" if p >= 0.7 else "mid" if p >= 0.5 else "lo"


def _row(label: str, p: float, fair, lang: str) -> dict:
    return {"label": label, "p": p, "pct": i18n.pct(p, lang), "w": round(min(max(p, 0), 1) * 100, 1),
            "level": _level(p), "fair": i18n.odds(fair, lang) if fair and fair < 1000 else "—"}


def _pick_view(pk: dict, m: dict, lang: str) -> dict:
    home, away = m["home"]["name"], m["away"]["name"]
    p = pk["p"]
    return {"q": _question(pk, lang, home, away),
            "ans": selection_label(pk["k"], pk["s"], pk.get("l"), lang, home, away),
            "pct": i18n.pct(p, lang), "odds": i18n.odds(1 / p, lang) if p > 0 else "—", "w": round(p * 100, 1),
            "level": _level(p), "r": pk.get("r")}


def _form_view(team: dict, lang: str, year: int) -> dict:
    from . import build as B  # noqa: PLC0415
    t = i18n.UI[lang]
    rows = []
    for r in team.get("form") or []:
        res = r["res"]
        where = t["bk_home"] if r["home"] else t["bk_away"]
        date_txt = B._date_short(r["date"], lang, year)
        score = r["score"].replace("-", "–") + (f" {t['bk_ot_short']}" if r.get("ot") else "")
        rows.append({"r": res, "l": t["form_r_" + res], "rl": t["form_rl_" + res], "o": clean_team(r["vs"]),
                     "sub": f"{where} · {date_txt}", "score": score,
                     "tip": f"{t['form_rl_' + res]} {score} · {clean_team(r['vs'])} · {date_txt}"})
    w, l_ = team.get("record") or (0, 0)
    return {"name": clean_team(team["name"]), "crest": _crest(team["name"], team.get("logo")), "rows": rows,
            "chips": list(reversed(rows)), "aria": ", ".join(r["rl"] for r in reversed(rows)),
            "record": t["bk_record"].format(w=w, l=l_), "see": t["form_see"].format(n=len(rows))}


def _book_view(o: dict | None, m: dict, lang: str) -> dict | None:
    """Cotes lues chez les bookmakers (vraies cotes, jamais estimées)."""
    if not o:
        return None
    t = i18n.UI[lang]
    home, away = m["home"]["name"], m["away"]["name"]
    od = lambda x: i18n.odds(x, lang) if x else "—"  # noqa: E731
    rows = []
    if o.get("ml_h") and o.get("ml_a"):
        rows.append({"label": t["bk_book_win"], "a": {"n": home, "o": od(o["ml_h"])}, "b": {"n": away, "o": od(o["ml_a"])}})
    if o.get("spread") is not None:
        s = float(o["spread"])
        rows.append({"label": t["bk_book_hc"], "a": {"n": f"{home} {_L(s, lang, True)}", "o": od(o.get("spread_h"))},
                     "b": {"n": f"{away} {_L(-s, lang, True)}", "o": od(o.get("spread_a"))}})
    if o.get("total") is not None:
        L = _L(o["total"], lang)
        rows.append({"label": f"{t['bk_book_tot']} {L}", "a": {"n": f"{t['bk_over']} {L}", "o": od(o.get("over"))},
                     "b": {"n": f"{t['bk_under']} {L}", "o": od(o.get("under"))}})
    if not rows:
        return None
    book = o.get("book") or ""
    if book.endswith(" bookmakers"):
        book = t["bk_books"].format(n=book.split()[0]) + " bookmakers"
    else:  # cotes d'un seul bookmaker (ESPN) : on ne le nomme jamais sur le site
        book = t["bk_book_us"]
    return {"rows": rows, "lead": t["bk_book_lead"].format(b=book)}


# --- Vues d'un match -----------------------------------------------------------------------------------------

def live_ref(mid: str, kickoff: str) -> str | None:
    """Direct du basket (23/12/2026) : « championnat/n°/jour » lu par app.js et par la fonction des alertes.
    NBA, NCAA : n° ESPN et jour de New York (celui de la liste des matchs d'ESPN : heure universelle moins 5 h, les
    matchs ne commencent jamais entre minuit et 5 h là-bas). EuroLeague, EuroCup : n° à 10 chiffres fait du match
    (« eul-E2026_187 » -> « 8120260187 » : 8, 1 EuroLeague ou 2 EuroCup, la saison, le n° du match sur 4 chiffres),
    qui sert aussi de n° de cloche et ne croise jamais ceux d'ESPN. None si le n° n'a pas la forme attendue."""
    lg, _, raw = mid.partition("-")
    ko = _utc(kickoff)
    if lg in ("nba", "ncaa") and re.fullmatch(r"\d{5,12}", raw):
        return f"{lg}/{raw}/{(ko - timedelta(hours=5)).strftime('%Y%m%d')}"
    e = re.fullmatch(r"([EU])(\d{4})_(\d{1,4})", raw)
    if lg in ("eul", "euc") and e and (e.group(1) == "E") == (lg == "eul"):
        return f"{lg}/8{'1' if lg == 'eul' else '2'}{e.group(2)}{int(e.group(3)):04d}/{ko.strftime('%Y%m%d')}"
    return None


def alerts_matches(bdata: dict | None, now: datetime, window: tuple[int, int]) -> list[dict]:
    """Matchs du basket pour la fonction des alertes (23/12/2026), même forme que build._alerts_data (foot), plus
    « sp » = « b » et « bd » (jour de la liste ESPN, NBA et NCAA). « e » : « championnat/n° » (live_ref), « pk » : les
    paris du match (au plus 4), avec leur libellé comme sur les cartes."""
    from . import build as B  # noqa: PLC0415
    out = []
    lo, hi = now - timedelta(hours=window[0]), now + timedelta(hours=window[1])
    for m in (bdata or {}).get("matches") or []:
        ref = live_ref(m["id"], m["kickoff"]) if m.get("league") in BY_CODE and m.get("markets") else None
        ko = _utc(m["kickoff"])
        if not ref or not lo <= ko <= hi:
            continue
        lg, num, day = ref.split("/")
        home, away = clean_team(m["home"]["name"]), clean_team(m["away"]["name"])
        pks = m.get("picks") or []

        def label(pk, lang):
            return _tix_label({"k": pk["k"], "s": pk["s"], "l": pk.get("l")}, lang, home, away)

        L = BY_CODE[m["league"]]
        push = (lambda url: B.LOGOS.push_base(url) if B.LOGOS is not None else None)
        out.append({"s": m["slug"], "e": f"{lg}/{num}", "bd": day if lg in ("nba", "ncaa") else None, "sp": "b",
                    "l": m["league"], "k": ko.strftime("%Y-%m-%dT%H:%M:%S+00:00"), "h": home, "a": away,
                    "top": ({lang: f"{label(pks[0], lang)} · {i18n.pct(pks[0]['p'], lang)}" for lang in i18n.LANGS}
                            if pks else None),
                    "lg": {"fr": L.name_fr, "en": L.name_en},
                    "hl": push(m["home"].get("logo")), "al": push(m["away"].get("logo")),
                    "pk": [[pk["k"], pk.get("l"), pk["s"], 1, {lang: label(pk, lang) for lang in i18n.LANGS}]
                           for pk in pks]})
    return out


def match_view(m: dict, lang: str) -> dict:
    t = i18n.UI[lang]
    lg = BY_CODE[m["league"]]
    m = {**m, "home": {**m["home"], "name": clean_team(m["home"]["name"])},
         "away": {**m["away"], "name": clean_team(m["away"]["name"])}}
    home, away = m["home"]["name"], m["away"]["name"]
    ko = datetime.fromisoformat(m["kickoff"].replace("Z", "+00:00"))
    ml = next(x for x in m["markets"] if x["key"] == "bk_ml")["sel"]
    p1, p2 = ml["1"]["p"], ml["2"]["p"]
    groups = []
    for g, keys in GROUPS:
        mks = []
        for mk in m["markets"]:
            if mk["key"] not in keys:
                continue
            mks.append({"title": market_title(mk["key"], mk.get("line"), lang, home, away),
                        "rows": [_row(selection_label(mk["key"], s, mk.get("line"), lang, home, away), v["p"],
                                      v.get("fair"), lang) for s, v in mk["sel"].items()]})
        if mks:
            groups.append({"key": "b" + g, "title": t["bk_g_" + g], "markets": mks})
    o = m.get("odds") or {}
    mk2 = [i18n.odds(o["ml_h"], lang), i18n.odds(o["ml_a"], lang)] if o.get("ml_h") and o.get("ml_a") else None
    picks = [_pick_view(pk, m, lang) for pk in m.get("picks") or []]
    e = m["expect"]
    lv = league_view(lg, lang, 0)
    kickoff = ko.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+00:00")
    return {
        **m, "kickoff": kickoff, "sport": "basket", "espn": None, "bk": live_ref(m["id"], m["kickoff"]),
        "league_name": lv["name"], "country": lv["country"], "league_logo": lv["logo"], "league_on_dark": lv["on_dark"],
        "league_initials": lv["initials"],
        "home_crest": _crest(home, m["home"].get("logo")), "away_crest": _crest(away, m["away"].get("logo")),
        "day_short": i18n.day_short(ko, lang), "day_med": i18n.day_med(ko, lang),
        "mk2": mk2, "see_txt": t["see_picks"],
        "p1": p1, "p2": p2, "p1_txt": i18n.pct(p1, lang), "p2_txt": i18n.pct(p2, lang), "best": 0 if p1 >= p2 else 2,
        "top": picks[0] if picks else None, "rows": picks[1:],
        "exp_home": i18n.dec(e["home_pts"], lang, 0), "exp_away": i18n.dec(e["away_pts"], lang, 0),
        "exp_total": i18n.dec(e["total"], lang, 0),
        "exp_share": round(100 * e["home_pts"] / (e["home_pts"] + e["away_pts"]), 1),
        "form": [_form_view(m["home"], lang, ko.year), _form_view(m["away"], lang, ko.year)],
        "book": _book_view(o, m, lang), "groups": groups,
        "n_markets": sum(len(g["markets"]) for g in groups), "compare": compare_view(m, lang),
    }


def past_view(rec: dict, lang: str) -> dict:
    """Fiche d'un match terminé : le score et les paris annoncés avant le match, gagnés ou perdus (tout est public)."""
    lg = BY_CODE[rec["league"]]
    ko = datetime.fromisoformat(rec["kickoff"].replace("Z", "+00:00"))
    m = {"home": {"name": clean_team(rec["home"])}, "away": {"name": clean_team(rec["away"])}}
    picks = [_pick_view(pk, m, lang) for pk in rec.get("picks") or []]
    lv = league_view(lg, lang, 0)
    return {"slug": rec["slug"], "id": rec["id"], "league": rec["league"], "kickoff": rec["kickoff"], "past": True,
            "home": m["home"], "away": m["away"], "league_name": lv["name"], "league_logo": lv["logo"],
            "league_on_dark": lv["on_dark"], "league_initials": lv["initials"],
            "home_crest": _crest(m["home"]["name"], rec.get("hl")), "away_crest": _crest(m["away"]["name"], rec.get("al")),
            "day_med": i18n.day_med(ko, lang), "score": rec.get("score"), "void": rec.get("void"),
            "top": picks[0] if picks else None, "rows": picks[1:],
            "exp_home": i18n.dec(rec["exp"][0], lang, 0), "exp_away": i18n.dec(rec["exp"][1], lang, 0),
            "exp_total": i18n.dec(sum(rec["exp"]), lang, 0),
            "exp_share": round(100 * rec["exp"][0] / max(sum(rec["exp"]), 1), 1)}


# --- Paris du jour, Historique, analyses (23/12/2026) : mêmes vues que le foot ----------------------------------

def _utc(iso: str) -> datetime:
    return datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(timezone.utc)


def _league_name(code: str, lang: str) -> str:
    lg = BY_CODE.get(code)
    return (lg.name_fr if lang == "fr" else lg.name_en) if lg else code


def mini_match(mt: dict, lang: str, pages: set) -> dict:
    """Un match dans une liste de paris : même forme que build._mini_match (foot)."""
    ko = _utc(mt["kickoff"])
    home, away = clean_team(mt["home"]["name"]), clean_team(mt["away"]["name"])
    return {"slug": mt["slug"] if mt["slug"] in pages else None, "kickoff": ko.strftime("%Y-%m-%dT%H:%M:%S+00:00"),
            "home": home, "away": away, "home_crest": _crest(home, mt["home"].get("logo")),
            "away_crest": _crest(away, mt["away"].get("logo")), "day_short": i18n.day_short(ko, lang),
            "score": mt.get("score"), "void": mt.get("void"), "live": False,
            "league_name": _league_name(mt["league"], lang)}


def _market_name(key: str, lang: str, home: str, away: str) -> str:
    t = i18n.UI[lang]
    if key in ("bk_tt1", "bk_tt2"):
        return t["bk_q_tt"].format(team=home if key == "bk_tt1" else away)
    return t.get("bk_m_" + key[3:], market_title(key, None, lang, home, away))


def pick_view(c: dict, mt: dict, lang: str, pages: set, why: dict | None = None) -> dict:
    """Carte d'un pari du jour du basket : même forme que build._pick_view, bouton « Ajouter au ticket » compris."""
    from . import build as B  # noqa: PLC0415
    mm = mini_match(mt, lang, pages)
    p = c["p"]
    shown = min(p, 0.99)
    pk = {"k": c["key"], "s": c["sel"], "l": c["line"]}
    label, market = _tix_label(pk, lang, mm["home"], mm["away"]), _market_name(c["key"], lang, mm["home"], mm["away"])
    return {"id": c["id"], "label": label, "market": market, "p": p, "pct": i18n.pct(shown, lang),
            "dash": f"{B.RING * shown:.1f} {B.RING:.1f}", "fair": i18n.odds(c["fair"], lang),
            "book": i18n.odds(book_odds(c["fair"]), lang), "times": B._times(p, lang), "res": c.get("res"),
            "match": mm, "why": None,
            "add": {"id": c["id"], "mid": c["mid"], "key": c["key"], "line": c["line"], "sel": c["sel"], "p": p,
                    "fair": c["fair"], "l": label, "m": market, "h": mm["home"], "a": mm["away"], "ko": mm["kickoff"],
                    "s": mm["slug"]}}


def ticket_match(m: dict, lang: str) -> dict:
    """Un match de basket pour le constructeur de coupons (onglet Ticket) : même forme que build._ticket_data
    (foot), plus « sp » = « b ». Paris : ceux des listes du jour (vainqueur, handicap, total, points d'une équipe,
    1re mi-temps), avec les mêmes libellés que les cartes de l'onglet Paris."""
    home, away = clean_team(m["home"]["name"]), clean_team(m["away"]["name"])
    hc, ac = _crest(home, m["home"].get("logo")), _crest(away, m["away"].get("logo"))
    ko = _utc(m["kickoff"])
    return {"id": m["id"], "s": m["slug"], "k": ko.strftime("%Y-%m-%dT%H:%M:%S+00:00"), "d": bdays.day_key(m["kickoff"]),
            "lg": _league_name(m["league"], lang), "lc": m["league"], "h": home, "a": away,
            "hc": [hc["initials"], hc["color"], hc["img"]], "ac": [ac["initials"], ac["color"], ac["img"]],
            "q": "high" if m.get("source") == "market" else "medium", "e": 1 if bdays.eligible(m, None) else 0, "sp": "b",
            "c": [[c["key"], c["line"], c["sel"], c["p"], c["fair"],
                   _tix_label({"k": c["key"], "s": c["sel"], "l": c["line"]}, lang, home, away),
                   _market_name(c["key"], lang, home, away)] for c in bdays.candidates(m)]}


def ticket_matches(bdata: dict | None, lang: str, now: datetime) -> list[dict]:
    return [ticket_match(m, lang) for m in (bdata or {}).get("matches") or []
            if m.get("league") in BY_CODE and m.get("markets") and _utc(m["kickoff"]) > now]


def compare_view(m: dict, lang: str) -> dict:
    """« Compare ta cote » d'un match de basket : chaque pari des listes du jour, rangé par marché (même forme que
    build._compare du foot ; sert aussi au bouton « Ajouter au ticket »)."""
    home, away = m["home"]["name"], m["away"]["name"]
    groups: dict[str, dict] = {}
    items = {}
    for mk in m["markets"]:
        if mk["key"] not in bdays.KEYS:
            continue
        g = groups.setdefault(_market_name(mk["key"], lang, home, away), {"opts": []})
        for s, v in mk["sel"].items():
            if not v.get("fair"):
                continue
            sid = f"{mk['key']}|{mk.get('line')}|{s}"
            items[sid] = {"p": round(v["p"], 5), "fair": round(v["fair"], 4)}
            g["opts"].append({"id": sid, "label": _tix_label({"k": mk["key"], "s": s, "l": mk.get("line")}, lang, home, away)})
    ml = next((x for x in m["markets"] if x["key"] == "bk_ml"), None)
    fav = "1" if not ml or ml["sel"]["1"]["p"] >= ml["sel"]["2"]["p"] else "2"
    return {"groups": [{"title": k, "opts": v["opts"]} for k, v in groups.items()], "items": items,
            "default": f"bk_ml|None|{fav}", "source": m.get("source")}


def _an_match(rec: dict, lang: str, pages: set) -> dict:
    """Un match terminé du bloc « Analyses » : son score, ses paris (le premier est le plus sûr), justes ou faux."""
    mt = {"slug": rec["slug"], "league": rec["league"], "kickoff": rec["kickoff"],
          "home": {"name": rec["home"], "logo": rec.get("hl")}, "away": {"name": rec["away"], "logo": rec.get("al")},
          "score": rec.get("score"), "void": rec.get("void")}
    mm = mini_match(mt, lang, pages)
    status = "void" if rec.get("void") else ("done" if rec.get("score") else "wait")
    rows = []
    for i, pk in enumerate(rec.get("picks") or []):
        r = pk.get("r")
        if status == "void" or (status == "done" and r is None):
            r = "void"   # match annulé, ou pari qui ne se règle pas (score de la mi-temps inconnu) : remboursé
        rows.append({"q": _question(pk, lang, mm["home"], mm["away"]),
                     "ans": selection_label(pk["k"], pk["s"], pk.get("l"), lang, mm["home"], mm["away"]),
                     "cls": "yes bk-a", "pct": i18n.pct(pk["p"], lang), "p": pk["p"], "res": r, "best": i == 0,
                     "k": pk["k"]})
    done = [r for r in rows if r["res"] in ("won", "lost")]
    return {**mm, "id": rec["id"], "league": rec["league"], "rows": rows, "best": rows[0] if rows else None,
            "status": status, "ok": sum(1 for r in done if r["res"] == "won"), "n": len(done)}


def _an_stats(items: list[dict]) -> dict:
    n = won = bn = bw = 0
    ann = 0.0
    for it in items:
        for r in it["rows"]:
            if r["res"] not in ("won", "lost"):
                continue
            n += 1
            won += r["res"] == "won"
            ann += r["p"]
            if r["best"]:
                bn += 1
                bw += r["res"] == "won"
    return {"n": n, "won": won, "ann": ann / n if n else None, "bn": bn, "bw": bw}


def _an_sum_txt(s: dict, lang: str) -> dict:
    t = i18n.UI[lang]
    rate = s["won"] / s["n"] if s["n"] else None
    return {"n": s["n"], "won": s["won"], "rate": rate, "rate_txt": i18n.pct(rate, lang) if rate is not None else "—",
            "txt": t["bk_ha_day"].format(won=i18n.num(s["won"], lang, 0), n=i18n.num(s["n"], lang, 0),
                                         rate=i18n.pct(rate, lang), ann=i18n.pct(s["ann"], lang)) if s["n"] else None,
            "best": t["bk_ha_best"].format(won=s["bw"], n=s["bn"], rate=i18n.pct(s["bw"] / s["bn"], lang))
            if s["bn"] else None}


def analyses_view(bhist: dict | None, now: datetime, lang: str, pages: set) -> dict:
    """Bloc « Analyses des derniers jours » du basket : même forme que build._analyses_view (foot)."""
    t = i18n.UI[lang]
    recs = [r for r in ((bhist or {}).get("matches") or {}).values() if r.get("picks")]
    by_day: dict[str, list[dict]] = {}
    for r in recs:
        by_day.setdefault(day_key(_utc(r["kickoff"])), []).append(r)
    order = {lg.code: i for i, lg in enumerate(LEAGUES)}
    td = date.fromisoformat(day_key(now))
    tabs = []
    for off, label in ((0, t["tk_today"]), (1, t["ha_yesterday"]), (2, t["ha_before"])):
        d = td - timedelta(days=off)
        shown = [r for r in by_day.get(d.isoformat(), []) if rec_over(r, now)]
        if off == 0 and not shown:
            continue
        items = sorted((_an_match(r, lang, pages) for r in shown),
                       key=lambda x: (order.get(x["league"], 99), x["kickoff"]))
        leagues = []
        for it in items:
            if not leagues or leagues[-1]["code"] != it["league"]:
                leagues.append({"code": it["league"], "name": it["league_name"], "matches": []})
            leagues[-1]["matches"].append(it)
        tabs.append({"key": f"d{off}", "label": label, "date": i18n.day_med(d, lang), "leagues": leagues,
                     "n_matches": len(items), "sum": _an_sum_txt(_an_stats(items), lang), "old": False})
    week, tot = [], {"n": 0, "won": 0, "ann": 0.0, "bn": 0, "bw": 0}
    for off in range(1, 8):
        d = td - timedelta(days=off)
        rs = [r for r in by_day.get(d.isoformat(), []) if rec_over(r, now)]
        if not rs:
            continue
        st = _an_stats([_an_match(r, lang, pages) for r in rs])
        for k in ("n", "won", "bn", "bw"):
            tot[k] += st[k]
        tot["ann"] += (st["ann"] or 0) * st["n"]
        week.append({"label": i18n.day_med(d, lang), "old": False, **_an_sum_txt(st, lang)})
    tot["ann"] = tot["ann"] / tot["n"] if tot["n"] else None
    return {"tabs": tabs, "week": week, "week_sum": _an_sum_txt(tot, lang)}


def reliability(lang: str) -> dict | None:
    """Carte « fiabilité » de l'onglet Paris du basket : le test du moteur sur des matchs jamais vus
    (basket/fiabilite.json), pour les paris annoncés entre 60 et 90 %."""
    try:
        rep = json.loads(FIABILITE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    games = sum(int(v.get("games") or 0) for v in rep.values())
    n = said = real = 0.0
    seasons: set[str] = set()
    for v in rep.values():
        seasons |= set(v.get("test") or [])
        for b in (v.get("all_markets") or {}).get("bins") or []:
            if 0.6 <= b["from"] < 0.9:
                n += b["n"]
                said += b["n"] * b["said"]
                real += b["n"] * b["real"]
    if not games or not n:
        return None
    t = i18n.UI[lang]
    ss = sorted(f"{x[:4]}/{x[-2:]}" if "/" in x else x for x in seasons)
    season = ss[0] if len(ss) == 1 else f"{', '.join(ss[:-1])} {t['bk_and']} {ss[-1]}"
    return {"n": i18n.count(games, lang), "season": season, "best": i18n.pct(real / n, lang),
            "best_ann": i18n.pct(said / n, lang)}


def _tix_label(pk: dict, lang: str, home: str, away: str) -> str:
    """Pari lisible sans la question : « La Laguna gagne », « Moins de 161,5 points », « Lakers : plus de 110,5 points »."""
    t = i18n.UI[lang]
    k, ans = pk["k"], selection_label(pk["k"], pk["s"], pk.get("l"), lang, home, away)
    if k == "bk_ml" and pk["s"] in ("1", "2"):
        return t["bk_wins"].format(team=ans)
    if k in ("bk_tt1", "bk_tt2"):
        return f"{home if k == 'bk_tt1' else away}{i18n.JS_COLON[lang]}{ans[:1].lower()}{ans[1:]}"
    if k == "bk_ou_1h":
        return f"{t['bk_g_half']}{i18n.JS_COLON[lang]}{ans[:1].lower()}{ans[1:]}"
    return ans


# --- Écriture des pages --------------------------------------------------------------------------------------

def write_pages(env, lk: Locker, common: dict, lang: str, out, bdata: dict | None, bhist: dict | None,
                now: datetime) -> set[str]:
    """Écrit les fiches des matchs (à venir et terminés), puis basket.html, paris-basket.html et
    historique-basket.html (mêmes modèles que le foot). Renvoie les adresses des fiches écrites."""
    from . import build as B  # noqa: PLC0415
    t = i18n.UI[lang]
    today = day_key(now)
    bh = bhist or {}
    views = [match_view(m, lang) for m in (bdata or {}).get("matches") or [] if m["league"] in BY_CODE]
    counts: dict[str, int] = {}
    for v in views:
        counts[v["league"]] = counts.get(v["league"], 0) + 1
    lviews = [league_view(lg, lang, counts.get(lg.code, 0)) for lg in LEAGUES]
    groups = [{**lv, "matches": [v for v in views if v["league"] == lv["code"]]} for lv in lviews if lv["count"]]
    chips = [lv for lv in lviews if lv["count"]]
    sp = B.sport_pages("basket")

    def render(name: str, **kw) -> str:  # les valeurs propres au basket remplacent celles du foot passées dans common
        return env.get_template(name).render(**{**common, "sport": "basket", "sp": sp, **kw})

    # Fiches d'abord : les listes de paris ne pointent que vers des fiches qui existent
    written = set()
    for v in views:
        lk.start(f"{lang}/match/{v['slug']}")
        (out / "match" / f"{v['slug']}.html").write_text(render(
            "match_basket.html", page="matches", m=v, root="../", path=f"match/{v['slug']}.html"), encoding="utf-8")
        written.add(v["slug"])
    limit = (now - timedelta(days=PAST_DAYS)).isoformat()
    for r in (bh.get("matches") or {}).values():
        if r["slug"] in written or r["kickoff"] < limit or not rec_over(r, now):
            continue
        pv = past_view(r, lang)
        lk.start(f"{lang}/match/{pv['slug']}")
        (out / "match" / f"{pv['slug']}.html").write_text(render(
            "match_basket.html", page="matches", m=pv, root="../", path=f"match/{pv['slug']}.html", noindex=True),
            encoding="utf-8")
        written.add(pv["slug"])

    pdays = B._paris_days(bh, today, lang, written, pv=pick_view, filters=bdays.FILTERS)
    yday = B._yesterday(bh, today, lang)
    forme = B._forme(bh, today, lang, sport="basket")
    tb = {**t, "matches_title": t["bk_matches_title"], "matches_lead": t["bk_matches_lead"],
          "no_matches": t["bk_no_matches"], "mk12_note": t["bk_odds_note"], "mk12_label": t["bk_odds_label"]}
    lk.start(f"{lang}/basket")
    (out / "basket.html").write_text(render(
        "matches.html", t=tb, page="matches", store="b", root="", path="basket.html",
        groups=groups, chips=chips, sheet=[{"key": "basket", "title": t["sport_basket"], "leagues": lviews}],
        featured=[], lead=None, n_matches=len(views), yday=yday, forme=forme, n_basket=len(views),
        tickets=B._tickets_foot(B._tops_today(pdays, today), lang)), encoding="utf-8")
    tp = {**t, "bets_lead": t["bk_bets_lead"], "rel_tested": t["bk_rel_tested"], "rel_best": t["bk_rel_best"],
          "est_note": f"{t['est_note']} {t['bk_pct_note']}"}
    lk.start(f"{lang}/paris-basket")
    (out / "paris-basket.html").write_text(render(
        "bets.html", t=tp, page="bets", root="", path="paris-basket.html", days=pdays,
        fams=list(bdays.FILTERS), today=today, tiers=list(B.picks.TIERS), yday=yday, rel=reliability(lang)),
        encoding="utf-8")
    th = {**t, "hist_lead": t["bk_hist_lead"], "ha_lead": t["bk_ha_lead"], "ha_note": t["bk_ha_note"]}
    lk.start(f"{lang}/historique-basket")
    (out / "historique-basket.html").write_text(render(
        "history.html", t=th, page="historique", root="", path="historique-basket.html",
        h=B._history_view(bh, today, lang, written, pv=pick_view, filters=bdays.FILTERS),
        an=analyses_view(bh, now, lang, written),
        sim=None, tiers=list(B.picks.TIERS)), encoding="utf-8")
    return written
