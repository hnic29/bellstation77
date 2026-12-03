# BS77 box setup

Work done on the onn 4K Streaming Box (Android 14, 32-bit) that was at 10.1.77.218.

## What is in this folder

- `launcher/` – source of the BS77 home screen app (`com.bs77.launcher`). Build with `bash build.sh`; the signed app lands in `launcher/build/bs77-launcher.apk`.
- `launcher/signing/` – the signing key and its password. Keep private. Updates to the launcher must be signed with this key.
- `tools/tv.py` – helper for driving the box over ADB. The box address is the `DEV` line at the top; change it if the box gets a new address.
- `tools/install2.py` – installs apps through the box's own Play Store.
- `tools/debloat.py` – switches off the bundled streaming apps and makes BS77 the home screen.
- `tools/restore.py` – undoes everything `debloat.py` did. `--remove` also uninstalls the launcher.
- `backup/` – package lists taken before any change.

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
- **Wake from sleep:** when the box wakes with the launcher in front, the chosen startup plays, then home. It does not ask who is playing. Turn it off in Settings. If the box fell asleep inside another app, you wake in that app.
- **Players:** "Who's playing?" appears after the startup (switch off in Settings). Add, rename (name up to 12 characters, colour pick) and remove players there; press Down on a player for Rename and Remove. Each player keeps their own last played app. Triple-press Home at any time to switch players.
- **Last played:** a "Last played" tag, a "Last" badge on the tile, a Continue button, and focus starts on that tile.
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
- Holding OK on the remote could not be tested over ADB; it was confirmed on the real remote.

## Putting it back

With the box reachable over ADB (set `DEV` in `tools/tv.py` if its address changed):

```
python tools/restore.py
adb -s <box-address>:5555 shell pm enable --user 0 com.google.android.tungsten.setupwraith
```

If the box cannot be reached over ADB at all, a factory reset from the box (hold the side button while powering on, or Settings > System > About > Reset) returns it to stock. Nothing was deleted from the system image.
