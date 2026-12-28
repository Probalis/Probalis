// Paiements Premium : Stripe (cartes, Apple Pay, Google Pay… dans le monde entier) et Flutterwave
// (mobile money et cartes en Afrique). Le prix et le moyen de paiement dépendent du pays choisi (prices.json,
// le même fichier que le site).
import prices from "./prices.json" with { type: "json" };
import { claim, fmtDate, firstName, sendEmail, unclaim } from "./email.ts";
import { hmacHex, rest, same, SITE_URL } from "./http.ts";
import { notifyRewards } from "./notify.ts";

export type Plan = "day" | "week" | "month" | "quarter" | "half" | "year";
type Currency = { provider: "stripe" | "flutterwave" | "saspay" | "whatsapp"; decimals: number; options?: string } & Record<Plan, number>;
export type Offer = { plan: Plan; days: number; currency: string; amount: number; provider: Currency["provider"]; options?: string };

export const CURRENCIES = prices.currencies as Record<string, Currency>;
const COUNTRIES = prices.countries as Record<string, string>;
export const PLANS = prices.plans as Record<string, { days: number }>;
/** Pays couverts par SasPay : indicatif et réseaux mobile money (prices.json, le même fichier que le site). */
export const SASPAY = (prices as unknown as { saspay: Record<string, { dial: string; networks: [string, string][] }> }).saspay;

// ---------- Essai gratuit et promotions (28/12/2026), réglés dans Probalis Office (settings « offers ») ----------
export type Offers = { trial_on: boolean; trial_days: number; trial_plan: Plan; cards_on: boolean; promo_pct: number;
  promo_until: string | null; promo_label: string };
export const OFFERS_DEFAULT: Offers = { trial_on: true, trial_days: 7, trial_plan: "month", cards_on: false, promo_pct: 0,
  promo_until: null, promo_label: "" };
export async function getOffers(): Promise<Offers> {
  const row = (await rest<{ value: Partial<Offers> }[]>("GET", "settings?key=eq.offers&select=value").catch(() => []))[0];
  return { ...OFFERS_DEFAULT, ...(row?.value ?? {}) };
}
/** Réduction en cours (en %), 0 sans promotion ou après sa date de fin. */
export function promoPct(o: Offers, now = Date.now()): number {
  const pct = Math.max(0, Math.min(90, Math.round(Number(o.promo_pct) || 0)));
  if (!pct) return 0;
  return o.promo_until && Date.parse(o.promo_until) < now ? 0 : pct;
}
/** Prix après réduction, arrondi proprement (50 FCFA au-dessus de 1 000, 10 en dessous ; 0,01 pour l'euro…). */
export function discounted(amount: number, currency: string, pct: number): number {
  if (!pct) return amount;
  const x = amount * (1 - pct / 100);
  const d = CURRENCIES[currency]?.decimals ?? 2;
  if (d) return Math.max(0.5, Math.round(x * 100) / 100);
  const step = x >= 1000 ? 50 : x >= 100 ? 10 : 1;
  return Math.max(step, Math.round(x / step) * step);
}

export function offer(plan: string, country: string, lang: "fr" | "en", pct = 0): Offer | null {
  if (!Object.hasOwn(PLANS, plan)) return null;
  const code = COUNTRIES[country] ?? (prices.default_currency as Record<string, string>)[lang] ?? "EUR";
  const cur = CURRENCIES[code];
  if (!cur) return null;
  const p = plan as Plan;
  // SasPay seulement dans les pays qu'il couvre (ex. Gabon, Congo : pas encore) ; sinon WhatsApp
  const provider = cur.provider === "saspay" && !SASPAY[country] ? "whatsapp" : cur.provider;
  return { plan: p, days: PLANS[p].days, currency: code, amount: discounted(cur[p], code, pct), provider, options: cur.options };
}

const minor = (amount: number, currency: string) => Math.round(amount * 10 ** (CURRENCIES[currency]?.decimals ?? 2));

export type Payment = {
  id: string;
  user_id: string | null;
  provider: "stripe" | "flutterwave" | "saspay" | "manual";
  plan: Plan;
  days: number;
  currency: string;
  amount: number;
  lang: "fr" | "en";
  status: string;
  provider_ref: string | null;
  paid_at: string | null;
};

export async function getPayment(id: string): Promise<Payment | null> {
  if (!/^[0-9a-f-]{36}$/i.test(id)) return null;
  const rows = await rest<Payment[]>("GET", `payments?id=eq.${id}&select=*`);
  return rows[0] ?? null;
}

