import sys, re, math; sys.path.insert(0,'.')
import pcbnew
from pcbnew import FromMM, ToMM as M, VECTOR2I as V
from router import Router
from clusters import clusters, desc
from keepouts import add_keepouts
from smooth import smooth
src,out=sys.argv[1],sys.argv[2]
b=pcbnew.LoadBoard(src)
# ---- symbol paths from the new schematics ----
paths={}; vals={}; fields={}
for fn in ('new/Eeloo_Pad.kicad_sch','new/control_module.kicad_sch','new/uC1.kicad_sch'):
    s=open(fn).read()
    for m in re.finditer(r'\n\t\(symbol\n\t\t\(lib_id "[^"]+"\)\n.*?\n\t\)(?=\n)',s,re.S):
        blk=m.group(0)
        ref=re.search(r'\(property "Reference" "([^"]+)"',blk).group(1)
        if ref.startswith('#'): continue
        su=re.search(r'\n\t\t\(uuid "([0-9a-f-]+)"\)',blk).group(1)
        for pm in re.finditer(r'\(path "([^"]+)"\n\t+\(reference "([^"]+)"\)',blk):
            p,r=pm.groups()
            parts=p.split('/')[2:]
            paths[r]='/'+'/'.join(parts+[su]) if parts else '/'+su
        vals[ref]=re.search(r'\(property "Value" "([^"]*)"',blk).group(1)
        fields[ref]={k:v for k,v in re.findall(r'\(property "([^"]+)" "([^"]*)"',blk) if k not in ('Reference','Value')}
sheetinfo={}
for f in b.GetFootprints(): sheetinfo[f.GetReference()]=(f.GetSheetname(),f.GetSheetfile())
LIBS={'R':('/usr/share/kicad/footprints/Resistor_SMD.pretty','Resistor_SMD','R_0603_1608Metric_Pad0.98x0.95mm_HandSolder'),
      'C':('/usr/share/kicad/footprints/Capacitor_SMD.pretty','Capacitor_SMD','C_0603_1608Metric_Pad1.08x0.95mm_HandSolder'),
      'C1206':('/usr/share/kicad/footprints/Capacitor_SMD.pretty','Capacitor_SMD','C_1206_3216Metric_Pad1.33x1.80mm_HandSolder'),
      'TP':('/usr/share/kicad/footprints/TestPoint.pretty','TestPoint','TestPoint_Pad_D1.5mm')}
ol=pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(ol,False)
def edge_ok(pt,r):
    if not ol.Contains(pt): return False
    for i in range(ol.OutlineCount()):
        for h in range(ol.HoleCount(i)):
            if ol.CHole(i,h).PointInside(pt) or ol.CHole(i,h).SquaredDistance(pt,True)**0.5<FromMM(0.5+r): return False
        if ol.COutline(i).SquaredDistance(pt,True)**0.5<FromMM(0.5+r): return False
    return True
def new_fp(kind,ref,like):
    path,nick,name=LIBS[kind]
    fp=pcbnew.FootprintLoad(path,name); fp.SetFPID(pcbnew.LIB_ID(nick,name))
    fp.SetReference(ref); fp.SetValue(vals[ref]); fp.SetPath(pcbnew.KIID_PATH(paths[ref]))
    sn,sf=sheetinfo[like]; fp.SetSheetname(sn); fp.SetSheetfile(sf)
    for k,v in fields[ref].items():
        if k in ('Footprint','Datasheet'): continue
        fp.SetField(k,v); fl=fp.GetField(k)
        if fl: fl.SetVisible(False); fl.SetLayer(pcbnew.F_Fab)
    b.Add(fp); return fp
