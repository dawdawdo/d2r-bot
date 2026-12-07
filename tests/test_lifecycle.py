"""Lifecycle logic against a simulated game that reacts to clicks/keys."""
import numpy as np
import pytest

from bot.config import load_config
from bot.controller import BotError, Controller
from bot.io import Input
from bot.io.fake import FakeCapture, FakeWindow
from bot.killswitch import KillSwitch, KillSwitchTripped
from bot.lifecycle import create_game, ensure_main_menu, save_and_exit


class SimGame(Input):
    """Fake game: is both the Input sink and the classifier."""

    def __init__(self, ui, state="main_menu", load_frames=2):
        self.ui = {tuple(v): k for k, v in ui.items()}
        self.state = state
        self.pending: list[str] = []
        self.load_frames = load_frames
        self.log: list[str] = []
        self.difficulty = None

    def classify(self, frame):
        if self.pending:
            return self.pending.pop(0)
        return self.state

    def _goto(self, state):
        self.pending = ["loading"] * self.load_frames
        self.state = state

    def click(self, x, y, button="left", hover=0.08):
        name = self.ui.get((x, y), f"({x},{y})")
        self.log.append(name)
        if self.state == "main_menu" and name == "play":
            self.state = "difficulty"
        elif self.state == "difficulty" and name.startswith("difficulty_"):
            self.difficulty = name.split("_", 1)[1]
            self._goto("in_game")
        elif self.state == "esc_menu" and name == "save_and_exit":
            self._goto("main_menu")

    def key_down(self, key):
        self.log.append(f"key:{key}")
        if key == "esc" and self.state == "in_game":
            self.state = "esc_menu"

    def key_up(self, key):
        pass

    def move(self, x, y):
        pass

    def release_all(self):
        pass


@pytest.fixture(autouse=True)
def no_character_guard(monkeypatch):
    # covered in test_character_guard.py; the fake game has no character list
    monkeypatch.setattr("bot.lifecycle.select_character", lambda bot: None)
    monkeypatch.setattr("bot.lifecycle.check_character", lambda bot: None)


@pytest.fixture
def cfg(tmp_path):
    c = load_config()
    c["paths"]["failures"] = tmp_path / "failures"
    return c


def _difficulty_frame():
    import cv2

    from bot.config import ROOT

    return cv2.imread(str(ROOT / "fixtures" / "labeled" / "difficulty" / "difficulty_20261025-154418.png"))


def make_bot(cfg, game, window=None, kill=None, clock=None, frame=None):
    kw = {"clock": clock} if clock else {}
    frame = _difficulty_frame() if frame is None else frame  # the Hell button check looks at it
    bot = Controller(window or FakeWindow(), FakeCapture([frame]),
                     game, game, kill or KillSwitch(), cfg, **kw)
    bot.poll = 0
    return bot


def test_full_cycle_twenty_times(cfg):
    game = SimGame(cfg["ui"])
    bot = make_bot(cfg, game)
    for _ in range(20):
        create_game(bot, "hell")
        assert game.state == "in_game" and game.difficulty == "hell"
        save_and_exit(bot)
        assert game.state == "main_menu"
    assert game.log[:2] == ["play", "difficulty_hell"]


@pytest.mark.parametrize("start", ["in_game", "esc_menu", "main_menu", "difficulty"])
def test_ensure_main_menu_recovers(cfg, start):
    game = SimGame(cfg["ui"], state=start)
    bot = make_bot(cfg, game)

    def key_down(key, _orig=game.key_down):
        _orig(key)
        if key == "esc" and game.state == "difficulty":
            game.state = "main_menu"

    game.key_down = key_down
    ensure_main_menu(bot)
    assert game.state == "main_menu"


def hp_frame(cfg, pct):
    f = np.zeros((720, 1280, 3), np.uint8)
    x, y, w, h = cfg["vision"]["orbs"]["hp"]["region"]
    fill = round(h * pct / 100)
    if fill:
        f[y + h - fill : y + h, x : x + w] = (20, 20, 200)
    mx, my, mw, mh = cfg["vision"]["orbs"]["mp"]["region"]
    f[my : my + mh, mx : mx + mw] = (200, 60, 20)  # full mana
    by0, by1 = cfg["vision"]["belt"]["y"]
    for bx in cfg["vision"]["belt"]["x"][1:]:  # slot 1 empty, 2-4 hold (purple) potions
        f[by0:by1, bx - 12 : bx + 12] = (200, 40, 160)
    return f


