"""Countess (Act 1, Hell): Black Marsh waypoint -> Forgotten Tower -> Tower Cellar 1-5 -> the Countess (Terror keys).

Built 2026-11-30. Black Marsh -> Forgotten Tower is a learned route (maps/<route>/tower_auto, durance stop graph).
The Forgotten Tower itself is one room (Stephen: "just four walls"): she comes down the ladder by the northeast wall and
the way on is a cave opening in the northwest wall, "To The Tower Cellar Level 1". No teleports there: hover along that
wall for the label and click it (2026-11-30: the generic explorer drifted 3,000 px of odometry inside that one room).
"""
from __future__ import annotations

import logging
import math
import time

import cv2
import numpy as np

from .config import ROOT
from .controller import BotError, Controller
from .nav import CENTER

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
        if (ROOT / "bot" / "assets" / "templates" / f"area_{n}.png").exists() and area_is(f, n, digit=0.95):
            return n
    return None


LEVELS = ["forgotten_tower"] + [f"tower_cellar_{i}" for i in range(1, 6)]


def ensure_area_template(bot: Controller, name: str) -> None:
    """First visit to a level without area_<name>.png: crop the area name (first line, right-aligned, top right of the
    automap) as the template, the way area_tower_cellar_2.png sits (text box + 2 px left, 3 px right, y 24-40).
    Refuses if a known level's template already matches the text (we're not where we think)."""
    import numpy as np

    path = ROOT / "bot" / "assets" / "templates" / f"area_{name}.png"
    if path.exists():
        return
    known = [n for n in LEVELS if n != name]
    if (other := area_now(bot, known)) is not None:
        bot.save_failure(f"countess_area_{name}")
        raise BotError(f"expected {name} but the area text matches {other}")
    f = bot.capture.grab()
    g = cv2.cvtColor(f[20:44, 1060:1280], cv2.COLOR_BGR2GRAY)
    ys, xs = np.nonzero(g > 90)
    if len(xs) < 50 or not 120 <= xs.max() - xs.min() <= 200:
        bot.save_failure(f"countess_area_{name}")
        raise BotError(f"no area name text to crop for {name}")
    x0, x1 = 1060 + xs.min() - 2, 1060 + xs.max() + 3
    cv2.imwrite(str(path), f[24:40, x0:x1])
    log.info("new area template %s (%d px wide)", path.name, x1 - x0)


def find_label(bot: Controller, around: tuple[int, int], radius: int, step: int) -> tuple[int, int] | None:
    """Hover a grid around `around`, nearest first, for the stairs label. GLaDOS frames lag the cursor, and the label
    match window is ~100 px wide, so the point that first shows the label can be a step or two past the stairs: confirm
    it and the few points before it with a settled look, and return the first that still shows the label (Tower Cellar
    2 2026-11-30 18:30: a fast-sweep point 340 px off was clicked; she walked to a doorway and stood)."""
    from .durance import label_near
    from .nav import frame_lag

    label = cellar_label()
    ax, ay = around
    pts = sorted(((x, y) for y in range(ay - radius, ay + radius + 1, step) for x in range(ax - radius, ax + radius + 1, step)
                  if 40 <= x <= 1240 and 40 <= y <= 560), key=lambda q: math.dist(q, around))
    for i, (x, y) in enumerate(pts):
        if i % 6 == 0:
            bot.check()
        bot.input.move(x, y)
        bot.kill.sleep(0.1)
        if not label_near(bot.capture.grab(), x, y, label):
            continue
        for q in [(x, y)] + pts[max(0, i - 4):i][::-1]:
            bot.input.move(*q)
            bot.kill.sleep(0.35 + frame_lag(bot))
            if label_near(bot.capture.grab(), *q, label):
                if q != (x, y):
                    log.info("stairs label: sweep hit at %s, settled look at %s", (x, y), q)
                return q
        # 2026-11-30 18:34: no settled look showed it (Cellar 1 failed where the plain sweep always worked): the sweep's
        # point, as before
        log.info("stairs label: sweep hit at %s, no settled look confirmed it; using the sweep point", (x, y))
        bot.save_failure("countess_label_unconfirmed")
        return x, y
    return None


