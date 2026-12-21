import sys; SRC,OUT=sys.argv[1],sys.argv[2]
exec(open('padd_lib_sl.py').read())
# TP6: move away (>=1.2 mm copper gap) from J45 pad 3
tp=b.FindFootprintByReference('TP6'); p=list(tp.Pads())[0]
for t in list(b.GetTracks()):
    if t.GetNetname()=='/VBUS' and any(t.IsOnLayer(L) and p.IsOnLayer(L) and p.GetEffectiveShape(L).Collide(t.GetEffectiveShape(L),0) for L in (pcbnew.F_Cu,pcbnew.B_Cu)): b.Remove(t)
j3=[q for q in b.FindFootprintByReference('J45').Pads() if q.GetNumber()=='3'][0]
ok=None
for tgt in ((350.5,98.5),(354.6,95.5),(349.5,101.5),(346.5,98.5)):
    r=place(tp,V(FromMM(tgt[0]),FromMM(tgt[1])),3.0,sides=('B',),rots=(0,),netmap={'1':'/VBUS'})
    if r and not j3.GetEffectiveShape(pcbnew.B_Cu).Collide(p.GetEffectiveShape(pcbnew.B_Cu),FromMM(1.2)): ok=r; break
print('TP6',ok)
print(' VBUS',connect('/VBUS',(336,85,366.35,112),ws=(0.4,0.3)))
# JOY_G_AXIS_X filtered net: keep it away from J5/J6 pins
N='/control_module/JOY_G_AXIS_X'
pins=[q for r in ('J5','J6') for q in b.FindFootprintByReference(r).Pads()]
for t in list(b.GetTracks()):
    if t.GetNetname()==N and any(t.IsOnLayer(L) and q.IsOnLayer(L) and q.GetEffectiveShape(L).Collide(t.GetEffectiveShape(L),FromMM(1.0)) for q in pins for L in (pcbnew.F_Cu,pcbnew.B_Cu)): b.Remove(t)
cl=clusters(b,N); print('JOY_G_AXIS_X clusters',len(cl))
if len(cl)>1:
    reg=(30,205,110,238.05)
    for w in (0.2,):
        Rt=Router(b,reg,**RP).build(w=w); add_keepouts(Rt,b)
        for q in pins:
            ps=pcbnew.SHAPE_POLY_SET(); q.TransformShapeToPolygon(ps,pcbnew.F_Cu,FromMM(1.2),FromMM(0.01),pcbnew.ERROR_OUTSIDE)
            for L in 'FB':
                for k in 'tv': Rt._add('__keepout__',L,k,Rt._draw_polyset(pcbnew.SHAPE_POLY_SET(ps)))
        rr,_=Rt.route_net(N,cl,w=w,via_cost=40,turn_cost=1.5)
        if rr: smooth(Rt,b,N,Rt.new_items)
        else:
            for t in Rt.new_items: b.Remove(t)
        print(' JOY_G_AXIS_X routed',rr)
b.Save(OUT)
