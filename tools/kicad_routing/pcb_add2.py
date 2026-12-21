import sys; SRC,OUT=sys.argv[1],sys.argv[2]
exec(open('padd_lib.py').read())
from safetrim import safe_trim
CM='/control_module/'
# ---- STAGE ----
getnet(CM+'STAGE_IN')
J=[p for p in b.FindFootprintByReference('J46').Pads() if p.GetNumber()=='2'][0]
R59=[p for p in b.FindFootprintByReference('R59').Pads() if p.GetNetname()==CM+'STAGE'][0]
box=pcbnew.SHAPE_RECT(V(FromMM(262),FromMM(214)),FromMM(40),FromMM(22))
for t in list(b.GetTracks()):
    if t.GetNetname()!=CM+'STAGE': continue
    L=t.GetLayer() if t.Type()!=pcbnew.PCB_VIA_T else pcbnew.F_Cu
    pts=[t.GetPosition()] if t.Type()==pcbnew.PCB_VIA_T else [t.GetStart(),t.GetEnd()]
    touch=any(t.IsOnLayer(LL) and pp.IsOnLayer(LL) and pp.GetEffectiveShape(LL).Collide(t.GetEffectiveShape(LL),0) for pp in (J,R59) for LL in (pcbnew.F_Cu,pcbnew.B_Cu))
    if touch or all(box.Collide(pcbnew.SHAPE_CIRCLE(p,1),0) for p in pts): b.Remove(t)
J.SetNet(b.FindNet(CM+'STAGE_IN')); R59.SetNet(b.FindNet(CM+'STAGE_IN'))
fr=new_fp('R','R153','R59'); print('R153',place(fr,V(R59.GetPosition().x,R59.GetPosition().y-FromMM(3)),6.0))
pads=sorted(fr.Pads(),key=lambda p:(p.GetPosition()-R59.GetPosition()).EuclideanNorm())
pads[0].SetNet(b.FindNet(CM+'STAGE_IN')); pads[1].SetNet(b.FindNet(CM+'STAGE'))
print('STAGE_IN',connect(CM+'STAGE_IN',(250,205,310,238.05)))
print('STAGE',connect(CM+'STAGE',(230,180,320,238.05)))
# ---- C122 ----
c=new_fp('C1206','C122','C119'); print('C122',place(c,b.FindFootprintByReference('C119').GetPosition(),8.0,netmap={'1':'/V5_DC','2':'GND'}))
print('V5_DC',connect('/V5_DC',(338,66,366.35,104),ws=(0.6,0.5,0.4)))
# ---- test points ----
def tp(ref,like,net,target,radius,reg,w=0.3):
    f=new_fp('TP',ref,like); r=place(f,target,radius,sides=('B','F'),rots=(0,),netmap={'1':net}); print(ref,r)
    print(' ',net,connect(net,reg,ws=(w,0.25,0.2)))
j13=b.FindFootprintByReference('J13').GetPosition()
tp('TP4','TP1',[p for p in b.FindFootprintByReference('J13').Pads() if p.GetNumber()=='26'][0].GetNetname(),V(j13.x,j13.y+FromMM(9)),9.0,(286,80,330,125),0.25)
tp('TP5','TP1','+3.3V',V(j13.x-FromMM(8),j13.y+FromMM(8)),9.0,(280,80,330,125),0.3)
d13=b.FindFootprintByReference('D13').GetPosition(); d12=b.FindFootprintByReference('D12').GetPosition()
tp('TP6','C119','/VBUS',V(d13.x,d13.y+FromMM(4)),8.0,(336,80,366.35,110),0.4)
tp('TP7','C119','+12V',V(d12.x,d12.y+FromMM(4)),8.0,(336,80,366.35,110),0.4)
b.Save(OUT)
