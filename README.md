# BS77 box setup

Work done on the onn 4K Streaming Box (Android 14, 32-bit) that was at 10.1.77.218.

## What is in this folder

- `launcher/` – source of the BS77 home screen app (`com.bs77.launcher`). Build with `bash build.sh` (see the guide below); the signed app lands in `launcher/build/bs77-launcher.apk`.
- `launcher/signing/` – the signing key and its password. Keep private. Updates to the launcher must be signed with this key.
- `tools/tv.py` – helper for driving the box over ADB. The box address is the `DEV` line at the top; change it if the box gets a new address.
- `tools/install2.py` – installs apps through the box's own Play Store.
- `tools/debloat.py` – switches off the bundled streaming apps and makes BS77 the home screen.
- `tools/restore.py` – undoes everything `debloat.py` did. `--remove` also uninstalls the launcher.
- `backup/` – package lists taken before any change.

## Build and install guide

### What you need

- Windows with **Git Bash** (the build script is a bash script; PowerShell's `bash` is WSL and will not work).
- **Android SDK** with platform-tools, build-tools 34.0.0 and platform android-34. Default location is `%LOCALAPPDATA%\Android\Sdk`; set `ANDROID_HOME` if yours is elsewhere.
- **JDK 11 or newer** (`javac`, `java`, `keytool` on the PATH) and **Python 3** (for the build script and `tools/`).
- An Android TV / Google TV box with **ADB over the network** switched on (Settings > System > Developer options, after tapping Build number seven times in About). Note its IP address.

### 1. Build

```
cd launcher
bash build.sh
```

The signed app is written to `launcher/build/bs77-launcher.apk`. The first build creates a signing key in `launcher/signing/` (it is not in the repository). Keep that folder: an update only installs over an existing copy if it is signed with the same key. If you lose it, uninstall the launcher from the box first, then install the new build.

### 2. Connect to the box

```
adb connect <box-address>:5555
```

Accept the "Allow USB debugging" prompt on the TV the first time. Set `DEV` at the top of `tools/tv.py` to the same address if you use the helper scripts.

### 3. Install the launcher

```
adb -s <box-address>:5555 install -r launcher/build/bs77-launcher.apk
```

`-r` updates in place and keeps the launcher's settings.

### 4. Make BS77 the home screen

```
python tools/debloat.py
```

This switches off the bundled streaming apps and the Google TV home so BS77 becomes the home screen. Nothing is deleted, and `python tools/restore.py` undoes it. If you only want to try the launcher first, skip this step and open it from the apps row; press Home and choose BS77 when Android asks.

### 5. Install the cloud gaming apps

Apps on the Play Store can be installed through the box's own store:

```
python tools/install2.py com.nvidia.geforcenow com.valvesoftware.steamlink com.blacknut.app com.blade.shadowcloudgaming eu.hetko.xbplayer
```

Amazon Luna and Boosteroid are not offered to this box by the Play Store; install their APKs yourself with `adb install` (`adb install-multiple` for split APKs). The launcher shows a tile as installed as soon as its app is present.

### 6. Optional: automatic cache clearing

Grant the launcher one permission over ADB, once:

```
adb -s <box-address>:5555 shell pm grant com.bs77.launcher android.permission.WRITE_SECURE_SETTINGS
```

Then switch on Settings > Automatic cache clearing on the box. Without the grant, that row opens Android's Accessibility page and you enable "BS77 cache cleaner" there instead.

### Updating later

Rebuild with `bash build.sh` and run the install command from step 3 again. Do not use `am force-stop` on the launcher while testing: it switches the cache cleaner off.

### Troubleshooting

- **`adb: device offline` or unauthorized:** reconnect (`adb disconnect`, then `adb connect`) and accept the prompt on the TV.
- **Install fails with a signature mismatch:** the build was signed with a different key than the installed copy. Uninstall (`adb shell pm uninstall com.bs77.launcher`) and install again.
- **Screenshots from `tools/tv.py shot` are black:** the box is asleep; send `adb shell input keyevent KEYCODE_WAKEUP` first.

## State of the box (3 December 2026)

Home screen: BS77 (`com.bs77.launcher`), at 10.1.77.218. Cloud apps installed and shown as tiles:
GeForce NOW, Xbox (the `eu.hetko.xbplayer` app, shown as "Xbox"), Shadow PC, Steam Link, Blacknut,
Amazon Luna (`com.amazon.spiderpork`, installed from its APK) and Boosteroid (`com.boosteroidtv.streaming`, installed from its split APKs).
The Luna and Boosteroid install scripts are in the `bellstation77` folder; both point at 10.1.77.218.

Switched off (not deleted; `pm disable-user`):

- Tubi, YouTube TV, Disney+, Instagram, Haystack News, Paramount+, Hulu, Prime Video, YouTube, YouTube Music, Netflix, Play Games
- `android.autoinstalls.config.soc.amlogic`, `com.google.android.feedback`, `com.android.tv.feedbackconsent`, `com.android.printspooler`
- `com.google.android.apps.tv.launcherx` (Google TV home) and `com.google.android.tungsten.setupwraith` (setup helper)

## What the home screen does

- **Startup:** Montage, Signature, Light bar, Hardware wake, or no startup. Any key skips it. Pick it in Settings > Startup (A previews it).
- **Wake from sleep:** when the box wakes with the launcher in front, the chosen startup plays, then home. It does not ask who is playing, except that a player with a PIN must enter it again before getting back in (even if the startup is switched off); Back there leads to Who's playing. The same applies when you pick your own PIN-protected profile on the Who's playing screen. Turn it off in Settings. If the box fell asleep inside another app, you wake in that app.
- **Players:** "Who's playing?" appears after the startup (switch off in Settings). It stays until a player is chosen: Home and Back do nothing there. Choose a player, or Add player (name on a QWERTY keyboard, pick one of eight gamer avatars with the Avatar key, up to 12 characters, colour pick, then an offer to set a 4 digit PIN). A player with a PIN shows a PIN badge and asks for it when chosen. The PIN is a casual lock to keep family members out of each other's profile; it is not strong security. Name & avatar, Set/Change/Remove PIN and Remove live in Settings > User settings, which shows only the profile you are signed in as; removing a profile that has a PIN asks for the PIN first (no other users are listed or switchable there). Each player keeps their own tile order and last played app; the other settings (startup, status bar, sound) are shared by the whole box. Triple-press Home, or press the remote's Profile button, at any time to switch players; the home screen footer reminds you ("Home ×3 or Profile Switch player"). The Profile button is caught by the BS77 cache cleaner accessibility service (Android would otherwise swallow it), so it needs Automatic cache clearing switched on, and it only works while BS77 is on screen.
- **Last played:** a "Last played" tag, a "Last" badge on the tile, a Continue button, and focus starts on that tile.
- **Pinned games (GeForce NOW, Amazon Luna and Blacknut):** a game can sit under its app's tile and open straight into the game. On the GeForce NOW tile press Down to reach the "Games" chips, Left/Right to choose, A to launch it (the launcher closes GeForce NOW first, because a running app ignores new links). Hold A on a chip to unpin it. The chip you launched last carries a LAST badge. Pins are per player. The launcher cannot read game ids itself, so pin from the PC: open the game's details page in GeForce NOW, then run `python tools/pin_game.py "Warframe"` (the script reads the game id from the box's log and sends it to the launcher). For Amazon Luna open the game on luna.amazon.com in a browser, copy its address (`https://luna.amazon.com/game/<name>/<id>`) and run `python tools/pin_game.py --luna "<address>" "Game name"`; Luna asks who is playing each time it starts, so press A on your Luna profile and the game then starts by itself. Each pin gets a box-art picture from Steam when Steam has the game (needs Pillow on the PC). For Blacknut find the game on blacknut.com/en/games, copy the 24-character id from its address (`/en/game/<id>_name`) and run `python tools/pin_game.py --blacknut <id> "Game name"`; Blacknut then opens the game's "Press A to Play" screen. **Last three Blacknut games:** Blacknut writes each game it starts to the box log, so the Blacknut tile's Games row shows the last three games you played there (newest first), even ones you never pinned. Grant the launcher access once: `adb shell pm grant com.bs77.launcher android.permission.READ_LOGS`. A game the launcher has not met shows as "Blacknut game" until you run `python tools/pin_game.py --sync`, which looks the names up on blacknut.com and sends them (with a Steam picture where there is one) to the box. The box log is short, so the launcher keeps its own history per player. Steam Link, Shadow, Xbox and Boosteroid have no known link that opens a specific game, so they only resume the app; the launcher cannot see which game you played inside an app, only the pinned game it launched last.
- **Status bar:** frame rate (the launcher's own, not the cloud app's), controller battery or "Connected" or "No controller", and the current player. A real controller needs the A, B, X and Y buttons and an analog stick; the box's own remote is ignored. The battery percentage only shows if the controller reports it to Android.
- **Close all and clear caches** (Settings): closes every installed cloud app, then clears each cache one by one while a plain "Tidying up your games" screen covers the work. It takes about a minute for seven apps. The cache part needs Automatic cache clearing switched on; without it the apps are only closed.
- **Tile menu:** hold OK on a tile (only a hold; Up, Down, Menu and the like do nothing) for Move, Force close, Clear cache, Cancel.
  - Move: the tile lifts; use the arrows to slide it along the row and OK to drop it. The order is saved and Settings stays last.
  - Force close ends the app's background processes. An app with a foreground service (audio or video playing) can survive it.
  - Clear cache opens the app's Android storage page. With **Settings > Automatic cache clearing** switched on (press A on the row; it turns the BS77 cache cleaner accessibility service on or off itself, once `pm grant com.bs77.launcher android.permission.WRITE_SECURE_SETTINGS` has been run over adb; without that grant the row opens Android's Accessibility page instead), it presses Clear cache for you, shows "Cache cleared" and returns home. With it off, you press Clear cache yourself. It only presses Clear cache, never Clear data. Force-stopping the launcher switches the service off; press the row again.
- **Logos:** the selected tile shows its logo at the top (Blacknut, GeForce NOW, Luna, Boosteroid, Shadow PC, Steam, Xbox). Files are in `launcher/assets/img/` (`*.svg`). Blacknut, Boosteroid, Shadow and Steam come from their own sites; GeForce NOW, Luna and Xbox come from Wikimedia Commons.
- **Settings are stored on the box** in the launcher's own storage (startup, player, switches, players, tile order, last played per player).

## Speed notes

The box's GPU is weak. The background art settles once (no endless animation), glows use opacity changes instead of big blurs, and nothing forces extra GPU layers. Large shadows, `will-change`, a hardware layer on the web view and off-screen pre-raster all caused black spots and a missing clock, so they were removed. Keep new effects light.

## Known limits

- Playing a different player's account inside GeForce NOW, Luna and the other apps is not switched by the launcher; each app keeps its own sign-in.
- The launcher has no internet permission, so it cannot sign players in with Google or similar.
- Per-player app sign-ins are not saved: each cloud app keeps its own login in its own private storage, which a launcher cannot swap per player.
- Holding OK on the remote could not be tested over ADB; it was confirmed on the real remote.

## Putting it back

With the box reachable over ADB (set `DEV` in `tools/tv.py` if its address changed):

```
python tools/restore.py
adb -s <box-address>:5555 shell pm enable --user 0 com.google.android.tungsten.setupwraith
```

If the box cannot be reached over ADB at all, a factory reset from the box (hold the side button while powering on, or Settings > System > About > Reset) returns it to stock. Nothing was deleted from the system image.
