#!/usr/bin/env python3
"""Build kicad_v2/top (rangée du haut) schematic: one flat sheet, parts copied from the v1 control_module.

Contents: 18 MX keys + 10k pull-ups, 13 SK6812MINI-E (+100n each, + C45/C44), 2 x PCA9535 with the v1
address-resistor pattern, bus connector J23 (IDC 2x5, same pinout as J20 on the main board), bulk 22 uF.
  IC2 (0x20): 16 keys, pins ordered like the PCB key lanes (planar routing): P00 LIGHT, P01 BRAKE, P02 GEAR,
              P03 ORBIT_SURFACE, P04 SEA_EARTH, P05 CIBLE_ORBIT, P06 CTRL0, P07 CTRL1, P10 CTRL9, P11 CTRL2,
              P12 CTRL7, P13 CTRL6, P14 CTRL5, P15 CTRL4, P16 CTRL3, P17 CTRL8.
  IC8 (0x22): P10 SAS, P11 RCS; every other input tied high.  INT of both -> I2C_GPIO_EXT0_INT (pull-up on main).
  LED chain in the v1 order: J23.9 -> RCS -> SAS -> AG10 ... AG1 -> CIBLE_ORBIT -> J23.10.
Usage: make_top_sch.py <repo_root> [out_dir (default kicad_v2/top)]
"""
import sys, os, uuid
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sexp import *

ROOT = sys.argv[1]
V1 = os.path.join(ROOT, 'Kicad')
TOP = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, 'kicad_v2', 'top')
PROJ = 'top'
U = lambda: Q(str(uuid.uuid4()))
UID = lambda k: str(uuid.uuid5(uuid.NAMESPACE_URL, 'eeloo-v2-top:' + k))

v1 = parse(open(os.path.join(V1, 'control_module.kicad_sch')).read())
v1sym = {propval(s, 'Reference'): s for s in find(v1, 'symbol')}
ROOT_UUID = UID('root')

# ---------------------------------------------------------------- empty sheet + library symbols
c = [ 'kicad_sch', ['version', str(find1(v1, 'version')[1])], ['generator', Q('eeschema')],
      ['generator_version', Q('10.0')], ['uuid', Q(ROOT_UUID)], ['paper', Q('A3')],
      ['title_block', ['title', Q('Eeloo Pad v2 - rangée du haut')], ['rev', Q('2.0')]] ]
libsyms = ['lib_symbols']
c.append(libsyms)
need = ['Switch:SW_Push', 'Eeloo_Pad:XL-5050RGBC-WS2812B', 'XL-5050RGBC-WS2812B_1', 'Device:R', 'Device:C',
        'Eeloo_Pad:PCF8575DBQR', 'PCF8575DBQR_1', 'power:GND']
for s in find(find1(v1, 'lib_symbols'), 'symbol'):
    if str(s[1]) in need:
        libsyms.append(parse(dump(s)))
for libfile, names in (('/usr/share/kicad/symbols/power.kicad_sym', ('+3.3V', '+5V', 'PWR_FLAG')),
                       ('/usr/share/kicad/symbols/Connector_Generic.kicad_sym', ('Conn_02x05_Odd_Even',))):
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

# ---------------------------------------------------------------- keys + pull-ups
KEYS = [  # switch, signal, pull-up (all v1 refs)
    ('SW30', 'ORBIT_SURFACE', 'R57'), ('SW29', 'SEA_EARTH', 'R58'), ('SW31', 'CIBLE_ORBIT', 'R56'),
    ('SW7', 'CTRL0', 'R33'), ('SW8', 'CTRL1', 'R34'), ('SW9', 'CTRL2', 'R35'), ('SW10', 'CTRL7', 'R40'),
    ('SW11', 'CTRL6', 'R39'), ('SW12', 'CTRL5', 'R38'), ('SW13', 'CTRL4', 'R37'), ('SW14', 'CTRL3', 'R36'),
    ('SW15', 'CTRL8', 'R41'), ('SW16', 'CTRL9', 'R42'), ('SW5', 'SAS', 'R31'), ('SW6', 'RCS', 'R32'),
    ('SW18', 'GEAR', 'R44'), ('SW19', 'BRAKE', 'R45'), ('SW17', 'LIGHT', 'R43')]
