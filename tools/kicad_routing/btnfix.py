import sys; SRC,OUT=sys.argv[1],sys.argv[2]
exec(open('padd_lib.py').read())
N='/control_module/JOY_BTN_G'
cl=sorted(clusters(b,N),key=len)
r151=[p for p in b.FindFootprintByReference('R151').Pads() if p.GetNetname()==N][0].GetPosition()
big=cl[-1]
near=sorted(big,key=lambda it:min(((it.GetStart() if it.Type()==pcbnew.PCB_TRACE_T else it.GetPosition())-r151).EuclideanNorm(),((it.GetEnd() if it.Type()==pcbnew.PCB_TRACE_T else it.GetPosition())-r151).EuclideanNorm()))[0]
q=near.GetStart() if near.Type()==pcbnew.PCB_TRACE_T else near.GetPosition()
print('nearest big-cluster item',near.GetClass(),round(M(q.x),2),round(M(q.y),2))
x0=min(M(q.x),M(r151.x))-8; x1=max(M(q.x),M(r151.x))+8; y0=min(M(q.y),M(r151.y))-8; y1=max(M(q.y),M(r151.y))+8
print(connect(N,(max(14.45,x0),max(9.95,y0),min(366.35,x1),min(238.05,y1))))
b.Save(OUT)
