"""M3: Act 3 town (Kurast Docks) -> waypoint -> Lower Kurast.

New games always start at the same spot by Meshif's boat, and the town layout is fixed,
so we walk a recorded route (config town.route) and then locate the waypoint by template.
"""
from __future__ import annotations

import logging
import math
import time
from pathlib import Path

import cv2
import numpy as np

from . import supplies
from .recorder import det_label
from .config import ROOT
from .controller import BotError, Controller
from .vision.screen import ASSETS

log = logging.getLogger(__name__)


def _view_moved(a: np.ndarray, b: np.ndarray) -> bool:
    return float(np.abs(a[:560].astype(np.int16) - b[:560]).mean()) > 4


def walk_route(bot: Controller, route: list, retries: int = 2) -> list[tuple[float, float]]:
    """Click each leg in turn. If the view didn't move (click swallowed right after the game
    loads, or a wandering NPC was in the way), click the leg again. Returns each leg's view
    displacement measured by odometry (logged; used to calibrate chained walking)."""
    from .nav import Odometer

    odo = Odometer(bot.capture.grab())
    disps = []
    for i, (x, y) in enumerate(route):
        for attempt in range(retries + 1):
            before = bot.capture.grab()
            start = odo.pos.copy()
            odo.update(before)
            bot.click(x, y)
            if not _walk_settle(bot, odo):
                log.info("leg %d: view still moving after timeout", i)
            if _view_moved(before, bot.capture.grab()):
                break
            bot.kill.sleep(0.5)
            if _view_moved(before, bot.capture.grab()):  # a late start (GLaDOS): a second click doubled the leg (the
                _walk_settle(bot, odo)                   # Hratli walk's leg 1 went 575 px for 287, 2026-11-25 08:24)
                break
            log.info("leg %d: didn't move (attempt %d), clicking again", i, attempt + 1)
        disps.append(tuple(float(v) for v in (odo.pos - start).round(1)))
    log.info("town walk legs %s%s", disps, " (odometry lost)" if odo.lost else "")
    return disps


WALK_GAIN = (1.04, 1.18)  # view displacement per px of click offset (live legs 2026-10-26; cf. nav.HOP_GAIN)
WALK_LEAD = 45           # px before a leg's end to click the next one (60 once cut the temple corner into a wall)
WALK_NEAR = 150          # stalled this close to a leg's end (a wall the recorded walk didn't meet): next leg
ESCAPES = [(-200, 0), (0, 150), (0, -150), (200, 0), (-150, 120), (150, -120)]
WALK_BOX = (30, 1250, 50, 550)  # clickable part of the view (x0, x1, y0, y1): not the HUD or the edges


