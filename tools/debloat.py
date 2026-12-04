"""Debloats the onn box and makes BS77 the home screen. Everything here is reversible with restore.py.
Nothing is deleted: apps are switched off for the main user, so their data and the factory image stay intact.
usage: python debloat.py
"""
import os, re, sys, time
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
    SAVED = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backup", "disabled_homes.txt")

    def bs77_is_home():
        tv.adb("shell", "input keyevent HOME")
        time.sleep(3)
        top = tv.adb("shell", "dumpsys activity activities | grep -E 'topResumedActivity|mResumedActivity' | head -2")
        print(" ", top.strip())
        return "com.bs77.launcher" in top

    def other_homes():
        out = tv.adb("shell", "cmd package query-activities --brief --user 0 -a android.intent.action.MAIN -c android.intent.category.HOME")
        found = set(re.findall(r"([A-Za-z][\w.]+)/[\w.$]+", out))
        found.discard("com.bs77.launcher")
        # only things that look like a launcher: never Settings, setup or provisioning
        return sorted(p for p in found if re.search(r"launcher|home", p, re.I) and not re.search(r"settings|setup|provision|wizard", p, re.I))

    # 1. Ask Android to make BS77 the home app (two ways; which one works depends on the Android version).
    print(" ", tv.adb("shell", "cmd role add-role-holder --user 0 android.app.role.HOME com.bs77.launcher").strip())
    print(" ", tv.adb("shell", "cmd package set-home-activity --user 0 " + LAUNCHER).strip())
    ok = bs77_is_home()
    # 2. Many TV boxes ignore that while their own home app is on. Switch those off one at a time (reversible), until BS77 wins.
    disabled = []
    if not ok:
        cands = other_homes()
        print("  Other home screens found:", ", ".join(cands) or "none")
        for pkg in cands:
            off(pkg)
            disabled.append(pkg)
            tv.adb("shell", "cmd package set-home-activity --user 0 " + LAUNCHER)
            if bs77_is_home():
                ok = True
                break
    if disabled:
        os.makedirs(os.path.dirname(SAVED), exist_ok=True)
        with open(SAVED, "a") as f:
            f.write("\n".join(disabled) + "\n")
    if not ok:
        for pkg in disabled:
            tv.adb("shell", "pm enable --user 0 " + pkg)
        raise SystemExit("BS77 could not be made the home screen on this box, so the original home screen was left on.\n"
                         "Open BS77 from the apps row instead, and tell the maintainer your box model and Android version (the lines above help).")
    print("  BS77 is now the home screen.")
