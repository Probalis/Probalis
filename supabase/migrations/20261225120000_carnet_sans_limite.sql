-- Carnet « Mes paris » (25/12/2026) : plus de maximum de 10 paris par coupon, comme le Ticket de l'appli.
-- Reste une taille maximale (200 000 octets, soit plusieurs centaines de paris) : simple garde-fou contre le remplissage
-- volontaire de la base, bien au-delà d'un vrai coupon (un seul pari par match, matchs des 8 prochains jours).
-- 26/12/2026 : un coupon gardé peut être modifié (ajouter ou retirer des matchs, renommer) : le membre peut changer ses paris et le nom.
-- À appliquer une fois, avant la mise en ligne du site (supabase db query --remote -f). Peut être relancée sans risque.

alter table public.slips drop constraint if exists slips_legs_check;
alter table public.slips add constraint slips_legs_check
  check (jsonb_typeof(legs) = 'array' and jsonb_array_length(legs) >= 1 and pg_column_size(legs) <= 200000);

grant update (legs) on public.slips to authenticated;

-- 26/12/2026 : un nom facultatif pour chaque coupon (« Coupon du week-end »), 40 caractères au plus.
alter table public.slips add column if not exists name text;
alter table public.slips drop constraint if exists slips_name_check;
alter table public.slips add constraint slips_name_check check (name is null or (char_length(name) >= 1 and char_length(name) <= 40));
grant insert (name) on public.slips to authenticated;
grant update (name) on public.slips to authenticated;
