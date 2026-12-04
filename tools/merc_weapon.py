"""Move a merc's weapon between characters through the shared stash (2026-12-04: Stephen "steal the Insight polearm
from the Warlock" for Smoked's merc). Step by step, a frame saved after every click; ALWAYS saves & exits.

  python tools/merc_weapon.py look --char Damon --merc-key f3    # frames of the merc + inventory panels only
  python tools/merc_weapon.py take --char Damon --merc-key f3    # merc weapon -> shared stash page 1 (Act 3 town)
  D2R_CHARACTER=Smoked python tools/merc_weapon.py give --merc-key f3 --at X,Y --act 1   # stash -> merc weapon

The hireling panel is F3 in Stephen's key files (<char>.key command 54; 'o' is unbound). A 2x4 polearm needs inventory
columns 0-1 free: `--park` ctrl+clicks the item at inventory (0, 0) into the stash first and brings it back after
(Damon's Diadem). Never clicks the play area while an item is on the cursor (a click there drops it): every click is
on a panel, and each step checks its frame before the next one.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bot.config import ROOT, load_config  # noqa: E402
from bot.controller import BotError, Controller  # noqa: E402
from bot.io import open_backend  # noqa: E402
from bot.lifecycle import create_game, save_and_exit  # noqa: E402
from bot.town import _ctrl_click, close_stash, open_stash, stash_shown, walk_route  # noqa: E402
from bot.session import start_session  # noqa: E402
from bot.vision.inventory import cell_center, inventory_open, is_empty  # noqa: E402
from bot.vision.screen import ScreenClassifier  # noqa: E402

OUT = ROOT / "logs" / "merc_weapon" / time.strftime("%m%d-%H%M%S")


class Steps:
    def __init__(self, bot: Controller):
        self.bot, self.n = bot, 0

    def shot(self, name: str, park: bool = False):
        if park:
            self.bot.input.move(640, 600)  # between the panels, off the belt (a ctrl+click there drops a potion)
        self.bot.kill.sleep(0.6)
        f = self.bot.capture.grab()
        self.n += 1
        cv2.imwrite(str(OUT / f"{self.n:02d}_{name}.png"), f)
        print(f"  frame {self.n:02d}_{name}", flush=True)
        return f


def free_cols(f) -> list[int]:
    """Inventory columns whose 4 cells all look empty."""
    return [c for c in range(10) if all(is_empty(f, c, r) for r in range(4))]


SLOT = (80, 205)              # the merc panel's weapon slot (left), full-res client px (2026-12-04 Damon's frame)
SLOT_BOX = (46, 132, 68, 148)  # its interior (x, y, w, h): bright blade pixels 0.041 with the polearm, 0 empty
POLE_AT = (905, 426)          # cursor spot that drops a 2x4 item into inventory columns 0-1 (its centre)
_MERC_T: list = []


def merc_open(f) -> bool:
    if not _MERC_T:
        _MERC_T.append(cv2.imread(str(ROOT / "bot" / "assets" / "templates" / "merc_open.png")))
    return float(cv2.matchTemplate(f[10:70, 120:330], _MERC_T[0], cv2.TM_CCOEFF_NORMED).max()) >= 0.8


def slot_full(f) -> bool:
    x, y, w, h = SLOT_BOX
    g = cv2.cvtColor(f[y:y + h, x:x + w], cv2.COLOR_BGR2GRAY)
    return float((g > 90).mean()) > 0.015


def cols_full(f, cols=(0, 1)) -> bool:
    """A polearm in columns 0-1. Its thin art leaves some of the 8 cells looking empty (12-04: 4 of 8 read empty),
    so: at least 3 cells show something."""
    return sum(not is_empty(f, c, r) for c in cols for r in range(4)) >= 3


def changed_center(a, b, region=(20, 80, 400, 400)) -> tuple[int, int] | None:
    """Centre of what changed between two stash frames in the left panel (where an item went / left)."""
    x, y, w, h = region
    d = cv2.absdiff(cv2.cvtColor(a[y:y + h, x:x + w], cv2.COLOR_BGR2GRAY),
                    cv2.cvtColor(b[y:y + h, x:x + w], cv2.COLOR_BGR2GRAY))
    m = (d > 40).astype("uint8")
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5)))
    pts = cv2.findNonZero(m)
    if pts is None or len(pts) < 100:
        return None
    bx, by, bw, bh = cv2.boundingRect(pts)
    print(f"  stash change box x {x + bx}..{x + bx + bw} y {y + by}..{y + by + bh}", flush=True)
    return x + bx + bw // 2, y + by + bh // 2


class Abort(BotError):
    pass


def need(ok: bool, what: str) -> None:
    if not ok:
        raise Abort(what)


def shared_page_1(bot: Controller) -> None:
    sc = bot.cfg["stash"]
    bot.click(*sc["shared_tab"])
    bot.kill.sleep(0.4)
    for _ in range(4):
        bot.click(*sc["shared_prev_page"])
        bot.kill.sleep(0.2)


def panels(bot: Controller, st: Steps, key: str, name: str):
    """Inventory + merc panels open (both checked)."""
    bot.press(bot.cfg["hotkeys"]["inventory"])
    bot.kill.sleep(0.4)
    bot.press(key)
    f = st.shot(name, park=True)
    need(inventory_open(f) and merc_open(f), f"{name}: inventory {inventory_open(f)}, merc panel {merc_open(f)}")
    return f


def close_all(bot: Controller, st: Steps, name: str):
    for _ in range(3):
        f = st.shot(name, park=True)
        if not (inventory_open(f) or merc_open(f) or stash_shown(bot)):
            return f
        bot.press("esc")
    raise Abort(f"{name}: panels won't close")


def take(bot: Controller, st: Steps, key: str, park: bool) -> dict:
    out: dict = {}
    walk_route(bot, bot.cfg["town"]["route"])  # Act 3: the stash is beside the waypoint at the route's end
    if park:
        need(open_stash(bot), "stash didn't open")
        shared_page_1(bot)
        a = st.shot("stash_page1", park=True)
        need(not is_empty(a, 0, 0), "nothing at inventory (0, 0) to park")
        _ctrl_click(bot, *cell_center(0, 0))
        b = st.shot("parked", park=True)
        need(all(is_empty(b, c, r) for c in (0, 1) for r in range(4)), "columns 0-1 not free after parking")
        out["parked_at"] = changed_center(a, b)
        need(out["parked_at"] is not None, "parked item not seen in the stash")
        need(close_stash(bot), "stash won't close")
    f = panels(bot, st, key, "panels")
    need(slot_full(f), "the merc's weapon slot looks empty")
    need(not any(not is_empty(f, c, r) for c in (0, 1) for r in range(4)), "inventory columns 0-1 aren't free")
    bot.click(*SLOT)                       # weapon -> cursor
    f = st.shot("weapon_on_cursor", park=False)
    bot.click(*POLE_AT)                    # cursor -> inventory columns 0-1
    f = st.shot("weapon_in_inventory", park=True)
    if not cols_full(f):
        bot.click(*SLOT)                   # put it back on the merc rather than carry it on the cursor
        st.shot("put_back", park=True)
        raise Abort("the weapon didn't land in inventory columns 0-1 (put back on the merc)")
    need(not slot_full(f), "the merc still shows a weapon")
    close_all(bot, st, "closed")
    need(open_stash(bot), "stash didn't open (2nd)")
    shared_page_1(bot)
    a = st.shot("stash_again", park=True)
    _ctrl_click(bot, *cell_center(0, 1))   # weapon -> shared page 1
    b = st.shot("weapon_stashed", park=True)
    need(all(is_empty(b, c, r) for c in (0, 1) for r in range(4)), "the weapon didn't leave the inventory")
    out["weapon_at"] = changed_center(a, b)
    if park and out.get("parked_at"):
        _ctrl_click(bot, *out["parked_at"])  # the parked item back to the inventory
        c = st.shot("unparked", park=True)
        need(not is_empty(c, 0, 0), "the parked item didn't come back to inventory (0, 0)")
    close_stash(bot)
    return out


def finish(bot: Controller, st: Steps, unpark: tuple[int, int] | None) -> dict:
    """The weapon already in inventory columns 0-1 (a take that stopped after that step): stash it on shared page 1,
    then ctrl+click the parked item at `unpark` back into the inventory."""
    out: dict = {}
    walk_route(bot, bot.cfg["town"]["route"])
    need(open_stash(bot), "stash didn't open")
    shared_page_1(bot)
    a = st.shot("stash_page1", park=True)
    need(cols_full(a), "no weapon in inventory columns 0-1")
    _ctrl_click(bot, *cell_center(0, 1))
    b = st.shot("weapon_stashed", park=True)
    need(all(is_empty(b, c, r) for c in (0, 1) for r in range(4)), "the weapon didn't leave the inventory")
    out["weapon_at"] = changed_center(a, b)
    if unpark:
        _ctrl_click(bot, *unpark)
        c = st.shot("unparked", park=True)
        need(not all(is_empty(c, cc, r) for cc in (0, 1) for r in range(2)), "the parked item didn't come back")
        out["unparked"] = True
    close_stash(bot)
    return out


def give(bot: Controller, st: Steps, key: str, at: tuple[int, int] | None) -> dict:
    """`at` None: the weapon is already in inventory columns 0-1 (a give that stopped after the stash step)."""
    from bot.town import merc_alive

    if not merc_alive(bot):  # a dead merc's panel doesn't open (12-04: Smoked's died in the last nmandy run)
        from bot.a1town import revive_merc_a1

        need(getattr(bot, "act", 3) == 1 and revive_merc_a1(bot), "the merc is dead and wasn't revived")
        st.shot("revived", park=True)
    if at is not None:
        need(open_stash(bot), "stash didn't open")
        shared_page_1(bot)
        a = st.shot("stash_page1", park=True)
        need(not any(not is_empty(a, c, r) for c in (0, 1) for r in range(4)), "inventory columns 0-1 aren't free")
        _ctrl_click(bot, *at)                  # weapon -> inventory
        b = st.shot("weapon_in_inventory", park=True)
        need(cols_full(b), "the weapon didn't come to inventory columns 0-1")
        need(close_stash(bot), "stash won't close")
    f = panels(bot, st, key, "panels")
    need(not slot_full(f), "the merc already holds a weapon")
    need(cols_full(f), "no weapon in inventory columns 0-1")
    bot.click(*cell_center(0, 1))          # weapon -> cursor
    st.shot("weapon_on_cursor", park=False)
    bot.click(*SLOT)                       # cursor -> merc
    f = st.shot("equipped", park=True)
    if not slot_full(f) or not all(is_empty(f, c, r) for c in (0, 1) for r in range(4)):
        if all(is_empty(f, c, r) for c in (0, 1) for r in range(4)) and not slot_full(f):
            bot.click(*POLE_AT)            # still on the cursor (merc can't use it?): back to the inventory
            st.shot("back_in_inventory", park=True)
        raise Abort("the merc didn't take the weapon")
    close_all(bot, st, "closed")
    return {"equipped": True}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("look", "take", "finish", "give"))
    ap.add_argument("--char", default="", help="character (default: D2R_CHARACTER profile / config)")
    ap.add_argument("--difficulty", default="")
    ap.add_argument("--merc-key", default="f3")
    ap.add_argument("--park", action="store_true", help="take: park inventory (0, 0) in the stash meanwhile")
    ap.add_argument("--at", default="", help="give: x,y of the weapon on shared stash page 1 (from take's output)")
    ap.add_argument("--act", type=int, default=3)
    ap.add_argument("--unpark", default="", help="finish: x,y of the parked item on shared stash page 1")
    args = ap.parse_args()
    cfg = load_config()
    if args.char:
        cfg["game"]["character"] = args.char
    diff = args.difficulty or cfg["game"].get("difficulty", "hell")
    OUT.mkdir(parents=True, exist_ok=True)
    s = start_session(cfg)
    b = open_backend(cfg["game"]["window_title"], launch_exe=cfg["game"]["exe"])
    bot = Controller(b.window, b.capture, b.input, ScreenClassifier.from_config(cfg["vision"]["states"]), s.kill, cfg)
    b.window.focus()
    st = Steps(bot)
    try:
        create_game(bot, diff)
        bot.act = args.act
        bot.kill.sleep(2.0)
        st.shot("town", park=True)
        if args.what == "look":
            bot.press(cfg["hotkeys"]["inventory"])
            st.shot("inventory", park=True)
            bot.press(args.merc_key)
            st.shot("merc_and_inventory", park=True)
            bot.press("esc")
            st.shot("closed", park=True)
        elif args.what == "finish":
            up = tuple(int(v) for v in args.unpark.split(",")) if args.unpark else None
            print(f"RESULT {finish(bot, st, up)}", flush=True)
        elif args.what == "take":
            print(f"RESULT {take(bot, st, args.merc_key, args.park)}", flush=True)
        else:
            at = tuple(int(v) for v in args.at.split(",")) if args.at else None
            print(f"RESULT {give(bot, st, args.merc_key, at)}", flush=True)
        print(f"frames in {OUT}", flush=True)
    except BotError as e:
        print(f"stopped: {e}", flush=True)
    finally:
        try:
            if bot.observe() not in ("main_menu", "title"):
                save_and_exit(bot)
        finally:
            bot.release_all()
            s.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
