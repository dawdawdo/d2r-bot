"""Summoner route replay (bot/summoner.py): offline checks on Stephen's 12-04 recording and the task wiring."""
import numpy as np

from bot import summoner as S


def test_his_route_ends_where_his_casts_start():
    """His click 31 came 0.55 s after his last teleport and didn't move him: his first Blizzard (12-04)."""
    route, casts, feats = S.route_parts(S.ROUTE_DIR)
    assert [st["i"] for st in route] == list(range(31))
    assert [c["i"] for c in casts] == [31, 32, 33, 34, 35, 36]
    assert len(feats) == 37


def test_still_views_are_his_lost_clicks():
    """Clicks 5 and 12 didn't move him; the best shift at any length (capped short, repeated floor tiles line up)."""
    route, _, feats = S.route_parts(S.ROUTE_DIR)
    assert [st["i"] for st, s in zip(route, S.still_views(route, feats)) if s] == [5, 12]


def test_orb_shift_finds_a_known_shift_and_drops_ambiguous_ones():
    import cv2

    route, _, _ = S.route_parts(S.ROUTE_DIR)
    f = cv2.imread(str(S.ROUTE_DIR / route[8]["view"]))
    moved = np.zeros_like(f)
    moved[:, 60:] = f[:, :-60]  # content 60 px to the right
    r = S.orb_shift(S.orb_features(f), S.orb_features(moved), max_shift=200)
    assert r is not None and abs(r[0][0] - 60) <= 3 and abs(r[0][1]) <= 3 and r[1] >= 100
    assert S.orb_shift(S.orb_features(f), S.orb_features(moved), max_shift=30) is None


def test_record_to():
    assert S.record_to(S.ROUTE_DIR) == S.BOT_ROUTE_DIR


def test_summoner_task_is_registered():
    from bot.config import load_config
    from bot.tasks import catalog, get_task

    cfg = load_config()
    t = get_task("summoner", cfg)
    assert t.a1_town and t.enter_wp == "wp_arcane_sanctuary"
    assert any(c["name"] == "summoner" and c["ready"] for c in catalog(cfg))


class _RouteBot:
    """Replays her recorded route: each teleport lands on the next view; views from `blank_from` on are noise (his
    platform full of fire and minions: nothing matches). `stay`: clicks that don't move her."""

    def __init__(self, blank_from: int, stay=()):
        import cv2

        route, _, _ = S.route_parts(S.route_dir())
        self.views = [cv2.imread(str(S.route_dir() / st["view"])) for st in route]
        self.p, self.blank_from, self.stay, self.clicks = 0, blank_from, set(stay), 0
        self.cfg = {"hotkeys": {"skills": {"teleport": "f"}}, "game": {}, "safety": {}}
        self.hp = self.mp = 100.0
        self.rng = np.random.default_rng(7)
        self.noise = {}  # one noise frame per spot: a click that doesn't move her shows the same one again
        bot = self

        class Cap:
            def grab(self):
                if bot.p >= bot.blank_from:
                    if bot.p not in bot.noise:
                        bot.noise[bot.p] = bot.rng.integers(0, 255, bot.views[0].shape, dtype=np.uint8)
                    return bot.noise[bot.p].copy()
                return bot.views[bot.p].copy()

        self.capture = Cap()

    def check(self): pass
    def press(self, k): pass
    def sleep(self, s): pass
    def clock(self): return 0.0

    def click(self, x, y, button="left", hover=0):
        self.clicks += 1
        if self.clicks not in self.stay:
            self.p = min(self.p + 1, len(self.views) - 1)


def test_route_lost_on_his_platform_is_arrived_by_dead_reckoning():
    """12-07 runs 40/44/54: views 24-25 matched, clicks 26-28 made and moving, his platform matched nothing: fight."""
    n = len(S.route_parts(S.route_dir())[0])
    bot = _RouteBot(blank_from=n - 3)
    t = S.teach_replay(bot, S.route_dir(), reckon_end=S.TEACH_RECKON)
    assert t["arrived"] and t["reckoned"] and t["end_shift"] == [0.0, 0.0]
    bot = _RouteBot(blank_from=n - 3)  # without reckoning (Nihlathak's legs): lost, as before
    t = S.teach_replay(bot, S.route_dir())
    assert not t["arrived"] and not t["reckoned"]


