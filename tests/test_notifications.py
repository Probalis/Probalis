"""Notifications « bien faites » (05/12/2026, modèles validés par le porteur du projet) : titres en mots sans emojis,
vraies petites icônes dessinées (barre d'état d'Android, ronds de couleur, logo du club avec pastille), une seule
notification par match, bouton « Couper ce match », mi-temps, rappel de fin de Premium."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from PIL import Image

from probalis.site import build, logos, notif_icons
from probalis.site import today

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "probalis" / "site"
FN = ROOT / "supabase" / "functions"
PNG = ROOT / "brand" / "png"
NODE = pytest.mark.skipif(not shutil.which("node"), reason="node absent")
# Emojis et pictogrammes en couleur (⏰ ⚽ ⏸ ⭐ ✅ 🎁 🏁 🟥 …) : interdits dans les notifications
EMOJI = re.compile("[⌀-⏿☀-➿⬀-⯿\U0001f000-\U0001faff️]")


def test_static_icons_are_in_the_brand_folder_and_up_to_date(tmp_path):
    """Les icônes fixes (copiées dans /icons/) sont celles que dessine notif_icons.py aujourd'hui."""
    made = notif_icons.make_static(tmp_path)
    assert len(made) == len(notif_icons.BADGES) + len(notif_icons.OTHERS) + len(notif_icons.EVENTS)
    for f in made:
        repo = PNG / f.name
        assert repo.exists(), f"{f.name} manque dans brand/png : lancer python brand/notifs.py"
        a, b = Image.open(f).convert("RGBA"), Image.open(repo).convert("RGBA")
        assert a.size == b.size and a.tobytes() == b.tobytes(), f"{f.name} pas à jour : lancer python brand/notifs.py"


def test_badges_are_white_shapes_and_medals_are_round():
    for name in notif_icons.BADGES:
        im = Image.open(PNG / f"badge-{name}.png").convert("RGBA")
        assert im.size == (96, 96)
        px = [q for q in (im.getpixel((x, y)) for x in range(96) for y in range(96)) if q[3] > 0]
        assert px and all(p[:3] == (255, 255, 255) for p in px)          # Android ne garde que la forme
        assert 0.06 < len([p for p in px if p[3] > 128]) / (96 * 96) < 0.6  # ni vide ni plein
    for kind in (*notif_icons.OTHERS, *notif_icons.EVENTS):
        im = Image.open(PNG / f"notif-{kind}.png").convert("RGBA")
        assert im.size == (192, 192)
        assert im.getpixel((2, 2))[3] == 0 and im.getpixel((96, 8))[3] == 255  # coins transparents, rond plein


def _near(px, color, tol=6):
    """Couleur à peu près égale (le logo source est un WebP, légèrement compressé)."""
    return all(abs(a - b) <= tol for a, b in zip(px[:3], color))


def _logo_cache(tmp_path, monkeypatch, light=0.0):
    monkeypatch.setattr(logos, "DIR", tmp_path)
    img = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    for x in range(20, 108):
        for y in range(10, 118):
            img.putpixel((x, y), (200, 16, 46, 255) if light < 0.5 else (250, 250, 250, 255))
    img.save(tmp_path / "abcdef0123456-128.webp", "WEBP")
    lg = logos.Logos()
    lg.index = {"https://img.test/arsenal.png": {"f": "abcdef0123456", "light": light}}
    return lg


def test_push_logos_are_made_once_and_published(tmp_path, monkeypatch):
    lg = _logo_cache(tmp_path, monkeypatch)
    base = lg.push_base("https://img.test/arsenal.png")
    assert base == f"/logos/abcdef0123456-{logos.PUSH}"
    files = sorted(tmp_path.glob(f"abcdef0123456-{logos.PUSH}-*.png"))
    assert [f.stem.rsplit("-", 1)[1] for f in files] == sorted(notif_icons.EVENTS)
    im = Image.open(tmp_path / f"abcdef0123456-{logos.PUSH}-rouge.png").convert("RGBA")
    assert im.size == (192, 192)
    assert _near(im.getpixel((80, 80)), (200, 16, 46))                    # le logo, en haut à gauche
    assert _near(im.getpixel((121, 150)), notif_icons.RED)                 # pastille rouge en bas à droite
    assert lg.push_base("https://img.test/inconnu.png") is None and lg.push_base(None) is None
    pub = tmp_path / "public"
    lg.publish(pub)
    assert len(list((pub / "logos").glob(f"*-{logos.PUSH}-*.png"))) == len(notif_icons.EVENTS)


