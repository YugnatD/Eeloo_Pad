#!/usr/bin/env python3
"""Panel openings (sections of the exported solids) against the parts of the current kicad_v2 boards."""
import json, pcbnew, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_walls import region, D
from shapely.geometry import Point, box
from shapely.ops import unary_union
mm=pcbnew.ToMM
def holes(z):
    r=unary_union([region(D[n]['z'][str(z)]) for n in ('FrontL','FrontR')]).buffer(1e-3)
    out=[]
    from shapely.geometry import Polygon
    for g in getattr(r,'geoms',[r]):
        for i in g.interiors: out.append(Polygon(i))
    return r,out
def at(hs,x,y):
    c=[h for h in hs if h.contains(Point(x,y))]
    return min(c,key=lambda h:h.area) if c else None
def B(b): return pcbnew.LoadBoard(f'/home/tanguy/Desktop/Eeloo_Pad/kicad_v2/{b}/{b}.kicad_pcb')
r1,h1=holes(-1.0); r2,h2=holes(-1.95)
n=0; worst=0; sz=set(); wp=0; ps=set()
for b in ('top','key'):
    for f in B(b).GetFootprints():
        if not f.GetReference().startswith('SW'): continue
        c=[p for p in f.Pads() if mm(p.GetDrillSize().x)>3.5]
        x,y=(mm(c[0].GetPosition().x),mm(c[0].GetPosition().y)) if c else (mm(f.GetPosition().x),mm(f.GetPosition().y))
        h=at(h1,x,y); q=at(h2,x,y); n+=1
        a=h.bounds; worst=max(worst,abs((a[0]+a[2])/2-x),abs((a[1]+a[3])/2-y)); sz.add((round(a[2]-a[0],2),round(a[3]-a[1],2)))
        a=q.bounds; ps.add((round(a[2]-a[0],2),round(a[3]-a[1],2)))
print('MX:',n,'holes, clip plane',sz,'max centre offset',round(worst,4),'pocket',ps)
def show(name,x,y,z):
    r,h=holes(z); g=at(h,x,y); a=g.bounds
    print(f"{name} z{z}: size {a[2]-a[0]:.2f} x {a[3]-a[1]:.2f} centre ({(a[0]+a[2])/2:.3f},{(a[1]+a[3])/2:.3f}) offset ({(a[0]+a[2])/2-x:.3f},{(a[1]+a[3])/2-y:.3f})"); return a
u=[f for f in B('main').GetFootprints() if f.GetReference()=='U10'][0]
hs=sorted([(mm(f.GetPosition().x),mm(f.GetPosition().y)) for f in B('main').GetFootprints() if f.GetReference() in('H1','H2','H3','H4')])
cx,cy=sum(p[0] for p in hs)/4+31.36,sum(p[1] for p in hs)/4+26.17; print('module centre from H1-H4',cx,cy, 'U10 origin + model offset',mm(u.GetPosition().x)+34.39+31.36, mm(u.GetPosition().y)-23.2+26.17)
show('screen opening',cx,cy,-1.0); show('screen pocket',cx,cy,-3.0)
rv=[f for f in B('thr').GetFootprints() if f.GetReference()=='RV1'][0]; x,y=mm(rv.GetPosition().x),mm(rv.GetPosition().y); show('slider slot',x,y,-1.0); show('slider slot',x,y,-3.0)
# display groups
g={}
for f in B('disp').GetFootprints():
    if f.GetReference().startswith('LED'):
        ps=[p.GetPosition() for p in f.Pads()]
        x=(min(p.x for p in ps)+max(p.x for p in ps))/2; y=(min(p.y for p in ps)+max(p.y for p in ps))/2; g[f.GetReference()]=(mm(x),mm(y))
print(len(g),'display modules')
for nme,(px,py) in {'WinTop':(175,64),'WinBL':(120,102),'WinBR':(236,101.7)}.items():
    r,h=holes(-1.0); a=at(h,px,py).bounds
    m=[v for v in g.values() if a[0]<v[0]<a[2] and a[1]<v[1]<a[3]]
    xs=[v[0] for v in m]; ys=[v[1] for v in m]
    print(nme,'window',[round(v,2) for v in a],'modules',len(m),'module body extent x %.2f..%.2f y %.2f..%.2f'%(min(xs)-12.6,max(xs)+12.6,min(ys)-10.55,max(ys)+10.55),'margins hidden L/R/T/B',[round(v,2) for v in (a[0]-(min(xs)-12.6),max(xs)+12.6-a[2],a[1]-(min(ys)-10.55),max(ys)+10.55-a[3])])
import glob
v1=pcbnew.LoadBoard('/home/tanguy/Desktop/Eeloo_Pad/Kicad/Eeloo_Pad.kicad_pcb')
for f in v1.GetFootprints():
    s=(f.GetFPIDAsString()+f.GetValue()).upper()
    if any(k in s for k in('XB2','JOYSTICK','R400','YUMO')): print('v1',f.GetReference(),f.GetValue(),f.GetFPIDAsString(),mm(f.GetPosition().x),mm(f.GetPosition().y),f.GetOrientationDegrees())
for nme,x,y in (('JS_L',67.0,158.45),('JS_R',295.8,158.45)):
    show(nme,x,y,-1.0); show(nme+' pocket',x,y,-3.0)
    for dx in(-16.25,16.25):
        for dy in(-16.25,16.25):
            r,h=holes(-1.0); q=at(h,x+dx,y+dy); a=q.bounds; print('   M2 %.2f dia, offset (%.3f,%.3f)'%(a[2]-a[0],(a[0]+a[2])/2-x-dx,(a[1]+a[3])/2-y-dy),end='')
    print()
show('XB2',270.5,207.0,-1.0)
