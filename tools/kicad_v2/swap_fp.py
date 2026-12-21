#!/usr/bin/env python3
"""Replace footprints in place, keeping reference, path (schematic link), side, fields and pad nets.

usage: python3 -I swap_fp.py in.kicad_pcb out.kicad_pcb 'REF|LIB:FP|VALUE|field=val;field=val' ...
Placement: same centre and orientation as the old footprint when MODE is 'centre' (default for same-size parts);
with '@pin1' appended to LIB:FP, pad 1 of the new footprint goes on the old pad 1 and the rotation (0/90/180/270)
that brings pad 2 closest to the old pad 2 is used.  Pads whose number did not exist on the old part get no net.
"""
import sys
import pcbnew
from pcbnew import ToMM as M

src, out = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(src)
for spec in sys.argv[3:]:
    ref, fpid, value, fields = (spec.split('|') + [''])[:4]
    mode = 'centre'
    if fpid.endswith('@pin1'):
        fpid, mode = fpid[:-5], 'pin1'
    old = b.FindFootprintByReference(ref)
    assert old, ref
    nick, name = fpid.split(':')
    new = pcbnew.FootprintLoad('/usr/share/kicad/footprints/%s.pretty' % nick, name)
    assert new, fpid
    new.SetFPID(pcbnew.LIB_ID(nick, name))
    nets = {p.GetNumber(): p.GetNet() for p in old.Pads()}
    oldpad = {p.GetNumber(): p.GetPosition() for p in old.Pads()}
    b.Add(new)                                    # flip only once on the board (segfault otherwise)
    if old.IsFlipped():
        new.Flip(new.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    if mode == 'centre':
        new.SetOrientation(old.GetOrientation()); new.SetPosition(old.GetPosition())
    else:
        best = None
        for rot in (0, 90, 180, 270):
            new.SetOrientationDegrees(rot); new.SetPosition(pcbnew.VECTOR2I(0, 0))
            p1 = [p for p in new.Pads() if p.GetNumber() == '1'][0].GetPosition()
            new.SetPosition(pcbnew.VECTOR2I(oldpad['1'].x - p1.x, oldpad['1'].y - p1.y))
            p2 = [p for p in new.Pads() if p.GetNumber() == '2'][0].GetPosition()
            d = (p2.x - oldpad['2'].x) ** 2 + (p2.y - oldpad['2'].y) ** 2
            if best is None or d < best[0]:
                best = (d, rot, new.GetPosition())
        new.SetOrientationDegrees(best[1]); new.SetPosition(best[2])
    new.SetReference(ref); new.SetValue(value)
    new.SetPath(old.GetPath())
    for f in old.GetFields():
        n = f.GetName()
        if n in ('Reference', 'Value', 'Footprint') or f.IsMandatory() and n not in ('Datasheet', 'Description'):
            continue
        if not new.HasField(n):
            new.SetField(n, f.GetText())
            nf = new.GetField(n); nf.SetVisible(False); nf.SetLayer(pcbnew.B_Fab if old.IsFlipped() else pcbnew.F_Fab)
        else:
            new.SetField(n, f.GetText())
    for kv in filter(None, fields.split(';')):
        k, v = kv.split('=', 1)
        new.SetField(k, v)
    new.SetDNP(old.IsDNP()); new.SetExcludedFromBOM(old.IsExcludedFromBOM())
    if mode == 'centre':                          # same-size part: keep the hand-placed reference text
        new.Reference().SetLayer(old.Reference().GetLayer()); new.Reference().SetPosition(old.Reference().GetPosition())
        new.Reference().SetTextAngle(old.Reference().GetTextAngle())
    for p in new.Pads():
        n = nets.get(p.GetNumber())
        p.SetNet(n if n is not None else b.GetNetInfo().OrphanedItem())
    b.Remove(old)
    print(ref, fpid, mode, 'at', round(M(new.GetPosition().x), 3), round(M(new.GetPosition().y), 3),
          'rot', new.GetOrientationDegrees(), 'B' if new.IsFlipped() else 'F',
          [(p.GetNumber(), p.GetNetname(), round(M(p.GetPosition().x), 3), round(M(p.GetPosition().y), 3)) for p in new.Pads()])
b.Save(out)
