"""List the sharp track corners (90 deg or less) of a board, read only.
usage: check_corners.py <board.kicad_pcb> [...]
Corner = two segments of one net and layer that share an end point, angle between them <= 91 deg.
Classes: free (nothing on the point), via, pad (point inside a pad), tee (3 segments or more, or the point is on the middle of a third one)."""
import sys, math, pcbnew
from collections import defaultdict, Counter
def corners(path):
    b = pcbnew.LoadBoard(path); segs = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T]
    vias = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]; pads = [p for f in b.GetFootprints() for p in f.Pads()]
    ends = defaultdict(list); T = 2000
    key = lambda p: (round(p.x / T), round(p.y / T))
    for s in segs:
        if s.GetLength() < 1000: continue
        ends[(s.GetLayer(), s.GetNetCode(), key(s.GetStart()))].append((s, s.GetEnd()))
        ends[(s.GetLayer(), s.GetNetCode(), key(s.GetEnd()))].append((s, s.GetStart()))
    out = []
    for (la, net, k), l in ends.items():
        if len(l) < 2: continue
        P = pcbnew.VECTOR2I(k[0] * T, k[1] * T); a = []
        for s, o in l: a.append(math.degrees(math.atan2(o.y - P.y, o.x - P.x)))
        m = min(abs((a[i] - a[j] + 180) % 360 - 180) for i in range(len(a)) for j in range(i))
        if m > 91: continue
        if any(v.GetNetCode() == net and (v.GetPosition() - P).EuclideanNorm() < v.GetWidth(la) / 2 for v in vias): c = 'via'
        elif any(p.GetNetCode() == net and p.IsOnLayer(la) and p.HitTest(P) for p in pads): c = 'pad'
        elif len(l) > 2 or any(s.GetLayer() == la and s.GetNetCode() == net and s not in [x[0] for x in l] and s.HitTest(P) for s in segs): c = 'tee'
        else: c = 'free'
        out.append(dict(cls=c, angle=round(m), net=b.FindNet(net).GetNetname(), layer=b.GetLayerName(la), x=P.x / 1e6, y=P.y / 1e6, w=max(s.GetWidth() for s, _ in l) / 1e6, lmin=round(min(s.GetLength() for s, _ in l) / 1e6, 3)))
    done = {(round(o['x'], 1), round(o['y'], 1)) for o in out}; L = [s for s in segs if s.GetLength() >= 3e5]          # ends that overlap without sharing a point
    for i, s in enumerate(L):
        for u in L[i + 1:]:
            if u.GetNetCode() != s.GetNetCode() or u.GetLayer() != s.GetLayer(): continue
            for a, a2 in ((s.GetStart(), s.GetEnd()), (s.GetEnd(), s.GetStart())):
                for c, c2 in ((u.GetStart(), u.GetEnd()), (u.GetEnd(), u.GetStart())):
                    d = math.hypot(a.x - c.x, a.y - c.y)
                    if d <= T or d > (s.GetWidth() + u.GetWidth()) / 2 or (round(a.x / 1e6, 1), round(a.y / 1e6, 1)) in done: continue
                    m = abs((math.degrees(math.atan2(a2.y - a.y, a2.x - a.x) - math.atan2(c2.y - c.y, c2.x - c.x)) + 180) % 360 - 180)
                    if not 80 <= m <= 91: continue
                    la, net = s.GetLayer(), s.GetNetCode()
                    if any(v.GetNetCode() == net and any((v.GetPosition() - q).EuclideanNorm() < v.GetWidth(la) / 2 for q in (a, c)) for v in vias): k = 'via'
                    elif any(p.GetNetCode() == net and p.IsOnLayer(la) and (p.HitTest(a) or p.HitTest(c)) for p in pads): k = 'pad'
                    elif any(t is not s and t is not u and t.GetNetCode() == net and t.GetLayer() == la and (t.HitTest(a) or t.HitTest(c)) for t in segs): k = 'tee'
                    else: k = 'free'
                    out.append(dict(cls=k, angle=round(m), net=s.GetNetname(), layer=b.GetLayerName(la), x=a.x / 1e6, y=a.y / 1e6, w=s.GetWidth() / 1e6, lmin=0))
    return out, len(segs)
if __name__ == '__main__':
    for p in sys.argv[1:]:
        c, n = corners(p); print(p.split('/')[-1], n, 'segments', dict(Counter(x['cls'] for x in c)))
        print('   free:', dict(Counter(f"{x['angle']}deg" for x in c if x['cls'] == 'free')), dict(Counter(x['net'] for x in c if x['cls'] == 'free').most_common(12)))
        for x in c:
            if x['cls'] == 'free': print('     ', x['net'], x['layer'], round(x['x'], 2), round(x['y'], 2))
