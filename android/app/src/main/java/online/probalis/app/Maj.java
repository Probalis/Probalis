package online.probalis.app;

import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageInstaller;
import android.content.res.Configuration;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.Locale;

/**
 * Mises à jour de l'appli (29/12/2026), comme Studio Allianz : à l'ouverture, l'appli lit
 * https://probalis.online/app-version.json. Une version plus récente s'affiche dans une fenêtre par-dessus l'appli
 * (nouveautés, barre de progression), puis s'installe depuis l'appli. Une fois installée, une notification le dit
 * (Installe.java). La mise à jour est obligatoire, sauf si app-version.json dit "required": false.
 */
class Maj {
    private final MainActivity a;
    private final Handler ui = new Handler(Looper.getMainLooper());
    private View overlay;
    private TextView status;
    private ProgressBar bar;
    private Button go;
    private String apkUrl;
    private long size;
    private boolean waitingPermission, busy, checked;

    Maj(MainActivity a) { this.a = a; }

    boolean blocking() { return overlay != null && overlay.getTag() == Boolean.TRUE; }

    void check() {
        String vurl = a.getString(R.string.version_url);
        if (vurl == null || vurl.isEmpty() || checked) return;  // Probalis Office : pas de mise à jour par le site
        checked = true;
        new Thread(() -> {
            try {
                HttpURLConnection c = (HttpURLConnection) new URL(vurl + "?t=" + System.currentTimeMillis()).openConnection();
                c.setConnectTimeout(5000);
                c.setReadTimeout(5000);
                c.setUseCaches(false);
                if (c.getResponseCode() != 200) return;
                ByteArrayOutputStream buf = new ByteArrayOutputStream();
                try (InputStream in = c.getInputStream()) {
                    byte[] b = new byte[4096];
                    for (int n; (n = in.read(b)) > 0; ) buf.write(b, 0, n);
                }
                JSONObject v = new JSONObject(buf.toString("UTF-8"));
                String apk = v.optString("apk", "");
                if (v.optLong("code", 0) > MainActivity.code(a) && !apk.isEmpty()) {
                    apkUrl = apk.startsWith("http") ? apk : MainActivity.site(a) + apk;
                    size = v.optLong("size", 0);
                    ui.post(() -> show(v));
                }
            } catch (Exception e) {
                checked = false;  // pas de réseau : on regardera au prochain retour dans l'appli
            }
        }).start();
    }

    void resume() {
        if (waitingPermission && canInstall()) {
            waitingPermission = false;
            download();
        } else if (!checked) check();
    }

    private boolean canInstall() {
        return Build.VERSION.SDK_INT < 26 || a.getPackageManager().canRequestPackageInstalls();
    }

