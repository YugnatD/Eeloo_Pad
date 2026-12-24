#!/usr/bin/env python3
"""Can the TOP board be tilted in under the two io brackets?  Configuration-space search over (y, depth, angle) in the section view
(kicad y, depth = -Z), convex polygons, separating axes.  One rigid motion must clear every x band at once.
usage: check_top_tilt.py [gap to the case in mm]"""
import math, sys, collections
import numpy as np, pcbnew
mm=pcbnew.ToMM
gap=float(sys.argv[1]) if len(sys.argv)>1 else 0.3
Y0,Y1,LOBE,t,Z0=18.5,52.0,73.0,1.6,8.4                        # board edges (kicad y), thickness, depth of the F face just behind the MX pin tips (8.3)
bx=lambda a,b,c,d:[(a,b),(c,b),(c,d),(a,d)]
arm=[[(16.5,43),(42.5,43),(42.5,35),(17.5,10),(16.5,9)]]
wall=[bx(5,-5,17,70)]
boss=[[(17,53),(24.5,53),(24.5,41),(17,33.5)]]; pad=[[(17,37),(23,37),(23,23),(17,17)],bx(23,23,26,37)]
pinpad=[[(17,12.7),(18.2,13.9),(18.2,18.1),(17,18.1)],[(17,41.7),(18.2,42.9),(18.2,47.1),(17,47.1)]]   # pins at z -16 and -45, x 224.3-234.3
ribV=[bx(52.5,4,120,11)]; ribH=[bx(79.6,4,81.4,11)]
FLOOR=8.3
b=pcbnew.LoadBoard('/home/tanguy/Desktop/Eeloo_Pad/kicad_v2/top/top.kicad_pcb')
def prof(x0,x1,ymax=Y1):
    p=[bx(Y0,0,ymax,t)]; names=[]
    for f in b.GetFootprints():
        r=f.GetReference()
        if not f.IsFlipped() or r[0]=='H': continue
        c=f.GetCourtyard(f.GetLayer()); q=c.BBox() if c.OutlineCount() else f.GetBoundingBox(False)
        if mm(q.GetRight())<x0 or mm(q.GetLeft())>x1: continue
        h=9.2 if r=='J23' else 2.0; names.append(r); p.append(bx(mm(q.GetTop())+.25,t,mm(q.GetBottom())-.25,t+h))
    print('band x %.0f-%.0f: B-side parts %s'%(x0,x1,names)); return p
bands=[(prof(122,129),arm+wall),(prof(165.2,172),arm+wall),(prof(96,104),boss+wall),(prof(176,204),boss+wall),(prof(213.3,245.3),pad+pinpad+wall),
       (prof(276,304),boss+wall),(prof(59.5,115.5,LOBE),boss+wall+ribH),(prof(274,276),ribV+wall),(prof(36,40),ribV+wall)]
SY,SZ=0.25,0.25; ang=np.arange(-50,51,1.0)
dy=np.arange(-6,60.01,SY); dz=np.arange(0,56.01,SZ); DY,DZ=np.meshgrid(dy,dz,indexing='ij')
free=np.ones((len(ang),)+DY.shape,bool)
def axes(P):
    P=np.array(P); e=np.roll(P,-1,0)-P; n=np.stack([e[:,1],-e[:,0]],1); return n/np.linalg.norm(n,axis=1)[:,None]
for k,a in enumerate(ang):
    c,s=math.cos(math.radians(a)),math.sin(math.radians(a))
    for P,O in bands:
        for g in P:
            G=np.array([(Y0+(x-Y0)*c-z*s, Z0+(x-Y0)*s+z*c) for x,z in g])
            free[k]&=(G[:,1].min()+DZ>=FLOOR-1e-9)
            for o in O:
                o_=np.array(o,float); sep=np.zeros(DY.shape,bool)
                for n in np.vstack([axes(o_),axes(G)]):
                    m=G@n; q=o_@n; sh=DY*n[0]+DZ*n[1]
                    sep|=(m.max()+sh+gap<=q.min())|(m.min()+sh>=q.max()+gap)
                free[k]&=sep
i0=(int(np.argmin(abs(ang))),int(np.argmin(abs(dy))),0)
print('gap %.2f mm: last pose before the final straight 3.4 mm is free: %s'%(gap,free[i0]))
prev={i0:None}; Q=collections.deque([i0]) if free[i0] else collections.deque(); end=None
mv=[(a,y,z) for a in(-1,0,1) for y in(-1,0,1) for z in(-1,0,1) if (a,y,z)!=(0,0,0)]
while Q:
    u=Q.popleft()
    if u[2]==len(dz)-1: end=u; break
    for d in mv:
        v=(u[0]+d[0],u[1]+d[1],u[2]+d[2])
        if v in prev or not all(0<=v[i]<free.shape[i] for i in range(3)) or not free[v]: continue
        prev[v]=u; Q.append(v)
print('states visited',len(prev),'-> path to the outside:',end is not None)
if end:
    P=[]; u=end
    while u: P.append(u); u=prev[u]
    print('largest tilt on this path %.0f deg'%max(abs(ang[p[0]]) for p in P))
    for p in P[::max(1,len(P)//12)]+[P[-1]]: print('   wall-side edge: ky %.2f depth %.2f, tilt %.0f deg'%(Y0+dy[p[1]],Z0+dz[p[2]],ang[p[0]]))
