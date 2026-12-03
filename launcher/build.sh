#!/usr/bin/env bash
# Builds bs77-launcher.apk with the Android SDK command-line tools only (no Gradle).
# Run from this folder:  bash build.sh
set -euo pipefail
cd "$(dirname "$0")"
SDK="$(cygpath -m "${ANDROID_HOME:-$LOCALAPPDATA/Android/Sdk}")"
BT="$SDK/build-tools/34.0.0"
JAR="$SDK/platforms/android-34/android.jar"

rm -rf build && mkdir -p build/res build/classes build/dex

"$BT/aapt2.exe" compile --dir res -o build/res.zip
"$BT/aapt2.exe" link -o build/base.apk -I "$JAR" --manifest AndroidManifest.xml -A assets build/res.zip --auto-add-overlay

javac -nowarn -source 11 -target 11 -Xlint:-options -cp "$JAR" -d build/classes src/com/bs77/launcher/*.java
java -cp "$BT/lib/d8.jar" com.android.tools.r8.D8 --release --min-api 26 --lib "$JAR" --output build/dex $(find build/classes -name '*.class')

cp build/base.apk build/unaligned.apk
(cd build/dex && python -I -c "import zipfile;z=zipfile.ZipFile('../unaligned.apk','a',zipfile.ZIP_DEFLATED);z.write('classes.dex');z.close()")
"$BT/zipalign.exe" -f 4 build/unaligned.apk build/aligned.apk

# Signing key: created once, kept in ./signing (never share this folder).
mkdir -p signing
if [ ! -f signing/bs77.jks ]; then
  PW="$(python -I -c "import secrets;print(secrets.token_urlsafe(24))")"
  printf 'storePassword=%s\n' "$PW" > signing/keystore.properties
  keytool -genkeypair -keystore signing/bs77.jks -storepass "$PW" -keypass "$PW" -alias bs77 -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=BS77 Launcher" >/dev/null 2>&1
fi
PW="$(sed -n 's/^storePassword=//p' signing/keystore.properties)"
java -jar "$BT/lib/apksigner.jar" sign --ks signing/bs77.jks --ks-key-alias bs77 --ks-pass "pass:$PW" --key-pass "pass:$PW" --out build/bs77-launcher.apk build/aligned.apk
java -jar "$BT/lib/apksigner.jar" verify --print-certs build/bs77-launcher.apk | head -2
ls -la build/bs77-launcher.apk
