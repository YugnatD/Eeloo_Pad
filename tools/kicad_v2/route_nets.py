#!/usr/bin/env python3
"""Route a list of nets on a v2 board with the v1 grid router (+ keepouts, smoothing).

usage: python3 -I route_nets.py in.kicad_pcb out.kicad_pcb NET:w1,w2[:via_cost] NET:...
Each net is routed cluster to cluster over the whole board; widths are tried in order.
Smoothing is reverted if it would split the net.  Nothing is written if a net fails unless ALLOWFAIL=1.
"""
import sys, os, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'kicad_routing'))
import pcbnew
from pcbnew import ToMM as M
from router import Router
from clusters import clusters, desc
from keepouts import add_keepouts
from smooth import smooth

src, out = sys.argv[1], sys.argv[2]
specs = sys.argv[3:]
b = pcbnew.LoadBoard(src)
bb = b.GetBoardEdgesBoundingBox()
REG = (M(bb.GetLeft()), M(bb.GetTop()), M(bb.GetRight()), M(bb.GetBottom()))
if os.environ.get('REGION'):                   # REGION=x0,y0,x1,y1: route inside this box only (faster, finer grids)
    REG = tuple(float(v) for v in os.environ['REGION'].split(','))
RES = float(os.environ.get('RES', '0.1'))      # raster resolution / grid (0.05 for 0.5 mm pitch pads)
RP = dict(clr=0.2, margin=float(os.environ.get('MARGIN', '0.05')), grid=RES, res=RES)
DP = float(os.environ.get('DP', '1'))          # >1: F prefers horizontal, B vertical
HW = float(os.environ.get('HW', '1.4'))        # A* heuristic weight (1.0 = shortest, slower)
TC = float(os.environ.get('TC', '1.0'))        # turn cost
EXCL = [e for e in os.environ.get('EXCL', '').split(',') if e]   # INC: skip islands whose desc contains one of these (e.g. J13.22)
TMPZ = []                                      # KEEPOUT=x0,y0,x1,y1[;...]: temporary no-track/no-via areas (both layers)
for bx in [k for k in os.environ.get('KEEPOUT', '').split(';') if k]:
    x0, y0, x1, y1 = [float(v) for v in bx.split(',')]
    z = pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True)
    z.SetDoNotAllowZoneFills(False); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu); z.SetLayerSet(ls)
    o = z.Outline(); o.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        o.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
    b.Add(z); TMPZ.append(z)
def prep(R):
    add_keepouts(R, b)
    R.dirpref = {'F': (1.0, DP, 1.0 + (DP - 1) / 2), 'B': (DP, 1.0, 1.0 + (DP - 1) / 2)} if DP > 1 else None
    return R

def route(net, terms, w, vc):
    R = prep(Router(b, REG, **RP).build(w=w))
    ok, _ = R.route_net(net, terms, w=w, via_cost=vc, turn_cost=TC, hweight=HW)
    if not ok:
        for t in R.new_items: b.Remove(t)
        return False
    rec = [(t.GetLayer(), t.GetStart(), t.GetEnd(), t.GetWidth()) for t in R.new_items if t.Type() == pcbnew.PCB_TRACE_T]
    n0 = len(clusters(b, net))
    outi = smooth(R, b, net, R.new_items)
    if len(clusters(b, net)) > n0:
        for t in outi:
            if t.Type() == pcbnew.PCB_TRACE_T: b.Remove(t)
        for L, s_, e_, wd in rec:
            t = pcbnew.PCB_TRACK(b); t.SetStart(s_); t.SetEnd(e_); t.SetWidth(wd); t.SetLayer(L)
            t.SetNet(b.FindNet(net)); b.Add(t)
        print('   smoothing reverted', net)
    return True

failed = []
for spec in specs:
    parts = spec.split(':')
    net, widths = parts[0], [float(x) for x in parts[1].split(',')]
    vc = float(parts[2]) if len(parts) > 2 else 30.0
    t0 = time.time()
    cl = sorted(clusters(b, net), key=len, reverse=True)
    if len(cl) < 2:
        print(f'{net:30s} already connected'); continue
    ok = False
    if os.environ.get('INC') == '1':          # island by island to the main tree, routers reused
        Rs = {}
        def RW(w):
            if w not in Rs:
                Rs[w] = prep(Router(b, REG, **RP).build(w=w))
            return Rs[w]
        added = []; dead = []
        while True:
            cl = sorted(clusters(b, net), key=len, reverse=True)
            if len(cl) < 2: ok = True; break
            if all(any(e in desc(g) for e in EXCL) for g in cl[1:]): ok = True; print('   excluded islands left:', [desc(g) for g in cl[1:]]); break
            cand = [g for g in sorted(cl[1:], key=len) if id(g) not in dead]
            todo = [g for g in cl[1:] if desc(g) not in dead and not any(e in desc(g) for e in EXCL)]
            if not todo: break
            small = todo[0]; done = False
            for w in widths:
                R = RW(w)
                r, _ = R.route_net(net, [cl[0], small], w=w, via_cost=vc, turn_cost=TC, max_exp=int(float(os.environ.get('MAXEXP', '3e6'))), hweight=HW)
                if r:
                    done = True
                    for R2 in Rs.values():
                        if R2 is not R:
                            for t in R.new_items: R2.add_item(t, net)
                    added += R.new_items; print('   +', desc(small), 'w', w, flush=True); break
                for t in R.new_items:
                    R.remove_owner(t.m_Uuid.AsString()); b.Remove(t)
            if not done:
                print('   island not reachable:', desc(small)); dead.append(desc(small))
        if added:                              # smooth everything added for this net in one pass
            R = Router(b, REG, **RP).build(w=widths[-1]); add_keepouts(R, b)
            n0 = len(clusters(b, net))
            alive = {t.m_Uuid.AsString() for t in b.GetTracks()}
            items = [t for t in added if t.m_Uuid.AsString() in alive]
            rec = [(t.GetLayer(), t.GetStart(), t.GetEnd(), t.GetWidth()) for t in items if t.Type() == pcbnew.PCB_TRACE_T]
            outi = smooth(R, b, net, items)
            if len(clusters(b, net)) > n0:
                for t in outi:
                    if t.Type() == pcbnew.PCB_TRACE_T: b.Remove(t)
                for L, s_, e_, wd in rec:
                    t = pcbnew.PCB_TRACK(b); t.SetStart(s_); t.SetEnd(e_); t.SetWidth(wd); t.SetLayer(L)
                    t.SetNet(b.FindNet(net)); b.Add(t)
                print('   smoothing reverted', net)
    else:
        for w in widths:
            if route(net, cl, w, vc): ok = True; break
            cl = sorted(clusters(b, net), key=len, reverse=True)
    left = len(clusters(b, net))
    print(f'{net:30s} w={w} ok={ok} islands_left={left} {time.time() - t0:.0f}s', flush=True)
    if not ok: failed.append(net)
print('FAILED', failed)
if failed and os.environ.get('ALLOWFAIL') != '1':
    sys.exit(1)
for z in TMPZ: b.Remove(z)
b.Save(out)
print('saved', out)
