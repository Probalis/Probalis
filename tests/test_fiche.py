"""Fiche d'un match (12/12/2026) : les paris en premier, les explications repliées, le chargement sans cadenas."""
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from probalis.site import i18n
from probalis.site.icons import icon
from probalis.site.lock import Locker

SITE = Path(__file__).resolve().parents[1] / "probalis" / "site"


def _read(rel: str) -> str:
    return (SITE / rel).read_text(encoding="utf-8")


def test_picks_come_first_then_chances_then_the_take():
    tpl = _read("templates/match.html")
    hero, body = tpl.split("</header>", 1)
    assert "pcts(" not in hero and "bar3(" not in hero
    at = [body.index(x) for x in ('locked vcard"', 'locked chances"', 'class="card tie-card"', 'locked mot-card"')]
    assert at == sorted(at)
    # La chance en direct (app.js, InPlay) cherche les trois chances à leur nouvelle place
    js = _read("static/app.js")
    assert "$$('.chances .pcts b', scope)" in js and ".hero .pcts" not in js and ".hero .bar3" not in js


def test_long_notes_are_folded():
    env = Environment(loader=FileSystemLoader(SITE / "templates"), autoescape=True)
    env.globals.update(icon=icon, lk=Locker())
    out = env.from_string('{% from "_card.html" import how %}{% call how("Comment ?") %}<p>Texte</p>{% endcall %}').render()
    assert out.startswith('<details class="how"><summary>') and "<span>Comment ?</span>" in out and "<p>Texte</p>" in out
    tpl = _read("templates/match.html")
    for key in ("vd_rules", "vd_note", "m.vd.picks_proof }}", "m.mot.proof }}", "src_market_help", "fair_help"):
        i = tpl.rindex(key)
        assert tpl.rfind("call how(", 0, i) > tpl.rfind("{% endcall %}", 0, i), key


def test_never_a_certainty_stays_visible():
    for lang, word in (("fr", "Jamais une certitude"), ("en", "Never a certainty")):
        assert word in i18n.UI[lang]["vd_lead"]
        assert all(i18n.UI[lang].get(k) for k in ("how_title", "fair_title", "chances_title", "vd_rules"))


def test_no_lock_while_loading_for_those_who_can_see():
    css = _read("static/style.css")
    assert "html.premium .lkd, .app.free-ok .lkd { --lk-ic: none;" in css
    assert "html.premium:not(.lk-off) .lkd::after" in css
    js = _read("static/app.js")
    assert "Lk.settle();" in js and "root.classList.toggle('lk-off', miss)" in js
    for lang in i18n.LANGS:
        assert i18n._JS[lang]["lk_miss"] and i18n._JS[lang]["off_retry"]
    # Analyse du jour et analyses offertes : reconnues avant l'affichage
    head = _read("templates/match.html").split("</script>", 1)[0]
    assert "p.free_match===s" in head and "p.extra_matches" in head


def test_premium_page_has_no_outdated_line():
    for lang in i18n.LANGS:
        assert not [r for r in i18n.UI[lang]["cmp_rows"] if "bientôt" in str(r[0]) or "coming soon" in str(r[0])]