def test_white_logo_sits_on_a_navy_disc(tmp_path, monkeypatch):
    lg = _logo_cache(tmp_path, monkeypatch, light=0.9)
    lg.push_base("https://img.test/arsenal.png")
    im = Image.open(tmp_path / f"abcdef0123456-{logos.PUSH}-but.png").convert("RGBA")
    assert _near(im.getpixel((14, 77)), notif_icons.NAVY)                  # bord du rond bleu nuit
    assert _near(im.getpixel((77, 77)), (250, 250, 250))                   # le logo blanc au milieu


class _FakeLogos:
    def team_url(self, name, badge):
        return badge

    def push_base(self, url):
        return {"https://img.test/ars.png": "/logos/aaa111bbb222-n1"}.get(url)


def test_alerts_file_has_league_and_push_logos(monkeypatch):
    from datetime import datetime, timedelta, timezone
    now = datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc)
    monkeypatch.setattr(build.vd, "verdicts", lambda markets: [])
    m = {"id": "1", "slug": "2026-11-29-arsenal-manchester-city", "kickoff": (now + timedelta(hours=4)).isoformat(),
         "league": "E0", "markets": ["x"], "home": {"name": "Arsenal", "badge": "https://img.test/ars.png"},
         "away": {"name": "Manchester City", "badge": None}}
    refs = {"1": ["eng.1", "401878753", "20261129"]}
    monkeypatch.setattr(build, "LOGOS", _FakeLogos())
    out = build._alerts_data([m], refs, now)["matches"][0]
    assert out["lg"] == {"fr": "Premier League", "en": "Premier League"}
    assert out["hl"] == "/logos/aaa111bbb222-n1" and out["al"] is None
    monkeypatch.setattr(build, "LOGOS", None)
    assert build._alerts_data([m], refs, now)["matches"][0]["hl"] is None


def test_mute_address_in_the_service_worker():
    assert build._alerts_url({"sb": {"url": "https://abc.supabase.co/"}}) == "https://abc.supabase.co/functions/v1/alerts"
    assert build._alerts_url({"sb": None}) == "" and build._alerts_url({}) == ""
    src = (SITE / "build.py").read_text(encoding="utf-8")
    assert '.replace("__ALERTS__", _alerts_url(cfg))' in src


SW_HARNESS = r"""
const shown = [];
const calls = [];
const handlers = {};
globalThis.self = {
  addEventListener: (t, f) => { handlers[t] = f; },
  location: { origin: 'https://site.test' },
  registration: {
    showNotification: async (title, opt) => { shown.push({ title, ...opt }); },
    pushManager: { getSubscription: async () => ({ endpoint: 'https://push.test/abc' }) },
  },
  clients: { matchAll: async () => [], openWindow: async (u) => { calls.push(['open', u]); } },
};
globalThis.caches = { open: async () => ({}), keys: async () => [] };
globalThis.fetch = async (url, opt) => { calls.push(['fetch', url, JSON.parse(opt.body)]); return { ok: true }; };
eval(SRC);
const wait = [];
const ev = (extra) => ({ waitUntil: (p) => wait.push(p), ...extra });
const payload = {
  title: 'But pour Manchester City', body: 'Arsenal 0-1 Manchester City · Erling Haaland 34\'', url: '/fr/match/x.html#p-match',
  tag: 'm-401878753', icon: '/logos/61f4f1dd0ad732-n1-but.png', badge: '/icons/badge-ballon.png', lang: 'fr',
  actions: [{ action: 'mute', title: 'Couper ce match' }], mute: '401878753'
};
handlers.push(ev({ data: { json: () => payload } }));
handlers.push(ev({ data: { json: () => ({ title: 'X', body: 'Y', icon: 'https://evil.test/a.png', actions: [{ action: 'mute', title: 'Z' }] }) } }));
await Promise.all(wait);
const n = { close() {}, data: shown[0].data };
handlers.notificationclick(ev({ action: 'mute', notification: n }));
handlers.notificationclick(ev({ action: '', notification: n }));
await Promise.all(wait);
console.log(JSON.stringify({ shown, calls }));
"""


@NODE
def test_service_worker_shows_icons_and_mutes_a_match(tmp_path):
    src = (SITE / "sw.template.js").read_text(encoding="utf-8").replace("__ALERTS__", "https://sb.test/functions/v1/alerts")
    f = tmp_path / "sw.mjs"
    f.write_text(f"const SRC = {json.dumps(src)};\n" + SW_HARNESS, encoding="utf-8")
    out = subprocess.run(["node", str(f)], capture_output=True, text=True, encoding="utf-8")
    assert out.returncode == 0, out.stderr
    res = json.loads(out.stdout)
    a, b = res["shown"]
    assert a["icon"] == "/logos/61f4f1dd0ad732-n1-but.png" and a["badge"] == "/icons/badge-ballon.png"
    assert a["tag"] == "m-401878753" and a["renotify"] is True
    assert a["actions"] == [{"action": "mute", "title": "Couper ce match"}]
    assert a["data"] == {"url": "/fr/match/x.html#p-match", "mute": "401878753", "lang": "fr"}
    # Image venue d'ailleurs : refusée (icône Probalis) ; bouton sans n° de match : pas affiché
    assert b["icon"] == "/icons/icone-192.png" and b["badge"] == "/icons/badge-96.png" and b["actions"] == []
    assert res["calls"][0] == ["fetch", "https://sb.test/functions/v1/alerts",
                               {"action": "mute", "endpoint": "https://push.test/abc", "m": "401878753"}]
    assert res["calls"][1] == ["open", "https://site.test/fr/match/x.html#p-match"]


