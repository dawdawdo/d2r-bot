"""One Nihlathak run (bot/nihlathak.run: Stephen's 12-05 legs, the stairs, the fight, the loot), then ALWAYS save &
exit. Frames: logs/nihlathak/probe/<time>/leg0, leg1 (teach_NN_ii.jpg), end.jpg, sheet_leg*.jpg next to his views.

  timeout -s INT 360 python tools/nihlathak_probe.py [--no-fight]
  D2R_CHARACTER=ThroatCutter timeout -s INT 360 python tools/nihlathak_probe.py   # (her profile, her recording)
"""
from __future__ import annotations

import argparse
import json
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
from bot.session import start_session  # noqa: E402
from bot.town import cast_buffs, cast_warcries, set_players  # noqa: E402
from bot.vision.screen import ScreenClassifier  # noqa: E402


def sheet(out: Path, leg: int, folder: Path, route: list[dict]) -> None:
    """Our frame after each click next to the reference view after the same click."""
    steps = {st["i"]: st for st in route}
    rows = []
    for ours in sorted((out / f"leg{leg}").glob("teach_*.jpg")):
        k, i = (int(v) for v in ours.stem.split("_")[1:3])
        if i not in steps:
            continue
        a = cv2.resize(cv2.imread(str(ours)), (320, 180))
        b = cv2.resize(cv2.imread(str(folder / steps[i]["view"])), (320, 180))
        cv2.putText(a, f"ours {k}: click {i}", (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
        cv2.putText(b, f"ref {i}", (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        rows.append(np.hstack([a, b]))
    if rows:
        rows += [np.zeros_like(rows[0])] * (-len(rows) % 2)
        cv2.imwrite(str(out / f"sheet_leg{leg}.jpg"),
                    np.vstack([np.hstack(rows[k:k + 2]) for k in range(0, len(rows), 2)]))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-fight", action="store_true", help="the route only, then save & exit")
    args = ap.parse_args()
    s = start_session()
    cfg = s.cfg
    out = ROOT / "logs" / "nihlathak" / "probe" / time.strftime("%m%d-%H%M%S")
    out.mkdir(parents=True, exist_ok=True)
    b = open_backend(cfg["game"]["window_title"], launch_exe=cfg["game"]["exe"])
    bot = Controller(b.window, b.capture, b.input, ScreenClassifier.from_config(cfg["vision"]["states"]), s.kill, cfg)
    b.window.focus()
    from bot import nihlathak

    refs = {leg: nihlathak.leg_parts(leg, cfg["game"]["route"])[:2] for leg in (0, 1)}  # (an arrival saves her legs)
    try:
        to_durance2(bot, say=lambda m: print(m, flush=True), dest="wp_halls_of_pain", merc=True)
        set_players(bot, 1)
        cast_warcries(bot)
        cast_buffs(bot)
        bot.cries_at = time.time()
        bot.guard(True)
        bot.sleep(1.0)
        saved = dict(cfg["safety"])
        cfg["safety"].update(cfg.get("nihlathak", {}).get("safety", {}))  # the run's potions, as the task sets them
        try:
            res = nihlathak.run(bot, shots=out, fight=not args.no_fight)
        finally:
            cfg["safety"].clear()
            cfg["safety"].update(saved)
        cv2.imwrite(str(out / "end.jpg"), bot.capture.grab())
        print("result:", json.dumps(res, default=str), flush=True)
    except BotError as e:
        cv2.imwrite(str(out / "end.jpg"), bot.capture.grab())
        print(f"stopped: {e}", flush=True)
    finally:
        bot.guard(False)
        if bot.observe() != "main_menu":
            save_and_exit(bot)
        bot.release_all()
        s.close()
    for leg, (folder, parts) in refs.items():
        sheet(out, leg, folder, parts[0])
    print(f"frames in {out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
