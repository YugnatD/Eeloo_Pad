"""Replace the free 90 deg track corners of a board by 45 deg cuts (same net, layer, width, lock).
usage: chamfer_corners.py <in.kicad_pcb> <out.kicad_pcb> [old_version new_version]
Only corners made of exactly two segments with nothing else on the point are touched (see check_corners.py).
Each cut takes the longest leg that fits: legs limited by the segments, clearance to every other net kept, no pad, via or
branch of the same net left without its track.  Zones are NOT refilled here: run kicad-cli pcb drc --refill-zones --save-board."""
import sys, math, os, shutil, pcbnew
from collections import defaultdict, Counter
SRC, OUT = sys.argv[1:3]; VER = sys.argv[3:5]; MM = 1e6; T = 2000
LEGS = [1.5, 1.25, 1.0, 0.8, 0.65, 0.5, 0.4, 0.3, 0.25, 0.2]; CLR = 0.2; HOLE = 0.25; STUB = 0.3
b = pcbnew.LoadBoard(SRC); V = pcbnew.VECTOR2I
key = lambda p: (round(p.x / T), round(p.y / T))
segs = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T]
vias = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]; pads = [p for f in b.GetFootprints() for p in f.Pads()]
dead = set(); stats = Counter(); left = []
def at_point(P, la, net):
    return [s for s in segs if id(s) not in dead and s.GetLayer() == la and s.GetNetCode() == net and (key(s.GetStart()) == key(P) or key(s.GetEnd()) == key(P))]
def anchored(P, la, net):                                                     # a pad or a via of the net holds this point
    return any(v.GetNetCode() == net and (v.GetPosition() - P).EuclideanNorm() < v.GetWidth(la) / 2 for v in vias) or \
           any(p.GetNetCode() == net and p.IsOnLayer(la) and p.HitTest(P) for p in pads)
def on_middle(P, la, net, but):
    return any(s.GetLayer() == la and s.GetNetCode() == net and id(s) not in dead and id(s) not in but and s.HitTest(P) for s in segs)
def is_corner(P, la, net):
    l = at_point(P, la, net)
    if len(l) != 2 or anchored(P, la, net) or on_middle(P, la, net, {id(s) for s in l}): return None
    u = []
    for s in l:
        o = s.GetEnd() if key(s.GetStart()) == key(P) else s.GetStart(); d = o - P; n = d.EuclideanNorm()
        if n < 1000: return None
        u.append((s, o, d.x / n, d.y / n, n))
    return u if abs(u[0][2] * u[1][2] + u[0][3] * u[1][3]) < 0.02 else None
def shape(a, e, w): return pcbnew.SHAPE_SEGMENT(a, e, w)
edge = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts] + [g for f in b.GetFootprints() for g in f.GraphicalItems() if g.GetLayer() == pcbnew.Edge_Cuts]
def clear(a, e, w, la, net):
    sh = shape(a, e, w); c = int(CLR * MM); h = int(HOLE * MM)
    for s in segs:
        if id(s) not in dead and s.GetLayer() == la and s.GetNetCode() != net and s.GetEffectiveShape(la).Collide(sh, c): return False
    for v in vias:
        if v.GetNetCode() != net and v.GetEffectiveShape(la).Collide(sh, c): return False
    for p in pads:
        if p.GetNetCode() != net or p.GetNetCode() == 0:
            if p.IsOnLayer(la) and p.GetEffectiveShape(la).Collide(sh, c): return False
            if p.GetDrillSize().x and p.GetEffectiveHoleShape().Collide(sh, h): return False
    return not any(d.GetEffectiveShape().Collide(sh, int(0.3 * MM)) for d in edge)
