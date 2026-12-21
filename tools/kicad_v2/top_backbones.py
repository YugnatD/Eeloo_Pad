#!/usr/bin/env python3
"""Hand-drawn backbones of the v2 top-row board (positions read from the footprints).

usage: python3 -I top_backbones.py in.kicad_pcb out.kicad_pcb
 +5V  : B.Cu bus at y 29.5 between the switch holes and the reverse-mount LEDs (jogs around H5 / H6),
        per LED: stub + via left of the LED -> LED pin 1 (B) and its 100n (F, under the LED cutout);
        feed from J23.2 on F.
 +3.3V: B.Cu bus at y 36.3 under the pull-up row, one via per pull-up; feed from J23.8.
 keys : F.Cu pull-up pin 2 -> switch pin 2 (up the right side, across under the switch hole).
"""
import sys
import pcbnew
from pcbnew import FromMM as F, ToMM as M, VECTOR2I as V

src, out = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(src)
fp = b.FindFootprintByReference
def pad(ref, num):
    p = [p for p in fp(ref).Pads() if p.GetNumber() == num][0].GetPosition()
    return round(M(p.x), 3), round(M(p.y), 3)

def track(net, layer, w, pts):
    n = b.FindNet(net); assert n, net
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(F(x1), F(y1))); t.SetEnd(V(F(x2), F(y2)))
        t.SetWidth(F(w)); t.SetLayer(pcbnew.F_Cu if layer == 'F' else pcbnew.B_Cu); t.SetNet(n); b.Add(t)
def via(net, x, y):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(F(x), F(y))); v.SetWidth(F(0.6)); v.SetDrill(F(0.3))
    v.SetNet(b.FindNet(net)); b.Add(v)

YB5, YB3, YSIG, YCAP = 29.5, 36.3, 29.6, 34.35
LED_CAP = {'LED25': 'C110', 'LED20': 'C105', 'LED15': 'C100', 'LED10': 'C95', 'LED5': 'C90', 'LED24': 'C109',
           'LED19': 'C104', 'LED14': 'C99', 'LED9': 'C94', 'LED4': 'C89', 'LED23': 'C108', 'LED18': 'C103', 'LED13': 'C98'}
EXTRA = {'LED19': 'C45', 'LED13': 'C44'}          # extra 100n on +5V sitting next to these LEDs

# ---- +5V
vxs = []
for led, cap in LED_CAP.items():
    p1 = pad(led, '1'); c1 = pad(cap, '1')
    vx = round(M(fp(led).GetPosition().x) - 4.3, 3); vxs.append(vx)
    track('+5V', 'B', 0.5, [(vx, YB5), (vx, 31.0)]); via('+5V', vx, 31.0)
    track('+5V', 'B', 0.5, [(vx, 31.0), p1])
    track('+5V', 'F', 0.3, [(vx, 31.0), (vx, YCAP), (c1[0], YCAP), c1])
    if led in EXTRA:
        e1 = pad(EXTRA[led], '1')
        track('+5V', 'F', 0.3, [(vx, YCAP), (e1[0], YCAP), e1])
holes = sorted(round(M(fp(h).GetPosition().x), 3) for h in ('H5', 'H6'))
bus = [(min(vxs), YB5)]
for hx in holes:
    bus += [(hx - 4.5, YB5), (hx - 3.0, 31.0), (hx + 3.0, 31.0), (hx + 4.5, YB5)]
bus.append((max(vxs), YB5))
track('+5V', 'B', 0.6, bus)
j2 = pad('J23', '2')
track('+5V', 'F', 0.6, [j2, (j2[0], 30.5)]); via('+5V', j2[0], 30.5)
track('+5V', 'B', 0.6, [(j2[0], 30.5), (j2[0], YB5)])

# ---- +3.3V and key signals (key row only; LIGHT / GEAR / BRAKE are left to the router)
ROW = [('SW30', 'R57'), ('SW29', 'R58'), ('SW31', 'R56'), ('SW7', 'R33'), ('SW8', 'R34'), ('SW9', 'R35'),
       ('SW10', 'R40'), ('SW11', 'R39'), ('SW12', 'R38'), ('SW13', 'R37'), ('SW14', 'R36'), ('SW15', 'R41'),
       ('SW16', 'R42'), ('SW5', 'R31'), ('SW6', 'R32')]
pxs = []
for sw, r in ROW:
    r1, r2, s2 = pad(r, '1'), pad(r, '2'), pad(sw, '2')
    net = [p for p in fp(r).Pads() if p.GetNumber() == '2'][0].GetNetname()
    track('+3.3V', 'F', 0.4, [r1, (r1[0], YB3)]); via('+3.3V', r1[0], YB3); pxs.append(r1[0])
    track(net, 'F', 0.25, [r2, (r2[0], YSIG), (s2[0], YSIG), s2])
