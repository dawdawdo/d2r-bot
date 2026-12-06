import cv2

from bot import nihlathak as N
from bot.vision import namebar


def test_legs_cut_from_stephens_recording():
    steps, casts, feats = N.stephen_parts(0)
    assert [c["i"] for c in casts] == [28] and steps[0]["i"] == 3 and steps[-1]["i"] == 27
    steps, casts, feats = N.stephen_parts(1)
    assert steps[0]["i"] == 29 and steps[-1]["i"] == 92 and len(casts) == 16
    assert [st for st in steps if st["i"] == 91][0]["button"] == "right"  # his left click replayed as a hop
    assert set(feats) == {st["i"] for st in steps}


def test_stairs_mark_slides_toward_her():
    folder, parts, _ = N.leg_parts(0)
    route = parts[0]
    k = N.mark_from(folder, route)
    assert k is not None and k < len(route) - 3
    far = N.stairs_mark(cv2.imread(str(folder / route[k]["view"])))
    near = N.stairs_mark(cv2.imread(str(folder / route[-3]["view"])))
    assert far is not None and near is not None
    assert (far ** 2).sum() > 4 * (near ** 2).sum()  # several hops closer


def test_name_template_reads_his_bar_only():
    views = N.ROUTE_DIR / "views"
    assert namebar.is_named(cv2.imread(str(views / "093.jpg")), "nihlathak")  # "Nihlathak" (75 %)
    assert not namebar.is_named(cv2.imread(str(views / "100.jpg")), "nihlathak")  # "Ice Spawn"


def test_throatcutter_legs_and_ready():
    """Her 12-05 recording: 23 hops, the stairs click, 8 hops; no casts at him, so leg 1 aims at aim_points."""
    from bot.config import load_config
    from bot.tasks.nihlathak import Nihlathak

    his, _ = N.route_dirs("throatcutter_hell")
    steps, casts, feats = N.stephen_parts(0, his)
    assert steps[0]["i"] == 0 and steps[-1]["i"] == 22 and [c["i"] for c in casts] == [23]
    assert casts[0]["button"] == "left"
    steps, casts, feats = N.stephen_parts(1, his)
    assert [st["i"] for st in steps] == list(range(24, 32)) and len(casts) == 5
    assert all(len(c["click"]) == 2 for c in casts)
    folder, parts, record = N.leg_parts(1, "throatcutter_hell")
    assert "throatcutter_hell" in str(folder)  # Stephen's recording, or her own run of it once one arrived (22:00)
    assert (folder == his and record.parent.name == "nihlathak_route_bot") or (record is None and folder.name == "leg1")
    assert N.ready("throatcutter_hell") and N.ready()
    assert not Nihlathak.ready(load_config())  # auto: false since 12-06 (Stephen runs him himself)


def test_throatcutter_plays_nihlathak(monkeypatch):
    from bot.config import for_character, load_config, task_character

    monkeypatch.delenv("D2R_CHARACTER", raising=False)
    cfg = load_config()
    assert task_character(cfg, ["nihlathak"]) == "ThroatCutter"
    tc = for_character(cfg, "ThroatCutter")
    n = tc["nihlathak"]
    assert n["fight"] == "mosaic" and n["lure"] is False and n["timeout_s"] == 300
    assert n["fight_safety"]["chicken_hp_pct"] == 30 and n["safety"]["chicken_hp_pct"] == 35 and tc["safety"]["potion_mp_pct"] == 35
    assert all(s in tc["hotkeys"]["skills"] for s in N.MOSAIC_CHARGES + ("dragon_talon", "teleport"))
    assert cfg["nihlathak"].get("fight", "blizzard") == "blizzard"  # Blizzaga's config untouched


def test_death_screen_text():
    """23:27: the dimmed death screen read as HP 82 %; the red "You have died" says it."""
    import glob

    from bot.config import ROOT
    from bot.vision.orbs import died_text

    assert died_text(cv2.imread(str(ROOT / "fixtures" / "death" / "died_throatcutter_20261205-232801.png")))
    others = sorted(glob.glob(str(ROOT / "fixtures" / "labeled" / "*" / "*.png")))
    others = list(others)
    assert others and not any(died_text(cv2.imread(p)) for p in others)
