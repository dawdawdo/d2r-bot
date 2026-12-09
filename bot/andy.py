"""Andariel fight (Catacombs Level 4): from the stairs into her lair, find her by her name bar, Blizzard her from a
distance (Glacial Spike while Blizzard cools down), teleport away when she gets close, loot where she died.

Found live 2026-11-22 (tools/andy_probe.py): the stairs room opens west through a door (3 hops left); from there,
up-right hops lead toward her throne (red carpet, pillars), and she walks out to meet you. Her name bar was under
the cursor 150-300 px up-left of Blizzaga after "-320,0,3;300,-150,6". Hell: cold resist 66 % (not immune), fire -50 %,
poison attacks; Dark Ones, Dark Shamans (they raise the Dark Ones) and Ghouls all around.
"""
from __future__ import annotations

import logging
import math
import time

import numpy as np

from .controller import BotError
from .nav import CENTER, TP_SETTLE, frame_lag, in_play
from .vision.namebar import name_bar

log = logging.getLogger(__name__)

ROUTE = "-320,0,3;300,-150,2"  # screen px hops from the Level 4 arrival: through the door, then toward her throne
RING = [(r, k) for r, k in ((420, 16), (260, 12), (140, 8))]  # hover rings around Blizzaga for name bars
BLIZZARD_CD = 1.8  # s (config hotkeys.attack comment)
TOO_CLOSE = 400  # iso px: one hop back. 540 (18:08) and the other 16:44-18:22 changes together: 47 % kills vs 78 %
                   # view reaches ~660 up/down) and she hopped instead of casting (03:54: 3 runs, never hit her)
STATIC_RANGE = 300  # iso px: Static Field's reach around Blizzaga (cast twice when she walks into it; Stephen 2026-11-22:
                   # "static field a couple of times at the beginning, then teleport to where the merc can tank")
STATICS = 0  # off: in the MF set (no Kira's resists) the two Statics up close let her poison take 91 -> 2 % (11-23 07:31)
LOST_DEAD = 0.40   # her life when last seen, below which "gone for 3 sweeps" counts as dead
RETREAT_HP = 70    # % life: two hops out of her reach, let potions / the shield catch up


def iso_dist(x: float, y: float) -> float:
    """Ground distance of a screen point from Blizzaga: the view is isometric, a screen px up/down is ~2 on the ground
    (22:02: her bar 252 px straight up read "too close" at 400 and two hops took her out of view)."""
    return math.hypot(x - CENTER[0], 2 * (y - CENTER[1]))


GRID = [(x, y) for y in range(90, 560, 70) for x in range(120, 1180, 90)]  # last resort: the whole view (~6 s)


def hops(bot, route: str) -> None:
    bot.press(bot.cfg["hotkeys"]["skills"]["teleport"])  # after a Blizzard / Glacial Spike the right-click casts that
    bot.kill.sleep(0.1)                                  # (2026-11-22 21:58: 40 s "hopping" in place at the barrels)
    for seg in route.split(";"):
        dx, dy, n = (int(v) for v in seg.split(","))
        dx, dy = in_play(dx, dy)
        for _ in range(n):
            bot.check()
            bot.click(int(CENTER[0] + dx), int(CENTER[1] + dy), "right", hover=0)
            bot.sleep(TP_SETTLE + frame_lag(bot) + 0.15)


