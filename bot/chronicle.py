"""The Chronicle part of the loot filter: show only uniques and sets the Chronicle doesn't have yet.

Used by tools/chronicle_filter.py and the web page. The save folder is only read here, except that
installing goes through tools/install_filter.py (D2R closed, live copy backed up first).

Unidentified items show their base name, so the rules go by base code + rarity. Bases shared by several
uniques show them all. The base is the LIVE filter, so what Stephen changes in the game's editor stays: only
the rules named in GENERATED are replaced (edits to those are lost).

Rule semantics (docs/loot.md): within a rule the equipment* fields AND together and the item* fields are a
separate alternative: rarity + `itemCode` shows every item of that rarity. So gear codes go in `equipmentItemCode`.
"""
from __future__ import annotations

import csv
import io
import json
import os
import struct
import tarfile
from dataclasses import dataclass
from pathlib import Path

from .config import ROOT

MAGIC = bytes.fromhex("c0edeac0")
RECORD = 10
# Runeword ids are mostly 20xxx and 27xxx (bot/rw_targets.py), but one has been 10910 since 2026-12-04, which made every
# parse fail for 8 days (the filter's missing lists went stale). Only require them to be above the unique range.
MAX_SET_ID, MAX_UNIQUE_ID, MIN_RUNEWORD_ID = 139, 437, 438
QUEST = {"Staff of Kings", "Horadric Staff", "Hell Forge Hammer", "KhalimFlail", "SuperKhalimFlail"}
STASH_FILE = "ModernSharedStashSoftCoreV2.d2i"

# Codes with a filter category we've seen work: shown by category instead of by equipmentItemCode.
CATEGORY_OF = {"rin": "rings", "amu": "amule"}
# Not gear: jewels and charms have their own any-rarity item rules; the bot only picks the colors it wants.
ITEM_RULE_CODES = {"jew", "cm1", "cm2", "cm3"}

RUNES = [f"r{i:02d}" for i in range(1, 34)]  # all 33, El to Zod. 2026-12-08 Stephen: "Don't skip anything" (out of Eth;
# skipping runes before left him short). History: 2026-11-25 Stephen: stockpile
# Tal, Ort, Hel; keep Thul and Amn (Spirit / CTA rerolls); Ith cubes into Tal, Ral into Ort (cube.HOLD). 11-21 to 11-25
# Amn up (Thul and Amn were heading for 99). Was all 33: "Stephen needs low ones for cube recipes". 2026-12-03 Stephen:
# El and Eld back on ("Please change the filter"); Tir, Nef, Eth stay hidden.
# Stephen's runeword bases (2026-11-06). Temporary: delete a line when he has enough, then regenerate.
# 2026-11-15: Mancatcher off (Insight needs a polearm; Mancatcher is a spear).
# 2026-11-19: Mage Plate (Enigma, max 3 os) and Dusk Shroud (CoH / Fortitude, 4 os) added: both drop from LK
# chests (chest C tops out at armo75; Archon Plate, qlvl 84, can't drop there).
RUNEWORD_BASES = {
    # 2026-11-23 Stephen: "I don't need so many armors - probably only Archon Plate at this point". Mage Plate, Dusk
    # Shroud and the other elite body armors (added 11-19 for Enigma / CoH / Fortitude) are off.
    "utp": "Archon Plate",
    "ci3": "Diadem",
    # 2026-12-01 Stephen: "let's get those bases back on the list": Damon's Spirit in a Crystal Sword (no Dexterity), and
    # Insight for his merc and Smoked's (Stephen moves Smoked's Insight to Damon's merc for now)
    "crs": "Crystal Sword",
    "9wc": "Grim Scythe",
    "7wc": "Giant Thresher",
    # 2026-12-13 Stephen: Mosaic claws for more +skills. ThroatCutter's two Mosaics are in Runic Talons (+1 Royal Strike)
    # and Greater Talons (no skills). Runic Talons: the fastest claw (-30) with the best damage of the three-socket
    # elites. The filter can't see the +skills (rolled on white claws, up to three skills): Stephen checks each one.
    "7tw": "Runic Talons",
    # 2026-12-14 Stephen: Flail back on for a second Heart of the Oak (Damon; the stash one is Smoked's). Needs 4 os
    # (Flail max 5); the filter can't see the count. Requirements 41 Str / 35 Dex.
    "fla": "Flail",
    # 2026-12-19 Stephen: "add a rondache base to the filter - I want to make him a 2nd spirit" (Smoked: Spirit is
    # Tal Thul Ort Amn, 4 os; every Paladin shield can roll 4). All three tiers; the Targe already shows (Chronicle queue).
    "pa2": "Rondache",
    "pa7": "Akaran Rondache",
    "pac": "Sacred Rondache",
}
# 2026-11-30 off (Stephen: "remove any bases ... that I don't need to search for anymore"; the Chronicle queue's
# next base is the Hunter's Bow): Monarch (added back 11-25 for a 35 % FCR Spirit: Blizzaga has one now), Grim Scythe +
# Giant Thresher (Insight: level-17 Meditation on Blizzaga's merc, a spare 14 for Smoked's), Flail (Call to Arms: a
# 5-socket one is in the stash for Smoked's swap; Ohm comes from 4 Gul).
# Normal quality shows for all of them. Stephen wants these for socketing, and the cube's recipe doesn't take
# superiors. Diadems are the exception: they're for Charsi's imbue, which does.
SUPERIOR_BASES = {"ci3", "7tw", "pa2", "pa7", "pac"}

