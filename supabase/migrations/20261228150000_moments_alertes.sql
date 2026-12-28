-- Alertes en direct : le membre choisit quels moments le préviennent (28/12/2026).
-- null = tous les moments (comme avant). Sinon une liste parmi : pre (1 h avant), ko (coup d'envoi), goal (buts et
-- penaltys), red (cartons rouges), ht (mi-temps), ft (fin du match).
alter table public.profiles add column if not exists push_moments text[];
alter table public.profiles drop constraint if exists profiles_push_moments_ok;
alter table public.profiles add constraint profiles_push_moments_ok
  check (push_moments is null or push_moments <@ array['pre','ko','goal','red','ht','ft']::text[]);
grant update (push_moments) on public.profiles to authenticated;
