import struct,csv,json,glob,sys
D=open(sys.argv[1],'rb').read(); m=D.rfind(b'\xc0\xed\xea\xc0')
ver,h1,h2,h3=struct.unpack('<HHHH',D[m+4:m+12]); p=m+20
# entry = u32 id, u16 monster, u32 first found (min since 1970), from +20; kept as (monster, found, id). Read from +14
# before 2026-12-18, which gave set 0 (Civerb's Ward) the header's zeros as its date, so it was dropped as unfound.
R=[(b,c,a) for a,b,c in (struct.unpack('<IHI',D[p+10*i:p+10*i+10]) for i in range(h1+h2+h3))]
S=R[:h1];U=R[h1:h1+h2];W=R[h1+h2:]
xr=lambda f: list(csv.DictReader(open('xl/'+f,encoding='latin-1'),delimiter='\t'))
# quest items (Amulet of the Viper, Staff of Kings, Horadric Staff, Hellforge Hammer, Khalim's Flail / Will) sit in
# uniqueitems.txt as spawnable but the game never records them (Stephen 2026-11-28: "I haven't found the Viper amulet?")
QUEST={r['code'] for f in ('misc.txt','weapons.txt','armor.txt') for r in csv.DictReader(open('txt105/'+f,encoding='latin-1'),delimiter='\t') if r.get('code') and r.get('quest') not in (None,'','0')}
el=lambda v: v['*ID'].isdigit() and v.get('disableChronicle')!='1' and v.get('spawnable')=='1' and (v.get('code') or v.get('item')) not in QUEST
us=[v for v in xr('uniqueitems.txt') if el(v)]; ss=[v for v in xr('setitems.txt') if el(v)]
rws=[v for v in xr('runes.txt') if v['complete']=='1']
fs={r[2] for r in S if r[1]}; fu={r[2] for r in U if r[1]}
# runeword id -> name from owned items
RWT={}
for v in rws: RWT.setdefault(tuple(v.get(f'Rune{i}') for i in range(1,7) if v.get(f'Rune{i}')),[]).append(v['*Rune Name'])
code=lambda c: struct.pack('<I',c).decode('latin-1').strip()
idn={}
def walk(o):
  if isinstance(o,dict):
    if o.get('runeword_id') is not None:
      n=RWT.get(tuple(code(s['code']) for s in o.get('sockets',[]) if s))
      if n: idn.setdefault(o['runeword_id'],n)
    for v in o.values(): walk(v)
  elif isinstance(o,list): [walk(v) for v in o]
for f in glob.glob('saves/*.json'): walk(json.load(open(f)))
idn.setdefault(20519,['Call to Arms'])
RN={v['Name']:v['*Rune Name'] for v in rws}
# ids the offsets get wrong (same table as bot/rw_targets.CHRONICLE_IDS): Bulwark is 27974, not 27368 (first seen
# in the stash 2026-11-27 13:08 = Stephen's Chronicle "First Found" for Bulwark)
FIXED={27974:'Bulwark'}
def rwname(i):
  if i in FIXED: return FIXED[i]
  n=i-27189 if i>27000 else (i-20506 if i-20506<80 else i-20505)
  return RN.get(f'Runeword{n}')
rwf=[];unk=[]
for r in W:
  n=rwname(r[2])
  (rwf.append(n) if n else unk.append(r[2]))
for i,n in idn.items():
  if rwname(i) not in n: unk.append(('MISMATCH',i,n,rwname(i)))
names={v['*Rune Name'] for v in rws}

# group missing items for display: uniques by slot (with base name), set items by set
def tsv(p): return list(csv.DictReader(open(p,encoding='latin-1'),delimiter='\t'))
BASE={}
for f in ('weapons.txt','armor.txt','misc.txt'):
  for r in tsv('txt105/'+f):
    if r.get('code'): BASE[r['code']]=(r['name'],r.get('type',''))
EQ={r['Code']:[r.get('Equiv1',''),r.get('Equiv2','')] for r in tsv('txt105/itemtypes.txt') if r.get('Code')}
SLOT=[('ring','Rings'),('amul','Amulets'),('char','Charms'),('jewl','Jewels'),('helm','Helms'),('tors','Body armor'),('shld','Shields'),('glov','Gloves'),('boot','Boots'),('belt','Belts'),('weap','Weapons')]
def slot(t):
  seen,q=set(),[t]
  while q:
    x=q.pop(0)
    if not x or x in seen: continue
    seen.add(x); q+=EQ.get(x,[])
  return next((lab for k,lab in SLOT if k in seen),'Other')