RULE_UNIQUES = "Show Chronicle missing uniques"
RULE_SETS = "Show Chronicle missing sets"
RULE_AMULETS = "Show unique amulets"
# Stephen 2026-12-01: "add magic amulets to the loot filter. I want to try doing a crafted Mara's" (cube: magic amulet +
# jewel + Ral + perfect amethyst = Caster Amulet). Shown for his own play; the bot still picks only blue "Charm" labels.
RULE_MAGIC_AMULETS = "Show magic amulets"
RULE_SET_CATEGORIES = "Show missing set jewelry"  # names over ~32 chars get dropped by the game
RULE_JEWELS = "Show jewels"
RULE_RUNES = "Show all runes"
RULE_BASES = "Show runeword bases"
RULE_SOCKETED_BASES = "Show socketed runeword bases"
RULE_SUPERIOR_BASES = "Show superior runeword bases"
RULE_SOCKETED_SUPERIOR_BASES = "Show socketed superior bases"
RULE_RW_TARGETS = "Show Chronicle RW bases"  # bot/rw_targets.py: one queue step's base at a time
RULE_SOCKETED_RW_TARGETS = "Show socketed Chronicle RW bases"
RULE_TARGETS = "Show target uniques"
RULE_TARGET_RINGS = "Show target rings (SoJ)"
RULE_TARGET_SETS = "Show target set items"
RULE_HIDE_CAPPED = "Hide capped essences"
# Misc items hidden outright (no show rule matches them). Stephen 2026-11-29: "I am capped on essences of suffering (from
# Andariel). that's fine, but there's no need to collect them anymore (maybe ever)". The other three essences stay.
# 2026-12-17: Charged Essence of Hatred at 99 too; LK drops them, and 17 filled Blizzaga's inventory (runes left on
# the floor all night), since the stowaway never drops orange stack items.
HIDE_CAPPED = {"tes": "Twisted Essence of Suffering (Andariel, Duriel)",
               "ceh": "Charged Essence of Hatred (Act III bosses, LK)"}
