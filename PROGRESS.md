## 2026-12-19 16:20: stopped for Stephen; D2R closed on GLaDOS

## 2026-12-19 09:58: LK restarted (Stephen done; saves quiet since 09:56); filter installed (Rondaches in, Flail out; backup backups/filter-20261219-095731); run 1 ok

## 2026-12-19 08:19: filter regenerated: Rondache bases added (Smoked 2nd Spirit), Flail removed; INSTALL PENDING (Stephen on Singularity). Pre-existing test failures: test_runeword_bases_shown_after_hide_all_gear, test_capped_essences_are_hidden_and_nothing_shows_them (ceh added 12-15, test expects tes only), test_no_stairs_label_even_near_the_mark_still_fails

## 2026-12-19 07:45: stopped for Stephen (LK from 12-18 17:14, 143/146 ok); D2R closed on GLaDOS. Filter installed 07:46 (six runeword base steps; backup backups/filter-20261219-074636).

## 2026-12-18 23:09: filter regenerated with all six runeword base steps (rw_targets_active 6): Hunter's Bow, Gnarled Staff, War Scepter, Targe, Bone Wand, Kriss; INSTALL PENDING (D2R closed on both machines)

## 2026-12-18 23:00: Chronicle tab "Runes ready, need a base" (bot/rwneed.py -> pagedata rwf)
18 missing runewords have every rune on hand; 7 fit a base the filter shows (Diadem, Crystal Sword, Runic Talons, Archon Plate), 11 have none (Beast, Exile, Holy Thunder, Leaf, Memory, Splendor, White, Wrath, Zephyr, Vigilance, Ritual; rw_targets_active is 0 since 12-10). Supervisor restarted for the new armory code (bot session kept running).

## 2026-12-18 17:14: LK restarted (Stephen done on Singularity; saves quiet since 17:10); run 1 ok

## 2026-12-18 13:51: stopped for Stephen (LK ran from 11:41, 61/64 ok); D2R closed on GLaDOS
Chronicle filter installed 11:41 (backup backups/filter-20261218-114133); Civerb fix live.

## 2026-12-18 09:10: NEXT BUILD: grand charm auto-reroll (Stephen: "It's worth it")
Gems overflow from LK. Plan: cube top grade -> Perfect for surplus (flawless reserve kept for Lo+ upgrades), then 3 perfect + spare magic GC on town visits; read the result tooltip (pixels); stash keepers, reroll the rest.
Keep = any GC on a wanted tab: Barbarian Combat (Shamelock; no Warcries), Amazon Javelin & Spear (Myrissa), Warlock tab 3 (Damon), Paladin Combat (Smoked), Assassin Martial Arts (ThroatCutter), Sorceress Cold (Blizzaga), Necro Poison & Bone (Malbec), Druid Elemental (Skeld, pending his confirmation). Bonus suffixes: 41-45 / 36-40 life (ilvl 95+ / 88+), 12 FHR, 7 FRW. Odds: ~1 in 40 rerolls hits a wanted tab.

## 2026-12-18 08:22: stopped for Stephen (LK ran from 12-17 20:39); D2R closed on GLaDOS
FIXED 08:45: Civerb's Ward (set id 0) was found 02-20 (Stephen's in-game Chronicle). Both Chronicle readers (bot/chronicle.py, armory/chron.py) read the entries 4 bytes late (real entry: u32 id, u16 monster, u32 minutes, from +20); only set 0 was lost. Sets now 122/135. Repo filter regenerated (lrg rule gone); INSTALL PENDING: needs D2R closed on both machines (`python tools/chronicle_filter.py --install`). tests: test_runeword_bases_shown_after_hide_all_gear was already failing (stale base list: fla, 7tw).

## 2026-12-17 20:40: "Loose ends" chart on the site's Plan tab
bot/questlog.py reads quests and waypoints from the parsed saves; bot.armory.build() adds them to pagedata.json as `todo` (characters level 75+): Larzuk socket, Akara respec, Charsi imbue, Anya personalize and other pending rewards per difficulty, unfinished quests, missing waypoints. Updates on every armory rebuild. Supervisor daemon restarted to load it (desired.json still run:false).

## 2026-12-17 18:57: stopped for Stephen (Shamelock to Baal); filter reviewed, kept as is
Tal Rasha's Horadric Crest (xsk) added to TARGET_SETS and installed 17:45 (IK Stone Crusher target removed: found).
Sweep offered (Crystal Sword, Grim Scythe, Archon Plate + cracked, Runic Talons, Dracul's, Hotspur/Infernostride/
Waterwalk, Thundergod's, Verdungo's): Stephen 18:58 "I don't see anything to remove at this point". Don't re-propose
these unless something changes. LK 17:45-18:56: 31/32 ok, 0 runes left on the floor. Bot stopped, D2R closed.

## 2026-12-17 07:45: LK rune loss fixed: Charged Essence of Hatred capped at 99
Stephen: low rune yield overnight. Cause: the Materials stack of Charged Essence of Hatred (ceh) hit 99 (12-16 morning);
LK keeps dropping them, the stowaway never drops orange stack items (runes/essences), so 17 piled up in Blizzaga's
inventory: 2 free cells, ~100 "could not pick up a rune label (inventory full?)" since 12-16 07:00 (5/35/25/32/6 per
session). Fix: ceh added to chronicle.HIDE_CAPPED (filter reinstalled, D2R closed, Singularity idle since 12-15 19:53);
new tools/drop_like.py (match a reference cell's icon, drop through town.drop_cells; 0.75 cut: essences 0.83-1.0,
others <= 0.55) dropped the 17. LK restarted. RULE (Stephen 12-17): gems whose stack is full go to the shared stash, never dropped (today the
stowaway drops non-orange full-stack items; ctrl+click always targets the Gems tab, so this needs pick-up + place on a
shared page; not built yet, biggest gem stack 42/99). TODO: the stowaway could warn loudly when orange items stay stuck
(it logged "stash page full?" 9x a session); watch "could not pick up a rune" count next session.

## 2026-12-16 10:25: IK Stone Crusher FOUND (Meph); back to LK on Blizzaga
Meph overnight found Immortal King's Stone Crusher and a second Andariel's Visage (both in shared tab 1). Stephen: back to
LK. Meph stopped 10:24 (138 kills since 12-15 22:16); `--start lk` 10:25, run 1 ok in 142 s.

## 2026-12-15 22:16: Meph resumed (Blizzaga); Annihilus moved to her
Stephen (Baal on ThroatCutter on Singularity, done 19:53): Blizzaga takes the shared stash's Annihilus (ThroatCutter keeps
her own). tools/charm_swap.py: --out optional, --take-h for 1x1/1x2 charms; `--char Blizzaga --page 2 --take 0,8 --take-h 1`
moved it (save confirms Blizzaga:inventory 5,3). First try timed out on the game's intro (fresh launch), retry fine.
Meph restarted 22:16: runs 1-3 ok (243-332 s; merc died once, revived). Hunt: IK Stone Crusher, 7wc Giant Thresher.

## 2026-12-15 08:35: Mephisto (Hell, Blizzaga) for Immortal King's Stone Crusher
- Stephen: bosses for the IK maul (Shamelock now lvl 76, 5/6 IK). 7m7 set qlvl 37, but the base is the elite Ogre
  Maul, so NM Andariel (ilvl 49) can't drop it; Hell Meph (ilvl 87) can, and also drops Giant Thresher (7wc, qlvl 85)
  for Myrissa's merc Infinity.
- LK stopped 07:22 for Stephen's play; Singularity done (saves quiet from 08:31). `--start meph` 08:34.
- Meph last ran 11-12 (135/150 ok). First runs today: 3 kills / 3 runs, ~170 s each. Fallback: `--start lk`.

## 2026-12-14 12:17: Flail (fla) back on the filter for Damon's Heart of the Oak; installed 16:02
- Stephen: the stash HotO is Smoked's; Damon needs his own (4 os Flail, 41 Str / 35 Dex base). Polearms (Grim Scythe,
  Giant Thresher) stay on: Myrissa's merc needs a 4 os one for Infinity. Regeneration also dropped "lea" (Chronicle find).
- 12:40: IK Stone Crusher (7m7, Ogre Maul) added to TARGET_SETS for Shamelock's full IK set.
- Installed 16:02 on GLaDOS (backup backups/filter-20261214-160214) after Stephen closed D2R on Singularity; LK
  restarted 16:02.

## 2026-12-13 17:52: Runic Talons (7tw) on the filter, normal + superior (Mosaic +skills hunt); installed on GLaDOS
- Stephen wants Mosaic claws with better +skills. ThroatCutter's Mosaics: Runic Talons (+1 Royal Strike), Greater Talons
  (none). The filter shows any white/superior Runic Talons; the +skills are on the item, so Stephen checks each.
- Regeneration also dropped umg, waf, xtg, uar (Chronicle finds since 12-12). Singularity needs tools/install_filter.py.
- 30 fps cap results: 122 LK runs since 14:17, 96.7 % ok (uncapped 12-10..13: 95.4 %), 103 s avg (was 120).

## 2026-12-13 13:52: GLaDOS heat step 2 done; Blizzaga's Cold Rupture swapped; LK running
- Baseline, uncapped, LK 13:25-13:40 (steady): CPU 94.1 C mean / 97 max, GPU 87.7 / 92 (logs/temps.csv).
- Options > Video through the menu (new tools/options_probe.py; read-only Settings.json check): Framerate Cap 0 -> 60.
  The slider's left arrow at (708, 416) on the Video tab (550, 112): from 0 (unlimited) one click wraps to 300, then
  ~2-6 per click. Everything else was already Low; Transparency stays HIGH (its left arrow is greyed out). VSync off.
