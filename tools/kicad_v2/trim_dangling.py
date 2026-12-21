#!/usr/bin/env python3
"""Iteratively remove tracks with a free end (and single-layer-connected vias) on the given nets.  Never GND.

usage: python3 -I trim_dangling.py in.kicad_pcb out.kicad_pcb NET [NET ...]
An end is connected if it lies inside a same-net pad on that layer, on a same-net via, or on another
same-net track of the same layer (end point or anywhere along it).
"""
import sys
import pcbnew

src, out = sys.argv[1], sys.argv[2]
nets = set(sys.argv[3:]) - {'GND'}
b = pcbnew.LoadBoard(src)
TOL = pcbnew.FromMM(0.005)

def on_seg(p, t, tol):
    a, e = t.GetStart(), t.GetEnd()
    dx, dy = e.x - a.x, e.y - a.y
    L = dx * dx + dy * dy
    u = 0 if L == 0 else max(0, min(1, ((p.x - a.x) * dx + (p.y - a.y) * dy) / L))
    qx, qy = a.x + u * dx, a.y + u * dy
    return (p.x - qx) ** 2 + (p.y - qy) ** 2 <= tol * tol

def touches(net, p, layer, skip, hw=0):
    """copper overlap like KiCad: the end disc (radius hw) touches a same-net pad / via / track"""
    for f in b.GetFootprints():
        for pad in f.Pads():
            if pad.GetNetname() == net and pad.IsOnLayer(layer) and pad.HitTest(p, int(hw)): return True
    for o in b.GetTracks():
        if o.m_Uuid.AsString() == skip or o.GetNetname() != net: continue
        if o.Type() == pcbnew.PCB_VIA_T:
            if (o.GetPosition() - p).EuclideanNorm() <= o.GetWidth(pcbnew.F_Cu) / 2 + hw: return True
        elif o.GetLayer() == layer and on_seg(p, o, o.GetWidth() / 2 + hw): return True
    return False

def count(net, p, skip, r):
    """number of same-net tracks / pads touching a disc of radius r at p (any layer)"""
    n = sum(1 for f in b.GetFootprints() for pad in f.Pads() if pad.GetNetname() == net and pad.HitTest(p, int(r)))
    n += sum(1 for o in b.GetTracks() if o.GetNetname() == net and o.m_Uuid.AsString() != skip
             and o.Type() != pcbnew.PCB_VIA_T and on_seg(p, o, o.GetWidth() / 2 + r))
    return n

total = 0
while True:
    dead = []
    for t in b.GetTracks():
        if t.GetNetname() not in nets: continue
        u = t.m_Uuid.AsString()
        if t.Type() == pcbnew.PCB_VIA_T:
            r = t.GetWidth(pcbnew.F_Cu) / 2
            n = sum(touches(t.GetNetname(), t.GetPosition(), L, u, r) for L in (pcbnew.F_Cu, pcbnew.B_Cu))
            # a via used as a same-layer junction (2+ items on one layer) carries current: keep it
            if n < 2 and count(t.GetNetname(), t.GetPosition(), u, r) < 2: dead.append(t)
        elif not (touches(t.GetNetname(), t.GetStart(), t.GetLayer(), u, t.GetWidth() / 2) and touches(t.GetNetname(), t.GetEnd(), t.GetLayer(), u, t.GetWidth() / 2)):
            dead.append(t)
    if not dead: break
    for t in dead: b.Remove(t)
    total += len(dead)
print('trimmed', total)

# single-layer junction vias: join the track ends at the via centre on that layer, then drop the via
nj = 0
for v in [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() in nets]:
    u, p, r = v.m_Uuid.AsString(), v.GetPosition(), v.GetWidth(pcbnew.F_Cu) / 2
    lay = [L for L in (pcbnew.F_Cu, pcbnew.B_Cu) if touches(v.GetNetname(), p, L, u, r)]
    if len(lay) != 1: continue
    L = lay[0]
    near = [o for o in b.GetTracks() if o.GetNetname() == v.GetNetname() and o.Type() != pcbnew.PCB_VIA_T
            and o.GetLayer() == L and on_seg(p, o, o.GetWidth() / 2 + r)]
    for o in near:
        e = min((o.GetStart(), o.GetEnd()), key=lambda q: (q - p).EuclideanNorm())
        if (e - p).EuclideanNorm() > TOL:
            s = pcbnew.PCB_TRACK(b); s.SetStart(e); s.SetEnd(p); s.SetWidth(o.GetWidth()); s.SetLayer(L)
            s.SetNet(v.GetNet()); b.Add(s)
    b.Remove(v); nj += 1
print('junction vias replaced', nj)
b.Save(out)
