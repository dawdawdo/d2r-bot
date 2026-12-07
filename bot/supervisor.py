"""Keeps the bot running unattended: sessions back to back, backoff on trouble, remote control.

  python -m bot.supervisor            # runs until Ctrl+C; the bot itself still stops on F12

What should run lives in logs/desired.json ({"run": true, "tasks": "meph"}), written by `--start/--stop`, the local
web page, or the remote hook. The supervisor only ever starts `python -m bot.run`; everything in-game stays there.

- A session that ends on its own (150 runs done) starts again right away.
- F12 (or a stop request) sets run=false: a person asked for it, so stay stopped until told otherwise.
- A mouse trip (the cursor moved by a physical device; the bot saved & exited) is not F12: wait MOUSE_QUIET_S,
  then start again once the desktop has had no input for MOUSE_QUIET_S (2026-11-11: a 2 am trip stopped the
  night and left her dead in LK).
- Failure streaks / quick deaths (D2R won't start: an update or login prompt) back off 5 min, doubling to 1 h.
- A bot whose status.json hasn't moved for HANG_S is killed; the next session's start recovers the game.

A plan (`--plan "summoner:pk2=12 countess:pk1=12 nmandy" --fallback lk`, Stephen 2026-12-04: "run summoner and
countess until you have 12 of each key, then run andariel. If that fails for any reason, fall back to LK"): steps in
order, each run until its key goals are met (keys counted in the shared stash + the default character's save every
PLAN_EVERY_S); a step whose sessions end badly PLAN_FAILS times in a row is skipped; with every step done or skipped,
the fallback runs. `--start` or a task change from the site drops the plan.

Remote hook (optional, `remote.url` in config.local.yaml): every REMOTE_EVERY_S, POST status JSON to the URL with
`Authorization: Bearer <token>` (token in `remote.token_file`); the reply may carry {"desired": {...}} and/or
{"command": "stop_now" | "stop_after_run"}. Outbound HTTPS only: nothing listens on GLaDOS.
"""
from __future__ import annotations

import argparse
import csv
import json
import logging
import os
import platform
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from . import armory, control
from .config import ROOT, load_config

log = logging.getLogger("bot.supervisor")
DESIRED = ROOT / "logs" / "desired.json"
SUP_STATUS = ROOT / "logs" / "supervisor.json"
BOT_OUT = ROOT / "logs" / "supervisor_bot.out"
RUNS_CSV = ROOT / "runs.csv"
LOOT_CSV = ROOT / "logs" / "loot.csv"
TICK_S = 5
HANG_S = 20 * 60          # a Meph run times out at 7 min; 20 min without a status update = stuck
QUICK_S = 180             # a session shorter than this with no run done counts as "didn't start"
BACKOFF_S = (300, 600, 1200, 2400, 3600)
REMOTE_EVERY_S = 30
MOUSE_QUIET_S = 600       # after a mouse trip: this long since the trip, and this long with no desktop input
SESSION_RUNS = 150
PLAN_EVERY_S = 120        # how often a plan re-counts the keys in the saves
PLAN_FAILS = 2            # bad sessions in a row on one plan step: skip to the next
KEY_NAMES = {"pk1": "Terror", "pk2": "Hate", "pk3": "Destruction"}
DEFAULT = {"run": False, "tasks": "meph", "mode": "chests", "max_fail_streak": 4}


def read_desired() -> dict:
    try:
        return {**DEFAULT, **json.loads(DESIRED.read_text())}
    except (OSError, ValueError):
        return dict(DEFAULT)


def write_desired(**changes) -> dict:
    d = {**read_desired(), **changes, "updated": time.time()}
    DESIRED.parent.mkdir(exist_ok=True)
    tmp = DESIRED.with_suffix(".tmp")
    tmp.write_text(json.dumps(d))
    os.replace(tmp, DESIRED)
    return d


def tail_csv(path: Path, n: int) -> list[dict]:
    try:
        with open(path, newline="") as f:
            return list(csv.DictReader(f))[-n:]
    except OSError:
        return []


def tail_lines(path: Path, n: int) -> list[str]:
    try:
        return path.read_text(errors="replace").splitlines()[-n:]
    except OSError:
        return []


