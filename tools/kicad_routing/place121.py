import pcbnew, math, sys
from pcbnew import FromMM, ToMM as M, VECTOR2I as V
b=pcbnew.LoadBoard('orig.kicad_pcb')
for f in b.GetFootprints(): f.BuildCourtyardCaches()
lib='/usr/share/kicad/footprints/Capacitor_SMD.pretty'
ol=pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(ol,False)
P12=[p.GetPosition() for f in b.GetFootprints() for p in f.Pads() if p.GetNetname()=='+12V']
near=[f for f in b.GetFootprints() if 325<M(f.GetPosition().x)<370 and 55<M(f.GetPosition().y)<115]
trk=[t for t in b.GetTracks() if 325<M(t.GetPosition().x)<370 and 55<M(t.GetPosition().y)<115 or (t.Type()==pcbnew.PCB_TRACE_T and (325<M(t.GetStart().x)<370 and 55<M(t.GetStart().y)<115))]
print('near fps',len(near),'tracks',len(trk)); sys.stdout.flush()
fp=pcbnew.FootprintLoad(lib,'CP_Elec_6.3x7.7'); b.Add(fp)
res=[]
for side in ('F','B'):
    L=pcbnew.F_Cu if side=='F' else pcbnew.B_Cu; CY=pcbnew.F_CrtYd if side=='F' else pcbnew.B_CrtYd
    if side=='B': fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    for rot in (0,90,180,270):
        for i in range(64):
            for j in range(90):
                x=334+0.5*i; y=62+0.5*j
                fp.SetPosition(V(FromMM(x),FromMM(y))); fp.SetOrientationDegrees(rot); fp.BuildCourtyardCaches()
                cy=fp.GetCourtyard(CY)
                if cy.OutlineCount()==0: continue
                bb=cy.BBox()
                if not all(ol.Contains(V(px,py)) for px,py in ((bb.GetLeft(),bb.GetTop()),(bb.GetRight(),bb.GetTop()),(bb.GetLeft(),bb.GetBottom()),(bb.GetRight(),bb.GetBottom()))): continue
                bad=False
                for f in near:
                    oc=f.GetCourtyard(CY)
                    if oc.OutlineCount() and oc.Collide(cy,0): bad=True; break
                    if any(p.HasHole() and cy.Collide(p.GetEffectiveHoleShape(),0) for p in f.Pads()): bad=True; break
                if bad: continue
                for p in fp.Pads():
                    sh=p.GetEffectiveShape(L)
                    if any(t.IsOnLayer(L) and t.GetEffectiveShape(L).Collide(sh,FromMM(0.25)) for t in trk): bad=True; break
                if bad: continue
                d=min((fp.GetPosition()-q).EuclideanNorm() for q in P12)
                res.append((round(M(d),2),side,rot,x,y))
res.sort(); print(len(res)); [print(r) for r in res[:15]]
