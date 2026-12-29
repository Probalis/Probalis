"""Vidéo du jour (refaite le 25/12/2026) : période des choix en clair, texte dit, raisons, minutage, sous-titres et son,
sans lancer la voix, Chrome ni ffmpeg."""
import json
import re
from pathlib import Path

import numpy as np

from probalis.video import make, sound, voice, window

ROOT = Path(__file__).parents[1]
CREST = {"initials": "AB", "color": "#123456", "img": None, "img_lg": None, "dark": False}


def _pick(label, res, score, pct="74 %"):
    return {"label": label, "home": "Golden State Warriors", "away": "Dallas Mavericks", "home_crest": CREST,
            "away_crest": CREST, "score": score, "pct": pct, "res": res}


FOOT_FACTS = {"xg": [1.69, 1.04], "conf": "high",
              "factors": [{"k": "def", "side": "a", "d": 1.4, "rank": 2, "n": 14, "v": 0.59},
                          {"k": "market", "side": "h", "d": 0.3},
                          {"k": "def", "side": "h", "d": 1.0, "rank": 1, "n": 14, "v": 0.54},
                          {"k": "att", "side": "h", "d": 0.56, "rank": 3, "n": 14, "v": 1.63},
                          {"k": "home", "side": "h", "d": 0.4}],
              "form": {"h": ["W", "W", "D", "W", "L"], "a": ["D", "W", "L", "L", "W"]},
              "why": ["Olympiacos a la meilleure défense (0,5 buts encaissés par match face à une équipe moyenne)"]}
BK_FACTS = {"expect": {"home_pts": 79.7, "away_pts": 69.0, "margin": 10.7, "total": 148.8},
            "record": {"h": [6, 4], "a": [5, 5]}, "form": {"h": ["W", "W", "L", "L", "W"], "a": ["L", "W", "W", "W", "L"]}}


def _ticket(sport, home, away, ko, picks, facts, league="Super League"):
    probs = {"p1": 0.52, "px": 0.27, "p2": 0.21} if sport == "foot" else {"p1": 0.83, "p2": 0.17}
    return {"sport": sport, "tiers": [p["tier"] for p in picks], "league": league, "kickoff": ko, "home": home,
            "away": away, "home_crest": CREST, "away_crest": CREST, "picks": picks, "facts": facts, "probs": probs}


DATA = {
    "today": "2026-12-26", "unlocked": True,
    "proof": {"day": "2026-12-24", "won": 1, "n": 2,
              "picks": [_pick("Plus de 1,5 buts", "won", [2, 1]), _pick("Victoire Gent", "lost", [0, 1])]},
    "proof_bk": {"day": "2026-12-22", "won": 2, "n": 3,
                 "picks": [_pick("Golden State Warriors gagne", "won", [109, 102]),
                           _pick("Plus de 141,5 points", "lost", [71, 40]),
                           _pick("Moins de 177,5 points", "won", [80, 71])]},
    "forme": {"won": 16, "n": 21, "rate": 0.76, "verdict": "comme annoncé", "ann": 0.79,
              "days": [{"d": "2026-12-20", "won": 3, "n": 5, "lost": [False, False, True, False, True]},
                       {"d": "2026-12-21", "won": 2, "n": 2, "lost": [False, False]}]},
    "tickets": [
        _ticket("foot", "Olympiacos", "AEK Athens", "2026-12-26T18:00:00+00:00",
                [{"tier": "safe", "label": "Plus de 1,5 buts", "market": "Buts", "p": 0.78, "pct": "78 %",
                  "key": "ou", "sel": "over", "line": 1.5},
                 {"tier": "balanced", "label": "Victoire Olympiacos", "market": "1X2", "p": 0.61, "pct": "61 %",
                  "key": "1x2", "sel": "1", "line": None}], FOOT_FACTS),
        _ticket("basket", "Crvena Zvezda Meridianbet Belgrade", "Baskonia", "2026-12-26T19:30:00+00:00",
                [{"tier": "safe", "label": "Crvena Zvezda Belgrade gagne", "market": "Vainqueur", "p": 0.83,
                  "pct": "83 %", "key": "bk_ml", "sel": "1", "line": None}], BK_FACTS, league="EuroLeague"),
    ],
}
FAKE_DUR = 2.0


