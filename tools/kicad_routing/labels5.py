import sys, pcbnew
from pcbnew import FromMM, ToMM as M, VECTOR2I as V
b=pcbnew.LoadBoard(sys.argv[1])
LBL={'SAS':'SAS','RCS':'RCS','GEAR':'GEAR','BRAKE':'BRAKE','LIGHT':'LIGHT','STAB_ASSIST':'STAB','PROGRADE':'PRO','RETROGRADE':'RETRO',
     'NORMAL':'NORM','ANTINORMAL':'ANTI-N','RADIAL_IN':'RAD IN','RADIAL_OUT':'RAD OUT','TARGET':'TGT','ANTI_TARGET':'ANTI-TGT',
     'MANEUVER':'MNV','ANTI_MANEUVER':'ANTI-MNV','ORBIT_SURFACE':'ORB/SURF','SEA_EARTH':'SEA/EARTH','CIBLE_ORBIT':'TGT/ORB'}

sws=[]
for f in b.GetFootprints():
    if f.GetReference().startswith('SW') and 'MX' in f.GetFPIDAsString(): f.Reference().SetLayer(pcbnew.F_Fab)
for f in b.GetFootprints():
    if f.GetReference().startswith('SW') and 'MX' in f.GetFPIDAsString():
        c=[p for p in f.Pads() if p.GetAttribute()==pcbnew.PAD_ATTRIB_NPTH and M(p.GetDrillSize().x)>3.5][0].GetPosition()
        net=[p.GetNetname().split('/')[-1] for p in f.Pads() if p.GetNetname() and p.GetNetname()!='GND'][0]
        sws.append((f,c,LBL.get(net,net)))
ctrl=sorted([s for s in sws if s[2].startswith('CTRL')],key=lambda s:s[1].x)
MAP={}
for i,s_ in enumerate(ctrl): MAP[s_[0].GetReference()]=(s_[2],f'AG{i+1}')
sws=[(f,c,MAP[f.GetReference()][1] if f.GetReference() in MAP else t) for f,c,t in sws]
print('CTRL mapping',[(k,v[0],v[1]) for k,v in sorted(MAP.items(),key=lambda kv:kv[1][1])])
keycaps=[pcbnew.BOX2I(V(c.x-FromMM(9.1),c.y-FromMM(9.1)),V(FromMM(18.2),FromMM(18.2))) for _,c,_ in sws]
ol=pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(ol,False)
obst=[]
for f in b.GetFootprints():
    for g in list(f.GraphicalItems())+[f.Reference()]:
        if g.GetLayer()==pcbnew.F_SilkS and (not hasattr(g,'IsVisible') or g.IsVisible()): obst.append(g.GetBoundingBox())
    for p in f.Pads():
        if p.IsOnLayer(pcbnew.F_Mask) or p.HasHole(): obst.append(p.GetBoundingBox())
for d in b.GetDrawings():
    if d.GetLayer()==pcbnew.F_SilkS: obst.append(d.GetBoundingBox())
def inflate(bb,mm): return pcbnew.BOX2I(V(bb.GetLeft()-FromMM(mm),bb.GetTop()-FromMM(mm)),V(bb.GetWidth()+FromMM(2*mm),bb.GetHeight()+FromMM(2*mm)))
WHY={}
def ok(bb,key=None):
    def no(r):
        if key: WHY.setdefault(key,[]).append(r)
        return False
    for p in ((bb.GetLeft(),bb.GetTop()),(bb.GetRight(),bb.GetTop()),(bb.GetLeft(),bb.GetBottom()),(bb.GetRight(),bb.GetBottom())):
        q=V(p[0],p[1])
        if not ol.Contains(q): return no('outside')
        for i in range(ol.OutlineCount()):
            if ol.COutline(i).SquaredDistance(q,True)**0.5<FromMM(0.6): return no('edge')
            for h in range(ol.HoleCount(i)):
                hb=ol.CHole(i,h).BBox()
                if hb.Intersects(inflate(bb,0.4)): return no('hole')
    if any(k.Intersects(bb) for k in keycaps): return no('keycap')
    if any(inflate(o,0.15).Intersects(bb) for o in obst): return no('silk/pad')
    return True
placed=[]; fail=[]
for f,c,txt in sorted(sws,key=lambda s:(M(s[1].y),M(s[1].x))):
    done=False
    ref=f.GetReference()
    cands=(('above',0,-10.4,0,0),('above+3',3.5,-10.4,0,0),('above-3',-3.5,-10.4,0,0),('above+5',5.5,-10.4,0,0),('left',-9.6,0,0,1),('right',9.6,0,0,-1),('right90',10.4,0,90,0),('left90',-10.4,0,90,0),('below',0,10.4,0,0))
    if ref in ('SW24','SW22','SW25','SW27','SW33'): cands=(('left90',-10.4,0,90,0),)+cands
    if ref in ('SW23','SW21','SW26','SW28','SW32'): cands=(('right90',10.4,0,90,0),)+cands
    for name,dx,dy,rot,just in cands:
        t=pcbnew.PCB_TEXT(b); t.SetText(txt); t.SetLayer(pcbnew.F_SilkS); t.SetTextSize(V(FromMM(1.2),FromMM(1.2))); t.SetTextThickness(FromMM(0.18))
        t.SetTextAngleDegrees(rot)
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_RIGHT if just==1 else (pcbnew.GR_TEXT_H_ALIGN_LEFT if just==-1 else pcbnew.GR_TEXT_H_ALIGN_CENTER))
        t.SetPosition(V(c.x+FromMM(dx),c.y+FromMM(dy)))
        bb=t.GetBoundingBox()
        if ok(bb,(f.GetReference(),name)):
            b.Add(t); obst.append(bb); placed.append((f.GetReference(),txt,name)); done=True; break
    if not done: fail.append((f.GetReference(),txt))
for p in placed: print(p)
print('failed',fail)
for r,_ in fail[:6]:
    print(r,{k[1]:v for k,v in WHY.items() if k[0]==r})
b.Save(sys.argv[2])