mug=[[v['index'],slot(BASE.get(v.get('code',''),('',''))[1]),BASE.get(v.get('code',''),('',''))[0]] for v in us if int(v['*ID']) not in fu]
msg=[[v['index'],v.get('set','')] for v in ss if int(v['*ID']) not in fs]
fug=[[v['index'],slot(BASE.get(v.get('code',''),('',''))[1]),BASE.get(v.get('code',''),('',''))[0]] for v in us if int(v['*ID']) in fu]
fsg=[[v['index'],v.get('set','')] for v in ss if int(v['*ID']) in fs]
# 2026-11-28: the Chronicle tab's full list shows every unique / set item with its picture, required level and
# properties (owned or not): du / ds = {name: [icon, level req, [property lines], base]}. Pictures as gen.py's icon().
import os, re
try:
  from fmt import fmt as _fmt
except Exception:  # an old pipeline without fmt.py: no property lines
  _fmt = None
ICONS = json.load(open('icon_map.json')) if os.path.exists('icon_map.json') else None
TIERC = {}
for f in ('weapons.txt', 'armor.txt', 'misc.txt'):
  for r in tsv('txt105/' + f):
    if r.get('code'): TIERC[r['code']] = 'ultra' if r['code'] == r.get('ultracode') else 'uber' if r['code'] == r.get('ubercode') else 'normal'
_key = lambda n: re.sub(r'[^a-z0-9]+', '_', n.lower().replace("'", '')).strip('_')
def cicon(kind, name, code):
  if not ICONS: return None
  k = _key(name); v = ICONS[kind].get(k) or ICONS[kind].get('the_' + k)
  a = (v or {}).get(TIERC.get(code, 'normal')) or ICONS['items'].get(code)
  col = ICONS['tints'][kind].get(k) or ICONS['tints'][kind].get('the_' + k)
  if a and col and code in ICONS['invtrans']: a = f'{a}~{col}'
  return a
ELN = {'fire': 'fire', 'ltng': 'lightning', 'cold': 'cold', 'pois': 'poison', 'mag': 'magic'}
def cmods(v, n):
  if not _fmt: return []
  out, split = [], {}
  for i in range(1, n + 1):
    c = v.get(f'prop{i}')
    if not c: continue
    el, _, part = c.partition('-')
    if el in ELN and part in ('min', 'max', 'len'):  # damage split over two properties: one line
      split.setdefault(el, {})[part] = (v.get(f'min{i}'), v.get(f'max{i}'))
      continue
    try: t = _fmt(c, v.get(f'par{i}'), v.get(f'min{i}'), v.get(f'max{i}'))
    except Exception: t = None
    if t and not t.startswith('[') and t not in out: out.append(t)
  for el, d in split.items():
    lo, hi = (d.get('min') or ('', ''))[0], (d.get('max') or ('', ''))[-1]
    if lo or hi: out.append(f'Adds {lo or hi}-{hi or lo} {ELN[el]} damage')
  return out
du = {v['index']: [cicon('uniques', v['index'], v.get('code', '')), v.get('lvl req', ''), cmods(v, 12), BASE.get(v.get('code', ''), ('', ''))[0]] for v in us}
ds = {v['index']: [cicon('sets', v['index'], v.get('item', '')), v.get('lvl req', ''), cmods(v, 9), BASE.get(v.get('item', ''), ('', ''))[0]] for v in ss}
out=dict(du=du,ds=ds,mug=mug,msg=msg,fug=fug,fsg=fsg,u=[sum(int(v['*ID']) in fu for v in us),len(us)], s=[sum(int(v['*ID']) in fs for v in ss),len(ss)], rw=sorted(set(rwf)), rwn=len(rws),hust=[n for n in RN.values() if n.startswith('Hustle')], counts=[h1,h2,h3],
  mu=sorted(v['index'] for v in us if int(v['*ID']) not in fu), ms=sorted(v['index'] for v in ss if int(v['*ID']) not in fs), unk=unk)
print(json.dumps(out))
