"""main v2.8: ground and 5 V vias missing since v2.0 (audit of 2026-12-26).
usage: main_v28_vias.py <in.kicad_pcb> <out.kicad_pcb>       run after chamfer_corners.py, then refill, then
SKIP=125.5,101.6,138.2,103.9 gnd_stitch.py (5 mm; the box is the dead end next to J20 pad 4), then refill
RP2040: its ground pad reached the planes through one via; U7 (3.3 V buck): capacitor grounds far from the IC ground;
/VBUS: one 0.3 mm via fed the screen, the displays, the motor and LED8."""
import sys, os, pcbnew
SRC, OUT = sys.argv[1:3]; b = pcbnew.LoadBoard(SRC); F = pcbnew.FromMM; V = lambda x, y: pcbnew.VECTOR2I(F(x), F(y))
def via(n, x, y):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetDrill(F(.3)); v.SetWidth(F(.6)); v.SetNet(b.FindNet(n)); b.Add(v)
def track(n, la, w, a, c):
    t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(F(w)); t.SetLayer(la); t.SetNet(b.FindNet(n)); b.Add(t)
RP2040 = [(137.6, 119.55), (129.2, 119.3), (129.2, 120.1), (131.9, 130.4), (134.8, 116.4), (142.8, 124.0), (141.2, 130.4), (139.0, 127.6)]
BUCK33 = [(155.9, 143.2), (159.4, 139.7), (161.6, 139.4), (164.0, 139.0), (159.2, 151.0), (161.7, 151.2), (164.0, 151.2)]
for p in RP2040 + BUCK33: via('GND', *p)
track('GND', pcbnew.F_Cu, .24, (133.5, 117.49), (134.6, 117.49))               # flash pad IC5.9 to the front plane
via('/VBUS', 114.85, 141.35); via('/VBUS', 115.65, 141.35); track('/VBUS', pcbnew.B_Cu, .6, (114.15, 141.35), (115.65, 141.35))
LED = '/control_module/LED_CTRL_33'                                              # RP2040 pin to its via: straight instead of a U turn
for t in [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK' and t.GetNetname() == LED and t.GetLayer() == pcbnew.F_Cu
          and all(137.0 < q.x / 1e6 < 138.8 and 126.0 < q.y / 1e6 < 126.9 for q in (t.GetStart(), t.GetEnd()))]: b.Remove(t)
for a, c in (((137.073, 126.129), (137.5, 126.129)), ((137.5, 126.129), (137.85, 126.479)), ((137.85, 126.479), (137.85, 126.75))): track(LED, pcbnew.F_Cu, .2, a, c)
pro = OUT.replace('.kicad_pcb', '.kicad_pro'); keep = open(pro, 'rb').read() if os.path.exists(pro) else None
pcbnew.SaveBoard(OUT, b)
if keep is not None: open(pro, 'wb').write(keep)
