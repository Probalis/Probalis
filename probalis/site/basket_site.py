"""Pages du basket : liste des matchs (basket.html), fiche de chaque match (match/basket-….html), fiches des matchs
terminés et bilan dans l'Historique. Les chiffres sont protégés comme ceux du foot (lock.py) : un compte gratuit les
voit pour le match de son analyse gratuite du jour, le Premium pour tous.

Données : probalis/basket/pipeline.py (matchs à venir) et probalis/basket/history.py (paris figés, résultats).
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone

from . import i18n
from .picks import day_key
from .lock import Locker
from ..basket.history import over as rec_over
from ..basket.leagues import BY_CODE, LEAGUES

PAST_DAYS = 30            # fiches des matchs terminés gardées 30 jours (liens partagés)
HIST_DAYS = 7             # bilan de la page Historique : les 7 derniers jours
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
        "bk_hist_title": "Basket : le pari le plus sûr de chaque match",
        "bk_hist_lead": "Pour chaque match de basket analysé, le pari le plus sûr annoncé avant le match, et ce qui est arrivé.",
        "bk_hist_rate": "{won} réussis sur {n}", "bk_hist_days": "{d} derniers jours", "bk_hist_all": "Depuis le début",
        "bk_hist_none": "Pas encore de match de basket terminé.", "bk_hist_see": "Voir le match",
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
        "bk_hist_title": "Basketball: the most reliable pick of each game",
        "bk_hist_lead": "For each basketball game analysed, the most reliable pick announced before the game, and what happened.",
        "bk_hist_rate": "{won} won out of {n}", "bk_hist_days": "last {d} days", "bk_hist_all": "Since the start",
        "bk_hist_none": "No basketball game finished yet.", "bk_hist_see": "See the game",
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
        rows.append({"r": res, "l": t["form_r_" + res], "rl": t["form_rl_" + res], "o": r["vs"],
                     "sub": f"{where} · {date_txt}", "score": score,
                     "tip": f"{t['form_rl_' + res]} {score} · {r['vs']} · {date_txt}"})
    w, l_ = team.get("record") or (0, 0)
    return {"name": team["name"], "crest": _crest(team["name"], team.get("logo")), "rows": rows,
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
    return {"rows": rows, "lead": t["bk_book_lead"].format(b=book)}


# --- Vues d'un match -----------------------------------------------------------------------------------------

def match_view(m: dict, lang: str) -> dict:
    t = i18n.UI[lang]
    lg = BY_CODE[m["league"]]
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
        **m, "kickoff": kickoff, "sport": "basket", "espn": None,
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
        "n_markets": sum(len(g["markets"]) for g in groups),
    }


def past_view(rec: dict, lang: str) -> dict:
    """Fiche d'un match terminé : le score et les paris annoncés avant le match, gagnés ou perdus (tout est public)."""
    lg = BY_CODE[rec["league"]]
    ko = datetime.fromisoformat(rec["kickoff"].replace("Z", "+00:00"))
    m = {"home": {"name": rec["home"]}, "away": {"name": rec["away"]}}
    picks = [_pick_view(pk, m, lang) for pk in rec.get("picks") or []]
    lv = league_view(lg, lang, 0)
    return {"slug": rec["slug"], "id": rec["id"], "league": rec["league"], "kickoff": rec["kickoff"], "past": True,
            "home": m["home"], "away": m["away"], "league_name": lv["name"], "league_logo": lv["logo"],
            "league_on_dark": lv["on_dark"], "league_initials": lv["initials"],
            "home_crest": _crest(rec["home"], rec.get("hl")), "away_crest": _crest(rec["away"], rec.get("al")),
            "day_med": i18n.day_med(ko, lang), "score": rec.get("score"), "void": rec.get("void"),
            "top": picks[0] if picks else None, "rows": picks[1:],
            "exp_home": i18n.dec(rec["exp"][0], lang, 0), "exp_away": i18n.dec(rec["exp"][1], lang, 0),
            "exp_total": i18n.dec(sum(rec["exp"]), lang, 0),
            "exp_share": round(100 * rec["exp"][0] / max(sum(rec["exp"]), 1), 1)}


def history_view(bhist: dict | None, now: datetime, lang: str, pages: set[str]) -> dict | None:
    """Bilan de la page Historique : le pari le plus sûr de chaque match terminé (7 derniers jours, et depuis le début)."""
    t = i18n.UI[lang]
    done = [r for r in ((bhist or {}).get("matches") or {}).values() if r.get("score") and r.get("picks")]
    if not done:
        return {"rows": [], "stats": []}
    done.sort(key=lambda r: r["kickoff"], reverse=True)

    def stat(rs, label):
        res = [r["picks"][0].get("r") for r in rs if r["picks"][0].get("r")]
        won = sum(1 for x in res if x == "won")
        n = len(res)
        return {"label": label, "n": n, "won": won, "rate": i18n.pct(won / n, lang) if n else "—",
                "said": i18n.pct(sum(r["picks"][0]["p"] for r in rs if r["picks"][0].get("r")) / n, lang) if n else "—",
                "txt": t["bk_hist_rate"].format(won=won, n=n)}
    since = (now - timedelta(days=HIST_DAYS)).isoformat()
    recent = [r for r in done if r["kickoff"] >= since]
    rows = []
    for r in recent[:40]:
        lg = BY_CODE.get(r["league"])
        m = {"home": {"name": r["home"]}, "away": {"name": r["away"]}}
        ko = datetime.fromisoformat(r["kickoff"].replace("Z", "+00:00"))
        rows.append({"home": r["home"], "away": r["away"], "score": f"{r['score'][0]}–{r['score'][1]}",
                     "league": (lg.name_fr if lang == "fr" else lg.name_en) if lg else r["league"],
                     "day": i18n.day_med(ko, lang), "pick": _pick_view(r["picks"][0], m, lang),
                     "href": f"match/{r['slug']}.html" if r["slug"] in pages else None})
    return {"rows": rows, "stats": [stat(recent, t["bk_hist_days"].format(d=HIST_DAYS)), stat(done, t["bk_hist_all"])]}


