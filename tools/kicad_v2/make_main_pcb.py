#!/usr/bin/env python3
"""Create kicad_v2/main/main.kicad_pcb (carte mère, 100x100 mm) from the v1 board + main netlist.

Footprints that exist in v1 keep their symbol link (same schematic UUIDs), side and orientation;
compact v1 blocks (RP2040, hub, 3V3 buck, 12 V buck) are moved rigidly with their internal tracks.
Connectors go on B.Cu (the screen module sits ~11 mm above F.Cu). New parts come from the libraries.
Usage: python3 -I make_main_pcb.py <repo_root> <netlist> <out.kicad_pcb>
"""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
from pcbnew import FromMM, ToMM as M, VECTOR2I as V
from sexp import parse, find, find1

ROOT, NET, OUT = sys.argv[1:4]
V1 = os.path.join(ROOT, 'Kicad', 'Eeloo_Pad.kicad_pcb')
LIBS = {'Eeloo_Pad': os.path.join(ROOT, 'kicad_v2', 'lib', 'Eeloo_Pad.pretty')}
def libpath(nick):
    return LIBS.get(nick, '/usr/share/kicad/footprints/%s.pretty' % nick)

# ------------------------------------------------------------------ netlist
n = parse(open(NET).read())
comps = {}
for c in find(find1(n, 'components'), 'comp'):
    ref = str(find1(c, 'ref')[1])
    sp = find1(c, 'sheetpath')
    fields = {str(find1(p, 'name')[1]): str(find1(p, 'value')[1]) for p in find(c, 'property') if find1(p, 'value')}
    comps[ref] = dict(fp=str(find1(c, 'footprint')[1]), value=str(find1(c, 'value')[1]),
                      path=str(find1(sp, 'tstamps')[1]) + str(find1(c, 'tstamps')[1]),
                      sheet=str(find1(sp, 'names')[1]), fields=fields)
pinnet = {}
for net in find(find1(n, 'nets'), 'net'):
    nm = str(find1(net, 'name')[1])
    for d in find(net, 'node'):
        pinnet[(str(find1(d, 'ref')[1]), str(find1(d, 'pin')[1]))] = nm

# ------------------------------------------------------------------ board from v1
b = pcbnew.LoadBoard(V1)
KEEP_BOARD_ONLY = {'H1', 'H2', 'H3', 'H4'}
for f in list(b.GetFootprints()):
    r = f.GetReference()
    if r not in comps and r not in KEEP_BOARD_ONLY:
        b.Remove(f)
for z in list(b.Zones()):
    b.Remove(z)
for d in list(b.GetDrawings()):
    b.Remove(d)

def R(s):
    out = []
    for part in s.split(','):
        m = re.match(r'([A-Z]+)(\d+)-(\d+)$', part)
        out += [m.group(1) + str(i) for i in range(int(m.group(2)), int(m.group(3)) + 1)] if m else [part]
    return out

def fbbox(f):
    bb = f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd).BBox()
    if bb.GetWidth() == 0:
        bb = f.GetBoundingBox(False)
    return M(bb.GetLeft()), M(bb.GetTop()), M(bb.GetRight()), M(bb.GetBottom())

CLUSTERS = {   # name: (refs, target top-left of the block's courtyard bbox)
    'rp2040': (R('J13,IC5,Y2,C16-30,R8-12,SW3,SW4,TP1-5,C72,C73,R105,R106'), (118.0, 114.0)),
    'hub':    (R('U8,U9,Y3,C80-84,R121-123,R128,R129,R134,D10,F1,C64,C66-68'), (149.0, 114.0)),
    'buck33': (R('U7,L1,C58-63,C65'), (149.0, 140.0)),
    'buck12': (R('U12,L2,C112-122,D11-13,F2,Q2,R130-133,TP6,TP7'), (177.0, 117.5)),
    'header': (R('U10,U11,C111,H1-4'), None),     # module-defined: hole square centred on (150,150)
    'tca':    (R('IC6,R60-64,C40,C41'), (101.5, 119.0)),
    'vib':    (R('Q1,D7,R119,R120,C34,C71'), (101.5, 128.0)),
    'adc':    (R('IC4,R65-68,C39,C42,C85'), (168.0, 158.0)),
}
# tracks to keep: inside the v1 bbox of a routed block
tracks_by_cluster = {k: [] for k in CLUSTERS}
boxes = {}
for k, (refs, _) in CLUSTERS.items():
    bbs = [fbbox(b.FindFootprintByReference(r)) for r in refs]
    boxes[k] = (min(a[0] for a in bbs), min(a[1] for a in bbs), max(a[2] for a in bbs), max(a[3] for a in bbs))
