#!/usr/bin/env python3
"""Route one connection of a net between two given pads (REF.PIN), e.g. to tie an isolated GND pad to a pad
that is on the plane.  Same env knobs as route_nets.py (REGION, RES, MARGIN, DP, HW, TC, KEEPOUT not supported).

usage: python3 -I route_pads.py in.kicad_pcb out.kicad_pcb NET REF.PIN REF.PIN w1[,w2..] [via_cost]
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'kicad_routing'))
import pcbnew
from pcbnew import ToMM as M
from router import Router
from keepouts import add_keepouts

src, out, net, a, c, ws = sys.argv[1:7]
vc = float(sys.argv[7]) if len(sys.argv) > 7 else 20.0
b = pcbnew.LoadBoard(src)
bb = b.GetBoardEdgesBoundingBox()
REG = (M(bb.GetLeft()), M(bb.GetTop()), M(bb.GetRight()), M(bb.GetBottom()))
if os.environ.get('REGION'): REG = tuple(float(v) for v in os.environ['REGION'].split(','))
RES = float(os.environ.get('RES', '0.05'))
def pad(s):
    r, n = s.split('.')
    return [p for p in b.FindFootprintByReference(r).Pads() if p.GetNumber() == n]
ok = False
for w in [float(x) for x in ws.split(',')]:
    R = Router(b, REG, clr=0.2, margin=float(os.environ.get('MARGIN', '0.02')), grid=RES, res=RES).build(w=w)
    add_keepouts(R, b)
    DP = float(os.environ.get('DP', '1'))
    R.dirpref = {'F': (1.0, DP, 1.0 + (DP - 1) / 2), 'B': (DP, 1.0, 1.0 + (DP - 1) / 2)} if DP > 1 else None
    r, _ = R.route_net(net, [pad(a), pad(c)], w=w, via_cost=vc, turn_cost=float(os.environ.get('TC', '2')),
                       hweight=float(os.environ.get('HW', '1.2')), max_exp=int(float(os.environ.get('MAXEXP', '3e6'))))
    if r:
        ok = True; print(f'{net} {a} -> {c} routed w={w}'); break
    for t in R.new_items: b.Remove(t)
if not ok:
    print(f'{net} {a} -> {c} FAILED'); sys.exit(1)
b.Save(out)
