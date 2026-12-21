"""debris.py in out : remove zero-length segments, exact duplicates, and segments fully covered by a collinear same-net segment of >= width."""
import sys; sys.path.insert(0,'.')
import pcbnew
from pcbnew import FromMM, ToMM as M, VECTOR2I as V
from clusters import clusters
b=pcbnew.LoadBoard(sys.argv[1])
zl=dup=cov=0
for t in list(b.GetTracks()):
    if t.Type()==pcbnew.PCB_TRACE_T and t.GetLength()<FromMM(0.001): b.Remove(t); zl+=1
seen={}
for t in list(b.GetTracks()):
    if t.Type()!=pcbnew.PCB_TRACE_T: continue
    k=(t.GetNetname(),t.GetLayer())+tuple(sorted([(t.GetStart().x,t.GetStart().y),(t.GetEnd().x,t.GetEnd().y)]))
    if k in seen:
        o=seen[k]
        if o.GetWidth()>=t.GetWidth(): b.Remove(t)
        else: b.Remove(o); seen[k]=t
        dup+=1
    else: seen[k]=t
tr=[t for t in b.GetTracks() if t.Type()==pcbnew.PCB_TRACE_T]
tol=FromMM(0.002)
def on(p,a,c):
    ln=((c.x-a.x)**2+(c.y-a.y)**2)**0.5
    if ln==0: return False
    cr=abs((c.x-a.x)*(p.y-a.y)-(c.y-a.y)*(p.x-a.x))/ln
    return cr<=tol and min(a.x,c.x)-tol<=p.x<=max(a.x,c.x)+tol and min(a.y,c.y)-tol<=p.y<=max(a.y,c.y)+tol
from collections import defaultdict
by=defaultdict(list)
for t in tr: by[(t.GetNetname(),t.GetLayer())].append(t)
removed=set()
for k,lst in by.items():
    for t in lst:
        if t.m_Uuid.AsString() in removed: continue
        for o in lst:
            if o is t or o.m_Uuid.AsString() in removed or o.m_Uuid.AsString()==t.m_Uuid.AsString(): continue
            if o.GetWidth()>=t.GetWidth() and on(t.GetStart(),o.GetStart(),o.GetEnd()) and on(t.GetEnd(),o.GetStart(),o.GetEnd()):
                net=t.GetNetname(); n0=len(clusters(b,net)) if net!='GND' else 0
                b.Remove(t)
                if net!='GND' and len(clusters(b,net))>n0: b.Add(t); break
                removed.add(t.m_Uuid.AsString()); cov+=1; break
print('zero-length',zl,'duplicates',dup,'covered',cov)
# redundant GND via pair
vs=[t for t in b.GetTracks() if t.Type()==pcbnew.PCB_VIA_T and t.GetNetname()=='GND' and ((abs(M(t.GetPosition().x)-258.25)<0.02 and abs(M(t.GetPosition().y)-57.75)<0.02) or (abs(M(t.GetPosition().x)-258.65)<0.02 and abs(M(t.GetPosition().y)-57.35)<0.02))]
if len(vs)==2:
    att=lambda v:sum(1 for t in b.GetTracks() if t.Type()==pcbnew.PCB_TRACE_T and t.GetNetname()=='GND' and min((t.GetStart()-v.GetPosition()).EuclideanNorm(),(t.GetEnd()-v.GetPosition()).EuclideanNorm())<FromMM(0.31))
    vs.sort(key=att); print('via pair attachments',[att(v) for v in vs]); b.Remove(vs[0]); print('removed redundant via')
b.Save(sys.argv[2])
