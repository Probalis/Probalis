"""Référencement Google et nom de domaine probalis.online (27/12/2026)."""
from datetime import datetime, timezone
from pathlib import Path

from probalis.site import build, i18n

ROOT = Path(__file__).resolve().parents[1]
TPL = ROOT / "probalis" / "site" / "templates"


def test_adresse_par_defaut_probalis_online():
    assert build.DEFAULT_SITE_URL == "https://probalis.online"
    for n in ("base", "site", "launch", "404"):
        t = (TPL / f"{n}.html").read_text(encoding="utf-8")
        assert 'location.hostname==="probalis.pages.dev"' in t and "https://probalis.online" in t, n


def test_titres_google_par_page():
    for lang in ("fr", "en"):
        seo = i18n.UI[lang]["seo"]
        for k in ("matches", "matches_basket", "bets", "ticket", "historique"):
            assert 20 < len(seo[k]["title"]) < 70 and 50 < len(seo[k]["description"]) < 170, (lang, k)
    assert "seo.title" in (TPL / "base.html").read_text(encoding="utf-8")


def test_plan_du_site_et_robots(tmp_path, monkeypatch):
    monkeypatch.setattr(build, "PUBLIC", tmp_path)
    (tmp_path / "fr" / "match").mkdir(parents=True)
    (tmp_path / "office").mkdir()
    (tmp_path / "index.html").write_text("<head></head>", encoding="utf-8")
    (tmp_path / "fr" / "index.html").write_text("<head></head>", encoding="utf-8")
    (tmp_path / "fr" / "match" / "a-b.html").write_text("<head></head>", encoding="utf-8")
    (tmp_path / "fr" / "compte.html").write_text('<head><meta name="robots" content="noindex"></head>', encoding="utf-8")
    (tmp_path / "office" / "index.html").write_text("<head></head>", encoding="utf-8")
    build._write_seo("https://probalis.online", datetime(2026, 12, 27, tzinfo=timezone.utc))
    sm = (tmp_path / "sitemap.xml").read_text(encoding="utf-8")
    assert "<loc>https://probalis.online/</loc>" in sm and "<loc>https://probalis.online/fr/match/a-b</loc>" in sm
    assert "compte" not in sm and "office" not in sm
    rb = (tmp_path / "robots.txt").read_text(encoding="utf-8")
    assert (tmp_path / "googledda737b8c4b527af.html").read_text(encoding="utf-8").startswith("google-site-verification:")
    assert "Sitemap: https://probalis.online/sitemap.xml" in rb and "Disallow: /office/" in rb


def test_page_telecharger(tmp_path, monkeypatch):
    """Page Télécharger (27/12/2026) : pages FR/EN, profil iPhone, version publiée ; APK seulement s'il existe."""
    import plistlib
    from probalis.site import build
    monkeypatch.setattr(build, "PUBLIC", tmp_path)
    monkeypatch.setattr(build, "APK", tmp_path / "absent.apk")
    monkeypatch.setenv("ANDROID_CERT_SHA256", "AA:BB")
    from jinja2 import Environment, FileSystemLoader, select_autoescape
    from probalis.site.icons import icon, logo_mark
    env = Environment(loader=FileSystemLoader(build.HERE / "templates"), autoescape=select_autoescape(["html"]))
    env.globals.update(icon=icon, logo_mark=logo_mark)
    build._write_download(env, "https://probalis.online", "v1")
    fr = (tmp_path / "telecharger" / "index.html").read_text(encoding="utf-8")
    en = (tmp_path / "download" / "index.html").read_text(encoding="utf-8")
    assert "Télécharge Probalis" in fr and "Download Probalis" in en
    assert "probalis.apk" not in fr          # pas encore d'APK : on montre l'installation par Chrome
    prof = plistlib.loads((tmp_path / "telecharger" / "probalis.mobileconfig").read_bytes())
    assert prof["PayloadContent"][0]["URL"].startswith("https://probalis.online/app/")
    import json
    assert json.loads((tmp_path / "app-version.json").read_text(encoding="utf-8"))["code"] >= 1
    assert "AA:BB" in (tmp_path / ".well-known" / "assetlinks.json").read_text()
    # Avec un APK : bouton de téléchargement et taille
    apk = tmp_path / "p.apk"
    apk.write_bytes(b"0" * 2_000_000)
    monkeypatch.setattr(build, "APK", apk)
    build._write_download(env, "https://probalis.online", "v1")
    fr = (tmp_path / "telecharger" / "index.html").read_text(encoding="utf-8")
    assert "/telecharger/probalis.apk" in fr and "1,9" in fr


def test_accueil_guide(tmp_path, monkeypatch):
    """Accueil guidé (27/12/2026) : compétitions par rubrique, équipes des prochains matchs, textes des écrans."""
    import json
    from probalis.site import build, site_text
    monkeypatch.setattr(build, "PUBLIC", tmp_path)
    sheet = [{"key": "popular", "title": "Les plus suivis", "leagues": [
        {"code": "E0", "name": "Premier League", "country": "Angleterre", "logo": None, "on_dark": False, "initials": "PL"}]}]
    logo = {"initials": "AR", "color": "#123456", "img": "/logos/ars-64.webp", "dark": False}
    views = [{"league": "E0", "home": {"name": "Arsenal"}, "away": {"name": "Chelsea"}, "home_crest": logo},
             {"league": "E0", "home": {"name": "Chelsea"}, "away": {"name": "Everton"}}]
    build._write_onboard("fr", sheet, views, {"matches": []})
    d = json.loads((tmp_path / "data" / "onb-fr.json").read_text(encoding="utf-8"))
    teams = d["foot"][0]["leagues"][0]["teams"]
    assert [o["n"] for o in teams] == ["Arsenal", "Chelsea", "Everton"]
    # Chaque équipe a son logo (28/12/2026), sinon ses initiales
    assert teams[0]["i"] == "/logos/ars-64.webp" and teams[0]["c"] == "AR" and "i" not in teams[1]
    assert d["t"]["au_google"] and d["t"]["ps_h"]
    assert d["basket"] and d["t"]["skip"] == "Passer"
    for lang in ("fr", "en"):
        t = site_text.ONBOARD[lang]
        assert set(t) == set(site_text.ONBOARD["fr"]) and len(t["intro"]) == 3
