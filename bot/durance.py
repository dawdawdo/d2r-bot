"""Durance of Hate Level 2: position from the automap, and a stop graph for finding the Level 3 stairs.

Why the automap: the dungeon is dark and the character's light circle moves with her, so screen
odometry drifts (docs/meph-navigation.md). The automap overlay (Tab) is drawn in thin tan lines over
the scene, unaffected by light, and shows far more of the level than the screen. Its scale is fixed
(~1/8 of the world: a 287 px hop moved it 36 px, live 2026-10-28).

AutomapOdometer keeps the average of every automap view seen (`canvas` = line hits / times in view
since the pixel first showed a line,
persisted across games: the map is fixed and every game starts at the waypoint) and places each new
view on it by phase correlation. Averaging lets torches, spells and monsters fade out; a plain union
filled up with them and stopped matching (live 2026-10-28).
That's an absolute fix, so errors don't add up over hops. It has the same interface as nav.Odometer
(pos, lost, resp, update), so nav.hop / nav.teleport_to work with it unchanged.

StopGraph: the places she has stood (world px from the waypoint arrival) and which hops connect them.
Exploration grows it; a run follows its shortest path from the waypoint to the stairs.
"""
from __future__ import annotations

import json
import logging
import math
import time
from collections import deque
from pathlib import Path

import cv2
import numpy as np

log = logging.getLogger(__name__)

SCALE = 16.0  # world px per canvas px: automap is ~1/8 of the world, the canvas is half-size on top
VIEW = (40, 0, 1240, 590)  # full-res screen area used (x, y, w, h): above the HUD, right of the portrait
# Screen boxes (full res) that never scroll with the map: portrait, area/time text, the character herself
STATIC = [(0, 0, 90, 85), (1040, 0, 240, 80), (590, 230, 110, 140)]
LIGHT = ((640, 290), (300, 200))  # ellipse (center, half axes) of her light circle, full res
BLOB = 4  # px: a BLOB x BLOB square fits inside firelight and lit floors, never inside an automap line
MIN_PIXELS = 1500  # mask pixels (full res) for "the automap is showing"; live: 7000-11000 in Durance 2
GOOD_RESP = 0.08   # phase-correlation peak for a trusted fix (live hops: 0.20-0.30)
HOP_GAIN = 1.17    # landing / commanded offset (nav.HOP_GAIN)
MAX_JUMP = 700     # world px a fix may move her beyond the hops commanded since the last trusted fix
# No automap to fix on (Smoked's Worldstone Keep 2 waypoint, 2026-11-27: an open lit plateau, 500 line px outside the
# light, the first hop "lost"): step by screen odometry instead (that hop: (-268, -38) at resp 0.48, the commanded
# (-264, -17)), still drawing the views onto the canvas so the automap fix can take over once there is a map to match.
SCENE_MIN = 0.10   # screen phase-correlation peak trusted alone; weaker (>= nav.MIN_RESPONSE) only if it agrees with the hop
SCENE_MAX_RUN = 8  # screen-only steps in a row before "lost" (its drift adds up)
SPARSE_CANVAS = 1500  # canvas sum under a view below which a screen step may draw on it (learned maps: 2,000-7,400
# under any stop; Smoked's empty Worldstone Keep 2: ~570 of noise): never smear a learned map at a guessed position


_LIGHT: np.ndarray | None = None


def _outside_light() -> np.ndarray:
    """0 inside her light circle: lit scenery there (wall statues, the WP) has the automap's tan color
    and moves 8x faster than the automap, which fooled the fix (live 2026-10-28)."""
    global _LIGHT
    if _LIGHT is None:
        _LIGHT = np.ones((720, 1280), np.uint8)
        cv2.ellipse(_LIGHT, LIGHT[0], LIGHT[1], 0, 0, 360, 0, -1)
    return _LIGHT


# Automap look per area: "tan" thin lines (Durance) or "red" tiles (Lost City desert, whose sand is the tan
# color: 2026-11-13 probe, red px 80k with the map open vs 4k without). Set by the area's tool / task.
STYLE = {"name": "tan"}


def use_style(name: str) -> None:
    STYLE["name"] = name


def automap_pixels(frame: np.ndarray) -> np.ndarray:
    """Binary mask (full res, uint8 0/1) of automap line pixels: desaturated tan, fairly bright
    (or saturated red in the "red" style)."""
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    if STYLE["name"] == "red":
        m = (((h <= 8) | (h >= 170)) & (s >= 130) & (v >= 80)).astype(np.uint8)
    elif STYLE["name"] == "gray":  # Act 1 outdoors (Black Marsh, Tamoe Highland): gray stone strokes (S 3-21, V 88-108) on
        # green grass (S 35-48); thick gray blobs are rocks and the waypoint, not map lines (2026-11-14 probe: 9.8k vs <= 3.1k)
        m = ((s <= 25) & (v >= 75) & (v <= 160)).astype(np.uint8)
        m &= 1 - cv2.dilate(cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)), np.ones((7, 7), np.uint8))
    elif STYLE["name"] == "cave":  # Pit (Act 1 caves): pale tan lines on a dark floor (sampled H 14-17, S 53-75, V 124-159)
        m = ((h >= 11) & (h <= 22) & (s >= 40) & (s <= 95) & (v >= 110)).astype(np.uint8)
        m &= 1 - cv2.dilate(cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((6, 6), np.uint8)), np.ones((7, 7), np.uint8))
    elif STYLE["name"] == "keep":  # Worldstone Keep (Baal): pale brown-gray lines (sampled H 12-18, S 31-74, V 61-141;
        # 2026-11-26 probe: ~8-11k px with the map on vs ~2.2k off, the rest is lit floor)
        m = ((h >= 12) & (h <= 18) & (s >= 35) & (s <= 75) & (v >= 75) & (v <= 145)).astype(np.uint8)
        m &= 1 - cv2.dilate(cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((6, 6), np.uint8)), np.ones((7, 7), np.uint8))
    elif STYLE["name"] == "tunnel":  # Ancient Tunnels: darker, less saturated lines (sampled H 17-21, S 85-118,
        # V 72-115); the "tan" band caught the torch-lit stone instead (S ~140, V ~121) and odometry jumped 4000 px
        m = ((h >= 16) & (h <= 23) & (s >= 75) & (s <= 122) & (v >= 65) & (v <= 120)).astype(np.uint8)
        m &= 1 - cv2.dilate(cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((6, 6), np.uint8)), np.ones((7, 7), np.uint8))
    else:
        m = ((h >= 15) & (h <= 30) & (s >= 60) & (s <= 170) & (v >= 90)).astype(np.uint8)
        k = np.ones((BLOB, BLOB), np.uint8)
        m &= 1 - cv2.dilate(cv2.morphologyEx(m, cv2.MORPH_OPEN, k), np.ones((7, 7), np.uint8))
    for x, y, w, hh in STATIC:
        m[y : y + hh, x : x + w] = 0
    m &= _outside_light()
    x, y, w, hh = VIEW
    out = np.zeros_like(m)
    out[y : y + hh, x : x + w] = m[y : y + hh, x : x + w]
    return out


SHOWN_MIN = {"tunnel": 10000, "gray": 6000, "keep": 30000}  # keep: the map-open check is the area text alone (2026-11-26
# 21:03: 5,383 "line" px with the map OFF by the lit Worldstone Keep waypoint, 3,646 with it ON in the Throne)  # tunnels: lit arches alone give ~4.5k "line" px with the map off, the map ~45k


def map_text_open(frame: np.ndarray) -> bool:
    """The area info block (top right) shows only with the automap open; its "Difficulty: Hell" line is the same
    everywhere: edge match 0.95-1.0 open, 0.12-0.17 closed (Black Marsh, Lost City, tunnels, Outer Cloister, 2026-11-14)."""
    return map_text_score(frame) >= 0.5  # 0.67-0.79 with map lines drawn through the text (Pit, 6 failed runs 2026-11-14)


def map_text_score(frame: np.ndarray) -> float:
    """Edge match of the "Difficulty" line in the area info block (see map_text_open)."""
    from .vision.screen import ASSETS

    t = _area_tmpl(ASSETS / "automap_difficulty_text.png")  # not difficulty_hell.png: that is the Hell button
    return float(cv2.matchTemplate(_lap(frame[20:110, 1000:1280]), _lap(t), cv2.TM_CCOEFF_NORMED).max())


