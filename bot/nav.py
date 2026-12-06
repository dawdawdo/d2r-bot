"""Closed-loop teleport navigation in "world" coordinates relative to the LK waypoint.

World coords = camera offset in screen pixels from the arrival view (x right, y down). Odometry is
phase correlation between consecutive frames: the world scrolls opposite to our movement. Drift
is a few px per hop, fine for distances of a few thousand px.
"""
from __future__ import annotations

import logging
import math

import cv2
import numpy as np

from .recorder import det_label
from .controller import BotError, Controller

log = logging.getLogger(__name__)

CENTER = (640, 330)
VIEW_H = 590
MAX_HOP = 420     # live 2026-10-26: 450 px hops tracked fine, 520 px lost tracking
TP_SETTLE = 0.16  # 2026-10-27 trial (was 0.2); live 2026-10-26: 0.15 s still 10/10 teleports, 0.1 s only 6/10 (tools/tp_rate.py)


PLAY = (20, 20, 1260, 630)  # (x0, y0, x1, y1) a teleport click must land in: the skill bar starts ~650 (y 635 hops land, 698 hit the HUD)


def in_play(dx: float, dy: float) -> tuple[float, float]:
    """Shorten hop (dx, dy) from CENTER, same direction, so its click lands in the play area. A right-click
    on the HUD casts nothing: back_to repeated a 368 px-down hop 6 times without moving (2026-11-08)."""
    x0, y0, x1, y1 = PLAY
    s = 1.0
    for d, c, lo, hi in ((dx, CENTER[0], x0, x1), (dy, CENTER[1], y0, y1)):
        if d > 0 and c + d > hi:
            s = min(s, (hi - c) / d)
        elif d < 0 and c + d < lo:
            s = min(s, (lo - c) / d)
    return dx * s, dy * s


def _small(frame: np.ndarray) -> np.ndarray:
    g = cv2.cvtColor(frame[:VIEW_H], cv2.COLOR_BGR2GRAY)
    s = cv2.resize(g, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA).astype(np.float32)
    return s - s.mean()  # else the window's own shape (holes included) correlates at zero shift


