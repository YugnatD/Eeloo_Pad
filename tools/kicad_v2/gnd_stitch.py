#!/usr/bin/env python3
"""GND stitching vias on a grid, only where both GND fills (F.Cu and B.Cu) are present around the via.

usage: python3 -I gnd_stitch.py filled.kicad_pcb out.kicad_pcb [pitch_mm=5] [x0,y0,x1,y1 ...]
The input must already be filled by kicad-cli (pcb drc --refill-zones --save-board).  A via (0.6/0.3) is kept
when its centre and 12 points on a circle of radius R=0.65 (via 0.3 + clearance 0.2 + margin) lie inside the F
and B fills, and it is >= MINSEP (env, default 1.2) mm from any via or hole.  Optional boxes restrict the grid; env SKIP=x0,y0,x1,y1 leaves one box empty.  Refill afterwards.
"""
import sys, math, os
import pcbnew
from pcbnew import FromMM as F, ToMM as M, VECTOR2I as V

src, out = sys.argv[1], sys.argv[2]
P = float(sys.argv[3]) if len(sys.argv) > 3 else 5.0
BOX = [tuple(float(v) for v in a.split(',')) for a in sys.argv[4:]]
R = 0.65
SEP = float(os.environ.get('MINSEP', '1.2'))
SKIP = [float(v) for v in os.environ.get('SKIP', '0,0,0,0').split(',')]
b = pcbnew.LoadBoard(src)
fills = {}
for z in b.Zones():
    if z.GetNetname() == 'GND' and not z.GetIsRuleArea():
        for L in (pcbnew.F_Cu, pcbnew.B_Cu):
            if z.IsOnLayer(L):
                fills[L] = z.GetFilledPolysList(L)
assert len(fills) == 2, 'fill the board first'
def inside(x, y):
    pts = [(x, y)] + [(x + R * math.cos(a * math.pi / 6), y + R * math.sin(a * math.pi / 6)) for a in range(12)]
    return all(fills[L].Contains(V(F(px), F(py))) for L in fills for px, py in pts)
holes = [(M(v.GetPosition().x), M(v.GetPosition().y)) for v in b.GetTracks() if v.Type() == pcbnew.PCB_VIA_T]
holes += [(M(p.GetPosition().x), M(p.GetPosition().y)) for p in b.GetPads() if p.GetDrillSize().x > 0]
bb = b.GetBoardEdgesBoundingBox()
x0, y0, x1, y1 = M(bb.GetLeft()), M(bb.GetTop()), M(bb.GetRight()), M(bb.GetBottom())
smd = [(p, L) for p in b.GetPads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD for L in (pcbnew.F_Cu, pcbnew.B_Cu) if p.IsOnLayer(L)]
def off_pads(x, y):                      # via copper >= 0.1 mm from every SMD pad, GND pads included (solder wicking)
    c = pcbnew.SHAPE_CIRCLE(V(F(x), F(y)), 0)
    return all(p.GetEffectiveShape(L).GetClearance(c) >= F(0.4) for p, L in smd)
g = b.FindNet('GND'); n = 0; new = []
y = y0 + P / 2
while y < y1:
    x = x0 + P / 2
    while x < x1:
        ok = (not BOX or any(a <= x <= c and bb_ <= y <= d for a, bb_, c, d in BOX)) and inside(x, y) \
             and not (SKIP[0] <= x <= SKIP[2] and SKIP[1] <= y <= SKIP[3]) \
             and all(math.hypot(x - hx, y - hy) >= 1.2 for hx, hy in holes) \
             and all(math.hypot(x - hx, y - hy) >= SEP for hx, hy in new)
        if ok and off_pads(x, y):
            v = pcbnew.PCB_VIA(b); v.SetPosition(V(F(x), F(y))); v.SetWidth(F(0.6)); v.SetDrill(F(0.3))
            v.SetNet(g); b.Add(v); holes.append((x, y)); new.append((x, y)); n += 1
        x += P
    y += P
b.Save(out)
print(n, 'stitching vias')
