"""Move Blizzaga's grand charms from her personal stash back into her inventory, checked at every click.

  python tools/charm_move.py [--dry]

2026-11-30: between her 11:11 and 11:46 saves (Stephen's Singularity session; GLaDOS's bot was stopped) Cold Rupture,
Gheed's Fortune and the 29-cold-res grand charm went from inventory (5-7, 0) to personal stash (0-2, 0). Stephen:
"Feel free to move it back, in a controlled way. Those things are hard to find now."

One Hell game, Act 1 stash, Personal tab. Before any click, the occupied cells on screen (personal stash 10x10 and
inventory 10x4) must match the save exactly; otherwise nothing is touched. Per charm: the stash cells it covers are
occupied and the inventory target cells empty; hovering it shows a tooltip whose top line is the expected color (unique
gold / magic blue); click = it leaves the stash (on the cursor); click the target = it lands there and nothing else
changed; a safety click into an empty stash cell (anything still on the cursor goes into the stash, never the ground),
and that cell must still be empty. Any failed check: safety click, stop moving, save & exit. Frames: scratch/charm_move/.
Check the result in the save afterwards.
"""
from __future__ import annotations

import argparse
import csv
import sys
import time
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bot import d2save  # noqa: E402
from bot.a1town import open_stash_a1  # noqa: E402
from bot.config import ROOT  # noqa: E402
from bot.controller import BotError, Controller  # noqa: E402
from bot.io import open_backend  # noqa: E402
from bot.lifecycle import create_game, ensure_main_menu, save_and_exit  # noqa: E402
from bot.session import start_session  # noqa: E402
from bot.town import act4_to_act1, close_stash, spawn_act, stash_shown  # noqa: E402
from bot.vision import inventory as inv  # noqa: E402
from bot.vision.labels import find_labels  # noqa: E402
from bot.vision.screen import ScreenClassifier  # noqa: E402

OUT = ROOT / "scratch" / "charm_move"
SX0, SY0, P, SIZE = 36.6, 87.6, 37.8, 35   # personal stash grid (tools/gear_swap.py)
SCOLS, SROWS = 10, 10
PARK = (640, 600)                          # off both grids
# (what, stash cell + size, inventory target cell, tooltip name color)
MOVES = [
    ("Cold Rupture", (1, 0, 1, 3), (6, 0), "unique"),
    ("Gheed's Fortune", (2, 0, 1, 3), (7, 0), "unique"),
    ("grand charm (29 cold res, 32 % gold)", (0, 0, 1, 3), (5, 0), "magic"),
]
SAFETY = (5, 4)  # empty in her personal stash (save 2026-11-30 11:46)


def stash_center(c: float, r: float, w: int = 1, h: int = 1) -> tuple[int, int]:
    return int(round(SX0 + P * (c + w / 2))), int(round(SY0 + P * (r + h / 2)))


def inv_center(c: float, r: float, w: int = 1, h: int = 1) -> tuple[int, int]:
    return int(round(inv.X0 + P * (c + w / 2))), int(round(inv.Y0 + P * (r + h / 2)))


def stash_empty(frame: np.ndarray, c: int, r: int) -> bool:
    """Empty stash cells are flat lighter gray than the inventory's (2026-11-30 Act 1 personal tab: gray mean 37, std 4;
    items mean >= 79, std >= 29)."""
    x, y = int(round(SX0 + P * c)), int(round(SY0 + P * r))
    g = cv2.cvtColor(frame[y:y + SIZE, x:x + SIZE], cv2.COLOR_BGR2GRAY)[3:-3, 3:-3]
    return float(g.mean()) < 55 and float(g.std()) < 12


def occupied(frame: np.ndarray) -> tuple[set, set]:
    s = {(c, r) for c in range(SCOLS) for r in range(SROWS) if not stash_empty(frame, c, r)}
    i = {(c, r) for c in range(inv.COLS) for r in range(inv.ROWS) if not inv.is_empty(frame, c, r)}
    return s, i


