"""close_game takes the Battle.net launcher down with D2R on Linux (Stephen 2026-12-01: left running on GLaDOS it gets
logged out when he signs in on Singularity)."""
import sys
import types

import pytest

import bot.io as bio


@pytest.fixture
def fake_procs(monkeypatch):
    procs = {"D2R": ["11"], "Battle": ["21", "22"]}
    killed = []

    def run(cmd, capture_output=True, text=False):
        if cmd[0] == "pgrep":
            key = "D2R" if "2R" in cmd[-1] else "Battle"
            out = " ".join(procs[key])
            return types.SimpleNamespace(returncode=0 if out else 1, stdout=out if text else out.encode())
        if cmd[0] == "kill":
            pid = cmd[-1]
            killed.append(pid)
            for k in procs:
                procs[k] = [p for p in procs[k] if p != pid]
        return types.SimpleNamespace(returncode=0, stdout="" if text else b"")

    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr("subprocess.run", run)
    monkeypatch.setattr("time.sleep", lambda s: None)
    return procs, killed


def test_closing_the_game_closes_the_launcher(fake_procs):
    procs, killed = fake_procs
    assert bio.close_game()
    assert sorted(killed) == ["11", "21", "22"]


def test_launcher_closed_even_when_the_game_is_already_gone(fake_procs):
    procs, killed = fake_procs
    procs["D2R"] = []
    assert bio.close_game()
    assert sorted(killed) == ["21", "22"]


def test_windows_leaves_battle_net_alone(monkeypatch):
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setattr("subprocess.run", lambda *a, **k: pytest.fail("touched a process"))
    assert bio.close_launcher()
