package org.maplos.clock;

import android.app.Notification;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.media.Ringtone;
import android.media.RingtoneManager;
import android.net.Uri;
import android.os.Vibrator;

/** Fires scheduled mapl clock alarms with system alarm ringtone, vibration, and notification. */
public class MaplAlarmReceiver extends BroadcastReceiver {
    public static Ringtone activeRingtone;

    @Override
    public void onReceive(Context context, Intent intent) {
        String label = intent.getStringExtra("label");
        if (label == null || label.isEmpty()) label = "mapl clock alarm";

        try {
            Uri uri = RingtoneManager.getDefaultUri(RingtoneManager.TYPE_ALARM);
            if (uri == null) uri = RingtoneManager.getDefaultUri(RingtoneManager.TYPE_NOTIFICATION);
            if (uri != null) {
                stopRingtone();
                activeRingtone = RingtoneManager.getRingtone(context, uri);
                if (activeRingtone != null) activeRingtone.play();
            }
        } catch (Exception ignored) {}

        try {
            Vibrator v = (Vibrator) context.getSystemService(Context.VIBRATOR_SERVICE);
            if (v != null && v.hasVibrator()) v.vibrate(new long[]{0, 400, 250, 400, 250, 400}, -1);
        } catch (Exception ignored) {}

        Intent open = new Intent(context, MaplClockActivity.class);
        open.putExtra("alarm_ringing", true);
        open.putExtra("alarm_label", label);
        open.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        PendingIntent pi = PendingIntent.getActivity(context, 0, open, PendingIntent.FLAG_UPDATE_CURRENT);

        Notification notif = new Notification.Builder(context)
                .setContentTitle("mapl clock")
                .setContentText(label + " — tap to dismiss")
                .setSmallIcon(android.R.drawable.ic_lock_idle_alarm)
                .setContentIntent(pi)
                .setAutoCancel(true)
                .build();
        NotificationManager nm = (NotificationManager) context.getSystemService(Context.NOTIFICATION_SERVICE);
        if (nm != null) nm.notify(4201, notif);
    }

    public static void stopRingtone() {
        if (activeRingtone != null) {
            try { activeRingtone.stop(); } catch (Exception ignored) {}
            activeRingtone = null;
        }
    }
}
