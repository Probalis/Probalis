package online.probalis.app;

import android.Manifest;
import android.app.Activity;
import android.app.NotificationManager;
import android.content.ActivityNotFoundException;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.Settings;
import android.util.Log;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.webkit.CookieManager;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

import androidx.browser.customtabs.CustomTabColorSchemeParams;
import androidx.core.graphics.Insets;
import androidx.core.view.ViewCompat;
import androidx.core.view.WindowInsetsCompat;
import androidx.browser.customtabs.CustomTabsIntent;

import com.google.firebase.messaging.FirebaseMessaging;

import org.json.JSONObject;

import java.lang.ref.WeakReference;
import java.util.Locale;

/**
 * Probalis dans l'appli elle-même (29/12/2026), comme une appli du Play Store : plus de Chrome.
 * - Les pages viennent de probalis.online (les analyses changent plusieurs fois par jour) et restent en mémoire.
 * - Connexion Google : Google refuse sa page dans une appli, elle s'ouvre dans un onglet Chrome ; Supabase renvoie
 *   ensuite vers online.probalis.app://auth?code=…, qui rouvre l'appli connectée (retour automatique).
 * - Paiement SasPay : la page de paiement s'ouvre dans l'appli et revient seule sur Probalis.
 * - Notifications : Firebase, autorisation d'Android, icônes de Probalis (Messaging.java).
 * - Mises à jour : fenêtre par-dessus l'appli, installation dans l'appli (Maj.java).
 * Le pont « ProbalisAndroid » n'est donné qu'aux pages de probalis.online.
 */
public class MainActivity extends Activity {
    static final String TAG = "Probalis";
    static final int BG = 0xFF0F1113;
    private static final int FILES = 7, NOTIF = 8;
    static WeakReference<MainActivity> open = new WeakReference<>(null);

    WebView web;
    private FrameLayout root;
    private View splash, offline;
    private boolean loaded, errored;
    private volatile String host = "";
    private ValueCallback<Uri[]> fileCb;
    private int askId;
    Maj maj;
    final boolean fr = !"en".equals(Locale.getDefault().getLanguage());

