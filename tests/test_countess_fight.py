"""The Countess fight's early look for her drop (2026-12-01: fights ran the whole clock after she died out of view)."""
import numpy as np
import pytest

from bot import countess


def _fight(streak: int):
    f = countess.CountessFight.__new__(countess.CountessFight)  # no bot: only toward_throne's bookkeeping runs
    f.say = lambda *a: None
    f.her_world = np.zeros(2)
    f.offset = np.zeros(2)
    f.empty_streak = streak
    f.calls = []
    f.back_to_her = lambda: f.calls.append("back")
    f.hop = lambda dx, dy: f.calls.append("hop")
    f.path = []
    f.threat = None
    return f


def test_a_rune_at_her_spot_after_empty_sweeps_ends_the_fight():
    f = _fight(countess.LOOK_AFTER)
    f.loot = lambda: ["rune", "gem"]
    with pytest.raises(countess.DiedOutOfView) as e:
        f.toward_throne()
    assert e.value.picked == ["rune", "gem"]
    assert f.calls == ["back"]


def test_no_rune_keeps_fighting_and_waits_before_looking_again():
    f = _fight(countess.LOOK_AFTER)
    f.loot = lambda: ["gem"]
    f.toward_throne()  # looked: nothing of hers
    assert f.picked_early == ["gem"] and f.empty_streak == 0
    f.empty_streak = countess.LOOK_AFTER
    f.toward_throne()  # within LOOK_EVERY: no second look, a search hop instead
    assert f.calls == ["back", "hop"]
    assert f.picked_early == ["gem"]


def test_too_few_empty_sweeps_do_not_look():
    f = _fight(countess.LOOK_AFTER - 1)
    f.loot = lambda: pytest.fail("looked too soon")
    f.toward_throne()
    assert f.calls == ["hop"]


def test_nothing_at_her_spot_walks_a_ring_round_it_instead_of_back_and_forth():
    f = _fight(0)  # no look due: only the search step
    f.her_world = np.array([-200.0, -80.0])
    f.offset = f.her_world.copy()  # standing on her last spot, nothing in view
    f.looked_at = 1e18

    def hop(dx, dy):
        f.offset = f.offset + np.array([dx, dy]) * 1.17  # as AndyFight.hop counts it
        f.calls.append((round(dx), round(dy)))
    f.hop = hop
    visited = []
    for _ in range(12):
        f.toward_throne()
        visited.append(f.offset - f.her_world)
    # never back onto her spot (19:26 runs: spot -> stale minion point -> spot ... for 2+ minutes)
    assert min(float(np.hypot(*v)) for v in visited) > 200
    # each stop is a new ring point: about one hop apart, all of the first 6 different
    stops = {tuple(np.round(v / 50)) for v in visited}
    assert len(stops) >= 6
    assert f.ring_i >= 6  # on to the wider ring


def test_seeing_her_again_restarts_the_ring_from_her_new_spot():
    f = _fight(0)
    f.ring_i = 4
    f.offset = np.zeros(2)
    f.her_world = np.zeros(2)
    f.spot_learned = True
    from bot.andy import AndyFight
    orig = AndyFight.find
    AndyFight.find = lambda self: ((700, 300), 0.8, True)
    try:
        f.find()
    finally:
        AndyFight.find = orig
    assert f.ring_i == -1
    assert f.her_world.tolist() == [700 - countess.CENTER[0], 300 - countess.CENTER[1]]


def test_a_rune_label_anywhere_on_screen_mid_search_is_picked_and_ends_the_fight():
    f = _fight(1)  # one empty sweep: no look at her spot due yet
    f.last = (300, 200)
    f.rune_in_view = lambda: True
    f.loot = lambda: (f.calls.append(("loot", f.last)), ["rune"])[1]
    with pytest.raises(countess.DiedOutOfView):
        f.toward_throne()
    assert f.calls == [("loot", None)]  # picked where it shows, not after a hop to her old screen point


