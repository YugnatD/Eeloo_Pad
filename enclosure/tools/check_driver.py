#!/usr/bin/env python3
"""Straight screwdriver access: free radius around each board-screw axis, in the case sections behind the screw head."""
import json, os, sys, math, pcbnew
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_walls import region, D
from shapely.geometry import Point
from shapely.ops import unary_union
mm=pcbnew.ToMM
zs=sorted({float(z) for z in D['FrontL']['z']},reverse=True)
R={z:unary_union([region(D[n]['z'][k]) for n in('FrontL','FrontR') for k in D[n]['z'] if float(k)==z]) for z in zs}
S=[]
for b,zh in (('top',-6.6),('key',-6.6),('disp',-13.7),('thr',-13.6),('io',-44.6)):
    bd=pcbnew.LoadBoard(f'/home/tanguy/Desktop/Eeloo_Pad/kicad_v2/{b}/{b}.kicad_pcb')
    for f in bd.GetFootprints():
        if f.GetReference()[0]=='H' and f.GetReference()[1:].isdigit(): S.append((b,f.GetReference(),mm(f.GetPosition().x),mm(f.GetPosition().y),zh))
for i,(x,y) in enumerate(((134.36,129.17),(228.36,129.17),(134.36,223.17),(228.36,223.17))): S.append(('main','H%d'%(i+5),x,y,-24.8))
for b,h,x,y,zh in S:
    d=[(R[z].distance(Point(x,y)),z) for z in zs if z<zh-0.2]
    m=min(d); print(f"{b:5}{h:6} ({x:.2f},{y:.2f}) free radius {m[0]:.2f} at z {m[1]}  {'OK' if m[0]>=3.5 else 'NO STRAIGHT ACCESS'}")
