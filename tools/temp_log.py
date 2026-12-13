"""Log GLaDOS CPU / GPU temperatures while the bot runs, to compare D2R settings (2026-12-13: CPU package 92 C and
GPU 88 C right after an LK session with no frame cap).

  python tools/temp_log.py                 # every 30 s to logs/temps.csv until stopped
  python tools/temp_log.py --summary       # mean / max per hour from logs/temps.csv, with whether D2R was running
"""
from __future__ import annotations

import argparse
import csv
import re
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT = ROOT / "logs" / "temps.csv"


def read() -> dict:
    s = subprocess.run(["sensors"], capture_output=True, text=True).stdout
    m = re.search(r"Package id 0:\s+\+([\d.]+)", s)
    g = subprocess.run(["nvidia-smi", "--query-gpu=temperature.gpu,clocks.gr,utilization.gpu",
                        "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout.strip().split(", ")
    from bot.io import game_running
    return {"time": time.strftime("%Y-%m-%d %H:%M:%S"), "cpu_c": float(m.group(1)) if m else "",
            "gpu_c": g[0] if len(g) == 3 else "", "gpu_mhz": g[1] if len(g) == 3 else "",
            "gpu_util": g[2] if len(g) == 3 else "", "d2r": int(game_running())}


def summary() -> None:
    rows = list(csv.DictReader(OUT.open()))
    by = defaultdict(list)
    for r in rows:
        if r["d2r"] == "1" and r["cpu_c"] and r["gpu_c"]:
            by[r["time"][:13]].append((float(r["cpu_c"]), float(r["gpu_c"])))
    print("hour            n  cpu mean/max  gpu mean/max  (D2R running only)")
    for h, v in sorted(by.items()):
        c, g = [x[0] for x in v], [x[1] for x in v]
        print(f"{h}  {len(v):3d}  {sum(c)/len(c):5.1f} {max(c):5.1f}  {sum(g)/len(g):5.1f} {max(g):5.1f}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--every", type=float, default=30)
    ap.add_argument("--summary", action="store_true")
    a = ap.parse_args()
    if a.summary:
        summary()
        return 0
    new = not OUT.exists()
    with OUT.open("a", newline="") as f:
        w = csv.DictWriter(f, ["time", "cpu_c", "gpu_c", "gpu_mhz", "gpu_util", "d2r"])
        if new:
            w.writeheader()
        while True:
            w.writerow(read())
            f.flush()
            time.sleep(a.every)


if __name__ == "__main__":
    raise SystemExit(main())
