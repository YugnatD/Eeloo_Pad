#!/usr/bin/env python3
"""Remove all tracks/vias of the given nets that touch a box (never GND).

usage: python3 -I rip_box.py in.kicad_pcb out.kicad_pcb x0,y0,x1,y1 NET [NET ...]
"""
import sys
import pcbnew
from pcbnew import ToMM as M

src, out = sys.argv[1], sys.argv[2]
x0, y0, x1, y1 = [float(v) for v in sys.argv[3].split(',')]
nets = set(sys.argv[4:]) - {'GND'}
b = pcbnew.LoadBoard(src)
inside = lambda p: x0 <= M(p.x) <= x1 and y0 <= M(p.y) <= y1
rm = [t for t in b.GetTracks() if t.GetNetname() in nets and (inside(t.GetStart()) or inside(t.GetEnd()))]
for t in rm: b.Remove(t)
print('removed', len(rm))
b.Save(out)