ROUTED = ('rp2040', 'hub', 'buck33', 'buck12')
for t in list(b.GetTracks()):
    pts = [t.GetPosition()] if t.Type() == pcbnew.PCB_VIA_T else [t.GetStart(), t.GetEnd()]
    home = None
    for k in ROUTED:
        x0, y0, x1, y1 = boxes[k]
        if all(x0 - 0.3 <= M(p.x) <= x1 + 0.3 and y0 - 0.3 <= M(p.y) <= y1 + 0.3 for p in pts):
            home = k; break
    if home:
        tracks_by_cluster[home].append(t)
    else:
        b.Remove(t)

def move(item, dx, dy):
    item.Move(V(FromMM(dx), FromMM(dy)))

T = (150.0 - (143.8621 + 218.8621) / 2, 150.0 - (138.6676 + 213.6676) / 2)
for k, (refs, tgt) in CLUSTERS.items():
    dx, dy = T if tgt is None else (tgt[0] - boxes[k][0], tgt[1] - boxes[k][1])
    for r in refs:
        move(b.FindFootprintByReference(r), dx, dy)
    for t in tracks_by_cluster[k]:
        move(t, dx, dy)

# ------------------------------------------------------------------ new / changed footprints
def load(fpid):
    nick, name = fpid.split(':')
    return pcbnew.FootprintLoad(libpath(nick), name)

for ref, c in comps.items():
    f = b.FindFootprintByReference(ref)
    if f is not None and f.GetFPIDAsString() == c['fp']:
        continue
    pos = f.GetPosition() if f else V(FromMM(150), FromMM(150))
    if f: b.Remove(f)
    nf = load(c['fp'])
    nf.SetFPID(pcbnew.LIB_ID(*c['fp'].split(':')))
    nf.SetReference(ref); nf.SetValue(c['value'])
    nf.SetPath(pcbnew.KIID_PATH(c['path']))
    nf.SetPosition(pos)
    for k, v in c['fields'].items():
        if k in ('Footprint', 'Datasheet', 'Sheetname', 'Sheetfile') or k.startswith('Sim.'):
            continue
        nf.SetField(k, v)
        fl = nf.GetField(k)
        if fl: fl.SetVisible(False); fl.SetLayer(pcbnew.F_Fab)
    b.Add(nf)
    print('new footprint', ref, c['fp'])

f = b.FindFootprintByReference('J11'); f.SetDNP(False); f.SetExcludedFromBOM(False); f.SetExcludedFromPosFiles(False)
for ref, c in comps.items():          # descriptions follow the schematic
    f = b.FindFootprintByReference(ref)
    if f and 'Description' in c['fields'] and f.GetFieldText('Description') != c['fields']['Description']:
        f.SetField('Description', c['fields']['Description'])

# ------------------------------------------------------------------ nets from the netlist
for f in b.GetFootprints():
    r = f.GetReference()
    if r not in comps: continue
    for p in f.Pads():
        nm = pinnet.get((r, p.GetNumber()))
        if nm is None:
            p.SetNet(b.GetNetInfo().OrphanedItem()); continue
        ni = b.FindNet(nm)
        if ni is None:
            ni = pcbnew.NETINFO_ITEM(b, nm); b.Add(ni)
        p.SetNet(ni)
NETNAMES = set(pinnet.values())
for t in list(b.GetTracks()):   # kept tracks follow their (unchanged-name) nets; drop orphans
    if t.GetNetname() not in NETNAMES:
        b.Remove(t)

# ------------------------------------------------------------------ connectors on B.Cu
def place(ref, x, y, rot, back=True):
    f = b.FindFootprintByReference(ref)
    if back and not f.IsFlipped():
        f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    if not back and f.IsFlipped():
        f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetOrientationDegrees(rot)
    f.SetPosition(V(FromMM(x), FromMM(y)))

place('J20', 128.0, 105.5, 90)
place('J21', 152.0, 105.5, 90)
place('J1', 172.0, 104.35, 0)            # opening on the top edge (same set-back as v1)
place('J45', 192.5, 172.0, 0)
place('C121', 186.0, 150.0, 0)
place('J22', 104.5, 158.0, 0)
place('J44', 104.0, 171.0, 90)
place('J46', 104.0, 180.0, 90)
place('LED8', 109.5, 182.0, 0)           # status LED on the back side (visible from the rear)
place('C93', 109.5, 178.3, 0)
place('R59', 108.5, 173.0, 90)
place('R153', 111.0, 173.0, 90)
row = ['J3', 'J4', 'J5', 'J6', 'J11', 'J14', 'J7', 'J8', 'J9', 'J10']
CX = {}
for i, r in enumerate(row):
    CX[r] = 120.0 + i * 6.6
    place(r, CX[r], 194.3, 90)
