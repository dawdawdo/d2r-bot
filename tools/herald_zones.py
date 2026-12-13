"""Herald spawning zones: which areas share one zone-completion counter (Stephen 2026-12-13: a reference table for
the site's Heralds tab). Read from the game's own data, so it follows patches:

  python tools/herald_zones.py [--game DIR] [--out FILE]

- data/hd/global/excel/desecratedzones.json: each Terror Zone's levels and their zone_data_id. Levels that share a
  zone_data_id are one Herald zone (Pavke's guide, tools/herald_markov.py). Levels with no zone_data_id are listed apart.
- data/global/excel/levels.txt + data/local/lng/strings/levels.json: level ids to the names the game shows.
- Average monster counts per Herald zone: Pavke's table (the same numbers as tools/herald_markov.py ZONES); tier-5
  Heralds per clear from herald_markov.zone() starting at tier 5.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "armory"))
sys.path.insert(0, str(ROOT / "tools"))

GAME = "/home/stephen/Games/Diablo II Resurrected"
OUT = ROOT.parent / "convergentblue" / "src" / "data" / "herald_zones.json"

# Pavke's average monsters per Herald zone (tools/herald_markov.py ZONES), by zone_data_id
MONSTERS = {
    "Act1-BurialGrounds": 203, "Act1-Catacombs": 374, "Act1-ColdPlains": 209, "Act1-ColdPlains-Cave": 181,
    "Act1-DarkWood": 233, "Act1-DarkWood-Cave": 255, "Act1-BloodMoor": 113, "Act1-BloodMoor-Cave": 67,
    "Act1-Barracks": 102, "Act1-Jail": 252, "Act1-MooMooFarm": 501, "Act1-Tristram": 229,
    "Act1-Tower-Wilderness": 199, "Act1-Tower-Cave": 178, "Act1-Tower": 260, "Act1-Monastery-Wilderness": 278,
    "Act1-Monastery-Cave": 223, "Act2-Sewers": 315, "Act2-RockyWaste": 152, "Act2-RockyWaste-Tomb": 115,
    "Act2-DryHills": 147, "Act2-DryHills-Tomb": 352, "Act2-FarOasis": 200, "Act2-FarOasis-LairA": 129,
    "Act2-FarOasis-LairB": 98, "Act2-FarOasis-LairC": 83, "Act2-LostCity": 168, "Act2-LostCity-Tomb": 221,
    "Act2-LostCity-Sewer": 106, "Act2-TalRashas": 182, "Act2-ArcaneSanctuary-Harem": 84,
    "Act2-ArcaneSanctuary-Basement": 247, "Act2-ArcaneSanctuary": 469, "Act3-SpiderForest": 341,
    "Act3-SpiderForest-Cave1": 63, "Act3-SpiderForest-Cave2": 61, "Act3-GreatMarsh": 326, "Act3-FlayerJungle": 475,
    "Act3-FlayerJungle-Dungeon1": 187, "Act3-FlayerJungle-Dungeon2": 212, "Act3-Kurast1": 115, "Act3-Kurast2": 148,
    "Act3-Kurast3": 135, "Act3-KurastSewer": 188, "Act3-KurastTemple": 170, "Act3-Travincal": 110,
    "Act3-DuranceOfHate": 409, "Act4_OuterSteppes1": 187, "Act4_OuterSteppes2": 193, "Act4-RiverOfFlame1": 211,
    "Act4-RiverOfFlame2": 231, "Act4-ChaosSanctuary": 189, "Act5-BloodyFoothils1": 488, "Act5-BloodyFoothils2": 339,
    "Act5-BloodyFoothils3": 117, "Act5-ArreatPlateau1": 277, "Act5-ArreatPlateau2": 87,
    "Act5-CrystallinePassage1": 146, "Act5-CrystallinePassage2": 203, "Act5-Halls1": 414, "Act5-Halls2": 405,
    "Act5-Halls3": 178, "Act5-GlacialTrail": 233, "Act5-AncientsWay": 281, "Act5-FrozenTundra1": 374,
    "Act5-FrozenTundra2": 115, "Act5-WorldstoneKeep": 580,
}
# The seven Tal Rasha's Tombs: one is the real tomb (Duriel's), and which one changes every game
TOMBS = {"small": 124, "big": 270, "real": 390}
TZ_NAMES = {  # descriptive names for each Terror Zone (the areas it covers), by its json id
    "Act1-Catacombs": "Cathedral and Catacombs", "Act1-Jail": "Barracks and Jail", "Act1-MooMooFarm": "The Secret Cow Level",
    "Act1-Tristram": "Tristram", "Act1-Tower": "Black Marsh and Forgotten Tower", "Act1-Monastery": "Tamoe Highland and Pit",
    "Act1-ColdPlains": "Cold Plains and Cave", "Act1-DarkWood": "Dark Wood and Underground Passage",
    "Act1-BloodMoor": "Blood Moor and Den of Evil", "Act1-BurialGrounds": "Burial Grounds, Crypt and Mausoleum",
    "Act2-Sewers": "Lut Gholein Sewers", "Act2-RockyWaste": "Rocky Waste and Stony Tomb",
    "Act2-DryHills": "Dry Hills and Halls of the Dead", "Act2-FarOasis": "Far Oasis and Maggot Lair",
    "Act2-LostCity": "Lost City, Valley of Snakes, Claw Viper Temple and Ancient Tunnels", "Act2-TalRashas": "Canyon of the Magi and Tal Rasha's Tombs",
    "Act2-ArcaneSanctuary": "Arcane Sanctuary, Harem and Palace Cellar", "Act3-SpiderForest": "Spider Forest and Spider Cavern",
    "Act3-GreatMarsh": "Great Marsh", "Act3-FlayerJungle": "Flayer Jungle and Flayer Dungeon", "Act3-Kurast": "Kurast: Lower, Bazaar, Upper, Causeway, Sewers and Temples",
    "Act3-Travincal": "Travincal", "Act3-DuranceOfHate": "Durance of Hate", "Act4_OuterSteppes": "Outer Steppes and Plains of Despair",
    "Act4-RiverOfFlame": "City of the Damned and River of Flame", "Act4-ChaosSanctuary": "Chaos Sanctuary",
    "Act5-BloodyFoothils": "Bloody Foothills, Frigid Highlands and Abaddon", "Act5-ArreatPlateau": "Arreat Plateau and Pit of Acheron",
    "Act5-CrystallinePassage": "Crystalline Passage and Frozen River", "Act5-Halls": "Nihlathak's Temple and Halls",
    "Act5-GlacialTrail": "Glacial Trail and Drifter Cavern", "Act5-AncientsWay": "Ancients' Way and Icy Cellar",
    "Act5-FrozenTundra": "Frozen Tundra and Infernal Pit", "Act5-WorldstoneKeep": "Worldstone Keep, Throne of Destruction and Worldstone Chamber",
}


# Waypoint order through each act (one game, every act terrorized with a shard): the route the Heralds tab simulates.
# zone_data_ids; "Act2-TalRashas-Tomb" stands for the seven tombs, simulated one after another.
ROUTE = {
    1: ["Act1-BloodMoor", "Act1-BloodMoor-Cave", "Act1-ColdPlains", "Act1-ColdPlains-Cave", "Act1-BurialGrounds",
        "Act1-Tristram", "Act1-DarkWood", "Act1-DarkWood-Cave", "Act1-Tower-Wilderness", "Act1-Tower-Cave", "Act1-Tower",
        "Act1-Monastery-Wilderness", "Act1-Monastery-Cave", "Act1-Barracks", "Act1-Jail", "Act1-Catacombs",
        "Act1-MooMooFarm"],
    2: ["Act2-Sewers", "Act2-RockyWaste", "Act2-RockyWaste-Tomb", "Act2-DryHills", "Act2-DryHills-Tomb", "Act2-FarOasis",
        "Act2-FarOasis-LairA", "Act2-FarOasis-LairB", "Act2-FarOasis-LairC", "Act2-LostCity", "Act2-LostCity-Sewer",
        "Act2-LostCity-Tomb", "Act2-ArcaneSanctuary-Harem", "Act2-ArcaneSanctuary-Basement", "Act2-ArcaneSanctuary",
        "Act2-TalRashas", "Act2-TalRashas-Tomb"],
    3: ["Act3-SpiderForest", "Act3-SpiderForest-Cave1", "Act3-SpiderForest-Cave2", "Act3-GreatMarsh", "Act3-FlayerJungle",
        "Act3-FlayerJungle-Dungeon1", "Act3-FlayerJungle-Dungeon2", "Act3-Kurast1", "Act3-Kurast2", "Act3-Kurast3",
        "Act3-KurastSewer", "Act3-KurastTemple", "Act3-Travincal", "Act3-DuranceOfHate"],
    4: ["Act4_OuterSteppes1", "Act4_OuterSteppes2", "Act4-RiverOfFlame1", "Act4-RiverOfFlame2", "Act4-ChaosSanctuary"],
    5: ["Act5-BloodyFoothils1", "Act5-BloodyFoothils2", "Act5-BloodyFoothils3", "Act5-ArreatPlateau1", "Act5-ArreatPlateau2",
        "Act5-CrystallinePassage1", "Act5-CrystallinePassage2", "Act5-GlacialTrail", "Act5-Halls1", "Act5-Halls2",
        "Act5-Halls3", "Act5-FrozenTundra1", "Act5-FrozenTundra2", "Act5-AncientsWay", "Act5-WorldstoneKeep"],
}
SOURCE_URL = "https://www.reddit.com/r/Diablo_2_Resurrected/wiki/pavkes-guides/how-do-heralds-work/"


def t5_per_clear(n: int) -> float:
    import herald_markov as hm

    return float(hm.zone(hm.start(5), n)[1][5])


def build(game: str) -> dict:
    import casc

    st = casc.Storage(game)
    try:
        dz = json.loads(st.read("data:data\\hd\\global\\excel\\desecratedzones.json").decode("utf-8-sig"))
        lv = st.read("data:data\\global\\excel\\levels.txt").decode("latin-1")
        names = {e["Key"]: e["enUS"] for e in json.loads(st.read("data:data\\local\\lng\\strings\\levels.json").decode("utf-8-sig"))}
    finally:
        st.close()
    level = {int(r["Id"]): names.get(r["LevelName"], r["LevelName"])
             for r in csv.DictReader(io.StringIO(lv), delimiter="\t") if r.get("Id", "").strip().isdigit()}
    acts = {}
    for z in dz["desecrated_zones"][0]["zones"]:
        groups, loose = {}, []
        for l in z["levels"]:
            zid = l.get("zone_data_id")
            (groups.setdefault(zid, []) if zid else loose).append(level[l["level_id"]])
        herald = []
        tomb = 0
        for zid, areas in groups.items():
            if "TalRashas-Tomb" in zid:
                tomb += 1
                areas = [f"Tal Rasha's Tomb ({tomb} of 7)"]
                n = None
            else:
                n = MONSTERS.get(zid)
            herald.append({"id": zid, "areas": areas, "monsters": n,
                           "t5": round(t5_per_clear(n), 2) if n else None})
        if tomb:  # one row for the seven tombs, with the range
            herald = [h for h in herald if "TalRashas-Tomb" not in h["id"]] + [{
                "id": "Act2-TalRashas-Tomb", "areas": ["Each of the 7 Tal Rasha's Tombs (one counter per tomb)"],
                "monsters": f"{TOMBS['small']}–{TOMBS['real']}",
                "t5": f"{t5_per_clear(TOMBS['small']):.2f}–{t5_per_clear(TOMBS['real']):.2f}",
                "note": "Five small tombs (about 124 monsters), one big (about 270) and the real one with Duriel (about 390)."}]
        act = int(z["id"][3])
        acts.setdefault(act, []).append({"id": z["id"], "name": TZ_NAMES.get(z["id"], z["id"]), "herald": herald,
                                         "loose": loose})
    import herald_markov as hm

    stops = {}
    for a, zs in acts.items():
        for z in zs:
            for h in z["herald"]:
                parts = ([TOMBS["small"]] * 5 + [TOMBS["big"], TOMBS["real"]]) if h["id"] == "Act2-TalRashas-Tomb" else [h["monsters"]]
                stops[h["id"]] = {"id": h["id"], "tz": z["name"], "areas": h["areas"], "parts": parts}
    route = [{"act": a, "stops": [stops[i] for i in ids],
              "loose": [x for z in acts[a] for x in z["loose"]]} for a, ids in ROUTE.items()]
    missing = set(stops) - {i for ids in ROUTE.values() for i in ids}
    if missing:
        raise SystemExit(f"Herald zones missing from ROUTE: {sorted(missing)}")
    return {"source": "desecratedzones.json, levels.txt, strings/levels.json (game data); monster counts: Pavke's Herald guide",
            "source_url": SOURCE_URL,
            "model": {"tiers": {t: dict(zip(("slope", "midpoint", "asymptote", "shift"), hm.P[t])) for t in hm.P},
                      "drop": {t: hm.DROP[t] for t in hm.DROP}},
            "acts": [{"act": a, "zones": zs} for a, zs in sorted(acts.items())], "route": route}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", default=GAME)
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args()
    data = build(a.game)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    n = sum(len(z["herald"]) for act in data["acts"] for z in act["zones"])
    print(f"{a.out}: {sum(len(x['zones']) for x in data['acts'])} terror zones, {n} Herald zone rows")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
