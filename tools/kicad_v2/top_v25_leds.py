#!/usr/bin/env python3
"""Top board v2.5 (2026-12-26): one LED under each of GEAR, BRAKE and LIGHT, schematic and board.

The three keys (and their pull-ups) also move 1.2192 mm to the left: BRAKE and LIGHT are now below CTRL0 and CTRL1.
LED38 (GEAR), LED39 (BRAKE), LED40 (LIGHT), 100n each (C154, C155, C156).  New end of the LED chain:
    LED20 (AG1) -> LED25 (CIBLE/ORB) -> LED38 -> LED39 -> LED40 -> LED_RET_TOP (J23.10)
On the board the new LEDs are turned by 180 degrees compared with the key row, so that the data runs from left to right.
Refill the zones, then gnd_stitch.py with the box 57,38,117,73 (the grid vias of this area are removed here), then refill again.
Usage: python3 -I top_v25_leds.py <in.kicad_sch> <out.kicad_sch> <in.kicad_pcb> <out.kicad_pcb>
"""
import re
import sys
import uuid

import pcbnew
from pcbnew import FromMM as F, VECTOR2I as V

s_in, s_out, p_in, p_out = sys.argv[1:5]
NS = uuid.UUID('1c431afc-a2b2-57dc-81b1-1669fb6f567d')          # root sheet: same result at each run
uid = lambda name: str(uuid.uuid5(NS, 'v25-' + name))
DX = -1.2192
NEW = [('LED38', 'C154', 'SW18', 'R44', 'GEAR', 233.68, 259.08), ('LED39', 'C155', 'SW19', 'R45', 'BRAKE', 287.02, 312.42),
       ('LED40', 'C156', 'SW17', 'R43', 'LIGHT', 340.36, 375.92)]          # led, cap, key, pull-up, signal, x on the sheet (led, cap)
CHAIN = ['LED_D13', 'LED_D14', 'LED_D15', 'LED_RET_TOP']                    # LED25 -> LED38 -> LED39 -> LED40 -> J23.10
SY = 190.5

# ------------------------------------------------------------------ schematic
t = open(s_in, encoding='utf8').read()
assert '"LED38"' not in t, 'already done'
els = re.split(r'\n(?=\t\()', t)


def unit(x0, x1):
    """symbols, wires and labels of one part of the LED row (pins, stubs, power symbols)"""
    r = []
    for e in els:
        m = re.search(r'\((?:at|xy) (-?[\d.]+) (-?[\d.]+)', e)
        if m and e.startswith(('\t(symbol', '\t(wire', '\t(label')) and x0 <= float(m.group(1)) <= x1 and 155 <= float(m.group(2)) <= 186: r.append(e)
    return r


led25, c110 = unit(287, 313), unit(318, 332)
assert (len(led25), len(c110)) == (9, 5), (len(led25), len(c110))
pwr = [900]


def clone(group, tag, dx, dy, names):
    out = []
    for e in group:
        e = re.sub(r'\((at|xy) (-?[\d.]+) (-?[\d.]+)', lambda m: f'({m.group(1)} {round(float(m.group(2)) + dx, 2):g} {round(float(m.group(3)) + dy, 2):g}', e)
        e = re.sub(r'\(uuid "([^"]+)"\)', lambda m: f'(uuid "{uid(tag + m.group(1))}")', e)
        if '"#PWR' in e:
            pwr[0] += 1; e = re.sub(r'"#PWR\d+"', f'"#PWR{pwr[0]}"', e)
        for a, b in names.items(): e = e.replace(f'"{a}"', f'"{b}"')
        out.append(e)
    return out


add = []
for i, (led, cap, sw, r, sig, xl, xc) in enumerate(NEW):
    add += clone(led25, led, xl - 299.72, SY - 170.18, {'LED25': led, 'LED_D12': CHAIN[i], 'LED_RET_TOP': CHAIN[i + 1], 'LED touche CIBLE_ORBIT': 'LED touche ' + sig})
    add += clone(c110, cap, xc - 325.12, SY - 170.18, {'C110': cap})
k = [i for i, e in enumerate(els) if e.startswith('\t(label "LED_RET_TOP"') and '(at 311.15 170.18 0)' in e]; assert len(k) == 1
els[k[0]] = els[k[0]].replace('LED_RET_TOP', 'LED_D13')
k = [i for i, e in enumerate(els) if e.startswith('\t(sheet_instances')]; assert len(k) == 1
els[k[0]:k[0]] = add
t = '\n'.join(els)
for a, b in (('AG1 -> CIBLE/ORB -> J23.10', 'AG1 -> CIBLE/ORB -> GEAR -> BRAKE -> LIGHT -> J23.10'),):
    assert t.count(a) == 1; t = t.replace(a, b)
