"""The Summoner (Act 2 Hell, Arcane Sanctuary): Keys of Hate. Blizzaga (Stephen 2026-11-29: his arm is the SE one).

Waypoint -> the SE arm by teleport: hops heading SE (screen down-right), turning when the odometer says a hop didn't
move her (void under the click: the arm zigzags over small glyph platforms). Probes 2026-12-02: 8 clean hops, a
small platform that blocks SE (a -70 turn gets off it), then a walkway; a robed caster on a pink platform up-right
of its corner by hop ~19. Standing still there is deadly (01:23: a 10 s hover sweep among Specters and the unique
Night Blister killed her), so past the clear stretch every step is the fight loop's: sweep, Blizzard what's found,
hop on when nothing is.

His name bar: templates/name_summoner.png once cut from a live bar; until then any gold (unique) name counts as him
and its bar is saved to logs/summoner/bars/ for the template.
"""
from __future__ import annotations

import logging
import math
import time
from pathlib import Path

import cv2
import numpy as np

from .config import ROOT
from .nav import CENTER, TP_SETTLE, Odometer, frame_lag, in_play, mana_wait

log = logging.getLogger(__name__)

HEADING = 26.6  # degrees, screen (0 = right, 90 = down): SE, along the iso axis (click (340, 170))
TURNS = [0, 35, -35, 70, -70, 105, -105]
HOP = 380  # screen px per click (landings ~1.17x)
MOVED_MIN = 150  # world px the odometer must see for a hop to count
FAN = [(r, a) for r in (300, 450, 600) for a in (-85, -65, -45, -25, -5)]  # extra hover points up-right (r px, deg)
# World px from the waypoint (nav.Odometer on the view), from the 2026-12-02 probes: the small glyph platform where SE
# stops (8 clean hops: (2687-2727, 1227-1265) in three runs), the walkway after the hop up-right off it ((3053, 1161)),
# and where the robed caster stood up-right of it (~(3200-3300, 850-1000), seen from there at 01:09 and 01:19)
# The arm past the junction (automap at the junction, 01:12: a revealed path from ~(-500, +1100) off her down-right past
# (+2200, +2400), automap ~8x): down the stairs chain to it, then along it. The far end (his platform?) is off that view.
ROUTE = [(2700.0, 1250.0)]  # the junction; past it follow_map reads the way off the automap
GOAL = (7000.0, 4500.0)  # on along the arm (unseen yet): the fight loop hops this way, sweeping
NEAR = 250.0      # world px: a route point counts as reached (the automap scale is only known to ~20 %)
GOAL_STAND = 380.0  # world px short of his spot: fight from here
BAR_DIR = ROOT / "logs" / "summoner" / "bars"


class Navigator:
    """Hops toward HEADING, turning through TURNS while blocked; `pos` = world px from the waypoint (odometer)."""

    def __init__(self, bot, heading: float = HEADING) -> None:
        self.bot, self.heading = bot, heading
        self.odo = Odometer(bot.capture.grab())
        self.turn = 0
        self.blocked = 0  # blocked hops in a row
        self.n = 0
        self.shots = ROOT / "logs" / "summoner" / "route" / time.strftime("%m%d-%H%M%S")
        try:
            self.shots.mkdir(parents=True, exist_ok=True)
        except OSError:
            self.shots = None

    def toward(self, target) -> float:
        """Point the heading at a world target; returns the distance to it."""
        v = np.array(target, float) - self.odo.pos
        self.heading = math.degrees(math.atan2(v[1], v[0]))
        return float(np.hypot(*v))

    def step(self, max_px: float = HOP) -> bool:
        bot = self.bot
        hop = min(HOP, max_px)
        ang = math.radians(self.heading + TURNS[self.turn % len(TURNS)])
        dx, dy = in_play(hop * math.cos(ang), hop * math.sin(ang))
        bot.press(bot.cfg["hotkeys"]["skills"]["teleport"])
        bot.click(int(CENTER[0] + dx), int(CENTER[1] + dy), "right", hover=0)
        bot.sleep(TP_SETTLE + frame_lag(bot) + 0.3)
        f = bot.capture.grab()
        mx, my = self.odo.update(f, expect=(dx, dy))
        self.n += 1
        if self.shots is not None:  # for review: where each hop landed
            cv2.imwrite(str(self.shots / f"{self.n:02d}_{self.odo.pos[0]:.0f}_{self.odo.pos[1]:.0f}.jpg"),
                        cv2.resize(f, None, fx=0.5, fy=0.5))
        moved = math.hypot(mx, my) >= MOVED_MIN
        log.info("summoner hop: turn %+d click (%.0f, %.0f) moved (%.0f, %.0f) %s pos %s", TURNS[self.turn % len(TURNS)],
                 dx, dy, mx, my, "ok" if moved else "BLOCKED", self.odo.pos.round().tolist())
        if moved:
            self.turn, self.blocked = 0, 0
        else:
            self.turn += 1
            self.blocked += 1
        return moved


def _fight_base():
    from .andy import AndyFight

    return AndyFight


class SummonerFight(_fight_base()):
    death_hops = 1
    death_wait = 1.0
    empty_sweeps = 1  # an empty sweep -> the next hop along the arm
    wide_after = 99   # no whole-view sweeps: standing still here kills
    too_close = 300
    minion_too_close = 220

    def __init__(self, bot, nav: Navigator, say=log.info) -> None:
        super().__init__(bot, say)
        self.nav = nav

    def is_boss(self, frame, nb: dict) -> bool:
        from .vision.namebar import TEMPLATES, gold_name, is_named

        if (TEMPLATES / "name_summoner.png").exists():
            return is_named(frame, "summoner")
        if not gold_name(frame):
            return False
        n = getattr(self, "bars_saved", 0)
        if n < 8:
            BAR_DIR.mkdir(parents=True, exist_ok=True)
            cv2.imwrite(str(BAR_DIR / f"{time.strftime('%m%d-%H%M%S')}_{n}.png"), frame[0:90, 400:880])
            self.bars_saved = n + 1
        return True

    def _points(self):
        """The usual rings, then a fan up-right where his platform is (out of the rings' reach: 08:11 never hovered him)."""
        yield from super()._points()
        for r, a in FAN:
            x = int(CENTER[0] + r * math.cos(math.radians(a)))
            y = int(CENTER[1] + 0.75 * r * math.sin(math.radians(a)))
            if 40 <= x <= 1240 and 60 <= y <= 560:
                yield x, y

    def toward_throne(self) -> None:
        """Nothing in view: a hop toward his spot (stopping GOAL_STAND short), else a look around it."""
        d = self.nav.toward(GOAL)
        if d > GOAL_STAND + 60:
            self.nav.step(max_px=(d - GOAL_STAND) / 1.17)
        self.last = None


