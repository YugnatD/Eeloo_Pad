#!/usr/bin/env python3
"""Build kicad_v2/io (carte arrière) schematic: fixed USB-C (PC) and 12 V jack on the rear wall of the case.

  J27 USB-C receptacle, R121/R122 CC pull-downs (moved from the main board), U13 USBLC6 ESD
  J28 DC-005 jack 12 V (centre +)
  J29 JST EH 4 -> main J1 (1:1): 1 VBUS_USB  2 USB_DM  3 USB_DP  4 GND   (twist 2 and 3, short cable)
  J30 JST VH 2 -> main J45 (1:1): 1 +12V  2 GND
Fuses F1 (USB) and F2 (12 V) stay on the main board.
Usage: make_io_sch.py <repo_root> [out_dir (default kicad_v2/io)]
"""
import sys, os, uuid
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sexp import *

ROOT = sys.argv[1]
V1 = os.path.join(ROOT, 'Kicad')
TOP = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, 'kicad_v2', 'io')
PROJ = 'io'
U = lambda: Q(str(uuid.uuid4()))
UID = lambda k: str(uuid.uuid5(uuid.NAMESPACE_URL, 'eeloo-v2-io:' + k))

v1 = parse(open(os.path.join(V1, 'Eeloo_Pad.kicad_sch')).read())
v1sym = {propval(s, 'Reference'): s for s in find(v1, 'symbol')}
ROOT_UUID = UID('root')

# ---------------------------------------------------------------- empty sheet + library symbols
c = [ 'kicad_sch', ['version', str(find1(v1, 'version')[1])], ['generator', Q('eeschema')],
      ['generator_version', Q('10.0')], ['uuid', Q(ROOT_UUID)], ['paper', Q('A3')],
      ['title_block', ['title', Q('Eeloo Pad v2 - carte arrière USB / 12 V')], ['rev', Q('2.0')]] ]
libsyms = ['lib_symbols']
c.append(libsyms)
need = ['Connector:USB_C_Receptacle_USB2.0_16P', 'Connector:Barrel_Jack', 'Power_Protection:USBLC6-2SC6', 'Device:R', 'power:GND']
for s in find(find1(v1, 'lib_symbols'), 'symbol'):
    if str(s[1]) in need:
        libsyms.append(parse(dump(s)))
for libfile, names in (('/usr/share/kicad/symbols/power.kicad_sym', ('+12V', 'PWR_FLAG')),
                       ('/usr/share/kicad/symbols/Connector.kicad_sym', ('Conn_01x04_Pin', 'Conn_01x02_Pin'))):
    lib = parse(open(libfile).read())
    nick = os.path.basename(libfile).split('.')[0]
    for nm in names:
        s = parse(dump([x for x in find(lib, 'symbol') if x[1] == nm][0])); s[1] = Q(nick + ':' + nm)
        libsyms.append(s)

def lib_pins(lib_id):
    for s in find(libsyms, 'symbol'):
        if s[1] == lib_id:
            return {str(find1(p, 'number')[1]): at(p) for sub in find(s, 'symbol') for p in find(sub, 'pin')}
    raise KeyError(lib_id)

def pin_xy(s, num):
    ln = find1(s, 'lib_name')
    x, y, _ = at(s); px, py, ang = lib_pins(str((ln or find1(s, 'lib_id'))[1]))[num]
    return (round(x + px, 2), round(y - py, 2)), {0: 'L', 180: 'R', 270: 'U', 90: 'D'}[int(ang)]

def place(s, x, y):
    """put a (copied) symbol at (x,y), rotation 0, texts next to it."""
    a = find1(s, 'at'); a[1], a[2] = str(x), str(y)
    if len(a) > 3: a[3] = '0'
    s[:] = [e for e in s if not (isinstance(e, list) and e[0] in ('mirror', 'fields_autoplaced'))]
    for p in find(s, 'property'):
        pa = find1(p, 'at')
        if p[1] == 'Reference': pa[1], pa[2], pa[3] = str(x + 2.54), str(y - 1.27), '0'
        elif p[1] == 'Value': pa[1], pa[2], pa[3] = str(x + 2.54), str(y + 1.27), '0'
        else: pa[1], pa[2] = str(x), str(y)
        eff = find1(p, 'effects')
        if p[1] in ('Reference', 'Value') and eff is not None:
            eff[:] = [e for e in eff if not (isinstance(e, list) and e[0] == 'justify')] + [['justify', 'left']]

def copy_part(src_ref, refd, x, y, value=None, dnp=None, desc=None):
    s = parse(dump(v1sym[src_ref]))
    find1(s, 'uuid')[1] = Q(UID(refd))
    for pn in find(s, 'pin'): find1(pn, 'uuid')[1] = U()
    prop(s, 'Reference')[2] = Q(refd)
    if value: prop(s, 'Value')[2] = Q(value)
    if desc is not None and prop(s, 'Description'): prop(s, 'Description')[2] = Q(desc)
    if dnp is not None: find1(s, 'dnp')[1] = 'yes' if dnp else 'no'
    s[:] = [e for e in s if not (isinstance(e, list) and e[0] == 'instances')]
    s.append(['instances', ['project', Q(PROJ), ['path', Q('/' + ROOT_UUID), ['reference', Q(refd)], ['unit', '1']]]])
    place(s, x, y)
    c.append(s)
    return s