def place(fp,target,radius,sides=('F','B'),rots=(0,90,180,270),netmap=None):
    best=None
    near=[f for f in b.GetFootprints() if f.GetReference()!=fp.GetReference() and (f.GetPosition()-target).EuclideanNorm()<FromMM(radius+12)]
    for f in near: f.BuildCourtyardCaches()
    trk=[t for t in b.GetTracks() if (t.GetPosition()-target).EuclideanNorm()<FromMM(radius+15) or (t.Type()==pcbnew.PCB_TRACE_T and min((t.GetStart()-target).EuclideanNorm(),(t.GetEnd()-target).EuclideanNorm())<FromMM(radius+15))]
    flipped=False
    for side in sides:
        if (side=='B')!=fp.IsFlipped(): fp.Flip(fp.GetPosition(),pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        L=pcbnew.F_Cu if side=='F' else pcbnew.B_Cu; CY=pcbnew.F_CrtYd if side=='F' else pcbnew.B_CrtYd
        step=0.25; n=int(radius/step)
        for i in range(-n,n+1):
            for j in range(-n,n+1):
                d=math.hypot(i*step,j*step)
                if d>radius or (best and d+ (0.5 if side=='B' else 0)>=best[0]): continue
                q=V(target.x+FromMM(i*step),target.y+FromMM(j*step))
                for rot in rots:
                    fp.SetPosition(q); fp.SetOrientationDegrees(rot); fp.BuildCourtyardCaches()
                    cy=fp.GetCourtyard(CY)
                    bb=cy.BBox()
                    if not all(edge_ok(V(px,py),0) for px,py in ((bb.GetLeft(),bb.GetTop()),(bb.GetRight(),bb.GetTop()),(bb.GetLeft(),bb.GetBottom()),(bb.GetRight(),bb.GetBottom()))): continue
                    bad=False
                    for f in near:
                        oc=f.GetCourtyard(CY)
                        if oc.OutlineCount() and oc.Collide(cy,0): bad=True; break
                        if any(p.HasHole() and cy.Collide(p.GetEffectiveHoleShape(),0) for p in f.Pads()): bad=True; break
                        if any(p.IsOnLayer(L) and any(p.GetEffectiveShape(L).Collide(pp.GetEffectiveShape(L),FromMM(0.25)) for pp in fp.Pads()) for p in f.Pads()): bad=True; break
                    if bad: continue
                    for pp in fp.Pads():
                        net=netmap.get(pp.GetNumber()) if netmap else None
                        sh=pp.GetEffectiveShape(L)
                        if any(t.IsOnLayer(L) and t.GetNetname()!=net and t.GetEffectiveShape(L).Collide(sh,FromMM(0.22)) for t in trk): bad=True; break
                        if not all(edge_ok(V(c.x,c.y),0.4) for c in (pp.GetPosition(),)): bad=True; break
                    if bad: continue
                    best=(d+(0.5 if side=='B' else 0),side,rot,q)
    if not best: return False
    _,side,rot,q=best
    if (side=='B')!=fp.IsFlipped(): fp.Flip(fp.GetPosition(),pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    fp.SetPosition(q); fp.SetOrientationDegrees(rot)
    if netmap:
        for pp in fp.Pads():
            if pp.GetNumber() in netmap: pp.SetNet(b.FindNet(netmap[pp.GetNumber()]))
    return (side,rot,round(M(q.x),2),round(M(q.y),2))
def getnet(name):
    n=b.FindNet(name)
    if n is None: n=pcbnew.NETINFO_ITEM(b,name); b.Add(n)
    return n
RP=dict(clr=0.2,margin=0.05,grid=0.1)
def connect(net,reg,ws=(0.2,)):
    while True:
        cl=sorted(clusters(b,net),key=len)
        if len(cl)<2: return True
        g=cl[0]; ok=False
        for w in ws:
            Rt=Router(b,reg,**RP).build(w=w); add_keepouts(Rt,b)
            rr,_=Rt.route_net(net,cl,w=w,via_cost=40,turn_cost=1.5)
            if rr: smooth(Rt,b,net,Rt.new_items); ok=True; break
            for t in Rt.new_items: b.Remove(t)
        if not ok: print('   FAIL route',net,[desc(c)[:30] for c in cl]); return False
log=[]
CM='/control_module/'
chans=[('J4','2','JOY_G_AXIS_X','R135','C123','R136'),('J5','2','JOY_G_AXIS_Y','R137','C124','R138'),('J6','2','JOY_G_AXIS_R','R139','C125','R140'),
       ('J8','2','JOY_D_AXIS_X','R141','C126','R142'),('J9','2','JOY_D_AXIS_Y','R143','C127','R144'),('J10','2','JOY_D_AXIS_R','R145','C128','R146'),
       ('J11','2','THROTTLE','R147','C129','R148'),('J14','2','EXT1','R149','C130','R150'),
       ('J3','1','JOY_BTN_G','R151',None,None),('J7','1','JOY_BTN_D','R152',None,None)]
for J,pn,N,Rs,Cf,Rp in chans:
    net=CM+N; netin=CM+N+'_IN'; getnet(netin)
    P=[p for p in b.FindFootprintByReference(J).Pads() if p.GetNumber()==pn][0]
    for t in list(b.GetTracks()):
        if t.GetNetname()!=net: continue
        L=t.GetLayer() if t.Type()!=pcbnew.PCB_VIA_T else pcbnew.F_Cu
        if any(P.IsOnLayer(LL) and P.GetEffectiveShape(LL).Collide(t.GetEffectiveShape(LL),0) for LL in (pcbnew.F_Cu,pcbnew.B_Cu) if t.IsOnLayer(LL)): b.Remove(t)
    P.SetNet(b.FindNet(netin))
    tgt=V(P.GetPosition().x,P.GetPosition().y-FromMM(5.5))
    fr=new_fp('R',Rs,'R59')
    # pad nearest the connector -> _IN
    r1=place(fr,tgt,5.0,netmap=None)
    pads=sorted(fr.Pads(),key=lambda p:(p.GetPosition()-P.GetPosition()).EuclideanNorm())
    pads[0].SetNet(b.FindNet(netin)); pads[1].SetNet(b.FindNet(net))
    res=[(Rs,r1)]
    if Cf:
        c=new_fp('C',Cf,'R59'); r2=place(c,pads[1].GetPosition(),4.0,netmap={'1':net,'2':'GND'}); res.append((Cf,r2))
        rp=new_fp('R',Rp,'R59'); r3=place(rp,pads[1].GetPosition(),5.0,netmap={'1':net,'2':'GND'}); res.append((Rp,r3))
    x,y=M(P.GetPosition().x),M(P.GetPosition().y)
    reg=(max(14.45,x-25),max(9.95,y-35),min(366.35,x+25),min(238.05,y+6))
    ok1=connect(netin,reg); ok2=connect(net,(max(14.45,x-40),max(9.95,y-45),min(366.35,x+40),238.05))
    log.append((N,res,ok1,ok2)); print(N,res,ok1,ok2,flush=True)
b.Save(out)