class AndyFight:
    doubt_life = 0.6  # not killed, but her bar last read below this: she may have died out of sight, loot anyway

    def __init__(self, bot, say=log.info) -> None:
        self.bot, self.say = bot, say
        self.sk = bot.cfg["hotkeys"]["skills"]
        self.last: tuple[int, int] | None = None  # screen point where her bar last showed
        self.life = 1.0
        self.blizz_at = 0.0
        self.cries_at = getattr(bot, "cries_at", 0.0) or 0.0
        self.seen_dead = False
        self.threat: tuple[int, int] | None = None  # the last monster seen (retreat from it when hurt)
        self.wide = False  # add the whole-view grid to the sweep
        self.statics = 0  # Static Fields cast on her so far
        self.since_her = 0  # sweeps since her bar last showed
        self.come_back: tuple[float, float] | None = None  # unit vector back toward her after a life retreat
        self.offset = np.zeros(2)  # rough screen-px displacement from the fight spot (where the route ends)
        self.backed_at = 0.0  # last keep-away hop
        self.retreat_at = 0.0

    # -- finding her ------------------------------------------------------------------------------
    def _points(self):
        if self.last:
            lx, ly = self.last
            for dy in (0, 30, -25, 60):
                for dx in (0, -45, 45, -90, 90):
                    yield min(1240, max(40, lx + dx)), min(560, max(60, ly + dy))
        for r, k in RING:
            for j in range(k):
                a = 2 * np.pi * j / k
                x, y = int(CENTER[0] + r * np.cos(a)), int(CENTER[1] + 0.6 * r * np.sin(a))
                if 60 < y < 560:
                    yield x, y
        if self.wide:  # she was seen and lost (or never seen for a while): the whole view
            yield from sorted(GRID, key=lambda p: math.dist(p, self.last or CENTER))

    def find(self) -> tuple[tuple[int, int], float, bool] | None:
        """(point, life, is_her) of the first monster name under the cursor: her if she's anywhere on the sweep,
        else the first other monster seen (her Dark Ones swarm Blizzaga while she looks: 2026-11-22 21:29, 5 s sweeps
        with nothing cast, 100 -> 34 %). Monsters get Blizzard too, so the sweep clears the way."""
        bot = self.bot
        other = None
        for i, (x, y) in enumerate(self._points()):
            if i % 6 == 0:
                bot.check()
            bot.input.move(x, y)
            bot.kill.sleep(0.05)
            frame = bot.capture.grab()
            nb = name_bar(frame)
            if nb is None:
                continue
            if self.is_boss(frame, nb):
                return (x, y), nb["life"], True
            self._save_name(frame, x, y)
            if other is None:
                other = ((x, y), nb["life"], False)
                if i >= 12:  # well into the sweep with no sign of her: hit what's here now
                    break
        return other

    def is_boss(self, frame, nb: dict) -> bool:
        """The name bar is the boss's (subclasses: other bosses, bot/countess.py)."""
        return bool(nb.get("andariel"))

    def _save_name(self, frame, x: int, y: int) -> None:
        """Debug (2026-11-23): fights that never see her keep finding a full-life monster where her bar always shows
        (639, 78). Save the name bars that aren't hers (a few per fight) to check whether hers reads differently."""
        n = getattr(self, "names_saved", 0)
        if n >= 12 or time.time() - getattr(self, "name_saved_at", 0.0) < 3:
            return
        try:
            import cv2

            from .config import ROOT
            from .vision.namebar import BAR

            bx, by, bw, bh = BAR
            out = ROOT / "logs" / "andy" / "names"
            out.mkdir(parents=True, exist_ok=True)
            crop = frame[max(0, by - 12):by + bh + 40, max(0, bx - 80):bx + bw + 80]
            cv2.imwrite(str(out / f"{time.strftime('%m%d-%H%M%S')}_{x}_{y}.png"), crop)
            self.names_saved, self.name_saved_at = n + 1, time.time()
        except Exception:  # debugging only: never break the fight
            pass

    # -- moving -----------------------------------------------------------------------------------
    def hop(self, dx: float, dy: float) -> None:
        """One teleport by screen offset (dx, dy); `offset` keeps a rough count of where she is from the fight spot."""
        dx, dy = in_play(dx, dy)
        self.bot.press(self.sk["teleport"])
        self.bot.click(int(CENTER[0] + dx), int(CENTER[1] + dy), "right", hover=0)
        self.bot.sleep(TP_SETTLE + frame_lag(self.bot) + 0.1)
        self.offset += np.array([dx, dy]) * 1.17  # landings ~1.17x the click offset (nav.HOP_GAIN); blocked hops overcount

    def away_from(self, x: float, y: float, dist: float = 380) -> None:
        """One hop directly away from screen point (x, y)."""
        self.say(f"away from ({x}, {y})")
        v = np.array([CENTER[0] - x, CENTER[1] - y], float)
        n = float(np.hypot(*v)) or 1.0
        self.hop(*(v / n * dist))

    def refresh_cries(self) -> None:
        from .town import cast_warcries

        if time.time() - self.cries_at > self.bot.cfg["hotkeys"].get("warcry_refresh_s", 75):
            cast_warcries(self.bot)
            self.cries_at = time.time()

    # -- the fight --------------------------------------------------------------------------------
    def kill(self, limit: float = 210) -> bool:  # 120 ran out with her at 22 % (2026-11-22 22:10); 150 ran out with her
        # hurt to 21-43 % three times in an hour (2026-11-24 01:14-01:36): single-change test from 01:45
        bot, sk = self.bot, self.sk
        t0, misses, casts, snap_at = time.time(), 0, 0, 0.0
        out = None
        try:
            from .config import ROOT

            out = ROOT / "logs" / "andy" / time.strftime("%m%d-%H%M%S")
            out.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        end = t0 + limit
        self.her_at = 0.0
        self.minions = 0
        try:
            while time.time() < end or (time.time() < t0 + limit + 60 and time.time() - self.her_at < 12):
                # past the limit only while she's in the fight (05:19: first seen as the 150 s ran out)
                bot.check()
                if (getattr(self, "antidote_rounds", ANTIDOTE_ROUNDS) < ANTIDOTE_ROUNDS
                        and time.time() - self.antidote_at > ANTIDOTE_EVERY and time.time() - self.her_at < 5):
                    self.antidote_rounds += 1
                    self.antidote_at = time.time()
                    antidotes(bot, "still fighting her")
                if out is not None and time.time() - snap_at > 4:  # for review: what the fight looked like
                    import cv2

                    cv2.imwrite(str(out / f"{time.time() - t0:05.1f}_hp{bot.hp or 0:.0f}.jpg"),
                                cv2.resize(bot.capture.grab(), None, fx=0.5, fy=0.5))
                    snap_at = time.time()
                self.refresh_cries()
                threat = self.last or self.threat
                if (bot.hp or 100) < RETREAT_HP and threat and time.time() - self.retreat_at > 2.5:
                    self.say(f"HP {bot.hp:.0f}%: away from {threat}")
                    if self.last or threat:  # the way back (00:56: retreated at her 37 % and never found her again)
                        tx, ty = self.last or threat
                        v = np.array([tx - CENTER[0], ty - CENTER[1]], float)
                        n = float(np.hypot(*v)) or 1.0
                        self.come_back = (v[0] / n, v[1] / n)
                    self.away_from(*threat)
                    self.away_from(*threat)
                    self.last = self.threat = None
                    self.retreat_at = time.time()
                    bot.sleep(0.6)
                    continue
                hit = self.find()
                self.say(f"find: {hit} HP {bot.hp} MP {bot.mp}")
                self.since_her = 0 if (hit and hit[2]) else self.since_her + 1
                if self.life <= getattr(self, "lost_dead", LOST_DEAD) and self.since_her >= 3:
                    # a dead Andariel has no bar to hover: last seen low and gone for 3 sweeps = dead (2026-11-22
                    # 23:38: 1.00 -> 0.21 in 4 s, then never seen again; the fight ran out its clock without looting)
                    self.seen_dead = True
                    self.say(f"her bar last read {self.life:.2f} and is gone for 3 sweeps: dead")
                    return True
                if hit is None and self.come_back and (bot.hp or 0) >= 80:
                    # life is back after a retreat from her: one hop back the way we came
                    ux, uy = self.come_back
                    self.come_back = None
                    self.hop(ux * 380, uy * 380)
                    self.say("back toward her after the retreat")
                    continue
                if hit is None:
                    misses += 1
                    self.wide = misses >= getattr(self, "wide_after", 2)  # two empty sweeps: the whole view next
                    if self.life <= 0.06 and casts:  # her bar was nearly empty and now it's gone: dead
                        self.seen_dead = True
                        return True
                    if misses % getattr(self, "empty_sweeps", EMPTY_SWEEPS) == 0:  # nothing in view: next search point
                        self.toward_throne()
                    continue
                misses = 0
                (x, y), life, her = hit
                self.minions = 0 if her else self.minions + 1
                if (not her and self.minions >= MINION_STREAK
                        and time.time() - max(self.her_at, t0) > HER_LOST_S):
                    # only minions for a while: she's elsewhere (with the merc kept alive by antidotes he tanks her
                    # out of view; 2026-11-23 11:20-11:45 five of six fights ran out never seeing her). Same step
                    # as an empty sweep
                    self.minions = 0
                    self.say(f"minions only, her not seen for {time.time() - max(self.her_at, t0):.0f} s")
                    self.toward_throne()
                    continue
                self.threat = (x, y)
                mtc = getattr(self, "minion_too_close", 0)
                if not her and mtc and iso_dist(x, y) < mtc and time.time() - self.backed_at > 1.5:
                    # a pack closing in (the Countess's: 6 minions + fire walls, 93 -> 13 % in a second, 20:42)
                    self.backed_at = time.time()
                    self.away_from(x, y)
                    continue
                if her:
                    self.last, self.life = (x, y), life
                    self.her_at = time.time()
                    if life <= 0.0:
                        self.seen_dead = True
                        self.say("Andariel's bar is empty: dead")
                        return True
                elif self.life <= 0.06 and casts:
                    self.seen_dead = True
                    return True
                self.wide = not her and misses == 0 and casts > 0 and self.life < 1.0  # keep looking for her too
                if her and self.statics < STATICS and iso_dist(x, y) < STATIC_RANGE:
                    # she walked into reach: Static Field twice (a share of her current life each), then two hops away
                    # so the merc holds her and Blizzard does the rest from the edge of the screen
                    for _ in range(STATICS - self.statics):
                        bot.press(sk["static_field"])
                        bot.click(CENTER[0], CENTER[1] - 30, "right", hover=0)
                        bot.sleep(0.45)
                        self.statics += 1
                    nb = name_bar(bot.capture.grab())
                    self.say(f"static x{self.statics}: her life {life:.2f} -> {nb['life'] if nb else '?'}")
                    self.away_from(x, y)
                    self.away_from(x, y)
                    self.last = None
                    continue
                if her and iso_dist(x, y) < getattr(self, "too_close", TOO_CLOSE) and time.time() - self.backed_at > 2.0:
                    # (before the Statics too: waiting for Static range let her poison land, 03:32). Not twice in a
                    # row within 2 s: a hop blocked by the walls leaves her where she was, and then casting is better
                    self.backed_at = time.time()
                    if time.time() - self.blizz_at >= BLIZZARD_CD:  # one on her before going: every sighting hurts
                        bot.press(sk["blizzard"])
                        bot.click(x, y, "right", hover=0)
                        self.blizz_at = time.time()
                        casts += 1
                        bot.sleep(0.3)
                    self.away_from(x, y)
                    # she's now about one hop further along the line from Blizzaga to her
                    v = np.array([x - CENTER[0], y - CENTER[1]], float)
                    v = v / (float(np.hypot(*v)) or 1.0) * 380 * 1.17
                    self.last = (int(np.clip(x + v[0], 40, 1240)), int(np.clip(y + v[1] * 0.6, 60, 560)))
                    continue
                # aim a little in front of her: she walks toward Blizzaga
                ax, ay = int(x + 0.15 * (CENTER[0] - x)), int(y + 0.15 * (CENTER[1] - y))
                if time.time() - self.blizz_at >= BLIZZARD_CD:
                    bot.press(sk["blizzard"])
                    self.blizz_at = time.time()
                else:
                    bot.press(sk["glacial_spike"])
                bot.click(ax, ay, "right", hover=0)
                casts += 1
                bot.sleep(0.35)
                if casts % 6 == 0:
                    self.say(f"cast {casts}: her life {life:.2f}, HP {bot.hp} MP {bot.mp}")
        finally:
            bot.press(sk["teleport"])
            bot.input.move(1270, 590)
        return False

    def toward_throne(self) -> None:
        """One hop toward her throne. From the fight spot (by the barrels) she comes from straight above: every kill
        so far had her bar at (639, 78); up-right runs into the barrels and the brazier (2026-11-22 23:22: 2.5 min,
        never seen). Drifted off (retreats, minions): back toward the fight spot first. (A search pattern, a sooner
        search and a last-seen-spot search went in 17:20-17:46 and came out at 18:55 with the rest: 47 % vs 78 %.)"""
        far = float(np.hypot(*self.offset))
        if far > 300:
            v = -self.offset / far * min(far, 380)
            self.say(f"back toward the fight spot ({self.offset.round().tolist()} off)")
            self.hop(*v)
        else:
            self.hop(0, -210)

    def clear_minions(self, limit: float = 15) -> None:
        """Blizzard what's still standing around before hopping onto her body (2026-11-23 01:23: killed, then a chicken
        6 s later at the body among her Dark Ones)."""
        bot, sk = self.bot, self.sk
        t0 = time.time()
        near: tuple[int, int] | None = None
        try:
            while time.time() - t0 < limit:
                bot.check()
                if (bot.hp or 100) < RETREAT_HP:  # standing still among them to wait for potions was the chicken
                    if near:                      # (06:32: hopped off her body into a Dark One pack, 100 -> 49 %)
                        self.away_from(*near)
                        near = None
                    bot.sleep(0.5)
                    continue
                hit = self.find()
                if hit is None:
                    return
                (x, y), _, _ = hit
                near = (x, y)
                if iso_dist(x, y) < 220 and time.time() - self.backed_at > 1.5:  # in its reach: one hop off first
                    self.backed_at = time.time()
                    self.away_from(x, y)
                    continue
                if time.time() - self.blizz_at >= BLIZZARD_CD:
                    bot.press(sk["blizzard"])
                    self.blizz_at = time.time()
                else:
                    bot.press(sk["glacial_spike"])
                bot.click(x, y, "right", hover=0)
                bot.sleep(0.4)
        finally:
            bot.press(sk["teleport"])
            bot.input.move(1270, 590)

    def loot(self) -> list[str]:
        """Hop to where she was last seen and pick up what dropped."""
        from .lk import loot

        bot = self.bot
        # Out of reach of her death burst first: three hops, not one (04:21, 04:26: chicken 2-7 s after the kill; 14:45:
        # one hop away, re-poisoned 89 -> 44 % in 8 s, antidotes or not: a kill lost with its loot). Then wait for the
        # clouds to go (the drop comes at the end of her death animation anyway), clear minions, hop back.
        if self.last:
            bx, by = float(self.last[0]), float(self.last[1])
            v = np.array([CENTER[0] - bx, CENTER[1] - by], float)
            u = v / (float(np.hypot(*v)) or 1.0)
            if not np.hypot(*v):
                u = np.array([0.0, 1.0])
            step = np.array([u[0] * 380, u[1] * 380 * 0.6])  # screen offsets: the iso view squashes y
            hops_out = getattr(self, "death_hops", DEATH_HOPS)
            for _ in range(hops_out):
                self.hop(*step)
                bx, by = bx - step[0] * 1.17, by - step[1] * 1.17  # the body slides the other way on screen
            bot.sleep(getattr(self, "death_wait", DEATH_WAIT))
            self.clear_minions()
            for _ in range(max(hops_out - 1, 0)):  # back; the last hop below lands on the body
                self.hop(-step[0], -step[1])
                bx, by = bx + step[0] * 1.17, by + step[1] * 1.17
            self.last = (int(np.clip(bx, 40, 1240)), int(np.clip(by, 60, 560)))
        else:
            bot.sleep(getattr(self, "death_wait", DEATH_WAIT))
            self.clear_minions()
        if self.last:
            x, y = self.last
            dx, dy = x - CENTER[0], y + 40 - CENTER[1]
            if math.hypot(dx, dy) > 120:
                bot.press(self.sk["teleport"])
                dx, dy = in_play(dx, dy)
                bot.click(int(CENTER[0] + dx), int(CENTER[1] + dy), "right", hover=0)
                bot.sleep(TP_SETTLE + frame_lag(bot) + 0.4)
        from .lk import ensure_labels_on

        bot.input.move(1270, 590)
        ensure_labels_on(bot)
        bot.sleep(0.3)
        try:  # what was on the ground, for review (the filter hides most of her drop)
            import cv2

            from .config import ROOT

            d = ROOT / "logs" / "andy" / "loot"
            d.mkdir(parents=True, exist_ok=True)
            cv2.imwrite(str(d / f"{time.strftime('%m%d-%H%M%S')}.jpg"), cv2.resize(bot.capture.grab(), None, fx=0.5, fy=0.5))
        except OSError:
            pass
        picked = loot(bot, take_all=True)
        bot.sleep(0.8)
        picked += loot(bot, take_all=True)  # a second look: labels under the first pick, late drops
        self.say(f"loot: {picked}")
        return picked


