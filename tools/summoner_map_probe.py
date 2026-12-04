"""At a waypoint (default the Arcane Sanctuary): an automap pair (off/on) to see what's revealed, then ALWAYS save &
exit. Frames: logs/summoner/map/<time>/ (off.png, on.png, lines.png). Another character: D2R_CHARACTER=Smoked.

  python tools/summoner_map_probe.py [--dest wp_catacombs_2]
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bot.config import ROOT  # noqa: E402
from bot.controller import BotError, Controller  # noqa: E402
from bot.durance import to_durance2  # noqa: E402
from bot.io import open_backend  # noqa: E402
from bot.lifecycle import save_and_exit  # noqa: E402
from bot.session import start_session  # noqa: E402
from bot.town import set_players  # noqa: E402
from bot.vision.screen import ScreenClassifier  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dest", default="wp_arcane_sanctuary")
    args = ap.parse_args()
    s = start_session()
    cfg = s.cfg
    out = ROOT / "logs" / "summoner" / "map" / time.strftime("%m%d-%H%M%S")
    out.mkdir(parents=True, exist_ok=True)
    b = open_backend(cfg["game"]["window_title"], launch_exe=cfg["game"]["exe"])
    bot = Controller(b.window, b.capture, b.input, ScreenClassifier.from_config(cfg["vision"]["states"]), s.kill, cfg)
    b.window.focus()
    try:
        from bot import summoner

        to_durance2(bot, say=lambda m: print(m, flush=True), dest=args.dest, merc=True)
        set_players(bot, 1)
        bot.guard(True)
        bot.sleep(1.0)
        bot.input.move(640, 650)
        bot.sleep(0.3)
        off = bot.capture.grab()
        bot.press("tab")
        bot.sleep(0.6)
        on = bot.capture.grab()
        bot.press("tab")
        cv2.imwrite(str(out / "off.png"), off)
        cv2.imwrite(str(out / "on.png"), on)
        cv2.imwrite(str(out / "lines.png"), summoner.map_lines(off, on) * 255)
        print(f"saved {out}", flush=True)
    except BotError as e:
        print(f"stopped: {e}", flush=True)
    finally:
        bot.guard(False)
        if bot.observe() != "main_menu":
            save_and_exit(bot)
        bot.release_all()
        s.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