def _tix_label(pk: dict, lang: str, home: str, away: str) -> str:
    """Pari d'un ticket de l'accueil, lisible sans la question : « La Laguna gagne », « Moins de 161,5 points »."""
    t = i18n.UI[lang]
    k, ans = pk["k"], selection_label(pk["k"], pk["s"], pk.get("l"), lang, home, away)
    if k == "bk_ml" and pk["s"] in ("1", "2"):
        return t["bk_wins"].format(team=ans)
    if k in ("bk_tt1", "bk_tt2"):
        return f"{home if k == 'bk_tt1' else away}{i18n.JS_COLON[lang]}{ans[:1].lower()}{ans[1:]}"
    return ans


def tickets(views: list[dict], lang: str, today: str) -> list[dict]:
    """Tickets de l'accueil du basket : le pari le plus sûr des 3 matchs du jour où il est le plus sûr."""
    from . import build as B  # noqa: PLC0415
    best = []
    for v in views:
        if day_key(v["kickoff"]) != today or not v.get("picks"):
            continue
        pk = max(v["picks"], key=lambda x: x["p"])
        best.append((pk["p"], pk, v))
    best.sort(key=lambda x: -x[0])
    out = []
    for p, pk, v in best[:3]:
        out.append({"tag": None, "league": v["league_name"], "slug": v["slug"], "kickoff": v["kickoff"],
                    "home": v["home"]["name"], "away": v["away"]["name"], "home_crest": v["home_crest"],
                    "away_crest": v["away_crest"], "label": _tix_label(pk, lang, v["home"]["name"], v["away"]["name"]),
                    "pct": i18n.pct(min(p, 0.99), lang), "dash": B._tix_dash(p), "fair": i18n.odds(1 / p, lang),
                    "res": None, "free": False})
    return out


# --- Écriture des pages --------------------------------------------------------------------------------------

def write_pages(env, lk: Locker, common: dict, lang: str, out, bdata: dict | None, bhist: dict | None,
                now: datetime) -> set[str]:
    """Écrit basket.html, les fiches des matchs à venir et celles des matchs terminés. Renvoie les adresses écrites."""
    t = i18n.UI[lang]
    views = [match_view(m, lang) for m in (bdata or {}).get("matches") or [] if m["league"] in BY_CODE]
    counts: dict[str, int] = {}
    for v in views:
        counts[v["league"]] = counts.get(v["league"], 0) + 1
    lviews = [league_view(lg, lang, counts.get(lg.code, 0)) for lg in LEAGUES]
    groups = [{**lv, "matches": [v for v in views if v["league"] == lv["code"]]} for lv in lviews if lv["count"]]
    chips = [lv for lv in lviews if lv["count"]]
    tb = {**t, "matches_title": t["bk_matches_title"], "matches_lead": t["bk_matches_lead"],
          "no_matches": t["bk_no_matches"], "mk12_note": t["bk_odds_note"], "mk12_label": t["bk_odds_label"]}
    lk.start(f"{lang}/basket")
    (out / "basket.html").write_text(env.get_template("matches.html").render(
        **{**common, "t": tb}, page="matches", sport="basket", store="b", root="", path="basket.html",
        groups=groups, chips=chips, sheet=[{"key": "basket", "title": t["sport_basket"], "leagues": lviews}],
        featured=[], lead=None, n_matches=len(views), yday=None, n_basket=len(views),
        tickets=tickets(views, lang, day_key(now))), encoding="utf-8")
    written = set()
    tpl = env.get_template("match_basket.html")
    for v in views:
        lk.start(f"{lang}/match/{v['slug']}")
        (out / "match" / f"{v['slug']}.html").write_text(tpl.render(
            **common, page="matches", m=v, root="../", path=f"match/{v['slug']}.html"), encoding="utf-8")
        written.add(v["slug"])
    limit = (now - timedelta(days=PAST_DAYS)).isoformat()
    for r in ((bhist or {}).get("matches") or {}).values():
        if r["slug"] in written or r["kickoff"] < limit or not rec_over(r, now):
            continue
        pv = past_view(r, lang)
        lk.start(f"{lang}/match/{pv['slug']}")
        (out / "match" / f"{pv['slug']}.html").write_text(tpl.render(
            **common, page="matches", m=pv, root="../", path=f"match/{pv['slug']}.html", noindex=True), encoding="utf-8")
        written.add(pv["slug"])
    return written
