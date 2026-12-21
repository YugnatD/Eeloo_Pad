import sys; SRC,OUT=sys.argv[1],sys.argv[2]
exec(open('padd_lib.py').read())
from safetrim import safe_trim
CM='/control_module/'
# R1 / R2 pull-ups -> connector side nets
for ref,N in (('R1','JOY_BTN_G'),('R2','JOY_BTN_D')):
    f=b.FindFootprintByReference(ref); p=[p for p in f.Pads() if p.GetNetname()==CM+N][0]
    for t in list(b.GetTracks()):
        if t.GetNetname()==CM+N and any(t.IsOnLayer(L) and p.IsOnLayer(L) and p.GetEffectiveShape(L).Collide(t.GetEffectiveShape(L),0) for L in (pcbnew.F_Cu,pcbnew.B_Cu)): b.Remove(t)
    p.SetNet(b.FindNet(CM+N+'_IN'))
    x,y=M(p.GetPosition().x),M(p.GetPosition().y)
    print(ref,'IN',connect(CM+N+'_IN',(max(14.45,x-25),max(9.95,y-30),min(366.35,x+25),238.05)),'N',connect(CM+N,(max(14.45,x-40),max(9.95,y-60),min(366.35,x+60),238.05)))
# values + fields from schematic
like=b.FindFootprintByReference('TP1').GetAttributes()
for ref in list(vals):
    f=b.FindFootprintByReference(ref)
    if f is None: continue
    if f.GetValue()!=vals[ref] and ref[:2] not in ('#P',): f.SetValue(vals[ref])
    for k,v in fields[ref].items():
        if k in ('Footprint','Datasheet','Sim.Pins','Sim.Device'): continue
        cur=f.GetField(k)
        if cur is None or cur.GetText()!=v:
            f.SetField(k,v); fl=f.GetField(k)
            if fl and cur is None: fl.SetVisible(False); fl.SetLayer(pcbnew.B_Fab if f.IsFlipped() else pcbnew.F_Fab)
for r in ('TP4','TP5','TP6','TP7'): b.FindFootprintByReference(r).SetAttributes(like)
b.Save(OUT)