DEATH_HOPS = 3         # hops away from her body when she dies (her death burst: poison clouds round the body)
DEATH_WAIT = 9.0       # s to wait out there before going back for the loot (5 s: back into the clouds 7 s after
                       # her death, 91 -> 52 % and a chicken with the loot on the floor, 16:37)
MINION_STREAK = 6      # finds in a row that aren't her ...
HER_LOST_S = 20.0      # ... with her unseen this long: go look for her (toward_throne)
EMPTY_SWEEPS = 3       # empty sweeps in a row before the next hop toward her throne
ANTIDOTE_MERC = False  # not for the merc (2026-11-23; tried again 18:22-18:55 with the new search: 45 % kills).
                       # With his own he outlasted her poison and kept her busy out of
                       # Blizzaga's view: 10:49-12:50 ~45 % kills, 10 fights never saw her; without, 9 of 11 kills,
                       # none unseen, 2 merc deaths (revived at Kashya)
ANTIDOTE_EVERY = 30.0  # s: an antidote's poison resist lasts about this long
ANTIDOTE_ROUNDS = 1    # at the stairs only; after that one whenever she's poisoned (bot.cure_poison, controller)


def antidotes(bot, why: str) -> int:
    """An antidote for her (belt key) and one for the merc (shift + belt key) against Andariel's poison
    (Stephen 2026-11-23). Returns how many were drunk."""
    from .vision.orbs import belt_kinds

    n = 0
    for merc in (False, True) if ANTIDOTE_MERC else (False,):
        kinds = belt_kinds(bot.capture.grab(), bot.cfg["vision"]["belt"])
        key = next((k for k, kind in zip(bot.cfg["hotkeys"]["potions"], kinds) if kind == "antidote"), None)
        if key is None:
            break
        if merc:
            bot.input.key_down("shift")
            bot.kill.sleep(0.05)
        bot.press(key)
        bot.potions_used = getattr(bot, "potions_used", 0) + 1
        bot.kill.sleep(0.05)
        if merc:
            bot.input.key_up("shift")
        bot.kill.sleep(0.35)
        n += 1
    if n:
        log.info("antidote x%d (%s)", n, why)
    return n