def test_guardian_es_broken(cfg):
    from bot import controller as C

    f = hp_frame(cfg, 70)
    mx, my, mw, mh = cfg["vision"]["orbs"]["mp"]["region"]
    f[my : my + mh, mx : mx + mw] = 0  # mana empty
    game = SimGame(cfg["ui"], state="in_game")
    bot = Controller(FakeWindow(), FakeCapture([f]), game, game, KillSwitch(), cfg)
    bot.guard(True)
    bot.observe()  # first: drink a rejuv (belt slots 2-4 hold potions)
    assert "key:2" in game.log
    with pytest.raises(C.Chicken, match="energy shield"):
        bot.observe()  # still broken within the potion cooldown -> chicken


def test_guardian_es_broken_empty_belt(cfg):
    from bot import controller as C

    f = hp_frame(cfg, 70)
    mx, my, mw, mh = cfg["vision"]["orbs"]["mp"]["region"]
    f[my : my + mh, mx : mx + mw] = 0
    by0, by1 = cfg["vision"]["belt"]["y"]
    f[by0:by1, :] = 0  # nothing to drink
    game = SimGame(cfg["ui"], state="in_game")
    bot = Controller(FakeWindow(), FakeCapture([f]), game, game, KillSwitch(), cfg)
    bot.guard(True)
    with pytest.raises(C.Chicken, match="energy shield"):
        bot.observe()


@pytest.mark.parametrize("pct,exc,potions", [(90, None, 0), (55, None, 1), (40, "Chicken", 1), (0, "Died", 0)])
def test_guardian(cfg, pct, exc, potions):
    from bot import controller as C

    game = SimGame(cfg["ui"], state="in_game")
    bot = Controller(FakeWindow(), FakeCapture([hp_frame(cfg, pct)]), game, game, KillSwitch(), cfg)
    bot.guard(True)
    if exc:
        with pytest.raises(getattr(C, exc)):
            bot.observe()
    else:
        bot.observe()
    assert sum(1 for e in game.log if e in ("key:1", "key:2", "key:3", "key:4")) == potions
    assert "key:1" not in game.log  # empty slot is skipped
    bot.guard(False)
    bot.observe()  # never raises when not guarding


def test_guardian_no_potions_chickens_instead_of_drinking(cfg):
    from bot import controller as C

    game = SimGame(cfg["ui"], state="in_game")
    bot = Controller(FakeWindow(), FakeCapture([hp_frame(cfg, 60)]), game, game, KillSwitch(), cfg)
    bot.no_potions = True
    bot.guard(True)
    bot.observe()  # 60%: would drink
    assert not [e for e in game.log if e in ("key:1", "key:2", "key:3", "key:4")]

    bot = Controller(FakeWindow(), FakeCapture([hp_frame(cfg, 40)]), game, game, KillSwitch(), cfg)
    bot.no_potions = True
    bot.guard(True)
    with pytest.raises(C.Chicken):
        bot.observe()
    assert [e for e in game.log if e in ("key:1", "key:2", "key:3", "key:4")]  # the drink on the way out still happens


def test_create_game_refuses_when_in_game(cfg):
    bot = make_bot(cfg, SimGame(cfg["ui"], state="in_game"))
    with pytest.raises(BotError):
        create_game(bot)


class TickClock:
    def __init__(self, step=1.0):
        self.t = 0.0
        self.step = step

    def __call__(self):
        self.t += self.step
        return self.t


def test_wait_for_timeout_saves_failure_frame(cfg):
    game = SimGame(cfg["ui"], state="unknown")
    bot = make_bot(cfg, game, clock=TickClock(5.0))
    bot.kill.sleep = lambda s: None
    with pytest.raises(BotError, match="timeout"):
        bot.wait_for("main_menu", 20)
    assert list(cfg["paths"]["failures"].glob("*.png"))


def test_no_input_when_window_not_foreground(cfg):
    class Background(FakeWindow):
        def is_foreground(self):
            return False

    game = SimGame(cfg["ui"])
    bot = make_bot(cfg, game, window=Background(), clock=TickClock(5.0))
    bot.kill.sleep = lambda s: None
    with pytest.raises(BotError, match="foreground"):
        bot.click_ui("play")
    assert game.log == []


def test_refocuses_when_focus_stolen(cfg):
    class Stolen(FakeWindow):  # a popup has focus until we call focus()
        fg = False

        def is_foreground(self):
            return self.fg

        def focus(self):
            self.fg = True

    game = SimGame(cfg["ui"])
    bot = make_bot(cfg, game, window=Stolen(), clock=TickClock(0.5))
    bot.kill.sleep = lambda s: None
    bot.click_ui("play")
    assert game.log


def test_kill_switch_stops_lifecycle(cfg):
    kill = KillSwitch()
    kill.trip("test")
    game = SimGame(cfg["ui"])
    with pytest.raises(KillSwitchTripped):
        create_game(make_bot(cfg, game, kill=kill))
    assert game.log == []


