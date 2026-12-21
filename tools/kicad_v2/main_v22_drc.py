#!/usr/bin/env python3
"""Main board v2.2: clears the 8 DRC errors left on v2.1.  Refill the zones afterwards (kicad-cli --refill-zones).

  - 7 starved GND thermals (1 spoke out of 2): one 1 mm GND stub from the pad centre into the plane, keeps the
    thermal relief (hand soldering) instead of a solid connection.
  - C81 / C82 courtyard overlap (0.29 mm): C81 moved 0.35 mm to the right, track ends stay inside its pads.
Usage: python3 -I main_v22_drc.py <in.kicad_pcb> <out.kicad_pcb>
"""
import sys
import pcbnew
from pcbnew import FromMM as F

STUBS = [  # ref, pad, layer, dx, dy (mm), width
    ('J4', '3', 'B', 0, -1, 0.3), ('J8', '3', 'B', 0, -1, 0.3), ('C28', '2', 'B', 0, 1, 0.3),
    ('C64', '2', 'F', 1, 0, 0.3), ('C41', '2', 'F', 1, 0, 0.3), ('R119', '2', 'F', 0, -1, 0.3),
    ('J13', '19', 'F', 0, -1, 0.2)]
src, dst = sys.argv[1:3]
b = pcbnew.LoadBoard(src)
for ref, num, layer, dx, dy, w in STUBS:
    p = [q for q in b.FindFootprintByReference(ref).Pads() if q.GetNumber() == num][0]
    assert p.GetNetname() == 'GND', (ref, num, p.GetNetname())
    c = p.GetPosition()
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(c); t.SetEnd(pcbnew.VECTOR2I(c.x + F(dx), c.y + F(dy)))
    t.SetWidth(F(w)); t.SetLayer(pcbnew.F_Cu if layer == 'F' else pcbnew.B_Cu); t.SetNet(p.GetNet())
    b.Add(t)
b.FindFootprintByReference('C81').Move(pcbnew.VECTOR2I(F(0.35), 0))
b.Save(dst)
print('7 GND stubs, C81 +0.35 mm')
