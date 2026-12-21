#!/usr/bin/env python3
"""Keypad board (kicad_v2/key), block 2: key signals, I2C, INT, IC3 supply and addresses - hand-drawn, planar.

usage: python3 -I key_ic.py in.kicad_pcb out.kicad_pcb

IC3 (PCA9535, rot 90) pin map chosen for this routing (see make_key_sch.py):
  bottom row (y 128.9): 1 INT  2 A1  3 A2  4 STAB  5..9 right-column keys  10 11 12 GND
  top row    (y 123.1): 13 14 15 GND  16..20 left-column keys  21 A0  22 SCL  23 SDA  24 VDD
  left keys  : switch pin 2 (THT) -> F west into the left margin (row 1 innermost) -> north -> F corridor above
               J24 / STAB (row 1 lowest) -> straight down into pins 20..16
  right keys : pull-up pin 2 (row 5: switch pin 2, R55 sits behind H12) -> F east into the right margin (row 1
               innermost) -> north -> west under IC3 (row 1 lowest) -> up into pins 5..9
  STAB       : from the R3 / SW1 link corner, F east under pins 1-3 -> pin 4
  SCL        : J24.6 F, up east of J24, lowest corridor lane -> pin 22
  SDA / INT  : J24.5 / J24.7 B, west, up the J24 side, B corridor; SDA via above pin 23, INT down left of IC3,
               via beside pin 1
  +3.3V      : R3.1 F east, via, B riser under IC3 -> via under pin 24 (VDD) + C37/C38 (B, under IC3) -> B east,
               via, F bar across the three pull-up tops
  A0..A2     : F under the IC3 body, out east between pins 12/13, up between the resistor columns
  GND        : pins 10-12 and 13-15 tied on F, one via each; one via per pull-down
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
def track(net, pts, layer='F', w=0.25):
    n = b.FindNet(net); assert n, net
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(F(x1), F(y1))); t.SetEnd(V(F(x2), F(y2)))
        t.SetWidth(F(w)); t.SetLayer(pcbnew.F_Cu if layer == 'F' else pcbnew.B_Cu); t.SetNet(n); b.Add(t)
def via(net, x, y):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(F(x), F(y))); v.SetWidth(F(0.6)); v.SetDrill(F(0.3))
    v.SetNet(b.FindNet(net)); b.Add(v)
IC = lambda n: pad('IC3', str(n))

# ---- left-column keys -> top row pins 20..16
for k, (sw, pin) in enumerate((('SW24', 20), ('SW22', 19), ('SW25', 18), ('SW27', 17), ('SW33', 16))):
    s, p = pad(sw, '2'), IC(pin)
    assert netof(sw, '2') == netof('IC3', str(pin)), (sw, pin)
    x, y = round(326.3 - 0.65 * k, 3), round(120.25 - 0.65 * k, 3)
    track(netof(sw, '2'), [s, (x, s[1]), (x, y), (p[0], y), p])

# ---- right-column keys -> bottom row pins 5..9
for k, (start, pin) in enumerate(((('R47', '2'), 5), (('R49', '2'), 6), (('R51', '2'), 7), (('R53', '2'), 8),
                                  (('SW32', '2'), 9))):
    s, p = pad(*start), IC(pin)
    assert netof(*start) == netof('IC3', str(pin)), (start, pin)
    x, y = round(360.6 + 0.65 * k, 3), round(132.65 - 0.65 * k, 3)
    track(netof(*start), [s, (x, s[1]), (x, y), (p[0], y), p])

# ---- STAB: branch at the R3.2 / SW1.2 link corner (y 130.68) -> pin 4
r = pad('R3', '2'); p = IC(4)
track('/STAB_ASSIST', [(r[0], 130.68), (p[0], 130.68), p])

# ---- I2C + INT from J24
SCL, SDA, INT = '/I2C0_SCL_33', '/I2C0_SDA_33', '/I2C_GPIO_EXT1_INT'
j5, j6, j7 = pad('J24', '5'), pad('J24', '6'), pad('J24', '7')
p = IC(22)
track(SCL, [j6, (334.5, j6[1]), (334.5, 120.9), (p[0], 120.9), p])
p = IC(23)
track(SDA, [j5, (328.25, j5[1]), (328.25, 120.65), (p[0], 120.65), (p[0], 121.75)], 'B'); via(SDA, p[0], 121.75)
track(SDA, [(p[0], 121.75), p])
p = IC(1)
track(INT, [j7, (328.9, j7[1]), (328.9, 121.3), (350.3, 121.3), (350.3, p[1])], 'B'); via(INT, 350.3, p[1])
track(INT, [(350.3, p[1]), p])

# ---- +3.3V: R3.1 row -> B riser -> VDD, C37/C38, pull-up bar
P3 = '+3.3V'
r1 = pad('R3', '1'); vdd = IC(24)
track(P3, [(r1[0], 137.38), (vdd[0], 137.38)], 'F', 0.4); via(P3, vdd[0], 137.38)
track(P3, [(vdd[0], 137.38), (vdd[0], 124.45), (359.4, 124.45), (359.4, 119.0)], 'B', 0.4)
via(P3, vdd[0], 124.45); track(P3, [(vdd[0], 124.45), vdd], 'F', 0.3)
for c in ('C37', 'C38'):
    q = pad(c, '1'); track(P3, [(q[0], 124.45), q], 'B', 0.4)
via(P3, 359.4, 119.0)
track(P3, [(359.4, 119.0), pad('R117', '1')], 'F', 0.4)

# ---- addresses: F under the body, east between pins 12 / 13, up between the resistor columns
for an, pin, y, xu, (ru, rd) in (('A0', 21, 124.9, 359.2, ('R113', 'R114')),
                                 ('A1', 2, 126.25, 361.2, ('R115', 'R116')),
                                 ('A2', 3, 127.35, 363.2, ('R117', 'R118'))):
    n = '/IC3_' + an; p = IC(pin); a = pad(rd, '1')
    assert netof(rd, '1') == n == netof(ru, '2')
    track(n, [p, (p[0], y), (xu, y), (xu, a[1]), a])
    track(n, [pad(ru, '2'), a])
    g = pad(rd, '2'); track('GND', [g, (g[0], 125.45)], 'F', 0.3); via('GND', g[0], 125.45)

# ---- unused inputs on GND
track('GND', [IC(10), IC(12), (359.6, IC(12)[1])], 'F', 0.3); via('GND', 359.6, IC(12)[1])
track('GND', [IC(15), IC(13), (IC(13)[0], 121.5)], 'F', 0.3); via('GND', IC(13)[0], 121.5)
for q in fp('IC3').Pads():                                     # tied pins: solid to the plane (no starved thermals
    if q.GetNumber() in ('10', '11', '12', '13', '14', '15'):  # between the lanes, they are tied by tracks anyway)
        q.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)

b.Save(out)
print('block 2 added')
