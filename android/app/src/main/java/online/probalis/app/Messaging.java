package online.probalis.app;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.os.Build;

import com.google.firebase.FirebaseApp;
import com.google.firebase.messaging.FirebaseMessagingService;
import com.google.firebase.messaging.RemoteMessage;

import java.util.Map;

/**
 * Notifications de Probalis (29/12/2026), envoyées par le serveur à Firebase (supabase/functions/_shared/fcm.ts) :
 * alertes de match, récompenses, Premium, nouvelles… L'appli les montre elle-même, toujours avec le logo de Probalis
 * (le « P », comme Studio Allianz avec son œil), sans image à côté ; bouton « Couper ce match ».
 */
public class Messaging extends FirebaseMessagingService {
    static final String CANAL = "alertes";

    static boolean ready(Context c) {
        try {
            return !FirebaseApp.getApps(c).isEmpty();
        } catch (Throwable e) {
            return false;
        }
    }

    static void channel(Context c) {
        if (Build.VERSION.SDK_INT < 26) return;
        NotificationChannel ch = new NotificationChannel(CANAL, c.getString(R.string.canal), NotificationManager.IMPORTANCE_HIGH);
        ch.enableVibration(true);
        c.getSystemService(NotificationManager.class).createNotificationChannel(ch);
    }

    @Override
    public void onNewToken(String token) {
        // La page refait l'abonnement à la prochaine ouverture (Push.sync : jeton différent)
        MainActivity.prefs(this).edit().putString("token", token).apply();
    }

    @Override
    public void onMessageReceived(RemoteMessage m) {
        show(this, m.getData());
    }

    static void show(Context c, Map<String, String> d) {
        channel(c);
        String title = d.get("title"), body = d.get("body"), url = d.get("url"), tag = d.get("tag"), mute = d.get("mute");
        if (title == null || title.isEmpty()) title = c.getString(R.string.app_name);
        if (body == null) body = "";
        if (tag == null || !tag.matches("[A-Za-z0-9_.:-]{1,64}")) tag = "probalis-" + System.currentTimeMillis();
        int req = tag.hashCode();

        Intent open = new Intent(c, MainActivity.class).putExtra("url", url == null ? "/" : url)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        PendingIntent pi = PendingIntent.getActivity(c, req, open, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);

        Notification.Builder b = Build.VERSION.SDK_INT >= 26 ? new Notification.Builder(c, CANAL) : new Notification.Builder(c);
        b.setSmallIcon(R.drawable.badge_96).setColor(0xFF22C55E)
                .setContentTitle(title).setContentText(body).setStyle(new Notification.BigTextStyle().bigText(body))
                .setAutoCancel(true).setContentIntent(pi).setWhen(System.currentTimeMillis()).setShowWhen(true);
        if (Build.VERSION.SDK_INT < 26) b.setPriority(Notification.PRIORITY_HIGH).setDefaults(Notification.DEFAULT_ALL);

        String muteTitle = d.get("mute_title");
        if (mute != null && !mute.isEmpty() && muteTitle != null && !muteTitle.isEmpty()) {
            Intent mi = new Intent(c, Mute.class).putExtra("m", mute).putExtra("tag", tag).putExtra("lang", d.get("lang"));
            PendingIntent mp = PendingIntent.getBroadcast(c, req + 1, mi, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
            b.addAction(new Notification.Action.Builder(null, muteTitle, mp).build());
        }
        try {
            c.getSystemService(NotificationManager.class).notify(tag, 1, b.build());
        } catch (SecurityException ignore) { }  // notifications refusées par le téléphone
    }
}
