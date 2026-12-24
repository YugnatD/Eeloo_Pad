#!/usr/bin/env python3
"""Main board v2.4 (audit of 2026-12-21).  Refill the zones afterwards (kicad-cli --refill-zones).

  - C27 and C115 / U12.7: via moved out of the solder pads.
  - U12 VIN: 2 vias inside pads 2 and 3 replaced by one 0.4 mm via between them; C114 moved 1.1 mm away from a hole.
  - /V5_DC: 3 more vias next to L2 (was a single 0.3 mm via for the whole 5 V rail); next to D13 the via
    inside the pad goes out and 1 more is added.
  - /VBUS and /V5_DC tracks >= 0.6 mm widened up to 1.0 mm where the clearance allows it.
  - C34 (100 nF, was next to C71) moved next to IC7 (LED level shifter), which had no decoupling within 12 mm.
Usage: python3 -I main_v24_audit.py <in.kicad_pcb> <out.kicad_pcb>
"""
import sys
import pcbnew
from pcbnew import FromMM as F, VECTOR2I as V

src, dst = sys.argv[1:3]
b = pcbnew.LoadBoard(src)
FC, BC = pcbnew.F_Cu, pcbnew.B_Cu
P = lambda x, y: V(F(x), F(y))
keep = []  # removed items stay referenced (pcbnew crashes otherwise)


def net(n):
    return b.FindNet(n)


def track(n, layer, w, *pts):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(F(w)); t.SetLayer(layer); t.SetNet(net(n))
        b.Add(t)


def via(n, x, y, drill=0.3, dia=0.6):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(P(x, y)); v.SetDrill(F(drill)); v.SetWidth(F(dia)); v.SetNet(net(n))
    b.Add(v)


def near(p, x, y):
    return abs(p.x - F(x)) < F(0.02) and abs(p.y - F(y)) < F(0.02)


def move_via(n, x, y, x2, y2):
    v = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA' and t.GetNetname() == n and near(t.GetPosition(), x, y)]
    assert len(v) == 1, (n, x, y, len(v))
    v[0].SetPosition(P(x2, y2))


def rm(n, a, c):
    r = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK' and t.GetNetname() == n and
         (near(t.GetStart(), *a) and near(t.GetEnd(), *c) or near(t.GetStart(), *c) and near(t.GetEnd(), *a))]
    assert len(r) == 1, (n, a, c, len(r))
    b.Remove(r[0]); keep.append(r[0])


# C27.2 (GND): via to the right of the pad, the +3.3V track goes round it
for a, c in (((138.65, 117.59), (139.25, 118.19)), ((139.25, 118.19), (139.25, 119.39)), ((139.25, 119.39), (138.45, 120.19))):
    rm('+3.3V', a, c)
track('+3.3V', BC, 0.3, (138.65, 117.59), (139.35, 117.59), (139.85, 118.09), (139.85, 118.79), (138.45, 120.19))
move_via('GND', 138.25, 119.19, 139.05, 118.35)
track('GND', BC, 0.3, (138.195, 118.60), (139.05, 118.35))

# C115.1 / U12.7 (BOOT)
move_via('/BUCK_BOOT', 185.69, 128.43, 187.0, 128.44)
track('/BUCK_BOOT', FC, 0.4, (185.75, 128.44), (187.0, 128.44))
track('/BUCK_BOOT', BC, 0.4, (186.045, 128.64), (187.0, 128.44))

# U12.2 / U12.3 (VIN): two vias inside the pads -> one larger via between them; C114 clear of a U12 thermal hole
for y in (128.72, 129.62):
    v = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA' and t.GetNetname() == '+12V' and near(t.GetPosition(), 180.29, y)]
    assert len(v) == 1, y
    b.Remove(v[0]); keep.append(v[0])
via('+12V', 180.29, 129.075, 0.4, 0.7)
track('+12V', FC, 0.8, (180.29, 128.44), (180.29, 129.71))
b.FindFootprintByReference('C114').Move(V(0, F(1.1)))

# /V5_DC next to L2
via('/V5_DC', 189.95, 133.90); via('/V5_DC', 188.50, 133.35); via('/V5_DC', 189.55, 134.45)
for l in (FC, BC):
    track('/V5_DC', l, 0.8, (189.95, 133.90), (189.18, 133.60), (188.50, 133.35))
    track('/V5_DC', l, 0.8, (189.95, 133.90), (189.55, 134.45))
track('/V5_DC', FC, 0.8, (190.29, 132.43), (189.95, 133.90))
track('/V5_DC', BC, 0.8, (188.50, 133.35), (187.90, 133.43))

# /V5_DC next to D13: the via inside D13.2 goes out of the pad, 1 more beside it
for t in [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK' and t.GetNetname() == '/V5_DC' and t.GetLayer() == BC
          and near(t.GetStart(), 186.50, 143.12) and near(t.GetEnd(), 186.50, 144.03)]:
    b.Remove(t); keep.append(t)
move_via('/V5_DC', 186.50, 144.03, 185.65, 143.15)
via('/V5_DC', 184.85, 143.15)
for l in (FC, BC):
    track('/V5_DC', l, 0.8, (186.50, 143.12), (185.65, 143.15), (184.85, 143.15))
track('/V5_DC', FC, 0.8, (185.65, 143.15), (185.65, 144.60))

# C34 next to IC7
c = b.FindFootprintByReference('C34')
c.SetOrientationDegrees(180); c.SetPosition(P(106.28, 143.50))
pp = {p.GetNumber(): p for p in c.Pads()}
assert pp['1'].GetPosition().x > pp['2'].GetPosition().x
mm = lambda p: (p.x / 1e6, p.y / 1e6)
track('/VBUS', FC, 0.5, (107.25, 145.55), mm(pp['1'].GetPosition()))
track('GND', FC, 0.4, mm(pp['2'].GetPosition()), (103.90, 143.50))
via('GND', 103.90, 143.50)
track('/VBUS', FC, 0.8, (108.55, 132.45), (108.45, 132.35))   # joint that was inside the old C34 pad
track('/VBUS', FC, 0.8, (108.45, 132.35), (108.45, 130.75))

# wider 5 V tracks
CL = F(0.26)
rails = ('/VBUS', '/V5_DC')
tr = [t for t in b.GetTracks()]
pads = [p for f in b.GetFootprints() for p in f.Pads()]
edge = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
n = 0
for t in tr:
    if t.GetClass() != 'PCB_TRACK' or t.GetNetname() not in rails or not F(0.59) < t.GetWidth() < F(0.95):
        continue
    w0, l = t.GetWidth(), t.GetLayer()
    for w in (1.0, 0.9, 0.8, 0.7):
        if F(w) <= w0:
            break
        t.SetWidth(F(w))
        s = t.GetEffectiveShape()
        hit = any(o.GetNetname() != t.GetNetname() and o.IsOnLayer(l) and s.Collide(o.GetEffectiveShape(l), CL) for o in tr + pads)
        hit = hit or any(p.GetDrillSize().x and p.GetNetname() != t.GetNetname() and s.Collide(p.GetEffectiveHoleShape(), F(0.3)) for p in pads)
        hit = hit or any(s.Collide(d.GetEffectiveShape(), F(0.5)) for d in edge)
        if not hit:
            n += 1
            break
        t.SetWidth(w0)
b.Save(dst)
print(n, '5 V segments widened')
