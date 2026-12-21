import sys, math; SRC,OUT=sys.argv[1],sys.argv[2]
exec(open('padd_lib_sl.py').read())
N='Net-(LED13-DIN)'
js=b.FindFootprintByReference('JS2'); c=js.GetPosition()
saved=[]
for t in list(b.GetTracks()):
    if t.GetNetname()!=N: continue
    pts=[t.GetPosition()] if t.Type()==pcbnew.PCB_VIA_T else [t.GetStart(),t.GetEnd()]
    if any((p-c).EuclideanNorm()<FromMM(30) for p in pts) and all(FromMM(290)<p.x<FromMM(330) and FromMM(135)<p.y<FromMM(195) for p in pts): saved.append(t); b.Remove(t)
print('removed',len(saved))
cl=clusters(b,N); print('clusters',len(cl))
ring=pcbnew.SHAPE_POLY_SET(); o=pcbnew.SHAPE_LINE_CHAIN()
for k in range(72): o.Append(int(c.x+FromMM(22.0)*math.cos(2*math.pi*k/72)), int(c.y+FromMM(22.0)*math.sin(2*math.pi*k/72)))
o.SetClosed(True); ring.AddOutline(o)
ok=False
for reg in ((280,125,340,200),(270,110,350,215)):
    Rt=Router(b,reg,**RP).build(w=0.2); add_keepouts(Rt,b)
    for L in 'FB':
        for k in 'tv': Rt._add('__keepout__',L,k,Rt._draw_polyset(pcbnew.SHAPE_POLY_SET(ring)))
    for p in js.Pads():
        C=pcbnew.SHAPE_POLY_SET(); oo=pcbnew.SHAPE_LINE_CHAIN()
        for k in range(24): oo.Append(int(p.GetPosition().x+FromMM(3.6)*math.cos(2*math.pi*k/24)), int(p.GetPosition().y+FromMM(3.6)*math.sin(2*math.pi*k/24)))
        oo.SetClosed(True); C.AddOutline(oo)
        for L in 'FB':
            for k in 'tv': Rt._add('__keepout__',L,k,Rt._draw_polyset(C))
    rr,_=Rt.route_net(N,cl,w=0.2,via_cost=40,turn_cost=1.5)
    if rr: smooth(Rt,b,N,Rt.new_items); ok=True; break
    for t in Rt.new_items: b.Remove(t)
if not ok:
    for t in saved: b.Add(t)
tr=[t for t in b.GetTracks() if t.GetNetname()==N and t.Type()==pcbnew.PCB_TRACE_T]
print('ok',ok,'segments',len(tr),'length',round(sum(M(t.GetLength()) for t in tr),1))
b.Save(OUT)
