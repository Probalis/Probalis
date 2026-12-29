-- Vraie appli Android (29/12/2026) : ses téléphones reçoivent les notifications par Firebase. Ils sont gardés dans
-- push_subs avec l'adresse « fcm:<jeton> » (clés web push vides), à côté des abonnements web push (https://…).
alter table public.push_subs drop constraint if exists push_subs_endpoint_check;
alter table public.push_subs add constraint push_subs_endpoint_check
  check ((endpoint ~ '^https://' or endpoint ~ '^fcm:[A-Za-z0-9:_-]{20,}$') and char_length(endpoint) <= 1000);
