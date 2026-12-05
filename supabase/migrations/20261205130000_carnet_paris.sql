-- Carnet « Mes paris » (05/12/2026) : les coupons que le membre a vraiment joués, gardés dans son compte (tous ses
-- appareils), réglés tout seuls avec les vrais scores (fichier public data/results.json du site, voir build._results_data)
-- et résumés dans son bilan (onglet Ticket → Mon carnet). Rien d'autre que ses propres coupons n'est visible.
-- À appliquer une fois (supabase db query --remote -f). Aucune adresse ni clé dans ce fichier (dépôt public).

create table if not exists public.slips (
  id          uuid primary key default gen_random_uuid(),
  user_id     uuid not null default auth.uid() references auth.users (id) on delete cascade,
  created_at  timestamptz not null default now(),
  -- Paris du coupon, tels que l'appli les montrait : [{id, mid, key, line, sel, p, fair, l, m, h, a, ko, s}]
  legs        jsonb not null,
  odds        numeric(9, 2),   -- cote obtenue chez le bookmaker (facultative)
  stake       numeric(14, 2),  -- mise (facultative), dans la monnaie du membre
  cur         text,            -- monnaie de la mise (XAF, XOF, EUR…)
  res         text,            -- won, lost, void ; vide tant que le coupon n'est pas réglé
  settled_at  timestamptz,
  constraint slips_legs_check check (jsonb_typeof(legs) = 'array' and jsonb_array_length(legs) between 1 and 10
                                     and pg_column_size(legs) <= 12000),
  constraint slips_odds_check check (odds is null or (odds >= 1.01 and odds <= 1000000)),
  constraint slips_stake_check check (stake is null or (stake > 0 and stake <= 1000000000)),
  constraint slips_cur_check check (cur is null or cur ~ '^[A-Z]{3}$'),
  constraint slips_res_check check (res is null or res in ('won', 'lost', 'void'))
);

create index if not exists slips_user_created_idx on public.slips (user_id, created_at desc);

alter table public.slips enable row level security;

drop policy if exists "carnet : lire les siens" on public.slips;
create policy "carnet : lire les siens" on public.slips
  for select to authenticated using ((select auth.uid()) = user_id);

drop policy if exists "carnet : ajouter les siens" on public.slips;
create policy "carnet : ajouter les siens" on public.slips
  for insert to authenticated with check ((select auth.uid()) = user_id);

drop policy if exists "carnet : modifier les siens" on public.slips;
create policy "carnet : modifier les siens" on public.slips
  for update to authenticated using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);

drop policy if exists "carnet : effacer les siens" on public.slips;
create policy "carnet : effacer les siens" on public.slips
  for delete to authenticated using ((select auth.uid()) = user_id);

revoke all on public.slips from anon, authenticated;
grant select, delete on public.slips to authenticated;
grant insert (legs, odds, stake, cur) on public.slips to authenticated;
-- Le règlement (res, settled_at) est fait par l'appli du membre à partir des scores publics
grant update (odds, stake, cur, res, settled_at) on public.slips to authenticated;

-- Au plus 500 coupons par membre : la base ne se remplit pas
create or replace function public.slips_limit() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  if (select count(*) from public.slips where user_id = new.user_id) >= 500 then
    raise exception 'slips_full' using errcode = 'P0001';
  end if;
  return new;
end $$;

revoke all on function public.slips_limit() from public, anon, authenticated;

drop trigger if exists slips_limit on public.slips;
create trigger slips_limit before insert on public.slips
  for each row execute function public.slips_limit();
