"""Nihlathak (Act 5 Hell, Halls of Vaught): Keys of Destruction. Blizzaga, then ThroatCutter (MosaicFight, 12-05).

Halls of Pain waypoint -> Stephen's recorded teleports to the stairs (leg 0) -> a left click on the stairs -> the Halls
of Vaught -> his teleports to Nihlathak's spot (leg 1) -> the fight (NihlathakFight: the Andariel loop, his bar =
templates/name_nihlathak.png, cut from Stephen's view 93) -> loot. Each leg is replayed the Summoner's way
(bot/summoner.teach_replay: the map is the same every game offline, so a click made from where the recording stood
lands where it landed; our view vs his says how far she is from that spot).

Stephen's 12-05 recordings: maps/<route>/nihlathak_route (legs.json cuts it into legs; <route> = the character's
game.route: blizzaga_hell, throatcutter_hell). Her own runs replace it leg by leg: maps/<route>/nihlathak_route_bot/leg0,
leg1 (summoner.save_route; leg 0's "aim" is the stairs point, leg 1's her casts at Nihlathak).
"""
from __future__ import annotations

import json
import logging
import time
from pathlib import Path

import cv2
import numpy as np

from .andy import AndyFight
from .config import ROOT
from .nav import CENTER
from .controller import BotError
from .summoner import TeachFight, orb_features, orb_shift, route_parts, scene_only, teach_replay, true_shift

log = logging.getLogger(__name__)



def route_dirs(route: str = "blizzaga_hell") -> tuple[Path, Path]:
    """(Stephen's recording, her own runs along it) for a character's maps/<route>/."""
    return ROOT / "maps" / route / "nihlathak_route", ROOT / "maps" / route / "nihlathak_route_bot"


ROUTE_DIR, BOT_ROUTE_DIR = route_dirs()  # Blizzaga's (her own runs: automap up, 12-05 15:04)
STAIRS_WAIT = 5.0   # s per click for the area to change (the click walks to the stairs first)
LEG1_ARRIVED = 50   # features matching his last view of the Halls of Vaught: there (his pack crowds the view: 12-05 21:23
                    # ThroatCutter stood at his cauldron, his pack all over her, 56 features; teach_replay's default 80)
STAIRS_GONE = 25    # ORB features still matching the view from before the click: fewer = another area
STAIRS_TRIES = [(0, 0), (0, -20), (-25, 0), (25, 0), (0, 20)]  # screen px around the stairs point


def stephen_parts(leg: int, folder: Path = ROUTE_DIR) -> tuple[list[dict], list[dict], dict]:
    """teach_replay's (route, casts, features) for one leg of Stephen's recording, cut by legs.json. Leg 0's "casts" is
    the stairs click; leg 1's are his casts at Nihlathak."""
    spec = json.loads((folder / "legs.json").read_text())
    by = {st["i"]: st for st in json.loads((folder / "route.json").read_text())["steps"]}
    patch = spec.get("patch", {})
    steps = [dict(by[i], **patch.get(str(i), {})) for i in spec[f"leg{leg}"]]
    # leg 1's aim: his casts at Nihlathak, or (ThroatCutter: F10 with him on screen, no casts) points picked off his
    # last view where the pack stood
    casts = [by[spec["stairs"]]] if leg == 0 else [by[i] for i in spec.get("aim", [])] + \
        [{"click": list(p)} for p in spec.get("aim_points", [])]
    feats = {st["i"]: orb_features(cv2.imread(str(folder / st["view"]))) for st in steps}
    return steps, casts, feats


def leg_parts(leg: int, route: str = "blizzaga_hell") -> tuple[Path, tuple, Path | None]:
    """(folder, parts, record): her own run of this leg when there is one (her frames match hers far better: no
    automap overlay, the same HUD), else Stephen's, plus where a run of his that arrives saves itself."""
    his, bots = route_dirs(route)
    mine = bots / f"leg{leg}"
    if (mine / "route.json").exists():
        return mine, route_parts(mine), None
    return his, stephen_parts(leg, his), mine


def ready(route: str = "blizzaga_hell") -> bool:
    his, bots = route_dirs(route)
    return (bots / "leg1" / "route.json").exists() or (his / "legs.json").exists()


def automap_on(bot, look: float = 1.2) -> None:
    """Open the automap if it isn't up: her route's views all have its overlay (12-05: with it closed, the overlay
    references matched nothing, masked or not). Proton draws the map late: look for its text for `look` s first.
    (The overlay is drawn at map scale around her, so in the dark halls a shift read from it is ~1/8 of the floor's:
    a correction is only right when she's nearly on the route. Map-off references of her own would fix that; Stephen's
    views 20-27 are mostly overlay, so a map-off run along his route was lost there, 15:25.)"""
    from .durance import map_text_open

    t_end = bot.clock() + look
    while not map_text_open(bot.capture.grab()):
        if bot.clock() >= t_end:
            bot.press("tab")
            for _ in range(8):
                bot.kill.sleep(0.25)
                if map_text_open(bot.capture.grab()):
                    log.info("nihlathak: automap opened")
                    return
            log.info("nihlathak: automap still not shown after Tab")
            return
        bot.kill.sleep(0.2)


def take_stairs(bot, point: tuple[int, int], tries=None) -> bool:
    """Left-click the stairs at `point` (a few points around it if she stays) until the area changes: a loading
    screen, or a view that no longer matches the one from before the click (twice in a row)."""
    from .nav import frame_lag

    before = orb_features(bot.capture.grab())
    for dx, dy in tries or STAIRS_TRIES:
        x, y = int(point[0] + dx), int(point[1] + dy)
        bot.input.move(x, y)
        bot.kill.sleep(0.2 + frame_lag(bot))
        bot.click(x, y)
        t0, gone, loading = bot.clock(), 0, False
        while bot.clock() - t0 < STAIRS_WAIT:
            bot.kill.sleep(0.4)
            if bot.observe() == "loading":
                loading = True
                continue
            r = orb_shift(before, orb_features(bot.frame))
            gone = gone + 1 if r is None or r[1] < STAIRS_GONE else 0
            if loading or gone >= 2:
                log.info("nihlathak: through the stairs (clicked (%d, %d); %s after %.1f s)", x, y,
                         "loading screen" if loading else "the view changed", bot.clock() - t0)
                return True
        log.info("nihlathak: clicked the stairs at (%d, %d), still in the Halls of Pain", x, y)
    return False