def automap_shown(frame: np.ndarray) -> bool:
    """Automap open: enough line pixels of this style, or (sparse maps: the Outer Cloister's waypoint courtyard) the
    "Difficulty" text."""
    return int(automap_pixels(frame).sum()) >= SHOWN_MIN.get(STYLE["name"], MIN_PIXELS) or map_text_open(frame)


def view_mask(frame: np.ndarray) -> np.ndarray:
    """The automap view as the canvas sees it: VIEW area, half size, float32, slightly blurred."""
    x, y, w, h = VIEW
    m = automap_pixels(frame)[y : y + h, x : x + w].astype(np.float32)
    m = cv2.resize(m, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
    return cv2.GaussianBlur(m, (3, 3), 0.8)


def _scene(frame: np.ndarray) -> np.ndarray:
    """The frame as screen odometry compares it (nav._small_dungeon: the light circle moves with her)."""
    from .nav import _small_dungeon

    return _small_dungeon(frame)


_SCENE_WIN: dict = {}


def _scene_window(shape) -> np.ndarray:
    if shape not in _SCENE_WIN:
        from .nav import _odo_window

        _SCENE_WIN[shape] = _odo_window(shape)
    return _SCENE_WIN[shape]


_SEEN: np.ndarray | None = None


def seen_mask() -> np.ndarray:
    """1 where a view can show automap lines (VIEW minus static boxes and her light), half size."""
    global _SEEN
    if _SEEN is None:
        full = _outside_light().copy()
        for x, y, w, hh in STATIC:
            full[y : y + hh, x : x + w] = 0
        x, y, w, h = VIEW
        _SEEN = cv2.resize(full[y : y + h, x : x + w].astype(np.float32), (w // 2, h // 2),
                           interpolation=cv2.INTER_AREA)
    return _SEEN


class AutomapOdometer:
    """World position (px from the arrival spot) from automap views placed on a growing canvas."""

    def __init__(self, frame: np.ndarray | None = None, hits: np.ndarray | None = None,
                 seen: np.ndarray | None = None, origin=(0, 0)) -> None:
        self.dungeon = True
        self.pos = np.array([0.0, 0.0])
        self.lost = False
        self.resp = 1.0
        self.since_anchor = 0.0
        self.untracked = 0.0  # world px of commanded hops since the last trusted fix (bounds how far a fix may jump)
        self.hits = hits if hits is not None else np.zeros((0, 0), np.float32)
        self.seen = seen if seen is not None else np.zeros((0, 0), np.float32)
        self.canvas = self._average(self.hits, self.seen)
        self.origin = np.array(origin, float)  # canvas px of the arrival view's top-left
        self.added = 0
        self.scene = _scene(frame) if frame is not None else None  # last frame, for screen odometry (SCENE_MIN)
        self.scene_run = 0  # screen-only steps since the last automap fix
        self.scene_resp = 0.0
        if frame is not None:
            if self.canvas.size:
                self.localize(view_mask(frame), np.zeros(2))
            else:
                self._add(view_mask(frame), np.zeros(2))

    # --- canvas ------------------------------------------------------------------------------
    @staticmethod
    def _average(hits: np.ndarray, seen: np.ndarray) -> np.ndarray:
        return np.divide(hits, seen, out=np.zeros_like(hits), where=seen > 0.5)

    def _ensure(self, tl: np.ndarray, shape) -> None:
        """Grow the canvas so a view at canvas top-left `tl` fits (with a margin)."""
        h, w = shape
        H, W = self.canvas.shape if self.canvas.size else (0, 0)
        if not self.canvas.size:
            self.canvas, self.hits, self.seen = (np.zeros((h + 200, w + 200), np.float32) for _ in range(3))
            self.origin = np.array([100.0, 100.0]) - tl + self.origin
            return
        x0, y0 = int(math.floor(tl[0])), int(math.floor(tl[1]))
        left, top = max(0, 100 - x0), max(0, 100 - y0)
        right, bottom = max(0, x0 + w + 100 - W), max(0, y0 + h + 100 - H)
        if left or top or right or bottom:
            self.canvas, self.hits, self.seen = (
                cv2.copyMakeBorder(a, top, bottom, left, right, cv2.BORDER_CONSTANT, value=0)
                for a in (self.canvas, self.hits, self.seen))
            self.origin += (left, top)

    def _tl(self, pos) -> np.ndarray:
        return self.origin + np.asarray(pos, float) / SCALE

    def _add(self, mask: np.ndarray, pos) -> None:
        self._ensure(self._tl(pos), mask.shape)
        x, y = np.round(self._tl(pos)).astype(int)
        h, w = mask.shape
        win = (slice(y, y + h), slice(x, x + w))
        # Count views only from a pixel's first line on: the automap shows a place only once she's
        # been near it, so the dark views before that say nothing about it.
        self.seen[win] += seen_mask() * ((self.hits[win] > 0.05) | (mask > 0.05))
        self.hits[win] += mask
        self.canvas[win] = self._average(self.hits[win], self.seen[win])
        self.added += 1

    def _crop(self, pos, shape) -> np.ndarray:
        self._ensure(self._tl(pos), shape)
        x, y = np.round(self._tl(pos)).astype(int)
        h, w = shape
        return self.canvas[y : y + h, x : x + w]

    def localize(self, mask: np.ndarray, guess) -> tuple[np.ndarray, float]:
        """Where is this view on the canvas, near `guess` (world)? Returns (world pos, response)."""
        guess = np.round(np.asarray(guess, float) / SCALE) * SCALE  # crop on whole canvas px
        crop = self._crop(guess, mask.shape)
        win = cv2.createHanningWindow(mask.shape[::-1], cv2.CV_32F)
        (dx, dy), resp = cv2.phaseCorrelate(crop, mask, win)
        return guess - np.array([dx, dy]) * SCALE, float(resp)

    # --- Odometer interface --------------------------------------------------------------------
    def _scene_step(self, frame: np.ndarray, expect) -> np.ndarray | None:
        """How far the screen moved since the last frame this odometer saw, if that can be trusted."""
        from .nav import MAX_STEP_X, MAX_STEP_Y, MIN_RESPONSE, _matches_hop

        cur = _scene(frame)
        prev, self.scene = self.scene, cur
        if prev is None or prev.shape != cur.shape:
            return None
        (dx, dy), resp = cv2.phaseCorrelate(prev, cur, _scene_window(cur.shape))
        moved = np.array([-dx * 2, -dy * 2])
        if abs(moved[0]) > MAX_STEP_X or abs(moved[1]) > MAX_STEP_Y:
            return None
        if resp >= SCENE_MIN or (resp >= MIN_RESPONSE and _matches_hop(moved, expect)):
            self.scene_resp = float(resp)
            return moved
        return None

    def update(self, frame: np.ndarray, expect=None) -> tuple[float, float]:
        mask = view_mask(frame)
        was_lost = self.lost
        scene = self._scene_step(frame, expect)
        guesses = [self.pos]
        if expect is not None:
            guesses.insert(0, self.pos + np.asarray(expect, float) * HOP_GAIN)
        best = max((self.localize(mask, g) for g in guesses), key=lambda r: r[1])
        new, self.resp = best
        self.untracked += math.hypot(*expect) * HOP_GAIN if expect is not None else 0.0
        jump = math.dist(new, self.pos)
        if self.resp >= GOOD_RESP and jump > MAX_JUMP + self.untracked:
            # a maze of same-looking corridors (Catacombs, with the whole level already on the automap from earlier
            # visits) can match a corridor over: 2026-11-22 one ~400 px hop from the waypoint "moved" her 3,047 px
            log.warning("automap fix rejected: %.0f px jump, at most %.0f expected (resp %.3f)", jump,
                        MAX_JUMP + self.untracked, self.resp)
            self.resp = 0.0
        if self.resp < GOOD_RESP:
            # pos is stale once lost (no steps counted since), so a screen step from it would be wrong too
            if scene is not None and not was_lost and self.scene_run < SCENE_MAX_RUN and map_text_open(frame):
                self.scene_run += 1
                self.pos = self.pos + scene
                self.since_anchor += math.hypot(*scene)
                if float(self._crop(self.pos, mask.shape).sum()) < SPARSE_CANVAS:
                    self._add(mask, self.pos)  # nothing learned here yet: the map has to grow from somewhere
                log.info("automap fix weak (resp %.3f): screen step %s (resp %.2f), %d in a row", self.resp,
                         scene.round().tolist(), self.scene_resp, self.scene_run)
                return float(scene[0]), float(scene[1])
            if not self.lost:
                log.warning("automap fix weak (resp %.3f)", self.resp)
            self.lost = True
            return 0.0, 0.0
        self.lost = False
        self.scene_run = 0
        self.untracked = 0.0
        moved = new - self.pos
        self.pos = new
        self.since_anchor += math.hypot(*moved)
        self._add(mask, self.pos)
        return float(moved[0]), float(moved[1])

    def relocate(self, frame: np.ndarray, guesses) -> bool:
        """Find ourselves again after a jump: try each guess (world), keep the best fix."""
        mask = view_mask(frame)
        self.scene = _scene(frame)
        new, resp = max((self.localize(mask, g) for g in guesses), key=lambda r: r[1])
        if resp < GOOD_RESP:
            return False
        self.pos, self.resp, self.lost, self.untracked, self.scene_run = new, resp, False, 0.0, 0
        self._add(mask, self.pos)
        return True

    # --- persistence ---------------------------------------------------------------------------
    def save(self, folder: Path) -> None:
        folder.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(folder / "automap.png"), np.clip(self.canvas * 255, 0, 255).astype(np.uint8))  # to look at
        np.savez_compressed(folder / "automap.npz", hits=self.hits, seen=self.seen)
        (folder / "automap.json").write_text(json.dumps({"origin": self.origin.tolist(), "scale": SCALE}))

    @classmethod
    def load(cls, folder: Path, frame: np.ndarray | None = None) -> "AutomapOdometer":
        data, meta = folder / "automap.npz", folder / "automap.json"
        if not (data.exists() and meta.exists()):
            return cls(frame)
        with np.load(data) as d:
            hits, seen = d["hits"], d["seen"]
        return cls(frame, hits, seen, json.loads(meta.read_text())["origin"])


def view_offset(ref: np.ndarray, cur: np.ndarray) -> tuple[np.ndarray, float]:
    """Where she stands in `cur` relative to where she stood in `ref` (world px), from the two automap
    views alone (no canvas). Teach-and-repeat compares each landing with the recorded one this way."""
    a, b = view_mask(ref), view_mask(cur)
    win = cv2.createHanningWindow(a.shape[::-1], cv2.CV_32F)
    (dx, dy), resp = cv2.phaseCorrelate(a, b, win)
    return -np.array([dx, dy]) * SCALE, float(resp)


# --- stop graph --------------------------------------------------------------------------------
SAME_STOP = 130  # world px: landings closer than this to a known stop are that stop
# Where the automap draws HER (full-res screen px). The waypoint room's outline is drawn around the WP
# platform (~(655, 350) at arrival), and over 89 stops the revealed walls lie closest to the stops with
# (620-660, 360-400). The earlier (640, 500) was another room's outline: it put every frontier target
# ~1000 px too far south, so most of them were walls or void (live 2026-10-28).
AM_CHAR = (640, 370)


class StopGraph:
    def __init__(self) -> None:
        self.stops: list[dict] = [{"pos": [0.0, 0.0], "scanned": False}]  # 0 = waypoint
        self.edges: dict[int, set[int]] = {0: set()}
        self.warps: list[dict] = []   # long tooltips: {"stop", "screen", "world", "w", "crop", "dest", "tries"}
        self.failed: list[list[float]] = []  # frontier targets we couldn't reach
        self.marks: list[dict] = []   # automap exit marks seen once: {"world", "stops"}; a 2nd stop's sighting makes a warp

    def nearest(self, pos, within: float = SAME_STOP) -> int | None:
        best, bd = None, within
        for i, s in enumerate(self.stops):
            d = math.dist(s["pos"], pos)
            if d < bd:
                best, bd = i, d
        return best

    def add_stop(self, pos) -> int:
        self.stops.append({"pos": [float(pos[0]), float(pos[1])], "scanned": False})
        self.edges[len(self.stops) - 1] = set()
        return len(self.stops) - 1

    def link(self, a: int, b: int) -> None:
        if a != b:
            self.edges[a].add(b)
            self.edges[b].add(a)

    def path(self, a: int, b: int) -> list[int] | None:
        """Fewest-hops path a -> b (BFS)."""
        prev = {a: None}
        q = deque([a])
        while q:
            u = q.popleft()
            if u == b:
                out = []
                while u is not None:
                    out.append(u)
                    u = prev[u]
                return out[::-1]
            for v in sorted(self.edges[u]):
                if v not in prev:
                    prev[v] = u
                    q.append(v)
        return None

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"stops": self.stops, "edges": {k: sorted(v) for k, v in self.edges.items()},
                                    "warps": self.warps, "failed": self.failed, "marks": self.marks}, indent=1))

    @classmethod
    def load(cls, path: Path) -> "StopGraph":
        g = cls()
        if path.exists():
            d = json.loads(path.read_text())
            g.stops = d["stops"]
            g.edges = {int(k): set(v) for k, v in d["edges"].items()}
            g.warps = d.get("warps", [])
            g.failed = d.get("failed", [])
            g.marks = d.get("marks", [])
        return g


