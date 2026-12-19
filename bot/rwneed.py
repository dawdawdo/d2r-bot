"""Chronicle runewords whose runes are on hand but whose base isn't (Stephen 2026-12-18: "easy for me to see the rune
words where I have the runes, but I need the base. I have a feeling there are some that aren't in the loot filter").

For each missing runeword the stash can pay for: the loot filter's white/superior base codes that fit it (so a drop
would show), and a few easy bases to look for when none does. The site's Runewords tab reads page["rwf"]. Read-only.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import chronicle, rw_targets as rt

RUNES = ("El Eld Tir Nef Eth Ith Tal Ral Ort Thul Amn Sol Shael Dol Hel Io Lum Ko Fal Lem Pul Um Mal Ist Gul Vex Ohm "
         "Lo Sur Ber Jah Cham Zod").split()


def filter_base_codes(flt: dict) -> set[str]:
    """Codes the filter shows as plain (white or superior) bases: the only way a runeword base gets picked up."""
    out = set()
    for r in flt.get("rules", []):
        if r.get("enabled") and r.get("ruleType") == "show" and \
                set(r.get("equipmentRarity") or []) & {"normal", "hiQuality"}:
            out |= set(r.get("equipmentItemCode") or [])
    return out


def easy_bases(t: rt.Tables, rw: dict, k: int = 3) -> list[str]:
    """A few bases that can hold the runeword, lowest level first, one per item type (a sword, a bow, a shield...)."""
    fits = sorted((int(b.get("levelreq") or 0), b.get("name", c), b.get("type", ""))
                  for c, b in t.bases.items() if t.fits(c, rw) and (b.get("spawnable", "1") == "1"))
    out, seen = [], set()
    for _, name, typ in fits:
        if typ not in seen:
            seen.add(typ)
            out.append(name)
        if len(out) == k:
            break
    return out


def summary(runes: dict[str, int], chron_ids: set[int], flt: dict, t: rt.Tables | None = None) -> dict:
    """{runeword: {"f": [filter bases that fit], "e": [easy bases]}} for missing runewords whose runes are all on hand."""
    t = t or rt.load()
    shown = filter_base_codes(flt)
    out = {}
    for rw in rt.missing(chron_ids, t):
        names = [RUNES[int(r[1:]) - 1] for r in rw["runes"]]
        if any(names.count(n) > runes.get(n, 0) for n in set(names)):
            continue
        f = sorted({t.bases[c].get("name", c) for c in shown if c in t.bases and t.fits(c, rw)})
        out[rw["name"]] = {"f": f, "e": easy_bases(t, rw)}
    return out


def for_page(cfg: dict, page: dict, stash: Path) -> dict:
    chron = chronicle.parse_chronicle(stash.read_bytes())
    flt = chronicle.read_filter(chronicle.live_filter(cfg))
    return summary(page.get("runes") or {}, chron.runewords, flt)


if __name__ == "__main__":
    from .config import load_config
    cfg = load_config()
    page = json.loads((rt.WORK / "pagedata.json").read_text())
    for n, v in for_page(cfg, page, chronicle.save_dir(cfg) / chronicle.STASH_FILE).items():
        print(f"{n:18} filter: {', '.join(v['f']) or '-':40} easy: {', '.join(v['e'])}")
