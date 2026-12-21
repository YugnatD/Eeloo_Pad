"""gndislands.py board : GND connectivity from the fills stored in the file (no refill). Lists non-main groups."""
import sys, pcbnew
from pcbnew import FromMM, ToMM as M
b=pcbnew.LoadBoard(sys.argv[1])
nodes=[]   # (kind, layerset, shape-ish object, label)
isl=[]
for z in b.Zones():
    if z.GetNetname()!='GND': continue
    for L in (pcbnew.F_Cu,pcbnew.B_Cu):
        if not z.IsOnLayer(L): continue
        ps=z.GetFilledPolysList(L)
        for i in range(ps.OutlineCount()):
            one=pcbnew.SHAPE_POLY_SET(); one.AddOutline(ps.COutline(i))
            for h in range(ps.HoleCount(i)): one.AddHole(ps.CHole(i,h))
            isl.append((L,one))
items=[]
for t in b.GetTracks():
    if t.GetNetname()=='GND': items.append(('via' if t.Type()==pcbnew.PCB_VIA_T else 'trk',t))
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetNetname()=='GND': items.append(('pad',p))
N=len(isl)+len(items); par=list(range(N))
def fnd(a):
    while par[a]!=a: par[a]=par[par[a]]; a=par[a]
    return a
def uni(a,c): par[fnd(a)]=fnd(c)
def layers(it):
    return [L for L in (pcbnew.F_Cu,pcbnew.B_Cu) if it.IsOnLayer(L)]
for j,(k,it) in enumerate(items):
    for L in layers(it):
        sh=it.GetEffectiveShape(L)
        for i,(Li,one) in enumerate(isl):
            if Li==L and one.Collide(sh,0): uni(len(isl)+j,i)
for j,(k,it) in enumerate(items):
    for j2 in range(j+1,len(items)):
        it2=items[j2][1]
        for L in layers(it):
            if it2.IsOnLayer(L) and it.GetEffectiveShape(L).Collide(it2.GetEffectiveShape(L),0): uni(len(isl)+j,len(isl)+j2); break
groups={}
for n in range(N): groups.setdefault(fnd(n),[]).append(n)
big=max(groups.values(),key=len)
for g in groups.values():
    if g is big: continue
    desc=[]
    for n in g:
        if n<len(isl):
            L,one=isl[n]; bb=one.BBox(); desc.append('%s-island %.1fmm2 @(%.1f,%.1f)'%('F' if L==pcbnew.F_Cu else 'B',abs(one.Area())/1e12,M(bb.Centre().x),M(bb.Centre().y)))
        else:
            k,it=items[n-len(isl)]
            if k=='pad': desc.append('pad %s.%s'%(it.GetParentFootprint().GetReference(),it.GetNumber()))
            elif k=='via': desc.append('via @(%.2f,%.2f)'%(M(it.GetPosition().x),M(it.GetPosition().y)))
            else: desc.append('trk @(%.2f,%.2f)'%(M(it.GetStart().x),M(it.GetStart().y)))
    if any(not d.startswith(('F-island','B-island')) for d in desc) or len(desc)>1:
        print(len(g), desc[:8])