# --- the stairs by their automap mark: when the replay loses its way in the second half of the Halls of Pain -------
# The Halls of Vaught stairs show on the automap overlay as a purple mark, 17x9 px (her leg-0 views 7-19: it slides
# toward her spot hop by hop). The overlay is aligned with the view: the mark's offset from her automap spot times
# MARK_SCALE is the stairs' screen offset. Leg 0's lost runs (15:28, 15:36) all had it in view.
MARK_C = (628, 337)   # automap px of her own spot (durance.EXIT_C)
CENTER_X, CENTER_Y = CENTER
MARK_SCALE = 9.4      # screen px per automap px (her leg-0 views: click offset x 1.17 / the mark's motion, median of 10;
                      # every hop's direction matched the mark's, cos 0.87-1.0)
MARK_NEAR = 520       # screen px: stop hopping and click (the click walks the rest). Read fresh from here: closer in, her
                      # own automap marker covers the mark, and a dead-reckoned last hop put the click 400 px off (15:51)
STAIRS_FROM_MARK = (-36, -72)  # screen px from the mark's point to where the stairs take a click (her leg-0 run: the
                      # mark read at view 19, moved by clicks 20-21, vs the stairs click (564, 250) at view 21)
MARK_HOP = 400        # screen px of travel per hop at most
MARK_TURNS = [0, 40, -40, 80, -80]
MARK_TRIES = [(0, 0), (0, -30), (-40, 0), (40, 0), (0, 30), (-40, -30), (40, -30)]  # around the mark's point


def stairs_mark(frame: np.ndarray) -> np.ndarray | None:
    """Automap offset (px) from her spot to the stairs' purple mark, or None. (durance.exit_marks' brightness and
    wall-line tests are tuned for the cellars' tan map: this one has V ~120 and gray walls.)"""
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    m = ((hsv[..., 0] >= 130) & (hsv[..., 0] <= 168) & (hsv[..., 1] >= 60) & (hsv[..., 2] >= 90)).astype(np.uint8)
    m[:150, 960:] = 0  # area / terror-zone text
    m[590:] = 0        # HUD, belt
    n, lab, st, cen = cv2.connectedComponentsWithStats(m)
    best = None
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if not (12 <= w <= 20 and 6 <= h <= 12 and 60 <= a <= 130):
            continue
        px = hsv[y:y + h, x:x + w][lab[y:y + h, x:x + w] == i]
        if np.median(px[:, 0]) < 136 or np.median(px[:, 2]) < 100:
            continue
        if best is None or a > best[0]:
            best = (a, np.array(cen[i]) - np.array(MARK_C, float))
    return None if best is None else best[1]


STAIRS_VIEWS = 3        # the route's last views matched near the stairs (her leg 0 got there with 1,112 features)
STAIRS_VIEW_SHIFT = 520.0  # screen px: as far off as the mark homing leaves her


def stairs_by_views(bot, route: list[dict], feats: dict, aim: tuple[int, int], hops: int = 3) -> tuple[int, int] | None:
    """Near the stairs: the route's last views say exactly where (15:58 the mark's reading at 387 px put the clicks in
    the void beside them: at that range it's good to ~150 px). Her view vs the last one: the stairs click plus the
    shift; vs one before it: that view's next click (a teleport) first."""
    from .nav import TP_SETTLE, frame_lag
    from .summoner import CLICK_Y_MAX, TEACH_AMBIGUOUS, TEACH_INLIERS

    tp = bot.cfg["hotkeys"]["skills"]["teleport"]
    n = len(route)
    for _ in range(hops + 1):
        cur = orb_features(bot.capture.grab())
        cands = []
        for m in range(max(0, n - STAIRS_VIEWS), n):
            r = orb_shift(feats[route[m]["i"]], cur, max_shift=STAIRS_VIEW_SHIFT, ratio=TEACH_AMBIGUOUS)
            if r is not None and r[1] >= TEACH_INLIERS:
                cands.append((r[1], m, r[0]))
        if not cands:
            log.info("nihlathak: the stairs views don't match from here")
            return None
        nf, m, shift = max(cands, key=lambda c: c[0])
        if m == n - 1:
            x, y = aim[0] + shift[0], aim[1] + shift[1]
            if 40 <= x <= 1240 and 60 <= y <= 600:
                log.info("nihlathak: at the stairs view (%d features, shift (%.0f, %.0f)): stairs at (%d, %d)", nf,
                         shift[0], shift[1], x, y)
                return int(x), int(y)
            log.info("nihlathak: stairs view matched but its click (%d, %d) is off screen", x, y)
            return None
        st = route[m + 1]
        x = int(np.clip(st["click"][0] + shift[0], 20, 1260))
        y = int(np.clip(st["click"][1] + shift[1], 60, CLICK_Y_MAX))
        log.info("nihlathak: stairs views: at view %d (%d features) -> its next click at (%d, %d)", m, nf, x, y)
        bot.press(tp)
        bot.click(x, y, "right", hover=0)
        bot.sleep(TP_SETTLE + frame_lag(bot) + 0.3)
    return None


MARK_INSIDE = 150  # screen px: the mark this far inside the view's edges where the route hands over to it (12-05 16:22:
                   # at her view 7 it sat at x 1244, and 30 px off the route it was out of view)


LABEL_RADIUS = 240  # px around the guess hovered for the stairs' label
LABEL_STEP = 40
LABEL_MAX = 90      # points at most per search (~0.2 s each)
LABEL_MIN_W = 100   # "Halls of Vaught" is shorter than the Durance's "To The Durance of Hate Level 3" (WARP_MIN_W 150)
NAME_BOX = (500, 0, 280, 50)  # a hovered monster's name bar (top centre): not a label