def parse_plan(text: str, fallback: str | None = None) -> dict:
    """ "summoner:pk2=12 countess:pk1=12 nmandy:date=2026-12-15" -> {"steps": [{"tasks", "until": {code: n}}...], "fallback", "failed"}"""
    steps = []
    for part in text.split():
        tasks, _, goals = part.partition(":")
        until = {}
        for g in filter(None, goals.split(",")):
            code, _, n = g.partition("=")
            if code.strip() == "date":  # "nmandy:date=2026-12-15": runs until that day (Stephen 12-07: SoJ a week)
                until["date"] = time.strftime("%Y-%m-%d", time.strptime(n.strip(), "%Y-%m-%d"))
            else:
                until[code.strip()] = int(n)
        steps.append({"tasks": tasks.strip(), "until": until})
    if not steps:
        raise ValueError("empty plan")
    return {"steps": steps, "fallback": fallback, "failed": []}


def key_counts(cfg: dict) -> dict | None:
    """Uber keys (pk1-3) in the shared stash and the default character's save; None if a save can't be read now
    (the bot may be writing it). Materials-tab stacks count their stack size (a 0 stack is a placeholder: 0); a key in
    her own inventory or stash is a real item: at least 1 (12-07: Blizzaga's inventory key reads stack 0, has filled
    cell (4, 0) since 12-04, and the plan sat at Hate 11 of 12 while the armory showed 12)."""
    from . import d2save

    sd = Path(os.path.expandvars(cfg["paths"]["save_dir"]))
    char = cfg["game"].get("default_character") or cfg["game"]["character"]
    try:
        t = d2save.tables()
        shared = [it for tab in d2save.read_d2i(sd / "ModernSharedStashSoftCoreV2.d2i", t) for it in tab.get("items") or []]
        own = d2save.read_d2s(sd / f"{char}.d2s", t).get("items") or []
    except Exception as e:  # noqa: BLE001
        log.debug("plan: keys not read (%s)", e)
        return None
    return count_keys_in(shared, own)


def count_keys_in(shared: list, own: list) -> dict:
    from . import d2save

    out = {k: 0 for k in KEY_NAMES}
    for items, placeholders in ((shared, True), (own, False)):
        for it in items:
            code = d2save.code_str(it["code"]).strip()
            if code in out:
                n = it.get("advanced_stash_stack_size")
                n = int(n) if n is not None else int(it.get("quantity") or 1)
                out[code] += n if placeholders else max(n, 1)
    return out


def _unmet(until: dict, keys: dict, today: str) -> bool:
    """A goal not met yet: fewer keys than wanted, or (date) that day not reached."""
    return any(today < n if k == "date" else keys.get(k, 0) < n for k, n in until.items())


def plan_step(plan: dict, keys: dict | None, today: str | None = None) -> str | None:
    """The tasks the plan wants now: the first step not skipped whose goals aren't met (a step without goals runs
    for good), else the fallback. Unknown key counts keep the current choice (None)."""
    if keys is None:
        return None
    today = today or time.strftime("%Y-%m-%d")
    for st in plan.get("steps") or []:
        if st["tasks"] in (plan.get("failed") or []):
            continue
        if not st.get("until") or _unmet(st["until"], keys, today):
            return st["tasks"]
    return plan.get("fallback")