HAMMER_REACH = 140  # iso px: Blessed Hammers spiral out a few yards round the caster; farther, teleport next to it first


class HammerFight(AndyFight):
    """Smoked (Blessed Hammer + Concentration, bot/hammer.py) on Nightmare Andariel: the same sweeps for her name bar,
    then a teleport next to her and hammers in place. No keep-away and no retreat hops: a level-90 paladin outlasts her
    Nightmare poison, and the chicken still watches his life in every cast (hammer() reads the vitals)."""

    death_hops = 0    # her Nightmare death burst vs a 1,300-life paladin: no hops out and back (2026-12-08)
    death_wait = 0.0  # the wait is spent hammering in place instead (clear_minions): the drop lands meanwhile
    minion_reach = 260  # iso px: minions farther than this are left alone (2026-12-08: teleporting after them took
                        # him 800-900 px west of the throne, into the side room, for the rest of the fight)
    her_burst_s = 6.0   # s of hammers once he's next to her, watching her bar every cast (stops when it empties)
    lost_fast = 0.50    # read at or below this in a burst, then one sweep without her = dead (12-08 test: lost at
                        # 0.31-0.46 every time, and the 3-sweep rule then took ~20 s before the loot; ~0.3 a cast)
    burst_lost = 3      # casts in a row with her bar gone from under the cursor: she moved, look for her again
    lost_dead = 0.70  # hammers take ~40 % of her life in 2 s (12-04 04:29: 0.96 -> 0.56, never seen again, 150 s clock)
    doubt_life = 1.01  # loot after every fight not counted as a kill: 12-04 08:21 her bar read 0.88, then she died out
                       # of sight (Stephen watched the kill) and the clock ended the fight with no loot

    def step_to(self, x: int, y: int) -> None:
        """Teleport to just short of screen point (x, y) (on top of her the click would be an attack target)."""
        tx, ty = x + 0.15 * (CENTER[0] - x), y + 0.15 * (CENTER[1] - y)
        self.hop(tx - CENTER[0], ty - CENTER[1])
        self.last = (int(CENTER[0] + 0.15 * (x - CENTER[0])), int(CENTER[1] + 0.15 * (y - CENTER[1])))

    def kill(self, limit: float = 150) -> bool:
        from .hammer import hammer

        bot = self.bot
        t0, misses, casts = time.time(), 0, 0
        self.her_at = 0.0
        self.minions = 0
        try:
            while time.time() - t0 < limit:
                bot.check()
                hit = self.find()
                if hit is None or not hit[2]:
                    self.say(f"find: {hit} HP {bot.hp} MP {bot.mp}")  # (her own sightings log with the hammers)
                self.since_her = 0 if (hit and hit[2]) else self.since_her + 1
                gone = 1 if self.life <= self.lost_fast else 3
                if self.life <= self.lost_dead and self.since_her >= gone:
                    self.seen_dead = True
                    self.say(f"her bar last read {self.life:.2f} and is gone for {gone} sweep(s): dead")
                    return True
                if hit is None:
                    misses += 1
                    self.wide = misses >= 2
                    if self.life <= 0.06 and casts:
                        self.seen_dead = True
                        return True
                    if misses % EMPTY_SWEEPS == 0:
                        self.toward_throne()
                    continue
                misses = 0
                (x, y), life, her = hit
                if her:
                    self.last, self.life, self.her_at = (x, y), life, time.time()
                    if life <= 0.0:
                        self.seen_dead = True
                        self.say("Andariel's bar is empty: dead")
                        return True
                elif self.life <= 0.06 and casts:
                    self.seen_dead = True
                    return True
                self.minions = 0 if her else self.minions + 1
                if not her and self.minions >= MINION_STREAK and time.time() - max(self.her_at, t0) > HER_LOST_S:
                    # minions only and her unseen (12-04 05:06: 150 s on her Dark Ones, she never showed): look for
                    # her toward the throne, as the Blizzard fight does
                    self.minions = 0
                    self.say(f"minions only, her not seen for {time.time() - max(self.her_at, t0):.0f} s")
                    self.toward_throne()
                    continue
                self.wide = False
                if not her and iso_dist(x, y) > self.minion_reach:
                    # a minion out of reach: don't follow it (it drags him off the throne room); keep looking for her
                    self.say(f"minion at ({x}, {y}) out of reach ({iso_dist(x, y):.0f}): not following")
                    if self.minions >= 2:
                        self.minions = 0
                        self.toward_throne()
                    continue
                if iso_dist(x, y) > HAMMER_REACH:
                    self.step_to(x, y)
                if her:
                    n, dead = self.burst_on_her(t0)
                    casts += n
                    if dead:
                        return True
                    continue
                casts += hammer(bot, 1.0)
                self.say(f"hammers {casts}: a minion at {life:.2f}, HP {bot.hp} MP {bot.mp}")
        finally:
            bot.press(self.sk["teleport"])
            bot.input.move(1270, 590)
        return False

    def burst_on_her(self, t0: float) -> tuple[int, bool]:
        """Hammers with the cursor on her (self.last), reading her name bar after every cast: her life as it drops, and
        her death the moment the bar empties (her name over an empty bar = the death animation; namebar.name_bar).
        Before 2026-12-08 the fight cast 1.4 s and then swept the room for 8-20 s with no hammers, and her life was only
        read before the burst: 'her at 1.00', lost, never counted (run 12-08 12:00, her drop on the floor anyway).
        Returns (casts, dead)."""
        from .hammer import hammer

        bot = self.bot
        aim = (int(np.clip(self.last[0], 40, 1240)), int(np.clip(self.last[1], 60, 560)))
        st = {"lost": 0, "dead": False, "reads": 0}

        def watch(b) -> bool:
            nb = name_bar(b.frame) if b.frame is not None else None
            if nb and nb.get("andariel"):
                st["lost"], st["reads"] = 0, st["reads"] + 1
                self.life, self.her_at, self.since_her = nb["life"], time.time(), 0
                if nb["life"] <= 0.0:
                    st["dead"] = True
                    return True
                return False
            st["lost"] += 1
            return st["lost"] >= self.burst_lost

        life0 = self.life
        n = hammer(bot, self.her_burst_s, until=watch, aim=aim)
        self.say(f"hammers on her: {n} casts, life {life0:.2f} -> {self.life:.2f} ({st['reads']} reads), "
                 f"{'bar empty' if st['dead'] else 'lost' if st['lost'] >= self.burst_lost else 'time'} "
                 f"at {time.time() - t0:.0f} s, HP {bot.hp} MP {bot.mp}")
        if st["dead"]:
            self.seen_dead = True
            self.say("Andariel's bar is empty: dead")
        return n, st["dead"]

    def clear_minions(self, limit: float = 2.5) -> None:
        """Hammers in place for a moment (no sweep: an empty sweep alone took ~8 s): whatever is next to him gets hit,
        and her drop lands meanwhile (it comes at the end of her death animation)."""
        from .hammer import hammer

        try:
            hammer(self.bot, limit)
        finally:
            self.bot.press(self.sk["teleport"])
            self.bot.input.move(1270, 590)


