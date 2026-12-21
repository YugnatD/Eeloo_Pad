#!/usr/bin/env python3
"""Create the kicad_v2/io board (rear I/O: USB-C + 12 V jack) in the v1 front-panel frame.

Outline 50 x 25 mm, x 122-172, y 17.5-42.5: behind the rear wall (inner face y 17, outer y 14), between two cover
bosses.  F side towards the front panel.  Jack mouth at y 14 (flush with the outside of the 3 mm wall, 3.5 mm
overhang); USB-C mouth at y 16.5 (1 mm overhang; the wall gets a 2.5 mm pocket for the plug body).
4 M3 holes (plug / unplug forces): H30-H33.
Usage: python3 -I make_io_pcb.py <repo_root> <io netlist> <out.kicad_pcb>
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
comps, pinnet, DS = {}, {}, {}
for c in find(find1(n, 'components'), 'comp'):
    ref = str(find1(c, 'ref')[1])
    sp = find1(c, 'sheetpath')
    props = {str(find1(p, 'name')[1]): (str(find1(p, 'value')[1]) if find1(p, 'value') else '') for p in find(c, 'property')}
    if find1(c, 'description'): props['Description'] = str(find1(c, 'description')[1])
    DS[ref] = str(find1(c, 'datasheet')[1]) if find1(c, 'datasheet') else ''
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
HOLES = {'H30': (126.0, 38.5), 'H31': (168.0, 38.5), 'H32': (126.0, 21.5), 'H33': (168.0, 21.5)}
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
place('J27', 136.0, 20.225, 180); place('J28', 160.0, 27.75, 270)
place('U13', 136.0, 29.5, 90); place('R121', 141.0, 28.6, 270); place('R122', 131.0, 28.6, 270)  # CC1 is on the right, CC2 on the left
place('J29', 132.25, 37.3, 0); place('J30', 153.0, 35.8, 0)
# USB-C GND pads: 1.3 -> 1.2 mm, away from the peg holes (stock footprint leaves 0.185 mm to the hole, rule 0.25)
for p in b.FindFootprintByReference('J27').Pads():
    if p.GetNumber() in ('A1', 'B1', 'A12', 'B12'):
        q = p.GetPosition(); p.SetSize(V(FromMM(0.6), FromMM(1.2))); p.SetPosition(V(q.x, q.y + FromMM(0.05)))
j = b.FindFootprintByReference('J28')          # jack outline beyond the board edge: not printable
gone = [g for g in j.GraphicalItems() if g.GetLayer() == pcbnew.F_SilkS and g.GetBoundingBox().GetTop() < FromMM(17.8)]
for g in gone:
    if M(g.GetBoundingBox().GetHeight()) < 1: j.Remove(g)
    else:                                       # side lines: cut at the edge
        a, e = g.GetStart(), g.GetEnd()
        if a.y < e.y: g.SetStart(V(a.x, FromMM(18.0)))
        else: g.SetEnd(V(e.x, FromMM(18.0)))
for r in ('J27', 'U13'): b.FindFootprintByReference(r).SetField('Datasheet', DS[r])
def ref(r, x, y): b.FindFootprintByReference(r).Reference().SetPosition(V(FromMM(x), FromMM(y)))
for r, x, y in (('J27', 136, 15.0 + 4), ('J28', 160.5, 31.0), ('U13', 136, 32.9), ('R121', 143.8, 28.6), ('R122', 128.2, 28.6),
                ('J29', 136, 41.4), ('J30', 155, 30.4 + 0.2)):
    ref(r, x, y); b.FindFootprintByReference(r).Reference().SetTextAngleDegrees(0); b.FindFootprintByReference(r).Reference().SetKeepUpright(False)
PTS = [(122.0, 17.5), (172.0, 17.5), (172.0, 42.5), (122.0, 42.5)]
for i in range(4):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts)
    p, e = PTS[i], PTS[(i + 1) % 4]
    s.SetStart(V(FromMM(p[0]), FromMM(p[1]))); s.SetEnd(V(FromMM(e[0]), FromMM(e[1]))); s.SetWidth(FromMM(0.1)); b.Add(s)
b.Save(OUT)
print('saved', OUT, len(b.GetFootprints()), 'footprints')
