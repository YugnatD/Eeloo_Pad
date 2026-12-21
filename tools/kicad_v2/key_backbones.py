#!/usr/bin/env python3
"""Hand-drawn power backbones of the v2 keypad board (kicad_v2/key), computed from the pads.

usage: python3 -I key_backbones.py in.kicad_pcb out.kicad_pcb

Per key (centre cx, cy = big centre hole), same pattern as the top-row board:
  +5V  : B bar at cy+2.58 (under the centre hole, above the LED) per row, via at x = LED - 4.3, B to LED pin 1,
         F down to the LED 100n.  Rows joined by an F trunk at the cap-pin-1 x of the STAB LED (column gap).
  +3.3V: pull-up pin 1 -> F down to a via, B bar at cy+9.38 per row; rows joined by an F trunk (column gap).
  key  : pull-up pin 2 -> F up to cy+2.68 -> switch pin 2 (as on the top board).
The column gap carries only the two F trunks; both margins stay free for the key lanes (block 2).
J24: +5V on F (pins 1-2 joined, to the STAB LED via and to C153), +3.3V on B down to the STAB pull-up row.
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
def netof(ref, num):
    return [p for p in fp(ref).Pads() if p.GetNumber() == num][0].GetNetname()
def track(net, layer, w, pts):
    n = b.FindNet(net); assert n, net
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(F(x1), F(y1))); t.SetEnd(V(F(x2), F(y2)))
        t.SetWidth(F(w)); t.SetLayer(pcbnew.F_Cu if layer == 'F' else pcbnew.B_Cu); t.SetNet(n); b.Add(t)
def via(net, x, y):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(F(x), F(y))); v.SetWidth(F(0.6)); v.SetDrill(F(0.3))
    v.SetNet(b.FindNet(net)); b.Add(v)
def centre(sw):
    return [(round(M(p.GetPosition().x), 3), round(M(p.GetPosition().y), 3)) for p in fp(sw).Pads()
            if p.GetNumber() == '' and M(p.GetSize().x) > 3][0]

# key: switch, pull-up, LED, LED cap ; rows top -> bottom, (left, right)
STAB = ('SW1', 'R3', 'LED1', 'C86')
ROWS = [(('SW24', 'R46', 'LED11', 'C96'), ('SW23', 'R47', 'LED6', 'C91')),
        (('SW22', 'R48', 'LED16', 'C101'), ('SW21', 'R49', 'LED21', 'C106')),
        (('SW25', 'R50', 'LED7', 'C92'), ('SW26', 'R51', 'LED2', 'C87')),
        (('SW27', 'R52', 'LED12', 'C97'), ('SW28', 'R53', 'LED17', 'C102')),
        (('SW33', 'R54', 'LED3', 'C88'), ('SW32', 'R55', 'LED22', 'C107'))]
D5, DV, DCAP, D3, DSIG = 2.58, 4.08, 7.43, 9.38, 2.68
X3 = 345.5                                         # +3.3V F trunk, column gap

def key(sw, r, led, cap, bar=True):
    cx, cy = centre(sw)
    vx = round(cx - 4.3, 3)
    if bar:
        track('+5V', 'B', 0.5, [(vx, cy + D5), (vx, cy + DV)])
    via('+5V', vx, cy + DV)
    track('+5V', 'B', 0.5, [(vx, cy + DV), pad(led, '1')])
    c1 = pad(cap, '1')
    track('+5V', 'F', 0.3, [(vx, cy + DV), (vx, cy + DCAP), (c1[0], cy + DCAP), c1])
    r1, r2, s2 = pad(r, '1'), pad(r, '2'), pad(sw, '2')
    track(netof(r, '2'), 'F', 0.25, [r2, (r2[0], cy + DSIG), (s2[0], cy + DSIG), s2])
    return cx, cy, vx, r1

# STAB key
cx, cy, vx, r1 = key(*STAB, bar=False)          # STAB: fed from J24, no row bar
X5 = pad('C86', '1')[0]                            # +5V F trunk lands on the STAB LED cap pin 1
track('+3.3V', 'F', 0.4, [r1, (r1[0], cy + D3), (X3, cy + D3)])
y3top = cy + D3
# rows
y5 = []
for L, R in ROWS:
    cxl, cy, vxl, r1l = key(*L)
    cxr, _, vxr, r1r = key(*R)
    track('+5V', 'B', 0.6, [(vxl, cy + D5), (vxr, cy + D5)])
    via('+5V', X5, cy + D5); y5.append(cy + D5)
    for p in (r1l, r1r):
        track('+3.3V', 'F', 0.4, [p, (p[0], cy + D3)]); via('+3.3V', p[0], cy + D3)
    track('+3.3V', 'B', 0.4, [(r1l[0], cy + D3), (r1r[0], cy + D3)])
    via('+3.3V', X3, cy + D3); y3 = cy + D3
track('+5V', 'F', 0.6, [pad('C86', '1'), (X5, max(y5))])
track('+3.3V', 'F', 0.4, [(X3, y3top), (X3, y3)])

# J24: +5V (F) to the STAB LED via and C153, +3.3V (B) to the STAB pull-up row
j1, j2, j8 = pad('J24', '1'), pad('J24', '2'), pad('J24', '8')
cx, cy = centre('SW1'); vx = round(cx - 4.3, 3)
track('+5V', 'F', 0.6, [j1, j2, (vx - 1.5, j2[1]), (vx, cy + DV)])
c153 = pad('C153', '1')
track('+5V', 'F', 0.6, [j1, (c153[0], j1[1] + abs(j1[0] - c153[0])), c153])
xb = round(j8[0] + 2.3, 3)
track('+3.3V', 'B', 0.4, [j8, (xb, j8[1]), (xb, y3top), (X3, y3top)]); via('+3.3V', X3, y3top)

b.Save(out)
print('keypad backbones added')
