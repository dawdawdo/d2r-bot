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