def label_anywhere(frame: np.ndarray, label: np.ndarray, min_score: float = 0.8) -> tuple[int, int] | None:
    """The stairs label's centre wherever it is drawn above the HUD, or None."""
    lh, lw = label.shape[:2]
    g = cv2.cvtColor(frame[:570], cv2.COLOR_BGR2GRAY)
    r = cv2.matchTemplate(g, cv2.cvtColor(label, cv2.COLOR_BGR2GRAY), cv2.TM_CCOEFF_NORMED)
    _, s, _, loc = cv2.minMaxLoc(r)
    return (loc[0] + lw // 2, loc[1] + lh // 2) if s >= min_score else None


def find_label_anywhere(bot: Controller, step: int = 40) -> tuple[int, int] | None:
    """Last pass: hover the whole play area, the middle first, and take the label wherever it's drawn. 12-07: a second
    Tower Cellar 3 layout (entered ~2800 px east of its exit, not ~4400) failed 9 of 9 with its stairs on screen: the
    label never showed near a hovered point (label_near looks 110 px above the cursor at most). The hovered point that
    shows it, after a settled look (GLaDOS frames lag the cursor), is on the stairs: that's what gets clicked."""
    from .nav import frame_lag

    label = cellar_label()
    pts = sorted(((x, y) for y in range(60, 541, step) for x in range(60, 1221, step)),
                 key=lambda q: math.dist(q, CENTER))
    for i, (x, y) in enumerate(pts):
        if i % 6 == 0:
            bot.check()
        bot.input.move(x, y)
        bot.kill.sleep(0.1)
        if label_anywhere(bot.capture.grab(), label) is None:
            continue
        for q in [(x, y)] + pts[max(0, i - 4):i][::-1]:
            bot.input.move(*q)
            bot.kill.sleep(0.35 + frame_lag(bot))
            at = label_anywhere(bot.capture.grab(), label)
            if at is not None:
                log.info("stairs label drawn at %s while hovering %s (whole-screen pass)", at, q)
                return q
    return None


def _closer_by_mark(bot: Controller, here: str, mark: tuple[int, int], label: tuple[int, int]) -> tuple[int, int] | None:
    """Teleport to ~90 % of the way to the exit mark, re-read it, hover where the label sits relative to it."""
    from .nav import HOP_GAIN, TP_SETTLE, frame_lag, in_play

    rel = np.array(label, float) - np.array(mark, float)  # label - mark, measured together
    to_mark = np.array(mark, float) - CENTER
    dx, dy = in_play(*(to_mark * 0.9 / HOP_GAIN))
    bot.press(bot.cfg["hotkeys"]["skills"]["teleport"])
    bot.click(int(CENTER[0] + dx), int(CENTER[1] + dy), "right", hover=0)
    bot.sleep(TP_SETTLE + frame_lag(bot) + 0.2)
    predicted = to_mark - np.array([dx, dy]) * HOP_GAIN
    _, offs = exit_view(bot)
    near = [o for o in offs if math.dist(o, predicted) < 300]
    now = min(near, key=lambda o: math.dist(o, predicted)) if near else predicted
    hide_automap(bot)
    guess = CENTER + now + rel
    guess = (int(np.clip(guess[0], 60, 1220)), int(np.clip(guess[1], 60, 540)))
    log.info("%s: teleported toward the mark; mark now %s (%s), label expected at %s", here, np.round(now).tolist(),
             "read" if near else "predicted", guess)
    return find_label(bot, guess, 160, 32) or find_label(bot, guess, 320, 48)


def take_stairs(bot: Controller, around: tuple[int, int], here: str, radius: int = 160, step: int = 32,
                wait: float = 8.0, closer: bool = True, mark: tuple[int, int] | None = None) -> None:
    """Hover around `around` for the "Tower Cellar Level" label (a wider pass if it isn't there), teleport closer when
    it's far (a click walks, and walls turned the 18:30 walk into a stand), click it, wait until the area isn't
    `here` any more."""
    from .nav import HOP_GAIN, TP_SETTLE, frame_lag, in_play

    hide_automap(bot)
    p = find_label(bot, around, radius, step)
    if p is not None and mark is not None:
        learn_stop(bot.cfg, here, (mark[0] - CENTER[0], mark[1] - CENTER[1]))
    if p is None and radius < WIDE:
        # Tower Cellar 2 2026-11-30: at the exit mark (her marker covers it then) the stairs label wasn't within 200 px
        log.info("%s: no stairs label within %d px of %s; widening to %d", here, radius, around, WIDE)
        p = find_label(bot, around, WIDE, step)
    if p is None and closer and mark is not None:
        # 12 of ~200 runs 11-30..12-01 ended here (Cellars 1 and 3): dark, the stairs behind a wall or pillar from where
        # she stood. Closer to the mark the hover finds them; `around` is the mark + the learned label offset
        log.info("%s: no stairs label from here; teleporting toward the mark to look again", here)
        p = _closer_by_mark(bot, here, mark, around)
        if p is not None:
            log.info("%s: stairs label at %s after the teleport", here, p)
            mark = None  # close now; and the mark was read before the teleport: nothing to learn from this pair
    anywhere = False
    if p is None:
        log.info("%s: no stairs label by the mark; hovering the whole screen", here)
        p = find_label_anywhere(bot)
        if p is not None:
            anywhere, mark = True, None  # (no mark-label pair to learn: the label isn't where it's drawn here)
            bot.save_failure(f"countess_label_anywhere_{here}")  # the frame, label showing: to learn this layout
    if p is None:
        bot.save_failure(f"countess_no_stairs_{here}")
        raise BotError(f"no Tower Cellar label near {around} in {here}")
    log.info("%s: stairs label at %s", here, p)
    if mark is not None:
        learn_stairs(bot.cfg, here, mark, p)
    off = np.array(p, float) - CENTER
    if closer and mark is not None and np.hypot(*off) > CLOSE:
        # teleport onto the exit mark (the stairs tile), read the mark again, look at the same label-mark offset:
        # both ends tied to readings (19:27: a teleport aimed at the label went through a wall, stairs lost)
        q = _closer_by_mark(bot, here, mark, p) or find_label(bot, CENTER, WIDE, 48)  # (5 runs lost it 11-30..12-01)
        if q is None:
            bot.save_failure(f"countess_lost_stairs_{here}")
            raise BotError(f"{here}: lost the stairs label after teleporting onto the mark")
        p = q
    elif closer and np.hypot(*off) > CLOSE:
        dx, dy = in_play(*(off * 0.7 / HOP_GAIN))
        bot.press(bot.cfg["hotkeys"]["skills"]["teleport"])
        bot.click(int(CENTER[0] + dx), int(CENTER[1] + dy), "right", hover=0)
        bot.sleep(TP_SETTLE + frame_lag(bot) + 0.2)
        rest = off - np.array([dx, dy]) * HOP_GAIN
        guess = (int(CENTER[0] + rest[0]), int(CENTER[1] + rest[1]))
        q = find_label(bot, guess, 200, 32) or find_label(bot, guess, WIDE, 48) or \
            (find_label_anywhere(bot) if anywhere else None)
        if q is None:
            bot.save_failure(f"countess_lost_stairs_{here}")
            raise BotError(f"{here}: lost the stairs label after teleporting toward it")
        log.info("%s: teleported closer; stairs label now at %s", here, q)
        p = q
    bot.click(*p)
    if _left(bot, here, min(wait, 4.0)):  # 672 stairs taken 12-01: all left within 2.7 s of the click
        return
    # 2026-11-30..12-01: 14 of ~200 runs failed here, a monster beside her or the stairs (the click walks, and a body
    # blocks the walk). Once more: the label again, a teleport next to it when it's far, a second click
    log.info("%s: clicked the stairs but still here after %.0f s; once more", here, min(wait, 4.0))
    q = find_label(bot, p, 200, 32) or find_label(bot, CENTER, WIDE, 48) or \
        (find_label_anywhere(bot) if anywhere else None)
    if q is not None:
        off = np.array(q, float) - CENTER
        if np.hypot(*off) > CLOSE / 2:
            dx, dy = in_play(*(off * 0.8 / HOP_GAIN))
            bot.press(bot.cfg["hotkeys"]["skills"]["teleport"])
            bot.click(int(CENTER[0] + dx), int(CENTER[1] + dy), "right", hover=0)
            bot.sleep(TP_SETTLE + frame_lag(bot) + 0.2)
            rest = off - np.array([dx, dy]) * HOP_GAIN
            q = find_label(bot, (int(CENTER[0] + rest[0]), int(CENTER[1] + rest[1])), 200, 32) or q
        log.info("%s: second click on the stairs label at %s", here, q)
        bot.click(*q)
        if _left(bot, here, wait):
            return
    bot.save_failure(f"countess_stairs_stuck_{here}")
    raise BotError(f"clicked the stairs in {here} but didn't leave")


def _left(bot: Controller, here: str, wait: float) -> bool:
    """Wait up to `wait` s for the area to stop being `here` (the click on the stairs walks there first)."""
    t0 = bot.clock()
    while bot.clock() - t0 < wait:
        bot.kill.sleep(0.8)
        if bot.observe() == "loading":
            continue
        if area_now(bot, [here]) != here:
            log.info("left %s after %.1f s", here, bot.clock() - t0)
            return True
        hide_automap(bot)
    return False


def tower_to_cellar1(bot: Controller) -> None:
    """Forgotten Tower arrival -> Tower Cellar Level 1 (one room: hover the northwest wall's opening, click)."""
    take_stairs(bot, FT_OPENING, "forgotten_tower", closer=False)  # works 6/6 as a walk


# --- Tower Cellar levels: teleport at the exit mark ------------------------------------------------
# Her stored map (Stephen's runs, 2026-11-29/30) draws every cellar, and each level exit is a purple mark on the
# automap (durance.exit_marks, "tunnel" style). The automap is centred on her, so the mark's offset from her spot
# (durance.EXIT_C) times AUTOMAP_SCALE is the way to go, read fresh after every hop: no odometry to drift (the stop-graph
# explorer lost its fix again and again in Tower Cellar 1, 2026-11-30). Teleport jumps walls; a blocked hop (the view
# didn't move) turns.
TURNS = [0, 35, -35, 70, -70, 105, -105, 180]
HOP_MAX = 400      # px per hop (no odometry to keep: nav.MAX_HOP is a tracking limit)
NEAR_EXIT = 220    # world px: close enough to hover for the label
LAND_SHORT = 280   # world px: the approach aims this far short of the mark, so it stays in view and readable
VIEW_X, VIEW_Y = 470, 180  # px: a mark read this close (screen box around her) is the stop
UP_EXIT = 300      # world px: at arrival the way back up is under her
WIDE = 420         # screen px: second, wider hover pass for the stairs label
CLOSE = 200        # screen px: a stairs label farther than this gets a teleport toward it before the click
BACK_HOP = 320     # world px: the hop back from a dead-reckoned arrival on the exit mark, so the mark shows again


SAME_MARK = 500   # world px: a mark this close to where we expect one is that one
SEEK_MIN = 150    # automap px: corridor lines at least this far from her pull the search (no exit mark in view)


def exit_view(bot: Controller):
    """(frame, world offsets (px) from her to every exit mark on the automap); opens the automap."""
    import numpy as np

    from .durance import AUTOMAP_SCALE, EXIT_C, ensure_automap, exit_marks

    f = ensure_automap(bot)
    return f, [np.array([(mx - EXIT_C[0]) * AUTOMAP_SCALE, (my - EXIT_C[1]) * AUTOMAP_SCALE])
               for mx, my in exit_marks(f, lit_ok=True)]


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
    ensure_area_template(bot, here)
    up = np.zeros(2)  # the way back up: tracked like the target, never taken
    target = None
    seen = False      # the target was read off the automap this hop (not just carried from the last one)
    k = 0
    last_ang = None   # direction of her last hop that moved (the way back is open floor)
    backed = False    # the one hop back from a carried arrival is made
    good = good_stop(bot.cfg, here)  # where the label shows first try (the mark's offset from her), or None
    fixes = 0         # hops made from a read stop toward that one

    def hop(dx: float, dy: float) -> bool:
        """One teleport by screen offset; True if the view moved. Carries `up` and `target` along."""
        nonlocal up, target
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
        return moved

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
        if target is not None and seen and abs(target[0]) <= VIEW_X and abs(target[1]) <= VIEW_Y:
            # the mark read off the automap and its spot is on screen: hover there (+ this level's learned offset).
            # Walking onto it hides it under her marker (or the lit floor washes it out), and then the stop point was
            # only predicted: stairs labels turned up 100-470 px away, or not at all (18:53, 19:05)
            off = math.dist(target, good) if good is not None else 0.0
            if off > GOOD_R and fixes < GOOD_FIXES:
                # off the learned stop: one straight hop there (no turns: it's floor she has stood on), then read again
                fixes += 1
                was = target.round().tolist()  # (hop() carries `target` to where the hop should put it)
                dx, dy = in_play(*((target - good) / HOP_GAIN))
                moved = hop(dx, dy)
                log.info("%s: exit mark in view at %s, %.0f px off the stop (%s): a hop there (%s)", here,
                         was, off, good.round().tolist(), "moved" if moved else "blocked")
                continue
            log.info("%s: exit mark in view at %s", here, target.round().tolist())
            break
        arrived = target is not None and (math.hypot(*target) < NEAR_EXIT
                                          or (good is not None and math.dist(target, good) < GOOD_R))
        if arrived:
            if not backed and last_ang is not None:
                # on the mark by dead reckoning, the mark itself not showing (her marker covers it): one hop back the
                # way she came, so it shows and the stop is a read one. 12-06 night: 13 of ~31 carried arrivals found
                # no stairs label (the run's top failure); read arrivals almost always did
                backed = True
                b = last_ang + math.pi
                dx, dy = in_play(BACK_HOP / HOP_GAIN * math.cos(b), BACK_HOP / HOP_GAIN * math.sin(b))
                moved = hop(dx, dy)
                log.info("%s: at the %s by dead reckoning (mark %s), not showing: a hop back to read it (%s)", here,
                         "exit mark" if good is None else "stop",
                         target.round().tolist(), "moved" if moved else "blocked")
                continue
            log.info("%s: at the exit mark (%s, carried: the mark isn't showing)", here, target.round().tolist())
            break
        aim = target if target is not None else seek_offset(frame)
        if aim is None:
            bot.save_failure(f"countess_no_mark_{here}")
            raise BotError(f"no exit mark and no far corridors on the automap in {here}")
        if target is not None and good is not None:
            aim = target - good  # to the learned stop: the mark stays in view, the label shows from there
        ang = math.atan2(aim[1], aim[0]) + math.radians(TURNS[k % len(TURNS)])
        dist = math.hypot(*aim)
        if target is not None and good is None:
            dist = max(dist - LAND_SHORT, 60.0)  # land with the mark still in view
        step = min(dist / HOP_GAIN, HOP_MAX)
        dx, dy = in_play(step * math.cos(ang), step * math.sin(ang))
        moved = hop(dx, dy)
        if moved:
            last_ang = math.atan2(dy, dx)
        k = 0 if moved else k + 1
        if shots:
            shots(f"{here}_{i:02d}")
        log.info("%s hop %d: %s, %s", here, i + 1, "moved" if moved else "blocked",
                 f"exit {math.hypot(*target):.0f} px ({'read' if seen else 'carried'} before the hop)"
                 if target is not None else "seeking")
    else:
        bot.save_failure(f"countess_exit_far_{here}")
        raise BotError(f"{here}: no exit reached after {max_hops} hops")
    learned = stairs_offset(bot.cfg, here)
    mark = (int(CENTER[0] + target[0]), int(CENTER[1] + target[1]))
    around = (int(np.clip(mark[0] + learned[0], 60, 1220)), int(np.clip(mark[1] + learned[1], 60, 540)))
    take_stairs(bot, around, here, radius=200, step=48, mark=mark if seen else None)


def _stairs_file(cfg: dict):
    return ROOT / "maps" / cfg["game"]["route"] / "countess_stairs.json"


def stairs_offset(cfg: dict, here: str) -> tuple[float, float]:
    """Learned screen offset from a level's exit mark (as read off the automap) to where its stairs label shows.
    Her map seed is fixed, so it's the same every game."""
    import json

    try:
        d = json.loads(_stairs_file(cfg).read_text()).get(here)
    except (OSError, ValueError):
        d = None
    return (d["dx"], d["dy"]) if d else (0.0, 0.0)


def learn_stairs(cfg: dict, here: str, mark: tuple[int, int], label: tuple[int, int]) -> None:
    """Running mean of label - mark (screen px) per level, from finds made while the mark was read off the automap."""
    import json

    f = _stairs_file(cfg)
    try:
        d = json.loads(f.read_text())
    except (OSError, ValueError):
        d = {}
    e = d.get(here, {"dx": 0.0, "dy": 0.0, "n": 0})
    n = min(e["n"], 9) + 1
    dx, dy = label[0] - mark[0], label[1] - mark[1]
    e.update(dx=round(e["dx"] + (dx - e["dx"]) / n, 1), dy=round(e["dy"] + (dy - e["dy"]) / n, 1), n=e["n"] + 1)
    d[here] = e
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(d, indent=1, sort_keys=True))
    log.info("%s: stairs label %s from the mark (mean now %s, %d finds)", here, (dx, dy), (e["dx"], e["dy"]), e["n"])