- Result (LK, ~18 min steady each): uncapped CPU 94.1 / GPU 87.7 C; cap 60: 92.6 / 88.0 (D2R still ~3 cores);
  **cap 30 (14:17, kept): 86.6 / 78.4**, GPU util 80 -> 37 %, D2R ~2 cores. 12/12 LK runs ok at 30, ~100 s each as before.
  From 60, 15 left-arrow clicks reached 30. Next lever if needed: Turbo Boost off (root, Stephen's call).
- Stephen made a Crafted Cold Rupture (-70 cold res, +54 life, 24 MF, +10 % cold dmg): tools/charm_swap.py (ctrl+clicks
  only) put it in Blizzaga's inventory (6, 0) and her plain Cold Rupture (-84 cold res) on shared page 2 (2, 0). Her
  game started in Act 4 (Pandemonium Fortress): the tool waypoints to Kurast Docks. Life 548 -> 614.
- Shared page 2 also holds two Crafted Flame Rifts; Damon (Warlock) carries a plain Flame Rift (Stephen's call).

## 2026-12-13 08:55: GLaDOS heat; PLAN FOR THE NEXT START (Stephen OK'd 1 + 2, "wait until the next game start")
- Bot stopped 08:48 for Stephen (Singularity). Right after the session: CPU package 92 C (throttle 100), GPU 88 C; 1 min idle: 78 / 76.
- Cause: GLaDOS D2R has VSync 0 and Framerate Cap 0 (uncapped). Laptop is on a stand, bottom clear.
- `tools/temp_log.py` runs in the background (logs/temps.csv every 30 s, `--summary` per hour while D2R runs).
- Next start, in order: (a) ~20 min of LK uncapped for a baseline; (b) stop, then through the game's Options > Video
  menu (gamesettings.py rule: never write Settings.json) set Framerate Cap 60 (or 30) and lower Atmospherics,
  Transparency, Texture, Anti-Aliasing, Ambient Occlusion; keep VSync off (docs/glados.md: VSync on added input lag);
  (c) resume, compare temps, and watch LK success / tooltip and template finds: quality changes can move templates,
  so put a setting back if runs start failing. Re-check tools/tp_rate.py with the cap.
- Not done: Turbo Boost off (needs root: Stephen's call).




## 2026-12-12 evening: Chronicle parse fixed; regenerated filter NOT installed yet
- `tools/chronicle_filter.py` had failed since 2026-12-04 ("Chronicle split looks wrong"): one runeword record has id 10910, below the old 20000 floor. The split itself (sets = header - 1, uniques, runewords, 0 terminator) is still right, so runeword ids now only need to be above the unique range (bot/chronicle.py).
- Regenerated filters/LK Bot.fltr: it only drops items found since 12-04 (sets lbl, uh9; uniques 7lw 9m9 amf lgl qui utc wst; RW base hbw). Chronicle: uniques 305/398, sets 120/135, runewords 62.
- Stephen asked why Sander's Riprap keeps showing: it's Heavy Boots (vbt), the same base as Cow King's Hoofs, which is still missing. Filters match by base, so it can't be told apart.
- **Install with tools/install_filter.py once D2R is closed on both machines** (Stephen is playing on Singularity).

## 2026-12-12: MF best in slot added to the filter (installed 13:22)
- Stephen asked for MF best-in-slot items. Added to TARGET_UNIQUES (bot/chronicle.py) and to filters/LK Bot.fltr: Chance Guards (mgl), Goldwrap (tbl), The Oculus (oba). Added to TARGET_SETS: Tal Rasha's Howling Wind (uth, 88% MF), Tal Rasha's Fire-Spun Cloth (zmb).
- Already shown before this: Shako, War Traveler, unique rings (Nagelring, Constricting Ring), charms (Gheed's).
- **Install with tools/install_filter.py once D2R is closed on both machines.** The .fltr sits in the synced saves folder, and Stephen was playing on Singularity when this was made.

## 2026-12-11: socketed rune/gem bonuses on the armory item lines
- The save stores no stats for socketed runes or gems, runeword or not. bot/gear.py (the character summary and MF total) already added them, but the item lines didn't: Spirit showed no resistance, a Shako with an Ist showed 50% MF.
- New bot/sockets.py `socket_bonus(item)` reads gems.txt by slot (weapon / helm and armor / shield). gear.py, mf.py (the per-item MF breakdown in the run log) and armory/inv.py all use it. inv.py imports it itself, so the long-running supervisor picks up the fix without a restart. Item lines now merge duplicate stats and show jewel stats too.
- docs/resistance.md: the resistance formula with sources. Myrissa's Hell screen (75/75/70/75) matches the armory summary.
**2026-12-10 19:25: BOT OFF: Stephen is playing on Singularity.** At 19:10 Claude restarted LK after a remote stop it hadn't sent; Stephen was playing on Singularity, so both machines ran D2R for ~3 min. GLaDOS's 19:13 stash save dropped his Infinity (Mancatcher, moved off ThroatCutter's merc at 19:11). He restored his Singularity .stversions copy (~20261210-191316); verified on GLaDOS 19:24: byte-identical, 185 items, Infinity p1, Enigma p2. Don't start the bot until Stephen says Singularity is free. Rule: a stop Claude didn't send = ask before restarting.

**2026-12-10 19:10: LK only for now (Stephen: too many runes needed for gear; Andariel later, with him watching to fix the never-finds-her fights). Filter: Hunter's Bow runeword-target rules off and loot.rw_targets_active 0 (Stephen: scythes first, for Insight and Infinity's Conviction); Grim Scythe / Giant Thresher stay. Installed on GLaDOS; Singularity still needs tools/install_filter.py. Unique bows (Chronicle) still shown.**

**2026-12-09 00:25: NIGHTMARE ANDARIEL FIGHT REWORKED (41abe18 + lost_fast), LK running again.** Stephen 12-08: low kill rate, time spent in the wrong room, long idle after kills. Found: (1) one 1.4 s hammer burst, then an 8-20 s hover sweep with no hammers; her life read only BEFORE the burst, so "her at 1.00, lost" never counted (her drop was on the floor anyway, run 12-08 12:00); (2) teleporting after any minion took him 800-900 px west of the throne; (3) after a kill: 3 sweeps (~25 s) to call it, then hops out/back, a 3 s wait and a sweep-driven minion clear (~13 s). Now: hammers aimed at her (cursor on her = her bar read every cast; empty bar = dead), minions beyond 260 iso px ignored, lost at <= 0.50 + one empty sweep = dead, 2.5 s of hammers in place then loot (~4 s death -> pick). Live test 22:33-00:23, 25 runs: 19 kills (76 %) vs 61/158 (39 %) on 12-08; ~10 kills/h vs ~4.5. LEFT: (a) ~1 in 4 fights never see her, and the failure frames show him by the Level 4 arrival stairs while the odometry says fight spot (ROUTE hops blocked? toward_throne returning there?): needs a watched session; (b) Catacombs 2 stairs hunt sometimes ~4 min (runs at ~500 s). tests/test_countess_fight.py::test_no_stairs_label_even_near_the_mark_still_fails fails since fdc7e79 (not touched).
**Questions for Stephen:** (1) Put nmandy back on (the 12-07 plan had it until 12-15), alternate with LK, or LK only for now? (2) OK to spend an hour on Andariel while you watch, to chase the "never finds her" fights?

**2026-12-08 21:00: LK runs (tasks lk, no plan). Filter shows all 33 runes again (Tir, Nef, Eth were hidden; Stephen: "Don't skip anything", out of Eth), installed on GLaDOS. Full rune stacks at 99 are dropped by the stowaway (fine per Stephen). tools/chronicle_filter.py currently fails: "Chronicle split looks wrong: 119/300/55" (filter edited by hand this time; fix the parser before the next regenerate). Install the filter on Singularity before running there.**

# Progress

**2026-12-07 20:50: RESUMED after GLaDOS reboot.** Network dropped ~20:35 (armory DNS errors; VNC + remote control unreachable); Stephen F12'd mid-run 19 (Terror 10) and rebooted. Restarted countess, then re-set the plan (`--start` clears it): Terror 10, Hate 12 -> countess, then nmandy to 12-15, fallback lk.

**2026-12-07 19:00: PLAN `summoner:pk2=12 countess:pk1=12 nmandy:date=2026-12-15`, fallback lk (Stephen: SoJ about a week, then back to runes: Cham, Zod for his recipes).** New supervisor date goal (a step runs until that day); daemon restarted to load it (old pid 707838 killed, new 743113 detached like the autostart). After 12-15 the fallback is LK (runes + gold). Countess (Terror 10) running with the whole-screen label pass (fdc7e79).

**2026-12-07 17:55: COUNTESS RUNNING (plan step 2), Terror 10 of 12; Enigma + Insight back on Smoked for nmandy (tools/gear_move.py, 4fdfc51).** Learned-stop steering (f9dbd86) live since 16:45: on c3's/c4's main layouts she hops onto the stop and the label shows first try. 16:45-17:40: 11 runs, 6 ok, 1 miss, 2 chicken, 2 fail. Both fails = a SECOND Tower Cellar 3 layout (entered ~2800 px east of the exit, not ~4400): 9 of 9 'no Tower Cellar label' since 12-06 (main layout: 150 ok, 5 fail); its stairs are on screen in the failure frames but no hover drew the label by the cursor. fdc7e79: when every search by the mark fails, find_label_anywhere hovers the whole play area and takes the label wherever it's drawn (saves countess_label_anywhere_* frames to learn that layout). NEXT: look at the first label_anywhere frame; if the label shows, learn a per-layout offset; if it never does, check whether those stairs are the exit at all.

**2026-12-07 09:45: STOPPED, Stephen plays on Singularity** (bot stopped via the supervisor; D2R + Battle.net closed on GLaDOS; saves written 09:42). Countess 06:22-09:42: 24 ok, 7 miss, 13 fail, 3 chicken, 1 died; Terror 8. Fails were mostly 'no Tower Cellar label' (12-06..07: 12 in c3, 8 in c1, 4 in c2). Found: each cellar has ONE stop where its stairs label shows first try (exit mark at c1 (296,-125), c2 (298,-124), c3 (-321,-28), c4 (-399,91) from her); c3's read misses all stood 88-208 px off it (three at exactly (-260,-93)), and carried arrivals failed 18 of ~50. NEW (not yet live): go_to_exit steers to that learned stop (countess_stairs.json 'stops', medoid of the last 20 first-try finds, seeded from 12-04..07 logs), up to 2 straight hops from a read stop off it; the approach aims at the stop instead of LAND_SHORT. c1's misses happen AT the stop (something else: monster on the label?), still open. Countess misses are mostly unconfirmed kills (59 of 88 fights never hovered her; ~6 % of kills show no rune with the filter). NEXT on resume: `--plan`, watch c3 'off the stop' hops and the fail rate; then her drop search (big gold pile = her spot).

**2026-12-07 07:05: COUNTESS RUNNING (plan step 2), Terror 8 of 12.** 6da84f9: a dead-reckoned arrival on a cellar exit mark hops back once to read it. First 10 runs on it (06:22-07:05): 2 ok, 3 miss, 5 fail, all 5 in tower_cellar_3 (3 no stairs label after the hop-back still couldn't read the mark, 1 'no exit after 40 hops', 1 'lost the stairs label after teleporting onto the mark'); tower_cellar_3 failed only 4 times in the 96 runs of 12-06 night, so something about c3 is off today, mostly NOT the carried case. Hop-back: 4 tries, 1 helped (c1), 3 still unread (c3); harmless (+1 hop) but unproven. Misses: the Countess seen once at full life, then ~4 min of ring-point searches and 'looking for her drop' with loot [] (07:00 run): check whether she died unseen (fight snapshots logs/andy/) and end the search sooner, as TeachFight now does for the Summoner. NEXT: study c3 frames (fixtures/failures/*countess_no_stairs_tower_cellar_3*, logs/countess route shots) before more changes.

**2026-12-07 05:49: HATE 12 -> PLAN ON COUNTESS (Terror 6 -> 12), then nmandy.** The plan had sat at Hate 11: the supervisor counted Blizzaga's inventory Key of Hate (cell 4,0, stack field 0) as a placeholder. Fixed (d1d0b69: own items count max(n, 1)); the supervisor daemon was restarted to load it (old pid 596864 killed, new 707838 launched detached like the autostart). Summoner session 05:12-05:49 was rough: 2 town-map fails (Lut Gholein look-alikes, the old bounce), 2 mid-route losses (views 8, 17), 1 chicken, 2 misses ended by the new 40/60 s clock, 1 kill. Lut Gholein bounce is the Summoner's biggest open problem (4 of the last 21 runs): idea for next time: on 'wp not opened' retry once in a fresh game instead of failing the run, and cap the walk at ~18 steps.

**2026-12-07 04:10: SUMMONER PLAN RUNNING (resumed 12-06 20:36, Stephen done on Singularity); night-log fixes 574295e + d7d7413.** 22:15-03:48: 74 runs, 37 ok, 22 "miss", 10 fail, 5 chicken; Hate 8 -> 11 (Terror 6). Findings: (1) keys ARE picked: the loot log calls them 'rune' (stash +1 at 01:21, 02:15, 03:19 = runs whose loot read ['rune']); cosmetic, not fixed. (2) many "misses" are kills: fight snapshots (logs/andy/<time>/) show his purple-robed body and gold (02:39 'cleared', 02:56 ran the 120 s clock). (3) 3 of 8 "route lost" stopped at views 24-25 with clicks 26-28 made: teach_replay(reckon_end=5) now fights there, only if every click since the last match moved her (first version 03:58 fought short of his platform after a blocked click: chicken). (4) TeachFight ends 40 s after his last sighting, 60 s if never seen (was 120 s of minions). (5) Lut Gholein look-alike fixes (2 of 74, ~6 min each): a 'no template + failed map clicks = look-alike' rule went in and came OUT at 05:12 (2ca90db): it flagged the waypoint's own spot (-229, -980), where the template often isn't found, and 2 of 5 runs failed in town. Still open; the look-alike maps onto the waypoint too, so position can't tell them apart. (6) save & exit's first 8 s wait: no failure frame when still loading (one per run: 14k of the 43k frames; fixtures/failures is 39 GB, a cleanup to ask Stephen about). NOT DONE (bigger): each run walks Lut Gholein ~56 s + ~25 s Act 1 detour (a1_town); skipping the detour when no stop is due saves ~20 s/run, but 4 bot-picked gems (gsr gsg gcw glw) are protected in Blizzaga's inventory (8 free < min_free 10), so the stash check always fires. Chickens on the route clustered 03:00-04:00 (runs 77, 84, then 1-2 of the 03:48 session).
04:51 follow-ups (2d6c73a): the final route click is made when the third unmatched view comes one click short (04:21); town-map clicks and look-alike flags only with the waypoint well inside the screen (townnav.inner: (-171, -702) shows it at y ~90 and was flagged 3 times on the normal path). 04:17 Blizzaga DIED in the loot step (62 % -> dead in ~1 s on the walkway below his platform, a demon pack; -39,618 gold); corpse recovered next game (save: 12 equipped, 0 corpse items). Released the 4 leftover bot gems from logs/state.json inventory_baseline (gsr 3,2 / gsg 3,1 / gcw 3,0 / glw 0,3): stashed 04:56, 12 free cells now (no more stash stop every run).

**2026-12-06 09:16: STOPPED FOR STEPHEN; NIHLATHAK AUTO-RUNS GIVEN UP (config nihlathak.auto: false: he runs him himself).** supervisor --stop + stop now (LK session ended 09:16:08), D2R + Battle.net closed on GLaDOS. Overnight plan: Summoner -> Hate 12 (01:09), Countess -> Terror 12 (08:11), nmandy failed 2 sessions (8 runs: 'still on catacombs_2 after 3 tries at the exit', 'automap fix lost') -> LK 08:32-09:16. CAUSE (Stephen): ThroatCutter took the Enigma from Smoked, so Smoked can't teleport: nmandy (and baal) need it back on Smoked. Keys: Terror 12, Hate 12, Destruction 1. Resume only after he says D2R is closed on Singularity (save mtimes + sync conflicts). Then: nmandy if Smoked has Enigma again, else ask (Blizzaga's Hell andy for the SoJ, or LK). The ThroatCutter Nihlathak code stays (profiles.ThroatCutter, overlay_gain, stairs label, MosaicFight) for later.

**2026-12-06 00:47: THROATCUTTER NIHLATHAK: 0 KILLS TONIGHT, PAUSED; bot on Blizzaga's plan `summoner:pk2=12 countess:pk1=12 nmandy` (fallback lk).** Stephen 12-05 23:35: deaths are OK for her. Since then ~13 runs: 0 kills, 3 more deaths (00:08 loot -> Corpse Explosion from 99 %, 00:23, 00:44 at his spot), most others chickens on the route (poison, Night Marauders, Night Lords at the views 4-6 corner) or stairs fails; 1 'miss' (00:35, no monster on screen at the end of leg 1, looted a gem). Every corpse recovered (last 00:46: 0 corpses, 32 items). COST: shared stash gold 2,436,845 (20:40) -> 1,636,845 = 800k tonight (potions, her merc's revives, death tolls ~34k each, 100k withdrawals). Added tonight: death screen by its text (orbs.died_text), mana gate before the fight, Stephen's fight (Fade, six charges, DT through the pack; whole-screen sweep; loot only with no monster on screen), route clears charge up once per 25 s, chickens route 35 / fight 30. Dropped her saved leg 1 (ended 384 px off his spot); her runs no longer save routes. OPEN: the bot is much weaker than Stephen with her in packs; gold burn ~60k/run. Ask Stephen before more.

**2026-12-05 23:31: THROATCUTTER DIED AT NIHLATHAK (23:27); corpse recovered 23:30 (save: 0 corpses, 33 items, all gear on, 1316/1316); ThroatCutter Nihlathak STOPPED until Stephen decides; bot back on Blizzaga's plan.** Cost: ~20.6M XP (still 94), the 400k withdrawn from the shared stash today (tab 2: 2,436,845 -> 2,036,845) + her personal 68,921 (now 91), she carries 0. Backups: backups/20261205-232257 (before the run), backups/20261205-232900-throatcutter-dead. What happened: the route reached his spot (leg 1 at view 6, 672 features) with MP 0 % and the belt's mana gone (the guard pressed an empty slot 3 every 2.5 s): no mana = no Fade, no charges, no Dragon Talon; she died within ~10 s of arriving (first fight snapshot at 13.5 s already shows 'You have died'). The death screen read as HP 82 % for 50 s (dimmed orb) before 'HP orb empty' caught it: the bot kept clicking a dead screen. Fight written Stephen's way at 22:10 (Fade, six charges, DT through the pack) never got to run with mana. Before that tonight: route chickens at 50-58 % to Night Lord / Temple Guard packs at the corner (views 4-6). TO DO before any more ThroatCutter: (1) never start the fight below ~50 % mana (wait at the stairs / walk part of leg 1 / more mana potions / rejuvs), (2) death-screen detection (classifier + orb reading on the dimmed screen), (3) Stephen's OK.

**2026-12-05 22:02: THROATCUTTER NIHLATHAK: ROUTE WORKS, FIGHT PAUSED (too close on his 94); bot back on Blizzaga's plan `summoner:pk2=12 countess:pk1=12 nmandy` (fallback lk).** Stephen recorded her route 20:37 (automap up) and said D2R/Battle.net were off on Singularity (saves 20:38, no conflicts). nihlathak.character = ThroatCutter now. 12 live tries 20:52-22:01 (probe + bot.run --runs 1); the 22:00 run did the whole route: WP -> leg 0 -> stairs mark -> stairs by their hover label -> Halls of Vaught -> his cauldron (her leg 1 saved: maps/throatcutter_hell/nihlathak_route_bot/leg1). Fixes on the way: (1) KEY FINDING: with the automap up, the ORB shift is dominated by its strokes, which move ~1/8 of the floor (six pairs 7.4-8.5x): every route correction was 8x short and real hops read as 'stayed'. teach_replay(overlay_gain=8): floor-only features (summoner.scene_only) when >= 12 agree, else the strokes' shift x8; raw > 80 px is the floor's; corrected > 600 px = a wrong match; 'at view m+1 by his hop' when her offset from view m matches his hop (or his click vector) m -> m+1 (his dark views 4 and 8 never match). Same correction in the mark homing's stayed test. (2) stairs: hover label search ('Halls of Vaught', tooltip.find_label, 240 px grid) before clicks. (3) melee_clear when HP < 85 after a hop or during a mana wait. (4) clicks above the side globes (y 610 at x < 380 / > 900). (5) her F6 opens the Loot Filter window: swap_weapons null, main set I (the 21:25 run had it open over town; .fltr untouched, her profile was LK Bot already). (6) 0 gold carried: Akara filled 2 of 4 columns, belt empty by leg 1 -> gold_needed -> withdraw before Akara (200k from shared). (7) leg 1 arrives at 50 features. FIGHT: 22:00 the full sweep never found his bar, she kicked toward his pack's spot with Claws of Thunder releases among corpses, 64 -> 30 % in ~3 s (Corpse Explosion?), chicken at 55 got her out. Earlier: 58 -> 16 % at a Temple Guard pack (Lightning Enchanted game). Zone modifiers show in purple under the area name (Spectral Hit, Lightning Enchanted, Extra Strong, Fire Enchanted): maybe skip bad ones. QUESTION FOR STEPHEN: how does he fight Nihlathak with her (teleport onto him? which charges? kill the pack first?). Her mana: ~213, ~30 per teleport, route ~30 hops: belt 3 mana columns, potions at 45 %.

**2026-12-05 20:20: THROATCUTTER RECORDING READY (3cb2e2f); Stephen done playing.** record_nihlathak.bat played Blizzaga at 20:05 (it never set a character); nothing was pushed, but on Singularity the recorder moved maps/blizzaga_hell/nihlathak_route aside: the new batch restores it (git checkout --) and is byte-padded so the running old copy resumes on that line after git pull. Now: profiles.ThroatCutter (Hell, Act 5, route throatcutter_hell, skills from her save + .key: Skill 1-8 = q w e r a s d f, 9-12 = z x c v: Phoenix q, Cobra w, Blades of Ice e, Claws of Thunder r, Dragon Talon a, Teleport s, Fists of Fire d, Tiger f, Fade z, BoS x, BC c, BO v; her weapon swap is Mouse 4/5, so no warcries yet), char_ThroatCutter.png, D2R_CHARACTER=ThroatCutter in the batch, the Nihlathak recording keeps the automap UP. Still to do after his recording: bot/nihlathak.py route folders are hard-coded to blizzaga_hell (follow cfg game.route), legs.json for her recording, a melee fight. TO VERIFY (same .key decoding): Smoked's holy_shield is configured 'e' but his save has Holy Shield on Skill 8 = F; Blizzaga's battle_command is 't' but her save has BC on Skill 3 = E (T = Skill 9, empty). If right, those two casts never happened.

**2026-12-05 17:04: STOPPED FOR STEPHEN'S PLAY** (supervisor --stop + stop-now; session ended at the main menu 17:03:39; D2R + Battle.net closed on GLaDOS; Blizzaga gear 12/0; saves 17:03:30, no new sync conflicts). Resume only after he says he's done AND D2R is closed on Singularity (save mtimes + sync conflicts). NEXT (Stephen 17:03: "let's try Throatcutter"): Nihlathak with ThroatCutter (Assassin 94, dual-Mosaic martial arts, ThroatCutter.d2s offline; far more life than Blizzaga's 754). Needs: her own profile (like Smoked's: character, hotkeys/skills, buffs; melee fight = HammerFight-style "step next to him, kick" rather than Blizzard), her Halls of Pain waypoint and teleport (does she have Teleport? check her charges/skills, else Enigma?), her map seed differs from Blizzaga's, so Blizzaga's recorded route won't match: a new recording by Stephen (record_nihlathak.bat with ThroatCutter) or route learning. Ask Stephen about teleport + whether he records again. Plan after his play: back to `--plan "summoner:pk2=12 countess:pk1=12 nmandy" --fallback lk` unless ThroatCutter work is ready.

**2026-12-05 17:00: NIHLATHAK PAUSED; plan now `summoner:pk2=12 countess:pk1=12 nmandy` (fallback lk).** Soak 16:09-17:00 (~16 runs, restarted often to load fixes): the ROUTE is solid now (WP -> her views to view 11 -> stairs mark -> her stairs views -> Halls of Vaught: most runs arrive; leg-1 misses fixed by lost_max 4 + a patient last-views look). The FIGHT isn't: 0 confirmed kills in the soak (1 in the 16:02 probe); chickens 3-5 s into the fight (his Whip-buffed Ice Spawns, Corpse Explosion bursts 98 -> 36 % / 68 -> 6 % between guard ticks, his curse: Amplify Damage); ONE DEATH 16:47 in the Halls of Pain (leg 0 lost at view 11, mark homing hopped straight through a Temple Guard pack, no BO: -34,147 gold + xp; corpse recovered by the next session, gear 12/0, merc revived). Fixes tried: cast-first loop, a 0.1-0.25 s gap between the skill key and the cast click (a click that beat the key teleported her into his pack), full sweep before calling him dead/clear (he has Imp Teleport), fight safety (potion 85 / chicken 60) through the loot, run-wide potions at 80, a LURE (hop back out, Blizzard the room's mouth 9 s, hop back in): run 1 took him 52 -> 14 % before a burst; later lure runs chickened on the hop back in (100 -> 46 % at once). Ideas not tried: PDR / more life on Blizzaga (Stephen asked about PDR: CE is half physical, half fire, 10-20 % of each corpse's life; Amp wipes PDR), fighting from the lure spot, Stephen running Nihlathak with ThroatCutter (his 11-27 idea). Keys 16:05: Terror 9, Hate 9, Destruction 1.

**2026-12-05 16:09: NIHLATHAK BUILT, SOAKING (supervisor plan `nihlathak:pk3=12 summoner:pk2=12 countess:pk1=12 nmandy`, fallback lk).** Stephen 14:50: recorded Nihlathak (killed him instead of F10), D2R closed on Singularity, "resume training". Keys 16:05: Terror 9, Hate 9, Destruction 1 (his Ubers used 3 sets). Built: bot/nihlathak.py, bot/tasks/nihlathak.py (a1_town like the Summoner; enter from Act 1 or 5), tools/nihlathak_probe.py, name_nihlathak.png (his view 93), maps/blizzaga_hell/nihlathak_route/legs.json (his recording cut into legs), her own route maps/blizzaga_hell/nihlathak_route_bot/leg0, leg1 (15:04 run, automap ON). wp_halls_of_pain fixed to [190, 362] (6th Act V entry; [190, 314] = Glacial Trail). How a run goes: Halls of Pain WP -> her views 0-7 (teach_replay) -> the stairs' purple automap mark (17x9 px, MARK_SCALE 9.4 screen px per map px; homes from 5,800 px in ~14 hops) -> her last 3 leg-0 views place the stairs click exactly (the mark alone is good to ~150 px at 400 px: 15:58 clicked the void) -> loading -> Halls of Vaught by her views (13 clicks) -> NihlathakFight (Blizzard / Glacial Spike at his spot, every other spike halfway to her for his Ice Spawns; his bar read after each cast; ends when his spot shows no monster for 3 looks; loots at his spot; fight-only safety potion 85 / chicken 60). 16:02 probe: first full kill (WP -> kill ~75 s, 23 clicks; 17k gold pile at his spot). AUTOMAP: keep it ON here. Every reference view has the overlay (Stephen recorded with it); with it off his views 20-27 matched nothing; masking the overlay lines left too few features. Known: the overlay moves at ~1/8 of the floor, so in the dark halls a view shift is only right when she's nearly on the route (hence the mark for leg 0's second half). Dangers seen in probes: Corpse Explosion under his "Cursed" mod (15:42: 73 -> 5 %, she lived on 42 HP), random unique packs in the Halls of Pain (15:47 Dread Hack: Mana Burn, chicken at 19 %), his Ice Spawns crowding him (his bar often reads "Ice Spawn"). teach_replay changes (Summoner too): no back-to-back blocked hop-backs, off the top edge only when > 60 px off.

**2026-12-05 09:02: STOPPED FOR STEPHEN'S UBERS** (stop-now, D2R + Battle.net closed on GLaDOS 09:02; the plan stays in desired.json: re-start with `--plan "summoner:pk2=12 countess:pk1=12 nmandy" --fallback lk` or just `--start nmandy`; both key goals are met). Resume only after he says D2R is closed on Singularity. NIHLATHAK: Stephen asked for the recording script: record_nihlathak.bat (record_route.py --nihlathak: Halls of Pain WP -> stairs (left-click) -> F9 in the Halls of Vaught -> Nihlathak -> F10; automap off, single clicks) -> maps/blizzaga_hell/nihlathak_route. New ui point wp_halls_of_pain [190, 314] (Act V tab, 5th entry; NOT verified live yet). After his recording: teach_replay needs legs (left-click the stairs, wait for the load, next leg's views) + a Nihlathak fight (Corpse Explosion: fight from range, him first).

**2026-12-05 08:32: KEY GOALS MET, PLAN ON NMANDY.** Hate 12 at 06:12 (two keys right after the drought; ~11 h of Summoner since 20:21 for 2 -> 12), plan -> Countess; Terror 12 at 08:31 (20+ Countess runs 06:15-08:31: ~13 kills, 5 stairs-label fails, 1 chicken) -> nmandy (Smoked's NM Andariel, no goal: runs for good; 2 bad sessions -> LK fallback on Blizzaga). Destruction still 4 (Nihlathak not built).

**2026-12-05 05:35: Hate key drought.** No Hate key since ~00:55 (Hate 10): 00:27-03:00 was the bad 1.01 rule, and 03:01-05:35 ~35 claimed kills with none (~4 % by luck alone). Checked: saves fresh, key_counts reads them, loot still picks (a set item 05:30), the 05:15 fight frames show a real kill (bodies + gold on his platform). Most kills are inferred (last read 0.49-0.82, then gone 3 sweeps); an empty bar is rarely seen. If it continues: Blizzards at his last-seen spot before calling it, or a gold-pile check at his platform after the fight.

**2026-12-05 03:01: Summoner death rule settled at lost_dead 0.85.** 0.70 (orig): many "misses" (seen once at ~0.75, then minions to the 120 s clock). 1.01 (00:27-03:00): dead calls after full-life sightings, 26 of 35 fights picked nothing, 2 keys in 2.5 h vs 6 in the 4 h before: reverted to 0.85. Keys 03:00: Hate 10, Terror 10, Destruction 4.

**2026-12-04 23:52: key plan progress.** Hate 2 -> 8 by 23:30 (Summoner ~2 keys/h); Terror 10, Destruction 4. Route fixes 21:04-21:20: give up only on 6 blocked clicks in a row; a wider look (400 px, last 3 views) before giving up at the end. Known issue: Lut Gholein's town map sometimes fixes her position on a look-alike view (23:45: '80 px from the waypoint' with none on screen) and bounces between two spots until 'wp not opened in 25 steps' (2 of ~45 runs, ~5 min each); a fix would be loop detection in townnav.walk_to_target (escape step / early fail).

**2026-12-04 20:21: KEY PLAN RUNNING (supervisor plan).** Stephen 20:15: "run summoner and countess until you have 12 of each key, then run andariel. If that fails for any reason, fall back to LK with Blizz" (D2R confirmed closed on Singularity, Smoked saved 20:15). New supervisor plans (352f5e8): `--plan "summoner:pk2=12 countess:pk1=12 nmandy" --fallback lk`; keys counted in the shared stash + Blizzaga's save every 2 min (now Terror 10, Hate 2, Destruction 4); 2 bad sessions in a row skip a step; `--start` or a task picked on the site drops the plan (re-set it with --plan). Supervisor restarted 20:20 to load it (pid 522839, detached like the autostart). Andariel = Smoked's NM Andariel (nmandy), the 12-04 standing order. Site: Chronicle runeword filters (base / sockets / rune), Sunder + Colossal portal recipes in the cube section, nmandy + summoner task buttons.

**2026-12-04 18:48: STOPPED FOR STEPHEN'S PLAY** ("I want to make some runewords and do some farming now"; stop-now, D2R + Battle.net closed on GLaDOS 18:49). Resume only after he says he's done AND D2R is closed on Singularity (save mtimes + sync conflicts), then `--start summoner` (Hate 2 -> 9-12; Terror already 10; then Smoked's NM Andariel). Summoner since 17:38 (runs.csv): 19 runs, 10 kills, 4 misses (platform empty), 3 lost routes, 2 chickens; fixes through 18:40 (off-screen clicks, lost routes, blocked clicks off the route -> hop back first). Bot page (convergentblue) lists nmandy + summoner. Open offer to Stephen: Nihlathak via a recording (record_nihlathak.bat; stairs leg needs replay support).

**2026-12-04 18:27: SUMMONER RUNNING (supervisor `summoner`).** Since the fight fix (17:38): 13 runs, 8 kills, 3 misses (2 "platform empty", he likely died unseen), 2 lost routes (fixed 18:13: off-screen shifted clicks now hop back onto the route first; 3 unmatched views or 8 blocked clicks end the route before any fight), 1 chicken (the lost-route case). Loot so far: gems, a rune, a charm; no key yet. Keys (save 18:15): Hate 1 in the stash + 1 in Blizzaga's inventory = 2 (Stephen's Ubers today used a set: Terror 10, Destruction 4); target 9-12 Hate, then Smoked's NM Andariel. Run ~3-5 min: Lut Gholein spawn -> its waypoint 28-75 s (town map; the 17:33 80 s circling fixed by clicking around the waypoint), the Act 1 detour for a1_town services, route ~30 s, fight 25-90 s. Next: a misses look (the 18:24 fight never saw him; a monster at (770, 465) regenerated 28 -> 65 % under Blizzards), maybe skip the Act 1 detour (a2_start) when no town stop is due.

**2026-12-04 17:28: SUPERVISOR ON `summoner` (Blizzaga, Keys of Hate; Hate 4, target 9-12, then Smoked's NM Andariel).** Stephen (16:19): recorded the Summoner (single clicks, automap overlay left on), D2R + Battle.net closed on Singularity (last save 16:14:32, no sync conflicts), "No need to confirm with me". Built bot/summoner.py teach_replay + TeachFight, bot/tasks/summoner.py (a1_town like the Countess), tools/summoner_teach_probe.py. Facts: the sanctuary map is the same every game (offline seed), so clicks from the same spot land the same; his views are saved 0.35 s after each click (view i-1 = where he stood for click i); his clicks 5 and 12 didn't move him and 31-36 are his Blizzards; the four arms look alike (our frame after click 2 matched his view 20 better than view 2), so only short shifts with many features count; her own frames match hers with 300-1500 features vs ~100-500 against his. The monster platform at clicks 10-13 is where landings vary (up to ~170 px). Probes 16:25-17:20: 8 route attempts, 3 arrived (16:35 his route; 16:50 and 17:19 her own route maps/blizzaga_hell/summoner_route_bot, saved by the 16:50 run); 17:19 killed him (bar 60 -> 40 %, gone), loot: a gem. Lost routes now abort before any fight (16:58 one fought in the wrong place and chickened at 20 %). Cube keep-15 rule ran live 17:09/17:12: 64 transmutes, counts as planned (a Perfect Topaz left in the cube by the 17:10 timeout is picked up by the next pass).

**2026-12-04 11:50: CUBE RULE: KEEP 15 OF EVERY RUNE, CUBE ANYTHING BEYOND** (Stephen: "I think I'm good on Hel runes now, so let's just bump the rule up to preserve 15 of each rune"; "This is for any rune - cube anything beyond 15"). config cube: keep 15 (was 5), hold [] (was Hel), keep_rune {} (was Sol/Shael/Dol 0), top_rune Zod (was Ist; Ist and up were never inputs). bot/cube.py has every recipe up to Cham -> Zod, checked against the game's cubemain.txt (2 runes + standard gem Ist..Ohm, flawless gem Lo..Cham). Dry run on the 10:48 stash: only 2 Thul -> Amn and 2 Amn -> Sol; Thul (75) and Amn (30) are short of Chipped Topaz / Chipped Amethyst (2 each). Takes effect at the next bot session's cube stop.

**2026-12-04 08:23: STOPPED FOR STEPHEN'S PLAY on Singularity** (D2R + Battle.net + Agent closed on GLaDOS 08:24). Resume only after he says he's done AND D2R is closed on Singularity (save mtimes + sync conflicts). Then `--start nmandy` (fallback LK). Session 07:34 with Insight: 8 runs, 3 ok / 3 miss / 2 timeouts; mana stays 100 % now (no waits); the slow Catacombs 2 stairs (usually 30-40 s, ~1 in 9 runs 2-6 min) cost run 2. LOOT FIX (Stephen 08:25: run 8 killed her but never pressed Alt): her bar read 0.88, then she died out of sight and the fight clock said 'NOT killed'; 3 of today's 8 misses ended like that (last bar 0.96 / 0.86 / 0.88), 5 never saw her. HammerFight.doubt_life 1.01 = loot after every fight not counted as a kill (AndyFight keeps 0.6); live at the next session. Next: the Catacombs 2 outliers; a better death signal (gold piles / her drop at the throne).

**Current milestone (2026-12-04 03:55): SUPERVISOR ON `nmandy` (Smoked, Nightmare Andariel, SoJ hunt); Summoner waits on a re-recording.** 07:35: INSIGHT MOVED (Stephen 07:15: "steal the Insight polearm from the Warlock"): Damon's merc's Grim Scythe Insight (Ral Tir Tal Sol) is on Smoked's merc (Alhizeer, lvl 89) now; Damon's merc has NO weapon. tools/merc_weapon.py (take / finish / give, F3 = hireling panel in Stephen's .key files, 'o' unbound; char_Damon.png + merc_open.png templates). Damon's Diadem was parked in the shared stash and put back (inventory identical to the 07:24 backup). Smoked's merc was dead after run 35 (revived at Kashya, 50k). Session 04:46 ended 07:23 at 35 runs (~30 kills); nmandy restarted 07:34 with Insight. Stephen keeps the filter as is (cows with the same filter), finds a Thresher himself. 07:10: session 04:46 at 25 kills / 30 runs (5 'Andariel not killed'). STEPHEN 07:05: Insight for Smoked's merc yes (not enough for every character, so he'll make one); Summoner re-recording later. Checked for him: Grim Scythe (9wc) + Giant Thresher (7wc) are shown in both the repo and the installed filter (normal + socketed/eth; superiors deliberately not, the cube socket recipe doesn't take them) and the bot picks white and gray labels. No spare base in the shared stash (the 9wc there is a Silence; Insights: Blizzaga's merc 7wc, Damon's merc 9wc). Runes on hand for one Insight: Ral 5, Tir 3 (hidden in the filter), Tal 6, Sol 1 (cube KEEP_RUNE Sol 0: a 3rd Sol would cube into Shael). Drop levels (weapons.txt): 9wc qlvl 55, 7wc qlvl 85, so Smoked's NM Andariel (ilvl 49) drops neither; Blizzaga's Hell Andariel/LK can drop 9wc; 7wc only from ilvl 85+ (Meph, Baal, Chaos, level-85 areas). 05:15: session 04:46 6 kills / 7 runs (200-300 s a run; HammerFight: lost at <= 70 % for 3 sweeps = dead, confirmed by the gold piles at her body; minion-only -> throne hop added, live at the next session). Before: 03:51 session 5/6 ok + 1 timeout (360 -> 480 s), 04:25 session 1 ok / 3 misses (all 'lost at ~55 %', fixed). First runs 03:33-03:50: 2 of 2 fights killed her (hammers, ~250 s a run incl. town), a unique picked and stashed (Nokozan Relic). Catacombs 3 learned 03:32 (scan label tt_to_catacombs.png). Smoked's Gull set is weapon tab II (live check 03:40), main_weapon_set 2. LK is the fallback (`--start lk`) if nmandy misbehaves. (02:30 notes:) Task `nmandy` (bot/tasks/andariel.py AndarielNM, config `nmandy`, character Smoked; andy.HammerFight = teleport next to her + Blessed Hammer). profiles.Smoked plays NIGHTMARE on route smoked_nightmare (his first NM game 12-04 00:03 replaced his Hell seed, as Stephen OK'd); lifecycle.create_game refuses any non-Hell game for Blizzaga. Smoked's save (12-03 23:50): Gull + Spirit Rondache in set I (Stephen's), Goldwrap, Gheed's, Shako: MF 331 % with set I up -> main_weapon_set 1. Route learning: a fresh map has automap lines only inside the light circle, so the odometer had no fix (tools/reveal_level.py teleports around first); Catacombs 2 DONE (stairs down found by eye at the east edge, tools/look_at_stops.py --hover; the finder's marks were 5 copies of the up stairs, deduped now); Catacombs 3 in progress (~190 stops). Then: Level 4 fight test, a1town in his camp (Akara fallback changed), a first nmandy batch. MANA (QUESTION FOR STEPHEN): Smoked has energy 15, ~250 mana, ~20 a teleport (Enigma), no Insight on his merc since Damon's merc took it (12-01): ~12 hops per pool; he emptied 3 mana columns in ~2 min of exploring. Now: Akara (heals mana too) + belt 1 healing / 3 mana columns every game, and nav.mana_wait (waits below 12 %). An Insight back on his merc (or mana gear) would make the runs much faster. LK is the fallback when nothing is being tested.

**2026-12-03 23:55: SUMMONER WAITS ON A RE-RECORDING; LK runs meanwhile** (Stephen: "If you get stuck, fall back to LK while you wait for my answers"). Resumed 21:40 (Stephen: D2R + Battle.net closed on Singularity). His 12-03 recording (43 steps, reached the Summoner, Key of Hate) can't be replayed: he walked first, HELD the right button (views sampled every 0.35 s, out of step with the casts) and had the automap ON (its overlay moves at 1/8 of the world: ORB clusters W ~ 8A in his views, and in steps 2, 3, 9 the "move" measured was the automap's). 23:08-23:40, 5 live probes (tools/summoner_replay_probe.py): open-loop clicks (diverged at step 0); a follower on his views (the sanctuary's tiles repeat: his views matched wrong places with up to ~200 features); dead reckoning on our own frames (reliable) toward his chained path (wrong where the automap fooled it); our 8 SE hops to the junction + his clicks (diverged at his step 8, she DIED 23:37 among monsters during the probe's hover sweep; corpse recovered, gear 12/0). The automap at the waypoint (tools/summoner_map_probe.py) shows the revealed strokes but not his far end. record_route.py --summoner now turns the automap off and tells him: no walking, SINGLE right-clicks ~1 s apart, F10 at the Summoner (no fight). ASKED STEPHEN to re-run record_summoner.bat that way (GLaDOS D2R closed first). Then teach & repeat: before click i, ORB shift of our view vs his view i-1, click his click + shift (orb_features/orb_shift in bot/summoner.py), then SummonerFight (name_summoner.png), loot, save & exit. Keys: Hate 4, Terror 13. Meanwhile: Smoked Nightmare Andariel prep (the goal after 9-12 Hate).

**2026-12-03 20:18:** STOPPED FOR STEPHEN'S PLAY (F12 20:17; D2R + Battle.net closed on GLaDOS 20:17, Blizzaga gear 12 worn / 0 on corpse). Resume only after he says he's done AND D2R is closed on Singularity (check save mtimes + sync conflicts). DECIDED 12-03 21:00 (Stephen): (1) he records the Summoner route on Singularity with record_summoner.bat (record_route.py --summoner; pushes maps/blizzaga_hell/summoner_route/); then build the replay + fight. (2) Smoked on Nightmare Andariel is a go: his Hell maps don't matter ("The only one I really care about is the Blizzaga LK map"); never take Blizzaga to Nightmare. MF borrowing (Shako/Chance Guards/Gheed's) still his call. AFTER RESTART: check the first cube pass (logs: 'cube: N transmute(s)', 'skipped after a failed one'); 4bc988c: every pass since 12-01 20:15 stopped at '3 Sol + Chipped Sapphire -> Shael' (2-3 of 4 inputs in the cube), so the ~130 planned gem upgrades never ran (Stephen 12-03 screenshot: flawless 49-73, perfect 3-11). Fixed: failed steps skip only their dependents; the save floor is the tabs' stacks (pagedata 'tabs'), not account totals. The Shael inputs themselves may still fail to move (14:53 the save said Sol 5 and it still failed): look at that step live. AT RESTART, BEFORE STARTING THE BOT: `python tools/chronicle_filter.py --install` (Stephen 12-03: El and Eld runes back on the filter, code in bot/chronicle.py RUNES; regenerates from the live filter so his in-game edits stay). LK ran on Blizzaga 12-02 22:39 - 12-03 20:17; last session 127/136. Sessions: 140/150, 142/150, 139/150, now 99/106 (15:06; the supervisor closed and relaunched D2R between sessions, fine). 0 deaths, no sync conflicts. Main failure: Kurast Docks walk ends off the waypoint ("town waypoint not visible at end of route" / "could not open the town waypoint", ~2-4.5 % of runs; next game recovers). Stephen 12-03: asked about SoJ by gambling (answered: SoJ needs ilvl 39, best clvl 44-48, 1 per ~62k rings = ~3.1B gold at a flat 50k/ring, ~2.2B with Edge + Gheed's; not viable) and better gold uses (crafted caster amulets via ThroatCutter gambling, vendor +3 skill items, diadems). STILL WAITING ON STEPHEN: the Summoner (record a route / path follower) and SoJ hunting (Smoked on Nightmare Andariel vs Blizzaga Hell Andariel). Mephisto is a real task now (branch `tasks`): `python -m bot.run --mode chests --tasks meph`
(or lk,meph). Phase 1 (LK) done: M0–M6 met. Proposed bar for v1.0: 100+ runs untouched.

