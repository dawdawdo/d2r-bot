"""What socketed runes and gems add to the item they sit in.

The save stores no stats for a socketed rune or gem: the game looks the bonus up in gems.txt, by the parent's kind
(weapon, helm/body armor, shield). A runeword's own stats are in `runeword_stats`, but its runes' bonuses are not
(2026-12-11: Myrissa's Spirit shield gives +35 cold, lightning and poison res from Thul, Ort and Tal, and nothing
showed it; Blizzaga's Shako with Ist read as 50 % MF, not 75). Jewels carry their own stats in the save, so
they are not handled here.

`socket_bonus(item)` returns stat dicts shaped like d2save's ({"id", "layer", "value"}). Tables come from the
armory bundle (armory/work/xl/ for gems.txt and stat ids, txt105/ for item kinds); bot.d2save.tables() extracts them.
"""
from __future__ import annotations

import csv
import logging
import struct
from functools import lru_cache
from pathlib import Path

log = logging.getLogger(__name__)

# gems.txt property code -> stat name(s) in itemstatcost.txt. The value goes to every stat listed; "/256" marks
# stats the save stores in 1/256 units (life, mana), so the bonus adds cleanly to an item's own. The elemental damage codes are handled separately in _mod().
SIMPLE = {
    "str": ("strength",), "enr": ("energy",), "dex": ("dexterity",), "vit": ("vitality",),
    "hp": ("maxhp/256",), "mana": ("maxmana/256",), "hp%": ("item_maxhp_percent",), "mana%": ("item_maxmana_percent",),
    "ac": ("armorclass",), "ac%": ("item_armor_percent",), "ac-miss": ("armorclass_vs_missile",),
    "att": ("tohit",), "att%": ("item_tohit_percent",), "dmg%": ("item_maxdamage_percent", "item_mindamage_percent"),
    "dmg-min": ("mindamage",), "dmg-max": ("maxdamage",),
    "res-fire": ("fireresist",), "res-ltng": ("lightresist",), "res-cold": ("coldresist",), "res-pois": ("poisonresist",),
    "res-all": ("fireresist", "lightresist", "coldresist", "poisonresist"),
    "res-fire-max": ("maxfireresist",), "res-ltng-max": ("maxlightresist",), "res-cold-max": ("maxcoldresist",),
    "res-pois-max": ("maxpoisonresist",),
    "mag%": ("item_magicbonus",), "gold%": ("item_goldbonus",),
    "lifesteal": ("lifedrainmindam",), "manasteal": ("manadrainmindam",),
    "red-dmg": ("normal_damage_reduction",), "red-dmg%": ("damageresist",), "red-mag": ("magic_damage_reduction",),
    "light": ("item_lightradius",), "regen": ("hpregen",), "regen-mana": ("manarecoverybonus",),
    "balance2": ("item_fastergethitrate",), "swing2": ("item_fasterattackrate",), "block2": ("item_fasterblockrate",),
    "block": ("toblock",), "crush": ("item_crushingblow",), "deadly": ("item_deadlystrike",),
    "openwounds": ("item_openwounds",), "nofreeze": ("item_cannotbefrozen",), "indestruct": ("item_indesctructible",),
    "dmg-to-mana": ("item_damagetomana",), "mana-kill": ("item_manaafterkill",), "ease": ("item_req_percent",),
    "thorns": ("item_attackertakesdamage",), "ignore-ac": ("item_ignoretargetac",), "knock": ("item_knockback",),
    "freeze": ("item_freeze",), "howl": ("item_howl",), "stupidity": ("item_stupidity",),
    "noheal": ("item_preventheal",), "reduce-ac": ("item_fractionaltargetac",),
    "dmg-undead": ("item_undeaddamage_percent",), "att-undead": ("item_undead_tohit",),
    "dmg-demon": ("item_demondamage_percent",), "att-demon": ("item_demon_tohit",),
    "fire-min": ("firemindam",), "fire-max": ("firemaxdam",), "ltng-min": ("lightmindam",), "ltng-max": ("lightmaxdam",),
    "cold-min": ("coldmindam",), "cold-max": ("coldmaxdam",), "cold-len": ("coldlength",),
    "pois-min": ("poisonmindam",), "pois-max": ("poisonmaxdam",), "pois-len": ("poisonlength",),
    "stamdrain": ("item_staminadrainpct",),
}
# "dmg-fire" etc.: min -> <el>mindam, max -> <el>maxdam, param -> <el>length (cold and poison only)
ELEM = {"dmg-fire": "fire", "dmg-ltng": "light", "dmg-cold": "cold", "dmg-pois": "poison"}
SLOT = {"weapon": "weapon", "armor": "helm", "shield": "shield"}  # gems.txt column prefix by parent kind


