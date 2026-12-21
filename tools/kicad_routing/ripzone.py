import sys; SRC,OUT=sys.argv[1],sys.argv[2]; NET=sys.argv[3]; X,Y,R=[float(v) for v in sys.argv[4].split(',')]
exec(open('padd_lib.py').read())
C=pcbnew.SHAPE_CIRCLE(V(FromMM(X),FromMM(Y)),FromMM(R))
n=0
for t in list(b.GetTracks()):
    if t.GetNetname()!=NET: continue
    if any(t.IsOnLayer(L) and t.GetEffectiveShape(L).Collide(C,0) for L in (pcbnew.F_Cu,pcbnew.B_Cu)): b.Remove(t); n+=1
print('removed',n)
w=float(sys.argv[5]) if len(sys.argv)>5 else 0.6
print(connect(NET,(max(14.45,X-30),max(9.95,Y-30),min(366.35,X+30),min(238.05,Y+30)),ws=(w,0.5,0.4)))
b.Save(OUT)
