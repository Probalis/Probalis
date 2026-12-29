"""29/12/2026 : le site explique et fait télécharger ; l'appli ne s'ouvre plus dans un navigateur."""
from pathlib import Path

T = Path(__file__).resolve().parents[1] / "probalis" / "site" / "templates"


def test_pages_de_l_appli_fermees_au_navigateur():
    base = (T / "base.html").read_text(encoding="utf-8")
    assert "{% block gate %}" in base and "ProbalisAndroid" in base and "ProbalisPC" in base
    assert '"/telecharger/"' in base and '"/download/"' in base
    assert "{% block gate %}{% endblock %}" in (T / "invite.html").read_text(encoding="utf-8")


def test_plus_de_bouton_ouvrir_l_appli():
    dl = (T / "download.html").read_text(encoding="utf-8")
    site = (T / "site.html").read_text(encoding="utf-8")
    assert "open_app" not in dl and "beforeinstallprompt" not in dl and "pc_url" in dl
    for page in ("paris.html", "compte.html", "premium.html", "historique.html", "ticket.html"):
        assert "{{ app }}" + page not in site


def test_iphone_par_safari_pour_les_notifications():
    """La carte iPhone guide vers Safari (seule façon d'avoir les notifications) ; l'appli propose le bouton."""
    import jinja2
    from probalis.site import site_text
    dl = (T / "download.html").read_text(encoding="utf-8")
    assert 'id="ios-safari"' in dl and "probalis.mobileconfig" in dl and 'location.replace("/app/")' in dl
    for lang in ("fr", "en"):
        d = site_text.DOWNLOAD[lang]
        assert len(d["ios_steps"]) == 4 and d["ios_safari"] and d["ios_req"] and "16.4" in d["ios_req"]
    js = (T.parent / "static" / "app.js").read_text(encoding="utf-8")
    assert "var IosAsk = function" in js and "IosAsk();" in js
    assert jinja2  # le gabarit reste lisible par Jinja2
    jinja2.Environment().parse(dl)
