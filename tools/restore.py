"""Puts the onn box back the way it was: Google TV home screen and every app that debloat.py switched off.
usage: python restore.py            (keeps the BS77 launcher installed, but Google TV is home again)
       python restore.py --remove   (also uninstalls the BS77 launcher)
"""
import sys
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tv
from debloat import APPS, EXTRAS, STOCK_HOME

if __name__ == "__main__":
    saved = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backup", "disabled_homes.txt")
    extra = [l.strip() for l in open(saved)] if os.path.isfile(saved) else []
    for p in [STOCK_HOME] + [x for x in extra if x and x != STOCK_HOME] + EXTRAS + APPS:
        out = tv.adb("shell", "pm enable --user 0 " + p).strip()
        print("on:", p, "->", out.splitlines()[-1] if out else "?")
    print(tv.adb("shell", "cmd package set-home-activity --user 0 com.google.android.apps.tv.launcherx/.home.HomeActivity").strip())
    if "--remove" in sys.argv:
        print(tv.adb("shell", "pm uninstall com.bs77.launcher").strip())
    tv.adb("shell", "input keyevent HOME")
