"""Arcane Sanctuary probe (the Summoner, 2026-12-02): waypoint -> scripted hops -> automap pairs -> ALWAYS save & exit.

  python tools/arcane_probe.py --hops "330,165,7" --pairs 0,7
  python tools/arcane_probe.py --hops "330,165,7;-200,90,1" --pairs 7,8

--hops: "dx,dy,n;..." screen px from her, n hops each. --pairs: stop numbers (0 = on arrival, k = after hop k) where
a frame is kept with the automap off and on; their difference is the automap alone (the sanctuary's gray lines can't
be told from its gray stone by colour). Frames: maps/<route>/arcane_probe/<time>/: sNN_off.png, sNN_on.png,
sNN_lines.png (what the map added), sheet.jpg. The game ends in the sanctuary: the next one spawns in Lut Gholein
(bot/run.py walks it to the Rogue Encampment for Act 1 tasks).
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
from bot.nav import CENTER, TP_SETTLE, frame_lag, in_play  # noqa: E402
from bot.session import start_session  # noqa: E402
from bot.town import cast_buffs, cast_warcries  # noqa: E402
from bot.vision.screen import ScreenClassifier  # noqa: E402


def map_lines(off: np.ndarray, on: np.ndarray) -> np.ndarray:
    """Pixels the automap added: brighter with the map on, and gray (the sanctuary's map strokes, S < 40)."""
    d = on.astype(np.int16).max(axis=2) - off.astype(np.int16).max(axis=2)
    s = cv2.cvtColor(on, cv2.COLOR_BGR2HSV)[..., 1]
    m = ((d >= 25) & (s < 40)).astype(np.uint8)
    m[560:, :] = 0  # HUD
    m[:115, 1000:] = 0  # area text
    return m


def pair(bot: Controller, out: Path, k: int, small: list) -> None:
    bot.sleep(0.4)
    off = bot.capture.grab()
    bot.press("tab")
    bot.sleep(0.6)
    on = bot.capture.grab()
    bot.press("tab")
    bot.sleep(0.3)
    lines = map_lines(off, on)
    cv2.imwrite(str(out / f"s{k:02d}_off.png"), off)
    cv2.imwrite(str(out / f"s{k:02d}_on.png"), on)
    cv2.imwrite(str(out / f"s{k:02d}_lines.png"), lines * 255)
    sm = cv2.resize(on, (320, 180))
    cv2.putText(sm, f"s{k}", (6, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
    small.append(sm)
    print(f"stop {k}: {int(lines.sum())} map px, HP {bot.hp}% MP {bot.mp}%", flush=True)


TURNS = [0, 35, -35, 70, -70, 105, -105]


def sweep_bars(bot: Controller, out: Path, k: int) -> int:
    """Hover a grid over the play area; keep every gold (super unique) name bar seen: the Summoner's template."""
    from bot.vision.namebar import gold_name, name_bar

    n = 0
    for y in range(110, 520, 60):
        for x in range(120, 1180, 70):
            bot.input.move(x, y)
            bot.kill.sleep(0.06)
            f = bot.capture.grab()
            nb = name_bar(f)
            if nb is not None and gold_name(f):
                cv2.imwrite(str(out / f"bar_s{k:02d}_{x}_{y}.png"), f[0:90, 400:880])
                n += 1
                print(f"gold name bar at ({x}, {y}): life {nb['life']:.2f}", flush=True)
    bot.input.move(1270, 590)
    return n


def auto_hops(bot: Controller, out: Path, k: int, n: int, heading: float, pairs: set, small: list,
              bars_every: int = 0) -> None:
    """Hop toward `heading`; a hop the odometer says didn't move her (void under the click) turns to the next of
    TURNS. Prints her position from the start (world px) after every hop: breadcrumbs for a route."""
    import math

    from bot.nav import Odometer

    tp = bot.cfg["hotkeys"]["skills"]["teleport"]
    odo = Odometer(bot.capture.grab())
    turn = 0
    for i in range(n):
        ang = math.radians(heading + TURNS[turn % len(TURNS)])
        dx, dy = in_play(380 * math.cos(ang), 380 * math.sin(ang))
        bot.press(tp)
        bot.click(int(CENTER[0] + dx), int(CENTER[1] + dy), "right", hover=0)
        bot.sleep(TP_SETTLE + frame_lag(bot) + 0.3)
        f = bot.capture.grab()
        mx, my = odo.update(f, expect=(dx, dy))
        moved = math.hypot(mx, my) >= 150
        k += 1
        cv2.imwrite(str(out / f"hop_{k:02d}.png"), f)
        sm = cv2.resize(f, (320, 180))
        cv2.putText(sm, f"{k} {TURNS[turn % len(TURNS)]:+d}{'' if moved else ' X'}", (6, 20), cv2.FONT_HERSHEY_SIMPLEX,
                    0.6, (0, 255, 255), 2)
        small.append(sm)
        print(f"auto hop {k}: turn {TURNS[turn % len(TURNS)]:+d} click ({dx:.0f}, {dy:.0f}) moved ({mx:.0f}, {my:.0f}) "
              f"resp {odo.resp:.2f} {'ok' if moved else 'BLOCKED'} pos {odo.pos.round().tolist()} "
              f"HP {bot.hp}% MP {bot.mp}%", flush=True)
        turn = 0 if moved else turn + 1
        if k in pairs:
            pair(bot, out, k, small)
        if bars_every and (i + 1) % bars_every == 0:
            sweep_bars(bot, out, k)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hops", default="330,165,7")
    ap.add_argument("--pairs", default="0")
    ap.add_argument("--auto", type=int, default=0, help="then N hops heading --heading, turning when blocked")
    ap.add_argument("--heading", type=float, default=26.6, help="degrees, screen (0 = right, 90 = down); SE = 26.6")
    ap.add_argument("--bars-every", type=int, default=0, help="a gold name-bar sweep every N auto hops (and at the end)")
    args = ap.parse_args()
    plan = [tuple(int(v) for v in seg.split(",")) for seg in args.hops.split(";") if seg.strip()]
    pairs = {int(v) for v in args.pairs.split(",") if v.strip()}
    s = start_session()
    cfg = s.cfg
    cfg["safety"].update(chicken_hp_pct=40)
    out = ROOT / "maps" / cfg["game"]["route"] / "arcane_probe" / time.strftime("%m%d-%H%M%S")
    out.mkdir(parents=True, exist_ok=True)
    b = open_backend(cfg["game"]["window_title"], launch_exe=cfg["game"]["exe"])
    bot = Controller(b.window, b.capture, b.input, ScreenClassifier.from_config(cfg["vision"]["states"]), s.kill, cfg)
    b.window.focus()
    small: list = []
    try:
        to_durance2(bot, say=lambda m: print(m, flush=True), dest="wp_arcane_sanctuary", merc=True)
        cast_warcries(bot)
        cast_buffs(bot)
        k = 0
        if 0 in pairs:
            pair(bot, out, 0, small)
        tp = bot.cfg["hotkeys"]["skills"]["teleport"]
        for dx, dy, n in plan:
            dx, dy = in_play(dx, dy)
            for _ in range(n):
                k += 1
                bot.press(tp)
                bot.click(int(CENTER[0] + dx), int(CENTER[1] + dy), "right", hover=0)
                bot.sleep(TP_SETTLE + frame_lag(bot) + 0.3)
                f = bot.capture.grab()
                cv2.imwrite(str(out / f"hop_{k:02d}.png"), f)
                print(f"hop {k} ({dx:.0f}, {dy:.0f}): HP {bot.hp}% MP {bot.mp}%", flush=True)
                if k in pairs:
                    pair(bot, out, k, small)
        if args.auto:
            auto_hops(bot, out, k, args.auto, args.heading, pairs, small, args.bars_every)
            if args.bars_every:
                sweep_bars(bot, out, 999)
    except BotError as e:
        print(f"stopped: {e}", flush=True)
    finally:
        bot.guard(False)
        if bot.observe() != "main_menu":
            save_and_exit(bot)
        bot.release_all()
        s.close()
    if small:
        rows = [np.hstack(small[i : i + 4] + [np.zeros_like(small[0])] * (4 - len(small[i : i + 4])))
                for i in range(0, len(small), 4)]
        cv2.imwrite(str(out / "sheet.jpg"), np.vstack(rows))
    print(f"frames in {out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
