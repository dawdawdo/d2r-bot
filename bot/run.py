"""Bot entry point.

  python -m bot.run --runs 20          # M2: create game -> save & exit, N times
  python -m bot.run --runs 5 --mode lk # M3: ... -> town WP -> Lower Kurast -> save & exit

Backs up saves first, arms F12, logs to logs/, appends one row per run to runs.csv.
"""
from __future__ import annotations

import argparse
import csv
import logging
import os
import time

from .config import CHARACTER_ENV, ROOT, apply_profile, task_character
from .controller import BotError, Chicken, Controller, Died, GameSkipped, RunTimeout
from .learn import learn_map
from .lk import MapChanged, TerrorZone
from .tasks import catalog, get_tasks
from .io import open_backend
from .killswitch import KillSwitchTripped
from .lifecycle import create_game, ensure_main_menu, save_and_exit
from .session import start_session
from . import control, state, supplies
from .gamesettings import ensure_loot_filter, ensure_options, large_font_ok, players_setting
from .town import (ensure_main_weapons, leave_act1, leave_other_act, belt_needs_restock, count_keys, durability_ok, heal_at_ormus, merc_alive, needs_heal, recover_corpse,
                   repair_at_hratli, restart_in_act3, revive_merc, set_players, spawn_act, stowaway,
                   town_to_lower_kurast)
from .vision.screen import ScreenClassifier

log = logging.getLogger("bot.run")
RUNS_CSV = ROOT / "runs.csv"
MERC_RETRY_RUNS = 1   # after a failed revive, try again the next run: his Insight is her mana regen (Stephen
                      # 2026-11-08: "the merc is dead, so she's not getting any regen; that's why LK is failing")
MERC_MAX_FAILS = 3    # this many in a row (no gold?): wait MERC_PAUSE_RUNS, then start over
MERC_PAUSE_RUNS = 10
FIELDS = ["start", "duration_s", "result", "chests", "picked", "error", "task"]


