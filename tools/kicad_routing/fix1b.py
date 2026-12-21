import sys, re, math; SRC,OUT=sys.argv[1],sys.argv[2]
exec(open('padd_lib_sl.py').read())
# 1) field sync from both schematics
F={};VAL={}
for fn in ('control_module.kicad_sch','Eeloo_Pad.kicad_sch'):
    s=open(fn).read()
    for m in re.finditer(r'\n\t\(symbol\n\t\t\(lib_id "[^"]+"\)\n.*?\n\t\)(?=\n)',s,re.S):
        blk=m.group(0); ref=re.search(r'\(property "Reference" "([^"]+)"',blk).group(1)
        if ref.startswith('#'): continue
        VAL[ref]=re.search(r'\(property "Value" "([^"]*)"',blk).group(1)
        F[ref]={k:v for k,v in re.findall(r'\(property "([^"]+)" "([^"]*)"',blk) if k not in ('Reference','Value','Footprint','Datasheet')}
n=0
for ref in ['R%d'%i for i in range(135,154)]+['C%d'%i for i in range(123,131)]+['J45','J46','D10']:
    f=b.FindFootprintByReference(ref)
    if f.GetValue()!=VAL[ref]: f.SetValue(VAL[ref]); n+=1
    for k,v in F[ref].items():
        cur=f.GetField(k)
        if cur is None or cur.GetText()!=v:
            f.SetField(k,v); fl=f.GetField(k); n+=1
            if cur is None and fl: fl.SetVisible(False); fl.SetLayer(pcbnew.B_Fab if f.IsFlipped() else pcbnew.F_Fab)
print('fields updated',n)
# 2) nudge GND vias near MX NPTH pegs
holes=[(p.GetPosition(),p.GetDrillSize().x) for ff in b.GetFootprints() for p in ff.Pads() if p.GetAttribute()==pcbnew.PAD_ATTRIB_NPTH]
for x,y in ((20.0,25.5),(118.0,26.5)):
    v=[t for t in b.GetTracks() if t.Type()==pcbnew.PCB_VIA_T and abs(M(t.GetPosition().x)-x)<0.02 and abs(M(t.GetPosition().y)-y)<0.02][0]
    q,d=min(holes,key=lambda h:(h[0]-v.GetPosition()).EuclideanNorm())
    vec=v.GetPosition()-q; L=math.hypot(vec.x,vec.y); need=FromMM(0.3)+d/2+FromMM(0.6)   # hole edge to hole edge 0.6 mm
    if L<need:
        k=need/L; v.SetPosition(V(int(q.x+vec.x*k),int(q.y+vec.y*k))); print('via moved to',round(M(v.GetPosition().x),3),round(M(v.GetPosition().y),3))
# 3) keepouts around JS M2 holes + rip tracks inside
aff=set(); HIT={}
for r in ('JS1','JS2'):
    for p in b.FindFootprintByReference(r).Pads():
        c=p.GetPosition()
        z=pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowPads(False); z.SetDoNotAllowZoneFills(False); z.SetDoNotAllowFootprints(False)
        ls=pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu); z.SetLayerSet(ls); z.SetZoneName(f'{r} M2 screw keepout')
        ol=z.Outline(); ol.NewOutline()
        for k in range(36): ol.Append(int(c.x+FromMM(2.5)*math.cos(2*math.pi*k/36)), int(c.y+FromMM(2.5)*math.sin(2*math.pi*k/36)))
        b.Add(z)
        C=pcbnew.SHAPE_CIRCLE(c,FromMM(2.5))
        for t in list(b.GetTracks()):
            if t.GetNetname()=='GND' and t.Type()==pcbnew.PCB_VIA_T and t.GetEffectiveShape(pcbnew.F_Cu).Collide(C,0): b.Remove(t); continue
            if t.GetNetname()!='GND' and any(t.IsOnLayer(LL) and t.GetEffectiveShape(LL).Collide(C,0) for LL in (pcbnew.F_Cu,pcbnew.B_Cu)): aff.add(t.GetNetname()); HIT.setdefault(t.GetNetname(),[]).append(c); b.Remove(t)
print('M2 keepout affected nets',sorted(aff))
from safetrim import safe_trim
W={'/USB1_DP':0.2,'+3.3V':0.3}
for net in sorted(aff):
    # local reconnect: region = bbox of the cut ends around the holes (cluster items within 12 mm of any M2 hole)
    cl=clusters(b,net)
    if len(cl)<2: print(' ',net,'ok'); continue
    xs=[M(h.x) for h in HIT[net]]; ys=[M(h.y) for h in HIT[net]]
    reg=(max(14.45,min(xs)-20),max(9.95,min(ys)-20),min(366.35,max(xs)+20),min(238.05,max(ys)+20))
    print(' ',net,connect(net,reg,ws=(W.get(net,0.2),0.2)))
b.Save(OUT)
