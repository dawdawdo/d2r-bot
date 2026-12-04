from collections import Counter

from bot import cube


def final(counts, steps):
    have = Counter(counts)
    for inputs, out in steps:
        for k, v in inputs.items():
            have[k] -= v
            assert have[k] >= 0, (k, inputs)
        have[out] += 1
    return have


def test_keeps_fifteen_and_cascades():
    """Stephen 2026-12-04: preserve 15 of each rune, cube anything beyond (was 5)."""
    steps = cube.plan({"El": 24})
    assert steps == [({"El": 3}, "Eld")] * 3
    assert final({"El": 24}, steps)["El"] == 15
    assert final({"El": 14}, cube.plan({"El": 14}, keep=5))["El"] == 5  # the old rule, still configurable


def test_made_runes_feed_the_next_step():
    counts = {"El": 15 + 3 * 3, "Eld": 17}  # 3 new Eld -> 20 Eld -> one Tir
    have = final(counts, cube.plan(counts))
    assert (have["El"], have["Eld"], have["Tir"]) == (15, 17, 1)


def test_rune_recipes_use_their_gems_down_to_none():
    assert cube.plan({"Thul": 18}) == []
    assert cube.plan({"Thul": 21, "Chipped Topaz": 1}) == [({"Thul": 3, "Chipped Topaz": 1}, "Amn")]
    assert cube.plan({"Thul": 18, "Chipped Topaz": 5}, gem_keep=5) == []  # the old rule, still configurable


def test_runes_take_gems_before_gem_upgrades():
    counts = {"Thul": 21, "Chipped Topaz": 8}
    have = final(counts, cube.plan(counts))
    assert have["Amn"] == 2 and have["Chipped Topaz"] == 6 and have["Flawed Topaz"] == 0
    assert final({"Thul": 40, "Chipped Topaz": 3}, cube.plan({"Thul": 40, "Chipped Topaz": 3}))["Chipped Topaz"] == 0


def test_never_past_fal():
    counts = {"Fal": 20, "Flawed Ruby": 20, "Ko": 18, "Flawed Sapphire": 6}
    have = final(counts, cube.plan(counts, top="Fal"))
    assert have["Lem"] == 0 and have["Fal"] == 21


def test_every_gem_keeps_ten():
    """Stephen 2026-11-17: reserve 10 of each gem type + quality when cubing gems up."""
    counts = {"Chipped Topaz": 30, "Flawed Sapphire": 30, "Chipped Skull": 30, "Emerald": 30, "Ruby": 12}
    have = final(counts, cube.plan(counts))
    for g in ("Chipped Topaz", "Flawed Sapphire", "Chipped Skull", "Emerald"):
        assert 10 <= have[g] <= 12
    assert have["Ruby"] == 12  # 12 - 3 < 10: not cubed


def test_rune_recipes_still_use_gems_below_the_reserve():
    counts = {"Amn": 30, "Chipped Amethyst": 3}
    have = final(counts, cube.plan(counts))
    assert have["Chipped Amethyst"] == 0 and have["Sol"] == 3


def test_full_rune_gem_stack_gets_cubed_down_to_the_reserve():
    counts = {"Flawed Sapphire": 99, "Flawed Topaz": 85}  # 2026-11-15 stash
    have = final(counts, cube.plan(counts))
    assert 10 <= have["Flawed Sapphire"] <= 12 and have["Sapphire"] + have["Flawless Sapphire"] > 0
    assert 10 <= have["Flawed Topaz"] <= 12


def test_gems_climb_to_perfect_and_skulls_too():
    counts = {"Flawless Ruby": 99, "Skull": 13}
    have = final(counts, cube.plan(counts, top_grade="Perfect"))
    assert have["Flawless Ruby"] in (10, 11, 12) and have["Perfect Ruby"] == (99 - have["Flawless Ruby"]) // 3
    assert have["Flawless Skull"] == 1


def test_default_stops_at_flawless():
    counts = {"Flawless Ruby": 90, "Ruby": 13}
    have = final(counts, cube.plan(counts))
    assert have["Perfect Ruby"] == 0 and have["Flawless Ruby"] == 91

