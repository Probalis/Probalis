package online.probalis.app;

import android.content.ComponentName;
import android.content.Context;
import android.content.pm.PackageManager;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.InputStream;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;

/**
 * Icônes de fête (30/12/2026) : bonnet du Père Noël en décembre, toile d'araignée à Halloween…
 * Le calendrier (res/raw/fetes.json) et les icônes (mipmap/ic_fete_*) viennent de brand/fetes.py.
 *
 * L'icône de l'écran d'accueil change en passant d'une « entrée » de l'appli à une autre (activity-alias du
 * manifeste) : .StartActivity pour l'icône normale, .Fete_noel, .Fete_halloween… pour les fêtes. Une seule est
 * allumée à la fois. Le changement se fait quand l'appli passe en arrière-plan ou qu'une notification arrive,
 * jamais pendant qu'on s'en sert.
 */
final class Fete {
    static final String[] KEYS = {"noel", "nouvel_an", "halloween", "paques", "aid", "saint_valentin"};
    private static final String PKG = Fete.class.getPackage().getName();

    private Fete() {}

    /** La fête du jour (« noel »…), ou null. */
    static String today(Context c) {
        try (InputStream in = c.getResources().openRawResource(R.raw.fetes)) {
            byte[] buf = new byte[in.available()];
            int n = 0;
            while (n < buf.length) { int r = in.read(buf, n, buf.length - n); if (r < 0) break; n += r; }
            JSONArray cal = new JSONArray(new String(buf, 0, n, "UTF-8"));
            String day = new SimpleDateFormat("yyyy-MM-dd", Locale.US).format(new Date());
            String best = null;
            int rank = KEYS.length;
            for (int i = 0; i < cal.length(); i++) {
                JSONObject p = cal.getJSONObject(i);
                if (day.compareTo(p.getString("du")) < 0 || day.compareTo(p.getString("au")) > 0) continue;
                int k = indexOf(p.getString("fete"));
                if (k >= 0 && k < rank) { rank = k; best = KEYS[k]; }
            }
            return best;
        } catch (Exception e) {
            return null;
        }
    }

    /** L'icône à montrer dans l'appli (écran d'ouverture, page « Pas de connexion »). */
    static int icon(Context c) {
        String f = today(c);
        if (f != null) {
            int id = c.getResources().getIdentifier("ic_fete_" + f, "mipmap", c.getPackageName());
            if (id != 0) return id;
        }
        return R.mipmap.ic_launcher;
    }

    /** Allume l'entrée de la fête du jour (ou l'entrée normale) et éteint les autres. */
    static void apply(Context c) {
        try {
            String f = today(c);
            String want = f == null ? "StartActivity" : "Fete_" + f;
            PackageManager pm = c.getPackageManager();
            ComponentName on = new ComponentName(c.getPackageName(), PKG + "." + want);
            if (!enabled(pm, on, want.equals("StartActivity"))) {
                // D'abord allumer la nouvelle, pour qu'il y ait toujours une icône
                pm.setComponentEnabledSetting(on, PackageManager.COMPONENT_ENABLED_STATE_ENABLED, PackageManager.DONT_KILL_APP);
            }
            String[] all = new String[KEYS.length + 1];
            all[0] = "StartActivity";
            for (int i = 0; i < KEYS.length; i++) all[i + 1] = "Fete_" + KEYS[i];
            for (String a : all) {
                if (a.equals(want)) continue;
                ComponentName off = new ComponentName(c.getPackageName(), PKG + "." + a);
                if (enabled(pm, off, a.equals("StartActivity"))) {
                    pm.setComponentEnabledSetting(off, PackageManager.COMPONENT_ENABLED_STATE_DISABLED, PackageManager.DONT_KILL_APP);
                }
            }
        } catch (Exception ignored) {
            // Pas grave : l'icône reste comme elle est
        }
    }

    private static boolean enabled(PackageManager pm, ComponentName cn, boolean byDefault) {
        int s = pm.getComponentEnabledSetting(cn);
        if (s == PackageManager.COMPONENT_ENABLED_STATE_DEFAULT) return byDefault;
        return s == PackageManager.COMPONENT_ENABLED_STATE_ENABLED;
    }

    private static int indexOf(String k) {
        for (int i = 0; i < KEYS.length; i++) if (KEYS[i].equals(k)) return i;
        return -1;
    }
}