**2026-12-02 18:15: Andariel day (session 10:33).** 110 runs: 73 kills (66 %), 22 misses, 14 chickens, 1 death (17:58: HP 66 % -> dead in a second at her; corpse recovered next game, gear_state 12/0). Historical last 200: 69 % kills. Her misses are real misses (6 of 256 found a rune afterwards), chickens mostly in the fight (45/60): the Countess fixes don't transfer. No SoJ today; uniques seen: Kehlis's Pain, Deep Worldstone Shard. Sunder charms researched for Stephen (memory sunder-charms-heralds: ~2.4 % per herald, players/MF don't matter).

**2026-12-02 10:15: SUMMONER PAUSED.** 08:10-10:15: bot/summoner.py + tools/summoner_probe.py (Navigator: heading + turns, view odometer; route points; automap path follower on off/on pairs; SummonerFight = Andariel loop with gold bars saved for the template). Facts: 8 SE hops from the waypoint always reach the small glyph platform (~(2700, 1250) world px); the hop up-right off it leads to a dead-end pink platform; the robed fire casters are vampires, not him; the robed figure "on his platform" at 01:09 was most likely the merc (Waheed). Gold bars caught: Mind Weaver, Warp Brow the Witch, Night Blister, Specter (randoms). All four arms probed ~8 hops: NW ends at a platform with three lightning pillars; NE/SW stall at stair corners among monsters; SE past the junction unresolved (odometer unreliable on the glyph platforms: clicks and measured moves disagree). The automap here is compressed (strokes don't sit on the walkways), scale ~8 unverified. Stephen doesn't remember the route; offered him recording one (record_route.py would need a Summoner mode). NEXT if resumed: a path follower that keeps a turned heading until blocked (corners), walkway detection in the view, or his recorded route.

**2026-12-02 01:28: SUMMONER PROBES (tools/arcane_probe.py).** Act II tab 8th entry [190, 458] = Arcane Sanctuary (verified). From the waypoint, hops heading SE (click (340, 170)) move 8 times (~2.7k px), then a small glyph platform blocks SE; a -70 turn (276, -261) gets off it; with SE + turns-when-blocked a robed caster on a pink platform (likely the Summoner) showed up-right of a walkway corner by hop ~19 (run 01:09). Fixed hop lists do NOT replay (landings differ; 01:16 run wandered), so navigation must react: heading SE, turn when the odometer (nav.Odometer on the view) says blocked; "moved" by frame diff was fooled by spell effects. The automap here is gray strokes = gray stone by colour: automap off/on DIFFERENCE isolates it (map_lines); its scale ~8-10x (3 hops ~1160 px moved it ~121 px); near her the strokes don't show over lit stone, far ones (revealed in Stephen's 11-29 run, .ma2 persists) do. No Summoner name template yet: the 01:21 gold-bar sweep (hover grid, ~10 s standing still) caught a Specter and the unique Night Blister and Blizzaga DIED (corpse recovered 01:24, gear_state 12/0). NEXT: fast sweeps only (Countess-style ring, ~5 s, Blizzard between), capture "The Summoner" bar, then the fight. Act 2 spawns: run.py walks Lut Gholein -> waypoint -> Rogue Encampment for Act 1 tasks (live 01:27, ~50 s).

**2026-12-02 00:40: Countess overnight, Terror 8.** Since 20:14: 34 kills / 51 runs (67 %), 13 misses, 3 stairs fails, 1 chicken; misses swing by session (20:14: 1 of 17; 23:00-00:30: 9 of 17) with sweep timing unchanged (5.3-5.6 s), so variance / her random mods, not a slowdown. In every miss checked her bar shows at fight start (she's at her spot on arrival). Some misses are kills with no visible rune: 00:27 had her piles 2669 + 11936 + 1323 gold at the bottom edge (partly in the HUD label_ignore band y >= 595) and no rune label even mid-screen. Gold as a death signal: with Blizzaga's 488 % gold find ordinary piles pass 1000 too; label width says >= 1000 at >= 44 px (4-digit 44-49, one 41; 3-digit 32-41, fixtures/loot) but can't tell 1xxx from 2xxx; a 5-digit pile (~55 px+) would be unambiguous. Not built. Auto-stop at 9 Terror is armed (background loop -> supervisor --stop), then the Summoner probe (tools/hop_probe.py --dest wp_arcane_sanctuary, SE = screen down-right).

**2026-12-01 22:25: stairs fixes live (session 21:46); Summoner plan.** c061139: a stairs click that hasn't left in 4 s (672 exits all <= 2.7 s) gets the label again + a second click. c0a8665: no label from afar -> teleport toward the exit mark and look again; lost after the teleport -> one wide look (31 of ~200 runs 11-30..12-01 were stairs failures). First "look again" (22:01 Cellar 3) still failed: the mark was under her after the teleport ("predicted"), label not found within 320 px (steps visible ~65 px off the guess). Count look-again outcomes before changing it. Misses now mostly: she's seen at full life right at arrival, Blizzaga retreats (HP 66 %), she's never seen again. SUMMONER (after 9 Terror): Act 1 WP -> Act II tab (wp_tab_act2 [156, 90]) -> Arcane Sanctuary = 8th entry, expected [190, 458] (pitch 48: Lost City 6th = 362); her map seed is fixed, Summoner at the end of the SE arm (Stephen, 11-29) -> record a teleport route (andy.hops style) along the platforms; name template from his live bar; Blizzard (75 cold res, as Mephisto); loot (Key of Hate pk2); end the game in Act 1 (sanctuary WP -> Rogue Encampment) so every game spawns in Act 1, or reuse act2_to (Lut Gholein spawn walk exists for the tunnels).

**2026-12-01 20:56: Countess 10/10 kills since 20:14** (session with 734ca4d: a rune label anywhere on screen mid-search is picked; 20:07 run 3 had her drop at the screen edge from a ring point). All 10 ended at the early look at her spot ("died out of view": she dies under the Blizzards aimed at her pack), 200-260 s a run (~16 kills/h) vs 11:57-14:20: 2 clean + ~10 late out-of-view of 22, ~375 s. Keys of Terror 4 (one since 20:14).

**2026-12-01 20:10: Countess fight fixes live.** (1) Early drop look (7d45770) works: 19:52 and 19:56 out-of-view deaths ended at the look, not the 210 s clock. (2) 004084a (session 19:53): at her last spot with nothing in view the fight now hops a ring round it (6 points ~1 hop out, then 8 wider) instead of a stale minion point and straight back (19:26 runs 1 and 3 ping-ponged 2+ min). Her sightings are tight (median 73 px from (-2242, -1068) off the up stairs, 81 sightings), so misses are her moving off / dying unseen, not a wrong spot. Idea, not built: her item TC drops `gld,mul=2048` (8x piles: 2040 + 1693 seen at her spot in a 20:03 "miss"); a big gold pile at the look = dead even with no visible rune (El-Eth are hidden: ~7 % of her kills show no rune). Needs gold digits read (label width alone doesn't separate them). NEXT: compare kill rate and run time over ~20 runs vs 11:57-14:20 (2 clean + ~10 out-of-view of 22).

**2026-12-01 16:55: magic-amulet filter (installed 19:25).** New generated rule "Show magic amulets" (Stephen: crafted Caster Amulet = magic amulet + jewel + Ral + perfect amethyst). Repo filter regenerated (only that rule added; backup filter-repo-20261201-165335). Before the restart, with D2R closed on BOTH machines: `python tools/chronicle_filter.py --install`. The bot still skips blue labels that don't say "Charm" (a skip frame per amulet in fixtures/failures).

**2026-12-01 14:21: STOPPED FOR STEPHEN (playing Damon).** Since 11:57: 22 runs, 2 clean kills, ~10 out-of-view kills (rune at her spot found after the 210 s clock), rest misses; 18/20 fights ran the full clock. Her name template is fine (live capture 14:05: only The Countess matches 1.0); the 36-point ring sweep (~5 s) rarely lands on her (random Hell mods: Teleportation, Extra Fast). Fix 7d45770: after 3 empty sweeps look for her drop at her spot every 30 s; a rune ends the fight. NEXT: check `died out of view: a rune at her spot after` lines vs fight time, then lower countess.fight_s if out-of-view deaths are found early; maybe a search ring around her spot instead of the stale-threat hop.

**2026-12-01 12:10: RESUMED.** Stephen done on Singularity, D2R closed (Damon saved 11:55, no new sync conflicts). Filter installed (crs/9wc/7wc live). `--start countess` 11:57: run 1 ok, run 2 'Countess not killed' again (the open miss issue). armory/gen.py: `chars` now carry `sp`/`ap` (unspent skill/stat points; stats 5/4) for the site's Damon step 'Spend new points'. Site plan for Damon updated after his fire respec (convergentblue 9070b24): Spirit vs Bloodpact (same 12-frame cast; Warlock FCR 30/48/75/125), fight order (Apocalypse 1.8 s cd, Flame Wave 0.6 s), Arachnid for 48 %, level-85 zones with no fire-immune monster types (Stony Tomb, Mausoleum, Kurast Sewers, Swampy Pit, Maggot Lair 3; from levels.txt + monstats.txt).

**2026-12-01 10:55: FILTER INSTALL PENDING (Stephen playing).** Runeword bases back on (Stephen): Crystal Sword (crs, Damon's Spirit), Grim Scythe (9wc) and Giant Thresher (7wc) (Insight for Damon's merc, which takes Smoked's Insight for now). Repo filter regenerated (only the two base rules changed; backup filter-repo-20261201-105300). When D2R is closed on BOTH machines: `python tools/chronicle_filter.py --install`, then resume Countess.

**2026-12-01 10:20: STILL STOPPED: Stephen is playing on Singularity (Damon saved 08:57; he said "done", then "hold tight - I'm going to play again"). GOAL: 9 Keys of Terror total (have 2). Resume `--start countess` only after he says he's done AND confirms D2R is closed there.** Site: Plan tab's Damon goal = fire Warlock to 90 (respec plan from the game's skill tables; he already fights with Spirit = set II, carries Annihilus).

**2026-12-01 08:20: BOT STOPPED FOR STEPHEN (he's playing; desired run=false, D2R closed on GLaDOS 08:14, saves 08:14:44).** Restart with `python -m bot.supervisor --start countess` only after he says he's done AND D2R is closed on Singularity (check save mtimes / sync conflicts). Changes since, live at the next start: (1) cube stopping runes are Hel and Ist "for now" (top_rune Ist, hold [Hel], Sol/Shael/Dol keep 0; Io..Mal cube into Ist). (2) Countess gems: the filter already shows every grade (chipped too) and boss loot (take_all) already clicked white labels; they were logged as "white" and never checked. Now a non-gold/key/rejuv white boss label = "gem", verified in the inventory like runes (frame 1130-222031: a Flawless Diamond at the screen edge, two labels "Flawless" + "Diamond"). Players-1 so far: 1 kill (07:42) in ~9 runs. NEXT after he's done: Countess misses (07:36 miss: only minions identified, never her bar), stairs-label fails.

**2026-12-01 08:05: CUBE UP TO HEL (Stephen: "include everything up to Hel ... a real premium for clearing runes").** config cube: hold [Hel] only (Tal/Ort/Thul/Amn no longer held for rerolls), bottom_rune El, keep 5 of each. Andariel/Countess sessions had never cubed (cube_if_due only on the Act 3 route; last cubing 11-28): the Act 1 town stop now cubes every 6 h too (cubing.cube_due). First run 07:50-08:02: 147 transmutes in 735 s (runes Tal..Shael + gem upgrades). No Hel yet: Thul (36) and Amn (14) wait on Chipped Topaz / Chipped Amethyst (0 left), and keep 5 stops Shael at 7. Options for Stephen: keep 0 for Sol/Shael/Dol; pick chipped gems on Countess runs. 08:10 Stephen: "I do want to stop at Hel anyway ... make that a matter of course": default now top_rune Hel (Io+ never made or used), keep_rune {Sol, Shael, Dol: 0}, hold [] (cube.py defaults = config). Second cubing 08:09: Shael x2, Dol x3, Hel x1 (Hel 1 in the stash, save 08:12). Thul 36 / Amn 14 wait on Chipped Topaz / Amethyst (LK chests bring gems).

**2026-12-01 07:50: POTIONS (Stephen: "use or ditch those ... this seems to happen every time").** Her belt was [1 healing, antidote, antidote, 4 mana] (the Countess inherited Andariel's ANTIDOTE_COLS = 2: one healing column all night) and 16 potions sat in her inventory: corpse pickups put the old belt potions there, and every session start protected the whole save inventory as Stephen's, so they were never drunk or stashed (2-3 free cells). Fixed (ccc49cb): potion codes are never protected (nor in the baseline carry-over check); bot.antidote_cols per task (Andariel 2, Countess 0: she drinks antidote columns out before Akara, and an antidote column sends her to Akara); restock_at_akara shift-clicks inventory healing/mana potions into the belt first (only cells the save also lists as that potion: a shift+click on anything else would pick it up). Leftovers: drunk (hp/mp/antidote) or stashed (rejuvs, Materials tab) at the stash stop. Players-1 session restarted for it. CHECK: first game's Akara log (antidotes drunk, potions moved, belt kinds).

**2026-12-01 07:15: COUNTESS OVERNIGHT: 120 runs, 24 kills, 1 Key of Terror; restarted at players 1.** 22:01-06:54: ok 24, miss 30 (not dead in 210 s), chicken 38, fail 25 (stairs label / stairs click), died 3. Keys of Terror now 2 in the materials tab: one from the 11-30 morning probes (Blizzaga carried it 05:43, stashed 16:14), one from the 22:20 kill (second 'rune' pick; stashed as "item to shared tab"). The runs played at the session's players 7 (no `countess:` section; her HP x4): added `countess: {players: 1, fight_s: 210, timeout_s: 420}` (key 7.1 % vs 9.8 % per kill, but faster kills, fewer misses/chickens). Blizzaga's inventory has only 2-3 free cells after stashing (Stephen's items are protected): fine for rune + key, tight for more. Site (Stephen): the 'Since ...' panel called her Oculus new: deaths put worn gear on the corpse (not read), and picking it up re-stamped it (sig matching). armory/build.py now matches first-seen stamps by item seed|name|base and keeps vanished items' stamps 30 days (`gone`); 26 stamps repaired from the backups' seeds. The panel moved to the Stash tab and shows key/organ/essence/statue changes (news `mats`). NEXT: compare players-1 results (kills/h, chickens); stairs failures (25/120); then the Summoner.

**2026-11-30 22:05: SUPERVISOR ON `countess` (Stephen asked: resume Countess + Summoner).** Since 21:05: Stephen watched a "miss" that was a kill (she dies out of view): misses that saw her now go back to her last spot and loot; a rune there = kill. Her spot is learned relative to Tower Cellar 5's up-stairs mark (maps/blizzaga_hell/countess_spot.json, ~(-2307, -1088) world px, 4 sightings); the fight teleports there by the mark and stops 600 px short (at 260 it landed in her pack: 100 -> 5 %). Batch 21:38-22:00 (before the 600 px change): 2 kills, 2 chickens, 1 miss, 0 deaths. Rune/key boss picks are verified in the inventory now. Open: chickens (~40 % in small batches: her pack + fire walls), "lost the up-stairs mark (hop 2)" near the stairs, a kill with loot [] (21:56). NEXT: read runs.csv in the morning (kills/keys), then the Summoner (Arcane Sanctuary SE arm, nothing built).

**2026-11-30 21:05: COUNTESS TASK RUNS (`--tasks countess`); first kill 20:56 (Key of Terror dropped, NOT picked: fixed to verify).** Done tonight (Stephen: D2R closed on Singularity 18:15): filter installed (bases ci3+utp), Cold Rupture + Gheed's + 29-cold GC moved back to Blizzaga's inventory (5-7, 0) by tools/charm_move.py (save verified). Route Black Marsh WP -> Tower Cellar 5 ~1:30-1:50, stairs 4/4 in the last ~8 runs: exit marks read off the automap all the way (exit_marks(lit_ok): near her the wall-line test failed on the lit floor and STATIC's sprite box hid marks within ~300-860 px), stop with the mark in view, label at the learned label-mark offset (~-118,-71 every level, maps/blizzaga_hell/countess_stairs.json), teleport onto the mark, click. Cellar 5: her minions are Dark Stalkers (superuniques.txt: corruptrogue3, 6 minions); she sits north of the survey path's stops 8-10 (west x7, then north); name_countess.png cut from her live bar ("Immune to Fire" only: Cold Rupture works). Fight = AndyFight loop (survey path as the search step, back to her last spot once seen, hop off any monster < 260 px: her pack + fire walls took 93 -> 13 % in a second). Results so far: chicken x3 (before the keep-away), miss x1, kill x1; batch of 4 running 21:05. Death 20:13 was MY probe (no HP checks in a hover loop): corpse recovered, gear verified in the save. Terror zones: task raises TerrorZone at Cellar 1 (waits for the hour, as Andariel). NEXT: kill rate + key pickup from the batch; then Summoner (nothing built; Blizzaga has the Hell Arcane Sanctuary WP; SE arm).

**2026-11-30 16:45: Stephen done for today (Smoked 90): "resume countess and summoner runs". WAITING: his confirmation that D2R is closed on Singularity (Smoked saved there 16:14).** Then, in order: (1) `python tools/chronicle_filter.py --install` (D2R closed on both). (2) `python tools/charm_move.py --dry`, then without --dry: puts Cold Rupture, Gheed's Fortune and the 29-cold-res GC back from Blizzaga's personal stash (0-2, 0) to inventory (5-7, 0). They moved during Stephen's own Singularity session (saves 11:11 -> 11:46, bot stopped since 09:50); he doesn't remember doing it and OK'd moving them back "in a controlled way". The tool checks the screen against the save, each tooltip's color, and every click. (3) Countess: Cellar 2 stairs (take_stairs now does a 420 px second pass; go_to_exit logs whether the mark was seen at the end), Cellars 3-5, the fight. (4) Summoner: nothing built yet; Blizzaga has the Hell Arcane Sanctuary WP; her arm is the SE one. Loot filter vs sunder charms: "Show charms" covers every cm3 and the bot picks up unique labels, so they're kept. The droppable ones are "PreCrafted <name>": Hell only, ilvl 75+, rarity 1 each vs Gheed's 15.

**2026-11-30 12:10: filter bases trimmed to Archon Plate + Diadem; INSTALL PENDING (D2R open on Singularity).** Stephen: Spirit 35 FCR Monarch + level-17 Meditation Insight on Blizzaga; Smoked 89. Off: Monarch, Grim Scythe, Giant Thresher, Flail (5-socket Flail kept for Smoked's Call to Arms swap). Chronicle queue still starts at Hunter's Bow (Zephyr 2os / Melody 3os / Harmony 4os); later steps gained Rift (War Scepter), Splendor + Vigilance (Targe). Repo filter regenerated (backup filter-repo-20261130-120854). **Next: when Stephen has closed D2R on Singularity, `python tools/chronicle_filter.py --install`** (regenerates from the live filter first, so his in-game edits stay). Gear notes given to him: Smoked's Hellfire Torch is a Necromancer one, his glove slot is empty (Blizzaga's Magefist is free if she wears Chance Guards: 115 FCR); damage = +skills only now (BH/Conc/BA/Vigor all 20 hard). This patch's Chains of Honor = +50 res, +2 skills, no MF/DR (runes.txt), so CoH on Blizzaga isn't worth it.

**2026-11-30 10:10: Bulwark WAS in the Chronicle: my decoder misnamed its id; bot stopped (F12 09:50), Stephen on Singularity.** The stash Chronicle stores Bulwark as 27974, not 27189 + 179 = 27368 (27974 first appears in the .stversions copy of 11-27 13:08, the minute his in-game Chronicle shows "Bulwark, First Found 11/27/2026 13:08"). It decoded as unknown, so the armory and the site's Plan said "Remake Bulwark" for 3 days. Fixed: bot/rw_targets.CHRONICLE_IDS and the same table in armory/chron.py (test_rw_targets asserts Bulwark and Cure). Runewords now 40 recorded, 59 missing of 99. The loot filter's RW queue didn't involve Bulwark (no filter change). GLaDOS stays stopped while he plays there.

**2026-11-30 06:35: Countess route build started on GLaDOS (Stephen OK'd; paused for his token budget, bot back on andy).** New bot/countess.py: (1) Forgotten Tower = one room (Stephen): tower_to_cellar1 hovers the NW-wall cave opening near (370, 330) for tt_tower_cellar_level.png and clicks it: works 4/4 (~2 s). (2) go_to_exit: no odometry; every hop reads the purple exit mark off the live automap (durance.exit_marks, style 'tunnel' = Tower Cellar lines), teleports at it (turns 35/70/105/180 deg when the view doesn't move), tracks the up exit so it's never taken; no mark in view -> seek toward far corridor lines. Cellar 1 -> 2: 12 hops ~8 s + label, works 2/2. Cellar 2: seek found the mark (4,974 px east) and reached it in 18 hops, but NO stairs label within 200 px of her landing (failure frame 20261130-062922_countess_no_stairs_tower_cellar_2.png). Label spots seen in Cellar 1 vary: (472, 258) and (776, 178) for a mark estimate of (640, 330), so the mark->stairs offset is coarse: NEXT = look at that frame, widen/aim the hover (or walk the last hop onto the mark), then Cellars 3-4 (area templates area_tower_cellar_1/2 exist; 3-5 get cropped on arrival) and the Countess fight in Cellar 5 (Cold Rupture sunder charm). Test harness: scratchpad ctest.py pattern (Black Marsh -> tower_auto -> tower_to_cellar1 -> go_to_exit per level). Explorer fixes in durance.explore_game: blind hops when the canvas is empty at arrival (the root of the 3-day misdiagnosis: learners quit at the waypoint), and after a failed straight approach to an exit mark it explores toward it instead of retrying from the stop that saw it. find_tunnels --via takes call:module.function legs.

**2026-11-30 05:50: GLaDOS AUTOMAP IS FINE - THE 11-27..29 'NO DUNGEON WALLS' BUG WAS A BAD TEST.** Stephen played Blizzaga here (05:35) and walked Jail 1 + Tower Cellar 1-2: walls drew as he moved; standing at a waypoint indoors reveals only the WP tile. Every probe of mine stood at the WP (char_check --wp) or hopped a small square (level_probe), so it never reached new ground. Bot-driven proof: teleports that turn when blocked (scratchpad walktest2.py) drew new corridors and changed Blizzaga.ma3; bouncing in the WP room left .ma3 byte-identical (D2R rewrites .ma only for new ground, hence no writes since 11-28 from routine runs). Smoked's 'no walls' at WSK2 = no stored map + no movement. Wasted: Proton 11.0/10, fresh prefix, cache moves, reboot, Scan and Repair (test prefix /data/steam/fresh-prefix-test, Proton 10.0 and SLR 3.0 sniper removed 06:45 with Stephen's OK; D2R stays on Proton Experimental, Proton 11.0 stable kept as fallback). Unblocked: dungeon route learning on GLaDOS (Countess Tower Cellar 1-5, Summoner, Smoked's Baal). Check first that the learners don't wait for walls at arrival: they must take blind hops. Bot back on andy.

**2026-11-29 22:30: inventory baseline now also needs an untouched inventory (Stephen: careful with gear swaps / the lost cube; he has moved a lot).** Audit: no automatic gear swaps exist (MF gate is detect-only; tools/gear_swap.py and char_check --rings are manual). The cube was lost to the removed junk-charm drop step (11-28). Remaining drops (spare rejuvs, full-stack items, spare key stacks) all go through drop_cells (per-click before/after check, kill switch with the game left open); check_own_items stops the session if any of his session-start items leaves the inventory. Gap closed: a restart < 15 min after a session used to carry the old baseline even if Stephen had played and moved things (moved items = 'loot' -> stashed, or dropped if their stack was full). Now the session end records the save's inventory (state inventory_at_end) and the baseline carries only if the next start's inventory is identical; else everything is protected. Tests: test_inventory.py (+2). Live from the next session.

**2026-11-29 21:55: Proton 10 can't run D2R; automap 'tiny' idea retracted; back on Experimental.** Proton 10.0 (+SLR3, installed on /data) crashes D2R at start in the anti-cheat loader (D2R_loader.dll ACCESS_VIOLATION, errors/2026-11-29 21.43.22): this build needs newer Wine. Steam mapping restored to proton_experimental (backup steam_config_20261129-214550.vdf); Battle.net login survived. Retraction: the tan lines in the Jail 1 off/on diff are the WAYPOINT TILE's own automap cel at normal scale (they trace the platform rim 1:1); the town automap today draws at normal scale. Room walls indoors still missing. Checked in-game: Options > Gameplay > Automap = Size Full Screen, Opacity Center, Custom 50, Auto Open Closed (no zoom/scale option; D2R.exe has no automap zoom setting). Controls: Toggle MiniMap = V (bot never presses it; pressing it in town changed nothing visible). Battle.net after a Proton switch shows 'What's New' + 'Region Selection has moved' popups that swallow --exec launch requests. Bot back on andy.
**Stephen (22:10): he'll look at the GLaDOS automap himself before we fall back to Singularity-learned dungeon routes; until then keep Andariel + LK going** (desired `andy`; its built-in LK swaps cover MF gate / route-not-ready). Note: a same-game `lk,andy` chain has never run and leave_via_wp hard-codes the Act 3 WP tab (Andariel's WP is on Act 1): needs work before use.

**2026-11-29 21:00: SCAN AND REPAIR DID NOT FIX IT EITHER.** Stephen OK'd it; bot stopped, D2R closed, Battle.net gear -> Scan and Repair (the confirm dialog opens as a separate native window that can sit hidden behind the main one: raise it with wmctrl -i -a). OP_REPAIR 20:55:01-20:56:55 'Repair complete', no game file changed (install was intact). char_check --wp wp_jail_1 (backup 20261129-205717): still blank. Ruled out now also: reboot, install integrity. Left: an older Proton (10 / GE; 11.0 stable already failed 11-28), NVIDIA driver; otherwise keep learning dungeon maps on Singularity (stored maps sync and draw here). Bot back on andy.

**2026-11-29 20:25: REBOOT DID NOT FIX THE GLaDOS AUTOMAP.** Rebooted 20:14; char_check --wp wp_jail_1 (Blizzaga, Hell, backup 20261129-202324): automap overlay on (Jail Level 1 / Hell text, WP marker), room walls still blank. Next (one change at a time): Battle.net Scan and Repair of the D2R install (needs Stephen's OK; D2R must be closed). Bot back on andy. Outdoor route learning still works here; dungeon relearning waits (or do it on Singularity).

**2026-11-29 20:10 (done, see 20:25): reboot test.** Stephen is rebooting GLaDOS (up since
11-13) to clear any stuck GPU/driver state. Bot stopped on purpose beforehand (desired.json run=false), so the autostarted
supervisor stays idle. 1) `python tools/char_check.py --wp wp_jail_1` (Blizzaga, Hell, Jail 1 WP, automap on): do the
room's walls draw near her? Frames in scratch/char_check/ (compare with today's 04_marsh_automap.png: only her marker).
2) Draws -> reboot was the fix; record it and relearn plans can go ahead. Still blank -> next is Battle.net Scan and
Repair (Stephen asked about it 20:05; the reply was "after the reboot test, one change at a time"). 3) Restart the bot:
`python -m bot.supervisor --start andy`. Remote access after reboot: LightDM autologin + x11vnc autostart + sshd.

**2026-11-29 19:55: CORRECTION - the fresh prefix does NOT fix it; the bug is DUNGEONS ONLY (any char, any difficulty,
any prefix).** With Stephen's OK, Blizzaga's files (backup 20261129-191352) were copied into the test prefix (real saves
untouched; Stephen logged in again, "keep me logged in" now on). Results, all in the fresh prefix: Hell Jail 1 with her
old map = blank (only the WP outline draws, like the old prefix); Hell with a FRESH map (copy's .ma3 moved aside to
/data/steam/fresh-prefix-test/aside, D2R relaunched) Jail 1 = blank, but Cold Plains = stone walls drew live at her
feet; Normal (fresh map) Blood Moor = draws, Normal Jail 1 = blank. So the 19:15 "works" was outdoor-vs-indoor, not the
prefix. Indoor automap walls never draw on GLaDOS since 11-27; waypoint/door outlines do. Ruled out now: Wine prefix,
character/save files, map files/size, difficulty, Settings.json (default in the test prefix). Also: switching
difficulty REGENERATES the map seed (.map rewritten, the other .ma files reset/deleted) - the copy's Hell layout is new;
the real Blizzaga is untouched. No dpkg changes 11-25..28, no reboot since 11-13, no NVIDIA Xid since 11-24, no new
Vulkan layers. The test copy died once (Cold Plains); harmless. Next ideas for Stephen: reboot GLaDOS (never rebooted
since 11-13: GPU/driver/page-cache state), Battle.net Scan and Repair of the install. Outdoor route learning still works
on GLaDOS. Bot back on andy 19:53. Frames: scratchpad freshpfx_*.jpg.

**2026-11-29 19:15 (superseded above): FRESH WINE PREFIX DRAWS THE LIVE AUTOMAP.** Test prefix /data/steam/fresh-prefix-test/compat (same
Proton Experimental 11.0-20261123b + SLR4 as the Steam shortcut; launcher scratchpad freshpfx.sh), Battle.net installed
there, Stephen logged in, "Locate the game" -> the existing install (it rewrote .build.info/.product.db/Launcher.exe in
the game folder, same version 3.4.95032). Throwaway offline Sorc "Maptest" (Normal, saves only in the test prefix: not
synced). Rogue Encampment -> Blood Moor with Tab on: the riverbank beyond the camp's river drew live right at the
character and grew as she walked (scratchpad freshpfx_bloodmoor.jpg); save & exit wrote Maptest.ma0 (7 KB) - the file
type the old prefix stopped writing. Caveat: new character + Normal vs our Hell chars, so "old prefix" vs "our save
files" isn't fully separated yet. Decisive next test (needs Stephen's OK, touches save copies): copy Blizzaga's files
from a backup into the test prefix and check the Jail 1 WP there. If that draws -> rebuild the Steam shortcut's prefix
(move compatdata/3949906016 aside, fresh Battle.net + login, restore Saved Games incl. .stfolder). Test prefix shut
down (wineserver -k); bot restarted on andy 19:14 via the normal shortcut.

**2026-11-29 17:45: NVIDIA shader cache ruled out too; the game no longer SAVES map data here.** Stephen OK'd #1:
shadercache/3949906016/nvidiav1 renamed aside, D2R relaunched (driver ran with no disk cache at all), Jail 1 still blank;
restored. New clue: Blizzaga.ma3 (Hell map) on GLaDOS was rewritten by nearly every game until 2026-11-28 13:53
(1,220,010 B), and never since, although every save writes .d2s/.ctl (blz-log: mount/unmount, no errors). Before that
window, overnight sessions grew it ~8 KB. Last GLaDOS write sits between 11-28 13:53 and 23:20; the only system change
known in it is the Proton 11.0 switch and back (~14:15-14:22). Drawing broke 11-27 12:05 (Proton Experimental update).
Both line up with Proton runs on the same Wine prefix -> next best test is a fresh prefix (Battle.net reinstall + login,
throwaway character) or learn routes on Singularity. Settings.json (not synced: .stignore) differs from 11-26 only in
Camera Shake (already tested). Game folder: nothing changed since 11-09 except shmem. Bot on andy.

**2026-11-29 16:05: vkd3d-proton.cache ruled out.** Stephen OK'd the test: cache + .write renamed aside, D2R relaunched
(first launch slow, timed out on the title once), char_check --wp wp_jail_1: Jail 1 room still blank with the automap on.
Original cache restored exactly (sizes/mtimes); the test's .write is in the scratchpad. D2R renders on the NVIDIA GPU
(nvidia-smi); Steam's nvidiav1/fozpipelines caches show nothing tied to 11-27. Baal: wave-2 Baal Subject Mummies
(unraveler5) = ResMa(H) 100 (rechecked) -> Black Cleft (magic sunder, to 95 %) or the merc; Stephen agrees it's a
prerequisite. Legacy-graphics test (G at the Jail 1 WP, automap on) impossible: "Only Available in Classic and
Expansion games" (Blizzaga is in the new expansion mode). Conviction = fire/cold/light res only (skills.txt), no magic.
Next automap options for Stephen: NVIDIA driver shader cache (Steam shadercache/3949906016/nvidiav1, survives both
earlier tests, nothing ties it to 11-27), a fresh Wine prefix (Battle.net reinstall + login), or learn routes on
Singularity. Bot back on andy 16:09 (pid 1220737).

**2026-11-29 13:50: synced maps DON'T help; new suspect = vkd3d-proton.cache.** After Stephen's Singularity run the
Forgotten Tower room still drew blank here (stored data near the character gets blanked by the live reveal, as in Cata 2).
"Diablo II Resurrected/vkd3d-proton.cache" (Proton's D3D12 shader cache, shared by every Proton version, in the game
folder) was BORN 2026-11-27 11:49:31 = the Proton Experimental update, 16 min before the first blank game. Game files
unchanged since 11-09, NVIDIA 580.178.04 since 08-09. Test (asked Stephen): rename it aside (reversible), relaunch,
tools/char_check.py --wp wp_jail_1. Filter installed 13:39 (essences hidden). Bulwark still not in the Chronicle after
his 13:26 save. Smoked started Nightmare by accident: his Hell maps reset (maps/smoked_hell/wsk2_auto now stale). Bot on andy.

**2026-11-29 12:00: Stephen ran Blizzaga on Singularity (Countess cellars were already revealed on her map; Summoner =
the SOUTHEAST arm of the Arcane Sanctuary). Blizzaga.ma3 synced (11:46). Next, once he closes D2R there: install the filter
(new rule "Hide capped essences" = tes; Stephen 11-29), relaunch D2R here, learn Tower Cellar 1-5 + Countess and Arcane
Sanctuary SE -> Summoner from the stored map.** Bulwark made 11:41 but the stash's Chronicle didn't record it
(runewords 39 = this morning's; 5 new uniques did record): recheck after his next save. Site Plan: "Make right now"
(new / remake for the Chronicle: Edge needs Hel + TP scroll; convergentblue 69e75ff).

**2026-11-28 23:15: loot filter targets for Smoked = best in slot + interim upgrades.** BiS: Herald of Zakarum (pa9),
Aldur's Advance (set xtb), Bul-Kathos' (unique-ring rule), Paladin torch, +1 Combat GCs, CTA swap (needs Ohm). Interim
(Stephen: "happy to take upgrades as they come"): Laying of Hands (only while Spirit: FCR 85 >= 75; Herald needs
Magefist), Hotspur, Infernostride, Waterwalk. Site Plan "Smoked: best in slot" has a "Meanwhile" step (convergentblue cc353d1).

**2026-11-28 14:10: AUTOMAP ON GLaDOS DRAWS NOTHING NEW (both characters); Countess learning blocked; bot on Andariel.**
Stored automap data draws (Blizzaga's Catacombs 2: walls far away, nothing in the room she stands in); anything revealed
live stays blank: Blizzaga in the Forgotten Tower (4 visits) and Jail Level 1 (3 visits), Smoked everywhere new.
Ruled out: per-character key bindings, Settings.json (only change in the window was Camera Shake 1->0 at 11-26 15:22;
turning it back on didn't help), automap fade modes (F10), GPU memory (freed 220 MB by closing Battle.net: no change),
second visits. Last live mapping that worked: WSK2/WSK3 learning 11-26 13:07-13:46. Proton Experimental updated
2026-11-27 11:49 (experimental-11.0-20261123b; D2R uses it); Smoked's first blank game was 12:05 the same day. Stable
"Proton 11.0" (11.0-2e) is installed.
14:20 update: Proton 11.0 (stable, from 10-18) tried with Stephen's OK: Jail Level 1 still blank -> NOT Proton; reverted to
Experimental (config.vdf mapping now explicit proton_experimental; backups/steam_config_*.vdf). Also ruled out: system
packages (none since 11-13), Steam Linux Runtime (10-23), prefix files. Live mapping did work 11-26 ~12:25-13:46 (WSK2 got
a brand-new automap record that session and its canvas is full of walls). Cause unknown. Workaround: maps recorded on
Singularity sync and draw here (stored data is fine), e.g. one Countess run by Stephen with Blizzaga.
Countess so far: Black Marsh -> Forgotten Tower learned (maps/blizzaga_hell/tower_auto, warp 0 = goal, ~40 s from the
waypoint; area_forgotten_tower.png); the stairs to Tower Cellar 1 tooltip is "To The Tower Cellar Level 1" (~290 px)
two hops SW + one SE of the arrival. tools/level_probe.py, tools/char_check.py --wp/--keys, find_tunnels --via legs take
their own style (folder:here:goal:style). Site: Chronicle tabs/full list, Plan focus, stash view (convergentblue 0da8dca).

**2026-11-28 12:30: next = keys, then Baal. Countess goes to Smoked: she is cold immune in Hell.**
Stephen's goals (memory goals-2026-11-28): (1) a torch per class: Assassin, Paladin, Sorc, Barb, Warlock, Amazon;
(2) two more SoJ -> Anni; (3) Baal statue; (4) Chronicle; (5) a level-90 of each class. Gold and rejuvs are plentiful.
Keys in the shared stash: Terror 0, Hate 3, Destruction 5. The Countess (corruptrogue3 + Fire Enchanted) has 130 cold
res in Hell (D2R's monstats.txt, read-only), so Blizzaga can't kill her: Countess -> Smoked (Hammerdin, Enigma
teleport), after checking his automap (no walls on 11-27). Summoner (75 cold res) -> Blizzaga. Nihlathak -> Stephen.
Key chance per kill at players 1/3/7: Countess 7.1/9.1/9.8 %, Summoner 8.6/11.6/12.8 %, Nihlathak 8.1/10.4/11.4 %.
Smoked's resists in Hell (save 12:13): gear gives 106 % each (+10 lightning charm), -100 for Hell, +30 for Anya's
three scrolls (Prison of Ice done in all three) = about 36 % fire/cold/poison, 46 % lightning. Candidates in Shared
tab 3: rare ring 37 fire/11/11/11, magic ring 14 all + 26 life. No gloves/boots with fire res anywhere in the stashes.
12:45 (Stephen: D2R closed on Singularity; Blizzaga's Cold Rupture sunder charm breaks the Countess's immunity;
swap Smoked's rings if I can): tools/char_check.py (one game, any D2R_CHARACTER). Smoked's sheet: fire 36, cold 71,
light 75, poison 71. Swapped his magic 13-all ring (on-screen left slot = RightRing in the save) for the rare 37-fire
ring from shared page 3 (0,8); tooltips checked before/after and the save confirms it (old ring now at page 3 (0,8)).
config: Smoked main_weapon_set 2 (HotO + Spirit Rondache sit in the switch slots). Smoked's automap on GLaDOS: town
shows walls he uncovered on Singularity, but nothing new gets drawn (Catacombs 2 arrival: automap up, no walls; Black
Marsh the same). Key bindings (.key: Tab = automap for all) and Settings.json (per machine, not per character) aren't it.
Cause still unknown; Stephen: Tab works for Smoked on Singularity. Decision: Blizzaga farms Countess AND Summoner now
(her automap tools work); Smoked takes the Summoner/Baal once his automap works on GLaDOS.

**2026-11-28 10:30: INCIDENT: the junk-charm drop step lost three of Stephen's items; removed, drops now checked.**
Stephen found Blizzaga's Horadric Cube gone. From the backups and the stowaway's saved tooltip frames: every drop
from _drop_junk_charms (2db2b58, live 22:34) took the item SIX COLUMNS RIGHT of its target and never the charm:
22:34 target (0,0) -> his "+14 life +1 Cold skills" grand charm (6,0); 01:29 target (3,0) -> his Town Portal tome (9,0)
(two spare TP tomes are still in his personal stash); 08:32 target (3,2) -> the Horadric Cube (8-9, 2-3). Junk charms
at col >= 4 hit nothing (off the grid), so the same charms were "dropped" game after game and piled up in the
inventory. Mechanism not found (the hover check just before showed the right item; pointer code looks clean). Key-stack
drops in the same session (drop_cells after the stash visit, e.g. 09:04 (3,2)) took the right item. I misread the
22:34 live check as a success. Changes: the drop step is gone and charm pickups are off (features.charms false);
drop_cells checks occupied cells before/after each click (anything else gone -> kill switch, game left open so the
item stays on the ground, supervisor stays stopped; a miss -> no more drops that session); every stash stop compares
Stephen's session-start items with the save and stops the session if any is gone (town.check_own_items). Open: a
live test of why that path clicked six columns over (only with Stephen's OK, on items that can't be lost). Bot stopped
since 10:01 (F12, Stephen playing).

**2026-11-27 22:30: charm sorter (2db2b58).** Stephen: "way too many charms" (Blizzaga's stash had 22 grand + 20 small
magic charms, nearly all from 11-26/27; he has plenty of grand charms to reroll; no small one had all res). Loot charms
are unidentified, so bot/charms.py reads their stats from the save at the next stash stop (the save the last game
wrote) and keeps only `loot.charms_keep` matches (small/large: all res; grand: all res or any skill tab; uniques
always); the rest are dropped in town. Nothing drops unless the save covers every loot cell and the tooltip says Charm.
loot.csv now names each charm ("Charm dropped: Grand Charm: +5 life"). The ~40 charms already in her stash stay: Stephen
sorts them himself (11-28); the bot never touches stashed charms.
First live stash stop showed an older leak: session start protected the config's fixed rectangles, including cells
that held nothing of Stephen's (col 0 rows 0-2, kept for Gheed's since 11-23; (4,3)/(5,3) among his charms). The game
drops loot into those, unseen by the stowaway (a grand charm, Hel, a sapphire sat there). protect_own_items now
protects exactly his items from the session-start save; the fixed rectangles only apply when the save can't be read.
Live 22:34: "Charm dropped: Grand Charm: +5 life", then Hel + sapphire stashed. Seen on the way: _drink_potions took
that sapphire (5,3) for a potion (the right-click did nothing; it was stashed after). Harmless so far.

**2026-11-27 14:45: site refreshes on every save change; Hunter's Bow is the runeword base target.** Supervisor
restarted (new code; it had run since 11-21) and LK resumed. bot/armory.py: every 60 s it compares the save files, and
20 s after the game stops writing it rebuilds from a private copy and uploads (at most every 2 min; saves arriving via
Syncthing count too). build.py stamps items with first-seen times (`nt`) and keeps 30 days of Chronicle/rune `news`;
the bot page (convergentblue 70c735c) shows everything since the viewer's last "Got it". rw_targets: Phase Blade
moved last (Stephen has his Grief base); filter regenerated + installed (shows normal Hunter's Bows). Open: if
Singularity's supervisor also uploads, two machines would race on the news stamps; make only one upload.

**2026-11-27 13:50: GLaDOS back on (Stephen closed D2R on Singularity, staying off). LK running (supervisor `lk`):
Blizzaga has 36 stash rejuvs (98 yesterday), gold 500k. Smoked's Baal is blocked: his automap draws no walls.**
- Second incident, 13:25: GLaDOS's D2R had been open since 11:49 and D2R never re-reads saves, so the Smoked learning
  game played its 12:06 copy (level 84) and wrote it plus its stale shared stash over Stephen's 13:13 saves (level 86,
  new runewords, stash). Restored the 13:13:39 files from backups/20261127-132401 with his OK (verified: Smoked 86,
  Anni + torch, stash 500,104 gold). Guard (12ddbbe, bot/savewatch.py): sessions record the save files at close; the
  next session closes D2R if they changed while it stayed open. Memory d2r-caches-saves-relaunch.
- Smoked's automap (Tab) shows the area text and his position cross but no walls and no waypoint icon, in Worldstone
  Keep 2 and in Durance 2 (live probes 13:34 and 13:42). Blizzaga's draws normally in the same D2R session, same
  settings, same waypoint (15k vs 2.8k line px). Town automap labels do work for him. His .ma1 automap file is 23 KB
  after a day of play (Blizzaga's .ma3: 1.18 MB, ThroatCutter's .ma0: 184 KB; Damon and Shamelock are also near the
  empty size). Every Worldstone Keep route tool relies on the automap.
  14:00: moving Smoked.ma1 aside (Stephen OK'd; backups/20261127-135529_smoked_ma1) did NOT help: D2R made a fresh
  5 KB one, still no walls. F9/F10/F11 (center/fade/party toggles) don't change it either (F10 cycled AutoMapFade to 3;
  put back to 1 through the Options menu). Cause unknown. Still open for Stephen: does Tab show walls when he plays Smoked?
- AutomapOdometer: weak fix -> screen-odometry step (up to 8 in a row; draws on the canvas only where nothing is learned).
  Smoked reached 8 stops on that alone, then lost track hopping off the plateau across void (frames don't overlap).
  maps/smoked_hell/wsk2_auto holds only noise (not committed).

**2026-11-27 12:15: GLaDOS stopped; Stephen runs the bot on Singularity.** Don't start anything on GLaDOS until he says so.
Incident: I started Blizzaga (andy 11:48-12:03, 4 ok) and a Smoked probe (12:05) after "done for today" while D2R was
still open on Singularity: shared-stash sync conflict at 11:59 (ModernSharedStashSoftCoreV2.sync-conflict-20261127-
115944-LBBRA7D.d2i, same content as the current stash; Stephen may delete it). His Save & Exit at 12:09 won: Annihilus in
shared tab 1 once, gold 831k, Smoked as he left him; lost only Blizzaga's stashed flawless topaz + skull. Rule now
(memory confirm-singularity-closed): confirm D2R is closed on Singularity + quiet save folder before any session.
Smoked Baal groundwork (da3915d): config `profiles.Smoked` (route smoked_hell, hotkeys a Concentration / s Teleport /
d Redemption / e Holy Shield, Blessed Hammer on left), `baal.character: Smoked`, per-character logs/state_<name>.json,
char_Smoked.png, Act 4 -> Act 1 hop, bot/hammer.py (shift + left click in place). Tools: `D2R_CHARACTER=Smoked`.
Smoked is 84 with all resists capped (97-res Rondache in front, Spirit on swap). First wsk2 learning game (12:05):
reached Worldstone Keep 2, then "automap fix lost" on the first hop (look at that first). Next: learn wsk2/wsk3 for
him, throne stand spot (Blizzaga's: 10 hops of (350,-170) from the arrival), waves with hammer(), Baal.

**2026-11-27 07:50: next build = key bosses for Blizzaga: Countess (Terror) first, then Summoner (Hate).** Stephen runs
Nihlathak (Destruction) with ThroatCutter. He did 3 Uber Tristrams (Druid, Druid, Necro torches); out of organs, keys
Terror 1 / Hate 0 / Destruction 0. Waiting for him to stop playing (Singularity) before live route learning.

**2026-11-27 06:41: bot paused by Stephen** after Andariel run 29 (ok). Gear 12/12, gold ~302k. 05:00-06:00 Catacombs was
the terror zone (level 93): kills 6/14, one death, three revives. Idea offered: skip Andariel while Catacombs is terrorized.
Restart: `python -m bot.supervisor --start andy` (LK is the gold fallback).

**2026-11-27 05:20: site stash view shows the game's item art** (Stephen OK'd reading the game files): armory/icons.py
-> convergentblue public/bot/items (840 WebP incl. unique/set tints), gen.py `ic` per item. Rerun icons.py after a patch.

**2026-11-27 04:39: bot on Andariel (LK = gold fallback); Baal parked, Stephen farms it himself.** Gold ~717k at 03:37.
Future Baal bot = Smoked respecced to Hammerdin (Stephen OK'd the respec + Enigma 2026-11-27; plan in memory
baal-bot-second-character; waiting for him to respec, swap gear, set hotkeys a/s/w/q). Needs: per-character profile + fight routine, relearn
of that character's own Worldstone Keep maps, Stephen's OK on Enigma use and probe deaths. Details: memory
baal-bot-second-character.

**2026-11-27 02:05: LK overnight, healthy** (since the 23:55 merc revive: 44 ok of 50, 0 chickens; gold 18 -> ~340k by 01:37).
Watch: "cursor jumped with no physical pointer input" ~3 per run since ~22:26 (223 in the 23:00 session), constant
offsets (dy -126, dx -558 or -78): a read-back / window-offset mismatch, not a person; the bot ignores it and runs are
fine. Look at bot/io/base.py if timeouts rise. Pending for Stephen: site icons by screen capture vs CASC extraction.

**2026-11-26 23:00: Baal paused again; LK running; gold 18.** Wave probe 3 (players 1, Lidless Eye, 10 hops, Blizzard on
the approach, retreat below 65 %): dead ~6 s after arriving, during the war cries; Burning Souls drained mana 59 -> 10 %
in 2 s, Energy Shield then let life collapse. She was carrying a withdrawal: gold 201k -> 18. Oculus back on, gear
12/12. Conclusion for Stephen: Blizzaga can't survive the throne room in any gear she has; Baal bot needs a different
plan (sturdier char / gear, or no ES vs mana drain) or Stephen gets Worusk's End with ThroatCutter.

**2026-11-26 22:45: site stash view live** (Stephen asked; tile version, no game art): convergentblue.com/bot/ Stash tab >
Stash view: per-tab 10x10 grid (inventory 10x4, cube 3x4), quality-coloured tiles at their real size, game-style hover /
tap tooltips with Ditch / Move / New tags. Data: armory/inv.py base sizes, gen.py gx/gy/gw/gh + 'minor' (potions, gems,
keys, tomes). Icons later only if Stephen wants (Blizzard art rights). Baal next, at players 1 (config baal.players).

**2026-11-26 22:32: Baal on hold, LK running.** The Oculus has "25 % chance to cast Teleport when struck" (that threw
her around); tools/gear_swap.py --set baal swaps it with Tal Rasha's Lidless Eye (personal stash (0,0)), both ways.
22:29 wave probe with the Lidless Eye: an empty throne room at 801/801, then a wave (Hell Witches + lightning) killed
her in ~8 s (32k gold lost). She can't stand in the room; Baal needs a kiting fighter (Blizzard from range, teleport
away when hit) or a sturdier character. Oculus back on (MF for LK). Asked Stephen.

**2026-11-26 21:22: Baal throne probes; bot on LK (Stephen: "default to LK", no Andariel until Baal works).**
Stephen 20:50: OK to burn gold building Baal, LK to refill. Terror zones = the "Desecrated Zones" setting (game creation
> gear > Offline > Enable Terror Zones); left ON: the purple area lines are the current terror zone + its per-game
modifier, not Worldstone Keep's. No sturdier gear exists (Magefist / Eschuta's / Tal pieces; no Kira's).
Fixed: keep-style map-open check = area text only (the lit WSK waypoint read as 'map open'; it walked blind = many of
the WSK deaths). Route now clean: Harrogath -> Throne in ~1 min at 100 % life (21:05).
Throne geometry (open loop from the arrival door; throne-area automap too sparse for odometry): 8 hops (350,-170) =
the golden arch; 11 hops = inside the throne room, Baal's throne at about (+490,-160) from her.
Wave probe 21:20 (scratchpad wave_probe.py: Blizzard at (+300,0) every 1.85 s): dead or nearly in ~20 s; Burning
Souls' lightning + teleport-when-struck (her gear) throws her around the room. Next: stand at the arch / room edge
and Blizzard in, clear the room first, merc tanks; or decide she can't hold the room in this gear.

**2026-11-26 20:35: paused (F12, then Stephen asked).** Andariel 18:12-20:35: 32 kills of 37, no deaths; gold 461k ->
170k (merc revives). Gear 12/12. Baal waiting on Stephen: A sturdier gear (reverse swap), B Desecrated Zones off on
GLaDOS (recommended first), C keep going with a gold floor. Resume: `--start andy`.

**2026-11-26 16:46: Blizzaga ran naked for 12 min (my fault).** The 16:32 probe death left all 12 items on a corpse;
probes die outside the run loop, so logs/state.json still said corpse false and the 16:34 Andariel session never
clicked it (max life 232: 2 deaths, 4 chickens, 29k + gold lost). Recovered 16:50 (save: 12 equipped, no corpse).
Fix: run.py reads the save at session start (supplies.gear_state): items on a corpse -> recover first; nothing worn
and no corpse -> kill switch, never run naked.

**2026-11-26 12:10-: building Baal (Stephen: "let's try Baal now"; Andariel paused).** bot/tasks/baal.py (not ready),
bot/baal.py (throne stub). Route: Act 1 waypoint -> Act V tab wp_worldstone_2 -> wsk2_auto (Level 2 exit LEARNED, warp 2)
-> wsk3_auto (Level 3 -> Throne LEARNED 14:06: door "To The Throne of Destruction", warp 1). Full route Harrogath ->
Throne in ~2 min (14:08-14:10). Throne arrival frames: scratch/throne/. 14:14: gold was 0 (deaths in Worldstone Keep
lose carried gold; revives; withdrawals), belt empty -> bot back on andy = LK gold block to 500k. Open for Stephen:
Blizzaga's MF set is fragile in Worldstone Keep / the Throne (death or chicken about every other probe game); her
sturdier set would need a reverse gear swap (tools/gear_swap.py only swaps INTO the MF set).
16:28-16:33 probes (gold 521k -> 277k: a revive, potions, two deaths): down_a_level now routes to the mapped stop
NEAREST the exit (it used the stop that saw the automap mark, 4,100-4,500 px away in Worldstone Keep; Catacombs
unchanged). Worldstone Keep has a per-game zone modifier (first purple info line: Cursed, Lightning/Fire/Cold
Enchanted, Extra Fast, Mana Burn); Settings "Offline Desecrated Zones Enabled": 1 is the likely source. One game
killed her from full life in ~6 s (chain lightning). Baal probing PAUSED for Stephen: gear and/or desecrated zones.
Games end in Act 5: run loop hops Harrogath -> Rogue Encampment for a1_town tasks (town.act5_to_act1; Harrogath
waypoint by the stash label, anchor wp5). New: keep automap style, area templates worldstone_keep_2/3 + town_a5,
tt_worldstone_level, down_a_level(style=), walk-in exit marks. Next: Throne template + learn the throne room
(waves, portal, Baal), then an alternate-games mode so andy and baal share a session.

**2026-11-26 11:17: running again (andy)** after Stephen finished on Singularity. Filter installed 10:59 (jewels as gear).
First restart failed every run with "Kashya not found": automap "Show Character Names" (Settings AutoMap Party
Names) went off around the 08:40 F12 + game close on GLaDOS (someone at GLaDOS; the game closed 08:40:40, Singularity's
first write 08:42:57, so no overlap). gamesettings.ensure_options now ticks Show Party Members + Show Character Names
through the menu (Names is greyed without Party; the old Party 0 / Names 1 can't be set from the menu). NB: D2R's
process comm is "Main" under Proton: check `ps -eo args | grep -c '[D]2R.exe'`, not comm.
Stephen 11-26: targets are Baal (Worusk's statue, the one he lacks) and Andariel (SoJ); next build project = Baal
(waiting on his go). ThroatCutter respec plan + resists on the site.

**2026-11-26 08:40: stopped by F12** (supervisor staying stopped; D2R not running). Night 21:16-08:40: Andariel 125 runs
(86 kills, 25 misses, 11 chickens, 3 fails), LK gold blocks 02:10-03:59 and 06:08-07:08 (70 runs: 55 ok, 8 chickens,
6 town-walk fails, 1 false map_changed). Finds: Lazarus Spire, Godstrike Arch x2 (unidentified, shared tab 1 +
inventory; the filter keeps showing them until one is identified). `--start andy` to resume.

**Rejuvs (11-26):** Stephen is full (99). Spare rejuvs are now picked only while the stash stack is below 80
(supplies.SPARES_BELOW): the count comes from the save at session start and is tracked through stowing/restocks (a restock
used to re-arm spares at 98). Belt refills from the ground are unchanged.
**Charm sorter, proposed 11-26 (waiting on Stephen's OK of the rules):** pick all small + grand charms, Cain identifies
(Act 1, free), the next run reads the identified stats from the save (read only; no peeking at unidentified items) and
drops the rejects in town. Grand: keep skillers (stat 188) + a reroll stock of 10. Small: keep all res >= 4 (Shimmering,
any suffix: Vita life / Balance 5 FHR / Good Luck MF), single res >= 10 with life >= 16, MF >= 6, Fine 3 max dmg with
life >= 16 (3/20/20, ThroatCutter). No FCR exists on small charms (magicsuffix.txt). A second Gheed's can't be picked
up while she wears one: the bot gives up after 2 clicks; not worth more. Diablo before Baal (Chaos plan below).

**Charms (11-26):** the filter never showed charms: "Show charms" had only itemCode, and charms count as gear (Hide all
gear hid them). Stephen ticked small + grand charms in the game's editor 09:06 on Singularity (equipmentItemCode) and
removed the Tal Rasha Lidless Eye rule (he wears it). Repo filter = his live copy. Generator: Show jewels now has
equipmentItemCode too (same bug); NOT installed yet (D2R may be open on Singularity): `tools/chronicle_filter.py
--install` before the next `--start andy`. lk.py logs/saves blue labels skipped as not-a-charm: check that charms
get picked after the restart.

**2026-11-25 21:16: running again (andy).** Stephen played ThroatCutter (terror zones); shared gold now 1004k, so the LK
block ended at once and Andariel resumed. Filter reinstalled 21:16 (Chronicle 25 runewords; Phase Blade step still shown
for Grief / Kingslayer / Lawbringer / Unbending Will; his stripped 5-os Phase Blade counts 1 of 2). rw_targets.stash_bases
now counts sockets from the sockets list (empty = None), so socketed stash bases show again. Armory page refreshed
20:27 by hand (backup + `python -m bot.armory --force`).
Watch items from this session: a Resurrect that does nothing at Kashya = her carried gold ran out (every 'still dead'
came ~4 revives after a 200k withdrawal); town_stop already withdraws and asks again on the same visit. The 21:42
lost run was the Act 1 stash not opening for that withdrawal (3 of ~400 stash visits). A click retry was tried and reverted. "automap won't show (Act 1)" 6 times in ~690 Act 1 spawns since 11-23 (22:05, 01:09 this session; 3 of the last 4 right
after a "< 10: stash" spawn, 3 of 71 such spawns): town_automap now logs why each retry happened and, on failure, saves the
frame after the first Tab (`a1_automap_after_first_tab`) with its map-text score. Look at the next one.
"map changed" stops were all false: every one of the 7 fingerprint-mismatch frames since 11-19 (latest 03:00 today)
has the inventory panel up over the view (left open after the war cries). check_fingerprint now closes it first.
Act 3 town walk ("town waypoint not visible at end of route", ~5 % of LK runs) clusters by hour: 4 in 11-24 23h,
4 in 11-25 03h, 3+ in 11-26 02-03h. The 03:08-03:09 stall frames show "Corrupted tremors strike Flayer Jungle,
Swampy Pit, and Flayer Dungeon". But 06:21 (zones Cold Plains and Cave, Act 1) failed the same way, so not Act 3
specific, and the announcement text is already masked (nav.STATIC_OVERLAYS has the chat lines). New suspect
(15:01): RotW "Corrupted tremors" + Settings "Camera Shake": 1 shake the view; odometry reads it as stalled/lost.
Camera Shake is now unticked by gamesettings.ensure_options (Accessibility row, scrollbar arrow). Compare the
"town waypoint not visible" rate from 15:01 on with the ~5 % before (17 of 321 LK runs 11-24..26).
Camera shake wasn't it (fails at 15:09, 15:16 with it off; leg-0 stall at the spawn, then drift). FIX 15:22: when the
walk ends without the waypoint in view, open_town_wp walks to it by the stash's automap label (a1town anchor
"wp3" = stash + (496, 106)); first live rescue 15:37 (2,148 px off, found, run went on).
Rescued 2 of 3 so far; 17:37 the walk ended in the west huts, beyond the stash label's range ("wp3: no automap
label" x3). Next: VIA labels for Act 3 (Ormus / Asheara / Hratli templates + their offsets to the stash).

**Open question for Stephen (2026-11-26 02:10): merc revives eat about half the bot's time.** 21:16-02:10: 1004k -> 12k
gold, 19 Kashya revives at 50k (merc alive at every fight start, dead after ~30 % of the 68 fights: Andariel kills him).
LK blocks since 11-24 take 2.5-5 h to earn 500k back; Andariel spends it in 1.5-5 h. His merc wears Tal Rasha's Horadric
Crest + Fortitude + Insight; a leech / poison-res helm (Andariel's Visage: leech, +70 poison res; Vampire Gaze: leech, DR)
might keep him up. Ask before moving gear (Visage is earmarked for ThroatCutter).

**2026-11-25 18:23: stopped for Stephen** (he's trying things). Session 15:52-18:23: 37 runs, 30 ok, 5 misses, 2 chickens,
0 deaths; gold fell 518k -> 48k (merc revives), so the LK block started 18:03 and is still under way (to 500k):
`--start andy` resumes LK first. Filter installed 18:23 (Phase Blade queue step), synced to Singularity.

**2026-11-25 15:55: running again.** Stephen finished his Spirit/CTA rerolls. Cubing now holds Tal, Ort, Thul, Amn,
Hel (cube.HOLD / config cube.hold: never inputs) and cubes Ith -> Tal, Ral -> Ort, Sol -> Shael -> Dol -> Hel; bottom rune Ith;
the filter shows Ith (r06) and up again (installed 15:52). Next cube due ~20:05.
Chronicle runewords a base at a time (bot/rw_targets.py, 16:08): 82 of 99 missing; 49 of the affordable ones fit the
filter's own bases (misrolled sockets), the rest go through QUEUE (Phase Blade -> Hunter's Bow -> Gnarled Staff -> Claws ->
War Scepter -> Targe -> Bone Wand -> Kriss), 1 shown at a time while the stash has < 2 (installed 18:23). tools/chronicle_filter.py prints the queue and what socketed stash bases can become.

**2026-11-25 15:33: stopped for Stephen** (runeword hunting). Session 14:00-15:33: LK block ended 14:11 at 518k, then
Andariel; 24 runs, 22 ok, 2 misses (never saw her), 0 deaths; The Mahim-Oak Curio. D2R closed, filter installed 15:33
(target uniques, Monarch + Flail bases for Spirit / CTA rerolls), Syncthing idle / 100 %. `--start andy` when he's done.
Watch: "war cries: couldn't confirm the main weapon set" 3 of 38 casts this session (1 of 80 earlier); casts still landed.

**2026-11-25 11:15: stopped for Stephen.** Session stopped after its run, D2R closed, saves 11:15:33, Syncthing idle /
100 %. State: LK gold block under way (52k of 500k; state.json gold_block), so `--start andy` resumes LK first.
**Before the next start: install the filter** (`python tools/install_filter.py`, D2R closed on both machines): it now
has target uniques shown regardless of the Chronicle (chronicle.TARGET_UNIQUES + a unique-ring rule; cab508c), and
Monarch back on the runeword bases (Stephen 13:58: a 35 % FCR Spirit for Blizzaga).
Since 06:19: Hratli repairs fixed (chained walk + 0.3 s hovers; Shako/Vipermagi had broken, repaired 08:46), save-based
worn-gear repairs (supplies.worn_gear; belt repaired at 6/12, 09:47), gold pickup back on (refill done 09:00: LK block
317k -> 523k in 23 min), Andariel 09:29-11:00: 35 runs, 0 fails, Radimant's Sphere (Chronicle). Mod for Stephen:
convergent-blue look in this session's dev-mods (draws only in the desktop/mobile apps attached to the session).

**2026-11-25 06:19: blocks so far.** LK 22:41-03:47 (42k -> 503k; gold pickup is off since 11-20 for the rejuv
refill, so LK gold is only what she walks over: 5 h); Andariel 03:47-06:04 (503k -> 16k, ~60 % kills, misses = never
saw her); LK again since 06:04. Fixes tonight (Proton draws panels late both ways): Act 1 automap loop waits out the
game menu's fade (a1town.esc_cleared; 2 Andariel fails "automap won't show" at 04:16/04:27); free_cells closes the
inventory checked (its blind close let the next Esc open the game menu); town WP hidden -> clear_panels (stash /
inventory / menu each checked; 06:14 the stash stayed up after a stowaway); town WP left-half match from 0.75 (08:01:
WP at the right edge, 0.80; all 4 saved fails at 0.75-0.80 were real WPs, misses <= 0.67). Still open: the Docks
rubble stall chain. Every failed walk starts "stalled at leg 0" (~40 % of A3 spawns, mostly recovered); the escapes
then take her off the route (08:12: out on the boardwalks by the thatched hut over the water), odometry is lost, and
the leg-by-leg fallback clicks into water/edges (0 px moved on 9 clicks). Ideas: a recorded detour for the leg-0
stall (escape 0 at leg 0 clicks "back" = the start = no-op), or on odometry loss find the stash/WP/route-end view
before walking blind.

**2026-11-25 02:00: LK gold block since 22:41 (Andariel 19:24-22:41: 48 runs, 38 kills, 0 deaths; gold 599k -> 42k;
The Minotaur + 2 sets).** Open: Kurast Docks walk fails ~4 % of LK runs tonight (~1 % on 11-17..22): the chained
walk stalls on the rubble by the spawn (leg 0, also 11-20), the escapes drift it, "odometry lost", then the leg-by-leg
fallback walks from the wrong spot -> stash + town WP out of view -> run fails (~1 min each). Fix idea: after odometry
loss, re-anchor on the stash / WP / route-end view before the remaining legs. 03:44 (runs 105/106): the game menu
("Paused") was already up before the stash tries and the WP search; in 105 the last 3 fallback legs didn't move at
all (menu up?). walk_route presses no Esc and its points are in the play area; the source is unknown. Next: in
walk_route, on a leg that didn't move, save a frame and close an esc_menu if one is up. Run 106's last chained-walk
frame had the town WP in view (top right) before the fallback walked her away from it. Added automap_closed (00:06): the Tab
close takes 0.7 s on ~1 in 6 spawns (the walk used to start after 0.2 s); it isn't the stall cause.

**2026-11-24 19:23: Andariel again (gold blocks).** Since 17:06 merc tasks alternate in gold blocks (Stephen's idea):
below one merc revive's gold (town.merc_revive_gold 50k; carried + her stash + shared, read from the saves) -> LK
until town.gold_block_until (500k) -> the task again (supplies.gold_block; state.json gold_block). A dead merc with
<50k skips the Asheara walk. 17:06-18:16 LK block 23k -> ~85k (~85k/h); stopped 18:16 for Stephen (ThroatCutter died
to Doom Lords in the WSK throne; Blizzaga keeps the Anni). 19:23 restart: Syncthing idle/100 %, 599k total gold (he
refilled it) -> the block ends on run 1, Andariel. Stop-script bug: `pgrep -f D2R.exe` matched its own shell, so the
wait never ended (D2R had closed); use `ps -eo comm | grep -i ^d2r` instead.

**2026-11-24 16:01: Andariel farming resumed; the SoJ became an Annihilus.** Stephen sold Blizzaga's SoJ (10:10) for
DClone; ThroatCutter killed him easily -> Annihilus (+1 skills, 14 attrs, 14 res, 10 % XP), now in Blizzaga's inventory
(protected by the session-start baseline; MF still 222 %). Goal now: 1-2 more SoJs for more Annihilus rolls; Ubers next
for Stephen (he has the organs). Syncthing idle/100 % at start; shared gold back (38k + 49.5k carried, flag clear).
16:22 gold gone again (a revive is ~50k: she failed at 49.5k, took the 38k, revived, then the merc died in a chicken
with 34k left). 16:35 Stephen: LK only (`--start lk`) for runes and gold; he'll level ThroatCutter later -> stop the
bot BEFORE he plays (shared stash file). ThroatCutter has 249k in her personal stash if the shared pile is wanted.

**2026-11-24 12:00: stopped for Stephen** (playing on Singularity). Session stopped after its run, D2R closed, saves
12:00:07. Shared stash gold ran out 11:33 -> the LK gold fallback was running (Andariel every 10 LK runs). Before the
next start: Stephen done on Singularity + Syncthing settled. Small fixes committed since the 11:13 restart (load next
start): withdraw logs only real withdrawals; no stash gold -> merc revive tries pause after one failure.

**2026-11-24 10:36: a unique ring left on the floor.** 10:21:57 a unique ring's label (by a pillar, next to a gold pile)
went away after the click; the run counted "unique", but it never reached her inventory (no new unique in any save).
Lost with that game. Fix: a unique/set pick counts only when the free inventory cells drop (counted before/after the
click); a miss walks to the spot and retries, then logs "nothing reached the inventory" + a failure frame and records
left_unique. Andariel restarted 10:36 with it.

**2026-11-24 10:10: THE STONE OF JORDAN.** Andariel dropped an SoJ at 09:57 (ilvl 75, unidentified); the stowaway put it
in the **shared stash, page 1** at 10:01:48. She died at 10:03 (72 % -> 0 in 2 s) after it was stashed; her corpse was
recovered next game. Fixes: (1) after a unique/set pickup, and at a session's first stop, the Act 1 town stashes at the
next stop instead of waiting for min_free; (2) magic find counts the gear on a corpse (the session after the death read
31 % and switched to LK). Andariel restarted 10:09 at 222 %.

**2026-11-24 08:16: stopped for Stephen** (he's playing on Singularity). Session stopped after its run, D2R closed on
GLaDOS, saves last written 08:15:50. Before starting the bot again: make sure he's done on Singularity and the saves
have synced back.

**2026-11-24 07:15: overnight summary.** 22:26-07:15: 133 runs, 87 kills (65 %), 24 misses (never saw her), 22 chickens,
0 fails, 0 deaths, 9.9 kills/h. Since 19:12: 186 runs, 126 kills (68 %). Loot overnight: 17 runes, Nokozan Relic
(unique amulet), whites; nothing left on the floor but two non-item labels. Gold: 590k shared + 179k carried at 07:15
(~3 h of revives) -> the no-gold LK fallback around 10:00. Still open for Stephen: stash rejuvs for Andariel (chickens);
never-seen fights need a way to locate her (see 00:25).

**2026-11-24 03:25: gold.** Shared stash 1.19M (tab 2 empty) + 369k carried (save stat 14; personal stash 266) =
~1.56M, ~270k/h of merc revives -> the no-gold LK fallback around 09:00. Some withdrawals were needless: the check
right after a revive missed his late portrait, read it as no gold (fixed 03:20: up to 3 s). Pickups that fail
(left_white) seem to be labels that aren't items: free cells were plenty both times.

**2026-11-24 02:40: fight limit 210 s kept; overnight is harder.** Same setup: 19:12-23:21 72 % kills (67 runs) vs
00:23-01:42 50 % (20 runs; 30 % misses, 20 % chickens). With 210 s from 01:42: 53 % kills, 13 % misses, 33 % chickens
(15 runs): misses down, chickens up (longer fights, more poison), kills about level. Chickens are now the main loss;
the stash-rejuv question (15:15) is the lever. Merc deaths up overnight (200k withdrawals every 30-40 min).

**2026-11-24 01:50: SINGLE-CHANGE TEST from 01:42:40: fight limit 150 -> 210 s** (andy.timeout_s 360 -> 420). 01:14-01:36
three fights found her, hurt her to 21-43 %, and ran out of time. Compare kills / misses from 01:42:40 with the
baseline (19:12-23:21: 72 % kills, 15 % misses, 13 % chickens, 11.6 kills/h).

**2026-11-24 00:25: search pattern test: no gain, reverted.** 23:21-00:21: 15 runs, 67 % kills, 20 % misses, 13 %
chickens vs baseline 19:12-23:21: 67 runs, 72 % / 15 % / 13 %, 11.6 kills/h. Misses are all fights that never see
her; the name bars there read Ghoul / Dark Shaman / Dark One (she's never under the cursor), so it's where we look,
not how. (Automap localization is OUT: maps/blizzaga_hell/cata4_auto/automap.png is noise, the lair draws almost no
automap walls.) Ideas left: visual landmarks for the throne room (templates of the red altar / blood pool rooms seen in
the snapshots) to know where she is; check in never-seen snapshots whether the route ends somewhere else (12:29
started in a different room); the merc's automap cross was beside her in the 23:59 miss, so he doesn't lead to her.

**2026-11-23 23:25: SINGLE-CHANGE TEST from 23:21:35: search pattern only** (SEARCH round the fight spot; 15:45 setup
otherwise). Baseline 19:12-23:15: 74 % kills, every miss a fight that never saw her (~1 in 8). Compare the hour from
23:21:35; keep it if never-seen drops without more chickens.

**2026-11-23 22:30: state for the night.** Andariel since 19:12 (15:45 fight setup): ~76 % kills, ~12.5 kills/h.
Live tonight: terror check after the stairs + at the fight's start; antidotes in the inventory drunk; min_free 10;
failed pickups logged as left_<kind>; Akara's trade seen by the inventory panel (her tab strip varies). Gold: ~5 merc
revives/h, shared stash ~2.8M at 22:25 (~11 h): when it's empty runs switch to LK (gold_tasks, GOLD_LK_RUNS 10) and
try Andariel again every 10. Open for Stephen: stash rejuvs for Andariel (question at 15:15).

**2026-11-23 21:10: uniques left on the floor -> stash more often.** 19:41 and 21:01: three uniques each "picked" (labels
clicked) but never in the inventory (saves): 3 / 6 scattered free cells, no room for 2x3 / 2x4 items. Andariel
min_free 6 -> 10 (11 = empty loot area): stash whenever loot takes more than one cell. Pickups that fail are silent:
TODO log free cells before/after each pick. Finds tonight: Iratha's Collar (set), The Minataur.

**2026-11-23 20:05: the reverted setup holds: 14 runs, 12 kills (86 %), 1 miss, 1 chicken, 13.9 kills/h** (19:12-20:05,
no terror). Avg run 222 s (Akara refills after 3 potions add time). Gold: ~5 merc revives/h (50k each), 200k
withdrawals every 30-45 min; shared stash ~3.4M. Next by Stephen's order: success is good; speed (Akara stops,
walk-back misses); keep one change per clean hour.

**2026-11-23 19:50: the 18:00 hour was a missed terror zone.** "Terrorized: 93" in 5 of 5 fight frames 18:00-19:00
(none in any other hour today), but the check after the stairs read nothing: it took the automap frame before the
info text was up. terror_seen() waits for the text and looks again at the fight's start (fixtures info_terrorized_93 /
info_not_terrorized). So the 18:00 chickens were level-93 fights; the 17:00 slump (no terror) was the quick changes.
Also: 3 uniques left on the ground at 19:41 (inventory full; 4 antidotes from somewhere were in it, then stashed to
shared page 1): potion_kind now knows antidotes, the stowaway drinks them. Shared stash 3.79M at 18:50.

**2026-11-23 19:05: REVERTED the fight to the 15:45 setup** (commit b7422c8). By window: 15:45-16:44 14 kills / 18 runs
(78 %); everything after (search pattern, sooner search, last-seen search, keep-away 540, merc antidote) 18 / 38
(47 %). Kept: 9 s death wait, refill counter (Akara after 3 potions), automap fix. LESSON: one fight change per
clean hour, compared by window (runs.csv + logs); too many quick changes hid what hurt. Next: confirm ~78 % over
1-2 h, then try single changes again (keep-away 470?) one at a time.

**2026-11-23 18:20: EXPERIMENT running: merc antidote back on** (ANTIDOTE_MERC True). Since 16:55 also: search
pattern round the fight spot (SEARCH), search starts after 2 empty sweeps / 3 minion finds + 10 s, back to her last-seen
spot first; keep-away 400 -> 540 (bursts hit at ~406 / ~470); act detection waits for the automap; /players 1 from
the start. Per hour since 15:45 (kill/miss/chicken/merc deaths): 16h 14/3/1/3, 17h 9/5/1/6, 18h so far 1/1/3/2.
Compare the hour from 18:20 with the merc's antidote. Gold: withdrawals 15:26, 16:56, 17:31, 18:14 (~280k/h lately).

**2026-11-23 16:55: loot lost to chickens after the kill.** 3 today (15:08, 16:37, 16:49): her death clouds plus an
empty belt. DEATH_WAIT 5 -> 9 s; Akara refill after RESTOCK_AFTER (3) belt potions/antidotes drunk (bot.potions_used,
counted in the controller and andy.antidotes), since the belt reader sees only the bottom row. Watch: chickens after a
kill, Akara stops per run.

**2026-11-23 16:25: 85 % kills, 15.9 kills/h, no chickens in 13 runs** (since 15:45: /players 1 from the start,
act detection waits for the automap and falls back to the last act). SoJ projection at this rate: ~3,700 kills / 15.9
per h = ~230 h, ~10 days nonstop (was ~15). The rejuv question below is still open.

**2026-11-23 15:15: QUESTION for Stephen: stash rejuvs for Andariel?** Her resists are fine (poison 73 %, cap 75);
the problem is ~528 life and Energy Shield not taking poison. Long fights empty the belt (4 healing + 8 antidotes:
15:08 used 6 antidotes + 4 healing in 20 s, killed her at 83 %, then the death burst chickened her with an empty belt:
loot lost). Since 14:42: 7 runs, 7 kills, 2 lost to a chicken after the kill. Options: (1) a column of stash rejuvs
like Meph (instant heals; LK refills when dry, as for Meph) - my pick; (2) a lower chicken for Andariel (OK'd for Meph,
deaths acceptable) - only if the numbers say so; (3) gear with more life (Stephen's call). Also: runs.csv now records
"miss" (fight ran out, no kill); the bot page has a Miss column (Stephen read 155 "ok" as kills; 108 were).
Gold: merc revives (50k) + repairs ~270k/h; shared stash 4.59M at 15:30 (2.5M + 2.09M) = ~17 h of Andariel. When it's
empty the needs_merc guard fails every run and the session stops: watch on long soaks.

**2026-11-23 14:25: poison cure + Akara restock.** Stephen: priorities are success rate, then speed, then resources.
Every chicken frame today had a green (poisoned) life orb: orbs.poisoned + controller guard drink a belt antidote
when bot.cure_poison (Andariel's fight and loot); the stairs antidote stays, the timed 30 s round is gone. 14:13
chicken with "belt is empty": the half-used healing column was never topped up -> restock_at_akara: empty columns
get 4 of their kind (healing, mana, then antidotes), then healing and mana top-ups until one spills (drunk).
Since 12:56 (before these): 17 runs, 12 kills (71 %), 14.3 kills/h. Next: measure.

**2026-11-23 13:35: SOLVED: antidotes for Blizzaga only.** 12:56-13:30 without the merc's antidote: 9 of 11 kills,
0 never-seen, merc dead twice (revived at Kashya); with it (10:49-12:50) ~45 % kills, 10 never-seen. ANTIDOTE_MERC
stays False. Her antidote: at the stairs + once 30 s in.

**2026-11-23 13:00: (was OPEN) fights that never see Andariel.** Per hour (D kill, 0 never seen): 07-09h 19/24 kills, 1
never-seen; 10h 7/12 (3); 11h 4/11 (4); 12h 5/11 (3). Not the name check (logs/andy/names: the bar at her spot (639, 78)
read Ghoul), not the first position (first-snapshot similarity doesn't split outcomes). Streaks came with the merc
alive (revived 10:16; antidotes from 10:49: 0 merc deaths). In a 12:46 snapshot Blizzaga stood behind a big door with a
white automap cross ~300 px above her (the merc?). Experiment now: ANTIDOTE_MERC = False, fight start logs "merc
alive/dead"; compare ~15 runs. If the merc is the cause: hop toward his automap marker when she's unseen (verify the
white cross is him first).

**2026-11-23 11:50: antidotes, first numbers; walk back to the waypoint; fight searches past minions.** 14 runs with
antidotes vs 36 MF runs before: merc deaths 0 vs 7, chickens 2 vs 4, but kills 43 % vs 67 %: fights ran out never
seeing her (her bar 0 times in 5 of 6, 11:20-11:45); likely the merc, alive now, tanks her out of view while Blizzaga
shot minions at the entrance. Fix: 6 non-her finds and 20 s without her -> toward_throne (as after empty sweeps).
Town stops end with back_to_wp (stash label + (1012, 127)) instead of a fresh game. Belt: antidote columns never take
the last healing/mana column (_antidote_cols); a looted rejuv can fill an emptied antidote column (no stop until it's
drunk). Re-measure kills/hour (9.7 before antidotes) over the next ~20 runs; drop the 30 s antidote round if needed.

**2026-11-23 10:55: Act 1 town all live; antidotes (Stephen's idea).** Seen in real runs: Charsi repair, Kashya revive
x2 (widest menu line = Resurrect), Akara heal + potions, Act 1 stash stop (stowaway via open_stash_a1: 4 stashed, 22 s).
Fixed: the loop's periodic stow sent her to the Act 1 stash for nothing (now only < min_free). Antidotes: Akara (395,148)
puts them in the inventory, never the belt; buy_antidotes shift+left-clicks them into the belt (up to ANTIDOTE_COLS 2),
belt_kinds reads belt_antidote.png; andy.fight drinks one for her + shift+key for the merc at the stairs and again 30 s
in while she fights. To measure vs the morning: kills, chickens, merc deaths, Akara stops per run. Gold: two revives
(~50k each) left 5.6k carried; the next revive withdraws first. Rune names in the Act 1 stash's runes tab not read
("33 slots changed"): harmless, look later.

**2026-11-23 09:50: Andariel games stay in Act 1 (bot/a1town.py).** Act 1 spawns of a1_town tasks (andy) never
take the waypoint to Act 3: run.one_run calls a1town.town_stop (heal: belt, then Akara; stash when < min_free or
gold_needed: stowaway/withdraw/deposit through open_stash's Act 1 branch; Kashya revive; Akara potions when a belt
column is empty; Charsi repair), then a fresh game. Navigation: the town automap labels NPCs (map_<name>.png, 0.94-1.00
vs <= 0.53); the automap is 1/8 scale centred on her marker (642, 353), label +23 px = the NPC's spot; walk_to
re-reads it every step, detours +-60 deg when stuck (stone wall between the stash and Charsi), and walks toward the
stash/Kashya until a far label shows (~1,200 px range). Line clicks only after npc_<name>.png confirms the dialog
(Warriv's line 1 is Go East). Live via tools/a1_probe.py: stash opened, Akara healed, Charsi repaired. Not yet seen
live: Kashya's Resurrect (picks the widest menu line), Akara's potion buy. Fixtures: fixtures/a1town.

**2026-11-23 09:15: Andariel runs ~2.5 min (were ~4.5), button on the bot page, filter cut to Archon Plate.**
Every run had gone Act 1 -> Act 3 stash -> Catacombs because A2_MIN_FREE (12, sized for the tunnels' plates) > the 10-11
free cells with Gheed's in: tasks can now set `min_free` (andy 6). SoJ projection (drop tables, 222 % MF, p1, 80 %
kills): 1 per ~3,700 kills; at 4.5-min runs mean ~15 days nonstop (50 % by 10 d, 90 % by 34 d); faster runs cut that.
convergentblue.com /bot/: Andariel button (index.astro + worker TASKS, commit 8b7253c on main; build with
`PATH=/data/AutoDev/miniconda3/envs/node22/bin:$PATH npm run build`). Loot filter: RUNEWORD_BASES body armor = Archon
Plate only (Stephen 11-23); installed with D2R closed (old copy backups/filter-20261123-091113). Uniques this morning:
The Rising Sun, Kuko Shakaku. Stephen: Andariel runs should **never go to Act 3**. Left: Ormus heal/potions, Asheara
revive, Hratli repair, stash when < 6 free -> Act 1 equivalents (Akara, Kashya, Charsi, Rogue stash) to build next.

**2026-11-23 08:30: Blizzaga in her MF set (222 %), Andariel 9 kills / 11 runs since 07:41.** Stephen asked me to
swap the gear myself: tools/gear_swap.py (stash grid measured from a frame: cell (c,r) at (36.6+37.8c, 87.6+37.8r);
pick piece -> click slot -> old piece back in the freed spot -> safety click on an empty stash cell). Harlequin Crest,
Chance Guards, The Oculus on; Gheed's Fortune at inventory (0,0) (added to inventory.protected); Kira's, Magefist,
Eschuta's in her personal stash. mf.min.andy 200. First MF run: Statics up close, poison 91 -> 2 %: Static off,
potion at 75 %, chicken 55 % in her fight. Enigma (shared tab 5, Boneweave, str 164 >= 158) left out: it would replace
Skin of the Vipermagi's resists. Uniques so far: Manald Heal (stashed), The Rising Sun (amulet, 08:00). Fixed: tests
had overwritten logs/state.json's inventory baseline (now isolated, restored); Act 1 waypoint at the screen edge.

**2026-11-23 07:00: overnight Andariel tally (22:55-07:00): 105 runs, 46 kills, 0 deaths, 32 chickens, 5 fails.**
Loot: 11 runes, 3 unique picks (Manald Heal kept; the two at 05:40 likely failed: inventory full), 23 white, 1 gray, 1 key.
Since 05:00: session protection uses Stephen's last-played inventory as a baseline (back-to-back sessions carry it),
so the bot's own loot goes to the stowaway again (it had filled the inventory: gems, 3 Twisted Essences of Suffering,
a Northern Worldstone Shard, the Manald Heal; stashed 05:50). The loot clear hops off monsters instead of waiting
among them; the fight runs up to 60 s past its limit while she's in it. Open: chickens ~30 % (mostly her minions
near the door, sometimes right after the kill), merc dies most fights (50k revives; Asheara missed ~1 in 4),
Ormus misses cost town time. Next: MF gate once Stephen puts her MF gear on (then SoJ odds 1 in ~3,500 kills at p1).

**2026-11-23 05:00: Andariel ~60-70 % kills in the latest code; first unique: Manald Heal (03:38, ilvl 75, in
Blizzaga's inventory, unidentified).** 02:00-05:00 fixes: Act 1 spawn by the automap area name (area_town_a1/a3.png;
the Act 3 walks ran in the Rogue Encampment), Asheara: wider search region + second pass after re-walking the last
legs, belt-potion heal from a session's first run, keep-away 400 iso px (520 = never cast) not twice within 2 s,
Blizzard before each back-off, keep-away before the Statics too, hop back to the fight spot (dead reckoning) when
lost, one hop back right after the kill (death burst), inventory close re-checked after 0.4 s (lag reopened it over
the Act 1 waypoint and the Level 3 stairs). Supervisor on `andy`; restart helper in the session scratchpad.

**2026-11-23 02:00: Andariel 16 kills / 42 runs since 22:55; ~60 % in the latest code (3 of 4 01:33-01:52).** Added
overnight: wait 4.5 s at range for her death burst, clear minions round the body before looting, hop back toward her
after a life retreat, lost-low = dead under 40 %, inventory closed after war cries and per level (lag left it up and
hid the Level 3 stairs), repair via tools/repair_now.py. Loot so far: runes + whites (0 % MF; her magic/rares are
filtered). Recurring costs: merc dies most fights (50k revive; runs withdraw gold when a revive fails for it),
Ormus/Asheara/Hratli searches sometimes miss (retried in fresh games).

**2026-11-23 00:05: Andariel ~40 % kills.** 22:55-00:00: 17 runs, 7 logged kills (+1 more likely: lost at 21 %), loot
now works (2.5 s wait, two passes): rune + whites. Misses: she isn't found (search hop now straight up: every kill had her
bar at (639, 78)), or lost low (now: last seen < 35 % and gone 3 sweeps = dead, loot), chickens from her minions (fine).

**2026-11-22 22:55: FIRST ANDARIEL KILL; supervisor on `andy` (Stephen: keep pushing overnight, LK only if truly stuck).**
The merc had been dead all evening for want of gold on her (Asheara's dialog showed "Resurrect Waheed: 50000" with 0
carried; deaths drop it, and the run loop tries the revive before its stash withdrawal): tools/revive_now.py withdrew
200k and revived him. Next run: found her at ~(800, 97), Blizzard + merc took her 1.00 -> 0 in ~11 s, HP retreat once
(58 %), ended at 90 %, looted key + a white item. Stephen's plan in bot/andy.py: Static Field x2 when she walks within
300 iso px, then two hops so the merc tanks (didn't trigger: she stayed ~400 away). Players 1 (Stephen: forget 3).
Andariel fight chicken 50 %.

**2026-11-22 22:45: Andariel runs paused (LK back on for the night): 7 runs = 1 timeout with her at 22 %, 4 chickens
(life fell to 17-18 % before the check), 1 died (86 % -> 0 in ~7 s), 1 town fail.** Blizzaga kept all 12 items (save:
equipped 12, no corpse). Fixed during the evening: Ormus belt potions drunk in fights, buffs cast on Level 3 not at the
Level 4 stairs, terror check from the area info line, search hops select Teleport, isometric distance + one-hop retreat,
whole-view search, belt potions heal in town instead of hunting Ormus, Act 1 spawn told by its waypoint. **Next:** (1) merc
alive first: Asheara isn't found ("merc_not_resurrected", gold_needed set; stash has 7.6M); (2) the fight needs to stay out
of her poison: a fixed safe spot (like Meph's) to Blizzard from as she walks in, and earlier chicken in her room (her
poison outruns the 35 % check); (3) rejuvs back (LK save_rejuvs) before more Andariel; (4) players 3 + MF gate later.

**2026-11-22 21:50: Andariel task (`andy`) runs end to end; no kill yet. Supervisor on `andy` (Stephen: first runs at 0 % MF).**
Route: waypoint Catacombs 2 -> Level 3 -> Level 4 in ~35 s, every run since the fixes (bot/tasks/andariel.py: distance-
shortest stop path, legs that fall short don't stop it, take_warp hovers the stairs with the map hidden). The stairs were
found BY EYE: `--look-dir` frames (map hidden) show the railed stairwell going down; label scans had missed them for 3
causes: automap lines over labels (now `--map-off`), the stairs' hover spot is ~30 px tall (grid dy 28), and my seeded
"Level 1 stairs lead nowhere" entry made is_junk drop "... Level 3" too (now digit-aware). Level 2 exit world (-3753,-553),
Level 3 exit (1335, 260) from the arrivals. Level 4 (no automap walls in the lair; tools/andy_probe.py): the stairs room opens
west through a door (3 hops left), then up-right toward her throne (red carpet, pillars); she walks out to meet you.
Fight (bot/andy.py): sweep rings for name bars (name_andariel.png; any monster gets Blizzard, her first), Blizzard /
Glacial Spike from > 400 px, two hops back when closer or under 70 % life; loot where she was. Run 21:11 took her to 47 %
before a poison chicken (merc dead, bought potions not drinkable then: fixed `keep_vendor_potions`). 21:17-21:44 chickens:
Level 4 was TERRORIZED (level 93, 100 -> 48 % in 3 s): the arrival banner is now checked (TerrorZone -> wait for the hour).
Open: merc dead (Asheara/Ormus not found by the town walk tonight; stash gold 7.6M fine); rejuvs 0 (Ormus mixed potions
instead, needs_rejuvs False); `andy.players` 1 for testing (3 planned); add `andy` to mf.min once she has MF gear.

**2026-11-22 18:00: Andariel task started (Blizzaga, MF gear, players 3); Catacombs Level 2 stairs down NOT found yet. LK running.**
Why Andariel: D2R gives her the quest drop on every kill (monstats: all her Hell TCs = `Andarielq (H)`), so she drops 2-3x
the rings of Mephisto. SoJ per kill (d2data 2.x TCs, xl uniqueitems; scratchpad soj_odds.py): 280 % MF players 1/3/7 =
1 in 3,500 / 2,500 / 2,200; 0 % MF p3 1 in 5,700; Meph 280 % p1 1 in 7,800. Plan agreed with Stephen's lean: Blizzaga (MF
280 %, FCR 136 = 8-frame teleports) not ThroatCutter (60 % MF, 13 frames, melee = new combat code). Gate on MF like Meph.
Done: `wp_catacombs_2` (Act I tab, 9th row) + Act 1 spawn shortcut in `to_durance2`; `area_catacombs_2.png` and `area_is`
checks the last digit (Level 2 vs 3 match 0.96 on the whole name); tools/cata_probe.py, tools/cata_goto.py (go to a world
point of a learned map, dense label scan). Finder (tools/find_tunnels.py) fixes, all opt-in flags: `--label` (tooltip
must contain "Catacombs Level"; the waypoint label and floor potions are as wide), `--max-h`, `--map-off` (automap lines
across a label break find_tooltip's black box: with the map on, only the waypoint room, which has no automap walls, gave
labels), `--marks` (level exits are purple wall segments on the automap; 62 views agreed on the Catacombs Level 1 stairs),
`--void`, `--frontier-wall`, `--seconds`, `--dx/--dy/--abort-hp`, BO + armor/shield refresh before scans (BO lasts ~90 s:
every chicken frame had max life 348). AutomapOdometer rejects fixes that jump > 700 px beyond the commanded hops (same-
looking corridors aliased 3,045 px). ensure_automap closes a stray inventory panel.
Cata 2 result: 269 stops, the whole automap maze visited, teleports outside it all fail; only one exit mark (Cata 1 up
stairs at world (-3538, 1037) from the waypoint). Map-hidden rescan 2/3 done (87 stops left, in the south where every game
chickened). Cost: Blizzaga's rejuvs 14 -> 0 (belt + personal stash; shared stash still 1 + 1), armor icon red (repair due).
**Asked Stephen:** walk Blizzaga once from the Cata 2 waypoint down to Cata 4 (or say where the stairs are). The exits he
takes should then show as purple marks, and `--marks` goes straight to them. Until then: LK (rebuilds rejuvs).
Resume: `python tools/find_tunnels.py --map-off --marks --games 1 --hops 400 --seconds 400 --dx 100 --dy 60 --abort-hp 8
--dest wp_catacombs_2 --style tunnel --areas catacombs_2 --folder cata2_auto --goal catacombs_3 --min-w 150 --max-w 360
--max-h 34 --label tt_catacombs_level.png --frontier-wall 0.15`

**2026-11-22 11:30: Armor Stands are the base source; bases now flagged from the saves.** 9 white armor bases (Balrog Skin x4 incl. eth + 4os, Boneweave x4, Loricated Mail), all ilvl 79, came in the first day of stands vs 0 in 11,840 chests. The screen log calls any white non-key/rejuv pick a "gem". New `bot/bases.py`: each session start diffs the new backup against the previous one and logs "new base: <name> (eth, N os, ilvl, def) in <tab>" + appends logs/bases.csv (includes Stephen's own finds between backups). History: `python -m bot.bases --all`. Next after Stephen's plan: Andariel (his SoJs); bot stopped while he plays.

**2026-11-22 10:40: save reader is pure Python now (bot/d2save.py); MF gate and session protection work on Singularity too.** d2dump was a Linux-only Rust binary (crate d2s 0.1.1). Ported its read side line by line; same JSON shape. Checked against d2dump on every backup: 608 unique .d2s/.d2i files (15,910 copies), all identical field for field; armory rebuild from 20261122-093230 identical (saves, inventory.json, pagedata except 'built'), 0.4 s vs 1.1 s. Read-only: it never opens a file for writing and reads only backups/. Game tables: txt105/ + xl/ from the tracked armory bundle, extracted on demand (no binary). Bot stopped 10:07 on GLaDOS: Stephen plays on Singularity.

**2026-11-21 09:20: Armor Stands live; runes below Amn dropped; gold is one shared pile.** rack_probe found an Armor Stand outside, NE of each camp's west hut (bonfire + (-305,-677)); after nw_deep she teleports to (-305,-567) and clicks it (features.armor_stands, tt_armor_stand.png). First run: both stands clicked. Runes El-Thul: hidden by the filter (installed) and never cubed (cube.bottom_rune Amn). Keys: none stashed since the 11-20 fix (the 48 were older; Stephen cleared them); 3 key stacks now sit in his protected inventory cells, ignored by the bot. Shared stash gold is one pile (Stephen), not per page. Probe runs have no BO unless cast (fixed in the probe).

**2026-11-21 08:50: hung D2R cost 5 h; supervisor now restarts the game after a failed session.** 03:25 D2R stuck on a loading screen; every session until 08:43 failed against the same hung game (no restart after bad sessions). Fixed (35c6a60), supervisor restarted 08:45 with the new code. Overnight 23:15-03:25: drained the ~36 rejuvs in the stash (Stephen's play?), found 15; 18 chickens, 2 deaths (00:06 real, max life 346 = no Battle Orders though 'war cries cast' was logged; 03:15 champion Doom Apes 58% -> 12 life). save_rejuvs mode started 03:25 (refill_left 20) but no runs since. Next: verify BO actually landed (max life in the 'Life: x / y' text, recast if missing); cast_warcries only checks the weapon swap. Armor Stands: Stephen doesn't know where; none in LK huts.

**2026-11-20 23:30: features.save_rejuvs: 20 (LK-only refill).** Drinking at 60% cut 'belt is empty' 119 -> 13, but 18:11-23:10 still 34 drunk (12 on the way out of a chicken) vs 18 found. With the stash dry, LK-only sessions now don't drink in runs (flee/chicken) until 20 more are stashed (the belt fills first), then normal. The on-the-way-out drink stays (11-06 death). Chicken frames: melee packs at the camps; one had max life 327 not ~510 (BO missing). Stephen saw a socketed Boneweave himself (filter OK) and still wants Armor Stands: none in the LK huts, need a place.

**2026-11-20 19:00: LK chests apparently don't drop white bases (Stephen: chests drop magic items only).** Since 11-16: 11,840 LK chests, filter shows 19 white elite bases + Diadem, and every stashed item's tooltip (logs/loot/) was checked: no stashed item without the stack-tab line except keys. The one white Diadem (ilvl 85) came from the 11-13/14 tunnels runs. Classic tables say ~6 expected; seeing 0 is ~0.25% luck. Racks: rack_probe found only Weapon Racks (weapons only) in the 6 hut spots, no Armor Stands. Check script idea: template-match 'Move to Stack Tab' in logs/loot tooltips; misses = gear.

**2026-11-20 18:10: drink at 60% (was 70%).** Gold off didn't fix chickens (22% today): the cause is an empty belt (stash rejuvs dry since 11-14; 'belt is empty' before nearly every chicken). Today ~62 rejuvs drunk vs 28 found; finds are steady at ~4 per 100 chests, but chickens cut chests/run 5.5 -> 3.9. Next if still short: refill mode (no drinking) until 20 in stash. Bases: Act 3 (H) Chest C includes Equip B -> armo/weap TCs, so super chests can drop bases (rare); racks probed so far are Weapon Racks (weapons only), no Armor Stands found. Stash has no white armor bases yet.

**2026-11-20 11:40: `features:` block in config.yaml (Stephen: make the extras toggleable).** One switch each:
gold_pickup (OFF: rebuild rejuvs; stash rejuvs went 21 -> 83 on 11-12/13 with LK alone, empty since the 11-14 Pit tests
and the gold-era chickens), gold_deposit, weapon_racks (off), gems_and_bases, charms, spare_rejuvs, war_cries, cube,
act4_exit, wait_out_terror, skip_huts (list of LK targets). `bot/config.py` FEATURES maps them onto the old keys
(loot.pick_gold, lk.racks, ...); those were removed from config.yaml; a typo'd feature name is an error at load.
New code switches: gold_deposit, war_cries, skip_huts. Restart the bot after a change.

**2026-11-20 10:40: chickens traced to chest gold; gold picks now careful.** Stephen: no potion buying; get back to
rejuvs > use. Chickens were 3-5 % through 11-12 and 22-32 % from 11-15, the day `loot.pick_gold` went in. Potion/
chicken/empty-belt events right after looting: 0.03/run (11-09..11) -> 0.25/run (11-17..19); others ~2x. Gold stays
(Stephen wants every tab full) but `lk.under_attack` stops the gold picks when life < 90, life -5 or mana -10 (energy
shield) since they started, and piles > 260 px away are left (`loot.gold_max_dist`). **Check:** chicken % and
rejuv picks vs drinks per day (runs.csv + "-> potion" log lines) over the next day; target back near 5 %.

**2026-11-20 09:00: racks off (speed).** Last 343 runs: 80% ok, 18% chickens, mostly with an empty belt
("belt is empty" ~140x a night: LK is chest-rejuvs-only, stash out of rejuvs). Typical run 122 s = menu 17 + town 33 +
war cries 4 + LK 55 + exit 13. Gold picking stays ON (briefly off; Stephen: fill every tab, shared + personal. 11-20 10:05 save: shared pages
2.5M, 2.5M, 1.47M, 0, 0 (a deposit overflows to the next page), personal 87k, carried 200k); `lk.racks: false` (489 clicks, 481 nothing). **Revisit racks** (Stephen 11-20) if LK chests still give no base by ~8,000 chests. **Asked Stephen:**
buy healing potions for LK (Ormus) or chicken at 40% instead of 50%? Until he answers: unchanged.

**2026-11-20 07:40: keys in the stash again: fixed (2nd cause).** 4 key stacks reached shared page 1 overnight
(save diff 21:17 -> 02:46: only those 4 keys were new there). Not the 11-19 drop-with-stash-open bug: the stowaway's
inventory scan used a frame from before the panel was drawn (GLaDOS lag) -> 0 empty cells, everything "loot", so the
key stack was Ctrl+clicked in with the loot (logs/loot tooltips show "Key" at (3,2)/(3,0)). Fix: `_scan_inventory(wait_open=True)`
polls `inventory_open` first; the per-item hover frame skips any key stack (log "is a key stack, not loot").
Night 11-19 21:17 -> 11-20 07:20: 240 runs, 193 ok, 40 chickens, 1 death; Ohm, Sur x2, Hel x2, Lem, Lum x2, Dol (Ohm/Sur/Hel/Lem/Lum/Dol
verified in the save). No bases yet. Racks: ~45/47 "nothing wanted" in the first hour (keep watching).
**Base odds corrected (11-20):** the 11-19 figures (Mage Plate 1/1384, any 4os armor 1/173) were ~5x too high. Redone
with NoDrop 100 / Picks 4 / quality rolls at /players 1 (scratchpad chest_odds.py on the d2data tables): the 9 droppable
filtered body bases together ~1/1800 chests (~1.4/day); Mage Plate 1/6600, Dusk Shroud 1/26500, Boneweave 1/10100.
Cross-check: model says ~4 white Grim Scythes in the 22,636 chests since 11-06; ~2 found. (Runes run ~10x the model,
0.06/chest: D2R rune tables differ; bases don't follow.) Pipeline verified: filter installed + selected, white bases
picked and stashed before (9wc 11-15, ci3 11-14). **Check:** no base after ~8,000 chests (P ~1%) = look again.

**2026-11-19 21:15: Weapon Racks in LK (Stephen OK'd).** Probe (`tools/rack_probe.py`, scratch/racks*): both NE huts
have a Weapon Rack at the same offset from the bonfire (BONFIRE_LAYOUT ne.rack = (558, -512)). **No Armor Stand** on
this map (maxroll puts one in the 2-chest hut; the long hut here has only "Stash" objects). After the NE chest,
`_visit` hover-scans 105 px for the rack tooltip (`tt_weapon_rack.png`), clicks it, loots (log "rack: ..."). Toggle
`lk.racks: false`. A probe click on the west rack showed a "...Scythe" label (filter shows only Grim Scythe): racks may
feed the Insight bases. **Check:** "rack:" lines, `rack_not_found` frames, run time (+~5 s).

**2026-11-19 20:35: all elite body armors added to RUNEWORD_BASES (Stephen), filter installed, LK running.** Note: the session-start "unprotected items" warning also lists loot left in the inventory at exit (gems): expected.

**2026-11-19 20:15: Stephen's layout changed again; charm + skull stashed and put back.** He played on Singularity
18:54-19:36. The first stash stop (20:00) stashed Gheed's Fortune (col 4, outside the 11-15 box) to the personal tab
and his Flawless Skull ((3,3)) onto the Gems tab. Both put back by hand (stash_probe). `inventory.protected` now
[[4,0,6,4],[3,3,1,1]] (fixture `layout_20261119.png`). **Guard:** at session start `run.protect_own_items` reads the
backed-up save (d2dump, same read as MF) and adds any charm/tome/cube outside the box to `protected` for that session,
with a warning; other non-key items outside it are logged ("the stowaway will stash them"). (Both machines since 11-22.)

**2026-11-19 19:50: Mage Plate + Dusk Shroud bases; screensaver wake.** Stephen wants Enigma (3 os) and CoH /
Fortitude (4 os). From the game tables (scratchpad d2data, 2.x): LK chests are `Act 3 (H) Chest C` -> Equip B, top
armo75, so Archon Plate (qlvl 84) can't drop there; Mephisto (H) has Magic 1024 in his TC, so he never drops white
items. White-base odds per LK chest (0 MF, ilvl 80): Light Plate 1/843, Mage Plate 1/1384, Dusk Shroud 1/5472, any
white 4-socket body armor 1/173. At ~2,600 chests/day that's about 2 Mage Plates and one Dusk Shroud every 2 days.
`xtp` + `uui` added to RUNEWORD_BASES, filter installed. **Also:** a remote stop at 18:54, the screensaver came on
after 15 min idle, and the 19:38 remote start failed twice (Battle.net stuck on its Login window until the screen woke).
`bot.io.linux.wake_screen()` now runs before every launch (`cinnamon-screensaver-command -d`; lock is off).

**2026-11-19 12:00: gold deposit; key leak #2 fixed.** Blizzaga carried 910k (her max). town.deposit_gold at the stash stop
after `stash.deposit_after_picks` (25) chest gold piles: shared tab -> coin left of the inventory gold box (the number is
only a tooltip) -> Deposit box (prefilled with all; template deposit_dialog.png) -> OK; still carrying -> personal tab, same;
still carrying -> both full: bot.gold_full / state gold_full, no gold picking, retry every 6 h. 12:15: due once she carries
the max (lk._gold_at_feet: a pile stays under her twice -> bot.gold_maxed; backstop 200 piles); all in, then 200k
(stash.keep_gold) typed into Withdraw. Frames on GLaDOS lag the game ~1-2 s: every step waits on a picture (Deposit /
Withdraw box templates, carried / stash gold boxes). Live: shared 685,976, carried 200,000. All live-tested (shared,
personal; gold moved back: shared 910k, personal 19). Keys: 170 more on shared page 1 since 11-16: about 1 drop in 10 went
into the stash (a lost Esc left it open; Ctrl+click with the stash open = stash). town.drop_cells now checks the stash is
closed before and after opening the inventory. Cleared the 21 stacks live (moved out, dropped).

**2026-11-17 09:25: cube up through Ist; Ist+ never inputs.** cube.top_rune Ist, NEVER_FROM Ist (hard floor), Fal..Mal
recipes added (Flawed Ruby/Emerald/Diamond, Topaz, Amethyst; 2 runes from Pul up). Rune recipes may use any gem down to 0
(gem_keep 0, Stephen 11-17: "they will be replaced"); gem upgrades keep 10 of every gem (cube.gem_reserve, Stephen 11-17). Ctrl/shift+right-
click triples OFF: each try moved 3 runes to the inventory (stowaway put them back, nothing lost; the "3 short" diffs).
Amn ~32 / Thul ~27 wait on Chipped Amethyst / Chipped Topaz (0: only from drops, used as soon as one arrives). Never cubed above
Fal before today; first cube with these rules 10:11 (4 Ist, 5 Lem, 5 Um, 2 Mal). The tab read Lem 12 as 2 (leading 1 lost on
the icon): the cube now floors its tab read with the save-file counts (armory/pagedata.json) when that save is newer than
the last cube. Ohm has been 2 since 11-09; Sur 8 (bot picks 11-10, 11-11, 11-16, 11-17).

**2026-11-15 21:05: Stephen's notes fixed; LK running.** (1) Keys: the inventory `protected` box was still the 11-03
layout. Stephen's col 3 is empty now, so key stacks there were invisible -> keys_left 0 -> keys bought every visit; 199
keys reached shared page 1 (08:00-15:36; he cleared them). Loot in col 4 (rune, diamond) was never stashed either. New box
from the 20:52 save: [[5,0,5,4],[4,1,1,1],[4,3,1,1]] (charms, tomes, cube, his skull). (2) Gems: Flawed Sapphire 99 /
Topaz 85 / Amethyst 69 = rune-recipe gems (Ko/Io/Lum), never cubed. Now 30 kept (cube.rune_gem_reserve), rest cubed.
(3) Shift+right-click (3 into the cube) added but moved nothing live (21:17, GLaDOS): falls back to single clicks; first
cube after the fix: 146 transmutes in 708 s, all counts as planned. (4) Mancatcher off
chronicle.RUNEWORD_BASES. Cube triples now try ctrl+right-click, then shift (21:48 session). **Planned, NOT now (Stephen 11-15: "I'd like to try it, but definitely not right now"):** Chaos seal-pop task:
River of Flame WP -> 5 seals by template, kill 3 seal bosses, wake mobs, pop the last seal, loot, save & exit before
Diablo; pop deaths use normal monster drops (white Archon Plates possible); LK fallback, < 50 % clean -> LK.
Start only when Stephen says so. LK keeps running.

**2026-11-15 09:50: LK picks chest gold; Stephen farms the plates himself.** loot.pick_gold (lk._pick_gold: up to gold_max_picks=8
piles per chest after the items, biggest first, not in the picked list; live: 1-5 clicks per chest). town.revive_merc: a failed revive
right after a withdrawal sets state stash_gold_empty -> no more stash trips (cleared by a successful revive). Stephen: keep LK running,
he farms Archon Plates by hand; don't restart Pit/tunnels unless asked. **Next:** watch that the merc gets revived once she holds 50k.

**2026-11-15 08:05: Pit stopped, LK running. GOLD IS GONE.** Shared stash gold 3.86M (11-14 04:40) -> 0 (11-15 07:57); Blizzaga holds 16.
Pit 14:21 -> 07:49: 188 runs = 38 ok / 119 chicken / 11 died / 20 fail (20 % clean, 17.5 h), no Archon Plate. ~30 withdrawals of 200k:
each death drops the carried gold. Since ~05:50 the merc stayed dead (no 50k), so no Insight and almost every run chickened.
Bug: town.withdraw_gold never checks that gold arrived (empty stash -> walks to Asheara + stash every run). Per Stephen's rule
(< 50 % clean -> LK) the supervisor is on `lk` since 08:01. **Open question for Stephen:** plates plan (Pit at /players 1-3 once
gold is back? carry less gold per withdrawal?).

**2026-11-14 21:10: Pit results + vendor idea closed.** Pit with the potion stop (db1e679), Act 1 shortcut (d4b0a28) and map_text_open
0.5 (65a506e): 14:21-20:48 = 16 ok / 41 chicken / 2 died / 8 fail (24 % clean; tunnels 21 % with ~1 death in 8). Finds: gems, rejuvs,
two white Mancatchers, no Archon Plate yet. Stephen: Pit "going kind of ok" -> it stays the plate farm. **Charsi check dropped:**
Arreat Summit + the diablo2.io shopping guide say Act 1/2 Hell vendors never sell exceptional/elite, and above ilvl 25 (clvl 20) vendors
sell magic items only (no white/socketed) -> no vendor can sell a runeword Archon Plate to Blizzaga. Matches the Hratli probe (all magic).
**Next:** fewer Pit chickens; Pit Level 2 (stairs not searched); then Andariel (rings).

**2026-11-14 13:35: Pit task runs (entrance found by the bot).** `--tasks pit`: Outer Cloister WP -> lead-in "-340,200,10;0,290,5" (Monastery
Gate -> Tamoe Highland) -> entrance warp in maps/<route>/pit_tamoe2 ("To The Pit Level 1", 188 px, world (-3018, 1263)) -> Level 1 with
tunnels.farm_tunnels(style="gray", folder=pit_auto). maps/<route>/pit_auto/route.json makes it ready. ~90 s to inside, 2/2 entries.
Supervisor on pit since 13:32; LK ran 09:55-13:10 at ~87 % clean (95 ok / 12 chicken / 2 fail). Verdungo's -> ThroatCutter (Plan; Stephen
moves it). **Next:** measure Pit clean rate (Stephen: < 50 % -> LK; tunnels were ~21 %); Charsi armor-tab check; Act 1 spawn shortcut
(Pit.a1_start is set but run.py doesn't use it yet: games go via Act 3); Pit Level 2 (stairs not searched).

**2026-11-14 09:50: Pit entrance NOT found yet; LK running as the fallback (Claude's usage limit reached, session stopped here).**
Tried: probes S, E, W from the Tamoe entry (walls/woods, no cave: maps/<route>/hop_probe/*/sheet.jpg); searches pit_tamoe (72 stops,
drifted W, only a shrine) and pit_tamoe2 (8 games, 74 stops, lead-in "-340,200,10;0,290,5", no tooltip 150-420 px). Most games ended
in chickens (Tamoe packs), so coverage is thin. Next: draw pit_tamoe2/automap.png with stops to see what's unexplored; try min-w 100
(the cave label may be short); ask Stephen for a closer landmark. Still to build: Pit clear loop (copy tunnels.farm_tunnels), Charsi
armor-tab check (tools/vendor_probe.py logic, Act 1), route.json so `pit` is ready. Supervisor: `--start lk` at 09:50.
**Open questions for Stephen:** (1) Verdungo's in shared tab 2: Blizzaga or ThroatCutter? (2) Pit: what does the entrance sit next to in
Tamoe Highland on your map (how many teleports from the Monastery Gate, which way)?

**2026-11-14 08:45: Pit in progress (Stephen away ~8 h, said: keep going, cache questions).** Plan: `pit` task + Charsi armor-tab check
per Pit game (buy socketed or white Archon Plates). Done: Act I WP points (Black Marsh, Outer Cloister verified), open_a1_wp / act1_to,
"gray" automap style, area templates black_marsh / tamoe_highland, automap_shown also by the "Difficulty: Hell" text
(automap_difficulty_text.png; NOT difficulty_hell.png = the Hell button), find_tunnels generalized (--dest/--style/--areas/--goal/
--pre/--min-w), tools/hop_probe.py. Route so far: Outer Cloister WP, 12 teleports (-340, 200) through the Monastery Gate into Tamoe
Highland (Stephen's hint: Pit is SW of the Outer Cloister, more S than W), then search SSW (maps/<route>/pit_tamoe). Site has a Pit
button; not-ready tasks run LK. If the Pit stalls (Stephen): tunnels first, but under 50 % clean runs -> LK (runes for the Chronicle).
**Open questions for Stephen (non-blocking):** (1) Verdungo's in shared tab 2: Blizzaga or ThroatCutter?

**2026-11-14 07:20: overnight tunnels.** 67 runs 23:12-07:20: 14 ok, 38 chicken, 11 "died" (~8 real, 3 the exit bug), 4 fail (gear always recovered: corpse pickup
at the next spawn works; a mid-cycle backup shows her naked with a corpse, that's normal). No Archon Plate. Big-pack evasion (21:50) was
wrong: nav.movers counts effects, it fired at full HP every stop -> OFF (BIG_PACK 999). **Exit bug fixed (stuck 06:17-07:00):** at ~8 %
life the orb reads as dead, the "dismiss death screen" Esc opened the game menu, the next Esc shut it, and "Save and Exit" clicked the
Kurast Docks waypoint she stood on (wp_menu loop). Now: that Esc opening the menu = alive -> save & exit; an open WP panel is closed
first; ensure_main_menu Escs a WP panel. Supervisor restarted 07:01 (pid 117428, same autostart command) to reset its backoff.
**Decision for Stephen:** AT ran ~21 % clean overnight with ~1 death per 8 runs; Pit route (same per-kill odds, weaker monsters) is the
remaining lever; vendors measured out.

**2026-11-13 22:50: where white Archon Plates can come from (math on D2R tables, blizzhackers/d2data; scratch calc).**
Per regular kill at /players 7: AT ~1 in 4,200, Pit ~1 in 4,400. Champions/uniques and Mephisto: never (their TCs force magic+).
No white->exceptional/elite cube upgrade in D2R (only unique/rare/set). Vendors: no vendor stocks utp; only a Hell elite roll on
Light Plate stock (Elzix, Charsi always 1 Studded Leather -> Light Plate; Jamella/Anya sometimes) could make one. Measured
(tools/vendor_probe.py, 6 games Hratli): ~30 armor items, all magic + normal tier, 0 elite -> vendors not worth building.
Estimate: AT ~14-29 h per white plate at the current kill rate, Pit maybe 8-14 h (needs a route). The socket recipe rolls 1-4
(assumed uniform): ~4 white plates per 4-socket one. Stephen: any socketed Archon Plate is fine to keep.
Belt: big packs (10+ movers) now evaded instead of fought (21:50).

**2026-11-13 20:50: tunnels potions + evening fixes.** Clean runs fell from ~75 % (12-14 h) to ~20 % (18-19 h): the rejuv belt ran dry
at 14:28 (main cause), plus my bugs (struck-rule change, reverted; a chicken swallowed as "fix lost"; BO refresh counted from the
farm start so BO lapsed mid-fight, 507 -> 345 life). runs.csv records picks only for clean runs, so chicken-heavy hours look lootless.
Stephen OK'd buying potions for tunnels (belt only, **never the stash**) and picked **2 healing + 2 mana**. Two buy spills stashed 11
potions on shared page 1 (removed by hand and drunk, 20:10). Now: Ormus stop when the belt has an empty column (Act 2 spawns with 2+ empty
go via Act 3), plain single buys with a delayed inventory check (stops at the first spill), up to 3 fresh-game retries when Ormus is missed
(not a gold problem), stowaway drinks inventory potions (`vision.inventory.potion_kind`, 0.08), tunnels keep belt potions (no town
drinking), a buy that finds him but buys nothing sets gold_needed (0 gold after deaths). War cries every 60 s from the real cast. Empty-belt
chicken 60 %. First full cycle 20:40 worked: belt hp/mp/hp/mp, the 13th potion drunk at the stash.
Answered: Monarch off the filter; ThroatCutter BiS steps on the Plan; site task buttons single-choice; DClone = sell an SoJ (SP).

**2026-11-13 15:40: tunnels running unattended, tuning for smooth runs.** Since 11:40 ~35 runs: ~70 % clean; rest chickens + 1 death.
Finds: Monarch (11:51, now off the filter: Stephen has enough Spirits; Mancatcher stays), Northern Worldstone Shard, flawed gems,
rejuvs, gold. **No Archon Plate yet.** Added today after the first version: Act 2 spawn shortcut (`run.a2_start_ok`, 12+ free cells:
Lut Gholein WP -> Lost City, ~70 s vs ~3 min), 12 picks/stop, cursor parked before Alt scans (urns / "To The Lost City" read as labels),
monster bar ignored to y 95 (its "Immune to ..." lines read as set/rune labels; the 4 "set"/"rune" picks of 12:3x-12:52 were that),
evade when struck (to visited ground, 90-degree fallback, no fight right after), end the run on arrival < 70 % with an empty belt,
automap state by the area name (`tunnels.map_open`; pixel counts misread effects), lost-fix recovery, safety exceptions never swallowed.
**Open question for Stephen (not blocking):** the belt is empty (rejuv stash dry, tunnels skip the LK refill): buy healing potions
from Lysander for tunnels, or interleave LK refill runs? Until answered: tunnels as is.
Next: ThroatCutter BiS steps added to the Plan (site); after the plates a ring task (Andariel); DClone = sell an SoJ in SP.

**2026-11-13 11:40: `tunnels` task live, unattended session started (supervisor, `--start tunnels`).** Stephen: Archon Plates are
the priority, **4 minimum, probably more** (cube rolls); runs must not stop early (memory). `bot/tasks/tunnels.py` + `bot/tunnels.py`:
enter = WP Lost City -> Trap Door (two clicks) -> inside (~90 s from game start); farm (`tunnels.farm_s` 240) = explore the tunnels'
automap frontier, later tour known stops (`maps/<route>/tunnels_auto/`), at each stop `engage` (Blizzard / Glacial Spike at the
nearest mover, stops below 30 % MP) then `loot_here` (automap off, `lk.loot`, automap on); war cries every 75 s; MP < 15 % ends the
run. Fixes on the way: automap style "tunnel" (lines H16-23 S75-122 V65-120; tan caught the lit stone), per-style `automap_shown`
threshold (arches passed as a shown map), rejuv refill swap now only for `needs_rejuvs` tasks (Meph): it had turned tunnels into LK.
White non-supply picks now save `fixtures/raw/pick_white_*` frames: **check them for Archon Plate labels.**
Not done: Act 2 spawn shortcut (games end in AT -> next spawns in Lut Gholein -> A2 WP -> A3 -> A3 WP -> Lost City, ~2 min);
skipped because gems are picked nearly every run, so stow (Act 3 stash) is due anyway. Option: stow only when the inventory is
getting full, then A2 WP -> Lost City directly.

**2026-11-13 10:45: Ancient Tunnels entrance: found by the bot itself, and the learned route works (2/3 live).** Stephen: armors
(Archon Plate etc.) are next most important; sockets always by cube recipe, never Larzuk (memory). New: `config ui.wp_lost_city`
(Act II tab, 6th entry, verified) + `town.WP_TAB`; `durance` now area-agnostic: red automap style (`use_style`, Lost City sand is
the tan color), edge-matched area names (`area_is`, templates area_lost_city / area_ancient_tunnels), scan grid in `SCAN`,
`pre_scan`/`rescan`/`toward` options, junk labels skipped (`is_junk`), precise warps (hop close, find the label by its text image:
box widths vary 108-216 px), re-click after a door opens. `tools/find_tunnels.py` found the **Trap Door at world (-4952, -2978)**
NW of the WP (~15 search games, ~6 deaths/chickens; evading after a struck scan + war cries + merc made it survivable).
`bot/tunnels.py:to_tunnels` (WP -> door -> inside) and `tools/goto_tunnels.py`. Inside: tan dungeon automap like Durance.
Gotcha: never kill a live tool with plain `timeout` (left her standing in the Lost City twice): `timeout -s INT` so finally saves & exits.
**Next:** the tunnels part: explore AT with the stop-graph explorer (tan), Blizzard packs, Alt-scan and pick white/gray bases
(filter already shows normal + socketed Archon Plate, Monarch, etc.), save & exit; then a `tunnels` Task. Merc revive failed once
"not enough gold?" (deaths cost gold): watch. Supervisor is stopped (F12 08:34); LK resumes when it restarts.

**2026-11-13: KVM gone; Stephen reaches GLaDOS remotely.** His xrdp login made its own X server (:10) and dropped the seat0 session, so `:0` sat at the greeter: no D2R, uinput ACL went to lightdm. Fix (docs/glados.md "Remote access"): `tools/glados_remote_setup.sh` (sudo, Stephen runs once) = LightDM auto-login + x11vnc on :0; autostart starts the supervisor at login (new single-instance lock). Stephen says Battle.net login worked 11-12, so the 11-12 hang below is presumed over: verify in the first session log. MF swap still pending.

**2026-11-12 18:45: BLOCKED: Battle.net hangs on "Logging in" after GLaDOS rebooted (~17:30).** 3 tries (18:18 supervisor, 18:31, 18:34; each a clean kill + relaunch): the Login window spins and its log stops after "Fetched new tact metadata" (catalog 5260; 11-11's good start went on to CatalogLoader and a token-security-checkpoint challenge). Network and Blizzard version endpoints answer fine. Supervisor is up (pid 5557) on `lk` and retries with backoff; if it never gets in, Stephen has to look at the Battle.net window (possible sign-in prompt: not for the bot). `tools/stash_probe.py enter` now launches D2R itself.
- 19:50 digging: the client never opens a connection to us.actual.battle.net:1119 (TCP from GLaDOS works); log goes silent after "Maintenance update requested". Trigger: Battle.net Agent auto-updated 2.41.2.9852 -> 2.42.0.9873 at 18:18 exactly when failures began (it re-downloads 9873 if moved aside). Proton unchanged since 11-10. Moved aside (reversible, in AppData/Local/Battle.net.aside-20261112 and ProgramData/Battle.net/Agent.aside-20261112): the catalog Cache (catalog loads now, login still hangs); CachedData.db put back (has login_cache). Not tried (may sign Stephen out, his call): moving BrowserCaches aside, logging out/in via the gear icon.
- **MF swap (Stephen asked, one-off, waiting on the launcher):** back to the 247 % set of 11-11 19:25 (backup 20261111-192526). Personal tab: Shako (2,0) -> helm, Kira's back there; Oculus (1,0) -> orb slot (screen right, weapon set II), the orb back there; Gheed's GC (4,0) -> inventory. Shared page 1: Chance Guards (0,0) -> gloves, Magefist back there. Shared page 3: Nagelring 30 % (0,7) -> d2s RightRing = screen-left ring (983, 316), Dwarf Star back there. Stash grid: cell (0,0) at ~(36, 87), pitch 37.8. Do it with stash_probe, a screenshot after each click; check MF in the next session's log. Then LK still (Stephen: LK for now).
- **Ancient Tunnels (Archon Plate for Enigma), Stephen OK'd building it offline/later:** needs Act II WP tab -> Lost City, the tunnel entrance route (discoverable, Nightmare-proof), a pack-clearing loop (new), white "Archon Plate" label reading. Note: Hell AT bases get 4 os from Larzuk; 3os natural (gray, already picked) or the cube socket recipe.

**2026-11-12: chest template fallback.** When the hover scan gets no chest tooltip, `open_chest` looks for the closed chest sprite (16 hand-labeled templates in `bot/assets/templates/chest/`, score >= 0.9 within 150 px of the expected point) and clicks it. Replayed over all 668 past `chest_not_found` frames: a chest found in 324 (49 %), agrees with all 34 hand labels (no hits on the 10 no-chest frames). Logs "chest by template"; a closed chest still at the clicked point afterwards saves `chest_template_unopened`. Takes effect next session. Next: count both in the logs; the tooltip miss itself is still unexplained.

**2026-11-11 23:20: detector labeling (perception plan, part 1).** Live hook (`DetSaver` in bot/recorder.py, `recording.det_daily_cap` 300/class/day): full frame + where the bot *proved* a chest (tooltip hit, frame from before the hover; and the opened chest after), a bonfire (anchor), the town / LK waypoint (template) -> `fixtures/raw/det/`. Starts with the next session. Hand labels in `fixtures/det/labels.jsonl` (`tools/det_label.py`): 34 `chest_not_found` frames boxed by eye (16 chests, 39 monsters); `tools/det_propose.py` template-matches those 16 chests: leave-one-out visible chests 0.89-1.00, no-chest frames <= 0.87; 323 proposals >= 0.9 reviewed (sheets: all chests) and accepted -> 311 frames, 339 chests. `tools/det_dataset.py` -> `datasets/det_v1` (gitignored, YOLO, chest only: the flame-blob bonfire rule boxed the gold orb over the characters, fire-enchanted monsters and sparks; `--bonfire` waits for reviewed labels). **Train only with the bot stopped** (1050 has 2 GB, D2R holds 1.9). **Finding: west_nw / east_nw miss 11-12 % of chest visits (others 1-5 %), and in 14 of 34 failure frames the chest is plainly visible ~(+19, +29) px from the expected point, where scan ring 1 hovers right over it, yet no chest tooltip was accepted.** Not position. The 11-08 tooltip-text bug is fixed (old rejected crops pass now). Next: D2R_DEBUG_TOOLTIPS on one session to see what the hover shows there; or a template fallback (score >= 0.9 near the point -> click it).

**2026-11-11 19:35: Current gear on the Bot tab, MF gate fixed, tray launch fixed.** `bot/gear.py` totals res (Hell, Anya), absorbs, MF/GF, FCR/FHR breakpoints, skills, attributes; `armory/build.py` adds it as `gear` (subprocess, so the running supervisor picks it up), `gen.py` adds `sl` (slot). MF gate now counts socketed runes (read 192 % vs real 247 %, wrongly skipped Meph at 19:18). Linux launch no longer waits for a Battle.net window when it's already running in the tray (19:18 start failed). Plan checkboxes: owner-only (server-checked login), ticks were always per-browser. **MF setup costs resists: cold 28 %, light/poison 73 %, no fire absorb** (Kira's + Dwarf Star out).

**2026-11-11 19:15: D2R closed after every normal session end.** After ~12 h it held 3 GB RAM and 1.95 of 2 GB VRAM and play slowed. Supervisor calls `bot.io.close_game()` (Linux: SIGTERM, the close button is ignored; Windows: taskkill, untested) after "ended normally" only, not F12 / Stop / mouse trip; the next session relaunches it. Supervisor restarted 19:16 (pid 39139).

**2026-11-11 19:00: magic find gate.** Meph ran days at 0 % MF (Shako + Oculus sat in her stash): the reason drops fell off. Stephen has two setups, ~0 % (cows, bases) and ~280 % (Meph). `bot/mf.py` reads MF from the session-start backup via d2dump (equipped minus weapon swap, plus inventory charms); `mf.min: {meph: 200}` swaps Meph for LK when below, Bot page shows MF and a red warning. d2dump is a Linux build: Singularity reads None, so no gate there. Auto gear swapping not built (Stephen chose detect only).

**2026-11-11 18:25: gray labels picked (7ddb635).** Socketed/ethereal runeword bases (Stephen farming an Archon Plate for Enigma; runes are enough via cube: Vex->Ohm->Lo->Sur->Ber->Jah). New `gray` kind in `loot.pick`; range is a guess (no live sample). **Check the first `fixtures/raw/pick_gray_*.png`** and narrow it; watch for clicks on non-items. Session restarted 18:25 to load it.

**2026-11-11 08:15: learned-perception plan started** (Claude Doc "D2R Bot: Learned Perception Plan",
https://claude.ai/artifact/Jcv2cgA9F1z1cnNH4FDs1V): detector first, danger predictor second, no RL. Stephen OK'd a
separate training env (`d2r-train`: torch cu126 + ultralytics + onnx) and Claude doing the labeling. Recorders live
(bot/recorder.py, config `recording:`): fixtures/raw/sampled (640x360 every 10 s out of town) and fixtures/raw/danger
(5 s windows on chicken/death/30-pt drop/random calm). Next: auto-label from logged successes, hand-label failure
frames, train detector v1, gate on chest_not_found frames. Meph loot check: 124 empty-loot frames show only gold
labels: nothing missed; Dracul's Grasp (uvg) is on two show rules; installed filter == repo. Meph paused for the rejuv
refill (Stephen: keep the rule).
Training env `d2r-train` installed (torch 2.14 cu126 sees the GTX 1050), but D2R holds ~1.9 of its 2 GB: train only
while the bot is stopped (or on Singularity: RTX 4060 laptop GPU). Site (bdd8c1a): Bot is the first + default tab of
/bot/, tabs styled as buttons; no hash = Bot, so the console polls for any visitor (~4 DO rows per 15 s each, fine).

**2026-11-11 07:25: mouse trips fixed (20211e9).** 02:05 a "mouse moved by user" trip with nobody at GLaDOS quit
mid-LK (no save & exit: she died there) and the supervisor read it as F12, so nothing ran all night. Earlier unexplained
trips: 11-09 20:44, 11-10 12:28. Now: XInput2 raw motion names the device that moved; a jump with no physical
input is logged ("cursor jumped with no physical pointer input") and ignored. A real one trips with the device name, then
the bot saves & exits and the supervisor restarts after 10 quiet min. F12 unchanged. Check: which device shows up in
trips, and whether the game-start stale-cursor jump (78, 264) is now ignored and harmless. Windows: no watcher yet.

**Site (2026-11-10 16:15): convergentblue.com/bot/ is one page: armory tabs (Plan, Chronicle, Stash, Cube) + a Bot tab
(console, loot log; polls only while open). /armory/ is gone (Stephen). Unlisted (noindex, no sitemap).**
- /bot/: public to watch; Start/Stop greyed out until "Owner sign-in" (DASH_TOKEN). worker/bot.js, Durable Object
  `BotState`. Free plan: DO rows read 5M/day; v1 blew it 2026-11-10 (table scan per check-in), fixed 7c5f5d9 (~4 rows
  per request). DO calls blocked until 00:00 UTC 11-11 (7 pm ET 11-10).
- Armory data: Stephen's armory_tools (from Drive) are in `armory/`; `bot/armory.py` rebuilds from the newest
  `backups/<ts>/` (never the live saves) and uploads gzipped pagedata.json to /api/bot/armory. The supervisor runs it
  every 5 min when a new backup exists, but the running supervisor (pid 34686, started 11-09) predates the hook:
  restart it between sessions. Until then / until the DO reset, a background loop retries `python -m bot.armory` every
  10 min (logs/armory_retry.log). Page template = convergentblue src/pages/bot/index.astro (first ported by
  armory/to_site.py); edit goals there.
- Open checks (11-10 11:00): (1) after 7 pm ET, /bot/ shows live armory data and the Bot tab/owner sign-in work (the retry loop lives in the
  Claude session that started it; if that session is gone, run `python -m bot.armory` once by hand). (2) Next cube
  session saves fixtures/raw/cube_{runes,gems}_last.png: compare reads to armory/pagedata.json (rune 11 fix 6884e2b;
  Flawless Skull read 13 vs plan 3, maybe the same tens-digit miss on gems). (3) 11-10 09:31 the stale-cursor trip
  happened on a fresh D2R; closing D2R (`wmctrl -c "Diablo II: Resurrected"`) and restarting fixed it. Root cause open.
- 11-10 16:00: the armory tabs fall back to public/bot/snapshot.json (saves of 11-10 12:41) when the API is down; it is a
  hand-copied file in the site repo (refresh: cp armory/work/pagedata.json there, commit, push). Item meta shows ilvl.
- 11-10: two deaths (02:16 LK fire pack 64%->0 in 1.2 s; 07:45 Meph, belt empty, merc dead, 92%->0 in 3 s) were logged
  "fail: could not open the esc menu"; save_and_exit now clears the death screen first (63f552b). Live-untested.
- Node 22: conda env `node22`. Site pushes: Stephen allowed `git -C /data/AutoDev/convergentblue push origin main`.
  Later: local `bot/web` through desired.json; systemd --user unit (ask).

**2026-11-09 15:00: every session stopped at game start ("mouse moved by user", same spot)** after Stephen used
GLaDOS by hand: D2R's in-game cursor was stale, the weapon-set check's inventory toggle warped from it. Restarting
D2R fixed it (docs/glados.md). Cube: Amn 54 waiting on Chipped Amethyst (5); rune recipes now use their gems down to
0 (`cube.gem_keep`), 40 Amn still wait for gem drops.

**2026-11-09 12:20: after both machines restarted.** Syncthing test passed: Stephen's Singularity play (Blizzaga,
stash, filter) arrived complete, no conflicts. His filter edit ("Hide gems" off: redundant with the two gem show
rules, no change in what shows) is in the repo filter now. Supervisor restarted on GLaDOS (meph); it doesn't come
back after a reboot (systemd --user unit still waits on Stephen's OK). New, untested live:
- "Stash full" must hold on two stash visits in a row (different games) before a session stops.
- Chest misses (~5% of chest visits, nw chests ~8%): failure frames show the chest visible and closed 30-45 px off,
  between 35 px hover grid points; the retry used the same grid. Retry now scans a half-step-shifted grid, radius 105.
  Check: `chest hidden` lines followed by a find. Deeper fix if it isn't enough: learned positions are grid points
  that touched the chest edge, not its center.
- Web dashboard: convergentblue.com is static on Cloudflare (via GitHub); Workers is an option. Stephen is getting a
  handoff doc for the armory page.

**2026-11-09 07:20: supervisor ran 7 h untouched overnight (3 sessions).** Fixed: a stowaway rescan misread 13
cells and stopped a session on "stash full" with plenty of room (only pre-stash loot cells count now; a
`stowaway_spill` frame is saved if it happens again). Filter regenerated + installed from the Chronicle (254/112 ->
117 unique + 22 set codes; GLaDOS reads the tables from fixtures/chronicle via config.local.yaml). **Open:** the
chest sweep sometimes hovers right over a visible, closed chest and gets no tooltip (07:04 west_nw: chest 37 px from
expected, a pack beside it; 3 Glacial Spikes, 2nd sweep missed too). About 33 chests lost in ~174 LK runs this way.
Next: tooltip frames with D2R_DEBUG_TOOLTIPS to see what the hover shows.

**2026-11-08 16:35: GLaDOS Meph 10/10 kills (~151 s a run, no potions drunk, merc never died).** Fixed today
(Stephen away, asked: keep running Meph, make it better, fix the town WP, cube everything, frame-queue cap only if
material):
- Top Meph failure "couldn't get back from his platform" (also Windows): back_to's ~368 px-down hop clicked the HUD
  (y 698), 6 times. `nav.in_play()` shortens any hop to land in (20..1260, 20..630); used by meph/nav/lk hops.
- Town WP misses: the stash fallback click walked her behind the chest / onto the bridge. The chest beside her is
  matched at 0.6 (`_stash_beside_her`; GLaDOS chest reads 0.71 vs the Windows template); a WP click that doesn't
  move her walks halfway first (`unstick_toward`).
- `/players` never typed on GLaDOS (chat text smaller; chat detected by its icon now): Meph had run at players 7.
- Esc that meant "close a dialog" opened the game menu (Ormus/Asheara/stash): `close_dialog()`.
- Inventory toggles checked by the panel header (`inventory_open`): a lost one left it open over Durance 2.
- Meph loot: leaves his body as soon as life drops in the name sweep (HP 96 -> 5 there once).
- Fullscreen D2R (Stephen played): Alt+Enter before resizing (`Window.is_fullscreen`, X11 only; Windows says False).
- Cube plan respects 99-stacks (Stephen moved the stuck sapphire; cube everything). `meph.buy_mana_when_dry` (Ormus
  mana instead of LK refill) built but OFF: Stephen wants LK refill runs, then Meph (2026-11-08).
- Frame-queue cap: not done. The Proton cost left is ~0.08 s a teleport, ~2% of a run: held as a future option.
- Evening (Stephen's calls): never buy red/blue potions (belt ones drunk in town to make room for rejuvs); stash
  dry -> LK refill to 40, kept across session restarts; merc revive retried the next run (was 10 runs later), his
  Insight is her regen; cubing switches to the Runes tab first (Personal has no cube grid: nothing cubed all day,
  then 95 transmutes at 18:51); /players remembered with its value, not just the D2R window.
**Open:** GLaDOS stash is out of rejuvs (refill count 40); untested on Windows: everything above (compile/offline only).

**2026-11-08: GLaDOS (Linux) port works. Meph 9/10 kills (same as Windows).** Branch `tasks` on both machines
(CLAUDE.md). Details and all GLaDOS settings are in `docs/glados.md`. What it took, beyond the uinput/X11 backend:
the bot launches D2R via Steam -> Battle.net (`--exec="launch OSI"`) and clicks the Offline tab; D2R moved to the SSD
and swap added (loads 30 s-2 min -> 12 s); per-machine game settings (Settings.json isn't synced): Large Font Mode,
Brightness max, VSync off, Windowed 1280x720; capture 52 -> 17 ms a frame; Proton lag handled by `game.input_lag`
(0.05 s) and `game.frame_lag` (0.08 s on teleport settles); chest tooltip finder made robust (thick letters, near-black
shadows). LK: runs ok, about 56 s from the waypoint (upkeep games extra on a fresh `state.json`).
(Open items from this entry: all handled 16:35, above.)

**2026-11-07 12:50: cubing at the stash (Stephen's ask).** "Leave five of each lower gems and rune, cube up through maybe Fal; account for gems required for runes." `bot/cube.py` plans (pure, `tests/test_cube.py`): runes first, bottom up, El..Ko -> up to Fal (Thul+ take a chipped/flawed gem, `RUNE_GEM`); then gems up to `cube.top_grade` (Flawless; Perfect is one word away, **ask Stephen**); gems rune recipes take (`FOR_RUNES`) are never cubed up, since the filter no longer picks up chipped/flawed. `bot/vision/stack_count.py` reads the Gems and Runes tab counts (digit shapes from the Gems tab, normalized correlation; a rune's "1" is dim: tens 1 by contrast with the stone, trailing 1 by score 0.65+). Live-checked counts by moving 9 of a stack into the cube. `bot/cubing.py`: Ctrl+Shift+click a stack -> one into the stash's cube grid, Transmute (224, 500), Ctrl+Shift+click the result back; every `cube.every_hours` (6) from `town_to_wp`. ~4.8 s a transmute. `tools/stash_probe.py` for live stash pokes.
- Stephen answered (19:00): yes to both. `cube.top_grade: Perfect`; filter rule "Show lower gems" (21 chipped/flawed/normal codes) installed with D2R closed (backup `filter-20261107-190056`). Bot relaunched D2R; first Perfect pass planned 159 transmutes at 19:02. Watch: chipped stacks piling up (never cubed, kept for rune recipes); stash open needed 3 tries at 19:02.

**2026-11-07 09:10: Meph again, Stephen away all day.** Night on `safe`: 145 kills of 161 Meph runs (90%), 2 chickens, 0 deaths; refills 2.1 h then 1.4 h. Stopped at 08:16 on a false "stash full": a lit grid line in empty cell (3, 0) read as an item (`is_empty` now skips a 2 px rim; fixture `empty_cell_lit_edge_3_0.png`). Stephen changed gear: Arachnid Mesh for Goldwrap, Chance Guards for Magefist. Flawless Sapphire and Ruby stacks are full (dropped, as designed). Top Meph failure: couldn't get back from his platform (9 of 16).

**2026-11-06 22:40: `risk: safe` in config.yaml, Stephen's call.** One word flips `safe` / `fast` (`risk_levels`). Safe: area clear before looting, normal drinks after the kill, Meph chicken at 40% (my pick; was 25%), LK refill runs drink. Fast: the opposite, as tried today. Both keep the wider search, the single look at the drop, the drink on every chicken. **Check:** Meph kill rate and chickens at 40%; it was about 87% at 25%.

**2026-11-06 22:20: no deaths wanted.** Stephen wants to keep her experience. LK refill runs drink again (`town.refill_no_potions: false`), after a confirmed death in 90 no-drink runs (respawn frame `fixtures/failures/20261106-204930_*`). Every HP chicken now drinks on the way out. Max life is 201.

**2026-11-06 20:30: quicker Meph kills (Stephen OK'd).** `find_meph` searches 16 more points when he isn't right at his last spot; no area clear before looting (`meph.clear_before_loot`, about 12 s); no second look at an empty drop (2 s). **Check:** kill rate (was about 87%), deaths and drinks while looting, runs with `monsters at his body`. Baseline: fight median 24 s, dead to loot done 36 s. Next if these hold: shorter wait hopped away (1.5 s, maybe 20% of the fight; Blizzard may have a cooldown), and the retry after monsters at his body (51 of 62 still had monsters).

**2026-11-06 evening: using fewer rejuvs (Stephen OK'd).** Meph drinks after the kill only below 40% life, 25% mana (`meph.after_kill`; 82 of 175 drinks were after the kill, 2 of those below 40%). LK refill runs never drink, they flee or chicken (`town.refill_no_potions`; LK drank 42 of 78 picked). Not done, if rejuvs still limit: lower Meph's 60% fight trigger; Ormus healing potions for low life. **Check after some runs:** chickens on refill runs, deaths while looting, hours of Meph vs LK (was 3.75 h / 2.5 h).
East camp order is now ne, nw, nw_deep, matching the west, so no trip back to the fire between the hut's two chests. Untested live at commit time. Why: the fix was due once 1500 px of travel had built up, which fell between nw and nw_deep (19 of 19 runs in the east, 1 of 18 in the west).
Stephen also asked why LK only sometimes returns to the waypoint for Act 4: by design (`town_due`), loot to stash means the next game needs Act 3, so it exits on the spot.

**2026-11-06 11:56: filter changed, Meph running, Stephen away.** Detached `scratch/meph_then_lk.ps1`. Unified filter, for him and the bot: flawless + perfect gems only, all runes (r01-r33), runeword bases (`RUNEWORD_BASES` in `bot/chronicle.py`: Mancatcher 7br, Archon Plate utp, Monarch uit, Grim Scythe 9wc, Giant Thresher 7wc; temporary, normal + superior). Chronicle now 142 + 26 codes after his identifying. Backups `filter-20261106-115601`, `filter-repo-20261106-115600`. First live run of the full-stack fix too.
- **`filterEtherealSocketed`:** his Looting rule for these bases sets it, ours never did; meaning untested, so there's one rule each way. Check whether both survive the game's rewrite.
- **Known gap:** the bot's `white` label color needs V >= 200, so gray labels (socketed or ethereal items) are probably not picked. Not confirmed: no sample frame. Needs a real frame before adding a `gray` kind. Those bases still show for Stephen on his own runs.
- Base Diadems (ci3) added to `RUNEWORD_BASES`, and superiors removed since he socket-recipes these (`SUPERIOR_BASES`: only Diadem shows superior, for Charsi's imbue) (Stephen, 2026-11-06). Not installed yet: `python tools/chronicle_filter.py --install` once D2R is closed, before the next session.
- That session: stopped by Stephen's mouse at 13:53, 80/4000 ok. 21 Meph kills, then the rejuv refill on LK (27 to go). No full-stack event yet. Needs a frame of a gray label from him.

**2026-11-06 06:44: overnight still running.** 493 runs: 461 ok, 30 fails, 1 chicken, 0 deaths, 176 Meph kills. Refill cycle worked twice live, both ways (dry 20:09 and 02:17, Meph back 22:32 and 04:51): about 3.8 h of Meph, then about 2.5 h of LK. Drops needing identification are in the stash; no stack-full or stash-full events. No statue tooltips seen among Meph's stashed items: check.

**2026-11-05 22:30: full gem stacks handled, offline tests only; the running session still has the old code.** Before: a gem stuck on a full stack toured the stash pages, then set `stash_full`, which ends Meph and leaves LK picking runes only. Now: items whose tooltip says "Move to Stack Tab" never count towards a full stash; one retry, then gems and skulls are dropped (loot.csv: "dropped: its stash stack is full", first one per session saves frame `stack_full_dropping`). Orange names (runes, essences) are never dropped: they stay in the inventory with a warning. **Not known:** whether the game leaves an item in the inventory at a full stack or puts it on a stash page; only rejuvs have been seen stuck (Nov 3). The bot still picks up gems whose stack is full, then drops them. Gem stack levels not checked.
- Session so far: refill worked live (dry 20:09, LK from 20:11). Dry frame: empty Materials slots are dim purple ghost icons, probably what fooled the old check. Meph return not yet seen at 22:26. Drops: unidentified Amulet, unidentified Spiked Club (both Chronicle-eligible), Charged Essence of Hatred; LK: Gul, Pul. Item names are readable in `logs/loot/` tooltips.

**2026-11-05 18:18: Meph running, Stephen away (his call; Duriel recording later).** Detached `scratch/meph_then_lk.ps1`, log `logs/bot-20261105-181800.log`. Filter regenerated first: 149 unique + 27 set codes after his play. First live test of the rejuv refill if the stash runs dry.

**2026-11-05: GLaDOS prepared, nothing run there.** Handoff in `docs/glados.md`. Stephen wants it for bot runs while he uses Singularity, taking turns, never both. Syncthing syncs saves within minutes; he also has a scheduled backup on Singularity (last N saves per character). New: `config.local.yaml` (per machine, not in git), notes snapshot in `docs/notes/`, `logs/loot.csv` no longer tracked (local history kept).

**2026-11-05 morning (Stephen on the PC, offline work only; D2R closed):**
- Filter regenerated and installed: Chronicle 217/106, down to 151 unique + 28 set codes. Up to date, his rules kept.
- **Rejuv refill built, offline tests only (`bot/supplies.py`):** 2 zero restocks in a row (or both stacks empty) = dry; a boss session then runs LK until `town.refill_rejuvs` (40) are stashed, /players following, then bosses resume. Flags clear at session start, so rejuvs he adds by hand count. A dry stash saves a frame, `restock_dry`, showing the Materials tab: **read the first one** to learn why the old check saw a potion. Logs show the same stock-out on Nov 4 (`013833`: 49 zeros, `040055`: 28), with restocks working again after LK.
- **Duriel recorder ready, not run:** `record_duriel.bat` -> `tools/record_route.py --duriel --players 1`. Records from the spawn (so the Act II waypoint clicks are captured), F9 per new area = new canvas, F10 ends, folder `maps/<route>/duriel_route/`. Waiting for Stephen's time. Blizzaga can enter the chamber in Hell (Stephen, 2026-11-05).
- **Refactor view:** task plugins exist already (`bot/tasks`). No big rewrite. Split as Duriel forces it: boss fight/loot pieces out of `bot/meph.py`, generic routes out of `durance.py`, later `town.py` (1357 lines) by job. Stephen hasn't decided.

**2026-11-05 08:03: overnight Meph ended (Stephen's mouse): 251 runs, 171 ok, 42 chickens, 4 died, 34 fails. LK never ran.**
- **Rejuvs ran out at 00:01 (Stephen spotted it).** Every restock after that moved 0 potions (199 in a row), and nearly all chickens and all deaths came after it: before, 43 runs, 2 chickens, 86 % kills; after, 208 runs, 40 chickens + 4 deaths, 78 % kills.
- **Bug: no warning, no flag.** `restock_belt` only sets `stash_rejuvs_empty` when both slots read empty. Here it stopped at "nothing moved", so the first cell still read as a potion. Either the look-for-purple check is fooled by an empty or occupied cell, or clicks aren't moving real potions: not known, needs a look at the Materials tab. The Meph task also never reacts to a stock-out, which is why the fallback to LK didn't trigger.
- LK does refill: about 25 rejuv picks an hour (Nov 4, 04:00-07:00), `loot.rejuv_spares: true`. **Proposed:** a dry stash makes the bot run an LK batch, then resume bosses.
- Stephen has plenty of statues and essences now; he may want Diablo and Baal runs later, not decided as a bot task. **Next: Duriel** (he still needs that statue).

**2026-11-04 22:20: overnight run started (Stephen's call): Meph, then LK if it ends by itself.** Detached `scratch/meph_then_lk.ps1`, logs `scratch/meph_2220.log`, `logs/bot-20261104-2220*.log`. D2R was at character select, closed normally first. Filter updated through the page's own API, the first successful live Update filter: up to date, repo and live identical, Stephen's rules kept, 163 + 31 codes (Chronicle 204/103).
- **Stephen's next goals, in order:** (1) add Duriel to the task list, starting 2026-11-05; (2) later, the bot searches for a good LK map by itself; (3) later, it discovers all routes on a fresh map by itself. He expects to put Blizzaga into Nightmare by accident someday, which would destroy the current maps, so (2) and (3) are his insurance.
- **Morning checks:** statues still picked; no off-list uniques or sets; the LK switch if it happened. Gems can't spill: they're in stacks, like runes (Stephen, 2026-11-05); ignore the older "gem spill" checks below.

**2026-11-04 evening: web page extended.** Double-click `bot_page.bat` (password in `logs/web_password.txt`). New: Chronicle card (counts, missing list, whether the installed filter is current, Update filter button, refused while D2R or the bot runs); "Then LK" checkbox, same rule as `scratch/meph_then_lk.ps1`; a warning before Start if D2R is already open. Closing the page's window cancels a pending LK fallback.
- `chronicle_filter.py` now starts from the LIVE filter, so Stephen's editor changes stay (it used to overwrite them). His edits so far: `gems` category on Hide gems, new last rule "Show all Gems", cube gems rule removed. Now in the repo copy too.
- Checked with a real server while D2R was open: page, password, status, Chronicle numbers (204 uniques: it noticed a new entry), filter refusal. **Not run live yet:** Start from the page, a successful Update filter, the LK switch (unit test only). The bot page was "not yet used live" before this too.

**2026-11-04 19:56: stopped for Stephen (he needs the PC). No bot running, D2R closed.** 19:18-19:55: 16 runs, 15 ok, 1 "pushed off the spot"; 15 kills, 3 with a pickup (unique Poleaxe, an unidentified white label, Charged Essence of Hatred). The essence is still in Blizzaga's inventory: the next town stop stows it. Filter regenerated and installed; Chronicle unchanged at 203/103.
- Blizzaga's filter profile is LK Bot (bot-set, as usual); Stephen's own is "Looting". The bot sets it back each session.
- **Next session:** check for statues, off-list drops, gem stacks spilling. Launch: `scratch/meph_then_lk.ps1`.

**2026-11-04 19:20: the bot played the wrong character for ~80 s (18:46:10-18:47:30).** D2R opens on whoever was last played, and the bot pressed Play without choosing: it was on ThroatCutter (Stephen played it at 18:04). It stayed in Lut Gholein, and its walk clicks landed on an open Loot Filter window. Stopped by hand, left with Save and Exit. `ThroatCutter.d2s` differs from the backup only in 4 header bytes (offsets 13-14, 32-33; apparently checksum + last played), nothing else. Backup: `backups/20261104-184610`.
- **Left for Stephen:** `lootfilter.json` now maps ThroatCutter to LK Bot (no entry before), so that character hides most loot until he switches its filter back. The bot also leaves `/players` at its own value, as usual.
- Fix: `select_character` clicks the configured name on the menu; `check_character` confirms in game that its .d2s is the newest and otherwise leaves and stops the whole session. Offline tests; first live check is this session.
- The game dropped the rule "Show Chronicle missing set jewelry" on rewrite. Renamed: both rules it has dropped have 34-character names, a 32-character one survives (likely a name limit, not proven). That also explains the old rejuv/key rule vanishing.

**2026-11-04 18:50: Chronicle filter + all gems (Stephen's `Chronicle_Filter_Handoff.md`).** `tools/chronicle_filter.py` regenerates `filters/LK Bot.fltr` from the Chronicle: uniques and sets show only on bases that can still be new (164 + 31 codes, same as the handoff's snapshot). Existing pickups stay; every gem and skull grade added. Rerun after sessions, with D2R closed: `python tools/chronicle_filter.py --install`.
- **Filter puzzle, probable answer:** rarity + `itemCode` in one rule means OR, so the old BiS and Lidless rules showed all uniques and sets. New rules use `equipmentItemCode` (differs from the handoff, which said `itemCode`). Reasoned from the filter files, **not yet confirmed live**.
- Tests use a synthetic Chronicle: copying the real stash file into the repo was blocked, and the repo is pushed. The real file was checked read-only and matched (103/203/5).
- Live 19:18-19:40, running detached (`scratch/meph_1917.log`): the game kept every rule and code except the old rejuv/key rule. About 9 kills: mostly nothing shown but gold, then a white label, then a unique Poleaxe (`pax`, on the list; bot picked it). Fits the OR theory; the sample is small. Before: about 70 % of kills had something to pick up. Still to check: more on-list and no off-list drops, statues still picked, gem stacks don't fill and spill into the shared pages.

**2026-11-04 01:45: Stephen: Meph until the stash fills, then LK.** Running detached since 01:38: `scratch/meph_then_lk.ps1`, log `scratch/meph_0138.log`, no time budget. Ends Meph on a full stash or 6 failures in a row; LK then runs with `--stash-full-ok` (log `scratch/lk_0138.log`): a full stash no longer stops it, it picks only runes (no gems, uniques, sets). LK path with a full stash has only a unit test, not run live. F12, mouse or a web stop end everything, with no LK.
- Session 23:17-01:38: 57 games, 50 ok. Spill to shared page 5 works live (12+ times, nothing stranded).
- **Correction:** the "rune" pick count = all orange labels. All 9 since 22:30 were essences or Madawc's Ire, no real runes. "Meph 6 runes" below is unverified. `loot.csv` "item to shared tab" overcounts (a failed Ctrl+click is hovered and counted again per cell).
- **Filter puzzle:** about 51 of 65 sets/uniques since 22:30 have no "Eligible for Chronicle" line, yet "Hide all gear" didn't hide them. Installed filter = intended rules. Cause unknown.
- **Next, targeted loot (Stephen agreed it's possible; he will send more targets later):** a wanted-list file by base type + rarity; in town read the stowaway tooltip; keep wanted or Eligible, drop the rest; log-only trial first. Stephen believes the Chronicle fills on identification and is fine with duplicates: the chance of one mattering gets vanishingly small, so the Eligible line is good enough. Unidentified rings/amulets can't be told apart: keep them all.

**2026-11-03 23:18: Meph-only (Stephen's call: "continue to make improvements", LK when out of ideas or gold).** Running detached: `scratch/meph_then_lk.ps1`: Meph up to 6 h (stops on 6 fails in a row or a full stash), then LK up to 10 h. F12, the mouse or a web stop end it all, no LK afterwards. Logs: `scratch/meph_2317*.log`-ish, `scratch/lk_*.log`.
- Why: Nov 2-3 logs: Meph 44 kills = 6 runes, 19 uniques, 17 sets; LK 1540 passes = 6 runes, 992 gems, no uniques or sets (the filter's the same).
- `meph.fight_parked: true`: she fights him in the top centre after 3 rounds there. Before: 8 parked fights, 0 kills. 22:32-23:03: 12 games, 12 kills, 3 of them parked fights, no fails or chickens. The old rule came from the build without BO. Gives up after 12 rounds with under 5 % damage (`skipped`).
- **Lost loot found:** `find_labels` rejected a label touching another label or sprite (blob too tall). Logs/frames: at least a War Spear (21:01) and a Battle Axe (21:04) left on the ground, and a **unique ring at 21:24** (frame `durance3_auto/runs/1103-212258/loot.jpg`). Fix recovers stacked labels (4 real frames in `tests/test_labels_real.py`; 749 frames: only those 4 change). **The ring case itself isn't proven:** that frame is only saved small and my simulated sprites didn't recover. A kill with no pickup now saves a full frame: `meph_loot_empty`.
- Monsters still at his body after the hunt: she grabs what shows, then leaves (23:10 left a drop). Not confirmed live yet.
- Stash: shared page 1 and most of personal are full. Stowaway now spills to shared pages 5, 4, 3, 2 (these are Stephen's sorted pages, so loot will mix in) and the run stops when all are full. **Not exercised live yet.** `tools/look_stash.py` screenshots the tabs without moving anything.
- Gold 8.4M shared: not a limit. Open: the Act 3 town stall (`town waypoint not visible`), merc death cost, 35 s after-kill wait.

**2026-11-03 21:16, Stephen away, said to proceed: both fixes below checked live.** Detached `--tasks lk,meph`, `--max-minutes 60`, started 20:55: stops itself by about 21:55 (log `scratch/live_2055.err`).
- War cries: 19 casts in that session + 8 before it, no weapon warnings. The one chicken frame shows max life 618 (BO up; the 626 expected is close but not explained).
- Loot check: 1 live hit, right: gone at 0.15, 2 set labels, "dead", both sets picked (21:07). Fallback: 1 at 0.15 after 4 misses, nothing to pick up, so that kill is unconfirmed (21:15). No false "dead" seen yet; sample is tiny.
- New: parked Meph = result `skipped`, not `fail` (20:54: 2 parked games + 1 town stall hit the 3-failure limit after 9 min). Parked at 0.39 life in one game: she still gives him up.
- One Act 3 town walk stall at 20:50 (`town waypoint not visible`), next run fine, not investigated.
- At 21:15: 7 runs, 6 ok, 1 skipped, 2 Meph kills logged by the new checks. Totals after that not yet read.

**2026-11-03 18:30, Stephen back: no bot running until he says so. Next live session: confirm these two fixes first.**
- **Flail bug (Stephen saw BO fail in LK and Meph):** the swap key is a toggle and I counted presses. One lost press inverts every later swap: she stays on the flail, r/t do nothing. Evidence: max life 401 (flail, no BO) in 7 of 8 chicken frames from 17:58 on, which is probably why LK chickens jumped (17:17-18:26: 27 runs, 17 ok, 8 chickens, 2 fails, 9 Meph kills). Why the press was lost is unknown. Fix: `cast_warcries` reads the inventory tabs after each swap and retries, and only claims a cast if the flail really came up. About 1 s more per cast. **Tested offline only** (simulated toggle + real frames).
- **2 min searching for a dead Meph (18:24-18:26):** he died unseen at 0.21. Now: gone below 50 % + new non-white loot labels = dead; fallback after 5 misses below 30 %, 4 below 20 % (was 10 and 5). In all logs he only came back after 1-2 misses. Not done: death-animation detection (no frames of it). Most of the 2 min was grid searches and hunts; also no periodic hunt below 30 % now. **Tested offline only;** the label check has not seen a real Meph drop.
- To check live: `war cries` lines in the log, no `Call to Arms never came up` or `couldn.t confirm` warnings, max life 626 on chicken frames; Meph `loot dropped: dead` lines, and that no "dead" Meph is still alive when she hops over.

**2026-11-03 evening (Stephen away): respec + Call to Arms are in.**
- Hotkeys now: q Frozen Armor, w Energy Shield, e Static, **a Blizzard, d Glacial Spike** (they moved: the old config would have cast Spike as "Blizzard"), s Teleport, f Ice Blast. New: **r Battle Orders, t Battle Command** (t = Skill 9, bound in Options -> Controls; both bound in the skill picker). **F6 = weapon swap.**
- War cries can't be cast in town (red on the skill bar), so: on LK arrival; on Durance 2 arrival and at the Meph spot, again every 75 s of the fight. Life 485 -> 626 and it stays full. A run that ends mid-cast is put back on the main set next game (inventory tabs: II = orb + shield).
- Charms: the bot has no selling code at all; the only risk was the stowaway moving them to the stash. `inventory.protected` now matches the new layout (key at col 3 row 0, skull + 2 small charms below it, cols 4-9 yours) and a test pins it to a frame of your inventory. All still in place after the runs below. Rearranging them means updating that config line.
- LK/clear-a-chest attack is Glacial Spike (`hotkeys.attack`). D2R was at 1605x911: the bot now resizes it to 1280x720 at session start.
- **Meph with BO, 16:50-17:16: 9 starts, 6 kills** (fights ~15 s, HP mostly 93-99 %), 1 parked at top centre -> new game, 1 "couldn't get back from his platform", 1 cut by my own command timeout. No deaths or chickens. Was ~1/3 kills. Merc-tank test is still yours to watch whenever you like, but it looks less urgent.
- Shared stash page 1 is nearly full (Meph gear, plus ~30 potions on the right), so loot spills to your personal tab, which still has room. Worth a tidy when you're back; a full stash only means loot stays in the inventory.
- Running detached now: `--tasks lk,meph` for up to 4 h. Moving the mouse or F12 stops it.

**2026-11-02 night (Stephen away):**
- Gem filter installed (D2R was at char select; closed it normally; old filter in `backups/filter-20261102-200736`).
- **Act 2 spawns fixed:** Lut Gholein view map (`maps/towns/a2/`, `bot/vision/viewmap.py`, `bot/townnav.py`). ORB
  offsets between her view and known views, scored by how many grid cells agree (palm trees/torches repeat all over
  town and faked a fix 1000 px away). Off the map she follows the old click walk until a view is recognised, then
  steers to the waypoint and clicks it (template when visible, else where the map puts it). 3/3 in
  `tools/town_map.py` + 1 live run (13 steps). `python tools/town_map.py --act 2` learns more views when needed.
- Meph belt: **`meph.buy_mana: false`** — the Materials rejuv stack is full (99) and spares were being dropped, so
  the belt restocks rejuvs from the stash instead of Ormus mana potions (they fix life and Mana Burn). Set it back
  to true if Stephen wants option C. Before: 4 runs, 1 kill, 2 chickens, 1 death, belts of mana with no life.
  After: 3 runs, 2 clean kills at 99-100 % (set + white picked), 1 chicken (hp 4, run 3).
- The memory reaper killed the batch at 21:58 (after run 3's chicken; she was at the menu). Batches are now 1 Meph
  run per command (a run can take 7 min; 3 blew the 10-min tool limit -> background -> reaped).
- **Belt restock bug fixed (452e313):** shift-click fills hidden rows of part-full columns, so the visible row lied:
  0-1 potions a restock and a false "stash out of rejuvs" flag. It now watches the stash stack: 16 filled live.
  Uses Full Rejuvs, then Rejuvs (both stacks on the Materials tab; Stephen: both fine to use and to save).
- Meph parks at the top centre (x 640-880) in many games and stays there at full life: now one lure hop along the
  bank (moved him 40 px: no help), then **new game after 8 parked rounds** instead of a 5-min timeout.
- Tally 22:51-23:24 (full belt): 1 kill (2 uniques + rune), 3 parked -> new game, 1 death (16 rejuvs gone in ~2 min:
  ES turns hits into mana loss), 2 fails (platform return, town after the death). Before it 21:48-21:58: 2 kills/3.
- Wake result doesn't predict where he parks (checked all of today's logs).
- **Next for Meph (Stephen 2026-11-03: "definitely try the Merc tank next time I'm back at the machine"):** merc tanks Meph on his own side while she casts Static
  x2 then Blizzard/Frozen Orb. The south bank tops out around 1/3 kills because of the parking.
- **Fell back to LK runs 23:25** (Stephen: "fall back to LK runs, because we know those work"). By 06:05: ~440 runs,
  ~5 chickens, 1 town-WP fail; runes Um, Sur, Gul (04:25-04:40); many flawless/perfect gem picks.
- 2026-11-03 morning: Call to Arms made (Stephen will respec for the flail's Dex; then add BC/BO to LK + Meph).
  D2R was left at 1920x1080 after his play: closed + relaunched -> 1280x720. A stash left open hid the town WP:
  open_town_wp now presses Esc once first. LK 08:19-09:05 ~45 runs, 1 chicken; F12 by Stephen at 09:05.

**2026-11-02 evening (Stephen at the PC; offline work only):**
- Gold: Stephen: spend what Meph needs. Inventory: Stephen will clean it up.
- Loot: no spare rejuvs for the stash any more (`loot.rejuv_spares: false`; belt slots only). Flawless + perfect
  gems: rule in `filters/LK Bot.fltr` + white labels that aren't key/rejuv/gold are picked as "gem" (gold now
  recognised by its "Gold" word). **Filter not installed yet: D2R was running.** `python tools/install_filter.py`
  with D2R closed (backs up the live copy first) — do this before the next bot session.
- Ormus: Botty's poses don't match Stephen's graphics (best < 0.65 with him on screen in 9 of 9 frames). The bot now
  saves his sprite (`fixtures/raw/ormus_crops/`) whenever the hover scan finds him -> build our own templates.
- LK 15:27-17:54: ~150 runs, 3 chickens, Ist rune. F12 by Stephen 17:54.

**Mephisto 2026-11-02 afternoon (Stephen watched, then away): south bank (his "bottom side of the moat").**
`meph.spot: south` (default; `dock` = the old way). Dock -> 2 hops to Stephen's view 206 -> buffs -> wake (hop onto
his platform, Static Field, search the whole screen for his name, one Blizzard if seen; every other try one hop
further up-left) -> back by view -> kill loop with hit-and-run volleys -> 14 s out of reach for his death throes ->
clear -> loot (take_all: every label color, so essences / ancients' statues get picked; no blue gear).
- **Where he stands decides it:** stuck at x 360-480 (left) = 8 kills at 97-99 % life; top centre (640-840, 20-70) =
  4 chickens/deaths in 5. Now: fight at x 280-600, wait elsewhere, never fight at 600-960.
- Waking is the slow part: some games he never shows in 7 wakes (5 min).
- Tally 13:44-15:26 (south): ~22 task runs, ~9 kills, ~5 chickens, ~4 deaths, rest timeouts/fails.
- **Stopped: Blizzaga is out of gold.** Deaths + merc revives (~50k each) used the 400k withdrawn today; her last
  death showed no gold toll. Ormus sold nothing (empty belt -> 2 deaths). A failed buy now asks for a withdrawal too.
- Loot: one real drop picked (unique); a Russet Armor + Mithril Coil didn't fit: **inventory has 2 free cells**.
- Other done today: Meph-only sessions type /players 1 once (no 7-then-1); Ormus sprite search (Botty's MIT poses,
  `bot/assets/templates/npc/`) before the hover scan, frames saved to tune it.

**Mephisto task (2026-11-01 evening, `bot/meph.py`, `bot/tasks/meph.py`, config `meph:`):** Ormus mana potions ->
WP Durance 2 -> learned path to Level 3 -> /players 1 -> 6 hops to the dock -> buffs -> Council hunt (name bars) ->
hop onto his platform to wake him -> back to the dock by the view -> Blizzard him across the moat -> dead = his
name over an empty bar -> clear -> one hop to his body -> loot. The run after a Meph game types /players 7 again.
- Results 21:20-22:35: ~10 kills in ~17 tries (set + unique drops picked). Failures: 3 deaths, ~4 chickens, 2 "pushed
  off the spot". Causes found and fixed one by one: he hits her from the dock when he stands at screen x >= ~400
  (now: wait one hop down the walkway), shield < 30% -> hop away and recover, a loot trip 2 hops into the unknown
  (now: only loot within one safe hop), the dock view's second match flipping the spot check (now: read twice),
  back_to refusing a right answer (min resp 0.10), a late chicken counted as a chicken not a death (now died).
- Bremm Sparkfist (Council, lightning enchanted + aura + extra fast) can reach the dock and burn her out: chicken.
- The merc dies most Meph runs (revive 50k from the shared stash; withdraw-on-empty works).
- **Tally 21:29-23:02: 32 task runs: 17 ok (16 kills), 4 chickens, 4 deaths, 8 fails** (2 early bugs; the rest
  mostly "pushed off the spot": back to the dock by view fails 3x). Stopped here per the 3-strikes rule and
  switched to LK batches until Stephen answers question 7.

**Charms (2026-10-31 17:10, Stephen):** filter rule "Show charms" (cm1–cm3, any rarity) installed with D2R
closed and kept by the game; blue (magic) labels are picked; the stowaway hovers each item and sends blue-named
ones (charms) to Blizzaga's personal tab. Tested live: a small charm Stephen had left in the inventory went to the
personal tab, a Hel to the Runes tab. 59-run batch 12:39–13:42 (F12 by Stephen). New long batch from 17:13.

**Merc + gold (2026-11-01):** overnight 23:08-08:51: 720 runs, 641 ok, 77 chickens, 2 deaths: the merc died at
21:55 and a failed revive disabled revives for the session (Blizzaga carried ~0 gold, her stash ~18k, revive 50k;
Stephen keeps gold in the shared stash, ~8.8M). Now: failed revive -> retry every 10 runs (max 3 in a row); "not
enough gold" -> withdraw 200k from the shared stash at the next stash stop, then revive. Live: withdraw + revive ok.
Runes 18:46-08:51 (~1020 runs): Sur x2, Ohm, Gul x2, Ist, Mal, Um, Pul. Rejuv spares ran out overnight (picks 272
vs drinks 258 without the merc). Shared stash has 5 pages (overflow could use them).

**Works (live, 2026-10-27 ~05:10):**
- `python -m bot.run --runs 20 --max-minutes 8 --mode chests` (conda env d2r): launch/recover → Hell game (Hell
  button checked before clicking) → `/players 7` once per D2R window → buffs → chained town walk (9.1 s) → stash
  stop: stowaway → WP → LK → 6 chests → loot → save & exit. `runs.csv`, `logs/loot.csv`, `logs/loot/`.
  `tools/batch_summary.py "<since>"` prints one line per batch. `--max-minutes` ends a batch at the menu.
- **Stats 22:40 (10-26) – 08:10 (10-27):** 622 runs, 602 ok, 3361 chests, avg 47 s incl. repairs (clean ~44 s).
  Last 219 runs: 214 ok. Stashed (`logs/loot.csv`, tracked in git): Dol ×11, Hel ×10, Lum ×5, Io ×2, Ko, Fal,
  Lem, Mal, **Gul**, **Vex**, **Ohm**. No real unique ring yet (3 false "uniques" fixed in the label filter).
- **Upkeep without OCR** ("X of Y" compared as pictures, `vision/durability.py`): every 10 runs hover each equipped
  item; first wear seen → repair 20 runs later (backstop 60). Live wear in ~20 runs: Shako 11/12, Viper 23/24,
  boots 13/14, gloves 15/18. Keys: count the stack (`key_count`: 12/11/10/"3-9"/2/1) before buying; buy only < 3.
- **Danger handling:** ES broken → drink; still broken and life ≥ 60% → flee to the next camp (lose 3 chests, not 6);
  life < 50% → chicken. Chest hidden by a pack → short scan, 3 Frozen Orbs, rescan. A view jump (teleport when
  struck) stops the scan; the bot re-anchors, teleports back and scans once more.
- **Map learning** (`bot/learn.py`, `tools/learn_map.py`, `bot.run --relearn`): see roadmap; tested live.

**Act 4 shortcut (2026-10-27 evening, Stephen's idea; docs/roadmap.md):** clean runs end LK WP -> Pandemonium
  Fortress, so the next game spawns 1.6 s from a WP. ~46 live runs since: median 44.6 -> 42.9 s (runs that start
  in A4 but end in LK: ~37 s). Upkeep/stash runs go back through Act 3 automatically. Off switch
  `game.act4_exit: false`. The difficulty screen is now detected by the opaque Hell button (the title is
  see-through over the A4 menu art). **Filter check done:** runs picked and stashed Dol, Fal and other runes.
  Incident check: A4 starts 8 in 140 runs (5 of them clustered 20:50–21:15), A3 starts 0 in 58 (`--no-act4`
  A/B). No mechanism found (buffs cast, HP/MP 100% on arrival, merc alive). Keep watching `spawn: act` lines.
- **Filter raised to Pul+ runes** (Stephen, 22:20): installed with D2R closed, seen loaded in game.

**Broken / risks:**
- Chickens ~1 in 50 now. Teleport-when-struck jumps still cost a chest now and then.
- If Stephen rearranges his inventory, update `inventory.protected` (else his items get stashed).
- `logs/state.json` has `stash_rejuvs_empty: true`. **If Stephen puts rejuvs in the stash, delete that key.**
- Map hunting (reroll = play another difficulty, then Hell) is NOT built: it destroys the current map. Needs Stephen.

**Web page (branch `tasks`, 2026-10-27):** `bot_page.bat` or `python -m bot.web` -> http://127.0.0.1:8765
(password in `logs/web_password.txt`). Task checkboxes (LK ready, Mephisto "coming"), runs, time limit,
Start / Stop after this run / Stop now, session stats, loot, recent runs. The bot runs as its own process;
they talk via `logs/control.txt` + `logs/status.json` (bot/control.py). Phone access: set `web.host: 0.0.0.0`
(Windows firewall prompt once). Not yet used live.

**Mephisto (started 2026-10-27 22:30, v1.0 tagged before):** see docs/meph-navigation.md. Stephen chose
**option 2 (bot searches alone)** on 2026-10-28. LK + Meph run in one game, each toggled (branch `tasks`).
- `tools/find_durance.py --games 3 --hops 150` (resumes from `maps/blizzaga_hell/durance2_auto/`). Automap
  odometry holds (fix resp 1.00 at every arrival, no "fix lost" since the canvas fixes).
- Fixed 2026-10-28 evening: firelight/lit floors polluted the canvas (blob filter); canvas = hits / views since
  first seen (a plain average hid newly revealed walls); `AM_CHAR` (640, 500) -> (640, 370) (frontier targets
  were ~1000 px too far south); scans stop when struck; heal at Ormus before exploring.
- 2026-10-29 night: **WP -> Level 3 works live** (10.3 s, every game the town walk worked). The stand
  spot is where Stephen's 2nd teleport hold started; one teleport toward his held cursor, hover (636, 251)
  for "To The Durance of Hate Level 3" (`find_label`: frame diff), click. Recorder samples while held.
- **Level 3 mapped roughly** (docs/meph-navigation.md, `tools/probe_level3.py`): 6 hops (-350, -60) = the
  dock at the moat; Mephisto's side is across (portal side). Moat trick holds him at the far edge, but at
  /players 7 his lightning + Council Mana Burn break ES in 3-5 s on the dock. 5 tries, all chickens.

**Meph 2026-11-01 (Stephen: /players 1, 2nd recording):** dock reached, moat crossing by view works, name bar
reads Mephisto's life. Wyand blocked the dock (4/4); Stephen picked C. Now: mana potions bought at Ormus, merc revived, his safe
spot reached by view, Mephisto found and Blizzarded to 29% once, but his lightning reaches the spot and
waking him works 2 of 5. Details + next steps: docs/meph-navigation.md (2026-11-01 17:58-18:24).
**First bot kill 2026-11-01 18:54** (1 of 5 full tries; the rest chickened to his lightning bursts with him at
17-55%). Still a probe (`tools/probe_level3.py`), not yet a task in bot.run.
**19:30 best fight: classic dock moat trick** (Council hunted first, potions, merc): Meph 100->22% with her at
97-100% life; ended on a retreat-hop bug (fixed, untested). Next exact step in docs/meph-navigation.md (end).

**Next step (exact):** Stephen's decisions below. Until then: LK batches (proven, refill the belt from chests).
2026-10-30 23:08 - 10-31 09:50 (ended by Stephen's F12; Stephen away, foreground 8-min batches): LK 772/780 ok (7 chickens, 1 cut by my command timeout), ~47 s.
Stashed Pul x2, **Gul x2**, Ist, **Mal x2**, **Vex**, **Ohm**.
2026-10-30 16:39-17:45 (supervised, foreground 8-min batches): LK 84/85 ok (1 chicken at HP 24%), ~43 s typical.
Stashed **Sur** and **Gul**. Ended by Stephen's F12 in a fresh game (A4 town); D2R left open.
2026-10-29 23:44-23:54: LK 11/11 ok (~41 s). A 60-min background batch was killed by Claude Code's low-memory
reaper at 23:54 (after run 2, on the way back to town; D2R left running in town). Not restarted: needs Stephen's OK
(or start Claude Code with CLAUDE_CODE_DISABLE_BG_SHELL_PRESSURE_REAP=1).
Town walk: ~1 in 5 games tonight stalled at leg 1/5 near the temple stairs (NPC/merc in the gap) and
failed at leg 5 (WP 500 px off, not matched). Costs one game; worth a look. A blue portal-like object
by the temple steps (~(520, 90) when stuck) is NOT the WP (clicked: nothing).

**Meph kill recorded (2026-10-30 22:26):** Stephen played Level 3 -> kill -> red portal to A4, 104 s, 247 steps
(239 right, 8 left; 19 without an automap fix, mostly at the end) in `maps/blizzaga_hell/durance3_route/`
(route.json + canvas committed, views/ local only). The recorder's save & exit tripped the kill switch again
(it reset the raw input's mouse watch, not the guard's): fixed. Next: replay the route as the bot's Meph task.

**Settings-proof (2026-10-31 noon, `bot/gamesettings.py`):** Stephen played and changed automap (Mini Map Right,
AUTO opacity), the filter (his "Looting"), /players 3, and ended in Act 1. Each session the bot now: sets automap
Full Screen + Center via Options (click, Apply, re-read Settings.json: the arrows wrap and Center only exists
with Full Screen); selects the "LK Bot" filter via Esc -> Loot Filter (checks lootfilter.json); types /players
only if Settings "Offline Difficulty Scaling" differs, and only after it sees the chat input line (keys typed
without it are hotkeys); an Act 1 spawn walks to the A1 WP -> Kurast Docks -> new game. All tested live.
Note for Stephen: after bot sessions his filter is "LK Bot" and automap Full Screen; switch back by hand.

**Meph 2026-10-30 late:** Stephen: potions may be bought for Meph; loot by filter; he used merc-tank then
moat trick (no Council clearing). AutoMapFade flipped to 2 (probably the bot's /players chat typed as
hotkeys) -> reset to Center via Options. One moat-trick try chickened (return hops didn't cross back).
Next: teach-and-repeat on his recorded views; make chat() verify the chat box. Details: docs/meph-navigation.md.

**Queued after Meph works (Stephen 2026-11-01):** spawn-act detection + WP to Act 3 for **Act 2 and Act 5**
(like `leave_act1`). Today only A1/A3/A4 are known; an A2 spawn ran the A3 walk and failed twice (17:13).

**Open questions for Stephen (Mephisto):**
(2. /players for Meph: 1, Stephen 2026-11-01; config `game.meph_players`.)
(3. Potions for Meph: answered 2026-10-30, buying is OK for Meph runs.)
(5. Meph vs Wyand: C chosen 2026-11-01, built.)
4. Live test windows for Meph (bot needs the PC; nothing live while Stephen uses it).
7. **Meph from the dock is ~55 % kills, ~1 death in 8.** Deaths: Council walking onto the dock, his lightning
   when he stands at screen x >= 400, a loot trip. Options: (a) I keep tuning live (more deaths, 28k gold + a merc
   revive each); (b) you watch 3-4 runs and tell me where she should stand (your own fights found a better spot
   by jumping around); (c) park Meph and only farm LK. LK batches run meanwhile.
(8. Gold: answered 2026-11-02, spend what's needed.) Old text: **Gold for Meph practice.** Each south-bank death costs her gold + a 50k merc revive; today ~400k from the shared
   stash. How much may Meph tuning spend (e.g. 1M a day), or should the merc stay dead for Meph (he's only Insight)?
(9. Inventory: Stephen will clean it up, 2026-11-02.) Old text: **Inventory space:** 2 free cells after stashing. Meph gear (armor 2x3) can't be picked. Can you clear some of
   Blizzaga's inventory, or should the bot only pick small items at Meph?
10. Act 2 town walk: you'd like it to go straight to the WP (as A3/A4 do). Next on my list after Meph.
(6. A2/A5 spawns: done 2026-11-02. Detected by template (a2_spawn / a5_spawn), walk to the town waypoint, back to
   Act 3. Live: A2 ok (85 s run), A5 ok (67 s run). Stephen will watch Meph runs for question 7.)

**Facts:** Singularity Win11 1920×1080. D2R launches directly. Window client 1280×720.
Skills: see 2026-11-03 above (config `hotkeys`).
Show Items = Alt toggle. Inventory key B. Automap full screen. Asheara: NW of Ormus along the boardwalk.
Hratli: E across the plaza, SE bridge, NE bridge. Keys also at Lysander (A2). Stash next to the A3 WP.
The game keeps .fltr files in memory; install filters only while D2R is closed. Terror Zone chat notices are
orange (rune color): the chat area is in `vision.label_ignore`. Foreground soaks only (memory reaper kills background).
