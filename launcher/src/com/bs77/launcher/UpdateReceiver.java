package com.bs77.launcher;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageInstaller;

/** Hears back from Android's installer while BS77 updates itself. */
public class UpdateReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context c, Intent i) {
        int status = i.getIntExtra(PackageInstaller.EXTRA_STATUS, -1);
        if (status == PackageInstaller.STATUS_PENDING_USER_ACTION) {
            // Android asks the person to confirm the install
            Intent ask = i.getParcelableExtra(Intent.EXTRA_INTENT);
            if (ask != null) {
                ask.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                c.startActivity(ask);
            }
        } else if (status != PackageInstaller.STATUS_SUCCESS) {
            MainActivity m = MainActivity.front;
            if (m != null) {
                String msg = status == PackageInstaller.STATUS_FAILURE_CONFLICT
                        ? "This copy was built with a different key. Update by running setup.py on your computer."
                        : status == PackageInstaller.STATUS_FAILURE_ABORTED
                        ? "Update cancelled."
                        : "The update could not be installed.";
                m.updateFail(msg);
            }
        }
    }
}
