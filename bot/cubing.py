"""Cube gems and runes at the stash (Stephen 2026-11-07). The stash panel has its own 3x4 Horadric Cube grid
and Transmute button under every tab. What to cube comes from bot/cube.py; counts from the Gems and Runes tabs.

Moves, all tested live 2026-11-07: Ctrl+Shift+click on a stack slot moves one item into the cube; Transmute
leaves the result in the cube (bottom right); Ctrl+Shift+click on it moves it back onto its stash stack.
"""
from __future__ import annotations

import logging
import time
from collections import Counter

import cv2
import numpy as np

from . import cube, state
from .controller import Controller
from .vision import stack_count as sc
from .config import ROOT

RAW = ROOT / "fixtures" / "raw"

log = logging.getLogger(__name__)

CUBE_CELLS = [(x, y) for y in (324, 362, 400, 439) for x in (186, 224, 263)]
TRANSMUTE = (224, 500)
TRIPLE_MODS = ()  # OFF: in the stash, ctrl/shift+right-click on a stack slot moves 3 to the INVENTORY, not the cube (live 11-16)
AWAY = (640, 650)  # mouse parked off the stash: tooltips cover the cube


def cube_items(frame: np.ndarray) -> list[tuple[int, int]]:
    """Cube cells holding something (empty ones are black)."""
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    return [(x, y) for x, y in CUBE_CELLS if float((hsv[y - 14:y + 14, x - 14:x + 14, 2] > 60).mean()) > 0.1]


def slot_of(name: str) -> tuple[str, tuple[int, int]]:
    """(tab, slot center) of a rune or gem by name."""
    if name in cube.RUNES:
        return "runes", sc.slot_center("runes", *sc.RUNE_SLOTS[cube.RUNES.index(name)])
    for r in range(len(sc.GEM_GRADES)):
        for c in range(len(sc.GEM_COLORS)):
            if sc.gem_name(r, c) == name:
                return "gems", sc.slot_center("gems", r, c)
    raise KeyError(name)


class Cuber:
    def __init__(self, bot: Controller):
        self.bot = bot
        self.tab: str | None = None

    def look(self) -> np.ndarray:
        self.bot.input.move(*AWAY)
        self.bot.kill.sleep(0.35)
        return self.bot.capture.grab()

    def open_tab(self, tab: str) -> None:
        if self.tab != tab:
            self.bot.click(*self.bot.cfg["stash"][f"{tab}_tab"])
            self.bot.kill.sleep(0.4)
            self.tab = tab

    def ctrl_shift_click(self, x: int, y: int) -> None:
        bot = self.bot
        bot.input.key_down("ctrl")
        bot.input.key_down("shift")
        bot.kill.sleep(0.05)
        bot.click(x, y)
        bot.kill.sleep(0.05)
        bot.input.key_up("shift")
        bot.input.key_up("ctrl")
        bot.kill.sleep(0.2)

    def mod_right_click(self, mod: str, x: int, y: int) -> None:
        """<mod>+right-click on a stack slot: should move 3 into the cube (Stephen 2026-11-15: shift or ctrl; shift
        moved nothing live on GLaDOS, so ctrl is tried first). Callers check by counting the cube."""
        bot = self.bot
        bot.input.key_down(mod)
        bot.kill.sleep(0.05)
        bot.click(x, y, "right")
        bot.kill.sleep(0.05)
        bot.input.key_up(mod)
        bot.kill.sleep(0.25)

    def counts(self) -> dict[str, int]:
        self.open_tab("runes")
        runes = self.look()
        out = sc.rune_counts(runes)
        self.open_tab("gems")
        gems = self.look()
        out.update(sc.gem_counts(gems))
        try:  # the latest pair, to check misreads against the armory's save-file counts (overwritten each time)
            RAW.mkdir(parents=True, exist_ok=True)
            cv2.imwrite(str(RAW / "cube_runes_last.png"), runes)
            cv2.imwrite(str(RAW / "cube_gems_last.png"), gems)
        except Exception:
            pass
        return out

    def empty_cube(self) -> bool:
        """Everything in the cube back to the stash. False if something stays (its stack is full)."""
        for _ in range(2):
            items = cube_items(self.look())
            if not items:
                return True
            for x, y in items:
                self.ctrl_shift_click(x, y)
        return not cube_items(self.look())

    def transmute(self, inputs: dict[str, int], out: str) -> bool:
        placed = 0
        for name, n in inputs.items():
            tab, pt = slot_of(name)
            self.open_tab(tab)
            k = 0
            mods = [m for m in TRIPLE_MODS if m not in getattr(self.bot, "cube_bad_mods", set())]
            if n == 3 and mods:
                mod = mods[0]
                self.mod_right_click(mod, *pt)
                k = len(cube_items(self.look())) - placed
                bad = self.bot.__dict__.setdefault("cube_bad_mods", set())
                misses = self.bot.__dict__.setdefault("cube_triple_misses", {})
                if k == 3:
                    if not getattr(self.bot, "cube_triple_logged", False):
                        self.bot.cube_triple_logged = True
                        log.info("cube: %s+right-click moves 3", mod)
                elif k == 0:
                    misses[mod] = misses.get(mod, 0) + 1
                    if misses[mod] >= 2:
                        log.warning("cube: %s+right-click moved nothing twice: not using it", mod)
                        bad.add(mod)
                else:  # some other number: don't trust it
                    log.warning("cube: %s+right-click on %s moved %d, not 3: not using it", mod, name, k)
                    bad.add(mod)
                k = max(0, min(k, n))
            for _ in range(n - k):
                self.ctrl_shift_click(*pt)
            placed += n
        got = len(cube_items(self.look()))
        if got != sum(inputs.values()):
            log.warning("cube: %s -> %s: %d item(s) in the cube, wanted %d", inputs, out, got,
                        sum(inputs.values()))
            self.bot.save_failure("cube_inputs")
            return False
        self.bot.click(*TRANSMUTE)
        self.bot.kill.sleep(0.5)
        if len(cube_items(self.look())) != 1:
            log.warning("cube: %s -> %s: transmute didn't make one item", inputs, out)
            self.bot.save_failure("cube_transmute")
            return False
        return True


