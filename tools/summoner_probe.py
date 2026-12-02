"""One Summoner attempt (bot/summoner.py): waypoint -> SE arm -> fight -> loot -> ALWAYS save & exit.

  python tools/summoner_probe.py [--limit 150]

Gold name bars it treats as his (no template yet) go to logs/summoner/bars/; fight frames to logs/andy/<time>/.
The game ends in the sanctuary: the next one spawns in Lut Gholein (bot/run.py walks it to the Rogue Encampment).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bot.controller import BotError, Controller  # noqa: E402
from bot.durance import to_durance2  # noqa: E402
from bot.io import open_backend  # noqa: E402
from bot.lifecycle import save_and_exit  # noqa: E402
from bot.session import start_session  # noqa: E402
from bot.town import cast_buffs, cast_warcries  # noqa: E402
from bot.vision.screen import ScreenClassifier  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=float, default=150)
    args = ap.parse_args()
    s = start_session()
    cfg = s.cfg
    b = open_backend(cfg["game"]["window_title"], launch_exe=cfg["game"]["exe"])
    bot = Controller(b.window, b.capture, b.input, ScreenClassifier.from_config(cfg["vision"]["states"]), s.kill, cfg)
    b.window.focus()
    try:
        from bot import summoner

        to_durance2(bot, say=lambda m: print(m, flush=True), dest="wp_arcane_sanctuary", merc=True)
        cast_warcries(bot)
        cast_buffs(bot)
        bot.guard(True)
        print(summoner.run(bot, limit=args.limit), flush=True)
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