def test_route_lost_midway_is_still_lost():
    """A route lost well before the end (12-07 runs 21, 39, 63: views 17-22) never fights where it stopped."""
    bot = _RouteBot(blank_from=18)
    t = S.teach_replay(bot, S.route_dir(), reckon_end=S.TEACH_RECKON)
    assert not t["arrived"] and not t["reckoned"]


def test_route_matched_to_the_end_is_not_reckoned():
    bot = _RouteBot(blank_from=999)
    t = S.teach_replay(bot, S.route_dir(), reckon_end=S.TEACH_RECKON)
    assert t["arrived"] and not t["reckoned"]


def _fight(monkeypatch, hits, step=10.0):
    """A TeachFight whose sweeps return `hits` (None, 'boss' or 'minion'), each sweep `step` s apart."""
    from bot import andy

    clock = {"t": 1000.0}
    monkeypatch.setattr(S.time, "time", lambda: clock["t"])
    seq = iter(hits)

    def fake_find(self):
        clock["t"] += step
        h = next(seq, "minion")
        return None if h is None else ((500, 300), 1.0, h == "boss")

    monkeypatch.setattr(andy.AndyFight, "find", fake_find)
    f = S.TeachFight.__new__(S.TeachFight)
    f.empty, f.cleared, f.why, f.boss_seen, f.fight_t0, f.say = 0, False, "", None, 1000.0, lambda m: None
    return f, clock


def test_fight_ends_when_he_stays_unseen(monkeypatch):
    """12-07 02:56: seen once at full life, then only minions (his body on the floor): over at 40 s, not 120."""
    f, _ = _fight(monkeypatch, ["boss"] + ["minion"] * 20)
    import pytest

    with pytest.raises(S._Cleared):
        for _ in range(20):
            f.find()
    assert f.boss_seen == 1010.0 and "since his last sighting" in f.why


def test_fight_never_seen_ends_at_60_s_and_sightings_keep_it_going(monkeypatch):
    import pytest

    f, clock = _fight(monkeypatch, ["minion"] * 10)
    with pytest.raises(S._Cleared):
        for _ in range(10):
            f.find()
    assert "never seen" in f.why and clock["t"] - 1000.0 == 70.0
    f, _ = _fight(monkeypatch, (["minion", "minion", "boss"] * 10))  # seen every 30 s: no end
    for _ in range(30):
        f.find()
    f.fight_t0 = None  # loot()'s sweeps: no clock
    for _ in range(10):
        f.find()


def test_route_with_a_blocked_click_after_the_last_match_is_not_reckoned():
    """12-07 03:58: view 24 matched, click 27 blocked (a pack), click 28 left her short of his platform: no fight."""
    n = len(S.route_parts(S.route_dir())[0])
    probe = _RouteBot(blank_from=n - 3)
    S.teach_replay(probe, S.route_dir(), reckon_end=S.TEACH_RECKON)
    bot = _RouteBot(blank_from=n - 3, stay={probe.clicks - 1})  # the second-to-last click doesn't move her
    t = S.teach_replay(bot, S.route_dir(), reckon_end=S.TEACH_RECKON)
    assert not t["reckoned"] and not t["arrived"]


def test_route_lost_one_click_short_makes_the_last_click_and_reckons():
    """12-07 04:21: the third unmatched view came with only the final click left (all moving): make it, then fight."""
    n = len(S.route_parts(S.route_dir())[0])
    bot = _RouteBot(blank_from=n - 4)
    t = S.teach_replay(bot, S.route_dir(), reckon_end=S.TEACH_RECKON)
    assert t["arrived"] and t["reckoned"]
    bot = _RouteBot(blank_from=n - 4)
    t = S.teach_replay(bot, S.route_dir())  # Nihlathak's legs: the old rule
    assert not t["arrived"]
