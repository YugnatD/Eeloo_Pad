#!/usr/bin/env python3
"""Create the kicad_v2/key board (pavé droit: 10 SAS keys + STAB) from the v1 board + key netlist.

Keys, LEDs, LED caps and pull-ups keep their v1 position / side / orientation (same front-panel coordinates).
The space beside the STAB key (v1: 12 V jack + LED buffer, now on the main board) takes the rest:
  left : J24 (IDC 2x5 bus connector, B.Cu, vertical: the cable leaves towards the main board), C153 (22 uF) below it
  right: IC3 PCA9535 (0x21), C37/C38 under it on B.Cu, address resistors R113-R118 as 3 vertical pairs right of it
Mounting holes: H12 (v1, bottom right) + H20 (top right) + H21 (bottom left), board-only.  No tracks copied.
Usage: python3 -I make_key_pcb.py <repo_root> <key netlist> <out.kicad_pcb>
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
from pcbnew import FromMM, ToMM as M, VECTOR2I as V
from sexp import parse, find, find1

ROOT, NET, OUT = sys.argv[1:4]
V1 = os.path.join(ROOT, 'Kicad', 'Eeloo_Pad.kicad_pcb')
LIBS = {'Eeloo_Pad': os.path.join(ROOT, 'kicad_v2', 'lib', 'Eeloo_Pad.pretty')}
libpath = lambda nick: LIBS.get(nick, '/usr/share/kicad/footprints/%s.pretty' % nick)

# ------------------------------------------------------------------ netlist
n = parse(open(NET).read())
comps, pinnet = {}, {}
for c in find(find1(n, 'components'), 'comp'):
    ref = str(find1(c, 'ref')[1])
    sp = find1(c, 'sheetpath')
    props = {str(find1(p, 'name')[1]): (str(find1(p, 'value')[1]) if find1(p, 'value') else '') for p in find(c, 'property')}
    if find1(c, 'description'): props['Description'] = str(find1(c, 'description')[1])
    comps[ref] = dict(fp=str(find1(c, 'footprint')[1]), value=str(find1(c, 'value')[1]),
                      path=str(find1(sp, 'tstamps')[1]) + str(find1(c, 'tstamps')[1]), props=props)
for net in find(find1(n, 'nets'), 'net'):
    nm = str(find1(net, 'name')[1])
    for d in find(net, 'node'):
        pinnet[(str(find1(d, 'ref')[1]), str(find1(d, 'pin')[1]))] = nm

# ------------------------------------------------------------------ board from v1
b = pcbnew.LoadBoard(V1)
BOARD_ONLY = {'H12'}
for f in list(b.GetFootprints()):
    if f.GetReference() not in comps and f.GetReference() not in BOARD_ONLY:
        b.Remove(f)
for t in list(b.GetTracks()): b.Remove(t)
for z in list(b.Zones()): b.Remove(z)
for d in list(b.GetDrawings()): b.Remove(d)
for g in list(b.Groups()): b.Remove(g)

# ------------------------------------------------------------------ new footprints, fields, DNP, links
def load(fpid):
    nick, name = fpid.split(':')
    return pcbnew.FootprintLoad(libpath(nick), name)

SKIP = ('Footprint', 'Datasheet', 'Sheetname', 'Sheetfile', 'dnp', 'ki_keywords', 'ki_fp_filters', 'Reference', 'Value')
for ref, c in comps.items():
    f = b.FindFootprintByReference(ref)
    if f is None or f.GetFPIDAsString() != c['fp']:
        pos = f.GetPosition() if f else V(FromMM(345), FromMM(120))
        if f: b.Remove(f)
        f = load(c['fp']); f.SetFPID(pcbnew.LIB_ID(*c['fp'].split(':')))
        f.SetReference(ref); f.SetPosition(pos); b.Add(f)
        print('new footprint', ref, c['fp'])
    f.SetValue(c['value'])
    f.SetPath(pcbnew.KIID_PATH(c['path']))
    for k, v in c['props'].items():
        if k in SKIP or k.startswith('Sim.'): continue
        new = not f.HasField(k)
        f.SetField(k, v)
        if new:
            fl = f.GetField(k); fl.SetVisible(False); fl.SetLayer(pcbnew.F_Fab)
    f.SetDNP('dnp' in c['props']); f.SetExcludedFromBOM(False)

h12 = b.FindFootprintByReference('H12')
for ref, (x, y) in (('H20', (362.8, 114.8)), ('H21', (327.0, 233.5))):      # same hole as H12
    h = pcbnew.FOOTPRINT(h12); h.SetReference(ref); h.SetPosition(V(FromMM(x), FromMM(y))); b.Add(h)

# ------------------------------------------------------------------ nets
for f in b.GetFootprints():
    r = f.GetReference()
    for p in f.Pads():
        nm = pinnet.get((r, p.GetNumber()))
        if nm is None:
            p.SetNet(b.GetNetInfo().OrphanedItem()); continue
        ni = b.FindNet(nm)
        if ni is None:
            ni = pcbnew.NETINFO_ITEM(b, nm); b.Add(ni)
        p.SetNet(ni)

# ------------------------------------------------------------------ placement of the non-key parts
def place(ref, x, y, rot, back=False):
    f = b.FindFootprintByReference(ref)
    if back != f.IsFlipped():
        f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetOrientationDegrees(rot)
    f.SetPosition(V(FromMM(x), FromMM(y)))
    return f
def p1_up_rot(ref, back):
    """rotation that puts pad 1 above pad 2 (two-pad part)"""
    for rot in (90, 270):
        f = place(ref, 0, 0, rot, back)
        p = {q.GetNumber(): q.GetPosition().y for q in f.Pads()}
        if p['1'] < p['2']: return rot
ROT_P1_UP, ROT_P1_UP_B = p1_up_rot('R113', False), p1_up_rot('C37', True)
def centre_on(ref, x, y, rot, back, layer):
    """place so that the courtyard centre lands on (x, y)"""
    f = place(ref, 0, 0, rot, back)
    bb = f.GetCourtyard(layer).BBox()
    cx, cy = (M(bb.GetLeft()) + M(bb.GetRight())) / 2, (M(bb.GetTop()) + M(bb.GetBottom())) / 2
    return place(ref, x - cx, y - cy, rot, back)

centre_on('J24', 332.0, 128.5, 0, True, pcbnew.B_CrtYd)     # left of STAB, cable side; left margin kept for key lanes
place('C153', 331.0, 138.2, 0)                             # right below the J24 +5V pins
place('R55', 348.55, 231.55, 180)                         # v1 spot (left of H12), pin 2 on the left: no crossing
f = b.FindFootprintByReference('R55'); f.Reference().SetPosition(V(FromMM(348.55), FromMM(233.45))); f.Reference().SetTextAngleDegrees(0)
place('IC3', 355.0, 126.0, 90)                             # right of STAB, rows horizontal like on the top board
# address resistors: one vertical pair per bit right of IC3 (pull-up on top: +3.3V pad up, A pad down; pull-down
# below: A pad up, GND pad down), columns 2 mm apart so the A lanes come up between them
for k, (ru, rd) in enumerate((('R113', 'R114'), ('R115', 'R116'), ('R117', 'R118'))):
    x = 360.2 + 2.0 * k
    place(ru, x, 119.912, ROT_P1_UP)
    place(rd, x, 123.35, ROT_P1_UP)                    # courtyards just clear
# decoupling under IC3 on B.Cu, +3.3V pad up (on the +3.3V lane under the body), GND pad on the B plane
place('C37', 353.4, 125.9, ROT_P1_UP_B, back=True)
place('C38', 355.3, 125.9, ROT_P1_UP_B, back=True)

# ------------------------------------------------------------------ outline
X0, X1, Y0, Y1 = 323.0, 366.35, 111.0, 238.05
pts = [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)]
for i in range(len(pts)):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts)
    a, e = pts[i], pts[(i + 1) % len(pts)]
    s.SetStart(V(FromMM(a[0]), FromMM(a[1]))); s.SetEnd(V(FromMM(e[0]), FromMM(e[1]))); s.SetWidth(FromMM(0.1))
    b.Add(s)

# address resistors / caps: small references below their column / beside their part
for k, (ru, rd) in enumerate((('R113', 'R114'), ('R115', 'R116'), ('R117', 'R118'))):
    for r, dx in ((ru, -0.5), (rd, 0.5)):
        t = b.FindFootprintByReference(r).Reference()
        t.SetTextSize(V(FromMM(0.8), FromMM(0.8))); t.SetTextThickness(FromMM(0.12))
        t.SetPosition(V(FromMM(360.2 + 2.0 * k + dx), FromMM(127.4))); t.SetTextAngleDegrees(90)
for r in ('C37', 'C38'):
    f = b.FindFootprintByReference(r); t = f.Reference(); p = f.GetPosition()
    t.SetTextSize(V(FromMM(0.8), FromMM(0.8))); t.SetTextThickness(FromMM(0.12))
    t.SetPosition(V(p.x + FromMM(-1.05 if r == 'C37' else 1.25), p.y)); t.SetTextAngleDegrees(90)
b.Save(OUT)
print('saved', OUT, len(b.GetFootprints()), 'footprints')
