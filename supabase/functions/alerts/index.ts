// Fonction « alerts » : prévient les membres, sur leurs téléphones abonnés aux notifications, des moments clés d'un match :
// 1 h avant (avec le pari le plus sûr pour qui voit les paris), coup d'envoi, buts et penaltys (« Pari validé »), penaltys
// ratés, buts annulés, cartons rouges, mi-temps (où en sont les paris) et fin du match (bilan des paris).
// Qui est prévenu (core.mjs, wants) : cloche du match touchée (profiles.match_alerts), équipe suivie (favorite_teams,
// réglage push_teams), championnat favori (favorite_leagues, réglage push_leagues : tous ses matchs, sans limite).
// Qui voit les paris (core.mjs, sees) : Premium, ou match ouvert avec l'analyse gratuite du jour ou une analyse offerte.
// Modèles des notifications (titres, logo du club avec pastille, petites icônes) : core.mjs, partie « Messages ».
//
// Appelée chaque minute par la base elle-même (pg_cron et pg_net, migration 20261204120000_alertes_equipes.sql), avec
// la clé « alerts_key » rangée dans app_secrets : personne d'autre ne peut la lancer. Quand aucun match n'est à suivre,
// elle note dans app_secrets (« alerts_next ») quand revenir, et la base ne l'appelle pas d'ici là.
// Les matchs : /lk/data/alerts.json de notre site (écrit à chaque construction, lu avec la clé secrète du projet, voir
// probalis/site/guard.js). Le direct : le relais /live/ev/ de notre site (ESPN). Chaque alerte ne part qu'une fois
// (marques « al:… » dans app_secrets, effacées après 3 jours par la base). Le calcul est dans core.mjs (testé avec Node).
//
// Bouton « Couper ce match » d'une notification (Android, ordinateur) : le service worker du site envoie
// { "action": "mute", "endpoint": adresse de l'abonnement du téléphone, "m": n° ESPN du match }. Sans clé : seule la
// connaissance de l'adresse de l'abonnement (secrète, propre à ce téléphone) permet de couper, et seulement pour ce
// téléphone et ce match (marque « al:mute:<match>:<abonnement> », effacée après 3 jours comme les autres).
//
// Carnet « Mes paris » (22/12/2026) : à chaque passage, au plus toutes les 30 minutes (marque « slips_next » dans
// app_secrets), la fonction règle aussi les coupons du carnet encore en attente, avec les scores publiés par le site
// (/data/results.json) et les mêmes règles que l'appli (core.mjs, settleSlips). Avant, seule l'appli du membre les
// réglait, quand il ouvrait « Mon carnet » : un coupon jamais rouvert dans les 21 jours restait en attente pour toujours.
//
// Le matin (22/12/2026) : le premier passage entre 9 h 05 et 13 h UTC (10 h 05 – 14 h au Cameroun) lance aussi, une fois par jour
// (marque « al:morning:<jour> »), le travail du matin (_shared/notify.ts, morning) : notification « Les analyses du jour
// sont prêtes » avec les textes de /data/today.json (écrits par la construction du site), rappel de fin de Premium,
// ménage des cadeaux. Il remplace la tâche GitHub « E-mails du jour » : plus aucun e-mail quotidien.
//
// Essai sans rien envoyer : { "dry": true, "now": "2026-11-29T16:00:00Z" } renvoie les alertes qui partiraient (et, dans
// « book », les coupons du carnet qui seraient réglés, sans rien écrire).
import { json, preflight, readJson, rest, same, SITE_URL } from "../_shared/http.ts";
import { morning, pushSubs } from "../_shared/notify.ts";
import { runTrials } from "../_shared/trials.ts";
import { BOOK_DAYS, BOOK_EVERY, bookResults, espnId, events, liveOf, livePath, message, momentOn, morningDay, nextCheck, pgArray, phase, sees,
  settleSlips, todayTexts, wants } from "./core.mjs";

const SERVICE_KEY = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") ?? "";

// sp : « b » pour le basket (23/12/2026), bd : jour de la liste ESPN (NBA, NCAA)
type Match = { s: string; e: string; l?: string; k: string; h: string; a: string; top: Record<string, string> | null; pk: unknown[];
  sp?: string; bd?: string | null };
type Fan = { id: string; favorite_teams: string[]; favorite_leagues: string[]; match_alerts: string[]; push_teams: boolean;
  push_leagues: boolean; premium_until: string | null; free_day: string | null; free_match: string | null; extra_matches: string[];
  push_moments: string[] | null };
