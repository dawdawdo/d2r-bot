"""Countess (Act 1, Hell): Black Marsh waypoint -> Forgotten Tower -> Tower Cellar 1-5 -> the Countess (Terror keys).

Built 2026-11-30. Black Marsh -> Forgotten Tower is a learned route (maps/<route>/tower_auto, durance stop graph).
The Forgotten Tower itself is one room (Stephen: "just four walls"): she comes down the ladder by the northeast wall and
the way on is a cave opening in the northwest wall, "To The Tower Cellar Level 1". No teleports there: hover along that
wall for the label and click it (2026-11-30: the generic explorer drifted 3,000 px of odometry inside that one room).
"""
from __future__ import annotations

import logging

import cv2

from .config import ROOT
from .controller import BotError, Controller

log = logging.getLogger(__name__)

LABEL = ROOT / "bot" / "assets" / "templates" / "tt_tower_cellar_level.png"  # "Tower Cellar Level" (tooltip text)
# Forgotten Tower arrival (foot of the ladder, she stands ~(640, 320)): the cave opening sits ~270 px to her left
# (arrival frame 2026-11-29, Stephen's marked screenshot 2026-11-30)
FT_OPENING = (370, 330)

_label = None


def cellar_label():
    global _label
    if _label is None:
        _label = cv2.imread(str(LABEL))
    return _label


def hide_automap(bot: Controller) -> None:
    """Tooltip text over automap lines breaks the label match: hover with the map hidden."""
    from .durance import automap_shown

    if automap_shown(bot.capture.grab()):
        bot.press("tab")
        bot.kill.sleep(0.3)


def area_now(bot: Controller, names: list[str]) -> str | None:
    """Which of these area templates (area_<name>.png) the automap's area text shows; opens the automap."""
    from .durance import area_is, ensure_automap

    f = ensure_automap(bot)
    for n in names:
        if (ROOT / "bot" / "assets" / "templates" / f"area_{n}.png").exists() and area_is(f, n):
            return n
    return None


def take_stairs(bot: Controller, around: tuple[int, int], here: str, radius: int = 160, step: int = 32,
                wait: float = 8.0) -> None:
    """Hover around `around` for the "Tower Cellar Level" label, click it, wait until the area isn't `here` any more."""
    from .durance import hover_find

    hide_automap(bot)
    p = hover_find(bot, around, cellar_label(), radius=radius, step=step)
    if p is None and radius < WIDE:
        # Tower Cellar 2 2026-11-30: at the exit mark (her marker covers it then) the stairs label wasn't within 200 px
        # (the next room east, ~500 px, looked like the stairs room): one wider pass before giving up
        log.info("%s: no stairs label within %d px of %s; widening to %d", here, radius, around, WIDE)
        p = hover_find(bot, around, cellar_label(), radius=WIDE, step=step)
    if p is None:
        bot.save_failure(f"countess_no_stairs_{here}")
        raise BotError(f"no Tower Cellar label near {around} in {here}")
    log.info("%s: stairs label at %s", here, p)
    bot.click(*p)
    t0 = bot.clock()
    while bot.clock() - t0 < wait:
        bot.kill.sleep(0.8)
        if bot.observe() == "loading":
            continue
        if area_now(bot, [here]) != here:
            log.info("left %s after %.1f s", here, bot.clock() - t0)
            return
        hide_automap(bot)
    bot.save_failure(f"countess_stairs_stuck_{here}")
    raise BotError(f"clicked the stairs in {here} but didn't leave")


def tower_to_cellar1(bot: Controller) -> None:
    """Forgotten Tower arrival -> Tower Cellar Level 1 (one room: hover the northwest wall's opening, click)."""
    take_stairs(bot, FT_OPENING, "forgotten_tower")


# --- Tower Cellar levels: teleport at the exit mark ------------------------------------------------
# Her stored map (Stephen's runs, 2026-11-29/30) draws every cellar, and each level exit is a purple mark on the
# automap (durance.exit_marks, "tunnel" style). The automap is centred on her, so the mark's offset from her spot
# (durance.EXIT_C) times AUTOMAP_SCALE is the way to go, read fresh after every hop: no odometry to drift (the stop-graph
# explorer lost its fix again and again in Tower Cellar 1, 2026-11-30). Teleport jumps walls; a blocked hop (the view
# didn't move) turns.
TURNS = [0, 35, -35, 70, -70, 105, -105, 180]
HOP_MAX = 400      # px per hop (no odometry to keep: nav.MAX_HOP is a tracking limit)
NEAR_EXIT = 220    # world px: close enough to hover for the label
UP_EXIT = 300      # world px: at arrival the way back up is under her
WIDE = 420         # screen px: second, wider hover pass for the stairs label