open(s_out, 'w', encoding='utf8').write(t)

# ------------------------------------------------------------------ board
b = pcbnew.LoadBoard(p_in); keep = []
P = lambda x, y: V(F(x), F(y))
fp = b.FindFootprintByReference
FC, BC = pcbnew.F_Cu, pcbnew.B_Cu
for n in CHAIN[:3]: b.Add(pcbnew.NETINFO_ITEM(b, '/' + n))
near = lambda p, x, y: abs(p.x - F(x)) < F(.02) and abs(p.y - F(y)) < F(.02)
inside = lambda p, q: q[0] <= p.x / 1e6 <= q[2] and q[1] <= p.y / 1e6 <= q[3]


def drop(cls, net, box, count):
    r = [k for k in b.GetTracks() if k.GetClass() == cls and k.GetNetname() == net and inside(k.GetStart(), box) and inside(k.GetEnd(), box)]
    assert count is None or len(r) == count, (cls, net, box, len(r))
    for k in r: b.Remove(k); keep.append(k)


def track(net, w, lay, *pts):
    for a, c in zip(pts, pts[1:]):
        k = pcbnew.PCB_TRACK(b); k.SetStart(P(*a)); k.SetEnd(P(*c)); k.SetWidth(F(w)); k.SetLayer(lay); k.SetNet(b.FindNet(net)); b.Add(k)


def via(net, x, y):
    v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetDrill(F(.3)); v.SetWidth(F(.6)); v.SetNet(b.FindNet(net)); b.Add(v)


# old copper of the area: grid GND vias, key signals below the bus, 3.3 V of the pull-ups, LED return
drop('PCB_VIA', 'GND', (57, 38, 117, 73), None)
for s in ('/GEAR', '/BRAKE', '/LIGHT'):                       # everything but the long bus track, whose left end follows
    drop('PCB_TRACK', s, (59.5, 43, 116, 73), 7)
    r = [k for k in b.GetTracks() if k.GetNetname() == s and k.GetClass() == 'PCB_TRACK' and min(k.GetStart().x, k.GetEnd().x) < F(116) and max(k.GetStart().x, k.GetEnd().x) > F(200)]
    assert len(r) == 1; k = r[0]; p = k.GetStart() if k.GetStart().x < k.GetEnd().x else k.GetEnd(); q = V(p.x + F(DX), p.y)
    if p == k.GetStart(): k.SetStart(q)
    else: k.SetEnd(q)
drop('PCB_TRACK', '+3.3V', (60, 36.3, 110, 73), 6); drop('PCB_VIA', '+3.3V', (60, 60, 110, 73), 3)
drop('PCB_TRACK', '/LED_RET_TOP', (60, 32, 63, 36), 2)
r = [k for k in b.GetTracks() if k.GetNetname() == '/LED_RET_TOP' and k.GetClass() == 'PCB_TRACK' and k.GetLayer() == BC and min(k.GetStart().x, k.GetEnd().x) < F(63)]
assert len(r) == 1; b.Remove(r[0]); keep.append(r[0])

# keys and pull-ups
base = {}
for led, cap, sw, r, sig, *_ in NEW:
    f = fp(sw); f.SetPosition(V(f.GetPosition().x + F(DX), f.GetPosition().y)); x = f.GetPosition().x / 1e6; y = f.GetPosition().y / 1e6
    base[led] = (x - 2.54, y + 10.16)
    fp(r).SetPosition(P(x + 1.9675, 69.608))                 # pull-up on the right of the new capacitor, as in the key row

# new parts
sym = lambda g: re.search(r'\(uuid "([^"]+)"\)', [e for e in g if e.startswith('\t(symbol') and '"#PWR' not in e][0]).group(1)
for i, (led, cap, sw, r, sig, *_) in enumerate(NEW):
    X, Y = base[led]
    for src, new, g, pos, ang, nets in (('LED25', led, led25, (X, Y), 0, ('+5V', '/' + CHAIN[i + 1], 'GND', '/' + CHAIN[i])),
                                        ('C110', cap, c110, (X, 69.608), 180, ('+5V', 'GND'))):
        f = fp(src).Duplicate(False).Cast(); f.SetReference(new)
        if new == led: f.SetField('Description', 'LED touche ' + sig)
        f.SetPath(pcbnew.KIID_PATH('/' + uid(new + sym(g))))
        f.SetPosition(P(*pos)); f.SetOrientationDegrees(ang)
        for n, net in enumerate(nets, 1): f.FindPadByNumber(str(n)).SetNet(b.FindNet(net))
        b.Add(f)
        q = f.Reference(); q.SetTextAngleDegrees(0); q.SetPosition(P(pos[0], pos[1] + (2.75 if new == led else 1.873)))          # as in the key row
