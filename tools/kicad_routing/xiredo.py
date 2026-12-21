import sys; SRC,OUT=sys.argv[1],sys.argv[2]
exec(open('padd_lib.py').read())
N='Net-(U8-XI)'
L0=sum(M(t.GetLength()) for t in b.GetTracks() if t.GetNetname()==N and t.Type()==pcbnew.PCB_TRACE_T)
saved=[t for t in b.GetTracks() if t.GetNetname()==N]
print('before',round(L0,1),'mm', [(f.GetReference(),p.GetNumber(),round(M(p.GetPosition().x),2),round(M(p.GetPosition().y),2)) for f in b.GetFootprints() for p in f.Pads() if p.GetNetname()==N])
for t in saved: b.Remove(t)
ok=connect(N,(335,52,362,72),ws=(0.2,))
L1=sum(M(t.GetLength()) for t in b.GetTracks() if t.GetNetname()==N and t.Type()==pcbnew.PCB_TRACE_T)
nv=sum(1 for t in b.GetTracks() if t.GetNetname()==N and t.Type()==pcbnew.PCB_VIA_T)
print('after',ok,round(L1,1),'mm vias',nv)
if not ok or L1>=L0-1:
    for t in [t for t in b.GetTracks() if t.GetNetname()==N]: b.Remove(t)
    for t in saved: b.Add(t)
    print('kept original')
b.Save(OUT)
