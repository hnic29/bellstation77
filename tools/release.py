"""Publishes the current launcher as a GitHub release, which is what the launcher's update check looks for.

    python tools/release.py "What changed, in a sentence or two"

Before running: raise android:versionCode (and versionName) in launcher/AndroidManifest.xml, commit and push
your changes, and be signed in to the GitHub CLI (gh auth login). The release is named after the version
number (v2, v3, ...) and carries the signed APK. Boxes running an older version offer the update.
"""
import os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = "hnic29/bellstation77"  # keep in step with REPO in MainActivity.java


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    notes = " ".join(sys.argv[1:])
    man = open(os.path.join(ROOT, "launcher", "AndroidManifest.xml"), encoding="utf8").read()
    code = int(re.search(r'versionCode="(\d+)"', man).group(1))
    name = re.search(r'versionName="([^"]+)"', man).group(1)
    sys.path.insert(0, os.path.join(ROOT, "launcher"))
    import build
    apk = build.build()
    asset = os.path.join(os.path.dirname(apk), "bs77-launcher.apk")
    r = subprocess.run(["gh", "release", "create", "v%d" % code, asset, "--repo", REPO,
                        "--title", "BS77 %s" % name, "--notes", notes])
    if r.returncode == 0:
        print("Published v%d. Boxes on an older version will now offer the update." % code)
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
