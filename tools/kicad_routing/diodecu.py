import sys, math
import pcbnew
from pcbnew import FromMM, ToMM as M, VECTOR2I as V
b=pcbnew.LoadBoard(sys.argv[1])
added=0
for ref in ('D11','D13'):
    f=b.FindFootprintByReference(ref); pads=list(f.Pads()); a,c=pads[0],pads[1]
    for p,o in ((a,c),(c,a)):
        d=p.GetPosition()-o.GetPosition(); n=math.hypot(d.x,d.y); ux,uy=d.x/n,d.y/n; vx,vy=-uy,ux
        cx,cy=p.GetPosition().x,p.GetPosition().y
        # rectangle: from pad centre - 0.8 mm back towards the body to 3.5 mm outward, +-2.4 mm across
        pts=[(-0.8,-2.4),(3.5,-2.4),(3.5,2.4),(-0.8,2.4)]
        for L in (pcbnew.F_Cu,pcbnew.B_Cu) if f.GetLayer()==pcbnew.F_Cu else (pcbnew.B_Cu,):
            if L==pcbnew.B_Cu and f.GetLayer()==pcbnew.F_Cu: continue   # F only (pads are F)
            z=pcbnew.ZONE(b); z.SetLayer(L); z.SetNet(p.GetNet()); z.SetAssignedPriority(2)
            z.SetZoneName(f'{ref}.{p.GetNumber()} heat spreader')
            ol=z.Outline(); ol.NewOutline()
            for s,t in pts: ol.Append(int(cx+FromMM(s)*ux+FromMM(t)*vx), int(cy+FromMM(s)*uy+FromMM(t)*vy))
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL); z.SetLocalClearance(FromMM(0.2)); z.SetMinThickness(FromMM(0.25))
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
            b.Add(z); added+=1
# buck: solid connections
for ref,pn in (('U12','9'),('C112','2'),('C113','2'),('C121','2'),('C117','2'),('C118','2'),('C119','2'),('C122','2')):
    f=b.FindFootprintByReference(ref)
    for p in f.Pads():
        if p.GetNumber()==pn and p.GetNetname()=='GND': p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
print('zones',added)
b.Save(sys.argv[2])
