"""Cube planning: which upgrades to transmute, given stash counts. Pure: no game, no pixels.

Stephen 2026-11-07: cube gems and runes, keep 5 of each lower gem and rune for odds and ends, runes up through
Fal (2026-11-17: through Ist; Ist and up never go in). 2026-12-04: every rune keeps 15 and anything beyond 15 is cubed,
"any rune" (Ist..Cham too). Rune recipes take gems, so those come first. Recipes (offline D2R, all of them available,
checked against cubemain.txt 2026-12-04):
  3 runes -> next rune, El..Lem; from Thul each also takes a gem (RUNE_GEM); from Pul up 2 runes (RUNES_IN)
  3 gems -> next grade, chipped..flawless -> perfect, skulls too; up to TOP_GRADE
"""
from __future__ import annotations

from collections import Counter

RUNES = ["El", "Eld", "Tir", "Nef", "Eth", "Ith", "Tal", "Ral", "Ort", "Thul", "Amn", "Sol", "Shael", "Dol",
         "Hel", "Io", "Lum", "Ko", "Fal", "Lem", "Pul", "Um", "Mal", "Ist", "Gul", "Vex", "Ohm", "Lo", "Sur",
         "Ber", "Jah", "Cham", "Zod"]
COLORS = ["Amethyst", "Topaz", "Sapphire", "Emerald", "Ruby", "Diamond", "Skull"]
GRADES = ["Chipped", "Flawed", "", "Flawless", "Perfect"]


def gem(grade: str, color: str) -> str:
    return f"{grade} {color}".strip()


GEM_LADDERS = [[gem(g, c) for g in GRADES] for c in COLORS]
RUNE_GEM = {  # rune -> the gem its upgrade also takes
    "Thul": gem("Chipped", "Topaz"), "Amn": gem("Chipped", "Amethyst"), "Sol": gem("Chipped", "Sapphire"),
    "Shael": gem("Chipped", "Ruby"), "Dol": gem("Chipped", "Emerald"), "Hel": gem("Chipped", "Diamond"),
    "Io": gem("Flawed", "Topaz"), "Lum": gem("Flawed", "Amethyst"), "Ko": gem("Flawed", "Sapphire"),
    "Fal": gem("Flawed", "Ruby"), "Lem": gem("Flawed", "Emerald"), "Pul": gem("Flawed", "Diamond"),
    "Um": gem("", "Topaz"), "Mal": gem("", "Amethyst"), "Ist": gem("", "Sapphire"), "Gul": gem("", "Ruby"),
    "Vex": gem("", "Emerald"), "Ohm": gem("", "Diamond"), "Lo": gem("Flawless", "Topaz"),
    "Sur": gem("Flawless", "Amethyst"), "Ber": gem("Flawless", "Sapphire"), "Jah": gem("Flawless", "Ruby"),
    "Cham": gem("Flawless", "Emerald"),
}
RUNES_IN = {r: 2 for r in RUNES[RUNES.index("Pul"):RUNES.index("Zod")]}  # runes per upgrade: 3 up to Lem, 2 from Pul up
FOR_RUNES = set(RUNE_GEM.values())  # the gems rune recipes take: they may use them down to 0 (gem_keep)
GEM_RESERVE = 10  # gem -> next grade keeps this many of every gem, each color and grade (Stephen 2026-11-17; was 5,
                  # and 30 for rune-recipe gems after Flawed Sapphire sat at 99 on 2026-11-15)
KEEP = 15  # runes kept of each kind; the rest cube up (Stephen 2026-12-04: "preserve 15 of each rune"; was 5)
GEM_KEEP = 0  # recipe gems kept back from rune recipes: none (Stephen 2026-11-09: "runes first, then gems"; at 5,
              # Amn piled up waiting on a 6th Chipped Amethyst)