GEM_GRADE_CODE = {"Chipped": "c", "Flawed": "f", "": "s", "Flawless": "l", "Perfect": "p"}
GEM_COLOR_CODE = {"Amethyst": "v", "Topaz": "y", "Sapphire": "b", "Emerald": "g", "Ruby": "r", "Diamond": "w"}


def save_counts(since: float) -> dict[str, int]:
    """Rune and gem counts of the Runes / Gems tabs from the save file (armory/pagedata.json `tabs`, built from the
    session-start backup), if that save is newer than `since` (the last cube): nothing but cubing lowers them, so
    they're a floor for what the tabs hold. {} if older, unreadable, or without `tabs`. (2026-11-17: the tab read Lem
    12 as 2, the leading 1 lost on the icon. 2026-12-03: the whole-account totals were used here; runes on shared pages
    or in a character's inventory made the plan want Sols the tab didn't have, and every pass stopped at that step.)"""
    import json
    try:
        d = json.loads((ROOT / "armory" / "pagedata.json").read_text())
        if d["snap"] / 1000 <= since or "tabs" not in d:
            return {}
        tabs = d["tabs"]
        out = {r: n for r, n in tabs.get("runes", {}).items() if r in cube.RUNES}
        for grade, g in GEM_GRADE_CODE.items():
            for color, c in GEM_COLOR_CODE.items():
                code = "gzv" if (grade, color) == ("Flawless", "Amethyst") else f"g{g}{c}"  # the game's odd one
                if code in tabs.get("gems", {}):
                    out[cube.gem(grade, color)] = int(tabs["gems"][code])
        return out
    except Exception as e:
        log.info("cube: no save counts (%s)", e)
        return {}


def cube_steps(c, steps) -> tuple[list, int]:
    """Transmute `steps` in order. A failed step doesn't end the pass (2026-12-01..03: a rune step failing first stopped
    every pass, and the ~130 gem steps after it never ran): its inputs and output are marked, and later steps that use
    any of them are skipped, their outputs marked too; the rest go on. A cube that won't empty still stops everything.
    Returns (steps done, steps skipped)."""
    done, bad, skipped = [], set(), 0
    for inputs, out in steps:
        if bad & set(inputs):
            bad.add(out)
            skipped += 1
            continue
        ok = c.transmute(inputs, out)
        if not c.empty_cube():
            log.warning("cube: %s won't go back to the stash (stack full?); stopping", out)
            c.bot.save_failure("cube_stuck")
            break
        if not ok:
            bad |= set(inputs) | {out}
            continue
        done.append((inputs, out))
    return done, skipped


