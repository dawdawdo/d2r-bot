"""Move body armor (and a merc's weapon) between characters through the shared stash (2026-12-07: Stephen "I kept all
the gear on Myrissa. Feel free to take what you need from her": Smoked's Enigma back for nmandy's Teleport, Insight back
for his merc). One game per command, a frame after every click (logs/gear_move/<time>/); ALWAYS saves & exits.

  python tools/gear_move.py to-act1 --char Myrissa --difficulty hell         # A4 spawn -> waypoint -> Rogue Encampment
  python tools/gear_move.py take-armor --char Myrissa --difficulty hell      # body armor -> inventory -> shared page 1
  python tools/gear_move.py take-weapon --char Myrissa --difficulty hell     # (revive at Kashya) merc weapon -> stash
  python tools/gear_move.py give-armor --char Smoked --difficulty nightmare --at X,Y   # stash -> inventory -> body

All in Act 1 (the Rogue Encampment: bot/a1town.py finds the stash and Kashya). Every click is on a panel; an item that
doesn't land where it should goes back where it came from, never onto the play area (a click there drops it).
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import tools.merc_weapon as mw  # noqa: E402
from bot.config import ROOT, load_config  # noqa: E402
from bot.controller import BotError, Controller  # noqa: E402
from bot.io import open_backend  # noqa: E402
from bot.lifecycle import create_game, save_and_exit  # noqa: E402
from bot.session import start_session  # noqa: E402
from bot.town import _ctrl_click, close_stash, open_stash, open_a4_wp, spawn_act, wp_travel  # noqa: E402
from bot.vision.inventory import cell_center, inventory_open, is_empty  # noqa: E402
from bot.vision.screen import ScreenClassifier  # noqa: E402

OUT = ROOT / "logs" / "gear_move" / time.strftime("%m%d-%H%M%S")
TORSO = (1056, 222)                # body armor slot on the inventory panel (Myrissa's frame 12-07: box 1015-1097, 163-282)
TORSO_BOX = (1025, 175, 62, 95)    # its interior: bright pixels 0.43 with Enigma on
ARMOR_AT = (905, 407)              # cursor spot that drops a 2x3 item into inventory columns 0-1, rows 0-2
ARMOR_CELLS = [(c, r) for c in (0, 1) for r in range(3)]

need, Abort = mw.need, mw.Abort


def torso_bright(f) -> float:
    x, y, w, h = TORSO_BOX
    return float((cv2.cvtColor(f[y:y + h, x:x + w], cv2.COLOR_BGR2GRAY) > 90).mean())


def torso_full(f) -> bool:
    return torso_bright(f) > 0.15


def armor_in_cols(f) -> bool:
    return sum(not is_empty(f, c, r) for c, r in ARMOR_CELLS) >= 4


def cols_free(f, rows=4) -> bool:
    return all(is_empty(f, c, r) for c in (0, 1) for r in range(rows))


def inventory_panel(bot: Controller, st, name: str):
    bot.press(bot.cfg["hotkeys"]["inventory"])
    f = st.shot(name, park=True)
    need(inventory_open(f), f"{name}: inventory panel not open")
    return f


def to_act1(bot: Controller, st) -> dict:
    act = spawn_act(bot)
    if act == 1:
        return {"act": 1, "moved": False}
    need(act == 4, f"spawned in act {act}, not 4: not handled")
    open_a4_wp(bot)
    st.shot("wp_menu", park=False)
    wp_travel(bot, "wp_tab_act1", "wp_town")
    bot.kill.sleep(1.0)
    st.shot("act1", park=True)
    need(spawn_act(bot) == 1, "not in the Rogue Encampment after the waypoint")
    return {"act": 1, "moved": True}


def take_armor(bot: Controller, st) -> dict:
    f = inventory_panel(bot, st, "inventory")
    print(f"  torso bright {torso_bright(f):.3f}", flush=True)
    need(torso_full(f), "no body armor on her")
    need(cols_free(f, 3), "inventory columns 0-1 (rows 0-2) aren't free")
    bot.click(*TORSO)                       # armor -> cursor
    f = st.shot("armor_on_cursor", park=False)
    bot.click(*ARMOR_AT)                    # cursor -> inventory columns 0-1
    f = st.shot("armor_in_inventory", park=True)
    print(f"  torso bright now {torso_bright(f):.3f}", flush=True)
    if not armor_in_cols(f) or torso_full(f):
        if not armor_in_cols(f) and not torso_full(f):
            bot.click(*TORSO)               # still on the cursor: back on her
            st.shot("put_back", park=True)
        raise Abort("the armor didn't land in inventory columns 0-1")
    mw.close_all(bot, st, "closed")
    need(open_stash(bot), "stash didn't open")
    mw.shared_page_1(bot)
    a = st.shot("stash_page1", park=True)
    _ctrl_click(bot, *cell_center(0, 1))    # armor -> shared page 1
    b = st.shot("armor_stashed", park=True)
    need(cols_free(b, 3), "the armor didn't leave the inventory")
    at = mw.changed_center(a, b)
    close_stash(bot)
    return {"armor_at": at}


def take_weapon(bot: Controller, st, key: str) -> dict:
    from bot.a1town import revive_merc_a1
    from bot.town import merc_alive

    if not merc_alive(bot):
        need(revive_merc_a1(bot), "the merc is dead and wasn't revived")
        st.shot("revived", park=True)
    mw.walk_route = lambda *a, **k: None    # take() walks the Act 3 route first; here she's in Act 1
    return mw.take(bot, st, key, park=False)


def give_armor(bot: Controller, st, at: tuple[int, int]) -> dict:
    need(open_stash(bot), "stash didn't open")
    mw.shared_page_1(bot)
    a = st.shot("stash_page1", park=True)
    need(cols_free(a, 3), "inventory columns 0-1 (rows 0-2) aren't free")
    _ctrl_click(bot, *at)                   # armor -> inventory
    b = st.shot("armor_in_inventory", park=True)
    need(armor_in_cols(b), "the armor didn't come to inventory columns 0-1")
    need(close_stash(bot), "stash won't close")
    f = inventory_panel(bot, st, "inventory")
    print(f"  torso bright {torso_bright(f):.3f}", flush=True)
    need(torso_bright(f) < 0.06, "the body armor slot isn't empty")
    bot.click(*cell_center(0, 1))           # armor -> cursor
    st.shot("armor_on_cursor", park=False)
    bot.click(*TORSO)                       # cursor -> body
    f = st.shot("equipped", park=True)
    print(f"  torso bright now {torso_bright(f):.3f}", flush=True)
    if not torso_full(f) or not cols_free(f, 3):
        if not torso_full(f) and cols_free(f, 3):
            bot.click(*ARMOR_AT)            # still on the cursor (can't wear it?): back to the inventory
            st.shot("back_in_inventory", park=True)
        raise Abort("the armor didn't go on")
    mw.close_all(bot, st, "closed")
    return {"equipped": True}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("to-act1", "take-armor", "take-weapon", "give-armor"))
    ap.add_argument("--char", required=True)
    ap.add_argument("--difficulty", required=True)
    ap.add_argument("--merc-key", default="f3")
    ap.add_argument("--at", default="", help="give-armor: x,y of the armor on shared stash page 1")
    args = ap.parse_args()
    cfg = load_config()
    cfg["game"]["character"] = args.char
    OUT.mkdir(parents=True, exist_ok=True)
    mw.OUT = OUT
    s = start_session(cfg)
    b = open_backend(cfg["game"]["window_title"], launch_exe=cfg["game"]["exe"])
    bot = Controller(b.window, b.capture, b.input, ScreenClassifier.from_config(cfg["vision"]["states"]), s.kill, cfg)
    b.window.focus()
    st = mw.Steps(bot)
    try:
        create_game(bot, args.difficulty)
        bot.kill.sleep(2.0)
        st.shot("town", park=True)
        if args.what == "to-act1":
            res = to_act1(bot, st)
        else:
            need(spawn_act(bot) == 1, "not in the Rogue Encampment (run to-act1 first)")
            bot.act = 1
            if args.what == "take-armor":
                res = take_armor(bot, st)
            elif args.what == "take-weapon":
                res = take_weapon(bot, st, args.merc_key)
            else:
                need(bool(args.at), "--at x,y needed")
                res = give_armor(bot, st, tuple(int(v) for v in args.at.split(",")))
        print(f"RESULT {res}", flush=True)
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