def _said(scenes):
    """Ce que la voix rendrait, sans la lancer : 2 s par phrase, mots répartis également."""
    out = []
    for sc in scenes:
        ss = []
        for ln in sc["lines"]:
            ws = [w for w in ln["text"].split(" ") if w]
            d = FAKE_DUR / len(ws)
            ss.append({"dur": FAKE_DUR, "words": [(w, i * d, (i + 1) * d) for i, w in enumerate(ws)]})
        out.append(ss)
    return out


def _build(data):
    c = make.content(data)
    scenes = make.script(c)
    said = _said(scenes)
    tl, ev = make.timeline(scenes, [[x["dur"] for x in ss] for ss in said])
    make._decorate(scenes, tl, c)
    ev += make._ev_from_beats(scenes, tl, c)
    caps = make.captions(scenes, tl, said)
    return c, scenes, tl, ev, caps, make.page_html(c, scenes, tl, caps)


def test_periode_des_choix_en_clair():
    assert window.UNLOCK == (window.date(2026, 12, 26), window.date(2027, 1, 8))
    assert not window.unlocked("2026-12-25")     # 25/12 : présentation de l'appli, pas de pronostics
    assert window.unlocked("2026-12-26") and window.unlocked("2027-01-01") and window.unlocked("2027-01-08")
    assert not window.unlocked("2027-01-09")     # le lendemain, retour à « preuve + mystère » sans rien toucher
    assert window.kind("2026-12-25") == "presentation"
    assert window.kind("2026-12-26") == window.kind("2027-01-08") == "pronostics"
    assert window.kind("2026-12-24") == window.kind("2027-01-09") == "mystere"


def test_video_du_jour_en_stats():
    """Depuis le 25/12/2026 (TikTok a retiré la vidéo qui parlait de paris) : chaque jour, seulement les matchs et
    leurs stats ; ni choix, ni bilan de nos paris, ni « hier on avait annoncé », ni « 18+ »."""
    for day in ("2026-12-26", "2027-01-09"):     # même vidéo pendant et après l'ancienne période des choix
        c, scenes, tl, ev, caps, html = _build({**DATA, "today": day})
        assert [s["kind"] for s in scenes] == ["hook", "match", "match", "outro"]
    c, scenes, tl, ev, caps, html = _build(DATA)
    text = [ln["text"] for sc in scenes for ln in sc["lines"]]
    assert text[0] == "Les affiches d'aujourd'hui, samedi 26 décembre, en stats."
    assert text[1] == "Deux matchs, foot et basket, analysés un par un."
    assert "Premier match : Olympiacos contre AEK Athens, à 19 heures." in text      # heure du Cameroun (UTC+1)
    assert "Qui peut gagner ? Olympiacos : 52\u00a0%, match nul : 27\u00a0%, AEK Athens : 21\u00a0%." in text
    assert "À savoir : on attend 2,7 buts dans ce match." in text
    assert "Deuxième match : Crvena Zvezda Belgrade contre Baskonia, à 20 heures 30." in text   # sans le sponsor
    assert "Qui peut gagner ? Crvena Zvezda Belgrade : 83\u00a0%, Baskonia : 17\u00a0%." in text
    assert "À savoir : on attend 80 points pour Crvena Zvezda Belgrade, contre 69." in text
    assert text[-1] == "Toutes les stats, match par match : lien dans la bio."
    assert "Meridianbet" not in html and "Plus de 1,5 buts" not in html and "Victoire Olympiacos" not in html
    cap = make.caption(c)
    assert "Olympiacos – AEK Athens (19:00) : Olympiacos 52 % · nul 27 % · AEK Athens 21 %" in cap
    assert "CC-BY 4.0" in cap and "18+" not in cap and "Bilan" not in cap
    # les jours de la vidéo d'avant ne reviennent pas : un « hier » dans les données est ignoré
    c2, scenes2, *_ = _build({**DATA, "today": "2026-12-27", "yday": {"day": "2026-12-26", "picks": []}})
    assert scenes2[0]["kind"] == "hook"


