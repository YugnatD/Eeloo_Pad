#!/usr/bin/env python3
"""List every LCSC number used on the v2 boards with its JLCPCB catalogue entry.  usage: check_lcsc.py <kicad_v2> <jlcpcb_parts.db>"""
import re, sqlite3, sys, collections
K, DB = sys.argv[1:3]
use = collections.defaultdict(lambda: [set(), set(), 0])
import pcbnew
for n in ('main', 'top', 'key', 'disp', 'thr', 'io'):
    for f in pcbnew.LoadBoard(f'{K}/{n}/{n}.kicad_pcb').GetFootprints():
        l = f.GetFieldText('LCSC Part') if f.HasField('LCSC Part') else ''
        if l and not f.IsDNP():
            u = use[l]; u[0].add(f.GetValue()); u[1].add(str(f.GetFPID().GetLibItemName())); u[2] += 1
c = sqlite3.connect(f'file:{DB}?mode=ro', uri=True); c.row_factory = sqlite3.Row
t = [r[0] for r in c.execute("select name from sqlite_master where type='table'")]
cols = {x: [r[1] for r in c.execute(f'pragma table_info({x})')] for x in t}
tab = next(x for x in t if any(k.lower() == 'lcsc' for k in cols[x])); col = next(k for k in cols[tab] if k.lower() == 'lcsc')
print(tab, cols[tab])
for l, (v, fp, q) in sorted(use.items(), key=lambda x: sorted(x[1][1])):
    r = c.execute(f'select * from {tab} where {col} in (?,?)', (l, l[1:])).fetchone()
    d = {k.lower(): r[k] for k in r.keys()} if r else {}
    print(l, 'x%d' % q, '/'.join(v), '|', '/'.join(fp)[:44], '=>', ' | '.join(str(d.get(k, ''))[:90] for k in ('mfr', 'mfr_part', 'package', 'library_type', 'stock', 'description')) if d else 'ABSENT')