    String t(String f, String e) { return fr ? f : e; }
    int dp(float v) { return (int) TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v, getResources().getDisplayMetrics()); }
    static String site(Context c) { return c.getString(R.string.site); }
    static SharedPreferences prefs(Context c) { return c.getSharedPreferences("probalis", MODE_PRIVATE); }

    static long code(Context c) {
        try {
            PackageInfo p = c.getPackageManager().getPackageInfo(c.getPackageName(), 0);
            return Build.VERSION.SDK_INT >= 28 ? p.getLongVersionCode() : p.versionCode;
        } catch (Exception e) {
            return 0;
        }
    }

    static String versionName(Context c) {
        try {
            return c.getPackageManager().getPackageInfo(c.getPackageName(), 0).versionName;
        } catch (Exception e) {
            return "";
        }
    }

    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        open = new WeakReference<>(this);
        bars(BG);
        root = new FrameLayout(this);
        root.setBackgroundColor(BG);
        web = new WebView(this);
        web.setBackgroundColor(BG);
        root.addView(web, new FrameLayout.LayoutParams(-1, -1));
        splash = buildSplash();
        root.addView(splash, new FrameLayout.LayoutParams(-1, -1));
        setContentView(root);
        // Android 15 et plus : l'appli s'étend sous l'heure et la barre du bas. On garde la page entre les deux
        // (sinon le haut de Probalis Office passait sous l'heure et la batterie) ; le clavier remonte la page.
        if (Build.VERSION.SDK_INT >= 35) {
            ViewCompat.setOnApplyWindowInsetsListener(root, (v, in) -> {
                Insets bars = in.getInsets(WindowInsetsCompat.Type.systemBars() | WindowInsetsCompat.Type.displayCutout());
                Insets ime = in.getInsets(WindowInsetsCompat.Type.ime());
                v.setPadding(bars.left, bars.top, bars.right, Math.max(bars.bottom, ime.bottom));
                return WindowInsetsCompat.CONSUMED;
            });
        }
        setupWeb();
        Messaging.channel(this);
        maj = new Maj(this);
        if (saved == null || !restore(saved)) handle(getIntent(), true);
        // Au plus tard 8 s : l'écran de lancement s'efface même si la page tarde
        root.postDelayed(this::hideSplash, 8000);
        maj.check();
    }

    private boolean restore(Bundle saved) {
        return web.restoreState(saved) != null;
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        web.saveState(out);
    }

    private View buildSplash() {
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setGravity(Gravity.CENTER);
        box.setBackgroundColor(BG);
        ImageView logo = new ImageView(this);
        logo.setImageResource(Fete.icon(this));
        box.addView(logo, new LinearLayout.LayoutParams(dp(96), dp(96)));
        box.setClickable(true);
        return box;
    }

    private void hideSplash() {
        if (splash == null) return;
        View s = splash;
        splash = null;
        s.animate().alpha(0f).setDuration(220).withEndAction(() -> root.removeView(s)).start();
    }

    private void setupWeb() {
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        s.setTextZoom(100);
        s.setMediaPlaybackRequiresUserGesture(true);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        s.setSupportMultipleWindows(false);
        s.setAllowFileAccess(false);
        s.setUserAgentString(s.getUserAgentString() + " ProbalisApp/" + code(this));
        CookieManager.getInstance().setAcceptCookie(true);
        CookieManager.getInstance().setAcceptThirdPartyCookies(web, true);  // pages de paiement (3-D Secure)
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);
        web.addJavascriptInterface(new Pont(), "ProbalisAndroid");

        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                return r.isForMainFrame() && route(r.getUrl());
            }

            @Override
            @SuppressWarnings("deprecation")
            public boolean shouldOverrideUrlLoading(WebView v, String url) {
                return route(Uri.parse(url));
            }

            @Override
            public void onPageStarted(WebView v, String url, Bitmap icon) {
                host = hostOf(url);
                errored = false;
            }

            @Override
            public void onPageFinished(WebView v, String url) {
                host = hostOf(url);
                Log.i(TAG, (errored ? "page en erreur " : "page ") + url + " · " + v.getTitle());
                if (ours(host) && !errored) {
                    loaded = true;
                    hideOffline();
                    hideSplash();
                    CookieManager.getInstance().flush();
                }
            }

            @Override
            public void onReceivedError(WebView v, WebResourceRequest r, WebResourceError e) {
                if (!r.isForMainFrame()) return;
                errored = true;
                Log.w(TAG, "erreur " + e.getErrorCode() + " " + e.getDescription() + " · " + r.getUrl());
                showOffline();
            }
        });

        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams p) {
                if (fileCb != null) fileCb.onReceiveValue(null);
                fileCb = cb;
                try {
                    startActivityForResult(p.createIntent(), FILES);
                } catch (ActivityNotFoundException e) {
                    fileCb = null;
                    return false;
                }
                return true;
            }
        });
    }

    static String hostOf(String url) {
        try {
            String h = Uri.parse(url).getHost();
            return h == null ? "" : h.toLowerCase(Locale.ROOT);
        } catch (Exception e) {
            return "";
        }
    }

    boolean ours(String h) {
        String me = hostOf(site(this));
        return h.equals(me) || h.endsWith("." + me);
    }

    /** Où ouvrir une adresse : true = pas dans l'appli (onglet de connexion, autre appli, navigateur). */
    private boolean route(Uri u) {
        String scheme = u.getScheme() == null ? "" : u.getScheme().toLowerCase(Locale.ROOT);
        if (scheme.equals("http") || scheme.equals("https")) {
            String h = u.getHost() == null ? "" : u.getHost().toLowerCase(Locale.ROOT);
            String path = u.getPath() == null ? "" : u.getPath();
            if (h.endsWith(".supabase.co") && path.startsWith("/auth/v1/authorize")) { signIn(u); return true; }
            if (h.equals("accounts.google.com")) { tab(u); return true; }
            if (ours(h)) return false;
            // Paiement : SasPay et les pages de la banque restent dans l'appli, jusqu'au retour sur Probalis
            if (h.equals("saspay.me") || h.endsWith(".saspay.me") || !ours(host)) return false;
            outside(u);
            return true;
        }
        if (scheme.equals("intent")) {
            try {
                Intent i = Intent.parseUri(u.toString(), Intent.URI_INTENT_SCHEME);
                i.addCategory(Intent.CATEGORY_BROWSABLE);
                i.setComponent(null);
                i.setSelector(null);
                startActivity(i);
            } catch (Exception e) {
                try {
                    String fb = Intent.parseUri(u.toString(), Intent.URI_INTENT_SCHEME).getStringExtra("browser_fallback_url");
                    if (fb != null && fb.startsWith("https://")) web.loadUrl(fb);
                } catch (Exception ignore) { }
            }
            return true;
        }
        if (scheme.equals("javascript") || scheme.equals("file") || scheme.equals("content")) return true;
        outside(u);  // tel:, mailto:, whatsapp:, applis de mobile money…
        return true;
    }

    private void outside(Uri u) {
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, u).addCategory(Intent.CATEGORY_BROWSABLE));
        } catch (Exception e) {
            Log.w(TAG, "rien pour ouvrir " + u.getScheme());
        }
    }

    private void tab(Uri u) {
        CustomTabsIntent tab = new CustomTabsIntent.Builder()
                .setDefaultColorSchemeParams(new CustomTabColorSchemeParams.Builder().setToolbarColor(BG).build())
                .setShowTitle(true).build();
        try {
            tab.launchUrl(this, u);
        } catch (Exception e) {
            outside(u);
        }
    }

    /**
     * Connexion Google : la page de Supabase part dans un onglet Chrome, avec un retour vers l'appli
     * (online.probalis.app://auth?to=<page>). Le code de connexion revient ainsi dans l'appli, qui le donne à la page.
     */
    private void signIn(Uri u) {
        String back = u.getQueryParameter("redirect_to");
        String to = "/";
        if (back != null && ours(hostOf(back))) {
            Uri b = Uri.parse(back);
            to = (b.getEncodedPath() == null ? "/" : b.getEncodedPath()) + (b.getEncodedQuery() == null ? "" : "?" + b.getEncodedQuery());
        }
        Uri.Builder nb = u.buildUpon().clearQuery();
        for (String k : u.getQueryParameterNames()) {
            if (k.equals("redirect_to")) continue;
            for (String v : u.getQueryParameters(k)) nb.appendQueryParameter(k, v);
        }
        nb.appendQueryParameter("redirect_to", getPackageName() + "://auth?to=" + Uri.encode(to));
        tab(nb.build());
    }

    @Override
    protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        setIntent(i);
        handle(i, false);
    }

    /** Ouverture : icône, retour de connexion, toucher d'une notification. */
    private void handle(Intent i, boolean fresh) {
        String base = site(this);
        Uri d = i == null ? null : i.getData();
        if (d != null && getPackageName().equals(d.getScheme()) && "auth".equals(d.getHost())) {
            String to = d.getQueryParameter("to");
            if (to == null || !to.startsWith("/") || to.startsWith("//")) to = "/";
            StringBuilder q = new StringBuilder();
            for (String k : d.getQueryParameterNames()) {
                if (k.equals("to")) continue;
                String v = d.getQueryParameter(k);
                q.append(q.length() == 0 ? "" : "&").append(Uri.encode(k)).append('=').append(Uri.encode(v == null ? "" : v));
            }
            // Erreur renvoyée dans le « # » (ex. connexion annulée) : gardée telle quelle pour la page
            String frag = d.getEncodedFragment();
            web.loadUrl(base + to + (q.length() == 0 ? "" : (to.contains("?") ? "&" : "?") + q) + (frag == null ? "" : "#" + frag));
            return;
        }
        String url = i == null ? null : i.getStringExtra("url");
        if (url != null && url.startsWith("/") && !url.startsWith("//")) { web.loadUrl(base + url); return; }
        if (fresh) web.loadUrl(getString(R.string.launch_url));
    }

    private void hideOffline() {
        if (offline == null) return;
        root.removeView(offline);
        offline = null;
    }

    private void retry() {
        String u = web.getUrl();
        if (u == null || u.startsWith("data:") || u.equals("about:blank") || !ours(hostOf(u))) web.loadUrl(getString(R.string.launch_url));
        else web.reload();
    }

    /** Pas de connexion : écran d'attente ; l'appli réessaie seule toutes les 5 s, et le bouton tout de suite. */
    private void showOffline() {
        hideSplash();
        if (offline != null) return;
        root.postDelayed(new Runnable() {
            @Override public void run() {
                if (offline == null || isFinishing()) return;
                retry();
                root.postDelayed(this, 5000);
            }
        }, 5000);
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setGravity(Gravity.CENTER);
        box.setBackgroundColor(BG);
        box.setPadding(dp(32), dp(32), dp(32), dp(32));
        box.setClickable(true);
        ImageView logo = new ImageView(this);
        logo.setImageResource(Fete.icon(this));
        box.addView(logo, new LinearLayout.LayoutParams(dp(72), dp(72)));
        TextView title = Maj.label(this, 20, true, Color.WHITE);
        title.setText(t("Pas de connexion", "No connection"));
        TextView text = Maj.label(this, 15, false, 0xFFB8C0CC);
        text.setText(t("Vérifie ta connexion Internet, puis réessaie.", "Check your Internet connection, then try again."));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.topMargin = dp(16);
        box.addView(title, lp);
        box.addView(text, new LinearLayout.LayoutParams(lp));
        Button again = Maj.button(this, t("Réessayer", "Try again"), true);
        again.setOnClickListener(v -> retry());
        LinearLayout.LayoutParams bl = new LinearLayout.LayoutParams(-1, dp(52));
        bl.topMargin = dp(28);
        box.addView(again, bl);
        offline = box;
        root.addView(box, new FrameLayout.LayoutParams(-1, -1));
    }

    void addOverlay(View v) { root.addView(v, new FrameLayout.LayoutParams(-1, -1)); }
    void removeOverlay(View v) { root.removeView(v); }

    /** Couleur des barres du téléphone, accordée au thème de la page (clair ou sombre). */
    void bars(int color) {
        Window w = getWindow();
        if (root != null) root.setBackgroundColor(color);  // Android 15 : la couleur derrière l'heure, c'est le fond
        w.setStatusBarColor(color);
        w.setNavigationBarColor(color);
        if (Build.VERSION.SDK_INT >= 26) {
            double lum = (0.299 * Color.red(color) + 0.587 * Color.green(color) + 0.114 * Color.blue(color)) / 255;
            int f = w.getDecorView().getSystemUiVisibility();
            int light = View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR | View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR;
            w.getDecorView().setSystemUiVisibility(lum > 0.6 ? f | light : f & ~light);
        }
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        if (maj.blocking()) return;  // mise à jour obligatoire
        if (web.canGoBack()) web.goBack();
        else super.onBackPressed();
    }

    @Override
    protected void onResume() {
        super.onResume();
        web.onResume();
        maj.resume();
    }

    @Override
    protected void onPause() {
        web.onPause();
        CookieManager.getInstance().flush();
        super.onPause();
    }

    @Override
    protected void onStop() {
        super.onStop();
        Fete.apply(this);  // icône de fête du jour (ou icône normale), changée quand l'appli n'est plus à l'écran
    }

    @Override
    protected void onDestroy() {
        if (open.get() == this) open = new WeakReference<>(null);
        web.destroy();
        super.onDestroy();
    }

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        super.onActivityResult(req, res, data);
        if (req == FILES && fileCb != null) {
            fileCb.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(res, data));
            fileCb = null;
        }
    }

    @Override
    public void onRequestPermissionsResult(int req, String[] perms, int[] res) {
        if (req != NOTIF) return;
        prefs(this).edit().putBoolean("asked", true).apply();
        reply(askId, true, perm());
    }

    /** granted, denied (refusées pour de bon : seuls les réglages du téléphone les rendent) ou default. */
    String perm() {
        boolean on = getSystemService(NotificationManager.class).areNotificationsEnabled();
        if (Build.VERSION.SDK_INT >= 33) {
            if (checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED && on) return "granted";
            if (!prefs(this).getBoolean("asked", false)) return "default";
            if (checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED) return "denied";
            return shouldShowRequestPermissionRationale(Manifest.permission.POST_NOTIFICATIONS) ? "default" : "denied";
        }
        return on ? "granted" : "denied";
    }

    void js(String code) {
        runOnUiThread(() -> web.evaluateJavascript(code, null));
    }

    void reply(int id, boolean ok, String value) {
        js("window.__pbNative&&window.__pbNative(" + id + "," + ok + "," + JSONObject.quote(value == null ? "" : value) + ")");
    }

    /** Ce que les pages de Probalis peuvent demander à l'appli. */
    class Pont {
        private boolean allowed() { return ours(host); }

        @JavascriptInterface public int version() { return (int) code(MainActivity.this); }
        @JavascriptInterface public String versionName() { return MainActivity.versionName(MainActivity.this); }
        @JavascriptInterface public boolean firebase() { return Messaging.ready(MainActivity.this); }
        @JavascriptInterface public String perm() { return allowed() ? MainActivity.this.perm() : "denied"; }

        @JavascriptInterface
        public void share(String text, String url) {
            if (!allowed()) return;
            String all = (text == null ? "" : text) + (url == null || url.isEmpty() || (text != null && text.contains(url)) ? "" : "\n" + url);
            Intent i = new Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, all.trim());
            runOnUiThread(() -> startActivity(Intent.createChooser(i, null)));
        }

        @JavascriptInterface
        public void bars(String color) {
            if (!allowed()) return;
            try {
                int c = Color.parseColor(color.trim());
                runOnUiThread(() -> MainActivity.this.bars(c));
            } catch (Exception ignore) { }
        }

        @JavascriptInterface
        public void settings() {
            if (!allowed()) return;
            Intent i = Build.VERSION.SDK_INT >= 26
                    ? new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE, getPackageName())
                    : new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:" + getPackageName()));
            runOnUiThread(() -> {
                try { startActivity(i); } catch (Exception ignore) { }
            });
        }

        /** Demandes qui prennent du temps : la réponse revient par window.__pbNative(id, ok, valeur). */
        @JavascriptInterface
        public void call(int id, String method, String arg) {
            if (!allowed()) { reply(id, false, "refused"); return; }
            switch (method) {
                case "ask":
                    String p = MainActivity.this.perm();
                    if (p.equals("granted") || Build.VERSION.SDK_INT < 33) { reply(id, true, p); return; }
                    askId = id;
                    runOnUiThread(() -> requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, NOTIF));
                    return;
                case "token":
                    if (!Messaging.ready(MainActivity.this)) { reply(id, false, "firebase"); return; }
                    FirebaseMessaging.getInstance().getToken().addOnCompleteListener(task -> {
                        if (task.isSuccessful() && task.getResult() != null) {
                            prefs(MainActivity.this).edit().putString("token", task.getResult()).apply();
                            reply(id, true, task.getResult());
                        } else reply(id, false, "token");
                    });
                    return;
                default:
                    reply(id, false, "method");
            }
        }
    }
}
