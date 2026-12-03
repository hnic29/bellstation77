"""Debloats the onn box and makes BS77 the home screen. Everything here is reversible with restore.py.
Nothing is deleted: apps are switched off for the main user, so their data and the factory image stay intact.
usage: python debloat.py
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tv

LAUNCHER = "com.bs77.launcher/.MainActivity"

# Streaming apps that came with the box.
APPS = [
    "com.tubitv", "com.google.android.youtube.tvunplugged", "com.disney.disneyplus", "com.instagram.airwave",
    "com.haystack.android", "com.cbs.ott", "com.hulu.livingroomplus", "com.amazon.amazonvideo.livingroom",
    "com.google.android.youtube.tv", "com.google.android.youtube.tvmusic", "com.netflix.ninja", "com.netflix.tokenmanager",
    "com.google.android.play.games",
]
# Background pieces that only serve promotion, feedback or printing.
EXTRAS = [
    "android.autoinstalls.config.soc.amlogic",  # re-installs sponsored apps
    "com.google.android.feedback", "com.android.tv.feedbackconsent", "com.android.printspooler",
]
# The Google TV home screen. Switched off last, only after BS77 is confirmed as home.
STOCK_HOME = "com.google.android.apps.tv.launcherx"


def off(pkg):
    out = tv.adb("shell", "pm disable-user --user 0 " + pkg).strip()
    print("  off:", pkg, "->", out.splitlines()[-1] if out else "?")


if __name__ == "__main__":
    if "package:com.bs77.launcher" not in tv.adb("shell", "pm list packages com.bs77.launcher"):
        raise SystemExit("BS77 launcher is not installed; stopping before changing anything.")
    print("Streaming apps"); [off(p) for p in APPS]
    print("Extras"); [off(p) for p in EXTRAS]
    print("Home screen")
    print(" ", tv.adb("shell", "cmd package set-home-activity --user 0 " + LAUNCHER).strip())
    tv.adb("shell", "input keyevent HOME")
    import time; time.sleep(3)
    top = tv.adb("shell", "dumpsys activity activities | grep -E 'topResumedActivity|mResumedActivity' | head -2")
    print(" ", top.strip())
    if "com.bs77.launcher" not in top:
        raise SystemExit("Home key did not open BS77; leaving the Google TV home screen switched on.")
    off(STOCK_HOME)
    tv.adb("shell", "input keyevent HOME"); time.sleep(3)
    print(" ", tv.adb("shell", "dumpsys activity activities | grep -E 'topResumedActivity' | head -1").strip())
