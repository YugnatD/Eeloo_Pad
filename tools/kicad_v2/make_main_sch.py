#!/usr/bin/env python3
"""Build kicad_v2/main (carte mère) schematic from the v1 project in Kicad/.

- copies the shared library to kicad_v2/lib (3D paths -> ${KIPRJMOD}/../lib/STEP)
- copies root / navball / control / uC1 sheets to kicad_v2/main (project 'main')
- control_module: removes the 6 display sheets, the slider RV1, and the whole
  front-panel block (25 LEDs, 29 MX switches + pull-ups, 2 x PCA9535)
- adds: J20 BUS_TOP (IDC 2x5), J21 BUS_KEYPAD (IDC 2x5), J22 BUS_DISP (IDC 2x3),
  LED8 as status LED at the end of the chain, INT pull-ups, STAGE/JOY_BTN to GPIO22-24,
  J11 (throttle JST) populated.
Usage: make_main_sch.py <repo_root>
"""
import sys, os, shutil, uuid, re
sys.path.insert(0, os.path.dirname(__file__))
from sexp import *

ROOT = sys.argv[1]
V1 = os.path.join(ROOT, 'Kicad')
V2 = os.path.join(ROOT, 'kicad_v2')
LIB = os.path.join(V2, 'lib')
MAIN = os.path.join(V2, 'main')
U = lambda: Q(str(uuid.uuid4()))

# ---------------------------------------------------------------- library
if not os.path.exists(LIB):
    os.makedirs(LIB)
    shutil.copytree(os.path.join(V1, 'Eeloo_Pad.pretty'), os.path.join(LIB, 'Eeloo_Pad.pretty'))
    shutil.copytree(os.path.join(V1, 'STEP'), os.path.join(LIB, 'STEP'))
    shutil.copy(os.path.join(V1, 'Eeloo_Pad.kicad_sym'), LIB)
    for f in os.listdir(os.path.join(LIB, 'Eeloo_Pad.pretty')):
        p = os.path.join(LIB, 'Eeloo_Pad.pretty', f)
        t = open(p).read().replace('${KIPRJMOD}/STEP/', '${KIPRJMOD}/../lib/STEP/')
        open(p, 'w').write(t)

# ---------------------------------------------------------------- project
os.makedirs(MAIN, exist_ok=True)
for src, dst in [('Eeloo_Pad.kicad_sch', 'main.kicad_sch'), ('navball_module.kicad_sch', None),
                 ('control_module.kicad_sch', None), ('uC1.kicad_sch', None)]:
    t = open(os.path.join(V1, src)).read().replace('(project "Eeloo_Pad"', '(project "main"')
    open(os.path.join(MAIN, dst or src), 'w').write(t)
pro = open(os.path.join(V1, 'Eeloo_Pad.kicad_pro')).read().replace('"Eeloo_Pad.kicad_pro"', '"main.kicad_pro"')
open(os.path.join(MAIN, 'main.kicad_pro'), 'w').write(pro)
open(os.path.join(MAIN, 'fp-lib-table'), 'w').write(
    '(fp_lib_table\n  (version 7)\n  (lib (name "Eeloo_Pad")(type "KiCad")(uri "${KIPRJMOD}/../lib/Eeloo_Pad.pretty")(options "")(descr ""))\n)\n')
open(os.path.join(MAIN, 'sym-lib-table'), 'w').write(
    '(sym_lib_table\n  (version 7)\n  (lib (name "Eeloo_Pad")(type "KiCad")(uri "${KIPRJMOD}/../lib/Eeloo_Pad.kicad_sym")(options "")(descr ""))\n)\n')

# ---------------------------------------------------------------- control_module edit
CP = os.path.join(MAIN, 'control_module.kicad_sch')
c = parse(open(CP).read())

def pts(e):
    if e[0] == 'wire':
        return [(float(p[1]), float(p[2])) for p in find(find1(e, 'pts'), 'xy')]
    a = at(e)
    return [a[:2]] if a else []

def ref(e):
    return propval(e, 'Reference') if e[0] == 'symbol' else None

