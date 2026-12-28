// Fin des essais gratuits (28/12/2026), lancée par la fonction alerts au plus toutes les 10 minutes.
// 1) La veille de la fin : notification « ton essai finit demain » avec le prix et le moyen de paiement.
// 2) À la fin : demande de paiement du pass (offers.trial_plan, promotion comprise).
//    - mobile money : envoyée directement sur le téléphone du membre (SasPay softpay), il valide avec son code ;
//    - carte : SasPay ne garde pas les cartes, on envoie un lien vers la page de paiement (notification + e-mail).
//    Le Premium s'active quand SasPay confirme (avis de paiement → payment-webhook). Sans paiement, il s'arrête.
// Un essai arrêté par le membre (trial_cancelled_at) ne reçoit ni demande ni rappel de paiement.
import { sendRaw } from "./email.ts";
import { rest, SITE_URL } from "./http.ts";
import { pushUser } from "./notify.ts";
import { getOffers, money, offer, type Payment, PLAN_LABEL, planLabel, promoPct, saspayCheckout, saspayReady,
  saspaySoftpay } from "./payments.ts";

type T = { id: string; email: string | null; name: string | null; username: string | null; lang: string; trial_until: string;
  trial_method: string | null; trial_used_at: string; trial_plan: string | null; trial_phone: string | null; trial_network: string | null; trial_country: string | null };
const COLS = "id,email,name,username,lang,trial_used_at,trial_plan,trial_until,trial_method,trial_phone,trial_network,trial_country";
const masked = (p: string | null) => (p ? `+${p.slice(0, -4).replace(/\d(?=\d{2})/g, "•")}${p.slice(-4)}` : "");

