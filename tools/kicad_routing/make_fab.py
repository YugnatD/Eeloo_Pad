"""make_fab.py <kicad_dir> : JLCPCB BOM + CPL from the PCB (honours PCB DNP / exclude attributes, drops test points and board-only parts)."""
import sys, csv, pcbnew
from collections import OrderedDict
d=sys.argv[1]
b=pcbnew.LoadBoard(f'{d}/Eeloo_Pad.kicad_pcb')
info={}
for f in b.GetFootprints():
    a=f.GetAttributes()
    info[f.GetReference()]=dict(dnp=f.IsDNP(),nobom=bool(a&pcbnew.FP_EXCLUDE_FROM_BOM),nopos=bool(a&pcbnew.FP_EXCLUDE_FROM_POS_FILES),bo=bool(a&pcbnew.FP_BOARD_ONLY),
        value=f.GetValue(),fp=f.GetFPIDAsString().split(':')[-1],lcsc=(f.GetField('LCSC Part').GetText() if f.GetField('LCSC Part') else ''))
skip=lambda r,i: i['dnp'] or i['nobom'] or i['bo'] or r.startswith(('#','JS','H','TP'))
key=lambda r:(r.rstrip('0123456789'),int(''.join(c for c in r if c.isdigit()) or 0))
g=OrderedDict()
for r in sorted(info,key=key):
    i=info[r]
    if skip(r,i): continue
    g.setdefault((i['value'],i['fp'],i['lcsc']),[]).append(r)
with open(f'{d}/fab/Eeloo_Pad_BOM_JLCPCB.csv','w',newline='') as fh:
    w=csv.writer(fh); w.writerow(['Comment','Designator','Footprint','LCSC Part #'])
    for (v,fp,l),refs in g.items(): w.writerow([v,','.join(refs),fp,l])
rows=list(csv.DictReader(open(f'{d}/fab/pos_raw.csv'))); n=0
with open(f'{d}/fab/Eeloo_Pad_CPL_JLCPCB.csv','w',newline='') as fh:
    w=csv.writer(fh); w.writerow(['Designator','Mid X','Mid Y','Layer','Rotation'])
    for r in rows:
        i=info.get(r['Ref'])
        if not i or skip(r['Ref'],i) or i['nopos']: continue
        w.writerow([r['Ref'],r['PosX']+'mm',r['PosY']+'mm','Top' if r['Side']=='top' else 'Bottom',r['Rot']]); n+=1
print('BOM lines',len(g),'parts',sum(len(v) for v in g.values()),'CPL rows',n)
print('no LCSC:',[(v,len(r)) for (v,fp,l),r in g.items() if not l])