@NODE
def test_service_worker_without_supabase_hides_the_mute_button(tmp_path):
    src = (SITE / "sw.template.js").read_text(encoding="utf-8").replace("__ALERTS__", "")
    f = tmp_path / "sw.mjs"
    f.write_text(f"const SRC = {json.dumps(src)};\n" + SW_HARNESS, encoding="utf-8")
    out = subprocess.run(["node", str(f)], capture_output=True, text=True, encoding="utf-8")
    assert out.returncode == 0, out.stderr
    assert json.loads(out.stdout)["shown"][0]["actions"] == []


PREMIUM_HARNESS = r"""
globalThis.Deno = { env: { get: () => "" } };
const N = await import(process.argv[2]);
const H = 3600e3;
const now = Date.parse("2026-12-05T07:00:00Z");
const iso = (h) => new Date(now + h * H).toISOString();
const stages = [80, 60, 30, 10, -1].map((h) => N.endingStage(iso(h), now));
const marked = [];
const taken = new Set();
globalThis.fetch = async (url, opt = {}) => {
  const u = String(url);
  if (u.includes("/profiles?") && u.includes("email_reminders=is.true")) return new Response(JSON.stringify([
    { id: "u1", premium_until: iso(60) }, { id: "u2", premium_until: iso(10) }, { id: "u3", premium_until: iso(30) }]));
  if (u.includes("/app_secrets") && opt.method === "POST") {
    const rows = JSON.parse(opt.body);
    marked.push(rows[0].key);
    if (taken.has(rows[0].key)) return new Response("[]");
    taken.add(rows[0].key);
    return new Response(JSON.stringify(rows));
  }
  if (u.includes("/push_subs?")) return new Response("[]");
  return new Response("[]");
};
const sent = await N.notifyPremiumEnding(now);
await N.notifyPremiumEnding(now);
const fr = N.endingMessage("3", iso(60), "fr");
const en = N.endingMessage("1", iso(10), "en");
console.log(JSON.stringify({ stages, sent, marked, taken: taken.size, fr, en }));
"""


@NODE
def test_premium_ending_reminder(tmp_path):
    f = tmp_path / "premium.mjs"
    f.write_text(PREMIUM_HARNESS, encoding="utf-8")
    target = (FN / "_shared" / "notify.ts").as_uri()
    out = subprocess.run(["node", str(f), target], capture_output=True, text=True, encoding="utf-8")
    assert out.returncode == 0, out.stderr
    res = json.loads(out.stdout)
    assert res["stages"] == [None, "3", None, "1", None]  # 80 h : trop tôt ; 30 h : entre les deux rappels ; fini : rien
    # Une marque par rappel ; le 2e passage du même jour retrouve les marques et n'envoie rien de plus
    assert res["marked"] == ["al:pe:u1:2026-12-07:3", "al:pe:u2:2026-12-05:1"] * 2 and res["taken"] == 2
    fr, en = res["fr"], res["en"]
    assert fr["title"] == "Ton Premium se termine dans 3 jours"
    assert fr["body"] == "Il reste jusqu'au 7 décembre 2026. Prolonge-le depuis la page Premium."
    assert fr["url"] == "/fr/premium.html" and fr["icon"] == "/icons/notif-premium.png" and fr["badge"] == "/icons/badge-etoile.png"
    assert en["title"] == "Last day of your Premium" and en["url"] == "/en/premium.html"


def test_no_emoji_in_any_notification_text():
    for p in [FN / "alerts" / "core.mjs", FN / "_shared" / "notify.ts", FN / "notify" / "index.ts", FN / "member" / "index.ts",
              FN / "alerts" / "index.ts", SITE / "sw.template.js", SITE / "today.py"]:
        bad = EMOJI.findall(p.read_text(encoding="utf-8"))
        assert not bad, f"{p.name} : {bad}"


