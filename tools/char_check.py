"""One game with a character (D2R_CHARACTER): automap and character-sheet frames, an optional ring swap, and the
automap outdoors in Black Marsh. Built 2026-11-28 for Smoked (automap without walls on GLaDOS 11-27; Stephen: swap in
the 37-fire rare ring from shared page 3).

  D2R_CHARACTER=Smoked python tools/char_check.py [--rings] [--marsh | --wp wp_catacombs_2]

New Hell game -> (Act 4 spawn: waypoint to the Rogue Encampment) -> frames: town automap, character sheet ->
--rings: Act 1 stash, Shared tab page 3; hover both ring slots and the stash ring; swap only when the slot shows a
blue (magic) name and the stash cell a yellow (rare) name; frames after every click; a safety click into an empty
stash cell so nothing stays on the cursor; hover both again -> --marsh: waypoint to Black Marsh, automap frame ->
ALWAYS save & exit. Frames: scratch/char_check/. Check the result in the save afterwards.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bot.a1town import back_to_wp, open_stash_a1, town_automap, town_map_off  # noqa: E402
from bot.config import ROOT  # noqa: E402
from bot.controller import BotError, Controller  # noqa: E402
from bot.durance import ensure_automap  # noqa: E402
from bot.io import open_backend  # noqa: E402
from bot.lifecycle import create_game, ensure_main_menu, save_and_exit  # noqa: E402
from bot.session import start_session  # noqa: E402
from bot.town import act1_to, act4_to_act1, close_stash, spawn_act, stash_shown  # noqa: E402
from bot.vision.inventory import inventory_open  # noqa: E402
from bot.vision.screen import ScreenClassifier  # noqa: E402
from bot.vision.tooltip import name_kind  # noqa: E402

OUT = ROOT / "scratch" / "char_check"
RING_SLOTS = {"left": (983, 317), "right": (1128, 317)}  # measured on scratch/gear_swap/02_weapon.png
SX0, SY0, P = 36.6, 87.6, 37.8                          # stash grid (tools/gear_swap.py), shared pages too
STASH_RING = (0, 8)   # shared page 3: rare ring, fire 37 / light 11 / cold 11 / poison 11 (save 2026-11-28 12:13)
SAFETY = (5, 5)       # empty on shared page 3 in that save
RARE = {"lo": [29, 100, 180], "hi": [35, 255, 255]}      # yellow names (rare items)


def cell(c: int, r: int) -> tuple[int, int]:
    return int(round(SX0 + P * (c + 0.5))), int(round(SY0 + P * (r + 0.5)))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rings", action="store_true", help="swap the magic ring for the rare ring on shared page 3")
    ap.add_argument("--marsh", action="store_true", help="waypoint to Black Marsh and frame the automap")
    ap.add_argument("--keys", default="", help="at the waypoint, automap on: press these keys one by one, a frame after each (f10)")
    ap.add_argument("--wp", default="", help="instead of --marsh: this Act I waypoint point (e.g. wp_catacombs_2)")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    s = start_session()  # backs up the saves first
    cfg = s.cfg
    b = open_backend(cfg["game"]["window_title"], launch_exe=cfg["game"]["exe"])
    bot = Controller(b.window, b.capture, b.input, ScreenClassifier.from_config(cfg["vision"]["states"]),
                     s.kill, cfg)
    b.window.focus()
    kinds = {k: v for k, v in cfg["vision"]["labels"].items() if k in ("unique", "set", "magic", "rune")}
    kinds["rare"] = RARE
    n = [0]

    def shot(name: str, park: bool = True):
        if park:
            bot.input.move(640, 650)
        bot.kill.sleep(0.4)
        f = bot.capture.grab()
        n[0] += 1
        cv2.imwrite(str(OUT / f"{n[0]:02d}_{name}.png"), f)
        return f

    def hover(x: int, y: int, name: str) -> str | None:
        bot.input.move(x, y)
        bot.kill.sleep(0.5)
        f = bot.capture.grab()
        n[0] += 1
        cv2.imwrite(str(OUT / f"{n[0]:02d}_hover_{name}.png"), f)
        k = name_kind(f, x, y, kinds)
        print(f"  hover {name} at ({x}, {y}): {k}", flush=True)
        return k

    def click(x: int, y: int, what: str) -> None:
        print(f"  click {what} at ({x}, {y})", flush=True)
        bot.click(x, y)
        bot.kill.sleep(0.7)

    try:
        ensure_main_menu(bot)
        create_game(bot, cfg["game"]["difficulty"])
        bot.wait_for("in_game", 10)
        bot.kill.sleep(1.0)
        act = spawn_act(bot)
        print(f"spawned in Act {act}", flush=True)
        if act == 4:
            act4_to_act1(bot)
        elif act != 1:
            raise BotError(f"spawned in Act {act}: only Act 1 / Act 4 handled")
        bot.act = 1
        town_automap(bot)
        shot("town_automap", park=False)
        town_map_off(bot)
        bot.press("c")
        bot.kill.sleep(0.6)
        shot("sheet")
        bot.press("c")
        bot.kill.sleep(0.4)

        if a.rings:
            if not open_stash_a1(bot):
                raise BotError("stash didn't open")
            bot.click(*cfg["stash"]["shared_tab"])
            bot.kill.sleep(0.5)
            for _ in range(4):
                bot.click(*cfg["stash"]["shared_prev_page"])
                bot.kill.sleep(0.15)
            for _ in range(2):
                bot.click(*cfg["stash"]["shared_next_page"])
                bot.kill.sleep(0.3)
            f = shot("page3")
            if not inventory_open(f):
                raise BotError("inventory panel not open beside the stash")
            slots = {side: hover(*xy, f"ring_{side}") for side, xy in RING_SLOTS.items()}
            target = [side for side, k in slots.items() if k == "magic"]
            in_stash = hover(*cell(*STASH_RING), "stash_ring")
            if len(target) != 1 or in_stash != "rare":
                print(f"  NOT swapping: ring slots {slots}, stash cell {in_stash}", flush=True)
            else:
                side = target[0]
                click(*cell(*STASH_RING), "the rare ring in the stash")
                shot("picked")
                click(*RING_SLOTS[side], f"the {side} ring slot (the magic ring comes to the cursor)")
                shot("swapped")
                click(*cell(*STASH_RING), "the magic ring into the freed stash cell")
                shot("placed")
                click(*cell(*SAFETY), "an empty stash cell (safety)")
                after = {s2: hover(*xy, f"after_ring_{s2}") for s2, xy in RING_SLOTS.items()}
                back = hover(*cell(*STASH_RING), "after_stash_ring")
                print(f"  after: ring slots {after}, stash cell {back}", flush=True)
            bot.input.move(640, 650)
            back_to_wp(bot)

        if a.marsh or a.wp:
            act1_to(bot, a.wp or "wp_black_marsh")
            bot.kill.sleep(0.8)
            shot("marsh_view")
            ensure_automap(bot)
            shot("marsh_automap")
            for k, key in enumerate(a.keys.split(",") if a.keys else []):
                bot.press(key)
                bot.kill.sleep(0.8)
                shot(f"key{k}_{key}")
            bot.press("tab")
            bot.kill.sleep(0.3)
        print(f"frames in {OUT}", flush=True)
    except BotError as e:
        print(f"error: {e}", flush=True)
        bot.save_failure("char_check")
    finally:
        try:
            if stash_shown(bot):
                bot.click(*cell(*SAFETY))  # anything still on the cursor goes into the stash, never the ground
                bot.kill.sleep(0.4)
                close_stash(bot)
        except Exception as e:  # noqa: BLE001
            print(f"cleanup: {e}", flush=True)
        if bot.observe() != "main_menu":
            save_and_exit(bot)
        bot.release_all()
        s.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
