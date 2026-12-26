"""vias whose hole touches a solderable SMD pad (solder can flow into the hole).  read only.
usage: check_via_in_pad.py <board.kicad_pcb> [...]     exposed pads (area > 4 mm2) are listed apart: vias are wanted there"""
import sys, pcbnew
T = pcbnew.ToMM
for path in sys.argv[1:]:
    b = pcbnew.LoadBoard(path); bad = []; ep = 0
    vias = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD: continue
            L = pcbnew.B_Cu if f.IsFlipped() else pcbnew.F_Cu
            if not p.IsOnLayer(L): continue
            s = p.GetEffectiveShape(L); big = T(p.GetSize().x) * T(p.GetSize().y) > 4
            for v in vias:
                if abs(v.GetPosition().x - p.GetPosition().x) > pcbnew.FromMM(8) or abs(v.GetPosition().y - p.GetPosition().y) > pcbnew.FromMM(8): continue
                d = T(s.GetClearance(pcbnew.SHAPE_CIRCLE(v.GetPosition(), 0))) - T(v.GetDrillValue()) / 2
                if d < 0.05:
                    if big: ep += 1
                    else: bad.append((f.GetReference() + '.' + p.GetNumber(), p.GetNetname(), round(T(v.GetPosition().x), 2), round(T(v.GetPosition().y), 2), round(d, 2)))
    print(path, '| vias', len(vias), '| in large pads', ep, '| hole on a small pad:', len(bad))
    for r in bad: print('   ', *r)
