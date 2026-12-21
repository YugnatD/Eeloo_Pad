#!/usr/bin/env python3
"""Remove specific track segments / vias by coordinates (0.02 mm tolerance, either direction).

usage: python3 -I rm_tracks.py in.kicad_pcb out.kicad_pcb SPEC [SPEC ...]
SPEC = NET|x1,y1;x2,y2   (segment)   or   NET|x,y   (via)
"""
import sys
import pcbnew
from pcbnew import ToMM as M

src, out = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(src)
near = lambda p, q: abs(M(p.x) - q[0]) < 0.02 and abs(M(p.y) - q[1]) < 0.02
for spec in sys.argv[3:]:
    net, pts = spec.split('|')
    P = [tuple(float(v) for v in s.split(',')) for s in pts.split(';')]
    hit = []
    for t in b.GetTracks():
        if t.GetNetname() != net: continue
        if len(P) == 1 and t.Type() == pcbnew.PCB_VIA_T and near(t.GetPosition(), P[0]): hit.append(t)
        elif len(P) == 2 and t.Type() != pcbnew.PCB_VIA_T and (
                (near(t.GetStart(), P[0]) and near(t.GetEnd(), P[1])) or (near(t.GetStart(), P[1]) and near(t.GetEnd(), P[0]))):
            hit.append(t)
    assert hit, 'not found: ' + spec
    for t in hit: b.Remove(t)
    print('removed', spec)
b.Save(out)
