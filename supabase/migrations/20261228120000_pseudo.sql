-- Pseudo et avatar des membres (28/12/2026) : demandés juste après la connexion, pour les futurs concours et
-- classements de pronostics. Le pseudo est unique (sans tenir compte des majuscules) : 3 à 20 caractères,
-- lettres, chiffres, point ou tiret bas. L'avatar est le code d'une des images proposées par l'appli (« a1 »…).
-- À appliquer une fois, avant la mise en ligne du site (supabase db query --linked -f). Peut être relancée sans risque.

alter table public.profiles add column if not exists username text;
alter table public.profiles add column if not exists avatar text;
alter table public.profiles drop constraint if exists profiles_username_check;
alter table public.profiles add constraint profiles_username_check
  check (username is null or username ~ '^[A-Za-z0-9_.]{3,20}$');
alter table public.profiles drop constraint if exists profiles_avatar_check;
alter table public.profiles add constraint profiles_avatar_check check (avatar is null or avatar ~ '^[a-z0-9]{1,8}$');
create unique index if not exists profiles_username_lower on public.profiles (lower(username));

grant update (username, avatar) on public.profiles to authenticated;

-- Le pseudo est-il libre ? (chaque membre ne lit que son propre profil : cette fonction répond sans rien montrer d'autre)
create or replace function public.username_free(p_name text) returns boolean
language sql stable security definer set search_path = '' as $$
  select p_name ~ '^[A-Za-z0-9_.]{3,20}$'
     and not exists (select 1 from public.profiles where lower(username) = lower(p_name) and id <> auth.uid());
$$;
revoke all on function public.username_free(text) from public, anon;
grant execute on function public.username_free(text) to authenticated;
