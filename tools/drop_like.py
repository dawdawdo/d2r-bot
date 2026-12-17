"""Drop every inventory item whose icon matches a reference cell's icon (2026-12-17: 17 Charged Essences of Hatred
piled up in Blizzaga's inventory because their Materials stack is at 99, and the stowaway never drops orange-named
stack items, so LK runes were left on the floor). One game, in town: inventory open, the reference cell's icon is
matched against all 40 cells (normalized correlation), the matches go through town.drop_cells (stash closed, every
click checked), then save & exit. Frames in logs/drop_like/<time>/.

  python tools/drop_like.py --like 1,0 --dry-run      # list the matches only
  python tools/drop_like.py --like 1,0 --max 18

Run only with the bot stopped and D2R closed on Singularity.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bot.config import ROOT  # noqa: E402
from bot.controller import Controller  # noqa: E402
from bot.io import open_backend  # noqa: E402
from bot.lifecycle import create_game, ensure_main_menu, save_and_exit  # noqa: E402
from bot.session import start_session  # noqa: E402
from bot.town import drop_cells  # noqa: E402
from bot.vision.inventory import COLS, ROWS, cell_center, inventory_open  # noqa: E402
from bot.vision.screen import ScreenClassifier  # noqa: E402

OUT = ROOT / "logs" / "drop_like" / time.strftime("%m%d-%H%M%S")
HALF = 15  # icon crop: 30x30 px around the cell centre (pitch ~38 px)


def icon(frame, c: int, r: int):
    x, y = cell_center(c, r)
    return cv2.cvtColor(frame[y - HALF:y + HALF, x - HALF:x + HALF], cv2.COLOR_BGR2GRAY)


def matches(frame, like: tuple[int, int], threshold: float) -> list[tuple[tuple[int, int], float]]:
    ref = icon(frame, *like)
    out = []
    for c in range(COLS):
        for r in range(ROWS):
            s = float(cv2.matchTemplate(icon(frame, c, r), ref, cv2.TM_CCOEFF_NORMED).max())
            if s >= threshold:
                out.append(((c, r), round(s, 3)))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--like", required=True, help="col,row of an item to drop; same-looking items go too")
    ap.add_argument("--threshold", type=float, default=0.75)  # 12-17 frame: essences 0.83-1.0, others <= 0.55
    ap.add_argument("--max", type=int, default=40, help="refuse if more cells than this match")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    like = tuple(int(v) for v in args.like.split(","))
    OUT.mkdir(parents=True, exist_ok=True)
    s = start_session(backup=True)
    cfg = s.cfg
    b = open_backend(cfg["game"]["window_title"], launch_exe=cfg["game"]["exe"])
    bot = Controller(b.window, b.capture, b.input, ScreenClassifier.from_config(cfg["vision"]["states"]), s.kill, cfg)
    b.window.focus()
    try:
        ensure_main_menu(bot)
        create_game(bot, cfg["game"]["difficulty"])
        bot.wait_for("in_game", 10)
        bot.kill.sleep(2.0)
        bot.press(cfg["hotkeys"]["inventory"])
        bot.kill.sleep(0.6)
        bot.input.move(640, 600)
        bot.kill.sleep(0.4)
        f = bot.capture.grab()
        cv2.imwrite(str(OUT / "01_inventory.png"), f)
        if not inventory_open(f):
            print("stopped: inventory didn't open", flush=True)
            return 1
        found = matches(f, like, args.threshold)
        print(f"MATCHES {len(found)}: {found}", flush=True)
        bot.press(cfg["hotkeys"]["inventory"])
        bot.kill.sleep(0.3)
        if not found or len(found) > args.max:
            print(f"stopped: {len(found)} matches (max {args.max}); nothing dropped", flush=True)
            return 1
        if not args.dry_run:
            n = drop_cells(bot, [cell for cell, _ in found], "drop_like")
            print(f"RESULT dropped {n} of {len(found)}", flush=True)
            bot.press(cfg["hotkeys"]["inventory"])
            bot.kill.sleep(0.6)
            bot.input.move(640, 600)
            bot.kill.sleep(0.4)
            cv2.imwrite(str(OUT / "02_after.png"), bot.capture.grab())
            bot.press(cfg["hotkeys"]["inventory"])
            bot.kill.sleep(0.3)
        return 0
    finally:
        print(f"frames in {OUT}", flush=True)
        if bot.observe() not in ("main_menu", "title"):
            save_and_exit(bot)


if __name__ == "__main__":
    sys.exit(main())
