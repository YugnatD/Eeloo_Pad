#!/usr/bin/env python3
"""main v2.6: screen module is a Waveshare 4C (M4 mounting posts, 75 x 75 mm): H1-H4 become M4 holes (4.3 mm, 7 mm pad)
and the two nets next to H1 are moved out of the 7 mm screw head / spacer area.

usage: python3 main_v26_m4.py in.kicad_pcb out.kicad_pcb     (then refill the zones with kicad-cli pcb drc --refill-zones --save-board)
"""
import sys
import pcbnew
from pcbnew import ToMM as M, FromMM

src, out = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(src)
P = lambda x, y: pcbnew.VECTOR2I(FromMM(x), FromMM(y))

for ref in ('H1', 'H2', 'H3', 'H4'):
    old = b.FindFootprintByReference(ref)
    new = pcbnew.FootprintLoad('/usr/share/kicad/footprints/MountingHole.pretty', 'MountingHole_4.3mm_M4_ISO14580_Pad')
    new.SetFPID(pcbnew.LIB_ID('MountingHole', 'MountingHole_4.3mm_M4_ISO14580_Pad'))
    b.Add(new)
    new.SetPosition(old.GetPosition()); new.SetReference(ref); new.SetValue('MountingHole_4.3mm_M4_Pad')
    new.SetAttributes(old.GetAttributes()); new.SetLocked(old.IsLocked())
    for a, o in ((new.Reference(), old.Reference()), (new.Value(), old.Value())):
        a.SetVisible(o.IsVisible()); a.SetLayer(o.GetLayer()); a.SetPosition(o.GetPosition())
        a.SetTextSize(o.GetTextSize()); a.SetTextThickness(o.GetTextThickness())
    for p, q in zip(new.Pads(), old.Pads()):
        p.SetNet(q.GetNet())
    b.Delete(old)


def key(t):
    return tuple(round(M(v), 2) for v in (t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y))


def take(net, layer, k):
    for t in list(b.GetTracks()):
        via = t.GetClass() == 'PCB_VIA'
        if t.GetNetname() == net and key(t) in (k, k[2:] + k[:2]) and (via if layer is None else (not via and t.GetLayer() == layer)):
            return t
    raise SystemExit('not found: %s %s' % (net, k))


def path(model, pts):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(model.GetWidth()); t.SetLayer(model.GetLayer())
        t.SetNet(model.GetNet()); b.Add(t)
    b.Delete(model)


R8, DIN, F, B = 'Net-(R8-Pad2)', '/control_module/LED_DIN_TOP', pcbnew.F_Cu, pcbnew.B_Cu
take(R8, None, (113.4, 115.9, 113.4, 115.9)).SetPosition(P(112.5, 117.0))
path(take(R8, F, (126.35, 115.9, 113.4, 115.9)), [(126.35, 115.9), (115.2, 115.9), (114.1, 117.0), (112.5, 117.0)])
b.Delete(take(R8, B, (113.4, 115.9, 112.5, 116.8)))
path(take(R8, B, (112.5, 116.8, 112.5, 136.75)), [(112.5, 117.0), (112.5, 136.75)])
path(take(DIN, B, (109.1, 150.2, 109.1, 105.9)), [(109.1, 105.9), (109.1, 107.9), (108.4, 108.6), (108.4, 116.4), (109.1, 117.1), (109.1, 150.2)])
pcbnew.SaveBoard(out, b)
