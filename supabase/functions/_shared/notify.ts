// Prévenir un membre : récompense du parrainage, cadeau de l'admin, Premium activé.
// Par e-mail (Gmail ou Resend, voir email.ts) et par notification sur ses téléphones abonnés (webpush.ts).
import { claim, firstName, fmtDate, sendEmail, unclaim } from "./email.ts";
import { rest, SITE_URL } from "./http.ts";
import { fcmSend } from "./fcm.ts";
import { generateKeys, type Keys, type Message, send } from "./webpush.ts";

type L = "fr" | "en";
const lg = (v: unknown): L => (v === "en" ? "en" : "fr");

// ---------- Libellés ----------
const DURATION: Record<L, Record<string, string>> = {
  fr: { day: "1 jour", week: "7 jours", month: "30 jours", quarter: "3 mois", half: "6 mois", year: "1 an" },
  en: { day: "1-day", week: "7-day", month: "30-day", quarter: "3-month", half: "6-month", year: "1-year" },
};

/** « Pass Premium 30 jours », « 5 analyses de match »… */
export function giftLabel(kind: string, plan: string | null, amount: number | null, l: L): string {
  if (kind === "premium") return l === "fr" ? `Pass Premium ${DURATION.fr[plan ?? ""] ?? ""}`.trim() : `${DURATION.en[plan ?? ""] ?? ""} Premium pass`.trim();
  const n = amount ?? 0;
  return l === "fr" ? `${n} analyse${n > 1 ? "s" : ""} de match` : `${n} match analys${n > 1 ? "es" : "is"}`;
}

// ---------- Notifications ----------
// Pas d'emojis : de vraies petites icônes dessinées (probalis/site/notif_icons.py, fichiers dans /icons/).
const LOOKS = {
  cadeau: { icon: "/icons/notif-cadeau.png", badge: "/icons/badge-cadeau.png" },
  premium: { icon: "/icons/notif-premium.png", badge: "/icons/badge-etoile.png" },
  analyses: { icon: "/icons/notif-analyses.png", badge: "/icons/badge-analyses.png" },
  ok: { icon: "/icons/notif-ok.png", badge: "/icons/badge-coche.png" },
};

/** Image à droite et petite icône de la barre d'état d'une notification qui ne parle pas d'un match. */
export const look = (kind: keyof typeof LOOKS) => LOOKS[kind];

let keysCache: Keys | null = null;

/** Clés VAPID de Probalis : créées une seule fois, puis gardées dans app_secrets (jamais envoyées au téléphone,
 *  sauf la clé publique). */
export async function vapidKeys(): Promise<Keys> {
  if (keysCache) return keysCache;
  const read = async () => (await rest<{ value: Keys }[]>("GET", "app_secrets?key=eq.vapid&select=value"))[0]?.value ?? null;
  let k = await read();
  if (!k) {
    // Deux appels en même temps : la première clé écrite gagne, l'autre est ignorée
    await rest("POST", "app_secrets?on_conflict=key", [{ key: "vapid", value: await generateKeys() }],
      "resolution=ignore-duplicates");
    k = await read();
  }
  if (!k) throw new Error("clés de notification introuvables");
  return (keysCache = k);
}

type Sub = { id: number; endpoint: string; p256dh: string; auth: string; lang: string };

/** Envoie à une liste d'abonnements ; efface ceux qui n'existent plus. Renvoie le nombre de notifications parties. */
export async function pushSubs(subs: Sub[], msg: (l: L) => Message): Promise<number> {
  if (!subs.length) return 0;
  const keys = await vapidKeys();
  const subject = SITE_URL || "https://probalis.online";
  const ok: number[] = [];
  const gone: number[] = [];
  for (let i = 0; i < subs.length; i += 25) {
    const chunk = subs.slice(i, i + 25);
    const res = await Promise.all(chunk.map((s) => {
      const m = { ...msg(lg(s.lang)), lang: lg(s.lang) };
      // Vraie appli Android : par Firebase (adresse « fcm:<jeton> ») ; sinon web push (site, iPhone, PC)
      return s.endpoint.startsWith("fcm:") ? fcmSend(s.endpoint.slice(4), m) : send(s, m, keys, subject);
    }));
    res.forEach((r, j) => (r.ok ? ok : r.gone ? gone : []).push(chunk[j].id));
  }
  if (gone.length) await rest("DELETE", `push_subs?id=in.(${gone.join(",")})`).catch(() => {});
  if (ok.length) {
    await rest("PATCH", `push_subs?id=in.(${ok.join(",")})`, { last_ok: new Date().toISOString(), fails: 0 }).catch(() => {});
  }
  return ok.length;
}

