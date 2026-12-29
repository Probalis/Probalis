// Notifications de la vraie appli Android (29/12/2026) : envoi par Firebase Cloud Messaging (API HTTP v1).
// Le téléphone est enregistré dans push_subs avec l'adresse « fcm:<jeton> » (au lieu d'une adresse web push).
// Clé : secret Supabase FCM_SERVICE_ACCOUNT = le fichier JSON du compte de service Firebase (collé par le
// propriétaire, jamais dans le dépôt). Sans lui, rien ne part vers les téléphones Android (le reste marche).
import type { Message } from "./webpush.ts";
import { rest } from "./http.ts";

type Account = { project_id: string; client_email: string; private_key: string };
let account: Account | null | undefined;
let access: { token: string; until: number } | null = null;

// Ce qu'on sait du secret quand il est illisible (30/12/2026) : longueur, premier caractère, noms des champs connus
// trouvés. Jamais son contenu.
let shape = "";

/** Lit le secret avec tolérance : espaces, guillemets autour, JSON mis deux fois entre guillemets, texte en base64,
 *  clé privée avec des « \\n » écrits en toutes lettres. */
function parseAccount(raw: string): Account | null {
  const tries: string[] = [];
  let t = raw.trim().replace(/^\uFEFF/, "");
  tries.push(t);
  if (/^['"`]/.test(t) && t.length > 2 && t[0] === t[t.length - 1]) tries.push(t.slice(1, -1));
  if (!t.startsWith("{")) {
    try { tries.push(new TextDecoder().decode(Uint8Array.from(atob(t.replace(/\s+/g, "")), (c) => c.charCodeAt(0)))); } catch { /* pas du base64 */ }
  }
  for (const x of tries) {
    let a: unknown;
    try { a = JSON.parse(x); } catch { continue; }
    if (typeof a === "string") { try { a = JSON.parse(a); } catch { continue; } }
    const o = a as Record<string, unknown>;
    if (o && typeof o === "object") {
      const pk = typeof o.private_key === "string" ? o.private_key.replace(/\\n/g, "\n") : "";
      if (o.project_id && o.client_email && pk.includes("PRIVATE KEY")) {
        return { project_id: String(o.project_id), client_email: String(o.client_email), private_key: pk };
      }
      const known = ["type", "project_id", "private_key_id", "private_key", "client_email", "client_id", "auth_uri",
        "token_uri", "project_info", "client", "configuration_version"];
      shape = `champs trouvés : ${known.filter((k) => k in o).join(", ") || "aucun connu"}`;
      return null;
    }
  }
  shape ||= `pas du JSON (longueur ${t.length}, commence par « ${t.slice(0, 1)} »)`;
  return null;
}

function readAccount(): Account | null {
  if (account !== undefined) return account;
  account = parseAccount(Deno.env.get("FCM_SERVICE_ACCOUNT") ?? "");
  return account;
}

export const fcmReady = () => readAccount() !== null;

const b64u = (b: Uint8Array | string) => {
  const bytes = typeof b === "string" ? new TextEncoder().encode(b) : b;
  let s = "";
  for (const x of bytes) s += String.fromCharCode(x);
  return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
};

/** Jeton d'accès Google (valable 1 h, gardé 50 min) obtenu avec la clé du compte de service. */
async function accessToken(a: Account): Promise<string> {
  if (access && access.until > Date.now()) return access.token;
  const pem = a.private_key.replace(/-----[^-]+-----/g, "").replace(/\s+/g, "");
  const der = Uint8Array.from(atob(pem), (c) => c.charCodeAt(0));
  const key = await crypto.subtle.importKey("pkcs8", der, { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" }, false, ["sign"]);
  const now = Math.floor(Date.now() / 1000);
  const head = b64u(JSON.stringify({ alg: "RS256", typ: "JWT" }));
  const claims = b64u(JSON.stringify({
    iss: a.client_email, scope: "https://www.googleapis.com/auth/firebase.messaging",
    aud: "https://oauth2.googleapis.com/token", iat: now, exp: now + 3600,
  }));
  const sig = new Uint8Array(await crypto.subtle.sign("RSASSA-PKCS1-v1_5", key, new TextEncoder().encode(`${head}.${claims}`)));
  const r = await fetch("https://oauth2.googleapis.com/token", {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({ grant_type: "urn:ietf:params:oauth:grant-type:jwt-bearer", assertion: `${head}.${claims}.${b64u(sig)}` }),
  });
  const j = await r.json().catch(() => ({}));
  if (!r.ok || !j.access_token) throw new Error(`jeton Google refusé (${r.status})`);
  access = { token: j.access_token, until: Date.now() + 50 * 60_000 };
  return access.token;
}

/** Ce que l'appli reçoit (que du texte) : elle construit la notification elle-même (Messaging.java). */
export function fcmData(msg: Message): Record<string, string> {
  const d: Record<string, string> = { title: msg.title, body: msg.body };
  if (msg.url) d.url = msg.url;
  if (msg.tag) d.tag = msg.tag;
  if (msg.lang) d.lang = msg.lang;
  if (msg.icon) d.icon = msg.icon;
  if (msg.badge) d.badge = msg.badge;
  const m = msg.actions?.find((x) => x.action === "mute");
  if (msg.mute && m) {
    d.mute = msg.mute;
    d.mute_title = m.title.slice(0, 40);
  }
  return d;
}

/** Dernière erreur de Firebase (30/12/2026), lisible dans la base (app_secrets « fcm_error ») : code et début de la
 *  réponse de Google, jamais la clé. Sert à comprendre pourquoi un téléphone ne reçoit rien. */
async function noteError(status: number, text: string): Promise<void> {
  await rest("POST", "app_secrets?on_conflict=key",
    [{ key: "fcm_error", value: { at: new Date().toISOString(), status, text: text.slice(0, 300) } }],
    "resolution=merge-duplicates").catch(() => {});
}

/** Envoie à un téléphone Android. gone : jeton qui n'existe plus (appli désinstallée…), à effacer. */
export async function fcmSend(token: string, msg: Message): Promise<{ ok: boolean; status: number; gone: boolean }> {
  const a = readAccount();
  if (!a) {
    await noteError(0, `FCM_SERVICE_ACCOUNT illisible : ${shape || "vide"}`);
    return { ok: false, status: 0, gone: false };
  }
  try {
    const ttl = Math.max(60, Math.round(msg.ttl ?? 24 * 3600));
    const r = await fetch(`https://fcm.googleapis.com/v1/projects/${a.project_id}/messages:send`, {
      method: "POST",
      headers: { Authorization: `Bearer ${await accessToken(a)}`, "Content-Type": "application/json" },
      body: JSON.stringify({
        message: {
          token,
          data: fcmData(msg),
          android: {
            // « high » : livré tout de suite même téléphone en veille (buts, cartons rouges…)
            priority: msg.urgency === "high" ? "HIGH" : "NORMAL",
            ttl: `${ttl}s`,
            ...(msg.tag && /^[A-Za-z0-9_-]{1,32}$/.test(msg.tag) ? { collapse_key: msg.tag } : {}),
          },
        },
      }),
    });
    const text = await r.text();
    const gone = r.status === 404 || (r.status === 400 && /UNREGISTERED|registration token is not a valid/i.test(text));
    if (!r.ok && !gone) {
      console.error("fcm", r.status, text.slice(0, 200));
      await noteError(r.status, text);
    }
    return { ok: r.ok, status: r.status, gone };
  } catch (e) {
    console.error("fcm", e);
    await noteError(0, String((e as Error)?.message ?? e));
    return { ok: false, status: 0, gone: false };
  }
}
