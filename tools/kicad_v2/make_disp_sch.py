#!/usr/bin/env python3
"""Build kicad_v2/disp (carte afficheurs) schematic from the v1 project.

The 6 v1 display sheets (seg_4x14_module.kicad_sch: HT16K33A + 2 x FJ5241AH 14-segment, address diode +
resistors, 100n / 22 uF) are reused as they are, with their v1 references (U1-U6, LED26-LED37, ...) and the v1
address straps (A?_1 - A?_2 links drawn on the parent sheet):
    seg_4x14_module  U1 0x70   seg_4x14_module1 U4 0x71   seg_4x14_module2 U5 0x72
    seg_4x14_module3 U2 0x73   seg_4x14_module4 U3 0x74   seg_4x14_module5 U6 0x75
Added: J25 BUS_DISP (IDC 2x3, same pinout as J22 on the main board: 1-2 +5V, 3-4 GND, 5 SDA 5 V, 6 SCL 5 V)
and PWR_FLAGs (supply comes through J25).
Usage: make_disp_sch.py <repo_root> [out_dir (default kicad_v2/disp)]
"""
import sys, os, uuid
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sexp import *

ROOT = sys.argv[1]
V1 = os.path.join(ROOT, 'Kicad')
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, 'kicad_v2', 'disp')
PROJ = 'disp'
U = lambda: Q(str(uuid.uuid4()))
UID = lambda k: str(uuid.uuid5(uuid.NAMESPACE_URL, 'eeloo-v2-disp:' + k))
ROOT_UUID = UID('root')
V1_PATH = '/87d8adc5-e437-42ec-8acd-9927ea10cd99/72870131-4c53-4694-a81e-2f5e4bf49b98/'   # v1 root / control_module

v1 = parse(open(os.path.join(V1, 'control_module.kicad_sch')).read())
c = ['kicad_sch', ['version', str(find1(v1, 'version')[1])], ['generator', Q('eeschema')],
     ['generator_version', Q('10.0')], ['uuid', Q(ROOT_UUID)], ['paper', Q('A3')],
     ['title_block', ['title', Q('Eeloo Pad v2 - afficheurs')], ['rev', Q('2.0')]]]
libsyms = ['lib_symbols']
c.append(libsyms)
for libfile, names in (('/usr/share/kicad/symbols/power.kicad_sym', ('+5V', 'GND', 'PWR_FLAG')),
                       ('/usr/share/kicad/symbols/Connector_Generic.kicad_sym', ('Conn_02x03_Odd_Even',))):
    lib = parse(open(libfile).read())
    nick = os.path.basename(libfile).split('.')[0]
    for nm in names:
        s = parse(dump([x for x in find(lib, 'symbol') if x[1] == nm][0])); s[1] = Q(nick + ':' + nm)
        libsyms.append(s)

# ---------------------------------------------------------------- the 6 display sheets + their parent wiring
sheets = [parse(dump(s)) for s in find(v1, 'sheet') if 'seg_4x14' in propval(s, 'Sheetname')]
assert len(sheets) == 6
page = {}
for k, s in enumerate(sorted(sheets, key=lambda s: propval(s, 'Sheetname'))):
    page[propval(s, 'Sheetname')] = str(k + 2)
for s in sheets:
    s[:] = [e for e in s if not (isinstance(e, list) and e[0] == 'instances')]
    s.append(['instances', ['project', Q(PROJ), ['path', Q('/' + ROOT_UUID), ['page', Q(page[propval(s, 'Sheetname')])]]]])
    c.append(s)
plus5 = []
inbox = lambda x, y: 315 <= x <= 385 and 20 <= y <= 152
for e in v1:
    if not isinstance(e, list): continue
    if e[0] == 'wire':
        pts = [(float(p[1]), float(p[2])) for p in find(find1(e, 'pts'), 'xy')]
        if all(inbox(*p) for p in pts): c.append(parse(dump(e)))
    elif e[0] == 'no_connect' and inbox(float(find1(e, 'at')[1]), float(find1(e, 'at')[2])):
        c.append(parse(dump(e)))
    elif e[0] == 'label' and str(e[1]) in ('+5V', 'I2C1_SDA_50', 'I2C1_SCL_50') \
            and inbox(float(find1(e, 'at')[1]), float(find1(e, 'at')[2])):
        if str(e[1]) == '+5V':                 # v1 local label -> power symbol (+5V comes from J25)
            plus5.append((float(find1(e, 'at')[1]), float(find1(e, 'at')[2])))
        else:
            c.append(parse(dump(e)))

