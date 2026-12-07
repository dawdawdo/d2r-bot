"""bot/countess.go_to_exit: a dead-reckoned arrival on the exit mark (not showing) gets one hop back to read it
(12-06 night: 13 of ~31 carried arrivals found no stairs label; read ones almost always did)."""
import numpy as np

from bot import countess as C
from bot import durance
from bot.nav import CENTER, HOP_GAIN


class _Bot:
    def __init__(self):
        self.pos = np.zeros(2)
        self.cfg = {"game": {}}
        self.n = 0
        bot = self

        class Cap:
            def grab(self):
                return np.full((720, 1280, 3), 40 * (bot.n % 2), np.uint8)  # every click changes the view

        self.capture = Cap()

    def click(self, x, y, button="left", hover=0):
        self.n += 1
        self.pos = self.pos + np.array([x - CENTER[0], y - CENTER[1]], float) * HOP_GAIN

    def sleep(self, s): pass
    def observe(self): return "in_game"


def _run(monkeypatch, flaky):
    bot, mark, calls, got = _Bot(), np.array([900.0, 0.0]), {"n": 0}, {}

    def exit_view(b):
        calls["n"] += 1
        off = mark - b.pos
        hidden = np.hypot(*off) < 150 or calls["n"] in flaky  # under her marker, or washed out this read
        return None, ([] if hidden else [off])

    monkeypatch.setattr(C, "exit_view", exit_view)
    monkeypatch.setattr(C, "ensure_area_template", lambda b, here: None)
    monkeypatch.setattr(C, "stairs_offset", lambda cfg, here: (0.0, 0.0))
    monkeypatch.setattr(C, "take_stairs", lambda b, around, here, radius, step, mark=None: got.update(mark=mark))
    monkeypatch.setattr(durance, "use_style", lambda s: None)
    C.go_to_exit(bot, "tower_cellar_1")
    return got


def test_carried_arrival_hops_back_and_reads_the_mark(monkeypatch, caplog):
    import logging

    caplog.set_level(logging.INFO, logger="bot.countess")
    got = _run(monkeypatch, flaky={2, 3, 4, 5})
    assert got["mark"] is not None  # a read stop: the stairs label is hovered from the mark
    assert any("a hop back to read it" in r.getMessage() for r in caplog.records)


def test_read_arrival_needs_no_hop_back(monkeypatch, caplog):
    import logging

    caplog.set_level(logging.INFO, logger="bot.countess")
    got = _run(monkeypatch, flaky=set())
    assert got["mark"] is not None
    assert not any("a hop back" in r.getMessage() for r in caplog.records)


def test_mark_never_readable_again_falls_back_to_the_carried_stop(monkeypatch):
    got = _run(monkeypatch, flaky=set(range(2, 99)))
    assert got["mark"] is None
