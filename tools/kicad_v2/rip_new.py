#!/usr/bin/env python3
"""Remove tracks/vias of NET inside a box that are not present in a reference board.

usage: python3 -I rip_new.py in.kicad_pcb ref.kicad_pcb out.kicad_pcb NET x0,y0,x1,y1
A track counts as inside if either end is inside the box.
"""
import sys
import pcbnew
from pcbnew import ToMM as M

src, ref, out, net = sys.argv[1:5]
x0, y0, x1, y1 = [float(v) for v in sys.argv[5].split(',')]
key = lambda t: (t.Type(), t.GetLayer(), t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y)
old = {key(t) for t in pcbnew.LoadBoard(ref).GetTracks() if t.GetNetname() == net}
b = pcbnew.LoadBoard(src)
inside = lambda p: x0 <= M(p.x) <= x1 and y0 <= M(p.y) <= y1
rm = [t for t in b.GetTracks() if t.GetNetname() == net and key(t) not in old
      and (inside(t.GetStart()) or inside(t.GetEnd()))]
for t in rm: b.Remove(t)
print('removed', len(rm))
b.Save(out)