# ---------------------------------------------------------------- bus connector J25 + power flags
lib_pins = {str(find1(p, 'number')[1]): at(p) for sub in find([x for x in find(libsyms, 'symbol')
            if x[1] == 'Connector_Generic:Conn_02x03_Odd_Even'][0], 'symbol') for p in find(sub, 'pin')}
JX, JY = 254.0, 76.2
def pn(name, val, x, y, hide=False, just=None):
    n = ['property', Q(name), Q(val), ['at', str(x), str(y), '0']]
    if hide: n.append(['hide', 'yes'])
    eff = ['effects', ['font', ['size', '1.27', '1.27']]]
    if just: eff.append(['justify', just])
    return n + [eff]
IDC3 = 'Connector_IDC:IDC-Header_2x03_P2.54mm_Vertical'
j = ['symbol', ['lib_id', Q('Connector_Generic:Conn_02x03_Odd_Even')], ['at', str(JX), str(JY), '0'], ['unit', '1'],
     ['exclude_from_sim', 'no'], ['in_bom', 'yes'], ['on_board', 'yes'], ['dnp', 'no'], ['uuid', Q(UID('J25'))],
     pn('Reference', 'J25', JX, JY - 7.62), pn('Value', 'BUS_DISP', JX, JY + 7.62), pn('Footprint', IDC3, JX, JY, True),
     pn('Datasheet', '', JX, JY, True), pn('Description', 'Bus 5 V afficheurs (nappe IDC 2x3 vers J22 carte mère)', JX, JY, True),
     pn('LCSC Part', 'C492441', JX, JY, True), pn('Manufacturer_Part_Number', 'BH254V-6P', JX, JY, True),
     pn('Manufacturer_Name', 'BOOMELE', JX, JY, True)]
j += [['pin', Q(p), ['uuid', U()]] for p in sorted(lib_pins, key=int)]
j.append(['instances', ['project', Q(PROJ), ['path', Q('/' + ROOT_UUID), ['reference', Q('J25')], ['unit', '1']]]])
c.append(j)

def wire(p1, p2):
    c.append(['wire', ['pts', ['xy', str(p1[0]), str(p1[1])], ['xy', str(p2[0]), str(p2[1])]],
              ['stroke', ['width', '0'], ['type', 'default']], ['uuid', U()]])
pwr_n = [1]
def power(name, xy, rot, flag=False):
    r = '#PWR%03d' % pwr_n[0]; pwr_n[0] += 1
    lib_id = 'power:' + ('PWR_FLAG' if flag else name)
    c.append(['symbol', ['lib_id', Q(lib_id)], ['at', str(xy[0]), str(xy[1]), rot], ['unit', '1'],
              ['exclude_from_sim', 'no'], ['in_bom', 'yes'], ['on_board', 'yes'], ['dnp', 'no'], ['uuid', U()],
              pn('Reference', r, xy[0], xy[1], True), pn('Value', 'PWR_FLAG' if flag else name, xy[0], xy[1] - 3.81),
              pn('Footprint', '', xy[0], xy[1], True), pn('Datasheet', '', xy[0], xy[1], True),
              pn('Description', '', xy[0], xy[1], True), ['pin', Q('1'), ['uuid', U()]],
              ['instances', ['project', Q(PROJ), ['path', Q('/' + ROOT_UUID), ['reference', Q(r)], ['unit', '1']]]]])
def label(name, xy, ang, just):
    c.append(['label', Q(name), ['at', str(xy[0]), str(xy[1]), ang],
              ['effects', ['font', ['size', '1.27', '1.27']], ['justify', just, 'bottom']], ['uuid', U()]])

