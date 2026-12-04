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
from .nav import CENTER, TP_SETTLE, Odometer, frame_lag, in_play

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
    g[:120, 990:] = 0   # area / difficulty text (static: it matched itself at zero shift)
    g[:95, :120] = 0    # merc portrait
    g[480:, :250] = 0   # life text, orb top
    g[480:, 1030:] = 0  # mana text, orb top
    return g


def orb_features(f: np.ndarray):
    global _ORB
    if _ORB is None:
        _ORB = cv2.ORB_create(2000, scaleFactor=1.2, nlevels=6, fastThreshold=10)
    return _ORB.detectAndCompute(_orb_prep(f), None)


def orb_shift(fa, fb) -> tuple[np.ndarray, int] | None:
    """How far view b's content is shifted from view a's (screen px) and how many features agree; None if too few."""
    (ka, da), (kb, db) = fa, fb
    if da is None or db is None or len(ka) < 8 or len(kb) < 8:
        return None
    m = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(da, db)
    if len(m) < 8:
        return None
    v = np.array([np.subtract(kb[x.trainIdx].pt, ka[x.queryIdx].pt) for x in m])
    counts = (np.hypot(v[:, None, 0] - v[None, :, 0], v[:, None, 1] - v[None, :, 1]) < 12).sum(1)
    best = v[int(np.argmax(counts))]
    inl = v[np.hypot(*(v - best).T) < 12]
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
