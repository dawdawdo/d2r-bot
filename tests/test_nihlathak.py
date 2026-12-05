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