def stairs_by_label(bot, around: tuple[int, int], radius: int = LABEL_RADIUS) -> tuple[int, int] | None:
    """Hover a grid around `around`, nearest first, for the label the stairs show under the cursor ("Halls of
    Vaught"); a settled second look confirms it. 12-05 20:59 (ThroatCutter): the view match put the stairs on her own
    spot (it had locked onto the automap lines, which move ~1/8 of the floor) and 20 clicks there did nothing, the
    pit ~70 px down-left of her."""
    from .nav import frame_lag
    from .vision.tooltip import CHAT, INFO, find_label

    ax, ay = around
    pts = sorted(((x, y) for y in range(ay - radius, ay + radius + 1, LABEL_STEP)
                  for x in range(ax - radius, ax + radius + 1, LABEL_STEP) if 40 <= x <= 1240 and 60 <= y <= 600),
                 key=lambda q: (q[0] - ax) ** 2 + (q[1] - ay) ** 2)[:LABEL_MAX]
    ignore = (CHAT, INFO, NAME_BOX)
    bot.input.move(1270, 590)
    bot.kill.sleep(0.15 + frame_lag(bot))
    before = bot.capture.grab()
    for i, (x, y) in enumerate(pts):
        if i % 8 == 0:
            bot.check()
        bot.input.move(x, y)
        bot.kill.sleep(0.1 + frame_lag(bot))
        if find_label(before, bot.capture.grab(), min_w=LABEL_MIN_W, ignore=ignore) is None:
            continue
        bot.kill.sleep(0.3)
        box = find_label(before, bot.capture.grab(), min_w=LABEL_MIN_W, ignore=ignore)
        if box is not None:
            log.info("nihlathak: stairs label %s hovering (%d, %d) (%d px from the guess)", box, x, y,
                     int(np.hypot(x - ax, y - ay)))
            return x, y
    log.info("nihlathak: no stairs label within %d px of %s", radius, around)
    return None


def stairs_near(bot, p: tuple[int, int], route: list[dict], feats: dict, aim: tuple[int, int], rounds: int = 4) -> bool:
    """Through the stairs from near them: her recorded stairs views place them exactly when they match; when they don't
    (12-05 16:28: she came at them from the other side), one click toward the mark's estimate walks her closer, and
    the views (or a fresh mark reading) are tried again from there. The old way clicked the same stale estimate 7
    times while she stood beside the pit."""
    for _ in range(rounds):
        q = stairs_by_views(bot, route, feats, aim, hops=1)
        lab = stairs_by_label(bot, q or p)
        if lab is not None and take_stairs(bot, lab, [(0, 0), (0, 12)]):
            return True
        if q is not None:
            if take_stairs(bot, q, [(0, 0), (0, -20), (-25, 0)]):
                return True
            continue
        if take_stairs(bot, p, [(0, 0)]):
            return True
        off = stairs_mark(bot.capture.grab())
        if off is not None:
            w = off * MARK_SCALE
            p = (int(np.clip(CENTER_X + w[0] + STAIRS_FROM_MARK[0], 40, 1240)),
                 int(np.clip(CENTER_Y + w[1] + STAIRS_FROM_MARK[1], 60, 600)))
            log.info("nihlathak: stairs mark read again: stairs at %s", p)
        else:  # her marker covers it: she walked most of the way toward the estimate
            p = (int(CENTER_X + 0.3 * (p[0] - CENTER_X)), int(CENTER_Y + 0.3 * (p[1] - CENTER_Y)))
    return take_stairs(bot, p, MARK_TRIES)


def mark_from(folder: Path, route: list[dict]) -> int | None:
    """Index of the route's first view with the stairs' mark well inside it (her leg 0: view 10), or None."""
    for k, st in enumerate(route):
        off = stairs_mark(cv2.imread(str(folder / st["view"])))
        if off is not None:
            x, y = MARK_C[0] + off[0], MARK_C[1] + off[1]
            if MARK_INSIDE <= x <= 1280 - MARK_INSIDE and MARK_INSIDE <= y <= 590 - MARK_INSIDE / 2:
                return k
    return None


def to_stairs_by_mark(bot, hops: int = 16) -> tuple[int, int] | None:
    """Teleport toward the stairs' mark until it's within MARK_NEAR; their screen point, or None (no mark in view).
    Close in, her own automap marker covers it: the last reading, moved by the hop, stands in."""
    from .nav import TP_SETTLE, frame_lag, in_play

    tp = bot.cfg["hotkeys"]["skills"]["teleport"]
    gain = bot.cfg.get("nihlathak", {}).get("overlay_gain", 0)
    last, turn = None, 0
    for _ in range(hops):
        bot.check()
        f = bot.capture.grab()
        off = stairs_mark(f)
        fresh = off is not None
        if fresh:
            last = off * MARK_SCALE
        elif last is None or float(np.hypot(*last)) > 2 * MARK_NEAR:
            log.info("nihlathak: no stairs mark in view")
            return None
        d = float(np.hypot(*last))
        sx, sy = CENTER_X + last[0] + STAIRS_FROM_MARK[0], CENTER_Y + last[1] + STAIRS_FROM_MARK[1]
        if d <= MARK_NEAR:
            # (off the screen's edge: the nearest point on it; the label search looks around it. 21:55 ThroatCutter at
            # 293 px with the stairs above the top edge hopped into a wall 5 times instead)
            p = (int(np.clip(sx, 40, 1240)), int(np.clip(sy, 60, 600)))
            log.info("nihlathak: stairs mark %.0f px off (%s): stairs at %s", d, "read" if fresh else "dead reckoned", p)
            return p
        a = np.radians(MARK_TURNS[turn % len(MARK_TURNS)])
        u = last / d
        u = np.array([u[0] * np.cos(a) - u[1] * np.sin(a), u[0] * np.sin(a) + u[1] * np.cos(a)])
        dx, dy = in_play(*(u * min(max(d - MARK_NEAR * 0.7, 120), MARK_HOP) / 1.17))
        before = orb_features(f)
        bot.press(tp)
        bot.click(int(CENTER_X + dx), int(CENTER_Y + dy), "right", hover=0)
        bot.sleep(TP_SETTLE + frame_lag(bot) + 0.3)
        g = bot.capture.grab()
        mv = orb_shift(before, orb_features(g))
        if gain:  # the automap's strokes move ~1/8 of the floor: a 100 px hop read as < 15 px, "stayed" (21:55)
            mv = true_shift(mv, orb_features(scene_only(f)), orb_features(scene_only(g)), gain)
        stayed = mv is not None and mv[1] >= 100 and float(np.hypot(*mv[0])) < 15
        turn = turn + 1 if stayed else 0
        last = last - np.array([dx, dy]) * 1.17 if not stayed else last
        log.info("nihlathak: toward the stairs mark (%.0f px off): hop (%.0f, %.0f)%s", d, dx, dy,
                 " - STAYED" if stayed else "")
    return None