class Supervisor:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.proc: subprocess.Popen | None = None
        self.started = 0.0
        self.out_offset = 0
        self.fails = 0              # sessions in a row that ended badly
        self.backoff_until = 0.0
        self.mouse_hold_until = 0.0  # set by a mouse trip; then also wait for a quiet desktop
        self._told_busy = False
        self.state = "idle"
        self.last_end = ""
        self.remote_at = 0.0
        r = (cfg.get("remote") or {})
        self.remote_url = r.get("url")
        self.remote_synced = False
        self.plan_at = 0.0
        self.plan_fails = 0
        tf = r.get("token_file")
        self.remote_token = Path(tf).expanduser().read_text().strip() if tf and Path(tf).expanduser().exists() else ""

    # -- sessions -------------------------------------------------------------------------------------
    def running(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def other_bot(self) -> bool:
        """A bot this supervisor didn't start (a terminal, the local web page) is running: never start a second."""
        st = control.read_status()
        mine = self.proc.pid if self.running() else None
        return (st.get("state") == "running" and st.get("pid") != mine
                and time.time() - float(st.get("updated", 0) or 0) < HANG_S)

    def start(self, d: dict) -> None:
        cmd = [sys.executable, "-m", "bot.run", "--mode", d["mode"], "--tasks", d["tasks"],
               "--runs", str(SESSION_RUNS), "--max-fail-streak", str(d["max_fail_streak"])]
        BOT_OUT.parent.mkdir(exist_ok=True)
        self.out_offset = BOT_OUT.stat().st_size if BOT_OUT.exists() else 0
        self.proc = subprocess.Popen(cmd, cwd=ROOT, stdout=open(BOT_OUT, "ab"), stderr=subprocess.STDOUT)
        self.started = time.time()
        self.state = "running"
        self.session = (d["mode"], d["tasks"])
        self.switching = False
        log.info("session started: %s (pid %d)", " ".join(cmd[3:]), self.proc.pid)

    def session_output(self) -> str:
        try:
            with open(BOT_OUT, "rb") as f:
                f.seek(self.out_offset)
                return f.read().decode(errors="replace")
        except OSError:
            return ""

    def ended(self) -> None:
        """The bot process exited: decide what comes next."""
        code = self.proc.returncode if self.proc else None
        out = self.session_output()
        took = time.time() - self.started
        runs_done = len(re.findall(r"run \d+/\d+ (?:ok|fail|chicken)", out))
        self.proc = None
        if getattr(self, "switching", False) and "stopped by kill switch" not in out and "mouse trip" not in out:
            self.switching = False
            self.fails, self.last_end, self.state = 0, "stopped to switch tasks", "idle"
            log.info("session stopped to switch tasks after %.0f min", took / 60)
            return
        if "stopped by mouse trip" in out:
            self.fails = 0
            self.mouse_hold_until = time.time() + MOUSE_QUIET_S
            self.last_end, self.state = "mouse trip: restarts after the desktop is quiet", "backoff"
            log.info("session stopped by a mouse trip: restarting after %d min with no desktop input",
                     MOUSE_QUIET_S // 60)
            return
        if "stopped by kill switch" in out or "stop requested" in out:
            why = "F12" if "stopped by kill switch" in out else "stop request"  # every session logs "kill switch armed"
            log.info("session stopped on purpose (%s): staying stopped", why)
            write_desired(run=False, stopped_by=why)
            self.fails, self.last_end = 0, f"stopped ({why})"
            self.state = "stopped"
            return
        bad = code != 0 and ("failures in a row" in out or (took < QUICK_S and not runs_done) or "Traceback" in out)
        if bad:
            self.fails += 1
            wait = BACKOFF_S[min(self.fails, len(BACKOFF_S)) - 1]
            self.backoff_until = time.time() + wait
            last = [ln for ln in out.splitlines() if "ERROR" in ln or "Error" in ln][-1:] or ["(no error line)"]
            self.last_end = f"failed ({self.fails} in a row): {last[0][-160:]}"
            self.state = "backoff"
            log.warning("session ended badly after %.0f s (%s); next try in %d min", took, self.last_end, wait // 60)
            self.plan_failed(read_desired())
            # 2026-11-21 03:25: D2R hung on a loading screen and every retry for 5 h met the same hung game
            self.restart_game()
        else:
            self.plan_fails = 0
            self.fails, self.last_end = 0, f"ended normally after {took / 60:.0f} min"
            self.state = "idle"
            log.info("session ended normally after %.0f min", took / 60)
            self.restart_game()

    def plan_failed(self, d: dict) -> None:
        """A bad session on a plan step: after PLAN_FAILS in a row, skip the step (the next one starts now)."""
        plan = d.get("plan")
        if not plan or d.get("tasks") == plan.get("fallback"):
            return
        self.plan_fails += 1
        if self.plan_fails < PLAN_FAILS:
            return
        failed = list(plan.get("failed") or []) + [d["tasks"]]
        log.warning("plan: %s failed %d sessions in a row: skipped", d["tasks"], self.plan_fails)
        write_desired(plan={**plan, "failed": failed})
        self.plan_fails, self.fails, self.backoff_until = 0, 0, 0.0
        self.plan_at = 0.0

    def plan_tick(self, d: dict) -> dict:
        """Keep desired tasks on the plan's current step (re-counted every PLAN_EVERY_S)."""
        plan = d.get("plan")
        if not plan or not d.get("run") or time.time() - self.plan_at < PLAN_EVERY_S:
            return d
        self.plan_at = time.time()
        keys = key_counts(self.cfg)
        want = plan_step(plan, keys)
        if keys is not None:
            self.plan_keys = keys
        if want and want != d.get("tasks"):
            have = ", ".join(f"{KEY_NAMES[k]} {n}" for k, n in (keys or {}).items())
            log.info("plan: keys %s -> %s (was %s)", have, want, d.get("tasks"))
            self.plan_fails = 0
            d = write_desired(tasks=want, set_by="plan")
        return d

    def restart_game(self) -> None:
        """A finished session leaves her at the menu: close D2R so the next session starts it fresh (it grows in
        RAM and GPU memory over hours). Not after F12 / Stop / a mouse trip: Stephen may be about to play."""
        from .io import close_game

        try:
            log.info("closed D2R after the session" if close_game() else "D2R did not close")
        except Exception as e:  # noqa: BLE001  never let this stop the supervisor
            log.warning("closing D2R failed: %s", e)

    def stop(self, now: bool) -> None:
        if self.running():
            control.request("now" if now else "after_run")
            log.info("asked the bot to stop %s", "now" if now else "after this run")

    def check_hang(self) -> None:
        st = control.read_status()
        upd = float(st.get("updated", 0) or 0)
        if self.running() and upd and time.time() - max(upd, self.started) > HANG_S:
            log.error("no status update for %d min: killing the bot (pid %d)", HANG_S // 60, self.proc.pid)
            self.proc.kill()
            self.proc.wait(timeout=30)
            self.ended()

    # -- remote ---------------------------------------------------------------------------------------
    def snapshot(self) -> dict:
        return {
            "machine": platform.node(), "ts": time.time(),
            "supervisor": {"state": self.state, "fails": self.fails, "backoff_until": self.backoff_until,
                           "last_end": self.last_end, "pid": self.proc.pid if self.running() else None},
            "desired": read_desired(), "bot": control.read_status(), "keys": getattr(self, "plan_keys", None),
            "runs": tail_csv(RUNS_CSV, 30 if self.remote_synced or not self.remote_url else 1000),  # 1st: backfill
            "loot": [ln for ln in tail_lines(LOOT_CSV, 40)],
        }

    def remote(self) -> None:
        if not self.remote_url or time.time() - self.remote_at < REMOTE_EVERY_S:
            return
        self.remote_at = time.time()
        req = urllib.request.Request(self.remote_url, data=json.dumps(self.snapshot(), default=str).encode(),
                                     headers={"Content-Type": "application/json", "User-Agent": "d2r-bot-supervisor/1",
                                              "Authorization": f"Bearer {self.remote_token}"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                reply = json.loads(resp.read() or b"{}")
        except Exception as e:  # the site being down must never stop the bot
            log.debug("remote check-in failed: %s", e)
            return
        self.remote_synced = True
        want = reply.get("desired")
        if isinstance(want, dict):
            keep = {k: want[k] for k in ("run", "tasks", "mode", "max_fail_streak") if k in want}
            cur = read_desired()
            if keep.get("run"):
                keep["stopped_by"] = None  # started from the site: an old F12 no longer applies
            if any(cur.get(k) != v for k, v in keep.items()):
                log.info("remote: desired %s", keep)
                if cur.get("plan") and keep.get("tasks") not in (None, cur.get("tasks")):
                    keep["plan"] = None  # Stephen picked a task on the site: that replaces the plan
                    log.info("remote: task picked on the site, plan dropped")
                write_desired(**keep, set_by="remote")
        cmd = reply.get("command")
        if cmd in ("stop_now", "stop_after_run"):
            log.info("remote: %s", cmd)
            write_desired(run=False, set_by="remote")
            self.stop(now=cmd == "stop_now")

    # -- loop -----------------------------------------------------------------------------------------
    def write_status(self) -> None:
        tmp = SUP_STATUS.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.snapshot()["supervisor"] | {"updated": time.time()}))
        os.replace(tmp, SUP_STATUS)

    def f12_seen(self, d: dict) -> bool:
        """F12 ended a session (ours or one started elsewhere) after the last desired change: stay stopped."""
        st = control.read_status()
        upd = float(st.get("updated", 0) or 0)
        return (st.get("state") == "idle" and "kill switch" in (st.get("tally") or {})
                and upd > float(d.get("updated", 0) or 0))

    def desk_quiet(self, idle_seconds=None) -> bool:
        """After a mouse trip: wait MOUSE_QUIET_S, then until nobody has touched the desktop for as long."""
        if not self.mouse_hold_until:
            return True
        if time.time() < self.mouse_hold_until:
            return False
        if idle_seconds is None:
            from .io import idle_seconds
        idle = idle_seconds()
        if idle is not None and idle < MOUSE_QUIET_S:
            if not self._told_busy:
                log.info("desktop in use (input %.0f s ago): waiting for %d quiet min", idle, MOUSE_QUIET_S // 60)
                self._told_busy = True
            return False
        self.mouse_hold_until, self._told_busy = 0.0, False
        return True

    def tick(self) -> None:
        d = read_desired()
        if self.proc is not None and self.proc.poll() is not None:
            self.ended()
            d = read_desired()
        d = self.plan_tick(d)
        if d["run"] and not self.running() and self.f12_seen(d):
            log.info("F12 ended the last session: staying stopped")
            d = write_desired(run=False, stopped_by="F12")
        self.check_hang()
        if d["run"] and not self.running():
            if self.other_bot():
                self.state = "busy (another bot is running)"
            elif time.time() >= self.backoff_until and self.desk_quiet():
                self.start(d)
            else:
                self.state = "backoff"
        elif (d["run"] and self.running() and not getattr(self, "switching", False)
              and getattr(self, "session", None) not in (None, (d["mode"], d["tasks"]))):
            log.info("tasks changed to %s: stopping after this run to restart with them", d["tasks"])
            self.switching = True
            self.stop(now=False)
        elif not d["run"] and self.running() and control.read() is None:
            self.stop(now=False)
        elif not d["run"] and not self.running():
            self.state = "stopped" if d.get("stopped_by") else "idle"
        self.remote()
        if self.remote_url:
            armory.maybe_refresh(self.cfg)  # new save backup -> rebuild + upload the armory, in a thread
        self.write_status()

    def loop(self) -> None:
        log.info("supervisor up (remote %s)", self.remote_url or "off")
        while True:
            try:
                self.tick()
            except Exception:
                log.exception("supervisor tick failed")
            time.sleep(TICK_S)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--start", metavar="TASKS", help="set desired: run these tasks (e.g. meph, lk, lk,meph) and exit")
    ap.add_argument("--stop", action="store_true", help="set desired: stop after the current run, and exit")
    ap.add_argument("--plan", metavar="STEPS", help='run steps in order until their key goals are met, e.g. '
                    '"summoner:pk2=12 countess:pk1=12 nmandy" (pk1 Terror, pk2 Hate, pk3 Destruction), and exit')
    ap.add_argument("--fallback", metavar="TASKS", help="with --plan: what runs once every step is done or skipped")
    a = ap.parse_args(argv)
    if a.plan:
        plan = parse_plan(a.plan, a.fallback)
        print(write_desired(run=True, tasks=plan["steps"][0]["tasks"], plan=plan, stopped_by=None, set_by="cli"))
        return 0
    if a.start:
        print(write_desired(run=True, tasks=a.start, plan=None, stopped_by=None, set_by="cli"))
        return 0
    if a.stop:
        print(write_desired(run=False, set_by="cli"))
        return 0
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
                        handlers=[logging.FileHandler(ROOT / "logs" / "supervisor.log"), logging.StreamHandler()])
    # One supervisor at a time: GLaDOS also starts one from ~/.config/autostart at login (2026-11-13).
    lock = open(ROOT / "logs" / "supervisor.lock", "w")
    try:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        log.error("another supervisor is already running (logs/supervisor.lock): exiting")
        return 1
    Supervisor(load_config()).loop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