// ---------- Stripe ----------
const STRIPE = "https://api.stripe.com/v1";
const stripeKey = () => Deno.env.get("STRIPE_SECRET_KEY") ?? "";

async function stripe(method: string, path: string, form?: Record<string, string>, idem?: string) {
  const headers: Record<string, string> = { Authorization: `Bearer ${stripeKey()}` };
  if (form) headers["Content-Type"] = "application/x-www-form-urlencoded";
  if (idem) headers["Idempotency-Key"] = idem;
  const r = await fetch(`${STRIPE}${path}`, { method, headers, body: form ? new URLSearchParams(form) : undefined });
  const data = await r.json();
  if (!r.ok) throw new Error(`Stripe ${path} : ${r.status} ${JSON.stringify(data?.error ?? data).slice(0, 300)}`);
  return data;
}

export async function stripeCheckout(pay: Payment, email: string | undefined, label: string): Promise<string> {
  const lang = pay.lang;
  const form: Record<string, string> = {
    mode: "payment",
    locale: lang,
    client_reference_id: pay.id,
    success_url: `${SITE_URL}/${lang}/compte.html?paiement=ok&session_id={CHECKOUT_SESSION_ID}`,
    cancel_url: `${SITE_URL}/${lang}/premium.html?paiement=annule`,
    "line_items[0][quantity]": "1",
    "line_items[0][price_data][currency]": pay.currency.toLowerCase(),
    "line_items[0][price_data][unit_amount]": String(minor(pay.amount, pay.currency)),
    "line_items[0][price_data][product_data][name]": label,
    "metadata[payment_id]": pay.id,
    "payment_intent_data[metadata][payment_id]": pay.id,
  };
  if (email) form.customer_email = email;
  // Pas de « payment_method_types » : Stripe propose les moyens activés dans le tableau de bord
  // (carte, Apple Pay, Google Pay, Link, et les moyens locaux selon le pays).
  const s = await stripe("POST", "/checkout/sessions", form, `checkout-${pay.id}`);
  await rest("PATCH", `payments?id=eq.${pay.id}`, { provider_ref: s.id });
  return s.url as string;
}

/** Vérifie une session Stripe auprès de Stripe (on ne croit jamais le navigateur sur parole). */
export async function stripeConfirm(sessionId: string): Promise<{ payment: Payment; ref: string } | null> {
  if (!/^cs_[A-Za-z0-9_]+$/.test(sessionId)) return null;
  const s = await stripe("GET", `/checkout/sessions/${sessionId}`);
  if (s.payment_status !== "paid") return null;
  const pay = await getPayment(s.client_reference_id ?? s.metadata?.payment_id ?? "");
  if (!pay || pay.provider !== "stripe") return null;
  if (s.currency !== pay.currency.toLowerCase() || s.amount_total < minor(pay.amount, pay.currency)) return null;
  return { payment: pay, ref: s.id };
}

/** Signature des webhooks Stripe : HMAC-SHA256 de « horodatage.corps » avec le secret du webhook. */
export async function stripeSignatureOk(raw: string, header: string, secret: string, toleranceSec = 300): Promise<boolean> {
  const parts = Object.fromEntries(
    header.split(",").map((p) => p.split("=")).filter((kv) => kv.length === 2).map(([k, v]) => [k.trim(), v.trim()]),
  );
  const t = Number(parts.t);
  if (!t || Math.abs(Date.now() / 1000 - t) > toleranceSec) return false;
  const expected = await hmacHex(secret, `${t}.${raw}`);
  return header.split(",").some((p) => p.trim().startsWith("v1=") && same(p.trim().slice(3), expected));
}

// ---------- Flutterwave ----------
const FLW = "https://api.flutterwave.com/v3";
const flwKey = () => Deno.env.get("FLW_SECRET_KEY") ?? "";

