"""The Summoner (Act 2 Hell, Arcane Sanctuary): Keys of Hate. Blizzaga.

Arcane Sanctuary waypoint -> his platform along a recorded route (bot/summoner.teach_replay: Stephen recorded it 12-04
with single clicks; her own run along it is the reference since, maps/blizzaga_hell/summoner_route_bot) -> the fight
(TeachFight: the Andariel loop, his bar looked for where Stephen aimed) -> loot. Games end in the sanctuary, so the next
spawns in Lut Gholein; the run loop takes it to the Rogue Encampment's stash and vendors (a1_town), like the Countess.
"""
from __future__ import annotations

import logging
import time

from ..controller import BotError, Controller
from . import Task

log = logging.getLogger(__name__)


class Summoner(Task):
    name = "summoner"
    act = 1
    enter_wp = "wp_arcane_sanctuary"
    a1_start = True
    a1_town = True
    needs_rejuvs = False
    vendor_potions = True  # Akara's healing / mana potions in the belt
    min_free = 10
    needs_merc = True
    antidote_cols = 0

    @classmethod
    def ready(cls, cfg: dict) -> bool:
        from ..summoner import ROUTE_DIR, route_dir

        return (route_dir() / "route.json").exists() or (ROUTE_DIR / "route.json").exists()

    def enter(self, bot: Controller, stow: bool = False, chained: bool = False) -> None:
        from ..town import act1_to, act2_to, act4_to

        bot.keep_vendor_potions = True
        if not chained:
            act = getattr(bot, "act", 1)
            if act == 1:
                act1_to(bot, self.enter_wp)
            elif act == 2:
                act2_to(bot, self.enter_wp)
            elif act == 4:
                act4_to(bot, self.enter_wp, area=None)
            else:
                raise BotError(f"summoner: games should start in Act 1 (spawned in Act {act})")
        bot.wait_still(timeout=3)

    def farm(self, bot: Controller) -> dict:
        from ..durance import automap_shown
        from ..lk import TerrorZone
        from ..summoner import run_teach
        from ..town import cast_buffs, cast_warcries
        from .andariel import terror_seen

        scfg = self.cfg.get("summoner", {})
        bot.deadline = bot.clock() + scfg.get("timeout_s", 300)
        if self.cfg["game"].get("skip_terror", True) and terror_seen(bot):
            raise TerrorZone("the Arcane Sanctuary is terrorized this hour")
        if automap_shown(bot.capture.grab()):
            bot.press("tab")  # the route's views have no automap overlay
            bot.kill.sleep(0.3)
        cast_warcries(bot)
        cast_buffs(bot)
        bot.cries_at = time.time()
        safety = self.cfg["safety"]
        saved = dict(safety)
        safety.update(scfg.get("safety", {}))
        try:
            res = run_teach(bot, limit=scfg.get("fight_s", 120))
        finally:
            safety.clear()
            safety.update(saved)
        log.info("summoner: %s", res)
        return {"summoner": res["summoner"], "picked": res["picked"], "cleared": res.get("cleared", False)}
