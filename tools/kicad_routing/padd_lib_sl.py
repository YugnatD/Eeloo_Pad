import sys, re, math; sys.path.insert(0,'.')
import pcbnew
from pcbnew import FromMM, ToMM as M, VECTOR2I as V
from router import Router
from clusters import clusters, desc
from keepouts import add_keepouts
from smooth import smooth
b=pcbnew.LoadBoard(SRC)
# ---- symbol paths from the new schematics ----
paths={}; vals={}; fields={}
for fn in ('control_module.kicad_sch',):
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
      'RV':('lib','Eeloo_Pad','Slider_60mm_ALPS-RS60112_Bourns-PTA6043'),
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
