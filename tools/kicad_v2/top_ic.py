#!/usr/bin/env python3
"""Top-row board: the expander side of block 2, hand-drawn (after top_lanes.py).

usage: python3 -I top_ic.py in.kicad_pcb out.kicad_pcb

  CTRL9 (pull-up above IC8's left) : via, B over IC2, down onto the IC2 pin-13 via (fed from above)
  SAS / RCS (right of J23)         : via, B lanes at y 37.1 / 37.9 over J23, up again right of IC8 -> IC8 pins 13 / 14
  I2C                              : B out of J23 (SDA between the pin columns), across LED_RET_TOP, vias, then
                                     F lanes at y 38.3 (SDA) / 39.0 (SCL) above both PCA9535, stubs down to pins 22/23
                                     (IC8 SDA branch: via -> B -> via, it has to cross the SCL lane)
  INT                              : IC2 pin 1 under the body (F), B to IC8 pin 1 and on to J23.7 between J23.9/10
  addresses                        : A0 by B (vias above pin 21 / beside Rxx.2), A1 / A2 F under the IC to the resistors
Two block-1 items move to free the way: J23.8 +3.3V feed B -> F (via on the bus), IC8 supply via 36.3 -> 40.0.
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
def remove(net, layer, p1, p2):
    """remove the straight track p1-p2 of net on layer"""
    L = pcbnew.F_Cu if layer == 'F' else pcbnew.B_Cu
    key = sorted([p1, p2])
    hit = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T and t.GetNetname() == net and t.GetLayer() == L
           and sorted([(round(M(t.GetStart().x), 2), round(M(t.GetStart().y), 2)),
                       (round(M(t.GetEnd().x), 2), round(M(t.GetEnd().y), 2))]) == key]
    assert len(hit) == 1, (net, p1, p2, len(hit))
    b.Remove(hit[0])

# ---- block-1 items moved
j8 = pad('J23', '8')                                           # cable +3.3V: F up to a via on the B bus
remove('+3.3V', 'B', (290.46, 43.73), (290.46, 36.3))
track('+3.3V', [j8, (j8[0], 37.14), (j8[0] + 0.84, 36.3)], 'F', 0.4); via('+3.3V', j8[0] + 0.84, 36.3)  # via clear of C103.2
c1 = pad('C151', '1')                                          # IC8 supply: via lowered so the I2C lanes pass above
remove('+3.3V', 'F', (264.86, 36.3), (264.86, 42.6))
track('+3.3V', [(c1[0], 36.3), (c1[0], 40.0)], 'B', 0.4); via('+3.3V', c1[0], 40.0)
track('+3.3V', [(c1[0], 40.0), (c1[0], 42.6)], 'F', 0.4)
for v in [v for v in b.GetTracks() if v.Type() == pcbnew.PCB_VIA_T and v.GetNetname() == '+3.3V'
          and abs(M(v.GetPosition().x) - c1[0]) < 0.01 and abs(M(v.GetPosition().y) - 36.3) < 0.01]:
    b.Remove(v)

# ---- CTRL9 -> IC2 pin 13 (via above the pad, row y 40.0, fed from above)
r = pad('R42', '2'); p = pad('IC2', '13')
track('/CTRL9', [r, (r[0], 37.55)]); via('/CTRL9', r[0], 37.55)        # low enough for a wide B plane neck under the bus
track('/CTRL9', [(r[0], 37.55), (p[0], 37.55), (p[0], 40.0)], 'B'); via('/CTRL9', p[0], 40.0)
track('/CTRL9', [(p[0], 40.0), p])

# ---- SAS / RCS -> IC8 pins 13 / 14
r = pad('R31', '2'); p = pad('IC8', '13')
track('/SAS', [r, (r[0], 37.1)]); via('/SAS', r[0], 37.1)
track('/SAS', [(r[0], 37.1), (276.0, 37.1), (276.0, 41.7)], 'B'); via('/SAS', 276.0, 41.7)
track('/SAS', [(276.0, 41.7), (p[0], 41.7), p])
r = pad('R32', '2'); p = pad('IC8', '14')
track('/RCS', [r, (r[0], 37.9), (299.6, 37.9)]); via('/RCS', 299.6, 37.9)
track('/RCS', [(299.6, 37.9), (276.8, 37.9), (276.8, 40.9)], 'B'); via('/RCS', 276.8, 40.9)
track('/RCS', [(276.8, 40.9), (p[0], 40.9), p])

# ---- I2C
SCL, SDA = '/I2C0_SCL_33', '/I2C0_SDA_33'
j6, j5 = pad('J23', '6'), pad('J23', '5')
xc = round((j5[0] + pad('J23', '7')[0]) / 2, 3)                # between the J23.5/6 and J23.7/8 columns
track(SCL, [j6, (j6[0], 41.3), (279.4, 41.3)], 'B'); via(SCL, 279.4, 41.3)
track(SCL, [(279.4, 41.3), (279.4, 39.0), (pad('IC2', '22')[0], 39.0), pad('IC2', '22')])
p = pad('IC8', '22'); track(SCL, [(p[0], 39.0), p])
track(SDA, [j5, (xc, j5[1] - 1.27), (xc, 42.0), (280.4, 42.0)], 'B'); via(SDA, 280.4, 42.0)
track(SDA, [(280.4, 42.0), (280.4, 38.3), (pad('IC2', '23')[0], 38.3), pad('IC2', '23')])
p = pad('IC8', '23')
via(SDA, 266.7, 38.3); track(SDA, [(266.7, 38.3), (266.7, 40.6)], 'B'); via(SDA, 266.7, 40.6)
track(SDA, [(266.7, 40.6), (p[0], 41.3), p])

# ---- INT: IC2.1 -> IC8.1 -> J23.7
INT = '/I2C_GPIO_EXT0_INT'
p2, p8, j7 = pad('IC2', '1'), pad('IC8', '1'), pad('J23', '7')
track(INT, [p2, (p2[0], 46.6), (254.9, 46.6)]); via(INT, 254.9, 46.6)
track(INT, [(254.9, 46.6), (265.5, 46.6)], 'B'); via(INT, 265.5, 46.6)
track(INT, [(265.5, 46.6), (p8[0], 46.6 + p8[0] - 265.5), p8])
track(INT, [(265.5, 46.6), (284.5, 46.6), (286.1, 45.0), (289.2, 45.0), j7], 'B')

# ---- addresses
for icr, dx, ra0, ra1, ra2 in (('IC2', 0.0, 'R107', 'R110', 'R112'), ('IC8', 20.0, 'R160', 'R163', 'R165')):
    n = '/%s_A' % icr
    p = pad(icr, '21'); r = pad(ra0, '2')
    vx, vy = r[0] + 1.0, 40.75                                 # beside Rxx.2, under the pull-up feed (y 40.0)
    yv = 40.2 if icr == 'IC2' else 40.4
    via(n + '0', p[0], yv); track(n + '0', [(p[0], yv), p])
    if icr == 'IC2':                                           # over the CTRL8 via, under the CTRL9 lane
        track(n + '0', [(p[0], yv), (p[0], 38.0), (vx, 38.0), (vx, vy)], 'B')
    else:                                                      # under the SDA branch via
        track(n + '0', [(p[0], yv), (p[0], 41.5), (vx + 0.75, 41.5), (vx, vy)], 'B')
    via(n + '0', vx, vy); track(n + '0', [(vx, vy), r])
    rr = sorted({pp.GetParentFootprint().GetReference() for pp in b.GetPads()
                 if pp.GetNetname().startswith(n) and pp.GetParentFootprint().GetReference().startswith('R')})
    for bit in '012':                                          # pull-up pin 2 -> pull-down pin 1, same column
        ends = [pad(x, q) for x in rr for q in '12'
                if [pp for pp in fp(x).Pads() if pp.GetNumber() == q][0].GetNetname() == n + bit]
        assert len(ends) == 2 and abs(ends[0][0] - ends[1][0]) < 0.01, ends
        track(n + bit, ends)
    p = pad(icr, '2'); r = pad(ra1, '1')
    track(n + '1', [p, (p[0], 49.6), (242.3 + dx, 49.6), (242.3 + dx, r[1]), r])
    p = pad(icr, '3'); r = pad(ra2, '1')
    track(n + '2', [p, (p[0], 50.2), (r[0] + 0.7, 50.2), r])

b.Save(out)
print('expander side added')