MAP_C = (628, 337)    # automap px of her own spot (durance.EXIT_C)
MAP_SCALE = 8.0       # world px per automap px (~8-10 measured in the sanctuary, 12-02)
SE = np.array([2.0, 1.0]) / math.sqrt(5.0)
MAP_NEAR = 70         # automap px (~560 world): path within one hop's reach -> the furthest SE of it
MAP_FAR = 200         # automap px: beyond this the path isn't "ahead" of her
MAP_MIN_AREA = 300    # px: a path segment (noise near her: monsters, spells, lit stone: mostly < 150)


def map_lines(off: np.ndarray, on: np.ndarray) -> np.ndarray:
    """Pixels the automap added (its strokes are gray like the sanctuary's stone: colour can't tell them apart)."""
    d = on.astype(np.int16).max(axis=2) - off.astype(np.int16).max(axis=2)
    s = cv2.cvtColor(on, cv2.COLOR_BGR2HSV)[..., 1]
    m = ((d >= 25) & (s < 40)).astype(np.uint8)
    m[560:, :] = 0
    m[:115, 1000:] = 0
    return cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))


def map_pair(bot) -> np.ndarray:
    bot.sleep(0.25)
    off = bot.capture.grab()
    bot.press("tab")
    bot.sleep(0.5)
    on = bot.capture.grab()
    bot.press("tab")
    bot.sleep(0.2)
    return map_lines(off, on)


def map_target(lines: np.ndarray, heading=SE) -> np.ndarray | None:
    """World offset to hop toward along the revealed path (Stephen's own run drew it): within MAP_NEAR the stroke
    furthest along `heading`, else the nearest stroke ahead. None if no path is drawn near her."""
    n, lab, stats, _ = cv2.connectedComponentsWithStats(lines, 8)
    big = np.zeros(n, bool)
    big[1:] = stats[1:, cv2.CC_STAT_AREA] >= MAP_MIN_AREA
    ys, xs = np.nonzero(big[lab])
    if not len(xs):
        return None
    p = np.stack([xs - MAP_C[0], ys - MAP_C[1]], 1).astype(float)
    r = np.hypot(p[:, 0], p[:, 1])
    keep = (r >= 8) & (r <= MAP_FAR)
    p, r = p[keep], r[keep]
    if not len(p):
        return None
    near = r <= MAP_NEAR
    if near.sum() >= 15:
        q = p[near]
        best = q[np.argmax(q @ heading)]
    else:
        ahead = (p @ heading) > -0.3 * r  # not straight back
        q = p[ahead] if ahead.any() else p
        best = q[np.argmin(np.hypot(q[:, 0], q[:, 1]))]
    return best * MAP_SCALE


def follow_map(bot, nav: Navigator, stops: int = 30) -> int:
    """Past the junction: at every stop an automap pair, a hop toward the revealed path's next point SE. Returns stops."""
    for i in range(stops):
        bot.check()
        lines = map_pair(bot)
        t = map_target(lines)
        if nav.shots is not None:
            cv2.imwrite(str(nav.shots / f"map_{i:02d}.png"), lines * 255)
        if t is None:
            log.info("summoner: no revealed path near her at stop %d", i)
            return i
        d = float(np.hypot(*t))
        nav.heading, nav.turn = math.degrees(math.atan2(t[1], t[0])), 0
        moved = nav.step(max_px=min(HOP, d / 1.17 + 30))
        log.info("summoner: map stop %d: path point %s world px away -> %s", i, np.round(t).tolist(),
                 "moved" if moved else "blocked")
        if not moved:  # the point is on a level the click can't reach: try the turns once
            for _ in range(3):
                if nav.step(max_px=min(HOP, d / 1.17 + 30)):
                    break
    return stops


def navigate_route(bot, nav: Navigator, budget: int = 40) -> bool:
    """Plain hops (no sweeps) through ROUTE, each toward the next point with turns when blocked. True if all reached."""
    used = 0
    for target in ROUTE:
        while nav.toward(target) > NEAR:
            if used >= budget:
                log.info("summoner: route hop budget used short of %s (at %s)", target, nav.odo.pos.round().tolist())
                return False
            bot.check()
            d = nav.toward(target)
            nav.step(max_px=d / 1.17 + 40)
            used += 1
        log.info("summoner: route point %s reached (at %s, %d hops)", target, nav.odo.pos.round().tolist(), used)
        nav.turn = nav.blocked = 0
    return True


def run(bot, limit: float = 150) -> dict:
    """At the Arcane Sanctuary waypoint: the arm, the fight, the loot. {"summoner": 0/1, "picked": [...]}"""
    nav = Navigator(bot)
    navigate_route(bot, nav)  # ROUTE[0]: the junction, 8 clean hops
    follow_map(bot, nav)
    f = SummonerFight(bot, nav)
    dead = f.kill(limit=limit)
    log.info("the Summoner %s (HP %.0f%% MP %.0f%%) at %s from the waypoint", "dead" if dead else "NOT killed",
             bot.hp or 0, bot.mp or 0, nav.odo.pos.round().tolist())
    picked = f.loot()
    return {"summoner": int(dead), "picked": picked, "pos": nav.odo.pos.round().tolist()}


# --- Stephen's recorded route (tools/record_route.py --summoner, 2026-12-03) --------------------------------------
ROUTE_DIR = ROOT / "maps" / "blizzaga_hell" / "summoner_route"
CLICK_Y_MAX = 630  # his casts reached y 618 (above the centre HUD bar, which starts ~650): keep them, clamp lower ones
GLOBE_Y_MAX = 610  # ... but the life / mana globes' frames rise higher at the sides (x < 380, x > 900): 12-05 21:12 a
                   # click at (320, 624) landed on the life globe's angel 36 times and never teleported, while
                   # Stephen's own (321, 606) did teleport (575 made that click a hop back onto the route 19 times)
HUD_OVER = 25      # px below that line before a shifted click counts as on the HUD (the hop back first)


def y_max(x: float) -> int:
    """The lowest screen y a click at x still lands on the floor."""
    return GLOBE_Y_MAX if x < 380 or x > 900 else CLICK_Y_MAX


