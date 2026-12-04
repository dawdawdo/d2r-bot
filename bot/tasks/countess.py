"""The Countess (Act 1 Hell, Tower Cellar Level 5): Terror keys (and runes). Blizzaga, carrying Cold Rupture.

Black Marsh waypoint -> Forgotten Tower (learned stop graph, maps/<route>/tower_auto) -> Tower Cellar 1-4 by the
exit marks on her stored automap (bot/countess.py, ~1:50 from the waypoint) -> Cellar 5: scripted search along the
survey path and the Andariel-style fight. Games end in Tower Cellar 5: the next spawns in the Rogue Encampment, whose
stash and vendors it uses (never Act 3), like Andariel.
"""
from __future__ import annotations

import logging
import time

from ..controller import BotError, Controller
from . import Task

log = logging.getLogger(__name__)


class Countess(Task):
    name = "countess"
    act = 1
    enter_wp = "wp_black_marsh"
    a1_start = True
    a1_town = True
    needs_rejuvs = False
    vendor_potions = True  # Akara's healing / mana potions in the belt, drunk in the fight
    min_free = 10
    needs_merc = True
    antidote_cols = 0  # no poison here: every belt column healing / mana (Andariel's 2 antidote columns left her one
    #                    healing column all night, 2026-12-01). Set on the bot before each game's town stop (bot/run.py)

    @classmethod
    def ready(cls, cfg: dict) -> bool:
        from .andariel import level_exit

        return level_exit(cfg, "tower_auto") is not None

    def enter(self, bot: Controller, stow: bool = False, chained: bool = False) -> None:
        from ..town import act1_to, act4_to

        bot.keep_vendor_potions = True
        if not chained:
            act = getattr(bot, "act", 1)
            if act == 1:
                act1_to(bot, self.enter_wp)
            elif act == 4:
                act4_to(bot, self.enter_wp, area=None)
            else:
                raise BotError(f"countess: games should start in Act 1 (spawned in Act {act})")
        bot.wait_still(timeout=3)

    def farm(self, bot: Controller) -> dict:
        from ..countess import fight, go_to_exit, tower_to_cellar1
        from ..lk import TerrorZone
        from ..town import cast_buffs, cast_warcries
        from .andariel import down_a_level, terror_seen

        ccfg = self.cfg.get("countess", {})
        bot.deadline = bot.clock() + ccfg.get("timeout_s", 420)
        cast_warcries(bot)
        down_a_level(bot, self.cfg, "tower_auto", "black_marsh", "forgotten_tower", style="gray")
        bot.kill.sleep(0.6)
        tower_to_cellar1(bot)
        bot.kill.sleep(0.8)
        if self.cfg["game"].get("skip_terror", True) and terror_seen(bot):
            # Terrorized (monster level ~93): two chickens and a death in Tower Cellar 1 and 5 on 2026-11-30 20:00-20:20
            raise TerrorZone("the Forgotten Tower cellars are terrorized this hour")
        for lvl in (1, 2, 3, 4):
            if lvl == 4:  # fresh for the fight (BO ~90 s)
                cast_warcries(bot)
                cast_buffs(bot)
                bot.cries_at = time.time()
            go_to_exit(bot, f"tower_cellar_{lvl}")
            bot.kill.sleep(1.0)
            log.info("on tower_cellar_%d (HP %.0f%% MP %.0f%%)", lvl + 1, bot.hp or 0, bot.mp or 0)
        safety = self.cfg["safety"]
        saved = dict(safety)
        safety.update(ccfg.get("safety", {}))
        try:
            return fight(bot, limit=ccfg.get("fight_s", 210))  # 150: the search alone takes 60-90 s
        finally:
            safety.clear()
            safety.update(saved)