def _small_dungeon(frame: np.ndarray) -> np.ndarray:
    """Dark dungeons: the character's light circle moves with her, so plain brightness says "didn't
    move". High-pass, then normalize local contrast (live Durance 2 pairs, 2026-10-27: plain measured
    (-2, 126) for a true (0, -211); this measures (0, -211))."""
    g = cv2.cvtColor(frame[:VIEW_H], cv2.COLOR_BGR2GRAY).astype(np.float32)
    hp = g - cv2.GaussianBlur(g, (0, 0), 12)
    s = hp / (np.sqrt(cv2.GaussianBlur(hp * hp, (0, 0), 20)) + 2)
    s = cv2.resize(s, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    return s - s.mean()


MIN_RESPONSE = 0.04  # phase-correlation peak below this = frames barely overlap (tracking lost)
# Phase correlation wraps at half the frame (640 x 295 px), so steps near that are ambiguous.
# Live: 420 px across and 270 px down measured fine (resp > 0.1); 530 px at resp 0.03 did not.
# teleport_to keeps hops within MAX_HOP_Y vertically so normal hops stay clear of the limit.
MAX_STEP_X, MAX_STEP_Y = 520, 280
MAX_HOP_Y = 220


# Screen-fixed overlays pull phase correlation toward "didn't move": the "Entering <zone>" banner
# (x 493-789, y 158-173 for Lower Kurast; wider names are wider) plus a hut roof fading out lost
# a hop every run start (2026-10-26). Also the merc portrait, the clock and the chat lines (Terror Zone
# notices, "/players" replies: they stalled the chained town walk). Full-res (x, y, w, h).
STATIC_OVERLAYS = [(360, 145, 560, 45), (0, 0, 90, 85), (1150, 0, 130, 40), (0, 420, 420, 150)]


def _odo_window(shape) -> np.ndarray:
    """Hanning window with soft holes over the static overlays (hard edges would be static too)."""
    mask = np.ones(shape, np.float32)
    for x, y, w, h in STATIC_OVERLAYS:
        mask[y // 2 : (y + h) // 2, x // 2 : (x + w) // 2] = 0
    mask = cv2.GaussianBlur(cv2.erode(mask, np.ones((9, 9), np.uint8)), (0, 0), 4)
    return cv2.createHanningWindow(shape[::-1], cv2.CV_32F) * mask


WEAK_RESPONSE = 0.01  # floor for a peak that agrees with the commanded hop
HOP_GAIN = 1.17      # live 2026-10-26: commanded (-340, -220) landed (-402, -257), 4 times


def _matches_hop(moved: np.ndarray, expect) -> bool:
    if expect is None:
        return False
    want = np.asarray(expect, float) * HOP_GAIN
    n_want, n_moved = float(np.hypot(*want)), float(np.hypot(*moved))
    if float(np.hypot(*(moved - want))) < 0.15 * n_want + 20:
        return True
    # A landing that isn't walkable cuts the hop short along the same line (live: the first LK hop
    # (378, 183) always lands at ~(307, 160), resp 0.034-0.039).
    if n_want < 1 or n_moved < 1:
        return False
    cos = float(np.dot(moved, want)) / (n_want * n_moved)
    return cos > math.cos(math.radians(HOP_SHORT_DEG)) and 0.5 <= n_moved / n_want <= 1.0


HOP_SHORT_DEG = 8
BLOCKED = 60  # dungeon hop into a wall: she barely moves (live Durance: 37 px, resp 0.03-0.04)


class Odometer:
    """`lost` is set when a step can't be trusted (Blizzaga's teleport-on-hit item jumps her
    randomly mid-fight); re-anchor on a landmark (anchor_bonfire) to clear it."""

    def __init__(self, frame: np.ndarray, dungeon: bool = False) -> None:
        self.dungeon = dungeon  # dark areas (Durance): other preprocessing; short steps = blocked hops
        self._prep = _small_dungeon if dungeon else _small
        self.pos = np.array([0.0, 0.0])
        self.prev = self._prep(frame)
        self.win = _odo_window(self.prev.shape)
        self.lost = False
        self.resp = 1.0
        self.since_anchor = 0.0  # px travelled since the last landmark fix (drift grows with it)

    def update(self, frame: np.ndarray, expect=None) -> tuple[float, float]:
        """`expect` = the commanded hop: a weak peak (long diagonal hops overlap little) is still
        trusted when the step matches it (live: landings are ~1.17x the click offset)."""
        cur = self._prep(frame)
        (dx, dy), self.resp = cv2.phaseCorrelate(self.prev, cur, self.win)
        self.prev = cur
        moved = np.array([-dx * 2, -dy * 2])
        self.pos += moved
        self.since_anchor += math.hypot(*moved)
        weak = self.resp < MIN_RESPONSE and not (self.resp >= WEAK_RESPONSE and (
            _matches_hop(moved, expect) or (self.dungeon and expect is not None and math.hypot(*moved) < BLOCKED)))
        if weak or abs(moved[0]) > MAX_STEP_X or abs(moved[1]) > MAX_STEP_Y:
            if not self.lost:
                log.warning("odometry lost: step %s resp %.3f", moved.round().tolist(), self.resp)
            self.lost = True
        return float(moved[0]), float(moved[1])


def frame_lag(bot) -> float:
    """Extra seconds before the screen shows what an input did (config game.frame_lag, per platform).
    GLaDOS/Proton, tools/tp_rate.py 2026-11-08: settle 0.30 s 10/10 hops, 0.20 s 4/10 (Windows: 0.15 s 10/10)."""
    return float((getattr(bot, "cfg", None) or {}).get("game", {}).get("frame_lag") or 0.0)


def mana_wait(bot: Controller, hurt=None) -> None:
    """A character whose teleports outrun his mana (Smoked: ~250 mana, ~20 a teleport, 12-04) waits for it below
    safety.hop_min_mp (0 = never) instead of clicking: a hop without mana doesn't move, which reads as a wall to the
    learners and as "blocked" to the walkers."""
    s = (getattr(bot, "cfg", None) or {}).get("safety", {})
    low = s.get("hop_min_mp", 0)
    mp = getattr(bot, "mp", None)
    if not low or mp is None or mp >= low:
        return
    want, t_end = s.get("hop_resume_mp", 2 * low), bot.clock() + s.get("hop_wait_s", 25)
    log.info("MP %.0f%% < %d%%: waiting for mana", mp, low)
    while bot.clock() < t_end:
        bot.sleep(1.0)
        bot.observe()
        if hurt is not None and (bot.hp or 100) < 85:
            # never stand there taking it (12-05 21:40 ThroatCutter: belt empty, MP 8 %, a pack took her 100 -> 51 %
            # in the 10 s wait): `hurt` fights back (bot/nihlathak.melee_clear)
            log.info("MP %.0f%%, HP %.0f%%: fighting while the mana comes back", bot.mp or 0, bot.hp or 0)
            hurt(bot)
        if bot.mp is not None and bot.mp >= want:
            break


def hop(bot: Controller, odo: Odometer, dx: float, dy: float) -> tuple[float, float]:
    mana_wait(bot)
    before, was_lost = getattr(bot, "frame", None), odo.lost
    bot.hops = getattr(bot, "hops", 0) + 1
    dx, dy = in_play(dx, dy)
    bot.click(int(CENTER[0] + dx), int(CENTER[1] + dy), "right", hover=0)
    bot.sleep(TP_SETTLE + frame_lag(bot))
    bot.frame = bot.capture.grab()
    moved = odo.update(bot.frame, expect=(dx, dy))
    if odo.lost and not was_lost:  # keep the frame pair for review
        log.info("lost on hop (%d, %d)", dx, dy)
        bot.save_failure("odo_lost_after")
        if before is not None:
            bot.frame, after = before, bot.frame
            bot.save_failure("odo_lost_before")
            bot.frame = after
    return moved


def teleport_to(bot: Controller, odo: Odometer, target, tol: float = 70, max_hops: int = 30,
                quiet: bool = False) -> bool:
    """Teleport until within `tol` px of world `target`. Detours sideways when blocked."""
    target = np.asarray(target, float)
    stuck = 0
    for _ in range(max_hops):
        d = target - odo.pos
        dist = math.hypot(*d)
        if dist <= tol:
            return True
        step = d * min(1.0, MAX_HOP / dist, MAX_HOP_Y / max(abs(d[1]), 1e-6))
        if stuck:  # blocked: try rotated directions (+-60 deg, then +-110 deg)
            ang = [60, -60, 110, -110][(stuck - 1) % 4]
            c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            step = np.array([c * step[0] - s * step[1], s * step[0] + c * step[1]])
            step *= min(1.0, MAX_HOP_Y / max(abs(step[1]), 1e-6))  # rotated, it can point off the window
        mx, my = hop(bot, odo, *step)
        if math.hypot(mx, my) < 30:
            stuck += 1
            if stuck > 6:
                break
        else:
            stuck = 0
    if not quiet:  # exploring: unreachable cells are normal
        bot.save_failure("teleport_to_failed")
        log.warning("teleport_to %s failed at %s", target.tolist(), odo.pos.round().tolist())
    return False


def movers(bot: Controller, gap: float = 0.18, min_area: int = 250, odo: Odometer | None = None
           ) -> list[tuple[int, int, int]]:
    """Moving blobs (monsters) between two frames `gap` s apart, excluding the character.
    Returns [(x, y, area)] sorted by area, largest first. Feeds both frames to `odo` if given."""
    f0 = bot.capture.grab()
    if odo is not None:
        odo.update(f0)
    a = cv2.cvtColor(f0[:VIEW_H], cv2.COLOR_BGR2GRAY)
    bot.sleep(gap)
    f = bot.capture.grab()
    if odo is not None:
        odo.update(f)
    b = cv2.cvtColor(f[:VIEW_H], cv2.COLOR_BGR2GRAY)
    d = (cv2.absdiff(a, b) > 25).astype(np.uint8)
    d[CENTER[1] - 70 : CENTER[1] + 40, CENTER[0] - 40 : CENTER[0] + 40] = 0  # our own sprite/effects
    d[:40, 1100:] = 0  # clock
    d = cv2.morphologyEx(d, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    n, _, st, cen = cv2.connectedComponentsWithStats(d)
    out = [(int(cen[i][0]), int(cen[i][1]), int(st[i][4])) for i in range(1, n) if st[i][4] >= min_area]
    return sorted(out, key=lambda t: -t[2])


def fight(bot: Controller, max_casts: int = 4, odo: Odometer | None = None) -> int:
    """Cast the attack skill at moving monsters until nothing moves (or max_casts). Restores Teleport.
    Pass `odo` to keep odometry running through teleport-on-hit jumps."""
    sk = bot.cfg["hotkeys"]["skills"]
    casts = 0
    quiet = 0
    bot.press(sk[bot.cfg["hotkeys"]["attack"]])
    try:
        while casts < max_casts and quiet < 2:
            m = movers(bot, odo=odo)
            if not m:
                quiet += 1
                continue
            quiet = 0
            x, y, _ = m[0]
            bot.click(x, y, "right")
            casts += 1
            bot.sleep(0.5)
    finally:
        bot.press(sk["teleport"])
    if casts:
        log.info("fight: %d casts", casts)
    return casts


def find_fires(frame: np.ndarray, min_area: int = 120) -> list[tuple[int, int, int]]:
    """Bright saturated orange/yellow blobs (bonfires, torches): (x, y, area), largest first."""
    hsv = cv2.cvtColor(frame[:VIEW_H], cv2.COLOR_BGR2HSV)
    m = cv2.inRange(hsv, (5, 120, 200), (35, 255, 255))
    m = cv2.dilate(m, np.ones((5, 5), np.uint8))
    n, _, st, cen = cv2.connectedComponentsWithStats(m)
    out = [(int(cen[i][0]), int(cen[i][1]), int(st[i][4])) for i in range(1, n) if st[i][4] >= min_area]
    return sorted(out, key=lambda t: -t[2])


BONFIRE_AREA = 450  # torches are ~100-300 px of flame at 1280x720; bonfires 600-1500


MAX_LOST_FIX = 1500  # a lost fix bigger than this is probably a different fire (WP braziers, a burning monster)


def anchor_bonfire(bot: Controller, odo: Odometer, bonfire_world, max_err: float = 450) -> bool:
    """Snap odometry to a bonfire at known world coords. Picks the bonfire-sized fire nearest to
    where odometry predicts it. Returns False (odometry unchanged) if none is close enough."""
    frame = bot.capture.grab()
    odo.update(frame)
    px, py = world_to_screen(odo, *bonfire_world)
    fires = [f for f in find_fires(frame) if f[2] >= BONFIRE_AREA]
    if not fires:
        log.info("anchor: no bonfire in view (predicted at %d,%d)", px, py)
        if 100 < px < 1180 and 80 < py < 520 and not odo.lost:  # it should be right there
            log.warning("odometry lost: bonfire should be in view but isn't")
            bot.save_failure("bonfire_missing")
            odo.lost = True
        return False
    fx, fy, _ = min(fires, key=lambda f: math.hypot(f[0] - px, f[1] - py))
    err = math.hypot(fx - px, fy - py)
    if err > (MAX_LOST_FIX if odo.lost else max_err):
        log.info("anchor: nearest bonfire %d px off prediction; not trusting it", err)
        return False
    det_label(bot, frame, "bonfire", point=(fx, fy))
    odo.pos += np.array([px - fx, py - fy], float)  # seen further right = we are further left
    log.info("anchor: corrected odometry by (%d, %d)%s", px - fx, py - fy, " [was lost]" if odo.lost else "")
    odo.lost = False
    odo.since_anchor = 0.0
    return True


ANCHOR_STAND = (0, 160)  # look at the bonfire from just south of it: standing on it, we (and the
                         # merc) hide the flames and it reads as torch-sized (live 2026-10-26)


def bonfire_stand(bonfire_world) -> tuple[float, float]:
    return bonfire_world[0] + ANCHOR_STAND[0], bonfire_world[1] + ANCHOR_STAND[1]


def reanchor(bot: Controller, odo: Odometer, bonfire_world) -> bool:
    """anchor_bonfire; if the bonfire isn't in view, teleport to where odometry thinks it is and
    look again (after a jump the estimate is off, but usually by less than a screen)."""
    if anchor_bonfire(bot, odo, bonfire_world):
        return True
    teleport_to(bot, odo, bonfire_stand(bonfire_world), tol=120, max_hops=8)
    return anchor_bonfire(bot, odo, bonfire_world)


# Lost-odometry search: waypoints relative to where the search starts, ring by ring. The view is
# ~1280 x 590, so ring 1 sees about +-1000 x +-530 px around the start, ring 2 about twice that.
SEARCH_PATTERN = [(400, 0), (400, 250), (0, 250), (-400, 250), (-400, 0), (-400, -250), (0, -250), (400, -250),
                  (800, -250), (800, 250), (0, 500), (-800, 250), (-800, -250), (0, -500)]


def search_bonfire(bot: Controller, odo: Odometer, bonfire_world) -> bool:
    """Odometry is lost and the bonfire isn't where it should be: teleport around the current spot
    until a bonfire-sized fire shows up, then anchor on it. False if none turns up."""
    start = odo.pos.copy()
    for i, off in enumerate(SEARCH_PATTERN):
        bot.check()
        teleport_to(bot, odo, start + off, tol=120, max_hops=3)
        if not any(f[2] >= BONFIRE_AREA for f in find_fires(bot.capture.grab())):
            continue
        odo.lost = True  # this fire is the reference now, whatever odometry predicts
        if anchor_bonfire(bot, odo, bonfire_world):
            log.info("search: found the bonfire after %d waypoints", i + 1)
            return True
    log.warning("search: no bonfire within %d waypoints", len(SEARCH_PATTERN))
    bot.save_failure("bonfire_search_failed")
    return False


def world_to_screen(odo: Odometer, wx: float, wy: float) -> tuple[int, int]:
    return int(CENTER[0] + wx - odo.pos[0]), int(CENTER[1] + wy - odo.pos[1])


def scan_tooltips(bot: Controller, region=(160, 60, 960, 500), step: int = 40) -> list[tuple[int, int, np.ndarray]]:
    """Hover a grid; return points where an object name tooltip appears, with the tooltip crop."""
    from .vision.tooltip import find_tooltip

    rx, ry, rw, rh = region
    hits = []
    for y in range(ry, ry + rh, step):
        for i, x in enumerate(range(rx, rx + rw, step)):
            if i % 6 == 0:
                bot.check()  # HP guardian every ~0.5 s
            bot.input.move(x, y)
            bot.kill.sleep(0.08)
            f = bot.capture.grab()
            box = find_tooltip(f, x, y)
            if box is not None:
                bx, by, bw, bh = box
                hits.append((x, y, f[by : by + bh, bx : bx + bw].copy()))
    bot.input.move(1270, 590)
    return hits


__all__ = ["Odometer", "anchor_bonfire", "reanchor", "search_bonfire", "find_fires", "teleport_to", "hop", "world_to_screen",
           "scan_tooltips", "BotError"]
