package com.bs77.launcher;

import android.accessibilityservice.AccessibilityService;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.PixelFormat;
import android.net.Uri;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.provider.Settings;
import android.view.Gravity;
import android.view.WindowManager;
import android.widget.FrameLayout;
import android.widget.TextView;
import android.view.accessibility.AccessibilityEvent;
import android.view.accessibility.AccessibilityNodeInfo;

import java.util.ArrayList;
import java.util.List;

/**
 * Presses "Clear cache" on an app's Android storage page, but only when the home screen asked for it
 * in the last few seconds. It is limited to the Android settings app (see res/xml/a11y.xml) and
 * does nothing at any other time.
 */
public class ClearCacheService extends AccessibilityService {
    static volatile boolean running = false;
    private static volatile ClearCacheService inst;
    private static volatile String note;

    private final Handler h = new Handler(Looper.getMainLooper());
    private boolean armed = false;
    private long armedAt, until, stageAt;
    private int stage;
    private String pkg;
    private final ArrayList<String> queue = new ArrayList<String>();
    private boolean batch;
    private int done, total;
    private FrameLayout cover;

    /** Clears the cache of every listed app one after another, hidden behind a plain cover screen. */
    static boolean arm(java.util.List<String> pkgs) {
        final ClearCacheService s = inst;
        if (s == null || pkgs.isEmpty()) return false;
        final ArrayList<String> l = new ArrayList<String>(pkgs);
        s.h.post(new Runnable() {
            public void run() { s.startBatch(l); }
        });
        return true;
    }

    private void startBatch(ArrayList<String> l) {
        queue.clear();
        queue.addAll(l);
        batch = true;
        done = 0;
        total = l.size();
        showCover();
        next();
    }

    private void next() {
        if (queue.isEmpty()) { endBatch(); return; }
        pkg = queue.remove(0);
        try {
            startActivity(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:" + pkg)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
        } catch (Exception e) { h.postDelayed(new Runnable() { public void run() { next(); } }, 100); return; }
        begin();
    }

    private void endBatch() {
        batch = false;
        hideCover();
        note = done == 0 ? "Nothing needed clearing" : "Cleared " + done + " of " + total + " apps";
        performGlobalAction(GLOBAL_ACTION_HOME);
    }

    private void showCover() {
        if (cover != null) return;
        try {
            FrameLayout f = new FrameLayout(this);
            f.setBackgroundColor(Color.rgb(5, 7, 12));
            TextView t = new TextView(this);
            t.setText("Tidying up your games\u2026");
            t.setTextColor(Color.WHITE);
            t.setTextSize(28);
            t.setGravity(Gravity.CENTER);
            f.addView(t, new FrameLayout.LayoutParams(-1, -1));
            WindowManager.LayoutParams lp = new WindowManager.LayoutParams(-1, -1,
                WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY,
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE | WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE | WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
                PixelFormat.OPAQUE);
            ((WindowManager) getSystemService(WINDOW_SERVICE)).addView(f, lp);
            cover = f;
        } catch (Exception e) { cover = null; }
    }

    private void hideCover() {
        if (cover == null) return;
        try { ((WindowManager) getSystemService(WINDOW_SERVICE)).removeView(cover); } catch (Exception e) { /* ignore */ }
        cover = null;
    }

    /** Asks the service to clear the cache once the storage page for pkg is on screen. */
    static boolean arm(String p) {
        final ClearCacheService s = inst;
        if (s == null) return false;
        s.h.post(new Runnable() {
            public void run() { s.begin(); }
        });
        return true;
    }

    static String takeNote() {
        String n = note;
        note = null;
        return n;
    }

    private void begin() {
        armed = true;
        stage = 0;
        armedAt = SystemClock.uptimeMillis();
        until = armedAt + 14000;
        h.removeCallbacks(poll);
        h.postDelayed(poll, batch ? 1500 : 500);
    }

    private void finish(String msg) {
        armed = false;
        h.removeCallbacks(poll);
        if (batch) {
            if (msg.startsWith("Cache cleared")) done++;
            performGlobalAction(GLOBAL_ACTION_HOME);
            h.postDelayed(new Runnable() { public void run() { next(); } }, 500);
            return;
        }
        note = msg;
        performGlobalAction(GLOBAL_ACTION_HOME);
    }

    private final Runnable poll = new Runnable() {
        public void run() {
            if (!armed) return;
            long now = SystemClock.uptimeMillis();
            if (now > until) { finish("Could not clear the cache"); return; }
            AccessibilityNodeInfo root = getRootInActiveWindow();
            if (root != null && root.getPackageName() != null) {
                String p = root.getPackageName().toString();
                if (p.equals("com.android.tv.settings") || p.equals("com.android.settings")) {
                    if (stage == 0) {
                        AccessibilityNodeInfo t = find(root, "Clear cache");
                        if (t != null) {
                            if (t.isEnabled()) {
                                t.performAction(AccessibilityNodeInfo.ACTION_CLICK);
                                stage = 1;
                                stageAt = now;
                            } else if (now > armedAt + (batch ? 3000 : 4500)) {
                                finish("The cache is already empty");
                                return;
                            }
                        }
                    } else if (stage == 1 && now > stageAt + 700) {
                        // Some versions ask to confirm.
                        AccessibilityNodeInfo ok = find(root, "OK");
                        if (ok != null && ok.isEnabled()) ok.performAction(AccessibilityNodeInfo.ACTION_CLICK);
                        stage = 2;
                        stageAt = now;
                    } else if (stage == 2 && now > stageAt + 700) {
                        finish("Cache cleared");
                        return;
                    }
                }
            }
            h.postDelayed(this, 300);
        }
    };

    /** The row or button whose label is exactly text, or the nearest clickable parent of it. */
    private static AccessibilityNodeInfo find(AccessibilityNodeInfo root, String text) {
        List<AccessibilityNodeInfo> l = root.findAccessibilityNodeInfosByText(text);
        if (l == null) return null;
        for (AccessibilityNodeInfo n : l) {
            CharSequence c = n.getText();
            if (c == null || !text.equalsIgnoreCase(c.toString().trim())) continue;
            AccessibilityNodeInfo x = n;
            while (x != null && !x.isClickable()) x = x.getParent();
            return x != null ? x : n;
        }
        return null;
    }

    @Override
    protected void onServiceConnected() {
        super.onServiceConnected();
        inst = this;
        running = true;
    }

    @Override
    public boolean onUnbind(android.content.Intent i) {
        running = false;
        inst = null;
        armed = false;
        batch = false;
        hideCover();
        return super.onUnbind(i);
    }

    @Override
    public void onAccessibilityEvent(AccessibilityEvent e) { /* work is driven by the poll above */ }

    /** The remote's Profile button is eaten by Android before any app sees it; this sees it first. */
    @Override
    protected boolean onKeyEvent(android.view.KeyEvent ev) {
        if (ev.getKeyCode() != android.view.KeyEvent.KEYCODE_PROFILE_SWITCH) return false;
        MainActivity m = MainActivity.front;
        if (m == null) return false;
        if (ev.getAction() == android.view.KeyEvent.ACTION_DOWN && ev.getRepeatCount() == 0) m.profileKey();
        return true;
    }

    @Override
    public void onInterrupt() { }
}