# The stop: where she stands when the stairs label shows on the first hover pass, as the exit mark's offset from her (world
# px, read off the automap). Her map is fixed, so each level has one: 12-04..07 Tower Cellar 3 found its label first try
# 130 times, 106 of them within 30 px of mark (-321, -28); 11 of its 13 misses stood 88-208 px off that (mark higher up,
# dy -85..-156: three times exactly (-260, -93)). Kept as the last STOPS_KEEP such stops; their medoid is the stop.
STOPS_KEEP = 20
STOPS_MIN = 5     # stops needed before steering by them
GOOD_R = 50       # world px: a read stop this close to the learned one is it
GOOD_FIXES = 2    # hops toward the learned stop from a read stop off it, then hover from wherever she is


def good_stop(cfg: dict, here: str):
    """The learned stop for this level (world offset of the exit mark from her), or None."""
    import json

    try:
        pts = np.array(json.loads(_stairs_file(cfg).read_text()).get(here, {}).get("stops", []), float)
    except (OSError, ValueError, AttributeError):
        return None
    if len(pts) < STOPS_MIN:
        return None
    return pts[int(np.argmin([np.linalg.norm(pts - p, axis=1).sum() for p in pts]))]


def learn_stop(cfg: dict, here: str, off) -> None:
    """Remember a stop where the stairs label showed on the first pass (`off`: the mark's world offset from her)."""
    import json

    f = _stairs_file(cfg)
    try:
        d = json.loads(f.read_text())
    except (OSError, ValueError):
        d = {}
    e = d.setdefault(here, {"dx": 0.0, "dy": 0.0, "n": 0})
    e["stops"] = (e.get("stops", []) + [[round(float(off[0])), round(float(off[1]))]])[-STOPS_KEEP:]
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(d, indent=1, sort_keys=True))