const FAN = "id,favorite_teams,favorite_leagues,match_alerts,push_teams,push_leagues,premium_until,free_day,free_match,extra_matches,push_moments";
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

/** Bouton « Couper ce match » : plus aucune alerte de ce match sur ce téléphone. */
async function mute(body: Record<string, unknown>): Promise<Response> {
  const endpoint = String(body.endpoint ?? "");
  const m = String(body.m ?? "");
  if (!/^\d{5,12}$/.test(m) || !/^(https:\/\/[^\s]{10,1000}|fcm:[A-Za-z0-9:_-]{20,1000})$/.test(endpoint)) return json({ error: "bad" }, 400);
  const sub = (await rest<{ id: number }[]>("GET", `push_subs?endpoint=eq.${encodeURIComponent(endpoint)}&select=id&limit=1`))[0];
  if (!sub) return json({ ok: true, muted: false }); // abonnement inconnu : rien à faire (et rien à apprendre)
  // Au plus 40 matchs coupés à la fois par téléphone (les marques s'effacent après 3 jours) : la base ne se remplit pas
  const already = await rest<unknown[]>("GET", `app_secrets?key=like.${encodeURIComponent(`al:mute:*:${sub.id}`)}&select=key&limit=40`);
  if (already.length >= 40) return json({ ok: true, muted: false });
  await rest("POST", "app_secrets?on_conflict=key", [{ key: `al:mute:${m}:${sub.id}`, value: { at: new Date().toISOString() } }],
    "resolution=ignore-duplicates");
  return json({ ok: true, muted: true });
}

/** Carnet « Mes paris » : règle les coupons en attente avec les scores publiés par le site, au plus toutes les 30 minutes.
 *  Renvoie ce qui a été réglé (null si ce n'était pas l'heure, ou si les scores sont illisibles). */
async function settleBook(now: number, dry: boolean): Promise<Record<string, number> | null> {
  if (!dry) {
    const row = (await rest<{ value: { at?: string } }[]>("GET", "app_secrets?key=eq.slips_next&select=value"))[0];
    if (Date.parse(row?.value?.at ?? "") > now) return null;
    await rest("POST", "app_secrets?on_conflict=key",
      [{ key: "slips_next", value: { at: new Date(now + BOOK_EVERY * 60000).toISOString() } }], "resolution=merge-duplicates");
  }
  const data = await getJson<{ m?: unknown }>(`${SITE_URL}/data/results.json`);
  if (!data || !data.m || typeof data.m !== "object") return null;
  const since = new Date(now - BOOK_DAYS * 86400000).toISOString();
  const slips = await rest<{ id: string; legs: unknown[]; res: string | null }[]>("GET",
    `slips?res=is.null&created_at=gte.${encodeURIComponent(since)}&select=id,legs,res&order=created_at.asc&limit=5000`);
  const todo = settleSlips(slips, bookResults(data));
  const at = new Date(now).toISOString();
  const done: Record<string, number> = { pending: slips.length };
  for (const [res, ids] of Object.entries(todo) as [string, string[]][]) {
    if (!ids.length) continue;
    done[res] = ids.length;
    if (dry) continue;
    for (let i = 0; i < ids.length; i += 100) {
      // « res=is.null » : un résultat donné entre-temps à la main par le membre n'est jamais écrasé
      await rest("PATCH", `slips?id=in.(${ids.slice(i, i + 100).join(",")})&res=is.null`, { res, settled_at: at }, "return=minimal");
    }
  }
  return done;
}

/** Le travail du matin, une fois par jour, au premier passage entre 9 h 05 et 13 h UTC (jamais pendant un essai). */
async function morningTask(now: number, dry: boolean): Promise<Record<string, unknown> | null> {
  const day = morningDay(now);
  if (dry || !day) return null;
  const took = await rest<unknown[]>("POST", "app_secrets?on_conflict=key",
    [{ key: `al:morning:${day}`, value: { at: new Date(now).toISOString() } }], "resolution=ignore-duplicates,return=representation");
  if (!took.length) return null; // déjà fait aujourd'hui
  try {
    const file = await getJson<Record<string, unknown>>(`${SITE_URL}/data/today.json`);
    return { day, ...(await morning(day, todayTexts(file, day))) };
  } catch (e) {
    // Raté : la marque est retirée, le passage suivant réessaie (la notification du jour garde sa propre marque)
    await rest("DELETE", `app_secrets?key=eq.${encodeURIComponent(`al:morning:${day}`)}`).catch(() => {});
    throw e;
  }
}