def test_mots_interdits_par_tiktok():
    """Règle TikTok sur les jeux d'argent : aucun mot de pari, ni à l'écran, ni dans la voix, ni dans la légende."""
    bad = re.compile(r"pari|\bmises?\b|\bcotes?\b|bookmaker|1xbet|betpawa|code promo|garanti|meridianbet|ticket|"
                     r"coupon|choix|prudent|équilibré|audacieux|18\+|certitude", re.I)
    for data in (DATA, {**DATA, "today": "2027-01-09"}):
        c, scenes, tl, ev, caps, html = _build(data)
        said = " ".join(ln["text"] for sc in scenes for ln in sc["lines"])
        assert not bad.search(said), bad.search(said)
        assert not bad.search(make.caption(c)), bad.search(make.caption(c))
        visible = re.sub(r"<[^>]+>", " ", html.split("<script>")[0].split("</style>")[1])
        assert not bad.search(visible), bad.search(visible)
    n = {"title": "Elite One du Cameroun", "league": None, "matches": [], "today": "2026-12-25", "text": []}
    assert not bad.search(" ".join(ln["text"] for sc in make.news_script(n) for ln in sc["lines"]))
    assert not bad.search(make.news_caption(n))


def test_raisons_stats():
    r = make.reasons_stats("foot", FOOT_FACTS, "Olympiacos", "AEK Athens", "h")
    assert r == ["On attend 2,7 buts dans ce match", "Olympiacos a la meilleure défense, sur 14 équipes"]
    assert make.reasons_stats("basket", BK_FACTS, "Crvena Zvezda", "Baskonia", "h") == \
        ["On attend 80 points pour Crvena Zvezda, contre 69", "Crvena Zvezda a gagné 3 de ses 5 derniers matchs"]
    assert make.reasons_stats("foot", None, "A", "B", "h") == []


def test_raisons_foot_vraies_et_liees_au_choix():
    goals = make.reasons_foot({"key": "ou", "sel": "over", "line": 1.5}, FOOT_FACTS, "Olympiacos", "AEK Athens")
    assert goals == ["On attend 2,7 buts dans ce match", "Olympiacos a la 3e meilleure attaque, sur 14 équipes"]
    win = make.reasons_foot({"key": "1x2", "sel": "1"}, FOOT_FACTS, "Olympiacos", "AEK Athens")
    assert win == ["Olympiacos a la meilleure défense, sur 14 équipes", "Olympiacos a gagné 3 de ses 5 derniers matchs"]
    # jamais la phrase « Les cotes des bookmakers… » (facteur « market »)
    only_market = {**FOOT_FACTS, "factors": [{"k": "market", "side": "h", "d": 0.3}], "why": []}
    assert make.reasons_foot({"key": "co", "sel": "over", "line": 8.5}, only_market, "A", "B") == []
    under = make.reasons_foot({"key": "ou", "sel": "under", "line": 2.5}, FOOT_FACTS, "Olympiacos", "AEK Athens")
    assert under[0] == "On attend 2,7 buts dans ce match" and "meilleure défense" in under[1]


def test_raisons_basket():
    r = make.reasons_basket({"key": "bk_ml", "sel": "1"}, BK_FACTS, "Crvena Zvezda", "Baskonia")
    assert r == ["On attend 80 points pour Crvena Zvezda, contre 69",
                 "Crvena Zvezda a gagné 3 de ses 5 derniers matchs"]
    assert make.reasons_basket({"key": "bk_ou", "sel": "under", "line": 158.5}, BK_FACTS, "A", "B") == \
        ["On attend 149 points sur le match"]
    assert make.reasons_basket({"key": "bk_ml", "sel": "2"}, BK_FACTS, "A", "B") == ["B a gagné 3 de ses 5 derniers matchs"]


