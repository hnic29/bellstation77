"""Pin a GeForce NOW game under its tile on the BS77 home screen.

1. On the box, open the game's details page in GeForce NOW (My Library > the game).
2. Run:  python pin_game.py "Warframe"
   The script reads the game's id from the box's log, then tells the launcher to pin it
   for the player who is signed in. Pinned games show under the tile: press Down to pick one.
   To see which game the box last looked at without pinning: python pin_game.py --show
"""
import re, sys, urllib.parse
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


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    gid = last_game_id()
    if not gid:
        print("No game page seen in the box log. Open a game's details page in GeForce NOW first.")
        return 1
    if sys.argv[1] == "--show":
        print(gid)
        return 0
    name = " ".join(sys.argv[1:]).replace("|", " ")[:40]
    out = adb("shell", "am", "start", "-n", "com.bs77.launcher/.MainActivity", "--es", "pin", '"gfn|%s|%s"' % (name, gid))
    print("Pinned %s (%s)" % (name, gid) if "Error" not in out else out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
