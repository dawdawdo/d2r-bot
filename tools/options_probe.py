"""Look at (and click through) the main menu's Options pages, to learn where a setting's row is before the bot sets
it through the menu (gamesettings.py rule: never write Settings.json). 2026-12-13: Video tab for GLaDOS's heat plan
(Framerate Cap, quality settings). Run with the bot stopped; D2R is left at the main menu.

  python tools/options_probe.py look --tab 600,110                    # Options, click the tab, frame; + scrolled frames
  python tools/options_probe.py click --tab 600,110 --at 706,300 --times 2 --apply   # arrow clicks, Apply, print diff

Frames go to logs/options_probe/<time>/; `click` prints the Settings.json keys that changed (read only).
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bot.config import ROOT, load_config  # noqa: E402
from bot.controller import Controller  # noqa: E402
from bot.gamesettings import APPLY, OPTIONS_BUTTON, SCROLL_ARROW, read_settings  # noqa: E402
from bot.io import open_backend  # noqa: E402
from bot.session import start_session  # noqa: E402
from bot.vision.screen import ScreenClassifier  # noqa: E402

OUT = ROOT / "logs" / "options_probe" / time.strftime("%m%d-%H%M%S")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("look", "click"))
    ap.add_argument("--tab", required=True)
    ap.add_argument("--scroll", type=int, default=0, help="scrollbar down-arrow clicks before acting")
    ap.add_argument("--at", action="append", default=[], help="click: x,y (repeatable, in order)")
    ap.add_argument("--times", type=int, default=1)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--shots", type=int, default=3, help="look: frames, one more scroll page each")
    args = ap.parse_args()
    xy = lambda s: tuple(int(v) for v in s.split(","))  # noqa: E731
    cfg = load_config()
    OUT.mkdir(parents=True, exist_ok=True)
    s = start_session(cfg)
    b = open_backend(cfg["game"]["window_title"], launch_exe=cfg["game"]["exe"])
    bot = Controller(b.window, b.capture, b.input, ScreenClassifier.from_config(cfg["vision"]["states"]), s.kill, cfg)
    b.window.focus()
    n = 0

    def shot(name):
        nonlocal n
        bot.input.move(1200, 690)
        bot.kill.sleep(0.6)
        n += 1
        cv2.imwrite(str(OUT / f"{n:02d}_{name}.png"), bot.capture.grab())

    try:
        for _ in range(40):
            if bot.observe() == "main_menu":
                break
            bot.kill.sleep(1.0)
        shot("menu")
        before = read_settings(cfg)
        bot.click(*OPTIONS_BUTTON)
        bot.kill.sleep(1.5)
        bot.click(*xy(args.tab))
        bot.kill.sleep(1.0)
        for _ in range(args.scroll):
            bot.click(*SCROLL_ARROW)
            bot.kill.sleep(0.35)
        if args.what == "look":
            shot("tab")
            for i in range(args.shots - 1):
                for _ in range(6):
                    bot.click(*SCROLL_ARROW)
                    bot.kill.sleep(0.3)
                shot(f"scrolled{i + 1}")
        else:
            for at in args.at:
                for _ in range(args.times):
                    bot.click(*xy(at))
                    bot.kill.sleep(0.5)
            shot("clicked")
            if args.apply:
                bot.click(*APPLY)
                bot.kill.sleep(1.5)
                shot("applied")
            after = read_settings(cfg)
            print("CHANGED", {k: (before.get(k), after.get(k)) for k in after if before.get(k) != after.get(k)}, flush=True)
        bot.press("esc")
        bot.kill.sleep(1.0)
        shot("closed")
    finally:
        print(f"frames in {OUT}", flush=True)
        bot.release_all()
        s.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