def cube_stash(bot: Controller) -> int:
    """With the stash open: plan from the tab counts and transmute. Returns transmutes done."""
    ccfg = bot.cfg.get("cube", {})
    c = Cuber(bot)
    # the cube grid shows under the Gems, Materials and Runes tabs only: on Personal or Shared those cells are the
    # page's own items (2026-11-08 GLaDOS: the stash opened on Personal, "won't go back", no cubing all day)
    c.open_tab("runes")
    if not c.empty_cube():
        log.warning("cube: something in the cube won't go back to the stash; not cubing")
        bot.save_failure("cube_not_empty")
        tries = getattr(bot, "cube_blocked_n", 0) + 1
        bot.cube_blocked_n = tries
        bot.cube_blocked = tries < 3  # 3 town visits in a row: something really is stuck; back to the 6 h timer
        return 0
    bot.cube_blocked, bot.cube_blocked_n = False, 0
    before = c.counts()
    floor = save_counts(state.load().get("cubed_at", 0))
    if fixed := {k: (before.get(k, 0), n) for k, n in floor.items() if n > before.get(k, 0)}:
        log.warning("cube: tab read below the save file, using the save (read, save): %s", fixed)
        for k, (_, n) in fixed.items():
            before[k] = n
    steps = cube.plan(before, keep=ccfg.get("keep", cube.KEEP), top=ccfg.get("top_rune", cube.TOP_RUNE),
                      top_grade=ccfg.get("top_grade", cube.TOP_GRADE), gem_keep=ccfg.get("gem_keep", cube.GEM_KEEP),
                      reserve=ccfg.get("gem_reserve", cube.GEM_RESERVE),
                      bottom=ccfg.get("bottom_rune", cube.BOTTOM_RUNE), hold=frozenset(ccfg.get("hold", cube.HOLD)),
                      keep_rune=ccfg.get("keep_rune", cube.KEEP_RUNE))
    steps = steps[:ccfg.get("max_transmutes", 200)]
    log.info("cube: %d transmute(s) planned: %s", len(steps), dict(Counter(o for _, o in steps)))
    log.info("cube: counts read: %s", {k: v for k, v in before.items() if v})
    if short := cube.gem_short(before, steps, keep=ccfg.get("keep", cube.KEEP), top=ccfg.get("top_rune", cube.TOP_RUNE),
                                gem_keep=ccfg.get("gem_keep", cube.GEM_KEEP), hold=frozenset(ccfg.get("hold", cube.HOLD)),
                                keep_rune=ccfg.get("keep_rune", cube.KEEP_RUNE)):
        log.info("cube: runes waiting on their gem (runes, gem, gems): %s", short)
    t0 = time.monotonic()
    done_steps, skipped = cube_steps(c, steps)
    done = len(done_steps)
    after = c.counts()
    want = Counter(before)
    for inputs, out in done_steps:
        want.subtract(inputs)
        want[out] += 1
    if skipped:
        log.info("cube: %d step(s) skipped after a failed one (same inputs or its output)", skipped)
    off = {k: (after.get(k, 0), want[k]) for k in want if after.get(k, 0) != want[k]}
    log.info("cube: %d transmute(s) in %.0fs; counts that differ from the plan (read, expected): %s",
             done, time.monotonic() - t0, off or "none")
    return done


def cube_due(bot: Controller) -> bool:
    """Cubing on and `cube.every_hours` since the last time."""
    ccfg = bot.cfg.get("cube", {})
    return bool(ccfg.get("enabled", False)) and time.time() - state.load().get("cubed_at", 0) >= ccfg.get("every_hours", 6) * 3600


def cube_if_due(bot: Controller) -> int:
    """Every `cube.every_hours`: open the stash and cube. In town only (the Act 3 route, and the Rogue Encampment's
    town stop since 2026-12-01: Andariel / Countess sessions never cubed)."""
    from .town import open_stash

    if not cube_due(bot):
        return 0
    if not open_stash(bot):
        return 0
    try:
        done = cube_stash(bot)
    finally:
        bot.press("esc")
        bot.kill.sleep(0.5)
    if getattr(bot, "cube_blocked", False):
        return done  # not cubed: try again at the next town visit, not in 6 h
    st = state.load()
    st["cubed_at"] = time.time()
    state.save(st)
    return done