# Uniques shown whether or not the Chronicle has them (Stephen 2026-11-25: "leave some uniques on the target loot list
# even if they are already in my chronicle. For instance, SoJ, Andariel's visage"). By base code: a base shared by
# several uniques shows them all. Unique rings (SoJ, Bul-Kathos, Raven Frost, Dwarf Star) have their own category rule
# (RULE_TARGET_RINGS), unique amulets (Mara's, Highlord's) RULE_AMULETS; charms and jewels show at any rarity.
TARGET_UNIQUES = {
    "usk": "Andariel's Visage",
    "uap": "Harlequin Crest (Shako)",
    "umc": "Verdungo's Hearty Cord",
    "zhb": "Thundergod's Vigor",
    "xtb": "War Traveler",
    "uhm": "Nightwing's Veil (Veil of Steel shares the base)",
    "uhb": "Shadow Dancer",
    # Smoked's best in slot (Stephen 2026-11-28: "create a best in slot workup for him and we'll just target that"):
    # stays shown after the Chronicle records it, until he wears one. Bul-Kathos' ring: the unique-ring rule; Aldur's:
    # TARGET_SETS; War Traveler (alt boots) shares xtb above.
    "pa9": "Herald of Zakarum (+2 Paladin, +2 Combat skills, +50 all res): Smoked's shield",
    # Smoked's upgrades as they come, on the way to the best in slot (Stephen 2026-11-28: "if there are better interim
    # items, I would like to keep those"). All four are in the Chronicle; none is in the stash. His fire res is 60.
    "ulg": "Laying of Hands (+50% fire res): over Magefist while Smoked has Spirit (FCR 85, still the 75 breakpoint)",
    "lbt": "Hotspur (+45% fire res, +15% max fire res): over Goblin Toe until Aldur's",
    "xlb": "Infernostride (+30% fire res, +10% max fire res): over Goblin Toe until Aldur's",
    "xvb": "Waterwalk (+45-65 life, +5% max fire res, 20% FRW): over Goblin Toe until Aldur's",
    # Magic find best in slot (Stephen 2026-12-12: "add best in slot items for magic finding ... like chance guards and
    # goldwrap"). Shako, War Traveler above; Nagelring / Constricting Ring: unique-ring rule; Gheed's: Show charms.
    "mgl": "Chance Guards (25-40% MF, 200% gold)",
    "tbl": "Goldwrap (30% MF, 50-80% gold, 10% IAS)",
    "oba": "The Oculus (50% MF, +3 Sorceress, 30% FCR)",
}
# Set items shown whether or not the Chronicle has them, by base code (same idea as TARGET_UNIQUES).
TARGET_SETS = {
    "xtb": "Aldur's Advance (+40-50% fire res, +50 life, 40% FRW): Smoked's boots (Blizzaga wears the only one)",
    # Magic find (Stephen 2026-12-12, with TARGET_UNIQUES' MF block): the Tal Rasha pieces that carry MF themselves
    "uth": "Tal Rasha's Howling Wind (88% MF, +40 all res)",
    "zmb": "Tal Rasha's Fire-Spun Cloth (10-15% MF)",
    # (7m7 Immortal King's Stone Crusher removed 2026-12-17: Meph dropped it 12-16, Shamelock has the full set.)
    # Stephen 2026-12-17: "I need it for mercs" (Blizzaga, Damon, Smoked, ThroatCutter mercs wear one; Myrissa's and
    # Shamelock's don't). Death Mask carries no other set or unique.
    "xsk": "Tal Rasha's Horadric Crest (Death Mask): merc helms",
}
# Removed on regenerating. Gems: "Show flawless and perfect gems" (his) plus "Show lower gems" (2026-11-07,
# for cube recipes) are kept as they are; these old names showed the lower grades.
OLD_NAMES = {"Show Chronicle missing set jewelry", "Show all other gems", "Show all Gems", "Show Pul and higher runes"}
GENERATED = {RULE_UNIQUES, RULE_SETS, RULE_AMULETS, RULE_MAGIC_AMULETS, RULE_SET_CATEGORIES, RULE_JEWELS, RULE_RUNES,
             RULE_BASES, RULE_SOCKETED_BASES, RULE_SUPERIOR_BASES, RULE_SOCKETED_SUPERIOR_BASES, RULE_TARGETS,
             RULE_TARGET_RINGS, RULE_TARGET_SETS, RULE_HIDE_CAPPED, RULE_RW_TARGETS, RULE_SOCKETED_RW_TARGETS} | OLD_NAMES


