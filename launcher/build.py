#!/usr/bin/env python3
"""Builds bs77-launcher.apk with the Android command-line tools only (no Gradle, no Android Studio).
Works on Windows, macOS and Linux. Needs Python 3 and a JDK 11 or newer.

    python build.py            build, using the Android SDK pieces it finds (or downloads into ../.sdk)

The signed app is written to build/bs77-launcher.apk. The first build creates a signing key in
signing/ (it is never committed). Keep that folder: an update only installs over an existing copy
if it is signed with the same key.
"""
import glob, os, secrets, shutil, subprocess, sys, tempfile, urllib.request, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LOCAL_SDK = os.path.join(ROOT, ".sdk")
EXE = ".exe" if os.name == "nt" else ""
BT = "34.0.0"
PLATFORM = "android-34"
OSNAME = {"nt": "windows", "posix": "linux"}[os.name]
if sys.platform == "darwin":
    OSNAME = "darwin"
BT_OS = "macosx" if OSNAME == "darwin" else OSNAME
BASE = "https://dl.google.com/android/repository/"
# Each piece: (url, folder inside the zip, where it goes under the SDK folder)
PIECES = {
    "platform-tools": (BASE + "platform-tools-latest-%s.zip" % OSNAME, "platform-tools", "platform-tools"),
    "build-tools": (BASE + "build-tools_r34-%s.zip" % BT_OS, None, os.path.join("build-tools", BT)),
    "platform": (BASE + "platform-34-ext7_r02.zip", None, os.path.join("platforms", PLATFORM)),
}


def say(msg):
    print(msg, flush=True)


def sdk_roots():
    for k in ("ANDROID_HOME", "ANDROID_SDK_ROOT"):
        if os.environ.get(k):
            yield os.environ[k]
    yield LOCAL_SDK
    home = os.path.expanduser("~")
    for p in (os.path.join(os.environ.get("LOCALAPPDATA", ""), "Android", "Sdk"),
              os.path.join(home, "Library", "Android", "sdk"), os.path.join(home, "Android", "Sdk")):
        yield p


def has_build_pieces(root):
    return (os.path.isfile(os.path.join(root, "build-tools", BT, "aapt2" + EXE))
            and os.path.isfile(os.path.join(root, "platforms", PLATFORM, "android.jar")))


def find_sdk():
    for r in sdk_roots():
        if r and has_build_pieces(r):
            return r
    return None


