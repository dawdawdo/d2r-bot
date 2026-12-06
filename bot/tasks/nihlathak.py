"""Nihlathak (Act 5 Hell, Halls of Vaught): Keys of Destruction. ThroatCutter since 12-05 (Blizzaga before).

Halls of Pain waypoint -> her recorded teleports until the stairs' automap mark shows -> the mark -> the stairs (her
last recorded views place them exactly) -> Halls of Vaught along her recorded route -> the fight (NihlathakFight:
Blizzard / Glacial Spike at his spot, his bar from templates/name_nihlathak.png) -> loot (bot/nihlathak.py). Games end
in the Halls of Vaught, so the next spawns in Harrogath; the run loop takes it to the Rogue Encampment's stash and
vendors (a1_town), like the Summoner and the Countess.
"""
from __future__ import annotations

import logging
import time

from ..controller import BotError, Controller
from . import Task

log = logging.getLogger(__name__)


class Nihlathak(Task):
    name = "nihlathak"
    act = 1
    enter_wp = "wp_halls_of_pain"
    a1_start = True
    a1_town = True
    needs_rejuvs = False
    vendor_potions = True  # Akara's healing / mana potions in the belt (the fight drinks at 85 %)
    min_free = 10
    needs_merc = True
    antidote_cols = 0

    @classmethod
    def ready(cls, cfg: dict) -> bool:
        from ..config import for_character, task_character
        from ..nihlathak import ready

        if not (cfg.get("nihlathak") or {}).get("auto", True):  # Stephen runs him himself (12-06)
            return False
        try:  # the recording of the character that plays it (config nihlathak.character: ThroatCutter since 12-05)
            route = for_character(cfg, task_character(cfg, [cls.name]))["game"]["route"]
        except ValueError:
            route = cfg["game"]["route"]
        return ready(route)

    def enter(self, bot: Controller, stow: bool = False, chained: bool = False) -> None:
        from ..town import act1_to, act2_to, act4_to, act5_to

        bot.keep_vendor_potions = True
        if not chained:
            act = getattr(bot, "act", 1)
            if act == 1:
                act1_to(bot, self.enter_wp)
            elif act == 5:
                act5_to(bot, self.enter_wp)
            elif act == 2:
                act2_to(bot, self.enter_wp)
            elif act == 4:
                act4_to(bot, self.enter_wp, area=None)
            else:
                raise BotError(f"nihlathak: games should start in Act 1 or 5 (spawned in Act {act})")
        bot.wait_still(timeout=3)

    def farm(self, bot: Controller) -> dict:
        from ..lk import TerrorZone
        from ..nihlathak import run
        from ..town import cast_buffs, cast_warcries
        from .andariel import terror_seen

        ncfg = self.cfg.get("nihlathak", {})
        bot.deadline = bot.clock() + ncfg.get("timeout_s", 300)
        if self.cfg["game"].get("skip_terror", True) and terror_seen(bot):
            raise TerrorZone("the Halls of Pain are terrorized this hour")
        cast_warcries(bot)
        cast_buffs(bot)
        bot.cries_at = time.time()
        safety = self.cfg["safety"]
        saved = dict(safety)
        safety.update(ncfg.get("safety", {}))  # the route too: 12-05 16:42 she reached him at 65 % (potions at 60)
        try:
            res = run(bot, limit=ncfg.get("fight_s", 45))
        finally:
            safety.clear()
            safety.update(saved)
        log.info("nihlathak: %s", res)
        return {"nihlathak": res["nihlathak"], "picked": res["picked"], "cleared": res.get("cleared", False)}