def texts(s, ref, val):
    """absolute positions of the Reference / Value texts."""
    for name, xy in (('Reference', ref), ('Value', val)):
        pa = find1(prop(s, name), 'at'); pa[1], pa[2] = str(round(xy[0], 2)), str(round(xy[1], 2))

def new_part(lib_id, refd, value, fp, x, y, extra=()):
    def pn(name, val, hide):
        n = ['property', Q(name), Q(val), ['at', str(x), str(y), '0']]
        if hide: n.append(['hide', 'yes'])
        n.append(['effects', ['font', ['size', '1.27', '1.27']]] + ([] if hide else [['justify', 'left']]))
        return n
    s = ['symbol', ['lib_id', Q(lib_id)], ['at', str(x), str(y), '0'], ['unit', '1'], ['exclude_from_sim', 'no'],
         ['in_bom', 'yes'], ['on_board', 'yes'], ['dnp', 'no'], ['uuid', Q(UID(refd))],
         pn('Reference', refd, False), pn('Value', value, False), pn('Footprint', fp, True),
         pn('Datasheet', '', True), pn('Description', '', True)] + [pn(k, v, True) for k, v in extra]
    s += [['pin', Q(p), ['uuid', U()]] for p in sorted(lib_pins(lib_id), key=int)]
    s.append(['instances', ['project', Q(PROJ), ['path', Q('/' + ROOT_UUID), ['reference', Q(refd)], ['unit', '1']]]])
    place(s, x, y)
    c.append(s)
    return s

pwr_n = [1]
def power(name, xy, side, flag=False):
    lib_id = 'power:' + ('PWR_FLAG' if flag else name)
    r = '#PWR%03d' % pwr_n[0]; pwr_n[0] += 1
    rot = ({'D': '0', 'U': '180', 'L': '270', 'R': '90'} if name == 'GND' and not flag else
           {'U': '0', 'D': '180', 'L': '90', 'R': '270'})[side]
    hide_val = side in ('L', 'R')
    def pn(k, v, hide, dy=0.0):
        n = ['property', Q(k), Q(v), ['at', str(xy[0]), str(round(xy[1] + dy, 2)), '0']]
        if hide: n.append(['hide', 'yes'])
        n.append(['effects', ['font', ['size', '1.27', '1.27']]])
        return n
    dy = 3.81 if (name == 'GND') == (side == 'D') else -3.81
    s = ['symbol', ['lib_id', Q(lib_id)], ['at', str(xy[0]), str(xy[1]), rot], ['unit', '1'], ['exclude_from_sim', 'no'],
         ['in_bom', 'yes'], ['on_board', 'yes'], ['dnp', 'no'], ['uuid', U()],
         pn('Reference', r, True), pn('Value', 'PWR_FLAG' if flag else name, hide_val, dy), pn('Footprint', '', True),
         pn('Datasheet', '', True), pn('Description', '', True), ['pin', Q('1'), ['uuid', U()]],
         ['instances', ['project', Q(PROJ), ['path', Q('/' + ROOT_UUID), ['reference', Q(r)], ['unit', '1']]]]]
    c.append(s)

def wire(p1, p2):
    c.append(['wire', ['pts', ['xy', str(p1[0]), str(p1[1])], ['xy', str(p2[0]), str(p2[1])]],
              ['stroke', ['width', '0'], ['type', 'default']], ['uuid', U()]])

STUB = 2.54
def net(s, pin, name):
    """short stub out of the pin, then a power symbol, a label or a no-connect."""
    xy, side = pin_xy(s, pin)
    if name == 'NC':
        c.append(['no_connect', ['at', str(xy[0]), str(xy[1])], ['uuid', U()]]); return
    dx, dy = {'L': (-STUB, 0), 'R': (STUB, 0), 'U': (0, -STUB), 'D': (0, STUB)}[side]
    end = (round(xy[0] + dx, 2), round(xy[1] + dy, 2))
    wire(xy, end)
    if name in ('GND', '+12V'):
        power(name, end, side)
    else:
        ang, just = ('180', 'right') if side == 'L' else ('0', 'left')
        if side in ('U', 'D'): ang, just = ('90', 'left') if side == 'U' else ('270', 'right')
        c.append(['label', Q(name), ['at', str(end[0]), str(end[1]), ang],
                  ['effects', ['font', ['size', '1.27', '1.27']], ['justify', just, 'bottom']], ['uuid', U()]])