NIH_LIMIT = 45.0      # s of fight (Stephen's 12-05 kill took ~3 s of Blizzards from the same spot)
NIH_LOOK = [(0, 0), (0, -35), (-30, -10), (30, -10), (0, 25), (-45, -45), (45, -45)]  # hover offsets around his spot
NIH_DEAD_LIFE = 0.85  # his bar seen at or below this, then not found NIH_GONE looks in a row: dead
NIH_GONE = 4
NIH_WIDE_EVERY = 6    # looks in a row without him: one full sweep (the rings) to find him again
NIH_QUIET = 3         # full looks in a row with no name bar at all around his spot ...
NIH_QUIET_CASTS = 8   # ... after at least this many casts there: the fight is over
FIGHT_SAFETY = {"potion_hp_pct": 85, "chicken_hp_pct": 60}  # during the fight only (config nihlathak.fight_safety):
# Corpse Explosion under his curse took her 73 -> 5 % in about a second (12-05 15:42); the route keeps the usual ones


class NihlathakFight(TeachFight):
    bars = 0  # name bars (anyone's) seen during the last look
    """Cast at him without pause, Blizzard on cooldown and Glacial Spike between, from where Stephen fought (~260 px
    away). The cursor sits on the cast point, so the frame after each cast shows whose bar is there; a few points
    around it are hovered when it isn't his, and the full sweep only after NIH_WIDE_EVERY such looks (12-05 15:09 probe:
    the Summoner's loop swept rings for 10 s without casting, his pack closed in, and something, Corpse Explosion on
    the bodies beside her by the look of it, took her 100 -> 44 % in 2 s). No keep-away hops: 15:17 she arrived at
    61 % from the packs on the way, hopped off at once, and every hop after moved his spot on screen by a guess: 45 s
    of Blizzards that never found him. Killing him fast is the safety; the chicken is the backstop."""

    def is_boss(self, frame, nb: dict) -> bool:
        from .vision.namebar import is_named

        return is_named(frame, "nihlathak")

    def _points(self):  # the full sweep: where Stephen cast, around where he was last seen, the Andariel rings
        yield from self.aim
        self.wide = False
        yield from AndyFight._points(self)

    def _look(self, tx: float, ty: float, extra=(), first_only: bool = False) -> tuple[int, int, float] | None:
        """His bar at (tx, ty) (where the cursor is after a cast there), a few points around it, then `extra`."""
        from .vision.namebar import name_bar

        bot = self.bot
        pts = [(tx + dx, ty + dy) for dx, dy in NIH_LOOK] + list(extra)
        if first_only:
            pts = pts[:1]
        for k, (x, y) in enumerate(pts):
            x, y = int(np.clip(x, 40, 1240)), int(np.clip(y, 60, 600))
            if k:
                bot.input.move(x, y)
                bot.kill.sleep(0.05)
            f = bot.capture.grab()
            nb = name_bar(f)
            if nb is not None:
                self.bars += 1
                if self.is_boss(f, nb):
                    return x, y, nb["life"]
        return None

    def _sweep_for_him(self) -> tuple[int, int, float] | None:
        """The full sweep (his cast points, the rings): (x, y, life) if his bar shows anywhere."""
        f = self.find()
        hit = (f[0][0], f[0][1], f[1]) if f is not None and f[2] else None
        self.say(f"nihlathak: full sweep for him -> {hit}")
        return hit

    def kill(self, limit: float = NIH_LIMIT) -> bool:
        from .andy import BLIZZARD_CD
        from .nav import CENTER

        bot, sk = self.bot, self.sk
        t0 = snap_at = time.time()
        # where Stephen cast (the median: his first casts were at the Ice Spawns in front of him)
        tx, ty = (float(np.median([a[0] for a in self.aim])), float(np.median([a[1] for a in self.aim]))) \
            if self.aim else CENTER
        spread = []  # his cast points, ~25 px apart: looked at while he hasn't been seen
        for a in self.aim:
            if all(abs(a[0] - b[0]) + abs(a[1] - b[1]) > 25 for b in spread):
                spread.append(a)
        out = ROOT / "logs" / "nihlathak" / "fights" / time.strftime("%m%d-%H%M%S")
        out.mkdir(parents=True, exist_ok=True)
        misses, casts, seen, quiet = 0, 0, False, 0
        self.her_at = 0.0
        self.last = (int(tx), int(ty))  # the loot goes to his spot even if his bar is never read (15:55: his Ice Spawns
        # crowd him, every hover there read "Ice Spawn"; by 22 s the spot held only bodies, and the loot looked by her)
        try:
            while time.time() - t0 < limit:
                bot.check()
                if time.time() - snap_at > 3:
                    cv2.imwrite(str(out / f"{time.time() - t0:04.1f}_hp{bot.hp or 0:.0f}.jpg"),
                                cv2.resize(bot.capture.grab(), None, fx=0.5, fy=0.5))
                    snap_at = time.time()
                # cast first: Blizzard on him when it's ready, else Glacial Spike, every other one halfway to her
                # (his Ice Spawns rush her: 15:42 they were on her 4 s in, 93 -> 73 -> 5 %; the spike freezes them)
                at_him = True
                if time.time() - self.blizz_at >= BLIZZARD_CD:
                    bot.press(sk["blizzard"])
                    self.blizz_at = time.time()
                    cx, cy = tx, ty
                else:
                    bot.press(sk["glacial_spike"])
                    at_him = casts % 2 == 0
                    cx, cy = (tx, ty) if at_him else (0.5 * (tx + CENTER[0]), 0.5 * (ty + CENTER[1]))
                # the skill must be selected before the click lands: right after the route it's Teleport, and a click
                # that beat the key teleported her onto his spot, into his pack (12-05 16:31/16:35: fight frames with
                # her in another part of the hall; town.cast_buffs waits 0.1 s the same way)
                bot.kill.sleep(0.25 if casts == 0 else 0.1)
                bot.click(int(cx), int(cy), "right", hover=0)
                casts += 1
                bot.sleep(0.3)
                # then whose bar is under the cursor (free after a cast at him); the points around him only every
                # third cast or after a miss (each look costs ~0.15 s a point: 15:42 she cast half as often as Stephen)
                hit = self._look(tx, ty, (), first_only=True) if at_him else None
                if hit is None and (misses or casts % 3 == 0 or not seen):
                    self.bars = 0
                    hit = self._look(tx, ty, () if seen else spread)
                    if hit is None:
                        misses += 1
                        quiet = quiet + 1 if self.bars == 0 else 0
                        if quiet >= NIH_QUIET and casts >= NIH_QUIET_CASTS:
                            # no monster at all under any point around his spot: him and his pack dead, or he
                            # teleported (Imp Teleport: 12-05 16:25 "over" 3 s after a 75 % sighting, then Corpse
                            # Explosion took her 96 -> 34 % at the loot). One full sweep for his bar first.
                            hit = self._sweep_for_him()
                            if hit is None:
                                self.cleared = True
                                self.say(f"nihlathak: nothing alive around his spot for {quiet} looks ({casts} casts)"
                                         f"{'' if seen else ', his bar never read'}, none in a full sweep: the fight is over")
                                return False
                            quiet = 0
                if hit is None and misses and misses % NIH_WIDE_EVERY == 0:
                    f = self.find()  # the full sweep
                    hit = (f[0][0], f[0][1], f[1]) if f is not None and f[2] else None
                    self.say(f"nihlathak: full sweep -> {hit}")
                    if hit is None:
                        misses += 1  # (not counted twice for the same sweep number)
                if hit is not None:
                    tx, ty, life = hit
                    self.last, self.life, self.her_at, seen, misses = (tx, ty), life, time.time(), True, 0
                    if life <= 0.0:
                        self.seen_dead = True
                        self.say("nihlathak: his bar is empty: dead")
                        return True
                elif misses:
                    if seen and self.life <= NIH_DEAD_LIFE and misses >= NIH_GONE:
                        found = self._sweep_for_him()  # (he teleports: gone from his spot isn't dead)
                        if found is None:
                            self.seen_dead = True
                            self.say(f"nihlathak: his bar last read {self.life:.2f}, gone for {misses} looks and from "
                                     f"a full sweep: dead")
                            return True
                        tx, ty, self.life = found
                        self.last, self.her_at, misses = (tx, ty), time.time(), 0
                    elif not seen and misses >= 3 * NIH_WIDE_EVERY:
                        self.say(f"nihlathak: never seen in {time.time() - t0:.0f} s")
                        return False
                if casts % 6 == 0:
                    self.say(f"nihlathak: cast {casts}: his life {self.life:.2f} (seen {time.time() - self.her_at:.0f} s "
                             f"ago), HP {bot.hp} MP {bot.mp}")
        finally:
            bot.press(sk["teleport"])
            bot.input.move(1270, 590)
        return False