export async function pushUser(userId: string, msg: (l: L) => Message): Promise<number> {
  const subs = await rest<Sub[]>("GET", `push_subs?user_id=eq.${userId}&select=id,endpoint,p256dh,auth,lang`);
  return pushSubs(subs, msg);
}

// ---------- Récompenses du parrainage ----------
type Reward = {
  id: string; user_id: string; kind: string; plan: string | null; days: number | null; amount: number | null;
  source: string; ref: string; note: string | null; status: string; notified_at: string | null; expires_at: string | null;
};
type Person = { id: string; email: string | null; name: string | null; lang: string; ref_code: string };

async function person(id: string): Promise<Person | null> {
  if (!/^[0-9a-f-]{36}$/i.test(id)) return null;
  const rows = await rest<Person[]>("GET", `profiles?id=eq.${id}&select=id,email,name,lang,ref_code`);
  return rows[0] ?? null;
}

const friendName = (p: Person | null, l: L) => (p ? firstName(p.name, p.email ?? "") : l === "fr" ? "Un ami" : "A friend");

/** Pourquoi le parrain reçoit ces analyses (phrase de l'e-mail et de la notification). */
async function why(r: Reward, l: L): Promise<string> {
  if (r.source === "referral_purchase") {
    const pay = (await rest<{ user_id: string | null; plan: string }[]>(
      "GET", `payments?id=eq.${r.ref}&select=user_id,plan`).catch(() => []))[0];
    const f = friendName(pay?.user_id ? await person(pay.user_id) : null, l);
    const pass = giftLabel("premium", pay?.plan ?? null, null, l);
    return l === "fr" ? `${f} vient de prendre un ${pass}, grâce à ton invitation.` : `${f} just got a ${pass}, thanks to your invitation.`;
  }
  const f = friendName(await person(r.ref), l);
  if (r.source === "referral_active") {
    return l === "fr" ? `${f} a utilisé Probalis plusieurs jours, grâce à ton invitation.` : `${f} has used Probalis on several days, thanks to your invitation.`;
  }
  return l === "fr" ? `${f} vient de s'inscrire sur Probalis avec ton lien.` : `${f} just signed up to Probalis with your link.`;
}

/** Annonce des récompenses toutes neuves (une seule fois chacune). Ne lève jamais d'erreur. */
export async function notifyRewards(ids: string[]): Promise<void> {
  const list = ids.filter((id) => /^[0-9a-f-]{36}$/i.test(id));
  if (!list.length) return;
  const rows = await rest<Reward[]>("GET", `rewards?id=in.(${list.join(",")})&notified_at=is.null&select=*`).catch(() => []);
  for (const r of rows) {
    try {
      // Réserve l'annonce : un autre appel en même temps ne la refera pas
      const took = await rest<unknown[]>("PATCH", `rewards?id=eq.${r.id}&notified_at=is.null`,
        { notified_at: new Date().toISOString() }, "return=representation");
      if (!took?.length) continue;
      const p = await person(r.user_id);
      if (!p) continue;
      const l = lg(p.lang);
      const n = r.amount ?? 0;
      if (r.source === "welcome_bonus") {
        await pushUser(p.id, (x) => ({
          title: x === "fr" ? `Bienvenue : +${n} analyses offertes` : `Welcome: +${n} free analyses`,
          body: x === "fr" ? "Ton ami t'a invité : elles t'attendent dans Récompenses." : "Your friend invited you: they're waiting in Rewards.",
          url: `/${x}/recompenses.html`, tag: "reward", ...look("cadeau"),
        }));
        continue;
      }
      const reason = await why(r, l);
      await pushUser(p.id, (x) => ({
        title: x === "fr" ? `+${n} analyses offertes` : `+${n} free analyses`,
        body: x === l ? reason : (x === "fr" ? "Grâce à ton invitation. Elles t'attendent dans Récompenses." : "Thanks to your invitation. They're waiting in Rewards."),
        url: `/${x}/recompenses.html`, tag: "reward", ...look("cadeau"),
      })).catch((e) => console.error("notification", e));
      if (!p.email || !(await claim(p.id, "reward", r.id))) continue;
      const ok = await sendEmail("reward", l, p.email, {
        name: firstName(p.name, p.email), amount: String(n), why: reason, invite_url: `${SITE_URL}/i/${p.ref_code}`,
      }, `reward-${r.id}`);
      if (!ok) await unclaim(p.id, "reward", r.id);
    } catch (e) {
      console.error("annonce de la récompense", r.id, e);
    }
  }
}