def test_scenes_durent_le_temps_des_phrases():
    c, scenes, tl, ev, caps, html = _build(DATA)
    sc = tl["scenes"]
    for a, b in zip(sc, sc[1:]):
        assert a["s"] < b["s"] < a["e"]                       # fondu enchaîné, aucune scène vide
        assert b["s"] >= a["lines"][-1][1]                    # la suivante n'arrive pas avant la fin de la phrase
    for T, s in zip(sc, scenes):
        assert len(T["lines"]) == len(s["lines"])
        for t0, t1 in T["lines"]:
            assert abs((t1 - t0) - FAKE_DUR) < 1e-6
    assert tl["end"] > sc[-1]["lines"][-1][1] + 1
    assert make.stills(tl) and all(T["s"] < x < T["e"] for x, T in zip(make.stills(tl), sc))


def test_sous_titres_suivent_la_voix():
    c, scenes, tl, ev, caps, html = _build(DATA)
    words = [w["t"] for k in caps for w in k["w"]]
    said = [w.strip("«»") for sc in scenes for ln in sc["lines"] for w in ln["text"].split(" ") if w]
    assert words == said                                      # chaque mot dit est écrit, dans l'ordre
    for k in caps:
        assert 1 <= len(k["w"]) <= 3 and k["a"] < k["b"]
    for a, b in zip(caps, caps[1:]):
        assert a["b"] <= b["a"] + 1e-6                        # un seul sous-titre à la fois


def test_texte_lu_par_la_voix():
    assert voice.speakable("Coup d'envoi 19:00, score 3-2") == "Coup d'envoi 19 heures, score 3 à 2"
    assert voice.speakable("à 20:30") == "à 20 heures 30"
    assert voice.speakable("Olympiacos – AEK") == "Olympiacos contre AEK"
    assert voice.speakable("18+. Des chances") == "18 ans et plus. Des chances"
    assert voice.speakable("Miami Heat +10,5") == "Miami Heat plus 10,5"
    assert voice.speakable("Lakers \u22129,5 et Celtics -3,5") == "Lakers moins 9,5 et Celtics moins 3,5"
    assert voice.speakable("score 3-2, 18+") == "score 3 à 2, 18 ans et plus"


def test_musique_baisse_sous_la_voix():
    g = sound.duck([(1.0, 2.0), (2.3, 3.0)], int(4 * sound.SR))
    at = lambda t: g[int(t * sound.SR)]  # noqa: E731
    assert at(0.5) == 1.0 and at(1.5) < 0.4
    assert at(2.15) < 0.4                                    # pas de remontée entre deux phrases proches
    assert at(3.9) == 1.0


def test_son_des_choix_gagnes():
    for k in range(8):
        assert sound.win(k).ndim == 1


def test_son_avec_voix(tmp_path):
    n = int(2.0 * sound.SR)
    v = np.sin(np.linspace(0, 2000, n)) * 0.3
    out = sound.render([("impact", 0.0), ("pop", 0.5)], 2.0, tmp_path / "s.wav", (0.4, 1.5), voice=(v, [(0.5, 1.5)]))
    assert out.stat().st_size > 2.0 * sound.SR * 4


def test_video_nouveaute():
    n = {"title": "Elite One du Cameroun", "league": None, "matches": [], "today": "2026-12-25",
         "text": ["Tous les matchs analysés.", "Les chances de chaque choix."]}
    scenes = make.news_script(n)
    text = [ln["text"] for sc in scenes for ln in sc["lines"]]
    assert text[:2] == ["Du nouveau chez Probalis !", "Elite One du Cameroun arrive dans l'appli."]
    assert text[-1] == "Les stats de chaque match sont dans l'appli : lien dans la bio."
    said = _said(scenes)
    tl, _ = make.timeline(scenes, [[x["dur"] for x in ss] for ss in said])
    make._decorate(scenes, tl, None)
    html = make.news_html(n, scenes, tl, make.captions(scenes, tl, said))
    assert "Elite One du Cameroun" in html and "Des chances, pas des certitudes." not in html
    assert "CC-BY 4.0" in make.news_caption(n)