SAME_MARK = 500   # world px: a mark this close to where we expect one is that one
SEEK_MIN = 150    # automap px: corridor lines at least this far from her pull the search (no exit mark in view)


def exit_view(bot: Controller):
    """(frame, world offsets (px) from her to every exit mark on the automap); opens the automap."""
    import numpy as np

    from .durance import AUTOMAP_SCALE, EXIT_C, ensure_automap, exit_marks

    f = ensure_automap(bot)
    return f, [np.array([(mx - EXIT_C[0]) * AUTOMAP_SCALE, (my - EXIT_C[1]) * AUTOMAP_SCALE]) for mx, my in exit_marks(f)]


def seek_offset(frame):
    """No exit mark in view (it's off the automap's edge, Tower Cellar 2 2026-11-30): toward the far corridor lines.
    World offset (px), or None if nothing is drawn far from her."""
    import numpy as np

    from .durance import AUTOMAP_SCALE, EXIT_C, automap_pixels

    ys, xs = np.nonzero(automap_pixels(frame))
    d = np.stack([xs - EXIT_C[0], ys - EXIT_C[1]], 1).astype(float)
    far = d[np.hypot(d[:, 0], d[:, 1]) >= SEEK_MIN]
    if len(far) < 200:
        return None
    return far.mean(0) * AUTOMAP_SCALE


def go_to_exit(bot: Controller, here: str, max_hops: int = 40, shots=None) -> None:
    """In a Tower Cellar level: teleport to the exit mark that isn't the way back up (under her at arrival), take
    those stairs. With no such mark in view, head for the far corridors until one shows."""
    import math

    import numpy as np

    from .durance import use_style
    from .nav import CENTER, HOP_GAIN, TP_SETTLE, frame_lag, in_play

    use_style("tunnel")
    up = np.zeros(2)  # the way back up: tracked like the target, never taken
    target = None
    seen = False      # the target was read off the automap this hop (not just carried from the last one)
    k = 0
    for i in range(max_hops):
        frame, offs = exit_view(bot)
        seen = False
        near_up = [o for o in offs if math.dist(o, up) < SAME_MARK]
        if near_up:
            up = min(near_up, key=lambda o: math.dist(o, up))
        cands = [o for o in offs if math.dist(o, up) >= max(SAME_MARK, UP_EXIT)]
        if cands:
            pick = min(cands, key=lambda o: math.dist(o, target)) if target is not None else \
                max(cands, key=lambda o: math.hypot(*o))
            if target is None or math.dist(pick, target) < SAME_MARK:
                if target is None:
                    log.info("%s: exit mark %d px away (%s)", here, math.hypot(*pick), pick.round().tolist())
                target = pick
                seen = True
        if target is not None and math.hypot(*target) < NEAR_EXIT:
            log.info("%s: at the exit mark (%s, %s)", here, target.round().tolist(),
                     "read off the automap" if seen else "carried: the mark isn't showing (under her marker?)")
            break
        aim = target if target is not None else seek_offset(frame)
        if aim is None:
            bot.save_failure(f"countess_no_mark_{here}")
            raise BotError(f"no exit mark and no far corridors on the automap in {here}")
        ang = math.atan2(aim[1], aim[0]) + math.radians(TURNS[k % len(TURNS)])
        step = min(math.hypot(*aim) / HOP_GAIN, HOP_MAX)
        dx, dy = in_play(step * math.cos(ang), step * math.sin(ang))
        pre = cv2.cvtColor(bot.capture.grab()[60:560], cv2.COLOR_BGR2GRAY).astype(np.int16)
        bot.click(int(CENTER[0] + dx), int(CENTER[1] + dy), "right", hover=0)
        bot.sleep(TP_SETTLE + frame_lag(bot) + 0.1)
        bot.observe()  # chicken / death
        post = cv2.cvtColor(bot.capture.grab()[60:560], cv2.COLOR_BGR2GRAY).astype(np.int16)
        moved = float(np.abs(post - pre).mean()) >= 8
        if moved:
            shift = np.array([dx, dy]) * HOP_GAIN
            up = up - shift
            if target is not None:
                target = target - shift
        k = 0 if moved else k + 1
        if shots:
            shots(f"{here}_{i:02d}")
        log.info("%s hop %d: %s, %s", here, i + 1, "moved" if moved else "blocked",
                 f"exit {math.hypot(*target):.0f} px" if target is not None else "seeking")
    else:
        bot.save_failure(f"countess_exit_far_{here}")
        raise BotError(f"{here}: no exit reached after {max_hops} hops")
    take_stairs(bot, (int(CENTER[0] + target[0]), int(CENTER[1] + target[1])), here, radius=200, step=48)
