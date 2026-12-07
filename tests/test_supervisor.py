import json

import pytest

from bot import supervisor as sv


class FakeProc:
    def __init__(self, code):
        self.returncode, self.pid = code, 1

    def poll(self):
        return self.returncode


@pytest.fixture
def sup(tmp_path, monkeypatch):
    monkeypatch.setattr(sv, "DESIRED", tmp_path / "desired.json")
    monkeypatch.setattr(sv, "BOT_OUT", tmp_path / "bot.out")
    monkeypatch.setattr(sv.control, "read_status", lambda: {})
    import bot.io

    closed = []
    monkeypatch.setattr(bot.io, "close_game", lambda: closed.append(1) or True)  # never the real game in tests
    s = sv.Supervisor({})
    s.closed = closed
    s.started = sv.time.time() - 1000
    sv.write_desired(run=True, tasks="meph")
    return s


def end_with(s, out, code):
    sv.BOT_OUT.write_text(out)
    s.out_offset, s.proc = 0, FakeProc(code)
    s.ended()


def test_f12_stays_stopped(sup):
    end_with(sup, "run 1/150 ok in 150s\nstopped by kill switch: F12 pressed\n", 1)
    assert sv.read_desired()["run"] is False and sup.state == "stopped"


def test_normal_end_restarts(sup):
    end_with(sup, "run 150/150 ok\n140/150 runs ok\n", 1)
    assert sv.read_desired()["run"] is True and sup.state == "idle" and sup.fails == 0
    assert sup.closed == [1]  # D2R closed so the next session starts it fresh (memory growth)


def test_game_stays_open_after_stop_f12_or_mouse_trip(sup):
    end_with(sup, "stopped by kill switch: F12 pressed\n", 1)
    end_with(sup, "run 3/150 ok\nstop requested (web page); not starting run 4\n", 0)
    end_with(sup, "stopped by mouse trip: mouse moved by user (TouchPad)\n", 1)
    assert sup.closed == []


def test_fail_streak_backs_off_and_doubles(sup):
    end_with(sup, "run 1/150 fail\nERROR 4 failures in a row; stopping\n", 1)
    first = sup.backoff_until - sv.time.time()
    sup.started = sv.time.time() - 1000
    end_with(sup, "run 1/150 fail\nERROR 4 failures in a row; stopping\n", 1)
    assert sup.state == "backoff" and sup.fails == 2
    assert sup.backoff_until - sv.time.time() > first * 1.5


def test_quick_death_counts_as_failure(sup):
    sup.started = sv.time.time() - 30
    end_with(sup, "ERROR D2R didn't start\n", 1)
    assert sup.state == "backoff"


def test_remote_reply_sets_desired(sup, monkeypatch):
    sup.remote_url = "https://example.invalid/hook"

    class Resp:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return json.dumps({"desired": {"run": False, "tasks": "lk"}}).encode()

    monkeypatch.setattr(sv.urllib.request, "urlopen", lambda req, timeout: Resp())
    monkeypatch.setattr(sv, "tail_csv", lambda p, n: [])
    sup.remote()
    d = sv.read_desired()
    assert d["run"] is False and d["tasks"] == "lk" and d["set_by"] == "remote"


def test_f12_on_a_session_started_elsewhere(sup, monkeypatch):
    later = sv.time.time() + 5
    monkeypatch.setattr(sv.control, "read_status",
                        lambda: {"state": "idle", "tally": {"kill switch": 1}, "updated": later})
    monkeypatch.setattr(sup, "remote", lambda: None)
    monkeypatch.setattr(sup, "write_status", lambda: None)
    started = []
    monkeypatch.setattr(sup, "start", lambda d: started.append(d))
    sup.tick()
    assert not started and sv.read_desired()["run"] is False


def test_new_tasks_restart_the_session_after_this_run(sup, monkeypatch):
    monkeypatch.setattr(sup, "remote", lambda: None)
    monkeypatch.setattr(sup, "write_status", lambda: None)
    monkeypatch.setattr(sup, "other_bot", lambda: False)
    asked = []
    monkeypatch.setattr(sup, "stop", lambda now: asked.append(now))
    sup.proc, sup.session = FakeProc(None), ("chests", "meph")
    sup.tick()
    assert asked == []  # same tasks: nothing to do
    sv.write_desired(tasks="lk")
    sup.tick()
    sup.tick()
    assert asked == [False]  # once, after the current run
    end_with(sup, "run 3/150 ok in 90s\nstop requested (web page); not starting run 4\n", 1)
    assert sv.read_desired()["run"] is True and sup.state == "idle"  # not "stopped": the next tick starts lk


def test_mouse_trip_waits_for_a_quiet_desktop(sup):
    end_with(sup, "run 85/150 ok\nstopped by mouse trip: mouse moved by user (TouchPad)\n", 1)
    assert sv.read_desired()["run"] is True and sup.state == "backoff"
    assert not sup.desk_quiet(lambda: 9999)          # the hold time hasn't passed
    sup.mouse_hold_until = sv.time.time() - 1
    assert not sup.desk_quiet(lambda: 30)            # someone touched it 30 s ago
    assert sup.desk_quiet(lambda: sv.MOUSE_QUIET_S + 1)
    assert sup.mouse_hold_until == 0 and sup.desk_quiet(lambda: 0)  # cleared: normal starts again


def test_f12_still_stays_stopped_when_a_mouse_trip_is_not_in_the_output(sup):
    end_with(sup, "stopped by kill switch: F12 pressed\n", 1)
    assert sv.read_desired()["run"] is False


