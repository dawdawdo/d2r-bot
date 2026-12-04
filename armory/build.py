"""Finish a scan: merge chron.json into pagedata.json, work out what changed since the
previous snapshot (prev.json), and write armory_built.html from armory.html.
Run from the scan folder after inv.py, gen.py and chron.py."""
import json, os, time, collections
D = json.load(open('pagedata.json'))
prev = json.load(open('prev.json')) if os.path.exists('prev.json') else {}
ch = json.load(open('chron.json')) if os.path.exists('chron.json') else None
if ch:
  if ch.get('unk'): print('WARNING chronicle ids not decoded:', ch['unk'])
  D['chron'] = {k: ch.get(k, []) for k in ('u', 's', 'rw', 'rwn', 'mu', 'ms', 'mug', 'msg', 'fug', 'fsg', 'du', 'ds')}

# ---- what changed: only recomputed when the saves actually changed ----
if prev and prev.get('snap') and prev.get('snap') != D.get('snap'):
  sig = lambda i: (i['n'], i['b'], i['q'], i.get('il'), i.get('e'))
  before = collections.Counter(sig(i) for i in prev.get('items', []))
  new = []
  for ix, i in enumerate(D['items']):
    k = sig(i)
    if before[k] > 0: before[k] -= 1
    else: new.append(ix)
  runes = {r: D['runes'][r] - prev.get('runes', {}).get(r, 0) for r in D['runes'] if D['runes'][r] != prev.get('runes', {}).get(r, 0)}
  pm, nm = prev.get('mats', {}), D.get('mats', {})  # uber keys, organs, essences, tokens, statues (2026-12-01)
  mats = {k: nm.get(k, 0) - pm.get(k, 0) for k in set(pm) | set(nm) if nm.get(k, 0) != pm.get(k, 0)}
  pc, nc = prev.get('chron', {}), D.get('chron', {})
  found = lambda key: sorted(set(pc.get(key, [])) - set(nc.get(key, [])))
  D['delta'] = dict(since=prev.get('snap'), items=new, runes=runes, mats=mats, u=found('mu'), s=found('ms'),
                    rw=sorted(set(nc.get('rw', [])) - set(pc.get('rw', []))))
elif prev.get('delta') and 'delta' not in D:
  D['delta'] = prev['delta']
# ---- when things first showed up: builds run on every save change now (2026-11-27), so "since the previous build"
# is a couple of minutes. Each item carries `nt` (ms it first appeared, 0 = before this was tracked) and `news` keeps
# 30 days of Chronicle finds and rune changes; the page shows whatever is newer than the viewer's last "Got it". ----
now = int(time.time() * 1000)
changed = bool(prev) and prev.get('snap') != D.get('snap')
sig = lambda i: (i['n'], i['b'], i['q'], i.get('il'), i.get('e'))
# 2026-12-01: an item is the same item while its seed (the save's per-item random id, unique for gear) and its name
# and base stay the same; a new runeword or a cube upgrade on the same item counts as new. Items that vanish keep
# their stamp in `gone` for 30 days: a death puts the worn gear on the corpse (not read), and picking the corpse up
# re-stamped all of Blizzaga's gear as new (12-01 04:41; ThroatCutter's 11-30 12:50). Older data without seeds
# falls back to matching by sig.
ikey = lambda i: f"{i['sd']}|{i['n']}|{i['b']}" if i.get('sd') else None
by_key = {ikey(i): i.get('nt', 0) for i in prev.get('items', []) if ikey(i)}
by_sig = collections.defaultdict(list)
for i in prev.get('items', []):
  if not ikey(i): by_sig[sig(i)].append(i.get('nt', 0))
gone = {k: v for k, v in (prev.get('gone') or {}).items() if now - v[1] < 30 * 86400 * 1000}
for i in D['items']:
  k = ikey(i)
  if k and k in by_key: i['nt'] = by_key.pop(k)
  elif k and k in gone: i['nt'] = gone.pop(k)[0]
  elif by_sig.get(sig(i)): i['nt'] = by_sig[sig(i)].pop(0)
  else: i['nt'] = now if changed else 0
for k, nt in by_key.items():  # in the previous build, not in this one
  gone[k] = [nt, now]
D['gone'] = gone
news = [e for e in prev.get('news', []) if now - e.get('t', 0) < 30 * 86400 * 1000]
dl = D.get('delta') or {}
if changed and dl.get('since') == prev.get('snap') and any(dl.get(k) for k in ('runes', 'mats', 'u', 's', 'rw')):
  news.append({'t': now, **{k: dl.get(k) or ({} if k in ('runes', 'mats') else []) for k in ('runes', 'mats', 'u', 's', 'rw')}})
D['news'] = news[-300:]
# ---- the bot character's stat totals for the Bot tab's "Current gear" (d2r-bot bot/gear.py) ----
try:
  import sys
  sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')))
  from pathlib import Path
  from bot.config import load_config
  from bot.gear import Tables, summary
  _ch = load_config()['game']['character']
  _tb = Tables(Path('.'))
  D['gear'] = summary(json.load(open(f'saves/{_ch}.json')), _tb) | {'char': _ch}
  # every played character's totals for the Stash tab's character view (2026-11-28)
  D['cs'] = {}
  for c in D.get('chars', []):
    if c.get('lv', 0) > 1 and os.path.exists(f"saves/{c['n']}.json"):
      try:
        D['cs'][c['n']] = summary(json.load(open(f"saves/{c['n']}.json")), _tb)
      except Exception as e:
        print('stat totals skipped for', c['n'], e)
except Exception as e:  # outside d2r-bot (the artifact pipeline) or a bad save: the page just shows no totals
  print('gear summary skipped:', e)
D['built'] = int(time.time() * 1000)
json.dump(D, open('pagedata.json', 'w'), separators=(',', ':'))
data = json.dumps(D, separators=(',', ':')).replace('</', '<\\/')
html = open('armory.html', encoding='utf-8').read().replace('__DATA__', data, 1)
open('armory_built.html', 'w', encoding='utf-8').write(html)
d = D.get('delta') or {}
print(f"built armory_built.html ({len(html)//1024} KB) · {len(D['items'])} items · chronicle U {D['chron']['u'][0]}/{D['chron']['u'][1]} "
      f"S {D['chron']['s'][0]}/{D['chron']['s'][1]} RW {len(D['chron']['rw'])}/{D['chron']['rwn']} · new items {len(d.get('items', []))}")
