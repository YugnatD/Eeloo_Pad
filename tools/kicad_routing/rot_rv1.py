import sys; SRC,OUT=sys.argv[1],sys.argv[2]
exec(open('padd_lib_sl.py').read())
from safetrim import safe_trim
def L(net): return sum(M(t.GetLength()) for t in b.GetTracks() if t.GetNetname()==net and t.Type()==pcbnew.PCB_TRACE_T)
f=b.FindFootprintByReference('RV1')
before={n:L(n) for n in ('/control_module/THROTTLE_IN','+3.3V')}
for t in list(b.GetTracks()):
    if t.GetNetname() in ('/control_module/THROTTLE_IN','+3.3V') and any(t.IsOnLayer(LL) and p.IsOnLayer(LL) and p.GetEffectiveShape(LL).Collide(t.GetEffectiveShape(LL),0) for p in f.Pads() for LL in (pcbnew.F_Cu,pcbnew.B_Cu)): b.Remove(t)
print('trim',safe_trim(b,{'/control_module/THROTTLE_IN','+3.3V'}))
f.SetOrientationDegrees(90)
print('THROTTLE_IN',connect('/control_module/THROTTLE_IN',(14.45,120,160,238.05),ws=(0.25,0.2)))
print('+3.3V',connect('+3.3V',(14.45,100,90,238.05),ws=(0.3,0.25)))
print('lengths before',{k:round(v) for k,v in before.items()},'after',{n:round(L(n)) for n in before})
b.Save(OUT)