def footprint(c: int, r: int, w: int, h: int) -> set:
    return {(x, y) for x in range(c, c + w) for y in range(r, r + h)}


def save_layout(cfg: dict) -> tuple[set, set]:
    """Occupied (personal stash, inventory) cells in her save."""
    sizes = {}
    for f in ("weapons.txt", "armor.txt", "misc.txt"):
        for row in csv.DictReader(open(ROOT / "armory" / "work" / "txt105" / f, encoding="latin-1"), delimiter="\t"):
            if row.get("code"):
                sizes[row["code"]] = (int(row.get("invwidth") or 1), int(row.get("invheight") or 1))
    s = d2save.read_d2s(Path(cfg["paths"]["save_dir"]) / f"{cfg['game']['character']}.d2s")
    st, iv = set(), set()
    for it in s["items"]:
        p = it["position"]
        if not str(p["mode"]).endswith("Stored"):
            continue
        w, h = sizes.get(d2save.code_str(it["code"]).strip(), (1, 1))
        cells = footprint(p["inv_x"], p["inv_y"], w, h)
        page = str(p["store_page"])
        if page.endswith("Stash"):
            st |= cells
        elif page.endswith("Inventory"):
            iv |= cells
    return st, iv


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true", help="open the stash, check the layout and hover the charms only")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    s = start_session()  # backs up the saves first
    cfg = s.cfg
    if cfg["game"]["character"] != "Blizzaga":
        print(f"character is {cfg['game']['character']}, not Blizzaga: stopping", flush=True)
        s.close()
        return 1
    want_s, want_i = save_layout(cfg)
    b = open_backend(cfg["game"]["window_title"], launch_exe=cfg["game"]["exe"])
    bot = Controller(b.window, b.capture, b.input, ScreenClassifier.from_config(cfg["vision"]["states"]),
                     s.kill, cfg)
    b.window.focus()
    kinds = {k: v for k, v in cfg["vision"]["labels"].items() if k in ("unique", "set", "magic", "rune")}
    n = [0]
    moved: list[str] = []

    def shot(name: str, f: np.ndarray) -> None:
        n[0] += 1
        cv2.imwrite(str(OUT / f"{n[0]:02d}_{name}.png"), f)

    def settled(name: str) -> tuple[np.ndarray, set, set]:
        """Cursor parked; two frames 0.4 s apart with the same occupied cells (GLaDOS frames lag the game)."""
        bot.input.move(*PARK)
        last = None
        t0 = time.monotonic()
        while time.monotonic() - t0 < 6:
            bot.kill.sleep(0.4)
            f = bot.capture.grab()
            occ = occupied(f)
            if occ == last:
                shot(name, f)
                return f, occ[0], occ[1]
            last = occ
        raise BotError(f"{name}: the grids never settled")

    def tooltip_kind(x: int, y: int, base: np.ndarray, name: str) -> str | None:
        """Top line color of whatever appeared when hovering (x, y): diff against the parked frame."""
        bot.input.move(x, y)
        bot.kill.sleep(0.7)
        f = bot.capture.grab()
        shot(f"hover_{name}", f)
        d = cv2.cvtColor(cv2.absdiff(f, base), cv2.COLOR_BGR2GRAY) > 40
        d[max(0, y - 30):y + 30, max(0, x - 30):x + 30] = False  # the cursor and the cell highlight
        # the tooltip = the biggest changed blob (town animations beside the panels change too)
        blobs = cv2.dilate(d.astype(np.uint8), np.ones((15, 15), np.uint8))
        cnt, _, stats, _ = cv2.connectedComponentsWithStats(blobs)
        if cnt < 2:
            return None
        i = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        x0, y0, bw, bh = stats[i, :4]
        if bw * bh < 3000:
            return None
        labs = sorted(find_labels(f[y0:y0 + bh, x0:x0 + bw], kinds, min_w=12), key=lambda lab: lab.y)
        return labs[0].kind if labs else None

    def safety() -> bool:
        """Click an empty stash cell; True if it's still empty (nothing was on the cursor)."""
        bot.click(*stash_center(*SAFETY))
        bot.kill.sleep(0.6)
        f, st, _ = settled("safety")
        return SAFETY not in st

    try:
        ensure_main_menu(bot)
        create_game(bot, cfg["game"]["difficulty"])
        bot.wait_for("in_game", 10)
        bot.kill.sleep(1.0)
        act = spawn_act(bot)
        print(f"spawned in Act {act}", flush=True)
        if act == 4:
            act4_to_act1(bot)
        elif act != 1:
            raise BotError(f"spawned in Act {act}: only Act 1 / Act 4 handled")
        bot.act = 1
        if not open_stash_a1(bot):
            raise BotError("stash didn't open")
        bot.click(*cfg["stash"]["personal_tab"])
        bot.kill.sleep(0.8)
        f, st, iv = settled("start")
        if not (stash_shown(bot) and inv.inventory_open(f)):
            raise BotError("stash + inventory panels not both showing")
        if st != want_s or iv != want_i:
            print(f"screen != save: stash extra {sorted(st - want_s)} missing {sorted(want_s - st)}; "
                  f"inventory extra {sorted(iv - want_i)} missing {sorted(want_i - iv)}. Not moving anything.", flush=True)
            return 1
        print("screen matches the save (stash + inventory)", flush=True)
        if SAFETY in st:
            raise BotError(f"safety cell {SAFETY} isn't empty")
        for what, (c, r, w, h), (tc, tr), kind in MOVES:
            src, dst = footprint(c, r, w, h), footprint(tc, tr, w, h)
            if not src <= st or dst & iv:
                print(f"{what}: stash cells {sorted(src)} not all occupied or target {sorted(dst)} not empty; stop",
                      flush=True)
                break
            k = tooltip_kind(*stash_center(c, r, w, h), f, what.split()[0])
            print(f"{what}: tooltip name color {k}", flush=True)
            if k != kind:
                print(f"{what}: expected {kind}; stop", flush=True)
                break
            if a.dry:
                f, st, iv = settled(f"after_hover_{n[0]}")
                continue
            bot.click(*stash_center(c, r, w, h))
            bot.kill.sleep(0.6)
            f2, st2, iv2 = settled(f"picked_{what.split()[0]}")
            if st2 != st - src or iv2 != iv:
                print(f"{what}: after the pick, stash changed {sorted(st ^ st2)} / inventory {sorted(iv ^ iv2)} "
                      f"(expected only {sorted(src)} to leave the stash); safety click and stop", flush=True)
                safety()
                break
            bot.click(*inv_center(tc, tr, w, h))
            bot.kill.sleep(0.6)
            f3, st3, iv3 = settled(f"placed_{what.split()[0]}")
            if st3 != st2 or iv3 != iv | dst:
                print(f"{what}: after placing, stash changed {sorted(st2 ^ st3)} / inventory {sorted(iv3 ^ (iv | dst))} "
                      f"vs expected; safety click and stop", flush=True)
                safety()
                break
            if not safety():
                print(f"{what}: something was still on the cursor (it went to stash {SAFETY}); stop", flush=True)
                break
            f, st, iv = settled(f"done_{what.split()[0]}")
            moved.append(what)
            print(f"{what}: stash {sorted(src)} -> inventory {sorted(dst)}", flush=True)
        close_stash(bot)
    except BotError as e:
        print(f"error: {e}", flush=True)
        if stash_shown(bot):
            bot.click(*stash_center(*SAFETY))  # nothing stays on the cursor
            bot.kill.sleep(0.5)
            close_stash(bot)
    finally:
        print(f"moved: {moved or 'nothing'}; frames in {OUT}", flush=True)
        if bot.observe() != "main_menu":
            save_and_exit(bot)
        bot.release_all()
        s.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
