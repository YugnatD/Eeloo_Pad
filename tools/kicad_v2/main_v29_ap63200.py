#!/usr/bin/env python3
"""Main board v2.9 (2026-12-26): second source for the 3.3 V regulator U7, schematic and board.

AP63203 (fixed 3.3 V) and AP63200 (adjustable, 500 kHz) share the same pinout.  FB (pin 1) was wired straight to +3.3V;
it now goes through R154, with R155 to GND and C131 across R154 (datasheet DS41326, figure 20 and table 1):

    fitted      U7        L1        R154     R155         C131
    default     AP63203   3.6 uH    0 ohm    not fitted   not fitted
    second      AP63200   6.8 uH    75k      24k          220 pF       Vout = 0.8 x (1 + 75/24) = 3.30 V

The order files of the second version are made by main_ap63200_fab.py.
On the board: the +3.3V track from L1 no longer crosses pad 1, it goes below the three new parts; C59, C60 and C63 move to
the right (columns of C58), C62 0.6 mm to the left, their GND vias follow.  Refill the zones afterwards.
Usage: python3 -I main_v29_ap63200.py <in.kicad_sch> <out.kicad_sch> <in.kicad_pcb> <out.kicad_pcb>
"""
import re
import sys
import uuid

import pcbnew
from pcbnew import FromMM as F, VECTOR2I as V

s_in, s_out, p_in, p_out = sys.argv[1:5]
NS = uuid.UUID('87d8adc5-e437-42ec-8acd-9927ea10cd99')          # root sheet: same result at each run
uid = lambda name: str(uuid.uuid5(NS, 'v29-' + name))
NEW = {'R154': ('0', 'Resistor', '0603WAF0000T5E', 'UNI-ROYAL', 'C21189', False),
       'R155': ('24k', 'Resistor', '0603WAF2402T5E', 'UNI-ROYAL', 'C23352', True),
       'C131': ('220pF', 'Unpolarized capacitor', 'CL10B221KB8NNNC', 'Samsung Electro-Mechanics', 'C1603', True)}

# ------------------------------------------------------------------ schematic
t = open(s_in, encoding='utf8').read()
assert not any(f'"{r}"' in t for r in NEW), 'already done'


def symbol(ref):
    i = t.index(f'(property "Reference" "{ref}"')
    a = t.rindex('\n\t(symbol\n', 0, i)
    return t[a:t.index('\n\t)\n', i) + 3]


def clone(src, new, x, y, rot, texts=None, justify='left'):
    """copy of the symbol src at x, y; every property on the symbol except the visible ones given in texts"""
    s = symbol(src)
    s = re.sub(r'\(uuid "([^"]+)"\)', lambda m: f'(uuid "{uid(new + m.group(1))}")', s)
    s = re.sub(r'(\(lib_id "[^"]+"\)\s*\(at )[^)]*', lambda m: f'{m.group(1)}{x:g} {y:g} {rot}', s, count=1)
    s = s.replace(f'"{src}"', f'"{new}"')
    ox, oy = map(float, re.search(r'\(at ([\d.]+) ([\d.]+)', symbol(src)).groups())

    def place(m):
        name, px, py, pr = m.group(2), float(m.group(4)), float(m.group(5)), m.group(6)
        if texts is None:
            px, py = px - ox + x, py - oy + y
        elif name in texts:
            px, py = texts[name]; pr = '90' if rot == 90 else '0'
        else:
            px, py = x, y
        return f'{m.group(1)}{name}{m.group(3)}{px:g} {py:g} {pr}'
    s = re.sub(r'(\(property ")([^"]+)(" "[^"]*"\s*\(at )(-?[\d.]+) (-?[\d.]+) (\d+)', place, s)
    if texts is not None:
        val, desc, mpn, man, lcsc, dnp = NEW[new]
        for k, v in (('Value', val), ('Description', desc), ('Manufacturer_Part_Number', mpn), ('Manufacturer_Name', man), ('LCSC Part', lcsc)):
            s, n = re.subn(rf'(\(property "{k}" ")[^"]*"', lambda m: f'{m.group(1)}{v}"', s); assert n == 1, (new, k)
        if dnp:
            assert s.count('(dnp no)') == 1; s = s.replace('(dnp no)', '(dnp yes)')
        s = re.sub(r'\n\t\t\t\t\(justify [^)]*\)', '', s)
        for k in texts if justify else ():
            i = s.index(f'(property "{k}"'); j = s.index('\n\t\t\t)', s.index('(effects', i))
            s = s[:j] + f'\n\t\t\t\t(justify {justify})' + s[j:]
    return s


