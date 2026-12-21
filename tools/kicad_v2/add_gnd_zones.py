#!/usr/bin/env python3
"""Add GND pours on F.Cu and B.Cu covering the board outline (v1 settings), unfilled.

usage: python3 -I add_gnd_zones.py in.kicad_pcb out.kicad_pcb [clearance] [min_width]
Settings as v1: clearance 0.3, min width 0.25, thermal reliefs (gap 0.5, spoke 0.5), islands removed, priority 0.
Fill afterwards with: kicad-cli pcb drc --refill-zones --save-board (without --schematic-parity).
"""
import sys
import pcbnew
from pcbnew import FromMM as F

src, out = sys.argv[1], sys.argv[2]
CLR = float(sys.argv[3]) if len(sys.argv) > 3 else 0.3     # zone clearance (mm)
MINW = float(sys.argv[4]) if len(sys.argv) > 4 else 0.25   # min fill width (mm)
b = pcbnew.LoadBoard(src)
for z in list(b.Zones()):
    if not z.GetIsRuleArea() and z.GetNetname() == 'GND':
        b.Remove(z)
bb = b.GetBoardEdgesBoundingBox()
g = b.FindNet('GND')
for L in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(b)
    z.SetLayer(L); z.SetNet(g)
    z.SetLocalClearance(F(CLR)); z.SetMinThickness(F(MINW))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(F(0.5)); z.SetThermalReliefSpokeWidth(F(0.5))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetAssignedPriority(0)
    o = z.Outline(); o.NewOutline()
    for x, y in ((bb.GetLeft(), bb.GetTop()), (bb.GetRight(), bb.GetTop()), (bb.GetRight(), bb.GetBottom()), (bb.GetLeft(), bb.GetBottom())):
        o.Append(x, y)
    b.Add(z)
print('GND zones added on F.Cu and B.Cu')
b.Save(out)
