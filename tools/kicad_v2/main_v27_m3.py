#!/usr/bin/env python3
"""main v2.7: four M3 holes (H5-H8, 3.2 mm, no copper) 3 mm from the board edges, to screw the board to the case posts.
3 mm and not more: the round screen module (dia. 126) slides down between the posts, see enclosure/README.md.

usage: python3 main_v27_m3.py in.kicad_pcb out.kicad_pcb
Write to a main.kicad_pcb next to a copy of main.kicad_pro (else the rules change), then refill the zones with
kicad-cli pcb drc --refill-zones --save-board."""
import sys
import pcbnew
from pcbnew import FromMM

src, out = sys.argv[1], sys.argv[2]
OFF = 3.0
b = pcbnew.LoadBoard(src)
model = b.FindFootprintByReference('H1')
for ref, x, y in (('H5', 100 + OFF, 100 + OFF), ('H6', 200 - OFF, 100 + OFF), ('H7', 100 + OFF, 200 - OFF), ('H8', 200 - OFF, 200 - OFF)):
    assert b.FindFootprintByReference(ref) is None, ref
    f = pcbnew.FootprintLoad('/usr/share/kicad/footprints/MountingHole.pretty', 'MountingHole_3.2mm_M3')
    f.SetFPID(pcbnew.LIB_ID('MountingHole', 'MountingHole_3.2mm_M3'))
    b.Add(f)
    f.SetPosition(pcbnew.VECTOR2I(FromMM(x), FromMM(y)))
    f.SetReference(ref); f.SetValue('MountingHole_3.2mm_M3')
    f.SetAttributes(model.GetAttributes())
    f.Reference().SetVisible(False); f.Value().SetVisible(False)
n = 0
for d in b.GetDrawings():
    if d.GetClass() == 'PCB_TEXT' and d.GetText() == 'EELOO PAD MAIN v2.6':
        d.SetText('EELOO PAD MAIN v2.7'); n += 1
assert n == 1
pcbnew.SaveBoard(out, b)