symbols = {ref(s): s for s in find(c, 'symbol')}
inst_path = str(find1(find1(find1(symbols['R124'], 'instances'), 'project'), 'path')[1])

KEEP_MOVE = ['LED8', 'C93', 'R124', 'R125', 'R126', 'R59', 'J46']
kept = {r: symbols[r] for r in KEEP_MOVE}
gnd_tpl = symbols['#PWR018']

# display sheets: pins, labels/wires/no-connects sitting on their pins
seg_boxes = []
for sh in find(c, 'sheet'):
    if 'seg_4x14' in propval(sh, 'Sheetname'):
        x, y, _ = at(sh); w, h = float(find1(sh, 'size')[1]), float(find1(sh, 'size')[2])
        seg_boxes.append((x - 3.0, x + 0.01, y, y + h))

def in_seg(p):
    return any(x0 <= p[0] <= x1 and y0 <= p[1] <= y1 for x0, x1, y0, y1 in seg_boxes)

BOTTOM = 162.0
vib = lambda p: p[0] > 228 and p[1] < 168   # vibration driver GND symbols just below the line
DEL_REF = {'RV1', '#PWR263'}
removed = []
new = []
for e in c:
    if not isinstance(e, list):
        new.append(e); continue
    h = e[0]
    if h == 'sheet' and 'seg_4x14' in propval(e, 'Sheetname'):
        removed.append('sheet ' + propval(e, 'Sheetname')); continue
    if h == 'symbol':
        r = ref(e)
        if r in DEL_REF or (at(e)[1] > BOTTOM and not vib(at(e))):
            removed.append(r); continue
    if h in ('wire', 'junction', 'label', 'no_connect', 'text', 'hierarchical_label'):
        P = pts(e)
        if P and ((any(p[1] > BOTTOM for p in P) and not all(vib(p) for p in P)) or all(in_seg(p) for p in P)):
            removed.append(h); continue
        # no-connects on the uC1 sheet pins we now use
        if h == 'no_connect' and any(abs(p[0] - 66.04) < 0.01 and abs(p[1] - y) < 0.01
                                     for p in P for y in (83.82, 86.36, 88.9)):
            removed.append('nc'); continue
        # RV1 wiper label
        if h == 'label' and str(e[1]) == '+5V' and abs(P[0][1] - 160.02) < 0.01:   # old LED-matrix 5V feed
            removed.append('lbl +5V'); continue
        if h == 'label' and (str(e[1]), P[0]) in (('THROTTLE_IN', (148.59, 99.06)), ('+3.3V', (152.4, 95.25)), ('+5V', (72.39, 160.02)), ('+5V', (83.82, 160.02)), ('+5V', (95.25, 160.02)), ('+3.3V', (340.36, 167.64))):
            removed.append('lbl THROTTLE_IN@RV1'); continue
    new.append(e)
c[:] = new

# wires that touched RV1 pins (RV1 at 152.4,99.06 rot180: pins at x 152.4 y 95.25/102.87, wiper 148.59)
rv_pins = {(152.4, 95.25), (152.4, 102.87), (148.59, 99.06)}
c[:] = [e for e in c if not (isinstance(e, list) and e[0] == 'wire' and any(p in rv_pins for p in pts(e)))]

# J11 populated
for s in find(c, 'symbol'):
    if ref(s) == 'J11':
        find1(s, 'dnp')[1] = 'no'

# ---------------------------------------------------------------- helpers to build new block
libsyms = find1(c, 'lib_symbols')
def lib_pins(lib_id):
    for s in find(libsyms, 'symbol'):
        if s[1] == lib_id:
            out = {}
            for sub in find(s, 'symbol'):
                for p in find(sub, 'pin'):
                    out[str(find1(p, 'number')[1])] = at(p)
            return out
    raise KeyError(lib_id)

gen = parse(open('/usr/share/kicad/symbols/Connector_Generic.kicad_sym').read())
for nm in ('Conn_02x05_Odd_Even', 'Conn_02x03_Odd_Even'):
    s = [x for x in find(gen, 'symbol') if x[1] == nm][0]
    s = parse(dump(s)); s[1] = Q('Connector_Generic:' + nm)
    libsyms.append(s)

