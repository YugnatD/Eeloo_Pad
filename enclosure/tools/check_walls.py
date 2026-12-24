#!/usr/bin/env python3
"""Thin walls in the horizontal sections: material that disappears in a morphological opening of radius t/2."""
import json, sys
from shapely.geometry import Polygon
from shapely.ops import unary_union
B='/home/tanguy/Desktop/Eeloo_Pad/enclosure/build/checks/slices.json'
D=json.load(open(B))
def region(loops):
    r=Polygon()
    for l in loops:
        if len(l)<4: continue
        r=r.symmetric_difference(Polygon(l).buffer(0))
    return r
if __name__=='__main__':
    for n,d in D.items():
        print('==',n,'valid',d['valid'],'closed',d['closed'],'solids',d['solids'],'vol',round(d['vol'],1),'bbox',[round(v,2) for v in d['bbox']])
        for z,l in d['z'].items():
            r=region(l)
            for t in (0.8,1.2):
                thin=r.difference(r.buffer(-t/2+1e-3,join_style=2).buffer(t/2+0.02,join_style=2))
                gs=[g for g in getattr(thin,'geoms',[thin]) if g.area>0.15]
                if gs: print('  z',z,'<',t,'mm:',[(round(g.representative_point().x,1),round(g.representative_point().y,1),round(g.area,2)) for g in gs][:14],len(gs))
