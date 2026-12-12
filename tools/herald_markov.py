"""Exact Herald spawn Markov chain: expected Heralds per tier and Latent Sunder drops per zone or full game.

Model and numbers from Pavke's "Patch 3.2 Update! Herald spawn mechanics, Sunder drop rates, Shard drop ratio and
more" (r/Diablo_2_Resurrected wiki, Pavke's Guides; updated for 3.3 on 2026-09-21; Stephen saved a copy 2026-12-12):
- Spawn chance per kill, by the tier that spawns next: y% = a / (1 + e^(-m(x - x0))) + k (clamped at 0), where x is
  the zone completion percentage, floor(100 * kills / monsters). Checked against the guide's cow example: 70% gives 1.764%.
- After a spawn the tier goes up (5 stays 5) and the kill count goes back to 0. A "zone" is a Herald spawning zone
  (zone_data_id), which can be smaller or larger than a Terror Zone. Monster counts are the guide's averages.
- Latent Sunder per Herald kill, any player count, about 0 MF: 1/101 (tiers 1-2), 1/68 (3-4), 1/51 (5).
Stephen, 2026-12-12: the tier resets on a new game, and he terrorizes each whole act with a shard. So a full game
is the run, starting at tier 1, with the tier carried from zone to zone.
Approximations, all the guide's: completion = share of monsters killed (the game really counts populated rooms), average
monster counts, every Herald killed. Results 2026-12-12: 92.5 Heralds per full game (88.5 of them tier 5), 1.79
sunders, 83% chance of at least one. Per kill at tier 5, small zones (Spider Cavern, Arachnid Lair, Den of Evil:
about 1 tier-5 Herald per 100 kills) beat big ones (Worldstone Keep, Cows: about 0.37).

  python tools/herald_markov.py            # full game + per-zone table
  python tools/herald_markov.py --rank     # zones by tier-5 Heralds per kill
"""

import math, numpy as np

P = {1: (0.04, 56, 10, -4.6), 2: (0.04, 44, 7, -3.4), 3: (0.04, 44, 7, -3.4), 4: (0.05, 47, 4, -1.2), 5: (0.08, 42, 2.5, -0.13)}
DROP = {1: 1/101, 2: 1/101, 3: 1/68, 4: 1/68, 5: 1/51}   # any Latent Sunder per kill, 0 MF (MF barely matters)

def hz(t, x):
    m, x0, a, k = P[t]
    return max(0.0, a / (1 + math.exp(-m * (x - x0))) + k) / 100

def zone(dist, N):
    """dist: probability over next tier at zone entry, plus a 'no sunder yet' weight -> returns new dist,
    expected Heralds per tier, and the no-sunder-weighted dist."""
    # state arrays over (t, c); we carry two masses: total prob and prob(no sunder so far)
    tot = np.zeros((6, N + 1)); ns = np.zeros((6, N + 1))
    for t in range(1, 6):
        tot[t, 0] = dist[0][t]; ns[t, 0] = dist[1][t]
    exp_h = np.zeros(6)
    for j in range(N):             # j = kills made so far in the zone; c <= j
        ntot = np.zeros_like(tot); nns = np.zeros_like(ns)
        for t in range(1, 6):
            for c in range(0, j + 1):
                pt, pn = tot[t, c], ns[t, c]
                if pt == 0 and pn == 0:
                    continue
                h = hz(t, math.floor(100 * (c + 1) / N))
                t2 = min(t + 1, 5)
                ntot[t, c + 1] += pt * (1 - h); nns[t, c + 1] += pn * (1 - h)
                ntot[t2, 0] += pt * h;          nns[t2, 0] += pn * h * (1 - DROP[t])
                exp_h[t] += pt * h
        tot, ns = ntot, nns
    return (tot.sum(1), ns.sum(1)), exp_h

ZONES = [("Burial Grounds/Crypt/Mausoleum",203),("Cathedral+Catacombs+Inner Cloister",374),("Cold Plains",209),("Cave",181),
("Dark Wood",233),("Underground Passage",255),("Blood Moor",113),("Den of Evil",67),("Barracks",102),("Jail",252),("Cow Level",501),
("Stony Field+Tristram",229),("Black Marsh",199),("Hole",178),("Tower Cellar",260),("Tamoe Highland+Outer Cloister",278),("Pit",223),
("Lut Gholein Sewers",315),("Rocky Waste",152),("Stony Tomb",115),("Dry Hills",147),("Halls of the Dead",352),("Far Oasis",200),
("Maggot Lair 1",129),("Maggot Lair 2",98),("Maggot Lair 3",83),("Lost City",168),("Claw Viper Temple",221),("Ancient Tunnels",106),
("Canyon of the Magi",182),("Real Tal Rasha's Tomb",390),("Big Tal Rasha's Tomb",270)]+[("Small Tal Rasha's Tomb",124)]*5+[
("Harem 2",84),("Palace Cellar",247),("Arcane Sanctuary",469),("Spider Forest",341),("Arachnid Lair",63),("Spider Cavern",61),
("Great Marsh",326),("Flayer Jungle",475),("Swampy Pit",187),("Flayer Dungeon",212),("Lower Kurast",115),("Kurast Bazaar",148),
("Upper Kurast+Causeway",135),("Kurast Sewers",188),("Temples",170),("Travincal",110),("Durance of Hate",409),("Outer Steppes",187),
("Plains of Despair",193),("City of the Damned",211),("River of Flame",231),("Chaos Sanctuary",189),("Bloody Foothills",488),
("Frigid Highlands",339),("Abaddon",117),("Arreat Plateau",277),("Pit of Acheron",87),("Crystalline Passage",146),("Frozen River",203),
("Nihlathak's Temple+Halls of Anguish",414),("Halls of Pain",405),("Halls of Vaught",178),("Glacial Trail+Drifter Cavern",233),
("Ancients Way+Icy Cellar",281),("Frozen Tundra",374),("Infernal Pit",115),("Worldstone Keep+Throne",580)]

def start(t):
    d = np.zeros(6); d[t] = 1; return (d, d.copy())


def full_game(zones=ZONES, first=1):
    dist, E = start(first), np.zeros(6)
    for _, n in zones:
        dist, e = zone(dist, n)
        E += e
    return E, sum(E[t] * DROP[t] for t in range(1, 6)), 1 - dist[1].sum()


def unique_zones():
    seen, out = set(), []
    for name, n in ZONES:
        if name not in seen:
            seen.add(name)
            out.append((name, n))
    return out


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--rank", action="store_true", help="rank zones by tier-5 Heralds per 100 kills")
    args = ap.parse_args()
    if args.rank:
        rows = []
        for name, n in unique_zones():
            _, e = zone(start(5), n)
            rows.append((e[5] / n * 100, name, n, e[5]))
        for per100, name, n, t5 in sorted(rows, reverse=True):
            print(f"{name:38s} {n:4d} monsters  {t5:.2f} tier-5 per clear  {per100:.2f} per 100 kills")
    else:
        E, sund, p1 = full_game()
        print("full game from tier 1: Heralds by tier", [round(float(E[t]), 2) for t in range(1, 6)],
              "total", round(float(E.sum()), 2))
        print(f"expected sunders {sund:.3f}, chance of at least one {p1:.1%}")
