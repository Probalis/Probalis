package online.probalis.app;

import android.app.Notification;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageInstaller;
import android.os.Build;
import android.util.Log;

/**
 * Suite d'une mise à jour (29/12/2026) :
 * - RESULT : réponse d'Android pendant l'installation (il demande parfois une confirmation, ou refuse) ;
 * - MY_PACKAGE_REPLACED : la nouvelle version est installée, une notification le dit (« Touche pour ouvrir »).
 */
public class Installe extends BroadcastReceiver {
    static final String RESULT = "online.probalis.app.INSTALL_RESULT";

    @Override
    @SuppressWarnings("deprecation")
    public void onReceive(Context c, Intent i) {
        boolean fr = !"en".equals(java.util.Locale.getDefault().getLanguage());
        if (Intent.ACTION_MY_PACKAGE_REPLACED.equals(i.getAction())) {
            String name = c.getString(R.string.app_name);
            Messaging.channel(c);
            Intent open = new Intent(c, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            PendingIntent pi = PendingIntent.getActivity(c, 0, open, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
            Notification.Builder b = Build.VERSION.SDK_INT >= 26 ? new Notification.Builder(c, Messaging.CANAL) : new Notification.Builder(c);
            String text = fr ? name + " est prêt en version " + MainActivity.versionName(c) + ". Touche pour ouvrir."
                    : name + " is ready in version " + MainActivity.versionName(c) + ". Tap to open.";
            b.setSmallIcon(R.drawable.badge_96).setColor(0xFF22C55E)
                    .setContentTitle(fr ? "Mise à jour installée" : "Update installed")
                    .setContentText(text).setStyle(new Notification.BigTextStyle().bigText(text))
                    .setAutoCancel(true).setContentIntent(pi);
            try {
                c.getSystemService(NotificationManager.class).notify("maj", 1, b.build());
            } catch (SecurityException ignore) { }
            return;
        }
        if (!RESULT.equals(i.getAction())) return;
        int st = i.getIntExtra(PackageInstaller.EXTRA_STATUS, PackageInstaller.STATUS_FAILURE);
        if (st == PackageInstaller.STATUS_PENDING_USER_ACTION) {
            Intent q = i.getParcelableExtra(Intent.EXTRA_INTENT);
            if (q != null) c.startActivity(q.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            return;
        }
        if (st == PackageInstaller.STATUS_SUCCESS) return;
        Log.e(MainActivity.TAG, "installation " + st + " " + i.getStringExtra(PackageInstaller.EXTRA_STATUS_MESSAGE));
        String msg = st == PackageInstaller.STATUS_FAILURE_ABORTED ? (fr ? "Installation annulée." : "Installation cancelled.")
                : st == PackageInstaller.STATUS_FAILURE_STORAGE ? (fr ? "Il n'y a pas assez de place sur le téléphone." : "Not enough space on the phone.")
                : (fr ? "Android a refusé la mise à jour." : "Android refused the update.");
        MainActivity a = MainActivity.open.get();
        if (a != null && a.maj != null) a.maj.failed(msg);
    }
}
