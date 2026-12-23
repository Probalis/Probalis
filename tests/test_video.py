"""Vidéo du jour (23/12/2026) : contenu, minutage et sons, sans lancer Chrome ni ffmpeg."""
from probalis.video import make, sound


def _pick(label, res, score, pct="74 %"):
    return {"label": label, "home": "Golden State Warriors", "away": "Dallas Mavericks", "home_crest": None,
            "away_crest": None, "score": score, "pct": pct, "res": res}


DATA = {
    "today": "2026-12-23",
    "proof": {"day": "2026-12-20", "won": 1, "n": 2,
              "picks": [_pick("Plus de 1,5 buts", "won", [2, 1]), _pick("Victoire Gent", "lost", [0, 1])]},
    "proof_bk": {"day": "2026-12-22", "won": 2, "n": 3,
                 "picks": [_pick("Golden State Warriors gagne", "won", [109, 102]),
                           _pick("Plus de 141,5 points", "lost", [71, 40]),
                           _pick("Moins de 177,5 points", "won", [80, 71])]},
    "forme": None,
    "tickets": [],
}


def test_bilan_basket_apres_celui_du_foot():
    c = make.content(DATA)
    assert c["proof"]["chip"].startswith("Foot · ")         # les deux sports : le sport écrit dans la pastille
    assert c["proof_bk"]["chip"].startswith("Basket · ")
    assert c["proof_bk"]["picks"][0]["score"] == "109-102"
    tl, ev = make.timeline(c)
    assert tl["proof"]["s"] < tl["proof_bk"]["s"] < tl["outro"]["s"]
    assert tl["proof"]["e"] > tl["proof_bk"]["s"]           # fondu enchaîné d'une scène à l'autre
    assert sum(1 for e in ev if e[0] == "win") == 3 and sum(1 for e in ev if e[0] == "loss") == 2
    assert len(make.stills(tl)) == 4                          # accroche, foot, basket, fin
    html = make.page_html(c, tl)
    assert 'id="proof"' in html and 'id="proof-bk"' in html and "109-102" in html
    cap = make.caption(c, DATA)
    assert "En basket, nos choix prudents de mardi 22 décembre → 2 sur 3." in cap


def test_foot_seul_sans_sport_dans_la_pastille():
    c = make.content({**DATA, "proof_bk": None})
    assert c["proof_bk"] is None and not c["proof"]["chip"].startswith("Foot")
    tl, _ = make.timeline(c)
    assert "proof_bk" not in tl and 'id="proof-bk"' not in make.page_html(c, tl)


def test_basket_seul():
    c = make.content({**DATA, "proof": None})
    tl, _ = make.timeline(c)
    assert "proof" not in tl and tl["proof_bk"]["s"] < tl["outro"]["s"]


def test_son_des_choix_gagnes():
    # Plantait le 23/12/2026 : deux cloches de longueurs différentes additionnées
    for k in range(8):
        assert sound.win(k).ndim == 1