# ThroatCutter's fight, Stephen's way (12-05 22:10): "I use fade and charge up all six skills and just plow through the
# whole pack with dragon talon until he's dead. There are sometimes some life pool dips but life tap keeps her pretty safe."
MOSAIC_CHARGES = ("claws_of_thunder", "blades_of_ice", "phoenix_strike", "fists_of_fire", "cobra_strike",
                  "tiger_strike")  # all six charge-up skills (hotkeys.skills names); config nihlathak.charges overrides
MOSAIC_HITS = 3          # hits per charge-up skill (3 charges each)
MOSAIC_RECHARGE_S = 25.0  # charge again this often: two Mosaics keep the charges through the kicks; this is insurance
MOSAIC_KICKS = 3         # Dragon Talon clicks between looks
MOSAIC_REACH = 160       # px from her: a target farther than this, teleport next to it first
MOSAIC_LAND = 70         # ... to a point this far short of it
MOSAIC_GAP = 0.32        # s between melee clicks (one attack each)


CLEAR_RING = [(0, -50), (50, -25), (60, 20), (0, 50), (-60, 20), (-50, -25), (0, -100), (100, -40), (100, 50),
              (-100, 50), (-100, -40)]  # hover offsets around her for a monster's bar (a red life bar: not the merc)
OUTER_RING = [(0, -160), (140, -90), (170, 20), (110, 120), (-110, 120), (-170, 20), (-140, -90)]
CLEAR_S = 10.0  # s at most per melee_clear


def _charges(bot) -> tuple:
    return tuple(bot.cfg.get("nihlathak", {}).get("charges", MOSAIC_CHARGES))


def _melee(bot, skill: str, x: float, y: float, n: int) -> None:
    """Select `skill`, then n right clicks at (x, y): one attack each on what's under the cursor."""
    bot.press(bot.cfg["hotkeys"]["skills"][skill])
    bot.kill.sleep(0.12)  # the skill must be up before the click (a click that beats it teleports: 12-05 16:31)
    for _ in range(n):
        bot.click(int(np.clip(x, 40, 1240)), int(np.clip(y, 60, 600)), "right", hover=0)
        bot.sleep(MOSAIC_GAP)