def test_daily_push_text():
    from datetime import datetime, timezone
    data = {"matches": [{"kickoff": "2026-11-29T15:00:00+00:00", "stature": 9, "home": {"name": "Porto"},
                         "away": {"name": "Sporting CP"}},
                        {"kickoff": "2026-11-29T18:00:00+00:00", "stature": 3, "home": {"name": "A"}, "away": {"name": "B"}}]}
    out = today.message(data, datetime(2026, 11, 29, 7, 0, tzinfo=timezone.utc))
    assert out["day"] == "2026-11-29" and out["n"] == 2
    assert out["fr"]["title"] == "Les analyses du jour sont prêtes" and out["fr"]["url"] == "/fr/"
    assert out["fr"]["body"] == "2 matchs analysés aujourd'hui · À la une : Porto – Sporting CP"
    assert out["en"]["body"] == "2 matches analysed today · Top match: Porto – Sporting CP"


def test_alert_function_mute_route_and_cup_slugs():
    fn = (FN / "alerts" / "index.ts").read_text(encoding="utf-8")
    assert 'body.action === "mute"' in fn and "al:mute:" in fn and "push_subs?endpoint=eq." in fn
    assert "muted.has(`al:mute:${id}:${s.id}`)" in fn
    # Même correction que la branche des coupes (noms ESPN à tiret bas, « esp.copa_del_rey ») : fusion sans conflit
    # 23/12/2026 : l'adresse du direct est faite par core.mjs (livePath), basket compris
    core = (FN / "alerts" / "core.mjs").read_text(encoding="utf-8")
    assert r"/^[a-z0-9._]{3,24}\/\d{5,12}$/.test(e)" in core and "livePath(m)" in fn
    web = (FN / "_shared" / "webpush.ts").read_text(encoding="utf-8")
    assert "const { ttl, urgency, ...shown } = msg;" in web and "Urgency: urgency ??" in web


def test_daily_push_text_without_matches():
    from datetime import datetime, timezone
    out = today.message({"matches": []}, datetime(2026, 12, 24, 9, 0, tzinfo=timezone.utc))
    assert out == {"day": "2026-12-24", "n": 0}  # aucun match : pas de textes, donc pas de notification ce jour-là


def test_morning_work_moved_from_github_to_the_base():
    """22/12/2026 : plus d'e-mails quotidiens. La tâche GitHub « E-mails du jour » est retirée ; le travail du matin
    (notification du jour, rappel de fin de Premium, ménage des cadeaux) est lancé par la fonction alerts."""
    root = FN.parents[1]
    assert not (root / ".github" / "workflows" / "emails.yml").exists()
    assert not (SITE / "emails" / "daily.py").exists()
    worker = (root / "cloudflare" / "horloge" / "worker.mjs").read_text(encoding="utf-8")
    assert '"emails.yml"' not in worker and "EMAIL_HOUR" not in worker
    alerts = (FN / "alerts" / "index.ts").read_text(encoding="utf-8")
    assert "al:morning:${day}" in alerts and "/data/today.json" in alerts and "morning(day, todayTexts(file, day))" in alerts
    body = alerts[alerts.index("Deno.serve("):]
    assert body.index("allowed(req)") < body.index("morningTask(now, dry)")       # jamais sans la clé
    assert "if (dry || !day) return null;" in alerts                               # un essai n'envoie rien
    shared = (FN / "_shared" / "notify.ts").read_text(encoding="utf-8")
    assert "export async function morning(" in shared and "daily_push_${day}" in shared and "push_daily=is.false" in shared
    notify = (FN / "notify" / "index.ts").read_text(encoding="utf-8")
    assert "morning(day, body.messages ?? null)" in notify
    build = (SITE / "build.py").read_text(encoding="utf-8")
    assert '_dump(PUBLIC / "data" / "today.json", today_message(data, now))' in build


def test_only_important_emails_remain():
    from probalis.site import emails, i18n
    assert emails.KINDS == ("welcome", "receipt", "gift", "reward", "premium_on")
    tpls = emails.build_templates()
    for lang in ("fr", "en"):
        assert "e-mail la veille" not in tpls["welcome"][lang]["html"].lower()
        assert "email the day before" not in tpls["welcome"][lang]["html"].lower()
        ui = i18n.UI[lang]
        assert "email_news" not in ui and "emails_title" not in ui
        assert "e-mail" not in ui["email_reminders_help"].lower() and "email" not in ui["email_reminders_help"].lower()
    acct = (SITE / "templates" / "account.html").read_text(encoding="utf-8")
    assert 'data-pref="email_news"' not in acct
    assert acct.count('data-pref="email_reminders"') == 1
    # Le rappel de fin de Premium est maintenant dans la carte des notifications
    card = acct[acct.index('id="push-card"'):acct.index("</section>", acct.index('id="push-card"'))]
    assert 'data-pref="email_reminders"' in card