for p, n in {'1': '+5V', '2': '+5V', '3': 'GND', '4': 'GND', '5': 'I2C1_SDA_50', '6': 'I2C1_SCL_50'}.items():
    px, py, ang = lib_pins[p]
    xy = (round(JX + px, 2), round(JY - py, 2))
    left = int(ang) == 0                       # pin pointing right = on the left side of the body
    end = (round(xy[0] + (-5.08 if left else 5.08), 2), xy[1])
    wire(xy, end)
    if n == 'GND':
        power('GND', end, '0')
    elif n == '+5V':
        pass                                   # +5V power symbol below (pins 1-2 joined)
    else:
        label(n, end, '180' if left else '0', 'right' if left else 'left')
for xy in plus5:
    power('+5V', xy, '0')
p1, p2 = [(round(JX + lib_pins[q][0] + (-5.08 if q == '1' else 5.08), 2), round(JY - lib_pins[q][1], 2)) for q in '12']
power('+5V', p2, '0')
xy = p1
power('+5V', xy, '0'); power('PWR_FLAG', (xy[0] - 5.08, xy[1]), '0', flag=True); wire((xy[0] - 5.08, xy[1]), xy)
g = (round(JX + lib_pins['3'][0] - 5.08, 2), round(JY - lib_pins['3'][1], 2))
power('PWR_FLAG', (g[0] - 5.08, g[1]), '180', flag=True); wire((g[0] - 5.08, g[1]), g)

c.append(['text', Q('BUS 5 V vers la carte mère (J22) : IDC 2x3\\n1-2 +5V  3-4 GND  5 SDA (5 V, après TCA9617)  6 SCL (5 V)\\n'
               'Pull-ups I2C 5 V sur la carte mère.\\n'
               'HT16K33 : U1 0x70 (haut gauche)  U4 0x71 (haut droite)\\n'
               '          U2 0x73  U5 0x72  U3 0x74  U6 0x75 (bas, de gauche à droite)'),
          ['exclude_from_sim', 'no'], ['at', '236.22', '96.52', '0'],
          ['effects', ['font', ['size', '1.27', '1.27']], ['justify', 'left', 'top']], ['uuid', U()]])
c.append(['sheet_instances', ['path', Q('/'), ['page', Q('1')]]])
c.append(['embedded_fonts', 'no'])

# ---------------------------------------------------------------- files
os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, 'disp.kicad_sch'), 'w').write(dump(c) + '\n')
sub = parse(open(os.path.join(V1, 'seg_4x14_module.kicad_sch')).read())
sheet_ids = {str(find1(s, 'uuid')[1]) for s in sheets}
def fix(x):
    if not isinstance(x, list): return
    if x and x[0] == 'instances':
        keep = []
        for pr in find(x, 'project'):
            if str(pr[1]) != 'Eeloo_Pad': continue
            for pa in find(pr, 'path'):
                sid = str(pa[1])[len(V1_PATH):]
                assert str(pa[1]).startswith(V1_PATH) and sid in sheet_ids, pa[1]
                pa[1] = Q('/' + ROOT_UUID + '/' + sid)
            pr[1] = Q(PROJ); keep.append(pr)
        x[:] = ['instances'] + keep
        return
    for e in x: fix(e)
fix(sub)
open(os.path.join(OUT, 'seg_4x14_module.kicad_sch'), 'w').write(dump(sub) + '\n')
pro = open(os.path.join(ROOT, 'kicad_v2', 'main', 'main.kicad_pro')).read().replace('"main.kicad_pro"', '"disp.kicad_pro"')
if not os.path.exists(os.path.join(OUT, 'disp.kicad_pro')):
    open(os.path.join(OUT, 'disp.kicad_pro'), 'w').write(pro)
for f in ('fp-lib-table', 'sym-lib-table'):
    open(os.path.join(OUT, f), 'w').write(open(os.path.join(ROOT, 'kicad_v2', 'main', f)).read())
print('written', os.path.join(OUT, 'disp.kicad_sch'))