def recorded_steps(folder: Path = ROUTE_DIR) -> list[dict]:
    """The recorded clicks up to his first attack on the Summoner (the first left click after the teleports)."""
    import json

    steps = json.loads((folder / "route.json").read_text())["steps"]
    out, teleported = [], False
    for st in steps:
        if st["button"] == "right":
            teleported = True
        elif teleported:  # a left click after the teleports: he's at the Summoner, attacking
            break
        out.append(st)
    return out


def view_offset(a: np.ndarray, b: np.ndarray) -> tuple[float, float, float]:
    """(dx, dy, response): how far view `b` is shifted from `a` (phase correlation on high-passed half-size grays)."""
    def prep(f):
        g = cv2.cvtColor(cv2.resize(f[:560], None, fx=0.5, fy=0.5), cv2.COLOR_BGR2GRAY).astype(np.float32)
        return g - cv2.GaussianBlur(g, (0, 0), 6)
    pa, pb = prep(a), prep(b)
    win = cv2.createHanningWindow(pa.shape[::-1], cv2.CV_32F)
    (dx, dy), r = cv2.phaseCorrelate(pa, pb, win)
    return dx * 2, dy * 2, r


def replay_route(bot, folder: Path = ROUTE_DIR, shots: Path | None = None) -> list[tuple[float, float, float]]:
    """Click his recorded casts from the waypoint arrival (same screen points: teleports land where clicked), one at a
    time. After each, the view is compared with his view after the same step: [(dx, dy, response)] per step."""
    steps = recorded_steps(folder)
    tp = bot.cfg["hotkeys"]["skills"]["teleport"]
    drift = []
    for st in steps:
        bot.check()
        x, y = st["click"]
        y = min(y, CLICK_Y_MAX)
        if st["button"] == "right":
            bot.press(tp)
            bot.click(int(x), int(y), "right", hover=0)
            bot.sleep(TP_SETTLE + frame_lag(bot) + 0.25)
        else:
            bot.click(int(x), int(y))  # his first step: a walk off the waypoint
            bot.sleep(0.9)
        f = bot.capture.grab()
        ref = cv2.imread(str(folder / st["view"]))
        d = view_offset(ref, f) if ref is not None and ref.shape == f.shape else (0.0, 0.0, 0.0)
        drift.append(d)
        log.info("summoner replay step %d: click (%d, %d) %s; view vs his: (%.0f, %.0f) resp %.2f", st["i"], x, y,
                 st["button"], *d)
        if shots is not None:
            cv2.imwrite(str(shots / f"replay_{st['i']:02d}.jpg"), cv2.resize(f, None, fx=0.5, fy=0.5))
    return drift


# --- following his path by his views (visual teach and repeat, 2026-12-03) ---------------------------------------
# Replaying his clicks drifted from the first step (his walk off the waypoint, held casts at their own rhythm). His
# views do better: the shift between two of them (ORB features) is how far he moved, so they chain into his path, every
# point of which he stood on (walkable). At each stop: which of his views the current view matches (and how far it's
# shifted from it) says where she is on his path; she teleports to the furthest point of it within reach.
REACH = 420.0       # screen px per teleport toward his path (our 380 px clicks landed ~445)
MIN_INLIERS = 15    # matched features agreeing on one shift (his own consecutive views)
MATCH_INLIERS = 25  # ... for placing her on his path (27-39 were false matches, 12-03 23:15)
MATCH_SHIFT = 480   # screen px: a hop moves the view at most ~445 px; bigger "shifts" were false matches
STUCK_HOPS = 3      # the same match and shift this many hops in a row: she can't get closer
_ORB = None


def _orb_prep(f: np.ndarray) -> np.ndarray:
    if f.shape[1] != 1280:
        f = cv2.resize(f, (1280, 720))
    g = cv2.createCLAHE(2.0, (8, 8)).apply(cv2.cvtColor(f[:560], cv2.COLOR_BGR2GRAY))
    g[:150, 960:] = 0   # area / difficulty / terror-zone text (static: it matched itself at zero shift; 6 lines with a
                        # terror zone up, to y ~140)
    g[CENTER[1] - 110:CENTER[1] + 30, CENTER[0] - 55:CENTER[0] + 55] = 0  # her own sprite: always at the centre, it
                        # voted for a zero shift between any two views (12-04)
    g[:95, :120] = 0    # merc portrait
    g[480:, :250] = 0   # life text, orb top
    g[480:, 1030:] = 0  # mana text, orb top
    return g


def orb_features(f: np.ndarray):
    global _ORB
    if _ORB is None:
        _ORB = cv2.ORB_create(2000, scaleFactor=1.2, nlevels=6, fastThreshold=10)
    return _ORB.detectAndCompute(_orb_prep(f), None)


def orb_shift(fa, fb, max_shift: float | None = None, ratio: float | None = None) -> tuple[np.ndarray, int] | None:
    """How far view b's content is shifted from view a's (screen px) and how many features agree; None if too few.
    `max_shift`: only shifts up to this long count (the sanctuary's repeated walkways match far away). `ratio`: None
    when a second shift (30+ px from the best) has at least this share of the best one's features (ambiguous)."""
    (ka, da), (kb, db) = fa, fb
    if da is None or db is None or len(ka) < 8 or len(kb) < 8:
        return None
    m = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(da, db)
    if len(m) < 8:
        return None
    v = np.array([np.subtract(kb[x.trainIdx].pt, ka[x.queryIdx].pt) for x in m])
    if max_shift is not None:
        v = v[np.hypot(v[:, 0], v[:, 1]) <= max_shift]
        if len(v) < 8:
            return None
    counts = (np.hypot(v[:, None, 0] - v[None, :, 0], v[:, None, 1] - v[None, :, 1]) < 12).sum(1)
    best = v[int(np.argmax(counts))]
    inl = v[np.hypot(*(v - best).T) < 12]
    if ratio is not None:
        far = np.hypot(*(v - best).T) >= 30
        if far.any() and counts[far].max() >= ratio * counts.max():
            return None
    return inl.mean(0), int(len(inl))


def his_path(folder: Path = ROUTE_DIR) -> tuple[list[np.ndarray], list]:
    """His positions after each recorded step (screen px from where he started; the camera follows him, so his
    position moves opposite to the view's shift) and each view's features."""
    feats = [orb_features(cv2.imread(str(folder / st["view"]))) for st in recorded_steps(folder)]
    pos = [np.zeros(2)]
    for a, b in zip(feats, feats[1:]):
        r = orb_shift(a, b)
        d = r[0] if r is not None and r[1] >= MIN_INLIERS // 2 else np.zeros(2)
        pos.append(pos[-1] - d)
    return pos, feats