# --- the Countess (Tower Cellar Level 5) -----------------------------------------------------------------------------
# Arrival: the stairs land her at the east side of a room with an exit west. Survey 2026-11-30 19:36 (Terrorized hour):
# west x7 then north: her minions ("Dark Stalker", Demon - Minion) were round stops 9-10, ~2-3 hops north of the west
# end; Ghosts / Dark Archers on the way. The Countess (corruptrogue3, Fire Enchanted: fire burst as she dies, no poison
# clouds) is cold immune in Hell: Blizzaga carries Cold Rupture (sundered). Her name bar is gold (a super unique; no
# template of it yet: namebar.gold_name). Same fight as Andariel's (bot/andy.py) once she's seen.
SEARCH = [math.pi] * 7 + [-math.pi / 2] * 4 + [math.pi / 2] * 8   # west, then north, then south (the survey's path)
SEARCH_STEP = 330  # screen px per search hop
BAR_DIR = ROOT / "scratch" / "countess_bars"
SPOT_NEAR = 600    # world px short of her learned spot -> the fight closes in from here (260 landed Blizzaga in her
                   # pack: 100 -> 5 % at 21:47; the fight loop's keep-away rules do the last part)
SPOT_HOPS = 16


def _spot_file(cfg: dict):
    return ROOT / "maps" / cfg["game"]["route"] / "countess_spot.json"


