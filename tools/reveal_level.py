"""Reveal a level's automap by teleporting around, for a character whose map is new (Smoked's first Nightmare games,
2026-12-04). The learners (tools/find_tunnels.py) fix their position on automap lines outside the light circle; on a
fresh map the only lines are inside it, so they're lost at the first hop. D2R keeps the revealed automap between games
(the character's .ma* file), so a few reveal games give the learner a map to fix on.

Each game: new game -> waypoint `--dest` -> for `--seconds`: teleport `--hop` px along a heading, turning when a hop
didn't move the view (a wall) and now and then anyway -> ALWAYS save & exit.

  D2R_CHARACTER=Smoked python tools/reveal_level.py --dest wp_catacombs_2 --seconds 150
"""
from __future__ import annotations

import argparse
import math
import random
import sys
import time
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bot.config import ROOT  # noqa: E402
from bot.controller import BotError, Controller  # noqa: E402
from bot.durance import to_durance2  # noqa: E402
from bot.io import open_backend  # noqa: E402
from bot.lifecycle import save_and_exit  # noqa: E402
from bot.nav import CENTER, TP_SETTLE, frame_lag, in_play  # noqa: E402
from bot.session import start_session  # noqa: E402
from bot.vision.screen import ScreenClassifier  # noqa: E402


def small(f: np.ndarray) -> np.ndarray:
    return cv2.resize(cv2.cvtColor(f[60:560], cv2.COLOR_BGR2GRAY), (160, 63), interpolation=cv2.INTER_AREA)


def moved(a: np.ndarray, b: np.ndarray) -> float:
    """Mean absolute difference of two downscaled views (a hop that went nowhere: ~1-3; a real one: 10+)."""
    return float(np.abs(a.astype(np.int16) - b.astype(np.int16)).mean())


def reveal(bot, seconds: float, hop: float, out: Path | None, start_heading: float | None = None) -> dict:
    tp = bot.cfg["hotkeys"]["skills"]["teleport"]
    bot.press(tp)
    heading = random.uniform(0, 360) if start_heading is None else start_heading
    end = time.time() + seconds
    prev = small(bot.capture.grab())
    hops = blocked = run = 0
    while time.time() < end:
        bot.check()
        a = math.radians(heading)
        dx, dy = in_play(hop * math.cos(a), 0.6 * hop * math.sin(a))
        bot.click(int(CENTER[0] + dx), int(CENTER[1] + dy), "right", hover=0)
        bot.sleep(TP_SETTLE + frame_lag(bot) + 0.15)
        cur = small(bot.capture.grab())
        hops += 1
        if moved(prev, cur) < 5.0:
            blocked += 1
            run = 0
            heading += random.choice((-1, 1)) * random.uniform(60, 120)
        else:
            run += 1
            if run >= 6 and random.random() < 0.3:  # long straight runs miss side rooms
                heading += random.choice((-1, 1)) * 90
                run = 0
        prev = cur
        if out is not None and hops % 10 == 0:
            cv2.imwrite(str(out / f"hop_{hops:03d}.jpg"), cv2.resize(bot.capture.grab(), None, fx=0.4, fy=0.4))
    return {"hops": hops, "blocked": blocked}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dest", default="wp_catacombs_2")
    ap.add_argument("--seconds", type=float, default=150)
    ap.add_argument("--hop", type=float, default=380)
    ap.add_argument("--heading", type=float, default=None, help="first heading (deg, 0 = right, 90 = down)")
    ap.add_argument("--via", default="", help="learned levels to go down first: folder:here:goal;... (as find_tunnels)")
    args = ap.parse_args()
    s = start_session()
    cfg = s.cfg
    out = ROOT / "logs" / "reveal" / time.strftime("%m%d-%H%M%S")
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
        r = reveal(bot, args.seconds, args.hop, out, args.heading)
        from bot.durance import ensure_automap, use_style

        use_style("tunnel")
        try:  # the automap, for the record
            cv2.imwrite(str(out / "automap.jpg"), cv2.resize(ensure_automap(bot), None, fx=0.6, fy=0.6))
        except BotError:
            cv2.imwrite(str(out / "automap.jpg"), cv2.resize(bot.capture.grab(), None, fx=0.6, fy=0.6))
        print(f"revealed: {r['hops']} hops, {r['blocked']} blocked; frames in {out}", flush=True)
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