def attached(P, u, leg, la, net):                                              # same net items that sit on the part to remove
    for s, o, ux, uy, n in u:
        q = V(int(P.x + ux * leg), int(P.y + uy * leg)); sh = shape(P, q, s.GetWidth())
        for t in segs:
            if id(t) in dead or t is s or t is u[0][0] or t is u[1][0] or t.GetLayer() != la or t.GetNetCode() != net: continue
            if t.GetEffectiveShape(la).Collide(sh, 0): return True
        if any(v.GetNetCode() == net and v.GetEffectiveShape(la).Collide(sh, 0) and (v.GetPosition() - q).EuclideanNorm() > 1000 for v in vias): return True
        if any(p.GetNetCode() == net and p.IsOnLayer(la) and p.GetEffectiveShape(la).Collide(sh, 0) and not p.HitTest(q) for p in pads): return True
    return False
for s in [x for x in segs if x.GetLength() < 0.3 * MM]:                        # tiny hook between two tracks: move both ends to their crossing
    la, net, A, B = s.GetLayer(), s.GetNetCode(), s.GetStart(), s.GetEnd(); A, B = V(A.x, A.y), V(B.x, B.y)
    if not is_corner(A, la, net) and not is_corner(B, la, net): continue
    la_, lb_ = [t for t in at_point(A, la, net) if t is not s], [t for t in at_point(B, la, net) if t is not s]
    if len(la_) != 1 or len(lb_) != 1 or anchored(A, la, net) or anchored(B, la, net): continue
    t, r = la_[0], lb_[0]; p1, p2, q1, q2 = t.GetStart(), t.GetEnd(), r.GetStart(), r.GetEnd()
    dx, dy, ex, ey = p2.x - p1.x, p2.y - p1.y, q2.x - q1.x, q2.y - q1.y; D = dx * ey - dy * ex
    if not D: continue
    f = ((q1.x - p1.x) * ey - (q1.y - p1.y) * ex) / D
    X = V(round(p1.x + f * dx), round(p1.y + f * dy))
    if max((X - A).EuclideanNorm(), (X - B).EuclideanNorm()) > 0.35 * MM or not (clear(A, X, s.GetWidth(), la, net) and clear(B, X, s.GetWidth(), la, net)): continue
    (t.SetStart if key(t.GetStart()) == key(A) else t.SetEnd)(X); (r.SetStart if key(r.GetStart()) == key(B) else r.SetEnd)(X)
    dead.add(id(s)); b.Remove(s); stats['hook'] += 1
def near_ends(P, la, net):                                                     # ends of the net within 0.2 mm of P (the router leaves crumbs there)
    return [(s, q) for s in segs if id(s) not in dead and s.GetLayer() == la and s.GetNetCode() == net for q in (s.GetStart(), s.GetEnd()) if (q - P).EuclideanNorm() <= 0.2 * MM]
for s in segs:                                                                 # two ends that overlap without sharing a point: move both to their crossing
    if id(s) in dead or s.GetLength() < 0.3 * MM: continue
    la, net = s.GetLayer(), s.GetNetCode()
    for A in (s.GetStart(), s.GetEnd()):
        A = V(A.x, A.y); l = near_ends(A, la, net); big = [(t, V(q.x, q.y)) for t, q in l if t.GetLength() >= 0.3 * MM]; crumbs = {id(t): t for t, q in l if t.GetLength() < 0.3 * MM}
        if len(big) != 2 or key(big[0][1]) == key(big[1][1]) or any(anchored(q, la, net) for _, q in big): continue
        if any((q - A).EuclideanNorm() > 0.35 * MM for t in crumbs.values() for q in (t.GetStart(), t.GetEnd())): continue
        (t, a), (r, c) = big
        if t is r or any(id(x) not in crumbs and x is not t and x is not r and x.GetLayer() == la and x.GetNetCode() == net and id(x) not in dead and x.HitTest(q) for x in segs for q in (a, c)): continue
        o1, o2 = (t.GetEnd() if key(t.GetStart()) == key(a) else t.GetStart()), (r.GetEnd() if key(r.GetStart()) == key(c) else r.GetStart())
        dx, dy, ex, ey = a.x - o1.x, a.y - o1.y, c.x - o2.x, c.y - o2.y; D = dx * ey - dy * ex
        if abs(dx * ex + dy * ey) > 0.02 * math.hypot(dx, dy) * math.hypot(ex, ey): continue      # 90 deg only
        f = ((o2.x - o1.x) * ey - (o2.y - o1.y) * ex) / D; X = V(round(o1.x + f * dx), round(o1.y + f * dy))
        if max((X - a).EuclideanNorm(), (X - c).EuclideanNorm()) > 0.35 * MM or not (clear(a, X, t.GetWidth(), la, net) and clear(c, X, r.GetWidth(), la, net)): continue
        (t.SetStart if key(t.GetStart()) == key(a) else t.SetEnd)(X); (r.SetStart if key(r.GetStart()) == key(c) else r.SetEnd)(X)
        for x in crumbs.values(): dead.add(id(x)); b.Remove(x)
        stats['snap'] += 1; print('   snap', b.FindNet(net).GetNetname(), round(X.x / MM, 2), round(X.y / MM, 2), 'crumbs', len(crumbs))
