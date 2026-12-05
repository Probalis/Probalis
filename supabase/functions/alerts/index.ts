// Fonction « alerts » : prévient les membres qui suivent une équipe, sur leurs téléphones abonnés aux notifications :
// 1 h avant le match (avec le pari le plus sûr en Premium), coup d'envoi, buts (« déjà validé » en Premium), cartons
// rouges et fin du match (bilan des paris du match en Premium). Réglage « Alertes de mes équipes » dans Mon compte
// (colonne profiles.push_teams).
//
// Appelée chaque minute par la base elle-même (pg_cron et pg_net, migration 20261204120000_alertes_equipes.sql), avec
// la clé « alerts_key » rangée dans app_secrets : personne d'autre ne peut la lancer. Quand aucun match n'est à suivre,
// elle note dans app_secrets (« alerts_next ») quand revenir, et la base ne l'appelle pas d'ici là.
// Les matchs : /lk/data/alerts.json de notre site (écrit à chaque construction, lu avec la clé secrète du projet, voir
// probalis/site/guard.js). Le direct : le relais /live/ev/ de notre site (ESPN). Chaque alerte ne part qu'une fois
// (marques « al:… » dans app_secrets, effacées après 3 jours par la base). Le calcul est dans core.mjs (testé avec Node).
//
// Essai sans rien envoyer : { "dry": true, "now": "2026-11-29T16:00:00Z" } renvoie les alertes qui partiraient.
import { json, readJson, rest, same, SITE_URL } from "../_shared/http.ts";
import { pushSubs } from "../_shared/notify.ts";
import { events, follows, isPremium, message, nextCheck, pgArray, phase } from "./core.mjs";

const SERVICE_KEY = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") ?? "";

type Match = { s: string; e: string; k: string; h: string; a: string; top: Record<string, string> | null; pk: unknown[] };
type Fan = { id: string; favorite_teams: string[]; premium_until: string | null };
type Sub = { id: number; user_id: string; endpoint: string; p256dh: string; auth: string; lang: string };

async function allowed(req: Request): Promise<boolean> {
  const k = req.headers.get("x-probalis-key") ?? "";
  if (k.length < 20) return false;
  if (SERVICE_KEY && same(k, SERVICE_KEY)) return true;
  const row = (await rest<{ value: { k?: string } }[]>("GET", "app_secrets?key=eq.alerts_key&select=value"))[0];
  return !!row?.value?.k && same(k, row.value.k);
}

async function getJson<T>(url: string, headers: Record<string, string> = {}): Promise<T | null> {
  try {
    const r = await fetch(url, { headers: { Accept: "application/json", ...headers } });
    if (!r.ok) {
      await r.body?.cancel();
      return null;
    }
    return (await r.json()) as T;
  } catch {
    return null;
  }
}

const setNext = (at: number) =>
  rest("POST", "app_secrets?on_conflict=key", [{ key: "alerts_next", value: { at: new Date(at).toISOString() } }],
    "resolution=merge-duplicates").catch((e) => console.error("alerts_next", e));

Deno.serve(async (req) => {
  if (req.method !== "POST") return json({ error: "method" }, 405);
  try {
    if (!(await allowed(req))) return json({ error: "auth" }, 401);
  } catch (e) {
    console.error(e);
    return json({ error: "server" }, 500);
  }
  const body = await readJson(req);
  const dry = body.dry === true;
  const now = dry && typeof body.now === "string" && !Number.isNaN(Date.parse(body.now)) ? Date.parse(body.now) : Date.now();
  try {
    const data = await getJson<{ matches?: Match[] }>(`${SITE_URL}/lk/data/alerts.json`, { Authorization: `Bearer ${SERVICE_KEY}` });
    const all = Array.isArray(data?.matches) ? data!.matches! : [];
    const active = all.filter((m) => phase(m, now));
    if (!active.length) {
      const next = nextCheck(all, now);
      if (!dry) await setNext(next);
      return json({ ok: true, matches: all.length, active: 0, next: new Date(next).toISOString() });
    }

    // Les membres qui suivent une de ces équipes, alertes allumées
    const teams = [...new Set(active.flatMap((m) => [m.h, m.a]))];
    const fans = await rest<Fan[]>("GET", `profiles?push_teams=is.true&favorite_teams=ov.${encodeURIComponent(pgArray(teams))}` +
      "&select=id,favorite_teams,premium_until&limit=20000");
    const watched = active.filter((m) => fans.some((f) => follows(f, m)));
    if (!watched.length) return json({ ok: true, active: active.length, fans: 0 });
    const subs: Sub[] = [];
    const ids = [...new Set(fans.map((f) => f.id))];
    for (let i = 0; i < ids.length; i += 100) {
      subs.push(...await rest<Sub[]>("GET", `push_subs?user_id=in.(${ids.slice(i, i + 100).join(",")})` +
        "&select=id,user_id,endpoint,p256dh,auth,lang"));
    }
    if (!subs.length) return json({ ok: true, active: active.length, fans: fans.length, phones: 0 });
    const phones = new Map<string, Sub[]>();
    for (const s of subs) phones.set(s.user_id, [...(phones.get(s.user_id) ?? []), s]);

    // Le direct de chaque match suivi, puis ce qui s'y est passé
    const lives = await Promise.all(watched.map((m) =>
      phase(m, now) === "live" && /^[a-z0-9._]{3,24}\/\d{5,12}$/.test(m.e) ? getJson(`${SITE_URL}/live/ev/${m.e}.json`) : null));
    const found = watched.flatMap((m, i) => events(m, phase(m, now), lives[i], now)
      .map((e: Record<string, unknown>) => ({ m, e, key: `al:${m.e.split("/")[1] ?? m.s}:${e.key}` })));
    if (!found.length) return json({ ok: true, active: active.length, watched: watched.length, alerts: 0 });

    // Marques : seules les alertes jamais vues reviennent de la base (deux passages en même temps n'envoient rien deux fois)
    let fresh: Set<string>;
    if (dry) {
      const seen = await rest<{ key: string }[]>("GET", `app_secrets?key=in.(${found.map((x) => encodeURIComponent(`"${x.key}"`)).join(",")})&select=key`);
      const old = new Set(seen.map((r) => r.key));
      fresh = new Set(found.map((x) => x.key).filter((k) => !old.has(k)));
    } else {
      const at = new Date(now).toISOString();
      const rows = await rest<{ key: string }[]>("POST", "app_secrets?on_conflict=key&select=key",
        found.map((x) => ({ key: x.key, value: { at } })), "resolution=ignore-duplicates,return=representation");
      fresh = new Set(rows.map((r) => r.key));
    }

    let sent = 0;
    const preview: unknown[] = [];
    for (const x of found) {
      if (!fresh.has(x.key) || !x.e.send) continue;
      const mine = fans.filter((f) => follows(f, x.m));
      for (const prem of [false, true]) {
        const list = mine.filter((f) => isPremium(f, now) === prem).flatMap((f) => phones.get(f.id) ?? []);
        if (!list.length) continue;
        if (dry) {
          preview.push({ key: x.key, premium: prem, phones: list.length, fr: message(x.m, x.e, "fr", prem) });
          continue;
        }
        sent += await pushSubs(list, (l) => message(x.m, x.e, l, prem)).catch((e) => {
          console.error("envoi", x.key, e);
          return 0;
        });
      }
    }
    return json({ ok: true, active: active.length, watched: watched.length, alerts: found.length, fresh: fresh.size, sent,
      ...(dry ? { preview } : {}) });
  } catch (e) {
    console.error(e);
    return json({ error: "server" }, 500);
  }
});