def follow_path(bot, folder: Path = ROUTE_DIR, max_hops: int = 30, shots: Path | None = None) -> bool:
    """Teleport along his path (his_path) from the waypoint to his last positions (the Summoner's platform).

    Where she is on his path (q, in his coordinates) is dead-reckoned from her own frames: before and after a hop they
    overlap a lot, so their ORB shift is how far she moved. His views only correct q when the match agrees with that
    estimate (12-03 23:20: his views alone matched the arm's repeated walkways, up to ~200 features for unrelated
    views, and placed her far ahead of where she stood). Every target is a point he stood on. True if she got to his
    last positions."""
    pos, feats = his_path(folder)
    n = len(pos)
    tp = bot.cfg["hotkeys"]["skills"]["teleport"]
    f = bot.capture.grab()
    ff = orb_features(f)
    q, idx = pos[0].copy(), 0
    best = max(((j, orb_shift(feats[j], ff)) for j in range(3)), key=lambda t: t[1][1] if t[1] else -1)
    if best[1] is not None and best[1][1] >= 40:
        q = pos[best[0]] - best[1][0]
    log.info("summoner path: start at %s (his view %d)", q.round().tolist(), best[0])
    blocked = 0
    for hop in range(max_hops):
        bot.check()
        dist = [float(np.hypot(*(p_ - q))) for p_ in pos]
        idx = max(idx, int(np.argmin(dist[idx:])) + idx)
        if idx >= n - 5 and min(dist[-5:]) < 120:
            log.info("summoner path: at his last positions (near his point %d) after %d hops", idx, hop)
            return True
        ahead = [m for m in range(idx + 1, n) if dist[m] <= REACH]
        m = max(ahead) if ahead else min(idx + 1, n - 1)
        if blocked:  # the last click didn't move her: a nearer point of his (the far one may sit across a gap edge)
            m = max(idx + 1, m - blocked)
        target = pos[m] - q
        if np.hypot(*target) > REACH:
            target = target / np.hypot(*target) * REACH
        dx, dy = in_play(float(target[0]), float(target[1]))
        bot.press(tp)
        bot.click(int(CENTER[0] + dx), int(CENTER[1] + dy), "right", hover=0)
        bot.sleep(TP_SETTLE + frame_lag(bot) + 0.3)
        g = bot.capture.grab()
        fg = orb_features(g)
        r = orb_shift(ff, fg)
        moved = -r[0] if r is not None and r[1] >= 20 else np.array([dx, dy]) * 1.17
        how = "frames" if r is not None and r[1] >= 20 else "assumed"
        q_dead = q + moved
        fix = None
        for j in range(max(0, m - 2), min(n, m + 3)):
            r2 = orb_shift(feats[j], fg)
            if r2 is not None and r2[1] >= 25 and np.hypot(*(pos[j] - r2[0] - q_dead)) < 150:
                if fix is None or r2[1] > fix[2]:
                    fix = (j, pos[j] - r2[0], r2[1])
        q = fix[1] if fix else q_dead
        blocked = blocked + 1 if np.hypot(*moved) < 40 else 0
        log.info("summoner path: hop %d -> his point %d click (%.0f, %.0f); moved %s (%s); %s; at %s", hop, m, dx, dy,
                 moved.round().tolist(), how, f"fixed by his view {fix[0]} ({fix[2]} features)" if fix else "no fix",
                 q.round().tolist())
        if shots is not None:
            cv2.imwrite(str(shots / f"path_{hop:02d}.jpg"), cv2.resize(g, None, fx=0.5, fy=0.5))
        ff = fg
        if blocked >= 4:
            log.info("summoner path: blocked 4 hops in a row near his point %d", idx)
            return idx >= n - 6
    log.info("summoner path: out of hops")
    return False


JUNCTION_STEP = 7  # his recorded steps from here on start at the junction (his views 5-6 = our 8 SE hops' platform)


def replay_from_junction(bot, folder: Path = ROUTE_DIR, shots: Path | None = None) -> int:
    """The waypoint -> junction leg by our own SE hops (8 clean hops, reliable in every probe), then his recorded casts
    from the junction on, clicked as he clicked them (same screen points: from the same spot they land where his did;
    his blocked ones don't move her either). Returns casts made."""
    nav = Navigator(bot)
    navigate_route(bot, nav)
    tp = bot.cfg["hotkeys"]["skills"]["teleport"]
    done = 0
    for st in recorded_steps(folder):
        if st["i"] < JUNCTION_STEP or st["button"] != "right":
            continue
        bot.check()
        x, y = st["click"]
        y = min(y, CLICK_Y_MAX)
        bot.press(tp)
        bot.click(int(x), int(y), "right", hover=0)
        bot.sleep(TP_SETTLE + frame_lag(bot) + 0.25)
        done += 1
        if shots is not None:
            cv2.imwrite(str(shots / f"hybrid_{st['i']:02d}.jpg"), cv2.resize(bot.capture.grab(), None, fx=0.5, fy=0.5))
    log.info("summoner: %d of his casts replayed from the junction", done)
    return done


# --- teach and repeat on his 12-04 recording (single clicks) ------------------------------------------------------
# Stephen re-recorded 12-04 16:12 with single right-clicks (~0.5 s apart; the automap overlay was on). Each view is
# saved 0.35 s after its click, so his view i-1 shows where he stood when he made click i (checked: the shift between
# views i-1 and i matches click i's offset in 20 of the 30 hops). Replay: before click i, the shift of our view from
# his view i-1 (ORB, short shifts only) says how far she is from where he stood; his click plus that shift lands
# where his did. His overlay lines don't exist in our frames (automap off), so they never match.
CAST_STILL = 30.0    # screen px: a trailing click whose view moved less than this from the one before was a cast
CAST_FEATURES = 100  # ... with this many features agreeing (blocked teleports mid-route also don't move: only the
                     # trailing run counts; 12-04: his click 31 was his first Blizzard, 0.55 s after his last teleport)
TEACH_SHIFT = 200.0  # screen px: her offset from where he stood that a fix may correct (a hop is ~450)
TEACH_INLIERS = 50   # features agreeing on a fix (12-04 16:31: wrong matches had up to ~60 at any shift, mostly <40
                     # within 200 px; right ones 100-500)