// ---------- Cadeau de l'admin ----------
/** E-mail « Un cadeau t'attend » avec le lien d'activation, et notification. Renvoie le lien (pour l'admin). */
export async function sendGift(r: Reward, token: string): Promise<{ url: string; emailed: boolean; pushed: number }> {
  const p = await person(r.user_id);
  const l = lg(p?.lang);
  const url = `${SITE_URL}/${l}/recompenses.html?r=${r.id}&t=${token}`;
  if (!p) return { url, emailed: false, pushed: 0 };
  const gift = giftLabel(r.kind, r.plan, r.amount, l);
  const pushed = await pushUser(p.id, (x) => ({
    title: x === "fr" ? "Un cadeau t'attend" : "A gift is waiting for you",
    body: `${giftLabel(r.kind, r.plan, r.amount, x)} · ${x === "fr" ? "touche pour l'activer." : "tap to activate it."}`,
    url: `/${l}/recompenses.html?r=${r.id}&t=${token}`, tag: "gift", ...look("cadeau"), ttl: 3 * 24 * 3600,
  })).catch(() => 0);
  let emailed = false;
  if (p.email) {
    const note_html = noteHtml(r.note);
    emailed = await sendEmail("gift", l, p.email, {
      name: firstName(p.name, p.email), gift, note: r.note ?? "", note_html, claim_url: url,
      expires: r.expires_at ? fmtDate(r.expires_at, l) : "",
    }, `gift-${r.id}-${token.slice(0, 8)}`);
  }
  return { url, emailed, pushed };
}

const ESC: Record<string, string> = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#x27;" };

/** Petit mot de l'admin (même rendu que note_html en Python). */
function noteHtml(note: string | null): string {
  const n = (note ?? "").trim();
  if (!n) return "";
  return '<p style="margin:0 0 14px;padding:12px 14px;background:#F0FDF4;border-left:3px solid #22C55E;' +
    `border-radius:8px;font-style:italic;">« ${n.replace(/[&<>"']/g, (c) => ESC[c])} »</p>`;
}

/** Après l'activation d'un Premium offert : e-mail « Premium activé » et notification. */
export async function notifyPremiumOn(userId: string, r: { id: string; plan: string | null }, until: string): Promise<void> {
  const p = await person(userId);
  if (!p) return;
  const l = lg(p.lang);
  await pushUser(p.id, (x) => ({
    title: x === "fr" ? "Ton Premium est activé" : "Your Premium is on",
    body: (x === "fr" ? "Toutes les analyses sont ouvertes jusqu'au " : "Every analysis is open until ") + fmtDate(until, x) + ".",
    url: `/${x}/`, tag: "premium", ...look("premium"),
  })).catch(() => 0);
  if (!p.email || !(await claim(p.id, "premium_on", r.id))) return;
  const ok = await sendEmail("premium_on", l, p.email, {
    name: firstName(p.name, p.email), gift: giftLabel("premium", r.plan, null, l), until: fmtDate(until, l),
  }, `premium-on-${r.id}`);
  if (!ok) await unclaim(p.id, "premium_on", r.id);
}

// ---------- Premium qui se termine ----------
const HOUR = 3600_000;

/** Étape du rappel selon le temps qui reste : « 3 » (entre 48 et 72 h), « 1 » (dernières 24 h), sinon null. */
export function endingStage(until: string, now: number): "3" | "1" | null {
  const left = Date.parse(until) - now;
  if (!(left > 0)) return null;
  if (left > 48 * HOUR && left <= 72 * HOUR) return "3";
  if (left <= 24 * HOUR) return "1";
  return null;
}

/** Le rappel « Ton Premium se termine » (sans emoji, icône étoile). */
export function endingMessage(stage: "3" | "1", until: string, l: L) {
  const fr = l === "fr";
  return {
    title: stage === "3" ? (fr ? "Ton Premium se termine dans 3 jours" : "Your Premium ends in 3 days")
      : (fr ? "Dernier jour de ton Premium" : "Last day of your Premium"),
    body: fr ? `Il reste jusqu'au ${fmtDate(until, "fr")}. Prolonge-le depuis la page Premium.`
      : `It's on until ${fmtDate(until, "en")}. Extend it from the Premium page.`,
    url: `/${l}/premium.html`, tag: "premium-end", ...look("premium"), ttl: 12 * 3600,
  };
}