def text(t, x, y, size='1.27'):
    c.append(['text', Q(t.replace('\n', '\\n')), ['exclude_from_sim', 'no'], ['at', str(x), str(y), '0'],
              ['effects', ['font', ['size', size, size]], ['justify', 'left', 'top']], ['uuid', U()]])

# ---------------------------------------------------------------- parts
def lcsc(s, mpn, code, man='JST'):
    for n, v in (('LCSC Part', code), ('Manufacturer_Part_Number', mpn), ('Manufacturer_Name', man)): prop(s, n)[2] = Q(v)
def orphans(s, used):
    for p in lib_pins(str((find1(s, 'lib_name') or find1(s, 'lib_id'))[1])):
        if p not in used: net(s, p, 'NC')
text('CARTE ARRIÈRE : prises fixes USB-C (PC) et 12 V, reliées à la carte mère par deux câbles internes', 20.32, 20.32, '2')
u = copy_part('J1', 'J27', 60.96, 71.12, value='USB-C PC'); texts(u, (50.8, 45.72), (50.8, 48.26))
pins = {'A4': 'VBUS_USB', 'A5': 'CC1', 'B5': 'CC2', 'A6': 'USB_DP', 'B6': 'USB_DP', 'A7': 'USB_DM', 'B7': 'USB_DM', 'A1': 'GND', 'S1': 'GND'}
done = set()
for p, n in pins.items():
    net(u, p, n); done.add(pin_xy(u, p)[0])
for p in lib_pins('Connector:USB_C_Receptacle_USB2.0_16P'):
    if pin_xy(u, p)[0] not in done: net(u, p, 'NC'); done.add(pin_xy(u, p)[0])
for k, (r, n) in enumerate((('R121', 'CC1'), ('R122', 'CC2'))):
    s = copy_part(r, r, 101.6 + 15.24 * k, 63.5); net(s, '1', n); net(s, '2', 'GND')
e = copy_part('U9', 'U13', 152.4, 63.5); texts(e, (160.02, 50.8), (160.02, 53.34))
for p, n in {'1': 'USB_DM', '6': 'USB_DM', '3': 'USB_DP', '4': 'USB_DP', '2': 'GND', '5': 'VBUS_USB'}.items(): net(e, p, n)
x = (('LCSC Part', ''), ('Manufacturer_Part_Number', ''), ('Manufacturer_Name', ''))
j = new_part('Connector:Conn_01x04_Pin', 'J29', 'USB vers J1', 'Connector_JST:JST_EH_B4B-EH-A_1x04_P2.50mm_Vertical', 195.58, 63.5, x)
lcsc(j, 'B4B-EH-A(LF)(SN)', 'C160258'); texts(j, (190.5, 53.34), (190.5, 55.88))
for p, n in {'1': 'VBUS_USB', '2': 'USB_DM', '3': 'USB_DP', '4': 'GND'}.items(): net(j, p, n)
d = copy_part('J45', 'J28', 60.96, 127.0, value='Jack 12V 5.5x2.1')
net(d, '1', '+12V'); net(d, '2', 'GND')
j = new_part('Connector:Conn_01x02_Pin', 'J30', '12V vers J45', 'Connector_JST:JST_VH_B2P-VH_1x02_P3.96mm_Vertical', 101.6, 127.0, x)
lcsc(j, 'B2P-VH(LF)(SN)', 'C160315'); texts(j, (96.52, 119.38), (96.52, 121.92))
net(j, '1', '+12V'); net(j, '2', 'GND')
for k, n in enumerate(('+12V', 'GND')):
    xy = (139.7 + k * 12.7, 127.0); power(n, xy, 'D' if n == 'GND' else 'U'); power(n, xy, 'U' if n == 'GND' else 'D', flag=True)
text('J29 -> J1 carte mère (câble EH 4 points 1:1) : 1 VBUS_USB  2 D-  3 D+  4 GND ; torsader D-/D+, câble court\n'
     'J30 -> J45 carte mère (câble VH 2 points 1:1) : 1 +12V  2 GND.  Fusibles F1 (USB) et F2 (12 V) sur la carte mère.', 20.32, 152.4)

c.append(['sheet_instances', ['path', Q('/'), ['page', Q('1')]]])
c.append(['embedded_fonts', 'no'])
os.makedirs(TOP, exist_ok=True)
open(os.path.join(TOP, 'io.kicad_sch'), 'w').write(dump(c) + '\n')
pro = open(os.path.join(ROOT, 'kicad_v2', 'main', 'main.kicad_pro')).read().replace('"main.kicad_pro"', '"io.kicad_pro"')
if not os.path.exists(os.path.join(TOP, 'io.kicad_pro')):
    open(os.path.join(TOP, 'io.kicad_pro'), 'w').write(pro)
for f in ('fp-lib-table', 'sym-lib-table'):
    open(os.path.join(TOP, f), 'w').write(open(os.path.join(ROOT, 'kicad_v2', 'main', f)).read())
print('written', os.path.join(TOP, 'io.kicad_sch'))