# IC7 / INT pull-ups (top side)
for r, (x, y, rot) in {'IC7': (106.0, 146.5, 0), 'R127': (110.5, 146.5, 90), 'R126': (106.0, 150.5, 0),
                       'R124': (139.5, 108.5, 0), 'R125': (142.5, 110.5, 0)}.items():
    place(r, x, y, rot, back=False)

# BOOT / RESET buttons and SWD / power test points: back side (the front is hidden by the screen)
for r, (x, y, rot) in {'SW4': (116.0, 139.0, 0), 'SW3': (116.0, 147.0, 0),
                       'TP1': (122.0, 152.0, 0), 'TP2': (125.0, 152.0, 0), 'TP3': (128.0, 152.0, 0),
                       'TP4': (131.0, 152.0, 0), 'TP5': (134.0, 152.0, 0)}.items():
    place(r, x, y, rot, back=True)

# input protection on B.Cu, one column per connector: series R / 10nF / 1M (buttons: 1k + pull-up)
def pads_on(net):
    return [(f.GetReference(), p.GetNumber()) for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() == net]
def other(ref, net):
    f = b.FindFootprintByReference(ref)
    return [p.GetNetname() for p in f.Pads() if p.GetNetname() != net][0]
for j in row:
    f = b.FindFootprintByReference(j)
    sig = [p.GetNetname() for p in f.Pads() if p.GetNetname() not in ('GND', '+3.3V')][0]
    col = []
    ser = [r for r, _ in pads_on(sig) if r.startswith('R') and r not in ('R1', 'R2', 'R59') and r != j]
    pull = [r for r, _ in pads_on(sig) if r in ('R1', 'R2')]
    for r in ser:
        col.append(r)
        n2 = other(r, sig)
        col += sorted(rr for rr, _ in pads_on(n2) if rr[0] in 'RC' and rr != r and rr[:2] != 'IC')
    col += pull
    for k, r in enumerate(col):
        place(r, CX[j], 179.2 + k * 1.9, 0)
    print('col', j, sig.split('/')[-1], col)

# ------------------------------------------------------------------ drop v1 track fragments that lead nowhere
def touches(net, pos, layerset, skip):
    for f in b.GetFootprints():
        for pd in f.Pads():
            if pd.GetNetname() == net and any(pd.IsOnLayer(L) for L in layerset) and pd.HitTest(pos, 0):
                return True
    for o in b.GetTracks():
        if o.m_Uuid.AsString() == skip or o.GetNetname() != net: continue
        if o.Type() == pcbnew.PCB_VIA_T:
            if (o.GetPosition() - pos).EuclideanNorm() < FromMM(0.05) or o.HitTest(pos, 0): return True
        elif any(o.IsOnLayer(L) for L in layerset) and ((o.GetStart() - pos).EuclideanNorm() < FromMM(0.05) or (o.GetEnd() - pos).EuclideanNorm() < FromMM(0.05)):
            return True
    return False
while True:
    dead = []
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            k, nm, pos = t.m_Uuid.AsString(), t.GetNetname(), t.GetPosition()
            ok = (touches(nm, pos, (pcbnew.F_Cu, pcbnew.B_Cu), k) if nm == 'GND'      # GND vias will meet the planes
                  else touches(nm, pos, (pcbnew.F_Cu,), k) and touches(nm, pos, (pcbnew.B_Cu,), k))
            if not ok: dead.append(t)
        elif not (touches(t.GetNetname(), t.GetStart(), (t.GetLayer(),), t.m_Uuid.AsString()) and touches(t.GetNetname(), t.GetEnd(), (t.GetLayer(),), t.m_Uuid.AsString())):
            dead.append(t)
    if not dead: break
    for t in dead: b.Remove(t)

# ------------------------------------------------------------------ outline
def seg(a, bpt):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts)
    s.SetStart(V(FromMM(a[0]), FromMM(a[1]))); s.SetEnd(V(FromMM(bpt[0]), FromMM(bpt[1])))
    s.SetWidth(FromMM(0.1)); b.Add(s)
pts = [(100, 100), (200, 100), (200, 200), (100, 200)]
for i in range(4):
    seg(pts[i], pts[(i + 1) % 4])

b.Save(OUT)
print('saved', OUT, len(b.GetFootprints()), 'footprints', len(b.GetTracks()), 'tracks/vias')