TEACH_ARRIVED = 80   # features matching his last view: she's on his platform
TEACH_AMBIGUOUS = 0.6  # a fix is dropped when another shift has this share of its features (12-04 16:37: his click 11
                       # among a monster pack got (96, 47) where the good run had (115, -96), and the route was lost)
TEACH_RETRIES = 2    # a click that didn't move her is made again this many times
TEACH_AHEAD = 4      # the route's views looked at past the current one (a landing a step or two ahead)
TEACH_LOST = 3       # unmatched views in a row: lost, no more blind clicks
TEACH_STAYED_MAX = 6  # clicks in a row that didn't move her: stuck (12-04 21:04 a total of 8 over 34 clicks, mostly
                      # single hits mid-cast, gave up a route that was on track)
TEACH_RECENTER = 60  # screen px off the route after a blocked click: the short hop back onto it first
TEACH_MAX_FIX = 600.0  # screen px: a corrected (overlay_gain) shift longer than this is a wrong match (21:31: "at view 2,
                       # (928, -272)" right after view 3 sent her back into a pack); the next candidate, else no match
ENGAGED_HP = 85        # % life after a click: the engaged fight (losing life to a pack she should kill, not hop through)
ENGAGED_GAP = 4.0      # s between engaged fights
TEACH_FINISH = 3     # extra clicks at the end when the last views don't match within TEACH_SHIFT
TEACH_FINISH_SHIFT = 400.0  # ... looked for this far off (only the route's last 3 views: his platform is distinctive)
TEACH_RECKON = 5     # the Summoner: every click made, the last one moved her, and a real match this close to the end:
                     # arrived by dead reckoning (12-07: 3 of 8 "route lost" were at view 24-25 with clicks 26-28 made
                     # and moving; his platform full of fire and minions matched nothing, and the run left unfought)


BOT_ROUTE_DIR = ROOT / "maps" / "blizzaga_hell" / "summoner_route_bot"  # her own run along his route (teach_replay)


def route_dir() -> Path:
    """Her own recorded run when there is one (her frames match hers far better than his: no automap overlay, the same
    HUD), else Stephen's."""
    return BOT_ROUTE_DIR if (BOT_ROUTE_DIR / "route.json").exists() else ROUTE_DIR


def record_to(folder: Path) -> Path | None:
    """Where a run that arrives saves itself: following Stephen's route, or her own one cut from half-size frames
    (12-04 16:35 run), it becomes her route; a full-size route of hers stays as it is."""
    import json

    if folder == ROUTE_DIR or json.loads((folder / "route.json").read_text()).get("half"):
        return BOT_ROUTE_DIR
    return None


def route_parts(folder: Path = ROUTE_DIR) -> tuple[list[dict], list[dict], dict]:
    """The teleports to the Summoner's platform, the casts aimed at him (his trailing right clicks that didn't move
    him, or the route's own "aim" list), and every view's ORB features by step."""
    import json

    steps = recorded_steps(folder)
    feats = {st["i"]: orb_features(cv2.imread(str(folder / st["view"]))) for st in steps}
    aim = json.loads((folder / "route.json").read_text()).get("aim")
    if aim is not None:
        return steps, [{"i": -1, "button": "right", "click": list(c)} for c in aim], feats
    k = len(steps)
    while k > 1:
        r = orb_shift(feats[steps[k - 2]["i"]], feats[steps[k - 1]["i"]])
        if r is None or r[1] < CAST_FEATURES or np.hypot(*r[0]) >= CAST_STILL:
            break
        k -= 1
    return steps[:k], [st for st in steps[k:] if st["button"] == "right"], feats


OVERLAY_SCENE_MIN = 12  # floor features agreeing on a shift: enough to use them instead of the automap strokes'
OVERLAY_MAX = 80.0      # px: the strokes move ~1/8 of a hop (~600 px at most): a longer shift is the floor's own
ADVANCE_TOL = 150.0     # px: her offset from view m within this of his hop m -> m+1: she's at view m+1 (teach_replay)


