# BS77 box setup

Work done on the onn 4K Streaming Box (Android 14, 32-bit) that this project was built on.

## What is in this folder

- `setup.py` / `setup.bat` – one-step installer (see Quick start).
- `launcher/` – source of the BS77 home screen app (`com.bs77.launcher`). `launcher/build.py` builds it; the signed app lands in `launcher/build/bs77-launcher.apk`.
- `launcher/signing/` – the signing key and its password. Keep private. Updates to the launcher must be signed with this key.
- `tools/tv.py` – helper for driving the box over ADB. The box address is saved in `box.json` by setup (or set `BS77_BOX`).
- `tools/install2.py` – installs apps through the box's own Play Store.
- `tools/sideload.py` – installs Amazon Luna and Boosteroid from a downloaded file, after checking its signature.
- `tools/debloat.py` – switches off the bundled streaming apps and makes BS77 the home screen.
- `tools/restore.py` – undoes everything `debloat.py` did. `--remove` also uninstalls the launcher.
- `backup/` – package lists taken before any change.

## Quick start

1. Install **Python 3** (python.org, tick "Add python.exe to PATH" on Windows) and **Java** (a JDK 11 or newer, from adoptium.net).
2. On the box, switch on debugging: Settings > System > Developer options > USB debugging (and Wireless/Network debugging). Developer options appears after tapping Settings > System > About > Android TV OS build seven times. Note the box's IP address (About > Status).
3. Run the setup, either with one line that downloads this repository and starts setup for you:
   - **Windows (PowerShell):** `irm https://raw.githubusercontent.com/hnic29/bellstation77/main/install.ps1 | iex`
   - **Mac / Linux:** `curl -fsSL https://raw.githubusercontent.com/hnic29/bellstation77/main/install.sh | sh`

   (It puts everything in a `bellstation77` folder in your home folder. The scripts are short: [install.ps1](install.ps1) and [install.sh](install.sh). Running a script straight from the internet means trusting it, so read it first if you prefer.) Or download the repository yourself and run:
   - **Windows:** double-click `setup.bat`
   - **Mac / Linux:** `python3 setup.py`

The script downloads the Android build tools it needs (about 130 MB, once, into `.sdk/`), builds and signs the launcher, connects to the box (accept the "Allow USB debugging" prompt on the TV), installs the app, grants its permissions, and offers to make BS77 the home screen. It runs in a few minutes and can be run again at any time to update. `python setup.py --box 192.168.1.50 --yes` skips the questions.

