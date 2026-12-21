import sys; SRC,OUT=sys.argv[1],sys.argv[2]
exec(open('padd_lib.py').read())
from safetrim import safe_trim
tp=b.FindFootprintByReference('TP5'); p=list(tp.Pads())[0]
for t in list(b.GetTracks()):
    if t.GetNetname()!='+3.3V': continue
    L=t.GetLayer() if t.Type()!=pcbnew.PCB_VIA_T else pcbnew.B_Cu
    if any(p.IsOnLayer(LL) and t.IsOnLayer(LL) and p.GetEffectiveShape(LL).Collide(t.GetEffectiveShape(LL),0) for LL in (pcbnew.F_Cu,pcbnew.B_Cu)): b.Remove(t)
print('trim',safe_trim(b,{'+3.3V'}))
j13=b.FindFootprintByReference('J13').GetPosition()
c23=b.FindFootprintByReference('C23').GetPosition()
best=None
for dx,dy in ((-14,6),(-12,12),(8,12),(-14,-4)):
    tgt=V(j13.x+FromMM(dx),j13.y+FromMM(dy))
    r=place(tp,tgt,5.0,sides=('B','F'),rots=(0,),netmap={'1':'+3.3V'})
    if r and (tp.GetPosition()-c23).EuclideanNorm()>FromMM(4): best=r; break
print('TP5',best)
print(connect('+3.3V',(270,75,335,130),ws=(0.3,0.25,0.2)))
b.Save(OUT)
