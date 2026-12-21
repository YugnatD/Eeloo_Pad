#!/usr/bin/env python3
"""Build kicad_v2/thr (carte des gaz) schematic: one flat sheet, parts copied from the v1 control_module.

Contents: RV1 throttle slider (ALPS RS60112A6A0C dual / Bourns PTA6043, footprint takes both, same pin numbers
linked on the PCB) and J26 THROTTLE (JST EH 3 pins, same part and pinout as J11 on the main board -> 1:1 cable):
  1 +3.3V   2 THROTTLE_IN (wiper)   3 GND
Slider ends as in v1: pin 3 (+3.3V) at the top end, pin 1 (GND) at the bottom end -> pushing up = more throttle.
The ESD / RC filter and the pull-down stay on the main board (R/C on THROTTLE_IN there).
Usage: make_thr_sch.py <repo_root> [out_dir (default kicad_v2/thr)]
"""
import sys, os, uuid
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sexp import *

ROOT = sys.argv[1]
V1 = os.path.join(ROOT, 'Kicad')
TOP = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, 'kicad_v2', 'thr')
PROJ = 'thr'
U = lambda: Q(str(uuid.uuid4()))
UID = lambda k: str(uuid.uuid5(uuid.NAMESPACE_URL, 'eeloo-v2-thr:' + k))

v1 = parse(open(os.path.join(V1, 'control_module.kicad_sch')).read())
v1sym = {propval(s, 'Reference'): s for s in find(v1, 'symbol')}
ROOT_UUID = UID('root')

# ---------------------------------------------------------------- empty sheet + library symbols
c = [ 'kicad_sch', ['version', str(find1(v1, 'version')[1])], ['generator', Q('eeschema')],
      ['generator_version', Q('10.0')], ['uuid', Q(ROOT_UUID)], ['paper', Q('A3')],
      ['title_block', ['title', Q('Eeloo Pad v2 - carte des gaz')], ['rev', Q('2.0')]] ]
libsyms = ['lib_symbols']
c.append(libsyms)
need = ['Device:R_Potentiometer', 'Connector:Conn_01x03_Pin', 'power:GND']
for s in find(find1(v1, 'lib_symbols'), 'symbol'):
    if str(s[1]) in need:
        libsyms.append(parse(dump(s)))
for libfile, names in (('/usr/share/kicad/symbols/power.kicad_sym', ('+3.3V', '+5V', 'PWR_FLAG')),
                       ('/usr/share/kicad/symbols/Connector_Generic.kicad_sym', ())):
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
    if name in ('GND', '+3.3V', '+5V'):
        power(name, end, side)
    else:
        ang, just = ('180', 'right') if side == 'L' else ('0', 'left')
        if side in ('U', 'D'): ang, just = ('90', 'left') if side == 'U' else ('270', 'right')
        c.append(['label', Q(name), ['at', str(end[0]), str(end[1]), ang],
                  ['effects', ['font', ['size', '1.27', '1.27']], ['justify', just, 'bottom']], ['uuid', U()]])

def text(t, x, y, size='1.27'):
    c.append(['text', Q(t.replace('\n', '\\n')), ['exclude_from_sim', 'no'], ['at', str(x), str(y), '0'],
              ['effects', ['font', ['size', size, size]], ['justify', 'left', 'top']], ['uuid', U()]])

# ---------------------------------------------------------------- slider + connector
text('CARTE DES GAZ : curseur 60 mm, relié à la carte mère (J11) par un câble JST EH 3 broches 1:1', 20.32, 22.86, '2')
rv = copy_part('RV1', 'RV1', 76.2, 63.5, dnp=False)
net(rv, '3', '+3.3V'); net(rv, '1', 'GND'); net(rv, '2', 'THROTTLE_IN')
j = copy_part('J11', 'J26', 127.0, 63.5, value='THROTTLE', desc='Throttle cable to the main board J11 (JST EH 3, 1:1)', dnp=False)
net(j, '1', '+3.3V'); net(j, '2', 'THROTTLE_IN'); net(j, '3', 'GND')
for k, n in enumerate(('+3.3V', 'GND')):            # supplied by the main board through J26
    xy = (165.1 + k * 7.62, 63.5)
    power(n, xy, 'D' if n == 'GND' else 'U'); power(n, xy, 'U' if n == 'GND' else 'D', flag=True)
text('J26 = même brochage que J11 sur la carte mère : 1 +3,3V  2 THROTTLE_IN (curseur)  3 GND\n'
     'RV1 : broche 3 (+3,3V) en haut, broche 1 (GND) en bas -> curseur vers le haut = plus de gaz (comme en v1).\n'
     'Protection ESD / filtre RC / pull-down sur la carte mère.  Empreinte double ALPS RS60112 / Bourns PTA6043 :\n'
     'pads de même numéro reliés sur le PCB (pistes de l\'ALPS en parallèle).', 20.32, 88.9)

c.append(['sheet_instances', ['path', Q('/'), ['page', Q('1')]]])
c.append(['embedded_fonts', 'no'])

# ---------------------------------------------------------------- project files
os.makedirs(TOP, exist_ok=True)
open(os.path.join(TOP, 'thr.kicad_sch'), 'w').write(dump(c) + '\n')
pro = open(os.path.join(ROOT, 'kicad_v2', 'main', 'main.kicad_pro')).read().replace('"main.kicad_pro"', '"thr.kicad_pro"')
if not os.path.exists(os.path.join(TOP, 'thr.kicad_pro')):
    open(os.path.join(TOP, 'thr.kicad_pro'), 'w').write(pro)
for f in ('fp-lib-table', 'sym-lib-table'):
    open(os.path.join(TOP, f), 'w').write(open(os.path.join(ROOT, 'kicad_v2', 'main', f)).read())
print('written', os.path.join(TOP, 'thr.kicad_sch'))