def charge_up(bot, x: float, y: float, force: bool = False) -> bool:
    """All six charges on whatever stands at (x, y), unless done in the last MOSAIC_RECHARGE_S (bot.charged_at, shared
    by the route's clears and the fight). True if it charged."""
    if not force and time.time() - getattr(bot, "charged_at", 0.0) < MOSAIC_RECHARGE_S:
        return False
    for skill in _charges(bot):
        _melee(bot, skill, x, y, MOSAIC_HITS)
    bot.charged_at = time.time()
    return True


def monster_near(bot, rings=(CLEAR_RING, OUTER_RING), is_boss=None) -> tuple[int, int, bool, float] | None:
    """Hover rings around her for a monster's bar: (x, y, is_him, life) of the first one (him if `is_boss` says so)."""
    from .vision.namebar import name_bar

    for ring in rings:
        for dx, dy in ring:
            x, y = CENTER[0] + dx, CENTER[1] + dy
            bot.input.move(x, y)
            bot.kill.sleep(0.05)
            f = bot.capture.grab()
            nb = name_bar(f)
            if nb is not None:
                return x, y, bool(is_boss and is_boss(f, nb)), float(nb["life"])
    return None


SCREEN_GRID = [(x, y) for y in range(90, 560, 75) for x in range(120, 1180, 105)]  # the play area, ~70 points


def screen_sweep(bot, is_boss=None, prefer_boss: bool = True) -> tuple[int, int, bool, float] | None:
    """Hover the whole play area, nearest to her first, for monster bars: (x, y, is_him, life) of him if his bar shows
    anywhere (prefer_boss), else of the nearest monster; None if no monster at all is on screen. 12-06 00:08: his Ice
    Spawn pack stood ~300 px off, outside the rings around her; the fight called it over, and his Corpse Explosion
    killed her at the loot (99 -> 0 %)."""
    from .vision.namebar import name_bar

    first = None
    for i, (x, y) in enumerate(sorted(SCREEN_GRID, key=lambda q: (q[0] - CENTER[0]) ** 2 + (q[1] - CENTER[1]) ** 2)):
        if i % 10 == 0:
            bot.check()
        bot.input.move(x, y)
        bot.kill.sleep(0.05)
        f = bot.capture.grab()
        nb = name_bar(f)
        if nb is None:
            continue
        him = bool(is_boss and is_boss(f, nb))
        if him or not prefer_boss:
            return x, y, him, float(nb["life"])
        if first is None:
            first = (x, y, False, float(nb["life"]))
    return first


def melee_clear(bot, max_s: float = CLEAR_S) -> int:
    """ThroatCutter on the route, losing life: Dragon Talon what's around her until two looks in a row find no monster
    or max_s. Kicks made."""
    sk = bot.cfg["hotkeys"]["skills"]
    t0, empty, kicks = time.time(), 0, 0
    try:
        while time.time() - t0 < max_s and empty < 2:
            bot.check()
            m = monster_near(bot, (CLEAR_RING,))
            if m is None:
                empty += 1
                continue
            empty = 0
            # Stephen's way here too: charged up (two Mosaics keep the charges, so once per MOSAIC_RECHARGE_S), then the
            # kicks release them on the pack. Kicks alone (00:13-00:29) were too weak: 5 of 6 runs out on the way
            charge_up(bot, m[0], m[1])
            _melee(bot, "dragon_talon", m[0], m[1], MOSAIC_KICKS)
            kicks += MOSAIC_KICKS
    finally:
        bot.press(sk["teleport"])
        bot.kill.sleep(0.12)
    log.info("nihlathak: melee clear: %d kicks in %.1f s, HP %s MP %s", kicks, time.time() - t0, bot.hp, bot.mp)
    return kicks


