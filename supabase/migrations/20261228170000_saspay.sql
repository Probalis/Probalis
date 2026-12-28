-- Paiement en ligne par SasPay (28/12/2026) : nouveau moyen de paiement des pass Premium.
alter table public.payments drop constraint if exists payments_provider_check;
alter table public.payments
  add constraint payments_provider_check check (provider in ('stripe', 'flutterwave', 'saspay', 'manual'));
-- Retrouver vite les paiements SasPay en attente (avis de paiement de SasPay)
create index if not exists payments_pending_provider on public.payments (provider, created_at desc) where status = 'pending';

-- Pass 1 jour (28/12/2026) : 500 FCFA, pour les petits budgets
alter table public.payments drop constraint if exists payments_plan_check;
alter table public.payments
  add constraint payments_plan_check check (plan in ('day', 'week', 'month', 'quarter', 'half', 'year'));
alter table public.rewards drop constraint if exists rewards_plan_check;
alter table public.rewards
  add constraint rewards_plan_check check (plan in ('day', 'week', 'month', 'quarter', 'half', 'year'));

-- Essai gratuit (28/12/2026) : une fois par compte, et une fois par numéro mobile money. Le membre donne son moyen de
-- paiement SasPay au début ; à la fin, la demande de paiement du pass part toute seule (fonction alerts, _shared/trials.ts).
alter table public.profiles
  add column if not exists trial_used_at     timestamptz,  -- début de l'essai (jamais deux essais)
  add column if not exists trial_until       timestamptz,  -- fin de l'essai
  add column if not exists trial_method      text check (trial_method in ('momo', 'card')),
  add column if not exists trial_phone       text check (trial_phone ~ '^[0-9]{8,15}$'),  -- avec l'indicatif, sans « + »
  add column if not exists trial_network     text check (trial_network ~ '^[a-z0-9_]{2,30}$'),
  add column if not exists trial_country     text check (trial_country ~ '^[A-Z]{2}$'),
  add column if not exists trial_plan        text check (trial_plan in ('week', 'month', 'quarter', 'half', 'year')), -- forfait choisi pour après l'essai
  add column if not exists trial_reminded_at timestamptz,  -- notification « ton essai finit demain »
  add column if not exists trial_charged_at  timestamptz,  -- demande de paiement envoyée
  add column if not exists trial_cancelled_at timestamptz; -- le membre a arrêté l'essai : pas de demande à la fin
create unique index if not exists profiles_trial_phone on public.profiles (trial_phone) where trial_phone is not null;
create index if not exists profiles_trial_due on public.profiles (trial_until) where trial_until is not null and trial_charged_at is null;

-- Réglages de l'essai et des promotions (modifiés dans Probalis Office, lus par l'appli)
insert into public.settings (key, value)
values ('offers', '{"trial_on": true, "trial_days": 7, "trial_plan": "month", "cards_on": false, "promo_pct": 0, "promo_until": null, "promo_label": ""}')
on conflict (key) do nothing;
