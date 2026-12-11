# Resistance reference (D2R, expansion characters)

How to work out a character's resistances from the saves, plus where each rule comes from.
Last checked 2026-12-11.

## Formula (per element: fire, cold, lightning, poison)

```
raw    = sum of the res on equipped items, socketed runes/gems/jewels, inventory charms and active set bonuses
       + 10 for each difficulty's Anya quest (Scroll of Resistance) the character has read
       + negative res from Sundered charms (Crack of the Heavens etc. lower the wearer's own res, 70-90)
shown  = raw - difficulty penalty      (Normal 0, Nightmare 40, Hell 100)
cap    = 75 + "+% max res" from items   (never above 95)
shown  = min(shown, cap), never below -100
```

- What counts: gear on the active weapon set and charms in the inventory. Not the swap set and not the stash.
- After you die, the game stops applying the Anya bonus until you save and exit, but the character screen still shows it.
- Res above the cap isn't wasted: it cushions res-lowering curses (Lower Resist) and effects.

## Sources

- Penalties (-40 Nightmare, -100 Hell, -20/-50 in Classic), Anya +10 per difficulty, the 75 cap, the 95 max and the -100 floor:
  https://www.theamazonbasin.com/wiki/index.php/Difficulty and
  https://www.theamazonbasin.com/wiki/index.php/Resistance (pages last edited in 2021).
- A search summary of d2r.org's difficulty table, read from the game data of build 3.4.95032, says -40/-100 too:
  https://d2r.org/data/difficulty. That site blocks automated fetches, so I saw only the search snippet.
- Sundered charms lower the wearer's own res of that element by 70-90, and set immune monsters to 95%:
  https://maxroll.gg/d2/resources/sundered-charms and https://maxroll.gg/d2/resources/immunities
- diablo.fandom.com blocks automated fetches (402).

## Calculating from the saves

**Look at the armory first.** Each character's summary (pagedata.json `cs[<name>]`, built by bot/gear.py) already
gives the Hell resistances with Anya, socketed runes and gems, and the active weapon set taken into account.
It matched Myrissa's screen on 2026-12-11. Work it out by hand only to check the armory.


Read a copy of `<Char>.d2s` with `bot.d2save.read_d2s`. Use items whose position `mode` is `Equipped` (and their
`sockets`), plus items `Stored` on the `Inventory` page whose code starts with `cm` (charms). Also count the
`set_bonus_stats` and `runeword_stats`.

Stat ids: 39 fire res, 40 max fire, 41 lightning res, 42 max lightning, 43 cold res, 44 max cold, 45 poison res,
46 max poison. The Anya flags are in `quests[<difficulty>]['act5']['prison_of_ice']`.

## Gotcha: socketed runes and gems aren't in the save

The save holds no stats for a socketed rune, gem or jewel's base bonus. The game looks them up in gems.txt by
item type (weapon, armor/helm, shield), so you have to add them by hand. The ones that give resistance:

- Shield: Tal +35 poison, Thul +35 cold, Ort +35 lightning, Ral +35 fire, plus the gem colors
  (diamond = all res; skull none). Spirit in a shield (Tal Thul Ort Amn) = **+35 cold, lightning, poison**.
- Helm and armor: the same runes give +30 instead of +35 (Ral fire, Ort lightning, Thul cold, Tal poison).
- Weapons: those runes add elemental damage, not resistance.

The runeword's own stats (`runeword_stats`) are in the save. Only the rune bonuses are missing. This is true for
any socketed rune or gem, runeword or not (Ist in a Shako: no stats in the save either). `bot/sockets.py`
`socket_bonus(item)` returns the missing stats. bot/gear.py, bot/mf.py and armory/inv.py (the item lines) all use it.

## Worked check (2026-12-11, Myrissa in Hell)

| | Fire | Cold | Lightning | Poison |
|---|---|---|---|---|
| items + charms + Anya x3 (incl. Crack -73) | 205 | 150 | 135 | 150 |
| + Spirit shield runes | 205 | 185 | 170 | 185 |
| -100 Hell, cap 75 (85 for lightning, Thundergod) | 75 | 75 | 70 | 75 |

That matches her character screen exactly, so the formula above holds as written.