wire = lambda n, a, b: (f'\n\t(wire\n\t\t(pts\n\t\t\t(xy {a[0]:g} {a[1]:g})\n\t\t\t(xy {b[0]:g} {b[1]:g})\n\t\t)\n\t\t(stroke\n\t\t\t(width 0)\n'
                        f'\t\t\t(type default)\n\t\t)\n\t\t(uuid "{uid("w" + n)}")\n\t)')
dot = lambda n, x, y: f'\n\t(junction\n\t\t(at {x:g} {y:g})\n\t\t(diameter 0)\n\t\t(color 0 0 0 0)\n\t\t(uuid "{uid("j" + n)}")\n\t)'
for u in ('889d180c-c604-48d7-a40e-b6fda208a17b', 'd969963f-362a-41c1-b5e7-3a178d84beb6'):       # FB straight to +3.3V
    i = t.index(f'(uuid "{u}")'); a = t.rindex('\n\t(wire', 0, i); t = t[:a] + t[t.index('\n\t)', i) + 3:]
note = ("Seconde source de U7, meme empreinte :\\n- AP63203 (monte) : R154 = 0, L1 = 3,6uH, sans R155 ni C131\\n"
        "- AP63200 : R154 = 75k, R155 = 24k, C131 = 220pF, L1 = 6,8uH")
add = ''.join((
    clone('R130', 'R154', 246.38, 143.51, 0, {'Reference': (243.84, 142.24), 'Value': (243.84, 144.78)}, 'right'),
    clone('R130', 'R155', 246.38, 151.13, 0, {'Reference': (248.92, 152.4), 'Value': (248.92, 154.94)}),
    clone('C63', 'C131', 237.49, 156.21, 90, {'Reference': (237.49, 150.5), 'Value': (237.49, 152.9)}, None),
    clone('#PWR086', '#PWR909', 246.38, 154.94, 0), clone('#PWR089', '#PWR910', 229.87, 156.21, 0),
    wire('1', (229.87, 144.78), (231.14, 144.78)), wire('2', (231.14, 144.78), (231.14, 147.32)),
    wire('3', (231.14, 147.32), (241.3, 147.32)), wire('4', (241.3, 147.32), (246.38, 147.32)), wire('5', (241.3, 147.32), (241.3, 156.21)), wire('6', (229.87, 156.21), (233.68, 156.21)),
    dot('1', 241.3, 147.32), dot('2', 246.38, 147.32),
    f'\n\t(label "BUCK33_FB"\n\t\t(at 231.14 147.32 0)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify left bottom)\n\t\t)\n\t\t(uuid "{uid("l1")}")\n\t)',
    f'\n\t(text "{note}"\n\t\t(exclude_from_sim no)\n\t\t(at 177.8 163.83 0)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify left bottom)\n\t\t)\n\t\t(uuid "{uid("t1")}")\n\t)'))
i = t.index('\n\t(sheet\n') if '\n\t(sheet\n' in t else t.index('\n\t(sheet_instances')
open(s_out, 'w', encoding='utf8').write(t[:i] + add + t[i:])

# ------------------------------------------------------------------ board
b = pcbnew.LoadBoard(p_in); keep = []
P = lambda x, y: V(F(x), F(y))
fp = b.FindFootprintByReference
FC = pcbnew.F_Cu
n0 = b.GetNetCount(); fb = pcbnew.NETINFO_ITEM(b, '/BUCK33_FB'); b.Add(fb)
near = lambda p, x, y: abs(p.x - F(x)) < F(.02) and abs(p.y - F(y)) < F(.02)
inside = lambda p, q: q[0] <= p.x / 1e6 <= q[2] and q[1] <= p.y / 1e6 <= q[3]


def drop(net, box, count):
    """tracks of the net with both ends in the box"""
    r = [k for k in b.GetTracks() if k.GetClass() == 'PCB_TRACK' and k.GetLayer() == FC and k.GetNetname() == net and inside(k.GetStart(), box) and inside(k.GetEnd(), box)]
    assert len(r) == count, (net, box, len(r))
    for k in r: b.Remove(k); keep.append(k)


def track(net, w, *pts):
    for a, c in zip(pts, pts[1:]):
        k = pcbnew.PCB_TRACK(b); k.SetStart(P(*a)); k.SetEnd(P(*c)); k.SetWidth(F(w)); k.SetLayer(FC); k.SetNet(b.FindNet(net) if isinstance(net, str) else net); b.Add(k)


def via(x, y):
    v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetDrill(F(.3)); v.SetWidth(F(.6)); v.SetNet(b.FindNet('GND')); b.Add(v)


def move_via(x, y, x2, y2):
    """new via and old one removed: a via moved in place kept its old connections and took the +3.3V net"""
    v = [k for k in b.GetTracks() if k.GetClass() == 'PCB_VIA' and k.GetNetname() == 'GND' and near(k.GetPosition(), x, y)]
    assert len(v) == 1 and v[0].GetDrillValue() == F(.3), (x, y, len(v)); b.Remove(v[0]); keep.append(v[0]); via(x2, y2)