def fight(bot, cls: str = "AndyFight") -> dict:
    """On Catacombs Level 4 at the stairs: go to her, kill her, loot. {"andy": 0/1, "picked": [...]}. `cls`: the fight
    class here (AndyFight = Blizzaga's Blizzard, HammerFight = Smoked's Blessed Hammer)."""
    from .town import merc_alive

    log.info("fight starts, merc %s", "alive" if merc_alive(bot, tries=1) else "dead")  # to compare outcomes
    if bot.cfg["game"].get("skip_terror", True):
        from .lk import TerrorZone
        from .tasks.andariel import terror_seen

        if terror_seen(bot):  # a second look: the one after the stairs missed a whole terrorized hour (18:00)
            raise TerrorZone("catacombs_4 is terrorized this hour")
    antidotes(bot, "at the stairs")
    bot.cure_poison = True  # from here on: poisoned -> antidote (controller guard), through the fight and the loot
    hops(bot, ROUTE)
    f = globals()[cls](bot)
    f.antidote_at, f.antidote_rounds = time.time(), 1
    dead = f.kill()
    log.info("Andariel %s (HP %.0f%% MP %.0f%%)", "dead" if dead else "NOT killed", bot.hp or 0, bot.mp or 0)
    if not dead:
        bot.save_failure("andy_not_killed")
        if (f.last is not None or f.doubt_life > 1) and f.life < f.doubt_life:  # she may have died out of sight
            return {"andy": 0, "picked": f.loot()}
        return {"andy": 0, "picked": []}
    return {"andy": 1, "picked": f.loot()}
