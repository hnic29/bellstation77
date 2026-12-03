"""Small helper for driving the onn box over ADB.
usage: python tv.py ui | tap "<text>" | key <KEYCODE...> | sh <command> | shot <file>
"""
import os, re, subprocess, sys, time

import json, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "box.json")  # written by setup.py: {"box": "<address>:5555"}


def _find_adb():
    exe = "adb.exe" if os.name == "nt" else "adb"
    homes = [os.environ.get("ANDROID_HOME"), os.environ.get("ANDROID_SDK_ROOT"), os.path.join(ROOT, ".sdk"),
             os.path.join(os.environ.get("LOCALAPPDATA", ""), "Android", "Sdk"),
             os.path.expanduser("~/Library/Android/sdk"), os.path.expanduser("~/Android/Sdk")]
    for h in homes:
        if h and os.path.isfile(os.path.join(h, "platform-tools", exe)):
            return os.path.join(h, "platform-tools", exe)
    return shutil.which("adb") or exe


def _box():
    if os.environ.get("BS77_BOX"):
        return os.environ["BS77_BOX"]
    try:
        return json.load(open(CONFIG))["box"]
    except Exception:
        raise SystemExit("No box address saved yet. Run setup.py first (it asks for the box's address).")


ADB = _find_adb()
DEV = _box()


def adb(*a, binary=False):
    r = subprocess.run([ADB, "-s", DEV] + list(a), capture_output=True)
    return r.stdout if binary else r.stdout.decode("utf-8", "replace") + r.stderr.decode("utf-8", "replace")


def nodes():
    adb("shell", "uiautomator dump /sdcard/ui.xml")
    x = adb("shell", "cat /sdcard/ui.xml")
    out = []
    for m in re.finditer(r"<node ([^>]*?)/?>", x):
        a = dict(re.findall(r'([\w-]+)="([^"]*)"', m.group(1)))
        if a.get("text") or a.get("content-desc"):
            b = [int(v) for v in re.findall(r"\d+", a.get("bounds", ""))]
            out.append({"text": a.get("text", ""), "desc": a.get("content-desc", ""), "click": a.get("clickable"), "focus": a.get("focused"), "b": b, "pkg": a.get("package", "")})
    return out


def show():
    for n in nodes():
        print(repr(n["text"][:70]), repr(n["desc"][:50]), n["click"], n["focus"], n["b"])


def tap(label):
    for n in nodes():
        if label.lower() in (n["text"] + " " + n["desc"]).lower() and len(n["b"]) == 4:
            x, y = (n["b"][0] + n["b"][2]) // 2, (n["b"][1] + n["b"][3]) // 2
            adb("shell", "input tap %d %d" % (x, y))
            print("tapped", repr(n["text"] or n["desc"]), x, y)
            return True
    print("not found:", label)
    return False


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "ui":
        show()
    elif c == "tap":
        sys.exit(0 if tap(sys.argv[2]) else 1)
    elif c == "key":
        for k in sys.argv[2:]:
            adb("shell", "input keyevent " + k)
            time.sleep(0.4)
    elif c == "sh":
        print(adb("shell", " ".join(sys.argv[2:])))
    elif c == "shot":
        open(sys.argv[2], "wb").write(adb("exec-out", "screencap", "-p", binary=True))
