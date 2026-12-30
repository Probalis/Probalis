"""Icônes de fête (30/12/2026) : calendrier, icônes Android et ordinateur, script du site."""
import datetime as dt
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "brand"))
import fetes  # noqa: E402

from probalis.site import fete  # noqa: E402


def test_dates_des_fetes():
    cal = fetes.calendar()
    f = lambda s: fetes.fete_du(dt.date.fromisoformat(s), cal)
    assert f("2026-12-01") == "noel" and f("2026-12-25") == "noel" and f("2026-12-30") == "noel"
    assert f("2026-12-31") == "nouvel_an" and f("2027-01-01") == "nouvel_an" and f("2027-01-06") == "nouvel_an"
    assert f("2027-01-07") is None and f("2026-11-30") is None
    assert f("2027-10-31") == "halloween" and f("2027-10-24") is None
    assert f("2027-02-14") == "saint_valentin"
    assert fetes.easter(2027) == dt.date(2027, 3, 28) and fetes.easter(2028) == dt.date(2028, 4, 16)
    assert f("2027-03-26") == "paques" and f("2027-03-29") == "paques"
    assert f("2027-03-10") == "aid" and f("2027-05-17") == "aid"


def test_calendrier_partage_a_jour():
    """probalis/fetes.json (site), res/raw (Android) et desktop (ordinateur) : le même calendrier."""
    cal = fetes.calendar()
    assert json.loads((ROOT / "probalis" / "fetes.json").read_text(encoding="utf-8")) == cal
    assert json.loads((ROOT / "android/app/src/main/res/raw/fetes.json").read_text(encoding="utf-8")) == cal
    assert json.loads((ROOT / "desktop" / "fetes.json").read_text(encoding="utf-8")) == cal
    svg = json.loads((ROOT / "probalis/site/fetes_svg.json").read_text(encoding="utf-8"))
    assert svg["dessins"] == fetes.ACCESSORIES


def test_icones_android_et_ordinateur():
    man = (ROOT / "android/app/src/main/AndroidManifest.xml").read_text(encoding="utf-8")
    java = (ROOT / "android/app/src/main/java/online/probalis/app/Fete.java").read_text(encoding="utf-8")
    keys = re.search(r"KEYS = \{([^}]*)\}", java).group(1)
    assert [k.strip(' "') for k in keys.split(",")] == fetes.ORDER
    for k in fetes.ORDER:
        assert f'android:name=".Fete_{k}"' in man and f"@mipmap/ic_fete_{k}" in man
        for flavor in ("main", "office"):
            for d in ("mdpi", "hdpi", "xhdpi", "xxhdpi", "xxxhdpi"):
                assert (ROOT / f"android/app/src/{flavor}/res/mipmap-{d}/ic_fete_{k}.png").exists()
        for appli in ("probalis", "office"):
            assert (ROOT / f"desktop/fetes/{appli}-{k}.ico").exists()
            assert (ROOT / f"brand/png/fete/{appli}-{k}.svg").exists()
    # Les entrées de fête sont éteintes au départ : une seule icône après l'installation
    assert man.count('android:enabled="false"') == len(fetes.ORDER)
    pkg = json.loads((ROOT / "desktop/package.json").read_text(encoding="utf-8"))
    assert "fetes/**" in pkg["build"]["files"] and "fetes.json" in pkg["build"]["files"]


def test_script_du_site():
    js = str(fete.fete_script("office"))
    assert "/icons/fete/office-" in js and "dessins.json" in js
    cal = fete._calendar(dt.date(2026, 12, 29))
    assert ["2026-12-01", "2026-12-30", "noel"] in cal and all(p[1] >= "2026-12-22" for p in cal)
    for t in ("base.html", "site.html", "download.html", "launch.html", "404.html"):
        assert "fete_script(" in (ROOT / "probalis/site/templates" / t).read_text(encoding="utf-8")
    assert "fete_script=fete_script" in (ROOT / "probalis/site/build.py").read_text(encoding="utf-8")


def test_pages_de_l_appli_hors_de_google():
    """30/12/2026 : les pages de l'appli renvoient vers Télécharger dans un navigateur : « noindex » dans le bloc gate
    (donc pas sur les pages légales, Office ni l'invitation, qui n'ont pas ce bloc), et hors du plan du site."""
    base = (ROOT / "probalis/site/templates/base.html").read_text(encoding="utf-8")
    gate = base[base.index("{% block gate %}"):base.index("{% endblock %}", base.index("{% block gate %}"))]
    assert '<meta name="robots" content="noindex">' in gate and "/telecharger/" in gate
    assert "{% block gate %}{% endblock %}" in (ROOT / "probalis/site/templates/invite.html").read_text(encoding="utf-8")
