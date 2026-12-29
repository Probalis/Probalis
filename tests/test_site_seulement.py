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
