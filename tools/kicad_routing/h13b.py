import sys, math; SRC,OUT=sys.argv[1],sys.argv[2]
exec(open('padd_lib_sl.py').read())
h=b.FindFootprintByReference('H13'); c=h.GetPosition(); R=20.5
z=pcbnew.ZONE(h); z.SetIsRuleArea(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowPads(False); z.SetDoNotAllowZoneFills(False); z.SetDoNotAllowFootprints(False)
z.SetLayer(pcbnew.B_Cu); z.SetZoneName('XB2 rear collar keepout (B.Cu, clamp screws press here)')
ol=z.Outline(); ol.NewOutline()
for k in range(72): ol.Append(int(c.x+FromMM(R)*math.cos(2*math.pi*k/72)), int(c.y+FromMM(R)*math.sin(2*math.pi*k/72)))
h.Add(z)
C=pcbnew.SHAPE_CIRCLE(c,FromMM(R)); aff={}
for t in list(b.GetTracks()):
    if t.IsOnLayer(pcbnew.B_Cu) and t.GetEffectiveShape(pcbnew.B_Cu).Collide(C,0):
        aff.setdefault(t.GetNetname(),0); aff[t.GetNetname()]+=1; b.Remove(t)
print('removed',aff)
W={'/VBUS':(0.6,0.5,0.4)}
x,y=M(c.x),M(c.y)
for n in sorted(aff):
    if n=='GND': continue
    print(' ',n,connect(n,(max(14.45,x-45),max(9.95,y-50),min(366.35,x+45),238.05),ws=W.get(n,(0.2,))))
b.Save(OUT)