text('TOUCHES (gauche -> droite sur la façade) : pull-up 10k vers +3,3V, contact vers GND', 20.32, 22.86, '2')
for i, (sw, sig, r) in enumerate(KEYS):
    x, y = 25.4 + (i % 6) * 63.5, 38.1 + (i // 6) * 25.4
    rs = copy_part(r, r, x, y)
    net(rs, '1', '+3.3V'); net(rs, '2', sig)
    ss = copy_part(sw, sw, x + 25.4, y + 7.62)
    texts(ss, (x + 20.32, y + 2.54), (x + 20.32, y + 11.43))
    net(ss, '1', 'GND'); net(ss, '2', sig)

# ---------------------------------------------------------------- LEDs (v1 order) + decoupling
LEDS = [('LED13', 'C98'), ('LED18', 'C103'), ('LED23', 'C108'), ('LED4', 'C89'), ('LED9', 'C94'), ('LED14', 'C99'),
        ('LED19', 'C104'), ('LED24', 'C109'), ('LED5', 'C90'), ('LED10', 'C95'), ('LED15', 'C100'),
        ('LED20', 'C105'), ('LED25', 'C110')]
KEYOF = {'LED13': 'RCS', 'LED18': 'SAS', 'LED23': 'AG10', 'LED4': 'AG9', 'LED9': 'AG8', 'LED14': 'AG7', 'LED19': 'AG6',
         'LED24': 'AG5', 'LED5': 'AG4', 'LED10': 'AG3', 'LED15': 'AG2', 'LED20': 'AG1', 'LED25': 'CIBLE_ORBIT'}
text('LED SK6812MINI-E (montage inversé sous les touches) : J23.9 -> RCS -> SAS -> AG10 ... AG1 -> CIBLE/ORB -> J23.10',
     20.32, 116.84, '2')
for i, (led, cap) in enumerate(LEDS):
    x, y = 33.02 + (i % 7) * 53.34, 137.16 + (i // 7) * 33.02
    ls = copy_part(led, led, x, y, desc='LED touche ' + KEYOF[led])
    texts(ls, (x + 3.81, y - 8.89), (x + 3.81, y + 7.62))
    din = 'LED_DIN_TOP' if i == 0 else 'LED_D%d' % i
    dout = 'LED_RET_TOP' if i == len(LEDS) - 1 else 'LED_D%d' % (i + 1)
    net(ls, '1', '+5V'); net(ls, '3', 'GND'); net(ls, '4', din); net(ls, '2', dout)
    cs = copy_part(cap, cap, x + 25.4, y)
    net(cs, '1', '+5V'); net(cs, '2', 'GND')
for k, cap in enumerate(('C45', 'C44')):          # extra 100n on the LED supply (v1)
    cs = copy_part(cap, cap, 33.02 + 6 * 53.34 + k * 15.24, 170.18)
    net(cs, '1', '+5V'); net(cs, '2', 'GND')

# ---------------------------------------------------------------- I/O expanders
text('EXTENSEURS I2C (bus I2C0 3,3 V)', 20.32, 200.66, '2')
UNUSED = 'TIE'
def expander(src, refd, x, y, pins, addr, res, caps):
    s = copy_part(src, refd, x, y, desc='PCA9535 0x%02X' % addr)
    texts(s, (x + 17.78, y - 8.89), (x + 17.78, y - 6.35))
    for p in [str(i) for i in range(4, 21) if i != 12]:
        net(s, p, pins.get(p, '+3.3V'))
    for p, n in (('1', 'I2C_GPIO_EXT0_INT'), ('22', 'I2C0_SCL_33'), ('23', 'I2C0_SDA_33'), ('24', '+3.3V'), ('12', 'GND')):
        net(s, p, n)
    # address: per pin a pull-up and a pull-down, one of them DNP (v1 pattern)
    bits = {'21': addr & 1, '2': (addr >> 1) & 1, '3': (addr >> 2) & 1}
    for k, (p, an) in enumerate((('21', 'A0'), ('2', 'A1'), ('3', 'A2'))):
        nn = '%s_%s' % (refd, an)
        net(s, p, nn)
        up, dn = res[2 * k], res[2 * k + 1]
        ru = copy_part('R107', up, x - 45.72 + k * 12.7, y + 20.32, dnp=not bits[p]); net(ru, '1', '+3.3V'); net(ru, '2', nn)
        rd = copy_part('R108', dn, x - 45.72 + k * 12.7, y + 33.02, dnp=bool(bits[p])); net(rd, '1', nn); net(rd, '2', 'GND')
    for k, cr in enumerate(caps):
        cs = copy_part('C35', cr, x - 45.72 + k * 12.7, y - 2.54); net(cs, '1', '+3.3V'); net(cs, '2', 'GND')

P2 = {'4': 'LIGHT', '5': 'BRAKE', '6': 'GEAR', '7': 'ORBIT_SURFACE', '8': 'SEA_EARTH', '9': 'CIBLE_ORBIT',
      '10': 'CTRL0', '11': 'CTRL1', '13': 'CTRL9', '14': 'CTRL2', '15': 'CTRL7', '16': 'CTRL6', '17': 'CTRL5',
      '18': 'CTRL4', '19': 'CTRL3', '20': 'CTRL8'}          # v2 map: pins in the order of the PCB lanes
P8 = {'13': 'SAS', '14': 'RCS'}
expander('IC2', 'IC2', 76.2, 213.36, P2, 0x20, ('R107', 'R108', 'R109', 'R110', 'R111', 'R112'), ('C35', 'C36'))
expander('IC3', 'IC8', 177.8, 213.36, P8, 0x22, ('R160', 'R161', 'R162', 'R163', 'R164', 'R165'), ('C150', 'C151'))

# ---------------------------------------------------------------- bus connector + bulk
IDC5 = 'Connector_IDC:IDC-Header_2x05_P2.54mm_Vertical'
j = new_part('Connector_Generic:Conn_02x05_Odd_Even', 'J23', 'BUS_TOP', IDC5, 274.32, 213.36,
             (('LCSC Part', 'C492442'), ('Manufacturer_Part_Number', 'BH254V-10P'), ('Manufacturer_Name', 'BOOMELE')))
for p, n in {'1': '+5V', '2': '+5V', '3': 'GND', '4': 'GND', '5': 'I2C0_SDA_33', '6': 'I2C0_SCL_33',
             '7': 'I2C_GPIO_EXT0_INT', '8': '+3.3V', '9': 'LED_DIN_TOP', '10': 'LED_RET_TOP'}.items():
    net(j, p, n)
for k, n in enumerate(('+5V', '+3.3V', 'GND')):      # supplied by the main board through J23
    xy = (325.12 + k * 7.62, 213.36)
    power(n, xy, 'D' if n == 'GND' else 'U'); power(n, xy, 'U' if n == 'GND' else 'D', flag=True)
cb = copy_part('C71', 'C152', 307.34, 213.36, desc='Réservoir +5V LED (arrivée nappe)'); net(cb, '1', '+5V'); net(cb, '2', 'GND')

text('BUS 3,3 V vers la carte mère (J20) : IDC 2x5\n'
     '1-2 +5V  3-4 GND  5 SDA  6 SCL  7 INT (open-drain, pull-up 10k sur la carte mère)  8 +3,3V  9 LED aller  10 LED retour\n'
     'IC2 = 0x20 : P00 LIGHT P01 BRAKE P02 GEAR P03 ORB/SURF P04 SEA/EARTH P05 CIBLE/ORB P06 CTRL0 P07 CTRL1\n'
     'P10 CTRL9 P11 CTRL2 P12 CTRL7 P13 CTRL6 P14 CTRL5 P15 CTRL4 P16 CTRL3 P17 CTRL8.  IC8 = 0x22 : P10 SAS, P11 RCS.\n'
     'Entrées inutilisées reliées au +3,3V.  I2C pull-ups sur la carte mère.',
     233.68, 233.68)

c.append(['sheet_instances', ['path', Q('/'), ['page', Q('1')]]])
c.append(['embedded_fonts', 'no'])

# ---------------------------------------------------------------- project files
os.makedirs(TOP, exist_ok=True)
open(os.path.join(TOP, 'top.kicad_sch'), 'w').write(dump(c) + '\n')
pro = open(os.path.join(ROOT, 'kicad_v2', 'main', 'main.kicad_pro')).read().replace('"main.kicad_pro"', '"top.kicad_pro"')
if not os.path.exists(os.path.join(TOP, 'top.kicad_pro')):
    open(os.path.join(TOP, 'top.kicad_pro'), 'w').write(pro)
# same custom rule as v1: SK6812MINI-E reverse-mount pads sit 0.25 mm from their own cutout
open(os.path.join(TOP, 'top.kicad_dru'), 'w').write(open(os.path.join(V1, 'Eeloo_Pad.kicad_dru')).read())
for f in ('fp-lib-table', 'sym-lib-table'):
    open(os.path.join(TOP, f), 'w').write(open(os.path.join(ROOT, 'kicad_v2', 'main', f)).read())
print('written', os.path.join(TOP, 'top.kicad_sch'))