def test_full_stack_not_overfilled():
    from bot.cube import gem, plan

    steps = plan({gem("", "Sapphire"): 30, gem("Flawless", "Sapphire"): 99}, top_grade="Perfect")
    have = {gem("", "Sapphire"): 30, gem("Flawless", "Sapphire"): 99}
    for inputs, out in steps:
        for k, v in inputs.items():
            have[k] -= v
        have[out] = have.get(out, 0) + 1
        assert have[out] <= 99
    assert have[gem("Perfect", "Sapphire")] > 0  # the full stack drained into Perfects


def test_gem_short_names_runes_held_back_by_their_gem():
    counts = {"Amn": 30, "Chipped Amethyst": 2, "Thul": 4}
    steps = cube.plan(counts)
    assert len([s for s in steps if s[1] == "Sol"]) == 2
    assert cube.gem_short(counts, steps) == {"Amn": (24, "Chipped Amethyst", 0)}


def test_every_rune_up_to_cham_cubes_beyond_fifteen():
    """Stephen 2026-12-04: "This is for any rune - cube anything beyond 15" (11-17 to 12-04 Ist and up never went in).
    Recipes as in the game's cubemain.txt: 2 runes from Pul up, Ist..Ohm take a standard gem, Lo..Cham a flawless one."""
    counts = {r: 20 for r in cube.RUNES} | {cube.gem(g, c): 40 for g in cube.GRADES for c in cube.COLORS}
    steps = cube.plan(counts)
    used = {k for inputs, _ in steps for k in inputs if k in cube.RUNES}
    assert set(cube.RUNES[:-1]) <= used and "Zod" not in used
    for inputs, out in steps:
        rune = next((k for k in inputs if k in cube.RUNES), None)
        if rune is not None:
            assert out == cube.RUNES[cube.RUNES.index(rune) + 1]
            assert inputs[rune] == (2 if cube.RUNES.index(rune) >= cube.RUNES.index("Pul") else 3)
    assert dict(next(i for i, o in steps if o == "Sur")) == {"Lo": 2, "Flawless Topaz": 1}
    assert dict(next(i for i, o in steps if o == "Zod")) == {"Cham": 2, "Flawless Emerald": 1}
    assert dict(next(i for i, o in steps if o == "Gul")) == {"Ist": 2, "Sapphire": 1}
    have = final(counts, steps)
    assert all(have[r] >= 15 for r in cube.RUNES)


def test_cubes_up_through_ist_with_two_rune_recipes_from_pul():
    counts = {"Fal": 20, "Lem": 10, "Pul": 14, "Um": 3, "Mal": 11, "Ist": 1, "Gul": 15,
              "Flawed Ruby": 40, "Flawed Emerald": 40, "Flawed Diamond": 40, "Topaz": 40, "Amethyst": 40}
    steps = cube.plan(counts, top="Ist", keep=5)
    for inputs, out in steps:
        rune = next((k for k in inputs if k in cube.RUNES), None)
        if rune is None:
            continue  # a gem upgrade
        assert inputs[rune] == (2 if rune in ("Pul", "Um", "Mal") else 3)
        assert inputs[cube.RUNE_GEM[rune]] == 1
    have = final(counts, steps)
    assert have["Ist"] > 1 and have["Gul"] == 15 and have["Mal"] in (5, 6)
    assert all(have[r] >= 5 for r in ("Fal", "Lem", "Pul", "Um", "Mal"))


def test_save_counts_floor(tmp_path, monkeypatch):
    import json
    from bot import cubing
    (tmp_path / "armory").mkdir()
    (tmp_path / "armory" / "pagedata.json").write_text(json.dumps(
        {"snap": 2000_000, "runes": {"Lem": 99}, "gems": {"gzv": 99},  # account-wide totals: not the floor (12-03)
         "tabs": {"runes": {"Lem": 12, "Ist": 1}, "gems": {"gzv": 17, "gfr": 8, "gpv": 42}}}))
    monkeypatch.setattr(cubing, "ROOT", tmp_path)
    got = cubing.save_counts(1000)
    assert got["Lem"] == 12 and got["Flawless Amethyst"] == 17 and got["Flawed Ruby"] == 8
    assert got["Perfect Amethyst"] == 42
    assert cubing.save_counts(3000) == {}  # the save is older than the last cube


def test_nothing_below_the_bottom_rune_is_cubed():
    """Stephen 2026-11-21: stop cubing El-Thul (Thul and Amn filling to 99)."""
    steps = cube.plan({"Thul": 99, "Chipped Topaz": 40, "Amn": 20, "Chipped Amethyst": 10}, bottom="Amn")
    used = {k for inputs, _ in steps for k in inputs if k in cube.RUNES}
    assert used == {"Amn"} or used == {"Amn", "Sol"}
    assert cube.RUNES.index(min(used, key=cube.RUNES.index)) >= cube.RUNES.index("Amn")