def ref(f, x, y, a):
    r = f.Reference(); r.SetPosition(P(x, y)); r.SetTextAngleDegrees(a)


drop('+3.3V', (149.5, 144.9, 168.3, 149.8), 15)
drop('GND', (159.5, 149.1, 164.2, 149.5), 5)
drop('Net-(U7-BST)', (156.7, 146.4, 156.9, 148.9), 1)
drop('Net-(U7-SW)', (154.5, 148.15, 155.2, 148.85), 2)
for r, x, y in (('C60', 164.084, None), ('C59', 166.421, None), ('C63', 168.45, 148.34), ('C62', 155.35, None)):
    f = fp(r); f.SetPosition(V(F(x), F(y) if y else f.GetPosition().y))
x1 = fp('U7').FindPadByNumber('1').GetPosition().x / 1e6                      # R154 right below pad 1
X = {'R155': x1 - 1.55, 'R154': x1, 'C131': x1 + 1.55}
for r, src in (('R154', 'R8'), ('R155', 'R8'), ('C131', 'C61')):
    val, desc, mpn, man, lcsc, dnp = NEW[r]
    assert fp(src).GetLayer() == FC
    f = fp(src).Duplicate(False).Cast(); f.SetReference(r); f.SetValue(val); f.SetDNP(dnp)
    for k, v in (('Description', desc), ('Manufacturer_Part_Number', mpn), ('Manufacturer_Name', man), ('LCSC Part', lcsc)): f.SetField(k, v)
    f.SetPath(pcbnew.KIID_PATH('/' + uid(r + re.search(r'\(uuid "([^"]+)"\)', symbol('C63' if r[0] == 'C' else 'R130')).group(1))))
    f.SetSheetname('/'); f.SetSheetfile('main.kicad_sch')
    f.SetPosition(P(X[r], 148.5))
    f.SetOrientationDegrees({'R154': 90, 'R155': 270, 'C131': 90}[r])          # R155.1 = FB (top), R154.1 and C131.1 = +3.3V (bottom)
    f.FindPadByNumber('1').SetNet(b.FindNet('+3.3V') if r != 'R155' else fb)
    f.FindPadByNumber('2').SetNet(fb if r != 'R155' else b.FindNet('GND'))
    b.Add(f); ref(f, X[r], 155, 90)
    if not f.Models().size():                                                  # R8 has no 3D model
        for m in fp('R130').Models(): f.Models().push_back(m)
fp('U7').FindPadByNumber('1').SetNet(fb)
ref(fp('C60'), 164.084, 153.6, 90); ref(fp('C59'), 166.421, 153.6, 90); ref(fp('C63'), 168.45, 152.9, 90); ref(fp('C62'), 154.9, 150.2, 0)
# GND vias first: a +3.3V track drawn over them would give them its net
move_via(159.2, 151.0, 169.55, 149.2); move_via(161.7, 151.2, 166.421, 151.2)
# +3.3V from L1, below the new parts, to C60, C59, C63
track('+3.3V', .8, (149.84, 146.4), (154.64, 151.2), (161.6, 151.2), (162.4, 150.4), (162.4, 147.0), (163.32, 146.08), (166.421, 146.08))
track('+3.3V', .5, (166.421, 146.08), (167.98, 146.08), (168.15, 146.25), (168.45, 146.55), (168.45, 147.48))
track('+3.3V', .5, (X['R154'], 149.41), (X['R154'], 151.2)); track('+3.3V', .5, (X['C131'], 149.36), (X['C131'], 151.2))
track(fb, .25, (x1, 146.0), (x1, 147.61)); track(fb, .25, (X['R155'], 147.61), (X['C131'], 147.61))
track('Net-(U7-BST)', .2, (156.81, 146.48), (156.21, 147.08), (156.21, 148.78))
track('Net-(U7-SW)', .5, (154.61, 148.21), (154.61, 148.78))
track('GND', .5, (164.084, 149.2), (169.55, 149.2)); track('GND', .4, (X['R155'], 149.41), (157.2, 150.2))
via(157.2, 150.2)
z = [d for d in b.GetDrawings() if d.GetClass() == 'PCB_TEXT' and d.GetText() == 'EELOO PAD MAIN v2.8']
assert len(z) == 1; z[0].SetText('EELOO PAD MAIN v2.9')
for x, y in ((169.55, 149.2), (166.421, 151.2), (157.2, 150.2)):
    assert [k.GetNetname() for k in b.GetTracks() if k.GetClass() == 'PCB_VIA' and near(k.GetPosition(), x, y)] == ['GND'], (x, y)
b.Save(p_out)
