#!/usr/bin/env python3
"""Add hand-defined track polylines (power backbones) to a board.

usage: python3 -I add_tracks.py in.kicad_pcb out.kicad_pcb SPEC [SPEC ...]
SPEC = NET|LAYER|WIDTH|x1,y1;x2,y2;...     (LAYER F or B, coordinates in mm)
A 'v' suffix on a point (x,y,v) drops a through via there (0.6/0.3).
"""
import sys
import pcbnew
from pcbnew import FromMM as F

src, out = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(src)
for spec in sys.argv[3:]:
    net, layer, w, pts = spec.split('|')
    n = b.FindNet(net)
    assert n, net
    L = pcbnew.F_Cu if layer == 'F' else pcbnew.B_Cu
    P = []
    for s in pts.split(';'):
        f = s.split(',')
        P.append((float(f[0]), float(f[1]), len(f) > 2 and f[2] == 'v'))
    for (x1, y1, _), (x2, y2, _) in zip(P, P[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(pcbnew.VECTOR2I(F(x1), F(y1))); t.SetEnd(pcbnew.VECTOR2I(F(x2), F(y2)))
        t.SetWidth(F(float(w))); t.SetLayer(L); t.SetNet(n); b.Add(t)
    for x, y, v in P:
        if v:
            via = pcbnew.PCB_VIA(b); via.SetPosition(pcbnew.VECTOR2I(F(x), F(y)))
            via.SetWidth(F(0.6)); via.SetDrill(F(0.3)); via.SetNet(n); b.Add(via)
    print('added', spec)
b.Save(out)
