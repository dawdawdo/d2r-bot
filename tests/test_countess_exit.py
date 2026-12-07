"""bot/countess.go_to_exit: a dead-reckoned arrival on the exit mark (not showing) gets one hop back to read it
(12-06 night: 13 of ~31 carried arrivals found no stairs label; read ones almost always did)."""
import numpy as np

from bot import countess as C
from bot import durance
from bot.nav import CENTER, HOP_GAIN


class _Bot:
    def __init__(self, gain=1.0, wall_x=None):
        self.pos = np.zeros(2)
        self.gain, self.wall_x = gain, wall_x  # hops land gain x commanded; nothing east of wall_x is floor
        self.cfg = {"game": {}}
        self.n = 0
        bot = self

        class Cap:
            def grab(self):
                return np.full((720, 1280, 3), 40 * (bot.n % 2), np.uint8)  # every click changes the view

        self.capture = Cap()

    def click(self, x, y, button="left", hover=0):
        new = self.pos + np.array([x - CENTER[0], y - CENTER[1]], float) * HOP_GAIN * self.gain
        if self.wall_x is not None and new[0] > self.wall_x:
            return  # a wall: the view doesn't change
        self.n += 1
        self.pos = new

    def sleep(self, s): pass
    def observe(self): return "in_game"


def _run(monkeypatch, flaky, good=None, bot=None):
    bot, mark, calls, got = bot or _Bot(), np.array([900.0, 0.0]), {"n": 0}, {}

    def exit_view(b):
        calls["n"] += 1
        off = mark - b.pos
        hidden = np.hypot(*off) < 150 or calls["n"] in flaky  # under her marker, or washed out this read
        return None, ([] if hidden else [off])

    monkeypatch.setattr(C, "exit_view", exit_view)
    monkeypatch.setattr(C, "ensure_area_template", lambda b, here: None)
    monkeypatch.setattr(C, "stairs_offset", lambda cfg, here: (0.0, 0.0))
    monkeypatch.setattr(C, "good_stop", lambda cfg, here: None if good is None else np.array(good, float))
    monkeypatch.setattr(C, "take_stairs", lambda b, around, here, radius, step, mark=None: got.update(mark=mark))
    monkeypatch.setattr(durance, "use_style", lambda s: None)
    C.go_to_exit(bot, "tower_cellar_1")
    got["off"] = mark - bot.pos  # the mark's offset from her where she stopped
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


# --- the learned stop (12-07: Tower Cellar 3's misses stood 88-208 px off where its label always shows) ---------------

def test_a_learned_stop_is_where_she_stops(monkeypatch):
    got = _run(monkeypatch, flaky=set(), good=(300, -30))
    assert got["mark"] is not None and np.hypot(*(got["off"] - (300, -30))) <= C.GOOD_R


def test_a_read_stop_off_the_learned_one_hops_there(monkeypatch, caplog):
    import logging

    caplog.set_level(logging.INFO, logger="bot.countess")
    got = _run(monkeypatch, flaky=set(), good=(300, -30), bot=_Bot(gain=0.6))  # every hop lands well short
    assert any("off the stop" in r.getMessage() for r in caplog.records)
    assert got["mark"] is not None and np.hypot(*(got["off"] - (300, -30))) <= C.GOOD_R


def test_a_learned_stop_it_cant_reach_still_hovers_from_the_read_stop(monkeypatch, caplog):
    import logging

    caplog.set_level(logging.INFO, logger="bot.countess")
    got = _run(monkeypatch, flaky=set(), good=(300, -30), bot=_Bot(wall_x=500))
    fixes = [r for r in caplog.records if "off the stop" in r.getMessage()]
    assert len(fixes) == C.GOOD_FIXES and got["mark"] is not None


def test_stops_are_learned_and_their_medoid_is_the_stop(monkeypatch, tmp_path):
    f = tmp_path / "countess_stairs.json"
    monkeypatch.setattr(C, "_stairs_file", lambda cfg: f)
    assert C.good_stop({}, "tower_cellar_3") is None
    for off in [(-321, -28), (-319, -30), (-260, -93), (-322, -29), (-320, -31)]:
        C.learn_stop({}, "tower_cellar_3", off)
    assert C.good_stop({}, "tower_cellar_3").tolist() == [-321, -28] or \
        np.hypot(*(C.good_stop({}, "tower_cellar_3") - (-320, -30))) < 3
    C.learn_stairs({}, "tower_cellar_3", (300, 300), (180, 175))  # the label offset keeps the stops
    import json

    e = json.loads(f.read_text())["tower_cellar_3"]
    assert len(e["stops"]) == 5 and e["n"] == 1
    for i in range(30):
        C.learn_stop({}, "tower_cellar_3", (i, i))
    assert len(json.loads(f.read_text())["tower_cellar_3"]["stops"]) == C.STOPS_KEEP