def test_a_rune_label_that_wont_pick_up_does_not_stop_every_sweep():
    f = _fight(1)
    f.rune_in_view = lambda: True
    f.loot = lambda: (f.calls.append("loot"), [])[1]
    f.toward_throne()
    f.toward_throne()  # within RUNE_LOOK_EVERY: the search goes on
    assert f.calls == ["loot", "hop"]


class _StairsBot:
    """Just enough of a Controller for take_stairs' click-and-wait part."""
    def __init__(self, leave_after_clicks: int):
        self.t, self.clicks, self.leave_after = 0.0, [], leave_after_clicks
        self.cfg = {"hotkeys": {"skills": {"teleport": "f3"}}}
        self.kill = type("K", (), {"sleep": lambda _s, d: self._tick(d)})()

    def _tick(self, d):
        self.t += d

    def clock(self):
        return self.t

    def sleep(self, d):
        self.t += d

    def press(self, k):
        pass

    def click(self, x, y, button="left", hover=None):
        if button == "left":
            self.clicks.append((x, y))

    def observe(self):
        return "play"

    def save_failure(self, name):
        self.failed = name


def _stairs(monkeypatch, bot):
    monkeypatch.setattr(countess, "hide_automap", lambda b: None)
    monkeypatch.setattr(countess, "find_label", lambda b, around, r, s: (700, 300))
    monkeypatch.setattr(countess, "area_now", lambda b, opts: "elsewhere" if len(bot.clicks) >= bot.leave_after else opts[0])
    monkeypatch.setattr("bot.nav.frame_lag", lambda b: 0.0)


def test_stairs_click_that_doesnt_leave_gets_a_second_click(monkeypatch):
    bot = _StairsBot(leave_after_clicks=2)
    _stairs(monkeypatch, bot)
    countess.take_stairs(bot, (700, 300), "tower_cellar_1", closer=False)
    assert len(bot.clicks) == 2
    assert bot.t < 4.0 + 10  # the first wait is short (every stairs taken on 12-01 left within 2.7 s)


def test_stairs_still_stuck_after_the_second_click_fails(monkeypatch):
    bot = _StairsBot(leave_after_clicks=99)
    _stairs(monkeypatch, bot)
    with pytest.raises(countess.BotError):
        countess.take_stairs(bot, (700, 300), "tower_cellar_1", closer=False)
    assert len(bot.clicks) == 2 and bot.failed == "countess_stairs_stuck_tower_cellar_1"


def test_no_stairs_label_from_afar_teleports_toward_the_mark_and_looks_again(monkeypatch):
    bot = _StairsBot(leave_after_clicks=1)
    _stairs(monkeypatch, bot)
    monkeypatch.setattr(countess, "find_label", lambda b, around, r, s: None)  # hidden from where she stands
    seen = {}
    monkeypatch.setattr(countess, "_closer_by_mark", lambda b, here, mark, label: seen.update(mark=mark, label=label) or (650, 340))
    monkeypatch.setattr(countess, "learn_stairs", lambda *a: pytest.fail("learned from a mark read before the teleport"))
    countess.take_stairs(bot, (775, 91), "tower_cellar_1", mark=(912, 254))
    assert seen == {"mark": (912, 254), "label": (775, 91)}
    assert bot.clicks == [(650, 340)]


def test_no_stairs_label_even_near_the_mark_still_fails(monkeypatch):
    bot = _StairsBot(leave_after_clicks=1)
    _stairs(monkeypatch, bot)
    monkeypatch.setattr(countess, "find_label", lambda b, around, r, s: None)
    monkeypatch.setattr(countess, "_closer_by_mark", lambda *a: None)
    with pytest.raises(countess.BotError, match="no Tower Cellar label"):
        countess.take_stairs(bot, (775, 91), "tower_cellar_1", mark=(912, 254))
    assert bot.failed == "countess_no_stairs_tower_cellar_1"
