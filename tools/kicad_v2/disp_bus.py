#!/usr/bin/env python3
"""Display board (kicad_v2/disp), block 2: the 5 V bus (+5V, SDA, SCL) to the 6 HT16K33 and J25 - hand-drawn.

usage: python3 -I disp_bus.py in.kicad_pcb out.kicad_pcb

Per module (coordinates relative to its HT16K33, identical for the 6 modules):
  local     : v1 escapes kept - SCL pin 26 / SDA pin 27 down between the pin rows (B) to a via (3.92,-0.32) /
              (4.72,-1.07); +5V pin 28 -> C46-type 100n, 22 uF, 100n as in v1 (B)
  drops     : SCL F (y -0.32) -> x 9.6, SDA F (y -1.07) -> x 10.35, both down the gap right of the module's last
              LED pin column; +5V B from the right 100n -> x 11.1 down
  bus       : under each display row, three F lanes (top -> bottom) SDA, +5V, SCL.  SDA drop lands on its lane;
              SCL jumps the SDA / +5V lanes on B (via, via); +5V drop B lands by a via
  row 1 / 2 : lanes at y 73.85 / 74.65 / 75.45 (row 1) and 112.2 / 113.0 / 113.8 (row 2)
  link      : the two buses joined by three B verticals right of H24 (x 182.6 / 183.4 / 184.2, a via at each end)
  J25       : +5V pin 2 B up to the row-1 +5V lane (via), SCL pin 6 B up to the U1 SCL via, SDA pin 5 F left and up
              to the row-1 SDA lane
"""
import sys
import pcbnew
from pcbnew import FromMM as F, ToMM as M, VECTOR2I as V

src, out = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(src)
fp = b.FindFootprintByReference
def pad(ref, num):
    p = [p for p in fp(ref).Pads() if p.GetNumber() == num][0]
    return (round(M(p.GetPosition().x), 3), round(M(p.GetPosition().y), 3))
def track(net, pts, layer='F', w=0.25):
    n = b.FindNet(net); assert n, net
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(F(x1), F(y1))); t.SetEnd(V(F(x2), F(y2)))
        t.SetWidth(F(w)); t.SetLayer(pcbnew.F_Cu if layer == 'F' else pcbnew.B_Cu); t.SetNet(n); b.Add(t)
def via(net, x, y):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(F(x), F(y))); v.SetWidth(F(0.6)); v.SetDrill(F(0.3))
    v.SetNet(b.FindNet(net)); b.Add(v)
P5, SDA, SCL = '+5V', '/I2C1_SDA_50', '/I2C1_SCL_50'
W5, W5B = 0.6, 0.5
XSCL, XSDA, X5 = 9.6, 10.35, 11.1
ROWS = {1: (('U1', 'U4'), 73.2, 73.85, 74.65, 75.45), 2: (('U2', 'U5', 'U3', 'U6'), 111.55, 112.2, 113.0, 113.8)}

def module(u, yv, ysda, y5, yscl):
    ux, uy = [round(M(c), 3) for c in (fp(u).GetPosition().x, fp(u).GetPosition().y)]
    R = lambda dx, dy: (round(ux + dx, 3), round(uy + dy, 3))
    p26, p27, p28 = pad(u, '26'), pad(u, '27'), pad(u, '28')
    near = lambda a, c: abs(a[0] - c[0]) < 0.02 and abs(a[1] - c[1]) < 0.02
    assert near(R(2.86, -2.46), p26) and near(R(3.49, -2.46), p27), (u, p26, p27)
    caps = sorted([f.GetReference() for f in b.GetFootprints() if f.GetReference().startswith('C')
                   and f.GetSheetname() == fp(u).GetSheetname()], key=lambda r: pad(r, '1')[0])
    c46, c74, c52 = caps                                       # by x: 100n (above the IC), 22 uF, 100n (right)
    # +5V local (v1)
    track(P5, [p28, R(4.42, -2.46)], 'B', 0.45)
    track(P5, [R(4.42, -2.46), R(5.21, -2.46), pad(c74, '1'), R(7.76, -1.14), pad(c52, '1')], 'B', W5)
    track(P5, [pad(c46, '1'), R(4.24, -2.63), R(4.42, -2.46)], 'B', W5)
    # SCL / SDA escapes (v1) + F to the drops
    track(SCL, [p26, R(2.86, -0.32), R(3.92, -0.32)], 'B'); via(SCL, *R(3.92, -0.32))
    track(SDA, [p27, R(3.49, -1.07), R(4.72, -1.07)], 'B'); via(SDA, *R(4.72, -1.07))
    xs, xd, x5 = R(XSCL, 0)[0], R(XSDA, 0)[0], R(X5, 0)[0]
    track(SCL, [R(3.92, -0.32), (xs, R(0, -0.32)[1]), (xs, yv)]); via(SCL, xs, yv)
    track(SCL, [(xs, yv), (xs, yscl)], 'B'); via(SCL, xs, yscl)
    track(SDA, [R(4.72, -1.07), (xd, R(0, -1.07)[1]), (xd, ysda)])
    c = pad(c52, '1')
    track(P5, [c, (x5, c[1]), (x5, y5)], 'B', W5B); via(P5, x5, y5)
    return xs, xd, x5

ends = {}
for row, (us, yv, ysda, y5, yscl) in ROWS.items():
    xs = [module(u, yv, ysda, y5, yscl) for u in us]
    ends[row] = (xs[0], xs[-1], ysda, y5, yscl)

# row 2 lanes: first to last module
(s0, d0, f0), (s1, d1, f1) = ends[2][0], ends[2][1]
_, _, ysda, y5, yscl = ends[2]
track(SDA, [(d0, ysda), (d1, ysda)]); track(P5, [(f0, y5), (f1, y5)], 'F', W5); track(SCL, [(s0, yscl), (s1, yscl)])
# row 1 lanes, extended left to J25
(s0, d0, f0), (s1, d1, f1) = ends[1][0], ends[1][1]
_, _, ysda1, y51, yscl1 = ends[1]
j2, j1, j5, j6 = pad('J25', '2'), pad('J25', '1'), pad('J25', '5'), pad('J25', '6')
xj = round(j5[0] - 1.27, 3)
track(SDA, [(xj, ysda1), (d1, ysda1)]); track(P5, [(f0, y51), (f1, y51)], 'F', W5); track(SCL, [(s0, yscl1), (s1, yscl1)])
# J25
track(P5, [j1, j2, (j2[0], y51)], 'B', W5B); via(P5, j2[0], y51)
track(SCL, [j6, (j6[0], yscl1), (s0, yscl1)], 'B')
track(SDA, [j5, (xj, j5[1]), (xj, ysda1)])
# row 1 <-> row 2 link right of H24
for x, net, y1, y2, w in ((182.6, SDA, ysda1, ysda, 0.25), (183.4, P5, y51, y5, W5B), (184.2, SCL, yscl1, yscl, 0.25)):
    via(net, x, y1); track(net, [(x, y1), (x, y2)], 'B', w); via(net, x, y2)

b.Save(out)
print('bus added')
