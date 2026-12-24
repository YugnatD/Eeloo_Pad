#!/usr/bin/env python3
"""Top board v2.2: the GND via of each LED leaves the solder pad (pad 3), 0.6 mm below it, joined by a 0.3 mm stub.

Refill the zones afterwards (kicad-cli --refill-zones).
Usage: python3 -I top_v22_vias.py <in.kicad_pcb> <out.kicad_pcb>
"""
import sys
import pcbnew
from pcbnew import FromMM as F, VECTOR2I as V

src, dst = sys.argv[1:3]
b = pcbnew.LoadBoard(src)
vias = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA' and t.GetNetname() == 'GND']
n = 0
for f in b.GetFootprints():
    if not f.GetReference().startswith('LED'):
        continue
    p = [q for q in f.Pads() if q.GetNumber() == '3'][0]
    assert p.GetNetname() == 'GND'
    for v in vias:
        if p.HitTest(v.GetPosition()):
            c = p.GetPosition()
            q = V(v.GetPosition().x, c.y + F(1.0))
            v.SetPosition(q)
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(V(q.x, c.y)); t.SetEnd(q); t.SetWidth(F(0.3)); t.SetLayer(pcbnew.B_Cu); t.SetNet(p.GetNet())
            b.Add(t)
            n += 1
assert n == 13, n
b.Save(dst)
print(n, 'LED GND vias moved out of the pads')
