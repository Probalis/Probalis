// Fonction « trial » (28/12/2026) : essai gratuit du Premium, une fois par compte.
// « start » : le membre choisit son moyen de paiement SasPay (mobile money : réseau + numéro, une fois par numéro ;
// carte : seulement quand Probalis Office l'a ouvert). Le Premium est ouvert tout de suite pour trial_days jours.
// À la fin, la demande de paiement du pass part toute seule (_shared/trials.ts, lancé par la fonction alerts).
// « cancel » : le membre arrête l'essai (il garde le Premium jusqu'à la fin, mais aucune demande de paiement ne part).
import { getProfile, getUser, json, preflight, readJson, rest } from "../_shared/http.ts";
import { getOffers, PLANS, SASPAY, saspayReady } from "../_shared/payments.ts";

Deno.serve(async (req) => {
  const pre = preflight(req);
  if (pre) return pre;
  if (req.method !== "POST") return json({ error: "method" }, 405);
  const user = await getUser(req);
  if (!user) return json({ error: "auth" }, 401);
  const b = await readJson(req);
  try {
    const p = await getProfile(user.id) as Record<string, unknown> | null;
    if (!p) return json({ error: "profile" }, 404);
    const now = Date.now();

    if (b.action === "cancel") {
      if (!p.trial_until || p.trial_charged_at || p.trial_cancelled_at) return json({ ok: true });
      const at = new Date(now).toISOString();
      await rest("PATCH", `profiles?id=eq.${user.id}`, { trial_cancelled_at: at });
      return json({ ok: true, cancelled: true, profile: { trial_cancelled_at: at } });
    }

    if (b.action !== "start") return json({ error: "action" }, 400);
    const o = await getOffers();
    if (!o.trial_on) return json({ error: "trial_off" }, 403);
    if (!saspayReady()) return json({ error: "saspay_not_configured" }, 503);
    if (p.role === "admin") return json({ error: "admin" }, 403);
    if (!p.is_adult) return json({ error: "adult_required" }, 403);
    if (p.trial_used_at) return json({ error: "trial_used" }, 409);
    if (p.premium_until && Date.parse(String(p.premium_until)) > now) return json({ error: "already_premium" }, 409);
    const country = typeof b.country === "string" ? b.country : "";
    const sp = SASPAY[country];
    if (!sp) return json({ error: "country" }, 400);
    const method = b.method === "card" ? "card" : "momo";
    if (method === "card" && !o.cards_on) return json({ error: "cards_off" }, 403);
    let phone: string | null = null;
    let network: string | null = null;
    if (method === "momo") {
      network = String(b.network ?? "");
      if (!sp.networks.some(([c]) => c === network)) return json({ error: "network" }, 400);
      let d = String(b.phone ?? "").replace(/\D/g, "").replace(/^00/, "");
      if (!d.startsWith(sp.dial)) d = sp.dial + d.replace(/^0+/, "");
      if (d.length < sp.dial.length + 7 || d.length > 15) return json({ error: "phone" }, 400);
      phone = d;
      const used = await rest<unknown[]>("GET", `profiles?trial_phone=eq.${phone}&select=id&limit=1`);
      if (used.length) return json({ error: "phone_used" }, 409);
    }
    const after = typeof b.plan === "string" && Object.hasOwn(PLANS, b.plan) && b.plan !== "day" ? b.plan : o.trial_plan;
    const days = Math.max(1, Math.min(30, Math.round(Number(o.trial_days) || 7)));
    const until = new Date(now + days * 86400e3).toISOString();
    const rows = await rest<Record<string, unknown>[]>("PATCH", `profiles?id=eq.${user.id}&trial_used_at=is.null`, {
      trial_used_at: new Date(now).toISOString(), trial_until: until, trial_method: method, trial_phone: phone,
      trial_network: network, trial_country: country, trial_plan: after, premium_until: until,
    }, "return=representation").catch((e) => {
      if (String(e).includes("23505")) return "dup" as const; // numéro déjà utilisé (course)
      throw e;
    });
    if (rows === "dup") return json({ error: "phone_used" }, 409);
    if (!rows.length) return json({ error: "trial_used" }, 409);
    const r = rows[0];
    return json({ ok: true, days, profile: { premium_until: until, trial_until: until, trial_used_at: r.trial_used_at,
      trial_method: method, trial_plan: after, trial_cancelled_at: null, trial_charged_at: null } });
  } catch (e) {
    console.error(e);
    return json({ error: "server" }, 500);
  }
});
