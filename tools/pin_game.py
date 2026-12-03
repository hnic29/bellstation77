"""Pin a GeForce NOW game under its tile on the BS77 home screen.

1. On the box, open the game's details page in GeForce NOW (My Library > the game).
2. Run:  python pin_game.py "Warframe"
   The script reads the game's id from the box's log, then tells the launcher to pin it
   for the player who is signed in. Pinned games show under the tile: press Down to pick one.
   To see which game the box last looked at without pinning: python pin_game.py --show
"""
import base64, io, json, re, sys, urllib.parse, urllib.request
from tv import adb

ID = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"


def last_game_id():
    log = adb("logcat", "-d")
    found = None
    for m in re.finditer(r"variables=(%7B\S+)", log):
        v = urllib.parse.unquote(m.group(1))
        g = re.search(r'"appIds":\["(' + ID + r')"\]', v)
        if g:
            found = g.group(1)
    return found


def thumbnail(name):
    """A small box-art picture for the game, from Steam's public store (needs Pillow). None if not found."""
    try:
        from PIL import Image
        q = urllib.parse.quote(name)
        d = json.load(urllib.request.urlopen("https://store.steampowered.com/api/storesearch/?term=%s&cc=us&l=en" % q, timeout=20))
        items = d.get("items") or []
        hit = next((i for i in items if i["name"].lower() == name.lower()), items[0] if items else None)
        if not hit:
            return None
        img = Image.open(io.BytesIO(urllib.request.urlopen("https://cdn.akamai.steamstatic.com/steam/apps/%d/header.jpg" % hit["id"], timeout=20).read())).convert("RGB")
        img = img.resize((320, 174))
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=62)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    except Exception as e:
        print("No thumbnail (%s)" % e)
        return None


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    if sys.argv[1] == "--sync":
        # python pin_game.py --sync   Names the Blacknut games played on the box (from its log) so the home row can show them.
        ids = []
        for m in re.finditer(r'__android_play.*?"game":"([0-9a-f]{24})"', adb("logcat", "-d", "ReactNativeHandler:I", "*:S")):
            if m.group(1) not in ids:
                ids.append(m.group(1))
        for gid in ids[-6:]:
            try:
                req = urllib.request.Request("https://www.blacknut.com/en/game/" + gid, headers={"User-Agent": "Mozilla/5.0"})
                html = urllib.request.urlopen(req, timeout=20).read().decode("utf8", "ignore")
                t = re.search(r"<title>([^<]*?)(?: - Video Game)?</title>", html)
                name = re.sub(r"&#?\w+;", "", t.group(1)).strip()[:40].replace("|", " ") if t else ""
            except Exception as e:
                print("%s: could not look up (%s)" % (gid, e))
                continue
            if not name:
                continue
            th = thumbnail(name)
            adb("shell", "am", "start", "-n", "com.bs77.launcher/.MainActivity", "--es", "pin", '"meta|black|%s|%s|%s"' % (gid, name, th or ""))
            print("Named %s%s" % (name, "" if th else " (no picture)"))
        return 0
    if sys.argv[1] == "--luna":
        # python pin_game.py --luna "https://luna.amazon.com/game/<slug>/<ASIN>" "Game name"
        m = re.match(r"https://luna\.amazon\.com/game/([a-z0-9-]+)/(B0[A-Z0-9]{8})", sys.argv[2] if len(sys.argv) > 2 else "")
        if not m or len(sys.argv) < 4:
            print('usage: python pin_game.py --luna "https://luna.amazon.com/game/<slug>/<ASIN>" "Game name"')
            return 1
        name = " ".join(sys.argv[3:]).replace("|", " ")[:40]
        th = thumbnail(name)
        out = adb("shell", "am", "start", "-n", "com.bs77.launcher/.MainActivity", "--es", "pin", '"luna|%s|%s/%s|%s"' % (name, m.group(1), m.group(2), th or ""))
        print("Pinned %s under Amazon Luna%s" % (name, "" if th else " without a picture") if "Error" not in out else out)
        return 0
    if sys.argv[1] == "--blacknut":
        # python pin_game.py --blacknut "<game id or blacknut.com game address>" "Game name"
        m = re.search(r"([0-9a-f]{24})", sys.argv[2] if len(sys.argv) > 2 else "")
        if not m or len(sys.argv) < 4:
            print('usage: python pin_game.py --blacknut "<24-character game id or blacknut.com game address>" "Game name"')
            return 1
        name = " ".join(sys.argv[3:]).replace("|", " ")[:40]
        th = thumbnail(name)
        out = adb("shell", "am", "start", "-n", "com.bs77.launcher/.MainActivity", "--es", "pin", '"black|%s|%s|%s"' % (name, m.group(1), th or ""))
        print("Pinned %s under Blacknut%s" % (name, "" if th else " without a picture") if "Error" not in out else out)
        return 0
    gid = last_game_id()
    if not gid:
        print("No game page seen in the box log. Open a game's details page in GeForce NOW first.")
        return 1
    if sys.argv[1] == "--show":
        print(gid)
        return 0
    name = " ".join(sys.argv[1:]).replace("|", " ")[:40]
    th = thumbnail(name)
    out = adb("shell", "am", "start", "-n", "com.bs77.launcher/.MainActivity", "--es", "pin", '"gfn|%s|%s|%s"' % (name, gid, th or ""))
    print("Pinned %s (%s)%s" % (name, gid, "" if th else " without a picture") if "Error" not in out else out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
