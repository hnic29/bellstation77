"""Installs the cloud apps that are not in the Play Store for some boxes (Amazon Luna, Boosteroid).

    python tools/sideload.py            (also offered at the end of setup.py)

You download each app's file once from APKMirror (a trusted APK site); this script finds it in your
Downloads/Desktop folders, checks it is really signed by the app's maker, and installs it on the box.
Nothing is downloaded or installed without that check passing.
"""
import glob, json, os, re, shutil, subprocess, sys, tempfile, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "launcher"))

# cert = SHA-256 of the maker's signing certificate (the same for every version of the app)
APPS = [
    {"name": "Amazon Luna", "pkg": "com.amazon.spiderpork", "match": "spiderpork|amazon-luna",
     "cert": "2f19adeb284eb36f7f07786152b9a1d14b21653203ad0b04ebbf9c73ab6d7625",
     "url": "https://www.apkmirror.com/?post_type=app_release&searchtype=apk&s=amazon+luna+com.amazon.spiderpork"},
    {"name": "Boosteroid Cloud Gaming TV", "pkg": "com.boosteroidtv.streaming", "match": "boosteroidtv|boosteroid-tv",
     "cert": "7359fc3bdb61ac4ca836bb83fd1f2151327d6d511bf80c37a160cd1cf9a2f302",
     "url": "https://www.apkmirror.com/?post_type=app_release&searchtype=apk&s=com.boosteroidtv.streaming"},
]
EXTS = (".apk", ".apkm", ".xapk", ".apks")


def say(m=""):
    print(m, flush=True)


def run(cmd, timeout=300):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout + r.stderr).strip()
    except subprocess.TimeoutExpired:
        return 1, "timed out"


def search_dirs():
    home = os.path.expanduser("~")
    d = [os.path.join(ROOT, "apks"), ROOT, os.path.join(home, "Downloads"), os.path.join(home, "Desktop"), os.path.join(home, "Documents")]
    for k in ("OneDrive", "OneDriveConsumer"):
        if os.environ.get(k):
            d += [os.path.join(os.environ[k], "Downloads"), os.path.join(os.environ[k], "Desktop")]
    return [x for x in dict.fromkeys(d) if os.path.isdir(x)]


def find_file(app):
    hits = []
    for d in search_dirs():
        for f in os.listdir(d):
            if any(m in f.lower() for m in app["match"].split("|")) and f.lower().endswith(EXTS):
                hits.append(os.path.join(d, f))
    return max(hits, key=os.path.getmtime) if hits else None


def cert_of(apk, sdk):
    import build
    jar = os.path.join(sdk, "build-tools", build.BT, "lib", "apksigner.jar")
    code, out = run([build.find_java_tool("java"), "-jar", jar, "verify", "--print-certs", apk])
    m = re.search(r"certificate SHA-256 digest: ([0-9a-f]{64})", out)
    return m.group(1) if m and code == 0 else None


def install(app, path, sdk, adb, box):
    """Checks the file's signature, then installs it. Returns True on success."""
    tmp = tempfile.mkdtemp(prefix="bs77-side-")
    try:
        files = [path]
        if zipfile.is_zipfile(path) and not path.lower().endswith(".apk"):
            with zipfile.ZipFile(path) as z:
                z.extractall(tmp)
            apks = sorted(glob.glob(os.path.join(tmp, "**", "*.apk"), recursive=True))
            base = next((a for a in apks if os.path.basename(a) == "base.apk"), apks[0] if apks else None)
            if not base:
                say("  That file has no app inside.")
                return False
            code, abi = run([adb, "-s", box, "shell", "getprop", "ro.product.cpu.abi"])
            want = "arm64_v8a" if "arm64" in abi else "armeabi_v7a"
            keep = [a for a in apks if a != base and re.search(r"config\.(%s|mdpi|hdpi|xhdpi|xxhdpi|xxxhdpi|tvdpi|en)\.apk$" % want, a)]
            files = [base] + keep
        elif zipfile.is_zipfile(path):
            files = [path]
        got = cert_of(files[0], sdk)
        if got != app["cert"]:
            say("  NOT INSTALLED: this file is not signed by %s's maker (or is damaged). Download it again from APKMirror." % app["name"])
            return False
        say("  Signature checked: genuine.")
        if len(files) == 1:
            code, out = run([adb, "-s", box, "install", "-r", files[0]], 300)
        else:
            code, out = run([adb, "-s", box, "install-multiple", "-r"] + files, 300)
        if "Success" in out:
            return True
        say("  The install failed: " + out.splitlines()[-1] if out else "  The install failed.")
        return False
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(adb=None, box=None, sdk=None, yes=False):
    import build
    if adb is None:
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import tv
        adb, box = tv.ADB, tv.DEV
    sdk = sdk or build.ensure_sdk()
    _, have = run([adb, "-s", box, "shell", "pm", "list", "packages"])
    for app in APPS:
        say("\n%s" % app["name"])
        if "package:" + app["pkg"] in have:
            say("  Already installed.")
            continue
        say("  Some boxes do not offer this app in their Play Store, so it is installed from a file.")
        path = find_file(app)
        while not path:
            say("  Download it once (choose the newest version, and the one for TV/arm if it asks):")
            say("    " + app["url"])
            say("  Save it in your Downloads folder.")
            if yes:
                say("  Skipped (no file found). Run  python tools/sideload.py  after downloading it.")
                break
            a = input("  Press Enter when it has finished downloading, or type s to skip: ").strip().lower()
            if a == "s":
                break
            path = find_file(app)
        if not path:
            continue
        say("  Found: " + path)
        if install(app, path, sdk, adb, box):
            say("  Installed.")
        else:
            say("  Not installed. Run  python tools/sideload.py  to try again.")


if __name__ == "__main__":
    main(yes="--yes" in sys.argv)