def _code(c) -> str:
    return struct.pack("<I", c).decode("latin-1").strip() if isinstance(c, int) else str(c or "").strip()


def _read(path: Path) -> list[dict]:
    return list(csv.DictReader(open(path, encoding="latin-1"), delimiter="\t"))


@lru_cache(maxsize=4)
def _tables(work: Path) -> tuple[dict, dict, dict, set]:
    txt, xl = work / "txt105", work / "xl"
    stat_id = {r["Stat"]: int(r["*ID"]) for r in _read(xl / "itemstatcost.txt") if r.get("*ID", "").isdigit()}
    gems = {r["code"]: r for r in _read(xl / "gems.txt") if r.get("code")}
    kind = {}
    for f, k in (("weapons.txt", "weapon"), ("armor.txt", "armor")):
        for r in _read(txt / f):
            if r.get("code"):
                kind[r["code"]] = (k, r.get("type", ""))
    equiv = {r["Code"]: (r.get("Equiv1", ""), r.get("Equiv2", "")) for r in _read(txt / "itemtypes.txt") if r.get("Code")}
    shields = set()
    for t in equiv:  # every item type whose Equiv chain reaches "shld" (shields, paladin shields, necro heads)
        seen, todo = set(), [t]
        while todo:
            x = todo.pop()
            if x in seen or not x:
                continue
            seen.add(x)
            todo.extend(equiv.get(x, ()))
        if "shld" in seen:
            shields.add(t)
    return stat_id, gems, kind, shields


def _work() -> Path:
    from . import d2save
    from .config import ROOT

    d2save.tables()  # extracts txt105/ and xl/ from the armory bundle if they are missing
    return ROOT / "armory" / "work"


def parent_slot(code: str, work: Path | None = None) -> str | None:
    """gems.txt column prefix for an item code: weapon, helm (helms and body armor) or shield; None if unknown."""
    _, _, kind, shields = _tables(work or _work())
    k = kind.get(code)
    if not k:
        return None
    if k[0] == "weapon":
        return "weapon"
    return "shield" if k[1] in shields else "helm"


def _mod(code: str, param: str, lo: int, hi: int, stat_id: dict) -> list[dict]:
    def st(name, v):
        if name.endswith("/256"):
            name, v = name[:-4], v * 256
        if name not in stat_id:
            log.debug("sockets: no stat %s for %s", name, code)
            return None
        return {"id": stat_id[name], "layer": 0, "value": v}

    out = []
    if code in ELEM:
        el = ELEM[code]
        out += [st(el + "mindam", lo), st(el + "maxdam", hi)]
        if el in ("cold", "poison") and param:
            out.append(st(el + "length", int(param)))
    elif code in SIMPLE:
        out += [st(n, hi) for n in SIMPLE[code]]
    else:
        log.debug("sockets: property %s not mapped", code)
    return [s for s in out if s]


def socket_bonus(item: dict, work: Path | None = None) -> list[dict]:
    """Stats the item's socketed runes and gems add (not jewels: their stats are in the save)."""
    socks = [s for s in item.get("sockets") or [] if isinstance(s, dict)]
    if not socks:
        return []
    work = work or _work()
    slot = parent_slot(_code(item.get("code")), work)
    if slot is None:
        return []
    stat_id, gems, _, _ = _tables(work)
    out = []
    for s in socks:
        row = gems.get(_code(s.get("code")))
        if not row:
            continue  # jewel (own stats) or unknown
        for i in (1, 2, 3):
            pc = row.get(f"{slot}Mod{i}Code")
            if pc:
                out += _mod(pc, row.get(f"{slot}Mod{i}Param") or "", int(row.get(f"{slot}Mod{i}Min") or 0),
                            int(row.get(f"{slot}Mod{i}Max") or 0), stat_id)
    return out
