import sys, math, pcbnew
from pcbnew import ToMM as M
from collections import defaultdict
b=pcbnew.LoadBoard(sys.argv[1]); thr=float(sys.argv[2]) if len(sys.argv)>2 else 90
ends=defaultdict(list)
for t in b.GetTracks():
    if t.Type()!=pcbnew.PCB_TRACE_T or t.GetLength()==0: continue
    for p,o in ((t.GetStart(),t.GetEnd()),(t.GetEnd(),t.GetStart())):
        ends[(t.GetNetname(),t.GetLayer(),p.x,p.y)].append((o.x-p.x,o.y-p.y))
pads=[(p,p.GetLayerSet()) for f in b.GetFootprints() for p in f.Pads()]
def inpad(net,L,x,y):
    q=pcbnew.VECTOR2I(int(x),int(y))
    return any(p.GetNetname()==net and p.IsOnLayer(L) and p.HitTest(q) for p,_ in pads)
bad=[]
for k,v in ends.items():
    for i in range(len(v)):
        for j in range(i+1,len(v)):
            a,c=v[i],v[j]; na=math.hypot(*a); nc=math.hypot(*c)
            ang=math.degrees(math.acos(max(-1,min(1,(a[0]*c[0]+a[1]*c[1])/(na*nc)))))
            if ang<thr-0.5 and not inpad(k[0],k[1],k[2],k[3]): bad.append((round(ang),k[0].split('/')[-1],round(M(k[2]),2),round(M(k[3]),2)))
print(len(bad)); [print(' ',x) for x in sorted(bad)[:int(sys.argv[3]) if len(sys.argv)>3 else 0]]
