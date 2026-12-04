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