def download(url, dest):
    say("  downloading %s" % url.rsplit("/", 1)[-1])
    last = [-1]

    def hook(blocks, size, total):
        if total > 0:
            pct = min(100, blocks * size * 100 // total)
            if pct // 10 != last[0]:
                last[0] = pct // 10
                print("    %d%%" % pct, flush=True)
    urllib.request.urlretrieve(url, dest, hook)


def fetch_piece(name, root):
    """Downloads one SDK piece into root unless it is already there."""
    url, inner, target = PIECES[name]
    final = os.path.join(root, target)
    if os.path.isdir(final) and os.listdir(final):
        return
    os.makedirs(os.path.dirname(final), exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        z = os.path.join(tmp, "p.zip")
        download(url, z)
        with zipfile.ZipFile(z) as f:
            f.extractall(tmp)
        os.remove(z)
        # The zip holds one folder (platform-tools, or android-14 / android-34 for the others).
        src = os.path.join(tmp, inner) if inner else next(os.path.join(tmp, d) for d in os.listdir(tmp))
        if os.path.isdir(final):
            shutil.rmtree(final)
        shutil.move(src, final)
    if os.name != "nt":  # zip files lose the executable bit
        for dirpath, _, files in os.walk(final):
            for fn in files:
                if not fn.endswith((".jar", ".json", ".txt", ".xml", ".prop", ".properties", ".jack", ".jill", ".dex")):
                    os.chmod(os.path.join(dirpath, fn), 0o755)


def ensure_sdk(download_missing=True):
    """Returns an SDK folder with build-tools 34 and platform 34, downloading them into ../.sdk if needed."""
    root = find_sdk()
    if root:
        return root
    if not download_missing:
        return None
    say("Downloading the Android build tools (about 130 MB, one time only)...")
    for name in ("build-tools", "platform"):
        fetch_piece(name, LOCAL_SDK)
    if not has_build_pieces(LOCAL_SDK):
        raise SystemExit("The Android build tools did not unpack correctly. Delete the .sdk folder and try again.")
    return LOCAL_SDK


def find_java_tool(name):
    for base in (os.environ.get("JAVA_HOME"),):
        if base:
            p = os.path.join(base, "bin", name + EXE)
            if os.path.isfile(p):
                return p
    return shutil.which(name)


def check_java():
    """Returns None when Java is fine, otherwise a message saying what to install."""
    missing = [n for n in ("java", "javac", "keytool") if not find_java_tool(n)]
    if missing:
        return ("Java (a JDK, version 11 or newer) is missing. Install it from https://adoptium.net "
                "(choose the latest LTS), then run this again.")
    try:
        out = subprocess.run([find_java_tool("javac"), "-version"], capture_output=True, text=True)
        ver = (out.stdout + out.stderr).split()[-1]
        major = int(ver.split(".")[0]) if not ver.startswith("1.") else int(ver.split(".")[1])
        if major < 11:
            return "Your Java is version %s; version 11 or newer is needed. Install the latest LTS from https://adoptium.net." % ver
    except Exception:
        pass
    return None


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        raise SystemExit("Build step failed:\n  %s\n%s%s" % (" ".join(map(str, cmd[:3])), r.stdout, r.stderr))
    return r


def build(sdk=None):
    msg = check_java()
    if msg:
        raise SystemExit(msg)
    sdk = sdk or ensure_sdk()
    bt = os.path.join(sdk, "build-tools", BT)
    jar = os.path.join(sdk, "platforms", PLATFORM, "android.jar")
    java, javac, keytool = (find_java_tool(n) for n in ("java", "javac", "keytool"))
    os.chdir(HERE)
    out = os.path.join(HERE, "build")
    shutil.rmtree(out, ignore_errors=True)
    for d in ("res", "classes", "dex"):
        os.makedirs(os.path.join(out, d))

    say("Building the launcher...")
    run([os.path.join(bt, "aapt2" + EXE), "compile", "--dir", "res", "-o", os.path.join(out, "res.zip")])
    run([os.path.join(bt, "aapt2" + EXE), "link", "-o", os.path.join(out, "base.apk"), "-I", jar,
         "--manifest", "AndroidManifest.xml", "-A", "assets", os.path.join(out, "res.zip"), "--auto-add-overlay"])
    run([javac, "-nowarn", "-source", "11", "-target", "11", "-Xlint:-options", "-cp", jar,
         "-d", os.path.join(out, "classes")] + glob.glob(os.path.join("src", "com", "bs77", "launcher", "*.java")))
    classes = glob.glob(os.path.join(out, "classes", "**", "*.class"), recursive=True)
    run([java, "-cp", os.path.join(bt, "lib", "d8.jar"), "com.android.tools.r8.D8", "--release", "--min-api", "26",
         "--lib", jar, "--output", os.path.join(out, "dex")] + classes)

    unaligned = os.path.join(out, "unaligned.apk")
    shutil.copy(os.path.join(out, "base.apk"), unaligned)
    with zipfile.ZipFile(unaligned, "a", zipfile.ZIP_DEFLATED) as z:
        z.write(os.path.join(out, "dex", "classes.dex"), "classes.dex")
    aligned = os.path.join(out, "aligned.apk")
    run([os.path.join(bt, "zipalign" + EXE), "-f", "4", unaligned, aligned])

    # Signing key: created once, kept in ./signing (never share this folder).
    sign = os.path.join(HERE, "signing")
    os.makedirs(sign, exist_ok=True)
    ks, props = os.path.join(sign, "bs77.jks"), os.path.join(sign, "keystore.properties")
    if not os.path.isfile(ks):
        pw = secrets.token_urlsafe(24)
        with open(props, "w") as f:
            f.write("storePassword=%s\n" % pw)
        run([keytool, "-genkeypair", "-keystore", ks, "-storepass", pw, "-keypass", pw, "-alias", "bs77",
             "-keyalg", "RSA", "-keysize", "2048", "-validity", "10000", "-dname", "CN=BS77 Launcher"])
    pw = next(l.split("=", 1)[1].strip() for l in open(props) if l.startswith("storePassword="))
    apk = os.path.join(out, "bs77-launcher.apk")
    run([java, "-jar", os.path.join(bt, "lib", "apksigner.jar"), "sign", "--ks", ks, "--ks-key-alias", "bs77",
         "--ks-pass", "pass:" + pw, "--key-pass", "pass:" + pw, "--out", apk, aligned])
    say("Built %s (%d KB)" % (apk, os.path.getsize(apk) // 1024))
    return apk


if __name__ == "__main__":
    build()
