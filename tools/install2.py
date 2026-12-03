"""Installs apps on the box through its own Play Store, handling the 'Connect a gamepad' prompt.
usage: python install2.py id:<package.id> | open:"<search text>" ...
  id:   opens the app's store page directly
  open: searches and opens the first (focused) result
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tv

def pkgs():
    return set(tv.adb("shell", "pm list packages -3").split())

def press(n):
    if n["focus"] == "true":
        tv.adb("shell", "input keyevent DPAD_CENTER")
    else:
        x, y = (n["b"][0] + n["b"][2]) // 2, (n["b"][1] + n["b"][3]) // 2
        tv.adb("shell", "input tap %d %d" % (x, y))

def find(ns, text):
    return next((n for n in ns if n["text"] == text and n["click"] == "true"), None)

def run(spec):
    kind, val = spec.split(":", 1)
    before = pkgs()
    if kind == "id":
        if "package:" + val in before:
            return val + " already installed"
        tv.adb("shell", 'am start -a android.intent.action.VIEW -d "market://details?id=%s"' % val)
    else:
        tv.adb("shell", 'am start -a android.intent.action.VIEW -d "market://search?q=%s"' % val.replace(" ", "%20"))
        time.sleep(7)
        ns = tv.nodes()
        if not find(ns, "Install"):
            tv.adb("shell", "input keyevent DPAD_CENTER")
    started = False
    for i in range(90):
        time.sleep(4)
        new = pkgs() - before
        if new:
            return "%s INSTALLED %s" % (val, sorted(new))
        ns = tv.nodes()
        texts = " | ".join(n["text"] for n in ns if n["text"])
        c = find(ns, "Continue")
        if c:
            press(c); continue
        b = find(ns, "Install")
        if b and not started:
            press(b); started = True; continue
        if "isn't compatible" in texts or "Item not found" in texts:
            return "%s NOT AVAILABLE: %s" % (val, texts[:120])
    return "%s TIMED OUT: %s" % (val, texts[:200])

if __name__ == "__main__":
    for s in sys.argv[1:]:
        print(run(s), flush=True)
