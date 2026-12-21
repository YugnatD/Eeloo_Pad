import sys; SRC,OUT=sys.argv[1],sys.argv[2]
exec(open('padd_lib_sl.py').read())
WS=tuple(float(x) for x in sys.argv[4].split(','))
N=sys.argv[3]
def pts(it):
    return [it.GetStart(),it.GetEnd()] if it.Type()==pcbnew.PCB_TRACE_T else [it.GetPosition()]
for _ in range(3):
    cl=sorted(clusters(b,N),key=len)
    if len(cl)<2: break
    big=cl[-1]; g=cl[0]
    best=None
    for a in g:
        for pa in pts(a):
            for c in big:
                for pc in pts(c):
                    d=(pa-pc).EuclideanNorm()
                    if best is None or d<best[0]: best=(d,pa,pc)
    d,pa,pc=best; print('group',desc(g)[:40],'nearest main point',round(M(pc.x),1),round(M(pc.y),1),'dist',round(M(d),1))
    m=10
    reg=(max(14.45,min(M(pa.x),M(pc.x))-m),max(9.95,min(M(pa.y),M(pc.y))-m),min(366.35,max(M(pa.x),M(pc.x))+m),min(238.05,max(M(pa.y),M(pc.y))+m))
    ok=False
    for w in WS:
        Rt=Router(b,reg,**RP).build(w=w); add_keepouts(Rt,b)
        ins=lambda it:(M(it.GetBoundingBox().GetRight())>reg[0]+0.5 and M(it.GetBoundingBox().GetLeft())<reg[2]-0.5 and M(it.GetBoundingBox().GetBottom())>reg[1]+0.5 and M(it.GetBoundingBox().GetTop())<reg[3]-0.5)
        rr,_=Rt.route_net(N,[g,[it for it in big if ins(it)]],w=w,via_cost=40,turn_cost=1.5)
        if rr and len(clusters(b,N))<len(cl): smooth(Rt,b,N,Rt.new_items); ok=True; break
        for t in Rt.new_items: b.Remove(t)
    print('  routed',ok,'w',w)
    if not ok: break
print('clusters',len(clusters(b,N)))
b.Save(OUT)