@dataclass
class Chronicle:
    sets: set[int]
    uniques: set[int]
    runewords: set[int]


def parse_chronicle(data: bytes) -> Chronicle:
    """Read the Chronicle section of a shared stash .d2i. Raises ValueError if the layout isn't the known one."""
    at = data.rfind(MAGIC)
    if at < 0:
        raise ValueError("no Chronicle section in this file")
    version, n_sets, n_uniques, n_runewords = struct.unpack_from("<4H", data, at + 4)
    if version != 1:
        raise ValueError(f"unknown Chronicle version {version}")
    # A 20-byte header, then one RECORD per entry: u32 id, u16 the monster that dropped it, u32 first found (minutes
    # since 1970). Until 2026-12-18 this read (u16, u32, u32) from +24, 4 bytes late: every id came out one entry
    # late, so the first set entry (Civerb's Ward, set id 0, Stephen's from 02-20) was lost and a "(0, t, 0)
    # trailer" seemed to sit at the end.
    total = n_sets + n_uniques + n_runewords
    start = at + 20
    if start + total * RECORD + 4 > len(data):
        raise ValueError(f"Chronicle section too short for {total} records")
    ids = [struct.unpack_from("<I", data, start + i * RECORD)[0] for i in range(total)]
    sets, uniques, runewords = ids[:n_sets], ids[n_sets : n_sets + n_uniques], ids[n_sets + n_uniques :]
    if (max(sets, default=0) > MAX_SET_ID or max(uniques, default=0) > MAX_UNIQUE_ID
            or min(runewords, default=MIN_RUNEWORD_ID) < MIN_RUNEWORD_ID):
        raise ValueError(f"Chronicle split looks wrong: {n_sets}/{n_uniques}/{n_runewords}; recheck the format")
    return Chronicle(set(sets), set(uniques), set(runewords))


def load_tables(path: Path) -> tuple[list[dict], list[dict]]:
    """(uniqueitems, setitems) from scanbundle.tgz (read in place, nothing unpacked) or a folder holding the two."""
    def read(name: str) -> str:
        if path.is_dir():
            return (path / name).read_text(encoding="latin-1")
        with tarfile.open(path) as t:
            member = next(m for m in t.getmembers() if m.name.endswith(f"/{name}"))
            return t.extractfile(member).read().decode("latin-1")

    def rows(name: str) -> list[dict]:
        return list(csv.DictReader(io.StringIO(read(name)), delimiter="\t"))

    return rows("uniqueitems.txt"), rows("setitems.txt")


def eligible(rows: list[dict]) -> list[dict]:
    """Items the Chronicle can list, minus the quest items. The game's own total counts those too (403 uniques here)."""
    return [r for r in rows if r.get("spawnable") == "1" and not r.get("disableChronicle")
            and r["*ID"].strip() and r["index"] not in QUEST]  # blank id: the "Expansion" divider row


def missing(uniques: list[dict], sets: list[dict], chron: Chronicle) -> tuple[list[dict], list[dict]]:
    return ([r for r in eligible(uniques) if int(r["*ID"]) not in chron.uniques],
            [r for r in eligible(sets) if int(r["*ID"]) not in chron.sets])


def _show(name: str, **fields) -> dict:
    return {"name": name, "enabled": True, "ruleType": "show", "filterEtherealSocketed": False, **fields}


def _code_rule(name: str, rarity: str, codes: set[str]) -> list[dict]:
    gear = codes - ITEM_RULE_CODES - set(CATEGORY_OF)
    return [_show(name, equipmentRarity=[rarity], equipmentItemCode=sorted(gear))] if gear else []


