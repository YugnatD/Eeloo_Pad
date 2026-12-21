#!/usr/bin/env python3
"""Key-signal harness of the v2 top-row board, left keys -> IC2 (PCA9535 0x20), fully hand-drawn and planar.

usage: python3 -I top_lanes.py in.kicad_pcb out.kicad_pcb

F.Cu lanes (pitch 0.65) run under the key row; the right-most key takes the top lane so no drop crosses a lane.
LIGHT / GEAR / BRAKE (L extension) take the bottom lanes (pull-up -> switch link, riser right of each switch).
Each lane ends on a via, in a staircase (bottom lane first), and continues on B.Cu at pitch 0.5 under the
address resistors and the IC body.  The IC2 pin map follows the lane order (make_top_sch.py), so that:
  top group  (CTRL8 + 6 top lanes)    -> top-row pins P17..P11, left to right, vias above the pads (2 staggered rows)
  bottom group (8 bottom lanes)       -> bottom-row pins P07..P00, vias below the pads (2 staggered rows)
CTRL8 (pull-up right above IC2) drops on F left of the IC supply, via, and takes the highest B level.
"""
import sys
import pcbnew
from pcbnew import FromMM as F, ToMM as M, VECTOR2I as V

src, out = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(src)
fp = b.FindFootprintByReference
def pad(ref, num):
    p = [p for p in fp(ref).Pads() if p.GetNumber() == num][0]
    return (round(M(p.GetPosition().x), 3), round(M(p.GetPosition().y), 3)), p.GetNetname()
def track(net, w, pts, layer='F'):
    n = b.FindNet(net); assert n, net
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(F(x1), F(y1))); t.SetEnd(V(F(x2), F(y2)))
        t.SetWidth(F(w)); t.SetLayer(pcbnew.F_Cu if layer == 'F' else pcbnew.B_Cu); t.SetNet(n); b.Add(t)
def via(net, x, y):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(F(x), F(y))); v.SetWidth(F(0.6)); v.SetDrill(F(0.3))
    v.SetNet(b.FindNet(net)); b.Add(v)

Y0, PITCH, W = 37.0, 0.65, 0.25
XV0, XVSTEP = 226.2, 0.8          # staircase: via of lane k at x = XV0 + XVSTEP * (13 - k)
LB0, LBP = 42.3, 0.5              # B level of lane k = LB0 + LBP * k ; CTRL8 at LB0 - LBP
ROW = [('SW14', 'R36'), ('SW13', 'R37'), ('SW12', 'R38'), ('SW11', 'R39'), ('SW10', 'R40'), ('SW9', 'R35'),
       ('SW8', 'R34'), ('SW7', 'R33'), ('SW31', 'R56'), ('SW29', 'R58'), ('SW30', 'R57')]     # right -> left
EXT = [('SW18', 'R44'), ('SW19', 'R45'), ('SW17', 'R43')]                                     # left -> right
NL = len(ROW) + len(EXT)

# IC2 pins of each key net, and the via next to each pin
ic = {p.GetNetname(): p.GetNumber() for p in fp('IC2').Pads()}
def pin_via(net):
    (px, py), _ = pad('IC2', ic[net])
    n = int(ic[net])
    if 13 <= n <= 20:                                   # top row: pin 13 (right) on the far row, then alternate
        return px, py, round(py - (2.64 if (n - 13) % 2 == 0 else 1.64), 3)
    assert 4 <= n <= 11, (net, n)                       # bottom row: pin 4 (left) on the near row, then alternate
    return px, py, round(py + (1.59 if (n - 4) % 2 == 0 else 2.49), 3)

def to_ic(net, x, y, level):
    """B from (x, y) down to its level, right to the pin column, then to the pin via; F stub to the pad."""
    px, py, vy = pin_via(net)
    track(net, W, [(x, y), (x, level), (px, level), (px, vy)], 'B')
    via(net, px, vy)
    track(net, W, [(px, vy), (px, py)])

k = 0
for sw, r in ROW:
    (x, y), net = pad(r, '2')
    lane, xv = Y0 + PITCH * k, XV0 + XVSTEP * (NL - 1 - k)
    track(net, W, [(x, y), (x, lane), (xv, lane)])
    via(net, xv, lane)
    to_ic(net, xv, lane, LB0 + LBP * k)
    k += 1
for sw, r in EXT:
    (x, y), net = pad(r, '2')
    (sx, sy), _ = pad(sw, '2')
    cx = round(M(fp(sw).GetPosition().x), 3)           # footprint origin: centre hole is 2.54 mm left of it
    yh = 63.3                                          # under the centre hole / pegs of the extension keys
    xr = cx + 4.38                                     # riser right of the right-hand peg
    lane, xv = Y0 + PITCH * k, XV0 + XVSTEP * (NL - 1 - k)
    track(net, W, [(x, y), (x, yh)])
    track(net, W, [(sx, sy), (sx, yh), (xr, yh), (xr, lane), (xv, lane)])
    via(net, xv, lane)
    to_ic(net, xv, lane, LB0 + LBP * k)
    k += 1

# CTRL8: pull-up R41 right above IC2, left of the IC supply (F, x 244.86) and above its pull-up feed (F, y 40.0)
(x, y), net = pad('R41', '2')
xd, yv = 244.0, 38.9
track(net, W, [(x, y), (xd, y + (x - xd)), (xd, yv)])
via(net, xd, yv)
to_ic(net, xd, yv, LB0 - LBP)

b.Save(out)
print('lanes added: bottom lane y', Y0 + PITCH * (NL - 1), ', B levels', LB0 - LBP, '..', LB0 + LBP * (NL - 1))
