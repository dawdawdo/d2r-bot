"""Swap a charm in the inventory for one on a shared stash page, with ctrl+clicks only (2026-12-13: Stephen made a
Crafted Cold Rupture, "Maybe Blizz can use it now": it replaces her plain Cold Rupture, which goes to the stash).
One game, Act 3 stash, a frame after every click (logs/charm_swap/<time>/); ALWAYS saves & exits. Ctrl+click moves an
item between the stash and the inventory and never drops it, so a step that doesn't take leaves everything in place.

  python tools/charm_swap.py --out 6,0 --page 2 --take 4,5        # inventory (6,0) -> stash page 2; page 2 (4,5) -> inventory

Cells are (col, row) top-left cells, as the armory lists them (armory/pagedata.json gx, gy); grand charms are 1x3.
Run only with the bot stopped and D2R closed on Singularity. The next bot session sees the changed inventory and
protects all of it (run.inventory_baseline).
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import tools.merc_weapon as mw  # noqa: E402
from bot.config import ROOT, load_config  # noqa: E402
from bot.controller import BotError, Controller  # noqa: E402
from bot.io import open_backend  # noqa: E402
from bot.lifecycle import create_game, save_and_exit  # noqa: E402
from bot.session import start_session  # noqa: E402
from bot.town import _ctrl_click, close_stash, open_a4_wp, open_stash, spawn_act, walk_route, wp_travel  # noqa: E402
from bot.vision.inventory import cell_center, is_empty  # noqa: E402
from bot.vision.screen import ScreenClassifier  # noqa: E402

OUT = ROOT / "logs" / "charm_swap" / time.strftime("%m%d-%H%M%S")
# shared stash grid, 10 x 10 (2026-12-07 frame logs/gear_move/1207-164354/02_stash_page1.png): cell (0, 0) interior
# from (36, 88), same 37.8 px pitch as the inventory
SX0, SY0, PITCH = 36, 88, 37.8
need, Abort = mw.need, mw.Abort


def stash_center(c: int, r: int) -> tuple[int, int]:
    return int(round(SX0 + c * PITCH + 17)), int(round(SY0 + r * PITCH + 17))


def stash_diff(a: np.ndarray, b: np.ndarray, c: int, r: int, h: int = 3) -> float:
    """Mean absolute change over an item's stash cells between two frames."""
    x, y = int(SX0 + c * PITCH), int(SY0 + r * PITCH)
    w, hh = int(PITCH), int(PITCH * h)
    return float(cv2.absdiff(a[y:y + hh, x:x + w], b[y:y + hh, x:x + w]).mean())


def inv_full(f, c: int, r: int, h: int = 3) -> bool:
    return all(not is_empty(f, c, rr) for rr in range(r, r + h))


def inv_free(f, c: int, r: int, h: int = 3) -> bool:
    return all(is_empty(f, c, rr) for rr in range(r, r + h))


def occupied(f) -> set[tuple[int, int]]:
    return {(c, r) for c in range(10) for r in range(4) if not is_empty(f, c, r)}


def shared_page(bot: Controller, n: int) -> None:
    mw.shared_page_1(bot)
    for _ in range(n - 1):
        bot.click(*bot.cfg["stash"]["shared_next_page"])
        bot.kill.sleep(0.3)


def swap(bot: Controller, st: mw.Steps, out: tuple[int, int] | None, page: int, take: tuple[int, int],
         take_h: int = 3) -> dict:
    act, by_wp = spawn_act(bot), False
    if act == 4:  # 2026-12-13: Blizzaga's game started in the Pandemonium Fortress
        open_a4_wp(bot)
        st.shot("wp_menu", park=False)
        wp_travel(bot, "wp_tab_act3", "wp_town")
        bot.kill.sleep(1.5)
        act, by_wp = 3, True  # at the Kurast Docks waypoint: the stash is beside it
    need(act == 3, f"in act {act}, not 3")
    st.shot("act3", park=True)
    if not by_wp:
        walk_route(bot, bot.cfg["town"]["route"])  # Act 3: the stash is beside the waypoint at the route's end
    need(open_stash(bot), "stash didn't open")
    shared_page(bot, page)
    a = st.shot(f"stash_page{page}", park=True)
    b, moved = a, 0.0
    if out is not None:  # 2026-12-15: --out is optional (Blizzaga takes Annihilus, nothing goes back)
        need(inv_full(a, *out), f"nothing at inventory {out}")
        _ctrl_click(bot, *cell_center(out[0], out[1] + 1))          # old charm -> this stash page
        b = st.shot("old_stashed", park=True)
        need(inv_free(b, *out), f"inventory {out} still full: the old charm didn't go to the stash (page full?)")
        moved = float(cv2.absdiff(a[80:470, 20:420], b[80:470, 20:420]).mean())
        need(stash_diff(a, b, *take, h=take_h) < 3, f"stash cell {take} changed when the old charm went in")
    _ctrl_click(bot, *stash_center(take[0], take[1] + (1 if take_h == 3 else 0)))  # new charm -> inventory
    c = st.shot("new_in_inventory", park=True)
    gone = stash_diff(b, c, *take, h=take_h)
    need(gone > 8, f"stash {take} didn't change ({gone:.1f}): the new charm didn't leave the stash")
    new = occupied(c) - occupied(b)
    need(len(new) == take_h, f"inventory cells newly filled: {sorted(new)} (expected one 1x{take_h} charm)")
    close_stash(bot)
    st.shot("closed", park=True)
    return {"stash_changed": round(moved, 2), "take_cell_change": round(gone, 1), "new_at": min(new)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--char", default="")
    ap.add_argument("--difficulty", default="")
    ap.add_argument("--out", default="", help="inventory col,row of the charm going to the stash")
    ap.add_argument("--page", type=int, required=True, help="shared stash page (1-5) to use")
    ap.add_argument("--take", required=True, help="col,row on that page of the charm coming to the inventory")
    ap.add_argument("--take-h", type=int, default=3, help="its height in cells (grand 3, large 2, small 1)")
    args = ap.parse_args()
    cell = lambda s: tuple(int(v) for v in s.split(","))  # noqa: E731
    cfg = load_config()
    if args.char:
        cfg["game"]["character"] = args.char
    diff = args.difficulty or cfg["game"].get("difficulty", "hell")
    mw.OUT = OUT
    OUT.mkdir(parents=True, exist_ok=True)
    s = start_session(cfg)
    b = open_backend(cfg["game"]["window_title"], launch_exe=cfg["game"]["exe"])
    bot = Controller(b.window, b.capture, b.input, ScreenClassifier.from_config(cfg["vision"]["states"]), s.kill, cfg)
    b.window.focus()
    st = mw.Steps(bot)
    try:
        create_game(bot, diff)
        bot.act = 3
        bot.kill.sleep(2.0)
        st.shot("town", park=True)
        print(f"RESULT {swap(bot, st, cell(args.out) if args.out else None, args.page, cell(args.take), args.take_h)}", flush=True)
    except BotError as e:
        print(f"stopped: {e}", flush=True)
    finally:
        print(f"frames in {OUT}", flush=True)
        try:
            if bot.observe() not in ("main_menu", "title"):
                save_and_exit(bot)
        finally:
            bot.release_all()
            s.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