def build_filter(old: dict, unique_codes: set[str], set_codes: set[str], rw_codes=frozenset()) -> dict:
    """The filter with its generated rules replaced and any old rarity + itemCode rule fixed. Others are untouched."""
    stray = set_codes & ITEM_RULE_CODES
    if stray:
        raise ValueError(f"missing set items on non-gear bases, no rule for them: {sorted(stray)}")
    rules = [dict(r) for r in old["rules"] if r["name"] not in GENERATED]
    for r in rules:  # rarity + itemCode showed every unique and set
        if r["name"] == "Show BiS uniques" and "itemCode" in r:
            del r["itemCode"]
            r["equipmentItemCode"] = ["ulc", "usk", "uvg"]  # amu, jew, cm3: own rules below / Show charms
        elif r["name"] == "Show Tal Rasha Lidless Eye" and "itemCode" in r:
            del r["itemCode"]
            r["equipmentItemCode"] = ["oba"]
    # Jewels count as gear, like charms: "Hide all gear" hides them and an itemCode-only show rule doesn't bring them back
    # (2026-11-26: Stephen found "Show charms" with nothing ticked in the game's editor and ticked them, which wrote
    # equipmentItemCode). Both keys, as his fixed charm rule has
    new = [_show(RULE_JEWELS, equipmentItemCode=["jew"], itemCode=["jew"]),  # Rainbow Facet, rainbow jewels
           _show(RULE_AMULETS, equipmentRarity=["unique"], equipmentCategory=["amule"]),  # Mara's, Highlord's, Atma's
           _show(RULE_MAGIC_AMULETS, equipmentRarity=["magic"], equipmentCategory=["amule"]),  # crafting bases
           _show(RULE_TARGET_RINGS, equipmentRarity=["unique"], equipmentCategory=["rings"])]  # SoJ, BK, Raven Frost
    new += _code_rule(RULE_TARGETS, "unique", set(TARGET_UNIQUES)) + _code_rule(RULE_TARGET_SETS, "set", set(TARGET_SETS))
    if cats := sorted(CATEGORY_OF[c] for c in set_codes & set(CATEGORY_OF)):
        new.append(_show(RULE_SET_CATEGORIES, equipmentRarity=["set"], equipmentCategory=cats))
    new += _code_rule(RULE_UNIQUES, "unique", unique_codes) + _code_rule(RULE_SETS, "set", set_codes)
    new.append(_show(RULE_RUNES, itemCode=RUNES))
    if RUNEWORD_BASES:
        # Stephen's own rule sets filterEtherealSocketed and all others here don't; what it does isn't tested, so one
        # of each: the bases show whichever way it works.
        for plain, socketed, rarity, codes in (
                (RULE_BASES, RULE_SOCKETED_BASES, "normal", set(RUNEWORD_BASES)),
                (RULE_SUPERIOR_BASES, RULE_SOCKETED_SUPERIOR_BASES, "hiQuality", SUPERIOR_BASES & set(RUNEWORD_BASES))):
            if codes:
                bases = dict(equipmentRarity=[rarity], equipmentItemCode=sorted(codes))
                new += [_show(plain, **bases), {**_show(socketed, **bases), "filterEtherealSocketed": True}]
    if rw_codes := set(rw_codes) - set(RUNEWORD_BASES):
        bases = dict(equipmentRarity=["normal"], equipmentItemCode=sorted(rw_codes))
        new += [_show(RULE_RW_TARGETS, **bases), {**_show(RULE_SOCKETED_RW_TARGETS, **bases), "filterEtherealSocketed": True}]
    if HIDE_CAPPED:
        new.append({"name": RULE_HIDE_CAPPED, "enabled": True, "ruleType": "hide", "filterEtherealSocketed": False,
                    "itemCode": sorted(HIDE_CAPPED)})
    return {**old, "rules": rules + new}


def _rule_codes(flt: dict, name: str) -> set[str]:
    return {c for r in flt["rules"] if r["name"] == name for c in r.get("equipmentItemCode", []) + r.get("itemCode", [])}