pts = {}
for s in segs:
    if id(s) in dead: continue
    for P in (s.GetStart(), s.GetEnd()): pts.setdefault((s.GetLayer(), s.GetNetCode(), key(P)), V(P.x, P.y))
todo = [(k, P) for k, P in pts.items() if is_corner(P, k[0], k[1])]; stats['corners'] = len(todo)
corner_keys = {k for k, _ in todo}
def room(u, la, net):
    r = 1e18
    for s, o, ux, uy, n in u:
        if (la, net, key(o)) in corner_keys and is_corner(o, la, net): r = min(r, n / 2)
        elif anchored(o, la, net): r = min(r, n)
        else:
            m = at_point(o, la, net); r = min(r, n if len(m) == 2 and not on_middle(o, la, net, {id(x) for x in m}) else n - STUB * MM)
    return r
for (la, net, k), P in sorted(todo, key=lambda z: (z[0][1], z[0][0], z[1].x, z[1].y)):
    u = is_corner(P, la, net)
    if not u: continue
    r = room(u, la, net); w = min(u[0][0].GetWidth(), u[1][0].GetWidth()); done = False
    legs = [L * MM for L in LEGS if L * MM <= r + 1]
    if r < LEGS[0] * MM and r > 0.04 * MM: legs = sorted(set(legs + [r]), reverse=True)
    for leg in legs:
        a, e = (V(round(P.x + x[2] * leg), round(P.y + x[3] * leg)) for x in u)
        if attached(P, u, leg, la, net) or not clear(a, e, w, la, net): continue
        for (s, o, ux, uy, n), q in zip(u, (a, e)):
            if n - leg < 2000: dead.add(id(s)); b.Remove(s); stats['removed'] += 1; continue
            (s.SetStart if key(s.GetStart()) == key(P) else s.SetEnd)(q)
        a, e = (V(x[1].x, x[1].y) if x[4] - leg < 2000 else q for x, q in zip(u, (a, e)))
        t = pcbnew.PCB_TRACK(b); t.SetStart(a); t.SetEnd(e); t.SetWidth(w); t.SetLayer(la); t.SetNetCode(net); t.SetLocked(u[0][0].IsLocked()); b.Add(t); segs.append(t)
        stats['cut']+= 1; stats[f'leg {leg / MM:.2f}'] += 1; done = True; break
    if not done: left.append((b.FindNet(net).GetNetname(), b.GetLayerName(la), round(P.x / MM, 2), round(P.y / MM, 2), round(r / MM, 2)))
if VER:
    d = [d for d in b.GetDrawings() if d.GetClass() == 'PCB_TEXT' and d.GetText().endswith(VER[0])]; assert len(d) == 1
    d[0].SetText(d[0].GetText().replace(*VER))
pro = OUT[:-len('.kicad_pcb')] + '.kicad_pro'; keep = open(pro, 'rb').read() if os.path.exists(pro) else None
pcbnew.SaveBoard(OUT, b)
if keep is not None: open(pro, 'wb').write(keep)                                # SaveBoard rewrites the project file
print(os.path.basename(SRC), dict(stats)); [print('   left', x) for x in left]
