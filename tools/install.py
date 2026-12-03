"""Installs apps on the box through its own Play Store.
usage: python install.py <package.id> [<package.id> ...]
"""
import sys, time
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tv


def installed(pkg):
    return ("package:" + pkg) in tv.adb("shell", "pm list packages " + pkg).split()


def install(pkg):
    if installed(pkg):
        print(pkg, "already installed"); return True
    tv.adb("shell", 'am start -a android.intent.action.VIEW -d "market://details?id=%s"' % pkg)
    btn = None
    for _ in range(8):
        time.sleep(3)
        ns = tv.nodes()
        texts = [n["text"] for n in ns]
        btn = next((n for n in ns if n["text"] == "Install" and n["click"] == "true"), None)
        if btn or any("not found" in t.lower() or "isn't available" in t.lower() or "not compatible" in t.lower() for t in texts):
            break
    if not btn:
        print(pkg, "NO INSTALL BUTTON. Screen:", [t for t in texts if t][:8]); return False
    title = texts[0] if texts else ""
    if btn["focus"] == "true":
        tv.adb("shell", "input keyevent DPAD_CENTER")
    else:
        x, y = (btn["b"][0] + btn["b"][2]) // 2, (btn["b"][1] + btn["b"][3]) // 2
        tv.adb("shell", "input tap %d %d" % (x, y))
    print(pkg, "install started:", title)
    for i in range(80):
        time.sleep(5)
        if installed(pkg):
            print(pkg, "INSTALLED after ~%ds" % ((i + 1) * 5)); return True
    print(pkg, "TIMED OUT. Screen:", [n["text"] for n in tv.nodes() if n["text"]][:8])
    return False


if __name__ == "__main__":
    res = {p: install(p) for p in sys.argv[1:]}
    print(res)
