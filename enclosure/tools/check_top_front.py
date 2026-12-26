#!/usr/bin/env python3
"""Front-side parts of the TOP and KEY boards against the back of the panel: smallest height free above the PCB face over each part."""
import os, sys, pcbnew
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_walls import region, D
from shapely.geometry import box, Point
from shapely.ops import unary_union
mm=pcbnew.ToMM; ZF=-5.0                                     # front face of both boards
zs=sorted({float(z) for z in D['FrontL']['z'] if -5.0<float(z)<0})
R={z:unary_union([region(D[n]['z'][k]) for n in('FrontL','FrontR') for k in D[n]['z'] if float(k)==z]) for z in zs}
for b in('top','key'):
    bd=pcbnew.LoadBoard(f'/home/tanguy/Desktop/Eeloo_Pad/kicad_v2/{b}/{b}.kicad_pcb'); out={}
    fs=[f for f in bd.GetFootprints() if not f.IsFlipped() and f.GetReference()[0] in 'RCDU']
    for f in fs:
        q=f.GetCourtyard(f.GetLayer()).BBox(); p=box(mm(q.GetLeft()),mm(q.GetTop()),mm(q.GetRight()),mm(q.GetBottom()))
        hit=[z for z in zs if R[z].intersection(p).area>1e-3]
        out[f.GetReference()]=(round((min(hit) if hit else 0)-ZF,2), str(f.GetFPID().GetLibItemName()))
    pk={}
    for r,(h,n) in out.items(): pk.setdefault((h,n),[]).append(r)
    for (h,n),r in sorted(pk.items()): print(b,'free height',h,'mm',n,len(r),' '.join(sorted(r))[:150])
    if b=='top':
        for f in bd.GetFootprints():
            if f.GetReference() in('LED38','LED39','LED40','SW17','SW18','SW19'):
                x,y=mm(f.GetPosition().x),mm(f.GetPosition().y); c=[g for g in f.Pads() if mm(g.GetDrillSize().x)>3.5]
                if c: x,y=mm(c[0].GetPosition().x),mm(c[0].GetPosition().y)
                print(f.GetReference(),f.GetValue(),(round(x,4),round(y,4)),'light window clear over 3.2 x 2.8:',all(not R[z].intersects(box(x-1.6,y-1.4,x+1.6,y+1.4)) for z in zs) )