export async function flutterwaveCheckout(pay: Payment, email: string, name: string, label: string,
  options?: string): Promise<string> {
  const r = await fetch(`${FLW}/payments`, {
    method: "POST",
    headers: { Authorization: `Bearer ${flwKey()}`, "Content-Type": "application/json" },
    body: JSON.stringify({
      tx_ref: pay.id,
      amount: pay.amount,
      currency: pay.currency,
      // Adresse sans « ? » : Flutterwave y ajoute status, tx_ref et transaction_id
      redirect_url: `${SITE_URL}/${pay.lang}/compte.html`,
      payment_options: options ?? "card",
      customer: { email, name },
      customizations: { title: "Probalis Premium", description: label, logo: `${SITE_URL}/icons/icone-192.png` },
      meta: { payment_id: pay.id },
    }),
  });
  const data = await r.json();
  if (!r.ok || data.status !== "success" || !data.data?.link) {
    throw new Error(`Flutterwave : ${r.status} ${JSON.stringify(data).slice(0, 300)}`);
  }
  return data.data.link as string;
}

/** Vérifie une transaction Flutterwave auprès de Flutterwave. */
export async function flutterwaveConfirm(transactionId: string): Promise<{ payment: Payment; ref: string } | null> {
  if (!/^\d+$/.test(transactionId)) return null;
  const r = await fetch(`${FLW}/transactions/${transactionId}/verify`, { headers: { Authorization: `Bearer ${flwKey()}` } });
  const data = await r.json();
  const tx = data?.data;
  if (!r.ok || data.status !== "success" || tx?.status !== "successful") return null;
  const pay = await getPayment(String(tx.tx_ref ?? ""));
  if (!pay || pay.provider !== "flutterwave") return null;
  if (tx.currency !== pay.currency || Number(tx.amount) < Number(pay.amount)) return null;
  return { payment: pay, ref: String(tx.id) };
}

// ---------- SasPay (28/12/2026) : mobile money (et cartes quand SasPay les active) en Afrique ----------
// Page de paiement hébergée par SasPay (« session de checkout »). Les frais SasPay sont payés par le client
// (fee_charge_mode ADD_ON). Clé secrète SASPAY_SECRET_KEY (sk_live_… ou sk_test_…, posée par le porteur du projet
// dans les secrets Supabase), adresse de l'API SASPAY_API (par défaut la production ; la sandbox pour les essais).
const saspayKey = () => Deno.env.get("SASPAY_SECRET_KEY") ?? "";
const saspayBase = () => {
  const k = saspayKey();
  return Deno.env.get("SASPAY_API") || (k.startsWith("sk_test_") ? "https://sandbox-api.saspay.me/api/v1" : "https://api.saspay.me/api/v1");
};
export const saspayReady = () => saspayKey().length > 10;

