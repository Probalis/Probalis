// Connexion par e-mail et mot de passe (28/12/2026), sans e-mail de confirmation à attendre.
//  - POST {action: "signup", email, password, name, lang} : crée le compte (déjà confirmé) ; le site se connecte
//    ensuite lui-même avec signInWithPassword. Erreurs : "email", "password", "exists", "rate".
//  - POST {action: "reset", email, lang} : envoie le lien « Choisir un nouveau mot de passe » (par la Gmail de
//    Probalis). Répond toujours ok, que l'adresse ait un compte ou non (on ne dit pas qui est inscrit).
// Le lien mène à /fr/compte.html?mdp=<jeton> ; le site l'échange contre une connexion (verifyOtp) puis
// demande le nouveau mot de passe.
import { authAdmin, json, lang, preflight, readJson, SITE_URL } from "../_shared/http.ts";
import { sendRaw } from "../_shared/email.ts";

const EMAIL = /^[^\s@]{1,64}@[^\s@]{1,190}\.[^\s@]{2,24}$/;

// Garde-fou simple contre les robots : 8 demandes par adresse IP toutes les 10 minutes (par instance).
const hits = new Map<string, number[]>();
function tooMany(key: string, max = 8, windowMs = 600_000): boolean {
  const now = Date.now();
  const list = (hits.get(key) ?? []).filter((t) => now - t < windowMs);
  list.push(now);
  hits.set(key, list);
  if (hits.size > 5000) hits.clear();
  return list.length > max;
}

const TXT = {
  fr: {
    subject: "Probalis : choisis un nouveau mot de passe",
    hello: "Bonjour,",
    body: "Tu as demandé à changer le mot de passe de ton compte Probalis. Touche le bouton ci-dessous pour en choisir un nouveau. Le lien marche pendant 1 heure.",
    btn: "Choisir un nouveau mot de passe",
    ignore: "Tu n'as rien demandé ? Ne fais rien : ton mot de passe ne change pas.",
  },
  en: {
    subject: "Probalis: choose a new password",
    hello: "Hello,",
    body: "You asked to change the password of your Probalis account. Tap the button below to choose a new one. The link works for 1 hour.",
    btn: "Choose a new password",
    ignore: "Didn't ask for this? Do nothing: your password stays the same.",
  },
};

function resetMail(to: string, l: "fr" | "en", link: string) {
  const t = TXT[l];
  const html = `<!doctype html><html><body style="margin:0;background:#f4f5f7;font-family:Arial,Helvetica,sans-serif;color:#15181c">
<div style="max-width:480px;margin:0 auto;padding:32px 20px">
<p style="font-size:20px;font-weight:700;margin:0 0 24px">Probalis</p>
<div style="background:#fff;border-radius:14px;padding:24px">
<p style="margin:0 0 12px">${t.hello}</p>
<p style="margin:0 0 22px;line-height:1.5">${t.body}</p>
<p style="margin:0 0 22px"><a href="${link}" style="display:inline-block;background:#15181c;color:#fff;text-decoration:none;padding:13px 20px;border-radius:10px;font-weight:700">${t.btn}</a></p>
<p style="margin:0;color:#6b7280;font-size:13px;line-height:1.5">${t.ignore}</p>
</div></div></body></html>`;
  const text = `${t.hello}\n\n${t.body}\n\n${link}\n\n${t.ignore}`;
  return { to, subject: t.subject, html, text };
}

Deno.serve(async (req) => {
  const pre = preflight(req);
  if (pre) return pre;
  if (req.method !== "POST") return json({ error: "method" }, 405);
  const body = await readJson(req);
  const action = String(body.action ?? "");
  const email = String(body.email ?? "").trim().toLowerCase();
  const l = lang(body.lang);
  const ip = (req.headers.get("x-forwarded-for") ?? "").split(",")[0].trim() || "?";
  if (tooMany(`${action}:${ip}`)) return json({ error: "rate" }, 429);
  if (!EMAIL.test(email)) return json({ error: "email" }, 400);

  if (action === "signup") {
    const password = String(body.password ?? "");
    if (password.length < 8 || password.length > 72) return json({ error: "password" }, 400);
    const name = String(body.name ?? "").trim().slice(0, 40) || email.split("@")[0];
    const r = await authAdmin("POST", "users", { email, password, email_confirm: true, user_metadata: { full_name: name } });
    if (r.status === 200 || r.status === 201) return json({ ok: true });
    const msg = JSON.stringify(r.data ?? "").toLowerCase();
    if (r.status === 422 || msg.includes("already") || msg.includes("exists")) return json({ error: "exists" }, 409);
    if (msg.includes("password")) return json({ error: "password" }, 400);
    console.error("Création du compte refusée", r.status, msg.slice(0, 300));
    return json({ error: "server" }, 500);
  }

  if (action === "reset") {
    if (tooMany(`reset-mail:${email}`, 3, 3_600_000)) return json({ ok: true });
    const r = await authAdmin("POST", "generate_link", { type: "recovery", email });
    const tok = r.data?.hashed_token ?? r.data?.properties?.hashed_token;
    if (r.status === 200 && tok && SITE_URL) {
      const link = `${SITE_URL}/${l}/compte.html?mdp=${encodeURIComponent(tok)}`;
      const ok = await sendRaw(resetMail(email, l, link), `reset-${tok.slice(0, 24)}`);
      if (!ok) console.error("E-mail « mot de passe oublié » non envoyé");
    }
    return json({ ok: true });
  }

  return json({ error: "action" }, 400);
});
