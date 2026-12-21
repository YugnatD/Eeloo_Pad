#!/usr/bin/env python3
"""Main board PCB for main_v23_usb_sch.py: J1 USB-C -> JST EH 4 vertical on B.Cu, R121/R122 and the CC tracks removed.

J1 pins on y 109.0 (clear of the F.Cu /VBUS track at y 105.7): 1 VBUS x 167.75, 2 DM 170.25, 3 DP 172.75, 4 GND 175.25.
The USB pair joins the existing B tracks (x 171.25 / 171.75) at y 111.9, VBUS the existing x 169.45 track.
Refill the zones afterwards.   Usage: python3 -I main_v23_usb_pcb.py <in> <out> <edited main.kicad_sch>
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sexp import parse, find, find1, propval, prop
import pcbnew
from pcbnew import FromMM as F, ToMM as M, VECTOR2I as V
src, dst, sch = sys.argv[1:4]
sym = [s for s in find(parse(open(sch).read()), 'symbol') if find1(s, 'lib_id') is not None and propval(s, 'Reference') == 'J1'][0]
b = pcbnew.LoadBoard(src)
keep = []                    # removed items must stay referenced (pcbnew segfaults when they are garbage collected)
def rm(x): keep.append(x); b.Remove(x)
old = b.FindFootprintByReference('J1'); path = old.GetPath()
net = {k: b.FindNet(n) for k, n in {'1': 'Net-(F1-Pad1)', '2': '/USB_DM', '3': '/USB_DP', '4': 'GND'}.items()}
for t in list(b.GetTracks()):
    n = t.GetNetname(); y = max(M(t.GetStart().y), M(t.GetEnd().y)); ymin = min(M(t.GetStart().y), M(t.GetEnd().y))
    if n in ('/CC1', '/CC2') or (n in ('/USB_DM', '/USB_DP') and ymin < 111) or (n == 'Net-(F1-Pad1)' and ymin < 110):
        rm(t)
for r in ('J1', 'R121', 'R122'): rm(b.FindFootprintByReference(r))
lib, name = 'Connector_JST', 'JST_EH_B4B-EH-A_1x04_P2.50mm_Vertical'
f = pcbnew.FootprintLoad('/usr/share/kicad/footprints/%s.pretty' % lib, name)
f.SetFPID(pcbnew.LIB_ID(lib, name)); b.Add(f)
f.SetReference('J1'); f.SetValue(propval(sym, 'Value')); f.SetPath(path)
f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
pad = lambda n: [p for p in f.Pads() if p.GetNumber() == n][0]
for rot in (0, 180):
    f.SetOrientationDegrees(rot)
    if pad('1').GetPosition().x < pad('4').GetPosition().x: break
p = pad('1').GetPosition(); f.Move(V(F(167.75) - p.x, F(109.0) - p.y))
for q in f.Pads(): q.SetNet(net[q.GetNumber()])
for k in ('Datasheet', 'Description', 'LCSC Part', 'Manufacturer_Part_Number', 'Manufacturer_Name'):
    f.SetField(k, str(prop(sym, k)[2])); g = f.GetField(k); g.SetVisible(False); g.SetLayer(pcbnew.B_Fab)
def track(n, w, *pts):
    for a, e in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(F(a[0]), F(a[1]))); t.SetEnd(V(F(e[0]), F(e[1])))
        t.SetWidth(F(w)); t.SetLayer(pcbnew.B_Cu); t.SetNet(net[n]); b.Add(t)
track('1', 0.5, (167.75, 109.0), (167.75, 110.6), (169.45, 112.3), (169.45, 118.9))
track('2', 0.2, (170.25, 109.0), (170.25, 110.9), (171.25, 111.9), (171.25, 119.1))
track('3', 0.2, (172.75, 109.0), (172.75, 110.9), (171.75, 111.9), (171.75, 119.31))
net['1'].SetNetname('Net-(J1-Pin_1)')
b.Save(dst); print('J1 rot', rot, [(q.GetNumber(), q.GetNetname(), round(M(q.GetPosition().x), 2)) for q in f.Pads()])
