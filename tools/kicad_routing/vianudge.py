"""vianudge.py in out : push vias whose hole edge is < 0.15 mm from a same-net SMD pad (centre outside the pad)."""
import sys, math; sys.path.insert(0,'.')
import pcbnew
from pcbnew import FromMM, ToMM as M, VECTOR2I as V
from clusters import clusters
src,out=sys.argv[1],sys.argv[2]
b=pcbnew.LoadBoard(src)
exec(open('vipfix.py').read().split("smd=[")[0].split("b=pcbnew.LoadBoard(src)")[1])   # edge_ok, seg_edge_ok, shape_ok
TARGET=0.15+0.15   # hole radius + 0.15 mm web
smd=[(f,p) for f in b.GetFootprints() for p in f.Pads() if p.GetAttribute()==pcbnew.PAD_ATTRIB_SMD and min(M(p.GetSize().x),M(p.GetSize().y))<1.5]
def padpoly(p):
    L=pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
    ps=pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(ps,L,0,FromMM(0.005),pcbnew.ERROR_OUTSIDE); return ps
polys={id(p):padpoly(p) for f,p in smd}
def dist_to_pads(q, net):
    best=(1e9,None)
    for f,p in smd:
        if p.GetNetname()!=net: continue
        if (p.GetPosition()-q).EuclideanNorm()>FromMM(4): continue
        ps=polys[id(p)]
        d=0 if ps.Contains(q) else M(int(ps.SquaredDistance(q,True)**0.5))
        if d<best[0]: best=(d,p)
    return best
moved=0; fail=[]
for v in [t for t in b.GetTracks() if t.Type()==pcbnew.PCB_VIA_T]:
    net=v.GetNetname(); vp=v.GetPosition()
    d,p=dist_to_pads(vp,net)
    if p is None or d==0 or d>=TARGET-1e-3: continue
    att=[t for t in b.GetTracks() if t.Type()==pcbnew.PCB_TRACE_T and t.GetNetname()==net and min((t.GetStart()-vp).EuclideanNorm(),(t.GetEnd()-vp).EuclideanNorm())<FromMM(0.31)]
    ign={v.m_Uuid.AsString()}|{t.m_Uuid.AsString() for t in att}
    base=math.atan2(vp.y-p.GetPosition().y, vp.x-p.GetPosition().x)
    ok=None
    for extra in (0.02,0.06,0.1,0.15):
        for da in (0,20,-20,40,-40,60,-60,90,-90):
            a=base+math.radians(da); step=FromMM(TARGET-d+extra)
            q=V(int(vp.x+step*math.cos(a)),int(vp.y+step*math.sin(a)))
            dq,_=dist_to_pads(q,net)
            if dq<TARGET: continue
            c=pcbnew.SHAPE_CIRCLE(q,FromMM(0.3))
            if not edge_ok(q,0.3): continue
            if not (shape_ok(c,pcbnew.F_Cu,net,ign) and shape_ok(c,pcbnew.B_Cu,net,ign)): continue
            if any(t.Type()==pcbnew.PCB_VIA_T and t.m_Uuid.AsString()!=v.m_Uuid.AsString() and (t.GetPosition()-q).EuclideanNorm()<FromMM(0.85) for t in b.GetTracks()): continue
            good=True
            for t in att:
                o=t.GetEnd() if (t.GetStart()-vp).EuclideanNorm()<(t.GetEnd()-vp).EuclideanNorm() else t.GetStart()
                if not shape_ok(pcbnew.SHAPE_SEGMENT(o,q,t.GetWidth()),t.GetLayer(),net,ign) or not seg_edge_ok(o,q,M(t.GetWidth())): good=False; break
            if good: ok=q; break
        if ok: break
    ref='%s.%s'%(p.GetParentFootprint().GetReference(),p.GetNumber())
    if ok is None: fail.append((ref,net,round(d,3))); continue
    n0=len(clusters(b,net)) if net!='GND' else 0
    saved=[]
    for t in att:
        if (t.GetStart()-vp).EuclideanNorm()<(t.GetEnd()-vp).EuclideanNorm(): saved.append((t,'s',t.GetStart())); t.SetStart(ok)
        else: saved.append((t,'e',t.GetEnd())); t.SetEnd(ok)
    v.SetPosition(ok)
    if net!='GND' and len(clusters(b,net))>n0:
        v.SetPosition(vp)
        for t,k,o0 in saved: (t.SetStart if k=='s' else t.SetEnd)(o0)
        fail.append((ref,net,'connectivity')); continue
    moved+=1; print('  moved',ref,net,'d %.3f -> %.3f'%(d,dist_to_pads(ok,net)[0]))
print('moved',moved,'failed',len(fail)); [print('  FAIL',f) for f in fail]
b.Save(out)
