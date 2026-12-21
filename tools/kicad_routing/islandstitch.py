"""islandstitch.py in out : for every GND group not connected to the main group (stored fills), add a via where
one of its islands overlaps a main-group fill on the other layer."""
import sys, math; sys.path.insert(0,'.')
import pcbnew
from pcbnew import FromMM, ToMM as M, VECTOR2I as V
from viaspot import free
src,out=sys.argv[1],sys.argv[2]
b=pcbnew.LoadBoard(src)
exec(open('gndislands.py').read().split("groups={}")[0].split("b=pcbnew.LoadBoard(sys.argv[1])")[1])
groups={}
for n in range(N): groups.setdefault(fnd(n),[]).append(n)
big=max(groups.values(),key=len); bigset=set(big)
main={L:[isl[n][1] for n in big if n<len(isl) and isl[n][0]==L] for L in (pcbnew.F_Cu,pcbnew.B_Cu)}
g=b.FindNet('GND'); added=0
for grp in groups.values():
    if grp is big: continue
    if not any(n>=len(isl) for n in grp): continue   # bare island (will be removed by fill)
    done=False
    for n in grp:
        if n>=len(isl) or done: continue
        L,one=isl[n]; other=pcbnew.B_Cu if L==pcbnew.F_Cu else pcbnew.F_Cu
        bb=one.BBox(); y=bb.GetTop()
        while y<bb.GetBottom() and not done:
            x=bb.GetLeft()
            while x<bb.GetRight() and not done:
                q=V(int(x),int(y))
                ring=[V(int(q.x+FromMM(0.4)*math.cos(k*math.pi/4)),int(q.y+FromMM(0.4)*math.sin(k*math.pi/4))) for k in range(8)]+[q]
                if all(one.Contains(p) for p in ring) and any(all(m.Contains(p) for p in ring) for m in main[other]) and free(b,'GND',M(q.x),M(q.y),r=0.3,clr=0.2):
                    v=pcbnew.PCB_VIA(b); v.SetPosition(q); v.SetWidth(FromMM(0.6)); v.SetDrill(FromMM(0.3)); v.SetNet(g); b.Add(v)
                    print('stitch via at (%.2f,%.2f) for group of %d'%(M(q.x),M(q.y),len(grp))); added+=1; done=True
                x+=FromMM(0.25)
            y+=FromMM(0.25)
    if not done: print('no spot for group', len(grp))
print('added',added); b.Save(out)
