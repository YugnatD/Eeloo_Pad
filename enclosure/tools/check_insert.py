#!/usr/bin/env python3
"""Insertion paths of the boards (translations only) against the front-shell sections (0.5 mm steps) with splices fitted.
A board = PCB + courtyard prisms with table heights.  Path = way points (dx, dy_kicad, dz) relative to the final position, from outside to final."""
import json, os, sys, math, pcbnew
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_walls import region, D
from shapely.geometry import Point, box, Polygon
from shapely.ops import unary_union, polygonize
from shapely.affinity import translate
mm=pcbnew.ToMM
zs=sorted({float(z) for z in D['FrontL']['z']},reverse=True)
sp=[(box(213.3,23,245.3,26),-37,-23),(box(231,230.6,263,233.6),-37,-23)]
R={}
for z in zs:
    g=[region(D[n]['z'][k]) for n in('FrontL','FrontR') for k in D[n]['z'] if float(k)==z]+[b for b,a,c in sp if a<=z<=c]
    R[z]=unary_union(g)
def board(b,zf,off=(0,0),hF=1.6,hB=2.0,skip=()):
    bd=pcbnew.LoadBoard(f'/home/tanguy/Desktop/Eeloo_Pad/kicad_v2/{b}/{b}.kicad_pcb')
    segs=[((mm(d.GetStart().x)+off[0],mm(d.GetStart().y)+off[1]),(mm(d.GetEnd().x)+off[0],mm(d.GetEnd().y)+off[1])) for d in bd.GetDrawings() if d.GetLayer()==pcbnew.Edge_Cuts]
    pcb=max(polygonize([[(round(x,3),round(y,3)) for x,y in s] for s in segs]),key=lambda p:p.area)
    out=[('PCB',pcb,zf-1.6,zf)]
    for f in bd.GetFootprints():
        r=f.GetReference()
        if r[0]=='H' or r in skip or (r.startswith('SW') and b in('top','key')): continue
        c=f.GetCourtyard(f.GetLayer()); bx=c.BBox() if c.OutlineCount() else f.GetBoundingBox(False)
        p=box(mm(bx.GetLeft())+.25+off[0],mm(bx.GetTop())+.25+off[1],mm(bx.GetRight())-.25+off[0],mm(bx.GetBottom())-.25+off[1])
        n=str(f.GetFPIDAsString())
        h=9.2 if 'IDC' in n else 6.1 if 'JST_EH' in n else 9.0 if 'JST_VH' in n else 11.0 if 'Barrel' in n else 3.3 if 'USB_C' in n else 7.9 if r.startswith('LED') and b=='disp' and not f.IsFlipped() else (hB if f.IsFlipped() else hF)
        if r=='U10': continue
        out.append((r,p,zf-1.6-h,zf-1.6) if f.IsFlipped() else (r,p,zf,zf+h))
    return out
JSL=(40.6,138.25,87.2,184.85); JSR=(269.4,138.25,316.0,184.85)   # joystick bodies
def run(name,prisms,path,extra=(),track=('PCB',)):
    """extra = parts already fitted: (name, polygon, z low, z high); track = moving prisms whose smallest gap is reported"""
    RX={z:unary_union([R[z]]+[p for _,p,a,b in extra if a<=z<=b]) if extra else R[z] for z in zs}
    pts=[]
    for a,b in zip(path,path[1:]):
        L=math.dist(a,b); n=max(1,int(L/0.5))
        pts+= [tuple(a[i]+(b[i]-a[i])*k/n for i in range(3)) for k in range(n)]
    pts.append(path[-1]); hit={}; best=(9e9,)
    for q in pts:
        for r,p,za,zb in prisms:
            a,b=za+q[2],zb+q[2]
            for z in zs:
                if a+0.12<=z<=b-0.12:
                    P=translate(p,q[0],q[1]); Rz=RX[z]; d=P.distance(Rz)
                    if d<=0:
                        A=P.intersection(Rz).area
                        if A>0.05: hit.setdefault(r,[]).append((tuple(round(v,2) for v in q),z,round(A,2)))
                    if r in track and q!=pts[-1] and d<best[0]: best=(round(d,3),tuple(round(v,2) for v in q),z)
    print(f"{name}: {len(pts)} positions, {'CLEAR' if not hit else 'HITS'}; smallest gap of {'/'.join(track)} on the way {best}")
    for r,h in list(hit.items())[:8]: print('    ',r,len(h),'first',h[0],'last',h[-1])
if __name__=='__main__':
    top=board('top',-5.0); key=board('key',-5.0); disp=board('disp',-12.1); thr=board('thr',-12.0,skip=('RV1',)); io=board('io',-43.0)
    thr+=[('RV1 body',box(28.7,121.4,37.7,196.4),-12,-5),('RV1 lever',box(32.6,156.9,33.8,160.9),-5,10)]
    # main board v2.7 + screen module 4C: module z -> world z = z - 5.93 (z_main -20.8 + 14.87)
    main=board('main',-20.8,(31.36,26.17),hF=2.5)
    C=(181.36,176.17); disc=Point(*C).buffer(63,quad_segs=128)
    main+=[('disc',disc,-8.3,-2.3),('module rear',box(138.6,148.2,224.1,213.2),-17.4,-8.3),('module USB-A',box(212.4,166.1,224.7,179.3),-17.8,-10.8)]
    main+=[('boss+spacer%d'%k,Point(C[0]+dx,C[1]+dy).buffer(4),-20.8,-8.3) for k,(dx,dy) in enumerate([(-37.5,-37.5),(37.5,-37.5),(-37.5,37.5),(37.5,37.5)])]
    main+=[('M4 head%d'%k,Point(C[0]+dx,C[1]+dy).buffer(3.5),-26.4,-22.4) for k,(dx,dy) in enumerate([(-37.5,-37.5),(37.5,-37.5),(-37.5,37.5),(37.5,37.5)])]
    fitted=[('JS_L',box(*JSL),-40,-4),('JS_R',box(*JSR),-40,-4),('XB2',box(255.5,187,285.5,227),-49,-4)]+thr+key+top
    run('KEY via -7 mm in x',key,[(-7,0,-60),(-7,0,-10),(0,0,-10),(0,0,0)])
    run('THR via +4 mm in x',thr,[(4,0,-60),(4,0,-15.5),(0,0,-15.5),(0,0,0)])
    run('IO (PCB, J29, J30) via +3.5 mm in y',[p for p in io if p[0] not in('J27','J28')],[(0,3.5,-20),(0,3.5,0),(0,0,0)])
    T=('PCB','disc','module rear')
    run('MAIN+screen straight',main,[(0,0,-60),(0,0,0)],fitted,T)
    for s_ in (7.5,8,8.5,9,9.5): run('MAIN+screen via -%.1f mm in y, back at 24 mm above the seat'%s_,main,[(0,-s_,-60),(0,-s_,-24),(0,0,-24),(0,0,0)],fitted,T)
    run('MAIN+screen via -8.5 mm in y with DISP already fitted',main,[(0,-8.5,-60),(0,-8.5,-24),(0,0,-24),(0,0,0)],fitted+disp,T)
    run('DISP straight, after MAIN+screen',disp,[(0,0,-60),(0,0,0)],fitted+main,('PCB',)+tuple(r for r,_,a,b in disp if b-a>7))
