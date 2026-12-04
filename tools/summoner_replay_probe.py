"""Replay Stephen's recorded Summoner route once (bot/summoner.replay_route), look for the Summoner's bar, then ALWAYS
save & exit. Frames: logs/summoner/replay/<time>/ (replay_NN.jpg + a sheet against his views).

  python tools/summoner_replay_probe.py [--fight]
"""
from __future__ import annotations

import argparse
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


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fight", action="store_true", help="after the route: the fight loop and the loot")
    args = ap.parse_args()
    s = start_session()
    cfg = s.cfg
    out = ROOT / "logs" / "summoner" / "replay" / time.strftime("%m%d-%H%M%S")
    out.mkdir(parents=True, exist_ok=True)
    b = open_backend(cfg["game"]["window_title"], launch_exe=cfg["game"]["exe"])
    bot = Controller(b.window, b.capture, b.input, ScreenClassifier.from_config(cfg["vision"]["states"]), s.kill, cfg)
    b.window.focus()
    try:
        from bot import summoner

        to_durance2(bot, say=lambda m: print(m, flush=True), dest="wp_arcane_sanctuary", merc=True)
        set_players(bot, 1)
        cast_warcries(bot)
        cast_buffs(bot)
        bot.guard(True)
        bot.sleep(1.0)
        n = summoner.replay_from_junction(bot, shots=out)
        print(f"junction + his casts: {n} casts", flush=True)
        from bot.vision.namebar import is_named, name_bar

        seen = None
        for y in range(90, 520, 55):
            for x in range(140, 1160, 85):
                bot.input.move(x, y)
                bot.kill.sleep(0.05)
                f = bot.capture.grab()
                if name_bar(f) is not None and is_named(f, "summoner"):
                    seen = (x, y)
                    break
            if seen:
                break
        print(f"the Summoner's bar: {'at ' + str(seen) if seen else 'not seen'}", flush=True)
        cv2.imwrite(str(out / "end.jpg"), bot.capture.grab())
        if args.fight:
            f = summoner.SummonerFight(bot, summoner.Navigator(bot))
            dead = f.kill(limit=90)
            print(f"fight: {'dead' if dead else 'NOT killed'}; loot {f.loot()}", flush=True)
    except BotError as e:
        print(f"stopped: {e}", flush=True)
    finally:
        bot.guard(False)
        if bot.observe() != "main_menu":
            save_and_exit(bot)
        bot.release_all()
        s.close()
    ims = sorted(out.glob("hybrid_*.jpg"))
    if ims:
        small = []
        for p in ims:
            a = cv2.resize(cv2.imread(str(p)), (320, 180))
            cv2.putText(a, p.stem, (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
            small.append(a)
        small += [np.zeros_like(small[0])] * (-len(small) % 4)
        rows = [np.hstack(small[k:k + 4]) for k in range(0, len(small), 4)]
        cv2.imwrite(str(out / "sheet.jpg"), np.vstack(rows))
    print(f"frames in {out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