def canvas_to_world(odo: AutomapOdometer, cx: float, cy: float) -> tuple[float, float]:
    """Canvas px -> the world position she'd stand on for the automap to draw her there."""
    ox = (AM_CHAR[0] - VIEW[0]) / 2
    oy = (AM_CHAR[1] - VIEW[1]) / 2
    return (cx - odo.origin[0] - ox) * SCALE, (cy - odo.origin[1] - oy) * SCALE


FRONTIER_CELL = 16     # canvas px (256 world px)
FRONTIER_AWAY = 600    # world px from every stop
FRONTIER_FAILED = 400  # world px around a target we couldn't reach
FRONTIER_WALL = 0.3    # canvas average that counts as a wall (Catacombs: 0.15, its thick walls fade in and out of her light)


def frontier(odo: AutomapOdometer, g: StopGraph) -> list[tuple[float, float]]:
    """Places the automap shows corridors (wall lines) but she hasn't stood near yet."""
    if not odo.canvas.size:
        return []
    c = FRONTIER_CELL
    H, W = odo.canvas.shape
    walls = (odo.canvas[: H // c * c, : W // c * c] > FRONTIER_WALL).astype(np.float32)  # seen as a line most times
    dens = walls.reshape(H // c, c, W // c, c).mean(axis=(1, 3))
    stops = np.array([s["pos"] for s in g.stops])
    out = []
    for cy, cx in zip(*np.nonzero(dens > 0.03)):
        w = canvas_to_world(odo, (cx + 0.5) * c, (cy + 0.5) * c)
        if np.min(np.hypot(*(stops - w).T)) < FRONTIER_AWAY:
            continue
        if any(math.dist(f, w) < FRONTIER_FAILED for f in g.failed):
            continue
        out.append(w)
    return out


# Catacombs: big rooms (the waypoint room, crypts at the level's edge) have no automap walls at all, so frontier()
# never sends her there or past them (2026-11-22: 200 stops, every drawn corridor visited, no stairs down). VOID adds
# teleport targets into open space next to known stops; unreachable ones (walls, the void) end up in g.failed.
VOID = {"on": False, "step": 450.0}


def void_targets(g: "StopGraph") -> list[np.ndarray]:
    stops = np.array([s["pos"] for s in g.stops])
    out: list[np.ndarray] = []
    for st in g.stops:
        for a in range(0, 360, 45):
            t = np.asarray(st["pos"], float) + VOID["step"] * np.array([math.cos(math.radians(a)), 0.6 * math.sin(math.radians(a))])
            if np.min(np.hypot(*(stops - t).T)) < 0.65 * VOID["step"]:
                continue
            if any(math.dist(f, t) < FRONTIER_FAILED for f in g.failed) or any(math.dist(o, t) < 200 for o in out):
                continue
            out.append(t)
    return out


# --- finding the Level 3 stairs (tools/find_durance.py) -----------------------------------------
# A level exit shows its destination's name when hovered ("Durance of Hate Level 3" / "... Level 1"),
# in a long tooltip; chests, doors and the waypoint have short ones ("Locked Chest" is 134-140 px).
WARP_MIN_W = 150
AREA_REGION = (1060, 20, 220, 70)  # area name, top right (shown while the automap is open)
SCAN_COVER = (430, 200)  # a scan covers about this much (world px) around where she stood
SCAN_ABORT = (10, 20)  # HP, MP points lost during a scan (Energy Shield drains MP first) -> stop scanning
# Scan grid and limits; tools tune them per area (Lost City: coarser, quicker abort; packs swarm her there)
SCAN = {"dx": 80, "dy": 60, "abort_hp": SCAN_ABORT[0], "abort_mp": SCAN_ABORT[1], "min_w": WARP_MIN_W, "max_w": 10_000,
        "every": 6}


DURANCE_HEAL = 95  # % life to go in with: life carries over between games, and the belt is often empty
DURANCE_MANA = 60


def to_durance2(bot, say=print, buy_mana: bool = False, dest: str = "wp_durance_2", merc: bool = False,
                fill: str = "mana") -> None:
    """New Hell game -> (heal at Ormus if hurt: life carries over between games; with buy_mana also
    fill the belt with his mana potions, which heals too) -> WP `dest` (Durance 2; the Lost City for Ancient Tunnels)."""
    from .controller import BotError
    from .lifecycle import create_game, ensure_main_menu, save_and_exit
    from .town import (WP_TAB, act1_to, act4_to, belt_full, buy_mana_at_ormus, heal_at_ormus, merc_alive, needs_heal,
                       leave_other_act, recover_corpse, restart_in_act3, revive_merc, spawn_act,
                       town_to_wp)

    from .gamesettings import ensure_options

    diff = bot.cfg["game"]["difficulty"]
    ensure_main_menu(bot)
    # Full Screen automap + Center opacity: the odometer reads automap lines (2026-11-01 the opacity
    # was Custom 50% after a recording and every probe stopped with "automap won't show")
    ensure_options(bot)
    create_game(bot, diff)
    bot.wait_for("in_game", 10)
    recover_corpse(bot)
    act = spawn_act(bot)
    bot.act = act  # town code (open_stash: the Rogue Encampment chest) reads it; tools never set it (12-04)
    # mana too: an Energy Shield that broke last game leaves her at MP 0, and ES is her armour
    hurt = lambda: needs_heal(bot) or (bot.hp or 100) < DURANCE_HEAL or (bot.mp or 100) < DURANCE_MANA  # noqa: E731
    if act in (1, 5) and WP_TAB.get(dest) in ("wp_tab_act1", "wp_tab_act2", "wp_tab_act5") and not buy_mana:
        # (Act II tab: the Arcane Sanctuary from the Rogue Encampment, 2026-12-01; Act 3 would end Countess rotations)
        # Catacombs / Worldstone Keep: from Harrogath through the Act 1 waypoint when the merc is dead or she's hurt,
        # then the Rogue Encampment's healer and Kashya (2026-11-26: a dead merc sent the probes to Act 3 for Asheara)
        if act == 5 and not hurt() and (not merc or merc_alive(bot)):
            from .town import act5_to

            act5_to(bot, dest)
            return
        if act == 5:
            from .town import act5_to_act1

            act5_to_act1(bot)
        from .tasks.tunnels import empty_columns

        if hurt() or (merc and not merc_alive(bot)) or empty_columns(bot) >= 1:  # an empty belt column: Akara first
            from .a1town import town_stop

            if town_stop(bot, bot.cfg):  # it walked off: a fresh game spawns at the Rogue Encampment waypoint
                save_and_exit(bot)
                create_game(bot, diff)
                bot.wait_for("in_game", 10)
        act1_to(bot, dest)
        return
    if act == 2 and WP_TAB.get(dest) == "wp_tab_act2" and not buy_mana and not hurt():
        # an Act II destination from a Lut Gholein spawn (the Summoner's games end in the sanctuary): its own waypoint
        from .town import act2_to

        act2_to(bot, dest)
        return
    if leave_other_act(bot, act):  # Stephen's game ended in A1/A2 (2026-11-01: walked the Rogue camp for Ormus)
        act = 3
    if (buy_mana or merc) and not merc_alive(bot):  # Meph: a second target for his lightning; AT: his Insight
        say("merc dead -> Asheara, fresh game")
        if act == 4:
            restart_in_act3(bot)
        revive_merc(bot)
        save_and_exit(bot)
        create_game(bot, diff)
        bot.wait_for("in_game", 10)
        act = 3
    shop = lambda: buy_mana and not belt_full(bot)  # noqa: E731
    for attempt in range(2):  # Ormus wanders; the open-loop walk misses him now and then
        if not hurt() and not shop():
            break
        say(f"HP {bot.hp:.0f}% MP {bot.mp:.0f}% belt full {belt_full(bot)} -> Ormus, fresh game")
        if act == 4:
            restart_in_act3(bot)
        if buy_mana:
            buy_mana_at_ormus(bot, fill=fill)  # fill: mana (Meph) / healing / mixed (exploring, as the tunnels)
        else:
            heal_at_ormus(bot)
        save_and_exit(bot)
        create_game(bot, diff)
        bot.wait_for("in_game", 10)
        act = 3
    if hurt():  # don't go in hurt
        raise BotError(f"still at HP {bot.hp:.0f}% MP {bot.mp:.0f}% after Ormus")
    if act == 4:
        act4_to(bot, dest, area=None)
    else:
        town_to_wp(bot, dest, None)


def ensure_automap(bot) -> np.ndarray:
    from .controller import BotError
    from .vision.inventory import inventory_open

    for i in range(3):
        f = bot.capture.grab()
        if automap_shown(f):
            return f
        if inventory_open(f):  # left open (2026-11-22 after war cries at the Catacombs waypoint): it hides the automap
            from .town import inventory_panel

            inventory_panel(bot, False)
            continue
        bot.press("tab")
        bot.kill.sleep(0.4)
        for _ in range(3):  # Proton shows the map late: look again before toggling once more (2026-11-14 Outer Cloister)
            f = bot.capture.grab()
            if automap_shown(f):
                return f
            bot.kill.sleep(0.25)
    bot.save_failure("automap_wont_show")
    raise BotError("automap won't show")


_AREA: dict = {}


def _area_tmpl(path: Path) -> np.ndarray:
    if path not in _AREA:
        _AREA[path] = cv2.imread(str(path))
    return _AREA[path]


def durance_level(frame: np.ndarray) -> int | None:
    """2 or 3 from the area name (top right, automap open), None if neither. The names differ in one
    digit, so each template matches both at >= 0.95: the better one wins (recorded views 2026-10-29)."""
    from .vision.screen import ASSETS, match_score

    scores = {lvl: match_score(frame, _area_tmpl(ASSETS / f"area_durance_{lvl}.png"), AREA_REGION)[0]
              for lvl in (2, 3)}
    best = max(scores, key=scores.get)
    return best if scores[best] >= 0.8 else None


def _lap(img: np.ndarray) -> np.ndarray:
    return np.abs(cv2.Laplacian(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32), cv2.CV_32F))


def area_score(frame: np.ndarray, name: str) -> float:
    """Area name (top right, automap open) vs template area_<name>.png, matched on edges: the backdrop
    there is scenery/automap and changes (Lost City gray-level match 0.62-0.88; edges 0.95 vs 0.45 elsewhere)."""
    from .vision.screen import ASSETS

    x, y, w, h = AREA_REGION
    t = _area_tmpl(ASSETS / f"area_{name}.png")
    return float(cv2.matchTemplate(_lap(frame[y : y + h, x : x + w]), _lap(t), cv2.TM_CCOEFF_NORMED).max())


DIGIT_W = 14  # px: the last glyph of a right-aligned area name plus margin ("Level 2" -> the "2")


def area_is(frame: np.ndarray, name: str, threshold: float = 0.8, digit: float | None = None) -> bool:
    """Area name matches `name`. Names ending in a digit (catacombs_2) must match on that digit too: "Catacombs Level 2"
    and "Level 3" differ in one glyph, so the whole name matches both at >= 0.95 (durance_level, 2026-10-29)."""
    from .vision.screen import ASSETS

    x, y, w, h = AREA_REGION
    t = _area_tmpl(ASSETS / f"area_{name}.png")
    r = cv2.matchTemplate(_lap(frame[y : y + h, x : x + w]), _lap(t), cv2.TM_CCOEFF_NORMED)
    _, best, _, (lx, ly) = cv2.minMaxLoc(r)
    if best < threshold:
        return False
    if not name[-1].isdigit():
        return True
    th, tw = t.shape[:2]
    gx, gy = x + lx + tw - DIGIT_W, y + ly  # the digit's spot in the frame, from the full-name match
    win = frame[max(gy - 2, 0) : gy + th + 2, max(gx - 2, 0) : gx + DIGIT_W + 2]
    if win.shape[0] < th or win.shape[1] < DIGIT_W:
        return False
    # `digit`: a stricter bar for the digit alone ("Tower Cellar Level 5" vs the Level 3 template: 0.876; right: 0.998)
    return float(cv2.matchTemplate(_lap(win), _lap(t[:, -DIGIT_W:]), cv2.TM_CCOEFF_NORMED).max()) >= (digit or threshold)


def on_level2(bot) -> bool:
    return durance_level(bot.capture.grab()) == 2


def scan_due(g: StopGraph, pos) -> bool:
    return not any(s["scanned"] and abs(s["pos"][0] - pos[0]) < SCAN_COVER[0]
                   and abs(s["pos"][1] - pos[1]) < SCAN_COVER[1] for s in g.stops)


def is_junk(folder: Path, g: StopGraph, crop: np.ndarray) -> bool:
    """Same label as a tooltip already visited and found to lead nowhere (a "Guard Corpse" in the Lost City)?"""
    for w in g.warps:
        if w.get("dest") != "none" or abs(w["w"] - crop.shape[1]) > 3:
            continue
        old = cv2.imread(str(folder / w["crop"]))
        if old is None:
            continue
        h, ww = min(old.shape[0], crop.shape[0]), min(old.shape[1], crop.shape[1])
        a, b = old[:h, :ww], crop[:h, :ww]
        ga, gb = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY), cv2.cvtColor(b, cv2.COLOR_BGR2GRAY)
        if cv2.matchTemplate(ga, gb, cv2.TM_CCOEFF_NORMED).max() > 0.85:
            # "To The Catacombs Level 1" and "... Level 3" are the same width and match ~0.9: the last glyph decides
            # (2026-11-22: the seeded Level 1 stairs hid every Level 3 label from the scans for hours)
            ta, tb = ga[:, -2 * DIGIT_W:], gb[:, -2 * DIGIT_W:]
            if cv2.matchTemplate(ta, tb, cv2.TM_CCOEFF_NORMED).max() < 0.8:
                continue
            if SCAN.get("debug_dir"):
                d = Path(SCAN["debug_dir"]); d.mkdir(parents=True, exist_ok=True)
                cv2.imwrite(str(d / f"junk_{time.strftime('%H%M%S')}_{w['crop'].split('/')[-1]}"), crop)
            return True
    return False


# Level exits are purple marks on the automap (2026-11-22, Catacombs Level 2: the one mark in view was "To The Catacombs
# Level 1"; 62 views of it agreed within ~20 px). A mark's world spot = her position + (mark - EXIT_C) * AUTOMAP_SCALE.
EXIT_C = (628, 337)     # automap px (full-res screen) of her own spot: the mark sat there while she stood on the stairs
AUTOMAP_SCALE = 8.0     # world px per automap px (a 287 px hop moved the automap 36 px)


def exit_marks(frame: np.ndarray, lit_ok: bool = False) -> list[tuple[float, float]]:
    """Screen points of purple exit marks on the automap (automap open). Purple belt potions, the area text's purple
    lines and small specks are left out.

    `lit_ok`: near her the floor is lit and automap_pixels finds no wall lines there, so the "sits in a wall" test
    failed for every mark within ~300 px of her (Tower Cellar 4 2026-11-30: a perfect 8x12 mark, H 144, V 230, ring 0;
    3 frames earlier, 50 px farther out, ring 21). With it, a blob of exactly the mark's size and color within the
    lit area passes without that test."""
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    lines = automap_pixels(frame)
    m = ((hsv[..., 0] >= 130) & (hsv[..., 0] <= 168) & (hsv[..., 1] >= 60) & (hsv[..., 2] >= 90)).astype(np.uint8)
    m[:140, 1000:] = 0  # area name + terror zone lines
    m[590:] = 0  # HUD, belt
    for x, y, w, h in (STATIC_LIT if lit_ok else STATIC):
        m[y : y + h, x : x + w] = 0
    n, lab, st, cen = cv2.connectedComponentsWithStats(m)
    out = []
    for i in range(1, n):
        if not (15 <= st[i, 4] <= 150 and st[i, 2] <= 18 and st[i, 3] <= 20):
            continue
        x, y, w, h = st[i, :4]
        px = hsv[y : y + h, x : x + w][lab[y : y + h, x : x + w] == i]
        # the mark is bright magenta (median H ~144, V ~178); the waypoint's glow is dimmer and bluer (H ~132, V ~100)
        if not (np.median(px[:, 0]) >= 138 and np.median(px[:, 2]) >= 135):
            continue
        # and it sits in an automap wall: line pixels right around it (the real mark 17; purple spells, spiders 0)
        y0, x0 = max(y - 4, 0), max(x - 4, 0)
        blob = (lab[y0 : y + h + 4, x0 : x + w + 4] == i).astype(np.uint8)
        ring = cv2.dilate(blob, np.ones((9, 9), np.uint8)) - blob
        if int((ring & lines[y0 : y + h + 4, x0 : x + w + 4]).sum()) >= 8:
            out.append((float(cen[i][0]), float(cen[i][1])))
        elif (lit_ok and 55 <= st[i, 4] <= 95 and 6 <= w <= 10 and 10 <= h <= 14
              and abs(cen[i][0] - EXIT_C[0]) <= LIT[0] and abs(cen[i][1] - EXIT_C[1]) <= LIT[1]):
            out.append((float(cen[i][0]), float(cen[i][1])))
    return out


# STATIC's box round her sprite (590-700, 230-370) hides every mark within ~300 px left / 570 right / 860 up of her on
# the 1/8 automap: with lit_ok only her body's core is masked (the mark's own size/color test does the rest)
STATIC_LIT = [(0, 0, 90, 85), (1040, 0, 240, 80), (614, 262, 40, 70)]
LIT = (360, 220)  # px around her spot on the automap where the floor is lit (no automap wall lines are found there)


def note_exit_marks(odo: AutomapOdometer, g: "StopGraph", stop: int, frame: np.ndarray) -> int:
    """Record purple exit marks not seen before as warps to try (SCAN["marks"]: the label file to hover for), once two
    different stops have seen one in the same spot (scenery that slipped past exit_marks moves or doesn't repeat)."""
    if odo.lost or not automap_shown(frame):
        return 0
    found = 0
    for mx, my in exit_marks(frame):
        world = [float(odo.pos[0] + (mx - EXIT_C[0]) * AUTOMAP_SCALE), float(odo.pos[1] + (my - EXIT_C[1]) * AUTOMAP_SCALE)]
        # a mark near an exit already taken is that exit again: its estimates scatter ~500 px with the automap scale
        # (Smoked's Catacombs 2, 12-04: the up stairs became 5 "new" exits, each a game to test)
        if any(math.dist(w["world"], world) < (800 if w.get("dest") else 300) for w in g.warps):
            continue
        cand = next((c for c in g.marks if math.dist(c["world"], world) < 150), None)
        if cand is None:
            g.marks.append({"world": world, "stops": [stop]})
            continue
        if stop not in cand["stops"]:
            cand["stops"].append(stop)
        if len(cand["stops"]) < 2:
            continue
        world = cand["world"]
        g.warps.append({"stop": stop, "screen": [round(mx), round(my)], "world": world, "w": 0, "crop": SCAN["marks"],
                        "precise": True, "dest": None, "tries": 0, "mark": True})
        log.info("exit mark on the automap at world %s (stop %d)", [round(v) for v in world], stop)
        found += 1
    return found


def _has_label(frame: np.ndarray, box, label: np.ndarray, min_score: float = 0.8) -> bool:
    """The tooltip in `box` contains the text `label` (a crop of the same font, e.g. "Catacombs Level")."""
    bx, by, bw, bh = box
    crop = frame[max(by - 2, 0) : by + bh + 2, max(bx - 2, 0) : bx + bw + 2]
    if crop.shape[0] < label.shape[0] or crop.shape[1] < label.shape[1]:
        return False
    return float(cv2.matchTemplate(crop, label, cv2.TM_CCOEFF_NORMED).max()) >= min_score


class _MapHidden:
    """With SCAN["map_off"]: the automap is hidden while hovering for labels and shown again after. Automap lines drawn
    across a label break its black box, so find_tooltip misses it: in the Catacombs the scans (map on) found the stairs
    up only in the waypoint room, which has no automap walls; with the map off the first dense scan found them."""

    def __init__(self, bot, force: bool = False) -> None:
        self.bot, self.hid, self.force = bot, False, force

    def __enter__(self):
        if (SCAN.get("map_off") or self.force) and automap_shown(self.bot.capture.grab()):
            self.bot.press("tab")
            self.bot.kill.sleep(0.35)
            self.hid = True
        return self

    def __exit__(self, *exc) -> None:
        if self.hid:
            self.bot.press("tab")
            self.bot.kill.sleep(0.35)


def scan_warps(bot, odo: AutomapOdometer, g: StopGraph, stop: int, folder: Path) -> int:
    """Hover a coarse grid; record long tooltips (level exits) with their world position."""
    with _MapHidden(bot):
        return _scan_warps(bot, odo, g, stop, folder)


def _scan_warps(bot, odo: AutomapOdometer, g: StopGraph, stop: int, folder: Path) -> int:
    from .vision.tooltip import find_tooltip

    found = 0
    k = 0
    hp0, mp0 = bot.hp or 100, bot.mp or 100
    for y in range(70, 560, SCAN["dy"]):  # 120 x 90 missed the stairs once (2026-10-29)
        for x in range(100, 1180, SCAN["dx"]):
            k += 1
            if k % SCAN["every"] == 0:
                bot.check()
                if (bot.hp or 100) < hp0 - SCAN["abort_hp"] or (bot.mp or 100) < mp0 - SCAN["abort_mp"]:
                    log.info("scan at stop %d stopped: struck (HP %.0f%% MP %.0f%%)", stop, bot.hp, bot.mp)
                    bot.input.move(1270, 590)
                    return found  # standing still is what gets her hurt: move on, scan here another time
            bot.input.move(x, y)
            bot.kill.sleep(0.08)
            f = bot.capture.grab()
            box = find_tooltip(f, x, y, half_w=230, max_w=420)
            if box is not None and SCAN.get("debug_dir") and box[2] >= 90:  # every tooltip seen, to tune the filters
                bx, by, bw, bh = box
                d = Path(SCAN["debug_dir"]); d.mkdir(parents=True, exist_ok=True)
                cv2.imwrite(str(d / f"s{stop}_{x}_{y}_w{bw}_h{bh}.png"), f[by : by + bh, bx : bx + bw])
            if box is None or not SCAN["min_w"] <= box[2] <= SCAN["max_w"] or box[3] > SCAN.get("max_h", 10_000):
                continue
            if SCAN.get("label") is not None and not _has_label(f, box, SCAN["label"]):
                continue  # Catacombs: the waypoint's own two-line label and potions on the floor are as wide as the stairs'
            world = [float(odo.pos[0] + x - 640), float(odo.pos[1] + y - 330)]
            if any(math.dist(w["world"], world) < 250 for w in g.warps):
                continue
            bx, by, bw, bh = box
            if is_junk(folder, g, f[by : by + bh, bx : bx + bw]):
                continue
            name = f"warps/tt_{len(g.warps)}.png"
            (folder / "warps").mkdir(parents=True, exist_ok=True)
            cv2.imwrite(str(folder / name), f[by : by + bh, bx : bx + bw])
            g.warps.append({"stop": stop, "screen": [x, y], "world": world, "w": int(bw), "crop": name, "precise": SCAN.get("precise", False),
                            "dest": None, "tries": 0})
            log.info("long tooltip (%d px) at stop %d, world %s -> %s", bw, stop, [round(v) for v in world], name)
            found += 1
    bot.input.move(1270, 590)
    g.stops[stop]["scanned"] = True
    return found


class Walker:
    """Hops toward targets and keeps the stop graph up to date on the way (new stops get a
    thumbnail and, where no scan has covered the view yet, a tooltip scan)."""

    def __init__(self, bot, odo: AutomapOdometer, g: StopGraph, folder: Path, save=lambda: None,
                 scan: bool = True, pre_scan=None) -> None:
        self.bot, self.odo, self.g, self.folder, self.save, self.scan = bot, odo, g, folder, save, scan
        self.pre_scan = pre_scan  # () -> bool: safe to stand and scan here? (False: move on, scan another time)
        self.cur = g.nearest(odo.pos, within=300) or 0
        self.hops = 0

    def arrive(self) -> None:
        g, odo = self.g, self.odo
        j = g.nearest(odo.pos)
        new = j is None
        if new:
            j = g.add_stop(odo.pos)
        g.link(self.cur, j)
        self.cur = j
        if new:
            log.info("stop %d at %s", j, odo.pos.round().tolist())
            (self.folder / "thumbs").mkdir(parents=True, exist_ok=True)
            cv2.imwrite(str(self.folder / "thumbs" / f"{j}.jpg"),
                        cv2.resize(self.bot.capture.grab()[:590], None, fx=0.25, fy=0.25,
                                   interpolation=cv2.INTER_AREA))
        if new and SCAN.get("look_dir"):  # the scene without the automap, to spot stairs by eye (2026-11-22: the
            # Catacombs Level 3 stairs were found in such a frame after hours of label scans)
            d = Path(SCAN["look_dir"]); d.mkdir(parents=True, exist_ok=True)
            with _MapHidden(self.bot, force=True):
                cv2.imwrite(str(d / f"{j:03d}_{round(odo.pos[0])}_{round(odo.pos[1])}.jpg"),
                            cv2.resize(self.bot.capture.grab()[:590], None, fx=0.5, fy=0.5), [cv2.IMWRITE_JPEG_QUALITY, 85])
        if self.scan and SCAN.get("marks"):
            note_exit_marks(odo, g, j, self.bot.capture.grab())
        if self.scan and scan_due(g, odo.pos):
            if self.pre_scan is not None and not self.pre_scan():
                return
            scan_warps(self.bot, odo, g, j, self.folder)
            self.save()

    def go(self, target, tol: float = 220, max_hops: int = 10) -> bool:
        """Teleport toward world `target`, sideways when blocked. True when within `tol`."""
        from .controller import BotError
        from .nav import MAX_HOP, MAX_HOP_Y, hop

        target = np.asarray(target, float)
        stuck = 0
        for _ in range(max_hops):
            self.bot.check()
            d = target - self.odo.pos
            if math.hypot(*d) <= tol:
                return True
            step = d / HOP_GAIN
            step *= min(1.0, MAX_HOP / max(math.hypot(*step), 1e-6), MAX_HOP_Y / max(abs(step[1]), 1e-6))
            if stuck:
                ang = [60, -60, 110, -110][(stuck - 1) % 4]
                c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
                step = np.array([c * step[0] - s * step[1], s * step[0] + c * step[1]])
                step *= min(1.0, MAX_HOP_Y / max(abs(step[1]), 1e-6))
            before = self.odo.pos.copy()
            hop(self.bot, self.odo, *step)
            self.hops += 1
            if self.odo.lost:
                guesses = [s["pos"] for s in self.g.stops if math.dist(s["pos"], before) < 2500]
                if not self.odo.relocate(self.bot.capture.grab(), [before] + guesses):
                    raise BotError("automap fix lost")
            if math.dist(self.odo.pos, before) < 80:
                stuck += 1
                if stuck > 4:
                    return False
                continue
            stuck = 0
            self.arrive()
        return math.dist(self.odo.pos, target) <= tol

    def travel(self, target_stop: int) -> bool:
        """Follow the stop graph to a known stop."""
        for nxt in (self.g.path(self.cur, target_stop) or [self.cur, target_stop])[1:]:
            if not self.go(self.g.stops[nxt]["pos"], tol=110, max_hops=5):
                return False
        return True


def label_near(frame: np.ndarray, x: int, y: int, label: np.ndarray, min_score: float = 0.8) -> bool:
    """Is this label (a saved tooltip crop) drawn near the cursor at (x, y)? Matched by its text image: the
    tooltip box width the finder measures varies with what's behind it (the Trap Door read 108, 161, 216 px)."""
    lh, lw = label.shape[:2]
    x0, y0 = max(0, x - lw - 60), max(0, y - 110)
    x1, y1 = min(frame.shape[1], x + lw + 60), min(frame.shape[0], y + 60)
    if x1 - x0 < lw or y1 - y0 < lh:
        return False
    g = cv2.cvtColor(frame[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY)
    t = cv2.cvtColor(label, cv2.COLOR_BGR2GRAY)
    return float(cv2.matchTemplate(g, t, cv2.TM_CCOEFF_NORMED).max()) >= min_score


def hover_find(bot, around, label: np.ndarray, radius: int = 200, step: int = 40):
    """Hover a grid around `around` (screen), nearest first, until `label` shows by the cursor: that point, or None."""
    ax, ay = around
    pts = sorted(((x, y) for y in range(ay - radius, ay + radius + 1, step) for x in range(ax - radius, ax + radius + 1, step)
                  if 40 <= x <= 1240 and 40 <= y <= 560), key=lambda p: math.dist(p, around))
    for i, (x, y) in enumerate(pts):
        if i % 6 == 0:
            bot.check()
        bot.input.move(x, y)
        bot.kill.sleep(0.1)
        if label_near(bot.capture.grab(), x, y, label):
            return x, y
    return None


def _any_tooltip_near(bot, around, folder: Path, radius: int = 200, step: int = 24, min_w: int = 120,
                      max_h: int = 34):
    """Hover a grid around `around`, nearest first, until a one-line tooltip at least `min_w` wide shows by the cursor:
    that point (the tooltip's crop saved as warps/tt_mark_<time>.png), or None."""
    from .vision.tooltip import find_tooltip

    ax, ay = around
    pts = sorted(((x, y) for y in range(ay - radius, ay + radius + 1, step) for x in range(ax - radius, ax + radius + 1, step)
                  if 40 <= x <= 1240 and 40 <= y <= 560), key=lambda p: math.dist(p, around))
    with _MapHidden(bot):
        for i, (x, y) in enumerate(pts):
            if i % 6 == 0:
                bot.check()
            bot.input.move(x, y)
            bot.kill.sleep(0.1)
            f = bot.capture.grab()
            box = find_tooltip(f, x, y, half_w=230, max_w=420)
            if box is not None and box[2] >= min_w and box[3] <= max_h:
                bx, by, bw, bh = box
                (folder / "warps").mkdir(parents=True, exist_ok=True)
                cv2.imwrite(str(folder / "warps" / f"tt_mark_{time.strftime('%m%d-%H%M%S')}.png"), f[by:by + bh, bx:bx + bw])
                log.info("exit mark: a %d px tooltip at (%d, %d) (not the expected label)", bw, x, y)
                return x, y
    return None


def take_warp(bot, odo: AutomapOdometer, g: StopGraph, w: dict, folder: Path, here=None,
              goal: str = "durance_3") -> bool:
    """Click a level exit; record where it leads (top-right area name crop). True if we left the area
    (`here(bot)`: still in it; default Durance Level 2). `goal`: the area template we hope to reach."""
    here = here or on_level2
    from .nav import world_to_screen

    w["tries"] = w.get("tries", 0) + 1
    x, y = world_to_screen(odo, *w["world"])
    if w.get("precise"):  # (Lost City) odometry is off by 100s of px after a long trip: get close, then find the label
        from .nav import CENTER, hop

        for _ in range(3):
            dx, dy = x - CENTER[0], y - CENTER[1]
            if math.hypot(dx, dy) < 220:
                break
            k = max(0.0, 1 - 120 / math.hypot(dx, dy))  # land ~120 px short of it
            hop(bot, odo, dx * k / HOP_GAIN, dy * k / HOP_GAIN)
            x, y = world_to_screen(odo, *w["world"])
        r = 200 if w["tries"] <= 1 else 320  # odometry after a long trip can be off by more than 200 px
        view = bot.capture.grab()
        with _MapHidden(bot):
            hit = hover_find(bot, (x, y), cv2.imread(str(folder / w["crop"])), radius=r,
                             step=24 if w.get("mark") else (40 if r == 200 else 50))  # stairs: ~30 px tall hover spot
        if hit is not None:  # the door's look, for a sprite template (find it by sight, not odometry)
            (folder / "doors").mkdir(parents=True, exist_ok=True)
            cv2.imwrite(str(folder / "doors" / f"{time.strftime('%m%d-%H%M%S')}_{hit[0]}_{hit[1]}.png"), view)
        walked_in = False
        if hit is None and w.get("mark"):
            # the expected label isn't there: the exit may read differently (Worldstone Keep Level 3 -> "Throne of
            # Destruction", 2026-11-26: a door like the stairs, the "Worldstone Keep Level" label never matched). Any
            # one-line tooltip close to the mark counts; its crop is kept for a template
            hit = _any_tooltip_near(bot, (x, y), folder, radius=r)
        if hit is None and w.get("mark") and (w["tries"] >= 2 or w.get("walk")):
            # an exit mark that never shows a label may be a walk-in passage (Worldstone Keep Level 3 -> the Throne
            # of Destruction, 2026-11-26): teleport onto the mark and see if the area changes
            log.info("warp %s: no label; teleporting onto the mark at (%d, %d)", w["crop"], x, y)
            hop(bot, odo, (x - CENTER[0]) / HOP_GAIN, (y - CENTER[1]) / HOP_GAIN)
            bot.sleep(2.0)
            walked_in = not here(bot)
            if walked_in:
                w["walk"] = True  # the learned route (a copy) teleports onto it next time
        if hit is None and not walked_in:
            log.info("warp %s: its label doesn't show around (%d, %d)", w["crop"], x, y)
            if w["tries"] >= 3:
                w["dest"] = "none"
            return False
        if hit is not None:
            x, y = hit
    else:
        walked_in = False
    x, y = int(np.clip(x, 60, 1220)), int(np.clip(y, 40, 560))
    if not walked_in:
        bot.click(x, y)
        bot.sleep(3.0)
    if here(bot) and not walked_in and w.get("reclick", True):
        # a closed door (the Lost City Trap Door) opens on the first click and is entered on the next:
        # hover again; a tooltip there now (it may read differently) gets one more click
        from .vision.tooltip import find_tooltip

        bot.input.move(x, y)
        bot.kill.sleep(0.25)
        box = find_tooltip(bot.capture.grab(), x, y, half_w=230, max_w=420)
        if box is not None:
            log.info("warp %s: still here; tooltip %d px wide now -> clicking again", w["crop"], box[2])
            bot.click(x, y)
            bot.sleep(3.0)
    if here(bot):
        log.info("warp %s: still here after clicking (%d, %d)", w["crop"], x, y)
        if w["tries"] >= 2:
            w["dest"] = "none"
        return False
    i = g.warps.index(w) if w in g.warps else "run"  # a copy (the learned route) keeps the graph as it is
    f = bot.capture.grab()
    x0, y0, ww, hh = AREA_REGION
    cv2.imwrite(str(folder / f"warps/dest_{i}.png"), f[y0 : y0 + hh, x0 : x0 + ww])
    cv2.imwrite(str(folder / f"warps/dest_{i}_view.jpg"), cv2.resize(f, None, fx=0.5, fy=0.5))
    w["dest"] = f"warps/dest_{i}.png"
    tmpl = Path(__file__).parent / "assets" / "templates" / f"area_{goal}.png"
    reached = None
    if tmpl.exists():  # the new area's automap may look different (Lost City red -> tunnels tan): try both
        for style in (STYLE["name"], "tan", "red"):
            use_style(style)
            if automap_shown(f) or automap_shown(f := bot.capture.grab()):
                break
        reached = any(area_is(fr, goal) for fr in (f, bot.capture.grab()))
        if not reached:  # automap maybe off: toggle once and look again
            bot.press("tab")
            bot.kill.sleep(0.5)
            reached = area_is(bot.capture.grab(), goal)
    w["level3" if goal == "durance_3" else "goal"] = reached
    log.info("warp %s leads somewhere else (%s: %s); saved %s", i, goal, reached, w["dest"])
    return True


def explore_game(bot, odo: AutomapOdometer, g: StopGraph, folder: Path, max_hops: int = 60,
                 save=lambda: None, here=None, goal: str = "durance_3", pre_scan=None, rescan: bool = False,
                 toward=None) -> str:
    """One game of stairs hunting from the waypoint. Returns why it stopped: "warp" (took an exit),
    "hops", "done" (no frontier left). BotError (fix lost, safety) propagates."""
    walker = Walker(bot, odo, g, folder, save, pre_scan=pre_scan)
    skipped: list = []
    # Exit marks show on the automap from thousands of px away (Tower Cellar 1, 2026-11-30: the Cellar 2 mark from the
    # arrival stop, 2,940 px off). Straight teleports at one stop on walls; retrying them burned the whole game. After a
    # failed approach, explore the frontier nearest the mark and retry only from a stop at least 300 px closer.
    blocked: dict[int, float] = {}  # warp index -> her distance to it when the approach failed
    walker.arrive()
    while walker.hops < max_hops:
        todo = [w for w in g.warps if w.get("dest") is None]
        toward_pt = None
        if todo:
            w = todo[0]
            i = g.warps.index(w)
            near = g.nearest(w["world"], within=1e9)
            closest = math.dist(g.stops[near]["pos"], w["world"]) if near is not None else math.inf
            if i in blocked and closest > blocked[i] - 300:
                toward_pt = w["world"]  # no closer stop yet: explore toward it
            else:
                walker.travel(near if i in blocked and near is not None else w["stop"])
                if w.get("precise") and not walker.go(w["world"], tol=250, max_hops=20):
                    blocked[i] = min(math.dist(odo.pos, w["world"]), closest)
                    log.info("warp %s: couldn't get near it (at %s, %d px off): exploring toward it", w["crop"],
                             odo.pos.round().tolist(), blocked[i])
                    if walker.hops >= max_hops:
                        break
                    continue
                if take_warp(bot, odo, g, w, folder, here=here, goal=goal):
                    save()
                    return "warp"
                continue
        targets = frontier(odo, g)
        if VOID["on"]:
            targets += [tuple(t) for t in void_targets(g)]
        if rescan:  # stops passed without a scan (struck, low life) are targets too
            targets += [s["pos"] for s in g.stops if scan_due(g, s["pos"])
                        and not any(math.dist(s["pos"], f) < 150 for f in g.failed + skipped)]
        if not targets and not VOID["on"] and len(g.stops) <= 3:
            # Indoors a character standing still reveals only her own tile (the waypoint): no walls on the canvas, so
            # no frontier, and every learner quit at arrival. That read as "GLaDOS draws no dungeon walls" for 3
            # days (11-27..29) until Stephen walked a few steps and the map drew (2026-11-30). Blind hops first.
            targets = [tuple(t) for t in void_targets(g)]
        if not targets:
            if toward_pt is not None:  # nothing left to explore toward it: one more straight try next round
                blocked.clear()
                continue
            return "done"
        if toward_pt is not None:
            target = min(targets, key=lambda t: math.dist(t, toward_pt) + 0.5 * math.dist(t, odo.pos))
        elif toward is None:
            target = min(targets, key=lambda t: math.dist(t, odo.pos))
        else:  # a hint ("northwest of the waypoint"): push out that way, nearest still matters
            u = np.asarray(toward, float) / max(math.hypot(*toward), 1e-6)
            target = min(targets, key=lambda t: math.dist(t, odo.pos) - 2.0 * float(np.dot(t, u)))
        log.info("frontier: %d targets; going to %s (%d px)", len(targets), [round(v) for v in target],
                 math.dist(target, odo.pos))
        hops0 = walker.hops
        near = g.nearest(target, within=1e9)
        if near is not None and math.dist(g.stops[near]["pos"], target) + 400 < math.dist(odo.pos, target):
            walker.travel(near)  # far target: along known stops first (straight teleports across a maze get stuck on walls)
        if not walker.go(target):
            g.failed.append([float(target[0]), float(target[1])])
        elif walker.hops == hops0:  # already there and still not scanned (pre_scan said no): not again this game
            skipped.append([float(target[0]), float(target[1])])
            if VOID["on"]:  # a void target in reach that never becomes a stop would be picked forever (2026-11-22)
                g.failed.append([float(target[0]), float(target[1])])
        save()
    return "hops"


# --- the learned route: waypoint -> Level 3 stairs (Stephen's trip, tools/record_route.py) ---------
# His recording (2026-10-29): the stairs view (route view 001) places on the search canvas at
# (5804, 631) world, resp 0.46 against every guess; he then clicked the stairs at (636, 251).
# Stop 79 of the search graph is 140 px away, so the graph already knows the way.
# He held the button, so one logged click stands for ~10 teleports per hold: the stand spot is where
# the second hold started. From there, one teleport toward his held cursor (984, 257) puts her on top
# of the dais, against the arch; (636, 251) then hovers "To The Durance of Hate Level 3" (found live
# 2026-10-29 by tools/replay_hold.py; the label is drawn below the cursor, on a box that touches dark
# scenery, hence vision.tooltip.find_label).
STAIRS = {"stand": (5804.0, 631.0), "hop": (344, -73), "click": (636, 251), "view": "views/001.jpg"}


def stairs_click(ref: np.ndarray, cur: np.ndarray, stairs: dict = STAIRS) -> tuple[int, int] | None:
    """Screen point of the stairs in `cur`, from the recorded stairs view `ref`; None if the views
    don't match (she isn't near the stand spot)."""
    d, resp = view_offset(ref, cur)
    if resp < GOOD_RESP or math.hypot(*d) > 400:
        return None
    return int(round(stairs["click"][0] - d[0])), int(round(stairs["click"][1] - d[1]))


def find_stairs(bot, around: tuple[int, int] = (640, 330), radius: int = 620, step: int = 48,
                folder: Path | None = None):
    """Hover outward from `around` (nearest first) until a long tooltip (a level exit) shows.
    Returns (screen point, tooltip crop) or None. The search tooltip scan used a 120 px grid,
    too coarse for the stairs' hover area."""
    from .vision.tooltip import find_tooltip

    ax, ay = around
    pts = [(x, y) for y in range(60, 560, step) for x in range(80, 1200, step)
           if math.hypot(x - ax, y - ay) <= radius]
    pts.sort(key=lambda p: math.hypot(p[0] - ax, p[1] - ay))
    hp0, mp0 = bot.hp or 100, bot.mp or 100
    try:
        for k, (x, y) in enumerate(pts):
            if k % 6 == 0:
                bot.check()
                if (bot.hp or 100) < hp0 - SCAN_ABORT[0] or (bot.mp or 100) < mp0 - SCAN_ABORT[1]:
                    log.info("stairs scan stopped: struck (HP %.0f%% MP %.0f%%)", bot.hp, bot.mp)
                    return None
            bot.input.move(x, y)
            bot.kill.sleep(0.08)
            f = bot.capture.grab()
            # anywhere in the play area: an exit's name is drawn over the exit, not above the cursor
            box = find_tooltip(f, 640, 590, above=560, half_w=640, max_w=420, min_w=WARP_MIN_W)
            if box is not None:
                bx, by, bw, bh = box
                log.info("stairs scan: long tooltip (%d px) at %s hovering (%d, %d) after %d hovers",
                         bw, (bx, by), x, y, k + 1)
                if folder is not None:
                    cv2.imwrite(str(folder / "stairs_hover.jpg"), f, [cv2.IMWRITE_JPEG_QUALITY, 90])
                return (x, y), f[by : by + bh, bx : bx + bw].copy()
        log.info("stairs scan: no long tooltip in %d hovers", len(pts))
        return None
    finally:
        bot.input.move(1270, 590)


def level_now(bot) -> int | None:
    """2 or 3 from the area name; opens the automap if it's closed (a new level has too few lines
    for ensure_automap to tell)."""
    lvl = durance_level(bot.capture.grab())
    if lvl is None:
        bot.press("tab")
        bot.kill.sleep(0.4)
        lvl = durance_level(bot.capture.grab())
    return lvl


def hover_label(bot, x: int, y: int, settle: float = 0.15):
    """Park the cursor, then hover (x, y): the long label that shows up, or None."""
    from .vision.tooltip import find_label

    bot.input.move(1270, 590)
    bot.kill.sleep(settle)
    before = bot.capture.grab()
    bot.input.move(x, y)
    bot.kill.sleep(settle)
    after = bot.capture.grab()
    return find_label(before, after, min_w=WARP_MIN_W), before, after


def to_level3(bot, odo: AutomapOdometer, g: StopGraph, ref: np.ndarray, folder: Path,
              stairs: dict = STAIRS, tries: int = 3) -> None:
    """From the waypoint: follow the stop graph to the stand spot, one teleport onto the dais, hover
    the arch for its "Level 3" label (a few spots around if it doesn't show), click.
    Raises BotError if Level 3 doesn't show."""
    from .controller import BotError
    from .nav import hop

    walker = Walker(bot, odo, g, folder, scan=False)
    goal = g.nearest(stairs["stand"], within=400)
    if goal is not None and not walker.travel(goal):
        log.info("stairs: graph path broke at stop %d; heading straight there", walker.cur)
    cx, cy = stairs["click"]
    spots = [(cx, cy)] + [(cx + dx, cy + dy) for dy in (-40, 0, 40) for dx in (-60, 0, 60) if dx or dy]
    for attempt in range(tries):
        walker.go(stairs["stand"], tol=120, max_hops=8)
        hop(bot, odo, *stairs["hop"])
        target = None
        for x, y in spots:
            box, _, after = hover_label(bot, x, y)
            if box is not None:
                target = (x, y)
                log.info("stairs: label %s hovering (%d, %d)", box, x, y)
                break
        if target is None:
            log.info("stairs: no label around (%d, %d) from %s (try %d); clicking blind",
                     cx, cy, odo.pos.round().tolist(), attempt + 1)
            bot.frame = after
            bot.save_failure("stairs_no_label")
            target = (cx, cy)
        bot.click(*target)
        bot.sleep(2.5)
        if level_now(bot) == 3:
            log.info("on Durance of Hate Level 3")
            return
    bot.save_failure("stairs_missed")
    raise BotError("Level 3 stairs: still on Level 2")