async function saspay(method: string, path: string, body?: unknown) {
  const r = await fetch(`${saspayBase()}${path}`, {
    method,
    headers: { Authorization: `Bearer ${saspayKey()}`, "Content-Type": "application/json", Accept: "application/json" },
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await r.json().catch(() => ({}));
  if (!r.ok || data?.success === false) throw new Error(`SasPay ${path} : ${r.status} ${JSON.stringify(data?.error ?? data).slice(0, 300)}`);
  return data?.data ?? data;
}

/** Carte SasPay de Probalis Office (lecture seule, clé PAYIN) : soldes par pays et dernières transactions.
 *  Les retraits se font seulement dans le tableau de bord SasPay (pas d'API pour eux). */
export async function saspayOverview(now = Date.now()) {
  if (!saspayReady()) return { ready: false };
  const list = (x: any) => (Array.isArray(x) ? x : Array.isArray(x?.results) ? x.results : []);
  const num = (v: unknown) => Number(v ?? 0) || 0;
  const since = new Date(now - 31 * 86400e3).toISOString();
  const [bal, txs] = await Promise.all([
    saspay("GET", "/merchant-balances/?page_size=100"),
    saspay("GET", `/transactions/?page_size=200&created_at__gte=${encodeURIComponent(since)}`),
  ]);
  const balances = list(bal).map((b: any) => ({ country: String(b.country ?? ""), currency: String(b.currency ?? ""),
    available: num(b.available_amount), pending: num(b.pending_amount), frozen: b.is_frozen === true }));
  const all = list(txs).map((t: any) => ({ ref: String(t.reference ?? ""), type: String(t.transaction_type ?? ""),
    dir: String(t.flow_direction ?? ""), status: String(t.status ?? ""), currency: String(t.currency ?? ""),
    amount: num(t.requested_amount), net: num(t.net_amount ?? t.requested_amount), fee: num(t.client_fee),
    label: String(t.description ?? "").slice(0, 80), at: String(t.created_at ?? "") }));
  // Encaissements réussis : aujourd'hui (heure du Cameroun) et 30 derniers jours, par monnaie
  const day = new Date(now + 3600e3).toISOString().slice(0, 10);
  const sum: Record<string, { today: number; month: number; n_today: number; n_month: number }> = {};
  for (const t of all) {
    if (t.dir !== "INBOUND" || t.status !== "SUCCESS" || !t.currency) continue;
    const s = (sum[t.currency] ??= { today: 0, month: 0, n_today: 0, n_month: 0 });
    s.month += t.net; s.n_month++;
    if (new Date(Date.parse(t.at) + 3600e3).toISOString().slice(0, 10) === day) { s.today += t.net; s.n_today++; }
  }
  return { ready: true, live: saspayKey().startsWith("sk_live_"), balances, totals: sum, last: all.slice(0, 15) };
}

/** Crée la page de paiement SasPay et garde son numéro (provider_ref) pour vérifier le paiement ensuite. */
export async function saspayCheckout(pay: Payment, email: string, name: string, label: string, country: string): Promise<string> {
  const s = await saspay("POST", "/checkout-sessions/", {
    amount: Number(pay.amount).toFixed(2),
    currency: pay.currency,
    description: label,
    ...(country ? { country } : {}),
    customer_email: email,
    customer_name: name || "Membre Probalis",
    // Retour dans Mon compte, qui vérifie le paiement (confirm-payment) ; SasPay n'y renvoie qu'après un succès
    return_url: `${SITE_URL}/${pay.lang}/compte.html?paiement=ok&sp=${pay.id}`,
    metadata: { payment_id: pay.id },
    fee_charge_mode: "ADD_ON",
  });
  if (!s?.id || !s?.checkout_url) throw new Error(`SasPay : réponse sans page de paiement ${JSON.stringify(s).slice(0, 200)}`);
  await rest("PATCH", `payments?id=eq.${pay.id}`, { provider_ref: String(s.id) });
  return String(s.checkout_url);
}

/** Demande de paiement envoyée directement sur le téléphone du client (fin d'essai) : il valide avec son code secret.
 *  provider_ref = « pay:<n° SasPay> » pour la distinguer d'une page de paiement. */
export async function saspaySoftpay(pay: Payment, c: { email: string; name: string; phone: string; network: string; country: string },
  label: string): Promise<string> {
  const [first, ...rest_] = (c.name || "Membre Probalis").trim().split(/\s+/);
  const r = await fetch(`${saspayBase()}/payments/softpay/`, {
    method: "POST",
    headers: { Authorization: `Bearer ${saspayKey()}`, "Content-Type": "application/json", Accept: "application/json",
      "Idempotency-Key": pay.id },
    body: JSON.stringify({
      amount: Number(pay.amount).toFixed(2), currency: pay.currency, country: c.country, description: label,
      customer: { email: c.email, first_name: first || "Membre", last_name: rest_.join(" ") || "Probalis", phone: `+${c.phone}` },
      network: c.network, metadata: { payment_id: pay.id }, fee_charge_mode: "ADD_ON",
    }),
  });
  const data = await r.json().catch(() => ({}));
  const d = data?.data ?? data;
  if (!r.ok || data?.success === false || !d?.id) throw new Error(`SasPay softpay : ${r.status} ${JSON.stringify(data?.error ?? data).slice(0, 300)}`);
  await rest("PATCH", `payments?id=eq.${pay.id}`, { provider_ref: `pay:${d.id}` });
  return String(d.id);
}

/** Vérifie auprès de SasPay si ce paiement (page de paiement ou demande sur le téléphone) est payé. */
export async function saspayConfirm(paymentId: string): Promise<{ payment: Payment; ref: string } | null> {
  const pay = await getPayment(paymentId);
  if (!pay || pay.provider !== "saspay" || !pay.provider_ref) return null;
  if (pay.status === "paid") return { payment: pay, ref: pay.provider_ref };
  if (pay.provider_ref.startsWith("pay:")) {
    const id = pay.provider_ref.slice(4);
    const t = await saspay("GET", `/payments/${encodeURIComponent(id)}/verify/`);
    if (t?.status === "FAILED") {
      await rest("PATCH", `payments?id=eq.${pay.id}&status=eq.pending`, { status: "failed" }).catch(() => {});
      return null;
    }
    if (t?.status !== "SUCCESS" || Number(t?.requested_amount ?? 0) < Number(pay.amount)) return null;
    return { payment: pay, ref: String(t.reference || id) };
  }
  const st = await saspay("GET", `/checkout-sessions/${encodeURIComponent(pay.provider_ref)}/status/`);
  if (st?.status !== "PAID" || st?.transaction_status !== "SUCCESS") return null;
  return { payment: pay, ref: String(st.transaction_reference || st.transaction_id || pay.provider_ref) };
}

/** Signature d'un avis SasPay : HMAC-SHA256 hexadécimal de « horodatage.corps », avec 5 minutes de tolérance. */
export async function saspaySignatureOk(raw: string, sig: string, ts: string, secret: string): Promise<boolean> {
  const t = Number(ts);
  if (!sig || !Number.isFinite(t) || Math.abs(Date.now() / 1000 - t) > 300) return false;
  return same(sig.toLowerCase(), await hmacHex(secret, `${ts}.${raw}`));
}

// ---------- Activation du Premium et reçu ----------
export const PLAN_LABEL: Record<"fr" | "en", Record<Plan, string>> = {
  fr: { day: "Pass 1 jour", week: "Pass 7 jours", month: "Pass 30 jours", quarter: "Pass 3 mois", half: "Pass 6 mois", year: "Pass 1 an" },
  en: { day: "1-day pass", week: "7-day pass", month: "30-day pass", quarter: "3-month pass", half: "6-month pass", year: "1-year pass" },
};
const PROVIDER_LABEL = {
  fr: { stripe: "Carte ou portefeuille (Stripe)", flutterwave: "Mobile money ou carte (Flutterwave)", saspay: "Mobile money (SasPay)",
    manual: "Paiement direct (WhatsApp)" },
  en: { stripe: "Card or wallet (Stripe)", flutterwave: "Mobile money or card (Flutterwave)", saspay: "Mobile money (SasPay)",
    manual: "Direct payment (WhatsApp)" },
};

export const planLabel = (plan: Plan, lang: "fr" | "en") => `Probalis Premium · ${PLAN_LABEL[lang][plan]}`;

export function money(amount: number, currency: string, lang: "fr" | "en"): string {
  const d = CURRENCIES[currency]?.decimals ?? 2;
  try {
    return new Intl.NumberFormat(lang === "en" ? "en-US" : "fr-FR", {
      style: "currency", currency, minimumFractionDigits: d, maximumFractionDigits: d,
    }).format(amount);
  } catch {
    return `${amount} ${currency}`;
  }
}

/** Active le Premium (une seule fois par paiement) puis envoie le reçu. */
export async function finalize(paymentId: string, ref: string): Promise<{ premium_until: string | null } | null> {
  const rows = await rest<{ user_id: string | null; premium_until: string | null; newly_paid: boolean; reward_id: string | null }[]>(
    "POST", "rpc/grant_premium", { p_payment: paymentId, p_ref: ref });
  const g = rows?.[0];
  if (!g) return null;
  if (g.newly_paid && g.user_id) await sendReceipt(paymentId).catch((e) => console.error("reçu", e));
  // Le parrain de l'acheteur reçoit ses analyses offertes (e-mail + notification)
  if (g.reward_id) await notifyRewards([g.reward_id]).catch((e) => console.error("récompense", e));
  return { premium_until: g.premium_until };
}

async function sendReceipt(paymentId: string): Promise<void> {
  const pay = await getPayment(paymentId);
  if (!pay?.user_id) return;
  const profiles = await rest<{ email: string | null; name: string | null; lang: string; premium_until: string | null }[]>(
    "GET", `profiles?id=eq.${pay.user_id}&select=email,name,lang,premium_until`);
  const p = profiles[0];
  if (!p?.email || !p.premium_until) return;
  if (!(await claim(pay.user_id, "receipt", pay.id))) return;
  const lang = p.lang === "en" ? "en" : "fr";
  const ok = await sendEmail("receipt", lang, p.email, {
    name: firstName(p.name, p.email),
    plan: PLAN_LABEL[lang][pay.plan],
    amount: money(Number(pay.amount), pay.currency, lang),
    provider: PROVIDER_LABEL[lang][pay.provider],
    date: fmtDate(pay.paid_at ?? new Date().toISOString(), lang),
    ref: `PB-${pay.id.slice(0, 8).toUpperCase()}`,
    until: fmtDate(p.premium_until, lang),
  }, `receipt-${pay.id}`);
  if (ok) await rest("PATCH", `payments?id=eq.${pay.id}`, { receipt_sent_at: new Date().toISOString() });
  else await unclaim(pay.user_id, "receipt", pay.id);
}
