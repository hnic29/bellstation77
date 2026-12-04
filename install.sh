#!/bin/sh
# BS77 one-line installer for macOS and Linux.
#   curl -fsSL https://raw.githubusercontent.com/hnic29/bellstation77/main/install.sh | sh
# Downloads BS77 from GitHub into ~/bellstation77, then runs setup.py (builds the launcher and installs it on your box).
# Needs Python 3 and Java (a JDK, version 11 or newer). Read this file first if you like: it is short.
set -e
DEST="$HOME/bellstation77"
TMP="$(mktemp -d)"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 is not installed. Install it (https://www.python.org/downloads/), then run this again."
  exit 1
fi

echo "Downloading BS77..."
curl -fsSL "https://github.com/hnic29/bellstation77/archive/refs/heads/main.tar.gz" | tar -xz -C "$TMP"

# Keep the signing key and box address from an earlier install, so updates keep installing over the old copy.
KEEP="$TMP/keep"; mkdir -p "$KEEP"
if [ -d "$DEST" ]; then
  [ -d "$DEST/launcher/signing" ] && mv "$DEST/launcher/signing" "$KEEP/signing"
  [ -f "$DEST/box.json" ] && mv "$DEST/box.json" "$KEEP/box.json"
  [ -d "$DEST/.sdk" ] && mv "$DEST/.sdk" "$KEEP/.sdk"
  rm -rf "$DEST"
fi
mv "$TMP/bellstation77-main" "$DEST"
[ -d "$KEEP/signing" ] && mv "$KEEP/signing" "$DEST/launcher/signing"
[ -f "$KEEP/box.json" ] && mv "$KEEP/box.json" "$DEST/box.json"
[ -d "$KEEP/.sdk" ] && mv "$KEEP/.sdk" "$DEST/.sdk"
rm -rf "$TMP"

cd "$DEST"
echo "Starting setup in $DEST"
# setup asks questions, so it must read the keyboard (this script itself is arriving on stdin)
if [ -r /dev/tty ]; then exec python3 setup.py </dev/tty; else exec python3 setup.py --yes; fi
