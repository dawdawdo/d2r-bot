"""Unclaimed quest rewards, unfinished quests and missing waypoints per character, from the parsed saves.

Stephen 2026-12-17: a chart at the bottom of the site's Plan tab. bot.armory.build() adds summary() to pagedata.json as
`todo`, so it updates by itself whenever the armory rebuilds (any save change). Read only, like the rest of the
armory: it uses the dicts bot.d2save.read_d2s() returns.

A quest counts as done when its flags have REWARD_GRANTED. REWARD_PENDING means the quest is done and the reward is
still waiting at an NPC (Larzuk's socket, Charsi's imbue, Akara's respec, ...). Neither flag: the quest isn't done.
"""
from __future__ import annotations

from . import d2save

DIFFS = (("normal", "N"), ("nightmare", "NM"), ("hell", "H"))
MIN_LEVEL = 75  # leveling characters have every quest open: listing them would bury the useful rows

# quest -> (column key, what to do) for rewards that wait at an NPC
REWARDS = {
    "siege_on_harrogath": ("socket", "Larzuk: socket an item (Harrogath)"),
    "akara_respec": ("respec", "Akara: free respec (Rogue Encampment)"),
    "tools_of_the_trade": ("imbue", "Charsi: imbue a rare (Rogue Encampment)"),
    "betrayal_of_harrogath": ("name", "Anya: personalize an item (Harrogath)"),
    "den_of_evil": ("other", "Akara: skill point"),
    "radaments_lair": ("other", "Radament: skill point (Book of Skill, Sewers 3)"),
    "lam_esens_tome": ("other", "Alkor: 5 stat points (Lam Esen's Tome)"),
    "the_golden_bird": ("other", "Alkor: Potion of Life (+20 life)"),
    "the_fallen_angel": ("other", "Tyrael: 2 skill points"),
    "rescue_on_mount_arreat": ("other", "Qual-Kehk: 3 runes"),
    "prison_of_ice": ("other", "Malah: Scroll of Resistance"),
}
NAMES = {  # quest key -> name in the quest log
    "den_of_evil": "Den of Evil", "sisters_burial_grounds": "Sisters' Burial Grounds",
    "tools_of_the_trade": "Tools of the Trade", "the_search_for_cain": "The Search for Cain",
    "the_forgotten_tower": "The Forgotten Tower", "sisters_to_the_slaughter": "Sisters to the Slaughter",
    "radaments_lair": "Radament's Lair", "the_horadric_staff": "The Horadric Staff", "tainted_sun": "Tainted Sun",
    "arcane_sanctuary": "Arcane Sanctuary", "the_summoner": "The Summoner", "the_seven_tombs": "The Seven Tombs",
    "lam_esens_tome": "Lam Esen's Tome", "khalims_will": "Khalim's Will",
    "blade_of_the_old_religion": "Blade of the Old Religion", "the_golden_bird": "The Golden Bird",
    "the_blackened_temple": "The Blackened Temple", "the_guardian": "The Guardian",
    "the_fallen_angel": "The Fallen Angel", "terrors_end": "Terror's End", "hellforge": "Hell's Forge",
    "siege_on_harrogath": "Siege on Harrogath", "rescue_on_mount_arreat": "Rescue on Mount Arreat",
    "prison_of_ice": "Prison of Ice", "betrayal_of_harrogath": "Betrayal of Harrogath (Nihlathak)",
    "rite_of_passage": "Rite of Passage", "eve_of_destruction": "Eve of Destruction",
}
WP_NAMES = {
    "JAIL_LEVEL1": "Jail 1", "CATACOMBS_LEVEL2": "Catacombs 2", "SEWERS_LEVEL2": "Sewers 2",
    "HALLS_OF_THE_DEAD_LEVEL2": "Halls of the Dead 2", "PALACE_CELLAR_LEVEL1": "Palace Cellar 1",
    "DURANCE_OF_HATE_LEVEL2": "Durance 2", "WORLDSTONE_KEEP_LEVEL2": "Worldstone Keep 2",
    "THE_PANDEMONIUM_FORTRESS": "Pandemonium Fortress", "THE_ANCIENTS_WAY": "Ancients' Way", "HALLS_OF_PAIN": "Halls of Pain",
    "CITY_OF_THE_DAMNED": "City of the Damned", "RIVER_OF_FLAME": "River of Flame", "CANYON_OF_THE_MAGI": "Canyon of the Magi",
    "ROGUE_ENCAMPMENT": "Rogue Encampment",
}


def _flags(v) -> set[str]:
    return set(str(v or "").split(" | ")) - {""}


def _wp_name(code: str) -> str:
    return WP_NAMES.get(code) or code.replace("_", " ").title()


def character(name: str, save: dict) -> dict:
    c = save["character"]
    out = {"n": c.get("name") or name, "cls": c.get("class"), "lvl": c.get("level"),
           "socket": [], "respec": [], "imbue": [], "name": [], "other": [], "quests": [], "wp": {}}
    for diff, d in DIFFS:
        q = save["quests"][diff]
        for act in ("act1", "act2", "act3", "act4", "act5"):
            for key, v in q[act].items():
                f = _flags(v)
                if key in REWARDS and "REWARD_PENDING" in f:
                    col, what = REWARDS[key]
                    out[col].append(d if col != "other" else f"{d}: {what}")
                elif key in NAMES and not f & {"REWARD_GRANTED", "REWARD_PENDING"}:
                    out["quests"].append(f"{d}: {NAMES[key]} (Act {act[-1]})")
        w = save["waypoints"][diff]
        missing = []
        for i, (count, fmt) in enumerate(d2save.WP_ACTS):
            have = _flags(w.get(f"act{i + 1}"))
            missing += [_wp_name(x) for x in fmt((1 << count) - 1).split(" | ") if x not in have]
        if missing:
            out["wp"][d] = missing
    return out


def summary(saves: dict[str, dict], min_level: int = MIN_LEVEL) -> dict:
    """`todo` for pagedata.json from {file stem: parsed .d2s} (D2R leaves the name field empty, so the file name it
    is): one row per character at min_level or above, highest level first."""
    rows = [character(n, s) for n, s in saves.items() if (s["character"].get("level") or 0) >= min_level]
    rows.sort(key=lambda r: (-(r["lvl"] or 0), r["n"] or ""))
    return {"min_level": min_level, "chars": rows}
