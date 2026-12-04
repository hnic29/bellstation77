package com.bs77.launcher;

import android.app.Activity;
import android.app.ActivityManager;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.IntentFilter;
import android.content.Intent;
import android.app.PendingIntent;
import android.content.pm.PackageInstaller;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.graphics.Color;
import android.net.Uri;
import android.hardware.BatteryState;
import android.os.Build;
import android.os.Bundle;
import android.view.InputDevice;
import android.provider.Settings;
import android.view.View;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/**
 * BS77 home screen. A full-screen WebView showing the bundled interface.
 * Every page request is answered from the app's own assets; nothing is loaded from the network.
 */
public class MainActivity extends Activity {
    private static final String HOST = "bs77.local";
    static volatile MainActivity front;
    /** Where releases are published. Update checks and downloads only ever talk to this repository. */
    static final String REPO = "hnic29/bellstation77";

    void updateFail(final String m) { runOnUiThread(() -> js("window.onUpdateFail&&onUpdateFail(" + JSONObject.quote(m) + ")")); }

    void profileKey() { runOnUiThread(() -> js("window.onBoxProfile&&onBoxProfile()")); }

    private WebView web;
    private boolean slept = false;
    private final BroadcastReceiver screen = new BroadcastReceiver() {
        @Override
        public void onReceive(Context c, Intent i) {
            if (Intent.ACTION_SCREEN_OFF.equals(i.getAction())) slept = true;
        }
    };

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_FULLSCREEN);
        web = new WebView(this);
        web.setBackgroundColor(Color.BLACK);
        setContentView(web);
        hideBars();

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setSupportZoom(false);
        s.setUseWideViewPort(true);
        s.setLoadWithOverviewMode(true);
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);
        web.setVerticalScrollBarEnabled(false);
        web.setHorizontalScrollBarEnabled(false);

        web.setWebViewClient(new WebViewClient() {
            @Override
            public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest req) {
                Uri u = req.getUrl();
                if (HOST.equals(u.getHost())) {
                    String p = u.getPath();
                    if (p == null || p.equals("/")) p = "/index.html";
                    p = p.substring(1);
                    if (!p.contains("..")) {
                        try {
                            InputStream in = getAssets().open(p);
                            return new WebResourceResponse(mime(p), p.endsWith(".html") || p.endsWith(".js") || p.endsWith(".css") ? "utf-8" : null, in);
                        } catch (IOException e) {
                            // fall through to 404
                        }
                    }
                    return new WebResourceResponse("text/plain", "utf-8", 404, "Not Found", new HashMap<String, String>(), new ByteArrayInputStream(new byte[0]));
                }
                // Anything that is not the bundled interface is refused.
                return new WebResourceResponse("text/plain", "utf-8", 403, "Blocked", new HashMap<String, String>(), new ByteArrayInputStream(new byte[0]));
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest req) {
                return !HOST.equals(req.getUrl().getHost());
            }
        });
        web.addJavascriptInterface(new Bridge(), "BS77");
        web.loadUrl("https://" + HOST + "/index.html");
        web.requestFocus();
        registerReceiver(screen, new IntentFilter(Intent.ACTION_SCREEN_OFF));
    }

    @Override
    protected void onDestroy() {
        try { unregisterReceiver(screen); } catch (Exception e) { /* ignore */ }
        super.onDestroy();
    }

    private static String mime(String p) {
        if (p.endsWith(".html")) return "text/html";
        if (p.endsWith(".js")) return "application/javascript";
        if (p.endsWith(".css")) return "text/css";
        if (p.endsWith(".jpg")) return "image/jpeg";
        if (p.endsWith(".png")) return "image/png";
        if (p.endsWith(".webp")) return "image/webp";
        if (p.endsWith(".svg")) return "image/svg+xml";
        if (p.endsWith(".woff2")) return "font/woff2";
        return "application/octet-stream";
    }

    private void hideBars() {
        getWindow().getDecorView().setSystemUiVisibility(
                View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                        | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                        | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
    }

    private void js(String code) {
        if (web != null) web.evaluateJavascript(code, null);
    }

    /** The cloud app the launcher last opened and that may still be in front; null once home. */
    private String running;
    private boolean homePress;

    @Override
    protected void onResume() {
        super.onResume();
        if (!homePress) running = null; // came back by Back or an app exit, not by the Home button
        homePress = false;
        front = this;
        hideBars();
        web.onResume();
        web.requestFocus();
        js("window.onBoxResume&&onBoxResume()");
        String n = ClearCacheService.takeNote();
        if (n != null) js("window.toast&&toast(" + JSONObject.quote(n) + ")");
        if (slept) {
            slept = false;
            js("window.onBoxWake&&onBoxWake()");
        }
    }

    @Override
    protected void onPause() {
        if (front == this) front = null;
        web.onPause();
        super.onPause();
    }

    @Override
    protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        String pin = i == null ? null : i.getStringExtra("pin");
        if (pin != null) {
            // From tools/pin_game.py: "app|Game name|game id"
            js("window.onPinGame&&onPinGame(" + JSONObject.quote(pin) + ")");
            return;
        }
        String app = running == null ? "" : running;
        running = null;
        homePress = true;
        js("window.onBoxHome&&onBoxHome(" + JSONObject.quote(app) + ")");
    }

    /** Opens the tile menu from a held OK/A only. */
    @Override
    public boolean dispatchKeyEvent(android.view.KeyEvent ev) {
        int k = ev.getKeyCode();
        if (ev.getAction() == android.view.KeyEvent.ACTION_DOWN) {
            if ((k == android.view.KeyEvent.KEYCODE_DPAD_CENTER || k == android.view.KeyEvent.KEYCODE_ENTER
                    || k == android.view.KeyEvent.KEYCODE_BUTTON_A) && ev.getRepeatCount() == 1) {
                js("window.onBoxMenu&&onBoxMenu()");
            }
        }
        if (k == android.view.KeyEvent.KEYCODE_PROFILE_SWITCH) {
            if (ev.getAction() == android.view.KeyEvent.ACTION_DOWN && ev.getRepeatCount() == 0) {
                js("window.onBoxProfile&&onBoxProfile()");
            }
            return true;
        }
        return super.dispatchKeyEvent(ev);
    }

    @Override
    public void onBackPressed() {
        // Home screen: Back never leaves the launcher.
        js("window.onBoxBack&&onBoxBack()");
    }

    private final class Bridge {
        /** Every app the box can launch, as [{pkg,label}]. */
        @JavascriptInterface
        public String apps() {
            JSONArray out = new JSONArray();
            try {
                PackageManager pm = getPackageManager();
                Set<String> seen = new HashSet<String>();
                String[] cats = {Intent.CATEGORY_LEANBACK_LAUNCHER, Intent.CATEGORY_LAUNCHER};
                for (String c : cats) {
                    Intent q = new Intent(Intent.ACTION_MAIN).addCategory(c);
                    List<ResolveInfo> l = pm.queryIntentActivities(q, 0);
                    for (ResolveInfo r : l) {
                        String pkg = r.activityInfo.packageName;
                        if (!seen.add(pkg)) continue;
                        JSONObject o = new JSONObject();
                        o.put("pkg", pkg);
                        o.put("label", String.valueOf(r.loadLabel(pm)));
                        out.put(o);
                    }
                }
            } catch (Exception e) {
                // return what we have
            }
            return out.toString();
        }


        /** Paired game controllers as [{name,bat}] where bat is a percent, or -1 when the controller does not report it. */
        @JavascriptInterface
        public String pads() {
            JSONArray out = new JSONArray();
            try {
                for (int id : InputDevice.getDeviceIds()) {
                    InputDevice d = InputDevice.getDevice(id);
                    if (d == null || d.isVirtual()) continue;
                    // The box's own remote also reports gamepad/joystick sources, so a real
                    // controller must have the face buttons and an analog stick, and must not
                    // look like a remote, keypad or built-in input.
                    String nm = String.valueOf(d.getName()).toLowerCase();
                    if (nm.contains("remote") || nm.contains("virtual") || nm.contains("search")
                            || nm.contains("keypad") || nm.contains("cec") || nm.contains("keyboard")) continue;
                    int src = d.getSources();
                    boolean pad = (src & InputDevice.SOURCE_GAMEPAD) == InputDevice.SOURCE_GAMEPAD
                            || (src & InputDevice.SOURCE_JOYSTICK) == InputDevice.SOURCE_JOYSTICK;
                    if (!pad) continue;
                    boolean[] has = d.hasKeys(android.view.KeyEvent.KEYCODE_BUTTON_A, android.view.KeyEvent.KEYCODE_BUTTON_B,
                            android.view.KeyEvent.KEYCODE_BUTTON_X, android.view.KeyEvent.KEYCODE_BUTTON_Y);
                    boolean faces = true;
                    for (boolean h : has) faces &= h;
                    if (!faces || d.getMotionRange(android.view.MotionEvent.AXIS_X) == null) continue;
                    JSONObject o = new JSONObject();
                    o.put("name", d.getName());
                    o.put("bat", -1);
                    if (Build.VERSION.SDK_INT >= 31) {
                        BatteryState bs = d.getBatteryState();
                        if (bs != null && bs.isPresent()) {
                            float c = bs.getCapacity();
                            if (!Float.isNaN(c)) o.put("bat", Math.round(c * 100));
                        }
                    }
                    out.put(o);
                }
            } catch (Exception e) {
                // return what we have
            }
            return out.toString();
        }

        @JavascriptInterface
        public boolean launch(String pkg) {
            try {
                PackageManager pm = getPackageManager();
                Intent i = pm.getLeanbackLaunchIntentForPackage(pkg);
                if (i == null) i = pm.getLaunchIntentForPackage(pkg);
                if (i == null) return false;
                i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                final Intent go = i;
                final String started = pkg;
                runOnUiThread(new Runnable() {
                    public void run() {
                        running = started;
                        try { startActivity(go); } catch (Exception e) { /* ignore */ }
                    }
                });
                return true;
            } catch (Exception e) {
                return false;
            }
        }

        /** This copy's version number (the release number it matches). */
        @JavascriptInterface
        public int version() {
            try { return getPackageManager().getPackageInfo(getPackageName(), 0).versionCode; } catch (Exception e) { return 0; }
        }

        /** Asks GitHub for the newest release. Answer arrives in window.onUpdate as JSON: {cur, latest, name, notes, url} or {err}. */
        @JavascriptInterface
        public void checkUpdate() {
            new Thread(new Runnable() {
                public void run() {
                    String r;
                    try {
                        HttpURLConnection c = (HttpURLConnection) new URL("https://api.github.com/repos/" + REPO + "/releases/latest").openConnection();
                        c.setConnectTimeout(8000);
                        c.setReadTimeout(8000);
                        c.setRequestProperty("User-Agent", "BS77-launcher");
                        c.setRequestProperty("Accept", "application/vnd.github+json");
                        if (c.getResponseCode() != 200) throw new IOException("GitHub answered " + c.getResponseCode());
                        java.io.ByteArrayOutputStream bo = new java.io.ByteArrayOutputStream();
                        InputStream in = c.getInputStream();
                        byte[] buf = new byte[8192];
                        int n;
                        while ((n = in.read(buf)) > 0) bo.write(buf, 0, n);
                        in.close();
                        JSONObject j = new JSONObject(bo.toString("UTF-8"));
                        String tag = j.optString("tag_name", "");
                        int latest = Integer.parseInt(tag.replaceAll("[^0-9]", ""));
                        String url = "";
                        JSONArray as = j.optJSONArray("assets");
                        for (int k = 0; as != null && k < as.length(); k++) {
                            JSONObject a = as.getJSONObject(k);
                            if (a.optString("name", "").endsWith(".apk")) { url = a.optString("browser_download_url", ""); break; }
                        }
                        JSONObject o = new JSONObject();
                        o.put("cur", version());
                        o.put("latest", latest);
                        o.put("name", j.optString("name", tag));
                        o.put("notes", j.optString("body", ""));
                        o.put("url", url);
                        r = o.toString();
                    } catch (Exception e) {
                        r = "{\"err\":" + JSONObject.quote(String.valueOf(e.getMessage())) + "}";
                    }
                    final String res = r;
                    web.post(new Runnable() {
                        public void run() { js("window.onUpdate&&onUpdate(" + JSONObject.quote(res) + ")"); }
                    });
                }
            }).start();
        }

        /** Downloads the release APK and hands it to Android's installer, which asks you to confirm. */
        @JavascriptInterface
        public void installUpdate(final String url) {
            if (url == null || !url.startsWith("https://github.com/" + REPO + "/releases/download/")) { updateFail("That is not a BS77 release."); return; }
            if (Build.VERSION.SDK_INT >= 26 && !getPackageManager().canRequestPackageInstalls()) {
                runOnUiThread(new Runnable() {
                    public void run() {
                        try {
                            startActivity(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:" + getPackageName())).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
                        } catch (Exception e) { /* ignore */ }
                    }
                });
                updateFail("Allow BS77 to install apps on the screen that just opened, then choose Update again.");
                return;
            }
            new Thread(new Runnable() {
                public void run() {
                    try {
                        PackageInstaller pi = getPackageManager().getPackageInstaller();
                        PackageInstaller.SessionParams p = new PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL);
                        p.setAppPackageName(getPackageName());
                        int id = pi.createSession(p);
                        PackageInstaller.Session s = pi.openSession(id);
                        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
                        c.setConnectTimeout(10000);
                        c.setReadTimeout(20000);
                        c.setRequestProperty("User-Agent", "BS77-launcher");
                        if (c.getResponseCode() != 200) { s.abandon(); throw new IOException("download failed (" + c.getResponseCode() + ")"); }
                        long len = c.getContentLength();
                        InputStream in = c.getInputStream();
                        OutputStream out = s.openWrite("bs77.apk", 0, len > 0 ? len : -1);
                        byte[] buf = new byte[65536];
                        long got = 0; int last = -1, n;
                        while ((n = in.read(buf)) > 0) {
                            out.write(buf, 0, n);
                            got += n;
                            if (len > 0) {
                                final int pct = (int) (got * 100 / len);
                                if (pct != last) {
                                    last = pct;
                                    web.post(new Runnable() {
                                        public void run() { js("window.onUpdateProgress&&onUpdateProgress(" + pct + ")"); }
                                    });
                                }
                            }
                        }
                        s.fsync(out);
                        out.close();
                        in.close();
                        PendingIntent pe = PendingIntent.getBroadcast(MainActivity.this, id, new Intent(MainActivity.this, UpdateReceiver.class),
                                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_MUTABLE);
                        s.commit(pe.getIntentSender());
                    } catch (Exception e) {
                        updateFail("The update could not be downloaded. Check the internet connection.");
                    }
                }
            }).start();
        }

        /** Blacknut game ids from the box log, as [[seconds, id], ...] oldest first. Needs READ_LOGS (granted over adb); [] without it. */
        @JavascriptInterface
        public void requestRecent() {
            new Thread(new Runnable() {
                public void run() {
                    final String r = readRecent();
                    web.post(new Runnable() {
                        public void run() { js("window.onRecent&&onRecent(" + JSONObject.quote(r) + ")"); }
                    });
                }
            }).start();
        }

        /** Looks up a Blacknut game's name and box art on blacknut.com and hands them to the home screen as a "meta|black|id|name|picture" message. */
        @JavascriptInterface
        public void lookupGame(final String id) {
            if (id == null || !id.matches("[0-9a-f]{24}")) return;
            new Thread(new Runnable() {
                public void run() {
                    try {
                        HttpURLConnection c = (HttpURLConnection) new URL("https://www.blacknut.com/en/game/" + id).openConnection();
                        c.setRequestProperty("User-Agent", "Mozilla/5.0");
                        c.setConnectTimeout(10000);
                        c.setReadTimeout(15000);
                        java.io.ByteArrayOutputStream bo = new java.io.ByteArrayOutputStream();
                        java.io.InputStream in = c.getInputStream();
                        byte[] b = new byte[8192];
                        int n;
                        while ((n = in.read(b)) > 0 && bo.size() < 600000) bo.write(b, 0, n);
                        in.close();
                        String html = bo.toString("UTF-8");
                        java.util.regex.Matcher t = java.util.regex.Pattern.compile("<title>([^<]*?)(?: - Video Game)?</title>").matcher(html);
                        if (!t.find()) return;
                        String name = t.group(1).replaceAll("&#?\\w+;", "").replace("|", " ").trim();
                        if (name.length() > 40) name = name.substring(0, 40);
                        if (name.length() == 0) return;
                        String pic = "";
                        java.util.regex.Matcher im = java.util.regex.Pattern.compile("property=\"og:image\" content=\"(https://prod-images\\.blacknut\\.net/[A-Za-z0-9_./-]+)\"").matcher(html);
                        if (im.find()) {
                            try {
                                HttpURLConnection ic = (HttpURLConnection) new URL(im.group(1)).openConnection();
                                ic.setConnectTimeout(10000);
                                ic.setReadTimeout(15000);
                                android.graphics.Bitmap bm = android.graphics.BitmapFactory.decodeStream(ic.getInputStream());
                                if (bm != null) {
                                    android.graphics.Bitmap sm = android.graphics.Bitmap.createScaledBitmap(bm, 320, 180, true);
                                    java.io.ByteArrayOutputStream jo = new java.io.ByteArrayOutputStream();
                                    sm.compress(android.graphics.Bitmap.CompressFormat.JPEG, 62, jo);
                                    pic = "data:image/jpeg;base64," + android.util.Base64.encodeToString(jo.toByteArray(), android.util.Base64.NO_WRAP);
                                }
                            } catch (Exception e) { /* name only */ }
                        }
                        final String msg = "meta|black|" + id + "|" + name + "|" + pic;
                        web.post(new Runnable() {
                            public void run() { js("window.onPinGame&&onPinGame(" + JSONObject.quote(msg) + ")"); }
                        });
                    } catch (Exception e) { /* offline: the card keeps its generic name */ }
                }
            }).start();
        }

        private String readRecent() {
            JSONArray out = new JSONArray();
            try {
                final Process pr = Runtime.getRuntime().exec(new String[]{"logcat", "-d", "-v", "epoch", "ReactNativeHandler:I", "*:S"});
                // logcat can hang if Android is asking about log access: give up after 4 seconds
                new Thread(new Runnable() {
                    public void run() {
                        try { Thread.sleep(4000); } catch (Exception e) { /* ignore */ }
                        pr.destroy();
                    }
                }).start();
                java.io.BufferedReader br = new java.io.BufferedReader(new java.io.InputStreamReader(pr.getInputStream()));
                java.util.regex.Pattern rx = java.util.regex.Pattern.compile("^\\s*(\\d+)\\.\\d+ .*__android_play.*?\"game\":\"([0-9a-f]{24})\"");
                String line, lastId = ""; long lastT = 0;
                while ((line = br.readLine()) != null) {
                    java.util.regex.Matcher m = rx.matcher(line);
                    if (!m.find()) continue;
                    long t = Long.parseLong(m.group(1));
                    String id = m.group(2);
                    if (id.equals(lastId) && t - lastT < 5) continue; // the app logs each start twice
                    lastId = id; lastT = t;
                    out.put(new JSONArray().put(t).put(id));
                }
                pr.destroy();
            } catch (Exception e) {
                // no permission or no logcat: return what we have
            }
            return out.toString();
        }

        /** Opens a game inside a cloud app by link. Only the app's own link scheme is allowed. */
        @JavascriptInterface
        public boolean launchGame(final String pkg, final String uri) {
            try {
                if (pkg == null || !pkg.matches("[A-Za-z0-9_.]+") || uri == null) return false;
                boolean ok = (pkg.equals("com.nvidia.geforcenow") && uri.startsWith("nvidia://deeplink?"))
                        || (pkg.equals("com.blacknut.app") && uri.matches("blacknut://game/[0-9a-f]{24}/play"))
                        || (pkg.equals("com.amazon.spiderpork") && uri.matches("https://luna\\.amazon\\.com/game/[a-z0-9-]{1,80}/B0[A-Z0-9]{8}\\?autoplay=true"));
                if (!ok) return false;
                // A running app ignores a new link, so end it first and give it a moment.
                ((ActivityManager) getSystemService(Context.ACTIVITY_SERVICE)).killBackgroundProcesses(pkg);
                final Intent go = new Intent(Intent.ACTION_VIEW, Uri.parse(uri)).setPackage(pkg).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                web.postDelayed(new Runnable() {
                    public void run() {
                        running = pkg;
                        try { startActivity(go); } catch (Exception e) { /* ignore */ }
                    }
                }, 600);
                return true;
            } catch (Exception e) {
                return false;
            }
        }

        /** Opens the Play Store on an app page (id) or a search (query). */
        @JavascriptInterface
        public boolean store(String id, String query) {
            try {
                Uri u = (id != null && id.matches("[A-Za-z0-9_.]+"))
                        ? Uri.parse("market://details?id=" + id)
                        : Uri.parse("market://search?q=" + Uri.encode(query == null ? "" : query));
                final Intent i = new Intent(Intent.ACTION_VIEW, u).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                runOnUiThread(new Runnable() {
                    public void run() {
                        try { startActivity(i); } catch (Exception e) { /* ignore */ }
                    }
                });
                return true;
            } catch (Exception e) {
                return false;
            }
        }

        /** Ends the app's background processes (the same as closing it). */
        @JavascriptInterface
        public boolean kill(String pkg) {
            try {
                if (pkg == null || !pkg.matches("[A-Za-z0-9_.]+") || pkg.equals(getPackageName())) return false;
                ((ActivityManager) getSystemService(Context.ACTIVITY_SERVICE)).killBackgroundProcesses(pkg);
                return true;
            } catch (Exception e) {
                return false;
            }
        }

        /** Opens the system App info page, where Clear cache and Force stop live. */
        @JavascriptInterface
        public boolean appInfo(final String pkg) {
            if (pkg == null || !pkg.matches("[A-Za-z0-9_.]+")) return false;
            runOnUiThread(new Runnable() {
                public void run() {
                    try {
                        startActivity(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:" + pkg)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
                    } catch (Exception e) { /* ignore */ }
                }
            });
            return true;
        }

        /** Closes every listed app and, when the cache cleaner is on, clears their caches behind a cover screen. 1 = clearing, 0 = only closed. */
        @JavascriptInterface
        public int cleanAll(String csv) {
            java.util.ArrayList<String> l = new java.util.ArrayList<String>();
            if (csv != null) for (String p : csv.split(",")) {
                if (p.matches("[A-Za-z0-9_.]+") && !p.equals(getPackageName()) && !l.contains(p)) l.add(p);
            }
            for (String p : l) kill(p);
            return ClearCacheService.running && ClearCacheService.arm(l) ? 1 : 0;
        }

        /** 1 if the cache is being cleared automatically, 0 if the person has to press Clear cache themselves. */
        @JavascriptInterface
        public int clearCache(String pkg) {
            if (pkg == null || !pkg.matches("[A-Za-z0-9_.]+")) return 0;
            boolean auto = ClearCacheService.running && ClearCacheService.arm(pkg);
            appInfo(pkg);
            return auto ? 1 : 0;
        }

        @JavascriptInterface
        public boolean a11y() {
            return ClearCacheService.running;
        }

        @JavascriptInterface
        public int a11ySettings() {
            try {
                String me = getPackageName() + "/" + ClearCacheService.class.getName();
                String cur = Settings.Secure.getString(getContentResolver(), Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES);
                if (cur == null) cur = "";
                boolean has = false;
                StringBuilder rest = new StringBuilder();
                for (String s : cur.split(":")) {
                    if (s.isEmpty()) continue;
                    if (s.equals(me)) { has = true; continue; }
                    if (rest.length() > 0) rest.append(':');
                    rest.append(s);
                }
                boolean turnOn = !(has && ClearCacheService.running);
                String next = rest.toString();
                if (turnOn) next = next.isEmpty() ? me : next + ":" + me;
                Settings.Secure.putString(getContentResolver(), Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES, next);
                if (turnOn) Settings.Secure.putString(getContentResolver(), Settings.Secure.ACCESSIBILITY_ENABLED, "1");
                return turnOn ? 1 : 0;
            } catch (SecurityException e) { /* permission not granted: fall back */ }
            runOnUiThread(new Runnable() {
                public void run() {
                    try {
                        startActivity(new Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
                    } catch (Exception e) { /* ignore */ }
                }
            });
            return -1;
        }

        @JavascriptInterface
        public void settings() {
            runOnUiThread(new Runnable() {
                public void run() {
                    try {
                        startActivity(new Intent(Settings.ACTION_SETTINGS).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
                    } catch (Exception e) { /* ignore */ }
                }
            });
        }
    }
}