def countess_spot(cfg: dict):
    """Where she stands relative to Tower Cellar 5's up-stairs mark (world px, running mean), or None. Her map seed
    is fixed, so her room is the same every game; the scripted path drifted (keep-away hops, blocked turns) and
    found her in 1 of 4 games (21:14-21:35)."""
    import json

    try:
        d = json.loads(_spot_file(cfg).read_text())
    except (OSError, ValueError):
        return None
    return np.array([d["dx"], d["dy"]], float) if d.get("n") else None


def learn_spot(cfg: dict, rel) -> None:
    import json

    f = _spot_file(cfg)
    try:
        d = json.loads(f.read_text())
    except (OSError, ValueError):
        d = {"dx": 0.0, "dy": 0.0, "n": 0}
    n = min(d["n"], 9) + 1
    d = {"dx": round(d["dx"] + (rel[0] - d["dx"]) / n, 1), "dy": round(d["dy"] + (rel[1] - d["dy"]) / n, 1),
         "n": d["n"] + 1}
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(d, indent=1))
    log.info("the Countess at %s from the up stairs (mean now %s, %d sightings)", np.round(rel).tolist(),
             (d["dx"], d["dy"]), d["n"])


def up_mark(bot: Controller, predicted=None):
    """The up-stairs exit mark's offset from Blizzaga (world px) off the automap (the level's only mark), then the
    automap off again. The one nearest `predicted` if several; None if none shows."""
    _, offs = exit_view(bot)
    hide_automap(bot)
    if not offs:
        return None
    return min(offs, key=lambda o: math.dist(o, predicted)) if predicted is not None else offs[0]