Deno.serve(async (req) => {
  const pre = preflight(req);
  if (pre) return pre;
  if (req.method !== "POST") return json({ error: "method" }, 405);
  const body = await readJson(req);
  if (body.action === "mute") {
    try {
      return await mute(body);
    } catch (e) {
      console.error("mute", e);
      return json({ error: "server" }, 500);
    }
  }
  try {
    if (!(await allowed(req))) return json({ error: "auth" }, 401);
  } catch (e) {
    console.error(e);
    return json({ error: "server" }, 500);
  }
  const dry = body.dry === true;
  const now = dry && typeof body.now === "string" && !Number.isNaN(Date.parse(body.now)) ? Date.parse(body.now) : Date.now();
  // Carnet d'abord (rapide, au plus toutes les 30 minutes) ; une panne ici n'empêche jamais les alertes
  let book: Record<string, number> | null = null;
  try {
    book = await settleBook(now, dry);
  } catch (e) {
    console.error("carnet", e);
  }
  // Le matin, une fois par jour ; une panne ici n'empêche jamais les alertes
  let am: Record<string, unknown> | null = null;
  try {
    am = await morningTask(now, dry);
  } catch (e) {
    console.error("matin", e);
  }
  // Fin des essais gratuits (rappel la veille, puis demande de paiement), au plus toutes les 10 minutes
  let trials: Record<string, number> | null = null;
  try {
    if (!dry) {
      const row = (await rest<{ value: { at?: string } }[]>("GET", "app_secrets?key=eq.trials_next&select=value"))[0];
      if (!(Date.parse(row?.value?.at ?? "") > now)) {
        await rest("POST", "app_secrets?on_conflict=key",
          [{ key: "trials_next", value: { at: new Date(now + 10 * 60000).toISOString() } }], "resolution=merge-duplicates");
        trials = await runTrials(now);
      }
    }
  } catch (e) {
    console.error("essais", e);
  }
  const reply = (o: Record<string, unknown>) => json({ ...o, ...(book ? { book } : {}), ...(am ? { morning: am } : {}),
    ...(trials && (trials.reminded || trials.charged || trials.failed) ? { trials } : {}) });
  try {
    const data = await getJson<{ matches?: Match[] }>(`${SITE_URL}/lk/data/alerts.json`, { Authorization: `Bearer ${SERVICE_KEY}` });
    const all = Array.isArray(data?.matches) ? data!.matches! : [];
    const active = all.filter((m) => phase(m, now));
    if (!active.length) {
      const next = nextCheck(all, now);
      if (!dry) await setNext(next);
      return reply({ ok: true, matches: all.length, active: 0, next: new Date(next).toISOString() });
    }

    // Les membres à prévenir : équipe suivie, championnat favori ou cloche du match
    const uniq = (xs: (string | null | undefined)[]) => [...new Set(xs.filter((x): x is string => !!x))];
    const ov = (xs: string[]) => encodeURIComponent(pgArray(xs));
    const lgs = uniq(active.map((m) => m.l));
    const bells = uniq(active.map((m) => espnId(m)));
    const lists = await Promise.all([
      `push_teams=is.true&favorite_teams=ov.${ov(uniq(active.flatMap((m) => [m.h, m.a])))}`,
      lgs.length ? `push_leagues=is.true&favorite_leagues=ov.${ov(lgs)}` : "",
      bells.length ? `match_alerts=ov.${ov(bells)}` : "",
    ].map((q) => (q ? rest<Fan[]>("GET", `profiles?${q}&select=${FAN}&limit=20000`) : [])));
    const fans = [...new Map(lists.flat().map((f) => [f.id, f])).values()];
    let watched = active.filter((m) => fans.some((f) => wants(f, m)));
    // Fin du match déjà notée : plus rien à demander au direct (un samedi, des dizaines de matchs suivis : on ménage le
    // nombre de demandes par jour de l'hébergement gratuit)
    const ended = watched.filter((m) => phase(m, now) === "live" && now - Date.parse(m.k) > 100 * 60000 && espnId(m));
    if (ended.length && !dry) {
      const done = new Set((await rest<{ key: string }[]>("GET", `app_secrets?key=in.(${
        ended.map((m) => encodeURIComponent(`"al:${espnId(m)}:ft"`)).join(",")})&select=key`)).map((r) => r.key));
      watched = watched.filter((m) => !done.has(`al:${espnId(m)}:ft`));
    }
    if (!watched.length) return reply({ ok: true, active: active.length, fans: fans.length });
    const subs: Sub[] = [];
    const ids = [...new Set(fans.map((f) => f.id))];
    for (let i = 0; i < ids.length; i += 100) {
      subs.push(...await rest<Sub[]>("GET", `push_subs?user_id=in.(${ids.slice(i, i + 100).join(",")})` +
        "&select=id,user_id,endpoint,p256dh,auth,lang"));
    }
    if (!subs.length) return reply({ ok: true, active: active.length, fans: fans.length, phones: 0 });
    const phones = new Map<string, Sub[]>();
    for (const s of subs) phones.set(s.user_id, [...(phones.get(s.user_id) ?? []), s]);

    // Le direct de chaque match suivi, puis ce qui s'y est passé (basket NBA et NCAA : une seule demande par jour de matchs)
    const asked = new Map<string, Promise<unknown>>();
    const lives = await Promise.all(watched.map(async (m) => {
      const p = phase(m, now) === "live" ? livePath(m) : null;
      if (!p) return null;
      if (!asked.has(p)) asked.set(p, getJson(`${SITE_URL}/live/${p}.json`));
      return liveOf(m, await asked.get(p));
    }));
    const found = watched.flatMap((m, i) => events(m, phase(m, now), lives[i], now)
      .map((e: Record<string, unknown>) => ({ m, e, key: `al:${m.e.split("/")[1] ?? m.s}:${e.key}` })));
    if (!found.length) return reply({ ok: true, active: active.length, watched: watched.length, alerts: 0 });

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
    const todo = found.filter((x) => fresh.has(x.key) && x.e.send);
    if (!todo.length) return reply({ ok: true, active: active.length, watched: watched.length, alerts: found.length, fresh: fresh.size, sent: 0 });

    // Téléphones qui ont coupé un de ces matchs (bouton « Couper ce match »)
    const matchIds = [...new Set(todo.map((x) => x.m.e.split("/")[1]).filter((id) => /^\d{5,12}$/.test(id ?? "")))];
    const muted = new Set<string>();
    const marks = await Promise.all(matchIds.map((id) =>
      rest<{ key: string }[]>("GET", `app_secrets?key=like.${encodeURIComponent(`al:mute:${id}:*`)}&select=key&limit=20000`)));
    for (const r of marks.flat()) muted.add(r.key);

    let sent = 0;
    const preview: unknown[] = [];
    const send = async (x: typeof todo[number]) => {
      const id = espnId(x.m) ?? "";
      // Un envoi par groupe : voit les paris ou non, cloche touchée ou non, et l'équipe suivie (son logo dans la notification)
      const groups = new Map<string, Sub[]>();
      for (const f of fans) {
        const why = wants(f, x.m);
        if (!why) continue;
        if (!momentOn(f, x.e.kind)) continue; // moment coupé par le membre (Mon compte)
        const teams = f.favorite_teams || [];
        const side = teams.includes(x.m.a) && !teams.includes(x.m.h) ? "a" : "h";
        const key = [sees(f, x.m, now) ? 1 : 0, why === "bell" ? 1 : 0, side].join(",");
        const list = (phones.get(f.id) ?? []).filter((s) => !muted.has(`al:mute:${id}:${s.id}`));
        if (list.length) groups.set(key, [...(groups.get(key) ?? []), ...list]);
      }
      for (const [key, list] of groups) {
        const [p, b, side] = key.split(",");
        const msg = (l: string) => message(x.m, x.e, l, p === "1", side, b === "1");
        if (dry) {
          preview.push({ key: x.key, picks: p === "1", bell: b === "1", side, phones: list.length, fr: msg("fr") });
          continue;
        }
        const n = await pushSubs(list, msg).catch((e) => {
          console.error("envoi", x.key, e);
          return 0;
        });
        sent += n;
      }
    };
    // Les matchs en même temps, les moments d'un même match l'un après l'autre (le dernier remplace les précédents)
    await Promise.all(watched.map(async (m) => {
      for (const x of todo) if (x.m === m) await send(x);
    }));
    return reply({ ok: true, active: active.length, watched: watched.length, alerts: found.length, fresh: fresh.size, sent,
      muted: muted.size, ...(dry ? { preview } : {}) });
  } catch (e) {
    console.error(e);
    return json({ error: "server" }, 500);
  }
});