export async function runTrials(now: number): Promise<Record<string, number>> {
  const out = { reminded: 0, charged: 0, failed: 0 };
  if (!saspayReady()) return out;
  const o = await getOffers();
  const pct = promoPct(o, now);
  const iso = (t: number) => encodeURIComponent(new Date(t).toISOString());

  // 1) Rappel, entre 26 h et 0 h avant la fin
  const soon = await rest<T[]>("GET", `profiles?trial_until=gt.${iso(now)}&trial_until=lte.${iso(now + 26 * 3600e3)}` +
    `&trial_reminded_at=is.null&trial_cancelled_at=is.null&trial_charged_at=is.null&select=${COLS}&limit=200`);
  for (const t of soon) {
    const l = t.lang === "en" ? "en" : "fr";
    const of = offer(t.trial_plan || o.trial_plan, t.trial_country ?? "", l, pct);
    const price = of ? money(of.amount, of.currency, l) : "";
    const how = t.trial_method === "momo"
      ? (l === "fr" ? `une demande de paiement de ${price} arrivera sur ton téléphone (${masked(t.trial_phone)}) : tape ton code secret pour continuer.`
        : `a ${price} payment request will reach your phone (${masked(t.trial_phone)}): enter your PIN to continue.`)
      : (l === "fr" ? `tu recevras un lien pour payer ${price} par carte.` : `you'll get a link to pay ${price} by card.`);
    await pushUser(t.id, () => ({
      title: l === "fr" ? "Ton essai Premium finit demain" : "Your Premium trial ends tomorrow",
      body: (l === "fr" ? `Demain, ${how} Pour arrêter, touche « Arrêter l'essai » dans Premium.`
        : `Tomorrow, ${how} To stop, tap "Stop the trial" in Premium.`),
      url: `/${l}/premium.html`, tag: "trial",
    })).catch((e) => console.error("essai rappel", t.id, e));
    await rest("PATCH", `profiles?id=eq.${t.id}`, { trial_reminded_at: new Date(now).toISOString() });
    out.reminded++;
  }

  // 2) Demande de paiement, à la fin de l'essai (au plus 3 jours après, pour ne pas surprendre un ancien essai)
  const due = await rest<T[]>("GET", `profiles?trial_until=lte.${iso(now)}&trial_until=gt.${iso(now - 3 * 86400e3)}` +
    `&trial_charged_at=is.null&trial_cancelled_at=is.null&select=${COLS}&limit=50`);
  for (const t of due) {
    const l = t.lang === "en" ? "en" : "fr";
    // Marque posée d'abord : jamais deux demandes, même si la suite échoue
    const took = await rest<unknown[]>("PATCH", `profiles?id=eq.${t.id}&trial_charged_at=is.null`,
      { trial_charged_at: new Date(now).toISOString() }, "return=representation");
    if (!took.length) continue;
    // Pass déjà payé pendant l'essai : rien à demander
    const paid = await rest<unknown[]>("GET", `payments?user_id=eq.${t.id}&status=eq.paid&paid_at=gte.${encodeURIComponent(t.trial_used_at)}&select=id&limit=1`);
    if (paid.length) continue;
    const of = offer(t.trial_plan || o.trial_plan, t.trial_country ?? "", l, pct);
    if (!of || of.provider !== "saspay") { out.failed++; continue; }
    try {
      const pay = (await rest<Payment[]>("POST", "payments", {
        user_id: t.id, provider: "saspay", plan: of.plan, days: of.days, currency: of.currency, amount: of.amount,
        country: t.trial_country, lang: l,
      }, "return=representation"))[0];
      const label = planLabel(of.plan, l);
      const price = money(of.amount, of.currency, l);
      if (t.trial_method === "momo" && t.trial_phone && t.trial_network) {
        await saspaySoftpay(pay, { email: t.email ?? "", name: t.name || t.username || "", phone: t.trial_phone,
          network: t.trial_network, country: t.trial_country ?? "" }, label);
        await pushUser(t.id, () => ({
          title: l === "fr" ? "Valide ton paiement Premium" : "Confirm your Premium payment",
          body: l === "fr" ? `Ton essai est fini. Une demande de ${price} (${PLAN_LABEL.fr[of.plan]}) est sur ton téléphone : tape ton code secret pour garder le Premium.`
            : `Your trial is over. A ${price} request (${PLAN_LABEL.en[of.plan]}) is on your phone: enter your PIN to keep Premium.`,
          url: `/${l}/premium.html`, tag: "trial",
        })).catch(() => 0);
      } else {
        const url = await saspayCheckout(pay, t.email ?? "", t.name || t.username || "", label, t.trial_country ?? "");
        await pushUser(t.id, () => ({
          title: l === "fr" ? "Ton essai Premium est fini" : "Your Premium trial is over",
          body: l === "fr" ? `Garde le Premium : ${price} (${PLAN_LABEL.fr[of.plan]}), par carte ou mobile money.`
            : `Keep Premium: ${price} (${PLAN_LABEL.en[of.plan]}), by card or mobile money.`,
          url, tag: "trial",
        })).catch(() => 0);
        if (t.email) {
          const fr = l === "fr";
          await sendRaw({
            to: t.email,
            subject: fr ? "Ton essai Premium est fini" : "Your Premium trial is over",
            html: `<p>${fr ? "Bonjour" : "Hi"},</p><p>${fr ? `Ton essai gratuit de Probalis Premium est terminé. Pour continuer : ${price} (${PLAN_LABEL.fr[of.plan]}).`
              : `Your free Probalis Premium trial has ended. To continue: ${price} (${PLAN_LABEL.en[of.plan]}).`}</p>` +
              `<p><a href="${url}"><b>${fr ? "Payer et garder le Premium" : "Pay and keep Premium"}</b></a></p>` +
              `<p style="color:#666">${fr ? "Sans paiement, ton compte repasse simplement en gratuit." : "Without payment, your account simply goes back to free."}</p>`,
            text: `${url}`,
          }, `trial-${pay.id}`).catch(() => false);
        }
      }
      out.charged++;
    } catch (e) {
      console.error("essai paiement", t.id, e);
      out.failed++;
    }
  }
  return out;
}