def test_failed_session_restarts_the_game(sup):
    """2026-11-21: a hung D2R (stuck 'loading') failed every session for 5 h; a fresh game is the fix."""
    end_with(sup, "run 1/150 fail\nERROR 4 failures in a row; stopping\n", 1)
    assert sup.closed == [1]


# --- plans (Stephen 2026-12-04: summoner and countess until 12 of each key, then Andariel, else LK) ---------------
def test_parse_plan():
    p = sv.parse_plan("summoner:pk2=12 countess:pk1=12 nmandy", "lk")
    assert p == {"steps": [{"tasks": "summoner", "until": {"pk2": 12}}, {"tasks": "countess", "until": {"pk1": 12}},
                           {"tasks": "nmandy", "until": {}}], "fallback": "lk", "failed": []}


def test_plan_step_follows_the_keys():
    p = sv.parse_plan("summoner:pk2=12 countess:pk1=12 nmandy", "lk")
    assert sv.plan_step(p, {"pk1": 10, "pk2": 2, "pk3": 4}) == "summoner"
    assert sv.plan_step(p, {"pk1": 10, "pk2": 12, "pk3": 4}) == "countess"
    assert sv.plan_step(p, {"pk1": 13, "pk2": 12, "pk3": 4}) == "nmandy"  # no goal: runs for good
    assert sv.plan_step(p, None) is None  # keys unreadable: keep what runs
    assert sv.plan_step({**p, "failed": ["summoner", "nmandy"]}, {"pk1": 10, "pk2": 2}) == "countess"
    assert sv.plan_step({**p, "failed": ["countess", "nmandy"]}, {"pk1": 10, "pk2": 12}) == "lk"


def test_a_date_goal_runs_the_step_until_that_day():
    p = sv.parse_plan("countess:pk1=12 nmandy:date=2026-12-15", "lk")
    assert p["steps"][1] == {"tasks": "nmandy", "until": {"date": "2026-12-15"}}
    keys = {"pk1": 12, "pk2": 12, "pk3": 0}
    assert sv.plan_step(p, {**keys, "pk1": 11}, "2026-12-08") == "countess"
    assert sv.plan_step(p, keys, "2026-12-08") == "nmandy"
    assert sv.plan_step(p, keys, "2026-12-14") == "nmandy"
    assert sv.plan_step(p, keys, "2026-12-15") == "lk"  # that day: the fallback (runes + gold)
    with pytest.raises(ValueError):
        sv.parse_plan("nmandy:date=12/15", "lk")


def test_plan_switches_tasks_when_a_goal_is_met(sup, monkeypatch):
    plan = sv.parse_plan("summoner:pk2=12 countess:pk1=12 nmandy", "lk")
    sv.write_desired(run=True, tasks="summoner", plan=plan)
    monkeypatch.setattr(sv, "key_counts", lambda cfg: {"pk1": 10, "pk2": 12, "pk3": 4})
    d = sup.plan_tick(sv.read_desired())
    assert d["tasks"] == "countess" and sv.read_desired()["tasks"] == "countess"
    monkeypatch.setattr(sv, "key_counts", lambda cfg: {"pk1": 12, "pk2": 12, "pk3": 4})
    assert sup.plan_tick(sv.read_desired())["tasks"] == "countess"  # not re-counted within PLAN_EVERY_S
    sup.plan_at = 0
    assert sup.plan_tick(sv.read_desired())["tasks"] == "nmandy"


def test_plan_skips_a_step_after_two_bad_sessions(sup, monkeypatch):
    plan = sv.parse_plan("summoner:pk2=12 nmandy", "lk")
    sv.write_desired(run=True, tasks="nmandy", plan={**plan, "failed": []})
    monkeypatch.setattr(sv, "key_counts", lambda cfg: {"pk1": 10, "pk2": 12, "pk3": 4})
    end_with(sup, "run 1/150 fail\n3 failures in a row: giving up\n", 1)
    assert sv.read_desired()["plan"]["failed"] == []
    end_with(sup, "run 1/150 fail\n3 failures in a row: giving up\n", 1)
    assert sv.read_desired()["plan"]["failed"] == ["nmandy"] and sup.backoff_until == 0
    sup.plan_at = 0
    assert sup.plan_tick(sv.read_desired())["tasks"] == "lk"
    end_with(sup, "run 1/150 fail\n3 failures in a row: giving up\n", 1)
    end_with(sup, "run 1/150 fail\n3 failures in a row: giving up\n", 1)
    assert sv.read_desired()["plan"]["failed"] == ["nmandy"]  # the fallback is never skipped


def test_start_drops_the_plan(sup):
    sv.write_desired(run=True, tasks="summoner", plan=sv.parse_plan("summoner:pk2=12", "lk"))
    sv.main(["--start", "lk"])
    assert sv.read_desired()["plan"] is None and sv.read_desired()["tasks"] == "lk"


def test_key_counts_own_inventory_key_with_stack_0_is_one():
    """12-07: Blizzaga's inventory Key of Hate reads advanced_stash_stack_size 0; the materials tab's 0s are placeholders."""
    from bot import d2save
    from bot.supervisor import count_keys_in

    k = lambda c, n: {"code": d2save.code_int(c), "advanced_stash_stack_size": n}
    out = count_keys_in([k("pk1", 6), k("pk2", 11), k("pk3", 0)], [k("pk2", 0)])
    assert out == {"pk1": 6, "pk2": 12, "pk3": 0}