def scene_only(f: np.ndarray) -> np.ndarray:
    """The frame without the automap overlay's strokes (light, unsaturated lines) and the HUD: the floor's features."""
    g = f.astype(np.int16)
    hi, lo = g.max(axis=2), g.min(axis=2)
    ov = cv2.dilate(((hi - lo < 22) & (hi > 60)).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    out = f.copy()
    out[ov] = 0
    out[600:] = 0
    return out


def true_shift(r, scene_a, scene_b, gain: float, max_shift: float | None = None):
    """A shift read with the automap overlay up (orb_shift's (shift, n), or None), corrected. The overlay is drawn at
    map scale around her, so it moves 1/gain of the floor (~1/8): in the dark halls its strokes outnumber the floor's
    features and the shift comes out ~8x short (12-05 21:03, ThroatCutter: all features said 17 px off his view 3, the
    floor's alone 130 px; six pairs, ratio 7.4-8.5). The floor's own shift when enough of it agrees, else the
    strokes' times gain. n stays the full match's count (the thresholds were set on it). gain 0: r unchanged."""
    if not gain:
        return r
    if scene_a is not None and scene_b is not None:
        rs = orb_shift(scene_a, scene_b, max_shift=None if max_shift is None else max_shift * gain)
        if rs is not None and rs[1] >= OVERLAY_SCENE_MIN:
            return rs[0], (r[1] if r is not None else rs[1])
    if r is None:
        return None
    if float(np.hypot(*r[0])) > OVERLAY_MAX:  # (21:36: his views 11 -> 12 read -537 px, the lit floor's; x8 = -4,298)
        return r
    return r[0] * gain, r[1]


def still_views(route: list[dict], feats: dict, scene: dict | None = None, gain: float = 0) -> list[bool]:
    """Per recorded click: True if his view after it shows him where he stood before it (the click didn't move him:
    hit while casting, or a target he couldn't reach). 12-04: his clicks 5 and 12."""
    out = [False]
    for a, b in zip(route, route[1:]):
        r = orb_shift(feats[a["i"]], feats[b["i"]])  # the best shift at any length: capped short, the repeated floor
        if gain and scene is not None:
            r = true_shift(r, scene.get(a["i"]), scene.get(b["i"]), gain)
        out.append(r is not None and r[1] >= CAST_FEATURES and float(np.hypot(*r[0])) < CAST_STILL)  # tiles lined up
    return out


def teach_replay(bot, folder: Path | None = None, shots: Path | None = None, record: Path | None = None,
                 parts: tuple | None = None, tag: str = "summoner teach", lost_max: int = TEACH_LOST,
                 finish_lost: bool = False, engaged=None, overlay_gain: float = 0,
                 arrived_min: int = TEACH_ARRIVED, reckon_end: int = 0) -> dict:
    """The recorded teleports from the Arcane Sanctuary waypoint to the Summoner's platform. The map is the same every
    game (offline: the seed stays with the character), so a click made from where the route stood lands where it
    landed. Before each click: which of the route's next views ours matches best (and how far it's shifted) says where
    she is on it; she makes the click that followed that view, plus the shift. So a landing a step ahead or behind
    (12-04 16:58: the reference's own detour at clicks 10-11 put her one step ahead) is picked up, clicks that didn't
    move the recorder are skipped, and one that doesn't move her (hit while casting) is made again.
    {"steps", "clicks", "retries", "arrived", "aim": the casts at the Summoner, shifted the same way}.
    `parts`: (route, casts, features) when the caller cut them itself (bot/nihlathak.py: one leg of a longer
    recording); `tag` starts the log lines; `lost_max`: unmatched views in a row that end the route; `finish_lost`: the
    wider look at the route's last views even after that (`engaged(bot)`: called when hops keep not moving her or she's
    hurt after one, ThroatCutter fights what's on her: bot/nihlathak.melee_clear) (it clicks only on a match: 12-05 16:16 Nihlathak's leg 1 gave
    up three clicks from the end, its blind clicks right)."""
    folder = folder or route_dir()
    route, casts, feats = parts if parts is not None else route_parts(folder)
    # overlay_gain: views with the automap up (Nihlathak's): shifts from the floor's features, else the strokes' x gain
    gain = overlay_gain if folder is not None else 0
    scene = {st["i"]: orb_features(scene_only(cv2.imread(str(folder / st["view"])))) for st in route} if gain else {}
    still = still_views(route, feats, scene, gain)
    n = len(route)
    # his hop from each view to the next (overlay_gain only): she can land where he did and still match only the view
    # before it (21:35: his dark view 4, his pack in it, never matched; she was offset from view 3 by his hop 3 -> 4,
    # (304, -150) vs his (328, -215), and made click 4 again and again)
    # A teleport lands where it's clicked, so his click predicts his hop too (21:48: his dark views 7 -> 8 read (-114,
    # -33), she landed (-368, -140) from view 7 as his click (1117, 445) says, (-477, -115)): the measured hop when it
    # agrees with the click's, else the click's
    hops = [None] * n
    if gain:
        for k in range(n - 1):
            if still[k + 1]:
                continue
            by_click = -(np.asarray(route[k + 1]["click"], float) - np.asarray(CENTER, float))  # (her hops here land a
            # little short of the click, not HOP_GAIN long: walls and the dark floor's shift)
            r = true_shift(orb_shift(feats[route[k]["i"]], feats[route[k + 1]["i"]]), scene[route[k]["i"]],
                           scene[route[k + 1]["i"]], gain)
            hop = r[0] if r is not None and float(np.hypot(*(r[0] - by_click))) < 150 else by_click
            hops[k] = hop if float(np.hypot(*hop)) >= 100 else None
    tp = bot.cfg["hotkeys"]["skills"]["teleport"]
    mine = []  # (click, full frame after it) of the clicks that moved her: her own route if she arrives
    frame = bot.capture.grab()
    prev = orb_features(frame)
    prev_scene = orb_features(scene_only(frame)) if gain else None
    j, target, clicks, retries, stuck, lost, blocked = -1, -1, 0, 0, 0, 0, 0
    recenter_blocked = False  # the last click was the hop back onto the route and it didn't move her
    arrived, shift, nf = False, np.zeros(2), 0
    engaged_at = -1e9
    matched = -1  # the last view really matched (j also advances by dead reckoning)
    stayed_since = 0  # clicks since that match that didn't move her
    while clicks < 2 * n + 10:
        bot.check()
        last_one = reckon_end > 0 and target == n - 2 and stayed_since == 0 and matched >= n - 1 - reckon_end
        # (the route's final click still to make, every click since the last match moved her: make it, then reckon.
        # 12-07 04:21: view 23 matched, clicks 25-27 moved her, and the third unmatched view gave up one click short)
        if lost >= lost_max + last_one or blocked >= TEACH_STAYED_MAX:
            # blind clicks walk her into packs: 12-04 17:51 four "no match" clicks on, every hop blocked by hits, a
            # chicken at 20 %
            log.info("%s: giving up (%d unmatched in a row, %d blocked clicks in a row)", tag, lost, blocked)
            break
        cands = []
        for m in range(max(0, j - 1), min(n, j + TEACH_AHEAD + 1)):
            r = orb_shift(feats[route[m]["i"]], prev, max_shift=TEACH_SHIFT, ratio=TEACH_AMBIGUOUS)
            if r is not None and r[1] >= TEACH_INLIERS:
                cands.append((r[1], m, r[0]))
        if cands and gain:
            ok = []
            for c in sorted(cands, key=lambda c: -c[0]):
                fixed = true_shift((c[2], c[0]), scene[route[c[1]]["i"]], prev_scene, gain, TEACH_SHIFT)[0]
                if float(np.hypot(*fixed)) <= TEACH_MAX_FIX:
                    ok.append((c[0], c[1], fixed))
                    break
                log.info("%s: view %d (%d features) corrected to %s px: a wrong match", tag, c[1], c[0],
                         np.round(fixed).astype(int).tolist())
            cands = ok
        if cands:
            nf, m, shift = max(cands, key=lambda c: c[0])
            if m == target - 1 and hops[m] is not None and float(np.hypot(*(shift - hops[m]))) < ADVANCE_TOL:
                log.info("%s: at view %d by his hop (offset %s from view %d, his hop %s)", tag, m + 1,
                         np.round(shift).astype(int).tolist(), m, np.round(hops[m]).astype(int).tolist())
                shift, m = shift - hops[m], m + 1
            while m + 1 < n and still[m + 1]:  # his views repeat where a click didn't move him: the last of them
                m += 1
            j, how, lost = m, f"at view {m} ({nf} features)", 0
            matched, stayed_since = m, 0
        else:
            shift, nf = np.zeros(2), 0
            j, how = max(j, target), "no match"
            lost += j >= 0
        if j >= n - 1:
            arrived = nf >= arrived_min
            break
        nxt = j + 1
        while nxt < n - 1 and still[nxt]:
            nxt += 1
        if nxt == target and stuck >= TEACH_RETRIES:  # the same click keeps not moving her: the next one
            nxt, stuck = min(nxt + 1, n - 1), 0
        st = route[nxt]
        x, y = st["click"][0] + shift[0], st["click"][1] + shift[1]
        off = not (20 <= x <= 1260 and 60 <= y <= y_max(x))
        hud = not (20 <= x <= 1260) or y > y_max(x) + HUD_OVER  # clamped there it lands on the HUD / edge: no teleport
        far = float(np.hypot(*shift)) > TEACH_RECENTER
        recenter = j >= 0 and not recenter_blocked and (
            (hud and float(np.hypot(*shift)) > 15) or (off and far) or (stuck and far))
        # (off the top only when far: clamped to y 60 it still teleports, and a hop back of < 60 px barely moves the
        # view, so it reads as blocked: 12-05 15:22 five in a row at the Halls of Vaught arrival. Never twice in a row
        # after a blocked one: 15:14 a pack on her, the 96 px hop back made 6 times, each lost to hit recovery)
        if recenter:
            # (also when the last click didn't move her and she's well off the route: 12-04 18:37, 154 px off at view
            # 17, the shifted click was blocked 8 times)
            # the shifted click is off the clickable ground (12-04 17:44: y 651 clamped to 630, the HUD's edge, took
            # 57 clicks that never teleported): first the short hop to where the route stood, then its click
            st = {"i": f"{route[j]['i']} (back on the route)", "click": [CENTER[0], CENTER[1]]}
            nxt = target
        x = int(np.clip(st["click"][0] + shift[0], 20, 1260))
        y = int(np.clip(st["click"][1] + shift[1], 60, y_max(x)))
        mana_wait(bot, engaged)  # a hop without mana doesn't move: it would read as blocked (ThroatCutter's Enigma, 12-05)
        bot.press(tp)
        bot.click(x, y, "right", hover=0)
        bot.sleep(TP_SETTLE + frame_lag(bot) + 0.3)
        clicks += 1
        frame = bot.capture.grab()
        cur = orb_features(frame)
        cur_scene = orb_features(scene_only(frame)) if gain else None
        mv = true_shift(orb_shift(prev, cur), prev_scene, cur_scene, gain)
        stayed = mv is not None and mv[1] >= CAST_FEATURES and float(np.hypot(*mv[0])) < CAST_STILL / 2
        stuck = stuck + 1 if stayed and nxt == target else (1 if stayed else 0)
        retries += stayed
        stayed_since += stayed
        blocked = blocked + 1 if stayed else 0
        recenter_blocked = recenter and stayed
        target = nxt
        if engaged is not None and (bot.hp or 100) < ENGAGED_HP and bot.clock() - engaged_at > ENGAGED_GAP:
            # hits keep cancelling her hops (12-05 20:53: ThroatCutter pinned by a Temple Guard pack at a wall, 15 s of
            # 20 px hops back and forth, chicken at 43 %): fight them, then go on from wherever that left her. Only when
            # she's losing life: a hop that a wall stops is the retry rule's (21:12: 13 fights with nothing there, and the
            # reset retry count kept the same dead click going)
            log.info("%s: HP %s after a click (blocked %d in a row): fighting what's on her", tag, bot.hp, blocked)
            engaged(bot)
            engaged_at = bot.clock()
            blocked, recenter_blocked = 0, False
            frame = bot.capture.grab()
            cur = orb_features(frame)
            cur_scene = orb_features(scene_only(frame)) if gain else None
        log.info("%s: %s, shift (%.0f, %.0f) -> click %s %s at (%d, %d); moved %s%s", tag, how, shift[0],
                 shift[1], st["i"], st["click"], x, y, "?" if mv is None else f"({mv[0][0]:.0f}, {mv[0][1]:.0f}) "
                 f"{mv[1]}", " - STAYED" if stayed else "")
        if shots is not None and isinstance(st["i"], int):
            cv2.imwrite(str(shots / f"teach_{clicks:02d}_{st['i']:02d}.jpg"), cv2.resize(frame, None, fx=0.5, fy=0.5))
        if not stayed and isinstance(st["i"], int):
            mine.append(((x, y), frame))
        prev, prev_scene = cur, cur_scene
    for _ in range(TEACH_FINISH if not arrived and (finish_lost or lost < lost_max) and blocked < TEACH_STAYED_MAX
                   else 0):
        # the last views didn't match within TEACH_SHIFT (12-04 21:16: at view 28 by dead reckoning, 0 features): a
        # wider look at the route's last views, and their click from wherever she is
        frame = bot.capture.grab()
        prev = orb_features(frame)
        prev_scene = orb_features(scene_only(frame)) if gain else None
        cands, best = [], 0
        for m in range(max(0, n - 3), n):
            r = orb_shift(feats[route[m]["i"]], prev, max_shift=TEACH_FINISH_SHIFT, ratio=TEACH_AMBIGUOUS)
            best = max(best, r[1] if r is not None else 0)
            if r is not None and r[1] >= TEACH_INLIERS:
                cands.append((r[1], m, r[0]))
        if not cands:
            log.info("%s: finish: the last views don't match (best %d features)", tag, best)
            if finish_lost:  # monsters and spells in the way (12-05 16:21 by Nihlathak): look again in a moment
                bot.sleep(0.6)
                continue
            break
        nf, m, shift = max(cands, key=lambda c: c[0])
        if gain:
            shift = true_shift((shift, nf), scene[route[m]["i"]], prev_scene, gain, TEACH_FINISH_SHIFT)[0]
        if m == n - 1:
            arrived = nf >= arrived_min
            log.info("%s: finish: at the last view (%d features, shift (%.0f, %.0f))", tag, nf, *shift)
            break
        st = route[m + 1]
        x = int(np.clip(st["click"][0] + shift[0], 20, 1260))
        y = int(np.clip(st["click"][1] + shift[1], 60, y_max(x)))
        log.info("%s: finish: at view %d (%d features), shift (%.0f, %.0f) -> click %d at (%d, %d)", tag, m, nf,
                 shift[0], shift[1], st["i"], x, y)
        mana_wait(bot, engaged)
        bot.press(tp)
        bot.click(x, y, "right", hover=0)
        bot.sleep(TP_SETTLE + frame_lag(bot) + 0.3)
        clicks += 1
    # every click after the last match must have moved her: a blocked one (a pack on her) puts the rest off the route
    # (12-07 03:58: view 24, click 27 blocked, click 28 landed her short of his platform in a pack: chicken)
    reckoned = (not arrived and reckon_end > 0 and target >= n - 1 and stayed_since == 0
                and matched >= n - 1 - reckon_end)
    if reckoned:
        log.info("%s: the last views don't match, but every click was made (each since view %d moved her): arrived "
                 "by dead reckoning", tag, matched)
        arrived, shift = True, np.zeros(2)
    end = shift if arrived else np.zeros(2)
    aim = [(int(np.clip(c["click"][0] + end[0], 40, 1240)), int(np.clip(c["click"][1] + end[1], 60, CLICK_Y_MAX)))
           for c in casts]
    log.info("%s: %d clicks for the route's %d (%d stayed); %s", tag, clicks, n, retries,
             f"at its last view ({nf} features, shift {end.round().tolist()})" if arrived
             else f"NOT at its last view (last matched {j}, {nf} features)")
    if arrived and record is not None and not reckoned:  # (a reckoned arrival's views aren't a reference)
        save_route(record, mine, aim, source=folder)
    return {"steps": n, "clicks": clicks, "retries": int(retries), "arrived": arrived, "last": j, "aim": aim,
            "end_shift": end.round().tolist(), "end_features": nf, "reckoned": reckoned}


def save_route(folder: Path, mine: list, aim: list, source: Path) -> None:
    """Her run as a route like his (route.json + views/NNN.jpg after each click, plus "aim"), for the next runs."""
    import json
    import shutil

    tmp = folder.with_name(folder.name + ".tmp")
    shutil.rmtree(tmp, ignore_errors=True)
    (tmp / "views").mkdir(parents=True)
    steps = []
    for k, ((x, y), frame) in enumerate(mine):
        name = f"views/{k:03d}.jpg"
        cv2.imwrite(str(tmp / name), frame, [cv2.IMWRITE_JPEG_QUALITY, 90])
        steps.append({"i": k, "t": float(k), "button": "right", "click": [int(x), int(y)], "view": name})
    (tmp / "route.json").write_text(json.dumps({"steps": steps, "aim": [list(map(int, c)) for c in aim],
                                                "from": str(source.name), "made": time.strftime("%Y-%m-%d %H:%M")},
                                               indent=1))
    if folder.exists():
        shutil.rmtree(folder.with_name(folder.name + ".old"), ignore_errors=True)
        folder.rename(folder.with_name(folder.name + ".old"))
    tmp.rename(folder)
    log.info("summoner teach: her route saved (%d clicks) -> %s", len(steps), folder)


class _Cleared(Exception):
    pass


class TeachFight(SummonerFight):
    """The fight after teach_replay: his name bar is looked for first where Stephen aimed his Blizzards; with nothing
    found she stays on his platform (no hops toward the old GOAL guess), and three empty sweeps in a row end the fight
    (12-04 16:50: he died to Blizzards aimed at his minions before the sweep ever hovered him, and the fight swept an
    empty platform for 90 s). `cleared`: the fight ended that way."""
    empty_done = 3
    too_close = 0         # never hop away from him: on his platform he's always near, and 12-04 17:30 one hop away from
    minion_too_close = 0  # him (seen at 64 %) lost him for the rest of the 120 s
    lost_dead = 0.85      # seen hurt below this, then gone for 3 sweeps while she stands on his platform: dead (12-05
                          # 00:11: seen at 76 %, then 70 s of minions to the clock). 1.01 (00:27-03:00) called him dead
                          # after sightings at full life and left: 26 of 35 fights picked nothing, 2 keys in 2.5 h

    gone_s = 40.0   # seen, then not seen again for this long: the fight is over (12-07 02:56: seen once at full life,
                    # his body on the floor in the snapshots, and the fight swept his minions to the 120 s clock; 6 of
                    # 74 fights ran out like that, ~90 s each)
    never_s = 60.0  # never seen at all for this long (23:45, 00:01: 120 s of minions, no sighting)

    def __init__(self, bot, aim, say=log.info) -> None:
        super().__init__(bot, Navigator(bot), say)
        self.aim = list(dict.fromkeys(tuple(a) for a in aim))
        self.empty = 0
        self.cleared = False
        self.why = ""
        self.fight_t0: float | None = None  # set by kill(): the unseen clock runs only in the fight
        self.boss_seen: float | None = None

    def _points(self):
        yield from self.aim
        self.wide = False  # no whole-view sweeps: 22-28 s each with him lost (12-04 17:30), the platform fits the rings
        yield from super()._points()

    def find(self):
        hit = super().find()
        if hit is not None:
            self.empty = 0
        if self.fight_t0 is not None:
            now = time.time()
            if hit is not None and hit[2]:
                self.boss_seen = now
            quiet = now - (self.boss_seen or self.fight_t0)
            if quiet > (self.gone_s if self.boss_seen else self.never_s):
                self.why = (f"not seen for {quiet:.0f} s since his last sighting" if self.boss_seen
                            else f"never seen in {quiet:.0f} s")
                raise _Cleared
        return hit

    def toward_throne(self) -> None:
        self.last = None
        self.empty += 1
        if self.empty >= self.empty_done:
            self.why = f"nothing on his platform for {self.empty_done} sweeps"
            raise _Cleared

    def kill(self, limit: float = 120) -> bool:
        self.fight_t0 = time.time()
        try:
            return super().kill(limit=limit)
        except _Cleared:
            self.cleared = True
            self.say(f"{self.why}: the fight is over")
            return False
        finally:
            self.fight_t0 = None  # loot() sweeps with find() too: no clock there


def run_teach(bot, limit: float = 120, shots: Path | None = None) -> dict:
    """At the Arcane Sanctuary waypoint: his route, the fight, the loot. {"summoner": 0/1, "picked", "arrived"}"""
    folder = route_dir()
    t = teach_replay(bot, folder, shots=shots, record=record_to(folder), reckon_end=TEACH_RECKON)
    if not t["arrived"]:  # no fight in the wrong place (12-04 16:58: lost at click 22, a chicken while looting there)
        from .controller import BotError

        raise BotError(f"summoner route lost (last matched view {t['last']}, {t['end_features']} features)")
    f = TeachFight(bot, t["aim"])
    dead = f.kill(limit=limit)
    log.info("the Summoner %s (HP %.0f%% MP %.0f%%)", "dead" if dead else "NOT killed", bot.hp or 0, bot.mp or 0)
    picked = f.loot()
    return {"summoner": int(dead), "cleared": f.cleared, "picked": picked, "arrived": t["arrived"],
            "clicks": t["clicks"]}