def test_lancee_chaque_matin_par_le_calcul():
    wf = (ROOT / ".github/workflows/build.yml").read_text(encoding="utf-8")
    assert 'pip install -e ".[dev,video]"' in wf
    i_build, i_video = wf.index("python -m probalis build"), wf.index("python -m probalis video")
    # après le calcul, avant la sauvegarde du cache (la vidéo du jour et la voix y sont gardées) et la mise en ligne
    assert i_build < i_video < wf.index("actions/cache/save") < wf.index("pages deploy public")
    step = wf[wf.rindex("- name:", 0, i_video):i_video]
    assert "continue-on-error: true" in step                  # une vidéo ratée n'empêche jamais la mise en ligne
    py = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert re.search(r'video = \[[^\]]*"piper-tts', py)
    assert str(voice.DIR).replace("\\", "/").endswith("data/cache/voix")   # gardé par le cache de data/cache


def test_trop_lourde_pour_le_site_pas_recopiee(tmp_path, monkeypatch):
    src = tmp_path / "cache" / "video" / "2026-12-23"
    src.mkdir(parents=True)
    (src / "jour.json").write_text("{}", encoding="utf-8")
    (src / "probalis-2026-12-23-1.jpg").write_bytes(b"x")
    (src / "texte.txt").write_text("phrases", encoding="utf-8")
    with open(src / "probalis-2026-12-23.mp4", "wb") as f:   # 26 Mio : Cloudflare Pages refuse au-delà de 25
        f.truncate(26 * 2**20)
    pub = tmp_path / "public"
    pub.mkdir()
    monkeypatch.setattr(make, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(make, "PUBLIC", pub)
    assert make.publish("2026-12-23")
    names = {p.name for p in (pub / "video").iterdir()}
    assert names == {"jour.json", "probalis-2026-12-23-1.jpg"}


def test_rubrique_video_dans_office():
    site = ROOT / "probalis" / "site"
    tpl = (site / "templates" / "office.html").read_text(encoding="utf-8")
    js = (site / "static" / "admin.js").read_text(encoding="utf-8")
    assert "('video', 'play', 'Vidéo du jour'" in tpl and 'id="pane-video"' in tpl and 'id="v-box"' in tpl
    assert "video: { reload: function () { return loadVideo(); } }" in js and "/video/jour.json" in js


# --- Présentation de l'appli (vidéo du jour du 25/12/2026) ----------------------------------------------------------

def _pres(tmp_path=None):
    from probalis.video import presentation as pr
    f = {"n_foot": 182, "basket": ["NBA", "EuroLeague", "EuroCup", "NCAA"]}
    marks = {k: {"x": 300, "y": 400 + 50 * i, "w": 40, "h": 40} for i, k in enumerate(
        ("form", "next", "leagues", "picks", "mot", "why", "tiers", "coupons", "weak", "played", "basket", "bell"))}
    marks.update({"theme": {"x": 354, "y": 14, "w": 38, "h": 38}, "lang": {"x": 312, "y": 14, "w": 38, "h": 38}})
    meta = {n: {"h": 2400, "theme": "dark" if n == "home_dark" else "light", "marks": marks, "nav": None,
                "src": f"/__shots/{n}.png", "nav_src": None} for n in pr.SHOTS}
    scenes = pr.script(f)
    said = _said(scenes)
    tl, ev = make.timeline(scenes, [[x["dur"] for x in ss] for ss in said])
    pr._decorate(scenes, tl, meta)
    ev += pr._events(scenes, tl)
    caps = make.captions(scenes, tl, said)
    return pr, f, scenes, tl, ev, pr.page(scenes, tl, caps, meta, f)


def test_presentation_de_l_appli():   # version « stats » d'une minute (TikTok a retiré la première)
    pr, f, scenes, tl, ev, html = _pres()
    text = [ln["text"] for sc in scenes for ln in sc["lines"]]
    assert text[0] == "Voici Probalis." and text[-1] == "Le lien est dans la bio."
    assert "182 compétitions de foot." in text
    assert any("mode sombre" in t for t in text) and any("anglais" in t for t in text)
    apps = [s for s in scenes if s["kind"] == "app"]
    assert [s["n"] for s in apps] == list(range(1, len(apps) + 1)) and all(s["of"] == len(apps) for s in apps)
    assert all(n in pr.SHOTS for s in apps for n in s["screens"])
    assert tl["end"] <= 60                                      # une minute au plus
    theme = next(T for s, T in zip(scenes, tl["scenes"]) if s.get("chip", "").startswith("Sombre"))
    assert len(theme["taps"]) == 2 and [x["i"] for x in theme["shows"]] == [1, 2]
    assert not any(x["slide"] for x in theme["shows"])        # même page : le nouveau thème s'étend en cercle
    # règle TikTok sur les jeux d'argent : rien sur les paris, les cotes, les tickets, les prix, ni « 18+ »
    bad = re.compile(r"pari|\bcotes?\b|bookmaker|1xbet|betpawa|code promo|garanti|ticket|coupon|\bmise|"
                     r"premium|pass\b|paie|choix|18\+|certitude", re.I)
    assert not bad.search(" ".join(text)) and not bad.search(pr.caption(f))
    visible = re.sub(r"<[^>]+>", " ", html.split("<script>")[0].split("</style>")[1])
    assert not bad.search(visible)
    assert "/__shots/home_dark.png" in html and 'data-a="reveal"' in html
    assert "CC-BY 4.0" in pr.caption(f) and "#pronostic" not in pr.caption(f)
    assert not any(n in pr.SHOTS for n in ("bets", "ticket", "ticket_gen", "history"))
    # les captures perdent tout ce qui parle de paris (blocs entiers et petits textes)
    assert "vd-title" in pr.HIDE_BET and "mot-card" in pr.HIDE_BET and "cotes?" in pr.HIDE_BET
    assert 'id="garland"' not in html and 'data-a="flake"' not in html   # hors fête : pas de décor


def test_presentation_de_noel():
    """25/12/2026 (choix du porteur du projet) : la présentation devient le cadeau du Père Noël, avec neige,
    guirlande et bonnet sur le logo."""
    from probalis.video import presentation as pr, window
    f = {"n_foot": 182, "basket": ["NBA"], "fete": window.fete("2026-12-25")}
    scenes = pr.script(f)
    text = [ln["text"] for sc in scenes for ln in sc["lines"]]
    assert text[0] == "Joyeux Noël !" and "cadeau du Père Noël : Probalis" in text[1]
    assert "#JoyeuxNoël" in pr.caption(f) and "Joyeux Noël" in pr.caption(f)
    said = _said(scenes)
    tl, _ = make.timeline(scenes, [[x["dur"] for x in ss] for ss in said])
    meta = {n: {"h": 2400, "theme": "light", "marks": {}, "nav": None, "src": "", "nav_src": None} for n in pr.SHOTS}
    pr._decorate(scenes, tl, meta)
    assert tl["scenes"][0]["open"] > tl["scenes"][0]["lines"][1][0]   # le cadeau s'ouvre pendant la phrase
    html = pr.page(scenes, tl, make.captions(scenes, tl, said), meta, f)
    assert 'id="garland"' in html and 'data-a="flake"' in html and 'class="hat"' in html and 'data-a="lid"' in html


def test_fetes_de_l_annee():
    """Grandes dates fêtées dans le monde : vœux en ouverture de la vidéo du jour, avec un décor."""
    from probalis.video import window
    assert window.fete("2027-01-01")["titre"] == "Bonne année 2027 !"
    assert window.fete("2027-01-01")["deco"] == "nouvel_an"
    assert window.fete("2026-12-25")["deco"] == "noel" and window.fete("2026-12-31")
    for d in ("2027-02-14", "2027-03-08", "2027-05-01", "2027-03-28"):
        assert window.fete(d), d
    assert window.fete("2026-12-26") is None and window.fete("2027-01-02") is None
    d = json.loads(json.dumps(DATA))
    d["today"] = "2027-01-01"
    c, scenes, tl, ev, caps, html = _build(d)
    assert scenes[0]["kind"] == "fete" and scenes[0]["lines"][0]["text"] == "Bonne année 2027 à toutes et à tous !"
    assert make.caption(c).startswith("Bonne année 2027")
    assert 'data-a="conf"' in html and "Bonne année 2027 !" in html and 'id="garland"' not in html
    d["today"] = "2027-01-02"
    assert make.script(make.content(d))[0]["kind"] != "fete"


def test_presentation_recopiee_le_25_decembre(tmp_path, monkeypatch):
    from probalis.video import presentation as pr
    keep = tmp_path / "keep"
    keep.mkdir()
    (keep / "probalis-presentation.mp4").write_bytes(b"0" * 1000)
    (keep / "probalis-presentation-1.jpg").write_bytes(b"x")
    (keep / "probalis-presentation.txt").write_text("Légende", encoding="utf-8")
    (keep / "texte.txt").write_text("phrases", encoding="utf-8")
    monkeypatch.setattr(pr, "KEEP", keep)
    monkeypatch.setattr(make, "CACHE", tmp_path / "cache")
    meta = pr.install("2026-12-25")
    day = tmp_path / "cache" / "video" / "2026-12-25"
    assert meta["kind"] == "presentation" and meta["caption"] == "Légende"
    assert {p.name for p in day.iterdir()} == {"jour.json", "probalis-presentation.mp4", "probalis-presentation-1.jpg",
                                              "probalis-presentation.txt"}
    monkeypatch.setattr(pr, "KEEP", tmp_path / "rien")      # pas de vidéo gardée : rien, sans erreur
    assert pr.install("2026-12-25") is None


def test_voix_elevenlabs_sinon_piper(tmp_path, monkeypatch):
    """Avec la clé ELEVENLABS_API_KEY : voix ElevenLabs pour toutes les phrases ; si une phrase échoue, Piper pour
    toute la vidéo (jamais deux voix) ; le crédit de la légende suit la voix utilisée."""
    calls = []

    class FakeVoice:
        def say(self, text):
            calls.append(("piper", text))
            return {"audio": np.zeros(10, np.float32), "sr": 22050, "dur": 1.0, "words": []}

        def recorded(self, text, path):
            calls.append(("eleven", text))
            return {"audio": np.zeros(10, np.float32), "sr": 44100, "dur": 1.0, "words": []}

    monkeypatch.setattr(voice, "Voice", FakeVoice)
    scenes = [{"kind": "hook", "lines": [{"text": "Un."}, {"text": "Deux."}]}]
    monkeypatch.delenv("ELEVENLABS_API_KEY", raising=False)
    make._speak(scenes)
    assert [k for k, _ in calls] == ["piper", "piper"] and make.VOICE_USED == "piper"
    assert "Piper" in make.news_caption({"title": "X", "text": [], "matches": []})
    monkeypatch.setenv("ELEVENLABS_API_KEY", "cle-de-test")
    monkeypatch.setattr(voice, "eleven_mp3", lambda text, key=None: tmp_path / "x.mp3")
    calls.clear()
    make._speak(scenes)
    assert [k for k, _ in calls] == ["eleven", "eleven"] and make.VOICE_USED == "elevenlabs"
    assert "ElevenLabs" in make.news_caption({"title": "X", "text": [], "matches": []})

    def fail(text, key=None):
        if text == "Deux.":
            raise RuntimeError("plus de caractères")
        return tmp_path / "x.mp3"
    monkeypatch.setattr(voice, "eleven_mp3", fail)
    calls.clear()
    make._speak(scenes)
    assert [k for k, _ in calls] == ["piper", "piper"] and make.VOICE_USED == "piper"
    wf = (ROOT / ".github/workflows/build.yml").read_text(encoding="utf-8")
    assert "ELEVENLABS_API_KEY: ${{ secrets.ELEVENLABS_API_KEY }}" in wf