def shift_symbol(s, x, y):
    """move a symbol to (x,y), rotation 0, no mirror; property texts follow."""
    a = find1(s, 'at'); ox, oy = float(a[1]), float(a[2])
    s[:] = [e for e in s if not (isinstance(e, list) and e[0] == 'mirror')]
    a[1], a[2] = str(x), str(y)
    if len(a) > 3: a[3] = '0'
    for p in find(s, 'property'):
        pa = find1(p, 'at')
        if p[1] == 'Reference':
            pa[1], pa[2], pa[3] = str(x + 2.54), str(y - 1.27), '0'
        elif p[1] == 'Value':
            pa[1], pa[2], pa[3] = str(x + 2.54), str(y + 1.27), '0'
        else:
            pa[1], pa[2] = str(x), str(y)
        eff = find1(p, 'effects')
        if p[1] in ('Reference', 'Value') and eff is not None:
            eff[:] = [e for e in eff if not (isinstance(e, list) and e[0] == 'justify')] + [['justify', 'left']]
    s[:] = [e for e in s if not (isinstance(e, list) and e[0] == 'fields_autoplaced')]
    return s

def pin_xy(s, num):
    lib_id = str(find1(s, 'lib_id')[1]); x, y, _ = at(s)
    px, py, _ = lib_pins(lib_id)[num]
    return (round(x + px, 2), round(y - py, 2))

def prop_node(name, val, x, y, hide=False):
    n = ['property', Q(name), Q(val), ['at', str(x), str(y), '0']]
    if hide: n.append(['hide', 'yes'])
    n.append(['effects', ['font', ['size', '1.27', '1.27']]] + ([] if hide else [['justify', 'left']]))
    return n

def new_symbol(lib_id, refd, value, fp, x, y, extra=()):
    pins = sorted(lib_pins(lib_id).keys(), key=lambda k: int(k))
    s = ['symbol', ['lib_id', Q(lib_id)], ['at', str(x), str(y), '0'], ['unit', '1'],
         ['exclude_from_sim', 'no'], ['in_bom', 'yes'], ['on_board', 'yes'], ['dnp', 'no'], ['uuid', Q(str(uuid.uuid5(uuid.NAMESPACE_URL, 'eeloo-v2-main:' + refd)))],
         prop_node('Reference', refd, x + 2.54, y - 8.89),
         prop_node('Value', value, x + 2.54, y + 8.89),
         prop_node('Footprint', fp, x, y, True),
         prop_node('Datasheet', '', x, y, True),
         prop_node('Description', '', x, y, True)]
    for k, v in extra:
        s.append(prop_node(k, v, x, y, True))
    for p in pins:
        s.append(['pin', Q(p), ['uuid', U()]])
    s.append(['instances', ['project', Q('main'), ['path', Q(inst_path), ['reference', Q(refd)], ['unit', '1']]]])
    return s

pwr_n = [900]
def gnd_at(xy, rot='0'):
    s = parse(dump(gnd_tpl))
    find1(s, 'uuid')[1] = U()
    for pn in find(s, 'pin'): find1(pn, 'uuid')[1] = U()
    r = '#PWR%d' % pwr_n[0]; pwr_n[0] += 1
    prop(s, 'Reference')[2] = Q(r)
    find1(find1(find1(find1(s, 'instances'), 'project'), 'path'), 'reference')[1] = Q(r)
    a = find1(s, 'at'); a[1], a[2], a[3] = str(xy[0]), str(xy[1]), rot
    for p in find(s, 'property'):
        pa = find1(p, 'at'); pa[1], pa[2] = str(xy[0]), str(xy[1] + (3.81 if p[1] == 'Value' else 0))
    if rot in ('90', '270'):              # sideways ground: hide the 'GND' text, the symbol is enough
        vp = prop(s, 'Value'); vp[:] = [e for e in vp if not (isinstance(e, list) and e[0] == 'hide')]
        vp.insert(4, ['hide', 'yes'])
    c.append(s)

