// Fonction « notify » : le travail du matin, à la main, avec la clé secrète (_shared/notify.ts, morning) :
//  - notification « Les analyses du jour sont prêtes » aux téléphones abonnés (une fois par jour au plus) ;
//  - rappel « Ton Premium se termine » 3 jours avant la fin, puis le dernier jour ;
//  - ménage : cadeaux non ouverts expirés, récompenses du parrainage pas encore annoncées.
// Depuis le 22/12/2026, ce travail est lancé chaque matin par la fonction « alerts » (vers 10 h 05, heure du Cameroun),
// avec les textes de /data/today.json. La tâche GitHub « E-mails du jour », qui appelait cette fonction, est retirée.
import { json, preflight, readJson, same, SUPABASE_URL } from "../_shared/http.ts";
import { morning } from "../_shared/notify.ts";

/** La clé reçue est-elle la clé secrète du projet ? (seule elle peut lire app_secrets) */
async function isServiceKey(k: string): Promise<boolean> {
  if (!k || k.length < 20) return false;
  const env = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") ?? "";
  if (env && same(k, env)) return true;
  const h: Record<string, string> = { apikey: k };
  if (k.startsWith("eyJ")) h.Authorization = `Bearer ${k}`;
  try {
    const r = await fetch(`${SUPABASE_URL}/rest/v1/app_secrets?select=key&limit=1`, { headers: h });
    await r.body?.cancel();
    return r.ok;
  } catch {
    return false;
  }
}

Deno.serve(async (req) => {
  const pre = preflight(req);
  if (pre) return pre;
  if (req.method !== "POST") return json({ error: "method" }, 405);
  const bearer = (req.headers.get("Authorization") ?? "").replace(/^Bearer\s+/i, "");
  const key = req.headers.get("x-probalis-key") || bearer || req.headers.get("apikey") || "";
  if (!(await isServiceKey(key))) return json({ error: "auth" }, 401);
  const body = await readJson(req);
  if (body.action !== "daily") return json({ error: "action" }, 400);
  const day = typeof body.day === "string" && /^\d{4}-\d{2}-\d{2}$/.test(body.day) ? body.day : new Date().toISOString().slice(0, 10);
  try {
    return json({ ok: true, ...(await morning(day, body.messages ?? null)) });
  } catch (e) {
    console.error(e);
    return json({ error: "server" }, 500);
  }
});
