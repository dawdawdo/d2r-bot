"""Bot controller: ties capture, classifier and guarded input together.

Every observe/act call checks the kill switch. Input is only sent while the game
window is in the foreground, so a stray click never lands in another app.
"""
from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Iterable

import cv2
import numpy as np

from .io import Capture, GuardedInput, Input, Window
from .killswitch import KillSwitch

log = logging.getLogger(__name__)


class BotError(RuntimeError):
    """A step failed (timeout, unexpected screen). The run should be aborted/recovered."""


class GameSkipped(BotError):
    """This game can't be finished but nothing went wrong (Meph parked out of reach): just start the next one."""


class Chicken(BotError):
    """HP fell below the chicken threshold: leave the game now."""


class Died(BotError):
    """HP orb is empty: the character is dead."""


class Danger(BotError):
    """Energy shield broken and no potion helps, but life is still fine: leave this camp (flee)."""


class RunTimeout(BotError):
    """The run went past its deadline while out of town (stuck somewhere)."""


class Controller:
    def __init__(self, window: Window, capture: Capture, inp: Input, classifier, kill: KillSwitch,
                 cfg: dict, clock=time.monotonic) -> None:
        self.window = window
        self.capture = capture
        self.input = GuardedInput(inp, kill)
        self.classifier = classifier
        self.kill = kill
        self.cfg = cfg
        self.clock = clock
        self.frame: np.ndarray | None = None
        self.deadline: float | None = None  # clock() time; checked while guarding (out of town)
        self.state = "unknown"
        self.poll = 0.25  # seconds between observations in wait_for
        self._templates: dict[str, np.ndarray] = {}
        # HP guardian: active only while out of town (enable with guard(True)).
        self.guarding = False
        self.hp: float | None = None
        self.mp: float | None = None
        self._last_potion = -99.0
        self.no_potions = False   # rejuv refill: leave (flee or chicken) rather than drink
        self.flee_ok = False      # run_route: Danger (skip the camp) instead of Chicken while life is fine
        self._flee_quiet = -99.0  # after a flee: don't raise Danger again while teleporting away
        self.scan_jumped = False  # lk.open_chest: the last hover scan ended on a view jump
        self._stop_raised = False
        self._stop_next = 0.0
        self.recorder = None  # bot.recorder.Recorders: training data while out of town (watch only)

    # --- perception -------------------------------------------------------
    def observe(self) -> str:
        self.kill.check()
        self._check_stop()
        self.frame = self.capture.grab()
        self.state = self.classifier.classify(self.frame)
        if self.state == "in_game":
            self._check_vitals()
        self._check_deadline()
        return self.state

    def _check_stop(self) -> None:
        """A "stop now" from the web page (bot/control.py): raised once, from a guarded (out-of-town)
        or town tick, so the caller's save & exit still runs."""
        from . import control

        if self._stop_raised or self.clock() < self._stop_next:
            return
        self._stop_next = self.clock() + 1.0  # a file check per second is plenty
        if control.read() == "now":
            self._stop_raised = True
            raise control.StopNow("stop requested from the web page")

    def guard(self, on: bool) -> None:
        self.guarding = on
        if not on and self.recorder is not None:
            self.recorder.reset()

    def det(self, frame, cls: str, box=None, point=None, **extra) -> None:
        """Detector auto-label (bot.recorder.DetSaver): watch only, never raises."""
        rec = self.recorder
        if rec is None or getattr(rec, "det", None) is None:
            return
        try:
            rec.det.save(frame, cls, box, point, act=getattr(self, "act", 0), **extra)
        except Exception as ex:  # noqa: BLE001
            log.debug("det label: %s", ex)

    def _check_vitals(self) -> None:
        from .vision.orbs import died_text, orb_pcts

        orbs = orb_pcts(self.frame, self.cfg["vision"]["orbs"])
        self.hp, self.mp = orbs["hp"], orbs["mp"]
        if not self.guarding:
            return
        rec = self.recorder
        if rec is not None:
            try:
                rec.tick(self.frame, self.hp, self.mp, f"a{getattr(self, 'act', 0)}")
            except Exception as ex:  # noqa: BLE001 - training data must never stop a run
                log.debug("recorder: %s", ex)
        s = self.cfg["safety"]
        dead_text = self.hp > 1 and self.hp < 95 and died_text(self.frame)  # (a full orb is no death screen: skip it)
        if self.hp <= 1 or dead_text:
            if rec is not None:
                rec.event("died", f"a{getattr(self, 'act', 0)}")
            self.save_failure("died")
            raise Died("HP orb empty" if not dead_text else f"death screen (the orb read {self.hp:.0f} %)")
        if self.hp < s["chicken_hp_pct"]:
            if rec is not None:
                rec.event("chicken", f"a{getattr(self, 'act', 0)}")
            self.save_failure(f"chicken_hp{int(self.hp)}")
            # the Esc menu takes seconds, and at 48% of 201 life that was too slow (death, 2026-11-06 20:49)
            key = self.potion_key("hp")
            if key is not None:
                log.info("chicken at HP %.0f%%: potion %s on the way out", self.hp, key)
                self._ensure_foreground()
                self.input.press(key)
                self.potions_used = getattr(self, "potions_used", 0) + 1
            raise Chicken(f"HP {self.hp}% < {s['chicken_hp_pct']}%")
        # Energy Shield gone (mana empty) while already hurt: life falls very fast from here.
        if self.mp < s.get("es_broken_mp_pct", 0) and self.hp < s.get("es_broken_hp_pct", 0):
            # A belt rejuv refills mana and the shield is back: drink once; still broken after the
            # cooldown (or nothing to drink) -> chicken. (2026-10-27: most chickens were this, HP ~70%.)
            can_drink = not self.no_potions and self.clock() - self._last_potion > s.get("potion_cooldown_s", 1.5)
            key = self.potion_key("mp") if can_drink else None
            if key is not None:
                self._last_potion = self.clock()
                log.info("energy shield broken (HP %.0f%% MP %.0f%%) -> potion %s", self.hp, self.mp, key)
                self._ensure_foreground()
                self.input.press(key)
                self.potions_used = getattr(self, "potions_used", 0) + 1
                return
            if self.flee_ok and self.hp >= s.get("flee_hp_pct", 60):
                if self.clock() < self._flee_quiet:
                    return  # already fleeing; the HP chicken above still applies
                self._flee_quiet = self.clock() + s.get("flee_quiet_s", 4.0)
                self.save_failure(f"flee_es_hp{int(self.hp)}_mp{int(self.mp)}")
                raise Danger(f"energy shield broken: MP {self.mp}%, HP {self.hp}%")
            self.save_failure(f"chicken_es_hp{int(self.hp)}_mp{int(self.mp)}")
            raise Chicken(f"energy shield broken: MP {self.mp}%, HP {self.hp}%")
        if (getattr(self, "cure_poison", False) and self.hp < s.get("cure_below_pct", 92)
                and self.clock() - getattr(self, "_last_antidote", 0.0) > 1.5):
            # not at full life: she gets re-poisoned at once, and three antidotes went in 5 s at 100 % (14:52)
            from .vision.orbs import belt_kinds, poisoned

            if poisoned(self.frame, self.cfg["vision"]["orbs"]["hp"]):
                # an antidote cures the poison: its ticks took her from ~90 to ~50 % in 2-3 s in every Andariel
                # chicken (2026-11-23, green orb each time); +poison resist for a while too
                kinds = belt_kinds(self.frame, self.cfg["vision"]["belt"])
                key = next((k for k, kind in zip(self.cfg["hotkeys"]["potions"], kinds) if kind == "antidote"), None)
                if key is not None:
                    self._last_antidote = self.clock()
                    log.info("poisoned (HP %.0f%%) -> antidote %s", self.hp, key)
                    self._ensure_foreground()
                    self.input.press(key)
                    self.potions_used = getattr(self, "potions_used", 0) + 1
                    return
        low = not self.no_potions and (self.hp < s["potion_hp_pct"] or self.mp < s.get("potion_mp_pct", 0))
        if low and self.clock() - self._last_potion > self.cfg["safety"].get("potion_cooldown_s", 1.5):
            self._last_potion = self.clock()
            key = self.potion_key("hp" if self.hp < s["potion_hp_pct"] else "mp")
            if key is None:
                log.warning("HP %.0f%%: belt is empty", self.hp)
                return
            log.info("HP %.0f%% MP %.0f%% -> potion %s", self.hp, self.mp, key)
            self._ensure_foreground()
            self.input.press(key)
            # belt potions drunk since the last refill: the belt reader sees only the bottom row, so a column with
            # one potion left looks full (bot/a1town.py refills at Akara after RESTOCK_AFTER of these)
            self.potions_used = getattr(self, "potions_used", 0) + 1

    def potion_key(self, want: str | None = None) -> str | None:
        """Hotkey of the first belt slot that still holds a potion (None if all empty). With `want`
        ('hp' or 'mp'), a slot of that kind (or a rejuv) first: Meph runs carry red and blue potions."""
        from .vision.orbs import belt_kinds

        frame = self.frame if self.frame is not None else self.capture.grab()
        slots = list(zip(self.cfg["hotkeys"]["potions"], belt_kinds(frame, self.cfg["vision"]["belt"])))
        if want:
            for key, kind in slots:
                if kind in (want, "rejuv"):
                    return key
        for key, kind in slots:
            if kind is None or kind == "antidote":  # antidotes are drunk on purpose (bot/andy.py), not for life
                continue
            if want == "hp" and kind == "mp" and (self.mp or 0) >= 70:
                continue  # a mana potion does nothing for life when the shield is full (3 wasted, 2026-11-01)
            return key
        return None

    def check(self) -> None:
        """Cheap guardian tick for tight loops: observe (which runs the HP checks)."""
        self.observe()

    def sleep(self, seconds: float, tick: float = 0.1) -> None:
        """Kill-switch-aware sleep that keeps checking HP while guarding."""
        end = self.clock() + seconds
        while True:
            left = end - self.clock()
            if left <= 0:
                return
            self.kill.sleep(min(tick, left))
            if self.guarding:
                self._guard_frame(self.capture.grab())

    def _guard_frame(self, frame: np.ndarray) -> None:
        """Run the HP checks on a frame, but only if it really is gameplay (not loading/menus)."""
        if not self.guarding:
            return
        self.frame = frame
        self.state = self.classifier.classify(frame)
        if self.state == "in_game":
            self._check_vitals()
        self._check_deadline()

    def _check_deadline(self) -> None:
        if self.guarding and self.deadline is not None and self.clock() > self.deadline:
            self.deadline = None  # raise once; save & exit must be able to run
            raise RunTimeout("run timeout: still out of town past the deadline")

    def wait_for(self, states: str | Iterable[str], timeout: float, poll: float | None = None,
                 quiet: Iterable[str] = ()) -> str:
        """Wait until the screen is one of `states`. On timeout: BotError, and a failure frame unless the last state
        is in `quiet` (an expected one the caller handles, e.g. still loading)."""
        want = {states} if isinstance(states, str) else set(states)
        poll = self.poll if poll is None else poll
        deadline = self.clock() + timeout
        while True:
            s = self.observe()
            if s in want:
                return s
            if self.clock() >= deadline:
                if s not in quiet:
                    self.save_failure(f"wait_for_{'_'.join(sorted(want))}_got_{s}")
                raise BotError(f"timeout waiting for {sorted(want)}; last state {s!r}")
            self.kill.sleep(poll)

    def wait_still(self, timeout: float = 6.0, thresh: float = 2.5, settle: int = 2,
                   poll: float = 0.15, min_wait: float = 0.3) -> bool:
        """Wait until the view stops moving (character finished walking). Returns False on timeout."""
        self.sleep(min_wait)
        deadline = self.clock() + timeout
        prev = None
        calm = 0
        while self.clock() < deadline:
            full = self.capture.grab()
            self._guard_frame(full)
            f = cv2.resize(full[:590], (160, 74), interpolation=cv2.INTER_AREA)
            if prev is not None:
                calm = calm + 1 if np.abs(f.astype(np.int16) - prev).mean() < thresh else 0
                if calm >= settle:
                    return True
            prev = f.astype(np.int16)
            self.kill.sleep(poll)
        return False

    def find(self, template: str, region=None, threshold: float = 0.8) -> tuple[int, int] | None:
        """Top-left of the best match of bot/assets/templates/<template> in the current frame."""
        from .vision.screen import ASSETS, match_score

        img = self._templates.get(template)
        if img is None:
            img = cv2.imread(str(ASSETS / template))
            if img is None:
                raise FileNotFoundError(template)
            self._templates[template] = img
        self.observe()
        score, loc = match_score(self.frame, img, region)
        log.debug("find %s score %.2f at %s", template, score, loc)
        return loc if score >= threshold else None

    # --- action -----------------------------------------------------------
    def _ensure_foreground(self, timeout: float = 5.0) -> None:
        """Popups (notifications, a desktop menu) steal focus: take it back, or give up after `timeout`."""
        deadline = self.clock() + timeout
        while not self.window.is_foreground():
            if self.clock() >= deadline:
                raise BotError("game window is not in the foreground; refusing to send input")
            log.info("game window lost focus; refocusing")
            self.window.focus()
            self.kill.sleep(0.25)

    def click(self, x: int, y: int, button: str = "left", hover: float = 0.08) -> None:
        _, _, w, h = self.window.client_rect()
        if not (0 <= x < w and 0 <= y < h):  # outside the client = clicking the desktop (2026-10-26:
            log.warning("click (%d, %d) outside the game window; clamped", x, y)  # opened its menu)
            x, y = min(max(int(x), 2), w - 3), min(max(int(y), 2), h - 3)
        if self.guarding:
            self.observe()
        self._ensure_foreground()
        self.input.click(x, y, button, hover)

    def click_ui(self, name: str) -> None:
        """Click a named point from config `ui` (client coords)."""
        x, y = self.cfg["ui"][name]
        log.debug("click %s at (%d, %d)", name, x, y)
        self.click(x, y)

    def press(self, key: str) -> None:
        self._ensure_foreground()
        self.input.press(key)

    def release_all(self) -> None:
        self.input.release_all()

    # --- diagnostics ------------------------------------------------------
    def save_failure(self, note: str) -> Path | None:
        if self.frame is None:
            return None
        d = Path(self.cfg["paths"]["failures"])
        d.mkdir(parents=True, exist_ok=True)
        p = d / f"{time.strftime('%Y%m%d-%H%M%S')}_{note}.png"
        cv2.imwrite(str(p), self.frame)
        log.warning("saved failure frame %s", p.name)
        return p
