"""Smoked on Nightmare Andariel (2026-12-03): the task plays Smoked on Nightmare; Blizzaga never gets a non-Hell game."""
import pytest

from bot.config import apply_profile, load_config, task_character
from bot.controller import BotError
from bot.tasks import get_tasks
from bot.tasks.andariel import Andariel, AndarielNM


class MenuBot:
    def __init__(self, cfg):
        self.cfg = cfg
        self.clicked = []

    def wait_for(self, states, timeout):
        return "main_menu"

    def click_ui(self, name):
        self.clicked.append(name)


def test_nightmare_refused_for_blizzaga():
    from bot.lifecycle import create_game

    bot = MenuBot(load_config())
    with pytest.raises(BotError):
        create_game(bot, "nightmare")
    assert bot.clicked == []  # not even Play


def test_nmandy_plays_smoked_on_nightmare():
    cfg = load_config()
    assert task_character(cfg, ["nmandy"]) == "Smoked"
    apply_profile(cfg, "Smoked")
    assert cfg["game"]["difficulty"] == "nightmare" and cfg["game"]["route"] == "smoked_nightmare"
    assert cfg["hotkeys"]["skills"]["teleport"] == "s"
    (t,) = get_tasks(["nmandy"], cfg)
    assert isinstance(t, AndarielNM) and t.fight_cls == "HammerFight" and t.section == "nmandy"


def test_nmandy_ready_reads_smokeds_route(tmp_path, monkeypatch):
    from bot.tasks import andariel

    cfg = load_config()
    seen = []
    monkeypatch.setattr(andariel, "level_exit", lambda c, f: seen.append(c["game"]["route"]) or True)
    assert AndarielNM.ready(cfg) and Andariel.ready(cfg)
    assert seen[:2] == ["smoked_nightmare", "smoked_nightmare"] and seen[2:] == ["blizzaga_hell", "blizzaga_hell"]
    assert cfg["game"]["character"] == "Blizzaga"  # ready() left the caller's config alone


def test_hammer_fight_class_exists():
    from bot import andy

    assert issubclass(andy.HammerFight, andy.AndyFight)


class BurstBot:
    """Just enough of a Controller for HammerFight.burst_on_her: each cast shows the next name-bar reading."""

    def __init__(self, reads):
        from bot.config import apply_profile, load_config

        self.cfg = apply_profile(load_config(), "Smoked")
        self.reads, self.frame, self.hp, self.mp, self.t = list(reads), None, 100, 100, 0.0
        self.clicks = []

        class Input:
            def key_down(s, k): pass
            def key_up(s, k): pass
            def move(s, x, y): pass

        self.input = Input()

    def clock(self):
        return self.t

    def observe(self):
        self.frame = self.reads.pop(0) if self.reads else None

    def click(self, x, y, button="left", hover=0.08):
        self.clicks.append((x, y))

    def sleep(self, s, tick=0.1):
        self.t += s

    def press(self, k): pass


def _burst(monkeypatch, reads):
    from bot import andy

    monkeypatch.setattr(andy, "name_bar", lambda f: f)  # a "frame" here is the name-bar reading itself
    bot = BurstBot(reads)
    f = andy.HammerFight.__new__(andy.HammerFight)
    f.bot, f.say, f.sk = bot, lambda m: None, bot.cfg["hotkeys"]["skills"]
    f.last, f.life, f.her_at, f.since_her, f.seen_dead = (900, 200), 1.0, 0.0, 0, False
    n, dead = f.burst_on_her(0.0)
    return f, bot, n, dead


def test_burst_on_her_stops_on_empty_bar(monkeypatch):
    her = lambda life: {"life": life, "andariel": True}
    f, bot, n, dead = _burst(monkeypatch, [her(1.0), her(0.6), her(0.2), her(0.0), her(0.0)])
    assert dead and f.seen_dead and f.life == 0.0 and n == 3
    assert set(bot.clicks) == {(900, 200)}  # every cast aimed at her, so her bar is what shows


def test_burst_on_her_gives_up_when_she_leaves_the_cursor(monkeypatch):
    her = lambda life: {"life": life, "andariel": True}
    f, bot, n, dead = _burst(monkeypatch, [her(0.9), her(0.5), None, None, None, her(0.4)])
    assert not dead and f.life == 0.5 and n == 4  # the last life read is kept for the "lost low = dead" rule
