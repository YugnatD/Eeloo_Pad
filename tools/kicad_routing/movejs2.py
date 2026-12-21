import sys; SRC,OUT=sys.argv[1],sys.argv[2]; DX=float(sys.argv[3]); DY=float(sys.argv[4])
exec(open('padd_lib_sl.py').read())
from safetrim import safe_trim
js=b.FindFootprintByReference('JS1'); rv=b.FindFootprintByReference('RV1')
aff=set()
def touches(t,f):
    return any(t.IsOnLayer(L) and p.IsOnLayer(L) and p.GetEffectiveShape(L).Collide(t.GetEffectiveShape(L),0) for p in f.Pads() for L in (pcbnew.F_Cu,pcbnew.B_Cu))
for t in list(b.GetTracks()):
    if t.GetNetname()!='GND' and (touches(t,rv) or touches(t,js)): aff.add(t.GetNetname()); b.Remove(t)
for f in (js,rv): f.SetPosition(V(f.GetPosition().x+FromMM(DX),f.GetPosition().y+FromMM(DY)))
ol=pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(ol,False)
cut=[g for g in js.GraphicalItems() if g.GetLayer()==pcbnew.Edge_Cuts]
xs=[];ys=[]
for g in cut:
    r=g.GetBoundingBox(); xs+=[r.GetLeft(),r.GetRight()]; ys+=[r.GetTop(),r.GetBottom()]
box=pcbnew.SHAPE_RECT(V(min(xs)-FromMM(0.9),min(ys)-FromMM(0.9)),max(xs)-min(xs)+FromMM(1.8),max(ys)-min(ys)+FromMM(1.8))
for t in list(b.GetTracks()):
    if t.GetNetname()=='GND' and t.Type()==pcbnew.PCB_VIA_T:
        if box.Collide(t.GetEffectiveShape(pcbnew.F_Cu),0): b.Remove(t)
        continue
    hit=any(t.IsOnLayer(L) and t.GetEffectiveShape(L).Collide(box,0) for L in (pcbnew.F_Cu,pcbnew.B_Cu))
    for f in (js,rv):
        if any(t.IsOnLayer(L) and p.IsOnLayer(L) and p.GetNetname()!=t.GetNetname() and p.GetEffectiveShape(L).Collide(t.GetEffectiveShape(L),FromMM(0.2)) for p in f.Pads() for L in (pcbnew.F_Cu,pcbnew.B_Cu)): hit=True
    if hit: aff.add(t.GetNetname()); b.Remove(t)
aff.discard('GND'); print('affected',sorted(aff))
print('trim',safe_trim(b,aff))
W={'+3.3V':(0.3,0.25),'/VBUS':(0.6,0.5,0.4)}
for n in sorted(aff):
    print(n,connect(n,(14.45,95,170,238.05),ws=W.get(n,(0.25,0.2))))
b.Save(OUT)
