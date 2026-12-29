package online.probalis.app;

import android.app.NotificationManager;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

import org.json.JSONObject;

import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Map;

/**
 * « Couper ce match » touché sur une alerte : plus aucune alerte de ce match sur ce téléphone. La fonction « alerts »
 * reconnaît le téléphone à son abonnement (fcm:<jeton>), comme pour le site. Sans réseau, une notification le dit.
 */
public class Mute extends BroadcastReceiver {
    @Override
    public void onReceive(Context c, Intent i) {
        PendingResult done = goAsync();
        String m = i.getStringExtra("m"), tag = i.getStringExtra("tag");
        boolean en = "en".equals(i.getStringExtra("lang"));
        new Thread(() -> {
            boolean ok = false;
            try {
                String token = MainActivity.prefs(c).getString("token", "");
                if (!token.isEmpty() && m != null) {
                    HttpURLConnection h = (HttpURLConnection) new URL(c.getString(R.string.alerts_url)).openConnection();
                    h.setConnectTimeout(8000);
                    h.setReadTimeout(8000);
                    h.setRequestMethod("POST");
                    h.setDoOutput(true);
                    h.setRequestProperty("Content-Type", "application/json");
                    byte[] body = new JSONObject().put("action", "mute").put("endpoint", "fcm:" + token).put("m", m)
                            .toString().getBytes(StandardCharsets.UTF_8);
                    try (OutputStream o = h.getOutputStream()) { o.write(body); }
                    ok = h.getResponseCode() / 100 == 2;
                    h.disconnect();
                }
            } catch (Exception ignore) { }
            NotificationManager nm = c.getSystemService(NotificationManager.class);
            if (tag != null) nm.cancel(tag, 1);
            if (!ok) {
                Map<String, String> d = new HashMap<>();
                d.put("title", en ? "Alerts not muted" : "Alertes pas coupées");
                d.put("body", en ? "No connection. Try again from the match page." : "Pas de connexion. Réessaie depuis la fiche du match.");
                d.put("tag", "mute-" + (m == null ? "x" : m.replaceAll("[^A-Za-z0-9_-]", "")));
                d.put("url", "/");
                Messaging.show(c, d);
            }
            done.finish();
        }).start();
    }
}
