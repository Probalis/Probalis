-- Mise à niveau 5 (04/12/2026) : alertes des équipes suivies (1 h avant le match, coup d'envoi, buts, cartons rouges,
-- fin du match), envoyées par la fonction « alerts » aux téléphones abonnés aux notifications.
-- À appliquer une fois (supabase db query --remote -f), puis donner l'adresse de la fonction (voir docs/07, partie 8).
-- Aucune adresse ni clé dans ce fichier (dépôt public) : la clé est tirée au hasard ici même, dans la base.

-- ---------- Réglage du membre ----------
alter table public.profiles
  add column if not exists push_teams boolean not null default true; -- « Alertes de mes équipes » (Mon compte)

-- Le membre peut modifier ce réglage de son propre profil (la règle « chacun son profil » existe déjà)
grant update (push_teams) on public.profiles to authenticated;

-- ---------- Clé d'appel de la fonction ----------
-- Seules la base et la fonction la connaissent (app_secrets n'est lisible par personne d'autre)
insert into public.app_secrets (key, value)
values ('alerts_key', jsonb_build_object('k', replace(gen_random_uuid()::text || gen_random_uuid()::text, '-', '')))
on conflict (key) do nothing;

-- ---------- Horloge : chaque minute, la base appelle la fonction ----------
create extension if not exists pg_cron with schema pg_catalog;
create extension if not exists pg_net with schema extensions;

-- Appelle la fonction « alerts » (adresse dans app_secrets « alerts_url »), sauf si elle a dit de revenir plus tard
-- (« alerts_next » : aucun match à suivre d'ici là). Une fois par heure, efface les marques des alertes de plus de 3 jours.
create or replace function public.alerts_tick() returns void
language plpgsql security definer set search_path = '' as $$
declare
  u text;
  k text;
  nxt timestamptz;
begin
  if extract(minute from now()) = 7 then
    delete from public.app_secrets where key like 'al:%' and created_at < now() - interval '3 days';
  end if;
  select value->>'u' into u from public.app_secrets where key = 'alerts_url';
  select value->>'k' into k from public.app_secrets where key = 'alerts_key';
  if u is null or k is null or u !~ '^https://' then
    return;
  end if;
  select (value->>'at')::timestamptz into nxt from public.app_secrets where key = 'alerts_next';
  if nxt is not null and nxt > now() then
    return;
  end if;
  perform net.http_post(
    url := u,
    body := '{}'::jsonb,
    headers := jsonb_build_object('Content-Type', 'application/json', 'x-probalis-key', k),
    timeout_milliseconds := 55000
  );
end;
$$;

revoke all on function public.alerts_tick() from public, anon, authenticated;

select cron.schedule('probalis-alertes', '* * * * *', $$select public.alerts_tick()$$);
