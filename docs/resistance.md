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

Read a copy of `<Char>.d2s` with `bot.d2save.read_d2s`. Use items whose position `mode` is `Equipped` (and their
`sockets`), plus items `Stored` on the `Inventory` page whose code starts with `cm` (charms). Also count the
`set_bonus_stats` and `runeword_stats`.

Stat ids: 39 fire res, 40 max fire, 41 lightning res, 42 max lightning, 43 cold res, 44 max cold, 45 poison res,
46 max poison. The Anya flags are in `quests[<difficulty>]['act5']['prison_of_ice']`.

## Open discrepancy (2026-12-11, Myrissa in Hell)

| | Fire | Cold | Lightning | Poison |
|---|---|---|---|---|
| raw from save: items + charms + Anya x3 | 205 | 150 | 135 (with Crack -73) | 150 |
| formula with -100 | 75 (capped) | 50 | 35 | 50 |
| her character screen in Hell | 75 | 75 | 70 | 75 |

A Hell penalty of **65** fits all four values exactly. -100 fits none of them, and no +35 all res source shows up in the
save. Either the current build (Reign of the Warlock era) uses a smaller Hell penalty, or something outside the
save adds the same amount to every element. I couldn't find any patch note for this.

**Until that's settled, believe the character screen.** For predictions, use the offset that was observed
(penalty about 65 in Hell) and re-check it against the screen. How to tell the two causes apart:
1. Look at the same character in Normal with enough gear removed to drop below 75.
2. Do the same in Hell and compare. A hidden bonus shows up in both difficulties. A smaller penalty shows up only in Hell.
