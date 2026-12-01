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