def one_run(bot: Controller, cfg: dict, mode: str, repair: bool = False, buy_keys: bool = False,
            players: int | None = None, corpse: bool = True, stow: bool = False,
            check_durability: bool = False, tasks=()) -> dict:
    cols = [t.antidote_cols for t in tasks if getattr(t, "antidote_cols", None) is not None]
    if cols:  # before the town stop (Akara's restock), not at the task's enter (2026-12-01: the first stop missed it)
        bot.antidote_cols = max(cols)
    ensure_main_menu(bot)
    create_game(bot, cfg["game"]["difficulty"])
    if mode != "lifecycle":
        bot.wait_for("in_game", 10)
        if players and set_players(bot, players):
            bot.players_now = players
            state.save({**state.load(), "players_window": bot.game_window_id, "players_n": players})
        ensure_loot_filter(bot)  # Stephen may have picked his own filter while playing
        if corpse:  # only after a death (or at session start: the last session may have ended in one)
            recover_corpse(bot)
        ensure_main_weapons(bot)
        bot.act = spawn_act(bot) if mode == "chests" else 3
        if bot.act in (2, 3, 4, 5) and tasks and all(getattr(t, "a1_town", False) for t in tasks):
            from .town import act2_to_act1, act3_to_act1, act4_to_act1, act5_to_act1

            # Baal's games end in Act 5: the Rogue Encampment's stash and vendors, as Andariel's. Act 4: Stephen's own
            # game ended there (Smoked, 2026-11-27). Act 2: the Summoner's end in the Arcane Sanctuary (2026-12-01)
            # Act 3: an LK hour in place of a terrorized Andariel ended there (2026-12-02)
            {2: act2_to_act1, 3: act3_to_act1, 4: act4_to_act1, 5: act5_to_act1}[bot.act](bot)
            bot.act = 1
        flag = {1: "a1_start", 2: "a2_start"}.get(bot.act)  # the Pit's games end in Act 1, the tunnels' in Act 2
        a2 = bool(flag) and tasks and all(getattr(t, flag, False) for t in tasks)
        # Act 1 games (Andariel): stash and vendors in the Rogue Encampment, never Act 3 (Stephen 2026-11-23)
        a1_town = bot.act == 1 and bool(tasks) and all(getattr(t, "a1_town", False) for t in tasks)
        if a1_town:
            buy_keys = False  # only chest runs use keys
        elif a2 and a2_start_ok(bot, cfg, tasks, repair or buy_keys, flag):
            stow = False  # room enough: the stash waits for a game that starts in Act 3
        elif leave_other_act(bot, bot.act):  # Stephen's own game ended in Act 1 or 2 (or the tunnels' did)
            bot.act = spawn_act(bot)
            stow = stow or bool(a2)  # skipped stashes add up: the Act 3 game must empty the inventory
        log.info("spawn: act %d, HP %.0f%% MP %.0f%%", bot.act, bot.hp or 0, bot.mp or 0)
        if not bot.merc_revive:
            bot.merc_wait = getattr(bot, "merc_wait", 0) - 1
            bot.merc_revive = bot.merc_wait <= 0
            if bot.merc_revive and getattr(bot, "merc_fails", 0) >= MERC_MAX_FAILS:
                bot.merc_fails = 0  # the pause is over: a fresh set of tries
        if mode == "chests" and not a1_town and bot.merc_revive and not merc_alive(bot):
            gold, need = supplies.gold_total(cfg), cfg["town"].get("merc_revive_gold", 50000)
            if gold is not None and gold < need:  # the walk to Asheara would fail: look again next run (LK picks gold)
                log.info("merc is dead; %dk gold, a revive costs %dk: no Asheara yet", gold // 1000, need // 1000)
                bot.merc_revive, bot.merc_wait = False, 1
        if bot.act == 4 and stow:  # extra key stacks can be dropped here; loot for the stash can't
            stow = stowaway(bot, stash=False) is None
        if bot.act == 4 and (stow or repair or buy_keys or needs_heal(bot) or belt_needs_restock(bot)
                             or (bot.merc_revive and not merc_alive(bot)) or state.load().get("gold_needed")):
            restart_in_act3(bot)  # stash and vendors are all in Act 3
            bot.act = 3
        if mode == "chests" and not a1_town and bot.merc_revive and not merc_alive(bot):
            log.info("merc is dead -> Asheara")
            if revive_merc(bot):
                bot.merc_fails = 0
            else:  # not found / no gold: retry after MERC_RETRY_RUNS (2026-11-01 one miss at 21:55 left her
                # without a merc all night: chickens 1% -> 11%, 2 deaths); give up after MERC_MAX_FAILS in a row
                bot.merc_fails = getattr(bot, "merc_fails", 0) + 1
                if state.load().get("stash_gold_empty"):  # no gold: the pause now, not after two more walks
                    bot.merc_fails = max(bot.merc_fails, MERC_MAX_FAILS)
                bot.merc_revive = False
                bot.merc_wait = MERC_PAUSE_RUNS if bot.merc_fails >= MERC_MAX_FAILS else MERC_RETRY_RUNS
            save_and_exit(bot)
            create_game(bot, cfg["game"]["difficulty"])
            bot.wait_for("in_game", 10)
        if check_durability and not repair:
            st = state.load()
            if not durability_ok(bot):  # first wear seen: ~1 point per 10 runs, the Shako has 12
                st["repair_due"] = cfg["town"]["repair_after_wear"]
                log.info("wear seen; repairing in %d runs", st["repair_due"])
            state.save({**st, "runs_since_dur_check": 0})
        if buy_keys:
            n = count_keys(bot)
            if n is not None and n >= 3:  # 3 = "3 to 9": count it as 6
                bot.keys_left, buy_keys = (n if n >= 10 else 6), False
                log.info("keys: at least %d in the inventory (estimate was low); not buying", n)
        repair = repair or buy_keys  # same vendor
        if a1_town:
            from .a1town import town_stop
            from .town import free_cells

            need = min(getattr(t, "min_free", A2_MIN_FREE) for t in tasks)
            n = free_cells(bot)
            log.info("Act 1 spawn: %d free inventory cells%s", n, f" (< {need}: stash)" if n < need else
                     " (a unique/set to stash)" if getattr(bot, "stash_now", False) else "")
            # only a near-full inventory sends her to the stash: the loop's periodic stow is for the Act 3 route, which
            # passes the stash anyway (2026-11-23 09:48: a walk and a fresh game for 0 items)
            fails0 = getattr(bot, "merc_fails", 0)
            stash_now = n < need or getattr(bot, "stash_now", False)
            bot.stash_now = False
            if town_stop(bot, cfg, repair=repair, stow=stash_now):
                save_and_exit(bot)  # the stops end far from the waypoint
                create_game(bot, cfg["game"]["difficulty"])
                bot.wait_for("in_game", 10)
            stow = False
            if (any(getattr(t, "needs_merc", False) for t in tasks) and getattr(bot, "merc_fails", 0) > fails0
                    and not merc_alive(bot)):
                # her poison is all on Blizzaga without him (2026-11-23 12:07: chicken at 23 % after Kashya was
                # missed): no fight this run; the next one tries the revive again
                bot.merc_revive, bot.merc_wait = True, 0
                raise BotError("merc dead and not revived: no Andariel without him")
        elif needs_heal(bot) or repair:  # town detours end far from the WP -> fresh game after
            from .town import heal_with_belt

            vendor = getattr(bot, "keep_vendor_potions", False) or any(getattr(t, "vendor_potions", False) for t in tasks)
            if (bot.hp is not None and bot.hp < cfg["town"]["heal_below_pct"]
                    and vendor and heal_with_belt(bot, cfg["town"]["heal_below_pct"])):
                log.info("healed with belt potions (HP %.0f%%)", bot.hp)
            if bot.hp is not None and bot.hp < cfg["town"]["heal_below_pct"]:
                log.info("HP %.0f%% at spawn -> heal at Ormus", bot.hp)
                if not heal_at_ormus(bot):  # he wanders: once more from a fresh spawn (2026-11-02 10:02: a miss
                    log.info("Ormus missed; again in a fresh game")  # sent her to LK at 33%: instant chicken)
                    save_and_exit(bot)
                    create_game(bot, cfg["game"]["difficulty"])
                    bot.wait_for("in_game", 10)
                    if not heal_at_ormus(bot):
                        raise BotError(f"not healed (HP {bot.hp:.0f}%): Ormus not found twice")
                if repair:  # Ormus is on the way to Hratli but the route starts at spawn
                    save_and_exit(bot)
                    create_game(bot, cfg["game"]["difficulty"])
            if repair:
                st = {k: v for k, v in state.load().items() if k != "repair_due"}
                state.save({**st, "runs_since_repair": 0, "runs_since_dur_check": 0})
                repair_at_hratli(bot, keys=buy_keys)  # buy_keys sets keys_left from the stack it reads
            save_and_exit(bot)
            create_game(bot, cfg["game"]["difficulty"])
    bot._labels_known = False
    stats: dict = {}
    try:
        if mode == "lk":  # M3 check: town -> Lower Kurast only
            town_to_lower_kurast(bot)
        if mode == "chests":
            stats = run_tasks(bot, tasks, stow)
        if mode == "lifecycle":
            bot.kill.sleep(1.0)
    finally:
        bot.deadline = None
        if bot.state != "main_menu":
            save_and_exit(bot)
    return stats


BASELINE_GAP_S = 900  # a session starting this soon after the last one ended: Stephen didn't play in between


def inventory_baseline(cfg: dict, items: list) -> list | None:
    """The inventory as Stephen last left it: the session-start inventory after a gap (he may have played), carried
    over while sessions follow each other within BASELINE_GAP_S (only the bot played). Items not in it are the bot's
    own pickups: 2026-11-23 a night of restarts protected each session's loot (gems, essences, a Manald Heal), the
    stowaway left it all, the inventory filled and two unique pickups failed. None = protect everything (no record)."""
    import time

    from . import state

    st = state.load()
    gap = time.time() - float(st.get("session_ended_at") or 0)
    base = st.get("inventory_baseline")
    # 2026-11-29 (Stephen: "I've moved a lot of things around"): a short gap alone isn't proof only the bot played.
    # Carry the baseline only if the inventory is exactly as the last bot session left it in the save; any
    # difference (he played, even for 5 minutes; a probe tool's game; an unreadable save) -> protect everything.
    end = st.get("inventory_at_end")
    if end is not None:  # potions come and go and are never his (protect_own_items)
        end = [i for i in end if i[0] not in POTION_CODES]
    touched = end is None or sorted(map(tuple, end)) != sorted(map(tuple, items))
    if base is None or gap > BASELINE_GAP_S or touched:
        state.save({**st, "inventory_baseline": [list(i) for i in items]})
        log.info("inventory baseline: this session's start (last session ended %.0f min ago%s)", gap / 60,
                 ", inventory changed since" if touched and gap <= BASELINE_GAP_S else "")
        return None
    return [tuple(i) for i in base]


def inventory_now(cfg: dict) -> list | None:
    """Her inventory [[code, col, row], ...] from the live save (as the last save & exit wrote it); None if unreadable."""
    from .charms import read_save
    from .mf import inventory_items

    try:
        return [list(i) for i in inventory_items(read_save(cfg))]
    except Exception as e:  # noqa: BLE001  never let this stop a session ending
        log.warning("inventory at session end not read: %s", e)
        return None


POTION_CODES = {f"{k}{n}" for k in ("hp", "mp") for n in range(1, 6)} | {"rvs", "rvl", "yps", "vps", "wms"}


def protect_own_items(cfg: dict, items: list) -> None:
    """Protect exactly what the session-start save's inventory holds of Stephen's (all but her working key stack):
    he rearranges when he plays (2026-11-21). `inventory.protected` cells that hold nothing of his are freed, since the
    game drops loot into them where the stowaway can't see it (2026-11-27: col 0 kept for Gheed's since 11-23 held a
    grand charm, and two empty cells among his charms a Hel rune and a sapphire). Logged so he can see what the session
    protects. Items that weren't there when he last played (inventory_baseline) are the bot's loot: the stowaway's."""
    from . import state
    from .mf import session_rects
    from .vision.inventory import protected_cells

    prot = cfg["inventory"]["protected"]
    cells = protected_cells(prot)
    # potions are never his (2026-12-01, Stephen: "use or ditch those ... this seems to happen every time"): old belt
    # potions a corpse pickup put in the inventory, or leftover buys, were protected at the next session start and then
    # never drunk or stashed (16 in her inventory). Unprotected, the Akara restock moves them into the belt and the
    # stash stop drinks healing / mana / antidotes and stashes rejuvs (Materials tab).
    items = [i for i in items if i[0] not in POTION_CODES]
    base = inventory_baseline(cfg, items)
    if base is not None:
        loot = [i for i in items if tuple(i) not in set(base)]
        if loot:
            log.info("inventory: bot loot since Stephen last played, left to the stowaway: %s", loot)
        items = [i for i in items if tuple(i) in set(base)]
    rects = session_rects(items, state.load().get("key_cell"))
    added = [r for r in rects if not protected_cells([r]) <= cells]
    if added:
        names = {(c, r): code for code, c, r in items}
        log.warning("inventory: protecting items outside inventory.protected this session (from the save): %s",
                    [(names.get((r[0], r[1]), "?"), *r) for r in added])
    idle = sorted(cells - protected_cells(rects))
    if idle:
        log.info("inventory: %d protected cell(s) hold nothing of Stephen's in the save; the stowaway sees them: %s",
                 len(idle), idle)
    prot[:] = rects
    # what the stowaway checks every stop (town.check_own_items); keys get used and move
    cfg["inventory"]["own_items"] = [[code, c, r] for code, c, r in items if code != "key"]


A2_MIN_FREE = 12  # inventory cells to skip the stash: two Archon Plates (2x3 each)


def a2_start_ok(bot: Controller, cfg: dict, tasks, vendor: bool, flag: str = "a2_start") -> bool:
    """Spawned in Lut Gholein: can the game go straight to its tasks from the Act 2 waypoint? Only tasks that start
    there (Task.a2_start: the tunnels), and only with no Act 3 business: room in the inventory, merc up, no heal,
    vendor or gold trip due."""
    from .town import free_cells

    if not tasks or not all(getattr(t, flag, False) for t in tasks) or vendor:
        return False
    if state.load().get("gold_needed") or needs_heal(bot) or not merc_alive(bot):
        return False
    from .tasks.tunnels import empty_columns

    if empty_columns(bot) >= 2:  # half the belt gone: Act 3 for healing potions at Ormus (bot/tasks/tunnels.py)
        log.info("Act 2 spawn: %d empty belt columns -> Act 3 for potions", empty_columns(bot))
        return False
    n = free_cells(bot)
    need = min(getattr(t, "min_free", A2_MIN_FREE) for t in tasks)  # Andariel: small loot, 6 (2026-11-23: with
    ok = n >= need                                                # Gheed's in, 10-11 < 12 sent every run via the stash)
    log.info("Act %s spawn: %d free inventory cells -> %s", flag[1], n, "straight to the task" if ok else "Act 3 first (stash)")
    return ok


def run_tasks(bot: Controller, tasks, stow: bool) -> dict:
    """The game's tasks in order (bot/tasks): the first from town, each next one from the waypoint the
    previous one ended at. Stats are summed; a failed hand-off skips the rest of the game."""
    stats: dict = {"chests": 0, "picked": []}
    for k, task in enumerate(tasks):
        if k and not stats.get("chained"):
            log.info("no hand-off to %s; ending the game", task.name)
            break
        stats.pop("chained", None)
        task.enter(bot, stow=stow, chained=k > 0)
        s = task.farm(bot)
        stats["chests"] += s.get("chests", 0)
        stats["picked"] += s.get("picked", [])
        stats.update({key: v for key, v in s.items() if key not in ("chests", "picked")})
    return stats


def _upgrade_header() -> None:
    """runs.csv predates some columns: rewrite its header line to FIELDS (rows only ever gain columns)."""
    if not RUNS_CSV.exists():
        return
    lines = RUNS_CSV.read_text().splitlines(True)
    if lines and lines[0].strip() != ",".join(FIELDS):
        lines[0] = ",".join(FIELDS) + "\n"
        RUNS_CSV.write_text("".join(lines))


def runes_only(cfg: dict) -> bool:
    """Full stash: what's picked now can't be stored and would crowd runes out of the inventory (only ~13 free
    cells). Runes still go to their own tab. True if this changed anything."""
    loot = cfg["loot"]
    if loot["pick"] == ["rune"] and not loot.get("pick_white_other"):
        return False
    loot["pick"], loot["pick_white_other"] = ["rune"], False
    return True


def leave_game_after_trip(bot: Controller, kill) -> None:
    """Save & exit after a mouse trip, with the moved-cursor check off. F12 during this still stops it."""
    reason = kill.reason
    kill.rearm()
    bot.input.check_user = False
    try:
        if bot.observe() in ("in_game", "esc_menu", "loading"):
            log.info("mouse trip: saving & exiting so she isn't left in the game")
            ensure_main_menu(bot)
            log.info("mouse trip: back at the main menu")
            if getattr(bot, "died_on_exit", False):
                state.save({**state.load(), "corpse": True})
    except KillSwitchTripped:
        log.warning("F12 during the mouse-trip exit: leaving the game as it is")
        return
    except Exception as ex:  # noqa: BLE001 - best effort; the trip is still the reason we stop
        log.error("mouse trip: save & exit failed: %s", ex)
        state.save({**state.load(), "corpse": True})  # she may die where she stands: look next session
    finally:
        bot.input.check_user = True
    if not kill.tripped:
        kill.trip(reason, kind="mouse")  # stay tripped so nothing else sends input


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--max-fail-streak", type=int, default=3)
    ap.add_argument("--mode", choices=["lifecycle", "lk", "chests"], default="lifecycle",
                    help="lifecycle = M2 create/exit; lk = M3 town -> Lower Kurast; "
                         "chests = M4/M5 full run (route, chests, loot)")
    ap.add_argument("--pick", help="override loot.pick, e.g. rune,unique,white (testing)")
    ap.add_argument("--route", help="override game.route (maps/<route>/route.yaml)")
    ap.add_argument("--task", "--tasks", dest="tasks", default="lk",
                    help="farming tasks for --mode chests, comma-separated: all of them in each game, in "
                         "catalog order (bot/tasks)")
    ap.add_argument("--relearn", action="store_true",
                    help="on a map change (2 fingerprint misses in a row): learn the new map, then go on")
    ap.add_argument("--max-minutes", type=float, help="don't start a run after this long (ends at the menu)")
    ap.add_argument("--relearn-games", type=int, default=15, help="exploration games when relearning")
    ap.add_argument("--no-act4", action="store_true", help="end every run in LK (new games start in Act 3)")
    ap.add_argument("--stash-full-ok", action="store_true",
                    help="a full stash doesn't end the session: pick up only runes from then on (they have their own tab)")
    args = ap.parse_args()

    session = start_session()
    cfg = session.cfg
    # one character per session: the tasks' (baal = Smoked), with his config profile and his own logs/state_<name>.json
    char = task_character(cfg, args.tasks.split(",")) if args.mode == "chests" else cfg["game"]["character"]
    apply_profile(cfg, char)
    os.environ[CHARACTER_ENV] = char  # later load_config() calls in this process play the same character
    state.use(char, cfg["game"]["default_character"])
    other_char = char != cfg["game"]["default_character"]
    if other_char:
        log.info("character: %s (config profiles.%s, route %s)", char, char, cfg["game"]["route"])
    if args.no_act4:
        cfg["game"]["act4_exit"] = False
    if args.pick:
        cfg["loot"]["pick"] = args.pick.split(",")
    if state.load().get("route"):  # a map learned after a map change (see --relearn)
        cfg["game"]["route"] = state.load()["route"]
    if args.route:
        cfg["game"]["route"] = args.route
    log.info("route: %s", cfg["game"]["route"])
    tasks = get_tasks(args.tasks.split(","), cfg) if args.mode == "chests" else []
    if tasks:  # a task without its route (the Pit while it's being built) would fail every run: LK instead, said once
        not_ready = [t.name for t in tasks if not t.ready(cfg)]
        if not_ready:
            log.warning("task(s) %s not ready yet (no route): running the rest, or LK", ", ".join(not_ready))
            tasks = [t for t in tasks if t.name not in not_ready]
            if not tasks and other_char:  # LK is Blizzaga's route: nothing this character can run
                session.kill.trip(f"{', '.join(not_ready)} not ready and {char} has no LK route")
                session.kill.check()
            tasks = tasks or get_tasks(["lk"], cfg)
    log.info("tasks: %s", ", ".join(t.name for t in tasks) or "-")
    from . import mf

    mf_info = mf.read(cfg)
    if mf_info:
        log.info("magic find: %d%% (%s)", mf_info["mf"], ", ".join(f"{c} {m}" for c, m in mf_info["parts"]) or "none")
    if mf_info and mf_info.get("inv"):
        protect_own_items(cfg, mf_info.pop("inv"))
    from . import bases

    bases.report(cfg)  # "new base: ..." for every armor / weapon base since the last backup (logs/bases.csv)
    tasks, mf_low = mf.gate(tasks, mf_info, cfg)
    if mf_low:
        mins = cfg["mf"]["min"]
        log.warning("magic find %d%% is below %s: running LK instead until the MF gear is on", mf_info["mf"],
                    ", ".join(f"{n}'s {mins[n]}%" for n in mf_low))
        if not any(t.name == "lk" for t in tasks) and not other_char:
            tasks = get_tasks(["lk"], cfg) + tasks
        log.info("tasks: %s", ", ".join(t.name for t in tasks))
    control.set_sticky(mf=mf_info and {**mf_info, "low": mf_low,
                                       "min": {n: cfg["mf"]["min"][n] for n in mf_low}})
    lk_ready = not other_char and any(t["name"] == "lk" and t["ready"] for t in catalog(cfg))
    has_boss = any(t.needs_rejuvs for t in tasks)  # Meph; the tunnels run even with a dry stash (Stephen's priority, 2026-11-13)
    refill_tasks = get_tasks(["lk"], cfg) if has_boss and lk_ready else []
    # no gold for the merc (shared stash empty): LK until there is, then the task again (Stephen: LK when stuck)
    gold_tasks = get_tasks(["lk"], cfg) if lk_ready and any(getattr(t, "needs_merc", False) for t in tasks) else []
    # Stephen 2026-12-02: "Let's go back to andariel, falling back to LK": a terrorized hour runs LK instead of waiting
    terror_tasks = get_tasks(["lk"], cfg) if lk_ready and not any(t.name == "lk" for t in tasks) else []
    terror_until = 0.0
    supplies.new_session(cfg)
    backend = open_backend(cfg["game"]["window_title"], launch_exe=cfg["game"]["exe"])
    bot = Controller(backend.window, backend.capture, backend.input,
                     ScreenClassifier.from_config(cfg["vision"]["states"]), session.kill, cfg)
    bot.stash_now = True  # the last session may have left a unique in the inventory (Act 1 town: one stash trip)
    rec_cfg = cfg.get("recording") or {}
    if rec_cfg.get("enabled", True):
        from .recorder import Recorders

        bot.recorder = Recorders(ROOT / "fixtures" / "raw", rec_cfg)
    from .lifecycle import windowed

    if not windowed(backend.window, backend.input, cfg["game"]["resolution"]):  # Stephen resizes it when he plays
        log.warning("window size is not %s", cfg["game"]["resolution"])
    backend.window.focus()
    bot.keys_left = state.load().get("keys_left")  # estimate; None = unknown -> buy on the first run
    log.info("keys left (estimate): %s", bot.keys_left)
    bot.merc_revive = True
    # /players holds until D2R exits, and soaks run as many short sessions on one D2R: once per D2R window.
    bot.game_window_id = getattr(backend.window, "hwnd", None) or getattr(backend.window, "wid", None)  # Win32 / X11
    want_players = supplies.players_for(tasks, cfg)
    st0 = state.load()  # which value too: a window id alone let a Meph session run at LK's 7 (2026-11-08)
    players_due = (bot.game_window_id is None or st0.get("players_window") != bot.game_window_id
                   or st0.get("players_n") != want_players)
    if players_setting(cfg) == want_players:
        players_due = False  # D2R keeps /players as a setting: no typing needed
        bot.players_now = want_players  # known, so a later switch of tasks retypes it
    if large_font_ok(cfg) is False:  # every panel coordinate assumes it; clicking on would hit the wrong spots
        session.kill.trip("Large Font Mode is off (Options > Gameplay > Accessibility): panels won't line up")
        session.kill.check()
    try:
        ensure_main_menu(bot)
        ensure_options(bot)  # automap as the bot needs it, whatever Stephen set while playing
    except BotError as e:
        log.warning("game options not checked: %s", e)
    corpse = state.load().get("corpse", True)  # persisted: a session that ended clean has none
    gs_now = supplies.gear_state(cfg)  # the save knows better than the flag (a probe's death never set it)
    if gs_now is not None:
        worn, on_corpse = gs_now
        if on_corpse:
            log.warning("save: %d item(s) on her corpse, %d worn: recovering it first", on_corpse, worn)
            corpse = True
        elif worn == 0:
            session.kill.trip("the save shows nothing equipped and no corpse: not running her naked")
            session.kill.check()
    stow = True  # check the inventory at session start, then after runs that picked anything but rejuvs
    new_file = not RUNS_CSV.exists()
    ok = streak = map_misses = 0
    tally: dict[str, int] = {}
    stop = False
    control.clear()  # a request left over from an earlier session
    t_start = time.time()
    _upgrade_header()
    try:
        with open(RUNS_CSV, "a", newline="") as f:
            w = csv.DictWriter(f, FIELDS)
            if new_file:
                w.writeheader()
            for i in range(args.runs):
                if args.max_minutes and time.time() - t_start > args.max_minutes * 60:
                    log.info("time budget of %.1f min used; stopping before run %d", args.max_minutes, i + 1)
                    break
                if stop or control.read():
                    log.info("stop requested (web page); not starting run %d", i + 1)
                    break
                active = supplies.tasks_for_run(tasks, refill_tasks, cfg)  # a dry rejuv stash: LK instead
                if gold_tasks:
                    # the task won't fight without the merc and his revive is ~50k: LK blocks earn it (supplies.gold_block)
                    gold, st0 = supplies.gold_total(cfg), state.load()
                    lk_block, st1 = supplies.gold_block(st0, gold, cfg)
                    until = cfg["town"].get("gold_block_until", 500000)
                    names = "+".join(t.name for t in tasks)
                    if st1 is not st0:
                        state.save(st1)
                        if lk_block:
                            log.warning("gold %s: LK block until %dk, then %s again",
                                        "unknown" if gold is None else f"{gold // 1000}k", until // 1000, names)
                        else:
                            log.warning("LK block over: %dk gold -> %s again", gold // 1000, names)
                    if lk_block:
                        active = gold_tasks
                        if gold is not None:
                            log.info("LK block: %dk of %dk gold", gold // 1000, until // 1000)
                if terror_tasks and time.time() < terror_until:
                    active = terror_tasks
                bot.no_potions = supplies.saving_rejuvs(active, refill_tasks, cfg)
                want_players = supplies.players_for(active, cfg)
                task_name = "+".join(t.name for t in active) or args.mode
                control.write_status(state="running", run=i + 1, runs=args.runs, task=task_name,
                                     tally=tally, started=t_start)
                t0 = time.time()
                row = {"start": time.strftime("%Y-%m-%d %H:%M:%S"), "result": "ok", "error": "",
                       "task": task_name}
                try:
                    chests = args.mode == "chests"
                    since_repair = state.load().get("runs_since_repair")  # persisted: soaks run in short batches
                    due = state.load().get("repair_due")
                    repair = chests and (since_repair is None or since_repair >= cfg["town"]["repair_every"]
                                         or (due is not None and due <= 0))
                    if chests and not repair:
                        worn = supplies.worn_gear(cfg)  # from the save: the tooltip check came too late for Andariel
                        if worn:
                            log.info("worn gear in the save: %s -> repair this run", ", ".join(worn))
                            repair = True
                    if chests and due is not None:
                        state.save({**state.load(), "repair_due": due - 1})
                    since_dur = state.load().get("runs_since_dur_check")
                    dur = chests and due is None and (since_dur is None or since_dur >= cfg["town"]["durability_every"])
                    if chests:
                        state.save({**state.load(), "runs_since_repair": 0 if repair else (since_repair or 0) + 1,
                                    "runs_since_dur_check": 0 if repair else (since_dur or 0) + 1})
                    # the next run repairs (Act 3): this one shouldn't end in Act 4 (tasks/lk.py town_due)
                    bot.repair_next = chests and not repair and (
                        (since_repair or 0) + 1 >= cfg["town"]["repair_every"] or (due is not None and due - 1 <= 0))
                    keys = chests and (bot.keys_left is None or bot.keys_left <= cfg["town"]["keys_min"])
                    bot.keys_used = 0
                    bot.died_on_exit = False
                    try:
                        stats = one_run(bot, cfg, args.mode, repair=repair, buy_keys=keys,
                                        players=want_players if (players_due and i == 0) or getattr(bot, "players_now", None)
                                        not in (None, want_players) else None, corpse=corpse,  # Meph sets its own
                                        stow=stow and chests, check_durability=dur, tasks=active)
                    finally:  # keys are spent even if the run then chickens
                        if bot.keys_left is not None:
                            bot.keys_left = max(0, bot.keys_left - bot.keys_used)
                        state.save({**state.load(), "keys_left": bot.keys_left})
                    row.update(chests=stats.get("chests", ""), picked=" ".join(stats.get("picked", [])))
                    if stats.get("andy") == 0:  # the fight ran out without a kill: not "ok" (Stephen 2026-11-23 read the
                        row.update(result="miss", error="Andariel not killed")  # 155 "ok" runs as kills; 108 were)
                    if stats.get("countess") == 0:
                        row.update(result="miss", error="the Countess not killed")
                    if stats.get("nihlathak") == 0:
                        row.update(result="miss", error="Nihlathak's death not seen" + (
                            " (his spot was empty)" if stats.get("cleared") else ""))
                    if stats.get("summoner") == 0:  # an empty platform after the fight: he likely died unseen
                        row.update(result="miss", error="the Summoner's death not seen" + (
                            " (his platform was empty)" if stats.get("cleared") else ""))
                    stow = any(p != "rejuv" for p in stats.get("picked", []))
                    if any(p in ("unique", "set") for p in stats.get("picked", [])):
                        # to the stash at the next town stop, not when the inventory fills hours later (2026-11-24
                        # 09:57: the SoJ sat in her inventory; the Act 1 town only stashed below min_free)
                        bot.stash_now = True
                    ok += 1
                    streak = map_misses = 0
                    corpse = False
                except TerrorZone as e:  # wait at the menu for the zone to rotate (top of the hour)
                    row.update(result="terror", error=str(e))
                    now = time.time()
                    until = now - now % 3600 + 3600 + 60
                    if terror_tasks and not any(t.name == "lk" for t in active):  # (LK's own terror hour: wait)
                        terror_until = until  # LK until the zone rotates, then the task again
                        log.warning("%s: LK until %s, then %s again", e, time.strftime("%H:%M", time.localtime(until)),
                                    "+".join(t.name for t in tasks))
                        until = now
                    if args.max_minutes:
                        until = min(until, t_start + 60 * args.max_minutes)
                    log.warning("%s: waiting %.0f min (save & exit done)", e, max(0, until - now) / 60)
                    while time.time() < until:
                        session.kill.sleep(5)
                except MapChanged as e:
                    row.update(result="map_changed", error=str(e))
                    map_misses += 1
                    if not args.relearn:
                        w.writerow({**row, "duration_s": round(time.time() - t0, 1)})
                        log.error("map changed: %s -- stopping; the route needs relearning (--relearn)", e)
                        break
                    if map_misses >= 2:  # twice in a row: not a merc on the platform
                        name = f"auto_{time.strftime('%Y%m%d_%H%M')}"
                        log.warning("map changed twice in a row -> learning it as maps/%s", name)
                        route = learn_map(bot, name, games=args.relearn_games)
                        if route is None:
                            w.writerow({**row, "duration_s": round(time.time() - t0, 1)})
                            log.error("relearning found no super-chest camps; stopping")
                            break
                        cfg["game"]["route"] = name
                        state.save({**state.load(), "route": name})
                        tasks = get_tasks([t.name for t in tasks], cfg)  # reload with the learned route
                        refill_tasks = get_tasks(["lk"], cfg) if refill_tasks else []
                        map_misses = 0
                        log.warning("now running the learned route %s: camps %s", name,
                                    [c["world"] for c in route["bonfires"]])
                except (Chicken, Died) as e:
                    died = isinstance(e, Died) or getattr(bot, "died_on_exit", False)
                    row.update(result="died" if died else "chicken", error=str(e))
                    log.warning("run %d: %s%s", i + 1, e, " (died before the exit)" if died and isinstance(e, Chicken) else "")
                    corpse = died
                    stow = True  # it may have picked things before bailing
                except KillSwitchTripped:
                    raise
                except control.StopNow:  # save & exit already happened in one_run's finally
                    row.update(result="stopped", error="stop requested from the web page")
                    stop = True
                except GameSkipped as e:  # not a failure: must not count toward stopping the session
                    row.update(result="skipped", error=str(e))
                    log.info("run %d skipped: %s", i + 1, e)
                    stow = True  # the LK part may have picked things
                    streak = 0
                except Exception as e:  # noqa: BLE001 - one bad run must not end an unattended soak
                    if not isinstance(e, BotError):
                        log.exception("run %d: unexpected error", i + 1)
                    died = getattr(bot, "died_on_exit", False)  # a death the exit saw, then failed after
                    row.update(result="died" if died else "timeout" if isinstance(e, RunTimeout) else "fail",
                               error=str(e))
                    corpse = stow = True  # a death we didn't see may be behind it
                    streak += 1
                    log.error("run %d failed: %s", i + 1, e)
                state.save({**state.load(), "corpse": corpse})
                row["duration_s"] = round(time.time() - t0, 1)
                w.writerow(row)
                f.flush()
                log.info("run %d/%d %s in %.1fs", i + 1, args.runs, row["result"], row["duration_s"])
                tally[row["result"]] = tally.get(row["result"], 0) + 1
                tally["chests"] = tally.get("chests", 0) + int(row.get("chests") or 0)
                control.write_status(state="running", run=i + 1, runs=args.runs, task=row["task"], tally=tally,
                                     started=t_start, last=row)
                if getattr(bot, "stash_full", False):
                    if not args.stash_full_ok:
                        log.error("stash full, loot can't be stored: stopping (Stephen clears it)")
                        break
                    if runes_only(cfg):
                        log.warning("stash full: picking up only runes from now on")
                if streak >= args.max_fail_streak:
                    log.error("%d failures in a row; stopping", streak)
                    break
    except KillSwitchTripped as e:
        if session.kill.kind == "mouse":
            # Not F12: the supervisor restarts once the desktop is quiet. Never leave her standing in the game
            # (2026-11-11 02:05: a mouse trip in LK quit on the spot and she died there).
            log.warning("stopped by mouse trip: %s", e)
            tally["mouse trip"] = 1
            leave_game_after_trip(bot, session.kill)
        else:
            log.warning("stopped by kill switch: %s", e)
            tally["kill switch"] = 1
    finally:
        import time as _time

        # for inventory_baseline: when, and her inventory as this session left it in the save
        state.save({**state.load(), "session_ended_at": _time.time(), "inventory_at_end": inventory_now(cfg)})
        control.write_status(state="idle", tally=tally, started=t_start)
        control.clear()
        bot.release_all()
        backend.capture.close()
        session.close()
    log.info("%d/%d runs ok", ok, args.runs)
    return 0 if ok == args.runs else 1


if __name__ == "__main__":
    raise SystemExit(main())