def label(name, xy, side):
    """side 'L': text goes left of the point, 'R': right."""
    ang, just = ('180', 'right') if side == 'L' else ('0', 'left')
    c.append(['label', Q(name), ['at', str(xy[0]), str(xy[1]), ang],
              ['effects', ['font', ['size', '1.27', '1.27']], ['justify', just, 'bottom']], ['uuid', U()]])

STUB = 5.08
def wire(p1, p2):
    c.append(['wire', ['pts', ['xy', str(p1[0]), str(p1[1])], ['xy', str(p2[0]), str(p2[1])]],
              ['stroke', ['width', '0'], ['type', 'default']], ['uuid', U()]])

def net(name, xy, side='R'):
    """short wire stub from the pin in direction side (L/R/U/D), then label / GND / no-connect."""
    if name == 'NC':
        c.append(['no_connect', ['at', str(xy[0]), str(xy[1])], ['uuid', U()]]); return
    dx, dy = {'L': (-STUB, 0), 'R': (STUB, 0), 'U': (0, -STUB), 'D': (0, STUB)}[side]
    end = (round(xy[0] + dx, 2), round(xy[1] + dy, 2))
    wire(xy, end)
    if name == 'GND':
        # horizontal stub: ground symbol turned to point away from the part (never drop onto a neighbour pin)
        gnd_at(end, {'L': '270', 'R': '90', 'U': '180', 'D': '0'}[side])
    else:
        label(name, end, 'L' if side == 'L' else 'R')

def text(t, x, y, size='1.27'):
    c.append(['text', Q(t.replace('\n', '\\n')), ['exclude_from_sim', 'no'], ['at', str(x), str(y), '0'],
              ['effects', ['font', ['size', size, size]], ['justify', 'left', 'top']], ['uuid', U()]])

IDC5 = 'Connector_IDC:IDC-Header_2x05_P2.54mm_Vertical'
IDC3 = 'Connector_IDC:IDC-Header_2x03_P2.54mm_Vertical'

PARTS = {IDC5: (('LCSC Part', 'C492442'), ('Manufacturer_Part_Number', 'BH254V-10P'), ('Manufacturer_Name', 'BOOMELE')),
         IDC3: (('LCSC Part', 'C492441'), ('Manufacturer_Part_Number', 'BH254V-6P'), ('Manufacturer_Name', 'BOOMELE'))}
def conn(lib, refd, value, fp, x, y, m):
    s = new_symbol(lib, refd, value, fp, x, y, PARTS.get(fp, ())); c.append(s)
    for p, n in m.items():
        net(n, pin_xy(s, p), 'L' if int(p) % 2 else 'R')
    return s

def bus_conn(refd, value, x, y, intnet, led_in, led_out):
    conn('Connector_Generic:Conn_02x05_Odd_Even', refd, value, IDC5, x, y,
         {'1': '+5V', '2': '+5V', '3': 'GND', '4': 'GND', '5': 'I2C0_SDA_33', '6': 'I2C0_SCL_33',
          '7': intnet, '8': '+3.3V', '9': led_in, '10': led_out})

# ---- layout of the new block (y > 170)
text('CONNECTEURS VERS LES CARTES DE FAÇADE (v2)', 20.32, 172.72, '2.54')

bus_conn('J20', 'BUS_TOP', 63.5, 199.39, 'I2C_GPIO_EXT0_INT', 'LED_DIN_TOP', 'LED_RET_TOP')
bus_conn('J21', 'BUS_KEYPAD', 139.7, 199.39, 'I2C_GPIO_EXT1_INT', 'LED_RET_TOP', 'LED_RET_KEY')
conn('Connector_Generic:Conn_02x03_Odd_Even', 'J22', 'BUS_DISP', IDC3, 215.9, 199.39,
     {'1': '+5V', '2': '+5V', '3': 'GND', '4': 'GND', '5': 'I2C1_SDA_50', '6': 'I2C1_SCL_50'})

# LED data series resistor (IC7 output -> chain)
r126 = shift_symbol(kept['R126'], 25.4, 233.68); c.append(r126)
net('LED_CTRL_50', pin_xy(r126, '1'), 'U')
net('LED_DIN_TOP', pin_xy(r126, '2'), 'D')