STACK_MAX = 99  # a stash stack holds 99 (Stephen 2026-10-31); a result past that stays in the cube and stops cubing
# Stephen 2026-12-04: "I think I'm good on Hel runes now ... preserve 15 of each rune"; "This is for any rune - cube
# anything beyond 15". So no held runes, no per-rune overrides and no ceiling below Zod. Before: 12-01 to 12-04 Hel
# and Ist were the stopping runes (Sol, Shael, Dol kept 0 so they all went into Hel; Hel and Ist+ never inputs);
# 11-25 to 12-01 Tal, Ort, Thul, Amn were held for Spirit / Call to Arms rerolls.
TOP_RUNE = "Zod"  # the highest rune cubing makes (12-01 to 12-04: Ist)
BOTTOM_RUNE = "El"  # the lowest rune cubed (11-25 to 12-01 Ith; 11-21 to 11-25 Amn)
KEEP_RUNE: dict[str, int] = {}  # per-rune `keep` overrides (the rest keep KEEP; 12-01 to 12-04 Sol, Shael, Dol: 0)
HOLD = frozenset()  # never inputs though below TOP_RUNE (config cube.hold; 12-01 to 12-04 Hel)
NEVER_FROM = "Zod"  # runes from here up are never cube inputs, whatever `top` says (11-17 to 12-04: Ist)
TOP_GRADE = "Flawless"  # the highest gem grade cubing makes (Stephen keeps flawless gems: Lo+ upgrades take them)


def plan(counts: dict[str, int], keep: int = KEEP, top: str = TOP_RUNE,
         top_grade: str = TOP_GRADE, stack_max: int = STACK_MAX, gem_keep: int = GEM_KEEP,
         reserve: int = GEM_RESERVE, bottom: str = "El", hold=frozenset(),
         keep_rune: dict[str, int] | None = None) -> list[tuple[dict[str, int], str]]:
    """Transmutes in order, each ({input: n}, output). `counts` names runes and gems as in RUNES / gem();
    missing names count 0. Runes first, bottom up, so what one step makes feeds the next; gems after, with
    whatever the runes left, each keeping `reserve` (runes keep `keep`); repeated until nothing changes.
    Runes in `hold` are never inputs (they pile up; the rune below still cubes into them). `keep_rune`: per-rune
    overrides of `keep`."""
    kr = keep_rune or {}
    have = dict(counts)
    steps: list[tuple[dict[str, int], str]] = []

    def n(name: str) -> int:
        return have.get(name, 0)

    def do(inputs: dict[str, int], out: str) -> None:
        for k, v in inputs.items():
            have[k] = n(k) - v
        have[out] = n(out) + 1
        steps.append((inputs, out))

    last = min(RUNES.index(top), RUNES.index(NEVER_FROM))
    grades = GRADES.index("" if top_grade == "Normal" else top_grade) + 1
    while True:
        before = len(steps)
        for i in range(RUNES.index(bottom), last):
            rune, nxt = RUNES[i], RUNES[i + 1]
            if rune in hold:
                continue
            g = RUNE_GEM.get(rune)
            k = RUNES_IN.get(rune, 3)
            while n(rune) - k >= kr.get(rune, keep) and (g is None or n(g) - 1 >= gem_keep) and n(nxt) < stack_max:
                do({rune: k, g: 1} if g else {rune: k}, nxt)
        for ladder in GEM_LADDERS:
            for low, high in zip(ladder[:grades], ladder[1:grades]):
                while n(low) - 3 >= reserve and n(high) < stack_max:
                    do({low: 3}, high)
        if len(steps) == before:
            return steps


def gem_short(counts: dict[str, int], steps, keep: int = KEEP, top: str = TOP_RUNE,
              gem_keep: int = GEM_KEEP, hold=frozenset(), keep_rune: dict[str, int] | None = None) -> dict[str, tuple]:
    """Runes the plan leaves with enough to cube but too few of their recipe gem: {rune: (runes, gem, gems)}.
    (2026-11-09 Stephen: "a lot of Amn not being cubed": Amn takes a Chipped Amethyst, kept at `keep`.)"""
    have = Counter(counts)
    for inputs, out in steps:
        have.subtract(inputs)
        have[out] += 1
    out = {}
    for rune in RUNES[:RUNES.index(top)]:
        if rune in hold:
            continue
        g = RUNE_GEM.get(rune)
        if g and have[rune] - RUNES_IN.get(rune, 3) >= (keep_rune or {}).get(rune, keep) and have[g] - 1 < gem_keep:
            out[rune] = (have[rune], g, have[g])
    return out