/** Appelée une fois par jour (fonction « notify ») : prévient 3 jours avant la fin du Premium, puis le dernier jour.
 *  Seulement si le membre a gardé « Rappel avant la fin du Premium » (Mon compte, colonne email_reminders : le même
 *  choix que pour l'e-mail). Chaque rappel ne part qu'une fois (marque « al:pe:… » dans app_secrets, effacée après
 *  3 jours par la base). Renvoie le nombre de notifications parties. */
export async function notifyPremiumEnding(now = Date.now()): Promise<number> {
  const lo = new Date(now).toISOString();
  const hi = new Date(now + 72 * HOUR).toISOString();
  const rows = await rest<{ id: string; premium_until: string }[]>("GET",
    `profiles?premium_until=gt.${lo}&premium_until=lte.${hi}&email_reminders=is.true&select=id,premium_until&limit=5000`);
  let sent = 0;
  for (const p of rows) {
    const stage = endingStage(p.premium_until, now);
    if (!stage) continue;
    const key = `al:pe:${p.id}:${p.premium_until.slice(0, 10)}:${stage}`;
    const took = await rest<unknown[]>("POST", "app_secrets?on_conflict=key", [{ key, value: { at: lo } }],
      "resolution=ignore-duplicates,return=representation").catch(() => []);
    if (!took?.length) continue;
    sent += await pushUser(p.id, (x) => endingMessage(stage, p.premium_until, x)).catch(() => 0);
  }
  return sent;
}

// ---------- Le matin ----------
type Msg = { title: string; body: string; url?: string };

const cleanMsg = (m: unknown): Msg | null => {
  const o = (m ?? {}) as Record<string, unknown>;
  const title = String(o.title ?? "").slice(0, 80);
  const body = String(o.body ?? "").slice(0, 240);
  const url = String(o.url ?? "/");
  return title && body ? { title, body, url: url.startsWith("/") && !url.startsWith("//") ? url : "/" } : null;
};

/** Le travail du matin, une fois par jour (22/12/2026 : lancé par la fonction « alerts » vers 10 h 05, heure du
 *  Cameroun ; avant, par la tâche GitHub « E-mails du jour », retirée) :
 *  1) cadeaux jamais ouverts : expirés ; 2) récompenses pas encore annoncées ; 3) notification « Les analyses du jour
 *  sont prêtes » aux téléphones abonnés (une seule fois par jour, sauf pour qui l'a éteinte : push_daily), si les
 *  textes du jour sont là ; 4) rappel « Ton Premium se termine » (3 jours avant, puis le dernier jour). */
export async function morning(day: string, messages: { fr?: unknown; en?: unknown } | null): Promise<Record<string, unknown>> {
  const out: Record<string, unknown> = {};
  const now = new Date().toISOString();
  const expired = await rest<unknown[]>("PATCH", `rewards?status=eq.sent&expires_at=lt.${now}`, { status: "expired" },
    "return=representation");
  out.expired = expired.length;

  const late = await rest<{ id: string }[]>("GET",
    `rewards?notified_at=is.null&source=neq.gift&created_at=lt.${new Date(Date.now() - 5 * 60_000).toISOString()}&select=id&limit=50`);
  if (late.length) await notifyRewards(late.map((r) => r.id));
  out.announced = late.length;

  const fr = cleanMsg(messages?.fr);
  const en = cleanMsg(messages?.en);
  if (fr && en && /^\d{4}-\d{2}-\d{2}$/.test(day)) {
    const mark = await rest<unknown[]>("POST", "app_secrets?on_conflict=key", [{ key: `daily_push_${day}`, value: { at: now } }],
      "resolution=ignore-duplicates,return=representation");
    if (!mark.length) {
      out.daily = "déjà envoyée aujourd'hui";
    } else {
      const off = new Set((await rest<{ id: string }[]>("GET", "profiles?push_daily=is.false&select=id&limit=100000")).map((p) => p.id));
      const subs = (await rest<(Sub & { user_id: string })[]>("GET", "push_subs?select=id,user_id,endpoint,p256dh,auth,lang&limit=20000"))
        .filter((s) => !off.has(s.user_id));
      out.daily = await pushSubs(subs, (l) => ({ ...(l === "en" ? en : fr), tag: "daily", ...look("analyses"), ttl: 12 * 3600 }));
      // Les marques des jours passés ne servent plus
      await rest("DELETE", `app_secrets?key=like.daily_push_*&key=neq.daily_push_${day}`).catch(() => {});
    }
  } else {
    out.daily = "pas de textes du jour";
  }
  out.premium_end = await notifyPremiumEnding().catch((e) => {
    console.error("premium_end", e);
    return 0;
  });
  return out;
}
