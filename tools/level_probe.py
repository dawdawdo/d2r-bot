"""Go down learned levels and save frames with the automap on and off (to sample a new level's automap style).

  python tools/level_probe.py --dest wp_black_marsh --via tower_auto:black_marsh:forgotten_tower:gray [--hops 0]

New Hell game -> waypoint `dest` -> each --via leg (folder:here:goal[:style], as tools/find_tunnels.py) -> frames:
view (map off), automap (Tab), then `--hops` teleports in a square with an automap frame after each ->
ALWAYS save & exit. Frames: scratch/level_probe/. Built 2026-11-28 for the Forgotten Tower (Countess).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bot.config import ROOT  # noqa: E402
from bot.controller import BotError, Controller  # noqa: E402
from bot.durance import to_durance2  # noqa: E402
from bot.io import open_backend  # noqa: E402
from bot.lifecycle import save_and_exit  # noqa: E402
from bot.session import start_session  # noqa: E402
from bot.vision.screen import ScreenClassifier  # noqa: E402

OUT = ROOT / "scratch" / "level_probe"
SQUARE = [(300, 0), (0, 200), (-300, 0), (0, -200)]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dest", required=True)
    ap.add_argument("--via", default="")
    ap.add_argument("--hops", type=int, default=0)
    ap.add_argument("--scan", action="store_true", help="hover a 40 px grid (automap off) and save every tooltip")
    ap.add_argument("--map-hops", action="store_true", help="automap ON for the hop frames (wait 3 s first, frame again)")
    ap.add_argument("--dirs", default="", help="hops as dx,dy;dx,dy (instead of the --hops square); scans after each with --scan")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    s = start_session()
    cfg = s.cfg
    b = open_backend(cfg["game"]["window_title"], launch_exe=cfg["game"]["exe"])
    bot = Controller(b.window, b.capture, b.input, ScreenClassifier.from_config(cfg["vision"]["states"]),
                     s.kill, cfg)
    b.window.focus()

    def shot(name: str) -> None:
        bot.kill.sleep(0.5)
        cv2.imwrite(str(OUT / f"{name}.png"), bot.capture.grab())

    try:
        to_durance2(bot, say=lambda m: print(m, flush=True), dest=a.dest)
        if a.via:
            from bot.tasks.andariel import down_a_level

            for seg in a.via.split(";"):
                vf, vhere, vgoal, *vst = seg.split(":")
                down_a_level(bot, cfg, vf, vhere, vgoal, style=vst[0] if vst else "tunnel")
                print(f"down to {vgoal}", flush=True)
        bot.input.move(640, 650)
        shot("first")   # after down_a_level the automap is still on
        bot.press("tab")
        shot("second")
        if a.scan:
            from bot.nav import scan_tooltips
            from bot.durance import automap_shown

            if automap_shown(bot.capture.grab()):
                bot.press("tab")
                bot.kill.sleep(0.4)
            for x, y, crop in scan_tooltips(bot, step=40):
                cv2.imwrite(str(OUT / f"tt_{x}_{y}_w{crop.shape[1]}.png"), crop)
                print(f"tooltip at ({x}, {y}) w {crop.shape[1]}", flush=True)
        from bot.nav import CENTER

        hops = [tuple(int(v) for v in d.split(",")) for d in a.dirs.split(";")] if a.dirs else [SQUARE[k % 4] for k in range(a.hops)]
        if a.map_hops:
            from bot.durance import automap_shown

            if not automap_shown(bot.capture.grab()):
                bot.press("tab")
            bot.kill.sleep(3.0)
            shot("map_after_3s")
        for k, (dx, dy) in enumerate(hops):
            bot.click(int(CENTER[0] + dx), int(CENTER[1] + dy), "right", hover=0)
            bot.kill.sleep(0.8)
            shot(f"hop_{k:02d}")
            if a.scan:
                from bot.nav import scan_tooltips

                for x, y, crop in scan_tooltips(bot, step=40):
                    cv2.imwrite(str(OUT / f"tt_h{k}_{x}_{y}_w{crop.shape[1]}.png"), crop)
                    print(f"hop {k}: tooltip at ({x}, {y}) w {crop.shape[1]}", flush=True)
        print(f"frames in {OUT}", flush=True)
    except BotError as e:
        print(f"error: {e}", flush=True)
        bot.save_failure("level_probe")
    finally:
        bot.guard(False)
        if bot.observe() != "main_menu":
            save_and_exit(bot)
        bot.release_all()
        s.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