    private boolean night() {
        return (a.getResources().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES;
    }

    static TextView label(Context c, int sp, boolean bold, int color) {
        TextView v = new TextView(c);
        v.setTextSize(sp);
        v.setTextColor(color);
        v.setLineSpacing(0, 1.25f);
        if (bold) v.setTypeface(Typeface.DEFAULT_BOLD);
        return v;
    }

    static Button button(Context c, String text, boolean primary) {
        Button b = new Button(c);
        b.setAllCaps(false);
        b.setTextSize(15);
        b.setTypeface(Typeface.DEFAULT_BOLD);
        b.setText(text);
        b.setStateListAnimator(null);
        GradientDrawable bg = new GradientDrawable();
        float d = c.getResources().getDisplayMetrics().density;
        bg.setCornerRadius(12 * d);
        if (primary) {
            bg.setColor(0xFF22C55E);
            b.setTextColor(0xFF06210F);
        } else {
            bg.setColor(Color.TRANSPARENT);
            bg.setStroke((int) (1.5f * d), 0xFF9AA3AE);
            b.setTextColor(0xFF9AA3AE);
        }
        b.setBackground(bg);
        return b;
    }

    private void show(JSONObject v) {
        if (overlay != null) return;
        boolean dark = night();
        int ink = dark ? Color.WHITE : 0xFF0F1113, soft = dark ? 0xFFB8C0CC : 0xFF4B5563;
        boolean required = v.optBoolean("required", true);

        FrameLayout dim = new FrameLayout(a);
        dim.setBackgroundColor(0xB3000000);
        dim.setClickable(true);
        dim.setTag(required);

        LinearLayout card = new LinearLayout(a);
        card.setOrientation(LinearLayout.VERTICAL);
        card.setPadding(a.dp(22), a.dp(22), a.dp(22), a.dp(20));
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(dark ? 0xFF1A1D21 : Color.WHITE);
        bg.setCornerRadius(a.dp(18));
        card.setBackground(bg);
        card.setElevation(a.dp(8));

        TextView title = label(a, 19, true, ink);
        title.setText(a.t("Mise à jour ", "Update ") + v.optString("name"));
        card.addView(title);

        JSONArray notes = v.optJSONArray(a.fr ? "notes_fr" : "notes_en");
        StringBuilder sb = new StringBuilder();
        if (notes != null) for (int k = 0; k < Math.min(notes.length(), 5); k++) sb.append(k == 0 ? "" : "\n").append("•  ").append(notes.optString(k));
        if (sb.length() > 0) {
            TextView text = label(a, 14, false, soft);
            text.setText(sb.toString());
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
            lp.topMargin = a.dp(12);
            card.addView(text, lp);
        }

        bar = new ProgressBar(a, null, android.R.attr.progressBarStyleHorizontal);
        bar.setMax(100);
        bar.setProgress(0);
        LinearLayout.LayoutParams bl = new LinearLayout.LayoutParams(-1, a.dp(10));
        bl.topMargin = a.dp(18);
        card.addView(bar, bl);

        status = label(a, 14, false, ink);
        status.setText(size > 0 ? String.format(Locale.FRANCE, "%.1f Mo", size / 1048576.0) : "");
        LinearLayout.LayoutParams sl = new LinearLayout.LayoutParams(-1, -2);
        sl.topMargin = a.dp(10);
        card.addView(status, sl);

        LinearLayout row = new LinearLayout(a);
        row.setOrientation(LinearLayout.HORIZONTAL);
        go = button(a, a.t("Mettre à jour", "Update"), true);
        go.setPadding(a.dp(22), 0, a.dp(22), 0);
        go.setOnClickListener(x -> start());
        row.addView(go, new LinearLayout.LayoutParams(-2, a.dp(48)));
        if (!required) {
            Button later = button(a, a.t("Plus tard", "Later"), false);
            later.setPadding(a.dp(22), 0, a.dp(22), 0);
            later.setOnClickListener(x -> close());
            LinearLayout.LayoutParams ll = new LinearLayout.LayoutParams(-2, a.dp(48));
            ll.leftMargin = a.dp(12);
            row.addView(later, ll);
        }
        LinearLayout.LayoutParams rl = new LinearLayout.LayoutParams(-1, -2);
        rl.topMargin = a.dp(18);
        card.addView(row, rl);

        FrameLayout.LayoutParams cl = new FrameLayout.LayoutParams(-1, -2, Gravity.CENTER);
        cl.leftMargin = cl.rightMargin = a.dp(20);
        cl.width = Math.min(a.getResources().getDisplayMetrics().widthPixels - 2 * a.dp(20), a.dp(460));
        dim.addView(card, cl);
        overlay = dim;
        a.addOverlay(dim);
    }

    private void close() {
        if (overlay != null) a.removeOverlay(overlay);
        overlay = null;
    }

    private void start() {
        if (busy) return;
        if (!canInstall()) {
            waitingPermission = true;
            status.setText(a.t("Autorise Probalis à installer ses mises à jour, reviens ici, puis touche Réessayer.",
                    "Allow Probalis to install its updates, come back here, then tap Try again."));
            go.setText(a.t("Réessayer", "Try again"));
            try {
                a.startActivity(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:" + a.getPackageName())));
            } catch (Exception ignore) { }
            return;
        }
        download();
    }

    void failed(String msg) {
        ui.post(() -> {
            busy = false;
            if (status == null) return;
            status.setText(msg);
            go.setEnabled(true);
            go.setText(a.t("Réessayer", "Try again"));
        });
    }

    private void download() {
        if (busy || overlay == null) return;
        busy = true;
        go.setEnabled(false);
        go.setText(a.t("Téléchargement…", "Downloading…"));
        bar.setProgress(0);
        new Thread(() -> {
            PackageInstaller pi = a.getPackageManager().getPackageInstaller();
            for (PackageInstaller.SessionInfo s : pi.getMySessions()) {
                try { pi.abandonSession(s.getSessionId()); } catch (Exception ignore) { }
            }
            int id = -1;
            HttpURLConnection c = null;
            try {
                c = (HttpURLConnection) new URL(apkUrl + "?t=" + System.currentTimeMillis()).openConnection();
                c.setConnectTimeout(15000);
                c.setReadTimeout(30000);
                if (c.getResponseCode() != 200) throw new Exception("http " + c.getResponseCode());
                long total = c.getContentLengthLong() > 0 ? c.getContentLengthLong() : size;
                PackageInstaller.SessionParams p = new PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL);
                p.setAppPackageName(a.getPackageName());
                if (total > 0) p.setSize(total);
                if (Build.VERSION.SDK_INT >= 31) p.setRequireUserAction(PackageInstaller.SessionParams.USER_ACTION_NOT_REQUIRED);
                id = pi.createSession(p);
                try (PackageInstaller.Session s = pi.openSession(id)) {
                    try (InputStream in = c.getInputStream(); OutputStream o = s.openWrite("probalis", 0, total > 0 ? total : -1)) {
                        byte[] b = new byte[65536];
                        long done = 0;
                        int last = -1;
                        for (int n; (n = in.read(b)) > 0; ) {
                            o.write(b, 0, n);
                            done += n;
                            if (total > 0) {
                                int pct = (int) Math.min(100, done * 100 / total);
                                if (pct != last) {
                                    last = pct;
                                    final long d = done, tt = total;
                                    ui.post(() -> {
                                        bar.setProgress(pct);
                                        status.setText(String.format(Locale.FRANCE, a.t("Téléchargement : %d %%  ·  %.1f / %.1f Mo", "Downloading: %d %%  ·  %.1f / %.1f MB"),
                                                pct, d / 1048576.0, tt / 1048576.0));
                                    });
                                }
                            }
                        }
                        if (total > 0 && done != total) throw new Exception("coupé");
                        s.fsync(o);
                    }
                    int m = Build.VERSION.SDK_INT >= 31 ? PendingIntent.FLAG_MUTABLE : 0;
                    PendingIntent next = PendingIntent.getBroadcast(a, id, new Intent(a, Installe.class).setAction(Installe.RESULT),
                            PendingIntent.FLAG_UPDATE_CURRENT | m);
                    ui.post(() -> {
                        bar.setProgress(100);
                        status.setText(a.t("Installation…", "Installing…"));
                    });
                    s.commit(next.getIntentSender());
                }
            } catch (Exception e) {
                if (id >= 0) try { pi.abandonSession(id); } catch (Exception ignore) { }
                failed(a.t("Le téléchargement a échoué. Vérifie ta connexion, puis réessaie.", "Download failed. Check your connection, then try again."));
            } finally {
                if (c != null) c.disconnect();
            }
        }).start();
    }
}
