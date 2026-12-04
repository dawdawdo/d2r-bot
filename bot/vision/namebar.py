"""The hovered monster's name bar (top centre): a box with the name, red as far as its life goes,
the monster type ("Demon") underneath. While casting, the cursor sits on the target, so the bar says
what's under the target and how much life it has left (Stephen's Meph kill, 2026-10-30 views 100-148).
"""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

TEMPLATES = Path(__file__).resolve().parent.parent / "assets" / "templates"
BAR = (520, 12, 240, 32)  # x, y, w, h full-res: the name box (Mephisto's: x 585-697, y ~18-38)
CENTER_X = 640  # the box is centred here
_T: dict = {}


def _red(strip: np.ndarray) -> np.ndarray:
    s = strip.astype(np.int16)
    b, g, r = s[..., 0], s[..., 1], s[..., 2]
    return (r > 60) & (r > 2 * g) & (r > 2 * b)


def _text(strip: np.ndarray) -> np.ndarray:
    """The name's letters: bright and unsaturated (cream on red or on the dark rest of the box)."""
    return (strip.min(axis=2) > 115).astype(np.float32)


def name_bar(frame: np.ndarray) -> dict | None:
    """{'life': 0..1, 'mephisto': bool} if a name bar shows, else None. Mephisto's name over an
    empty box = life 0: he's dying (the 2026-11-01 21:23 kill: name, no red, soul rising)."""
    x, y, w, h = BAR
    strip = frame[y : y + h, x : x + w]
    red = _red(strip)
    if red.mean() < 0.05:
        if is_mephisto(frame):
            return {"life": 0.0, "mephisto": True, "andariel": False}
        if is_named(frame, "andariel"):
            return {"life": 0.0, "mephisto": False, "andariel": True}
        if is_named(frame, "countess"):  # name_countess.png: her live bar, Tower Cellar 5 2026-11-30 20:31
            return {"life": 0.0, "mephisto": False, "andariel": False, "countess": True}
        return None  # no box (or another monster at 0 life)
    cols = np.nonzero(red.mean(axis=0) > 0.3)[0]
    if not len(cols):
        return None
    left, right = x + cols[0], x + cols[-1]
    width = max(2 * (CENTER_X - left), 1)
    life = float(np.clip((right - left + 1) / width, 0, 1))
    return {"life": life, "mephisto": is_mephisto(frame), "andariel": is_named(frame, "andariel")}


def is_named(frame: np.ndarray, key: str, thresh: float = 0.6) -> bool:
    """The bar's name is templates/name_<key>.png (name_andariel.png: cut from a live bar, 2026-11-22)."""
    if key not in _T:
        _T[key] = _text(cv2.imread(str(TEMPLATES / f"name_{key}.png")))
    x, y, w, h = BAR
    txt = _text(frame[y : y + h, x : x + w])
    t = _T[key]
    if txt.sum() < 0.5 * t.sum():
        return False
    return float(cv2.matchTemplate(txt, t, cv2.TM_CCORR_NORMED).max()) >= thresh


def is_mephisto(frame: np.ndarray, thresh: float = 0.6) -> bool:
    if "meph" not in _T:
        t = cv2.imread(str(TEMPLATES / "name_mephisto.png"))
        _T["meph"] = _text(t)
    x, y, w, h = BAR
    txt = _text(frame[y : y + h, x : x + w])
    t = _T["meph"]
    if txt.sum() < 0.5 * t.sum():
        return False
    return float(cv2.matchTemplate(txt, t, cv2.TM_CCORR_NORMED).max()) >= thresh


GOLD = ((15, 60, 120), (28, 255, 255))  # HSV: unique (gold) monster names; champions are blue, the rest cream


def gold_name(frame: np.ndarray) -> bool:
    """The bar's name is gold = a unique / super unique monster (the Countess: no template of her bar yet). Gold
    pixels inside the red box, spread like text across it: a torch flame behind a Ghost's bar (Tower Cellar 5
    2026-11-30) made a 118-px gold blob ~20 px wide in one corner."""
    x, y, w, h = BAR
    strip = frame[y : y + h, x : x + w]
    cols = np.nonzero(_red(strip).mean(axis=0) > 0.3)[0]
    if not len(cols):
        return False
    # the whole name box (red = life left, from its left edge): centred on CENTER_X (19:45: at 28 % life the red part
    # no longer covered the name and the check said "not her")
    left = cols[0]
    right = min(w - 1, 2 * (CENTER_X - x) - left)
    if right - left < 40:  # no box centred on the bar's middle (red from something else)
        return False
    box = strip[:, left : right + 1]
    hsv = cv2.cvtColor(box, cv2.COLOR_BGR2HSV)
    lo, hi = GOLD
    g = cv2.inRange(hsv, np.array(lo), np.array(hi)) > 0
    gc = np.nonzero(g.any(axis=0))[0]
    return len(gc) >= 30 and int(gc[-1] - gc[0]) >= 60