def _fight_base():
    from .andy import AndyFight

    return AndyFight


LOOK_AFTER = 3     # empty sweeps in a row (~5 s each) -> look for her drop where she was
LOOK_EVERY = 30.0  # s between such looks
RUNE_LOOK_EVERY = 15.0  # s between pickups for a rune label seen anywhere on screen mid-search (one that can't be
# picked up mustn't stop the search every sweep). 2026-12-01 20:07 run 3: she died off her spot; her drop (Tal, Amn,
# 2105 gold) showed at the screen's edge from a ring point, and the looks at her spot never saw it.
# At her last spot with nothing in view: hop round it (screen px from the spot; y squashed like the iso view), the
# inner ring about one ring sweep (RING 420) out, then a wider one. 2026-12-01 19:26 runs 1 and 3: with no next step
# there the fight hopped to a stale minion point (or 300 px west) and straight back, 2+ min each, until the clock ran out.
SPOT_RING = ([(400 * math.cos(a), 240 * math.sin(a)) for a in np.radians([-90, -30, 30, 90, 150, 210])]
             + [(700 * math.cos(a), 420 * math.sin(a)) for a in np.radians([-90, -45, 0, 45, 90, 135, 180, 225])])
# 2026-12-01: 18 of 20 fights ran the whole 210 s clock. Her bar mostly didn't read as hers, so she died as a
# "minion" under the Blizzards and the bot hopped between her spot and a stale threat point until the clock ran out,
# then found her rune at her spot (8 of those 18). Looking sooner ends those fights ~2.5 min early.


class DiedOutOfView(Exception):
    def __init__(self, picked: list[str]):
        super().__init__("the Countess died out of view")
        self.picked = picked


