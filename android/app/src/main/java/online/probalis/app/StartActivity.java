package online.probalis.app;

import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageInfo;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.Window;
import android.widget.Button;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;

import androidx.core.content.FileProvider;

import com.google.androidbrowserhelper.trusted.LauncherActivity;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.Locale;

/**
 * Écran de démarrage de l'appli Android (28/12/2026).
 * À chaque ouverture, il lit https://probalis.online/app-version.json. Si une version plus récente est publiée,
 * l'appli se met à jour avant de s'ouvrir : téléchargement de la nouvelle APK avec une barre de progression, puis
 * installation (Android propose ensuite « Ouvrir »). Sinon, ou sans réseau, il ouvre tout de suite Probalis
 * (LauncherActivity : plein écran, sans barre d'adresse).
 */
public class StartActivity extends Activity {
    private static final String SITE = "https://probalis.online";
    private static final int BG = 0xFF0F1113;

    private final Handler ui = new Handler(Looper.getMainLooper());
    private final boolean fr = !"en".equals(Locale.getDefault().getLanguage());
    private LinearLayout box;
    private TextView title, text, status;
    private ProgressBar bar;
    private Button action;
    private String apkUrl;
    private File apkFile;
    private boolean waitingPermission, opened;

    private String t(String f, String e) { return fr ? f : e; }
    private int dp(float v) { return (int) TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v, getResources().getDisplayMetrics()); }

    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        Window w = getWindow();
        w.setStatusBarColor(BG);
        w.setNavigationBarColor(BG);
        buildUi();
        new Thread(this::check).start();
    }

    private void buildUi() {
        box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setGravity(Gravity.CENTER);
        box.setBackgroundColor(BG);
        box.setPadding(dp(28), dp(28), dp(28), dp(28));

        ImageView logo = new ImageView(this);
        logo.setImageResource(R.mipmap.ic_launcher);
        box.addView(logo, new LinearLayout.LayoutParams(dp(88), dp(88)));

        title = label(22, true, Color.WHITE);
        text = label(15, false, 0xFFB8C0CC);
        status = label(13, false, 0xFFB8C0CC);
        bar = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        bar.setIndeterminate(true);
        bar.setMax(100);
        action = new Button(this);
        action.setAllCaps(false);
        action.setTextSize(16);
        action.setTypeface(Typeface.DEFAULT_BOLD);
        action.setTextColor(BG);
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(Color.WHITE);
        bg.setCornerRadius(dp(14));
        action.setBackground(bg);
        action.setOnClickListener(v -> onAction());

        LinearLayout.LayoutParams wide = new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        wide.topMargin = dp(14);
        box.addView(title, wide);
        box.addView(text, new LinearLayout.LayoutParams(wide));
        LinearLayout.LayoutParams barLp = new LinearLayout.LayoutParams(dp(160), LinearLayout.LayoutParams.WRAP_CONTENT);
        barLp.topMargin = dp(26);
        box.addView(bar, barLp);
        box.addView(status, new LinearLayout.LayoutParams(wide));
        LinearLayout.LayoutParams btn = new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, dp(54));
        btn.topMargin = dp(26);
        box.addView(action, btn);
        title.setVisibility(View.GONE);
        text.setVisibility(View.GONE);
        action.setVisibility(View.GONE);
        setContentView(box);
    }

    private TextView label(int sp, boolean bold, int color) {
        TextView v = new TextView(this);
        v.setTextSize(sp);
        v.setTextColor(color);
        v.setGravity(Gravity.CENTER);
        v.setLineSpacing(0, 1.2f);
        if (bold) v.setTypeface(Typeface.DEFAULT_BOLD);
        return v;
    }

    private long myCode() {
        try {
            PackageInfo p = getPackageManager().getPackageInfo(getPackageName(), 0);
            return Build.VERSION.SDK_INT >= 28 ? p.getLongVersionCode() : p.versionCode;
        } catch (Exception e) {
            return Long.MAX_VALUE;
        }
    }

    private void check() {
        // Probalis Office (appli de l'administrateur) : pas de mise à jour par le site, on ouvre tout de suite
        String vurl = getString(R.string.version_url);
        if (vurl == null || vurl.isEmpty()) { open(); return; }
        try {
            HttpURLConnection c = (HttpURLConnection) new URL(vurl + "?t=" + System.currentTimeMillis()).openConnection();
            c.setConnectTimeout(3500);
            c.setReadTimeout(3500);
            c.setUseCaches(false);
            if (c.getResponseCode() != 200) { open(); return; }
            ByteArrayOutputStream buf = new ByteArrayOutputStream();
            try (InputStream in = c.getInputStream()) {
                byte[] b = new byte[4096];
                int n;
                while ((n = in.read(b)) > 0) buf.write(b, 0, n);
            }
            JSONObject v = new JSONObject(buf.toString("UTF-8"));
            String apk = v.optString("apk", "");
            if (v.optLong("code", 0) > myCode() && !apk.isEmpty()) {
                apkUrl = apk.startsWith("http") ? apk : SITE + apk;
                ui.post(() -> showUpdate(v));
            } else open();
        } catch (Exception e) {
            open();  // pas de réseau : on ouvre quand même (la page dira s'il n'y a pas de connexion)
        }
    }

    private void open() {
        ui.post(() -> {
            if (opened) return;
            opened = true;
            Intent i = new Intent(this, LauncherActivity.class);
            // Indispensable (28/12/2026) : sans NEW_TASK, LauncherActivity se relance elle-même dans une nouvelle tâche,
            // la 2e copie se croit « déjà ouverte » et se ferme : l'appli s'ouvrait puis se refermait aussitôt.
            i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            if (getIntent() != null && getIntent().getData() != null) i.setData(getIntent().getData());
            startActivity(i);
            overridePendingTransition(0, 0);
            finish();
        });
    }

    private void showUpdate(JSONObject v) {
        title.setText(t("Nouvelle version " + v.optString("name"), "New version " + v.optString("name")));
        StringBuilder sb = new StringBuilder(t("Mets l'appli à jour pour continuer.", "Update the app to continue."));
        JSONArray notes = v.optJSONArray(fr ? "notes_fr" : "notes_en");
        if (notes != null) for (int k = 0; k < Math.min(notes.length(), 4); k++) sb.append("\n• ").append(notes.optString(k));
        text.setText(sb.toString());
        title.setVisibility(View.VISIBLE);
        text.setVisibility(View.VISIBLE);
        bar.setVisibility(View.GONE);
        long size = v.optLong("size", 0);
        status.setText(size > 0 ? String.format(Locale.FRANCE, "%.1f Mo", size / 1048576.0) : "");
        action.setText(t("Mettre à jour", "Update"));
        action.setVisibility(View.VISIBLE);
    }

    private void onAction() {
        if (apkFile != null && apkFile.exists()) { install(); return; }
        // Android 8 et plus : il faut autoriser Probalis à installer sa mise à jour (une seule fois)
        if (Build.VERSION.SDK_INT >= 26 && !getPackageManager().canRequestPackageInstalls()) {
            waitingPermission = true;
            status.setText(t("Autorise Probalis à installer sa mise à jour, puis reviens ici.",
                    "Allow Probalis to install its update, then come back here."));
            startActivity(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:" + getPackageName())));
            return;
        }
        download();
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (waitingPermission && Build.VERSION.SDK_INT >= 26 && getPackageManager().canRequestPackageInstalls()) {
            waitingPermission = false;
            download();
        }
    }

    private void download() {
        action.setEnabled(false);
        action.setText(t("Téléchargement…", "Downloading…"));
        bar.setVisibility(View.VISIBLE);
        bar.setIndeterminate(false);
        bar.setProgress(0);
        new Thread(() -> {
            File dir = new File(getCacheDir(), "update");
            File out = new File(dir, "probalis.apk");
            try {
                dir.mkdirs();
                HttpURLConnection c = (HttpURLConnection) new URL(apkUrl + "?t=" + System.currentTimeMillis()).openConnection();
                c.setConnectTimeout(10000);
                c.setReadTimeout(20000);
                long total = c.getContentLengthLong();
                long done = 0;
                try (InputStream in = c.getInputStream(); OutputStream o = new FileOutputStream(out)) {
                    byte[] b = new byte[16384];
                    int n, last = -1;
                    while ((n = in.read(b)) > 0) {
                        o.write(b, 0, n);
                        done += n;
                        if (total > 0) {
                            int pct = (int) (done * 100 / total);
                            if (pct != last) {
                                last = pct;
                                final long d = done;
                                ui.post(() -> {
                                    bar.setProgress(pct);
                                    status.setText(String.format(Locale.FRANCE, "%d %%  ·  %.1f / %.1f Mo", pct, d / 1048576.0, total / 1048576.0));
                                });
                            }
                        }
                    }
                }
                apkFile = out;
                ui.post(() -> {
                    bar.setProgress(100);
                    status.setText(t("Téléchargement terminé.", "Download complete."));
                    action.setEnabled(true);
                    action.setText(t("Installer et redémarrer", "Install and restart"));
                    install();
                });
            } catch (Exception e) {
                out.delete();
                ui.post(() -> {
                    bar.setVisibility(View.GONE);
                    status.setText(t("Le téléchargement a échoué. Vérifie ta connexion.", "Download failed. Check your connection."));
                    action.setEnabled(true);
                    action.setText(t("Réessayer", "Try again"));
                });
            }
        }).start();
    }

    private void install() {
        Uri uri = FileProvider.getUriForFile(this, getPackageName() + ".fileprovider", apkFile);
        Intent i = new Intent(Intent.ACTION_VIEW);
        i.setDataAndType(uri, "application/vnd.android.package-archive");
        i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_ACTIVITY_NEW_TASK);
        try {
            startActivity(i);
        } catch (Exception e) {
            status.setText(t("Installation impossible sur ce téléphone.", "Can't install on this phone."));
        }
    }
}