def walk_chain(bot: Controller, route: list, disps: list, timeout: float = 30) -> int | None:
    """Walk the recorded legs without stopping: track the view by odometry and click the next leg's
    end (world = cumulative recorded displacements) when the current one is WALK_LEAD px away.
    Re-clicks when the view stalls (swallowed click, NPC in the way). Returns None when done, else the
    leg it gave up on (odometry lost, stuck): the caller walks the remaining legs one by one."""
    from .nav import CENTER, Odometer

    targets = np.cumsum(np.asarray(disps, float), axis=0)
    gain = np.asarray(WALK_GAIN)
    odo = Odometer(bot.capture.grab())

    def click_toward(t) -> None:
        x, y = np.asarray(CENTER, float) + (t - odo.pos) / gain
        x0, x1, y0, y1 = WALK_BOX
        bot.click(int(min(max(x, x0), x1)), int(min(max(y, y0), y1)))

    bot.click(*route[0])
    k, t0, stall_since, stalls, calm = 0, bot.clock(), bot.clock(), 0, 0
    while bot.clock() - t0 < timeout:
        bot.kill.sleep(0.03)
        f = bot.capture.grab()
        bot._guard_frame(f)
        dx, dy = odo.update(f)
        if odo.lost:
            log.info("chained walk: odometry lost at leg %d", k)
            return k
        moving = abs(dx) >= 1.5 or abs(dy) >= 1.5
        calm = 0 if moving else calm + 1
        rem = float(np.hypot(*(targets[k] - odo.pos)))
        last = k == len(targets) - 1
        if last and calm >= 3 and rem < 120:
            log.info("chained walk done in %.1fs, %.0f px from the recorded end", bot.clock() - t0, rem)
            return None
        if not last and rem < WALK_LEAD:
            k += 1
            click_toward(targets[k])
            stall_since = bot.clock()
            continue
        if moving:
            stall_since = bot.clock()
        elif bot.clock() - stall_since > 0.4 and not last and rem < WALK_NEAR:
            k += 1
            click_toward(targets[k])
            stall_since = bot.clock()
        elif bot.clock() - stall_since > 0.4:
            stalls += 1
            if stalls > 2 * len(ESCAPES) + 1:
                log.info("chained walk: stuck at leg %d (%.0f px to go)", k, rem)
                return k
            if stalls % 2:  # boxed in (2026-10-26: temple stairs, merc + NPC in the gap): step out, retry
                back = targets[k - 2] if k >= 2 else np.zeros(2)  # back along the way we came first
                esc = [back] + [odo.pos + np.asarray(d, float) for d in ESCAPES]
                log.info("chained walk: stalled at leg %d, escape %d", k, stalls // 2)
                bot.frame = f
                bot.save_failure(f"walk_stall_leg{k}_{stalls // 2}")
                click_toward(esc[stalls // 2])
                bot.kill.sleep(0.4)
            else:
                click_toward(targets[k])
            stall_since = bot.clock()
    log.info("chained walk: timeout at leg %d", k)
    return k


def _walk_settle(bot: Controller, odo, timeout: float = 6, min_wait: float = 0.2, poll: float = 0.05) -> bool:
    """Track the walk by odometry until the view stops (3 polls without movement)."""
    bot.kill.sleep(min_wait)
    deadline = bot.clock() + timeout
    calm = 0
    while bot.clock() < deadline:
        f = bot.capture.grab()
        bot._guard_frame(f)
        dx, dy = odo.update(f)
        calm = calm + 1 if abs(dx) < 1.5 and abs(dy) < 1.5 else 0
        if calm >= 3:
            return True
        bot.kill.sleep(poll)
    return False


ROUTE_END = ASSETS / "town_route_end.png"  # the view where the town route normally ends (saved on
                                           # the first clean WP open); corrects a walk an NPC cut short
ROUTE_END_TOL = 60  # px


def route_end_offset(ref: np.ndarray, frame: np.ndarray) -> tuple[float, float] | None:
    """Where the reference view's features are in `frame`, relative to the reference (phase
    correlation, as LK odometry). None if the views don't overlap enough to tell."""
    from .nav import MIN_RESPONSE, _odo_window, _small

    a, b = _small(ref), _small(frame)
    (dx, dy), resp = cv2.phaseCorrelate(a, b, _odo_window(a.shape))
    return (dx * 2, dy * 2) if resp >= MIN_RESPONSE else None


def fix_route_end(bot: Controller) -> None:
    """2026-10-26: an NPC cut the last leg short and the WP was off screen. Walk the difference."""
    from .nav import CENTER

    frame = bot.capture.grab()
    if not ROUTE_END.exists() or find_town_wp(bot, frame, bot.cfg["town"], quiet=True) is not None:
        return  # WP in view: good enough (without a stash visit we stop ~(160, 110) px short of the reference)
    off = route_end_offset(cv2.imread(str(ROUTE_END)), frame)
    if off is None or np.hypot(*off) < ROUTE_END_TOL:
        return
    log.info("town route ended %s px off; walking the difference", np.round(off).tolist())
    bot.click(int(CENTER[0] + off[0]), int(CENTER[1] + off[1]))
    bot.wait_still(timeout=4, settle=1, poll=0.1, min_wait=0.2)


def find_town_wp(bot: Controller, frame: np.ndarray, tcfg: dict, quiet: bool = False) -> tuple[int, int] | None:
    """Top-left of the WP template (platform + right brazier). An NPC at the right brazier spoils
    the full match (0.66 live), so also accept the left half alone, or a weaker full match right
    where the route normally ends."""
    from .vision.screen import match_score

    t = bot._templates.get("town_wp_full")
    if t is None:
        t = bot._templates["town_wp_full"] = cv2.imread(str(ASSETS / tcfg["wp_template"]))
    score, loc = match_score(frame, t, None)
    if score >= tcfg.get("wp_threshold", 0.7):
        return loc
    half, hloc = match_score(frame, t[:, : t.shape[1] // 2], None)
    # live: 0.86-0.87 with someone on the right brazier. 0.75: logged misses with no WP in view score 0.55-0.67; the
    # three above that were real WPs (2026-11-25 08:01: 0.80 at x 1172, its right brazier off the screen edge where
    # the full template can't fit, Hratli by the left one; 11-22: 0.77 with the full match at the same spot)
    if half >= 0.75:
        return hloc
    typ = tcfg.get("wp_typical")
    if typ and score >= 0.6 and np.hypot(loc[0] - typ[0], loc[1] - typ[1]) < 40:
        return loc
    if not quiet:
        log.info("town WP not matched: full %.2f at %s, left half %.2f at %s", score, loc, half, hloc)
    return None


def open_town_wp(bot: Controller, tcfg: dict) -> None:
    closed = False
    for attempt in range(3):
        view = bot.capture.grab()
        loc = find_town_wp(bot, view, tcfg)
        if loc is None and not closed:
            # a panel left open hides it (2026-11-03: the stash still up after a stowaway that dropped keys).
            # Esc closes it; if nothing was open that opens the game menu instead: Esc again
            bot.save_failure(f"town_wp_hidden_{attempt}")
            closed = True
            clear_panels(bot)
            view = bot.capture.grab()
            loc = find_town_wp(bot, view, tcfg)
        if loc is None and attempt == 0:
            # the walk drifted (the Kurast Docks leg-0 stalls by the spawn: 'done 37 px from the recorded end' and
            # the waypoint off screen, 2026-11-26 15:09): walk to it by the stash's automap label, then look again
            from . import a1town

            if a1town.walk_to(bot, "wp3", near=250) is not None:
                a1town.town_map_off(bot)
                bot.kill.sleep(0.4)
                view = bot.capture.grab()
                loc = find_town_wp(bot, view, tcfg)
                if loc is not None:
                    log.info("town WP found after the label walk")
            else:
                a1town.town_map_off(bot)
        if loc is None:
            bot.save_failure(f"town_wp_not_found_{attempt}")
            raise BotError("town waypoint not visible at end of route")
        t = bot._templates["town_wp_full"]
        det_label(bot, view, "town_wp", box=(loc[0], loc[1], t.shape[1], t.shape[0]), template=tcfg["wp_template"])
        ox, oy = tcfg["wp_click_offset"]
        bot.click(loc[0] + ox, loc[1] + oy)
        try:
            bot.wait_for("wp_menu", 5)
            typ = tcfg.get("wp_typical")
            log.info("town WP template at %s", loc)
            if not ROUTE_END.exists() and attempt == 0 and typ and np.hypot(loc[0] - typ[0], loc[1] - typ[1]) < 40:
                cv2.imwrite(str(ROUTE_END), view)  # only a typical end (the first one saved was 190 px off)
                log.info("saved the town route end view")
            return
        except BotError:
            log.info("waypoint menu didn't open (attempt %d)", attempt + 1)
            unstick_toward(bot, view, (loc[0] + ox, loc[1] + oy))
    raise BotError("could not open the town waypoint")


def clear_panels(bot: Controller) -> None:
    """Close what is really up over the town, each one checked: the stash (Esc until it's gone), the inventory, the game
    menu (Esc, then wait out its fade). One blind Esc + 0.5 s left the stash up after a stowaway (2026-11-25 06:14:
    the second look still had it open, on another tab) and the run failed with the town waypoint "not visible"."""
    from .a1town import esc_cleared

    if stash_shown(bot):
        close_stash(bot)
    inventory_panel(bot, False)
    if bot.observe() == "esc_menu":
        bot.press("esc")
        esc_cleared(bot)


def unstick_toward(bot: Controller, before: np.ndarray, target: tuple[int, int]) -> None:
    """A click on the WP that didn't move her: she's wedged where the game finds no path to it (2026-11-08,
    twice: after the stash fallback click, between the chest and the barricade; the WP lit up, 3 clicks, the
    view never changed). Walk to open ground halfway there first, then the next attempt clicks it again."""
    from .nav import CENTER

    now = bot.capture.grab()
    moved = float(np.abs(now[:560].astype(np.int16) - before[:560].astype(np.int16)).mean())
    if moved > 8:  # she walked (an NPC in the way, or the menu was just slow): nothing to unstick
        return
    for frac, side in ((0.5, 40), (0.35, -60)):  # a little off the straight line, round the obstacle
        x = int(CENTER[0] + frac * (target[0] - CENTER[0]))
        y = int(min(540, max(60, CENTER[1] + frac * (target[1] - CENTER[1]) + side)))
        log.info("didn't move (view diff %.1f): walking to (%d, %d) first", moved, x, y)
        bot.press("esc")  # any panel or dialog the click opened; then Esc again if that was the game menu
        bot.kill.sleep(0.4)
        if bot.observe() == "esc_menu":
            bot.press("esc")
            bot.kill.sleep(0.4)
        bot.click(x, y)
        bot.wait_still(timeout=3, settle=0.6, poll=0.1, min_wait=0.3)
        after = bot.capture.grab()
        if float(np.abs(after[:560].astype(np.int16) - now[:560].astype(np.int16)).mean()) > 8:
            return


def check_area(bot: Controller, template: str) -> bool:
    """True if the area name (shown top-right only while the automap is open) matches.

    Tab toggles the automap and we don't know its current state, so: check, toggle and
    check, toggle and check. On success the automap is open, so close it again.
    """
    for i in range(3):
        if i:
            bot.press("tab")
            bot.kill.sleep(0.4)
        if bot.find(template, region=(1100, 20, 180, 70), threshold=0.75) is not None:
            bot.press("tab")
            bot.kill.sleep(0.3)
            return True
    return False


def recover_corpse(bot: Controller) -> None:
    """After a death the corpse lies at the new-game spawn; clicking our own feet picks it up
    (harmless when there's no corpse)."""
    x, y = bot.cfg["town"]["corpse_click"]
    bot.click(x, y)
    bot.kill.sleep(0.8)
    bot.observe()


def _tooltip_points(bot: Controller, region, step: int = 30):
    """Yield hover points in `region` where a name tooltip pops up above the cursor."""
    import cv2

    rx, ry, rw, rh = region
    bot.input.move(1270, 590)
    bot.kill.sleep(0.15)
    base = cv2.cvtColor(bot.capture.grab(), cv2.COLOR_BGR2GRAY).astype(np.int16)
    for y in range(ry, ry + rh, step):
        for x in range(rx, rx + rw, step):
            bot.input.move(x, y)
            bot.kill.sleep(0.07)
            g = cv2.cvtColor(bot.capture.grab(), cv2.COLOR_BGR2GRAY).astype(np.int16)
            y0, x0 = max(0, y - 140), max(0, x - 120)
            if (np.abs(g[y0:y, x0 : x + 120] - base[y0:y, x0 : x + 120]) > 60).mean() > 0.02:
                yield x, y


def _name_points(bot: Controller, region, step: int = 30, wait: float = 0.08, near=None):
    """Yield hover points in `region` where an NPC/object name tooltip box appears. `near`: try the grid points closest
    to it first. `wait`: GLaDOS draws the tooltip up to ~0.22 s late, so a 0.08 s hover saw none in the whole Hratli
    sweep (2026-11-25 08:42: he stood at (691, 256) in the region, 0 clicks)."""
    from .vision.tooltip import find_tooltip

    rx, ry, rw, rh = region
    pts = [(x, y) for y in range(ry, ry + rh, step) for x in range(rx, rx + rw, step)]
    if near is not None:
        pts.sort(key=lambda p: abs(p[0] - near[0]) + abs(p[1] - near[1]))
    for x, y in pts:
        bot.input.move(x, y)
        bot.kill.sleep(wait)
        if find_tooltip(bot.capture.grab(), x, y) is not None:
            yield x, y


ORMUS_SPRITE_MIN = 0.65  # his sprite poses score 0.76-0.88 where he stands, ~0.5 elsewhere (31 town frames)


def _sprite_hits(frame, names: list[str], region, min_score: float, max_hits: int = 3) -> list[tuple[int, int]]:
    """Centres of the best matches of NPC sprite poses (bot/assets/templates/npc/), best first, de-duplicated."""
    import cv2

    from .vision.screen import ASSETS

    rx, ry, rw, rh = region
    roi = frame[ry : ry + rh, rx : rx + rw]
    hits = []
    for n in names:
        t = cv2.imread(str(ASSETS / "npc" / n))
        if t is None or t.shape[0] > roi.shape[0] or t.shape[1] > roi.shape[1]:
            continue
        r = cv2.matchTemplate(roi, t, cv2.TM_CCOEFF_NORMED)
        for _ in range(2):
            _, mx, _, loc = cv2.minMaxLoc(r)
            if mx < min_score:
                break
            hits.append((mx, rx + loc[0] + t.shape[1] // 2, ry + loc[1] + t.shape[0] // 2))
            cv2.rectangle(r, (loc[0] - 20, loc[1] - 20), (loc[0] + 20, loc[1] + 20), -1.0, -1)
    out: list[tuple[int, int]] = []
    for _, x, y in sorted(hits, reverse=True):
        if all(abs(x - a) + abs(y - b) > 30 for a, b in out):
            out.append((x, y))
    return out[:max_hits]


def _ormus_points(bot: Controller, region):
    """Where to click for Ormus: his sprite first (poses from Botty, Stephen 2026-11-02: "detect his sprite
    rather than scanning for his name"), then the hover scan of `region`."""
    import time as _t

    import cv2

    frame = bot.capture.grab()
    names = [f"ormus_{i}.png" for i in range(6)]
    hits = _sprite_hits(frame, names, (0, 0, 1280, 560), ORMUS_SPRITE_MIN)
    best = _sprite_hits(frame, names, (0, 0, 1280, 560), 0.0, max_hits=1)
    log.info("Ormus sprite: %s (best anywhere %s)", hits or "not on screen", best)
    # frames for tuning the threshold (the hover scan says afterwards whether he was there)
    cv2.imwrite(str(Path(bot.cfg["paths"]["raw_frames"]) / f"ormus_sprite_{_t.strftime('%m%d-%H%M%S')}.png"), frame)
    bot.ormus_frame = frame  # _keep_ormus crops him from it once his dialog proves where he was
    yield from hits
    yield from _tooltip_points(bot, region)


def _keep_ormus(bot: Controller, x: int, y: int) -> None:
    """His dialog opened after a click at (x, y): save his sprite from the frame taken before the hover scan,
    for templates matched to Stephen's graphics (Botty's poses score < 0.65 here, 2026-11-02)."""
    import time as _t

    import cv2

    f = getattr(bot, "ormus_frame", None)
    if f is None:
        return
    x0, y0 = max(0, x - 50), max(0, y - 90)
    out = Path(bot.cfg["paths"]["raw_frames"]) / "ormus_crops"
    out.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out / f"{_t.strftime('%m%d-%H%M%S')}_{x}_{y}.png"), f[y0 : y + 90, x0 : x + 50])


def close_dialog(bot: Controller, wait: float = 0.3) -> None:
    """Esc for an NPC dialog that may or may not be up. If nothing was, that Esc opened the game menu, and every
    later click lands on it (2026-11-08: Asheara and Ormus searches clicked the menu until they gave up)."""
    bot.press("esc")
    bot.kill.sleep(wait)
    if bot.observe() == "esc_menu":
        bot.press("esc")
        bot.kill.sleep(0.3)


def heal_at_ormus(bot: Controller) -> bool:
    """Walk toward the plaza, find Ormus by hover, talk to him (heals), close the dialog.
    The character ends up somewhere near Ormus, so the caller should start a new game."""
    tcfg = bot.cfg["town"]
    walk_route(bot, tcfg["route"][: tcfg["ormus_after_leg"]])
    for attempt, (x, y) in enumerate(_ormus_points(bot, tcfg["ormus_region"])):
        if attempt >= 4:
            break
        bot.click(x, y)
        bot.kill.sleep(2.0)
        if bot.find("npc_ormus.png", region=(0, 0, 1280, 500), threshold=0.8) is not None:
            _keep_ormus(bot, x, y)
            bot.press("esc")
            log.info("healed by Ormus")
            return True
        close_dialog(bot)  # someone else's dialog (or nothing); keep looking
    bot.save_failure("ormus_not_found")
    return False


def belt_full(bot: Controller) -> bool:
    from .vision.orbs import belt_slots

    return all(belt_slots(bot.capture.grab(), bot.cfg["vision"]["belt"]))


def belt_ready(bot: Controller) -> bool:
    """Full, and something for life in it. Ormus fills 1 red + 3 blue columns: once the red one is drunk the belt
    still reads full, and Meph ran with nothing for life until a chicken (2026-11-08 17:29, "belt is empty")."""
    from .vision.orbs import belt_kinds

    kinds = belt_kinds(bot.capture.grab(), bot.cfg["vision"]["belt"])
    return None not in kinds and any(k in ("hp", "rejuv") for k in kinds)


def buy_mana_at_ormus(bot: Controller, max_clicks: int = 8, fill: str = "mana") -> bool:
    """Meph runs only (Stephen 2026-10-30: potions may be bought for Meph; LK stays chest rejuvs only).
    fill="healing": every empty belt column gets healing potions instead (Ancient Tunnels, Stephen 2026-11-13: buy
    them, but never into the stash: only shift-buys into empty columns, no extra that would land in the inventory).
    Walk to Ormus, Trade (opens on Misc), shift+right-click his best mana potion (bottom of the right
    column) until the 4 visible belt slots hold a potion. Mana = Energy Shield: answers Wyand's Mana Burn.
    Leaves her near Ormus: the caller starts a new game. True if the belt reads full."""
    tcfg = bot.cfg["town"]
    o = tcfg["ormus"]
    bot.ormus_missed = False
    walk_route(bot, tcfg["route"][: tcfg["ormus_after_leg"]])
    for attempt, (x, y) in enumerate(_ormus_points(bot, tcfg["ormus_region"])):
        if attempt >= 5:
            break
        bot.click(x, y)
        bot.kill.sleep(2.0)
        loc = bot.find("npc_ormus.png", region=(0, 0, 1280, 500), threshold=0.8)
        if loc is None:
            close_dialog(bot)
            continue
        _keep_ormus(bot, x, y)
        bot.click(loc[0] + o["trade_offset"][0], loc[1] + o["trade_offset"][1])
        bot.kill.sleep(1.5)
        if bot.find("trade_ormus_misc.png", region=(0, 0, 640, 140), threshold=0.8) is None:
            bot.save_failure("ormus_trade_not_opened")
            bot.press("esc")
            return False
        return buy_potions_in_trade(bot, o, fill, "Ormus")
    bot.save_failure("ormus_not_found")
    bot.ormus_missed = True  # he wanders: not a gold problem (the tunnels must not withdraw for this)
    return False


def drink_inventory_potions(bot: Controller, who: str) -> int:
    """With a trade window (or the inventory) open: drink every potion still in the unprotected inventory cells, so a
    bought potion never reaches a stash. Stephen 2026-11-24: antidotes kept turning up in the stash after vendor buys
    (a purchase that showed late was missed by the buy's own check; 7 on shared page 1)."""
    from .vision.inventory import cell_center, potion_kind, protected_cells

    bot.input.move(640, 600)
    bot.kill.sleep(0.7)  # Proton shows a new item late
    f = bot.capture.grab()
    prot = protected_cells(bot.cfg["inventory"]["protected"])
    pots = [(c, r) for c in range(10) for r in range(4) if (c, r) not in prot and potion_kind(f, c, r)]
    for c, r in pots:
        bot.click(*cell_center(c, r), "right")
        bot.kill.sleep(0.5)
    if pots:
        log.info("%s: drank %d leftover potion(s) in the inventory: %s", who, len(pots), pots)
    return len(pots)


def buy_potions_in_trade(bot: Controller, o: dict, fill: str = "mana", who: str = "Ormus") -> bool:
    """With a vendor's trade window open on Misc: potions into the belt (o: healing_potion / mana_potion points).
    fill: "mana" (1 red column, the rest blue), "healing" (every empty column red), "mixed" (one potion a click,
    about half each; stops when one lands in the inventory). Closes the window. True if the belt reads full."""
    from .vision.orbs import belt_kinds

    def kinds():
        return belt_kinds(bot.capture.grab(), bot.cfg["vision"]["belt"])

    from .vision.inventory import protected_cells, scan as inv_scan

    tpl = bot._templates.get("inv_key.png")
    if tpl is None:
        tpl = bot._templates["inv_key.png"] = cv2.imread(str(ASSETS / "inv_key.png"))
    prot = protected_cells(bot.cfg["inventory"]["protected"])

    def free() -> int:  # the trade screen shows the inventory where it always is
        bot.input.move(640, 600)
        bot.kill.sleep(0.1)
        return len(inv_scan(bot.capture.grab(), tpl, prot)["empty"])

    free0 = free()
    spilled = [False]

    def buy(pt, shift: bool = True):
        if spilled[0]:
            return
        if shift:
            bot.input.key_down("shift")
            bot.kill.sleep(0.05)
        bot.click(*pt, "right")
        bot.kill.sleep(0.05)
        if shift:
            bot.input.key_up("shift")
        bot.kill.sleep(0.5)
        if free() < free0:  # it went to the inventory, not the belt: stop (2026-11-13 19:17: 8 potions, then stashed)
            spilled[0] = True
            bot.save_failure("potion_buy_spilled")
            log.warning("%s: a potion buy landed in the inventory; no more buys this stop", who)

    # Shift+right-click fills every empty belt column with that potion (live 2026-11-01: 4 x red).
    # So: one red (plain right-click) claims the first empty column, shift-blue fills the rest,
    # shift-red tops up the red column. Belt = 1 column red (life), 3 blue (mana = the shield).
    if fill == "healing":
        for i in range(3):
            if None not in kinds():
                break
            buy(o["healing_potion"])
    elif fill == "mixed":  # tunnels (Stephen 2026-11-13): healing + mana, about half each (mana = Energy Shield)
        # Plain buys only, one potion a click: shift-buys with a part-full belt put the rest in the inventory
        # (19:17 healing x8, 19:46 mana x8; the guard's check came before the items showed). Each potion goes
        # to the first belt slot with room; the first one that lands in the inventory ends the stop.
        for i in range(16):
            k = kinds()
            want = "healing_potion" if sum(x == "hp" for x in k) <= sum(x == "mp" for x in k) else "mana_potion"
            before = free()
            buy(o[want], shift=False)
            bot.kill.sleep(0.6)  # Proton: the inventory shows a new item late
            if spilled[0] or free() < before:
                spilled[0] = True
                log.info("%s: belt full after %d potion(s) (the last one went to the inventory)", who, i)
                break
    else:
        if not any(k in ("hp", "rejuv") for k in kinds()) and None in kinds():
            buy(o["healing_potion"], shift=False)
        for i in range(3):
            if None not in kinds():
                break
            buy(o["mana_potion"])
    # no "top-up" buy: with the column full it lands in the inventory and the stowaway stashed it (Stephen
    # 2026-11-02: healing + mana potions piling up on shared page 1)
    ok = None not in kinds() or (fill == "mixed" and spilled[0])
    drink_inventory_potions(bot, who)
    bot.press("esc")
    bot.kill.sleep(0.5)
    log.info("%s: potions bought, belt %s %s", who, kinds(), "full" if ok else "NOT full")
    if not ok:
        bot.save_failure("belt_not_full_after_buying")
    return ok


def chat(bot: Controller, text: str) -> bool:
    """Type a chat line / command (Enter, text, Enter). Types only once the chat input line shows:
    keys sent without it are hotkeys (2026-10-30 that flipped the automap fade and changed skills)."""
    from .gamesettings import chat_open

    names = {" ": "space", "/": "/"}
    for _ in range(2):
        if bot.observe() != "in_game":  # Enter on the Esc menu would press its highlighted button
            bot.press("esc")
            bot.kill.sleep(0.6)
            continue
        bot.press("enter")
        bot.kill.sleep(0.4)
        if chat_open(bot.capture.grab()):
            break
    else:
        bot.save_failure("chat_not_open")
        log.warning("chat didn't open; not typing %r", text)
        return False
    for ch in text:
        bot.press(names.get(ch, ch))
        bot.kill.sleep(0.04)
    bot.press("enter")
    bot.kill.sleep(0.3)
    return True


def set_players(bot: Controller, n: int) -> bool:
    """/players N: monster difficulty of an N-player game (chest loot unaffected, per Stephen).
    D2R keeps it as a setting ("Offline Difficulty Scaling"), so the caller skips it when that matches."""
    if not chat(bot, f"/players {n}"):
        return False
    bot.kill.sleep(0.3)
    import cv2

    cv2.imwrite(str(bot.cfg["paths"]["raw_frames"] / "players_set.png"), bot.capture.grab())  # evidence
    log.info("set /players %d", n)
    return True


def buy_keys(bot: Controller, h: dict) -> int | None:
    """Trade window open: Misc tab, buy keys until the inventory stack reads full (key_count 12).
    2026-10-27: one shift+right-click left the stack at 1 of 12 while the estimate said 12, so the
    bot stopped picking keys up. Returns the last count read (None: no stack found)."""
    from .vision.durability import key_count
    from .vision.inventory import cell_center

    bot.click(*h["misc_tab"])
    bot.kill.sleep(0.5)
    n = None
    for i in range(12):
        bot.input.key_down("shift")
        bot.kill.sleep(0.05)
        bot.click(*h["key"], "right")
        bot.kill.sleep(0.05)
        bot.input.key_up("shift")
        bot.kill.sleep(0.5)
        keys = _scan_inventory(bot)["key"]
        if not keys:
            continue
        bot.input.move(*cell_center(*keys[0]))
        bot.kill.sleep(0.35)
        n = key_count(bot.capture.grab())
        if i == 0:
            bot.save_failure("keys_after_first_buy")  # evidence while this is new
        if n == 12:
            break
    log.info("bought keys: stack reads %s", n)
    if n is not None:
        bot.keys_left = 6 if n == 3 else n  # 3 = "3 to 9"
    return n


def open_hratli(bot: Controller) -> bool | None:
    """From spawn: walk past Ormus, SE over the bridge, NE at the landing to Hratli's forge (route from Stephen,
    recorded 2026-10-26) and open Trade/Repair. True: trade open; False: opened his dialog but not the trade (Esc
    pressed); None: not found."""
    tcfg = bot.cfg["town"]
    h = tcfg["hratli"]
    legs = tcfg["route"][: tcfg["ormus_after_leg"]] + h["route"]
    disps = (tcfg.get("route_disp") or [])[: tcfg["ormus_after_leg"]] + (h.get("route_disp") or [])
    if len(disps) == len(legs):  # steer by odometry: click-by-click, one late start put every later leg off
        gave_up = walk_chain(bot, legs, disps)
        if gave_up is not None:
            walk_route(bot, legs[gave_up:])
    else:
        walk_route(bot, legs)
    # Shape-based tooltip finder: the forge fire flickers, which fooled the frame-diff one.
    for attempt, (x, y) in enumerate(_name_points(bot, h["region"], step=40, wait=0.3, near=h.get("near"))):
        if attempt >= 5:
            break
        bot.click(x, y)
        bot.kill.sleep(2.0)
        loc = bot.find("npc_hratli.png", region=(0, 0, 1280, 500), threshold=0.8)
        if loc is None:
            close_dialog(bot)  # someone else's dialog (or nothing); keep looking
            continue
        bot.click(loc[0] + h["trade_offset"][0], loc[1] + h["trade_offset"][1])
        for _ in range(10):
            bot.kill.sleep(0.3)
            if bot.find("trade_repair_all.png", region=(300, 460, 120, 100), threshold=0.8) is not None:
                return True
        bot.save_failure("hratli_trade_not_opened")
        bot.press("esc")
        return False
    return None


def repair_at_hratli(bot: Controller, keys: bool = True) -> bool:
    """Open Hratli's trade (open_hratli), Repair All, keys. Like the Ormus detour, this leaves us far from the WP,
    so the caller should start a new game."""
    h = bot.cfg["town"]["hratli"]
    opened = open_hratli(bot)
    if opened:
        bot.click(*h["repair_all"])
        bot.kill.sleep(1.0)
        if keys:
            buy_keys(bot, h)
        bot.press("esc")
        bot.kill.sleep(0.5)
        log.info("repaired at Hratli")
        return True
    if opened is None:
        bot.frame = bot.capture.grab()  # the walk doesn't refresh bot.frame: these were all the spawn view
        bot.save_failure("hratli_not_found")
        log.warning("Hratli not found; no repair")
    return False


def merc_alive(bot: Controller, tries: int = 3) -> bool:
    """The merc portrait (top-left) shows only while the merc is alive. Retries a few times:
    it may not be drawn yet right after a game loads."""
    for i in range(tries):
        if i:
            bot.kill.sleep(0.5)
        if bot.find("merc_portrait.png", region=tuple(bot.cfg["town"]["merc_region"]),
                    threshold=0.85) is not None:
            return True
    return False


def revive_merc(bot: Controller) -> bool:
    """From spawn: walk past Ormus, NW along the boardwalk into Asheara's hut (route from Stephen,
    recorded 2026-10-26), Resurrect (50k gold). Leaves us far from the WP: caller starts a new game."""
    tcfg = bot.cfg["town"]
    a = tcfg["asheara"]
    walk_route(bot, tcfg["route"][: tcfg["ormus_after_leg"]] + a["route"])
    for rnd in range(2):
        if rnd:  # the open-loop walk fell short (2026-11-23: stopped on the boardwalk short of her hut, or at the
            # plaza): the last legs once more, then look again
            log.info("Asheara not in view: the last legs of her walk again")
            walk_route(bot, a["route"][-3:])
        done = _resurrect_round(bot, a)
        if done is not None:
            return done
    bot.observe()  # the failure frame should show where the search ended, not the game's first frame
    bot.save_failure("asheara_not_found")
    log.warning("Asheara not found; merc not revived")
    return False


def _resurrect_round(bot: Controller, a: dict) -> bool | None:
    """Look for Asheara around `a["region"]` and Resurrect. True/False once her dialog was reached, None if not found."""
    for attempt, (x, y) in enumerate(_name_points(bot, a["region"])):
        if attempt >= 5:
            break
        bot.click(x, y)
        bot.kill.sleep(2.0)
        loc = bot.find("npc_asheara.png", region=(0, 0, 1280, 500), threshold=0.85)
        if loc is None:
            close_dialog(bot)  # someone else's dialog (or nothing); keep looking
            continue
        bot.click(loc[0] + a["resurrect_offset"][0], loc[1] + a["resurrect_offset"][1])
        bot.kill.sleep(1.5)
        bot.press("esc")
        bot.kill.sleep(0.5)
        return resurrect_result(bot, "Asheara")
    return None


def resurrect_result(bot: Controller, who: str) -> bool:
    """After clicking Resurrect and closing the dialog: the merc up? Else note the gold problem (logs/state.json)."""
    from . import state

    if merc_alive(bot, tries=6):  # his portrait comes a moment after the revive: a quick look called a revive that
        # worked a failure and sent her to withdraw 200k (2026-11-24 03:10, Kashya then showed no Resurrect)
        log.info("merc resurrected at %s", who)
        state.save({**state.load(), "withdrew_unspent": False, "stash_gold_empty": False})
        return True
    bot.save_failure("merc_not_resurrected")
    st = state.load()
    if st.get("withdrew_unspent") or st.get("stash_gold_empty"):
        # the withdrawal just before this try bought nothing: the shared stash has no gold (2026-11-15: 3.86M
        # spent in a day; she walked to Asheara and the stash every run). No more stash trips: chest gold
        # (loot.pick_gold) pays the next revive
        log.warning("merc still dead after Resurrect and the last withdrawal didn't help: stash gold is empty")
        state.save({**st, "withdrew_unspent": False, "stash_gold_empty": True, "gold_needed": False})
        return False
    log.warning("merc still dead after Resurrect (not enough gold?): withdrawing at the next stash stop")
    state.save({**st, "gold_needed": True})
    return False


def needs_heal(bot: Controller) -> bool:
    bot.observe()
    return bot.hp is not None and bot.hp < bot.cfg["town"]["heal_below_pct"]


def cast_buffs(bot: Controller) -> None:
    """Cast each buff (select it on right-click, right-click on ourselves), then put Teleport back."""
    hk = bot.cfg["hotkeys"]
    for name in hk.get("buffs", []):
        bot.press(hk["skills"][name])
        bot.kill.sleep(0.1)
        bot.click(*bot.cfg["town"]["corpse_click"], "right")
        bot.kill.sleep(0.3)  # casts take < 0.2 s (tools/tp_rate.py)
    bot.press(hk["skills"]["teleport"])
    bot.kill.sleep(0.15)


WARCRY_SWAP_S = 0.25  # the set changes this long after the key
WARCRY_CAST_S = 0.6   # no faster-cast gear on the swap set
WARCRY_PANEL_S = 0.35  # the inventory panel is up by then


def read_weapon_set(bot: Controller) -> int | None:
    """Active weapon set, read from the inventory panel's tabs (open for a moment). The swap key is a toggle: a
    lost press inverts every later swap, so she'd stay on the flail with no war cries (2026-11-03: max life 401
    in 7 of 8 chicken frames from 17:58 on)."""
    from .vision.inventory import weapon_set

    try:
        if not inventory_panel(bot, True):
            return None
        return weapon_set(bot.capture.grab())
    finally:
        inventory_panel(bot, False)


def inventory_panel(bot: Controller, want_open: bool) -> bool:
    """Open or close the inventory and check it took. The key is a toggle: a lost press (Proton, 2026-11-08) left
    the panel open over the Durance walk ("automap fix lost"). True if the panel is now as wanted."""
    from .vision.inventory import inventory_open

    for _ in range(3):
        if inventory_open(bot.capture.grab()) == want_open:
            if want_open:
                return True
            # closed, or not open YET: an open pressed just before can show up late on GLaDOS and stay up (it covered
            # the Act 1 waypoint, 2026-11-23 04:36). Look once more after the lag
            bot.sleep(0.4)
            if not inventory_open(bot.capture.grab()):
                return True
        bot.press(bot.cfg["hotkeys"]["inventory"])
        # closing: 0.15 s was shorter than GLaDOS's frame lag (up to ~0.22 s), so a second press reopened the panel
        # and it stayed up over the Catacombs (2026-11-22: "automap won't show" with the inventory open, 3 times)
        bot.sleep(WARCRY_PANEL_S if want_open else 0.35)
    return inventory_open(bot.capture.grab()) == want_open


def _swap_to(bot: Controller, want: int, tries: int = 3) -> bool:
    """Press swap and read the set until it's `want`. False if it never is, or the tabs can't be read."""
    if not bot.cfg["hotkeys"].get("swap_weapons"):
        return False
    for _ in range(tries):
        bot.press(bot.cfg["hotkeys"]["swap_weapons"])
        bot.sleep(WARCRY_SWAP_S)
        now = read_weapon_set(bot)
        if now == want:
            return True
        if now is None:
            return False
    return False


def cast_warcries(bot: Controller) -> None:
    """Swap to Call to Arms and check it's up, cast `hotkeys.warcries`, swap back and check, select Teleport.
    Only outside town (the game refuses war cries there). Reads the set both ways because the swap key is a
    toggle: counting presses can't notice a lost one. An exception on the way (chicken, F12), or tabs that can't
    be read, leave `weapons_dirty` for the next game's check."""
    hk = bot.cfg["hotkeys"]
    if not hk.get("warcries"):  # no Call to Arms (Smoked): still leave Teleport on the right, as callers expect
        bot.press(hk["skills"]["teleport"])
        return
    main = hk["main_weapon_set"]
    bot.weapons_dirty = True
    on_flail = _swap_to(bot, 3 - main)
    if on_flail:
        try:
            for name in hk["warcries"]:
                bot.press(hk["skills"][name])
                bot.sleep(0.1)
                bot.click(*bot.cfg["town"]["corpse_click"], "right", hover=0)
                bot.sleep(WARCRY_CAST_S)
        except BaseException:
            bot.press(hk["swap_weapons"])  # a chicken mid-cast: no time to read it, the next game checks
            raise
        back = _swap_to(bot, main)
    else:
        back = read_weapon_set(bot) == main or _swap_to(bot, main)
    # each set read opens and closes the inventory; with GLaDOS's lag a close can land before the panel is up, and
    # the panel stays over the next level (2026-11-23 00:37: Catacombs 3 stairs not found with it open). Look again.
    bot.sleep(0.35)
    inventory_panel(bot, False)
    bot.press(hk["skills"]["teleport"])
    bot.sleep(0.1)
    if not back:
        bot.save_failure("weapon_set_unknown")
        log.warning("war cries: couldn't confirm the main weapon set")
        return
    bot.weapons_dirty = False
    if on_flail:
        bot.warcries_at = bot.clock()
        log.info("war cries cast: HP %s MP %s", bot.hp, bot.mp)
    else:
        log.warning("war cries not cast: Call to Arms never came up")


def refresh_warcries(bot: Controller) -> bool:
    """Cast again once `hotkeys.warcry_refresh_s` have passed since the last cast. True if it cast."""
    age = bot.cfg["hotkeys"].get("warcry_refresh_s")
    if not age or bot.clock() - getattr(bot, "warcries_at", 0) < age:
        return False
    cast_warcries(bot)
    return True


def ensure_main_weapons(bot: Controller) -> None:
    """At a game's start: back to the main set if a session began swapped (Stephen's own play) or a run ended
    during the war cries. Checked once a session and after such a run; costs one look at the inventory."""
    from .vision.inventory import weapon_set

    if not getattr(bot, "weapons_dirty", True):
        return
    hk = bot.cfg["hotkeys"]
    if not hk.get("swap_weapons"):  # no swap key for this character (ThroatCutter: her F6 is the Loot Filter window)
        bot.weapons_dirty = False
        return
    inventory_panel(bot, True)
    bot.input.move(640, 600)
    bot.kill.sleep(0.15)
    now = weapon_set(bot.capture.grab())
    if now is not None and now != hk["main_weapon_set"]:
        log.info("weapon set %d is up: swapping back to %d", now, hk["main_weapon_set"])
        bot.press(hk["swap_weapons"])
        bot.kill.sleep(0.5)
        now = weapon_set(bot.capture.grab())
    inventory_panel(bot, False)
    if now != hk["main_weapon_set"]:
        bot.kill.sleep(0.4)  # a panel that opened after the read (lag) would stay up: look again
        inventory_panel(bot, False)
        bot.save_failure("weapon_set_unknown")
        log.warning("weapon set reads %s, wanted %s", now, hk["main_weapon_set"])
        return
    bot.weapons_dirty = False


STASH_NEAR = (440, 130, 400, 330)  # (x, y, w, h) around her: the chest beside her after a first stash visit


def _stash_beside_her(bot: Controller) -> tuple[int, int] | None:
    """The chest right beside her, either side, maybe half hidden by her (GLaDOS renders it a bit unlike the
    template: 0.68-0.79, 0.71 in plain view, 2026-11-08). Without this the configured spot (meant for the
    route end) walked her onto the bridge or behind the chest: 4 failed runs."""
    from .vision.screen import match_score

    t = bot._templates.get("town_stash_beside")
    if t is None:
        t = bot._templates["town_stash_beside"] = cv2.imread(str(ASSETS / "town_stash.png"))
    score, loc = match_score(bot.capture.grab(), t, STASH_NEAR)
    if score >= 0.6:
        log.info("stash beside her (template %.2f)", score)
        return loc
    return None


def open_stash(bot: Controller, attempts: int = 3) -> bool:
    """Click the stash chest (found by template; the route's end point varies by a few dozen px)
    and wait for its panel. An NPC (often Cain) standing on it eats the click and opens a dialog:
    close it with Esc and try again."""
    if getattr(bot, "act", 3) == 1:  # the Rogue Encampment's chest (Andariel games, bot/a1town.py)
        from .a1town import open_stash_a1

        return open_stash_a1(bot)
    scfg = bot.cfg["stash"]
    for attempt in range(attempts):
        loc = bot.find("town_stash.png", region=(0, 0, 1280, 560), threshold=0.75)
        if loc is None:
            loc = _stash_beside_her(bot)
        if loc is not None:
            x, y = loc[0] + 25, loc[1] + 28  # template is 50x48; click the chest's lower middle
        else:
            log.info("stash template not found; clicking the configured spot")
            x, y = scfg["click"]
        bot.click(x, y)
        for _ in range(12):
            bot.kill.sleep(0.3)
            if bot.find("stash_open.png", region=(165, 16, 110, 42), threshold=0.8) is not None:
                return True
        log.info("stash didn't open (attempt %d)", attempt + 1)
        close_dialog(bot, wait=1.0)  # an NPC dialog if we clicked one
    bot.save_failure("stash_not_opened")
    log.warning("stash didn't open; skipping restock")
    return False


def stash_shown(bot: Controller) -> bool:
    return bot.find("stash_open.png", region=(165, 16, 110, 42), threshold=0.8) is not None


def close_stash(bot: Controller) -> bool:
    """Esc until the stash panel is gone (a lost Esc left it open). True when it's closed."""
    for _ in range(3):
        if not stash_shown(bot):
            return True
        bot.press("esc")
        bot.kill.sleep(0.4)
    return not stash_shown(bot)


DROP_PARK = (640, 600)  # cursor off the inventory grid (no tooltip over it) while checking a drop
DROP_SETTLE_S = 2.5      # GLaDOS frames lag the game by up to ~1.5 s


def _occupied(bot: Controller, settle: float = DROP_SETTLE_S) -> set | None:
    """Occupied inventory cells (all 40) once two frames 0.3 s apart agree, cursor parked off the grid. None if the
    inventory panel isn't showing or the frames never settle."""
    from .vision.inventory import COLS, ROWS, inventory_open, is_empty

    bot.input.move(*DROP_PARK)
    t0, last = time.monotonic(), None
    while time.monotonic() - t0 < settle:
        bot.kill.sleep(0.3)
        f = bot.capture.grab()
        if not inventory_open(f):
            last = None
            continue
        occ = {(c, r) for c in range(COLS) for r in range(ROWS) if not is_empty(f, c, r)}
        if occ == last and time.monotonic() - t0 >= 0.6:
            bot.frame = f
            return occ
        last = occ
    return None


def drop_cells(bot: Controller, cells, what: str) -> int:
    """Ctrl+click inventory cells with ONLY the inventory open = drop them. With the stash open the same click moves
    them into the stash: 2026-11-16..19 about 1 key drop in 10 went to shared page 1 (170 keys) because a lost Esc
    left the stash up. So: stash closed (checked), inventory opened, stash checked again. Returns cells dropped.

    Every click is checked (2026-11-28: a drop step took the item six columns right of its target three times: Stephen's
    +1 Cold skiller, his Town Portal tome, the Horadric Cube, unnoticed all night). Occupied cells before and after each
    click: if anything but the target left, the kill switch trips with the game left open (no save & exit), so the item
    stays on the ground at her feet for Stephen, and the supervisor stays stopped. A drop that took nothing turns drops
    off for the session. Targets are 1x1 (keys, rejuvs, stack items)."""
    from .vision.inventory import cell_center

    if not cells:
        return 0
    if getattr(bot, "drops_off", False):
        log.warning("drop %s: drops are off this session (one missed earlier); keeping %s", what, list(cells))
        return 0
    if not close_stash(bot):
        log.warning("drop %s: the stash won't close; not dropping", what)
        bot.save_failure("drop_stash_open")
        return 0
    bot.press(bot.cfg["hotkeys"]["inventory"])
    bot.kill.sleep(0.35)
    if stash_shown(bot):
        log.warning("drop %s: the stash is showing with the inventory; not dropping", what)
        bot.save_failure("drop_stash_open")
        bot.press("esc")
        bot.kill.sleep(0.4)
        return 0
    dropped = 0
    before = _occupied(bot)
    for cell in map(tuple, cells):
        if before is None:
            log.warning("drop %s: no settled inventory frame; not dropping", what)
            bot.save_failure("drop_no_inventory")
            break
        if cell not in before:
            log.warning("drop %s: %s looks empty; skipped", what, cell)
            continue
        _ctrl_click(bot, *cell_center(*cell))
        after = _occupied(bot)
        gone = before - after if after is not None else set()
        wrong = sorted(gone - {cell})
        if wrong:
            bot.save_failure("drop_took_the_wrong_item")
            log.error("drop %s: clicked %s but %s left the inventory; stopping with the game open", what, cell, wrong)
            bot.drops_off = True
            bot.kill.trip(f"a drop took the wrong item ({what}: clicked {cell}, {wrong} left the inventory); "
                          "game left open so it stays on the ground at her feet", kind="f12")
            bot.kill.check()
        if cell not in gone:
            log.warning("drop %s: %s is still there after the click; no more drops this session", what, cell)
            bot.save_failure("drop_missed")
            bot.drops_off = True
            break
        dropped += 1
        before = after
    bot.press(bot.cfg["hotkeys"]["inventory"])
    bot.kill.sleep(0.2)
    return dropped


def _wait_for(bot: Controller, test, timeout: float = 5.0) -> bool:
    """Poll a frame test: on GLaDOS the captured frame can lag the game by a second or more (2026-11-19: a frame
    1.5 s after Deposit's OK still showed the box)."""
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        if test(bot.capture.grab()):
            return True
        bot.kill.sleep(0.25)
    return False


def stash_gold_shown(frame: np.ndarray) -> bool:
    """The stash tab's gold box under the grid holds 3+ digits (0 and 19 end left of x 200; 681654 doesn't)."""
    g = cv2.cvtColor(frame[520:542, 200:295], cv2.COLOR_BGR2GRAY)
    return int((g > 150).sum()) > 0


def _dialog(bot: Controller, name: str) -> bool:
    return bot.find(name, region=(560, 250, 160, 80), threshold=0.8) is not None


def _withdraw_typed(bot: Controller, amount: int) -> bool:
    """Stash open on a tab with gold: the gold amount under the grid opens "Withdraw", prefilled with the most she
    can take; type `amount` instead and OK (live 2026-11-01, 2026-11-19). True if her carried gold shows after."""
    scfg = bot.cfg["stash"]
    if not _wait_for(bot, stash_gold_shown, 3):
        log.warning("withdraw: the stash tab shows no gold")
        return False
    bot.click(*scfg["gold_button"])
    if not _wait_for(bot, lambda f: _dialog(bot, "withdraw_dialog.png"), 3):
        log.warning("withdraw: no Withdraw box")
        return False
    for _ in range(8):  # clear the prefilled number
        bot.press("backspace")
        bot.kill.sleep(0.05)
    for ch in str(amount):
        bot.press(ch)
        bot.kill.sleep(0.05)
    bot.kill.sleep(0.3)
    bot.click(*scfg["withdraw_ok"])
    return _wait_for(bot, lambda f: not carried_gold_empty(f), 5)


def withdraw_gold(bot: Controller) -> bool:
    """After a revive failed for gold (logs/state.json gold_needed): take `stash.withdraw_gold` from the shared
    stash's gold (Stephen keeps it there, 2026-11-01). True if done."""
    from . import state

    if not state.load().get("gold_needed") or not open_stash(bot):
        return False
    scfg = bot.cfg["stash"]
    bot.click(*scfg["shared_tab"])
    bot.kill.sleep(0.4)
    ok = _withdraw_typed(bot, scfg["withdraw_gold"])
    bot.press("esc")
    bot.kill.sleep(0.4)
    state.save({**state.load(), "gold_needed": False, "withdrew_unspent": True})  # unverified: revive_merc finds out
    if ok:  # (up to that much: a smaller pile all comes out)
        log.info("withdrew up to %d gold from the shared stash", scfg["withdraw_gold"])
    else:  # 2026-11-24 11:33: "shows no gold", then "withdrew 200000" anyway
        log.warning("withdraw from the shared stash failed")
    return True


DEPOSIT_COIN = (1002, 530)  # the coin at the left of the inventory gold box (not the number: that's a tooltip)
DEPOSIT_OK = (545, 385)


def carried_gold_empty(frame: np.ndarray) -> bool:
    """The inventory gold box shows 0 (or one digit): nothing bright right of the first digit (live 2026-11-19:
    "0" ends at x 1032, "910000" at 1096)."""
    g = cv2.cvtColor(frame[520:542, 1040:1125], cv2.COLOR_BGR2GRAY)
    return int((g > 150).sum()) == 0


def deposit_gold(bot: Controller, force: bool = False) -> str | None:
    """Stephen 2026-11-19: once she carries the max (lk: gold piles stay under her, bot.gold_maxed), deposit to the
    shared stash, else her own stash, then take `stash.keep_gold` (200k) back out of the same stash. The Deposit box
    is prefilled with everything she carries and the bot can't read the number, hence all in, 200k out. Gold still
    carried after both deposits: both stashes are full: stop picking gold (bot.gold_full; logs/state.json) and retry
    every `stash.deposit_retry_hours`. Backstop: also due after `stash.deposit_after_picks` piles.
    Returns "shared", "personal", "full" or None (not due / stash didn't open)."""
    from . import state

    scfg = bot.cfg["stash"]
    if not scfg.get("deposit", True) and not force:  # features.gold_deposit
        return None
    st = state.load()
    full = st.get("gold_full", False)
    bot.gold_full = full
    picked = getattr(bot, "gold_since_deposit", 0)
    if not force:
        if full and time.time() - st.get("gold_full_at", 0) < scfg.get("deposit_retry_hours", 6) * 3600:
            return None
        if not full and not getattr(bot, "gold_maxed", False) and picked < scfg.get("deposit_after_picks", 200):
            return None
    if not (stash_shown(bot) or open_stash(bot)):
        return None
    where = None
    for tab in ("shared_tab", "personal_tab"):
        bot.click(*scfg[tab])
        bot.kill.sleep(0.4)
        if carried_gold_empty(bot.capture.grab()):
            break
        bot.click(*DEPOSIT_COIN)
        if not _wait_for(bot, lambda f: _dialog(bot, "deposit_dialog.png"), 3):
            log.info("deposit: no Deposit box on the %s (stash gold full?)", tab.split("_")[0])
            continue  # no box: nothing to click OK on (that spot is the town: she'd walk)
        bot.click(*DEPOSIT_OK)
        if _wait_for(bot, carried_gold_empty, 5):
            where = tab.split("_")[0]
            break
    left = not carried_gold_empty(bot.capture.grab())
    if where and scfg.get("keep_gold", 0):
        if not _withdraw_typed(bot, scfg["keep_gold"]):  # same tab is still up
            log.warning("deposit: the %d gold withdrawal didn't arrive", scfg["keep_gold"])
            bot.save_failure("keep_gold_withdraw")
    log.info("deposit: everything into the %s stash, %d taken back", where, scfg.get("keep_gold", 0) if where else 0)
    close_stash(bot)
    bot.gold_since_deposit = 0
    bot.gold_maxed = False
    bot.gold_misses = 0
    bot.gold_full = left
    if left:
        log.warning("deposit: shared and personal stash gold are full; not picking gold (retry in %s h)",
                    scfg.get("deposit_retry_hours", 6))
        bot.save_failure("gold_full")
    st = {**state.load(), "gold_full": left, "gold_full_at": time.time() if left else 0}
    if where == "shared":
        st["stash_gold_empty"] = False  # withdrawals for merc revives work again
    state.save(st)
    return "full" if left else where


def belt_needs_restock(bot: Controller) -> bool:
    """An empty belt slot and rejuvs left in the stash (what restock_belt would act on)."""
    from .vision.orbs import belt_slots

    from . import state

    bot.observe()
    return not all(belt_slots(bot.frame, bot.cfg["vision"]["belt"])) and not state.load().get("stash_rejuvs_empty")


def _stash_cell(frame: np.ndarray, pt) -> np.ndarray:
    x, y = pt
    return frame[y - 18:y + 18, x - 18:x + 18].copy()


def _has_potion(cell: np.ndarray) -> bool:
    """A rejuv stack's purple (empty stash cells are dark gray)."""
    hsv = cv2.cvtColor(cell, cv2.COLOR_BGR2HSV)
    return float(((hsv[..., 1] > 80) & (hsv[..., 2] > 60)).mean()) > 0.05


def heal_with_belt(bot: Controller, target: float, max_drinks: int = 3) -> bool:
    """Drink red potions from the belt (Ormus buys for the tunnels / Andariel) until life reads >= `target`. True if it
    does. Saves an Ormus hunt: his search walked her off and opened the game menu (2026-11-22 21:55)."""
    from .vision.orbs import belt_kinds, orb_pcts

    keys, belt = bot.cfg["hotkeys"]["potions"], bot.cfg["vision"]["belt"]
    hp = lambda: orb_pcts(bot.capture.grab(), bot.cfg["vision"]["orbs"])["hp"]  # noqa: E731  (bot.hp is stale in town)
    for _ in range(max_drinks):
        now = hp()
        if now >= target:
            bot.hp = now
            return True
        kinds = belt_kinds(bot.capture.grab(), belt)
        col = next((i for i, k in enumerate(kinds) if k == "hp"), None)
        if col is None:
            return False
        bot.press(keys[col])
        bot.kill.sleep(4.0)  # red potions heal over a few seconds
    bot.hp = hp()
    log.info("drank belt healing potions in town: HP %.0f%%", bot.hp)
    return bot.hp >= target


def drink_vendor_potions(bot: Controller) -> int:
    """Red/blue potions in the belt (Ormus buys from before): drink them in town so their columns take rejuvs.
    Stephen 2026-11-08: they aren't useful, sell them and never buy more; drinking frees the belt just the same and
    belt potions can't be sold from the belt. Returns potions drunk."""
    from .vision.orbs import belt_kinds

    keys, belt = bot.cfg["hotkeys"]["potions"], bot.cfg["vision"]["belt"]
    drunk = 0
    for _ in range(16):  # 4 columns x up to 4 deep
        kinds = belt_kinds(bot.capture.grab(), belt)
        col = next((i for i, k in enumerate(kinds) if k in ("hp", "mp")), None)
        if col is None:
            break
        bot.press(keys[col])
        bot.kill.sleep(0.6)  # the next one moves up into the visible slot
        drunk += 1
    if drunk:
        log.info("drank %d red/blue potion(s) in town to make room for rejuvs", drunk)
    return drunk


def restock_belt(bot: Controller) -> int:
    """If any visible belt slot is empty, open the stash (next to the town WP) and shift-click
    Full Rejuvenation Potions from the Materials tab until the belt row is full. Returns potions moved."""
    from .vision.orbs import belt_slots

    from . import state

    scfg = bot.cfg["stash"]
    belt = bot.cfg["vision"]["belt"]
    if not bot.cfg.get("meph", {}).get("buy_mana") and not getattr(bot, "keep_vendor_potions", False):
        drink_vendor_potions(bot)  # the tunnels keep their bought healing potions (Stephen 2026-11-13)
    bot.observe()
    if all(belt_slots(bot.frame, belt)):
        return 0
    if state.load().get("stash_rejuvs_empty"):  # 4 s a run for nothing (bot/supplies.py)
        return 0
    if not open_stash(bot):
        return 0
    bot.click(*scfg["materials_tab"])
    bot.kill.sleep(0.5)
    # Watch the stash stack, not the belt: shift-click fills hidden rows of columns that already hold potions,
    # so the visible row often doesn't change (2026-11-02: read as "stash slot empty" -> 0-1 potions a restock,
    # empty belts in Meph fights). A click that changes the stack's picture (its count) moved a potion; one that
    # doesn't means the belt is full, or that stack is gone (no purple left) -> the next stack (Rejuvs).
    moved = 0
    slots = list(scfg["rejuv_slots"])
    for _ in range(scfg.get("max_potions", 16) + len(slots)):
        if not slots:
            break
        bot.input.move(1270, 590)
        bot.kill.sleep(0.15)
        before = _stash_cell(bot.capture.grab(), slots[0])
        if not _has_potion(before):
            slots.pop(0)
            continue
        bot.input.key_down("shift")
        bot.kill.sleep(0.05)
        bot.click(*slots[0])
        bot.kill.sleep(0.05)
        bot.input.key_up("shift")
        bot.input.move(1270, 590)
        bot.kill.sleep(0.35)
        after = _stash_cell(bot.capture.grab(), slots[0])
        if int((np.abs(after.astype(np.int16) - before.astype(np.int16)).max(axis=2) > 40).sum()) < 8:
            break  # nothing moved: the belt is full
        moved += 1
    dry = supplies.restocked(moved, slots_gone=not slots)
    if dry:  # the Materials tab as she saw it: why zero potions moved
        bot.observe()
        bot.save_failure("restock_dry")
        log.warning("stash is out of rejuvs; no more restocks until some are stashed or the next session")
    bot.press("esc")
    bot.kill.sleep(0.5)
    log.info("restocked belt with %d potions", moved)
    return moved


def _ctrl_click(bot: Controller, x: int, y: int) -> None:
    bot.input.key_down("ctrl")
    bot.kill.sleep(0.05)
    bot.click(x, y)
    bot.kill.sleep(0.05)
    bot.input.key_up("ctrl")
    bot.kill.sleep(0.3)


def _drink_potions(bot: Controller, cells) -> int:
    """Inventory open: right-click (drink) every healing / mana potion among `cells`. Returns how many."""
    from .vision.inventory import cell_center, potion_kind

    f = bot.capture.grab()
    pots = [c for c in cells if potion_kind(f, *c)]
    for c in pots:
        bot.click(*cell_center(*c), "right")
        bot.kill.sleep(0.4)
    if pots:
        log.warning("drank %d potion(s) found in the inventory instead of stashing them: %s", len(pots), pots)
    return len(pots)


def _key_template(bot: Controller) -> np.ndarray:
    tpl = bot._templates.get("inv_key.png")
    if tpl is None:
        tpl = bot._templates["inv_key.png"] = cv2.imread(str(ASSETS / "inv_key.png"))
    return tpl


def _scan_inventory(bot: Controller, wait_open: bool = False) -> dict:
    """`wait_open`: the inventory was just opened, so poll until its panel shows. 2026-11-19/20: a frame from before
    the panel was drawn (GLaDOS frames lag) read every cell as loot, 0 empty, and the stowaway Ctrl+clicked the key
    stack into shared page 1 with the real loot (4 stacks in one night)."""
    from .vision.inventory import inventory_open, protected_cells, scan

    bot.input.move(640, 600)  # no tooltip over the grid
    bot.kill.sleep(0.15)
    frame = bot.capture.grab()
    if wait_open:
        t0 = time.monotonic()
        while not inventory_open(frame) and time.monotonic() - t0 < 3.0:
            bot.kill.sleep(0.25)
            frame = bot.capture.grab()
        if not inventory_open(frame):
            log.warning("inventory scan: the inventory panel isn't showing")
        bot.kill.sleep(0.15)  # the header draws first: one more frame for the grid
        frame = bot.capture.grab()
    return scan(frame, _key_template(bot), protected_cells(bot.cfg["inventory"]["protected"]))


LOOT_CSV = ROOT / "logs" / "loot.csv"
REJUV_SCORE = 0.8  # label_rejuv.png ("Rejuvenation") in stash tooltips: 1.00 on rejuvs, <= 0.45 on runes/charms


def _is_charm(frame: np.ndarray, x: int, y: int) -> bool:
    """The tooltip says "... Charm" (name or base type line: Gheed's Fortune goes with the charms too)."""
    from .vision.labels import has_word

    crop = frame[max(0, y - 420) : y, max(0, x - 300) : x + 300]
    return has_word(cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY), "word_charm.png")


def _is_stack_item(frame: np.ndarray, x: int, y: int) -> bool:
    """The tooltip says "Ctrl + Left Click to Move to Stack Tab": gems, skulls, runes, essences. A full stack leaves
    it in the inventory, which says nothing about room on the stash pages. 2091 saved tooltips: 1.00 or <= 0.62."""
    from .vision.labels import has_word

    crop = frame[max(0, y - 420) : y, max(0, x - 300) : x + 300]
    return has_word(cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY), "word_stack_tab.png")


def _is_orange(bot: Controller, frame: np.ndarray, x: int, y: int) -> bool:
    """Orange name: a rune or an essence."""
    from .vision.tooltip import name_kind

    colored = {k: v for k, v in bot.cfg["vision"]["labels"].items() if k != "white"}
    return name_kind(frame, x, y, colored) == "rune"


def _is_rejuv(bot: Controller, frame: np.ndarray, x: int, y: int) -> bool:
    tpl = bot._templates.get("label_rejuv.png")
    if tpl is None:
        tpl = bot._templates["label_rejuv.png"] = cv2.imread(str(ASSETS / "label_rejuv.png"))
    crop = frame[max(0, y - 420) : y, max(0, x - 300) : x + 300]
    return float(cv2.matchTemplate(crop, tpl, cv2.TM_CCOEFF_NORMED).max()) >= REJUV_SCORE


def _log_loot(items: list[str]) -> None:
    """Append stashed items to logs/loot.csv (time, item) so Stephen can see what the bot found."""
    import time

    if not items:
        return
    LOOT_CSV.parent.mkdir(exist_ok=True)
    with open(LOOT_CSV, "a") as f:
        for it in items:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')},{it}\n")
    log.info("stashed: %s", ", ".join(items))


def _save_tooltip(bot: Controller, x: int, y: int) -> np.ndarray:
    """Hover an inventory item and keep its tooltip (logs/loot/<time>.png): names unique rings.
    Returns the frame."""
    import time

    bot.input.move(x, y)
    bot.kill.sleep(0.35)
    out = LOOT_CSV.parent / "loot"
    out.mkdir(parents=True, exist_ok=True)
    frame = bot.capture.grab()
    cv2.imwrite(str(out / f"{time.strftime('%Y%m%d-%H%M%S')}_{x}_{y}.png"), frame[:, 400:1280])
    return frame


def count_keys(bot: Controller) -> int | None:
    """Keys in the inventory, as a lower bound (vision/durability.key_count: 12, 11, 10, 3 = "3-9",
    2, 1 per stack, summed). None if there's no key stack. The estimate in logs/state.json drifts
    (one pickup can be several keys), so check before buying."""
    from .vision.durability import key_count
    from .vision.inventory import cell_center

    bot.press(bot.cfg["hotkeys"]["inventory"])
    bot.kill.sleep(0.35)
    try:
        keys = _scan_inventory(bot, wait_open=True)["key"]
        total = None
        for cell in keys:
            bot.input.move(*cell_center(*cell))
            bot.kill.sleep(0.35)
            n = key_count(bot.capture.grab())
            total = (total or 0) + (n or 0)
        return total
    finally:
        bot.input.move(640, 600)
        bot.press(bot.cfg["hotkeys"]["inventory"])
        bot.kill.sleep(0.2)


def durability_ok(bot: Controller) -> bool:
    """Hover each equipped item (inventory open) and compare "Durability: X of Y" (vision/durability.py).
    False if any item is below full. Items without a durability line (or no tooltip) don't count."""
    from .vision.durability import durability_full

    bot.press(bot.cfg["hotkeys"]["inventory"])
    bot.kill.sleep(0.35)
    worn = []
    try:
        for name, (x, y) in bot.cfg["inventory"]["equipment"].items():
            bot.input.move(x, y)
            bot.kill.sleep(0.35)
            if durability_full(bot.capture.grab()) is False:
                worn.append(name)
    finally:
        bot.input.move(640, 600)
        bot.press(bot.cfg["hotkeys"]["inventory"])
        bot.kill.sleep(0.2)
    if worn:
        log.info("durability below full: %s", ", ".join(worn))
    return not worn


def _spill_to_shared_pages(bot: Controller, spill: list, left: list) -> list:
    """Shared page 1 and the personal tab are full: try pages 5, 4, 3, 2 (Stephen sorts those, so last; at ~40 items
    an hour a full stash would otherwise strand Mephisto's drops), then back to page 1. Returns what's still left."""
    scfg = bot.cfg["stash"]
    bot.click(*scfg["shared_tab"])
    bot.kill.sleep(0.4)
    for _ in range(4):
        bot.click(*scfg["shared_next_page"])
        bot.kill.sleep(0.15)
    for page in range(5, 1, -1):
        log.info("stowaway: %d item(s) to try on shared page %d", len(spill), page)
        for cell in spill:
            _ctrl_click(bot, *cell_center_of(cell))
        left = _scan_inventory(bot)["other"]
        spill = [cell for cell in spill if cell in left]
        if not spill:
            break
        bot.click(*scfg["shared_prev_page"])
        bot.kill.sleep(0.3)
    for _ in range(4):
        bot.click(*scfg["shared_prev_page"])
        bot.kill.sleep(0.15)
    return left


def _loot_charm_names(d2s: dict | None, inv: dict) -> dict:
    """{cell: {cells, what}} for loot charms, from the save (they're unidentified): names for loot.csv. Nothing is
    dropped: 2026-11-27/28 a junk-charm drop step here took the item six columns right of its target every time (Stephen's
    +1 Cold skiller, his Town Portal tome, the Horadric Cube) and never the charm. Removed; see drop_cells' check."""
    from . import charms

    if d2s is None or not inv["other"]:
        return {}
    try:
        return charms.sort(d2s, inv["other"], charms.KEEP_ALL)[1]
    except Exception as e:  # noqa: BLE001  names only
        log.warning("charms: not named (%s)", e)
        return {}


def _read_save(bot: Controller) -> dict | None:
    """The character's save as the last game left it (read-only); None if it can't be read."""
    from . import charms

    try:
        return charms.read_save(bot.cfg)
    except Exception as e:  # noqa: BLE001
        log.warning("save not read: %s", e)
        return None


def check_own_items(bot: Controller, d2s: dict | None) -> None:
    """Stop the session if anything of Stephen's (his items in the session-start inventory, run.protect_own_items) is
    gone from the save. Catches a loss one game later whatever caused it (2026-11-28: one bad drop step lost three of his
    items over a night and nothing noticed). Trips the kill switch: the supervisor stays stopped until he looks."""
    from .mf import inventory_items, with_corpse

    own = bot.cfg["inventory"].get("own_items")
    if not own or d2s is None:
        return
    have = set(inventory_items(with_corpse(d2s)))
    missing = [tuple(i) for i in own if tuple(i) not in have]
    if missing:
        bot.save_failure("own_items_missing")
        log.error("Stephen's items are gone from the inventory (save): %s", missing)
        bot.kill.trip(f"Stephen's inventory items are gone from the save: {missing}; stopped until he looks",
                      kind="f12")
        bot.kill.check()


def cell_center_of(cell: tuple[int, int]) -> tuple[int, int]:
    from .vision.inventory import cell_center

    return cell_center(*cell)


def stowaway(bot: Controller, stash: bool = True) -> dict | None:
    """At the stash stop: Ctrl+click loot (runes, unique rings: anything outside Stephen's protected
    cells that isn't a key) into the stash, then drop key stacks beyond one (pickups add whole stacks;
    2026-10-26 eight full stacks had filled the inventory). Runes auto-route to the Runes tab; the rest
    goes to shared page 1. An extra key stack means the kept one is full, so keys_left becomes 12.
    `stash=False` (no stash nearby, e.g. the A4 spawn): keys only; None if there's loot for the stash."""
    from . import state
    from .vision.inventory import cell_center, is_empty, is_key, runes_added

    bot.press(bot.cfg["hotkeys"]["inventory"])
    bot.kill.sleep(0.35)
    inv = _scan_inventory(bot, wait_open=True)
    if _drink_potions(bot, inv["other"]):  # never stash a bought potion (Stephen 2026-11-13: 8 went to shared page 1)
        inv = _scan_inventory(bot, wait_open=True)
    bot.press(bot.cfg["hotkeys"]["inventory"])
    bot.kill.sleep(0.2)
    d2s = _read_save(bot)
    check_own_items(bot, d2s)
    kept_charms = _loot_charm_names(d2s, inv)
    if inv["other"] and not stash:
        return None
    done = {"stashed": 0, "dropped": 0}
    loot_cells = set(inv["other"])

    def still_there() -> list:
        """Loot cells still occupied. Only cells that held loot before the stash opened count: 2026-11-09 06:31
        a rescan saw 13 "items" (11 of them cells that were empty) and the session stopped on a stash that had
        plenty of room."""
        return [cell for cell in _scan_inventory(bot)["other"] if cell in loot_cells]

    if inv["other"]:
        if open_stash(bot):
            scfg = bot.cfg["stash"]
            bot.click(*scfg["runes_tab"])  # before/after shots of the Runes tab name the runes
            bot.input.move(640, 600)
            bot.kill.sleep(0.4)
            runes_before = bot.capture.grab()
            tab = None
            items = charms = 0
            charm_names, moved = [], set()
            rejuv_cells = set()
            stack_cells, keep_cells = set(), set()
            for i, (c, r) in enumerate(inv["other"]):
                if (c, r) in moved:  # the rest of a charm stashed above (a lagging frame still showed it: counted 3x)
                    continue
                if i:  # a grand/large charm fills 2-3 cells: its other cells are empty once it's stashed
                    bot.input.move(640, 600)
                    bot.kill.sleep(0.15)
                    if is_empty(bot.capture.grab(), c, r):
                        continue
                tip = _save_tooltip(bot, *cell_center(c, r))
                if is_key(tip, c, r, _key_template(bot)):  # the scan's frame was wrong: never stash keys
                    log.warning("stowaway: (%d, %d) is a key stack, not loot; leaving it", c, r)
                    inv["key"].append((c, r))
                    loot_cells.discard((c, r))
                    continue
                charm = _is_charm(tip, *cell_center(c, r))
                if _is_rejuv(bot, tip, *cell_center(c, r)):
                    rejuv_cells.add((c, r))
                elif _is_stack_item(tip, *cell_center(c, r)):
                    stack_cells.add((c, r))
                    if _is_orange(bot, tip, *cell_center(c, r)):
                        keep_cells.add((c, r))
                want = "personal_tab" if charm else "shared_tab"
                if tab != want:
                    bot.click(*scfg[want])
                    bot.kill.sleep(0.4)
                    tab = want
                _ctrl_click(bot, *cell_center(c, r))
                items += 1
                charms += charm
                if charm:
                    k = kept_charms.get((c, r)) or {}
                    charm_names.append(k.get("what"))
                    moved |= k.get("cells", set())
            left = still_there()
            retry = [cell for cell in left if cell in stack_cells]
            if retry:  # one more try, so that a missed click isn't taken for a full stack
                for cell in retry:
                    _ctrl_click(bot, *cell_center(*cell))
                left = still_there()
            spill = supplies.needs_a_page(left, rejuv_cells, stack_cells)
            if not spill:
                bot.stash_full_strikes = 0  # everything fit: a lone "full" before was a misread
            if spill:  # that tab is full: try the other one (Stephen clears both between sessions, 2026-10-31)
                other = "shared_tab" if tab == "personal_tab" else "personal_tab"
                log.info("stowaway: %d item(s) didn't fit; trying the %s", len(spill), other.replace("_", " "))
                bot.click(*scfg[other])
                bot.kill.sleep(0.4)
                for cell in spill:
                    _ctrl_click(bot, *cell_center(*cell))
                left = still_there()
                spill = supplies.needs_a_page(left, rejuv_cells, stack_cells)
                if not spill:
                    bot.stash_full_strikes = 0
                if spill and not getattr(bot, "stash_full", False):  # once full it stays full: no tour every game
                    bot.save_failure("stowaway_spill")  # what "didn't fit" looked like
                    left = [cell for cell in _spill_to_shared_pages(bot, spill, left) if cell in loot_cells]
                    full_now = bool(supplies.needs_a_page(left, rejuv_cells, stack_cells))
                    # Two stash visits in a row (different games) must agree before the session stops: one
                    # misread rescan stopped a whole night once (2026-11-09 06:31, Stephen asked for a guard).
                    bot.stash_full_strikes = getattr(bot, "stash_full_strikes", 0) + 1 if full_now else 0
                    bot.stash_full = bot.stash_full_strikes >= 2
                    if full_now and not bot.stash_full:
                        log.warning("stowaway: %d item(s) didn't fit anywhere; checking again next game", len(left))
            done["stashed"] = max(0, items - len(left))
            bot.click(*scfg["runes_tab"])
            bot.input.move(640, 600)
            bot.kill.sleep(0.4)
            runes = runes_added(runes_before, bot.capture.grab())
            unread = 0
            if len(runes) > done["stashed"]:  # the "before" frame wasn't the Runes tab: all 33 slots "changed"
                log.warning("stowaway: %d rune slots changed for %d stashed item(s); names not read", len(runes),
                            done["stashed"])  # (2026-11-08 18:11: loot.csv got El..Zod for 4 items)
                runes, unread = [], -1
            stuck = [cell for cell in left if cell in rejuv_cells]  # their Materials stack is at 99
            rejuvs = len(rejuv_cells) - len(stuck)
            others = done["stashed"] - len(runes) - charms - rejuvs
            if unread:
                others, unread = 0, max(0, done["stashed"] - charms - rejuvs)
            full_stacks = [cell for cell in left if cell in stack_cells and cell not in keep_cells]
            _log_loot([f"{n} Rune" for n in runes]
                      + [f"Charm to personal tab: {d}" if d else "Charm to personal tab" for d in charm_names]
                      + ["Rejuvenation Potion to Materials tab"] * rejuvs + ["item to shared tab"] * max(0, others)
                      + ["dropped: its stash stack is full"] * len(full_stacks)
                      + ["item stashed (rune or other, name not read)"] * unread)
            done["runes"] = runes
            left = [cell for cell in left if cell not in rejuv_cells and cell not in full_stacks]
            if left:
                if not getattr(bot, "stash_full", False):
                    bot.save_failure("stowaway_left_items")
                log.warning("stowaway: %d item(s) stayed in the inventory (stash page full?): %s", len(left), left)
            bot.press("esc")
            bot.kill.sleep(0.4)
            if rejuv_cells:
                # a stash stack holds 99 (Stephen 2026-10-31): once full, stop picking spares until a restock
                # takes some out, and drop the ones that didn't fit
                st = {**state.load(), "rejuv_stash_full": bool(stuck)}
                state.save(supplies.after_stowing(st, rejuvs, bool(stuck)))
            if stuck:
                log.info("stowaway: rejuv stack full (99); dropping %d spare rejuv(s), no spares until a restock",
                         len(stuck))
                drop_cells(bot, stuck, "spare rejuvs")
                bot.kill.sleep(0.2)
            if full_stacks:
                if not getattr(bot, "full_stack_seen", False):  # one frame a session: shows what the game did
                    bot.full_stack_seen = True
                    bot.save_failure("stack_full_dropping")
                log.warning("stowaway: stack full, dropping %d item(s); tooltips in logs/loot", len(full_stacks))
                drop_cells(bot, full_stacks, "full-stack items")
    keys = inv["key"]
    st = state.load()
    if len(keys) > 1:
        kept = tuple(st.get("key_cell") or ())
        kept = kept if kept in keys else keys[0]
        done["dropped"] += drop_cells(bot, [cell for cell in keys if cell != kept], "spare key stacks")
        bot.press(bot.cfg["hotkeys"]["inventory"])
        bot.kill.sleep(0.35)
        still = _scan_inventory(bot, wait_open=True)["key"]
        bot.press(bot.cfg["hotkeys"]["inventory"])
        bot.kill.sleep(0.2)
        if len(still) > 1:
            log.warning("stowaway: %d key stacks still in the inventory", len(still))
        bot.keys_left = bot.cfg["town"]["keys_full"]
        st = {**st, "key_cell": list(kept), "keys_left": bot.keys_left}
    elif len(keys) == 1:
        st = {**st, "key_cell": list(keys[0])}
    else:
        bot.keys_left = 0
        st = {**st, "key_cell": None, "keys_left": 0}
    state.save(st)
    log.info("stowaway: stashed %d, dropped %d key stack(s), %d free cells", done["stashed"], done["dropped"],
             len(inv["empty"]) + done["stashed"] + done["dropped"])
    return done


ARRIVAL_CHANGED = 0.05  # share of changed pixels: town -> LK measured 0.20, same spot with NPCs moving 0.002


def arrived(town_view: np.ndarray, frame: np.ndarray) -> bool:
    """The view's right half (the waypoint panel covers the left) no longer shows the town."""
    a, b = town_view[:560, 700:], frame[:560, 700:]
    return float((np.abs(a.astype(np.int16) - b).max(axis=2) > 40).mean()) > ARRIVAL_CHANGED


def wait_arrival(bot: Controller, town_view: np.ndarray, timeout: float = 30) -> None:
    """After picking a waypoint the town frame lingers a moment, then a loading screen shows,
    often too briefly to catch. Done once we're in game after a loading screen, or the view changed."""
    deadline = bot.clock() + timeout
    loaded = False
    while True:
        s = bot.observe()
        loaded = loaded or s == "loading"
        if s == "in_game" and loaded:
            return
        if s == "in_game" and arrived(town_view, bot.frame):
            # town_view has the WP menu up, so the menu closing alone reads as "changed": a loading screen can
            # still be on its way (2026-11-08 18:08: the area check ran on it, "arrived somewhere else")
            settle = bot.clock() + 1.5
            while bot.clock() < min(settle, deadline):
                if bot.observe() == "loading":
                    loaded = True
                    break
                bot.kill.sleep(0.05)
            if not loaded:
                return
            continue
        if bot.clock() >= deadline:
            bot.save_failure(f"no_arrival_{s}")
            raise BotError(f"waypoint travel: no arrival after {timeout}s; last state {s!r}")
        bot.kill.sleep(0.05)


def town_to_lower_kurast(bot: Controller, arrived_check=None, stow: bool = False) -> None:
    town_to_wp(bot, "wp_lower_kurast", "area_lower_kurast.png", arrived_check, stow)


WP_TAB = {"wp_lost_city": "wp_tab_act2", "wp_arcane_sanctuary": "wp_tab_act2", "wp_black_marsh": "wp_tab_act1",
          "wp_outer_cloister": "wp_tab_act1",
          "wp_catacombs_2": "wp_tab_act1", "wp_worldstone_2": "wp_tab_act5",
          "wp_halls_of_pain": "wp_tab_act5"}  # ui points not on the Act III tab -> their tab


def town_to_wp(bot: Controller, dest: str, area: str | None, arrived_check=None, stow: bool = False) -> None:
    """A3 spawn -> waypoint -> `dest` (a ui point on the Act III tab). `arrived_check`: optional quick
    test that we're there (e.g. the LK route's map fingerprint); when it passes, the slower automap
    area-name check (`area` template; None = skip) is skipped."""
    tcfg = bot.cfg["town"]
    bot.wait_for("in_game", 10)
    cast_buffs(bot)
    gave_up = walk_chain(bot, tcfg["route"], tcfg["route_disp"]) if tcfg.get("route_disp") else 0
    if gave_up is not None:  # roughly where that leg would have ended; fix_route_end corrects the rest
        walk_route(bot, tcfg["route"][gave_up:] if tcfg.get("route_disp") else tcfg["route"])
    restock_belt(bot)
    if withdraw_gold(bot):
        bot.merc_wait, bot.merc_fails = 0, 0  # revive on the next run
    if stow:
        stowaway(bot)
    deposit_gold(bot)
    from .cubing import cube_if_due
    cube_if_due(bot)
    fix_route_end(bot)  # after the restock: opening the stash walks us ~(160, 110) px to it
    open_town_wp(bot, tcfg)
    town_view = bot.capture.grab()
    if dest in WP_TAB:  # another act's waypoint: switch tabs first (the panel opens on Act III)
        bot.click_ui(WP_TAB[dest])
        bot.kill.sleep(0.4)
    bot.click_ui(dest)
    wait_arrival(bot, town_view)
    bot.guard(True)  # out of town from here on
    bot.wait_still(timeout=5)
    if not (arrived_check and arrived_check()) and area and not check_area(bot, area):
        bot.save_failure(f"not_at_{dest}")
        raise BotError(f"waypoint {dest}: arrived somewhere else")
    log.info("arrived at %s (HP %.0f%% MP %.0f%%)", dest, bot.hp or 0, bot.mp or 0)


# --- Act 4 starts --------------------------------------------------------------------------------
# A new game starts in the town of the act the character was saved in. Clean LK runs end with the
# LK waypoint -> Pandemonium Fortress, so the next game spawns 1.6 s from a waypoint instead of the
# ~12 s Kurast Docks walk (live 2026-10-27). Town upkeep (stash, Ormus, Hratli, Asheara) stays in
# Act 3: an Act 4 spawn that needs it takes the waypoint to Kurast Docks and starts a fresh game.

def spawn_act(bot: Controller) -> int:
    """4 if the Pandemonium Fortress waypoint is in view (it is from the A4 spawn), 1 if the Rogue
    Encampment spawn view is (Stephen played and ended in Act 1, 2026-10-31), else 3."""
    if find_a4_wp(bot):
        return 4
    if bot.find("a1_spawn.png", (120, 0, 560, 300), 0.75):
        return 1
    if bot.find("a1_wp.png", (0, 0, 1280, 600), 0.6):  # another spot in the Rogue Encampment, its waypoint in view
        return 1                                       # (2026-11-22 22:04: the A3 town walk ran here)
    if bot.find("a2_spawn.png", (0, 0, 1280, 450), 0.75):  # Warriv's caravan, Lut Gholein (spawns vary a bit)
        return 2
    if bot.find("a5_spawn.png", (0, 0, 1280, 450), 0.85):  # Harrogath (other towns reach 0.73)
        return 5
    named = town_by_area_name(bot)
    if named is not None:  # a Rogue Encampment spot none of the views know (2026-11-23 02:32: the Act 3 walk to
        return named       # Asheara ran into the camp's palisade corner); Harrogath with the merc in front of the
                           # tower the a5_spawn view keys on (2026-11-26 13:03: read as Act 3, the Kurast walk ran)
    last = getattr(bot, "act", None)
    if last in (1, 2, 4, 5):
        # nothing recognized: a new game starts in the act the last one ended in (15:38: area name unread, assumed
        # Act 3, and the Act 3 walk to Ormus ran in the Rogue Encampment)
        log.info("act not recognized; the last game was in act %d", last)
        return last
    return 3


def town_by_area_name(bot: Controller) -> int | None:
    """1 / 3 from the area name in the automap info ("Rogue Encampment" / "Kurast Docks"; templates area_town_a1.png,
    area_town_a3.png), None if neither matches or there are no templates. Toggles the automap on and back off."""
    from .durance import area_score
    from .vision.screen import ASSETS

    names = {a: f"town_a{a}" for a in (1, 3, 5) if (ASSETS / f"area_town_a{a}.png").exists()}
    if not names:
        return None
    from .durance import map_text_open

    bot.press("tab")
    bot.kill.sleep(0.4)
    f = bot.capture.grab()
    for _ in range(6):  # Proton shows the map late: 0.6 s read nothing (15:38, scores 0.12 / 0.17)
        if map_text_open(f):
            break
        bot.kill.sleep(0.25)
        f = bot.capture.grab()
    bot.press("tab")
    automap_closed(bot)
    scores = {a: area_score(f, n) for a, n in names.items()}
    best = max(scores, key=scores.get)
    log.info("town by area name: %s", {a: round(v, 2) for a, v in scores.items()})
    return best if scores[best] >= 0.8 else None


def automap_closed(bot: Controller, wait: float = 2.0, poll: float = 0.15) -> bool:
    """After the closing Tab: wait until the automap's info text is gone before walking (it replaced a blind 0.2 s
    sleep; Proton puts the map up late, so a late close would leave the overlay under the walk's odometry). Suspected
    for 3 LK fails in 50 min on 2026-11-24, but the next runs logged no slow close: the Kurast Docks leg-0 stalls are
    the rubble by the spawn (same frames on 11-20). Still up after `wait` (the first Tab was never seen, so the second
    one opened it): Tab once more."""
    from .durance import map_text_open

    t0 = bot.clock()
    for attempt in range(2):
        t_end = bot.clock() + wait
        while True:
            bot.kill.sleep(poll)
            if not map_text_open(bot.capture.grab()):
                if bot.clock() - t0 > 2 * poll + 0.05:
                    log.info("automap took %.1f s to close", bot.clock() - t0)
                return True
            if bot.clock() >= t_end:
                break
        log.info("automap still up %.1f s after Tab: Tab again", wait)
        bot.press("tab")
    return False


A1_WALK = (1150, 560)  # one click from the A1 spawn brings the waypoint into view (fixed map, live 2026-10-31)


def open_a1_wp(bot: Controller) -> None:
    """Rogue Encampment spawn -> open its waypoint. The waypoint is ~560 px away at the end: walking there takes longer
    than the 5 s first allowed (2026-11-14 08:00), so wait 8 s and click again if the menu didn't open."""
    inventory_panel(bot, False)  # a weapon-set check that read None left it open over the waypoint (2026-11-22 20:56)
    if bot.find("a1_wp.png", (0, 0, 1280, 600), 0.6) is None:  # already in view from some spawns: don't walk off
        # a second look first: 12-04 01:14 a1town.back_to_wp had just seen it ("back at the waypoint: yes") and this
        # look missed it, so the spawn walk below took Smoked off to Akara and the run failed
        bot.kill.sleep(0.6)
        if bot.find("a1_wp.png", (0, 0, 1280, 600), 0.55) is None:
            bot.save_failure("a1_wp_first_look")
            bot.click(*A1_WALK)
            bot.kill.sleep(2.5)
    for attempt in range(3):
        loc = bot.find("a1_wp.png", (0, 0, 1280, 600), 0.6)
        for step in ((1220, 300), (640, 560)) if loc is None else ():  # cut off at an edge from some spawn spots
            bot.click(*step)                                            # (2026-11-23 07:54: its blue flame at the
            bot.kill.sleep(2.0)                                         # right edge): walk that way, look again
            loc = bot.find("a1_wp.png", (0, 0, 1280, 600), 0.6)
            if loc is not None:
                break
        if loc is None:
            bot.save_failure("a1_wp_not_found")
            raise BotError("Act 1 waypoint not visible")
        wx, wy = loc[0] + 62, loc[1] + 32
        dx, dy = wx - 640, wy - 330
        if math.hypot(dx, dy) > 350:  # far: one long click got her stuck by the tent and torches (2026-11-14 08:02);
            # walk part of the way over open ground first, then click the waypoint from closer
            bot.click(int(640 + dx * 0.6), int(min(560, 330 + dy * 0.6)))
            bot.kill.sleep(1.8)
            loc = bot.find("a1_wp.png", (0, 0, 1280, 600), 0.6) or loc
            wx, wy = loc[0] + 62, loc[1] + 32
        bot.click(wx, wy)
        try:
            bot.wait_for("wp_menu", 8)
            return
        except BotError:
            log.info("Act 1 waypoint: menu not open after click %d", attempt + 1)
    raise BotError("Act 1 waypoint menu didn't open")


def leave_act1(bot: Controller) -> None:
    """A1 spawn -> waypoint to Kurast Docks -> save & exit -> new game (spawns in Act 3)."""
    from .lifecycle import create_game, save_and_exit

    log.info("spawned in Act 1: waypoint to Act 3")
    open_a1_wp(bot)
    wp_travel(bot, "wp_tab_act3", "wp_town")
    save_and_exit(bot)
    create_game(bot, bot.cfg["game"]["difficulty"])
    bot.wait_for("in_game", 10)


def act1_to(bot: Controller, dest: str) -> None:
    """From the Rogue Encampment spawn: buffs, its waypoint, `dest` (a waypoint point on its WP_TAB tab, Act I by
    default; Worldstone Keep Level 2 is on Act V), out of town. Pit games end in Act 1, so the next one spawns there."""
    cast_buffs(bot)
    open_a1_wp(bot)
    wp_travel(bot, WP_TAB.get(dest, "wp_tab_act1"), dest)
    bot.guard(True)
    bot.wait_still(timeout=5)
    log.info("arrived at %s from Act 1 (HP %.0f%% MP %.0f%%)", dest, bot.hp or 0, bot.mp or 0)


# Lut Gholein spawn -> waypoint: walk clicks found by tools/town_probe.py (2026-11-02): north through the palm
# square, north-east to the bazaar, north to Atma's tavern / the stash, then west and south-west. The town is
# fixed; the waypoint (a2_wp.png) shows at ~(175, 410) at the end. Checked after every click: stop when seen.
A2_WALK = [(640, 60), (640, 60), (640, 60), (1100, 200), (1100, 200), (1100, 150), (1100, 150), (1100, 150),
           (640, 60), (640, 60), (900, 60), (900, 60), (200, 330), (200, 330), (200, 500), (200, 500),
           # spawns vary, so the walk drifts: keep looking around the spot (it's west / south-west of the stash)
           (200, 400), (200, 400), (400, 560), (200, 550), (100, 330), (640, 560)]  # y <= 560: the HUD starts at 595
A2_WP_CLICK = (75, 45)  # from the template's top-left to the waypoint's centre


# Harrogath spawn -> waypoint: two clicks down-left (found 2026-11-02); a5_wp.png at ~(400, 490), just above the HUD
A5_WALK = [(250, 540), (250, 540), (250, 540), (400, 540), (150, 450)]
A5_WP_CLICK = (100, 62)


def free_cells(bot: Controller) -> int:
    """Empty inventory cells outside Stephen's protected ones (opens and closes the inventory)."""
    bot.press(bot.cfg["hotkeys"]["inventory"])
    bot.kill.sleep(0.35)
    inv = _scan_inventory(bot, wait_open=True)
    # closed and checked: after a blind toggle + 0.2 s the panel was still drawn, the Act 1 automap step pressed Esc
    # for it, the panel went anyway and that Esc opened the game menu (2026-11-25 04:27, "automap won't show")
    inventory_panel(bot, False)
    return len(inv["empty"])


def _town_wp_by_walk(bot: Controller, act: int, walk, template: str, click_off, then=None) -> None:
    """Walk `walk` (clicks), looking for `template` after each; click it; then `then` with the panel open
    (default: waypoint to Kurast Docks -> save & exit -> new game (Act 3))."""
    then = then or _wp_to_act3
    from .lifecycle import create_game, save_and_exit

    log.info("spawned in Act %d: walking to its waypoint", act)
    vroot = ROOT / "maps" / "towns" / f"a{act}"
    if (vroot / "index.json").exists():
        # the town's view map (tools/town_map.py): find where we are, steer to the waypoint from any spawn
        from .townnav import walk_to_target
        from .vision.viewmap import ViewMap

        def seen():
            loc = bot.find(template, (0, 0, 1280, 600), 0.75)
            return (loc[0] + click_off[0], loc[1] + click_off[1]) if loc else None

        walk_to_target(bot, ViewMap.load(vroot), "wp", walk=walk, seen=seen)
        then(bot)
        return
    loc = None
    for x, y in walk:
        bot.click(x, y)
        bot.kill.sleep(2.5)
        loc = bot.find(template, (0, 0, 1280, 600), 0.7)
        if loc is not None:
            break
    if loc is None:
        bot.save_failure(f"a{act}_wp_not_found")
        raise BotError(f"Act {act} waypoint not found along the walk")
    for attempt in range(3):
        bot.click(loc[0] + click_off[0], loc[1] + click_off[1])
        try:
            bot.wait_for("wp_menu", 5)
            break
        except BotError:
            loc = bot.find(template, (0, 0, 1280, 600), 0.6) or loc
    else:
        raise BotError(f"Act {act} waypoint menu didn't open")
    then(bot)


def _wp_to_act3(bot: Controller) -> None:
    """Waypoint panel open in another act's town: Kurast Docks, save & exit, new game (it spawns in Act 3)."""
    from .lifecycle import create_game, save_and_exit

    wp_travel(bot, "wp_tab_act3", "wp_town")
    save_and_exit(bot)
    create_game(bot, bot.cfg["game"]["difficulty"])
    bot.wait_for("in_game", 10)


def leave_act2(bot: Controller) -> None:
    _town_wp_by_walk(bot, 2, A2_WALK, "a2_wp.png", A2_WP_CLICK)


def act2_to(bot: Controller, dest: str) -> None:
    """From the Lut Gholein spawn: buffs, walk to its waypoint, take it to `dest` (an Act II tab point), out of town.
    The Ancient Tunnels' games end there, so the next one spawns in Act 2 (2026-11-13)."""
    cast_buffs(bot)
    _town_wp_by_walk(bot, 2, A2_WALK, "a2_wp.png", A2_WP_CLICK, then=lambda b: wp_travel(b, "wp_tab_act2", dest))
    bot.guard(True)
    bot.wait_still(timeout=5)
    log.info("arrived at %s from Act 2 (HP %.0f%% MP %.0f%%)", dest, bot.hp or 0, bot.mp or 0)


def leave_act5(bot: Controller) -> None:
    if not a5_label_walk(bot, _wp_to_act3):
        _town_wp_by_walk(bot, 5, A5_WALK, "a5_wp.png", A5_WP_CLICK)


def a5_label_walk(bot: Controller, then) -> bool:
    """Harrogath: walk to the waypoint by the stash's automap label (a1town anchor "wp5"), click it, `then` with the
    panel open. False if it didn't get there (the old click walk is the fallback). 2026-11-26: the fixed A5_WALK from
    11-02 ended by Larzuk's tower every game from the Malah spawn; the label walk reached the waypoint first try."""
    from . import a1town

    off = a1town.walk_to(bot, "wp5", near=300)
    a1town.town_map_off(bot)
    if off is None:
        return False
    from .nav import CENTER

    for attempt in range(3):
        bot.kill.sleep(0.3)
        loc = bot.find("a5_wp.png", (0, 0, 1280, 600), 0.7)
        if loc is not None:
            bot.click(loc[0] + A5_WP_CLICK[0], loc[1] + A5_WP_CLICK[1])
        else:  # the merc stands on it (2026-11-26 13:01: template 0.48, the label estimate 35 px off): click the estimate
            bot.click(int(CENTER[0] + off[0]), int(CENTER[1] + off[1]))
        try:
            bot.wait_for("wp_menu", 6)
        except BotError:
            log.info("Act 5 waypoint menu didn't open (attempt %d)", attempt + 1)
            continue
        then(bot)
        return True
    bot.save_failure("a5_wp_label_walk")
    return False


def act5_to(bot: Controller, dest: str, tab: str | None = None) -> None:
    """From the Harrogath spawn: walk to its waypoint and take it to `dest` (default tab: WP_TAB, else Act V)."""
    then = lambda b: wp_travel(b, tab or WP_TAB.get(dest, "wp_tab_act5"), dest)  # noqa: E731
    if not a5_label_walk(bot, then):
        _town_wp_by_walk(bot, 5, A5_WALK, "a5_wp.png", A5_WP_CLICK, then=then)
    bot.wait_still(timeout=5)
    log.info("arrived at %s from Act 5 (HP %.0f%% MP %.0f%%)", dest, bot.hp or 0, bot.mp or 0)


def act5_to_act1(bot: Controller) -> None:
    """Baal's games end in Act 5: the next spawns in Harrogath. Tasks that use the Rogue Encampment's stash and vendors
    (Andariel, Baal) take its waypoint to Act 1 first (first entry of the Act I tab)."""
    act5_to(bot, "wp_town", tab="wp_tab_act1")


def leave_other_act(bot: Controller, act: int) -> bool:
    """Spawned in Act 1, 2 or 5 (Stephen's own game ended there): to Act 3. True if it did."""
    if act == 1:
        leave_act1(bot)
    elif act == 2:
        leave_act2(bot)
    elif act == 5:
        leave_act5(bot)
    else:
        return False
    return True


def find_a4_wp(bot: Controller) -> tuple[int, int] | None:
    tcfg = bot.cfg["town"]
    return bot.find(tcfg["a4_wp_template"], tcfg["a4_wp_region"], 0.7)


def open_a4_wp(bot: Controller) -> None:
    tcfg = bot.cfg["town"]
    for attempt in range(3):
        loc = find_a4_wp(bot)
        if loc is None:
            bot.save_failure(f"a4_wp_not_found_{attempt}")
            raise BotError("Act 4 waypoint not visible from the spawn")
        ox, oy = tcfg["a4_wp_click_offset"]
        bot.click(loc[0] + ox, loc[1] + oy)
        try:
            bot.wait_for("wp_menu", 5)
            return
        except BotError:
            log.info("A4 waypoint menu didn't open (attempt %d)", attempt + 1)
    raise BotError("could not open the Act 4 waypoint")


def wp_travel(bot: Controller, tab: str, dest: str) -> None:
    """With the waypoint panel open: pick the act tab, then the destination; wait until we're there."""
    bot.click_ui(tab)
    bot.kill.sleep(0.25)
    view = bot.capture.grab()
    bot.click_ui(dest)
    wait_arrival(bot, view)


def act4_to(bot: Controller, dest: str, arrived_check=None, area: str | None = "area_lower_kurast.png") -> None:
    """From the A4 spawn: buffs, waypoint -> `dest` on the Act III tab (out of town)."""
    bot.wait_for("in_game", 10)
    cast_buffs(bot)
    open_a4_wp(bot)
    wp_travel(bot, WP_TAB.get(dest, "wp_tab_act3"), dest)
    bot.guard(True)
    bot.wait_still(timeout=5)
    if not (arrived_check and arrived_check()) and area and not check_area(bot, area):
        bot.save_failure(f"not_at_{dest}")
        raise BotError(f"waypoint {dest}: arrived somewhere else")
    log.info("arrived at %s from Act 4 (HP %.0f%% MP %.0f%%)", dest, bot.hp or 0, bot.mp or 0)


def act3_to_act1(bot: Controller) -> None:
    """Kurast Docks spawn -> walk to its waypoint (the LK route's town legs) -> the Rogue Encampment (first entry of the
    Act I tab). No Act 3 town services: Act 1 tasks use the Rogue Encampment's (Stephen 2026-11-23). After an LK hour run
    in place of a terrorized Andariel (2026-12-02)."""
    tcfg = bot.cfg["town"]
    bot.wait_for("in_game", 10)
    gave_up = walk_chain(bot, tcfg["route"], tcfg["route_disp"]) if tcfg.get("route_disp") else 0
    if gave_up is not None:
        walk_route(bot, tcfg["route"][gave_up:] if tcfg.get("route_disp") else tcfg["route"])
    fix_route_end(bot)
    open_town_wp(bot, tcfg)
    town_view = bot.capture.grab()
    bot.click_ui("wp_tab_act1")
    bot.kill.sleep(0.4)
    bot.click_ui("wp_town")
    wait_arrival(bot, town_view)
    bot.wait_still(timeout=5)


def act2_to_act1(bot: Controller) -> None:
    """Lut Gholein spawn -> walk to its waypoint (as leave_act2) -> the Rogue Encampment (first entry of the Act I tab).
    Summoner games end in the Arcane Sanctuary (2026-12-01); Act 1 tasks use the Rogue Encampment's stash and vendors."""
    _town_wp_by_walk(bot, 2, A2_WALK, "a2_wp.png", A2_WP_CLICK, then=lambda b: wp_travel(b, "wp_tab_act1", "wp_town"))
    bot.wait_still(timeout=5)


def act4_to_act1(bot: Controller) -> None:
    """Pandemonium Fortress spawn -> its waypoint -> the Rogue Encampment (first entry of the Act I tab)."""
    open_a4_wp(bot)
    wp_travel(bot, "wp_tab_act1", "wp_town")
    bot.wait_still(timeout=5)


def restart_in_act3(bot: Controller) -> None:
    """A4 spawn -> waypoint to Kurast Docks -> save & exit -> new game (spawns in Act 3)."""
    from .lifecycle import create_game, save_and_exit

    log.info("town upkeep due: back to Act 3")
    open_a4_wp(bot)
    wp_travel(bot, "wp_tab_act3", "wp_town")
    save_and_exit(bot)
    create_game(bot, bot.cfg["game"]["difficulty"])
    bot.wait_for("in_game", 10)
