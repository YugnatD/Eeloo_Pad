"""widen.py in out NET target_w [min_len] : widen NET segments narrower than target where clearance (0.2) and edge (0.5) allow; tries target then intermediate widths."""
import sys; sys.path.insert(0,'.')
import pcbnew
from pcbnew import FromMM, ToMM as M, VECTOR2I as V
src,out,net,tw=sys.argv[1],sys.argv[2],sys.argv[3],float(sys.argv[4])
b=pcbnew.LoadBoard(src)
exec(open('vipfix.py').read().split("smd=[")[0].split("b=pcbnew.LoadBoard(src)")[1])
segs=[t for t in b.GetTracks() if t.Type()==pcbnew.PCB_TRACE_T and t.GetNetname()==net and M(t.GetWidth())<tw-1e-3]
done=0; gain=0.0
for t in segs:
    w0=M(t.GetWidth())
    for w in [tw]+[x for x in (0.5,0.45,0.4) if w0<x<tw]:
        sh=pcbnew.SHAPE_SEGMENT(t.GetStart(),t.GetEnd(),FromMM(w))
        # pads of the same net are fine; check other nets + edge
        if shape_ok(sh,t.GetLayer(),net,{t.m_Uuid.AsString()}) and seg_edge_ok(t.GetStart(),t.GetEnd(),w):
            gain+=M(t.GetLength())*(w-w0); t.SetWidth(FromMM(w)); done+=1; break
print('segments',len(segs),'widened',done)
b.Save(out)