track('+3.3V', 'B', 0.4, [(min(pxs), YB3), (max(pxs), YB3)])
j8 = pad('J23', '8')
track('+3.3V', 'B', 0.4, [j8, (j8[0], YB3)])

# ---- LIGHT / GEAR / BRAKE pull-ups (L extension): B.Cu drop along the left edge, then a line under them
ext = [pad(r, '1') for r in ('R44', 'R45', 'R43')]
xd, yl = min(e[0] for e in ext) - 6.67, ext[0][1] + 1.4
track('+3.3V', 'B', 0.4, [(xd, YB3), (xd, yl), (max(e[0] for e in ext), yl)])
for e in ext:
    track('+3.3V', 'F', 0.4, [e, (e[0], yl)]); via('+3.3V', e[0], yl)

# ---- expanders: +3.3V from the B bus (via straight above the decoupling caps), address pull-ups,
#      unused inputs tied high by bars under the package (between the two pad rows), no vias needed
def expander(ic, caps, col):
    v24, c1a, c1b = pad(ic, '24'), pad(caps[0], '1'), pad(caps[1], '1')
    top = min(c1a[1], c1b[1])
    via('+3.3V', c1a[0], YB3)
    track('+3.3V', 'F', 0.4, [(c1a[0], YB3), (c1a[0], max(c1a[1], c1b[1]))])
    track('+3.3V', 'F', 0.4, [(c1a[0], max(c1a[1], c1b[1])), v24])
    ups = [pad(r, '1') for r in col[0::2]]                      # pull-ups: pin 1 on +3.3V, left column
    xl = ups[0][0] - 1.2
    track('+3.3V', 'F', 0.3, [ups[0], (ups[0][0], top - 1.0), (c1a[0], top - 1.0)])
    track('+3.3V', 'F', 0.3, [ups[0], (xl, ups[0][1]), (xl, ups[-1][1]), ups[-1]])
    for u in ups[1:-1]:
        track('+3.3V', 'F', 0.3, [(xl, u[1]), u])
    tied = [p.GetNumber() for p in fp(ic).Pads() if p.GetNetname() == '+3.3V' and p.GetNumber() != '24']
    yt, yb = pad(ic, '24')[1], pad(ic, '1')[1]                 # top / bottom pad rows
    t_up = sorted(pad(ic, n)[0] for n in tied if abs(pad(ic, n)[1] - yt) < 0.1)
    t_dn = sorted(pad(ic, n)[0] for n in tied if abs(pad(ic, n)[1] - yb) < 0.1)
    y1, y2 = yt + 1.55, yb - 1.55
    if not t_up + t_dn:                                        # every input used: nothing to tie
        return
    track('+3.3V', 'F', 0.25, [v24, (v24[0], y1), (max(t_up + t_dn), y1)])
    for x in t_up:
        track('+3.3V', 'F', 0.25, [(x, yt), (x, y1)])
    if t_dn:
        track('+3.3V', 'F', 0.25, [(min(t_dn), y2), (max(t_dn), y2)])
        track('+3.3V', 'F', 0.25, [(max(t_dn), y1), (max(t_dn), y2)])
        for x in t_dn:
            track('+3.3V', 'F', 0.25, [(x, yb), (x, y2)])

expander('IC2', ('C36', 'C35'), ['R107', 'R108', 'R109', 'R110', 'R111', 'R112'])
expander('IC8', ('C151', 'C150'), ['R160', 'R161', 'R162', 'R163', 'R164', 'R165'])

# ---- cable LED in / return: the block-1 router paths, frozen (the router result depends on the expander pin map)
track('/LED_DIN_TOP', 'B', 0.25, [(311.35, 31.35), (312.45, 32.45), (312.45, 36.55), (301.45, 47.55), (289.35, 47.55),
                                  (288.35, 46.55)])
track('/LED_RET_TOP', 'B', 0.25, [(60.95, 32.85), (60.95, 33.55), (62.95, 35.55), (63.05, 35.45), (279.45, 35.45),
                                  (279.55, 35.35)])
via('/LED_RET_TOP', 279.55, 35.35)
track('/LED_RET_TOP', 'F', 0.25, [(279.55, 35.35), (287.45, 43.25)])

# ---- 22 uF reservoir right next to the cable +5V pin
track('+5V', 'F', 0.6, [pad('J23', '1'), pad('C152', '1')])

b.Save(out)
print('backbones added')
