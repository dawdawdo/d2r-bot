"""Go to learned stops of a level and save full-size frames there with the automap hidden (to check by eye for stairs
the label scans missed, 2026-12-04 Smoked's Catacombs 2). ALWAYS saves & exits.

  D2R_CHARACTER=Smoked python tools/look_at_stops.py --folder cata2_auto --stops 70,121 [--dest wp_catacombs_2]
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
from bot.durance import (AutomapOdometer, StopGraph, Walker, _MapHidden, ensure_automap,  # noqa: E402
                         to_durance2, use_style)
from bot.io import open_backend  # noqa: E402
from bot.vision.tooltip import find_tooltip  # noqa: E402
from bot.lifecycle import save_and_exit  # noqa: E402
from bot.session import start_session  # noqa: E402
from bot.vision.screen import ScreenClassifier  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--folder", default="cata2_auto")
    ap.add_argument("--stops", required=True, help="comma list of stop numbers")
    ap.add_argument("--dest", default="wp_catacombs_2")
    ap.add_argument("--style", default="tunnel")
    ap.add_argument("--hover", default="", help="x0,y0,x1,y1: hover this screen box (map hidden) for tooltips")
    args = ap.parse_args()
    use_style(args.style)
    s = start_session()
    cfg = s.cfg
    fold = ROOT / "maps" / cfg["game"]["route"] / args.folder
    out = ROOT / "logs" / "look" / time.strftime("%m%d-%H%M%S")
    out.mkdir(parents=True, exist_ok=True)
    b = open_backend(cfg["game"]["window_title"], launch_exe=cfg["game"]["exe"])
    bot = Controller(b.window, b.capture, b.input, ScreenClassifier.from_config(cfg["vision"]["states"]), s.kill, cfg)
    b.window.focus()
    try:
        to_durance2(bot, say=lambda m: print(m, flush=True), dest=args.dest, merc=True)
        bot.guard(True)
        g = StopGraph.load(fold / "graph.json")
        odo = AutomapOdometer.load(fold, ensure_automap(bot))
        walker = Walker(bot, odo, g, fold, scan=False)
        for j in (int(v) for v in args.stops.split(",")):
            bot.check()
            walker.travel(j)
            ok = walker.go(g.stops[j]["pos"], tol=120, max_hops=6)
            with _MapHidden(bot, force=True):
                bot.input.move(1270, 590)
                bot.kill.sleep(0.3)
                cv2.imwrite(str(out / f"stop_{j}.jpg"), bot.capture.grab())
                if args.hover:
                    x0, y0, x1, y1 = (int(v) for v in args.hover.split(","))
                    seen = 0
                    for y in range(y0, y1 + 1, 30):
                        for x in range(x0, x1 + 1, 50):
                            bot.input.move(x, y)
                            bot.kill.sleep(0.07)
                            f = bot.capture.grab()
                            box = find_tooltip(f, x, y, half_w=230, max_w=420)
                            if box is not None and box[2] >= 60 and seen < 12:
                                bx, by, bw, bh = box
                                cv2.imwrite(str(out / f"tt_{j}_{x}_{y}_w{bw}.png"), f[by:by + bh, bx:bx + bw])
                                print(f"stop {j}: tooltip at ({x}, {y}) w {bw} h {bh}", flush=True)
                                seen += 1
            print(f"stop {j}: {'there' if ok else 'NOT there'} (at {odo.pos.round().tolist()})", flush=True)
        print(f"frames in {out}", flush=True)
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
