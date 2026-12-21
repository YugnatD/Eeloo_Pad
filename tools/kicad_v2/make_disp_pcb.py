#!/usr/bin/env python3
"""Create the kicad_v2/disp board (afficheurs: 6 x HT16K33 + 12 x FJ5241AH) from the v1 board + disp netlist.

All display parts keep their v1 position / side / orientation (same front-panel coordinates).  T-shaped outline:
  top bar   : the 2 upper displays (U1 0x70, U4 0x71), moved 4.0 mm down from v1 so the board clears the top-row
              board (its bottom edge is at y 52.0): x 123-229, from y 52.85
  lower bar : the 4 lower displays (U2, U5, U3, U6), x 62.5-294.5, y 88.5-115.5 (screen starts at ~y 131)
J25 (IDC 2x3 bus connector, B.Cu) in the empty part of the top bar, cable down to the main board.
Mounting holes H22-H26 (M3, copies of the v1 H12), board-only.  No tracks copied.
Usage: python3 -I make_disp_pcb.py <repo_root> <disp netlist> <out.kicad_pcb>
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
HOLES = {'H22': (66.0, 102.0), 'H23': (291.0, 102.0), 'H24': (178.7, 102.0), 'H25': (128.0, 82.0), 'H26': (224.0, 82.0)}
for ref, (x, y) in HOLES.items():                                          # same hole as H12
    h = pcbnew.FOOTPRINT(h12); h.SetReference(ref); h.SetPosition(V(FromMM(x), FromMM(y))); b.Add(h)
b.Remove(h12)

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

# ------------------------------------------------------------------ placement of the new part
def place(ref, x, y, rot, back=False):
    f = b.FindFootprintByReference(ref)
    if back != f.IsFlipped():
        f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetOrientationDegrees(rot)
    f.SetPosition(V(FromMM(x), FromMM(y)))
    return f
def centre_on(ref, x, y, rot, back, layer):
    """place so that the courtyard centre lands on (x, y)"""
    f = place(ref, 0, 0, rot, back)
    bb = f.GetCourtyard(layer).BBox()
    cx, cy = (M(bb.GetLeft()) + M(bb.GetRight())) / 2, (M(bb.GetTop()) + M(bb.GetBottom())) / 2
    return place(ref, x - cx, y - cy, rot, back)
# upper displays (U1 0x70, U4 0x71 sheets) 4.0 mm lower than in v1: clear of the top-row board (bottom edge y 52.0),
# with room for the v1 module routing (6 tracks above the pin row) inside the 0.5 mm edge clearance
for f in b.GetFootprints():
    if f.GetSheetname().rstrip('/').split('/')[-1] in ('seg_4x14_module', 'seg_4x14_module1'):
        f.Move(V(0, FromMM(4.0)))
centre_on('J25', 176.0, 81.0, 90, True, pcbnew.B_CrtYd)    # pins in a horizontal row pair, cable leaves downwards

# ------------------------------------------------------------------ outline (T)
PTS = [(123.0, 52.85), (229.0, 52.85), (229.0, 88.5), (294.5, 88.5), (294.5, 115.5), (62.5, 115.5), (62.5, 88.5),
       (123.0, 88.5)]
for i in range(len(PTS)):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts)
    a, e = PTS[i], PTS[(i + 1) % len(PTS)]
    s.SetStart(V(FromMM(a[0]), FromMM(a[1]))); s.SetEnd(V(FromMM(e[0]), FromMM(e[1]))); s.SetWidth(FromMM(0.1))
    b.Add(s)
b.Save(OUT)
print('saved', OUT, len(b.GetFootprints()), 'footprints')