# INT pull-ups (10k to 3.3V, open-drain INT of the PCA9535 on the boards)
for r, x, n in (('R124', 55.88, 'I2C_GPIO_EXT0_INT'), ('R125', 88.9, 'I2C_GPIO_EXT1_INT')):
    s2 = shift_symbol(kept[r], x, 233.68); c.append(s2)
    net('+3.3V', pin_xy(s2, '1'), 'U'); net(n, pin_xy(s2, '2'), 'D')

# status LED (old LED8) at the end of the chain
led = shift_symbol(kept['LED8'], 139.7, 233.68); c.append(led)
for pn, dy in (('Reference', -11.43), ('Value', -8.89)):
    pa = find1(prop(led, pn), 'at'); pa[1], pa[2] = str(139.7 + 3.81), str(233.68 + dy)
for k, v in (('Description', "LED d'état carte mère (fin de chaîne), montage classique"),
             ('Value', 'SK6812MINI-HS'), ('Footprint', 'LED_SMD:LED_SK6812MINI_PLCC4_3.5x3.5mm_P1.75mm'),
             ('LCSC Part', 'C2922787'), ('Manufacturer_Part_Number', 'SK6812MINI-HS'), ('Manufacturer_Name', 'OPSCO')):
    if prop(led, k): prop(led, k)[2] = Q(v)
    else: led.insert(-3, prop_node(k, v, 139.7, 233.68, True))
net('+5V', pin_xy(led, '1'), 'U'); net('GND', pin_xy(led, '3'), 'D')
net('LED_RET_KEY', pin_xy(led, '4'), 'L'); net('NC', pin_xy(led, '2'))
cap = shift_symbol(kept['C93'], 160.02, 233.68); c.append(cap)
net('+5V', pin_xy(cap, '1'), 'U'); net('GND', pin_xy(cap, '2'), 'D')

# STAGE connector + pull-up (unchanged circuit)
j46 = shift_symbol(kept['J46'], 190.5, 233.68); c.append(j46)
for pn, dy in (('Reference', -6.35), ('Value', -3.81)):
    pa = find1(prop(j46, pn), 'at'); pa[1], pa[2] = str(190.5 - 2.54), str(233.68 + dy)
net('GND', pin_xy(j46, '1'), 'R'); net('STAGE_IN', pin_xy(j46, '2'), 'R')
r59 = shift_symbol(kept['R59'], 218.44, 233.68); c.append(r59)
net('+3.3V', pin_xy(r59, '1'), 'U'); net('STAGE_IN', pin_xy(r59, '2'), 'D')

net('LED_CTRL_50', (48.26, 146.05), 'R')   # IC7 output (its wire went to the old LED block)

# buttons now read directly by the RP2040
for nm, y in (('STAGE', 83.82), ('JOY_BTN_G', 86.36), ('JOY_BTN_D', 88.9)):
    label(nm, (66.04, y), 'R')

text('BUS 3,3 V (J20 rangée du haut, J21 pavé) : IDC 2x5\n'
     '1-2 +5V  3-4 GND  5 SDA  6 SCL  7 INT (open-drain)  8 +3,3V  9 LED aller  10 LED retour\n'
     'J20 : 2 x PCA9535 (0x20, 0x22), INT commun -> GPIO15.  J21 : PCA9535 0x21 -> GPIO16.\n'
     'BUS 5 V (J22 afficheurs) : IDC 2x3  1-2 +5V  3-4 GND  5 SDA 5V  6 SCL 5V (après TCA9617)\n'
     'Chaîne LED : IC7 -> R126 -> J20 (13 LED) -> J21 (11 LED) -> LED8 (LED d\'état).\n'
     'STAGE -> GPIO22, JOY_BTN_G -> GPIO23, JOY_BTN_D -> GPIO24.  THROTTLE : J11 (JST-EH 3).',
     20.32, 254.0)

open(CP, 'w').write(dump(c) + '\n')
print('removed', len(removed), 'items; e.g.', sorted(set(x for x in removed if x and x[0] in 'RLSCJI#'))[:12])
