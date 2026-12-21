#!/usr/bin/env python3
"""Create the kicad_v2/thr board (carte des gaz: RV1 slider + J26 cable connector) from the v1 board + thr netlist.

RV1 keeps its v1 position (vertical, x 33.2, front side) so the front-panel slot does not move.
Outline 20 x 90.4 mm: x 19.7-39.7, y 115.0-205.4.  The right edge stays left of the left joystick (JS1 body from
x 40.0, y 133-185, case-mounted in v2 but in the same plane), so the board widens to the left only.
3 M3 holes (copies of the v1 H12, 6 mm pad) on the left strip: H27 (23.2, 118.5), H28 (23.2, 160.0), H29 (23.2, 201.5).
J26 (JST EH 3, vertical) on B.Cu under the slider bottom end, pin row horizontal, pin 1 (+3.3V) on the right
(the +3.3V track comes down from the top end), cable leaves at the back.  No tracks copied.
Usage: python3 -I make_thr_pcb.py <repo_root> <thr netlist> <out.kicad_pcb>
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
HOLES = {'H27': (23.2, 118.5), 'H28': (23.2, 160.0), 'H29': (23.2, 201.5)}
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
rv = b.FindFootprintByReference('RV1')
ytop = M(rv.GetCourtyard(pcbnew.F_CrtYd).BBox().GetBottom())                 # slider courtyard bottom
for rot in (0, 180):
    f = place('J26', 0, 0, rot, True)
    bb = f.GetCourtyard(pcbnew.B_CrtYd).BBox()
    h = (M(bb.GetBottom()) - M(bb.GetTop())) / 2
    j = centre_on('J26', 33.2, ytop + h, rot, True, pcbnew.B_CrtYd)
    px = {p.GetNumber(): M(p.GetPosition().x) for p in j.Pads()}
    if px['1'] > px['3']:
        break
print('J26 rot', rot, 'courtyard', [round(M(v), 2) for v in (j.GetCourtyard(pcbnew.B_CrtYd).BBox().GetTop(), j.GetCourtyard(pcbnew.B_CrtYd).BBox().GetBottom())])

# reference texts inside the narrow board: RV1 on the left strip between H27 and H28, J26 under its connector
rv.Reference().SetPosition(V(FromMM(24.2), FromMM(139.25))); rv.Value().SetPosition(V(FromMM(25.8), FromMM(139.25)))
j.Reference().SetPosition(V(FromMM(33.2), FromMM(203.6)))

# ------------------------------------------------------------------ outline
PTS = [(19.7, 115.0), (39.7, 115.0), (39.7, 205.4), (19.7, 205.4)]
for i in range(len(PTS)):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts)
    a, e = PTS[i], PTS[(i + 1) % len(PTS)]
    s.SetStart(V(FromMM(a[0]), FromMM(a[1]))); s.SetEnd(V(FromMM(e[0]), FromMM(e[1]))); s.SetWidth(FromMM(0.1))
    b.Add(s)
b.Save(OUT)
print('saved', OUT, len(b.GetFootprints()), 'footprints')