fp('LED25').FindPadByNumber('2').SetNet(b.FindNet('/LED_D13'))

# key signals: same shape as before, moved
for (led, cap, sw, r, sig, *_), top in zip(NEW, (44.15, 44.8, 45.45)):
    X, Y = base[led]; n = '/' + sig; x2 = X - 3.81; x4 = X + 6.92                            # x2: contact pad 2, x4: riser
    track(n, .25, FC, (x2, 58.2676), (x2, 61.8), (x2 + 1.5, 63.3), (x4 - 1.5, 63.3), (x4, 61.8), (x4, top + 1.5), (x4 + 1.5, top))
    track(n, .25, FC, (x4 - 1.5, 63.3), (x4 - 1.5, 69.608))
    px = fp(r).FindPadByNumber('1').GetPosition().x / 1e6
    track('+3.3V', .4, FC, (px, 69.608), (px, 71.008)); via('+3.3V', px, 71.008)
track('+3.3V', .4, BC, (60.25, 36.3), (60.25, 69.508), (61.75, 71.008), (px, 71.008))

# data
L = [base[n[0]] for n in NEW]
track('/LED_D13', .25, BC, (61.0, 32.759), (61.0, 35.3)); via('/LED_D13', 61.0, 35.3); track('/LED_D13', .25, FC, (61.0, 35.3), (61.0, 37.4)); via('/LED_D13', 61.0, 37.4)
yi, yo = L[0][1] + .755, L[0][1] - .755                       # data in (left, bottom), data out (right, top)
track('/LED_D13', .25, BC, (61.0, 37.4), (61.0, yi - 1.5), (62.5, yi), (L[0][0] - 2.8, yi))
for (a, _), (c, _), n in zip(L, L[1:], CHAIN[1:]):
    track('/' + n, .25, BC, (a + 2.8, yo), (c - 2.8 - 1.5 - 1.51, yo), (c - 2.8 - 1.5, yi), (c - 2.8, yi))
track('/LED_RET_TOP', .25, BC, (L[2][0] + 2.8, yo), (113.0, yo), (114.5, yo - 1.5), (114.5, 37.4)); via('/LED_RET_TOP', 114.5, 37.4)
track('/LED_RET_TOP', .25, FC, (114.5, 37.4), (114.5, 35.45)); via('/LED_RET_TOP', 114.5, 35.45); track('/LED_RET_TOP', .25, BC, (114.5, 35.45), (279.45, 35.45))

# 5 V: from the via of LED20, below the 3.3 V and data tracks, below the key bus, then on F.Cu between GEAR and BRAKE
drop('PCB_TRACK', '+5V', (82.0, 30.9, 82.2, 32.9), 1); track('+5V', .5, FC, (82.1108, 31.0), (82.1108, 32.85), (78.0, 36.9608), (78.0, 38.2)); via('+5V', 78.0, 38.2)
track('+5V', .5, BC, (78.0, 38.2), (78.0, 47.0)); via('+5V', 78.0, 47.0)
track('+5V', .5, FC, (78.0, 47.0), (78.0, 68.5)); via('+5V', 78.0, 68.5)
yb = 68.5
for i, (X, Y) in enumerate(L):
    x = X + 2.8; track('+5V', .4, BC, (x, yi), (x, 68.0)); via('+5V', x, 68.0)
    track('+5V', .3, FC, (x, 68.0), (x - 1.608, 69.608), (X + .8625, 69.608))
    track('+5V', .5, BC, (x, 68.0), (x + (.5 if i < 2 else -.5), yb))
track('+5V', .5, BC, (L[0][0] + 3.3, yb), (L[2][0] + 2.3, yb))
for X, Y in L: track('GND', .3, BC, (X - 3.2234, yo), (X - 3.2234, yo - 1.0)); via('GND', X - 3.2234, yo - 1.0)

# the LED return cuts the B.Cu ground plane from the rest of the board: GND vias below (and above) the key bus on the right
for x in range(22): via('GND', 119.5 + 5 * x, 48.6)
for x in (117.5, 134, 153): via('GND', x, 38.2)

z = [d for d in b.GetDrawings() if d.GetClass() == 'PCB_TEXT' and d.GetText() == 'EELOO PAD TOP v2.4']
assert len(z) == 1; z[0].SetText('EELOO PAD TOP v2.5'); z[0].SetPosition(P(90.5, 48.45))
b.Save(p_out)