class MosaicFight(NihlathakFight):
    """ThroatCutter at his spot, Stephen's way: Fade, all six charges, then Dragon Talon through the whole pack until
    he's dead. No standing still to look for him (12-05 22:00: a 10 s sweep for his bar in the middle of his pack,
    64 -> 30 % in ~3 s; her Life Tap only works while she hits): every look is a hover between kicks. Targets: his bar
    where it was last seen, else the nearest monster around her, else a teleport toward his spot. His bar under the
    cursor after a kick says his life. Over when his bar reads empty, or when he was seen hurt and is gone, or when
    nothing is left around her and a full sweep doesn't find him."""

    def _to(self, x: float, y: float) -> tuple[float, float]:
        """Teleport to MOSAIC_LAND px short of (x, y) if it's beyond reach; where (x, y) is on screen after."""
        from .nav import TP_SETTLE, frame_lag

        bot = self.bot
        dx, dy = x - CENTER[0], y - CENTER[1]
        d = float(np.hypot(dx, dy))
        if d <= MOSAIC_REACH:
            return x, y
        k = (d - MOSAIC_LAND) / d
        bot.press(self.sk["teleport"])
        bot.kill.sleep(0.12)
        bot.click(int(np.clip(CENTER[0] + dx * k, 40, 1240)), int(np.clip(CENTER[1] + dy * k, 60, 600)), "right",
                  hover=0)
        bot.sleep(TP_SETTLE + frame_lag(bot) + 0.1)
        return CENTER[0] + dx * MOSAIC_LAND / d, CENTER[1] + dy * MOSAIC_LAND / d

    def kill(self, limit: float = NIH_LIMIT) -> bool:
        from .town import cast_buffs

        bot, sk = self.bot, self.sk
        t0 = snap_at = time.time()
        tx, ty = (float(np.median([a[0] for a in self.aim])), float(np.median([a[1] for a in self.aim]))) \
            if self.aim else CENTER
        out = ROOT / "logs" / "nihlathak" / "fights" / time.strftime("%m%d-%H%M%S")
        out.mkdir(parents=True, exist_ok=True)
        kicks, empty, seen = 0, 0, False
        self.her_at = 0.0
        self.last = (int(tx), int(ty))
        cast_buffs(bot)  # Fade (and Burst of Speed) fresh for the fight
        try:
            while time.time() - t0 < limit:
                bot.check()
                if time.time() - snap_at > 3:
                    cv2.imwrite(str(out / f"{time.time() - t0:04.1f}_hp{bot.hp or 0:.0f}.jpg"),
                                cv2.resize(bot.capture.grab(), None, fx=0.5, fy=0.5))
                    snap_at = time.time()
                m = monster_near(bot, is_boss=self.is_boss)
                if m is None and not seen and float(np.hypot(tx - CENTER[0], ty - CENTER[1])) > MOSAIC_REACH:
                    tx, ty = self._to(tx, ty)  # nothing on her yet: on toward his spot
                    continue
                if m is None:
                    m = screen_sweep(bot, self.is_boss)  # the rest of the pack (or him) farther off
                if m is None:
                    empty += 1
                    if empty >= 2:
                        if seen and self.life <= NIH_DEAD_LIFE:
                            self.seen_dead = True
                            self.say(f"nihlathak: his bar last read {self.life:.2f}, no monster left on screen: dead "
                                     f"({kicks} kicks)")
                            return True
                        self.cleared = True
                        self.say(f"nihlathak: no monster left on screen ({kicks} kicks"
                                 f"{'' if seen else ', his bar never read'}): over")
                        return False
                    continue
                empty = 0
                x, y, him, life = m
                if him:
                    tx, ty, seen = x, y, True
                    self.last, self.life, self.her_at = (int(x), int(y)), life, time.time()
                    if life <= 0.0:
                        self.seen_dead = True
                        self.say(f"nihlathak: his bar is empty: dead ({kicks} kicks)")
                        return True
                x, y = self._to(x, y)
                charge_up(bot, x, y)
                _melee(bot, "dragon_talon", x, y, MOSAIC_KICKS)
                kicks += MOSAIC_KICKS
                if kicks % 12 == 0:
                    self.say(f"nihlathak: kick {kicks}: his life {self.life:.2f} "
                             f"({'seen ' + format(time.time() - self.her_at, '.0f') + ' s ago' if seen else 'not seen'}),"
                             f" HP {bot.hp} MP {bot.mp}")
        finally:
            bot.press(sk["teleport"])
            bot.input.move(1270, 590)
        return False


LURE_S = 9.0        # s of Blizzards at the room's mouth after hopping back out
LURE_HURT = 70      # % life: one more hop back during the lure
LURE_MOUTH = 0.55   # Blizzard this far along her way back into the room (Glacial Spike at 0.35)


def lure(bot, parts: tuple, aim: list, end_shift) -> list:
    """Pull his pack away before the fight: hop straight back out the way the route came in, Blizzard the room's mouth
    while they chase her (out of his Corpse Explosion's reach: he stays by his throne), then hop back in and re-place
    his spot from the route's last view. 12-05 16:25-16:45: from the arrival spot ~260 px from him, four of six fights
    ended in chickens 3-5 s in (his Whip-buffed Ice Spawns on her, Corpse Explosion bursts, his curse). Returns the aim
    points for the fight (the old ones if she can't get back out or in)."""
    from .andy import BLIZZARD_CD
    from .nav import TP_SETTLE, frame_lag, in_play

    route, _casts, feats = parts
    sk = bot.cfg["hotkeys"]["skills"]
    v = np.array(route[-1]["click"], float) - np.array([CENTER_X, CENTER_Y], float)  # her way into the room (screen)

    def hop(dx: float, dy: float) -> bool:
        before = orb_features(bot.capture.grab())
        dx, dy = in_play(dx, dy)
        bot.press(sk["teleport"])
        bot.kill.sleep(0.1)
        bot.click(int(CENTER_X + dx), int(CENTER_Y + dy), "right", hover=0)
        bot.sleep(TP_SETTLE + frame_lag(bot) + 0.2)
        mv = orb_shift(before, orb_features(bot.capture.grab()))
        return not (mv is not None and mv[1] >= 100 and float(np.hypot(*mv[0])) < 15)

    if not hop(*(-v)):
        log.info("nihlathak: lure: the hop back out was blocked: fighting from here")
        return aim
    t0, blizz_at, casts, back = time.time(), 0.0, 0, 1.0
    while time.time() - t0 < LURE_S:
        bot.check()
        if (bot.hp or 100) < LURE_HURT and back < 1.6:
            log.info("nihlathak: lure: HP %.0f%%: one more hop back", bot.hp)
            if hop(*(-0.6 * v)):
                back += 0.6
            continue
        if time.time() - blizz_at >= BLIZZARD_CD:
            bot.press(sk["blizzard"])
            blizz_at, frac = time.time(), LURE_MOUTH * back
        else:
            bot.press(sk["glacial_spike"])
            frac = 0.35 * back
        bot.kill.sleep(0.1)
        x, y = in_play(*(v * min(frac, 0.9)))
        bot.click(int(CENTER_X + x), int(CENTER_Y + y), "right", hover=0)
        casts += 1
        bot.sleep(0.35)
    log.info("nihlathak: lure: %d casts at the room's mouth (HP %.0f%%); back in", casts, bot.hp or 0)
    for _ in range(int(round((back - 1.0) / 0.6))):
        hop(*(0.6 * v))
    hop(*v)
    cur = orb_features(bot.capture.grab())
    r = orb_shift(feats[route[-1]["i"]], cur, max_shift=400.0, ratio=0.6)
    if r is None or r[1] < 50:
        log.info("nihlathak: lure: back in, but the route's last view doesn't match (%s): the old aim", r and r[1])
        return aim
    d = r[0] - np.array(end_shift, float)
    log.info("nihlathak: lure: back in, %d features, his spot moved (%.0f, %.0f)", r[1], d[0], d[1])
    return [(int(np.clip(a[0] + d[0], 40, 1240)), int(np.clip(a[1] + d[1], 60, 600))) for a in aim]


