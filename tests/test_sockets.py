"""Socketed runes and gems: the save holds no stats for them; bot/sockets.py reads gems.txt by the parent's slot."""
import struct

from bot import mf, sockets


def _c(code: str) -> int:
    return struct.unpack("<I", code.ljust(4).encode("latin-1"))[0]


def _item(code, socks):
    return {"code": _c(code), "stats": [], "sockets": [{"code": _c(s), "stats": []} for s in socks]}


def _named(stats):
    from bot.gear import Tables
    from bot.sockets import _work

    names = Tables(_work()).stat
    return sorted((names[s["id"]], s["value"]) for s in stats)


def test_spirit_in_a_shield_gives_35_cold_light_poison():  # Myrissa's Spirit Monarch, 2026-12-11
    got = dict(_named(sockets.socket_bonus(_item("uit", ["r07", "r10", "r09", "r11"]))))
    assert got["coldresist"] == got["lightresist"] == got["poisonresist"] == 35
    assert "fireresist" not in got


def test_same_runes_in_armor_give_30():
    got = dict(_named(sockets.socket_bonus(_item("uhn", ["r07", "r10", "r09"]))))
    assert got["coldresist"] == got["lightresist"] == got["poisonresist"] == 30


def test_ist_in_shako_counts_toward_mf():
    shako = _item("uap", ["r24"])
    shako["stats"] = [{"id": mf.MF_STAT, "layer": 0, "value": 50}]
    assert mf.item_mf(shako) == 75


def test_jewels_and_unsocketed_items_add_nothing_here():
    assert sockets.socket_bonus(_item("uit", ["jew"])) == []
    assert sockets.socket_bonus({"code": _c("uit"), "stats": []}) == []
