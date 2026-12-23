"""Alertes des équipes suivies (mise à niveau 5, 04/12/2026) : 1 h avant le match, coup d'envoi, buts, cartons rouges,
fin du match ; en Premium, le pari le plus sûr, « déjà validé » et le bilan des paris du match."""
import json
import re
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from probalis.site import build, i18n

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "probalis" / "site"
FN = ROOT / "supabase" / "functions" / "alerts"
NODE = pytest.mark.skipif(not shutil.which("node"), reason="node absent")


@NODE
def test_alert_logic_in_node():
    """Le calcul des alertes (core.mjs) : fenêtres, buts, contre son camp, rouge, fin, prolongation, messages FR/EN."""
    out = subprocess.run(["node", str(FN / "core.test.mjs")], capture_output=True, text=True, encoding="utf-8", cwd=ROOT)
    assert out.returncode == 0, out.stderr
    assert "tous les tests sont passés" in out.stdout


def _match(mid, slug, ko, home="Arsenal", away="Manchester City", league="E0"):
    return {"id": mid, "slug": slug, "kickoff": ko.isoformat(), "league": league, "markets": ["fake"],
            "home": {"name": home}, "away": {"name": away}}


def test_alerts_file_keeps_linked_matches_of_the_window(monkeypatch):
    now = datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc)
    vs = [{"fam": "ou1.5", "key": "ou", "line": 1.5, "sel": "over", "yes": True, "p": 0.72, "open": False},
          {"fam": "btts", "key": "btts", "line": None, "sel": "yes", "yes": False, "p": 0.64, "open": False}]
    monkeypatch.setattr(build.vd, "verdicts", lambda markets: vs)
    ms = [_match("1", "2026-11-29-arsenal-manchester-city", now + timedelta(hours=4, minutes=30)),
          _match("2", "pas-relie", now + timedelta(hours=2)),                               # pas relié à ESPN
          _match("3", "trop-loin", now + timedelta(hours=40)),                              # hors de la fenêtre
          _match("4", "deja-fini", now - timedelta(hours=6)),
          _match("5", "autre-sport", now + timedelta(hours=1), league="XX")]                # compétition inconnue
    refs = {"1": ["eng.1", "740000", "20261129"], "3": ["eng.1", "1", "20261201"], "4": ["eng.1", "2", "20261129"],
            "5": ["eng.1", "3", "20261129"]}
    out = build._alerts_data(ms, refs, now)
    assert [m["s"] for m in out["matches"]] == ["2026-11-29-arsenal-manchester-city"]
    m = out["matches"][0]
    assert m["e"] == "eng.1/740000" and m["h"] == "Arsenal" and m["a"] == "Manchester City"
    assert m["top"]["fr"].startswith("Plus de 1,5 buts ? OUI · 72") and m["top"]["en"].startswith("Over 1.5 goals? YES · 72")
    assert m["pk"][0][:4] == ["ou", 1.5, "over", 1] and m["pk"][1][:4] == ["btts", None, "yes", 0]
    assert m["pk"][1][4] == {"fr": "Les deux équipes marquent ? NON", "en": "Both teams to score? NO"}
    # Les noms d'équipe sont ceux du bouton « Suivre » de la fiche (même clé que favorite_teams)
    tpl = (SITE / "templates" / "match.html").read_text(encoding="utf-8")
    assert 'data-follow="{{ m.home.name }}"' in tpl


def test_alerts_file_is_written_in_the_protected_folder():
    src = (SITE / "build.py").read_text(encoding="utf-8")
    assert 'al = _alerts_data(data["matches"], refs, now)' in src
    assert "basket_site.alerts_matches(bdata, now, ALERTS_WINDOW)" in src  # basket dans le même fichier (23/12/2026)
    assert '_dump(PUBLIC / lk_dir / "data" / "alerts.json", al, lk_dir != "lk")' in src


def _guard_script(cases):
    g = (SITE / "guard.js").read_text(encoding="utf-8")
    g = g.replace("'__SB_URL__'", "'https://sb.test'").replace("'__SB_KEY__'", "'anon-key-anon-key-anon'")
    g = g.replace("'__LK_DIR__'", "'lk-0123456789abcdef'")
    return g + """
const SERVICE = 'service-key-service-key-service';
const USER = 'user-jwt-user-jwt-user-jwt';
globalThis.fetch = async (url, opt) => {
  const k = opt.headers.apikey;
  if (url.includes('/app_secrets')) return new Response('[]', { status: k === SERVICE ? 200 : 401 });
  if (url.includes('/profiles')) {
    const ok = (opt.headers.Authorization || '') === 'Bearer ' + USER;
    return new Response(JSON.stringify(ok ? [{ premium_until: '2099-01-01T00:00:00Z' }] : []), { status: ok ? 200 : 401 });
  }
  return new Response('', { status: 404 });
};
const env = { ASSETS: { fetch: async () => new Response('{"ok":1}', { status: 200 }) } };
const run = async (path, token) => onRequest({ request: new Request('https://site.test' + path, { headers: token ? { Authorization: 'Bearer ' + token } : {} }), env, waitUntil() {} });
const out = [];
for (const [path, who] of %s) out.push((await run(path, who === 'service' ? SERVICE : who === 'user' ? USER : null)).status);
console.log(JSON.stringify(out));
""" % json.dumps(cases)


@NODE
def test_guard_serves_alerts_only_to_the_server(tmp_path):
    """/lk/data/alerts.json : la fonction « alerts » (clé secrète du projet) oui ; un compte, même Premium, non."""
    cases = [["/lk/data/alerts.json", "service"], ["/lk/data/alerts.json", "user"], ["/lk/data/alerts.json", None],
             ["/lk/fr/free.json", "user"], ["/lk/data/ticket-fr.json", "user"]]
    f = tmp_path / "guard.mjs"
    f.write_text(_guard_script(cases), encoding="utf-8")
    out = subprocess.run(["node", str(f)], capture_output=True, text=True, encoding="utf-8")
    assert out.returncode == 0, out.stderr
    assert json.loads(out.stdout) == [200, 403, 401, 200, 200]


def test_migration_and_function_settings():
    sql = (ROOT / "supabase" / "migrations" / "20261204120000_alertes_equipes.sql").read_text(encoding="utf-8")
    assert "add column if not exists push_teams boolean not null default true" in sql
    assert "grant update (push_teams) on public.profiles to authenticated" in sql
    assert "cron.schedule('probalis-alertes', '* * * * *'" in sql and "security definer" in sql
    assert "revoke all on function public.alerts_tick() from public, anon, authenticated" in sql
    # Dépôt public : ni adresse du projet ni clé écrite dans le fichier
    assert not re.search(r"https://[a-z0-9]+\.supabase\.co|eyJ|sb_secret_", sql)
    cfg = (ROOT / "supabase" / "config.toml").read_text(encoding="utf-8")
    assert "[functions.alerts]\nverify_jwt = false" in cfg
    fn = (FN / "index.ts").read_text(encoding="utf-8")
    assert "x-probalis-key" in fn and "alerts_key" in fn and "push_teams=is.true" in fn
    assert 'from "./core.mjs"' in fn


def test_account_switch_and_texts():
    tpl = (SITE / "templates" / "account.html").read_text(encoding="utf-8")
    assert 'data-pref="push_teams"' in tpl
    for lang in i18n.LANGS:
        ui = i18n.UI[lang]
        assert ui["push_teams"] and ui["push_teams_help"]
        assert any("1 h" in r[0] or "1 hour" in r[0] for r in ui["cmp_rows"])
