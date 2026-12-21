#!/usr/bin/env python3
"""Create the kicad_v2/top board (rangée du haut + extension LIGHT/GEAR/BRAKE) from the v1 board + top netlist.

Every part that exists in v1 keeps its v1 position / side / orientation (same front-panel coordinates, so the
key and LED positions match the v1 enclosure).  The second expander IC8 (0x22) takes the place of the v1 IC3
block (R113-118 -> R160-165, C37/C38 -> C150/C151).  Both expander blocks move up 4.5 mm to stay inside the
32 mm tall outline.  New: J23 (IDC 2x5 bus connector, B.Cu) and C152 (22 uF) next to it.  No tracks copied.
Usage: python3 -I make_top_pcb.py <repo_root> <top netlist> <out.kicad_pcb>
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
RENAME = {'IC3': 'IC8', 'R113': 'R160', 'R114': 'R161', 'R115': 'R162', 'R116': 'R163', 'R117': 'R164',
          'R118': 'R165', 'C37': 'C150', 'C38': 'C151'}
BOARD_ONLY = {'H5', 'H6'}
for f in list(b.GetFootprints()):
    r = RENAME.get(f.GetReference(), f.GetReference())
    if r not in comps and r not in BOARD_ONLY:
        b.Remove(f); continue
    f.SetReference(r)
for t in list(b.GetTracks()): b.Remove(t)
for z in list(b.Zones()): b.Remove(z)
for d in list(b.GetDrawings()): b.Remove(d)
for g in list(b.Groups()): b.Remove(g)

move = lambda f, dx, dy: f.Move(V(FromMM(dx), FromMM(dy)))
for r in 'IC2 R107 R108 R109 R110 R111 R112 C35 C36 IC8 R160 R161 R162 R163 R164 R165 C150 C151'.split():
    move(b.FindFootprintByReference(r), 0, -4.5)

# ------------------------------------------------------------------ new footprints, fields, DNP, links
def load(fpid):
    nick, name = fpid.split(':')
    return pcbnew.FootprintLoad(libpath(nick), name)

SKIP = ('Footprint', 'Datasheet', 'Sheetname', 'Sheetfile', 'dnp', 'ki_keywords', 'ki_fp_filters', 'Reference', 'Value')
for ref, c in comps.items():
    f = b.FindFootprintByReference(ref)
    if f is None or f.GetFPIDAsString() != c['fp']:
        pos = f.GetPosition() if f else V(FromMM(150), FromMM(60))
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
    dnp = 'dnp' in c['props']
    f.SetDNP(dnp); f.SetExcludedFromBOM(False)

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

# ------------------------------------------------------------------ new parts placement
def place(ref, x, y, rot, back):
    f = b.FindFootprintByReference(ref)
    if back != f.IsFlipped():
        f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetOrientationDegrees(rot)
    f.SetPosition(V(FromMM(x), FromMM(y)))
    return f

j = place('J23', 0, 0, 90, True)          # cable leaves from the back, below the key row
bb = j.GetCourtyard(pcbnew.B_CrtYd).BBox()
cx, cy = (M(bb.GetLeft()) + M(bb.GetRight())) / 2, (M(bb.GetTop()) + M(bb.GetBottom())) / 2
place('J23', 293.0 - cx, 45.0 - cy, 90, True)
place('C152', 301.5, 45.0, 90, False)

# ------------------------------------------------------------------ outline: key row + L extension (LIGHT/GEAR/BRAKE)
X0, X1, Y0, Y1 = 17.0, 316.5, 18.5, 52.0
EX0, EX1, EY1 = 59.5, 115.5, 73.0
pts = [(X0, Y0), (X1, Y0), (X1, Y1), (EX1, Y1), (EX1, EY1), (EX0, EY1), (EX0, Y1), (X0, Y1)]
for i in range(len(pts)):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts)
    a, e = pts[i], pts[(i + 1) % len(pts)]
    s.SetStart(V(FromMM(a[0]), FromMM(a[1]))); s.SetEnd(V(FromMM(e[0]), FromMM(e[1]))); s.SetWidth(FromMM(0.1))
    b.Add(s)

# address-resistor columns (1.6 mm pitch): small references, all on the left of their part
for r in 'R107 R108 R109 R110 R111 R112 R160 R161 R162 R163 R164 R165'.split():
    f = b.FindFootprintByReference(r); t = f.Reference(); p = f.GetPosition()
    t.SetTextSize(V(FromMM(0.8), FromMM(0.8))); t.SetTextThickness(FromMM(0.12))
    t.SetPosition(V(p.x - FromMM(3.4), p.y))
    t.SetTextAngleDegrees(0)
b.Save(OUT)
print('saved', OUT, len(b.GetFootprints()), 'footprints')
