"""bot/countess: the whole-screen pass for the stairs label (12-07: a second Tower Cellar 3 layout failed 9 of 9 with its
stairs on screen; the label never showed by the hovered point)."""
import numpy as np

from bot import countess as C

STAIRS = (480, 220, 530, 280)   # the hover box that draws the label
DRAWN = (300, 90)               # where the label is drawn: far from any point in that box


class _Bot:
    def __init__(self):
        self.cfg = {"game": {}}
        self.cur = (0, 0)
        self.moves = []
        self.label = C.cellar_label()
        bot = self

        class Inp:
            def move(self, x, y):
                bot.cur = (x, y)
                bot.moves.append((x, y))

        class Cap:
            def grab(self):
                f = np.full((720, 1280, 3), 20, np.uint8)
                x, y = bot.cur
                if STAIRS[0] <= x <= STAIRS[2] and STAIRS[1] <= y <= STAIRS[3]:
                    lh, lw = bot.label.shape[:2]
                    f[DRAWN[1] - lh // 2:DRAWN[1] - lh // 2 + lh, DRAWN[0] - lw // 2:DRAWN[0] - lw // 2 + lw] = bot.label
                return f

        class Kill:
            def sleep(self, s): pass

        self.input, self.capture, self.kill = Inp(), Cap(), Kill()

    def check(self): pass


def test_label_anywhere_finds_it_wherever_drawn():
    b = _Bot()
    assert C.label_anywhere(b.capture.grab(), b.label) is None
    b.cur = (500, 250)
    at = C.label_anywhere(b.capture.grab(), b.label)
    assert at is not None and np.hypot(at[0] - DRAWN[0], at[1] - DRAWN[1]) <= 2


def test_the_near_cursor_match_misses_this_layout():
    b = _Bot()
    b.cur = (500, 250)
    assert not __import__("bot.durance", fromlist=["label_near"]).label_near(b.capture.grab(), 500, 250, b.label)


def test_whole_screen_pass_returns_a_point_on_the_stairs():
    b = _Bot()
    q = C.find_label_anywhere(b)
    assert q is not None and STAIRS[0] <= q[0] <= STAIRS[2] and STAIRS[1] <= q[1] <= STAIRS[3]


def test_whole_screen_pass_without_stairs_gives_none():
    b = _Bot()
    b.capture.grab = lambda: np.full((720, 1280, 3), 20, np.uint8)
    assert C.find_label_anywhere(b) is None and len(b.moves) > 300


def test_take_stairs_falls_back_to_the_whole_screen_and_clicks_it(monkeypatch):
    clicks, saved = [], []

    class B:
        cfg = {"game": {}, "hotkeys": {"skills": {"teleport": "f1"}}}
        def click(self, x, y, *a, **k): clicks.append((x, y))
        def save_failure(self, name): saved.append(name)
        def press(self, k): pass
        def sleep(self, s): pass

    monkeypatch.setattr(C, "hide_automap", lambda b: None)
    monkeypatch.setattr(C, "find_label", lambda *a, **k: None)
    monkeypatch.setattr(C, "_closer_by_mark", lambda *a, **k: None)
    monkeypatch.setattr(C, "learn_stop", lambda *a, **k: None)
    monkeypatch.setattr(C, "find_label_anywhere", lambda b: (560, 250))  # within CLOSE of CENTER: click, no teleport
    monkeypatch.setattr(C, "_left", lambda b, here, wait: True)
    C.take_stairs(B(), (193, 156), "tower_cellar_3", radius=200, mark=(321, 316))
    assert clicks == [(560, 250)] and saved == ["countess_label_anywhere_tower_cellar_3"]
