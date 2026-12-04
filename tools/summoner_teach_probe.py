"""One Summoner run on Stephen's 12-04 recording (bot/summoner.run_teach: his teleports, each corrected by our view vs
his, then the fight and the loot), then ALWAYS save & exit. Frames: logs/summoner/teach/<time>/ (teach_NN.jpg, end.jpg,
sheet.jpg next to his views).

  timeout -s INT 300 python tools/summoner_teach_probe.py [--no-fight]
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


def sheet(out: Path, folder: Path) -> None:
    """Our frame after each click next to his view after the same click."""
    from bot import summoner

    rows = []
    steps = {st["i"]: st for st in summoner.route_parts(folder)[0]}
    for ours in sorted(out.glob("teach_*.jpg")):
        k, i = (int(v) for v in ours.stem.split("_")[1:3])
        a = cv2.resize(cv2.imread(str(ours)), (320, 180))
        b = cv2.resize(cv2.imread(str(folder / steps[i]["view"])), (320, 180))
        cv2.putText(a, f"ours {k}: click {i}", (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
        cv2.putText(b, f"his {i}", (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        rows.append(np.hstack([a, b]))
    if rows:
        rows += [np.zeros_like(rows[0])] * (-len(rows) % 2)
        cv2.imwrite(str(out / "sheet.jpg"), np.vstack([np.hstack(rows[k:k + 2]) for k in range(0, len(rows), 2)]))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-fight", action="store_true", help="the route only, then save & exit")
    args = ap.parse_args()
    s = start_session()
    cfg = s.cfg
    out = ROOT / "logs" / "summoner" / "teach" / time.strftime("%m%d-%H%M%S")
    out.mkdir(parents=True, exist_ok=True)
    b = open_backend(cfg["game"]["window_title"], launch_exe=cfg["game"]["exe"])
    bot = Controller(b.window, b.capture, b.input, ScreenClassifier.from_config(cfg["vision"]["states"]), s.kill, cfg)
    b.window.focus()
    res = {}
    from bot import summoner

    folder = summoner.route_dir()
    print(f"route: {folder}", flush=True)
    try:

        to_durance2(bot, say=lambda m: print(m, flush=True), dest="wp_arcane_sanctuary", merc=True)
        set_players(bot, 1)
        cast_warcries(bot)
        cast_buffs(bot)
        bot.guard(True)
        bot.sleep(1.0)
        if args.no_fight:
            res = summoner.teach_replay(bot, folder, shots=out, record=summoner.record_to(folder))
        else:
            res = summoner.run_teach(bot, shots=out)
        cv2.imwrite(str(out / "end.jpg"), bot.capture.grab())
        print("result:", json.dumps(res, default=str), flush=True)
    except BotError as e:
        print(f"stopped: {e}", flush=True)
    finally:
        bot.guard(False)
        if bot.observe() != "main_menu":
            save_and_exit(bot)
        bot.release_all()
        s.close()
    sheet(out, folder)
    print(f"frames in {out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
