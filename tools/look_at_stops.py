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
    ap.add_argument("--step", default="50,30", help="hover grid step dx,dy")
    ap.add_argument("--open", default="", help="x,y: at the (single) stop, left-click a door there, teleport through, "
                                               "save and hover again")
    ap.add_argument("--via", default="", help="learned levels to go down first: folder:here:goal;...")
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
        if args.via:
            from bot.tasks.andariel import down_a_level

            for seg in args.via.split(";"):
                folder, here, goal = seg.split(":")[:3]
                down_a_level(bot, cfg, folder, here, goal)
                print(f"on {goal}", flush=True)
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
                    sx, sy = (int(v) for v in args.step.split(","))
                    for y in range(y0, y1 + 1, sy):
                        for x in range(x0, x1 + 1, sx):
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
            if args.open:
                from bot.nav import CENTER, TP_SETTLE, frame_lag, in_play

                ox, oy = (int(v) for v in args.open.split(","))
                with _MapHidden(bot, force=True):
                    bot.click(ox, oy)  # left: open the door (walks to it)
                    bot.kill.sleep(2.0)
                    cv2.imwrite(str(out / f"stop_{j}_opened.jpg"), bot.capture.grab())
                    vx, vy = ox - CENTER[0], oy - CENTER[1]
                    for k in (1, 2):  # through it: twice the door's offset, then once more along it
                        bot.press(bot.cfg["hotkeys"]["skills"]["teleport"])
                        dx, dy = in_play(vx * 2.0, vy * 2.0)
                        bot.click(int(CENTER[0] + dx), int(CENTER[1] + dy), "right", hover=0)
                        bot.sleep(TP_SETTLE + frame_lag(bot) + 0.4)
                        bot.input.move(1270, 590)
                        bot.kill.sleep(0.3)
                        cv2.imwrite(str(out / f"stop_{j}_through{k}.jpg"), bot.capture.grab())
                        seen = 0
                        for y in range(60, 541, 40):
                            for x in range(60, 1221, 80):
                                bot.input.move(x, y)
                                bot.kill.sleep(0.07)
                                f = bot.capture.grab()
                                box = find_tooltip(f, x, y, half_w=230, max_w=420)
                                if box is not None and box[2] >= 100 and seen < 8:
                                    bx, by, bw, bh = box
                                    cv2.imwrite(str(out / f"tt_{j}_t{k}_{x}_{y}_w{bw}.png"), f[by:by + bh, bx:bx + bw])
                                    print(f"stop {j} through {k}: tooltip at ({x}, {y}) w {bw}", flush=True)
                                    seen += 1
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
