(function () {
  'use strict';
  var doc = document;
  var win = window;
  var root = doc.documentElement;
  var lang = root.lang || 'fr';
  var T = {};
  var CFG = {};
  try { T = JSON.parse(doc.getElementById('pb-i18n').textContent); } catch (e) {}
  try { CFG = JSON.parse(doc.getElementById('pb-config').textContent); } catch (e) {}
  var $$ = function (sel, el) { return Array.prototype.slice.call((el || doc).querySelectorAll(sel)); };
  var fmt = function (s, o) { return String(s || '').replace(/\{(\w+)\}/g, function (_, k) { return o[k]; }); };
  var cap = function (s) { return s ? s.charAt(0).toUpperCase() + s.slice(1) : s; };
  var noop = function () {};
  var store = function (area) {
    return {
      get: function (k) { try { return win[area].getItem(k); } catch (e) { return null; } },
      set: function (k, v) { try { win[area].setItem(k, v); } catch (e) {} },
      del: function (k) { try { win[area].removeItem(k); } catch (e) {} }
    };
  };
  var local = store('localStorage');
  var session = store('sessionStorage');
  var reduced = win.matchMedia ? win.matchMedia('(prefers-reduced-motion: reduce)') : { matches: false };
  var loc = lang === 'fr' ? 'fr-FR' : 'en-GB';
  var F = {
    time: new Intl.DateTimeFormat(loc, { hour: '2-digit', minute: '2-digit' }),
    short: new Intl.DateTimeFormat(loc, { weekday: 'short', day: 'numeric' }),
    med: new Intl.DateTimeFormat(loc, { weekday: 'short', day: 'numeric', month: 'short' }),
    long: new Intl.DateTimeFormat(loc, { weekday: 'long', day: 'numeric', month: 'long' }),
    wd: new Intl.DateTimeFormat(loc, { weekday: 'short' }),
    dt: new Intl.DateTimeFormat(loc, { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }),
    date: new Intl.DateTimeFormat(loc, { day: 'numeric', month: 'long', year: 'numeric' })
  };

  // ---------- Petits messages ----------
  var toasted = null;
  var toast = function (msg) {
    if (toasted) toasted.hidden = true;  // un seul message à la fois : le nouveau remplace l'ancien
    var el = toasted = doc.createElement('div');
    el.className = 'toast';
    el.setAttribute('role', 'status');
    el.textContent = msg;
    doc.body.appendChild(el);
    // Un message long reste plus longtemps (le temps de le lire), 6 s au plus
    setTimeout(function () { el.remove(); }, Math.min(6000, Math.max(2600, String(msg).length * 45)));
  };
  var live = doc.createElement('div');
  live.className = 'sr-only';
  live.setAttribute('aria-live', 'polite');
  doc.body.appendChild(live);

  // ---------- Thème clair / sombre (mémorisé sur l'appareil) ----------
  var media = win.matchMedia ? win.matchMedia('(prefers-color-scheme: dark)') : null;
  var isDark = function () { return root.dataset.theme ? root.dataset.theme === 'dark' : !!(media && media.matches); };
  var syncThemeColor = function () {
    var c = isDark() ? '#071426' : '#F3F5F8';
    $$('meta[name="theme-color"]').forEach(function (m) { m.setAttribute('content', c); });
    // Vraie appli Android : les barres du téléphone prennent la couleur du thème
    if (win.ProbalisAndroid) { try { win.ProbalisAndroid.bars(c); } catch (e) {} }
  };
  if (root.dataset.theme) syncThemeColor();
  doc.addEventListener('click', function (e) {
    if (!e.target.closest('.theme')) return;
    root.dataset.theme = isDark() ? 'light' : 'dark';
    local.set('theme', root.dataset.theme);
    syncThemeColor();
  });

  // ---------- Barre de progression (comme YouTube) ----------
  // Elle suit le téléchargement réel de la page quand le serveur annonce sa taille, sinon elle avance
  // doucement à chaque morceau reçu. Elle ne recule jamais.
  var progress = (function () {
    var el, bar, val = 0, timer, hideT;
    var ensure = function () {
      if (el) return;
      el = doc.createElement('div');
      el.className = 'pb-progress';
      el.setAttribute('aria-hidden', 'true');
      bar = doc.createElement('i');
      el.appendChild(bar);
      doc.body.appendChild(el);
    };
    var set = function (v) {
      val = Math.max(val, Math.min(v, 0.994));
      bar.style.width = (val * 100).toFixed(1) + '%';
    };
    return {
      start: function () {
        ensure();
        clearTimeout(hideT);
        clearInterval(timer);
        val = 0;
        el.className = 'pb-progress on';
        bar.style.transition = 'none';
        bar.style.width = '0';
        void bar.offsetWidth;
        bar.style.transition = '';
        set(0.08);
        timer = setInterval(function () { set(val + (0.82 - val) * 0.045); }, 260);
      },
      data: function (ratio) { if (!el) return; if (ratio == null) set(val + (0.9 - val) * 0.12); else set(0.1 + 0.85 * Math.min(ratio, 1)); },
      done: function (failed) {
        if (!el) return;
        clearInterval(timer);
        val = 1;
        bar.style.width = '100%';
        if (failed) el.className = 'pb-progress on fail';
        hideT = setTimeout(function () { el.className = 'pb-progress'; }, failed ? 600 : 260);
      }
    };
  })();

  // ---------- Connexion lente ou coupée ----------
  var conn = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
  var slowNet = function () { return !!conn && (!!conn.saveData || /(^|-)2g$/.test(conn.effectiveType || '')); };
  var goodNet = function () {
    if (root.classList.contains('lite') || (navigator.onLine === false)) return false;
    return !conn || (!conn.saveData && (!conn.effectiveType || conn.effectiveType === '4g'));
  };
  var netbar = (function () {
    var el, txt, hideT;
    var icons = {
      slow: '<svg class="ic" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M5 19v-3M10 19v-6M15 19V9" /><path d="M20 19V5" opacity=".35"/></svg>',
      offline: '<svg class="ic" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M3 3l18 18M8.5 16.5a5 5 0 0 1 7 0M5 12.5a10 10 0 0 1 4-2.4M19 12.5a10 10 0 0 0-2.3-1.7M2 8.8a14.5 14.5 0 0 1 4.2-2.6M22 8.8a14.6 14.6 0 0 0-10-3.8M12 20h.01"/></svg>',
      ok: '<svg class="ic" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m5 12 5 5 9-10"/></svg>'
    };
    var show = function (kind, msg, ms) {
      if (!el) {
        el = doc.createElement('div');
        el.className = 'netbar';
        el.setAttribute('role', 'status');
        el.innerHTML = '<span class="nb-ic"></span><span class="nb-txt"></span><button type="button"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg></button>';
        el.querySelector('button').setAttribute('aria-label', T.net_close || 'OK');
        el.querySelector('button').addEventListener('click', hide);
        txt = el.querySelector('.nb-txt');
        doc.body.appendChild(el);
      }
      clearTimeout(hideT);
      el.querySelector('.nb-ic').innerHTML = icons[kind];
      txt.textContent = msg;
      el.classList.toggle('ok', kind === 'ok');
      void el.offsetWidth;
      el.classList.add('on');
      if (ms) hideT = setTimeout(hide, ms);
    };
    var hide = function () { if (el) el.classList.remove('on'); };
    // L'appli ne marche pas hors connexion : un écran couvre la page tant qu'Internet manque
    var screen = null;
    // Vraie vérification : le téléphone peut se dire « en ligne » sans Internet (Wi-Fi sans accès)
    var check = function () {
      if (navigator.onLine === false || !win.fetch) return Promise.resolve(navigator.onLine !== false);
      return fetch('/manifest.webmanifest?ping=' + Date.now(), { method: 'HEAD', cache: 'no-store' })
        .then(function (r) { return r.ok; }, function () { return false; });
    };
    var offline = function () {
      hide();
      if (!screen) {
        screen = doc.createElement('div');
        screen.className = 'offline-screen';
        screen.setAttribute('role', 'alertdialog');
        screen.setAttribute('aria-modal', 'true');
        screen.setAttribute('aria-labelledby', 'off-title');
        screen.innerHTML = '<div class="off-card"><span class="off-ic">' + icons.offline.replace(/width="18" height="18"/, 'width="30" height="30"') +
          '</span><h2 id="off-title"></h2><p></p><button type="button" class="btn"></button><small></small></div>';
        screen.querySelector('h2').textContent = T.off_title || 'Offline';
        screen.querySelector('p').textContent = T.off_text || '';
        screen.querySelector('small').textContent = T.off_wait || '';
        var b = screen.querySelector('button');
        b.textContent = T.off_retry || 'Retry';
        b.addEventListener('click', function () { b.disabled = true; check().then(function (ok) { b.disabled = false; if (ok) online(); }); });
      }
      if (!screen.isConnected) doc.body.appendChild(screen);
      root.classList.add('is-offline');
      screen.querySelector('button').focus({ preventScroll: true });
    };
    var online = function () {
      if (!screen || !screen.isConnected) return;
      screen.remove();
      root.classList.remove('is-offline');
      show('ok', T.net_online, 2500);
    };
    return {
      slow: function () {
        if (session.get('pb-slow-shown')) return;
        session.set('pb-slow-shown', '1');
        show('slow', T.net_slow, 6000);
      },
      offline: offline,
      online: online,
      hide: hide
    };
  })();
  win.addEventListener('offline', function () { netbar.offline(); });
  win.addEventListener('online', function () { netbar.online(); });
  win.addEventListener('pageshow', function (e) { if (e.persisted && navigator.onLine === false) netbar.offline(); });
  if (navigator.onLine === false) netbar.offline();
  else if (slowNet()) setTimeout(netbar.slow, 800);
  if (conn && conn.addEventListener) {
    conn.addEventListener('change', function () { root.classList.toggle('lite', slowNet()); if (slowNet()) netbar.slow(); });
  }

  // ---------- Prix dans la monnaie du pays ----------
  var P = CFG.prices || { currencies: {}, countries: {}, plans: {}, default_currency: {} };
  var TZ = {
    'Africa/Dakar': 'SN', 'Africa/Abidjan': 'CI', 'Africa/Porto-Novo': 'BJ', 'Africa/Ouagadougou': 'BF', 'Africa/Bamako': 'ML',
    'Africa/Niamey': 'NE', 'Africa/Lome': 'TG', 'Africa/Bissau': 'GW', 'Africa/Douala': 'CM', 'Africa/Libreville': 'GA',
    'Africa/Brazzaville': 'CG', 'Africa/Ndjamena': 'TD', 'Africa/Bangui': 'CF', 'Africa/Malabo': 'GQ', 'Africa/Lagos': 'NG',
    'Africa/Accra': 'GH', 'Africa/Nairobi': 'KE', 'Africa/Kampala': 'UG', 'Africa/Dar_es_Salaam': 'TZ', 'Africa/Kigali': 'RW',
    'Africa/Lusaka': 'ZM', 'Africa/Johannesburg': 'ZA', 'Africa/Casablanca': 'MA', 'Africa/Algiers': 'DZ', 'Africa/Tunis': 'TN',
    'Africa/Kinshasa': 'CD', 'Africa/Lubumbashi': 'CD', 'Indian/Antananarivo': 'MG', 'America/Port-au-Prince': 'HT',
    'Europe/London': 'GB', 'Europe/Paris': 'FR', 'Europe/Brussels': 'BE', 'Europe/Luxembourg': 'LU', 'Europe/Berlin': 'DE',
    'Europe/Madrid': 'ES', 'Europe/Rome': 'IT', 'Europe/Lisbon': 'PT', 'Europe/Amsterdam': 'NL', 'Europe/Dublin': 'IE',
    'Europe/Vienna': 'AT', 'Europe/Helsinki': 'FI', 'Europe/Athens': 'GR', 'Europe/Monaco': 'MC', 'Europe/Zurich': 'CH',
    'America/Toronto': 'CA', 'America/Montreal': 'CA', 'America/Vancouver': 'CA', 'America/New_York': 'US',
    'America/Chicago': 'US', 'America/Denver': 'US', 'America/Los_Angeles': 'US'
  };
  var guessCountry = function () {
    var saved = local.get('pb-country');
    if (saved !== null && (saved === '' || P.countries[saved])) return saved;
    var tz = '';
    try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch (e) {}
    if (TZ[tz]) return TZ[tz];
    var m = /-([A-Z]{2})$/.exec(navigator.language || '');
    return m && P.countries[m[1]] ? m[1] : '';
  };
  var currencyOf = function (country) { return (country && P.countries[country]) || P.default_currency[lang] || 'EUR'; };
  var money = function (v, code, digits) {
    try {
      return new Intl.NumberFormat(lang === 'fr' ? 'fr-FR' : 'en-US', { style: 'currency', currency: code, minimumFractionDigits: digits, maximumFractionDigits: digits }).format(v);
    } catch (e) { return v + ' ' + code; }
  };

  // ---------- Compte : état gardé sur l'appareil, Supabase chargé seulement si besoin ----------
  var Acct = (function () {
    // Probalis Office (/office/) a sa propre connexion, à part de celle de l'appli (28/12/2026) : se déconnecter
    // de l'une ne déconnecte plus l'autre.
    var OFFICE = /^\/office\//.test(location.pathname);
    var KEY = OFFICE ? 'pb-office-acct' : 'pb-acct';
    var SBKEY = (function () {
      var ref = ''; try { ref = new URL(CFG.sb.url).hostname.split('.')[0]; } catch (e) {}
      return 'sb-' + ref + (OFFICE ? '-office' : '') + '-auth-token';
    })();
    var listeners = [];
    var state = null;
    try { state = JSON.parse(local.get(KEY) || 'null'); } catch (e) {}
    var demo = !!CFG.demo || !CFG.sb;
    if (state && !!state.demo !== demo) state = null;  // on est passé du mode démo au vrai mode (ou l'inverse)
    if (state && !OFFICE && state.profile && state.profile.role === 'admin') state = null;

    var defaults = function () {
      return { username: null, avatar: null, premium_until: null, email_news: false, email_reminders: true, favorite_leagues: [], favorite_teams: [], lang: lang, country: null,
        is_adult: false, welcome_sent_at: null, tz: null, free_day: null, free_match: null,
        bonus_analyses: 0, extra_matches: [], ref_code: null, role: 'member', push_daily: true, push_teams: true, push_leagues: true, push_moments: null,
        match_alerts: [] };
    };
    var isPremium = function (s) {
      s = s === undefined ? state : s;
      var u = s && s.profile && s.profile.premium_until;
      return !!u && new Date(u).getTime() > Date.now();
    };
    var apply = function () {
      root.classList.toggle('signed', !!(state && state.user));
      root.classList.toggle('premium', isPremium());
    };
    var save = function (s) {
      state = s;
      if (s) local.set(KEY, JSON.stringify(s)); else local.del(KEY);
      apply();
      listeners = listeners.filter(function (l) { return l.alive(); });
      listeners.forEach(function (l) { l.fn(state); });
      return s;
    };
    var clone = function (o) { return JSON.parse(JSON.stringify(o)); };
    var addDays = function (until, days) {
      var base = Math.max(Date.now(), until ? new Date(until).getTime() : 0);
      return new Date(base + days * 864e5).toISOString();
    };
    apply();

    // Mode démo : tout se passe sur le téléphone
    var Demo = {
      session: function () { return Promise.resolve(state); },
      signIn: function () {
        return Promise.resolve(save({ demo: true, t: Date.now(),
          user: { id: 'demo', email: 'demo@probalis.app', name: T.demo_name, avatar: null },
          profile: Object.assign(defaults(), { is_adult: true, welcome_sent_at: new Date().toISOString() }) }));
      },
      update: function (patch) { var s = clone(state); Object.assign(s.profile, patch); return Promise.resolve(save(s)); },
      signInEmail: function () { return Demo.signIn(); },
      signUpEmail: function () { return Demo.signIn(); },
      resetPassword: function () { return Promise.resolve({ ok: true }); },
      recover: function () { return Demo.signIn(); },
      setPassword: function () { return Promise.resolve(); },
      usernameFree: function (n) { return Promise.resolve(/^[A-Za-z0-9_.]{3,20}$/.test(n)); },
      // Analyse gratuite du jour : un seul match par jour, impossible à changer avant le lendemain
      useFree: function (slug, day) {
        var s = clone(state);
        if (!s.profile.free_day || s.profile.free_day < day) { s.profile.free_day = day; s.profile.free_match = slug; }
        return Promise.resolve(save(s));
      },
      signOut: function () { return Promise.resolve(save(null)); },
      remove: function () { return Promise.resolve(save(null)); },
      welcome: function () { return Promise.resolve(); },
      checkout: function (plan) {
        var s = clone(state);
        s.profile.premium_until = addDays(s.profile.premium_until, (P.plans[plan] || { days: 7 }).days);
        save(s);
        return Promise.resolve({ demo: true, until: s.profile.premium_until });
      },
      confirm: function () { return Promise.resolve(); },
      // Récompenses simulées : un bonus d'exemple, et le cadeau d'un lien d'e-mail (?r=…&t=…)
      rewards: function () {
        var s = clone(state);
        if (!s.demoRewards) {
          s.demoRewards = [{ id: 'demo-welcome', kind: 'analyses', amount: 2, plan: null, days: null, source: 'welcome_bonus',
            note: null, status: 'available', created_at: new Date().toISOString(), used_at: null, expires_at: null }];
          save(s);
        }
        return Promise.resolve(clone(s.demoRewards));
      },
      member: function (body) {
        var s = clone(state);
        var list = s.demoRewards || [];
        var find = function (id) { return list.filter(function (r) { return r.id === id; })[0]; };
        if (body.action === 'claim') {
          if (!find(body.id)) list.unshift({ id: body.id, kind: 'premium', plan: 'week', days: 7, amount: null, source: 'gift',
            note: null, status: 'available', created_at: new Date().toISOString(), used_at: null, expires_at: null });
          s.demoRewards = list;
          save(s);
          return Promise.resolve({ ok: true, status: 'available' });
        }
        if (body.action === 'activate') {
          var r = find(body.id);
          if (!r || r.status !== 'available') return Promise.reject(Object.assign(new Error('not_available'), { code: 'not_available' }));
          r.status = 'used';
          r.used_at = new Date().toISOString();
          if (r.kind === 'premium') s.profile.premium_until = addDays(s.profile.premium_until, r.days);
          else s.profile.bonus_analyses = (s.profile.bonus_analyses || 0) + r.amount;
          s.demoRewards = list;
          save(s);
          return Promise.resolve({ ok: true, kind: r.kind, plan: r.plan, premium_until: s.profile.premium_until,
            bonus_analyses: s.profile.bonus_analyses, applied: true });
        }
        return Promise.resolve({ ok: true });
      },
      useBonus: function (slug) {
        var s = clone(state);
        var ex = s.profile.extra_matches || [];
        if (ex.indexOf(slug) < 0) {
          if (!(s.profile.bonus_analyses > 0)) return Promise.reject(new Error('none'));
          s.profile.bonus_analyses -= 1;
          s.profile.extra_matches = ex.concat([slug]).slice(-60);
        }
        return Promise.resolve(save(s));
      },
      referral: function () { return Promise.resolve(null); },
      // Essai gratuit et promotions (démo) : essai ouvert, pas de promotion
      offers: function () { return Promise.resolve({ trial_on: true, trial_days: 7, trial_plan: 'month', cards_on: false, promo_pct: 0 }); },
      trial: function (body) {
        var s = clone(state);
        var now = Date.now();
        if (body.action === 'cancel') s.profile.trial_cancelled_at = new Date(now).toISOString();
        else {
          var until = new Date(now + 7 * 864e5).toISOString();
          s.profile.trial_used_at = new Date(now).toISOString();
          s.profile.trial_until = until;
          s.profile.trial_method = body.method;
          s.profile.premium_until = until;
        }
        save(s);
        return Promise.resolve({ ok: true });
      },
      // Carnet « Mes paris » (démo) : gardé sur l'appareil, 500 coupons au plus comme dans la base
      slips: function () { return Promise.resolve(clone((state && state.slips) || [])); },
      slipAdd: function (row) {
        var s = clone(state);
        var list = s.slips || [];
        if (list.length >= 500) return Promise.reject(Object.assign(new Error('slips_full'), { code: 'slips_full' }));
        var r = Object.assign({ id: 'demo-' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6),
          created_at: new Date().toISOString(), res: null, settled_at: null }, row);
        s.slips = [r].concat(list);
        save(s);
        return Promise.resolve(clone(r));
      },
      slipSet: function (id, patch) {
        var s = clone(state);
        (s.slips || []).forEach(function (r) { if (r.id === id) Object.assign(r, patch); });
        save(s);
        return Promise.resolve();
      },
      slipDel: function (id) {
        var s = clone(state);
        s.slips = (s.slips || []).filter(function (r) { return r.id !== id; });
        save(s);
        return Promise.resolve();
      }
    };

    // Vrai mode : Supabase (connexion Google, profil, fonctions de paiement et d'e-mail)
    var lib = null;
    var sb = function () {
      if (lib) return lib;
      lib = new Promise(function (resolve, reject) {
        var make = function () {
          return win.supabase.createClient(CFG.sb.url, CFG.sb.key, {
            auth: { flowType: 'pkce', detectSessionInUrl: true, persistSession: true, autoRefreshToken: true, storageKey: SBKEY } });
        };
        if (win.supabase && win.supabase.createClient) { resolve(make()); return; }
        var s = doc.createElement('script');
        s.src = CFG.sb.lib;
        if (CFG.sb.sri) s.integrity = CFG.sb.sri;
        s.crossOrigin = 'anonymous';
        s.async = true;
        s.onload = function () { try { resolve(make()); } catch (e) { reject(e); } };
        s.onerror = function () { lib = null; reject(new Error('supabase-js')); };
        doc.head.appendChild(s);
      });
      return lib;
    };
    var check = function (r) { if (r && r.error) throw r.error; return r; };
    var SLIP_COLS = 'id,created_at,legs,odds,stake,cur,res,settled_at,name';
    var Real = {
      session: function () {
        return sb().then(function (c) {
          return c.auth.getSession().then(function (r) {
            var ses = r.data && r.data.session;
            if (!ses) return save(null);
            var u = ses.user;
            var md = u.user_metadata || {};
            return c.from('profiles').select('*').eq('id', u.id).maybeSingle().then(check).then(function (pr) {
              // Un compte admin ne sert que dans Probalis Office, jamais comme membre de l'appli (28/12/2026)
              if (!OFFICE && pr.data && pr.data.role === 'admin') {
                return c.auth.signOut({ scope: 'local' }).catch(noop).then(function () {
                  save(null); var e = new Error('admin'); e.code = 'admin'; throw e;
                });
              }
              return save({ t: Date.now(), user: { id: u.id, email: u.email,
                name: md.full_name || md.name || (u.email || '').split('@')[0], avatar: md.avatar_url || md.picture || null },
                profile: Object.assign(defaults(), pr.data || {}) });
            });
          });
        });
      },
      signIn: function (back) {
        return sb().then(function (c) {
          return c.auth.signInWithOAuth({ provider: 'google',
            options: { redirectTo: location.origin + (back || '/' + lang + '/compte.html') } }).then(check);
        });
      },
      // Connexion par e-mail et mot de passe (28/12/2026). L'inscription passe par la fonction « compte » (compte
      // créé déjà confirmé : pas d'e-mail à attendre), puis on se connecte normalement.
      signInEmail: function (email, password) {
        return sb().then(function (c) { return c.auth.signInWithPassword({ email: email, password: password }); })
          .then(function (r) {
            if (r.error) { var e = new Error(r.error.message || 'error'); e.code = /invalid/i.test(r.error.message || '') ? 'invalid' : 'error'; throw e; }
            return Real.session();
          });
      },
      signUpEmail: function (email, password, name) {
        return Real.pub('compte', { action: 'signup', email: email, password: password, name: name, lang: lang })
          .then(function () { return Real.signInEmail(email, password); });
      },
      resetPassword: function (email) { return Real.pub('compte', { action: 'reset', email: email, lang: lang }); },
      // Lien « mot de passe oublié » : le jeton du lien donne une connexion, puis le membre choisit son mot de passe
      recover: function (tok) {
        return sb().then(function (c) { return c.auth.verifyOtp({ token_hash: tok, type: 'recovery' }); }).then(check)
          .then(function () { return Real.session(); });
      },
      setPassword: function (pw) {
        return sb().then(function (c) { return c.auth.updateUser({ password: pw }); }).then(check);
      },
      usernameFree: function (n) {
        return sb().then(function (c) { return c.rpc('username_free', { p_name: n }); }).then(check).then(function (r) { return !!r.data; });
      },
      // Fonction publique (sans connexion) : l'erreur garde son code (« exists », « password »…)
      pub: function (name, body) {
        return fetch(CFG.sb.url + '/functions/v1/' + name, { method: 'POST',
          headers: { 'Content-Type': 'application/json', apikey: CFG.sb.key, Authorization: 'Bearer ' + CFG.sb.key },
          body: JSON.stringify(body) }).then(function (r) {
          return r.json().catch(function () { return {}; }).then(function (d) {
            if (r.ok && d && d.ok) return d;
            var e = new Error((d && d.error) || 'server'); e.code = (d && d.error) || 'server'; throw e;
          });
        });
      },
      update: function (patch) {
        return sb().then(function (c) {
          return c.from('profiles').update(patch).eq('id', state.user.id).select().single();
        }).then(check).then(function (r) {
          var s = clone(state);
          s.profile = Object.assign(defaults(), r.data);
          return save(s);
        });
      },
      useFree: function (slug, day) {
        return sb().then(function (c) {
          return c.rpc('use_free_analysis', { p_match: slug, p_day: day });
        }).then(check).then(function (r) {
          var row = (r.data && r.data[0]) || {};
          var s = clone(state);
          s.profile.free_day = row.free_day || null;
          s.profile.free_match = row.free_match || null;
          return save(s);
        });
      },
      signOut: function () {
        // « local » : ne ferme que cette connexion (pas celle de Probalis Office ni des autres appareils)
        return sb().then(function (c) { return c.auth.signOut({ scope: 'local' }); }).then(function () { return save(null); }, function () { return save(null); });
      },
      remove: function () {
        return sb().then(function (c) {
          return c.rpc('delete_my_account').then(check).then(function () { return c.auth.signOut({ scope: 'local' }); });
        }).then(function () { return save(null); });
      },
      welcome: function () {
        return sb().then(function (c) { return c.functions.invoke('welcome', { body: { lang: lang } }); });
      },
      checkout: function (plan, country) {
        return sb().then(function (c) {
          return c.functions.invoke('checkout', { body: { plan: plan, country: country, lang: lang } });
        }).then(check).then(function (r) { return r.data; });
      },
      confirm: function (params) {
        return sb().then(function (c) { return c.functions.invoke('confirm-payment', { body: params }); });
      },
      // Fonction « member » (parrainage, activité du jour, cadeaux, notifications) ; l'erreur garde son code
      member: function (body) { return Real.fn('member', body); },
      fn: function (name, body) {
        return sb().then(function (c) { return c.functions.invoke(name, { body: body }); }).then(function (r) {
          if (!r.error) return r.data;
          var ctx = r.error.context;
          var fail = function (code) { var e = new Error(code || 'error'); e.code = code; throw e; };
          if (ctx && ctx.json) return ctx.json().then(function (d) { fail(d && d.error); }, function () { fail('server'); });
          fail('server');
        });
      },
      rewards: function () {
        return sb().then(function (c) {
          return c.from('rewards').select('id,kind,plan,days,amount,source,note,status,created_at,expires_at,claimed_at,used_at')
            .order('created_at', { ascending: false }).limit(60);
        }).then(check).then(function (r) { return r.data || []; });
      },
      useBonus: function (slug) {
        return sb().then(function (c) { return c.rpc('use_bonus_analysis', { p_match: slug }); }).then(check).then(function (r) {
          var row = (r.data && r.data[0]) || {};
          var s = clone(state);
          s.profile.bonus_analyses = row.bonus_analyses || 0;
          s.profile.extra_matches = row.extra_matches || [];
          return save(s);
        });
      },
      referral: function () {
        return sb().then(function (c) { return c.from('settings').select('value').eq('key', 'referral').maybeSingle(); })
          .then(check).then(function (r) { return r.data && r.data.value; });
      },
      offers: function () {
        return sb().then(function (c) { return c.from('settings').select('value').eq('key', 'offers').maybeSingle(); })
          .then(check).then(function (r) { return (r.data && r.data.value) || null; });
      },
      // Essai gratuit : la fonction « trial » renvoie le profil à jour
      trial: function (body) {
        return Real.fn('trial', body).then(function (r) {
          if (r && r.profile && state) { var s = clone(state); Object.assign(s.profile, r.profile); save(s); }
          return r;
        });
      },
      // Carnet « Mes paris » : table slips (chaque membre ne voit que ses coupons, voir la migration du 05/12/2026)
      slips: function () {
        return sb().then(function (c) {
          return c.from('slips').select(SLIP_COLS).order('created_at', { ascending: false }).limit(500);
        }).then(check).then(function (r) { return r.data || []; });
      },
      slipAdd: function (row) {
        return sb().then(function (c) { return c.from('slips').insert(row).select(SLIP_COLS).single(); }).then(function (r) {
          if (!r.error) return r.data;
          var e = new Error(r.error.message || 'error');
          e.code = /slips_full/.test(r.error.message || '') ? 'slips_full' : 'error';
          throw e;
        });
      },
      slipSet: function (id, patch) {
        return sb().then(function (c) { return c.from('slips').update(patch).eq('id', id); }).then(check);
      },
      slipDel: function (id) {
        return sb().then(function (c) { return c.from('slips').delete().eq('id', id); }).then(check);
      }
    };
    var B = demo ? Demo : Real;
    var hasToken = function () {
      try {
        return !!localStorage.getItem(SBKEY);
      } catch (e) {}
      return false;
    };
    // Jeton de connexion, envoyé au serveur des chiffres protégés (qui le vérifie auprès de Supabase)
    var token = function () {
      if (demo) return Promise.resolve(state && state.user ? 'demo' : null);
      if (!hasToken()) return Promise.resolve(null);
      try {
        var o = JSON.parse(localStorage.getItem(SBKEY) || 'null');
        if (o && o.access_token && o.expires_at && o.expires_at * 1000 > Date.now() + 60e3) return Promise.resolve(o.access_token);
      } catch (e) {}
      return sb().then(function (c) { return c.auth.getSession(); }).then(function (r) {
        var ses = r && r.data && r.data.session;
        return ses ? ses.access_token : null;
      }, function () { return null; });
    };
    return {
      demo: demo,
      office: OFFICE,
      get: function () { return state; },
      premium: isPremium,
      token: token,
      on: function (fn, alive) { listeners.push({ fn: fn, alive: alive }); },
      api: B,
      slips: { list: B.slips, add: B.slipAdd, set: B.slipSet, del: B.slipDel },
      hasToken: hasToken,
      // Appel d'une fonction Supabase (page d'administration)
      fn: function (name, body) { return B.fn ? B.fn(name, body) : Promise.reject(new Error('demo')); },
      // En arrière-plan : on rafraîchit le profil (Premium acheté sur un autre appareil, etc.)
      boot: function () {
        if (demo) return;
        if (!hasToken()) { if (state) save(null); return; }
        if (state && Date.now() - (state.t || 0) < 30 * 60e3) return;
        var go = function () { B.session().catch(noop); };
        if (win.requestIdleCallback) win.requestIdleCallback(go, { timeout: 4000 }); else setTimeout(go, 1500);
      }
    };
  })();

  // ---------- Favoris : équipes suivies et championnats favoris, enregistrés dans le compte (tous les appareils) ----------
  var Favs = {
    q: Promise.resolve(),
    prof: function () { var s = Acct.get(); return s && s.user ? s.profile || {} : null; },
    // Sans compte : les choix de l'accueil guidé gardés sur le téléphone (27/12/2026)
    guest: function (k) { try { var o = JSON.parse(local.get('pb-onb') || 'null'); return (o && o[k]) || []; } catch (e) { return []; } },
    teams: function () { var p = Favs.prof(); return p ? p.favorite_teams || [] : Favs.guest('teams'); },
    leagues: function () { var p = Favs.prof(); return p ? p.favorite_leagues || [] : Favs.guest('leagues'); },
    // on : true pour suivre, false pour ne plus suivre. Les changements partent l'un après l'autre (rien ne se perd
    // quand on touche plusieurs étoiles très vite). Renvoie true si c'est enregistré.
    set: function (kind, v, on) {
      if (!Favs.prof()) { toast(T.fav_signin); return Promise.resolve(false); }
      var k = kind === 'team' ? 'favorite_teams' : 'favorite_leagues';
      var run = function () {
        var p = Favs.prof();
        if (!p) return false;
        var list = (p[k] || []).slice();
        var i = list.indexOf(v);
        if (on ? i >= 0 : i < 0) return true;
        if (on && list.length >= 50) { toast(T.fav_full); return false; }
        if (on) list.push(v); else list.splice(i, 1);
        var patch = {};
        patch[k] = list;
        return Acct.api.update(patch).then(function () {
          toast(on ? (kind === 'team' ? fmt(T.fav_team_on, { n: v }) : T.fav_lg_on) : T.fav_off);
          return true;
        }, function () { toast(T.error); return false; });
      };
      Favs.q = Favs.q.then(run, run);
      return Favs.q;
    }
  };

  // ---------- Cloche d'un match : alertes de ce match, enregistrées dans le compte (tous les appareils) ----------
  // profiles.match_alerts : « 740000 » (cloche allumée, n° ESPN du match) ou « -740000 » (cloche éteinte alors que
  // l'équipe ou le championnat est en favori). Les 60 derniers choix sont gardés. Lu par la fonction « alerts » (core.mjs, wants).
  // <bells>
  var Bells = {
    q: Promise.resolve(),
    list: function () { var p = Favs.prof(); return (p && p.match_alerts) || []; },
    // Équipe suivie ou championnat favori, avec leurs alertes allumées (Mon compte) : la cloche l'est déjà.
    // d : data-* du bouton (bell : n° ESPN, h et a : équipes, lg : championnat)
    auto: function (d) {
      var p = Favs.prof();
      if (!p) return false;
      var t = Favs.teams();
      return (p.push_teams !== false && (t.indexOf(d.h) >= 0 || t.indexOf(d.a) >= 0)) ||
        (p.push_leagues !== false && Favs.leagues().indexOf(d.lg) >= 0);
    },
    on: function (d) {
      var l = Bells.list();
      return l.indexOf('-' + d.bell) < 0 && (l.indexOf(d.bell) >= 0 || Bells.auto(d));
    },
    // Renvoie true si c'est enregistré. Les touches rapides partent l'une après l'autre (rien ne se perd).
    set: function (d, on) {
      var id = d.bell;
      var run = function () {
        if (!Favs.prof()) return false;
        var l = Bells.list().filter(function (x) { return x !== id && x !== '-' + id; });
        if (on) l.push(id); else if (Bells.auto(d)) l.push('-' + id);
        return Acct.api.update({ match_alerts: l.slice(-60) }).then(function () {
          // « Couper ce match » touché plus tôt sur une notification : la cloche rallumée l'annule
          if (on && !Acct.demo) Acct.api.member({ action: 'unmute', m: id }).catch(noop);
          return true;
        }, function () { return false; });
      };
      Bells.q = Bells.q.then(run, run);
      return Bells.q;
    }
  };
  // </bells>
  var initBells = function (scope) {
    var btns = $$('button[data-bell]', scope);
    if (!btns.length) return;
    var show = function (b, on) { b.setAttribute('aria-pressed', on); };
    var render = function () { btns.forEach(function (b) { show(b, Bells.on(b.dataset)); }); };
    // Notifications pas encore activées sur ce téléphone : demandées tout de suite, dans le même geste
    var phone = function () {
      if (!Acct.demo && !Push.ok()) return Push.state();
      if (!Acct.demo && Notification.permission === 'denied') return Promise.resolve('blocked');
      if (!Acct.demo && Notification.permission === 'granted' && local.get('pb-push') === 'on') return Promise.resolve('on');
      return Push.enable().catch(function (e) { return e && e.code === 'denied' ? 'blocked' : 'error'; });
    };
    btns.forEach(function (b) {
      b.addEventListener('click', function () {
        if (!Favs.prof()) { toast(T.bell_signin); return; }
        var on = b.getAttribute('aria-pressed') !== 'true';
        show(b, on);
        b.classList.toggle('ring', on);
        Promise.all([on ? phone() : 'off', Bells.set(b.dataset, on)]).then(function (r) {
          if (!r[1]) { render(); toast(T.error); return; }
          toast({ off: T.bell_off, on: T.bell_on, ios: T.bell_ios, unsupported: T.bell_none, blocked: T.bell_blocked }[r[0]] || T.error);
        });
      });
    });
    render();
    Acct.on(render, function () { return btns[0].isConnected; });
  };

  // =====================================================================================================
  // Initialisation d'une page (au premier chargement, puis après chaque changement de page)
  // =====================================================================================================
  var shortDay = function (d) { return cap(F.short.format(d)).replace(/^(\p{L}+)(?!\.)\s/u, lang === 'fr' ? '$1. ' : '$1 '); };
  var pad = function (n) { return (n < 10 ? '0' : '') + n; };
  var dayKey = function (d) { return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); };
  var fromKey = function (k) { var p = k.split('-'); return new Date(+p[0], +p[1] - 1, +p[2], 12); };

  var initDates = function (scope) {
    // Heures et dates dans le fuseau horaire du téléphone
    $$('time[data-ko]', scope).forEach(function (el) { el.textContent = F.time.format(new Date(el.dataset.ko)); });
    $$('[data-dshort]', scope).forEach(function (el) { el.textContent = shortDay(new Date(el.dataset.dshort)); });
    $$('[data-dmed]', scope).forEach(function (el) { el.textContent = cap(F.med.format(new Date(el.dataset.dmed))); });
    $$('[data-dt]', scope).forEach(function (el) { el.textContent = F.dt.format(new Date(el.dataset.dt)); });
    $$('[data-today]', scope).forEach(function (el) { el.textContent = cap(F.med.format(new Date())); });
    // Matchs déjà joués (plus de 2 h après le coup d'envoi) : retirés des listes
    var now = Date.now();
    $$('[data-expire]', scope).forEach(function (el) {
      if (new Date(el.dataset.expire).getTime() + 2 * 3600e3 < now) el.hidden = true;
    });
  };

  // Logos : petit repère qui pulse pendant le chargement, fondu à l'arrivée, initiales si l'image manque
  var initImages = function (scope) {
    $$('.crest img, .lgl img', scope).forEach(function (img) {
      var box = img.parentNode;
      var ok = function () { img.classList.add('ld'); box.classList.remove('wait'); };
      var drop = function () { box.classList.remove('wait'); box.classList.add('noimg'); img.remove(); };
      if (img.complete) { if (img.naturalWidth) ok(); else drop(); return; }
      box.classList.add('wait');
      img.addEventListener('load', ok);
      img.addEventListener('error', drop);
    });
  };

  var initPrices = function (scope) {
    var els = $$('[data-from-price]', scope);
    if (!els.length) return;
    var code = currencyOf(guessCountry());
    var c = P.currencies[code];
    if (!c) return;
    var txt = fmt(T.from_price, { p: money(c.week, code, c.decimals) });
    els.forEach(function (el) { el.textContent = txt; });
  };

  // ---------- Accueil : filtres par jour et par championnat ----------
  var initHome = function (scope) {
    var list = scope.querySelector('#list');
    if (!list) return;
    var cards = $$('.mcard', list);
    var groups = $$('section.lg', list);
    var ad = list.querySelector('.ad');
    var feats = $$('.featured', scope);
    var chips = $$('#chips .chip:not(.favs-chip)', scope);
    var favChip = scope.querySelector('#chips .favs-chip');
    var mt = scope.querySelector('#myteams');
    var mtList = mt && mt.querySelector('.mt-list');
    var daysEl = scope.querySelector('#days');
    var weekBtn = daysEl.querySelector('.week');
    var empty = scope.querySelector('#empty');
    var emptyP = empty.querySelector('p');
    var emptyB = empty.querySelector('#reset-filter');
    var emptyTxt = [emptyP.textContent, emptyB.textContent];
    var home = scope.querySelector('.home-wrap');
    var label = scope.querySelector('#day-label');
    var src = list.querySelector('.odds-src');
    var dot = scope.querySelector('#open-sheet .dot');
    var sheet = scope.querySelector('#sheet');
    var rows = $$('.lrow', sheet);
    var boxes = $$('input[type="checkbox"]', sheet);
    var applyBtn = scope.querySelector('#sheet-apply');
    var search = scope.querySelector('#sheet-search');
    var known = rows.map(function (r) { return r.dataset.league; });
    var K = list.dataset.store || '';  // page du basket : filtres gardés à part de ceux du foot (22/12/2026)
    var today = dayKey(new Date());
    var qIn = scope.querySelector('#q');  // recherche d'équipe (tablette et ordinateur)
    var fold = function (s) { return s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim(); };

    cards.forEach(function (c) {
      c._d = dayKey(new Date(c.dataset.ko));
      c._t = $$('.team .nm', c).map(function (n) { return n.textContent.trim(); });
      c._n = fold(c._t.join(' '));
      c._h = c.querySelector('a').getAttribute('href');
    });
    feats.forEach(function (f) {
      f._d = dayKey(new Date(f.dataset.ko));
      f._t = $$('.side .nm', f).map(function (n) { return n.textContent.trim(); });
    });
    // Championnats favoris en premier (liste et pastilles), une fois à l'arrivée sur la page : rien ne bouge sous le doigt
    var favL0 = Favs.leagues();
    if (favL0.length) {
      groups.filter(function (g) { return favL0.indexOf(g.dataset.league) >= 0; }).reverse()
        .forEach(function (g) { list.insertBefore(g, list.firstChild); });
      groups = $$('section.lg', list);
      var chipBox = scope.querySelector('#chips');
      var after = favChip || chips[0];
      chips.filter(function (ch) { return favL0.indexOf(ch.dataset.league) >= 0; }).reverse()
        .forEach(function (ch) { chipBox.insertBefore(ch, after.nextSibling); });
    }
    var days = cards.map(function (c) { return c._d; })
      .filter(function (d, i, a) { return d >= today && a.indexOf(d) === i; }).sort();

    var sel = [];
    try { sel = JSON.parse(local.get(K + 'leagues') || '[]').filter(function (c) { return known.indexOf(c) >= 0; }); } catch (e) {}
    var saved = session.get(K + 'day');
    var state = { day: saved === 'all' || days.indexOf(saved) >= 0 ? saved : (days[0] || 'all'), sel: sel, q: '',
      fav: session.get(K + 'mfav') === '1' };
    // Choisir un jour ou un championnat met fin à la recherche d'équipe
    var clearQ = function () { state.q = ''; if (qIn) qIn.value = ''; };

    var pills = days.map(function (d) {
      var b = doc.createElement('button');
      var dt = fromKey(d);
      b.type = 'button';
      b.className = 'day';
      b.dataset.day = d;
      b.setAttribute('aria-label', cap(F.long.format(dt)));
      var s = doc.createElement('small');
      s.textContent = d === today ? T.today_long : cap(F.wd.format(dt));
      var n = doc.createElement('b');
      n.textContent = dt.getDate();
      b.appendChild(s);
      b.appendChild(n);
      if (d === today) b.classList.add('today');
      daysEl.insertBefore(b, weekBtn);
      return b;
    });
    pills.push(weekBtn);

    var inSel = function (code, s) { s = s || state.sel; return !s.length || s.indexOf(code) >= 0; };
    var onDay = function (d) { return d >= today && (state.day === 'all' || d === state.day); };
    var plural = function (n) { return n === 1 ? T.one_match : fmt(T.n_matches, { n: n }); };
    var save = function () {
      local.set(K + 'leagues', JSON.stringify(state.sel));
      session.set(K + 'day', state.day);
      session.set(K + 'mfav', state.fav ? '1' : '0');
    };
    // Favoris du compte : équipes suivies (noms) et championnats favoris (codes)
    var favT = [], favL = [];
    var hasTeam = function (el) { return el._t.some(function (n) { return favT.indexOf(n) >= 0; }); };
    var isFav = function (el) { return favL.indexOf(el.dataset.league) >= 0 || hasTeam(el); };
    var pass = function (el) { return state.fav ? isFav(el) : inSel(el.dataset.league); };
    // « Mes équipes » : une ligne par match (heure, équipes), vers la page du match
    var mtRow = function (c) {
      var a = doc.createElement('a');
      a.className = 'mt-row';
      a.href = c._h;
      a.appendChild(c.querySelector('.time').cloneNode(true));
      var tm = c.querySelector('.mc-teams').cloneNode(true);
      $$('.sc', tm).forEach(function (x) { x.remove(); });
      a.appendChild(tm);
      a.appendChild(c.querySelector('.ic-chev-right').cloneNode(true));
      initImages(a);  // logos copiés avant d'être chargés : on suit leur chargement
      return a;
    };

    // Championnats pliés : au-delà des 6 premiers quand la journée est chargée (sauf favoris, choix ou recherche), ou
    // au choix de la personne (flèche à droite du nom), gardé jusqu'à la fermeture de l'appli
    var folds = {};
    try { folds = JSON.parse(session.get(K + 'folds') || '{}') || {}; } catch (e) {}
    var foldOne = function (g, f) {
      g.classList.toggle('folded', f);
      g.querySelector('.lg-fold').setAttribute('aria-expanded', !f);
      g.querySelector('.lg-n').textContent = $$('.mcard:not([hidden])', g).length;
    };
    var foldAll = function (shown) {
      var i = 0;
      var free = state.fav || state.sel.length > 0 || shown <= 24;
      groups.forEach(function (g) {
        if (g.hidden) return;
        i++;
        var k = g.dataset.league;
        foldOne(g, state.q ? false : k in folds ? !!folds[k] : !free && i > 6 && favL.indexOf(k) < 0);
      });
    };

    var render = function () {
      favT = Favs.teams();
      favL = Favs.leagues();
      var hasFav = !!(favT.length || favL.length);
      if (!hasFav) state.fav = false;
      pills.forEach(function (p) {
        var on = p.dataset.day === state.day;
        p.classList.toggle('on', on);
        p.setAttribute('aria-pressed', on);
      });
      var counts = {};
      cards.forEach(function (c) { if (onDay(c._d)) counts[c.dataset.league] = (counts[c.dataset.league] || 0) + 1; });
      chips.forEach(function (ch) {
        var code = ch.dataset.league;
        var on = code ? state.sel.indexOf(code) >= 0 : !state.sel.length && !state.fav;
        if (code) {
          var n = counts[code] || 0;
          ch.hidden = !n && !on;
          ch.querySelector('.count').textContent = n;
        }
        ch.classList.toggle('on', on);
        ch.setAttribute('aria-pressed', on);
      });
      if (favChip) {
        favChip.hidden = !hasFav;
        favChip.classList.toggle('on', state.fav);
        favChip.setAttribute('aria-pressed', state.fav);
        favChip.querySelector('.count').textContent = cards.filter(function (c) { return onDay(c._d) && isFav(c); }).length;
      }
      var shown = 0;
      // Recherche : toute la semaine et tous les championnats, seulement les matchs de l'équipe cherchée
      cards.forEach(function (c) {
        var v = state.q ? c._d >= today && c._n.indexOf(state.q) >= 0 : onDay(c._d) && pass(c);
        c.hidden = !v;
        if (v) shown++;
        // Étoile à côté des équipes suivies
        $$('.team', c).forEach(function (tm, i) {
          var on = favT.indexOf(c._t[i]) >= 0;
          tm.classList.toggle('fav', on);
          if (on && !tm.querySelector('.tm-star')) {
            var st = doc.createElement('i');
            st.className = 'tm-star';
            st.setAttribute('aria-hidden', 'true');
            st.innerHTML = IC_STAR;
            tm.querySelector('.nm').insertAdjacentElement('afterend', st);
          }
        });
      });
      // « Mes équipes » en haut : les matchs des équipes suivies, pour le jour choisi (ou la semaine)
      if (mt) {
        var mine = favT.length && !state.q && !state.fav ? cards.filter(function (c) { return onDay(c._d) && hasTeam(c); })
          .sort(function (a, b) { return a.dataset.ko < b.dataset.ko ? -1 : a.dataset.ko > b.dataset.ko ? 1 : 0; }) : [];
        mt.hidden = !mine.length;
        var mk = mine.map(function (c) { return c._h; }).join('|');
        if (mt._k !== mk) {
          mt._k = mk;
          mtList.textContent = '';
          mine.slice(0, 12).forEach(function (c) { mtList.appendChild(mtRow(c)); });
        }
      }
      list.classList.toggle('searching', !!state.q);
      groups.forEach(function (g) {
        g.hidden = !g.querySelector('.mcard:not([hidden])');
        var lf = g.querySelector('.lg-fav');
        if (lf) lf.setAttribute('aria-pressed', favL.indexOf(g.dataset.league) >= 0);
        var sa = g.querySelector('.see-all');
        if (sa) sa.disabled = !!state.q || (state.day === 'all' && state.sel.length === 1 && state.sel[0] === g.dataset.league);
      });
      foldAll(shown);
      if (src) src.hidden = !list.querySelector('.mcard:not([hidden]) .odds3');
      // La pub reste discrète : après le 2e championnat affiché, jamais en tête de liste
      if (ad) {
        var vis = groups.filter(function (g) { return !g.hidden; });
        ad.hidden = vis.length < 3;
        if (!ad.hidden && vis[1].nextElementSibling !== ad) vis[1].parentNode.insertBefore(ad, vis[1].nextElementSibling);
      }
      list.classList.toggle('week', state.day === 'all' || !!state.q);
      // À la une : la plus belle affiche parmi les matchs affichés, grands championnats d'abord
      var pool = feats.filter(function (f) { f.hidden = true; return onDay(f._d) && pass(f); });
      var prime = pool.filter(function (f) { return f.dataset.prime === '1'; });
      var best = null;
      (prime.length ? prime : pool).forEach(function (f) {
        if (!best || +f.dataset.stature > +best.dataset.stature) best = f;
      });
      if (best && !state.q) best.hidden = false;
      if (ad && state.q) ad.hidden = true;
      empty.hidden = shown > 0;
      // Pendant une recherche : jours et championnats en retrait, message propre à la recherche
      if (home) home.classList.toggle('q-on', !!state.q);
      emptyP.textContent = state.q ? T.q_none.replace('{q}', qIn.value.trim()) : emptyTxt[0];
      emptyB.textContent = state.q ? T.q_clear : emptyTxt[1];
      label.textContent = state.day === 'all' ? T.all_week : cap(F.long.format(fromKey(state.day)));
      dot.hidden = !state.sel.length;
      rows.forEach(function (r) {
        var n = counts[r.dataset.league] || 0;
        r.querySelector('.lr-count').textContent = n ? plural(n) : T.no_match_day;
        r.classList.toggle('zero', !n);
      });
    };

    daysEl.addEventListener('click', function (e) {
      var b = e.target.closest('.day');
      if (!b) return;
      state.day = b.dataset.day;
      clearQ();
      save();
      render();
    });
    scope.querySelector('#chips').addEventListener('click', function (e) {
      var ch = e.target.closest('.chip');
      if (!ch) return;
      clearQ();
      if (ch === favChip) {
        state.fav = !state.fav;
        state.sel = [];
      } else {
        state.fav = false;
        var code = ch.dataset.league;
        state.sel = !code || (state.sel.length === 1 && state.sel[0] === code) ? [] : [code];
      }
      save();
      render();
    });
    list.addEventListener('click', function (e) {
      var f = e.target.closest('.lg-fav');
      if (f) {
        if (!Favs.prof()) { toast(T.fav_signin); return; }
        var on = f.getAttribute('aria-pressed') !== 'true';
        f.setAttribute('aria-pressed', on);
        Favs.set('league', f.dataset.favLeague, on).then(function (ok) { if (!ok) render(); });
        return;
      }
      var fd = e.target.closest('.lg-fold');
      if (fd) {
        var g = fd.closest('.lg');
        var shut = !g.classList.contains('folded');
        folds[g.dataset.league] = shut ? 1 : 0;
        session.set(K + 'folds', JSON.stringify(folds));
        foldOne(g, shut);
        return;
      }
      var b = e.target.closest('.see-all');
      if (!b) return;
      state.fav = false;
      state.sel = [b.dataset.league];
      state.day = 'all';
      save();
      render();
      daysEl.scrollIntoView({ block: 'start', behavior: reduced.matches ? 'auto' : 'smooth' });
    });
    scope.querySelector('#reset-filter').addEventListener('click', function () {
      state.sel = [];
      state.fav = false;
      state.q = '';
      if (qIn) qIn.value = '';
      save();
      render();
    });
    if (qIn) {
      qIn.value = '';
      qIn.addEventListener('input', function () { state.q = fold(qIn.value); render(); });
      // « / » : aller tout de suite à la recherche (ordinateur) ; Échap : effacer
      var onKey = function (e) {
        if (!doc.body.contains(qIn)) { doc.removeEventListener('keydown', onKey); return; }
        if (e.key === '/' && !/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName || '') && qIn.offsetParent) { e.preventDefault(); qIn.focus(); }
        if (e.key === 'Escape' && e.target === qIn && qIn.value) { qIn.value = ''; state.q = ''; render(); }
      };
      doc.addEventListener('keydown', onKey);
    }

    // Feuille « Championnats » : cases à cocher, recherche, nombre de matchs
    var checked = function () { return boxes.filter(function (b) { return b.checked; }).map(function (b) { return b.value; }); };
    var updateApply = function () {
      var s = checked();
      var n = cards.filter(function (c) { return onDay(c._d) && inSel(c.dataset.league, s); }).length;
      applyBtn.textContent = n === 1 ? T.show_one : n ? fmt(T.show_n, { n: n }) : T.show_none;
    };
    var filterRows = function () {
      var q = fold(search.value);
      var any = false;
      rows.forEach(function (r) { r.hidden = !!q && r.dataset.search.indexOf(q) < 0; if (!r.hidden) any = true; });
      $$('.sec', sheet).forEach(function (s) { s.hidden = !s.querySelector('.lrow:not([hidden])'); });
      sheet.querySelector('.sheet-none').hidden = any;
    };
    scope.querySelector('#open-sheet').addEventListener('click', function () {
      boxes.forEach(function (b) { b.checked = state.sel.indexOf(b.value) >= 0; });
      search.value = '';
      filterRows();
      updateApply();
      if (sheet.showModal) sheet.showModal(); else sheet.setAttribute('open', '');
    });
    sheet.addEventListener('change', updateApply);
    search.addEventListener('input', filterRows);
    scope.querySelector('#sheet-reset').addEventListener('click', function () {
      boxes.forEach(function (b) { b.checked = false; });
      updateApply();
    });
    applyBtn.addEventListener('click', function () {
      state.sel = checked();
      state.fav = false;
      save();
      render();
      if (sheet.close) sheet.close(); else sheet.removeAttribute('open');
    });
    sheet.addEventListener('click', function (e) { if (e.target === sheet && sheet.close) sheet.close(); });

    render();
    var on = daysEl.querySelector('.day.on');
    if (on && on.offsetLeft > daysEl.clientWidth - 60) daysEl.scrollLeft = on.offsetLeft - 20;
    Acct.on(render, function () { return list.isConnected; });
  };

  // ---------- Accueil : prochain match (compte à rebours en palettes) ----------
  var initNext = function (scope) {
    var box = scope.querySelector('#nextm');
    var list = scope.querySelector('#list');
    if (!box || !list) return;
    var flaps = box.querySelector('.flaps');
    var cur = null, timer = null, lastMin = -1;
    var pick = function () {
      var now = Date.now(), best = null, bt = 0;
      $$('.mcard[data-ko]', list).forEach(function (c) {
        var t = new Date(c.dataset.ko).getTime();
        if (t > now && (!best || t < bt)) { best = c; bt = t; }
      });
      return best;
    };
    var fill = function (c) {
      cur = c;
      box.href = c.querySelector('a').getAttribute('href');
      var lg = c.closest('.lg');
      var lgName = lg && lg.querySelector('.see-all span');
      box.querySelector('.nx-lg').textContent = lgName ? ' · ' + lgName.textContent.trim() : '';
      var tm = box.querySelector('.nx-teams');
      tm.textContent = '';
      $$('.team', c).forEach(function (t) {  // une ligne par équipe : logo puis nom
        var row = doc.createElement('span'), cr = t.querySelector('.crest'), nm = doc.createElement('span');
        row.className = 'nx-t';
        nm.className = 'nm';
        nm.textContent = t.querySelector('.nm').textContent.trim();
        if (cr) row.appendChild(cr.cloneNode(true));
        row.appendChild(nm);
        tm.appendChild(row);
      });
      initImages(tm);
      flaps.textContent = '';
      flaps.dataset.n = '';
      lastMin = -1;
      box.hidden = false;
    };
    var digits = function (str) {
      var bs = $$('b', flaps);
      if (flaps.dataset.n !== String(str.length)) {
        flaps.textContent = '';
        flaps.dataset.n = str.length;
        str.split('').forEach(function (ch) {
          var e = doc.createElement(ch === ':' ? 'em' : 'b');
          e.textContent = ch;
          flaps.appendChild(e);
        });
        return;
      }
      var j = 0;
      str.replace(/:/g, '').split('').forEach(function (ch) {
        var b = bs[j++];
        if (b && b.textContent !== ch) {
          b.textContent = ch;
          b.classList.toggle('flip', false);
          b.getBoundingClientRect();  // relance l'animation de la palette
          b.classList.toggle('flip', true);
        }
      });
    };
    var tick = function () {
      if (!doc.body.contains(box)) { clearInterval(timer); return; }
      if (!cur || new Date(cur.dataset.ko).getTime() <= Date.now()) {
        var c = pick();
        if (!c) { box.hidden = true; clearInterval(timer); return; }
        fill(c);
      }
      var ko = new Date(cur.dataset.ko);
      var s = Math.max(0, Math.floor((ko.getTime() - Date.now()) / 1000));
      var h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), sec = s % 60;
      if (h >= 24) {
        if (flaps.dataset.n !== 'day') {
          flaps.textContent = '';
          flaps.dataset.n = 'day';
          var w = doc.createElement('span');
          w.className = 'nx-day';
          w.textContent = shortDay(ko) + ' · ' + F.time.format(ko);
          flaps.appendChild(w);
        }
      } else {
        digits((h ? pad(h) + ':' : '') + pad(m) + ':' + pad(sec));
      }
      var mins = Math.floor(s / 60);
      if (mins !== lastMin) {
        lastMin = mins;
        var txt = h >= 24 ? shortDay(ko) + ' ' + F.time.format(ko) : (h ? h + ' h ' : '') + m + ' min';
        box.setAttribute('aria-label', fmt(T.next_in, { t: txt }) + ' : ' +
          $$('.nx-teams .nm', box).map(function (n) { return n.textContent; }).join(' – '));
      }
    };
    tick();
    if (cur) timer = setInterval(tick, 1000);
  };

  // ---------- Accueil : tickets du jour (points du carrousel) ----------
  var initTix = function (scope) {
    var rail = scope.querySelector('#tix');
    var pager = scope.querySelector('.tx-pager');
    if (!rail || !pager) return;
    var dots = $$('i', pager);
    var cards = $$('.tix', rail);
    var on = function () {
      var x = rail.scrollLeft, best = 0, bd = Infinity;
      cards.forEach(function (c, i) { var d = Math.abs(c.offsetLeft - cards[0].offsetLeft - x); if (d < bd) { bd = d; best = i; } });
      if (x + rail.clientWidth >= rail.scrollWidth - 4) best = cards.length - 1;
      dots.forEach(function (d, i) { d.classList.toggle('on', i === best); });
    };
    rail.addEventListener('scroll', function () { win.requestAnimationFrame(on); }, { passive: true });
  };

  // ---------- Page d'un match : « Suivre » sous chaque équipe (équipes suivies, enregistrées dans le compte) ----------
  var initFollow = function (scope) {
    var btns = $$('button[data-follow]', scope);
    if (!btns.length) return;
    var show = function (b, on) {
      b.classList.toggle('on', on);
      b.querySelector('span').textContent = on ? T.followed : T.follow;
      b.setAttribute('aria-label', fmt(on ? T.unfollow_team : T.follow_team, { n: b.dataset.follow }));
    };
    var render = function () {
      var fav = Favs.teams();
      btns.forEach(function (b) { show(b, fav.indexOf(b.dataset.follow) >= 0); });
    };
    btns.forEach(function (b) {
      b.addEventListener('click', function () {
        if (!Favs.prof()) { toast(T.fav_signin); return; }
        var on = !b.classList.contains('on');
        show(b, on);
        Favs.set('team', b.dataset.follow, on).then(function (ok) { if (!ok) render(); });
      });
    });
    // Équipe suivie mais notifications éteintes sur ce téléphone : proposées ici, en un geste
    var ask = scope.querySelector('#ask-push');
    var offer = function () {
      var fav = Favs.teams();
      if (!btns.some(function (b) { return fav.indexOf(b.dataset.follow) >= 0; })) { ask.hidden = true; return; }
      Push.sync().catch(noop).then(Push.state).then(function (st) {
        ask.dataset.state = st;
        ask.hidden = (st !== 'off' && st !== 'lost') || local.get('pb-push') === 'on' ||
          Date.now() - (+local.get('pb-ask-no') || 0) < 30 * 864e5;
      }).catch(noop);
    };
    if (ask) {
      var go = ask.querySelector('#ask-push-go');
      go.addEventListener('click', function () {
        go.disabled = true;
        Push.enable().then(function () { ask.hidden = true; toast(T.push_on); }, function (e) {
          if (e && e.code === 'denied') { ask.hidden = true; toast(T.push_blocked); } else toast(T.error);
        }).then(function () { go.disabled = false; });
      });
      ask.querySelector('#ask-push-no').addEventListener('click', function () {
        local.set('pb-ask-no', String(Date.now()));
        ask.hidden = true;
      });
    }
    var update = function () { render(); if (ask) offer(); };
    update();
    Acct.on(update, function () { return btns[0].isConnected; });
  };

  // ---------- Page match : onglets ----------
  var initTabs = function (scope) {
    var tabNav = scope.querySelector('.ptabs');
    if (!tabNav) return;
    var links = $$('a', tabNav);
    var panels = links.map(function (a) { return scope.querySelector('#' + a.hash.slice(1)); });
    var anchor = scope.querySelector('#tabs-anchor');
    tabNav.setAttribute('role', 'tablist');
    links.forEach(function (a, i) {
      a.setAttribute('role', 'tab');
      a.setAttribute('aria-controls', panels[i].id);
      panels[i].setAttribute('role', 'tabpanel');
      panels[i].setAttribute('aria-labelledby', a.id);
      panels[i].removeAttribute('aria-label');
    });
    var show = function (i, user) {
      links.forEach(function (a, j) {
        var on = i === j;
        a.classList.toggle('on', on);
        a.setAttribute('aria-selected', on);
        a.tabIndex = on ? 0 : -1;
        panels[j].hidden = !on;
      });
      tabNav.scrollTo({ left: links[i].offsetLeft - links[0].offsetLeft, behavior: user && !reduced.matches ? 'smooth' : 'auto' });
      if (user) {
        history.replaceState(history.state, '', i ? links[i].hash : location.pathname + location.search);
        var top = anchor.getBoundingClientRect().top + win.scrollY;
        if (win.scrollY > top) win.scrollTo(0, top);
      }
    };
    tabNav.addEventListener('click', function (e) {
      var a = e.target.closest('a');
      if (!a) return;
      e.preventDefault();
      show(links.indexOf(a), true);
    });
    tabNav.addEventListener('keydown', function (e) {
      var i = links.indexOf(doc.activeElement);
      if (i < 0 || (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft')) return;
      var j = (i + (e.key === 'ArrowRight' ? 1 : links.length - 1)) % links.length;
      show(j, true);
      links[j].focus();
      e.preventDefault();
    });
    $$('[data-tab]', scope).forEach(function (a) {
      if (a.closest('.tabbar')) return;
      a.addEventListener('click', function (e) {
        var i = panels.map(function (p) { return p.id; }).indexOf(a.dataset.tab);
        if (i < 0) return;
        e.preventDefault();
        show(i, true);
      });
    });
    var start = links.map(function (a) { return a.hash; }).indexOf(location.hash);
    show(start > 0 ? start : 0, false);
  };

  // ---------- Compare ta cote ----------
  var initCompare = function (scope) {
    var cmp = scope.querySelector('#compare');
    if (!cmp) return;
    var data = {};
    try { data = JSON.parse(scope.querySelector('#cmp-data').textContent); } catch (e) { return; }
    var select = scope.querySelector('#cmp-sel');
    var input = scope.querySelector('#cmp-odds');
    var chance = scope.querySelector('#cmp-chance');
    var out = scope.querySelector('#cmp-verdict');
    var txt = out.querySelector('.v-txt');
    var nf = new Intl.NumberFormat(loc, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    var pct = function (p) { var v = Math.round(p * 100); return lang === 'fr' ? v + ' %' : v + '%'; };
    var run = function () {
      var it = data.items[select.value];
      if (!it) return;
      chance.textContent = fmt(T.chance, { p: pct(it.p), fair: nf.format(it.fair) });
      var raw = input.value.trim().replace(',', '.');
      if (!raw) { out.hidden = true; return; }
      var odds = parseFloat(raw);
      var kind, msg;
      if (!isFinite(odds) || odds <= 1 || !/^\d+(\.\d*)?$/.test(raw)) {
        kind = 'warn';
        msg = '<b>' + T.v_invalid + '</b>' + T.colon + T.v_invalid_txt;
      } else {
        var r = odds / it.fair;
        kind = r >= 1.02 ? 'good' : r >= 0.98 ? 'fair' : 'bad';
        msg = '<b>' + T['v_' + kind] + '</b>' + T.colon +
          fmt(T['v_' + kind + '_txt'], { odds: nf.format(odds), fair: nf.format(it.fair), m: pct(1 - r) }) +
          ' ' + T.v_note + (data.source === 'model' ? ' ' + T.v_model : '');
      }
      out.className = 'verdict ' + kind;
      txt.innerHTML = msg;
      out.hidden = false;
    };
    select.addEventListener('change', run);
    input.addEventListener('input', run);
    run();
  };

  // ---------- Partager un match ----------
  doc.addEventListener('click', function (e) {
    if (!e.target.closest('.share')) return;
    var url = location.href.split('#')[0];
    if (navigator.share) {
      navigator.share({ title: doc.title, url: url }).catch(noop);
    } else if (navigator.clipboard) {
      navigator.clipboard.writeText(url).then(function () { toast(T.link_copied); }, noop);
    }
  });

  var flash = function (scope, msg, kind) {
    var el = scope.querySelector('#flash');
    if (!el) { toast(msg); return; }
    el.className = 'flash' + (kind ? ' ' + kind : '');
    el.textContent = msg;
    el.hidden = false;
  };
  var params = function () {
    var o = {};
    location.search.slice(1).split('&').forEach(function (kv) {
      if (!kv) return;
      var p = kv.split('=');
      o[decodeURIComponent(p[0])] = decodeURIComponent((p[1] || '').replace(/\+/g, ' '));
    });
    return o;
  };
  var cleanUrl = function () { history.replaceState(history.state, '', location.pathname + location.hash); };
  var untilTxt = function (s) { return F.date.format(new Date(s.profile.premium_until)); };

  // ---------- Mon compte ----------
  var initAccount = function (scope) {
    var box = scope.querySelector('#acct');
    if (!box) return;
    var api = Acct.api;
    var adult = box.querySelector('#adult');
    var gbtn = box.querySelector('#google');
    var ver = box.querySelector('#app-ver');
    if (ver && win.ProbalisAndroid) {
      try { ver.textContent = T.app_version_android.replace('{v}', win.ProbalisAndroid.versionName()); } catch (e) {}
    }
    var render = function (s) {
      box.dataset.state = s && s.user ? 'in' : 'out';
      if (!s || !s.user) { gbtn.disabled = false; return; }
      var u = s.user;
      var p = s.profile || {};
      box.querySelector('#acct-name').textContent = p.username ? '@' + p.username : u.name || u.email;
      box.querySelector('#acct-email').textContent = u.email || '';
      var av = box.querySelector('#acct-avatar');
      av.textContent = '';
      av.style.background = '';
      if (avSrc(p.avatar)) av.innerHTML = '<img src="' + avSrc(p.avatar) + '" alt="">';
      else if (u.avatar) {
        var img = doc.createElement('img');
        img.alt = '';
        img.referrerPolicy = 'no-referrer';
        img.src = u.avatar;
        img.onerror = function () { av.textContent = (u.name || '?').charAt(0).toUpperCase(); };
        av.appendChild(img);
      } else av.textContent = (u.name || u.email || '?').charAt(0).toUpperCase();
      var prem = Acct.premium(s);
      var badge = box.querySelector('#plan-badge');
      badge.className = 'plan-badge' + (prem ? ' prem' : '');
      badge.textContent = prem ? T.plan_premium : T.plan_free;
      var pt = box.querySelector('#plan-text');
      pt.textContent = prem ? fmt(T.premium_until, { d: untilTxt(s) }) : pt.dataset.free;
      var cta = box.querySelector('#plan-cta');
      cta.querySelector('span').textContent = prem ? cta.dataset.extend : cta.dataset.go;
      var dp = box.querySelector('#demo-premium');
      if (dp) dp.checked = prem;
      $$('[data-pref]', box).forEach(function (el) {
        var k = el.dataset.pref;
        if (el.type === 'checkbox') el.checked = !!p[k];
        else if (p[k]) el.value = p[k];
      });
      var pm = Array.isArray(p.push_moments) ? p.push_moments : null;
      $$('.pm-chip', box).forEach(function (b) { b.setAttribute('aria-pressed', String(!pm || pm.indexOf(b.dataset.moment) >= 0)); });
      var fav = p.favorite_leagues || [];
      $$('.fav-chip[data-league]', box).forEach(function (b) { b.setAttribute('aria-pressed', fav.indexOf(b.dataset.league) >= 0); });
      var ft = p.favorite_teams || [];
      var tb = box.querySelector('#fav-teams');
      if (tb) {
        tb.innerHTML = ft.map(function (n) {
          var lbl = esc(fmt(T.unfollow_team, { n: n }));
          var c = crests[n];
          var pic = c && c.i ? '<span class="me-tl' + (c.d ? ' dk' : '') + '"><img src="' + esc(c.i) + '" alt="" loading="lazy"></span>'
            : '<span class="me-tl me-ti"' + (c && c.k ? ' style="background:' + esc(c.k) + '"' : '') + '>' + esc((c && c.c) || n.slice(0, 2).toUpperCase()) + '</span>';
          return '<div class="me-team">' + pic + '<b>' + esc(n) + '</b><button type="button" data-team="' + esc(n) + '" aria-label="' + lbl + '" title="' + lbl + '">' + IC_X + '</button></div>';
        }).join('');
        box.querySelector('#fav-teams-none').hidden = ft.length > 0;
      }
      var fn = box.querySelector('#favs-none');
      if (fn) fn.hidden = fav.length > 0;
      var set = function (id, v) { var el = box.querySelector(id); if (el) el.textContent = v; };
      set('#me-nteams', ft.length);
      set('#me-nleagues', fav.length);
      if (p.created_at) set('#me-since', new Date(p.created_at).toLocaleDateString(lang === 'en' ? 'en-GB' : 'fr-FR', { month: 'short', year: 'numeric' }));
      var mb = box.querySelector('#me-badge');
      if (mb) { mb.className = 'plan-badge me-badge' + (prem ? ' prem' : ''); mb.textContent = prem ? T.plan_premium : T.plan_free; }
      var adm = box.querySelector('#admin-link');
      if (adm) adm.hidden = p.role !== 'admin';
    };
    // Logos des équipes suivies : repris des données de l'accueil guidé
    var crests = {};
    fetch('/data/onb-' + lang + '.json').then(function (r) { return r.ok ? r.json() : null; }).then(function (d) {
      if (!d) return;
      var add = function (l) { (l.teams || []).forEach(function (o) { if (o && o.n && (!crests[o.n] || (!crests[o.n].i && o.i))) crests[o.n] = o; }); };
      (d.foot || []).forEach(function (sct) { sct.leagues.forEach(add); });
      (d.basket || []).forEach(add);
      if (Acct.get()) render(Acct.get());
    }).catch(noop);
    var openEdit = function () {
      var s = Acct.get();
      if (!s || !s.user) return;
      var o = T.onb || {}, p = s.profile || {};
      var cur = avSrc(p.avatar) ? p.avatar : AV_KEYS[0], ok = true, seq = 0, timer;
      var m = doc.createElement('div');
      m.className = 'onb onb-mini me-modal';
      m.setAttribute('role', 'dialog');
      m.setAttribute('aria-modal', 'true');
      m.innerHTML = '<div class="onb-body"><form class="onb-form onb-ps" novalidate><h2>' + esc(T.me_title) + '</h2>' +
        '<div class="onb-avbig"><img src="' + avSrc(cur) + '" alt=""></div>' +
        '<div class="onb-uname"><span>@</span><input type="text" class="onb-in onb-un" autocomplete="username" value="' + esc(p.username || '') + '"></div>' +
        '<p class="onb-ust" role="status"></p><div class="onb-avs">' + AV_KEYS.map(function (k) {
          return '<button type="button" class="onb-av' + (k === cur ? ' on' : '') + '" data-av="' + k + '"><img src="' + avSrc(k) + '" alt="" loading="lazy"></button>';
        }).join('') + '</div><div class="me-btns"><button type="button" class="me-cancel" data-x>' + esc(T.me_cancel) + '</button>' +
        '<button type="submit" class="onb-big">' + esc(T.me_save) + '</button></div></form></div>';
      doc.body.appendChild(m);
      var inp = m.querySelector('.onb-un'), st = m.querySelector('.onb-ust'), sv = m.querySelector('[type="submit"]');
      var close = function () { m.remove(); };
      m.addEventListener('click', function (e) {
        if (e.target === m || e.target.closest('[data-x]')) { close(); return; }
        var b = e.target.closest('[data-av]');
        if (!b) return;
        cur = b.dataset.av;
        $$('[data-av]', m).forEach(function (x) { x.classList.toggle('on', x === b); });
        m.querySelector('.onb-avbig img').src = avSrc(cur);
      });
      inp.addEventListener('input', function () {
        var v = inp.value.trim();
        ok = false; sv.disabled = true; st.className = 'onb-ust';
        if (!/^[A-Za-z0-9_.]{3,20}$/.test(v)) { st.textContent = o.ps_bad || ''; st.classList.add('bad'); return; }
        var n = ++seq;
        clearTimeout(timer);
        timer = setTimeout(function () {
          api.usernameFree(v).then(function (free) {
            if (n !== seq) return;
            ok = free; sv.disabled = !free;
            st.textContent = free ? '✓ ' + (o.ps_free || '') : o.ps_taken || ''; st.classList.add(free ? 'ok' : 'bad');
          }, noop);
        }, 350);
      });
      m.querySelector('form').addEventListener('submit', function (e) {
        e.preventDefault();
        if (!ok) return;
        sv.disabled = true;
        api.update({ username: inp.value.trim(), avatar: cur }).then(function () { close(); toast(T.saved); },
          function () { sv.disabled = false; st.textContent = o.ps_taken || T.error; st.className = 'onb-ust bad'; });
      });
    };
    box.querySelector('#me-edit') && box.querySelector('#me-edit').addEventListener('click', openEdit);
    box.querySelector('#acct-avatar').addEventListener('click', openEdit);

    var s0 = Acct.get();
    var returning = /[?&]code=/.test(location.search);
    var check = !Acct.demo && (Acct.hasToken() || returning);
    if (check && !s0) box.dataset.state = '';  // squelette le temps de vérifier la connexion
    else render(s0);
    Acct.on(render, function () { return box.isConnected; });

    var afterLogin = function (s) {
      if (!s || !s.user) return;
      var steps = Promise.resolve(s);
      var patch = {};
      if (local.get('pb-adult') === '1' && !s.profile.is_adult) patch.is_adult = true;
      local.del('pb-adult');
      // Fuseau horaire du téléphone : pour écrire l'heure des matchs dans les e-mails
      var tz = ''; try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch (e) {}
      if (tz && s.profile.tz !== tz) patch.tz = tz;
      if (!s.profile.country) patch.country = guessCountry();
      if (Object.keys(patch).length) steps = steps.then(function () { return api.update(patch); }).catch(noop);
      if (!s.profile.welcome_sent_at) {
        api.welcome().catch(noop);
        toast(fmt(T.welcome, { n: (s.user.name || '').split(' ')[0] || '' }));
      }
      steps = steps.then(function () { return Member.start(true); }).catch(noop);
      var next = local.get('pb-next');
      if (next) { local.del('pb-next'); steps.then(function () { router.go(next); }); }
      return steps;
    };

    // Retour d'un paiement
    var q = params();
    var payReturn = function () {
      // Stripe revient avec ?paiement=ok&session_id=… ; Flutterwave avec ?status=…&tx_ref=…&transaction_id=…
      if (q.paiement === 'annule' || q.status === 'cancelled' || q.status === 'failed') { flash(scope, T.pay_cancel, 'warn'); cleanUrl(); return; }
      if (q.paiement !== 'ok' && !q.transaction_id) return;
      // SasPay revient avec ?paiement=ok&sp=<n° du paiement Probalis>
      flash(scope, T.pay_pending);
      var tries = 0;
      var confirmP = q.sp ? api.confirm({ provider: 'saspay', payment_id: q.sp })
        : q.session_id ? api.confirm({ provider: 'stripe', session_id: q.session_id })
        : q.transaction_id ? api.confirm({ provider: 'flutterwave', transaction_id: q.transaction_id, tx_ref: q.tx_ref || '' })
          : Promise.resolve();
      cleanUrl();
      var poll = function () {
        api.session().then(function (s) {
          if (Acct.premium(s)) { flash(scope, fmt(T.pay_ok, { d: untilTxt(s) })); return; }
          if (++tries < 8) setTimeout(poll, 3500); else flash(scope, T.pay_slow, 'warn');
        }, function () { flash(scope, T.pay_slow, 'warn'); });
      };
      confirmP.then(poll, poll);
    };

    // Lien « Me désinscrire » d'une alerte : marche même sans être connecté (lien signé)
    if (q.desabo && q.u && q.t) {
      var kind = q.desabo === 'reminders' ? 'reminders' : 'news';
      var unsub = Acct.demo ? Promise.resolve(true) : fetch(CFG.sb.url + '/functions/v1/unsubscribe', {
        method: 'POST', headers: { 'Content-Type': 'application/json', apikey: CFG.sb.key },
        body: JSON.stringify({ u: q.u, k: kind, t: q.t }) }).then(function (r) { return r.ok; });
      cleanUrl();
      unsub.then(function (ok) {
        flash(scope, ok ? T['unsub_' + kind] : T.unsub_bad, ok ? undefined : 'warn');
        var st = Acct.get();
        if (ok && !Acct.demo && st && st.user && st.user.id === q.u) api.session().then(render, noop);
      }, function () { flash(scope, T.error, 'bad'); });
    }

    // Compte administrateur : il ne sert que dans Probalis Office ; retour à l'accueil, qui l'explique
    var adminOut = function (e) {
      if (!(e && e.code === 'admin')) return false;
      local.set('pb-adm', '1');
      local.del('pb-next');
      location.replace('/' + lang + '/');
      return true;
    };
    // Lien « mot de passe oublié » reçu par e-mail (?mdp=…) : connexion, puis choix du nouveau mot de passe
    if (q.mdp && !Acct.demo) {
      var tok = q.mdp;
      cleanUrl();
      api.recover(tok).then(function (s) { render(s); newPassword(); }, function (e) {
        if (adminOut(e)) return;
        render(Acct.get()); flash(scope, (T.onb && T.onb.mdp_bad) || T.error, 'warn');
        root.classList.add('gate');
        Onb.check();
      });
    } else if (check) {
      api.session().then(function (s) {
        render(s);
        if (s && returning) { cleanUrl(); afterLogin(s); }
        payReturn();
      }, function (e) { if (adminOut(e)) return; render(Acct.get()); flash(scope, T.error, 'bad'); });
    } else payReturn();

    gbtn.addEventListener('click', function () {
      if (!adult.checked) {
        var lab = adult.closest('.adult');
        lab.classList.remove('shake');
        void lab.offsetWidth;
        lab.classList.add('shake');
        toast(T.adult_required);
        adult.focus();
        return;
      }
      local.set('pb-adult', '1');
      gbtn.disabled = true;
      api.signIn().then(function (s) {
        if (Acct.demo) { toast(T.demo_welcome); afterLogin(Object.assign({}, s, { profile: Object.assign({}, s.profile, { welcome_sent_at: 'x' }) })); }
      }, function () { gbtn.disabled = false; toast(T.error); });
    });

    var newPassword = function () {
      var o = T.onb || {};
      var m = doc.createElement('div');
      m.className = 'onb onb-mini';
      m.setAttribute('role', 'dialog');
      m.setAttribute('aria-modal', 'true');
      m.innerHTML = '<div class="onb-body"><form class="onb-form onb-auth" novalidate><h2>' + esc(o.mdp_h || '') + '</h2>' +
        '<input type="password" class="onb-in onb-pwd" autocomplete="new-password" placeholder="' + esc(o.au_pw || '') + '">' +
        '<button type="submit" class="onb-big">' + esc(o.mdp_btn || 'OK') + '</button><p class="onb-err" role="alert"></p></form></div>';
      doc.body.appendChild(m);
      var f = m.querySelector('form'), inp = m.querySelector('input');
      inp.focus();
      f.addEventListener('submit', function (e) {
        e.preventDefault();
        if ((inp.value || '').length < 8) { m.querySelector('.onb-err').textContent = o.au_e_pw || ''; return; }
        f.querySelector('button').disabled = true;
        api.setPassword(inp.value).then(function () { m.remove(); toast(o.mdp_ok || T.saved); Onb.check(); },
          function () { f.querySelector('button').disabled = false; m.querySelector('.onb-err').textContent = T.error; });
      });
    };

    var saveTimer;
    var savePatch = function (patch, undo) {
      api.update(patch).then(function () { toast(T.saved); }, function () { if (undo) undo(); toast(T.error); });
    };
    $$('[data-pref]', box).forEach(function (el) {
      el.addEventListener('change', function () {
        var k = el.dataset.pref;
        var patch = {};
        if (el.type === 'checkbox') {
          patch[k] = el.checked;
          savePatch(patch, function () { el.checked = !el.checked; });
        } else if (k === 'lang') {
          api.update({ lang: el.value }).then(function () { location.href = '/' + el.value + '/compte.html'; }, function () { toast(T.error); });
        }
      });
    });
    // Moments des alertes de match (1 h avant, coup d'envoi, buts, cartons rouges, mi-temps, fin) : tous = null
    var pmBox = box.querySelector('#push-moments');
    if (pmBox) pmBox.addEventListener('click', function (e) {
      var b = e.target.closest('.pm-chip');
      if (!b) return;
      var on = b.getAttribute('aria-pressed') !== 'true';
      b.setAttribute('aria-pressed', String(on));
      var all = $$('.pm-chip', pmBox);
      var list = all.filter(function (x) { return x.getAttribute('aria-pressed') === 'true'; }).map(function (x) { return x.dataset.moment; });
      if (!list.length) { b.setAttribute('aria-pressed', 'true'); toast(T.pm_none); return; }
      savePatch({ push_moments: list.length === all.length ? null : list }, function () { b.setAttribute('aria-pressed', String(!on)); });
    });
    box.querySelector('#favs').addEventListener('click', function (e) {
      var b = e.target.closest('.fav-chip');
      if (!b) return;
      b.setAttribute('aria-pressed', b.getAttribute('aria-pressed') !== 'true');
      clearTimeout(saveTimer);
      saveTimer = setTimeout(function () {
        var list = $$('.fav-chip[data-league][aria-pressed="true"]', box).map(function (x) { return x.dataset.league; });
        savePatch({ favorite_leagues: list });
      }, 700);
    });
    var ftb = box.querySelector('#fav-teams');
    if (ftb) ftb.addEventListener('click', function (e) {
      var b = e.target.closest('[data-team]');
      if (!b) return;
      b.disabled = true;
      Favs.set('team', b.dataset.team, false).then(function (ok) { if (!ok) b.disabled = false; });
    });
    var dp = box.querySelector('#demo-premium');
    if (dp) dp.addEventListener('change', function () {
      api.update({ premium_until: dp.checked ? new Date(Date.now() + 7 * 864e5).toISOString() : null });
    });
    box.querySelector('#signout').addEventListener('click', function () {
      api.signOut().then(function () { toast(T.signed_out); win.scrollTo(0, 0); });
    });
    box.querySelector('#delete').addEventListener('click', function () {
      if (!win.confirm(T.delete_confirm)) return;
      api.remove().then(function () { toast(T.deleted); win.scrollTo(0, 0); }, function () { toast(T.error); });
    });
  };

  // ---------- Offres Premium ----------
  var initPremium = function (scope) {
    var plansEl = scope.querySelector('#plans');
    if (!plansEl) return;
    var select = scope.querySelector('#pay-country');
    var payBtn = scope.querySelector('#pay-btn');
    var methods = scope.querySelector('#pay-methods');
    var secure = scope.querySelector('#pay-secure');
    var plan = 'month';
    var off = null; // réglages de l'essai et des promotions (Probalis Office)
    var pct = function () {
      if (!off || !(off.promo_pct > 0)) return 0;
      return off.promo_until && Date.parse(off.promo_until) < Date.now() ? 0 : Math.min(90, off.promo_pct);
    };
    // Même arrondi que le serveur (_shared/payments.ts, discounted) : le prix affiché est celui payé
    var promo = function (x, c) {
      var p = pct();
      if (!p) return x;
      var y = x * (1 - p / 100);
      if (c.decimals) return Math.max(0.5, Math.round(y * 100) / 100);
      var step = y >= 1000 ? 50 : y >= 100 ? 10 : 1;
      return Math.max(step, Math.round(y / step) * step);
    };
    // Paiement en ligne pas encore branché : le bouton ouvre WhatsApp avec un message prêt
    var wa = payBtn && payBtn.getAttribute('data-wa');
    // Paiement en ligne (SasPay) : les pays sans paiement en ligne (provider « whatsapp ») passent par WhatsApp
    var waNum = wa || CFG.wa;
    // Moyen de paiement réel du pays : SasPay seulement dans les pays qu'il couvre (même règle que le serveur, offer())
    var provOf = function (c) { return c && c.provider === 'saspay' && !(P.saspay || {})[select.value] ? 'whatsapp' : c && c.provider; };
    var viaWa = function () { var c = P.currencies[currencyOf(select.value)]; return !!wa || !!(provOf(c) === 'whatsapp' && waNum); };
    var names = null;
    try { names = new Intl.DisplayNames([lang], { type: 'region' }); } catch (e) {}
    var countries = Object.keys(P.countries).map(function (c) { return { c: c, n: names ? names.of(c) : c }; });
    countries.sort(function (a, b) { return a.n.localeCompare(b.n, lang); });
    countries.forEach(function (o) {
      var opt = doc.createElement('option');
      opt.value = o.c;
      opt.textContent = o.n;
      select.appendChild(opt);
    });
    var s = Acct.get();
    select.value = (s && s.profile && s.profile.country && P.countries[s.profile.country]) ? s.profile.country : guessCountry();
    var render = function () {
      var code = currencyOf(select.value);
      var c = P.currencies[code];
      if (!c) return;
      var p = pct();
      $$('[data-price]', scope).forEach(function (el) {
        var k = el.dataset.price;
        el.textContent = money(promo(c[k], c), code, c.decimals);
        var old = el.parentNode.querySelector('.was');
        if (p) {
          if (!old) { old = doc.createElement('s'); old.className = 'was num'; el.parentNode.insertBefore(old, el); }
          old.textContent = money(c[k], code, c.decimals);
        } else if (old) old.remove();
      });
      var pb = scope.querySelector('#promo-band');
      if (pb) {
        pb.hidden = !p;
        if (p) pb.querySelector('span').textContent = fmt(off.promo_until ? T.promo_until : T.promo_on,
          { n: p, name: off.promo_label || T.promo_name, d: off.promo_until ? new Date(Date.parse(off.promo_until)).toLocaleDateString(lang, { day: 'numeric', month: 'long' }) : '' });
      }
      $$('[data-perday]', scope).forEach(function (el) {
        var k = el.dataset.perday;
        var days = (P.plans[k] || { days: 1 }).days;
        el.textContent = fmt(T.per_day, { p: money(promo(c[k], c) / days, code, c.decimals ? 2 : 0) });
      });
      var monthDay = c.month / (P.plans.month || { days: 30 }).days;
      $$('[data-save]', scope).forEach(function (el) {
        var k = el.dataset.save;
        var n = Math.round((1 - c[k] / (P.plans[k] || { days: 1 }).days / monthDay) * 100);
        el.hidden = !(n >= 5);
        el.textContent = fmt(T.save, { n: n });
      });
      $$('.plan', plansEl).forEach(function (b) {
        var on = b.dataset.plan === plan;
        b.classList.toggle('on', on);
        b.setAttribute('aria-checked', on);
      });
      if (wa) { payBtn.setAttribute('href', waLink()); return; }
      methods.textContent = methods.dataset[provOf(c)] || methods.textContent;
      secure.textContent = secure.dataset[provOf(c)] || secure.textContent;
      payBtn.querySelector('span').textContent = fmt(T.pay_btn, { p: money(promo(c[plan], c), code, c.decimals) });
      renderTrial();
    };
    // ---- Essai gratuit : moyen de paiement SasPay donné au début, demande de paiement automatique à la fin ----
    var tBox = scope.querySelector('#trial');
    var choice = scope.querySelector('#pay-choice');
    var payZone = scope.querySelector('#pay-zone');
    var mode = 'trial';
    var canTrial = function () {
      var st = Acct.get();
      var pr = st && st.profile;
      return !!(off && off.trial_on && (P.saspay || {})[select.value] && P.currencies[currencyOf(select.value)] &&
        !(pr && pr.trial_used_at) && !Acct.premium(st));
    };
    var renderTrial = function () {
      if (!tBox) return;
      var can = canTrial();
      if (choice) {
        choice.hidden = !can;
        choice.querySelector('.pc-t').textContent = fmt(T.choice_trial, { n: (off && off.trial_days) || 7 });
        $$('.pc', choice).forEach(function (b) { var on = b.dataset.mode === mode; b.classList.toggle('on', on); b.setAttribute('aria-checked', on); });
      }
      var trialMode = can && mode === 'trial';
      var ph = scope.querySelector('.plans-head h2');
      if (ph) { if (!ph.dataset.base) ph.dataset.base = ph.textContent; ph.textContent = trialMode ? T.trial_after : ph.dataset.base; }
      if (payZone) payZone.hidden = trialMode;
      // Pendant le choix de l'essai, le forfait choisi est celui qui suivra l'essai (pas le pass 1 jour)
      var dayBtn = plansEl.querySelector('.plan[data-plan="day"]');
      if (dayBtn) dayBtn.hidden = trialMode;
      if (trialMode && plan === 'day') { plan = 'month'; render(); return; }
      if (!tBox) return;
      var st = Acct.get();
      var pr = st && st.profile;
      var sp = (P.saspay || {})[select.value];
      var code = currencyOf(select.value);
      var c = P.currencies[code];
      var tp = mode === 'trial' && plan !== 'day' ? plan : (off && off.trial_plan) || 'month';
      if (running && pr.trial_plan) tp = pr.trial_plan;
      var running = pr && pr.trial_until && Date.parse(pr.trial_until) > Date.now();
      var on = tBox.querySelector('.tr-on'), start = tBox.querySelector('.tr-start');
      on.hidden = !(running);
      start.hidden = !trialMode;
      tBox.hidden = on.hidden && start.hidden;
      if (tBox.hidden) return;
      var price = money(promo(c[tp], c), code, c.decimals);
      var passName = T['pass_' + tp] || tp;
      if (running) {
        var d = new Date(Date.parse(pr.trial_until)).toLocaleDateString(lang, { weekday: 'long', day: 'numeric', month: 'long' });
        tBox.querySelector('.tr-state').textContent = pr.trial_cancelled_at ? fmt(T.trial_stopped, { d: d })
          : fmt(pr.trial_method === 'card' ? T.trial_running_card : T.trial_running, { d: d, p: price, pass: passName });
        tBox.querySelector('.tr-cancel').hidden = !!(pr.trial_cancelled_at || pr.trial_charged_at);
        return;
      }
      tBox.querySelector('.tr-title').textContent = fmt(T.trial_title, { n: off.trial_days || 7 });
      tBox.querySelector('.tr-terms').textContent = fmt(T.trial_terms, { n: off.trial_days || 7, p: price, pass: passName });
      var net = tBox.querySelector('.tr-net');
      var keep = net.value;
      net.innerHTML = '';
      sp.networks.forEach(function (x) { var o = doc.createElement('option'); o.value = x[0]; o.textContent = x[1]; net.appendChild(o); });
      if (keep && sp.networks.some(function (x) { return x[0] === keep; })) net.value = keep;
      tBox.querySelector('.tr-dial').textContent = '+' + sp.dial;
      var card = tBox.querySelector('.tr-card');
      card.hidden = !off.cards_on;
      var useCard = off.cards_on && tBox.querySelector('input[name=tr-m][value=card]').checked;
      tBox.querySelector('.tr-momo').hidden = !!useCard;
    };
    if (choice) choice.addEventListener('click', function (e) {
      var b = e.target.closest('.pc');
      if (!b) return;
      mode = b.dataset.mode;
      renderTrial();
    });
    if (tBox) {
      tBox.addEventListener('change', function (e) { if (e.target.name === 'tr-m') renderTrial(); });
      tBox.querySelector('.tr-go').addEventListener('click', function () {
        var st = Acct.get();
        if (!st || !st.user) { toast(T.need_signin); local.set('pb-next', location.pathname); router.go('compte.html'); return; }
        var card = off.cards_on && tBox.querySelector('input[name=tr-m][value=card]').checked;
        var phone = tBox.querySelector('.tr-phone').value.replace(/\D/g, '');
        if (!card && phone.length < 7) { toast(T.trial_phone_bad); tBox.querySelector('.tr-phone').focus(); return; }
        if (!tBox.querySelector('.tr-ok').checked) { toast(T.trial_need_ok); return; }
        var btn = tBox.querySelector('.tr-go');
        btn.disabled = true;
        Acct.api.trial({ action: 'start', country: select.value, plan: plan, method: card ? 'card' : 'momo', network: tBox.querySelector('.tr-net').value, phone: phone })
          .then(function () {
            btn.disabled = false;
            flash(scope, fmt(T.trial_started, { d: untilTxt(Acct.get()) }));
            win.scrollTo({ top: 0, behavior: reduced.matches ? 'auto' : 'smooth' });
            renderTrial();
          }, function (er) { btn.disabled = false; toast(T['trial_err_' + (er && er.code)] || T.error); });
      });
      tBox.querySelector('.tr-cancel').addEventListener('click', function () {
        if (!win.confirm(T.trial_cancel_confirm)) return;
        Acct.api.trial({ action: 'cancel' }).then(function () { toast(T.trial_cancelled); renderTrial(); }, function () { toast(T.error); });
      });
    }
    var waLink = function () {
      var code = currencyOf(select.value);
      var c = P.currencies[code] || {};
      var b = plansEl.querySelector('.plan[data-plan="' + plan + '"] b');
      var st = Acct.get();
      var u = st && st.user;
      var msg = fmt(T.wa_msg, {
        plan: b ? b.textContent.trim() : plan,
        price: c[plan] != null ? money(promo(c[plan], c), code, c.decimals) : '',
        who: u ? [u.name, u.email].filter(Boolean).join(' · ') : '—'
      });
      return 'https://wa.me/' + waNum + '?text=' + encodeURIComponent(msg);
    };
    plansEl.addEventListener('click', function (e) {
      var b = e.target.closest('.plan');
      if (!b) return;
      plan = b.dataset.plan;
      render();
    });
    select.addEventListener('change', function () {
      local.set('pb-country', select.value);
      var st = Acct.get();
      if (st && st.user) Acct.api.update({ country: select.value || null }).catch(noop);
      render();
    });
    var showStatus = function (st) {
      if (Acct.premium(st)) flash(scope, fmt(T.already_premium, { d: untilTxt(st) }));
    };
    showStatus(s);
    var q = params();
    if (q.paiement === 'annule') { flash(scope, T.pay_cancel, 'warn'); cleanUrl(); }
    payBtn.addEventListener('click', function (e) {
      var st = Acct.get();
      if (wa) {
        if (!st || !st.user) {
          e.preventDefault();
          toast(T.wa_need_signin);
          local.set('pb-next', location.pathname);
          router.go('compte.html');
          return;
        }
        payBtn.setAttribute('href', waLink());
        toast(T.wa_open);
        return;
      }
      if (!st || !st.user) {
        toast(T.need_signin);
        local.set('pb-next', location.pathname);
        router.go('compte.html');
        return;
      }
      if (viaWa()) { win.open(waLink(), '_blank', 'noopener'); toast(T.wa_open); return; }
      if (Acct.premium(st) && st.profile.trial_until && Date.parse(st.profile.trial_until) > Date.now() && !st.profile.trial_cancelled_at
        && !win.confirm(T.trial_pay_now)) return;
      payBtn.disabled = true;
      if (!Acct.demo) toast(T.pay_redirect);
      Acct.api.checkout(plan, select.value).then(function (r) {
        if (r && r.demo) {
          payBtn.disabled = false;
          flash(scope, fmt(T.demo_paid, { d: untilTxt(Acct.get()) }));
          win.scrollTo({ top: 0, behavior: reduced.matches ? 'auto' : 'smooth' });
        } else if (r && r.url) location.href = r.url;
        else throw new Error('checkout');
      }).catch(function (er) {
        payBtn.disabled = false;
        if (er && /whatsapp/.test(String(er.code || er.message || '')) && waNum) { win.open(waLink(), '_blank', 'noopener'); toast(T.wa_open); return; }
        toast(T.error);
      });
    });
    render();
    Acct.api.offers().then(function (o) { off = o; render(); }, noop);
  };

  // ---------- Gratuit : 1 analyse complète par jour, avec un compte, sur le match choisi ----------
  // Le choix est gardé dans le profil (free_day, free_match) : il suit le compte sur tous ses appareils.
  var Free = {
    today: function () { return dayKey(new Date()); },
    // null : pas connecté ; sinon { m: match choisi aujourd'hui, ou null s'il reste à choisir }
    get: function () {
      var s = Acct.get();
      if (!s || !s.user) return null;
      var p = s.profile || {};
      return { m: p.free_day === Free.today() && p.free_match ? p.free_match : null };
    },
    // Matchs ouverts avec une analyse offerte (parrainage, cadeau), et analyses offertes restantes
    extra: function () { var s = Acct.get(); return (s && s.user && s.profile && s.profile.extra_matches) || []; },
    bonus: function () { var s = Acct.get(); return (s && s.user && s.profile && s.profile.bonus_analyses) || 0; },
    // Nom du match choisi (pour le lien « tu l'as utilisée sur … »), gardé sur le téléphone
    name: function (slug, name) {
      if (name) local.set('pb-free-name', JSON.stringify({ m: slug, n: name }));
      try { var o = JSON.parse(local.get('pb-free-name') || 'null'); return o && o.m === slug ? o.n : null; } catch (e) { return null; }
    }
  };
  var slugOf = function (href) { var r = /match\/([^\/?#]+)\.html/.exec(href || ''); return r ? r[1] : null; };
  var initFree = function (scope) {
    var card = scope.querySelector('#free-card');
    var app = card && card.closest('.app');
    var slug = card && card.dataset.slug;
    var busy = false;
    var use = function () {
      if (busy) return;
      busy = true;
      Acct.api.useFree(slug, Free.today()).then(function () {
        busy = false;
        var f = Free.get();
        if (f && f.m === slug) { Free.name(slug, card.dataset.name); toast(T.free_unlocked); }
        render();
      }, function () { busy = false; toast(T.error); });
    };
    var render = function () {
      var f = Free.get();
      var m = f && f.m;
      var ex = Free.extra();
      $$('.pick', scope).forEach(function (a) {
        var link = a.querySelector('a.pk-main');
        var sl = link && slugOf(link.getAttribute('href'));
        a.classList.toggle('free-ok', !!sl && ((!!m && sl === m) || ex.indexOf(sl) >= 0));
      });
      if (!card) return;
      var mine = !!m && m === slug;
      var extra = !mine && !!f && ex.indexOf(slug) >= 0;
      if (app) app.classList.toggle('free-ok', mine || extra);
      card.dataset.state = !f ? 'signin' : mine ? 'this' : extra ? 'extra' : m ? 'used' : 'new';
      var nb = Free.bonus();
      card.classList.toggle('has-bonus', nb > 0);
      var left = card.querySelector('[data-bonus-left]');
      if (left) left.textContent = fmt(nb === 1 ? T.bonus_left1 : T.bonus_leftN, { n: nb });
      if (m && !mine) {
        var a = card.querySelector('[data-free-link]');
        a.textContent = Free.name(m) || T.free_other;
        a.setAttribute('href', m + '.html');
      }
      // Retour après la connexion lancée depuis ce match : on le débloque directement
      if (f && !m && local.get('pb-free-want') === slug) { local.del('pb-free-want'); use(); }
    };
    render();
    Acct.on(render, function () { return card ? card.isConnected : scope !== doc && scope.isConnected; });
    if (!card) return;
    card.querySelector('#free-use').addEventListener('click', use);
    var bonusBtn = card.querySelector('#bonus-use');
    if (bonusBtn) bonusBtn.addEventListener('click', function () {
      if (busy) return;
      busy = true;
      bonusBtn.disabled = true;
      Acct.api.useBonus(slug).then(function () {
        busy = false;
        bonusBtn.disabled = false;
        toast(T.bonus_done);
        render();
      }, function () { busy = false; bonusBtn.disabled = false; toast(Free.bonus() > 0 ? T.error : T.bonus_none); });
    });
    card.querySelector('#free-signin').addEventListener('click', function () {
      local.set('pb-free-want', slug);
      local.set('pb-next', location.pathname);
      router.go(card.dataset.account);
    });
  };

  // =====================================================================================================
  // Chiffres protégés. La page publique n'a que des formes vides sous cadenas (<!--lk:N--> … <!--/lk-->) :
  // aucun chiffre Premium n'est dans le code de la page. Pour un compte qui y a droit, on demande les vrais
  // blocs au serveur (/lk/…), qui vérifie le compte auprès de Supabase avant de répondre, puis on les remet à
  // leur place. Rien n'est enregistré sur le téléphone (seulement gardé en mémoire quelques minutes).
  // =====================================================================================================
  var Lk = (function () {
    var mem = {};
    var memLvl = null;
    var retried = {};
    // '' : pas connecté ; 'p' : Premium ; 'f' ou 'f:<match>' : gratuit (avec l'analyse gratuite du jour)
    var level = function () {
      var s = Acct.get();
      if (!s || !s.user) return '';
      if (Acct.premium()) return 'p';
      var f = Free.get();
      var ex = Free.extra();
      return 'f' + (f && f.m ? ':' + f.m : '') + (ex.length ? '+' + ex.length + ':' + ex[ex.length - 1] : '');
    };
    var json = function (url) {
      var lvl = level();
      if (memLvl !== lvl) { mem = {}; memLvl = lvl; }
      var hit = mem[url];
      if (hit && Date.now() - hit.t < 5 * 60e3) return hit.p;
      var p = Acct.token().then(function (tok) {
        if (!tok) throw new Error('token');
        return fetch(url, { credentials: 'same-origin', cache: 'no-store', headers: { Authorization: 'Bearer ' + tok } });
      }).then(function (r) {
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.json();
      });
      mem[url] = { p: p, t: Date.now() };
      p.catch(function () { if (mem[url] && mem[url].p === p) delete mem[url]; });
      return p;
    };
    var pageOf = function (path) {
      var rest = path.replace(/^\/[a-z]{2}(\/|$)/, '').replace(/\.html$/, '').replace(/\/$/, '');
      return rest || 'index';
    };
    // Les vrais blocs d'une page pour ce compte : { v: version du site, b: { n° du bloc: html } }, ou null
    var forPage = function (path) {
      var lvl = level();
      if (!lvl) return Promise.resolve(null);
      var pg = pageOf(path);
      var base = '/lk/' + lang + '/';
      if (lvl === 'p') {
        return json(base + pg + '.json').then(function (j) { return { v: j.v, b: j.b || {} }; }, function () { return null; });
      }
      var f = Free.get();
      var parts = [json(base + 'free.json').catch(function () { return null; })];
      if (f && f.m) parts.push(json(base + 'm/' + f.m + '.json').catch(function () { return null; }));
      // Page d'un match ouvert avec une analyse offerte
      var mm = /^match\/([a-z0-9-]+)$/.exec(pg);
      if (mm && (!f || mm[1] !== f.m) && Free.extra().indexOf(mm[1]) >= 0) {
        parts.push(json(base + 'm/' + mm[1] + '.json').catch(function () { return null; }));
      }
      return Promise.all(parts).then(function (all) {
        var out = { v: null, b: {} };
        all.forEach(function (j) {
          if (!j) return;
          out.v = out.v || j.v;
          Object.assign(out.b, (j.p || {})[pg] || {});
        });
        return out.v ? out : null;
      });
    };
    // Données du constructeur de coupons : tous les matchs (Premium), le match de l'analyse gratuite, ou rien
    var ticket = function (src) {
      var lvl = level();
      if (lvl === 'p') return json(src);
      var f = Free.get();
      // Le match du jour et les 10 derniers matchs ouverts avec une analyse offerte (ceux déjà joués n'existent plus)
      var slugs = (f && f.m ? [f.m] : []).concat(Free.extra().slice(-10).reverse())
        .filter(function (x, i, a) { return a.indexOf(x) === i; });
      if (!slugs.length) return Promise.resolve({ matches: [], limited: lvl ? 'none' : 'anon' });
      return Promise.all(slugs.map(function (sl) {
        return json('/lk/' + lang + '/m/' + sl + '.json').then(function (j) { return j.tk || null; }, function () { return null; });
      })).then(function (all) {
        var ms = all.filter(Boolean);
        return { matches: ms, limited: ms.length ? 'free' : 'none' };
      });
    };
    var marks = function (root) {
      var out = [];
      if (!root) return out;
      var w = doc.createTreeWalker(root, 128);  // NodeFilter.SHOW_COMMENT
      var n;
      while ((n = w.nextNode())) if (n.data.slice(0, 3) === 'lk:') out.push(n);
      return out;
    };
    var has = function (root) { return marks(root).length > 0; };
    // Remet les vrais blocs. false si la page et les blocs ne viennent pas de la même version du site.
    var apply = function (app, fr) {
      if (!fr || !fr.b || !app) return true;
      if (app.dataset.v && fr.v && app.dataset.v !== fr.v) return false;
      marks(app).forEach(function (c) {
        var html = fr.b[c.data.slice(3)];
        if (html == null) return;
        var old = [];
        var n = c.nextSibling;
        while (n && !(n.nodeType === 8 && n.data === '/lk')) { old.push(n); n = n.nextSibling; }
        if (!n) return;
        var tpl = doc.createElement('template');
        tpl.innerHTML = html;
        old.forEach(function (x) { x.parentNode.removeChild(x); });
        n.parentNode.insertBefore(tpl.content, n);
      });
      return true;
    };
    // Page d'une autre version (gardée sur le téléphone) : on la recharge une fois
    var stale = function () {
      var k = location.pathname;
      mem = {};
      if (retried[k]) return;
      retried[k] = 1;
      setTimeout(function () { router.reload(); }, 30);
    };
    // Compte qui y a droit : pendant le chargement, les formes brillent (style.css), sans cadenas. Si les vrais chiffres
    // n'arrivent pas (réseau coupé, serveur occupé), les formes restent grises et un message propose de réessayer.
    var settle = function () {
      var app = doc.querySelector('.app');
      var miss = !!app && (level() === 'p' || app.classList.contains('free-ok')) && !!app.querySelector('.lkd');
      root.classList.toggle('lk-off', miss);
      var bar = doc.getElementById('lk-miss');
      if (bar) bar.remove();
      var main = miss && doc.getElementById('main');
      if (!main) return;
      bar = doc.createElement('div');
      bar.id = 'lk-miss';
      bar.className = 'lk-miss';
      bar.setAttribute('role', 'status');
      bar.innerHTML = '<span></span><button type="button" class="btn ghost"></button>';
      bar.firstChild.textContent = T.lk_miss;
      var b = bar.lastChild;
      b.textContent = T.off_retry;
      b.addEventListener('click', function () { b.disabled = true; mem = {}; router.reload(); });
      main.insertBefore(bar, main.firstChild);
    };
    // Premier affichage : on attend un peu les vrais blocs avant de préparer la page, sinon on la recharge à leur arrivée
    var boot = function (start) {
      var app0 = doc.querySelector('.app');
      if (!level() || !has(app0)) { start(); return; }
      var done = false;
      var run = function () { if (app0.isConnected) start(); };
      var t = setTimeout(function () { done = true; run(); }, 1500);
      forPage(location.pathname).then(function (fr) {
        if (!done) {
          done = true;
          clearTimeout(t);
          if (fr && !apply(app0, fr)) stale();
          run();
          settle();
        } else if (app0.isConnected) { if (fr) router.reload(); else settle(); }
      });
    };
    // Compte changé (connexion, Premium, analyse gratuite choisie, déconnexion) : la page est reconstruite
    var lastLvl = level();
    Acct.on(function () {
      var l = level();
      if (l === lastLvl) return;
      lastLvl = l;
      mem = {};
      if (has(doc.querySelector('.app'))) router.reload();
    }, function () { return true; });
    return { level: level, forPage: forPage, ticket: ticket, apply: apply, stale: stale, settle: settle, boot: boot };
  })();

  // =====================================================================================================
  // Ticket : enregistré sur le téléphone, rempli depuis l'onglet Paris, les pages de match et l'onglet Ticket
  // =====================================================================================================
  var MARGIN = 0.05;     // marge moyenne d'un bookmaker sur un marché classique
  var AUTO_LEGS = 10;    // « Cote visée » : essais de 2 à 10 matchs (le ticket, lui, n'a pas de maximum)
  var FREE_LEGS = 3;
  var TIER_RANGE = { safe: [0.68, 0.80], balanced: [0.55, 0.68], bold: [0.36, 0.50] };
  var FAM = { '1x2': 'result', dc: 'dc', dnb: 'result', ou: 'goals', btts: 'btts', tt1: 'team', tt2: 'team', co: 'corners', ca: 'cards',
    // Basket (23/12/2026) : vainqueur, handicap, total de points, points d'une équipe, 1re mi-temps
    bk_ml: 'win', bk_hc: 'spread', bk_ou: 'total', bk_tt1: 'bteam', bk_tt2: 'bteam', bk_ou_1h: 'half' };
  var sportOf = function (m) { return m.sp === 'b' ? 'basket' : 'foot'; };
  var bySafe = function (a, b) { return b.p - a.p; };  // du plus sûr au moins sûr
  var nf2 = new Intl.NumberFormat(loc, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  var oddsTxt = function (x) { return nf2.format(x); };
  var pctTxt = function (p) {
    var v = Math.round(Math.min(p, 0.99) * 100);
    if (p > 0 && v < 1) return lang === 'fr' ? '<1 %' : '<1%';
    return lang === 'fr' ? v + ' %' : v + '%';
  };
  var timesTxt = function (p) {
    if (p >= 0.095) return fmt(T.tk_times, { n: Math.max(1, Math.min(9, Math.round(p * 10))) });
    if (p < 0.005) return T.tk_times_low;  // long ticket : « 1 fois sur 100 » serait bien trop optimiste
    return fmt(T.tk_times100, { n: Math.max(1, Math.round(p * 100)) });
  };
  // « Sur 10 tickets comme celui-ci, environ 2 passent et 8 perdent » : le vrai chiffre du ticket, pas un exemple
  var explainTxt = function (p) {
    var win = function (n) { return n > 1 ? T.tk_winN : T.tk_win1; };
    if (p >= 0.095) {
      var w = Math.max(1, Math.min(9, Math.round(p * 10))), l = 10 - w;
      return fmt(T.tk_explain10, { w: w, l: l, wv: win(w), lv: l > 1 ? T.tk_loseN : T.tk_lose1 });
    }
    if (p < 0.005) return T.tk_explain_low;
    var h = Math.max(1, Math.round(p * 100));
    return fmt(T.tk_explain100, { w: h, wv: win(h) });
  };
  var esc = function (s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  };
  var svg = function (d, size, sw) {
    return '<svg class="ic" width="' + size + '" height="' + size + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="' +
      sw + '" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">' + d + '</svg>';
  };
  var IC_X = svg('<path d="M6 6l12 12M18 6 6 18"/>', 18, 2.6);
  var IC_PLUS = svg('<path d="M12 5v14M5 12h14"/>', 18, 2.6);
  var IC_STAR = svg('<path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1.1 6.2L12 17.3l-5.6 2.9 1.1-6.2L3 9.6l6.2-.9Z"/>', 14, 2.2);
  var RING_C = 2 * Math.PI * 23;
  var ringHtml = function (p, cls) {
    var shown = Math.min(p, 0.99);
    return '<span class="ring' + (cls ? ' ' + cls : '') + '"><svg width="54" height="54" viewBox="0 0 54 54" aria-hidden="true">' +
      '<circle class="trk" cx="27" cy="27" r="23" fill="none" stroke-width="6"/><circle class="val" cx="27" cy="27" r="23" fill="none" ' +
      'stroke-width="6" stroke-linecap="round" stroke-dasharray="' + (RING_C * shown).toFixed(1) + ' ' + RING_C.toFixed(1) +
      '" transform="rotate(-90 27 27)"/></svg><b>' + pctTxt(p) + '</b></span>';
  };
  var whenTxt = function (ko) { var d = new Date(ko); return shortDay(d) + ' ' + F.time.format(d); };

  var Coupon = {
    KEY: 'pb-coupon',
    fns: [],
    get: function () {
      var legs = [];
      try { legs = JSON.parse(local.get(Coupon.KEY) || '[]'); } catch (e) {}
      if (!Array.isArray(legs)) return [];
      var old = Date.now() - 3 * 864e5;  // matchs joués il y a plus de 3 jours : retirés tout seuls
      return legs.filter(function (l) { return l && l.id && l.mid && l.p > 0 && new Date(l.ko).getTime() > old; });
    },
    set: function (legs) { local.set(Coupon.KEY, JSON.stringify(legs)); Coupon.badge(); Coupon.emit(); },
    has: function (id) { return Coupon.get().some(function (l) { return l.id === id; }); },
    add: function (leg) {
      if (new Date(leg.ko).getTime() <= Date.now()) { toast(T.tk_started); return false; }
      var legs = Coupon.get();
      var i = legs.map(function (l) { return l.mid; }).indexOf(leg.mid);
      if (i >= 0) {  // un seul pari par match : le nouveau remplace l'ancien
        legs[i] = leg;
        Coupon.set(legs);
        toast(fmt(T.tk_replaced, { n: legs.length }));
        return true;
      }
      legs.push(leg);
      Coupon.set(legs);
      toast(fmt(T.tk_added, { n: legs.length }));
      return true;
    },
    remove: function (id, quiet) {
      Coupon.set(Coupon.get().filter(function (l) { return l.id !== id; }));
      if (!quiet) toast(T.tk_removed);
    },
    load: function (legs) {
      var now = Date.now();
      Coupon.set(legs.filter(function (l) { return new Date(l.ko).getTime() > now; }));
      toast(T.tk_loaded);
    },
    badge: function () {
      var n = Coupon.get().length;
      $$('.tabbar a[data-tab="ticket"]').forEach(function (a) {
        if (n) a.setAttribute('data-count', n); else a.removeAttribute('data-count');
      });
    },
    on: function (fn, alive) { Coupon.fns.push({ fn: fn, alive: alive }); },
    emit: function () {
      Coupon.fns = Coupon.fns.filter(function (l) { return l.alive(); });
      Coupon.fns.forEach(function (l) { l.fn(); });
    },
    stats: function (legs) {
      var p = 1, fair = 1;
      legs.forEach(function (l) { p *= l.p; fair *= l.fair; });
      return { p: p, fair: fair, book: fair / Math.pow(1 + MARGIN, legs.length) };
    }
  };
  win.addEventListener('storage', function (e) { if (e.key === Coupon.KEY) { Coupon.badge(); Coupon.emit(); } });

  var markAdded = function (scope) {
    var ids = Coupon.get().map(function (l) { return l.id; });
    $$('button[data-add]', scope).forEach(function (b) {
      var on = ids.indexOf(b.dataset.id) >= 0;
      b.classList.toggle('in', on);
      b.setAttribute('aria-pressed', on);
    });
  };

  // Boutons « + » (un pari) et « Mettre dans mon ticket » (un coupon entier), partout sur le site
  doc.addEventListener('click', function (e) {
    var b = e.target.closest('button[data-add]');
    if (b) {
      e.preventDefault();
      var leg;
      try { leg = JSON.parse(b.dataset.add); } catch (err) { return; }
      if (Coupon.has(leg.id)) Coupon.remove(leg.id); else Coupon.add(leg);
      return;
    }
    var c = e.target.closest('button[data-legs]');
    if (c) {
      e.preventDefault();
      try { Coupon.load(JSON.parse(c.dataset.legs)); } catch (err) {}
    }
  });

  // ---------- Calcul des coupons (mêmes règles que probalis/site/picks.py) ----------
  var candsOf = function (m) {
    return m.c.map(function (c) {
      return { id: m.id + '|' + c[0] + '|' + (c[1] == null ? '' : c[1]) + '|' + c[2], mid: m.id, key: c[0], line: c[1], sel: c[2],
        p: c[3], fair: c[4], l: c[5], m: c[6], h: m.h, a: m.a, ko: m.k, s: m.s };
    });
  };
  var openMatches = function (data, day) {
    var now = Date.now();
    return data.matches.filter(function (m) { return (!day || m.d === day) && new Date(m.k).getTime() > now; });
  };
  // keep : filtre des paris (types, cote minimale) ; free : pas de limite par type (l'utilisateur a choisi ses types)
  var tierPicks = function (ms, range, n, keep, free) {
    var pool = [];
    ms.forEach(function (m) {
      if (!m.e) return;
      candsOf(m).forEach(function (c) {
        if (c.p >= range[0] && c.p <= range[1] && (!keep || keep(c))) {
          pool.push({ s: c.p + (m.q === 'high' ? 0.015 : 0) - (c.sel === '12' ? 0.01 : 0), c: c });
        }
      });
    });
    pool.sort(function (a, b) { return b.s - a.s; });
    var used = {}, fam = {}, out = [], max = free ? n : Math.max(2, Math.ceil(n * 0.4));
    for (var i = 0; i < pool.length && out.length < n; i++) {
      var c = pool[i].c, f = FAM[c.key];
      if (used[c.mid] || (fam[f] || 0) >= max) continue;
      used[c.mid] = 1;
      fam[f] = (fam[f] || 0) + 1;
      out.push(c);
    }
    return out.sort(bySafe);
  };
  // Coupon de k matchs dont la cote bookmaker estimée tombe près de la cible, avec des sélections équilibrées
  var buildCoupon = function (pool, target, k, conf) {
    var mids = {};
    pool.forEach(function (c) { mids[c.mid] = 1; });
    if (Object.keys(mids).length < k) return null;
    var goal = Math.log(target * 1.04);
    var lf = Math.log(Math.pow(target * 1.04 * Math.pow(1 + MARGIN, k), 1 / k));
    var lc = pool.map(function (c) {
      var d = Math.log(c.fair) - lf;
      return d * d + (conf[c.mid] !== 'high' ? 0.02 : 0) + (c.sel === '12' ? 0.03 : 0);
    });
    var lfair = pool.map(function (c) { return Math.log(c.fair); });
    var best = {};
    pool.forEach(function (c, i) { if (best[c.mid] === undefined || lc[i] < lc[best[c.mid]]) best[c.mid] = i; });
    var legs = Object.keys(best).map(function (m) { return best[m]; }).sort(function (a, b) { return lc[a] - lc[b]; }).slice(0, k);
    var famCount = function (idx) { var f = {}; idx.forEach(function (i) { var x = FAM[pool[i].key]; f[x] = (f[x] || 0) + 1; }); return f; };
    var costOf = function (tot, lcs, dup) { return 6 * Math.abs(tot - k * Math.log(1 + MARGIN) - goal) + lcs + 0.04 * dup; };
    var tot = 0, lcs = 0;
    legs.forEach(function (i) { tot += lfair[i]; lcs += lc[i]; });
    var fams = famCount(legs);
    var dupOf = function (f) { var d = 0; Object.keys(f).forEach(function (x) { if (f[x] > 1) d += f[x] - 1; }); return d; };
    var cur = costOf(tot, lcs, dupOf(fams));
    for (var it = 0; it < 60; it++) {
      var imp = null;
      for (var a = 0; a < k; a++) {
        var i0 = legs[a], f0 = FAM[pool[i0].key];
        var others = {};
        legs.forEach(function (i, j) { if (j !== a) others[pool[i].mid] = 1; });
        var baseDup = dupOf(fams) - ((fams[f0] || 0) > 1 ? 1 : 0);
        for (var q = 0; q < pool.length; q++) {
          if (q === i0 || others[pool[q].mid]) continue;
          var fq = FAM[pool[q].key];
          var cntq = (fams[fq] || 0) - (fq === f0 ? 1 : 0);
          var dup = baseDup + (cntq >= 1 ? 1 : 0);
          var t = costOf(tot - lfair[i0] + lfair[q], lcs - lc[i0] + lc[q], dup);
          if (t < cur - 1e-9 && (!imp || t < imp[0])) imp = [t, a, q];
        }
      }
      if (!imp) break;
      var old = legs[imp[1]];
      tot += lfair[imp[2]] - lfair[old];
      lcs += lc[imp[2]] - lc[old];
      legs[imp[1]] = imp[2];
      fams = famCount(legs);
      cur = imp[0];
    }
    var out = legs.map(function (i) { return pool[i]; });
    var st = Coupon.stats(out);
    if (st.book < 0.9 * target || st.book > 1.35 * target) return null;
    return out.sort(bySafe);
  };
  // Le moins de matchs possible, avec chaque sélection à 50 % ou plus
  var autoCoupon = function (ms, target, keep) {
    var pool = [], conf = {};
    ms.forEach(function (m) {
      if (!m.e) return;
      conf[m.id] = m.q;
      candsOf(m).forEach(function (c) { if (c.p >= 0.4 && c.p <= 0.9 && (!keep || keep(c))) pool.push(c); });
    });
    var chosen = null;
    for (var k = 2; k <= AUTO_LEGS; k++) {
      var legs = buildCoupon(pool, target, k, conf);
      if (!legs) continue;
      chosen = legs;
      if (Math.min.apply(null, legs.map(function (c) { return c.p; })) >= 0.5) break;
    }
    return chosen;
  };
  var legOf = function (c) {
    return { id: c.id, mid: c.mid, key: c.key, line: c.line, sel: c.sel, p: c.p, fair: c.fair, l: c.l, m: c.m, h: c.h, a: c.a, ko: c.ko, s: c.s };
  };
  // « À cote égale, moins de matchs = plus de chance » : chance d'un coupon de cote bookmaker B en k matchs
  var sameOdds = function (book, current) {
    var rows = '';
    var ks = [2, 3, 5, 8, 10];
    if (current > 1 && ks.indexOf(current) < 0) ks.push(current);
    ks.sort(function (a, b) { return a - b; }).forEach(function (k) {
      var p = 1 / (book * Math.pow(1 + MARGIN, k));
      rows += '<li' + (k === current ? ' class="on"' : '') + '><span>' + fmt(T.tk_k, { k: k }) + '</span><i class="meter"><i class="' +
        (p >= 0.5 ? 'hi' : p >= 0.3 ? 'mid' : '') + '" style="width: ' + (Math.min(p, 1) * 100).toFixed(1) + '%"></i></i><b>' + pctTxt(p) + '</b></li>';
    });
    return rows;
  };

  var TData = {
    p: null,
    lvl: null,
    get: function (src) {
      var lvl = Lk.level();
      if (TData.lvl !== lvl) { TData.p = null; TData.lvl = lvl; }
      if (!TData.p) {
        TData.p = Lk.ticket(src);
        TData.p.catch(function () { TData.p = null; });
      }
      return TData.p;
    }
  };

  // ---------- Onglet Paris : jour, niveau, boutons « + » ----------
  var initBets = function (scope) {
    var daysEl = scope.querySelector('#pdays');
    if (!daysEl) return;
    var pills = $$('.day', daysEl);
    var secs = $$('.pday', scope);
    var tiersEl = scope.querySelector('#ptiers');
    var tierBtns = $$('button', tiersEl);
    var famsEl = scope.querySelector('#pfams');
    var famBtns = famsEl ? $$('button[data-fam]', famsEl) : [];
    var FAMS = famBtns.map(function (b) { return b.dataset.fam; });
    var today = dayKey(new Date());
    var now = Date.now();
    $$('.pick[data-ko], .dc-legs li[data-ko]', scope).forEach(function (el) {
      if (new Date(el.dataset.ko).getTime() <= now) el.classList.add('started');
    });
    $$('button[data-add]', scope).forEach(function (b) {
      try { b.dataset.id = JSON.parse(b.dataset.add).id; } catch (e) {}
    });
    pills.forEach(function (p) {
      var d = p.dataset.day;
      p.hidden = d < today;
      p.querySelector('small').textContent = d === today ? T.today : cap(F.wd.format(fromKey(d)));
    });
    var keys = pills.filter(function (p) { return !p.hidden; }).map(function (p) { return p.dataset.day; });
    if (!keys.length) keys = pills.slice(-1).map(function (p) { p.hidden = false; return p.dataset.day; });
    var open = function (k) {
      var sec = secs.filter(function (s) { return s.dataset.day === k; })[0];
      return !!sec && $$('.pick, .dc-legs li', sec).some(function (el) { return !el.classList.contains('started'); });
    };
    var saved = session.get('pday');
    var state = {
      day: keys.indexOf(saved) >= 0 ? saved : (keys.filter(open)[0] || keys[0]),
      // Niveau choisi dans l'accueil guidé (« ta façon de jouer », 27/12/2026), sinon « prudent »
      tier: TIER_RANGE[session.get('ptier')] ? session.get('ptier') : (TIER_RANGE[local.get('pb-style')] ? local.get('pb-style') : 'safe'),
      fam: FAMS.indexOf(session.get('pfam')) >= 0 ? session.get('pfam') : 'all'
    };
    var render = function () {
      pills.forEach(function (p) {
        var on = p.dataset.day === state.day;
        p.classList.toggle('on', on);
        p.setAttribute('aria-pressed', on);
      });
      secs.forEach(function (s) { s.classList.toggle('on', s.dataset.day === state.day); });
      tierBtns.forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.tier === state.tier); });
      $$('.plist', scope).forEach(function (l) { l.classList.toggle('on', l.dataset.tier === state.tier); });
      famBtns.forEach(function (b) {
        var on = b.dataset.fam === state.fam;
        b.classList.toggle('on', on);
        b.setAttribute('aria-pressed', on);
      });
      $$('.pfam', scope).forEach(function (l) { l.classList.toggle('on', l.dataset.fam === state.fam); });
      // « Le n° 1 de chaque liste » ne concerne que « Tous » (les listes par type sont Premium)
      $$('.list-lock', scope).forEach(function (l) { l.classList.toggle('fam-hide', state.fam !== 'all'); });
      session.set('pday', state.day);
      session.set('ptier', state.tier);
      session.set('pfam', state.fam);
    };
    daysEl.addEventListener('click', function (e) {
      var p = e.target.closest('.day');
      if (!p) return;
      state.day = p.dataset.day;
      render();
    });
    tiersEl.addEventListener('click', function (e) {
      var b = e.target.closest('button[data-tier]');
      if (!b) return;
      state.tier = b.dataset.tier;
      render();
    });
    if (famsEl) famsEl.addEventListener('click', function (e) {
      var b = e.target.closest('button[data-fam]');
      if (!b) return;
      state.fam = b.dataset.fam;
      render();
    });
    render();
    var fon = famBtns.filter(function (b) { return b.dataset.fam === state.fam; })[0];
    if (fon && famsEl) {
      famsEl.scrollLeft = Math.max(0, fon.getBoundingClientRect().left - famsEl.getBoundingClientRect().left - 20);
    }
    var on = pills.filter(function (p) { return p.classList.contains('on'); })[0];
    if (on) daysEl.scrollLeft = Math.max(0, on.offsetLeft - 20);
    markAdded(scope);
    Coupon.on(function () { markAdded(scope); }, function () { return daysEl.isConnected; });
  };

  // ---------- Page d'un match : « Ajouter au ticket » à côté de « Compare ta cote » ----------
  var initMatchAdd = function (scope) {
    var btn = scope.querySelector('#cmp-add');
    if (!btn) return;
    var data = {};
    try { data = JSON.parse(scope.querySelector('#cmp-data').textContent); } catch (e) { return; }
    var select = scope.querySelector('#cmp-sel');
    var sync = function () {
      var id = select.value;
      var it = data.items && data.items[id];
      if (!it) { btn.removeAttribute('data-add'); return; }
      var parts = id.split('|');
      var line = parts[1] === 'None' ? null : parseFloat(parts[1]);
      var opt = select.options[select.selectedIndex];
      var leg = { id: data.mid + '|' + parts[0] + '|' + (line == null ? '' : line) + '|' + parts[2], mid: data.mid, key: parts[0], line: line,
        sel: parts[2], p: it.p, fair: it.fair, l: opt ? opt.textContent : '', m: opt && opt.parentNode.label || '', h: data.h, a: data.a,
        ko: data.ko, s: data.s };
      btn.dataset.add = JSON.stringify(leg);
      btn.dataset.id = leg.id;
      markAdded(scope);
    };
    btn.hidden = new Date(data.ko).getTime() <= Date.now();
    select.addEventListener('change', sync);
    sync();
    Coupon.on(function () { markAdded(scope); }, function () { return btn.isConnected; });
  };

  // ---------- Carnet « Mes paris » : coupons joués, réglés avec les vrais scores, bilan ----------
  // Scores des 21 derniers jours : fichier public data/results.json (build._results_data).
  // Mêmes règles que picks.settle (score final) et verdicts.settle (corners et cartons : total des deux équipes).
  var Book = (function () {
    var res = null, resT = 0, rows = null, rowsT = 0;
    var results = function () {
      if (res && Date.now() - resT < 10 * 60e3) return res;
      resT = Date.now();
      res = fetch('/data/results.json', { credentials: 'omit', cache: 'no-cache' }).then(function (r) {
        if (!r.ok) throw new Error('results');
        return r.json();
      }).then(function (d) {
        var o = { m: d.m || {}, b: d.b || {}, v: {}, n: {} };
        (d.v || []).forEach(function (id) { o.v[id] = 1; });
        (d.n || []).forEach(function (id) { o.n[id] = 1; });
        return o;
      });
      res.catch(function () { res = null; });
      return res;
    };
    // <book-calc> (testé contre picks.settle et picks.coupon_result : tests/test_carnet.py)
    // Basket (23/12/2026, comme basket/markets.settle) : b = [points domicile, points extérieur, 1re mi-temps domicile,
    // 1re mi-temps extérieur], prolongations comprises sauf pour la 1re mi-temps ; ligne exacte : remboursé
    var bkState = function (l, b) {
      if (!b) return null;
      var hs = b[0], as = b[1], line = l.line == null ? null : +l.line, t, v, ok;
      switch (l.key) {
        case 'bk_ml': ok = (hs > as) === (l.sel === '1'); break;
        case 'bk_hc': v = hs - as + line; if (v === 0) return 'void'; ok = (v > 0) === (l.sel === '1'); break;
        case 'bk_ou': t = hs + as; if (t === line) return 'void'; ok = (t > line) === (l.sel === 'over'); break;
        case 'bk_tt1': case 'bk_tt2':
          t = l.key === 'bk_tt1' ? hs : as;
          if (t === line) return 'void';
          ok = (t > line) === (l.sel === 'over');
          break;
        case 'bk_ou_1h':
          if (b[2] == null || b[3] == null) return 'void';  // score de la pause inconnu : remboursé (comme l'historique)
          t = b[2] + b[3];
          if (t === line) return 'void';
          ok = (t > line) === (l.sel === 'over');
          break;
        default: return null;
      }
      return ok ? 'won' : 'lost';
    };
    // Un pari : won, lost, void ; nv si les corners ou cartons ne seront jamais connus ; null si rien n'est (encore) connu
    // (corners et cartons : environ 2 h après le match)
    var legState = function (l, R) {
      if (!R) return null;
      if (R.v[l.mid]) return 'void';
      if (String(l.key || '').indexOf('bk_') === 0) return bkState(l, R.b && R.b[l.mid]);
      var m = R.m[l.mid];
      if (!m) return null;
      var hg = m[0], ag = m[1], tot = hg + ag, line = l.line == null ? null : +l.line, ok, g;
      switch (l.key) {
        case '1x2': ok = l.sel === '1' ? hg > ag : l.sel === 'X' ? hg === ag : ag > hg; break;
        case 'dc': ok = l.sel === '1X' ? hg >= ag : l.sel === 'X2' ? ag >= hg : hg !== ag; break;
        case 'dnb': if (hg === ag) return 'void'; ok = l.sel === '1' ? hg > ag : ag > hg; break;
        case 'ou': if (tot === line) return 'void'; ok = l.sel === 'over' ? tot > line : tot < line; break;
        case 'btts': ok = (hg > 0 && ag > 0) === (l.sel === 'yes'); break;
        case 'tt1': case 'tt2':
          g = l.key === 'tt1' ? hg : ag;
          if (g === line) return 'void';
          ok = l.sel === 'over' ? g > line : g < line;
          break;
        case 'co': case 'ca':
          var a = l.key === 'co' ? m[2] : m[4], b = l.key === 'co' ? m[3] : m[5];
          if (a == null || b == null) return R.n[l.mid] ? 'nv' : null;
          ok = (a + b > line) === (l.sel === 'over');
          break;
        default: return null;
      }
      return ok ? 'won' : 'lost';
    };
    // Un coupon est perdu dès qu'un pari perd, gagné quand tous sont gagnés ou remboursés (picks.coupon_result)
    var couponState = function (states) {
      if (states.indexOf('lost') >= 0) return 'lost';
      if (states.some(function (s) { return s !== 'won' && s !== 'void'; })) return null;
      return states.every(function (s) { return s === 'void'; }) ? 'void' : 'won';
    };
    // </book-calc>
    var load = function (fresh) {
      if (!fresh && rows && Date.now() - rowsT < 60e3) return Promise.resolve(rows);
      return Acct.slips.list().then(function (r) { rows = r; rowsT = Date.now(); return r; });
    };
    var forget = function () { rows = null; };
    return { results: results, legState: legState, couponState: couponState, load: load, forget: forget };
  })();
  Acct.on(function () { Book.forget(); }, function () { return true; });
  var IC_WON = svg('<path d="m5 12 5 5 9-10"/>', 13, 3);
  var IC_VOID = svg('<path d="M6 9.5h12M6 14.5h12"/>', 13, 3);
  var IC_CLOCK = svg('<circle cx="12" cy="12" r="9"/><path d="M12 7.5V12l3 2"/>', 13, 2.6);
  var IC_EDIT = svg('<path d="M4 20h4L19 9a2.8 2.8 0 0 0-4-4L4 16Z"/><path d="m13.5 6.5 4 4"/>', 17, 2.2);
  // Modification d'un coupon du carnet (26/12/2026) : { id, d (joué le), keep (matchs commencés, gardés tels quels),
  // prev (coupon en cours avant la modification, rendu ensuite), odds, stake, cur }
  var BkEdit = {
    get: function () { try { return JSON.parse(local.get('pb-bk-edit') || 'null'); } catch (e) { return null; } },
    set: function (o) { if (o) local.set('pb-bk-edit', JSON.stringify(o)); else local.del('pb-bk-edit'); }
  };
  var IC_SHARE = svg('<path d="M12 3v12M7.5 7.5 12 3l4.5 4.5"/><path d="M5 13v6.5h14V13"/>', 16, 2.2);
  var IC_REPLAY = svg('<path d="M4 12a8 8 0 1 0 2.4-5.7L4 8.5"/><path d="M4 4v4.5h4.5"/>', 16, 2.2);
  var IC_PREV = svg('<path d="m15 6-6 6 6 6"/>', 18, 2.6);
  var IC_NEXT = svg('<path d="m9 6 6 6-6 6"/>', 18, 2.6);
  var IC_TRASH = svg('<path d="M4.5 7h15M9.5 7V4.5h5V7M6.5 7l1 13h9l1-13"/><path d="M10 11v5.5M14 11v5.5"/>', 17, 2.2);
  // « 3,40 » ou « 1 000 » -> nombre ; null si vide, NaN si illisible
  var parseNum = function (s) {
    s = String(s || '').trim().replace(/[\s\u00a0\u202f]/g, '').replace(',', '.');
    if (!s) return null;
    return /^\d+(\.\d+)?$/.test(s) ? parseFloat(s) : NaN;
  };
  var curOf = function () {
    var st = Acct.get();
    return currencyOf((st && st.profile && st.profile.country) || guessCountry());
  };
  // Symbole de la monnaie (« FCFA », « € »…), à côté du champ de la mise
  var curSym = function (cur) {
    try {
      var part = new Intl.NumberFormat(lang === 'fr' ? 'fr-FR' : 'en-US', { style: 'currency', currency: cur }).formatToParts(0)
        .filter(function (x) { return x.type === 'currency'; })[0];
      return part ? part.value : cur;
    } catch (e) { return cur; }
  };
  var cash = function (v, cur) {
    var c = P.currencies[cur];
    return money(v, cur, c ? c.decimals : 2);
  };

  // ---------- Onglet Ticket ----------
  var initTicket = function (scope) {
    var box = scope.querySelector('#tk');
    if (!box) return;
    var src = box.dataset.src;
    var $ = function (s) { return box.querySelector(s); };
    var modes = $$('#tk-modes button', box);
    var panels = $$('.tk-panel', box);
    var alive = function () { return box.isConnected; };
    var mode = session.get('tkmode');
    if (mode === 'target' || mode === 'count') mode = 'gen';  // anciens modes, réunis dans le générateur
    if (['mine', 'gen', 'book'].indexOf(mode) < 0) mode = 'mine';
    var showMode = function () {
      modes.forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.mode === mode); });
      panels.forEach(function (p) { p.hidden = p.dataset.panel !== mode; });
      session.set('tkmode', mode);
      if (mode === 'gen' && Acct.premium()) prepAuto();
      if (mode === 'book') renderBook();
    };
    $('#tk-modes').addEventListener('click', function (e) {
      var b = e.target.closest('button[data-mode]');
      if (!b) return;
      mode = b.dataset.mode;
      showMode();
    });

    // --- Jours proposés (à partir des matchs à venir) ---
    var fillDays = function (sel, data) {
      var today = dayKey(new Date());
      var tom = dayKey(new Date(Date.now() + 864e5));
      var days = [];
      openMatches(data).forEach(function (m) { if (days.indexOf(m.d) < 0) days.push(m.d); });
      days.sort();
      var keep = sel.value;
      sel.innerHTML = days.map(function (d) {
        var lbl = d === today ? T.tk_today : d === tom ? T.tk_tomorrow : cap(F.long.format(fromKey(d)));
        return '<option value="' + d + '">' + esc(lbl) + '</option>';
      }).join('');
      if (days.indexOf(keep) >= 0) sel.value = keep;
      return days;
    };
    var withData = function (fn, out) {
      if (out) out.innerHTML = '<p class="note">' + esc(T.tk_loading) + '</p>';
      TData.get(src).then(function (d) { if (alive()) { if (out) out.innerHTML = ''; fn(d); } }, function () {
        if (out && alive()) out.innerHTML = '<p class="empty">' + esc(T.tk_load_err) + '</p>';
      });
    };

    // --- Mon coupon : liste ---
    var legsEl = $('#tk-legs');
    var emptyEl = $('#tk-empty');
    var an = $('#tk-an');
    var lockMore = $('#tk-lock-more');
    var weakEl = $('#tk-weak');
    var oddsIn = $('#tk-odds');
    var verdict = $('#tk-verdict');
    var weakId = null;
    var legHtml = function (l, weak) {
      var started = new Date(l.ko).getTime() <= Date.now();
      return '<div class="tleg' + (weak ? ' weak' : '') + (started ? ' started' : '') + '">' +
        '<span class="tl-txt"><b>' + esc(l.l) + '</b><small>' + esc(l.m) + '</small><span class="tl-match">' + esc(l.h + ' – ' + l.a) +
        ' · ' + esc(whenTxt(l.ko)) + (started ? ' · ' + esc(T.tk_started_short) : '') + '</span></span>' +
        '<span class="tl-p">' + pctTxt(l.p) + '</span>' +
        '<button class="tl-x" type="button" data-remove="' + esc(l.id) + '" aria-label="' + esc(T.tk_remove + T.colon + l.l) + '" title="' +
        esc(T.tk_remove) + '">' + IC_X + '</button></div>';
    };
    var renderVerdict = function (st) {
      var raw = oddsIn.value.trim().replace(',', '.');
      if (!raw) { verdict.hidden = true; return; }
      var odds = parseFloat(raw);
      var kind, msg;
      if (!isFinite(odds) || odds <= 1 || !/^\d+(\.\d*)?$/.test(raw)) {
        kind = 'warn';
        msg = '<b>' + T.v_invalid + '</b>' + T.colon + T.v_invalid_txt;
      } else {
        var r = odds / st.fair;
        kind = r >= 1.02 ? 'good' : r >= 0.98 ? 'fair' : 'bad';
        msg = '<b>' + T['v_' + kind] + '</b>' + T.colon +
          fmt(T['v_' + kind + '_txt'], { odds: oddsTxt(odds), fair: oddsTxt(st.fair), m: pctTxt(1 - r) }) + ' ' + T.v_note;
      }
      verdict.className = 'verdict ' + kind;
      verdict.querySelector('.v-txt').innerHTML = msg;
      verdict.hidden = false;
    };
    var renderWeak = function (legs, st) {
      weakEl.hidden = legs.length < 2;
      if (legs.length < 2) return;
      var w = legs.reduce(function (a, b) { return b.p < a.p ? b : a; });
      var drop = { p: st.p / w.p, book: st.book / (w.fair / (1 + MARGIN)) };
      weakEl.querySelector('.wk-txt').innerHTML = esc(fmt(T.tk_weak, { l: w.l + ' (' + w.h + ' – ' + w.a + ')', p: pctTxt(w.p) })) + ' ' +
        esc(fmt(T.tk_drop, { c: pctTxt(drop.p), o: oddsTxt(drop.book) }));
      var swapEl = weakEl.querySelector('.wk-swap');
      swapEl.hidden = true;
      TData.get(src).then(function (data) {
        if (!alive()) return;
        var m = data.matches.filter(function (x) { return x.id === w.mid; })[0];
        if (!m) return;
        var alt = candsOf(m).filter(function (c) { return c.p > w.p + 0.05 && c.p <= 0.86 && c.fair >= 1.12; })
          .sort(function (a, b) { return b.p - a.p; })[0];
        if (!alt) return;
        var np = st.p / w.p * alt.p;
        var nb = st.book / w.fair * alt.fair;
        swapEl.querySelector('span').textContent = fmt(T.tk_swap, { l: alt.l, p: pctTxt(alt.p), c: pctTxt(np), o: oddsTxt(nb) });
        var b = swapEl.querySelector('button');
        b.dataset.add = JSON.stringify(legOf(alt));
        b.dataset.id = alt.id;
        swapEl.hidden = false;
      }, noop);
    };
    var editEl = $('#tk-edit');
    var playLbl = $('#tk-play span'), saveLbl = $('#tk-play-save span'), playTitle = $('#tk-play-title');
    var LBL = { play: playLbl.textContent, save: saveLbl.textContent, title: playTitle.textContent };
    var renderEdit = function () {
      var ed = BkEdit.get();
      editEl.hidden = !ed;
      playLbl.textContent = ed ? T.bk_edit_title : LBL.play;
      saveLbl.textContent = ed ? editEl.querySelector('#tk-edit-save').textContent : LBL.save;
      playTitle.textContent = ed ? T.bk_edit_title : LBL.title;
      if (!ed) return;
      $('#tk-edit-txt').textContent = fmt(T.bk_edit_on, { d: F.med.format(new Date(ed.d)) });
      var kept = $('#tk-edit-kept');
      kept.hidden = !ed.keep.length;
      kept.textContent = ed.keep.length ? fmt(T.bk_edit_kept, { n: ed.keep.length }) + ' ' +
        ed.keep.map(function (l) { return l.h + ' – ' + l.a; }).join(', ') : '';
    };
    var renderMine = function () {
      renderEdit();
      var legs = Coupon.get();
      var st = Coupon.stats(legs);
      var weak = legs.length >= 2 ? legs.reduce(function (a, b) { return b.p < a.p ? b : a; }).id : null;
      legsEl.innerHTML = legs.slice().sort(bySafe).map(function (l) { return legHtml(l, l.id === weak); }).join('');
      emptyEl.hidden = !!legs.length;
      $('#tk-clear').hidden = !legs.length;
      $('#tk-share').hidden = !legs.length;
      an.hidden = !legs.length;
      if (!legs.length) return;
      var over = !Acct.premium() && legs.length > FREE_LEGS;
      an.classList.toggle('over', over);
      lockMore.hidden = !over;
      $('#tk-ring').innerHTML = ringHtml(st.p, 'big');
      $('#tk-times').textContent = timesTxt(st.p);
      $('#tk-explain').textContent = explainTxt(st.p);
      $('#tk-count').textContent = legs.length === 1 ? T.tk_1 : fmt(T.tk_n, { n: legs.length });
      $('#tk-fair').textContent = oddsTxt(st.fair);
      $('#tk-book').textContent = '≈ ' + oddsTxt(st.book);
      $('#tk-same').innerHTML = sameOdds(st.book, legs.length);
      $('#tk-same-box').hidden = legs.length < 2;
      renderVerdict(st);
      if (weak !== weakId || !legs.length) weakId = weak;
      renderWeak(legs, st);
    };
    legsEl.addEventListener('click', function (e) {
      var x = e.target.closest('[data-remove]');
      if (x) Coupon.remove(x.dataset.remove);
    });
    $('#tk-clear').addEventListener('click', function () { Coupon.set([]); toast(T.tk_cleared); });
    oddsIn.addEventListener('input', function () { renderVerdict(Coupon.stats(Coupon.get())); });
    $('#tk-share').addEventListener('click', function () {
      var legs = Coupon.get();
      if (!legs.length) return;
      var st = Coupon.stats(legs);
      var lines = [T.tk_share_head];
      legs.forEach(function (l, i) { lines.push((i + 1) + '. ' + l.h + ' – ' + l.a + T.colon + l.l + ' (' + pctTxt(l.p) + ')'); });
      lines.push(fmt(T.tk_share_chance, { p: pctTxt(st.p), f: oddsTxt(st.fair) }));
      lines.push(location.origin + '/' + lang + '/');
      var text = lines.join('\n');
      if (navigator.share) navigator.share({ text: text }).catch(noop);
      else win.open('https://wa.me/?text=' + encodeURIComponent(text), '_blank', 'noopener');
    });

    // --- « Je l'ai joué » : le coupon va dans le carnet, avec la cote obtenue et la mise (facultative) ---
    var playBtn = $('#tk-play'), playForm = $('#tk-play-form'), playErr = $('#tk-play-err');
    var playOdds = $('#tk-play-odds'), playStake = $('#tk-play-stake'), playName = $('#tk-play-name');
    var nameOf = function () { var v = playName.value.replace(/\s+/g, ' ').trim().slice(0, 40); return v || null; };
    var playOpen = function (on) {
      playForm.hidden = !on;
      playBtn.hidden = on;
      playBtn.setAttribute('aria-expanded', on);
      playErr.hidden = true;
    };
    playBtn.addEventListener('click', function () {
      var st = Acct.get();
      if (!st || !st.user) {
        toast(T.bk_need_signin);
        local.set('pb-next', location.pathname);
        router.go('compte.html');
        return;
      }
      var mine = parseNum(oddsIn.value);
      var legs = Coupon.get();
      var ed = BkEdit.get();
      playOdds.value = mine && mine > 1 ? oddsIn.value.trim() : ed && ed.odds != null ? String(ed.odds).replace('.', lang === 'fr' ? ',' : '.') : '';
      if (ed && ed.stake != null && !playStake.value) playStake.value = String(ed.stake);
      playName.value = ed && ed.name ? ed.name : '';
      playOdds.placeholder = legs.length ? '≈ ' + oddsTxt(Coupon.stats(legs).book) : '';
      $('#tk-play-cur').textContent = curSym(ed && ed.cur ? ed.cur : curOf());
      playOpen(true);
      (playOdds.value ? playStake : playOdds).focus();
    });
    $('#tk-play-cancel').addEventListener('click', function () { playOpen(false); playBtn.focus(); });
    $('#tk-play-save').addEventListener('click', function () {
      var legs = Coupon.get();
      if (!legs.length) return;
      var odds = parseNum(playOdds.value), stake = parseNum(playStake.value);
      var bad = function (msg, el) { playErr.textContent = msg; playErr.hidden = false; el.focus(); };
      if (odds !== null && !(odds >= 1.01 && odds <= 1e6)) return bad(T.bk_bad_odds, playOdds);
      if (stake !== null && !(stake > 0 && stake <= 1e9)) return bad(T.bk_bad_stake, playStake);
      if (stake !== null && odds === null) return bad(T.bk_bad_odds, playOdds);  // sans cote, pas de bilan d'argent
      var save = $('#tk-play-save');
      var ed = BkEdit.get();
      if (ed) {
        save.disabled = true;
        saveEdit(ed, legs, odds, stake).catch(function () { playErr.textContent = T.bk_err; playErr.hidden = false; })
          .then(function () { save.disabled = false; });
        return;
      }
      save.disabled = true;
      var ids = legs.map(function (l) { return l.id; }).sort().join(',');
      Book.load(true).then(function (rows) {
        var dup = rows.some(function (r) {
          return (r.legs || []).map(function (l) { return l.id; }).sort().join(',') === ids;
        });
        if (dup) { toast(T.bk_dup); return; }
        var row = { legs: legs.map(legOf), odds: odds === null ? null : Math.round(odds * 100) / 100,
          stake: stake === null ? null : Math.round(stake * 100) / 100, cur: stake === null ? null : curOf() };
        if (nameOf()) row.name = nameOf();
        return Acct.slips.add(row).then(function () {
          Book.forget();
          playStake.value = '';
          playName.value = '';
          playOpen(false);
          toast(T.bk_saved);
        });
      }).catch(function (e) {
        playErr.textContent = e && e.code === 'slips_full' ? T.bk_full : T.bk_err;
        playErr.hidden = false;
      }).then(function () { save.disabled = false; });
    });

    // --- Modifier un coupon du carnet (26/12/2026) : les matchs commencés restent, les autres passent par « Mon coupon » ---
    var endEdit = function (ed) {
      BkEdit.set(null);
      Coupon.set(ed && ed.prev ? ed.prev : []);
      playStake.value = '';
      playName.value = '';
      playOpen(false);
      mode = 'book';
      showMode();
    };
    var saveEdit = function (ed, legs, odds, stake) {
      var seen = {}, all = [];
      ed.keep.concat(legs).forEach(function (l) { if (!seen[l.mid]) { seen[l.mid] = 1; all.push(legOf(l)); } });
      if (!all.length) { toast(T.bk_edit_empty); return Promise.resolve(); }
      return Book.load(true).then(function (rows) {
        var r = rows.filter(function (x) { return x.id === ed.id; })[0];
        if (!r) { toast(T.bk_edit_gone); endEdit(ed); return; }
        if (r.res) { toast(T.bk_edit_done); endEdit(ed); return; }
        var o = odds === undefined ? ed.odds : odds, s = stake === undefined ? ed.stake : stake;
        var patch = { legs: all, odds: o == null ? null : Math.round(o * 100) / 100,
          stake: s == null ? null : Math.round(s * 100) / 100, cur: s == null ? null : (ed.cur || curOf()) };
        if (odds !== undefined) patch.name = nameOf();
        return Acct.slips.set(ed.id, patch).then(function () {
          Book.forget();
          toast(T.bk_edited);
          endEdit(ed);
        });
      });
    };
    var startEdit = function (id) {
      Book.load(true).then(function (rows) {
        var r = rows.filter(function (x) { return x.id === id; })[0];
        if (!r) { toast(T.bk_edit_gone); return; }
        if (r.res) { toast(T.bk_edit_done); return; }
        var now = Date.now(), keep = [], open = [];
        (r.legs || []).forEach(function (l) { (new Date(l.ko).getTime() > now ? open : keep).push(l); });
        var cur = BkEdit.get();
        BkEdit.set({ id: r.id, d: r.created_at, name: r.name || null, keep: keep, prev: cur ? cur.prev : Coupon.get(), odds: r.odds == null ? null : +r.odds,
          stake: r.stake == null ? null : +r.stake, cur: r.cur || null });
        oddsIn.value = '';
        Coupon.set(open);
        mode = 'mine';
        showMode();
        renderMine();
        editEl.scrollIntoView({ block: 'start', behavior: reduced.matches ? 'auto' : 'smooth' });
      }, function () { toast(T.bk_load_err); });
    };
    $('#tk-edit-cancel').addEventListener('click', function () { endEdit(BkEdit.get()); });
    // Enregistrer : avec le formulaire de la cote et de la mise (coupon non vide), sinon tout de suite (matchs commencés seuls)
    $('#tk-edit-save').addEventListener('click', function () {
      var ed = BkEdit.get();
      if (!ed) return;
      if (Coupon.get().length) { if (playForm.hidden) playBtn.click(); playOdds.focus(); return; }
      saveEdit(ed, [], undefined, undefined).catch(function () { toast(T.bk_err); });
    });

    // --- Mon coupon : ajouter un pari depuis la liste des matchs ---
    var picker = $('#tk-picker');
    var daySel = $('#tk-day'), matchSel = $('#tk-match'), betSel = $('#tk-bet'), betInfo = $('#tk-bet-info');
    var pdata = null, pcands = [];
    var fillMatches = function () {
      var ms = openMatches(pdata, daySel.value);
      var opt = function (m) {
        return '<option value="' + esc(m.id) + '">' + esc(F.time.format(new Date(m.k)) + ' · ' + m.h + ' – ' + m.a + ' (' + m.lg + ')' +
          (m.q === 'low' ? ' · ' + T.tk_low : '')) + '</option>';
      };
      var by = { foot: [], basket: [] };
      ms.forEach(function (m) { by[sportOf(m)].push(m); });
      if (!by.foot.length || !by.basket.length) matchSel.innerHTML = ms.map(opt).join('');
      else {
        var order = local.get('pb-sport') === 'basket' ? ['basket', 'foot'] : ['foot', 'basket'];
        matchSel.innerHTML = order.map(function (k) {
          return '<optgroup label="' + esc(T['tk_grp_' + k]) + '">' + by[k].map(opt).join('') + '</optgroup>';
        }).join('');
      }
      fillBets();
    };
    var fillBets = function () {
      var m = pdata.matches.filter(function (x) { return x.id === matchSel.value; })[0];
      pcands = m ? candsOf(m) : [];
      var groups = [], html = '';
      pcands.forEach(function (c, i) {
        var g = groups.filter(function (x) { return x.t === c.m; })[0];
        if (!g) { g = { t: c.m, o: [] }; groups.push(g); }
        g.o.push('<option value="' + i + '">' + esc(c.l + (Acct.premium() ? ' — ' + pctTxt(c.p) : '')) + '</option>');
      });
      groups.forEach(function (g) { html += '<optgroup label="' + esc(g.t) + '">' + g.o.join('') + '</optgroup>'; });
      betSel.innerHTML = html;
      showBet();
    };
    var showBet = function () {
      var c = pcands[+betSel.value];
      betInfo.textContent = c && Acct.premium() ? fmt(T.chance, { p: pctTxt(c.p), fair: oddsTxt(c.fair) }) : '';
    };
    $('#tk-open').addEventListener('click', function () {
      picker.hidden = !picker.hidden;
      if (picker.hidden || pdata) return;
      withData(function (d) {
        pdata = d;
        var lim = $('#tk-limit');
        if (lim) {
          lim.hidden = !d.limited;
          lim.textContent = d.limited ? T['tk_lim_' + d.limited] : '';
        }
        fillDays(daySel, d);
        fillMatches();
      });
    });
    daySel.addEventListener('change', fillMatches);
    matchSel.addEventListener('change', fillBets);
    betSel.addEventListener('change', showBet);
    $('#tk-add').addEventListener('click', function () {
      var c = pcands[+betSel.value];
      if (c) Coupon.add(legOf(c));
    });

    // --- Générateur (Premium) : un ou plusieurs jours, nombre de matchs ou cote visée, filtres ---
    var autoReady = false;
    var couponCard = function (legs, out, sub, none) {
      if (!legs || !legs.length) { out.innerHTML = '<p class="empty">' + esc(none || T.tk_none) + '</p>'; return; }
      var st = Coupon.stats(legs);
      out.innerHTML = '<article class="dcoupon">' +
        '<div class="dc-head"><span class="dc-target">≈ ' + oddsTxt(st.book) + '</span><span class="dc-meta">' +
        esc((legs.length === 1 ? T.tk_1 : fmt(T.tk_n, { n: legs.length })) + ' · ' + fmt(T.tk_kc, { p: pctTxt(st.p) })) + '</span></div>' +
        (sub ? '<p class="dc-per">' + esc(sub) + '</p>' : '') +
        '<ol class="dc-legs">' + legs.map(function (c) {
          return '<li><span class="dc-l"><b>' + esc(c.l) + '</b><small>' + esc(c.h + ' – ' + c.a + ' · ' + whenTxt(c.ko)) + '</small></span>' +
            '<span class="dc-p">' + pctTxt(c.p) + '</span></li>';
        }).join('') + '</ol>' +
        '<div class="dc-foot"><span class="dc-odds"><small>' + esc(T.tk_book) + '</small><b>≈ ' + oddsTxt(st.book) + '</b><small>' +
        esc(T.tk_fair + ' ' + oddsTxt(st.fair) + ' · ' + timesTxt(st.p)) + '</small></span>' +
        '<button class="btn dc-load" type="button" data-legs="' + esc(JSON.stringify(legs.map(legOf))) + '">' + IC_PLUS + esc(T.tk_use) + '</button></div>' +
        '<div class="same-box"><h3>' + esc(T.tk_same_title) + '</h3><p>' + esc(T.tk_same_text) + '</p><ul class="same">' +
        sameOdds(st.book, legs.length) + '</ul></div></article>';
    };
    var gen = $('#gen');
    var gout = $('#gen-out');
    // Types de pari du générateur -> familles (FAM)
    var GFAM = { result: ['result', 'dc'], goals: ['goals'], btts: ['btts'], team: ['team'], corners: ['corners'], cards: ['cards'],
      bwin: ['win'], bspread: ['spread'], bpoints: ['total', 'bteam', 'half'] };
    var GSP = { bwin: 'basket', bspread: 'basket', bpoints: 'basket' };  // sport de chaque type (foot sinon)
    var G = { per: '', from: '', to: '', goal: 'count', n: 3, tier: 'safe', odds: '3', lcs: [], fams: [], min: 0, favs: false,
      sp: local.get('pb-sport') === 'basket' ? 'basket' : 'foot' };
    try {
      var g0 = JSON.parse(session.get('tkgen') || 'null');
      if (g0 && typeof g0 === 'object') {
        Object.keys(G).forEach(function (k) {
          if (g0[k] !== undefined && typeof g0[k] === typeof G[k] && Array.isArray(g0[k]) === Array.isArray(G[k])) G[k] = g0[k];
        });
      }
    } catch (e) {}
    if (!TIER_RANGE[G.tier]) G.tier = 'safe';
    if (!(G.n >= 2 && G.n % 1 === 0)) G.n = 3;
    if (G.goal !== 'odds') G.goal = 'count';
    if (['foot', 'basket', 'all'].indexOf(G.sp) < 0) G.sp = 'foot';
    var spOk = function (sp) { return G.sp === 'all' || G.sp === sp; };
    G.fams = G.fams.filter(function (f) { return GFAM[f] && spOk(GSP[f] || 'foot'); });
    var gdata = null, gdays = [];
    var gsave = function () { session.set('tkgen', JSON.stringify(G)); };
    var addKey = function (k, n) { var d = fromKey(k); d.setDate(d.getDate() + n); return dayKey(d); };
    var medDay = function (d) { return F.med.format(fromKey(d)); };  // « Du sam. 28 nov. au … » (minuscule au milieu de la phrase)
    // Jours de la période choisie, parmi ceux qui ont encore des matchs à venir
    var perDays = function () {
      var today = dayKey(new Date()), a = today, b = today;
      if (G.per === 'tomorrow') a = b = addKey(today, 1);
      else if (G.per === '3' || G.per === '7') b = addKey(today, +G.per - 1);
      else if (G.per === 'custom' && G.from && G.to) { a = G.from < G.to ? G.from : G.to; b = G.from < G.to ? G.to : G.from; }
      return { a: a, b: b, days: gdays.filter(function (d) { return d >= a && d <= b; }) };
    };
    var perTxt = function (r) {
      var today = dayKey(new Date());
      if (r.a === r.b) return r.a === today ? T.tk_today : r.a === addKey(today, 1) ? T.tk_tomorrow : cap(F.long.format(fromKey(r.a)));
      return fmt(T.gen_range, { a: medDay(r.a), b: medDay(r.b) });
    };
    var lcOf = function (m) { return m.lc || m.lg; };
    // Matchs fiables de la période, puis favoris et compétitions choisies
    var genPool = function (withLg) {
      var r = perDays(), ft = Favs.teams(), fl = Favs.leagues();
      return openMatches(gdata).filter(function (m) {
        if (!m.e || r.days.indexOf(m.d) < 0 || !spOk(sportOf(m))) return false;
        if (G.favs && ft.indexOf(m.h) < 0 && ft.indexOf(m.a) < 0 && fl.indexOf(lcOf(m)) < 0) return false;
        return !withLg || !G.lcs.length || G.lcs.indexOf(lcOf(m)) >= 0;
      });
    };
    // Paris gardés : types choisis, cote bookmaker estimée d'au moins la cote minimale
    var keepCand = function (c) {
      if (G.fams.length && !G.fams.some(function (f) { return GFAM[f].indexOf(FAM[c.key]) >= 0; })) return false;
      return !G.min || c.fair / (1 + MARGIN) >= G.min - 1e-9;
    };
    var nOf = function (n) { return n ? (n === 1 ? T.tk_1 : fmt(T.tk_n, { n: n })) : T.gen_zero; };
    var renderGen = function () {
      if (!gdata) return;
      var today = dayKey(new Date());
      if (!G.per) G.per = gdays.indexOf(today) >= 0 || !gdays.length ? 'today' : 'tomorrow';
      if (G.per === 'custom') {
        if (gdays.indexOf(G.from) < 0) G.from = gdays[0] || today;
        if (gdays.indexOf(G.to) < 0) G.to = gdays[Math.min(gdays.length - 1, gdays.indexOf(G.from) + 6)] || G.from;
      }
      var fl = Favs.leagues();
      var hasFav = !!(Favs.teams().length || fl.length);
      if (!hasFav) G.favs = false;
      $$('#gp-quick .chip', gen).forEach(function (b) {
        var on = b.dataset.per === G.per;
        b.classList.toggle('on', on);
        b.setAttribute('aria-pressed', on);
      });
      $('#gp-range').hidden = G.per !== 'custom';
      var opts = gdays.map(function (d) { return '<option value="' + d + '">' + esc(cap(F.long.format(fromKey(d)))) + '</option>'; }).join('');
      ['#gp-from', '#gp-to'].forEach(function (id, i) {
        var sel = $(id);
        if (sel._o !== opts) { sel.innerHTML = opts; sel._o = opts; }
        sel.value = i ? G.to : G.from;
      });
      var ms = genPool(false);
      $('#gp-sum').textContent = perTxt(perDays()) + ' · ' + nOf(genPool(true).length);
      $$('#gg-seg button', gen).forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.goal === G.goal); });
      $$('.gg', gen).forEach(function (p) { p.hidden = p.dataset.goal !== G.goal; });
      $('#gg-n').value = String(G.n);
      $$('#gl-tier button', gen).forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.tier === G.tier); });
      if (doc.activeElement !== $('#gg-odds')) $('#gg-odds').value = G.odds;
      // Compétitions de la période : favoris d'abord, puis les plus fournies
      var lgs = {};
      ms.forEach(function (m) { var k = lcOf(m); if (!lgs[k]) lgs[k] = { k: k, name: m.lg, n: 0 }; lgs[k].n++; });
      G.lcs.forEach(function (k) {
        if (lgs[k]) return;
        var m0 = gdata.matches.filter(function (m) { return lcOf(m) === k; })[0];
        lgs[k] = { k: k, name: m0 ? m0.lg : k, n: 0 };
      });
      var lgl = Object.keys(lgs).map(function (k) { return lgs[k]; }).sort(function (x, y) {
        return (fl.indexOf(y.k) >= 0) - (fl.indexOf(x.k) >= 0) || y.n - x.n || (x.name < y.name ? -1 : 1);
      });
      $('#gm-lg').innerHTML = lgl.map(function (l) {
        var on = G.lcs.indexOf(l.k) >= 0;
        return '<button class="chip' + (on ? ' on' : '') + '" type="button" data-lc="' + esc(l.k) + '" aria-pressed="' + on + '">' +
          esc(l.name) + '<span class="count">' + l.n + '</span></button>';
      }).join('') || '<p class="note">' + esc(T.gen_no_match) + '</p>';
      $$('#gs-seg button', gen).forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.sp === G.sp); });
      $$('#gm-fam .chip', gen).forEach(function (b) {
        var on = G.fams.indexOf(b.dataset.fam) >= 0;
        b.hidden = !spOk(b.dataset.sp || 'foot');
        b.classList.toggle('on', on);
        b.setAttribute('aria-pressed', on);
      });
      $('#gm-min').value = G.min ? G.min.toFixed(2) : '0';
      var fs = $('#gm-favs');
      fs.checked = G.favs;
      fs.disabled = !hasFav;
      $('#gm-favs-help').textContent = hasFav ? T.gen_favs_help : T.gen_favs_empty;
      var nf = (G.lcs.length ? 1 : 0) + (G.fams.length ? 1 : 0) + (G.min ? 1 : 0) + (G.favs ? 1 : 0);
      var badge = $('#gm-n');
      badge.hidden = !nf;
      badge.textContent = nf;
      gsave();
    };
    // Un réglage change : l'ancien coupon n'est plus le bon
    var changed = function () { gout.textContent = ''; renderGen(); };
    var prepAuto = function () {
      if (autoReady) return;
      autoReady = true;
      withData(function (d) {
        gdata = d;
        gdays = [];
        openMatches(d).forEach(function (m) { if (gdays.indexOf(m.d) < 0) gdays.push(m.d); });
        gdays.sort();
        renderGen();
      }, gout);
    };
    var generate = function () {
      if (!gdata) { autoReady = false; prepAuto(); return; }
      var target = 0;
      if (G.goal === 'odds') {
        target = parseFloat(String(G.odds).trim().replace(',', '.'));
        if (!isFinite(target) || target < 1.5 || target > 100) { gout.innerHTML = '<p class="empty">' + esc(T.tk_bad_target) + '</p>'; return; }
      }
      gout.innerHTML = '<p class="note">' + esc(T.gen_calc) + '</p>';
      setTimeout(function () {
        if (!alive()) return;
        var ms = genPool(true);
        var sub = perTxt(perDays());
        if (!ms.length) couponCard(null, gout, '', T.gen_no_match);
        else if (G.goal === 'odds') couponCard(autoCoupon(ms, target, keepCand), gout, sub, T.gen_none_odds);
        else {
          var legs = tierPicks(ms, TIER_RANGE[G.tier], G.n, keepCand, G.fams.length > 0);
          if (legs.length < G.n) couponCard(null, gout, '', legs.length ? fmt(T.gen_few, { k: legs.length, n: G.n }) : T.gen_few0);
          else couponCard(legs, gout, sub);
        }
        markAdded(box);
        if (gout.getBoundingClientRect().top > win.innerHeight - 120) {
          gout.scrollIntoView({ block: 'nearest', behavior: reduced.matches ? 'auto' : 'smooth' });
        }
      }, 30);
    };
    $('#gp-quick').addEventListener('click', function (e) {
      var b = e.target.closest('button[data-per]');
      if (!b) return;
      G.per = b.dataset.per;
      changed();
    });
    ['#gp-from', '#gp-to'].forEach(function (id, i) {
      $(id).addEventListener('change', function (e) { if (i) G.to = e.target.value; else G.from = e.target.value; changed(); });
    });
    $('#gg-seg').addEventListener('click', function (e) {
      var b = e.target.closest('button[data-goal]');
      if (!b) return;
      G.goal = b.dataset.goal;
      changed();
    });
    // Nombre de matchs libre, 2 au moins ; une saisie illisible remet le dernier nombre valable
    $('#gg-n').addEventListener('change', function (e) {
      var v = e.target.value.trim(), n = /^\d+$/.test(v) ? +v : 0;
      if (n >= 2) G.n = n;
      changed();
    });
    $('#gg-n').addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); e.target.blur(); generate(); } });
    $('#gl-tier').addEventListener('click', function (e) {
      var b = e.target.closest('button[data-tier]');
      if (!b) return;
      G.tier = b.dataset.tier;
      changed();
    });
    $('#gg-odds').addEventListener('input', function (e) { G.odds = e.target.value; gout.textContent = ''; gsave(); });
    $('#gg-odds').addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); generate(); } });
    $('#gg-quick').addEventListener('click', function (e) {
      var b = e.target.closest('button[data-odds]');
      if (!b) return;
      G.odds = b.dataset.odds;
      $('#gg-odds').value = G.odds;
      gsave();
      generate();
    });
    $('#gm-lg').addEventListener('click', function (e) {
      var b = e.target.closest('button[data-lc]');
      if (!b) return;
      var k = b.dataset.lc, i = G.lcs.indexOf(k);
      if (i >= 0) G.lcs.splice(i, 1); else G.lcs.push(k);
      changed();
      var nb = $$('#gm-lg .chip', gen).filter(function (x) { return x.dataset.lc === k; })[0];
      if (nb) nb.focus();
    });
    $('#gm-fam').addEventListener('click', function (e) {
      var b = e.target.closest('button[data-fam]');
      if (!b) return;
      var i = G.fams.indexOf(b.dataset.fam);
      if (i >= 0) G.fams.splice(i, 1); else G.fams.push(b.dataset.fam);
      changed();
    });
    $('#gs-seg').addEventListener('click', function (e) {
      var b = e.target.closest('button[data-sp]');
      if (!b) return;
      G.sp = b.dataset.sp;
      // Types et compétitions de l'autre sport : retirés
      G.fams = G.fams.filter(function (f) { return spOk(GSP[f] || 'foot'); });
      if (gdata) {
        var lsp = {};
        gdata.matches.forEach(function (m) { lsp[lcOf(m)] = sportOf(m); });
        G.lcs = G.lcs.filter(function (k) { return spOk(lsp[k] || 'foot'); });
      }
      changed();
    });
    $('#gm-min').addEventListener('change', function (e) { G.min = parseFloat(e.target.value) || 0; changed(); });
    $('#gm-favs').addEventListener('change', function (e) { G.favs = e.target.checked; changed(); });
    $('#gen-go').addEventListener('click', generate);

    // --- Mon carnet : coupons joués (réglés tout seuls avec les vrais scores) et bilan ---
    var bk = $('#bk');
    var bkShown = 20, bkBusy = false, bkAgain = false, bkVs = [];
    // Filtre de la liste et mois affiché dans « Mon mois » (26/12/2026)
    var bkFilter = 'all', bkMonth = null;
    var monthKey = function (d) { d = new Date(d); return d.getFullYear() + '-' + ('0' + (d.getMonth() + 1)).slice(-2); };
    var monthAdd = function (k, n) { var p = k.split('-'), d = new Date(+p[0], +p[1] - 1 + n, 1); return monthKey(d); };
    var monthTxt = function (k) {
      var p = k.split('-');
      return cap(new Intl.DateTimeFormat(loc, { month: 'long', year: 'numeric' }).format(new Date(+p[0], +p[1] - 1, 1)));
    };
    var monthShort = function (k) {
      var p = k.split('-');
      return new Intl.DateTimeFormat(loc, { month: 'short' }).format(new Date(+p[0], +p[1] - 1, 1)).replace('.', '');
    };
    // Budget du mois : gardé sur ce téléphone, dans la monnaie du membre (jeu responsable)
    var Budget = {
      get: function (cur) { try { var o = JSON.parse(local.get('pb-budget') || 'null'); return o && o.cur === cur && o.v > 0 ? o.v : null; } catch (e) { return null; } },
      set: function (cur, v) { if (v) local.set('pb-budget', JSON.stringify({ cur: cur, v: v })); else local.del('pb-budget'); }
    };
    var RES_TXT = { won: T.bk_won, lost: T.bk_lost, void: T.bk_void };
    // État de chaque pari et du coupon ; le résultat gardé dans le compte (réglé ou donné à la main) passe en premier
    var slipView = function (r, R) {
      var now = Date.now();
      var legs = (r.legs || []).map(function (l) {
        var s = Book.legState(l, R), ko = new Date(l.ko).getTime();
        // Pas de résultat 36 h après le coup d'envoi (ou plus de 21 jours) : introuvable, le membre le donne à la main
        var shown = s === 'nv' || (s === null && ko < now - 36 * 3600e3) ? 'unknown' : s === null ? (ko > now ? 'wait' : 'live') : s;
        return { l: l, s: s, shown: shown, m: R && (R.m[l.mid] || (R.b && R.b[l.mid])) };
      });
      var auto = Book.couponState(legs.map(function (x) { return x.s; }));
      var res = r.res || auto;
      var stuck = !res && legs.every(function (x) { return x.s !== null && x.s !== 'nv' ? true : x.shown === 'unknown'; }) &&
        legs.some(function (x) { return x.shown === 'unknown'; });
      var p = 1;
      legs.forEach(function (x) { p *= x.l.p || 1; });
      // Cote réellement payée : un match remboursé compte pour une cote de 1 (sa cote bookmaker est estimée)
      var odds = r.odds == null ? null : +r.odds;
      if (odds && res === 'won') {
        legs.forEach(function (x) { if (x.s === 'void' && x.l.fair) odds /= Math.max(1, x.l.fair / (1 + MARGIN)); });
        odds = Math.max(1, odds);
      }
      var stake = r.stake == null ? null : +r.stake;
      var back = stake === null ? null : res === 'won' ? (odds ? stake * odds : null) : res === 'void' ? stake : res === 'lost' ? 0 : null;
      return { r: r, legs: legs, auto: auto, res: res, stuck: stuck, p: p, odds: odds, stake: stake, back: back };
    };
    var legLine = function (x) {
      var l = x.l, extra = '';
      if (x.m && (l.key === 'co' || l.key === 'ca')) {
        var a = l.key === 'co' ? x.m[2] : x.m[4], b = l.key === 'co' ? x.m[3] : x.m[5];
        if (a != null && b != null) extra = ' · ' + fmt(T['bk_' + l.key], { n: a + b });
      }
      var sc = x.m ? x.m[0] + '\u00a0–\u00a0' + x.m[1] : '';
      var when = x.shown === 'wait' ? whenTxt(l.ko) : x.shown === 'unknown' ? T.bk_leg_unknown : x.shown === 'live' ? whenTxt(l.ko) : sc + extra;
      var ic = x.shown === 'won' ? IC_WON : x.shown === 'lost' ? IC_X : x.shown === 'void' ? IC_VOID : IC_CLOCK;
      var cls = x.shown === 'won' || x.shown === 'lost' || x.shown === 'void' ? x.shown : 'wait';
      return '<li><span class="dc-l"><b>' + esc(l.l) + '</b><small>' + esc(l.h + ' – ' + l.a + (when ? ' · ' + when : '')) + '</small></span>' +
        '<span class="dc-p">' + pctTxt(l.p) + '</span><span class="dc-r ' + cls + '" title="' +
        esc(RES_TXT[x.shown] || (x.shown === 'unknown' ? T.bk_leg_unknown : x.shown === 'wait' ? T.bk_leg_wait : T.bk_pending)) + '">' + ic + '</span></li>';
    };
    var slipHtml = function (v) {
      var r = v.r, cur = r.cur;
      var open = v.legs.some(function (x) { return new Date(x.l.ko).getTime() > Date.now(); });
      var acts = '<div class="sl-acts"><button class="btn ghost" type="button" data-share="' + esc(r.id) + '">' + IC_SHARE + esc(T.bk_share) + '</button>' +
        (open ? '<button class="btn ghost" type="button" data-replay="' + esc(r.id) + '">' + IC_REPLAY + esc(T.bk_replay) + '</button>' : '') + '</div>';
      var head = (r.name ? '<p class="sl-name">' + esc(r.name) + '</p>' : '') +
        '<div class="dc-head"><span class="pk-res ' + (v.res || 'pend') + '">' + esc(RES_TXT[v.res] || T.bk_pending) + '</span>' +
        '<span class="dc-meta">' + esc(fmt(T.bk_played, { d: F.med.format(new Date(r.created_at)) }) + ' · ' +
        (v.legs.length === 1 ? T.tk_1 : fmt(T.tk_n, { n: v.legs.length }))) + '</span>' +
        (v.res ? '' : '<button class="sl-edit" type="button" data-edit="' + esc(r.id) + '" aria-label="' + esc(T.bk_edit) + '" title="' +
          esc(T.bk_edit) + '">' + IC_EDIT + '</button>') +
        '<button class="sl-del" type="button" data-del="' + esc(r.id) + '" aria-label="' + esc(T.bk_del) + '" title="' + esc(T.bk_del) + '">' + IC_TRASH + '</button></div>';
      var cell = function (k, val, cls) { return '<span' + (cls ? ' class="' + cls + '"' : '') + '><small>' + esc(k) + '</small><b>' + esc(val) + '</b></span>'; };
      var foot = cell(T.bk_chance, pctTxt(v.p)) + (r.odds != null ? cell(T.bk_odds, oddsTxt(+r.odds)) : '') +
        (v.stake !== null ? cell(T.bk_stake, cash(v.stake, cur)) : '') +
        (v.back !== null ? cell(T.bk_back, cash(v.back, cur), v.back > v.stake ? 'up' : v.back < v.stake ? 'down' : '') : '');
      var manual = v.stuck ? '<div class="sl-manual"><p>' + esc(T.bk_manual) + '</p><div><button class="btn ghost" type="button" data-mark="won" data-id="' +
        esc(r.id) + '">' + IC_WON + esc(T.bk_mark_won) + '</button><button class="btn ghost" type="button" data-mark="lost" data-id="' + esc(r.id) + '">' +
        IC_X + esc(T.bk_mark_lost) + '</button></div></div>' : '';
      return '<article class="dcoupon slip ' + (v.res || 'pend') + '">' + head + '<ol class="dc-legs">' + v.legs.map(legLine).join('') + '</ol>' +
        '<div class="sl-foot">' + foot + '</div>' + manual + acts + '</article>';
    };
    var sumHtml = function (vs) {
      var c = { won: 0, lost: 0, void: 0, pend: 0 }, ann = 0, by = {}, cnt = 0;
      vs.forEach(function (v) {
        c[v.res || 'pend'] += 1;
        if (v.res === 'won' || v.res === 'lost') { ann += v.p; cnt += 1; }
        if (v.stake === null || !v.r.cur) return;
        var m = by[v.r.cur] = by[v.r.cur] || { staked: 0, back: 0, play: 0, n: 0 };
        if (!v.res) m.play += v.stake;
        else if (v.back !== null) { m.staked += v.stake; m.back += v.back; m.n += 1; }
      });
      var box = function (k, n, cls) { return '<div class="' + cls + '"><small>' + esc(k) + '</small><b>' + n + '</b></div>'; };
      var bar = function (k, p, txt) {
        return '<li><span>' + esc(k) + '</span><b>' + pctTxt(p) + '</b><i class="meter"><i class="' + (p >= 0.5 ? 'hi' : p >= 0.3 ? 'mid' : '') +
          '" style="width: ' + (Math.min(p, 1) * 100).toFixed(1) + '%"></i></i>' + (txt ? '<small>' + esc(txt) + '</small>' : '') + '</li>';
      };
      var h = '<section class="card bk-sum"><div class="bk-top"><h2>' + esc(T.bk_sum_title) + '</h2><span>' +
        esc(vs.length === 1 ? T.bk_sum_n1 : fmt(T.bk_sum_n, { n: vs.length })) + '</span></div>' +
        '<div class="bk-counts">' + box(T.bk_n_won, c.won, 'won') + box(T.bk_n_lost, c.lost, 'lost') + box(T.bk_n_void, c.void, 'void') +
        box(T.bk_n_pend, c.pend, 'pend') + '</div>';
      if (cnt) {
        h += '<ul class="bk-bars">' + bar(T.bk_rate, c.won / cnt, fmt(T.bk_rate_txt, { w: c.won, n: cnt })) + bar(T.bk_ann, ann / cnt) + '</ul>' +
          '<p class="bk-note">' + esc(T.bk_rate_note) + '</p>';
      }
      Object.keys(by).sort().forEach(function (cur) {
        var m = by[cur], pr = m.back - m.staked;
        if (!m.n && !m.play) return;
        h += '<div class="bk-money">' + (m.n ? '<div class="an-grid three">' + box(T.bk_staked, esc(cash(m.staked, cur)), '') +
          box(T.bk_returned, esc(cash(m.back, cur)), '') + box(T.bk_profit, esc((pr > 0 ? '+' : '') + cash(pr, cur)), pr > 0 ? 'up' : pr < 0 ? 'down' : '') +
          '</div>' : '') + (m.play ? '<p class="bk-note">' + esc(fmt(T.bk_in_play, { m: cash(m.play, cur) })) + '</p>' : '') + '</div>';
      });
      if (Object.keys(by).length) h += '<p class="bk-note">' + esc(T.bk_money_note) + '</p>';
      return h + '</section>';
    };
    // --- « Mon mois » (26/12/2026) : dépense, gains, bénéfice, rendement, budget, 6 derniers mois, niveau de risque ---
    // Un coupon compte dans le mois où il a été joué ; l'argent seulement s'il a une mise (dans la monnaie principale)
    var mainCur = function (vs) {
      var n = {};
      vs.forEach(function (v) { if (v.stake !== null && v.r.cur) n[v.r.cur] = (n[v.r.cur] || 0) + 1; });
      var best = Object.keys(n).sort(function (a, b) { return n[b] - n[a]; })[0];
      return best || curOf();
    };
    var monthStats = function (vs, k, cur) {
      var o = { n: 0, won: 0, lost: 0, void: 0, pend: 0, staked: 0, back: 0, play: 0, ann: 0, done: 0, best: null, risk: [] };
      var RISK = [[0.5, 'bk_risk_low'], [0.2, 'bk_risk_mid'], [0, 'bk_risk_high']];
      RISK.forEach(function (x) { o.risk.push({ k: x[1], min: x[0], n: 0, won: 0, done: 0, staked: 0, back: 0 }); });
      vs.forEach(function (v) {
        if (monthKey(v.r.created_at) !== k) return;
        o.n += 1;
        o[v.res || 'pend'] += 1;
        var g = o.risk.filter(function (x) { return v.p >= x.min; })[0];
        g.n += 1;
        if (v.res === 'won' || v.res === 'lost') { o.done += 1; o.ann += v.p; g.done += 1; if (v.res === 'won') g.won += 1; }
        if (v.stake === null || v.r.cur !== cur) return;
        if (!v.res) { o.play += v.stake; return; }
        if (v.back === null) return;
        o.staked += v.stake; o.back += v.back; g.staked += v.stake; g.back += v.back;
        var gain = v.back - v.stake;
        if (gain > 0 && (!o.best || gain > o.best.gain)) o.best = { gain: gain, v: v };
      });
      return o;
    };
    var monthHtml = function (vs) {
      if (!vs.length) return '';
      var cur = mainCur(vs), now = monthKey(new Date());
      if (!bkMonth) bkMonth = now;
      var first = vs.reduce(function (a, v) { var m = monthKey(v.r.created_at); return m < a ? m : a; }, now);
      var o = monthStats(vs, bkMonth, cur), pr = o.back - o.staked;
      var spent = o.staked + o.play;
      var cell = function (k, val, cls) { return '<div' + (cls ? ' class="' + cls + '"' : '') + '><small>' + esc(k) + '</small><b>' + val + '</b></div>'; };
      var sign = function (x) { return (x > 0 ? '+' : '') + cash(x, cur); };
      var h = '<section class="card bk-month" aria-labelledby="bkm-t"><div class="bkm-nav">' +
        '<button type="button" class="bkm-go" data-month="-1" aria-label="' + esc(T.bk_m_prev) + '"' + (bkMonth <= first ? ' disabled' : '') + '>' + IC_PREV + '</button>' +
        '<h2 id="bkm-t">' + esc(T.bk_m_title) + ' · ' + esc(monthTxt(bkMonth)) + '</h2>' +
        '<button type="button" class="bkm-go" data-month="1" aria-label="' + esc(T.bk_m_next) + '"' + (bkMonth >= now ? ' disabled' : '') + '>' + IC_NEXT + '</button></div>';
      if (!o.n) return h + '<p class="bk-note">' + esc(T.bk_m_none) + '</p></section>';
      h += '<div class="bkm-hero ' + (pr > 0 ? 'up' : pr < 0 ? 'down' : '') + '"><small>' + esc(T.bk_m_profit) + '</small><b>' + esc(sign(pr)) + '</b>' +
        (o.staked ? '<span>' + esc(fmt(T.bk_m_roi, { r: (pr >= 0 ? '+' : '') + pctTxt(pr / o.staked) })) + '</span>' : '') + '</div>';
      h += '<div class="an-grid three bkm-money">' + cell(T.bk_m_spent, esc(cash(spent, cur))) + cell(T.bk_m_back, esc(cash(o.back, cur))) +
        cell(T.bk_m_play, esc(cash(o.play, cur))) + '</div>';
      h += '<p class="bkm-line">' + esc(fmt(T.bk_m_count, { n: o.n, w: o.won, l: o.lost, p: o.pend })) +
        (o.done ? ' · ' + esc(fmt(T.bk_m_rate, { r: pctTxt(o.won / o.done), a: pctTxt(o.ann / o.done) })) : '') + '</p>';
      if (o.best) h += '<p class="bkm-line">' + esc(fmt(T.bk_m_best, { g: '+' + cash(o.best.gain, cur), d: F.med.format(new Date(o.best.v.r.created_at)) })) + '</p>';
      // Budget du mois
      var bud = Budget.get(cur);
      h += '<div class="bkm-budget">';
      if (bud) {
        var r = spent / bud;
        h += '<div class="bkm-btop"><span>' + esc(T.bk_b_title) + '</span><b>' + esc(cash(spent, cur) + ' / ' + cash(bud, cur)) + '</b></div>' +
          '<i class="meter"><i class="' + (r >= 1 ? 'over' : r >= 0.8 ? 'mid' : 'hi') + '" style="width: ' + (Math.min(r, 1) * 100).toFixed(1) + '%"></i></i>' +
          '<p class="bk-note' + (r >= 1 ? ' bkm-warn' : '') + '">' + esc(r >= 1 ? fmt(T.bk_b_over, { m: cash(spent - bud, cur) }) :
            r >= 0.8 ? fmt(T.bk_b_near, { m: cash(bud - spent, cur) }) : fmt(T.bk_b_left, { m: cash(bud - spent, cur) })) + '</p>';
      } else h += '<p class="bk-note">' + esc(T.bk_b_none) + '</p>';
      h += '<div class="bkm-bform"><label class="field">' + esc(fmt(T.bk_b_label, { c: curSym(cur) })) +
        '<input id="bkm-bud" type="text" inputmode="decimal" autocomplete="off" maxlength="12" value="' + (bud ? esc(String(bud)) : '') + '"></label>' +
        '<button class="btn ghost" type="button" id="bkm-bud-save" data-cur="' + esc(cur) + '">' + esc(T.bk_b_save) + '</button></div></div>';
      // 6 derniers mois : bénéfice
      var ks = [];
      for (var i = 5; i >= 0; i--) ks.push(monthAdd(now, -i));
      var prs = ks.map(function (m) { var x = monthStats(vs, m, cur); return x.back - x.staked; });
      var top = Math.max.apply(null, prs.map(Math.abs)) || 1;
      h += '<h3 class="bkm-sub">' + esc(T.bk_m_trend) + '</h3><ol class="bkm-bars">' + ks.map(function (m, j) {
        var x = prs[j], hgt = (Math.abs(x) / top * 46).toFixed(1);
        var short = Math.abs(x) >= 1e6 ? (x / 1e6).toFixed(1).replace('.', lang === 'fr' ? ',' : '.') + ' M' :
          Math.abs(x) >= 1e3 ? Math.round(x / 1e3) + ' k' : String(Math.round(x));
        return '<li class="' + (m === bkMonth ? 'on' : '') + '" title="' + esc(monthTxt(m) + T.colon + sign(x)) + '"><span class="bkm-col">' +
          (x ? '<i class="' + (x > 0 ? 'up' : 'down') + '" style="height: ' + hgt + '%"></i>' : '') + '</span><b>' +
          esc(x ? (x > 0 ? '+' : '') + short : '0') + '</b><small>' + esc(monthShort(m)) + '</small></li>';
      }).join('') + '</ol>';
      // Par niveau de risque (chance annoncée du coupon)
      var rows = o.risk.filter(function (g) { return g.n; });
      if (rows.length) {
        h += '<h3 class="bkm-sub">' + esc(T.bk_risk_title) + '</h3><ul class="bkm-risk">' + rows.map(function (g) {
          var gp = g.back - g.staked;
          return '<li><span><b>' + esc(T[g.k]) + '</b><small>' + esc(fmt(T.bk_risk_line, { n: g.n, w: g.won, d: g.done })) + '</small></span>' +
            (g.staked ? '<em class="' + (gp > 0 ? 'up' : gp < 0 ? 'down' : '') + '">' + esc(sign(gp)) + '</em>' : '') + '</li>';
        }).join('') + '</ul>';
      }
      return h + '<p class="bk-note">' + esc(T.bk_m_note) + '</p></section>';
    };
    var FILTERS = ['all', 'pend', 'won', 'lost', 'void'];
    var filterHtml = function (vs) {
      var n = { all: vs.length, pend: 0, won: 0, lost: 0, void: 0 };
      vs.forEach(function (v) { n[v.res || 'pend'] += 1; });
      return '<div class="chips bk-filter" role="group" aria-label="' + esc(T.bk_f_label) + '">' + FILTERS.filter(function (f) { return f === 'all' || n[f]; })
        .map(function (f) {
          return '<button type="button" class="chip" data-filter="' + f + '" aria-pressed="' + (bkFilter === f) + '">' + esc(T['bk_f_' + f]) + ' · ' + n[f] + '</button>';
        }).join('') + '</div>';
    };
    var shareSlip = function (v) {
      var r = v.r, mark = { won: '✅', lost: '❌', void: '↩️' };
      var lines = [r.name ? T.tk_share_head + ' · ' + r.name : T.tk_share_head];
      v.legs.forEach(function (x, i) { lines.push((mark[x.shown] || '⏳') + ' ' + (i + 1) + '. ' + x.l.h + ' – ' + x.l.a + T.colon + x.l.l); });
      var tail = [RES_TXT[v.res] || T.bk_pending, fmt(T.tk_share_chance, { p: pctTxt(v.p), f: oddsTxt(1 / v.p) })];
      if (r.odds != null) tail.push(T.bk_odds + ' ' + oddsTxt(+r.odds));
      lines.push(tail.join(' · '));
      lines.push(location.origin + '/' + lang + '/');
      var text = lines.join('\n');
      if (navigator.share) navigator.share({ text: text }).catch(noop);
      else win.open('https://wa.me/?text=' + encodeURIComponent(text), '_blank', 'noopener');
    };
    var replaySlip = function (v) {
      var now = Date.now(), open = v.legs.map(function (x) { return x.l; }).filter(function (l) { return new Date(l.ko).getTime() > now; });
      if (!open.length) { toast(T.bk_replay_none); return; }
      var mids = {}, legs = [];
      open.forEach(function (l) { mids[l.mid] = 1; legs.push(legOf(l)); });
      Coupon.get().forEach(function (l) { if (!mids[l.mid]) legs.push(l); });
      Coupon.set(legs);
      toast(fmt(T.bk_replayed, { n: open.length }));
      mode = 'mine';
      showMode();
    };
    var renderBook = function () {
      var st = Acct.get();
      if (!st || !st.user) { bk.innerHTML = ''; return; }
      if (bkBusy) { bkAgain = true; return; }
      bkBusy = true;
      if (!bk.firstChild) bk.innerHTML = '<p class="note">' + esc(T.bk_loading) + '</p>';
      Promise.all([Book.load(), Book.results().catch(function () { return null; })]).then(function (got) {
        if (!alive()) return;
        var vs = got[0].map(function (r) { return slipView(r, got[1]); });
        // Coupon réglé tout seul : le résultat est gardé dans le compte (une seule fois)
        vs.forEach(function (v) {
          if (v.r.res || !v.auto) return;
          v.r.res = v.auto;
          Acct.slips.set(v.r.id, { res: v.auto, settled_at: new Date().toISOString() }).catch(noop);
        });
        bkVs = vs;
        if (!vs.length) { bk.innerHTML = '<p class="empty">' + esc(T.bk_empty) + '</p>'; return; }
        var list = vs.filter(function (v) { return bkFilter === 'all' || (v.res || 'pend') === bkFilter; });
        if (!list.length && bkFilter !== 'all') { bkFilter = 'all'; list = vs; }
        var keepFocus = doc.activeElement && doc.activeElement.id === 'bkm-bud';
        bk.innerHTML = monthHtml(vs) + sumHtml(vs) + filterHtml(vs) + '<div class="bk-list">' + list.slice(0, bkShown).map(slipHtml).join('') + '</div>' +
          (list.length > bkShown ? '<button class="btn ghost bk-more" type="button" id="bk-more">' + esc(T.bk_more) + '</button>' : '');
        if (keepFocus) bk.querySelector('#bkm-bud').focus();
      }, function () {
        if (alive()) bk.innerHTML = '<p class="empty">' + esc(T.bk_load_err) + '</p>';
      }).then(function () {
        bkBusy = false;
        if (bkAgain) { bkAgain = false; renderBook(); }
      });
    };
    bk.addEventListener('click', function (e) {
      var more = e.target.closest('#bk-more');
      if (more) { bkShown += 20; renderBook(); return; }
      var byId = function (id) { return bkVs.filter(function (v) { return v.r.id === id; })[0]; };
      var fb = e.target.closest('[data-filter]');
      if (fb) { bkFilter = fb.dataset.filter; bkShown = 20; renderBook(); return; }
      var mb = e.target.closest('[data-month]');
      if (mb) { bkMonth = monthAdd(bkMonth || monthKey(new Date()), +mb.dataset.month); renderBook(); return; }
      var sh = e.target.closest('[data-share]');
      if (sh) { var sv = byId(sh.dataset.share); if (sv) shareSlip(sv); return; }
      var rp = e.target.closest('[data-replay]');
      if (rp) { var rv = byId(rp.dataset.replay); if (rv) replaySlip(rv); return; }
      var bs = e.target.closest('#bkm-bud-save');
      if (bs) {
        var bv = parseNum(bk.querySelector('#bkm-bud').value);
        if (bv !== null && !(bv > 0 && bv <= 1e9)) { toast(T.bk_bad_stake); return; }
        Budget.set(bs.dataset.cur, bv);
        toast(bv ? T.bk_b_saved : T.bk_b_cleared);
        renderBook();
        return;
      }
      var edb = e.target.closest('[data-edit]');
      if (edb) { startEdit(edb.dataset.edit); return; }
      var del = e.target.closest('[data-del]');
      if (del) {
        if (!win.confirm(T.bk_del_q)) return;
        Acct.slips.del(del.dataset.del).then(function () { Book.forget(); toast(T.bk_deleted); renderBook(); }, function () { toast(T.bk_err); });
        return;
      }
      var mk = e.target.closest('[data-mark]');
      if (mk) {
        mk.disabled = true;
        Acct.slips.set(mk.dataset.id, { res: mk.dataset.mark, settled_at: new Date().toISOString() })
          .then(function () { Book.forget(); renderBook(); }, function () { mk.disabled = false; toast(T.bk_err); });
      }
    });
    bk.addEventListener('keydown', function (e) {
      if (e.key === 'Enter' && e.target.id === 'bkm-bud') { e.preventDefault(); bk.querySelector('#bkm-bud-save').click(); }
    });
    var lockLink = box.querySelector('.book-lock a');
    if (lockLink) lockLink.addEventListener('click', function () { local.set('pb-next', location.pathname); });

    showMode();
    renderMine();
    Coupon.on(function () { renderMine(); markAdded(box); }, alive);
    Acct.on(function () { renderMine(); if (mode === 'gen' && Acct.premium()) prepAuto(); renderGen(); if (mode === 'book') renderBook(); }, alive);
  };


  // =====================================================================================================
  // Membre : jour d'utilisation et parrainage (une fois par jour), récompenses, invitation, notifications
  // =====================================================================================================
  // Code d'un lien d'invitation (/i/CODE), gardé 7 jours sur le téléphone jusqu'à la création du compte
  var refCode = function () {
    try {
      var o = JSON.parse(local.get('pb-ref') || 'null');
      if (o && o.c && Date.now() - o.t < 7 * 864e5) return o.c;
    } catch (e) {}
    return null;
  };
  // iPhone (29/12/2026) : Apple n'autorise les notifications que pour Probalis ouverte depuis son icône, et seulement
  // après un geste du membre. À l'ouverture, une carte « Activer les notifications » ; « Plus tard » la cache 3 jours.
  var IosAsk = function () {
    var ua = navigator.userAgent || '';
    var ios = /iPad|iPhone|iPod/.test(ua) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
    var standalone = navigator.standalone === true || (win.matchMedia && win.matchMedia('(display-mode: standalone)').matches);
    if (!ios || !standalone || Acct.demo || !Push.ok() || doc.getElementById('ios-ask')) return;
    if (Notification.permission !== 'default' || local.get('pb-push') === 'on' || local.get('pb-push') === 'off') return;
    if (Date.now() - (+local.get('pb-ios-later') || 0) < 3 * 864e5) return;
    var box = doc.createElement('div');
    box.id = 'ios-ask';
    box.className = 'ios-ask';
    box.setAttribute('role', 'dialog');
    box.innerHTML = '<b></b><p></p><div><button type="button" class="go"></button><button type="button" class="no"></button></div>';
    box.querySelector('b').textContent = T.ios_push_title || '';
    box.querySelector('p').textContent = T.ios_push_text || '';
    var go = box.querySelector('.go'), no = box.querySelector('.no');
    go.textContent = T.ios_push_go || '';
    no.textContent = T.ios_push_later || '';
    go.addEventListener('click', function () {
      go.disabled = true;
      Push.enable().then(function () { box.remove(); toast(T.push_on); }, function (e) {
        box.remove();
        toast(e && e.code === 'denied' ? T.push_blocked : T.error);
      });
    });
    no.addEventListener('click', function () { local.set('pb-ios-later', String(Date.now())); box.remove(); });
    doc.body.appendChild(box);
  };
  var Member = {
    start: function (force) {
      var s = Acct.get();
      if (!s || !s.user || Acct.demo || !Acct.api.member) return Promise.resolve();
      Push.sync(force).catch(noop);  // les notifications de ce téléphone marchent-elles toujours ?
      IosAsk();  // iPhone (icône sur l'écran d'accueil) : propose les notifications d'un geste
      var code = refCode();
      var key = s.user.id + ':' + dayKey(new Date());
      if (!force && !code && local.get('pb-start') === key) return Promise.resolve();
      local.set('pb-start', key);
      return Acct.api.member({ action: 'start', day: dayKey(new Date()), code: code || undefined }).then(function (r) {
        if (code) {
          local.del('pb-ref');
          if (r && r.rewards) toast(T.ref_ok);
        }
        if (r && r.rewards) Rw.badge(null);
      }, function () { local.del('pb-start'); });
    }
  };

  // Récompenses : liste, activation, pastille de l'onglet
  var Rw = {
    label: function (r) {
      if (r.kind === 'premium') return fmt(T.rw_premium, { d: (T.rw_dur || {})[r.plan] || '' });
      return fmt(r.amount === 1 ? T.rw_an1 : T.rw_anN, { n: r.amount });
    },
    // Nombre de récompenses à activer (null : à recalculer), affiché sur l'onglet « Récompenses »
    badge: function (n) {
      if (n === null) {
        local.del('pb-rw-n');
        if (Acct.get() && Acct.get().user) Acct.api.rewards().then(function (l) {
          Rw.badge(l.filter(function (r) { return r.status === 'available'; }).length);
        }, noop);
        return;
      }
      if (n !== undefined) local.set('pb-rw-n', String(n));
      var v = +(local.get('pb-rw-n') || 0);
      var signed = !!(Acct.get() && Acct.get().user);
      $$('[data-rw-badge]').forEach(function (b) { b.hidden = !signed || !v; b.textContent = v > 9 ? '9+' : String(v); });
    }
  };

  var initRewards = function (scope) {
    var box = scope.querySelector('#rw');
    if (!box) return;
    var api = Acct.api;
    var q = params();
    if (q.r && q.t) {
      local.set('pb-claim', JSON.stringify({ r: q.r, t: q.t }));
      cleanUrl();
    }
    var pendingClaim = function () { try { return JSON.parse(local.get('pb-claim') || 'null'); } catch (e) { return null; } };
    var cfgRef = {};
    try { cfgRef = JSON.parse(scope.querySelector('#pb-ref-cfg').textContent); } catch (e) {}
    var icon = function (kind) { var t = scope.querySelector('#rw-ic-' + kind); return t ? t.innerHTML : ''; };
    var list = [];
    var busy = false;

    var item = function (r) {
      var el = doc.createElement('article');
      el.className = 'rw-item ' + r.kind + ' st-' + r.status;
      var when = r.status === 'used' && r.used_at ? fmt(T.rw_used, { d: F.date.format(new Date(r.used_at)) })
        : r.status === 'expired' ? T.rw_expired : r.status === 'cancelled' ? T.rw_cancelled
          : F.date.format(new Date(r.created_at));
      el.innerHTML = '<span class="ri-ic" aria-hidden="true">' + icon(r.kind) + '</span>' +
        '<div class="ri-txt"><b></b><small></small>' + (r.note ? '<q></q>' : '') + '</div>';
      el.querySelector('b').textContent = Rw.label(r);
      el.querySelector('small').textContent = ((T.rw_src || {})[r.source] || '') + ' · ' + when;
      if (r.note) el.querySelector('q').textContent = r.note;
      if (r.status === 'available') {
        var b = doc.createElement('button');
        b.type = 'button';
        b.className = 'btn ri-go';
        b.textContent = r.kind === 'premium' ? T.rw_act_premium : T.rw_act_analyses;
        b.addEventListener('click', function () { activate(r, b); });
        el.appendChild(b);
      }
      return el;
    };
    var renderList = function () {
      var open = list.filter(function (r) { return r.status === 'available'; });
      var past = list.filter(function (r) { return r.status !== 'available'; });
      var fill = function (id, rows) {
        var c = scope.querySelector('#' + id);
        c.textContent = '';
        rows.forEach(function (r) { c.appendChild(item(r)); });
        scope.querySelector('#' + id + '-box').hidden = !rows.length;
      };
      fill('rw-waiting', open);
      fill('rw-history', past);
      scope.querySelector('#rw-empty').hidden = list.length > 0;
      var friends = list.filter(function (r) { return r.source === 'referral_signup'; }).length;
      var cnt = scope.querySelector('#inv-count');
      cnt.hidden = !friends;
      cnt.textContent = fmt(friends === 1 ? T.inv_friends1 : T.inv_friendsN, { n: friends });
      Rw.badge(open.length);
    };
    var load = function () {
      return api.rewards().then(function (l) { list = l; renderList(); }, function () { flash(scope, T.error, 'bad'); });
    };
    var activate = function (r, b) {
      if (busy) return;
      busy = true;
      b.disabled = true;
      api.member({ action: 'activate', id: r.id }).then(function (res) {
        busy = false;
        if (res && res.kind === 'premium' && res.premium_until) flash(scope, fmt(T.rw_done_premium, { d: F.date.format(new Date(res.premium_until)) }));
        else flash(scope, fmt(T.rw_done_analyses, { n: r.amount }));
        win.scrollTo({ top: 0, behavior: reduced.matches ? 'auto' : 'smooth' });
        return (Acct.demo ? Promise.resolve() : api.session()).then(load);
      }).catch(function () { busy = false; b.disabled = false; toast(T.error); });
    };
    // Lien de l'e-mail cadeau : on valide, puis le cadeau apparaît dans la liste
    var claim = function () {
      var c = pendingClaim();
      if (!c) return Promise.resolve();
      flash(scope, T.rw_claim_wait);
      return api.member({ action: 'claim', id: c.r, token: c.t }).then(function (res) {
        local.del('pb-claim');
        flash(scope, res && res.status === 'expired' ? T.rw_claim_expired : T.rw_claim_ok, res && res.status === 'expired' ? 'warn' : undefined);
      }, function (e) {
        if (e && e.code === 'other_account') { flash(scope, T.rw_claim_other, 'warn'); return; }
        local.del('pb-claim');
        flash(scope, e && (e.code === 'bad_link' || e.code === 'unknown') ? T.rw_claim_bad : T.error, 'warn');
      });
    };
    // Barème du parrainage (réglable dans l'admin) : les chiffres de la page suivent la base
    var showRef = function (v) {
      if (!v) return;
      cfgRef = v;
      var buy = Object.keys(v.purchase || {}).map(function (k) { return v.purchase[k]; }).filter(function (n) { return n > 0; });
      var set = function (k, txt) { var el = scope.querySelector('[data-ref="' + k + '"]'); if (el) el.textContent = txt; };
      set('signup', '+' + v.signup);
      set('active', '+' + v.active);
      if (buy.length) set('buy', '+' + Math.min.apply(null, buy) + (lang === 'fr' ? ' à ' : ' to ') + '+' + Math.max.apply(null, buy));
      var t1 = scope.querySelector('[data-ref-text="active"]');
      if (t1) t1.textContent = fmt(T.inv_active_js || t1.textContent.replace(/\d+/, '{d}'), { d: v.active_days });
      var t2 = scope.querySelector('[data-ref-text="welcome"] span');
      if (t2) t2.textContent = t2.textContent.replace(/\d+/, String(v.welcome));
      var t3 = scope.querySelector('[data-ref-text="cap"]');
      if (t3) t3.textContent = t3.textContent.replace(/\d+/, String(v.monthly_cap));
    };
    var invite = function (s) {
      // En démo, un code d'exemple (le vrai est donné par la base à la création du compte)
      var code = (s.profile && s.profile.ref_code) || (Acct.demo ? 'DEMO23' : null);
      var url = location.origin + '/i/' + (code || '');
      var input = scope.querySelector('#inv-url');
      input.value = code ? url : '…';
      var msg = fmt(T.inv_msg, { n: cfgRef.welcome || 2, u: url });
      scope.querySelector('#inv-wa').setAttribute('href', 'https://wa.me/?text=' + encodeURIComponent(msg));
      var sh = scope.querySelector('#inv-share');
      sh.hidden = !navigator.share;
      sh.onclick = function () { navigator.share({ title: 'Probalis', text: msg }).catch(noop); };
      scope.querySelector('#inv-copy').onclick = function () {
        var done = function () { toast(T.inv_copied); };
        if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(url).then(done, function () { input.select(); });
        else { input.select(); try { doc.execCommand('copy'); done(); } catch (e) {} }
      };
    };
    var render = function (s) {
      box.dataset.state = s && s.user ? 'in' : 'out';
      if (!s || !s.user) {
        if (pendingClaim()) flash(scope, T.rw_claim_signin, 'warn');
        return;
      }
      scope.querySelector('#rw-bonus').textContent = String((s.profile && s.profile.bonus_analyses) || 0);
      invite(s);
    };
    scope.querySelector('#rw-signin').addEventListener('click', function () { local.set('pb-next', location.pathname); });
    var first = function (s) {
      render(s);
      if (!s || !s.user) return;
      claim().then(load);
      api.referral().then(showRef, noop);
    };
    var s0 = Acct.get();
    if (!Acct.demo && Acct.hasToken() && !s0) api.session().then(first, function () { first(Acct.get()); });
    else first(s0);
    Acct.on(render, function () { return box.isConnected; });
  };

  // Page d'invitation (/i/CODE) : le code est gardé jusqu'à la création du compte
  var initInvite = function (scope) {
    var box = scope.querySelector('#invp');
    if (!box) return;
    var q = params();
    var code = String(q.c || '').toUpperCase();
    if (/^[A-Z0-9]{4,12}$/.test(code)) {
      // Visiteur non francophone : la même invitation en anglais (une seule fois)
      if (lang === 'fr' && !/^fr/i.test(navigator.language || 'fr') && !session.get('pb-inv-lang')) {
        session.set('pb-inv-lang', '1');
        location.replace('/en/invite.html?c=' + code);
        return;
      }
      local.set('pb-ref', JSON.stringify({ c: code, t: Date.now() }));
      cleanUrl();
    }
    var render = function (s) {
      box.dataset.state = s && s.user ? 'have' : refCode() ? '' : 'bad';
    };
    render(Acct.get());
    Acct.on(render, function () { return box.isConnected; });
    scope.querySelector('#invp-go').addEventListener('click', function () {
      local.set('pb-next', '/' + lang + '/recompenses.html');
    });
  };

  // Notifications : abonnement de ce téléphone (clé publique demandée à la fonction « member »).
  // Le téléphone et le serveur peuvent se perdre de vue (abonnement expiré, appli réinstallée, autre compte, compte
  // supprimé…) : Push.sync() le vérifie une fois par jour et refait l'abonnement sans rien demander. Ce que veut le
  // membre reste sur le téléphone, dans pb-push : « on » (activées), « off » (coupées par lui), « lost » (autorisation
  // retirée par le téléphone : lui seul peut la redonner).
  // <push>
  var Push = {
    run: null,   // vérification en cours
    going: null, // activation en cours
    tried: 0,    // heure de la dernière vérification (une erreur n'est pas retentée à chaque page)
    ok: function () { return 'serviceWorker' in navigator && 'PushManager' in win && 'Notification' in win; },
    key: function (b64) {
      var pad = '='.repeat((4 - b64.length % 4) % 4);
      var raw = atob((b64 + pad).replace(/-/g, '+').replace(/_/g, '/'));
      var out = new Uint8Array(raw.length);
      for (var i = 0; i < raw.length; i++) out[i] = raw.charCodeAt(i);
      return out;
    },
    current: function () {
      if (!Push.ok()) return Promise.resolve(null);
      return navigator.serviceWorker.ready.then(function (reg) { return reg.pushManager.getSubscription(); }).catch(function () { return null; });
    },
    // Ce qu'on montre au membre : on, off, lost, blocked, ios ou unsupported
    state: function () {
      if (Acct.demo) return Promise.resolve(local.get('pb-demo-push') ? 'on' : 'off');
      if (!Push.ok()) {
        var ua = navigator.userAgent || '';
        var ios = /iPad|iPhone|iPod/.test(ua) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
        var standalone = (win.matchMedia && win.matchMedia('(display-mode: standalone)').matches) || navigator.standalone;
        return Promise.resolve(ios && !standalone ? 'ios' : 'unsupported');
      }
      if (Notification.permission === 'denied') return Promise.resolve('blocked');
      return Push.current().then(function (sub) {
        var want = local.get('pb-push');
        if (sub && want !== 'off' && Notification.permission === 'granted') return 'on';
        return want === 'lost' ? 'lost' : 'off';
      });
    },
    mark: function (sub) {
      var s = Acct.get();
      return (s && s.user ? s.user.id : '') + ':' + dayKey(new Date()) + ':' + String(sub.endpoint).slice(-24);
    },
    // Abonne ce téléphone et le dit au serveur. Un abonnement déjà là est gardé, sauf s'il date d'une autre clé ou si le
    // serveur ne le connaît plus : il est mort, on en fait un neuf (une seule fois : fresh).
    link: function (fresh) {
      return Promise.all([navigator.serviceWorker.ready, Acct.api.member({ action: 'push_key' })]).then(function (a) {
        var pm = a[0].pushManager;
        var key = a[1] && a[1].key;
        if (!key) throw new Error('key');
        return pm.getSubscription().then(function (old) {
          var keep = !!old && !fresh && local.get('pb-push-key') === key;
          return (keep ? Promise.resolve(old) : (old ? old.unsubscribe() : Promise.resolve()).then(function () {
            return pm.subscribe({ userVisibleOnly: true, applicationServerKey: Push.key(key) });
          })).then(function (sub) {
            local.set('pb-push-key', key);
            return Acct.api.member({ action: 'push_sub', sub: sub.toJSON(), lang: lang }).then(function (r) {
              if (keep && r && r.known === false) return Push.link(true);
              local.set('pb-push', 'on');
              local.set('pb-push-ok', Push.mark(sub));
              return 'on';
            });
          });
        });
      });
    },
    // Vérifie que le serveur connaît toujours ce téléphone, et répare sinon. force : même si c'est déjà fait aujourd'hui.
    // Donne on, lost, blocked, ou rien (pas connecté, jamais activées, coupées par le membre, ou regardé il y a moins de 10 min).
    sync: function (force) {
      var s = Acct.get();
      if (Acct.demo || !s || !s.user || !Push.ok() || local.get('pb-push') === 'off') return Promise.resolve(null);
      if (Push.run) return Push.run;
      if (!force && Date.now() - Push.tried < 10 * 60e3) return Promise.resolve(null);
      Push.tried = Date.now();
      // Seul un geste du membre peut les rallumer : dit une seule fois
      var lost = function () {
        if (local.get('pb-push') !== 'lost') { local.set('pb-push', 'lost'); toast(T.push_lost); }
        return 'lost';
      };
      var run = Push.current().then(function (sub) {
        var want = local.get('pb-push');
        if (!sub && !want) return null;
        if (!want) local.set('pb-push', 'on');  // activées avant cette version
        if (Notification.permission === 'denied') return 'blocked';
        if (Notification.permission !== 'granted') return lost();
        if (sub && !force && local.get('pb-push-ok') === Push.mark(sub)) return 'on';
        // Certains téléphones (iPhone) peuvent refuser un abonnement fait sans toucher l'écran
        return Push.link(false).catch(function (e) { if (e && e.name === 'NotAllowedError') return lost(); throw e; });
      });
      var done = function () { if (Push.run === run) Push.run = null; };
      Push.run = run;
      run.then(done, done);
      return run;
    },
    // Une vérification en route se termine d'abord (sinon elle pourrait défaire ce que le membre vient de choisir)
    idle: function () { return Promise.resolve(Push.run).catch(noop); },
    enable: function () {
      if (Acct.demo) { local.set('pb-demo-push', '1'); return Promise.resolve('on'); }
      // Deux cloches touchées coup sur coup : une seule activation (et une seule notification d'essai)
      if (Push.going) return Push.going;
      var go = Notification.requestPermission().then(function (perm) {
        if (perm !== 'granted') { var e = new Error('denied'); e.code = 'denied'; throw e; }
        return Push.idle();
      }).then(function () { return Push.link(false); }).then(function (r) {
        Acct.api.member({ action: 'push_test' }).catch(noop);
        return r;
      });
      var done = function () { if (Push.going === go) Push.going = null; };
      Push.going = go;
      go.then(done, done);
      return go;
    },
    disable: function () {
      if (Acct.demo) { local.del('pb-demo-push'); return Promise.resolve(); }
      return Push.idle().then(Push.current).then(function (sub) {
        if (!sub) { local.set('pb-push', 'off'); return; }
        var ep = sub.endpoint;
        return sub.unsubscribe().then(function () {
          local.set('pb-push', 'off');
          return Acct.api.member({ action: 'push_unsub', endpoint: ep }).catch(noop);
        });
      });
    }
  };
  // </push>
  // <android> Vraie appli Android (29/12/2026) : plus de Chrome, donc plus de web push. L'appli donne un pont
  // « ProbalisAndroid » : autorisation d'Android (vraie fenêtre « Autoriser les notifications »), jeton Firebase du
  // téléphone (gardé côté serveur sous « fcm:<jeton> »), partage d'Android. Mêmes états et mêmes choix qu'avant.
  var NAT = win.ProbalisAndroid || null;
  if (NAT) {
    var natN = 0, natW = {};
    win.__pbNative = function (id, ok, v) {
      var w = natW[id];
      if (!w) return;
      delete natW[id];
      if (ok) w[0](v); else w[1](new Error(v || 'natif'));
    };
    var nat = function (m, a) {
      return new Promise(function (res, rej) {
        var id = ++natN;
        natW[id] = [res, rej];
        try { NAT.call(id, m, a == null ? '' : String(a)); } catch (e) { delete natW[id]; rej(e); }
      });
    };
    if (!navigator.share) {
      navigator.share = function (d) {
        d = d || {};
        try { NAT.share(String(d.text || d.title || ''), String(d.url || '')); return Promise.resolve(); }
        catch (e) { return Promise.reject(e); }
      };
    }
    var natPerm = function () { try { return NAT.perm(); } catch (e) { return 'denied'; } };
    var natSub = function () { return nat('token').then(function (t) { return t ? { endpoint: 'fcm:' + t } : null; }); };
    Push.ok = function () { try { return !!NAT.firebase(); } catch (e) { return false; } };
    Push.current = function () { return Push.ok() ? natSub().catch(function () { return null; }) : Promise.resolve(null); };
    Push.state = function () {
      if (Acct.demo) return Promise.resolve(local.get('pb-demo-push') ? 'on' : 'off');
      if (!Push.ok()) return Promise.resolve('unsupported');
      var p = natPerm(), want = local.get('pb-push');
      if (p === 'denied') return Promise.resolve('blocked');
      if (want === 'on' && p === 'granted') return Promise.resolve('on');
      return Promise.resolve(want === 'lost' ? 'lost' : 'off');
    };
    Push.link = function () {
      return natSub().then(function (sub) {
        if (!sub) throw new Error('token');
        return Acct.api.member({ action: 'push_sub', fcm: sub.endpoint.slice(4), lang: lang }).then(function () {
          local.set('pb-push', 'on');
          local.set('pb-push-ok', Push.mark(sub));
          return 'on';
        });
      });
    };
    Push.sync = function (force) {
      var s = Acct.get();
      if (Acct.demo || !s || !s.user || !Push.ok() || local.get('pb-push') === 'off') return Promise.resolve(null);
      // Première ouverture de la vraie appli (29/12/2026) : l'abonnement de Chrome n'existe plus ici, et rien ne
      // demandait l'autorisation, d'où aucune notification. Une seule fois, connecté : la fenêtre d'Android s'ouvre
      // (« Autoriser les notifications ? ») et le téléphone est inscrit. Refusé : on n'insiste pas (Mon compte le permet).
      if (!local.get('pb-push') && !local.get('pb-nat-asked')) {
        local.set('pb-nat-asked', '1');
        return Push.enable().catch(function () { return null; });
      }
      if (Push.run) return Push.run;
      if (!force && Date.now() - Push.tried < 10 * 60e3) return Promise.resolve(null);
      Push.tried = Date.now();
      var run = natSub().then(function (sub) {
        var want = local.get('pb-push');
        if (!want) return null;
        var p = natPerm();
        if (p === 'denied') return 'blocked';
        if (p !== 'granted') {
          if (want !== 'lost') { local.set('pb-push', 'lost'); toast(T.push_lost); }
          return 'lost';
        }
        if (sub && !force && local.get('pb-push-ok') === Push.mark(sub)) return 'on';
        return Push.link();
      });
      var done = function () { if (Push.run === run) Push.run = null; };
      Push.run = run;
      run.then(done, done);
      return run;
    };
    Push.enable = function () {
      if (Acct.demo) { local.set('pb-demo-push', '1'); return Promise.resolve('on'); }
      if (Push.going) return Push.going;
      // Refusées pour de bon : seuls les réglages du téléphone peuvent les rendre
      if (natPerm() === 'denied') {
        try { NAT.settings(); } catch (e) {}
        var d = new Error('denied');
        d.code = 'denied';
        return Promise.reject(d);
      }
      var go = nat('ask').then(function (perm) {
        if (perm !== 'granted') { var e = new Error('denied'); e.code = 'denied'; throw e; }
        return Push.idle();
      }).then(function () { return Push.link(); }).then(function (r) {
        Acct.api.member({ action: 'push_test' }).catch(noop);
        return r;
      });
      var done = function () { if (Push.going === go) Push.going = null; };
      Push.going = go;
      go.then(done, done);
      return go;
    };
    Push.disable = function () {
      if (Acct.demo) { local.del('pb-demo-push'); return Promise.resolve(); }
      return Push.idle().then(Push.current).then(function (sub) {
        local.set('pb-push', 'off');
        if (sub) return Acct.api.member({ action: 'push_unsub', endpoint: sub.endpoint }).catch(noop);
      });
    };
  }
  // </android>
  var initPush = function (scope) {
    var card = scope.querySelector('#push-card');
    if (!card) return;
    var dev = card.querySelector('#push-device');
    var touched = false;
    var uid = null;
    var set = function (st) { card.dataset.state = st; dev.checked = st === 'on'; };
    // D'abord ce que dit le téléphone, puis ce que confirme le serveur
    var refresh = function () {
      Push.state().then(function (st) {
        if (touched) return;
        set(st);
        return Push.sync(true).then(function (r) { if (r && !touched) set(r); });
      }).catch(noop);
    };
    dev.addEventListener('change', function () {
      touched = true;
      dev.disabled = true;
      var want = dev.checked;
      (want ? Push.enable() : Push.disable()).then(function () {
        dev.disabled = false;
        set(want ? 'on' : 'off');
        toast(want ? T.push_on : T.push_off);
      }, function (e) {
        dev.disabled = false;
        if (e && e.code === 'denied') { set('blocked'); toast(T.push_blocked); return; }
        set(want ? 'off' : 'on');
        toast(T.error);
      });
    });
    var who = function () { var s = Acct.get(); return s && s.user ? s.user.id : ''; };
    uid = who();
    refresh();
    Acct.on(function () { if (who() !== uid) { uid = who(); refresh(); } }, function () { return card.isConnected; });
  };

  // --- Historique des analyses : onglets Aujourd'hui / Hier / Avant-hier / 7 jours ---
  // ---------- Historique : réussite par période (hier, 7 jours, 30 jours, depuis le début) ----------
  var initHistPer = function (scope) {
    var seg = (scope || doc).querySelector('#hper');
    if (!seg) return;
    var btns = $$('button[data-per]', seg);
    var blocks = $$('.hper', seg.parentNode);
    var keys = btns.map(function (b) { return b.dataset.per; });
    var show = function (key) {
      btns.forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.per === key); });
      blocks.forEach(function (p) { p.classList.toggle('on', p.dataset.per === key); });
      session.set('hper', key);
    };
    show(keys.indexOf(session.get('hper')) >= 0 ? session.get('hper') : 'all');
    seg.addEventListener('click', function (e) {
      var b = e.target.closest('button[data-per]');
      if (b) show(b.dataset.per);
    });
  };

  var initHistAn = function (scope) {
    var seg = (scope || doc).querySelector('#ha-seg');
    if (!seg) return;
    var box = seg.parentNode;
    var panels = $$('.ha-panel', box);
    var show = function (key) {
      $$('button', seg).forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.ha === key); });
      panels.forEach(function (p) { p.hidden = p.dataset.ha !== key; });
    };
    // On ouvre le premier onglet qui a des matchs (« Hier » vide un lendemain sans match → « Avant-hier » ou « 7 jours »)
    var full = panels.filter(function (p) { return !p.querySelector(':scope > p.empty'); })[0];
    var first = seg.querySelector('button');
    show(full ? full.dataset.ha : (first ? first.dataset.ha : 'w'));
    seg.addEventListener('click', function (e) {
      var b = e.target.closest('button[data-ha]');
      if (b) show(b.dataset.ha);
    });
  };

  // =====================================================================================================
  // Chance en direct des paris du match (mise à niveau 5, 27/11/2026) : même calcul que probalis/core/inplay.py.
  // Les buts déjà marqués sont acquis ; ceux qui restent suivent la loi de Poisson de l'analyse (buts attendus,
  // data-xg du bloc Premium des paris du match), réduite à la part du match qui reste à jouer. Cette part suit le
  // profil des buts minute par minute appris sur 2025/26 et testé sur 2026/27 (CFG.ip, football/endirect.py).
  // Corners et cartons : le compte en direct (statistiques ESPN), sans nouvelle chance.
  // =====================================================================================================
  var InPlay = (function () {
    // <inplay-calc> (relu par tests/test_inplay.py, qui compare avec probalis/core/inplay.py)
    var N = 10;
    var IC_UP = svg('<path d="m6 15 6-6 6 6"/>', 12, 3);
    var IC_DOWN = svg('<path d="m6 9 6 6 6-6"/>', 12, 3);
    var IC_OK = svg('<path d="M20 6 9 17l-5-5"/>', 12, 3);
    var IC_KO = svg('<path d="M6 6l12 12M18 6 6 18"/>', 12, 3);
    var pois = function (rate) {
      var out = [];
      var p = Math.exp(-rate);
      var sum = 0;
      for (var k = 0; k <= N; k++) {
        if (k) p = p * rate / k;
        out.push(p);
        sum += p;
      }
      out[N] += Math.max(0, 1 - sum);
      return out;
    };
    var wins = function (key, line, sel, x, y) {
      var d = x - y;
      var t = x + y;
      if (key === '1x2') return sel === '1' ? d > 0 : sel === 'X' ? d === 0 : d < 0;
      if (key === 'dc') return sel === '1X' ? d >= 0 : sel === '12' ? d !== 0 : d <= 0;
      if (key === 'ou') return sel === 'over' ? t > line : t < line;
      if (key === 'btts') return sel === 'yes' ? x > 0 && y > 0 : x === 0 || y === 0;
      if (key === 'tt1') return sel === 'over' ? x > line : x < line;
      if (key === 'tt2') return sel === 'over' ? y > line : y < line;
      return null;
    };
    // Chance que la sélection gagne, sachant le score h-a après `played` minutes et les rouges (côtés 'h' / 'a')
    var chance = function (xg, rho, h, a, played, reds, key, line, sel) {
      var ip = CFG.ip;
      var r = ip.r[Math.max(0, Math.min(90, played))];
      var lr = xg[0] * r;
      var mr = xg[1] * r;
      if (ip.kap) {
        // Les buts déjà marqués renseignent sur le match : un 0-0 à la 60e est souvent un match fermé
        var done = 1 - r;
        if (ip.km === 'team') {
          lr *= (ip.kap + h) / (ip.kap + xg[0] * done);
          mr *= (ip.kap + a) / (ip.kap + xg[1] * done);
        } else {
          var f = (ip.kap + h + a) / (ip.kap + (xg[0] + xg[1]) * done);
          lr *= f;
          mr *= f;
        }
      }
      if (ip.red) {
        reds.forEach(function (sd) {
          if (sd === 'h') { lr *= ip.red[0]; mr *= ip.red[1]; } else if (sd === 'a') { lr *= ip.red[1]; mr *= ip.red[0]; }
        });
      }
      var ph = pois(lr);
      var pa = pois(mr);
      var rr = r > 0 ? rho * r : 0;
      var tot = 0;
      var yes = 0;
      for (var i = 0; i <= N; i++) {
        for (var j = 0; j <= N; j++) {
          var v = ph[i] * pa[j];
          if (rr) {
            if (i === 0 && j === 0) v *= 1 - lr * mr * rr;
            else if (i === 0 && j === 1) v *= 1 + lr * rr;
            else if (i === 1 && j === 0) v *= 1 + mr * rr;
            else if (i === 1 && j === 1) v *= 1 - rr;
          }
          if (v < 0) v = 0;
          tot += v;
          if (wins(key, line, sel, h + i, a + j)) yes += v;
        }
      }
      return tot ? yes / tot : 0;
    };
    // </inplay-calc>
    var minute = function (d) {
      if (d.sn === 'STATUS_HALFTIME') return 45;
      var m = /^(\d+)/.exec(String(d.cl || ''));
      return m ? +m[1] : null;
    };
    // Corners et cartons comptés comme le calcul (football/espn.box) : un rouge sur deuxième jaune vaut 3
    var counts = function (d) {
      var by = {};
      (d.st || []).forEach(function (x) { by[x[0]] = [parseFloat(x[1]), parseFloat(x[2])]; });
      var out = {};
      if (by.wonCorners && !isNaN(by.wonCorners[0] + by.wonCorners[1])) out.co = by.wonCorners[0] + by.wonCorners[1];
      if (by.yellowCards) {
        var sy = (d.ev || []).filter(function (e) { return e.k === 'jr'; }).length;
        var rd = by.redCards || [0, 0];
        var n = by.yellowCards[0] + by.yellowCards[1] + (rd[0] || 0) + (rd[1] || 0) + 2 * sy;
        if (!isNaN(n)) out.ca = n;
      }
      return out;
    };
    var badge = function (res, txt) {
      return '<span class="pk-res ' + res + '">' + (res === 'won' ? IC_OK : IC_KO) + esc(txt) + '</span>';
    };
    var slot = function (el) {
      var x = el.querySelector('.ip');
      if (!x) {
        x = doc.createElement('p');
        x.className = 'ip';
        x.setAttribute('aria-live', 'polite');
        var ans = el.querySelector('.vd-ans');
        if (ans) ans.parentNode.insertBefore(x, ans.nextSibling); else el.appendChild(x);
      }
      return x;
    };
    // « Qui peut gagner ? » : les trois chances (victoire, nul, victoire) recalculées pendant le match, remises à la fin
    var trio = function (scope, xg, rho, st) {
      var pc = $$('.chances .pcts b', scope);
      var bars = $$('.chances .bar3 i', scope);
      var bar = scope.querySelector('.chances .bar3');
      var host = scope.querySelector('.chances .pcts');
      if (pc.length !== 3 || !host) return;
      var note = scope.querySelector('.chances .ip-hero');
      // En vert : la plus grande des trois chances, avant le match comme pendant
      var green = function (k) { [pc.map(function (b) { return b.parentNode; }), bars].forEach(function (l) { l.forEach(function (x, i) { x.classList.toggle('fav', i === k); }); }); };
      if (!host._ip) {
        host._ip = { t: pc.map(function (b) { return b.textContent; }), w: bars.map(function (b) { return b.style.width; }), l: bar && bar.getAttribute('aria-label'),
          f: pc.findIndex(function (b) { return b.parentNode.classList.contains('fav'); }) };
      }
      if (!st) {
        pc.forEach(function (b, i) { b.textContent = host._ip.t[i]; });
        bars.forEach(function (b, i) { b.style.width = host._ip.w[i]; });
        if (bar && host._ip.l) bar.setAttribute('aria-label', host._ip.l);
        green(host._ip.f);
        if (note) note.hidden = true;
        return;
      }
      var ps = ['1', 'X', '2'].map(function (k) { return chance(xg, rho, st.h, st.a, st.played, st.reds, '1x2', null, k); });
      pc.forEach(function (b, i) { b.textContent = pctTxt(ps[i]); });
      green(ps.indexOf(Math.max.apply(null, ps)));
      if (bars.length === 3) bars.forEach(function (b, i) { b.style.width = (ps[i] * 100).toFixed(1) + '%'; });
      if (bar) bar.setAttribute('aria-label', '1 ' + pctTxt(ps[0]) + ', X ' + pctTxt(ps[1]) + ', 2 ' + pctTxt(ps[2]));
      if (!note) {
        note = doc.createElement('p');
        note.className = 'ip-hero';
        host.parentNode.insertBefore(note, host);
      }
      note.hidden = false;
      note.innerHTML = '<i class="ip-dot" aria-hidden="true"></i>' + esc(fmt(T.ip_hero, { m: st.txt }));
    };
    var paint = function (scope, d, l) {
      var wrap = scope.querySelector('.vd-wrap[data-xg]');
      if (!wrap || !CFG.ip || !CFG.ip.r || !l || l.bad || !l.sc) return;
      var xg = wrap.dataset.xg.split(',').map(Number);
      var rho = parseFloat(wrap.dataset.rho) || 0;
      if (xg.length !== 2 || isNaN(xg[0] + xg[1])) return;
      var played = minute(d);
      var ended = l.done && (d.sn === 'STATUS_FULL_TIME' || d.sn === 'STATUS_FINAL');
      var extra = !ended && (l.done || /EXTRA|OVERTIME|SHOOTOUT/.test(d.sn || '') || (played != null && played > 90));
      var et = wrap.querySelector('.ip-et');
      if (extra) {
        // Prolongation : les paris se règlent sur le score à 90 minutes (réglés ensuite par le calcul)
        trio(scope);
        $$('.ip', wrap).forEach(function (x) { x.hidden = true; });
        if (!et) { et = doc.createElement('p'); et.className = 'ip-et'; wrap.appendChild(et); }
        et.textContent = T.ip_et;
        return;
      }
      if (et) et.hidden = true;
      if (!ended && (played == null || !l.live)) return;
      var reds = (d.ev || []).filter(function (e) { return e.k === 'r' || e.k === 'jr'; }).map(function (e) { return e.e; });
      var st = ended ? null : { h: l.sc[0], a: l.sc[1], played: played, reds: reds, txt: l.txt };
      trio(scope, xg, rho, st);
      var cnt = counts(d);
      $$('[data-ip]', wrap).forEach(function (el) {
        var f = el.dataset.ip.split('|');
        var key = f[0];
        var line = f[1] === '' ? null : parseFloat(f[1]);
        var sel = f[2];
        var yes = f[3] === '1';
        var p0 = parseFloat(f[4]);
        var out = slot(el);
        var html = '';
        if (key === 'co' || key === 'ca') {
          var n = cnt[key];
          if (n == null) { out.hidden = true; return; }
          var over = n > line;
          if (ended) html = badge(over === yes ? 'won' : 'lost', over === yes ? T.ip_won : T.ip_lost);
          else if (over) html = badge(yes ? 'won' : 'lost', yes ? T.ip_now_won : T.ip_now_lost);
          else html = '<span class="ip-live"><i class="ip-dot" aria-hidden="true"></i>' + esc(fmt(T['ip_count_' + key], { n: n })) + '</span>';
        } else if (ended) {
          var ok = wins(key, line, sel, l.sc[0], l.sc[1]) === yes;
          html = badge(ok ? 'won' : 'lost', ok ? T.ip_won : T.ip_lost);
        } else {
          var py = chance(xg, rho, l.sc[0], l.sc[1], played, reds, key, line, sel);
          var pa = yes ? py : 1 - py;
          if (pa > 1 - 1e-9) html = badge('won', T.ip_now_won);
          else if (pa < 1e-9) html = badge('lost', T.ip_now_lost);
          else {
            var dir = pa - p0 >= 0.005 ? 'up' : p0 - pa >= 0.005 ? 'down' : '';
            html = '<span class="ip-live' + (dir ? ' ' + dir : '') + '"><i class="ip-dot" aria-hidden="true"></i>' +
              esc(fmt(T.ip_live, { p: pctTxt(pa) })) + (dir ? (dir === 'up' ? IC_UP : IC_DOWN) + '<span class="sr-only">' + esc(T['ip_' + dir]) + '</span>' : '') + '</span>';
          }
        }
        // Le badge posé par le calcul (« Déjà validé » d'après le dernier score connu) laisse la place au direct
        $$('.vd-live', el).forEach(function (x) { x.hidden = true; });
        out.innerHTML = html;
        out.hidden = false;
      });
    };
    return { paint: paint, chance: chance };
  })();

  // =====================================================================================================
  // Match en direct (ESPN, par notre relais /live/ : le téléphone ne parle jamais à ESPN directement).
  // Liste des matchs : minute et score sur les cartes des matchs en cours ou finis depuis peu.
  // Fiche : score et minute en tête, onglet « Match » (temps forts, statistiques, compositions).
  // Mis à jour chaque minute pendant le match, en pause quand l'appli n'est pas à l'écran.
  // Les noms venus d'ESPN ne sont jamais écrits comme du code : textContent seulement.
  // =====================================================================================================
  var Live = (function () {
    var MIN = 60e3;
    var gen = 0;
    var timers = [];
    var resume = null;
    var BAD = { STATUS_POSTPONED: 'lv_postponed', STATUS_CANCELED: 'lv_canceled', STATUS_ABANDONED: 'lv_abandoned',
      STATUS_FORFEIT: 'lv_abandoned', STATUS_SUSPENDED: 'lv_delayed', STATUS_DELAYED: 'lv_delayed' };
    var get = function (path) {
      return fetch('/live/' + path + '.json', { credentials: 'omit' })
        .then(function (r) { return r.ok ? r.json() : (r.status === 404 ? { gone: true } : null); })
        .catch(function () { return null; });
    };
    var ref = function (el) {
      var p = (el.dataset.espn || '').split('/');
      return p.length === 3 ? { slug: p[0], id: p[1], day: p[2] } : null;
    };
    var later = function (g, fn, ms) {
      timers.push(setTimeout(function () {
        if (g !== gen) return;
        if (doc.hidden) { resume = fn; return; }
        fn();
      }, Math.max(1000, ms)));
    };
    var el = function (tag, cls, txt) {
      var e = doc.createElement(tag);
      if (cls) e.className = cls;
      if (txt != null) e.textContent = txt;
      return e;
    };
    // Ce qu'on montre de l'état d'un match : { live, done, txt, long, sc }
    var label = function (e) {
      if (!e || !e.s) return null;
      if (BAD[e.sn]) return { done: e.s !== 'in', bad: true, txt: T[BAD[e.sn]], long: T[BAD[e.sn]] };
      if (e.s === 'pre') return null;
      var sc = e.sc && e.sc[0] != null && e.sc[1] != null ? e.sc : null;
      if (e.s === 'in') {
        var ht = e.sn === 'STATUS_HALFTIME';
        return { live: true, sc: sc, txt: ht ? T.lv_ht : (e.cl || T.lv_live), long: ht ? T.lv_ht_long : (e.cl || T.lv_live) };
      }
      var end = e.sn === 'STATUS_FINAL_AET' ? T.lv_aet : e.sn === 'STATUS_FINAL_PEN' ? T.lv_pen : null;
      return { done: true, sc: sc, txt: end || T.lv_ft, long: end || T.lv_ft_long };
    };

    // ---------- Basket (23/12/2026) : score, quart-temps et chrono (relais /live/bk/) ----------
    // data-bk : « championnat/n°/jour » (basket_site.live_ref). NBA, NCAA : un fichier par jour pour tous les matchs ;
    // EuroLeague, EuroCup : un fichier par match. Dans les deux cas, le match est d.ev[n°].
    var bkRef = function (node) {
      var p = (node.dataset.bk || '').split('/');
      if (p.length !== 3) return null;
      var espn = p[0] === 'nba' || p[0] === 'ncaa';
      return { lg: p[0], id: p[1], path: 'bk/' + p[0] + '/' + (espn ? p[2] : p[1]), reg: p[0] === 'ncaa' ? 2 : 4 };
    };
    // Période : QT1… QT4 (NCAA : MT1, MT2), puis Prol., Prol. 2…
    var perName = function (n, reg) {
      if (!n) return '';
      if (n > reg) return T.bk_ot + (n - reg > 1 ? ' ' + (n - reg) : '');
      return fmt(reg === 2 ? T.bk_h : T.bk_q, { n: n });
    };
    var bkLabel = function (e, reg) {
      if (!e || !e.s) return null;
      if (BAD[e.sn]) return { done: e.s !== 'in', bad: true, txt: T[BAD[e.sn]], long: T[BAD[e.sn]] };
      if (e.s === 'pre') return null;
      var sc = e.sc && e.sc[0] != null && e.sc[1] != null ? e.sc : null;
      if (e.s === 'in') {
        var p = perName(e.per, reg);
        if (e.sn === 'STATUS_HALFTIME') return { live: true, sc: sc, txt: T.lv_ht, long: T.lv_ht_long };
        var txt = e.sn === 'STATUS_END_PERIOD' && p ? fmt(T.bk_end, { p: p }) : p ? p + (e.cl ? ' ' + e.cl : '') : T.lv_live;
        return { live: true, sc: sc, txt: txt, long: txt };
      }
      var ot = e.per > reg;
      return { done: true, sc: sc, txt: ot ? T.lv_aet : T.lv_ft, long: ot ? T.lv_aet : T.lv_ft_long };
    };

    // ---------- Liste des matchs ----------
    var paintCard = function (card, e, reg) {
      var l = reg ? bkLabel(e, reg) : label(e);
      if (!l) return null;
      card.classList.toggle('is-live', !!l.live);
      card.classList.toggle('is-done', !!l.done);
      var host = card.querySelector('.time, .f-when');
      var b = host && host.querySelector('.lvb');
      if (host && !b) { b = el('span', 'lvb'); host.insertBefore(b, host.firstChild); }
      if (b) b.textContent = l.txt;
      var scs = card.querySelectorAll('.team .sc');
      if (scs.length === 2 && l.sc) {
        scs[0].textContent = l.sc[0];
        scs[1].textContent = l.sc[1];
        scs[0].hidden = scs[1].hidden = false;
      }
      var fs = card.querySelector('.f-sc');
      if (fs && l.sc) { fs.textContent = l.sc[0] + ' – ' + l.sc[1]; fs.hidden = false; }
      return l;
    };
    var cards = function (list, g) {
      var now = Date.now();
      var groups = {};
      var next = Infinity;
      list.forEach(function (c) {
        var r = ref(c);
        var ko = new Date(c.dataset.ko).getTime();
        if (c._lvEnd || !r || isNaN(ko) || !c.isConnected) return;
        if (now < ko - 2 * MIN) { next = Math.min(next, ko - 2 * MIN); return; }
        var k = r.slug === 'ts' || r.slug === 'bs' ? r.slug + '/' + r.id : r.slug + '/' + r.day;   // TheSportsDB, BSD : un fichier par match
        (groups[k] = groups[k] || []).push([c, r]);
      });
      var keys = Object.keys(groups);
      if (!keys.length) {
        if (next < Infinity) later(g, function () { cards(list, g); }, Math.min(next - now, 30 * MIN));
        return;
      }
      Promise.all(keys.map(function (k) {
        return get('sb/' + k).then(function (d) {
          if (g !== gen || !d || !d.ev) return;
          groups[k].forEach(function (cr) {
            var l = paintCard(cr[0], d.ev[cr[1].id]);
            if (l && l.done) cr[0]._lvEnd = true;  // fini : plus la peine de redemander
          });
        });
      })).then(function () {
        if (g === gen) later(g, function () { cards(list, g); }, MIN);
      });
    };

    var bkCards = function (list, g) {
      var now = Date.now();
      var groups = {};
      var next = Infinity;
      list.forEach(function (c) {
        var r = bkRef(c);
        var ko = new Date(c.dataset.ko).getTime();
        if (c._lvEnd || !r || isNaN(ko) || !c.isConnected) return;
        if (now < ko - 2 * MIN) { next = Math.min(next, ko - 2 * MIN); return; }
        (groups[r.path] = groups[r.path] || []).push([c, r]);
      });
      var keys = Object.keys(groups);
      if (!keys.length) {
        if (next < Infinity) later(g, function () { bkCards(list, g); }, Math.min(next - now, 30 * MIN));
        return;
      }
      Promise.all(keys.map(function (k) {
        return get(k).then(function (d) {
          if (g !== gen || !d || !d.ev) return;
          groups[k].forEach(function (cr) {
            var l = paintCard(cr[0], d.ev[cr[1].id], cr[1].reg);
            if (l && l.done) cr[0]._lvEnd = true;
          });
        });
      })).then(function () {
        if (g === gen) later(g, function () { bkCards(list, g); }, MIN);
      });
    };
    // Fiche du basket : carte « Le match » (points de chaque quart-temps) et score à la place de l'heure, en tête
    var bkRender = function (box, scope, e, l, reg) {
      box.hidden = false;
      var state = box.querySelector('.lv-state');
      state.className = 'lv-state' + (l.live ? ' live' : '');
      state.textContent = l.long;
      var body = box.querySelector('.bklv-body');
      body.textContent = '';
      var names = $$('.hero-teams .nm', scope).map(function (x) { return x.textContent; });
      var q = e.q || [[], []];
      var n = Math.max(q[0].length, q[1].length, reg);
      var tbl = el('table', 'bkq');
      var head = el('tr');
      head.appendChild(el('th', 'nm', ''));
      for (var i = 1; i <= n; i++) head.appendChild(el('th', null, perName(i, reg)));
      head.appendChild(el('th', 'tot', T.bk_total));
      tbl.appendChild(el('thead')).appendChild(head);
      var tb = tbl.appendChild(el('tbody'));
      [0, 1].forEach(function (s) {
        var tr = el('tr');
        var th = el('th', 'nm', names[s] || '');
        th.scope = 'row';
        tr.appendChild(th);
        for (var j = 0; j < n; j++) tr.appendChild(el('td', null, q[s] && q[s][j] != null ? q[s][j] : '–'));
        var lead = l.sc && l.sc[s] > l.sc[1 - s];
        tr.appendChild(el('td', 'tot' + (lead ? ' lv-lead' : ''), l.sc ? l.sc[s] : '–'));
        tb.appendChild(tr);
      });
      body.appendChild(tbl);
      var src = box.querySelector('.lv-src');
      var upd = src.querySelector('.lv-upd') || src.appendChild(el('span', 'lv-upd'));
      upd.textContent = ' ' + fmt(T.lv_updated, { t: F.time.format(new Date()) });
      var hw = scope.querySelector('.hero-when');
      var hs = hw && hw.querySelector('.lv-sc');
      if (hs && (l.sc || l.bad)) {
        var hc = hw.querySelector('.lv-cl');
        hs.textContent = l.sc ? l.sc[0] + ' – ' + l.sc[1] : '–';
        hc.textContent = l.txt;
        hc.className = 'lv-cl' + (l.live ? ' live' : '');
        hs.hidden = hc.hidden = false;
        hw.classList.add('lv-on');
      }
    };
    var bkMatch = function (box, scope, g) {
      var r = bkRef(box);
      var ko = new Date(box.dataset.ko).getTime();
      var now = Date.now();
      if (!r || isNaN(ko)) return;
      // Avant le match : rien à demander (la carte reste cachée)
      if (now < ko - 5 * MIN) {
        later(g, function () { bkMatch(box, scope, g); }, Math.min(ko - 5 * MIN - now, 30 * MIN));
        return;
      }
      get(r.path).then(function (d) {
        if (g !== gen || !box.isConnected) return;
        var e = d && d.ev ? d.ev[r.id] : null;
        var l = bkLabel(e, r.reg);
        if (l) bkRender(box, scope, e, l, r.reg);
        if ((l && l.done) || (d && d.gone)) return;  // fini : plus de mise à jour
        later(g, function () { bkMatch(box, scope, g); }, MIN);
      });
    };

    // ---------- Fiche : onglet « Match » ----------
    var POS = function (p) {
      p = String(p || '').toUpperCase();
      if (p === 'G' || p.indexOf('GK') === 0) return 'g';
      if (/^(DM|CM|AM|LM|RM|M)/.test(p)) return 'm';
      if (/^(CD|CB|LB|RB|LWB|RWB|WB|SW|D)/.test(p)) return 'd';
      return p ? 'a' : '';
    };
    var pct = function (v) { var n = parseFloat(v); return isNaN(n) ? v : Math.round(n) + ' %'; };
    var statRows = function (st) {
      var by = {};
      st.forEach(function (s) { by[s[0]] = s; });
      return st.filter(function (s) { return s[0] !== 'accuratePasses'; }).map(function (s) {
        var h = s[1];
        var a = s[2];
        var nh = parseFloat(h);
        var na = parseFloat(a);
        if (s[0] === 'possessionPct') { h = pct(h); a = pct(a); }
        if (s[0] === 'passPct') {
          var acc = by.accuratePasses;
          var tot = by.totalPasses;
          if (acc && tot && +tot[1] && +tot[2]) { nh = 100 * acc[1] / tot[1]; na = 100 * acc[2] / tot[2]; } else { nh *= 100; na *= 100; }
          h = Math.round(nh) + ' %';
          a = Math.round(na) + ' %';
        }
        return { k: s[0], h: h, a: a, nh: isNaN(nh) ? 0 : nh, na: isNaN(na) ? 0 : na };
      });
    };
    var paneEvents = function (d) {
      var box = el('div', 'lv-pane');
      box.dataset.pane = 'ev';
      if (!d.ev || !d.ev.length) { box.appendChild(el('p', 'lv-msg', d.s === 'pre' ? T.lv_pre : T.lv_no_ev)); return box; }
      var ol = el('ol', 'lv-evs');
      var period = 1;
      d.ev.forEach(function (e) {
        if (e.k === 'pw' || e.k === 'px') return;  // penalty accordé ou annulé : pour les alertes seulement
        if (e.p && e.p > period) {
          ol.appendChild(el('li', 'lv-sep', e.p === 2 ? T.lv_ht_long : T.lv_et));
          period = e.p;
        }
        var li = el('li', 'lv-ev ' + (e.e === 'a' ? 'a' : 'h') + ' k-' + e.k);
        li.appendChild(el('span', 'm', e.m));
        var ic = el('span', 'ic');
        ic.setAttribute('aria-hidden', 'true');
        li.appendChild(ic);
        var tx = el('span', 'tx');
        var n = e.n || [];
        if (e.k === 'c') {
          tx.appendChild(el('b', 'in', '↑ ' + (n[0] || '')));
          if (n[1]) tx.appendChild(el('small', 'out', '↓ ' + n[1]));
        } else {
          tx.appendChild(el('b', null, n[0] || ''));
          var sub = e.k === 'b' ? (e.x === 'csc' ? T.lv_og : e.x === 'pen' ? T.lv_pen_goal : (n[1] ? fmt(T.lv_assist, { n: n[1] }) : ''))
            : e.k === 'jr' ? T.lv_2y : e.k === 'pm' ? (e.x === 'arr' ? T.lv_pen_saved : T.lv_pen_miss) : e.k === 'x' ? T.lv_nogoal : e.k === 'rx' ? T.lv_nored : '';
          if (sub) tx.appendChild(el('small', null, sub));
        }
        li.appendChild(tx);
        ol.appendChild(li);
      });
      box.appendChild(ol);
      return box;
    };
    var paneStats = function (d) {
      var box = el('div', 'lv-pane');
      box.dataset.pane = 'st';
      var rows = statRows(d.st || []);
      if (!rows.length) { box.appendChild(el('p', 'lv-msg', d.s === 'pre' ? T.lv_pre : T.lv_no_st)); return box; }
      rows.forEach(function (r) {
        var row = el('div', 'lv-st');
        var top = el('div', 'lv-st-top');
        var tot = r.nh + r.na;
        var sh = tot > 0 ? r.nh / tot : 0.5;
        top.appendChild(el('b', sh > 0.5 ? 'lv-lead' : null, r.h));
        top.appendChild(el('span', null, T['st_' + r.k] || r.k));
        top.appendChild(el('b', sh < 0.5 ? 'lv-lead' : null, r.a));
        row.appendChild(top);
        var bar = el('div', 'lv-bar');
        var bh = el('i', sh > 0.5 ? 'lv-lead' : null);
        var ba = el('i', sh < 0.5 ? 'lv-lead' : null);
        bh.style.width = (100 * sh).toFixed(1) + '%';
        ba.style.width = (100 * (1 - sh)).toFixed(1) + '%';
        bar.appendChild(bh);
        bar.appendChild(ba);
        row.appendChild(bar);
        box.appendChild(row);
      });
      return box;
    };
    var paneLineups = function (d, names) {
      var box = el('div', 'lv-pane');
      box.dataset.pane = 'lu';
      if (!d.lu) { box.appendChild(el('p', 'lv-msg', d.s === 'pre' ? T.lv_pre_lu : T.lv_no_lu)); return box; }
      var sw = el('div', 'seg lv-teams');
      var lists = [];
      ['h', 'a'].forEach(function (side, i) {
        var t = d.lu[side];
        var b = el('button', i ? null : 'on', names[i] || (i ? '2' : '1'));
        b.type = 'button';
        b.setAttribute('aria-pressed', i ? 'false' : 'true');
        sw.appendChild(b);
        var wrap = el('div', 'lv-lu');
        wrap.hidden = !!i;
        if (t.f) wrap.appendChild(el('p', 'lv-f', fmt(T.lv_coach_formation, { f: t.f })));
        var add = function (players, subs) {
          var ul = el('ul', 'lv-pl' + (subs ? ' subs' : ''));
          players.forEach(function (p) {
            var li = el('li', p[3] === 1 ? 'out' : p[3] === 2 ? 'in' : null);
            li.appendChild(el('span', 'no', p[0]));
            li.appendChild(el('span', 'nm', p[1]));
            var g = POS(p[2]);
            if (g && !subs) li.appendChild(el('span', 'po', T['pos_' + g] || ''));
            if (p[3] === 1) li.appendChild(el('span', 'mk', '↓')).setAttribute('aria-label', T.lv_out);
            if (p[3] === 2) li.appendChild(el('span', 'mk', '↑')).setAttribute('aria-label', T.lv_in);
            ul.appendChild(li);
          });
          wrap.appendChild(ul);
        };
        add(t.xi || [], false);
        if (t.sub && t.sub.length) {
          wrap.appendChild(el('h3', null, T.lv_subs));
          add(t.sub, true);
        }
        lists.push(wrap);
      });
      sw.addEventListener('click', function (e) {
        var b = e.target.closest('button');
        if (!b) return;
        $$('button', sw).forEach(function (x, i) {
          var on = x === b;
          x.classList.toggle('on', on);
          x.setAttribute('aria-pressed', on);
          lists[i].hidden = !on;
        });
      });
      box.appendChild(sw);
      lists.forEach(function (w) { box.appendChild(w); });
      return box;
    };
    var render = function (box, d, scope) {
      var l = label(d);
      var state = box.querySelector('.lv-state');
      state.hidden = !l;
      if (l) {
        state.className = 'lv-state' + (l.live ? ' live' : '');
        state.textContent = l.long + (l.sc && !l.live ? ' · ' + l.sc[0] + '-' + l.sc[1] : '');
      }
      var names = $$('.hero-teams .nm', scope).map(function (n) { return n.textContent; });
      var panes = [paneEvents(d), paneStats(d), paneLineups(d, names)];
      var seg = box.querySelector('.lv-seg');
      var cur = seg.querySelector('button.on');
      var want = box._lvPane || (d.s === 'pre' && d.lu ? 'lu' : 'ev');
      var body = box.querySelector('.lv-body');
      body.textContent = '';
      panes.forEach(function (p) { p.hidden = p.dataset.pane !== want; body.appendChild(p); });
      $$('button', seg).forEach(function (b) {
        var on = b.dataset.lv === want;
        b.classList.toggle('on', on);
        b.setAttribute('aria-selected', on);
      });
      seg.hidden = false;
      if (!seg._lv) {
        seg._lv = true;
        seg.addEventListener('click', function (e) {
          var b = e.target.closest('button[data-lv]');
          if (!b) return;
          box._lvPane = b.dataset.lv;
          $$('button', seg).forEach(function (x) { var on = x === b; x.classList.toggle('on', on); x.setAttribute('aria-selected', on); });
          $$('.lv-pane', body).forEach(function (p) { p.hidden = p.dataset.pane !== b.dataset.lv; });
        });
      }
      box.removeAttribute('aria-busy');
      var src = box.querySelector('.lv-src');
      var upd = src.querySelector('.lv-upd') || src.appendChild(el('span', 'lv-upd'));
      upd.textContent = ' ' + fmt(T.lv_updated, { t: F.time.format(new Date()) });
      // En-tête de la fiche : score et minute à la place de l'heure du coup d'envoi
      var hw = scope.querySelector('.hero-when');
      var hs = hw && hw.querySelector('.lv-sc');
      if (hs && l && (l.sc || l.bad)) {
        var hc = hw.querySelector('.lv-cl');
        hs.textContent = l.sc ? l.sc[0] + ' – ' + l.sc[1] : '–';
        hc.textContent = l.txt;
        hc.className = 'lv-cl' + (l.live ? ' live' : '');
        hs.hidden = hc.hidden = false;
        hw.classList.add('lv-on');
      }
      var dot = scope.querySelector('#tab-match .tab-live');
      if (dot) dot.hidden = !(l && l.live);
      InPlay.paint(scope, d, l);
    };
    var match = function (box, scope, g) {
      var r = ref(box);
      var ko = new Date(box.dataset.ko).getTime();
      var now = Date.now();
      if (!r) return;
      // Plus de 2 h avant le coup d'envoi : rien à demander (les compositions arrivent environ 1 h avant)
      if (!box.dataset.past && now < ko - 2 * 3600e3) {
        render(box, { s: 'pre' }, scope);
        later(g, function () { match(box, scope, g); }, Math.min(ko - 2 * 3600e3 - now, 30 * MIN));
        return;
      }
      get('ev/' + r.slug + '/' + r.id).then(function (d) {
        if (g !== gen || !box.isConnected) return;
        if (!d) {
          if (!box._lvOk) {
            var body = box.querySelector('.lv-body');
            body.textContent = '';
            body.appendChild(el('p', 'lv-msg', T.lv_err));
          }
          later(g, function () { match(box, scope, g); }, MIN);
          return;
        }
        if (d.gone) {
          var b2 = box.querySelector('.lv-body');
          b2.textContent = '';
          b2.appendChild(el('p', 'lv-msg', T.lv_gone));
          box.removeAttribute('aria-busy');
          return;
        }
        box._lvOk = true;
        render(box, d, scope);
        var l = label(d);
        if (l && l.done) return;  // fini : plus de mise à jour
        later(g, function () { match(box, scope, g); }, d.s === 'in' ? MIN : 5 * MIN);
      });
    };

    doc.addEventListener('visibilitychange', function () {
      if (!doc.hidden && resume) {
        var f = resume;
        resume = null;
        f();
      }
    });
    return {
      start: function (scope) {
        gen++;
        timers.forEach(clearTimeout);
        timers = [];
        resume = null;
        if (!win.fetch) return;
        var g = gen;
        var list = $$('.mcard[data-espn], .featured[data-espn]', scope);
        if (list.length) cards(list, g);
        $$('.lv[data-espn]', scope).forEach(function (box) { match(box, scope, g); });
        var bl = $$('.mcard[data-bk]', scope);
        if (bl.length) bkCards(bl, g);
        $$('.bklv[data-bk]', scope).forEach(function (box) { bkMatch(box, scope, g); });
      }
    };
  })();

  // Colonne de droite de la page Matchs (ordinateur) : résumé du ticket en cours
  var initTkMini = function (scope) {
    var box = scope.querySelector('#tk-mini');
    if (!box) return;
    var body = box.querySelector('.tkm-body');
    var draw = function () {
      var legs = Coupon.get();
      if (!legs.length) { body.innerHTML = '<p class="sb-empty">' + esc(T.side_tk_empty) + '</p>'; return; }
      var st = Coupon.stats(legs);
      body.innerHTML = '<ul class="tkm-legs">' + legs.slice(0, 5).map(function (l) {
        return '<li><span><b>' + esc(l.l) + '</b><small>' + esc(l.h + ' – ' + l.a) + '</small></span><span class="tkm-p">' + pctTxt(l.p) + '</span></li>';
      }).join('') + '</ul>' + (legs.length > 5 ? '<p class="tkm-more">+ ' + (legs.length - 5) + '</p>' : '') +
        '<div class="tkm-sum"><span><small>' + esc(T.side_tk_chance) + '</small><b>' + pctTxt(st.p) + '</b></span>' +
        '<span><small>' + esc(T.side_tk_odds) + '</small><b>≈ ' + oddsTxt(st.book) + '</b></span></div>';
    };
    draw();
    Coupon.on(draw, function () { return doc.body.contains(box); });
  };

  // Sport choisi (23/12/2026) : les onglets Matchs, Paris et Historique ouvrent la page du dernier sport vu
  // (attributs data-basket de la barre d'onglets, écrits depuis build.SPORTS). Les autres pages gardent ce choix.
  var initSport = function () {
    var m = /\bsport-([a-z]+)/.exec(doc.body.className);
    var cur = m ? m[1] : null;
    try {
      if (cur) localStorage.setItem('pb-sport', cur);
      else cur = localStorage.getItem('pb-sport');
    } catch (e) {}
    doc.querySelectorAll('.tabbar a[data-tab]').forEach(function (a) {
      if (!a.dataset.foot) a.dataset.foot = a.getAttribute('href');
      var alt = cur && cur !== 'foot' ? a.getAttribute('data-' + cur) : null;
      a.setAttribute('href', alt ? a.dataset.foot.replace(/[^\/]*$/, alt) : a.dataset.foot);
    });
  };

  // ---------- Accueil guidé et entrée dans l'appli (27/12/2026, refait le 28/12/2026) ----------
  // L'appli est réservée aux membres : sans connexion, l'accueil couvre toute la page (rien de l'appli n'est visible)
  // et demande de créer un compte ou de se connecter (Google, ou e-mail + mot de passe). Ensuite : pseudo et
  // avatar, puis sports, compétitions, équipes, façon de jouer, budget et alertes.
  // Avatars illustrés (Notionists et Lorelei, de DiceBear, domaine public CC0) : /assets/avatars/a1.svg … a24.svg
  var AV_KEYS = []; for (var _a = 1; _a <= 24; _a++) AV_KEYS.push('a' + _a);
  var avSrc = function (k) { return AV_KEYS.indexOf(k) >= 0 ? '/assets/avatars/' + k + '.svg' : null; };
  // L'avatar du membre remplace l'icône « personne » de l'onglet Compte et du bouton du haut
  var paintMe = function () {
    var s = Acct.get(), p = s && s.user && s.profile;
    var src = p && (avSrc(p.avatar) || (s.user.avatar || null));
    $$('.tabbar [data-tab="compte"], .acct-chip').forEach(function (a) {
      var old = a.querySelector('.me-av');
      if (!src) { if (old) old.remove(); a.classList.remove('has-av'); return; }
      if (!old) { old = doc.createElement('img'); old.className = 'me-av'; old.alt = ''; old.referrerPolicy = 'no-referrer'; a.insertBefore(old, a.firstChild); }
      if (old.getAttribute('src') !== src) old.src = src;
      a.classList.add('has-av');
    });
  };
  var G_ICON = '<svg viewBox="0 0 48 48" width="20" height="20" aria-hidden="true"><path fill="#FFC107" d="M43.6 20.5H42V20H24v8h11.3C33.7 32.7 29.2 36 24 36c-6.6 0-12-5.4-12-12s5.4-12 12-12c3.1 0 5.8 1.2 7.9 3.1l5.7-5.7C34 6.1 29.3 4 24 4 12.9 4 4 12.9 4 24s8.9 20 20 20 20-8.9 20-20c0-1.3-.1-2.4-.4-3.5z"/><path fill="#FF3D00" d="m6.3 14.7 6.6 4.8C14.7 15.1 19 12 24 12c3.1 0 5.8 1.2 7.9 3.1l5.7-5.7C34 6.1 29.3 4 24 4 16.3 4 9.7 8.3 6.3 14.7z"/><path fill="#4CAF50" d="M24 44c5.2 0 9.9-2 13.4-5.2l-6.2-5.2C29.2 35.1 26.7 36 24 36c-5.2 0-9.6-3.3-11.3-8l-6.5 5C9.5 39.6 16.2 44 24 44z"/><path fill="#1976D2" d="M43.6 20.5H42V20H24v8h11.3c-.8 2.2-2.2 4.2-4.1 5.6l6.2 5.2C37 39.2 44 34 44 24c0-1.3-.1-2.4-.4-3.5z"/></svg>';

  var Onb = (function () {
    var KEY = 'pb-onb', V = 2;
    var get = function () { try { return JSON.parse(local.get(KEY) || 'null'); } catch (e) { return null; } };
    var put = function (o) { local.set(KEY, JSON.stringify(o)); };
    var homeOf = function (sports) {
      return '/' + lang + '/' + (sports && sports.length === 1 && sports[0] === 'basket' ? 'basket.html' : '');
    };
    var signed = function () { var s = Acct.get(); return !!(s && s.user && s.profile); };
    var uniq = function (a) { return a.filter(function (x, i) { return x && a.indexOf(x) === i; }); };
    var fold = function (s) { return String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(); };
    var data = null;
    var load = function () {
      if (data) return Promise.resolve(data);
      return fetch('/data/onb-' + lang + '.json', { cache: 'no-cache' }).then(function (r) {
        if (!r.ok) throw new Error('onb'); return r.json();
      }).then(function (d) { data = d; return d; });
    };
    var unlock = function () { root.classList.remove('gate'); };

    // Ce qui suit la connexion (comme sur la page Mon compte) : majorité, fuseau, pays, e-mail de bienvenue
    var welcomeIn = function (s) {
      var patch = { is_adult: true };
      var tz = ''; try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch (e) {}
      if (tz && s.profile.tz !== tz) patch.tz = tz;
      if (!s.profile.country) patch.country = guessCountry();
      var p = Acct.api.update(patch).catch(noop);
      if (!s.profile.welcome_sent_at) Acct.api.welcome().catch(noop);
      return p.then(function () { return Member.start(true); }).catch(noop);
    };

    var open = function (mode) {
      if (doc.querySelector('.onb')) return;
      load().then(function (D) { build(D, mode); }, function () {
        // Données de l'accueil introuvables (pas de réseau) : petit écran pour réessayer
        if (!root.classList.contains('gate') || doc.querySelector('.onb')) return;
        var box = doc.createElement('div');
        box.className = 'onb onb-fail';
        box.innerHTML = '<div class="onb-body"><div class="onb-hero"><h2>Probalis</h2><p>' + esc(T.error || '') +
          '</p><button type="button" class="onb-big">↻</button></div></div>';
        box.querySelector('button').addEventListener('click', function () { location.reload(); });
        doc.body.appendChild(box);
      });
    };

    var build = function (D, mode) {
      var t = D.t;
      var prev = get() || {};
      var st = {
        sports: prev.sports || (local.get('pb-sport') === 'basket' ? ['basket'] : ['foot', 'basket']),
        leagues: [], teams: [],
        style: local.get('pb-style') || 'safe',
        budget: null,
        tab: 'new', forgot: false, adult: false,
        uname: '', avatar: AV_KEYS[Math.floor(Math.random() * AV_KEYS.length)], unameOk: false
      };
      var fromProfile = function () {
        var p = signed() ? Acct.get().profile : {};
        st.leagues = uniq((p.favorite_leagues || []).concat(prev.leagues || []));
        st.teams = uniq((p.favorite_teams || []).concat(prev.teams || []));
        st.uname = p.username || st.uname;
        st.avatar = avSrc(p.avatar) ? p.avatar : st.avatar;
      };
      fromProfile();
      var cur = curOf();
      try { var b = JSON.parse(local.get('pb-budget') || 'null'); if (b && b.cur === cur) st.budget = b.v; } catch (e) {}
      var STEPS = ['intro', 'auth', 'pseudo', 'sport', 'lg', 'tm', 'style', 'bud', 'push', 'end'];
      var needName = function () { return signed() && !Acct.get().profile.username; };
      var first = function () { return !signed() ? 0 : STEPS.indexOf(needName() ? 'pseudo' : 'sport'); };
      var i = first(), slide = 0;

      var box = doc.createElement('div');
      box.className = 'onb';
      box.setAttribute('role', 'dialog');
      box.setAttribute('aria-modal', 'true');
      box.innerHTML = '<div class="onb-top"><div class="onb-dots"></div><button type="button" class="onb-skip"></button></div>' +
        '<div class="onb-body" tabindex="-1"></div>' +
        '<div class="onb-foot"><button type="button" class="onb-back btn-ghost"></button><button type="button" class="onb-next"></button></div>';
      doc.body.appendChild(box);
      root.classList.add('onb-open');
      var body = box.querySelector('.onb-body'), dots = box.querySelector('.onb-dots');
      var back = box.querySelector('.onb-back'), next = box.querySelector('.onb-next'), skip = box.querySelector('.onb-skip');
      skip.textContent = t.skip;
      back.textContent = t.back;

      var badge = function (img, ini, color, dark) {
        if (img) return '<span class="onb-logo' + (dark ? ' dk' : '') + '"><img src="' + esc(img) + '" alt="" loading="lazy" width="24" height="24"></span>';
        if (ini) return '<span class="onb-ini"' + (color ? ' style="background:' + esc(color) + ';color:#fff"' : '') + '>' + esc(ini) + '</span>';
        return '';
      };
      var chip = function (on, label, sub, pic, attr) {
        return '<button type="button" class="onb-chip' + (on ? ' on' : '') + '" aria-pressed="' + on + '" ' + attr + '>' + pic +
          '<span><b>' + esc(label) + '</b>' + (sub ? '<small>' + esc(sub) + '</small>' : '') + '</span></button>';
      };
      var teamChip = function (o, on) {
        return chip(on, o.n, '', badge(o.i, o.c, o.k, o.d), 'data-tm="' + esc(o.n) + '" data-s="' + esc(fold(o.n)) + '"');
      };
      var allLeagues = function () {
        var out = [];
        if (st.sports.indexOf('foot') >= 0) D.foot.forEach(function (s) { s.leagues.forEach(function (l) { out.push(l); }); });
        if (st.sports.indexOf('basket') >= 0) D.basket.forEach(function (l) { out.push(l); });
        return out;
      };
      var field = function (type, cls, ph, auto, val) {
        return '<input type="' + type + '" class="onb-in ' + cls + '" placeholder="' + esc(ph) + '" autocomplete="' + auto + '"' +
          (val ? ' value="' + esc(val) + '"' : '') + (type === 'email' ? ' inputmode="email" autocapitalize="off" spellcheck="false"' : '') + '>';
      };
      var suggest = function () {
        var s = Acct.get(), u = (s && s.user) || {};
        var base = fold((u.name || '').split(' ')[0] || (u.email || '').split('@')[0]).replace(/[^a-z0-9]/g, '').slice(0, 12);
        if (base.length < 3) base = 'joueur';
        return base.charAt(0).toUpperCase() + base.slice(1) + (10 + Math.floor(Math.random() * 990));
      };

      var views = {
        intro: function () {
          var s = t.intro[slide];
          return '<div class="onb-hero"><div class="onb-mark">' + (doc.querySelector('.brand svg') ? doc.querySelector('.brand svg').outerHTML : '') +
            '</div><div class="onb-slides">' + t.intro.map(function (_, k) { return '<i class="' + (k === slide ? 'on' : '') + '"></i>'; }).join('') +
            '</div><h2>' + esc(s.h) + '</h2><p>' + esc(s.p) + '</p></div>';
        },
        auth: function () {
          var adm = local.get('pb-adm') === '1';
          local.del('pb-adm');
          var isNew = st.tab === 'new';
          var h = '<div class="onb-auth"><h2>' + esc(t.au_h) + '</h2><p>' + esc(t.au_p) + '</p>' +
            '<div class="onb-tabs" role="tablist">' +
            '<button type="button" role="tab" data-tab="new" aria-selected="' + isNew + '">' + esc(t.au_new) + '</button>' +
            '<button type="button" role="tab" data-tab="old" aria-selected="' + !isNew + '">' + esc(t.au_old) + '</button></div>';
          if (st.forgot) {
            return h + '<form class="onb-form" data-form="forgot" novalidate>' + field('email', 'onb-em', t.au_email, 'email', st.email) +
              '<button type="submit" class="onb-big">' + esc(t.au_send) + '</button>' +
              '<button type="button" class="onb-link" data-act="unforgot">' + esc(t.back) + '</button>' +
              '<p class="onb-err" role="alert"></p></form></div>';
          }
          h += '<label class="onb-adult"><input type="checkbox" class="onb-ad"' + (st.adult ? ' checked' : '') + '><span>' + esc(t.au_adult) + '</span></label>' +
            '<button type="button" class="onb-google" data-act="google">' + G_ICON + '<span>' + esc(t.au_google) + '</span></button>' +
            '<div class="onb-or"><span>' + esc(t.au_or) + '</span></div>' +
            '<form class="onb-form" data-form="' + st.tab + '" novalidate>' + field('email', 'onb-em', t.au_email, 'email', st.email) +
            '<div class="onb-pw">' + field('password', 'onb-pwd', isNew ? t.au_pw : t.au_pw_old, isNew ? 'new-password' : 'current-password') +
            '<button type="button" class="onb-eye" data-act="eye">' + esc(t.au_show) + '</button></div>' +
            '<button type="submit" class="onb-big">' + esc(isNew ? t.au_create : t.au_login) + '</button>' +
            (isNew ? '' : '<button type="button" class="onb-link" data-act="forgot">' + esc(t.au_forgot) + '</button>') +
            '<p class="onb-err" role="alert">' + (adm ? esc(t.au_admin) : '') + '</p></form></div>';
          return h;
        },
        pseudo: function () {
          return '<div class="onb-ps"><div class="onb-avbig"><img src="' + avSrc(st.avatar) + '" alt=""></div>' +
            '<h2>' + esc(t.ps_h) + '</h2><p>' + esc(t.ps_p) + '</p>' +
            '<div class="onb-uname"><span>@</span>' + field('text', 'onb-un', t.ps_ph, 'username', st.uname) + '</div>' +
            '<p class="onb-ust" role="status">' + esc(t.ps_rule) + '</p>' +
            '<h3>' + esc(t.ps_av) + '</h3><div class="onb-avs">' + AV_KEYS.map(function (k) {
              return '<button type="button" class="onb-av' + (k === st.avatar ? ' on' : '') + '" data-av="' + k + '" aria-pressed="' + (k === st.avatar) +
                '"><img src="' + avSrc(k) + '" alt="" loading="lazy" width="56" height="56"></button>';
            }).join('') + '</div></div>';
        },
        sport: function () {
          return '<h2>' + esc(t.sport_h) + '</h2><p>' + esc(t.sport_p) + '</p><div class="onb-grid onb-two">' +
            ['foot', 'basket'].map(function (k) {
              return chip(st.sports.indexOf(k) >= 0, t[k], '', badge('', k === 'foot' ? '⚽' : '🏀'), 'data-sport="' + k + '"');
            }).join('') + '</div>';
        },
        lg: function () {
          var h = '<h2>' + esc(t.lg_h) + '</h2><p>' + esc(t.lg_p) + ' <b class="onb-n">' + esc(fmt(t.lg_n, { n: st.leagues.length })) + '</b></p>' +
            '<input type="search" class="onb-q" placeholder="' + esc(t.lg_search) + '" autocomplete="off">';
          var sec = function (title, lgs) {
            return '<h3>' + esc(title) + '</h3><div class="onb-grid">' + lgs.map(function (l) {
              return chip(st.leagues.indexOf(l.code) >= 0, l.name, l.country, badge(l.logo, l.ini, '', l.dark),
                'data-lg="' + esc(l.code) + '" data-s="' + esc(fold(l.name + ' ' + l.country)) + '"');
            }).join('') + '</div>';
          };
          if (st.sports.indexOf('foot') >= 0) D.foot.forEach(function (s) { h += sec(s.title, s.leagues); });
          if (st.sports.indexOf('basket') >= 0) h += sec(t.basket, D.basket);
          return h;
        },
        tm: function () {
          var lgs = allLeagues();
          var byName = {};
          lgs.forEach(function (l) { l.teams.forEach(function (o) { if (!byName[o.n] || (!byName[o.n].i && o.i)) byName[o.n] = o; }); });
          var inLg = function (l, n) { return l.teams.some(function (o) { return o.n === n; }); };
          var chosen = lgs.filter(function (l) { return st.leagues.indexOf(l.code) >= 0 && l.teams.length; });
          var h = '<h2>' + esc(t.tm_h) + '</h2><p>' + esc(t.tm_p) + ' <b class="onb-n">' + esc(fmt(t.tm_n, { n: st.teams.length })) + '</b></p>' +
            '<input type="search" class="onb-q" placeholder="' + esc(t.tm_search) + '" autocomplete="off">';
          var mine = st.teams.filter(function (n) { return !chosen.some(function (l) { return inLg(l, n); }); });
          if (mine.length) h += '<div class="onb-grid">' + mine.map(function (n) { return teamChip(byName[n] || { n: n, c: n.slice(0, 2).toUpperCase() }, true); }).join('') + '</div>';
          if (!chosen.length && !mine.length) h += '<p class="onb-none">' + esc(t.tm_none) + '</p>';
          chosen.forEach(function (l) {
            h += '<h3>' + esc(l.name) + '</h3><div class="onb-grid">' + l.teams.map(function (o) { return teamChip(o, st.teams.indexOf(o.n) >= 0); }).join('') + '</div>';
          });
          // Recherche dans toutes les équipes des sports choisis
          var seen = {};
          chosen.forEach(function (l) { l.teams.forEach(function (o) { seen[o.n] = 1; }); });
          mine.forEach(function (n) { seen[n] = 1; });
          var rest = [];
          Object.keys(byName).sort().forEach(function (n) { if (!seen[n]) rest.push(byName[n]); });
          h += '<div class="onb-grid onb-rest" hidden>' + rest.map(function (o) { return teamChip(o, false); }).join('') + '</div>';
          return h;
        },
        style: function () {
          return '<h2>' + esc(t.style_h) + '</h2><p>' + esc(t.style_p) + '</p><div class="onb-list">' +
            ['safe', 'balanced', 'bold'].map(function (k) { return chip(st.style === k, t.styles[k][0], t.styles[k][1], '', 'data-style="' + k + '"'); }).join('') + '</div>';
        },
        bud: function () {
          return '<h2>' + esc(t.bud_h) + '</h2><p>' + esc(t.bud_p) + '</p><label class="onb-bud"><input type="number" inputmode="numeric" min="0" step="1" class="onb-amt" placeholder="' +
            esc(t.bud_ph) + '" value="' + (st.budget || '') + '"><span>' + esc(curSym(cur)) + '</span></label>' +
            '<button type="button" class="onb-link" data-act="nobud">' + esc(t.bud_none) + '</button>';
        },
        push: function () {
          var h = '<h2>' + esc(t.push_h) + '</h2><p>' + esc(t.push_p) + '</p>';
          if (!Push.ok() && !Acct.demo) return h + '<p class="onb-none">' + esc(t.push_no) + '</p>';
          return h + '<button type="button" class="onb-big" data-act="push">' + esc(t.push_btn) + '</button><p class="onb-pst" role="status"></p>';
        },
        end: function () {
          return '<div class="onb-hero"><div class="onb-avbig"><img src="' + avSrc(st.avatar) + '" alt=""></div><h2>' + esc(t.end_h) + '</h2>' +
            (st.uname ? '<p class="onb-hi">@' + esc(st.uname) + '</p>' : '') + '<p>' + esc(t.end_p) + '</p></div>';
        }
      };

      var unameTimer, unameSeq = 0;
      var checkName = function () {
        var inp = body.querySelector('.onb-un'), out = body.querySelector('.onb-ust');
        if (!inp) return;
        var v = inp.value.trim();
        st.uname = v;
        st.unameOk = false;
        next.disabled = true;
        out.className = 'onb-ust';
        if (!/^[A-Za-z0-9_.]{3,20}$/.test(v)) { out.textContent = v ? t.ps_bad : t.ps_rule; if (v) out.classList.add('bad'); return; }
        out.textContent = t.ps_wait;
        var seq = ++unameSeq;
        clearTimeout(unameTimer);
        unameTimer = setTimeout(function () {
          Acct.api.usernameFree(v).then(function (ok) {
            if (seq !== unameSeq) return;
            st.unameOk = ok;
            out.textContent = ok ? '✓ ' + t.ps_free : t.ps_taken;
            out.classList.add(ok ? 'ok' : 'bad');
            next.disabled = !ok;
          }, function () { if (seq === unameSeq) { out.textContent = t.au_e_net; out.classList.add('bad'); } });
        }, 350);
      };

      var render = function () {
        var k = STEPS[i];
        box.dataset.step = k;
        body.innerHTML = views[k]();
        var shown = STEPS.slice(first());
        dots.innerHTML = shown.map(function (_, n) { return '<i class="' + (n <= i - first() ? 'on' : '') + '"></i>'; }).join('');
        back.hidden = i <= first() && slide === 0 || k === 'pseudo' && needName();
        skip.hidden = !signed() || needName() || k === 'end' || k === 'pseudo';
        next.hidden = k === 'auth';
        next.textContent = k === 'end' ? t.done : t.next;
        next.disabled = k === 'sport' && !st.sports.length;
        body.scrollTop = 0;
        if (k === 'pseudo') {
          var inp = body.querySelector('.onb-un');
          if (!inp.value) inp.value = suggest();
          checkName();
        } else {
          try { body.focus({ preventScroll: true }); } catch (e) {}
        }
        if (k === 'push') Push.state().then(function (s) { if (s === 'on') { var b = body.querySelector('[data-act="push"]'); if (b) { b.disabled = true; b.textContent = t.push_on; } } }).catch(noop);
      };
      var count = function () {
        var n = body.querySelector('.onb-n');
        if (n) n.textContent = STEPS[i] === 'lg' ? fmt(t.lg_n, { n: st.leagues.length }) : fmt(t.tm_n, { n: st.teams.length });
      };
      var toggle = function (arr, v, on) { var j = arr.indexOf(v); if (on && j < 0) arr.push(v); if (!on && j >= 0) arr.splice(j, 1); };
      var err = function (msg) { var e = body.querySelector('.onb-err'); if (e) e.textContent = msg || ''; };
      var errOf = function (e) {
        var c = e && e.code;
        return c === 'admin' ? t.au_admin : c === 'exists' ? t.au_e_exists : c === 'invalid' ? t.au_e_invalid : c === 'password' ? t.au_e_pw
          : c === 'email' ? t.au_e_email : c === 'rate' ? t.au_e_rate : t.au_e_net;
      };
      var needAdult = function () {
        if (st.adult) return false;
        var lab = body.querySelector('.onb-adult');
        if (lab) { lab.classList.remove('shake'); void lab.offsetWidth; lab.classList.add('shake'); }
        err(t.au_adult_req);
        return true;
      };
      // Connecté : on reprend ses choix déjà enregistrés, puis pseudo (s'il n'en a pas) ou sports
      var entered = function (s) {
        return welcomeIn(s).then(function () {
          fromProfile();
          i = first();
          render();
        });
      };

      body.addEventListener('submit', function (e) {
        e.preventDefault();
        var f = e.target, btn = f.querySelector('[type="submit"]');
        var em = (f.querySelector('.onb-em').value || '').trim().toLowerCase();
        st.email = em;
        if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(em)) { err(t.au_e_email); return; }
        if (f.dataset.form === 'forgot') {
          btn.disabled = true;
          Acct.api.resetPassword(em).then(function () { err(''); f.querySelector('.onb-err').textContent = t.au_sent; },
            function (x) { btn.disabled = false; err(errOf(x)); });
          return;
        }
        var pw = f.querySelector('.onb-pwd').value || '';
        if (needAdult()) return;
        if (f.dataset.form === 'new' && pw.length < 8) { err(t.au_e_pw); return; }
        btn.disabled = true;
        btn.classList.add('busy');
        err('');
        var p = f.dataset.form === 'new' ? Acct.api.signUpEmail(em, pw, '') : Acct.api.signInEmail(em, pw);
        p.then(function (s) {
          if (!s || !s.user) throw new Error('none');
          return entered(s);
        }).catch(function (x) {
          btn.disabled = false;
          btn.classList.remove('busy');
          if (x && x.code === 'exists') { st.tab = 'old'; render(); }
          err(errOf(x));
        });
      });
      body.addEventListener('change', function (e) { if (e.target.classList.contains('onb-ad')) { st.adult = e.target.checked; if (st.adult) err(''); } });

      body.addEventListener('click', function (e) {
        var c = e.target.closest('.onb-chip, [data-act], [data-tab], [data-av]');
        if (!c) return;
        if (c.dataset.tab) {
          var em = body.querySelector('.onb-em');
          if (em) st.email = em.value;
          st.tab = c.dataset.tab; st.forgot = false; render(); return;
        }
        if (c.dataset.av) {
          st.avatar = c.dataset.av;
          $$('[data-av]', body).forEach(function (x) { x.classList.toggle('on', x === c); x.setAttribute('aria-pressed', x === c); });
          var big = body.querySelector('.onb-avbig');
          big.querySelector('img').src = avSrc(st.avatar);
          return;
        }
        var act = c.dataset.act;
        if (act === 'google') {
          if (needAdult()) return;
          local.set('pb-adult', '1');
          saveLocal();
          local.set('pb-next', homeOf(st.sports) + '?onb=2');
          c.disabled = true;
          Acct.api.signIn().then(function (s) {
            if (Acct.demo && s) entered(s);
          }, function () { c.disabled = false; err(t.au_e_net); });
          return;
        }
        if (act === 'eye') {
          var pi = body.querySelector('.onb-pwd');
          var show = pi.type === 'password';
          pi.type = show ? 'text' : 'password';
          c.textContent = show ? t.au_hide : t.au_show;
          return;
        }
        if (act === 'forgot' || act === 'unforgot') {
          var em2 = body.querySelector('.onb-em');
          if (em2) st.email = em2.value;
          st.forgot = act === 'forgot'; render(); return;
        }
        if (act === 'nobud') { st.budget = null; var a = body.querySelector('.onb-amt'); if (a) a.value = ''; go(1); return; }
        if (act === 'push') {
          var pst = body.querySelector('.onb-pst');
          c.disabled = true;
          Push.enable().then(function () { c.textContent = t.push_on; }, function () { c.disabled = false; if (pst) pst.textContent = T.error || ''; });
          return;
        }
        var on = c.getAttribute('aria-pressed') !== 'true';
        if (c.dataset.style) {
          st.style = c.dataset.style;
          $$('[data-style]', body).forEach(function (x) { x.classList.toggle('on', x === c); x.setAttribute('aria-pressed', x === c); });
          return;
        }
        if (c.dataset.sport) { toggle(st.sports, c.dataset.sport, on); next.disabled = !st.sports.length; }
        else if (c.dataset.lg) { if (on && st.leagues.length >= 50) return; toggle(st.leagues, c.dataset.lg, on); }
        else if (c.dataset.tm) { if (on && st.teams.length >= 50) return; toggle(st.teams, c.dataset.tm, on); }
        c.classList.toggle('on', on);
        c.setAttribute('aria-pressed', on);
        count();
      });
      body.addEventListener('input', function (e) {
        if (e.target.classList.contains('onb-amt')) { var v = Math.round(+e.target.value); st.budget = v > 0 ? v : null; return; }
        if (e.target.classList.contains('onb-un')) { checkName(); return; }
        if (!e.target.classList.contains('onb-q')) return;
        var q = fold(e.target.value).trim();
        var rest = body.querySelector('.onb-rest');
        if (rest) rest.hidden = q.length < 2;
        $$('.onb-chip[data-s]', body).forEach(function (c) { c.hidden = !!q && c.dataset.s.indexOf(q) < 0; });
        $$('h3', body).forEach(function (h) { var g = h.nextElementSibling; h.hidden = !!q && !$$('.onb-chip:not([hidden])', g).length; });
      });

      var saveLocal = function () {
        put({ v: V, at: new Date().toISOString().slice(0, 10), sports: st.sports, leagues: st.leagues, teams: st.teams, style: st.style });
      };
      var finish = function () {
        if (!signed() || needName()) return;
        local.set('pb-style', st.style);
        session.del && session.del('ptier');
        if (st.sports.length === 1) local.set('pb-sport', st.sports[0]);
        if (st.budget) local.set('pb-budget', JSON.stringify({ cur: cur, v: st.budget })); else local.del('pb-budget');
        saveLocal();
        var dest = homeOf(st.sports);
        next.disabled = true;
        Acct.api.update({ favorite_leagues: st.leagues.slice(0, 50), favorite_teams: st.teams.slice(0, 50) })
          .then(function () { toast(t.saved); }, function () { toast(T.error); })
          .then(function () { close(); location.replace(dest); });
      };
      var close = function () { box.remove(); root.classList.remove('onb-open'); unlock(); };
      var go = function (d) {
        var k = STEPS[i];
        if (k === 'intro' && slide + d >= 0 && slide + d < t.intro.length) { slide += d; render(); return; }
        if (d > 0 && k === 'end') { finish(); return; }
        if (d > 0 && k === 'pseudo') {
          if (!st.unameOk) return;
          next.disabled = true;
          Acct.api.update({ username: st.uname, avatar: st.avatar }).then(function () {
            i += 1; render();
          }, function () {
            next.disabled = false;
            var out = body.querySelector('.onb-ust');
            if (out) { out.textContent = t.ps_taken; out.className = 'onb-ust bad'; }
          });
          return;
        }
        i = Math.max(first(), Math.min(STEPS.length - 1, i + d));
        if (STEPS[i] === 'auth' && signed()) i += d > 0 ? 1 : -1;
        if (STEPS[i] === 'intro') slide = d < 0 ? t.intro.length - 1 : 0;
        render();
      };
      next.addEventListener('click', function () { go(1); });
      back.addEventListener('click', function () { go(-1); });
      skip.addEventListener('click', finish);
      box.addEventListener('keydown', function (e) { if (e.key === 'Escape' && signed() && !needName()) finish(); });
      render();
    };

    var check = function () {
      if (Acct.office || doc.body.classList.contains('page-legal')) { unlock(); return; }
      var q = /[?&]onb=(\d)/.exec(location.search);
      if (q) try { history.replaceState(history.state, '', location.pathname + location.hash); } catch (e) {}
      // Sans compte : l'accueil couvre la page (sauf pendant un retour de connexion Google ou d'un lien « mot de passe »)
      if (!signed()) {
        if (/[?&](code|mdp)=/.test(location.search)) return;
        root.classList.add('gate');
        open();
        return;
      }
      if (!Acct.get().profile.username || q) { open(); return; }
      unlock();
      if (!doc.body.classList.contains('page-matches')) return;
      var o = get();
      if (!o || o.v < V) open();
    };
    // Déconnecté depuis une autre page (Mon compte) : l'accueil revient
    Acct.on(function (s) { if (!s && !Acct.office && !doc.body.classList.contains('page-legal')) { root.classList.add('gate'); open(); } }, function () { return true; });
    return { check: check, open: open };
  })();

  var init = function (scope) {
    initSport();
    initHistAn(scope);
    initHistPer(scope);
    initTkMini(scope);
    initDates(scope);
    initImages(scope);
    initPrices(scope);
    initHome(scope);
    initNext(scope);
    initTix(scope);
    initFollow(scope);
    initBells(scope);
    initTabs(scope);
    Live.start(scope);
    initCompare(scope);
    initAccount(scope);
    initPremium(scope);
    initFree(scope);
    initRewards(scope);
    initInvite(scope);
    initPush(scope);
    initBets(scope);
    initMatchAdd(scope);
    initTicket(scope);
    Coupon.badge();
    Rw.badge();
    Member.start(false);
    Onb.check();
    paintMe();
  };
  Acct.on(paintMe, function () { return true; });

  // =====================================================================================================
  // Navigation façon appli : on télécharge la page suivante en arrière-plan, on montre tout de suite un
  // squelette et la barre de progression, puis on remplace le contenu sans recharger tout le site.
  // =====================================================================================================
  var router = (function () {
    var supported = !!(win.history && history.pushState && win.fetch && win.DOMParser && doc.body.replaceWith);
    var cache = {};
    var inflight = {};
    var ctrl = null;
    var seq = 0;
    var currentKey = location.pathname + location.search;
    var FRESH = 5 * 60e3;

    var keyOf = function (href) {
      var u;
      try { u = new URL(href, location.href); } catch (e) { return null; }
      if (u.origin !== location.origin) return null;
      if (!/(\.html|\/)$/.test(u.pathname)) return null;
      if (u.pathname.split('/')[1] !== lang) return null;  // autre langue : chargement complet
      // Probalis Office (appli à part : styles, script et manifeste) : on en sort par un chargement complet
      if (/^\/office\//.test(location.pathname)) return null;
      return { key: u.pathname + u.search, url: u };
    };
    var linkOf = function (e) {
      var a = e.target.closest && e.target.closest('a[href]');
      if (!a || (a.target && a.target !== '_self') || a.hasAttribute('download') || a.dataset.lang || a.hasAttribute('data-reload')) return null;
      var k = keyOf(a.href);
      if (!k) return null;
      if (k.key === currentKey && k.url.hash) return null;  // ancre dans la même page
      return k;
    };
    var trim = function () {
      var keys = Object.keys(cache);
      if (keys.length <= 14) return;
      keys.sort(function (a, b) { return cache[a].t - cache[b].t; }).slice(0, keys.length - 14).forEach(function (k) { delete cache[k]; });
    };
    var load = function (key, signal, onData, low) {
      if (inflight[key]) return inflight[key];
      var opts = { credentials: 'same-origin', headers: { 'X-Probalis-Nav': '1' } };
      if (signal) opts.signal = signal;
      if (low) opts.priority = 'low';
      var p = fetch(key, opts).then(function (res) {
        if (!res.ok) throw new Error('HTTP ' + res.status);
        if ((res.headers.get('content-type') || '').indexOf('text/html') < 0) throw new Error('type');
        var total = res.headers.get('content-encoding') ? 0 : +(res.headers.get('content-length') || 0);
        if (!res.body || !res.body.getReader || !win.TextDecoder) return res.text();
        var reader = res.body.getReader();
        var dec = new TextDecoder();
        var html = '';
        var got = 0;
        var pump = function () {
          return reader.read().then(function (r) {
            if (r.done) return html + dec.decode();
            got += r.value.length;
            html += dec.decode(r.value, { stream: true });
            if (onData) onData(total ? got / total : null);
            return pump();
          });
        };
        return pump();
      }).then(function (html) {
        cache[key] = { html: html, t: Date.now() };
        trim();
        delete inflight[key];
        return html;
      }, function (err) { delete inflight[key]; throw err; });
      inflight[key] = p;
      return p;
    };

    // Squelettes : la forme de la page suivante, affichée tout de suite
    var rep = function (s, n) { var o = ''; for (var i = 0; i < n; i++) o += s; return o; };
    var SK_TOP = '<div class="sk-top"><span class="sk sk-logo"></span><span class="sk-row"><span class="sk sk-round"></span><span class="sk sk-round"></span></span></div>';
    var skeleton = function (path) {
      if (/\/match\//.test(path)) {
        return '<div class="hero sk-hero"><div class="hero-top"><span class="sk sk-round"></span><span class="sk sk-line"></span><span class="sk sk-round"></span></div>' +
          '<div class="hero-teams"><div class="side"><span class="sk sk-disc"></span><span class="sk sk-line"></span></div><div class="hero-when"><span class="sk sk-time"></span></div>' +
          '<div class="side"><span class="sk sk-disc"></span><span class="sk sk-line"></span></div></div></div>' +
          '<div class="sk-row sk-days">' + rep('<span class="sk sk-tab"></span>', 4) + '</div>' + rep('<span class="sk sk-block"></span>', 3);
      }
      if (/\/(index\.html)?$/.test(path)) {
        return SK_TOP + '<span class="sk sk-kicker"></span><span class="sk sk-h1"></span>' +
          '<div class="sk-row sk-days">' + rep('<span class="sk sk-day"></span>', 7) + '</div>' +
          '<div class="sk-row sk-days">' + rep('<span class="sk sk-chip"></span>', 4) + '</div>' +
          '<span class="sk sk-feat"></span><span class="sk sk-lg"></span>' + rep('<span class="sk sk-mcard"></span>', 4);
      }
      return SK_TOP + '<span class="sk sk-kicker"></span><span class="sk sk-h1"></span><span class="sk sk-line" style="width: 92%"></span>' +
        '<span class="sk sk-line" style="width: 68%"></span>' + rep('<span class="sk sk-block"></span>', 3);
    };
    var setTab = function (path) {
      var name = path.split('/').pop() || 'index.html';
      var tab = { 'index.html': 'matches', 'basket.html': 'matches', 'paris.html': 'bets', 'paris-basket.html': 'bets', 'ticket.html': 'ticket',
        'historique.html': 'historique', 'historique-basket.html': 'historique', 'compte.html': 'compte' }[name];
      if (!tab && /\/match\//.test(path)) tab = 'matches';
      if (!tab) return;
      $$('.tabbar a').forEach(function (a) {
        if (a.dataset.tab === tab) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
      });
    };
    var saveScroll = function () {
      try { history.replaceState(Object.assign({}, history.state, { pb: 1, scroll: win.scrollY }), ''); } catch (e) {}
    };

    var swap = function (html, k, opts, fr) {
      var d = new DOMParser().parseFromString(html, 'text/html');
      var app = d.querySelector('.app');
      var bar = d.querySelector('.tabbar');
      var css = d.querySelector('link[rel="stylesheet"]');
      var cur = doc.querySelector('link[rel="stylesheet"]');
      // Nouvelle version du site (styles ou scripts changés) : chargement complet
      if (!app || !bar || !css || !cur || css.getAttribute('href') !== cur.getAttribute('href') || d.documentElement.lang !== lang) return false;
      doc.title = d.title;
      var desc = d.querySelector('meta[name="description"]');
      var myDesc = doc.querySelector('meta[name="description"]');
      if (desc && myDesc) myDesc.setAttribute('content', desc.getAttribute('content'));
      var alt = d.querySelector('link[rel="alternate"]');
      var myAlt = doc.querySelector('link[rel="alternate"]');
      if (alt && myAlt) myAlt.setAttribute('href', alt.getAttribute('href'));
      doc.body.className = d.body.className;
      app = doc.adoptNode(app);
      if (fr && !Lk.apply(app, fr)) Lk.stale();
      doc.querySelector('.app').replaceWith(app);
      doc.querySelector('.tabbar').replaceWith(doc.adoptNode(bar));
      if (opts.push) history.pushState({ pb: 1, scroll: 0 }, '', k.url.href);
      currentKey = k.key;
      init(app);
      Lk.settle();
      if (opts.pop && opts.scroll != null) win.scrollTo(0, opts.scroll);
      else if (k.url.hash && doc.getElementById(k.url.hash.slice(1)) && !doc.querySelector('.ptabs')) doc.getElementById(k.url.hash.slice(1)).scrollIntoView();
      else win.scrollTo(0, 0);
      if (!reduced.matches && !opts.pop) {
        app.classList.add('enter');
        setTimeout(function () { app.classList.remove('enter'); }, 400);
      }
      if (opts.push) { var main = doc.getElementById('main'); if (main) main.focus({ preventScroll: true }); }
      live.textContent = fmt(T.loaded, { t: d.title });
      return true;
    };

    var go = function (href, opts) {
      opts = opts || { push: true };
      var k = keyOf(href);
      if (!supported || !k) { location.href = href; return; }
      var my = ++seq;
      if (ctrl) ctrl.abort();
      ctrl = win.AbortController ? new AbortController() : null;
      if (!opts.pop) saveScroll();
      setTab(k.url.pathname);
      var frP = Lk.forPage(k.url.pathname);
      var hit = cache[k.key];
      var maxAge = opts.pop ? 30 * 60e3 : FRESH;
      if (hit && !opts.fresh && Date.now() - hit.t < maxAge) {
        frP.then(function (fr) {
          if (my !== seq) return;
          if (!swap(hit.html, k, opts, fr)) location.href = k.url.href;
        });
        return;
      }
      progress.start();
      var old = doc.querySelector('.app');
      var sk = null;
      var skT = setTimeout(function () {
        if (my !== seq) return;
        sk = doc.createElement('div');
        sk.className = 'app skel';
        sk.setAttribute('aria-busy', 'true');
        sk.innerHTML = skeleton(k.url.pathname);
        old.replaceWith(sk);
        win.scrollTo(0, 0);
      }, 120);
      var slowT = setTimeout(function () { if (my === seq) netbar.slow(); }, 3000);
      Promise.all([load(k.key, ctrl && ctrl.signal, progress.data), frP]).then(function (r) {
        clearTimeout(skT);
        clearTimeout(slowT);
        if (my !== seq) return;
        if (!swap(r[0], k, opts, r[1])) { location.href = k.url.href; return; }
        progress.done();
      }).catch(function (err) {
        clearTimeout(skT);
        clearTimeout(slowT);
        if (my !== seq || (err && err.name === 'AbortError')) return;
        progress.done(true);
        if (sk) sk.replaceWith(old);
        setTab(location.pathname);
        if (opts.pop) { location.reload(); return; }
        if (navigator.onLine === false) netbar.offline(); else toast(T.nav_error);
      });
    };

    var prefetch = function (k) {
      if (!k || !goodNet() || inflight[k.key] || (cache[k.key] && Date.now() - cache[k.key].t < FRESH)) return;
      load(k.key, null, null, true).catch(noop);
    };

    var start = function () {
      if (!supported) return;
      try { history.scrollRestoration = 'manual'; } catch (e) {}
      history.replaceState(Object.assign({}, history.state, { pb: 1, scroll: win.scrollY }), '');
      doc.addEventListener('click', function (e) {
        if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
        var k = linkOf(e);
        if (!k) {
          // Changement de langue : la barre de progression montre que ça charge
          if (e.target.closest && e.target.closest('a[data-lang]')) { local.set('lang', e.target.closest('a[data-lang]').dataset.lang); progress.start(); }
          return;
        }
        e.preventDefault();
        go(k.url.href, { push: true });
      });
      win.addEventListener('popstate', function (e) {
        var key = location.pathname + location.search;
        if (key === currentKey) return;  // simple changement d'onglet (#)
        go(location.href, { pop: true, scroll: e.state && e.state.scroll });
      });
      // Préchargement au survol ou au toucher (seulement avec une bonne connexion)
      var hoverT;
      doc.addEventListener('mouseover', function (e) {
        var k = linkOf(e);
        if (!k) return;
        clearTimeout(hoverT);
        hoverT = setTimeout(function () { prefetch(k); }, 70);
      });
      doc.addEventListener('touchstart', function (e) { prefetch(linkOf(e)); }, { passive: true });
      // Les pages légères de la barre d'onglets sont préparées quand le téléphone ne fait rien
      var idle = function () {
        $$('.tabbar a:not([aria-current])').forEach(function (a) {
          var k = keyOf(a.href);
          if (k && !/\/(index\.html)?$/.test(k.url.pathname)) prefetch(k);
        });
      };
      if (win.requestIdleCallback) win.requestIdleCallback(idle, { timeout: 6000 }); else setTimeout(idle, 3000);
    };
    // Même page, reconstruite (compte changé, vrais chiffres arrivés) en gardant la position
    var reload = function () { if (supported) go(location.href, { pop: true, fresh: true, scroll: win.scrollY }); };
    return { start: start, go: go, reload: reload };
  })();

  win.Probalis = { acct: Acct, toast: toast, fmt: fmt, money: money, esc: esc, F: F, T: T, CFG: CFG, P: P, local: local,
    session: session, params: params, cleanUrl: cleanUrl, reduced: reduced };
  router.start();
  Lk.boot(function () { init(doc); });
  Acct.boot();

  // ---------- Nouvelle version de l'appli Android (27/12/2026) ----------
  // L'appli Android ouvre /app/?src=android&av=<code> : launch.html garde ce numéro (pb_av). Si le site annonce un
  // numéro plus grand (/app-version.json), un bandeau propose la mise à jour (une fois par jour au plus).
  // Le contenu (analyses, pages) se met à jour tout seul : seul l'APK (icône, droits du téléphone) demande ce geste.
  (function () {
    var av = 0, seen = '';
    try { av = +(localStorage.getItem('pb_av') || 0); seen = localStorage.getItem('pb_av_seen') || ''; } catch (e) {}
    var day = new Date().toISOString().slice(0, 10);
    if (!av || seen === day || !win.fetch) return;
    fetch('/app-version.json', { cache: 'no-store' }).then(function (r) { return r.ok ? r.json() : null; }).then(function (v) {
      if (!v || !(+v.code > av)) return;
      var fr = lang === 'fr';
      var bar = doc.createElement('div');
      bar.className = 'upd-bar';
      bar.setAttribute('role', 'status');
      var txt = doc.createElement('span');
      txt.textContent = (fr ? 'Nouvelle version de l\'appli : ' : 'New app version: ') + v.name;
      var go = doc.createElement('a');
      go.href = fr ? '/telecharger/' : '/download/';
      go.textContent = fr ? 'Mettre à jour' : 'Update';
      var x = doc.createElement('button');
      x.type = 'button';
      x.setAttribute('aria-label', fr ? 'Plus tard' : 'Later');
      x.textContent = '×';
      var later = function () { try { localStorage.setItem('pb_av_seen', day); } catch (e) {} bar.remove(); };
      x.addEventListener('click', later);
      go.addEventListener('click', function () { try { localStorage.setItem('pb_av_seen', day); } catch (e) {} });
      bar.appendChild(txt); bar.appendChild(go); bar.appendChild(x);
      doc.body.appendChild(bar);
    }).catch(noop);
  })();

  // ---------- Application installable (elle a besoin d'Internet : rien n'est gardé pour le mode hors connexion) ----------
  if ('serviceWorker' in navigator && location.protocol !== 'file:') {
    win.addEventListener('load', function () { navigator.serviceWorker.register('/sw.js').catch(noop); });
  }
})();