def test_run_timeout_raises_once(cfg):
    from bot import controller as C

    game = SimGame(cfg["ui"], state="in_game")
    bot = Controller(FakeWindow(), FakeCapture([hp_frame(cfg, 90)]), game, game, KillSwitch(), cfg)
    bot.guard(True)
    bot.deadline = bot.clock() - 1
    with pytest.raises(C.RunTimeout):
        bot.observe()
    bot.observe()  # cleared: save & exit can still observe


def test_hell_button_template_matches_fixture():
    import cv2

    from bot.config import ROOT, load_config
    from bot.vision.screen import ASSETS, match_score

    f = cv2.imread(str(ROOT / "fixtures" / "labeled" / "difficulty" / "difficulty_20261025-154418.png"))
    x, y = load_config()["ui"]["difficulty_hell"]
    tpl = cv2.imread(str(ASSETS / "difficulty_hell.png"))
    assert match_score(f, tpl, (x - 60, y - 25, 120, 50))[0] >= 0.8
    nx, ny = load_config()["ui"]["difficulty_nightmare"]  # the label isn't at the Nightmare spot
    assert match_score(f, tpl, (nx - 60, ny - 25, 120, 50))[0] < 0.8


def test_no_click_when_hell_button_missing(cfg):
    game = SimGame(cfg["ui"])
    bot = make_bot(cfg, game, frame=np.zeros((720, 1280, 3), np.uint8))
    with pytest.raises(BotError, match="resets the map"):
        create_game(bot)
    assert not any(e.startswith("difficulty_") for e in game.log)


def test_guardian_flee_instead_of_chicken(cfg):
    from bot import controller as C

    f = hp_frame(cfg, 70)
    mx, my, mw, mh = cfg["vision"]["orbs"]["mp"]["region"]
    f[my : my + mh, mx : mx + mw] = 0
    by0, by1 = cfg["vision"]["belt"]["y"]
    f[by0:by1, :] = 0  # nothing to drink
    game = SimGame(cfg["ui"], state="in_game")
    t = [0.0]
    bot = Controller(FakeWindow(), FakeCapture([f]), game, game, KillSwitch(), cfg, clock=lambda: t[0])
    bot.guard(True)
    bot.flee_ok = True
    with pytest.raises(C.Danger):
        bot.observe()
    t[0] += 1.0
    bot.observe()  # still fleeing: no second Danger, no chicken
    t[0] += 10.0
    with pytest.raises(C.Danger):
        bot.observe()
    bot.flee_ok = False
    t[0] += 10.0
    with pytest.raises(C.Chicken):
        bot.observe()


class DeadGame(SimGame):
    """'You have died' screen over the game: the first Esc respawns her in town through a ~10 s load."""

    def __init__(self, ui, clock):
        super().__init__(ui, state="in_game")
        self.dead, self.clock, self.load_until = True, clock, 0.0

    def classify(self, frame):
        if self.clock() < self.load_until:
            return "loading"
        return super().classify(frame)

    def key_down(self, key):
        self.log.append(f"key:{key}")
        if key == "esc" and self.dead:
            self.dead, self.load_until = False, self.clock() + 10
        elif key == "esc" and self.state == "in_game" and self.clock() >= self.load_until:
            self.state = "esc_menu"


def test_save_and_exit_after_death(cfg, monkeypatch):
    # 2026-11-10: two deaths ended as "could not open the esc menu" (the load after the death screen ate the tries)
    t = [0.0]

    def clock():
        t[0] += 0.05
        return t[0]

    game = DeadGame(cfg["ui"], clock)
    bot = make_bot(cfg, game, clock=clock)
    monkeypatch.setattr(bot, "_check_vitals", lambda: None)
    monkeypatch.setattr(bot, "sleep", lambda s: t.__setitem__(0, t[0] + s))
    monkeypatch.setattr(bot.kill, "sleep", lambda s: t.__setitem__(0, t[0] + s))
    bot.hp = 0
    save_and_exit(bot)
    assert game.state == "main_menu" and bot.died_on_exit


def test_wait_for_quiet_state_saves_no_failure_frame():
    """12-07: save & exit's first 8 s wait ran out on 'loading' every run, 14k failure frames."""
    import pytest

    from bot.controller import BotError, Controller

    c = Controller.__new__(Controller)
    saved, t = [], {"t": 0.0}
    c.poll = 0.1
    c.observe = lambda: "loading"
    c.clock = lambda: t.__setitem__("t", t["t"] + 1.0) or t["t"]
    c.save_failure = lambda name: saved.append(name)

    class K:
        def sleep(self, s): pass

    c.kill = K()
    with pytest.raises(BotError):
        c.wait_for("main_menu", 3, quiet=("loading",))
    assert saved == []
    with pytest.raises(BotError):
        c.wait_for("main_menu", 3)
    assert saved == ["wait_for_main_menu_got_loading"]
