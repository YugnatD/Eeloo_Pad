"""viajoin.py in out x,y net : replace a one-layer via junction by joining its tracks at the via centre."""
import sys; sys.path.insert(0,'.')
import pcbnew
from pcbnew import FromMM, ToMM as M, VECTOR2I as V
from clusters import clusters
b=pcbnew.LoadBoard(sys.argv[1]); x,y=[float(v) for v in sys.argv[3].split(',')]; N=sys.argv[4]
v=[t for t in b.GetTracks() if t.Type()==pcbnew.PCB_VIA_T and t.GetNetname()==N and abs(M(t.GetPosition().x)-x)<0.02 and abs(M(t.GetPosition().y)-y)<0.02][0]
c=v.GetPosition(); n0=len(clusters(b,N))
for L in (pcbnew.F_Cu,pcbnew.B_Cu):
    for t in b.GetTracks():
        if t.Type()==pcbnew.PCB_TRACE_T and t.GetNetname()==N and t.GetLayer()==L:
            if (t.GetStart()-c).EuclideanNorm()<FromMM(0.31): t.SetStart(c)
            if (t.GetEnd()-c).EuclideanNorm()<FromMM(0.31): t.SetEnd(c)
b.Remove(v); print('clusters',n0,len(clusters(b,N)))
b.Save(sys.argv[2])
