-- Cloche par match et alertes des championnats favoris (12/12/2026), envoyées par la fonction « alerts ».
-- À appliquer une fois (supabase db query --remote -f), AVANT de redéployer les fonctions « alerts » et « member » et
-- de mettre le site en ligne : ils lisent ces colonnes. Aucune adresse ni clé dans ce fichier (dépôt public).

alter table public.profiles
  add column if not exists push_leagues boolean not null default true,   -- « Alertes de mes championnats » (Mon compte)
  -- Cloches touchées : « 740000 » (n° ESPN du match, allumée) ou « -740000 » (éteinte alors que l'équipe ou le
  -- championnat est en favori). L'appli garde les 60 dernières.
  add column if not exists match_alerts text[] not null default '{}';

alter table public.profiles drop constraint if exists profiles_match_alerts_check;
alter table public.profiles add constraint profiles_match_alerts_check
  check (cardinality(match_alerts) <= 80 and array_to_string(match_alerts, ',') ~ '^(-?[0-9]{5,12}(,-?[0-9]{5,12})*)?$');

-- Le membre peut modifier ces réglages de son propre profil (la règle « chacun son profil » existe déjà)
grant update (push_leagues, match_alerts) on public.profiles to authenticated;

-- La fonction « alerts » cherche chaque minute les membres par match, par championnat et par équipe
create index if not exists profiles_match_alerts_idx on public.profiles using gin (match_alerts);
create index if not exists profiles_favorite_leagues_idx on public.profiles using gin (favorite_leagues);
