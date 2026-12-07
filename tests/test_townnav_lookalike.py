"""bot/townnav.walk_to_target: a fix that puts the waypoint on screen where clicks open nothing is a look-alike view
(Lut Gholein 12-07 00:47: the walk bounced between it and two other fixes until 25 steps ran out)."""
from bot import townnav as T


class _VMap:
    targets = {"wp": (0.0, 0.0)}
    root = type("R", (), {"name": "a2"})()


def test_lookalike_fix_is_distrusted_and_the_real_one_opens(monkeypatch):
    fixes = iter([(10.0, 10.0), (20.0, 5.0), (900.0, 900.0), (0.0, 30.0)])  # false, false again (near), elsewhere, real
    real = {"at": False}
    log = []

    class W:
        def __init__(self, bot, vmap):
            self.pos = None

        def start(self):
            self.fix()

        def fix(self):
            self.pos = next(fixes)
            real["at"] = self.pos == (0.0, 30.0)
            return True

        def _dirs(self):
            return [(1.0, 0.0)] * 12

        def step(self, dx, dy):
            log.append("step")
            return 100.0

        def toward(self, target):
            log.append("toward")
            return 1.0

    monkeypatch.setattr(T, "Walker", W)
    monkeypatch.setattr(T, "screen_of", lambda w, t: (640, 330) if w.pos and abs(w.pos[0]) < 100 else None)
    monkeypatch.setattr(T, "open_by_map", lambda bot, w, t, state="wp_menu": False)  # never by the map here
    # at the real one its template shows (the look-alike's map spot is the waypoint's own: only the template tells)
    monkeypatch.setattr(T, "click_open", lambda bot, pt, state, tries=(): real["at"])
    T.walk_to_target(object(), _VMap(), "wp", seen=lambda: (640, 330) if real["at"] else None)
    assert log == ["step", "step", "toward"]  # off the look-alike, off the fix near it, a walk step, then open


def test_no_lookalike_without_a_failed_open(monkeypatch):
    fixes = iter([(500.0, 500.0), (200.0, 200.0), (0.0, 20.0)])

    class W:
        def __init__(self, bot, vmap):
            self.pos = None

        def start(self):
            self.fix()

        def fix(self):
            self.pos = next(fixes, self.pos)
            return True

        def toward(self, target):
            self.fix()
            return 1.0

    opened = []
    monkeypatch.setattr(T, "Walker", W)
    monkeypatch.setattr(T, "screen_of", lambda w, t: (640, 330) if abs(w.pos[0]) < 100 else None)
    monkeypatch.setattr(T, "open_by_map", lambda bot, w, t, state="wp_menu": opened.append(w.pos) or True)
    T.walk_to_target(object(), _VMap(), "wp", seen=lambda: None)
    assert opened == [(0.0, 20.0)]


def test_target_at_the_screen_edge_is_walked_to_not_clicked(monkeypatch):
    """12-07: from (-171, -702) Lut Gholein's waypoint shows at y ~90; clicks there open nothing. Walk on, no flag."""
    fixes = iter([(0.0, 300.0), (0.0, 300.0), (0.0, 20.0)])
    log = []

    class W:
        def __init__(self, bot, vmap):
            self.pos = None

        def start(self):
            self.fix()

        def fix(self):
            self.pos = next(fixes, self.pos)
            return True

        def toward(self, target):
            log.append(("toward", self.pos))
            self.fix()
            return 1.0

    opened = []
    monkeypatch.setattr(T, "Walker", W)
    monkeypatch.setattr(T, "screen_of", lambda w, t: (600, 90) if w.pos[1] > 100 else (640, 330))
    monkeypatch.setattr(T, "open_by_map", lambda bot, w, t, state="wp_menu": opened.append(w.pos) or True)
    T.walk_to_target(object(), _VMap(), "wp", seen=lambda: None)
    assert opened == [(0.0, 20.0)] and log and log[0][0] == "toward"
    assert not T.inner((600, 90)) and T.inner((640, 330))
