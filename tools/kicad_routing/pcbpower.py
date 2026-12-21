import sys; sys.path.insert(0,'.')
import pcbnew
from pcbnew import FromMM, ToMM as M, VECTOR2I as V
from router import Router
from clusters import clusters, desc
from keepouts import add_keepouts
from smooth import smooth
from safetrim import safe_trim
b=pcbnew.LoadBoard('orig.kicad_pcb')
for r,v in (('R123','2.2k'),('R134','3.3k'),('R131','24.9k'),('D12','SMBJ20CA'),('C112','10uF 50V'),('C113','10uF 50V'),('C114','100nF 50V')):
    b.FindFootprintByReference(r).SetValue(v)
# C121
fp=pcbnew.FootprintLoad('/usr/share/kicad/footprints/Capacitor_SMD.pretty','CP_Elec_6.3x7.7')
fp.SetFPID(pcbnew.LIB_ID('Capacitor_SMD','CP_Elec_6.3x7.7'))
fp.SetReference('C121'); fp.SetValue('100uF 35V')
fp.SetPath(pcbnew.KIID_PATH('/44f07391-0363-4183-bcc1-97d859ce8e6a'))
fp.SetField('Description','12V input damping (electrolytic, ESR a few 100 mOhm, >=35V)')
b.Add(fp); fp.SetPosition(V(FromMM(352.0),FromMM(87.0)))
best=None
for rot in (0,180):
    fp.SetOrientationDegrees(rot)
    if not fp.IsFlipped(): fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    p1=[p for p in fp.Pads() if p.GetNumber()=='1'][0]
    d=min((p1.GetPosition()-q.GetPosition()).EuclideanNorm() for f in b.GetFootprints() if f.GetReference()!='C121' for q in f.Pads() if q.GetNetname()=='+12V')
    if best is None or d<best[0]: best=(d,rot)
fp.SetOrientationDegrees(best[1]); print('C121 rot',best[1],'layer',b.GetLayerName(fp.GetLayer()))
for p in fp.Pads(): p.SetNet(b.FindNet('+12V' if p.GetNumber()=='1' else 'GND'))
# R130 pad1 -> /VBUS
r130=b.FindFootprintByReference('R130'); p=[p for p in r130.Pads() if p.GetNumber()=='1'][0]
for t in list(b.GetTracks()):
    if t.GetNetname()=='/V5_DC':
        L=t.GetLayer() if t.Type()!=pcbnew.PCB_VIA_T else pcbnew.B_Cu
        if p.IsOnLayer(L) and p.GetEffectiveShape(L).Collide(t.GetEffectiveShape(L),0): b.Remove(t)
p.SetNet(b.FindNet('/VBUS'))
print('V5_DC safe_trim',safe_trim(b,{'/V5_DC'}),'clusters V5_DC',len(clusters(b,'/V5_DC')))
RP=dict(clr=0.2,margin=0.05,grid=0.1)
for net,w in (('/VBUS',0.3),('+12V',0.8),('/V5_DC',0.8)):
    cl=sorted(clusters(b,net),key=len)
    while len(cl)>1:
        g=cl[0]; ok=False
        for ww in (w,0.6,0.5,0.4,0.3):
            if ww>w: continue
            reg=(338,70,366.35,104)
            oth=[it for h in cl[1:] for it in h if M(it.GetBoundingBox().GetRight())>reg[0] and M(it.GetBoundingBox().GetLeft())<reg[2] and M(it.GetBoundingBox().GetBottom())>reg[1] and M(it.GetBoundingBox().GetTop())<reg[3]]
            R=Router(b,reg,**RP).build(w=ww); add_keepouts(R,b)
            r,_=R.route_net(net,[g,oth],w=ww,via_cost=30,turn_cost=1.5)
            if r and len(clusters(b,net))<len(cl): smooth(R,b,net,R.new_items); ok=True; print(' ',net,desc(g)[:30],'w',ww); break
            for t in R.new_items: b.Remove(t)
        if not ok: print('  FAIL',net,desc(g)[:40]); break
        cl=sorted(clusters(b,net),key=len)
print('clusters',[(n,len(clusters(b,n))) for n in ('/VBUS','+12V','/V5_DC','/BUCK_FB')])
b.Save('p1.kicad_pcb')
