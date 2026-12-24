# FreeCAD script: horizontal sections of the case parts -> JSON polygons (kicad x, y = -Y), for the wall-thickness and opening checks
import Part, FreeCAD, json
B='/home/tanguy/Desktop/Eeloo_Pad/enclosure/build/checks/'; E='/home/tanguy/Desktop/Eeloo_Pad/enclosure/export/'
Z={'Front':[-0.05,-0.5,-1.0,-1.45,-1.55,-1.7,-1.95,-2.05,-2.25,-2.45,-2.55,-3.0,-3.5,-3.95]+[-(4.25+0.5*k) for k in range(98)],
   'Back':[-55.9,-55.1,-54.9,-54.3,-54.1,-53.5,-53.1,-52.5,-51.5,-50.1]}
out={}
for n in ('FrontL','FrontR','BackL','BackR'):
    s=Part.Shape(); s.read(E+'%s.step'%n)
    out[n]={'valid':s.isValid(),'closed':all(sh.isClosed() for sh in s.Shells),'solids':len(s.Solids),'vol':s.Volume,'bbox':[s.BoundBox.XMin,s.BoundBox.XMax,s.BoundBox.YMin,s.BoundBox.YMax,s.BoundBox.ZMin,s.BoundBox.ZMax],'z':{}}
    for z in Z[n[:-1]]:
        ws=s.slice(FreeCAD.Vector(0,0,1),z)
        L=[]
        for w in ws:
            pts=[]
            for e in w.OrderedEdges:
                k=2 if isinstance(e.Curve,Part.Line) else max(8,int(e.Length/0.15)+2)
                p=e.discretize(k)
                if e.Orientation=='Reversed': p=p[::-1]
                if pts and p[0].distanceToPoint(pts[-1])>1e-3 and p[-1].distanceToPoint(pts[-1])<1e-3: p=p[::-1]
                pts+= p if not pts else p[1:]
            L.append([(round(q.x,4),round(-q.y,4)) for q in pts])
        out[n]['z'][str(z)]=L
json.dump(out,open(B+'slices.json','w'))
