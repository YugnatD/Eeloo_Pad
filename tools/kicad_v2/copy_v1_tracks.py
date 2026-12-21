#!/usr/bin/env python3
"""Copy v1 tracks/vias around an anchor footprint into the v2 board (same relative placement, translation only).

usage: python3 -I copy_v1_tracks.py v1.kicad_pcb in.kicad_pcb out.kicad_pcb ANCHOR dx0,dy0,dx1,dy1 [NET ...]
Box is relative to the anchor position; both ends of a track must be inside.  Only nets that exist in the v2
board are copied (all of them, or only the listed ones).  GND is skipped (planes later); exact duplicates skipped.
Env NETMAP='v1name=v2name;...' renames nets, env STRIP='/prefix' drops a v1 hierarchy prefix (applied after NETMAP),
env SKIP='net,net' (v2 names) leaves nets out.
"""
import sys, os
import pcbnew
from pcbnew import ToMM as M, FromMM as F

v1f, src, out, anchor = sys.argv[1:5]
x0, y0, x1, y1 = [float(v) for v in sys.argv[5].split(',')]
only = set(sys.argv[6:])
a = pcbnew.LoadBoard(v1f); b = pcbnew.LoadBoard(src)
fa, fb = a.FindFootprintByReference(anchor), b.FindFootprintByReference(anchor)
assert fa.GetOrientationDegrees() == fb.GetOrientationDegrees() and fa.IsFlipped() == fb.IsFlipped(), 'anchor rotated/flipped'
d = fb.GetPosition() - fa.GetPosition()
pa = fa.GetPosition()
inside = lambda p: x0 <= M(p.x - pa.x) <= x1 and y0 <= M(p.y - pa.y) <= y1
have = {(t.Type(), t.GetLayer(), t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y) for t in b.GetTracks()}
NETMAP = dict(kv.split('=', 1) for kv in os.environ.get('NETMAP', '').split(';') if kv)
STRIP = os.environ.get('STRIP', '')
SKIP = set(x for x in os.environ.get('SKIP', '').split(',') if x)
def v2name(n):
    n = NETMAP.get(n, n)
    return n[len(STRIP):] if STRIP and n.startswith(STRIP) else n
n = 0
for t in a.GetTracks():
    net = v2name(t.GetNetname())
    if net == 'GND' or net in SKIP or (only and net not in only): continue
    nb = b.FindNet(net)
    if not nb or not (inside(t.GetStart()) and inside(t.GetEnd())): continue
    if t.Type() == pcbnew.PCB_VIA_T:
        c = pcbnew.PCB_VIA(b); c.SetPosition(t.GetPosition() + d); c.SetWidth(t.GetWidth(pcbnew.F_Cu)); c.SetDrill(t.GetDrillValue())
    else:
        c = pcbnew.PCB_TRACK(b); c.SetStart(t.GetStart() + d); c.SetEnd(t.GetEnd() + d); c.SetWidth(t.GetWidth()); c.SetLayer(t.GetLayer())
    k = (c.Type(), c.GetLayer() if c.Type() != pcbnew.PCB_VIA_T else t.GetLayer(), c.GetStart().x, c.GetStart().y, c.GetEnd().x, c.GetEnd().y)
    if k in have: continue
    c.SetNet(nb); b.Add(c); n += 1
print('copied', n)
b.Save(out)