Then install your cloud gaming apps on the box from its Play Store. The tile for each app lights up as soon as it is installed. Optional shortcut for the Play Store apps: `python tools/install2.py com.nvidia.geforcenow com.valvesoftware.steamlink com.blacknut.app com.blade.shadowcloudgaming eu.hetko.xbplayer`. Amazon Luna and Boosteroid are not offered by the Play Store on some boxes: setup offers to install them for you from a file you download once from APKMirror (it checks the file is genuinely signed by the app's maker first). Run it again any time with `python tools/sideload.py`.

**Keep `launcher/signing/`** (created by the first build; never uploaded). An update only installs over an existing copy if it is signed with the same key. If you lose it, setup offers to remove the old copy first (its saved settings go with it).

### Manual steps (if you prefer)

- Build only: `python launcher/build.py` (writes `launcher/build/bs77-launcher.apk`).
- Install: `adb connect <box-address>:5555`, then `adb install -r launcher/build/bs77-launcher.apk`.
- Permissions (cache cleaning and Blacknut history): `adb shell pm grant com.bs77.launcher android.permission.WRITE_SECURE_SETTINGS` and `... android.permission.READ_LOGS`; then switch on Settings > Automatic cache clearing on the box.
- Home screen: `python tools/debloat.py` (undo with `python tools/restore.py`).

### Troubleshooting

- **Cannot connect:** the box and this computer must be on the same network, and debugging must be on. Re-run setup and accept the prompt on the TV.
- **Install fails with a signature mismatch:** the build was signed with a different key than the installed copy. Setup offers to uninstall and reinstall.
- **Screenshots from `tools/tv.py shot` are black:** the box is asleep; send `adb shell input keyevent KEYCODE_WAKEUP` first.
- **Updating later:** run `setup.py` again. Do not use `am force-stop` on the launcher while testing: it switches the cache cleaner off.

## State of the box (3 December 2026)

Home screen: BS77 (`com.bs77.launcher`). Cloud apps installed and shown as tiles:
GeForce NOW, Xbox (the `eu.hetko.xbplayer` app, shown as "Xbox"), Shadow PC, Steam Link, Blacknut, PlayStation (PS Remote Play for TV, `com.playstation.remoteplay.tv`, streams from your own PS5 or PS4; Play Store, needs Android TV 12 or newer and a DualSense or DualShock 4),
Amazon Luna (`com.amazon.spiderpork`, installed from its APK) and Boosteroid (`com.boosteroidtv.streaming`, installed from its split APKs).
Both can be installed with `python tools/sideload.py`.

Switched off (not deleted; `pm disable-user`):

- Tubi, YouTube TV, Disney+, Instagram, Haystack News, Paramount+, Hulu, Prime Video, YouTube, YouTube Music, Netflix, Play Games
- `android.autoinstalls.config.soc.amlogic`, `com.google.android.feedback`, `com.android.tv.feedbackconsent`, `com.android.printspooler`
- `com.google.android.apps.tv.launcherx` (Google TV home) and `com.google.android.tungsten.setupwraith` (setup helper)

## What the home screen does

- **Startup:** Montage, Signature, Light bar, Hardware wake, or no startup. Any key skips it. Pick it in Settings > Startup (A previews it).
- **Wake from sleep:** when the box wakes with the launcher in front, the chosen startup plays, then home. It does not ask who is playing, except that a player with a PIN must enter it again before getting back in (even if the startup is switched off); Back there leads to Who's playing. The same applies when you pick your own PIN-protected profile on the Who's playing screen. Turn it off in Settings. If the box fell asleep inside another app, you wake in that app.
- **First start:** a new install welcomes you and walks through it: your name (and avatar and colour), an optional 4 digit PIN, then "Pick your apps" (apps already installed start switched on). Nothing to set up on the PC.
- **Choose apps:** Settings > Choose apps switches each app on or off for the signed-in player; a hidden app disappears from that player's home row. You can switch on an app you have not installed yet; its tile then offers to get it from the Play Store.
- **Blacknut recent games:** Settings > Blacknut recent games (off by default) lets the launcher read the box log to show your last three Blacknut games. Android asks to allow log access each time BS77 starts while it is on, so it stays off unless you want that row.
- **Software updates:** the launcher checks GitHub for a newer release when it reaches home (at most every 6 hours) and offers "Update now". Settings > Software update checks on demand. Update now downloads the release APK and Android asks you to confirm the install; players, PINs and pinned games are kept. `setup.py` switches on the one permission this needs ("install unknown apps" for BS77). Updates only work for a copy signed with the same key as the release; if you built your own copy, run `setup.py` again to update it.
- **Publishing a release (maintainer):** raise `versionCode`/`versionName` in `launcher/AndroidManifest.xml`, commit and push, then `python tools/release.py "what changed"` (needs `gh auth login`). It builds the signed APK and publishes it as release `v<versionCode>`.
- **Players:** "Who's playing?" appears after the startup (switch off in Settings). It stays until a player is chosen: Home and Back do nothing there. Choose a player, or Add player (name on a QWERTY keyboard, pick one of eight gamer avatars with the Avatar key, up to 12 characters, colour pick, then an offer to set a 4 digit PIN). A player with a PIN shows a PIN badge and asks for it when chosen. The PIN is a casual lock to keep family members out of each other's profile; it is not strong security. Name & avatar, Set/Change/Remove PIN and Remove live in Settings > User settings, which shows only the profile you are signed in as; removing a profile that has a PIN asks for the PIN first (no other users are listed or switchable there). Each player keeps their own tile order and last played app; the other settings (startup, status bar, sound) are shared by the whole box. Triple-press Home, or press the remote's Profile button, at any time to switch players; the home screen footer reminds you ("Home ×3 or Profile Switch player"). The Profile button is caught by the BS77 cache cleaner accessibility service (Android would otherwise swallow it), so it needs Automatic cache clearing switched on, and it only works while BS77 is on screen.
- **Last played:** a "Last played" tag, a "Last" badge on the tile, a Continue button, and focus starts on that tile. A "Last played" row of game cards (each with its service icon in the corner) sits above the tiles: press Up to enter it, OK to launch a game, hold OK to remove one. It fills as you launch games and from pinned games.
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
- The launcher's only use of the internet is the update check (GitHub releases). It cannot sign players in with Google or similar.
- Per-player app sign-ins are not saved: each cloud app keeps its own login in its own private storage, which a launcher cannot swap per player.
- Holding OK on the remote could not be tested over ADB; it was confirmed on the real remote.

## Putting it back

With the box reachable over ADB (re-run `setup.py` or edit `box.json` if its address changed):

```
python tools/restore.py
adb -s <box-address>:5555 shell pm enable --user 0 com.google.android.tungsten.setupwraith
```

If the box cannot be reached over ADB at all, a factory reset from the box (hold the side button while powering on, or Settings > System > About > Reset) returns it to stock. Nothing was deleted from the system image.