FIGHT_MP = 40      # % mana: below it, a mana potion before her fight
FIGHT_MP_MIN = 20  # % mana: still below it (no potion), no fight: Fade, the charges and Dragon Talon all cost mana


def mana_gate(bot) -> None:
    """ThroatCutter before the fight: top up from the belt; with no mana and none to drink, leave rather than stand in
    his pack without skills (12-05 23:27: MP 0 on arrival, the belt's mana gone, dead within ~10 s)."""
    from .vision.orbs import belt_kinds

    bot.observe()
    if (bot.mp or 0) >= FIGHT_MP:
        return
    kinds = belt_kinds(bot.capture.grab(), bot.cfg["vision"]["belt"])
    key = next((k for k, kind in zip(bot.cfg["hotkeys"]["potions"], kinds) if kind in ("mp", "rejuv")), None)
    if key is not None:
        bot.press(key)
        bot.sleep(1.5)  # (a mana potion fills over ~1 s)
        bot.observe()
    log.info("nihlathak: mana before the fight %.0f%% (%s)", bot.mp or 0, f"drank {key}" if key else "nothing to drink")
    if (bot.mp or 0) < FIGHT_MP_MIN:
        bot.save_failure("nihlathak_no_mana")
        raise BotError(f"nihlathak: no mana for the fight (MP {bot.mp or 0:.0f} %, no mana potion): leaving")


def _sub(shots: Path | None, name: str) -> Path | None:
    if shots is None:
        return None
    (shots / name).mkdir(parents=True, exist_ok=True)
    return shots / name


def run(bot, limit: float = NIH_LIMIT, shots: Path | None = None, fight: bool = True) -> dict:
    """At the Halls of Pain waypoint: leg 0, the stairs, leg 1, the fight, the loot.
    {"nihlathak": 0/1, "cleared", "picked", "clicks"}"""
    automap_on(bot)
    route = bot.cfg["game"]["route"]
    ncfg = bot.cfg.get("nihlathak", {})
    melee = ncfg.get("fight", "blizzard") == "mosaic"
    engaged = melee_clear if melee else None  # she fights through a pack that pins her; Blizzaga's runs don't stop
    folder, parts, record = leg_parts(0, route)
    full = parts
    k = mark_from(folder, parts[0])
    if k is not None:  # the route only until the stairs' mark shows, then the mark (15:51: 5,300 px in 13 hops)
        parts, record = (parts[0][:k + 1], parts[1], parts[2]), None
    gain = ncfg.get("overlay_gain", 0)  # ThroatCutter: shifts read with the automap up, corrected (summoner.true_shift)
    t0 = teach_replay(bot, folder, shots=_sub(shots, "leg0"), record=record, parts=parts, tag="nihlathak leg 0",
                      engaged=engaged, overlay_gain=gain)
    if k is not None and not t0["arrived"]:
        bot.save_failure("nihlathak_leg0_lost")
    if k is not None or not (t0["arrived"] and take_stairs(bot, t0["aim"][0])):
        log.info("nihlathak: leg 0 %s: by the stairs' automap mark", f"to view {k} ({'at it' if t0['arrived'] else 'lost at ' + str(t0['last'])})"
                 if k is not None else "arrived but the stairs click failed" if t0["arrived"] else f"lost at view {t0['last']}")
        p = to_stairs_by_mark(bot)
        if p is None or not stairs_near(bot, p, full[0], full[2], tuple(full[1][0]["click"])):
            bot.save_failure("nihlathak_stairs")
            raise BotError(f"nihlathak: no way to the Halls of Vaught stairs (route last matched view {t0['last']}, "
                           f"{t0['end_features']} features; mark {'not ' if p is None else ''}reached)")
    bot.sleep(0.5)  # the first click of leg 1 is made from the arrival spot, unshifted: let the view settle
    automap_on(bot, look=0.6)
    folder, parts, record = leg_parts(1, route)
    if gain:  # her runs don't replace his views (12-06: the one saved at 22:00 arrived 384 px off his spot and moved
        record = None  # every later arrival and aim by that much)
    t1 = teach_replay(bot, folder, shots=_sub(shots, "leg1"), record=record, parts=parts, tag="nihlathak leg 1",
                      lost_max=4, finish_lost=True, engaged=engaged, overlay_gain=gain, arrived_min=LEG1_ARRIVED)
    clicks = t0["clicks"] + t1["clicks"]
    if not t1["arrived"]:  # no fight in the wrong place (the Summoner's 12-04 lesson)
        bot.save_failure("nihlathak_leg1_lost")
        raise BotError(f"nihlathak: Halls of Vaught route lost (last matched view {t1['last']}, "
                       f"{t1['end_features']} features)")
    if not fight:
        return {"nihlathak": 0, "cleared": False, "picked": [], "clicks": clicks}
    if melee:
        mana_gate(bot)
    safety = bot.cfg["safety"]
    saved = dict(safety)
    safety.update(ncfg.get("fight_safety", FIGHT_SAFETY))
    aim = t1["aim"]
    try:  # the loot too: it goes to his spot, and a Nihlathak still alive explodes the bodies there (16:25)
        if ncfg.get("lure", True) and not melee:
            aim = lure(bot, parts, aim, t1["end_shift"])
        f = (MosaicFight if melee else NihlathakFight)(bot, aim)
        dead = f.kill(limit=limit)
        log.info("Nihlathak %s (HP %.0f%% MP %.0f%%)", "dead" if dead else "NOT killed", bot.hp or 0, bot.mp or 0)
        if melee and screen_sweep(bot, f.is_boss) is not None:
            # something alive on screen (his Corpse Explosion needs only his eyes on the bodies: 00:08 99 -> 0 % at the
            # loot): no loot, leave
            log.info("nihlathak: monsters still on screen: no loot")
            picked = []
        else:
            picked = f.loot()
    finally:
        safety.clear()
        safety.update(saved)
    return {"nihlathak": int(dead), "cleared": f.cleared, "picked": picked, "clicks": clicks}
