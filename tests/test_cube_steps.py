"""bot/cubing.py: a failed step no longer ends the pass, and the save floor is the tabs' stacks alone (2026-12-03)."""
import json

from bot import cubing


class FakeCuber:
    def __init__(self, fail_outs=(), stuck_outs=()):
        self.bot = type("B", (), {"save_failure": lambda self, name: None})()
        self.fail_outs, self.stuck_outs, self.tried = set(fail_outs), set(stuck_outs), []
        self._last = None

    def transmute(self, inputs, out):
        self.tried.append(out)
        self._last = out
        return out not in self.fail_outs

    def empty_cube(self):
        return self._last not in self.stuck_outs


STEPS = [({"Sol": 3, "Chipped Sapphire": 1}, "Shael"),   # fails (the 12-01..03 step)
         ({"Shael": 3, "Chipped Ruby": 1}, "Dol"),        # uses its output: skipped
         ({"Dol": 2, "Chipped Emerald": 1}, "Hel"),       # uses that one's output: skipped too
         ({"Amethyst": 3}, "Flawless Amethyst"),          # independent: still runs
         ({"Flawless Amethyst": 3}, "Perfect Amethyst")]


def test_a_failed_step_skips_only_what_depends_on_it():
    c = FakeCuber(fail_outs={"Shael"})
    done, skipped = cubing.cube_steps(c, STEPS)
    assert [o for _, o in done] == ["Flawless Amethyst", "Perfect Amethyst"]
    assert skipped == 2
    assert c.tried == ["Shael", "Flawless Amethyst", "Perfect Amethyst"]


def test_a_cube_that_wont_empty_still_stops_everything():
    c = FakeCuber(stuck_outs={"Shael"})
    done, _ = cubing.cube_steps(c, STEPS)
    assert done == [] and c.tried == ["Shael"]


def test_save_floor_is_the_tabs_alone(tmp_path, monkeypatch):
    page = {"snap": 2_000_000, "runes": {"Sol": 9, "Tal": 4}, "gems": {"gcb": 12},
            "tabs": {"runes": {"Sol": 5}, "gems": {"gcb": 8}}}
    (tmp_path / "armory").mkdir()
    (tmp_path / "armory" / "pagedata.json").write_text(json.dumps(page))
    monkeypatch.setattr(cubing, "ROOT", tmp_path)
    out = cubing.save_counts(since=1_000)
    assert out.get("Sol") == 5 and "Tal" not in out  # not the account-wide 9
    assert out.get(cubing.cube.gem("Chipped", "Sapphire")) == 8


def test_no_tabs_in_the_page_means_no_floor(tmp_path, monkeypatch):
    (tmp_path / "armory").mkdir()
    (tmp_path / "armory" / "pagedata.json").write_text(json.dumps({"snap": 2_000_000, "runes": {"Sol": 9}, "gems": {}}))
    monkeypatch.setattr(cubing, "ROOT", tmp_path)
    assert cubing.save_counts(since=1_000) == {}
