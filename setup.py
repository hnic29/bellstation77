#!/usr/bin/env python3
"""BS77 setup: builds the launcher and puts it on your Android TV / Google TV box. One script, a few questions.

    Windows:      double-click setup.bat   (or:  python setup.py)
    Mac / Linux:  python3 setup.py

Needs Python 3 and Java (a JDK, version 11 or newer). Everything else is downloaded for you.
Options (all optional):  --box 192.168.1.50   skip the address question
                         --yes                say yes to the questions that have a safe default
"""
import json, os, shutil, subprocess, sys, time

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "launcher"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
YES = "--yes" in sys.argv
PKG = "com.bs77.launcher"


def say(msg=""):
    print(msg, flush=True)


def step(n, title):
    say("\n[%d/7] %s" % (n, title))


def ask(question, default=True):
    if YES:
        return default
    tail = " [Y/n] " if default else " [y/N] "
    while True:
        a = input(question + tail).strip().lower()
        if not a:
            return default
        if a in ("y", "yes"):
            return True
        if a in ("n", "no"):
            return False


def stop(msg):
    say("\n" + msg)
    if os.name == "nt" and not YES:
        input("\nPress Enter to close.")
    sys.exit(1)


def adb(adb_path, box, *args, timeout=60):
    cmd = [adb_path] + (["-s", box] if box else []) + list(args)
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return 1, "timed out"
    return r.returncode, (r.stdout + r.stderr).strip()


def box_address():
    if "--box" in sys.argv:
        a = sys.argv[sys.argv.index("--box") + 1]
    else:
        say("Your box's address is on its screen: Settings > System > About > Status > IP address.")
        say("Debugging must be on: Settings > System > Developer options > USB debugging (and")
        say("Wireless/Network debugging if it has one). Developer options appears after you tap")
        say("Settings > System > About > Android TV OS build seven times.\n")
        a = input("Box address (for example 192.168.1.50): ").strip()
    a = a.strip()
    if not a:
        stop("No address given.")
    return a if ":" in a else a + ":5555"


def main():
    import build
    say("BS77 setup\n----------")

    step(1, "Checking this computer")
    if sys.version_info < (3, 8):
        stop("Python 3.8 or newer is needed (this is %s)." % sys.version.split()[0])
    msg = build.check_java()
    if msg:
        stop(msg)
    say("  Python and Java are fine.")

    step(2, "Getting the Android tools")
    sdk = build.ensure_sdk()
    adb_path = None
    for r in list(build.sdk_roots()):
        cand = os.path.join(r, "platform-tools", "adb" + build.EXE) if r else ""
        if cand and os.path.isfile(cand):
            adb_path = cand
            break
    if not adb_path:
        adb_path = shutil.which("adb")
    if not adb_path:
        say("Downloading adb (the tool that talks to the box)...")
        build.fetch_piece("platform-tools", build.LOCAL_SDK)
        adb_path = os.path.join(build.LOCAL_SDK, "platform-tools", "adb" + build.EXE)
    if not os.path.isfile(adb_path):
        stop("adb (the tool that talks to the box) could not be found or downloaded.")
    say("  Ready.")

    step(3, "Building the launcher")
    apk = build.build(sdk)

    step(4, "Connecting to your box")
    box = box_address()
    with open(os.path.join(ROOT, "box.json"), "w") as f:
        json.dump({"box": box}, f)
    adb(adb_path, None, "start-server")
    ok = False
    for attempt in range(1, 7):
        code, out = adb(adb_path, None, "connect", box, timeout=20)
        _, state = adb(adb_path, box, "get-state", timeout=15)
        if state.strip() == "device":
            ok = True
            break
        if "unauthorized" in state or "unauthorized" in out:
            say("  Look at the TV: choose 'Allow' on the USB debugging question (tick 'Always allow'). Waiting...")
        else:
            say("  Could not reach %s yet (%s). Check the address and that debugging is on. Retrying..." % (box, out.splitlines()[-1] if out else state))
        time.sleep(5)
    if not ok:
        stop("Could not connect to %s. Make sure the box and this computer are on the same network, then run setup again." % box)
    say("  Connected to %s." % box)

    step(5, "Installing on the box")
    code, out = adb(adb_path, box, "install", "-r", apk, timeout=180)
    if "INSTALL_FAILED_UPDATE_INCOMPATIBLE" in out or "signatures do not match" in out:
        say("  The box has a copy signed with a different key. It must be removed first (its saved settings go with it).")
        if not ask("  Remove it and install again?", default=False):
            stop("Stopped. Nothing was changed.")
        adb(adb_path, box, "uninstall", PKG)
        code, out = adb(adb_path, box, "install", "-r", apk, timeout=180)
    if "Success" not in out:
        stop("The install failed:\n" + out)
    for perm in ("android.permission.WRITE_SECURE_SETTINGS", "android.permission.READ_LOGS"):
        adb(adb_path, box, "shell", "pm", "grant", PKG, perm)
    adb(adb_path, box, "shell", "appops", "set", PKG, "REQUEST_INSTALL_PACKAGES", "allow")  # lets BS77 update itself
    adb(adb_path, box, "shell", "settings", "put", "secure", "enabled_accessibility_services",
        PKG + "/" + PKG + ".ClearCacheService")
    say("  Installed.")

    step(6, "Making BS77 your home screen")
    say("  This switches off the box's bundled streaming apps (Netflix, YouTube and the like) and the")
    say("  Google TV home screen. Nothing is deleted, and `python tools/restore.py` puts it all back.")
    if ask("  Make BS77 the home screen now?", default=True):
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "debloat.py")])
        if r.returncode != 0:
            say("  That did not finish; the Google TV home was left on. Try again later with: python tools/debloat.py")
    else:
        say("  Skipped. Open BS77 from the apps row, or run later:  python tools/debloat.py")

    step(7, "Cloud apps that are not in the Play Store (Amazon Luna, Boosteroid)")
    say("  Some boxes do not offer these two in their Play Store. They can be installed from a file you download once.")
    if ask("  Install them now?", default=True):
        try:
            import sideload
            sideload.main(adb_path, box, sdk, yes=YES)
        except Exception as e:
            say("  That did not finish (%s). Try later with: python tools/sideload.py" % e)
    else:
        say("  Skipped. Run later:  python tools/sideload.py")

    adb(adb_path, box, "shell", "am", "start", "-n", PKG + "/.MainActivity")
    say("\nAll done. BS77 is starting on the TV: follow the welcome steps there (your name, an optional PIN, and which apps you want).")
    say("Next: install your cloud gaming apps (GeForce NOW, Xbox, Luna, Blacknut...) from the Play Store on the box.")
    say("The launcher shows each app's tile as soon as it is installed.")
    if os.name == "nt" and not YES:
        input("\nPress Enter to close.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        stop("Stopped.")