class CountessFight(_fight_base()):
    death_hops = 0      # no poison burst to wait out (her Fire Enchanted burst comes as she dies)
    death_wait = 1.5
    empty_sweeps = 1    # an empty ring sweep -> the next search hop (Andariel waits 3, with whole-view sweeps)
    too_close = 400     # iso px (Andariel's): 220 let her pack and fire walls reach Blizzaga (20:42: 93 -> 13 %)
    minion_too_close = 260  # iso px: any monster this close -> one hop away first

    def find(self):
        hit = super().find()
        self.empty_streak = 0 if hit else getattr(self, "empty_streak", 0) + 1
        if hit and hit[2]:  # where she is, in the fight's own frame (offset = Blizzaga's drift from the start)
            (x, y), _, _ = hit
            self.her_world = self.offset + np.array([x - CENTER[0], y - CENTER[1]], float)
            self.ring_i = -1  # seen again: any ring round her old spot starts over from this one
            if not getattr(self, "spot_learned", False):
                self.spot_learned = True  # once a fight: the automap look costs ~0.5 s mid-fight
                m = up_mark(self.bot, predicted=-self.offset)
                if m is not None:
                    learn_spot(self.bot.cfg, np.array([x - CENTER[0], y - CENTER[1]], float) - m)
        return hit

    def to_spot(self) -> bool:
        """Teleport to her learned spot, re-reading the up-stairs mark every hop (as the cellars' exits)."""
        from .nav import HOP_GAIN, TP_SETTLE, frame_lag, in_play

        spot = countess_spot(self.bot.cfg)
        if spot is None:
            return False
        bot, k, pred, misses = self.bot, 0, np.zeros(2), 0  # arrival: the up stairs are under her
        for i in range(SPOT_HOPS):
            m = up_mark(bot, predicted=pred)
            if m is None or math.dist(m, pred) > 900:
                misses += 1  # under her at arrival (her sprite hides it), or a stray read: dead-reckon a little
                if misses > 4 and i > 0:  # close to the stairs her sprite / lit floor still hide it (lost at hop 2)
                    self.say(f"to her spot: lost the up-stairs mark (hop {i})")
                    return False
                m = pred
            else:
                misses = 0
            pred = m
            target = m + spot
            dist = float(np.hypot(*target))
            if dist < SPOT_NEAR:
                self.her_world = self.offset + target  # where to close in: toward_throne heads there
                self.say(f"near her spot ({np.round(target).tolist()} off) after {i} hops")
                return True
            ang = math.atan2(target[1], target[0]) + math.radians(TURNS[k % len(TURNS)])
            step = min(dist / HOP_GAIN, HOP_MAX)
            dx, dy = in_play(step * math.cos(ang), step * math.sin(ang))
            pre = cv2.cvtColor(bot.capture.grab()[60:560], cv2.COLOR_BGR2GRAY).astype(np.int16)
            self.hop(dx, dy)
            bot.observe()
            post = cv2.cvtColor(bot.capture.grab()[60:560], cv2.COLOR_BGR2GRAY).astype(np.int16)
            moved = float(np.abs(post - pre).mean()) >= 8
            k = 0 if moved else k + 1
            if moved:
                pred = pred - np.array([dx, dy]) * HOP_GAIN
        self.say("to her spot: out of hops")
        return False
    wide_after = 99     # no whole-view sweeps: ~15 s each, standing still among Cellar 5's packs (20:26 chicken)

    def is_boss(self, frame, nb: dict) -> bool:
        from .vision.namebar import TEMPLATES, gold_name, is_named

        if (TEMPLATES / "name_countess.png").exists():
            return bool(nb.get("countess")) or is_named(frame, "countess")
        if not gold_name(frame):
            return False
        if getattr(self, "bars_saved", 0) < 4:  # for the template (name_countess.png)
            import time

            BAR_DIR.mkdir(parents=True, exist_ok=True)
            cv2.imwrite(str(BAR_DIR / f"{time.strftime('%m%d-%H%M%S')}.png"), frame[0:90, 400:880])
            self.bars_saved = getattr(self, "bars_saved", 0) + 1
        return True

    def sweep(self):
        """The whole ring around her (no early exit like find()): the boss if she's on it, else the first monster."""
        from .vision.namebar import name_bar

        bot, other = self.bot, None
        for i, (x, y) in enumerate(self._points()):
            if i % 6 == 0:
                bot.check()
            bot.input.move(x, y)
            bot.kill.sleep(0.05)
            frame = bot.capture.grab()
            nb = name_bar(frame)
            if nb is None:
                continue
            if self.is_boss(frame, nb):
                return (x, y), nb["life"], True
            if other is None:
                other = ((x, y), nb["life"], False)
        return other

    def search(self) -> bool:
        """Hop along SEARCH (turning when blocked), a ring sweep at every stop, until her gold bar shows. Monsters in
        reach get a Blizzard on the way."""
        from .andy import iso_dist
        from .nav import TP_SETTLE, frame_lag, in_play

        bot, k = self.bot, 0
        for i, heading in enumerate(SEARCH):
            hit = self.sweep()
            if hit and hit[2]:
                self.last, self.life = hit[0], hit[1]
                self.say(f"search stop {i}: the Countess at {hit[0]} ({hit[1]:.2f})")
                return True
            if hit and iso_dist(*hit[0]) < 360:
                self.threat = hit[0]
                bot.press(self.sk["blizzard"])
                bot.click(*hit[0], "right", hover=0)
                self.blizz_at = __import__("time").time()
                bot.sleep(0.4)
            ang = heading + math.radians(TURNS[k % len(TURNS)])
            dx, dy = in_play(SEARCH_STEP * math.cos(ang), SEARCH_STEP * 0.6 * math.sin(ang))
            pre = cv2.cvtColor(bot.capture.grab()[60:560], cv2.COLOR_BGR2GRAY).astype(np.int16)
            bot.press(self.sk["teleport"])
            bot.click(int(CENTER[0] + dx), int(CENTER[1] + dy), "right", hover=0)
            bot.sleep(TP_SETTLE + frame_lag(bot) + 0.15)
            bot.observe()
            post = cv2.cvtColor(bot.capture.grab()[60:560], cv2.COLOR_BGR2GRAY).astype(np.int16)
            k = 0 if float(np.abs(post - pre).mean()) >= 8 else k + 1
            self.say(f"search stop {i}: {'monster ' + str(hit[0]) if hit else 'nothing'}, hop {'blocked' if k else 'moved'}")
        return False

    def rune_in_view(self) -> bool:
        """A rune label anywhere on screen (the labels are on once a loot in this game has decided the Alt toggle)."""
        bot = getattr(self, "bot", None)
        if bot is None or not getattr(bot, "_labels_known", False):
            return False
        from .vision.labels import find_labels

        cfg = bot.cfg
        ignore = [*cfg["vision"]["label_ignore"], [300, 0, 680, 95]]  # + a hovered monster's name bar
        return bool(find_labels(bot.capture.grab(), {"rune": cfg["vision"]["labels"]["rune"]}, ignore=ignore))

    def back_to_her(self, max_hops: int = 3) -> None:
        """Hop back to where she was last seen (her_world) before looting a fight that didn't see her die."""
        her = getattr(self, "her_world", None)
        for _ in range(max_hops if her is not None else 0):
            v = her - self.offset
            n = float(np.hypot(*v))
            if n < 120:
                break
            self.hop(*(v / n * min(n, 380)))
        self.last = None  # loot() would hop again to a stale screen point

    def toward_throne(self) -> None:
        """Nothing new in view: the next hop along the survey path (turning when blocked); past its end, toward the
        last monster seen, else west."""
        her = getattr(self, "her_world", None)
        if (getattr(self, "empty_streak", 0) >= 1 and time.time() - getattr(self, "rune_look_at", 0.0) >= RUNE_LOOK_EVERY
                and self.rune_in_view()):
            self.rune_look_at = time.time()
            self.say("a rune label in view and nothing alive: her drop?")
            self.last = None  # loot() would hop to her last screen point first, away from the label
            picked = self.loot()
            self.picked_early = getattr(self, "picked_early", []) + picked
            if "rune" in picked:
                raise DiedOutOfView(self.picked_early)
            return
        if (her is not None and getattr(self, "empty_streak", 0) >= LOOK_AFTER
                and time.time() - getattr(self, "looked_at", 0.0) >= LOOK_EVERY):
            # nothing alive in view for a while: her drop where she was = she's dead (her Hell drop always has a rune)
            self.looked_at = time.time()
            self.say(f"nothing in view for {self.empty_streak} sweeps: looking for her drop at her spot")
            self.back_to_her()
            picked = self.loot()
            self.picked_early = getattr(self, "picked_early", []) + picked
            if "rune" in picked:
                raise DiedOutOfView(self.picked_early)
            self.empty_streak = 0
            return
        if her is not None:  # seen her: back to where she was, not on along the path (20:32: lost her that way)
            i = getattr(self, "ring_i", -1)
            v = her + (np.array(SPOT_RING[i % len(SPOT_RING)]) if i >= 0 else 0) - self.offset
            n = float(np.hypot(*v))
            if n <= 60:  # there, and nothing in view: the next point round her spot
                i = self.ring_i = i + 1
                v = her + np.array(SPOT_RING[i % len(SPOT_RING)]) - self.offset
                n = float(np.hypot(*v))
                self.say(f"nothing at {'her spot' if i == 0 else 'ring point ' + str(i)}: "
                         f"ring point {i + 1} ({np.round(v).tolist()} away)")
            else:
                self.say(f"back toward {'her last spot' if i < 0 else 'ring point ' + str(i + 1)} "
                         f"({np.round(v).tolist()} away)")
            self.hop(*(v / n * min(n / 1.17, 380)))  # hop() counts landings at 1.17x the click
            return
        path = getattr(self, "path", None)
        if path:
            from .nav import TP_SETTLE, frame_lag, in_play

            bot = self.bot
            k = getattr(self, "turn", 0)
            ang = path[0] + math.radians(TURNS[k % len(TURNS)])
            dx, dy = in_play(SEARCH_STEP * math.cos(ang), SEARCH_STEP * 0.6 * math.sin(ang))
            pre = cv2.cvtColor(bot.capture.grab()[60:560], cv2.COLOR_BGR2GRAY).astype(np.int16)
            self.hop(dx, dy)
            post = cv2.cvtColor(bot.capture.grab()[60:560], cv2.COLOR_BGR2GRAY).astype(np.int16)
            if float(np.abs(post - pre).mean()) >= 8:
                path.pop(0)
                self.turn = 0
            else:
                self.turn = k + 1
            self.say(f"search hop ({len(path)} left on the path)")
            return
        if self.threat:
            x, y = self.threat
            v = np.array([x - CENTER[0], y - CENTER[1]], float)
            n = float(np.hypot(*v)) or 1.0
            self.hop(*(v / n * min(n, 380)))
        else:
            self.hop(-300, 0)


