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
