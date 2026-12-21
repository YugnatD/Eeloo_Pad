#!/usr/bin/env python3
"""Remove tracks/vias of a net that come within R mm of given points (to re-route them narrower).

usage: python3 -I rip_near.py in.kicad_pcb out.kicad_pcb NET R x,y [x,y ...]
"""
import sys, math
import pcbnew
from pcbnew import ToMM as M

src, out, net, R = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
pts = [tuple(float(v) for v in a.split(',')) for a in sys.argv[5:]]
b = pcbnew.LoadBoard(src)

def dseg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)

rm = []
for t in b.GetTracks():
    if t.GetNetname() != net: continue
    a, e = t.GetStart(), t.GetEnd()
    for px, py in pts:
        if dseg(px, py, M(a.x), M(a.y), M(e.x), M(e.y)) <= R:
            rm.append(t); break
for t in rm: b.Remove(t)
print('removed', len(rm), 'items of', net)
b.Save(out)
