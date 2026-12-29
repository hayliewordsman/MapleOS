package org.mapl.localtalk;

import android.app.*;
import android.content.*;
import android.database.DatabaseUtils;

/** No message content or contact details on the lock screen. */
final class Alerts {
    private static final int ID = 41752;

    static synchronized void update(Store store, boolean incoming) {
        Context context = store.context;
        NotificationManager manager = (NotificationManager) context.getSystemService(Context.NOTIFICATION_SERVICE);
        long count = DatabaseUtils.longForQuery(store.db,
                "SELECT count(*) FROM msg WHERE mine=0 AND state=1",null);
        if (count == 0 || !store.prefs.getBoolean("alerts",true)) {
            manager.cancel(ID);
            return;
        }
        Intent home = new Intent(context,Main.class).setAction("org.mapl.localtalk.UNREAD");
        PendingIntent open = PendingIntent.getActivity(context,ID,home,PendingIntent.FLAG_UPDATE_CURRENT);
        Notification.Builder builder = new Notification.Builder(context)
                .setSmallIcon(R.drawable.localtalk)
                .setContentTitle("localtalk for inmates")
                .setContentText(count + (count == 1 ? " unread message" : " unread messages"))
                .setContentIntent(open).setAutoCancel(true);
        if (incoming) builder.setDefaults(Notification.DEFAULT_SOUND | Notification.DEFAULT_LIGHTS);
        manager.notify(ID,builder.build());
    }
}
