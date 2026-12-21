import sys; SRC,OUT=sys.argv[1],sys.argv[2]
exec(open('padd_lib_sl.py').read())
N='+3.3V'
def region(g,m):
    xs=[];ys=[]
    for it in g:
        bb=it.GetBoundingBox(); xs+=[M(bb.GetLeft()),M(bb.GetRight())]; ys+=[M(bb.GetTop()),M(bb.GetBottom())]
    return (max(14.45,min(xs)-m),max(9.95,min(ys)-m),min(366.35,max(xs)+m),min(238.05,max(ys)+m))
tried=set()
while True:
    cl=sorted(clusters(b,N),key=len)
    if len(cl)<2: break
    cand=[g for g in cl[:-1] if desc(g) not in tried]
    if not cand: break
    g=cand[0]; ok=False
    for m in (10,25,45):
        reg=region(g,m)
        ins=lambda it:(M(it.GetBoundingBox().GetRight())>reg[0]+0.5 and M(it.GetBoundingBox().GetLeft())<reg[2]-0.5 and M(it.GetBoundingBox().GetBottom())>reg[1]+0.5 and M(it.GetBoundingBox().GetTop())<reg[3]-0.5)
        oth=[it for h in cl if h is not g for it in h if ins(it)]
        if not oth: continue
        for w in (0.3,0.25,0.2):
            Rt=Router(b,reg,**RP).build(w=w); add_keepouts(Rt,b)
            rr,_=Rt.route_net(N,[g,oth],w=w,via_cost=40,turn_cost=1.5)
            if rr and len(clusters(b,N))<len(cl): smooth(Rt,b,N,Rt.new_items); ok=True; break
            for t in Rt.new_items: b.Remove(t)
        if ok: break
    print(desc(g)[:50],'m',m,'ok',ok,flush=True)
    if not ok: tried.add(desc(g))
print('clusters',len(clusters(b,N)))
b.Save(OUT)