def test_held_runes_pile_up_and_the_runes_below_cube_into_them():
    """Held runes are never inputs; the runes below still cube into them (11-25 to 12-01: Tal, Ort, Thul, Amn, Hel)."""
    hold = frozenset({"Tal", "Ort", "Thul", "Amn", "Hel"})
    counts = {"Ith": 20, "Tal": 30, "Ral": 20, "Ort": 30, "Thul": 60, "Amn": 40, "Sol": 20, "Shael": 20, "Dol": 20,
              "Hel": 30, "Io": 20, "Chipped Topaz": 40, "Chipped Amethyst": 40, "Chipped Sapphire": 40,
              "Chipped Ruby": 40, "Chipped Emerald": 40, "Chipped Diamond": 40, "Flawed Topaz": 40}
    steps = cube.plan(counts, top="Ist", bottom="Ith", hold=hold)
    used = {k for inputs, _ in steps for k in inputs if k in cube.RUNES}
    assert not used & hold
    assert {"Ith", "Ral", "Sol", "Shael", "Dol", "Io"} <= used
    have = final(counts, steps)
    assert have["Tal"] > 30 and have["Ort"] > 30 and have["Hel"] > 30
    assert all(have[r] == counts[r] for r in ("Thul", "Amn"))
    assert all(have[r] >= 5 for r in ("Ith", "Ral", "Sol", "Shael", "Dol"))


def test_old_plan_stopped_at_hel_and_ist():
    """12-01 to 12-04 (still configurable): Hel and Ist were the stopping runes; Sol, Shael, Dol kept none."""
    counts = {"El": 9, "Thul": 30, "Amn": 30, "Sol": 9, "Shael": 9, "Dol": 9, "Hel": 4, "Io": 20, "Lum": 20, "Mal": 9,
              "Ist": 3, "Chipped Topaz": 40, "Chipped Amethyst": 40, "Chipped Sapphire": 40, "Chipped Ruby": 40,
              "Chipped Emerald": 40, "Chipped Diamond": 40, "Flawed Topaz": 40, "Flawed Amethyst": 40, "Topaz": 40,
              "Amethyst": 40, "Flawed Sapphire": 40, "Flawed Ruby": 40, "Flawed Emerald": 40, "Flawed Diamond": 40}
    steps = cube.plan(counts, keep=5, keep_rune={"Sol": 0, "Shael": 0, "Dol": 0}, top="Ist", hold=frozenset({"Hel"}))
    used = {k for inputs, _ in steps for k in inputs if k in cube.RUNES}
    have = final(counts, steps)
    assert "El" in used and "Io" in used and not used & {"Hel", "Ist", "Gul"}
    assert have["Hel"] > 4 and have["Dol"] < 3 and have["Thul"] >= 5 and have["Amn"] >= 5
    assert have["Ist"] > 3 and have.get("Gul", 0) == 0


def test_default_plan_keeps_fifteen_of_every_rune():
    """Stephen 2026-12-04: no stopping runes and no zero-keep runes any more; every rune keeps 15."""
    counts = {"Thul": 75, "Amn": 30, "Sol": 2, "Shael": 2, "Dol": 2, "Hel": 20, "Ist": 18, "Gul": 14,
              "Chipped Topaz": 40, "Chipped Amethyst": 40, "Chipped Diamond": 40, "Sapphire": 40}
    steps = cube.plan(counts, bottom=cube.BOTTOM_RUNE, keep_rune=cube.KEEP_RUNE, top=cube.TOP_RUNE, hold=cube.HOLD)
    used = {k for inputs, _ in steps for k in inputs if k in cube.RUNES}
    have = final(counts, steps)
    assert {"Thul", "Amn", "Hel", "Ist"} <= used and not used & {"Sol", "Shael", "Dol", "Gul"}
    assert (have["Thul"], have["Hel"], have["Ist"]) == (15, 17, 16) and have["Amn"] >= 15
    assert have["Io"] == 1 and have["Gul"] == 15


def test_gem_short_skips_held_runes():
    counts = {"Amn": 30, "Chipped Amethyst": 0}
    assert cube.gem_short(counts, [], hold=frozenset({"Amn"})) == {}
