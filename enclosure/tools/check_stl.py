#!/usr/bin/env python3
"""Check binary STL files: closed manifold mesh, one shell, z min 0, size below 256 mm, contact area on the bed, volume."""
import sys, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
for f in sys.argv[1:]:
    b=open(f,'rb').read(); n=int(np.frombuffer(b[80:84],'<u4')[0])
    t=np.frombuffer(b[84:84+50*n],dtype=np.dtype([('n','<f4',3),('v','<f4',(3,3)),('a','<u2')]))['v'].astype(float)
    u,i=np.unique(np.round(t.reshape(-1,3),4),axis=0,return_inverse=True); i=i.reshape(-1,3)
    deg=((i[:,0]==i[:,1])|(i[:,1]==i[:,2])|(i[:,0]==i[:,2])); i2=i[~deg]
    e=np.concatenate([i2[:,[0,1]],i2[:,[1,2]],i2[:,[2,0]]]); N=len(u)
    from collections import Counter
    c=Counter((e[:,0]*N+e[:,1]).tolist()); bad=sum(1 for k,v in c.items() if c.get((k%N)*N+k//N,0)!=v)
    s,l=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(N,N)),directed=False)
    sh=len(set(l[i2[:,0]].tolist()))
    v=np.einsum('ij,ij->i',t[:,0],np.cross(t[:,1],t[:,2])).sum()/6
    cr=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); ar=np.linalg.norm(cr,axis=1)/2
    bed=ar[(t[:,:,2].max(1)<0.01)].sum()
    lo,hi=t.reshape(-1,3).min(0),t.reshape(-1,3).max(0)
    print(f"{f.split('/')[-1]:20} tri {n} degenerate {deg.sum()} open/non-manifold edges {bad} shells {sh} size {np.round(hi-lo,2)} zmin {lo[2]:.3f} volume {v:.1f} mm3 bed contact {bed:.0f} mm2 {'OK' if bad==0 and sh==1 and (hi-lo).max()<256 and abs(lo[2])<1e-3 else 'CHECK'}")