def fight(bot, limit: float = 120) -> dict:
    """In Tower Cellar Level 5 at the stairs: find her, kill her, loot. {"countess": 0/1, "picked": [...]}"""
    from .durance import automap_shown

    if automap_shown(bot.capture.grab()):
        bot.press("tab")
        bot.kill.sleep(0.3)
    f = CountessFight(bot)
    f.path = [] if f.to_spot() else list(SEARCH)  # no learned spot yet: the survey path (toward_throne) finds her
    try:
        dead = f.kill(limit=limit)
    except DiedOutOfView as e:
        log.info("the Countess died out of view: a rune at her spot after %d empty sweeps (%s)", LOOK_AFTER, e.picked)
        return {"countess": 1, "picked": e.picked}
    early = getattr(f, "picked_early", [])
    log.info("the Countess %s (HP %.0f%% MP %.0f%%)", "dead" if dead else "NOT killed", bot.hp or 0, bot.mp or 0)
    if not dead:
        bot.save_failure("countess_not_killed")
        if getattr(f, "her_world", None) is not None:
            # seen but not seen dying: the Blizzards and the merc often finish her out of view (Stephen 2026-11-30
            # 21:11: "she killed the countess, but never pressed alt"; last read 0.77, no loot step at all)
            f.back_to_her()
            picked = early + f.loot()
            if "rune" in picked:
                # her Hell drop always has a rune (TC "Countess (H)"): one at her last spot = she died out of view
                # (Stephen watched 21:11's "miss": "she did kill the countess")
                log.info("the Countess died out of view: a rune where she was last seen")
                return {"countess": 1, "picked": picked}
            return {"countess": 0, "picked": picked}
        return {"countess": 0, "picked": early}
    return {"countess": 1, "picked": early + f.loot()}