def up_to_date(flt: dict, unique_codes: set[str], set_codes: set[str], rw_codes=frozenset()) -> bool:
    """Does this filter already show exactly what the Chronicle still needs?"""
    want = build_filter(flt, unique_codes, set_codes, rw_codes)
    if not {r["name"] for r in want["rules"]} <= {r["name"] for r in flt["rules"]}:
        return False  # a generated rule is missing (the ring rule has no codes to compare)
    return all(_rule_codes(flt, n) == _rule_codes(want, n)
               for n in (RULE_UNIQUES, RULE_SETS, RULE_RUNES, RULE_BASES, RULE_SOCKETED_BASES,
                         RULE_SUPERIOR_BASES, RULE_SOCKETED_SUPERIOR_BASES, RULE_TARGETS, RULE_TARGET_RINGS,
                         RULE_TARGET_SETS, RULE_HIDE_CAPPED, RULE_RW_TARGETS, RULE_SOCKETED_RW_TARGETS))


def save_dir(cfg: dict) -> Path:
    return Path(os.path.expandvars(cfg["paths"]["save_dir"]))


def repo_filter(cfg: dict) -> Path:
    return ROOT / "filters" / f"{cfg['loot']['filter_name']}.fltr"


def live_filter(cfg: dict) -> Path:
    return save_dir(cfg) / f"{cfg['loot']['filter_name']}.fltr"


def read_filter(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def report(cfg: dict, stash: Path | None = None, tables: Path | None = None) -> dict:
    """What the Chronicle has and still needs, and whether the installed filter matches."""
    chron = parse_chronicle((stash or save_dir(cfg) / STASH_FILE).read_bytes())
    uniques, sets = load_tables(tables or Path(cfg["loot"]["chronicle_tables"]))
    miss_u, miss_s = missing(uniques, sets, chron)
    unique_codes, set_codes = {r["code"] for r in miss_u}, {r["item"] for r in miss_s}
    live = live_filter(cfg)
    rw = runeword_report(cfg, chron)
    return {
        "uniques": {"found": len(chron.uniques), "total": len(eligible(uniques)), "codes": len(unique_codes)},
        "sets": {"found": len(chron.sets), "total": len(eligible(sets)), "codes": len(set_codes)},
        "runewords": len(chron.runewords),
        "missing_uniques": [{"name": r["index"], "code": r["code"]} for r in miss_u],
        "missing_sets": [{"name": r["index"], "code": r["item"]} for r in miss_s],
        "unique_codes": sorted(unique_codes), "set_codes": sorted(set_codes),
        "up_to_date": live.exists() and up_to_date(read_filter(live), unique_codes, set_codes, set(rw["codes"])),
        "rw": rw, "rw_codes": rw["codes"],
    }


def runeword_report(cfg: dict, chron: Chronicle) -> dict:
    """Runeword part of the Chronicle (bot/rw_targets.py): queue steps, the base codes to show, socketed bases in the
    stash and what they can become. A read failure leaves the queue empty rather than breaking the report."""
    from . import rw_targets as rt

    lcfg = cfg.get("loot") or {}
    try:
        t = rt.load()
        counts, socketed = rt.stash_bases(rt.stash_items(cfg), t, chron.runewords)
        steps = rt.targets(chron.runewords, t, counts, active=lcfg.get("rw_targets_active", rt.ACTIVE),
                           cap=lcfg.get("rw_target_cap", rt.CAP), filter_codes=set(RUNEWORD_BASES))
        return {"missing": len(rt.missing(chron.runewords, t)), "total": len(t.runewords), "steps": steps,
                "codes": sorted(s["code"] for s in steps if s["shown"]), "stash_bases": socketed, "error": None}
    except Exception as e:  # noqa: BLE001 - the uniques/sets report must not depend on this
        return {"missing": None, "total": None, "steps": [], "codes": [], "stash_bases": [], "error": str(e)}
