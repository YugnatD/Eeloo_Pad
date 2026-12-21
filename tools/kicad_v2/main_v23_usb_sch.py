#!/usr/bin/env python3
"""Main board: USB-C J1 -> JST EH 4 (cable to J29 on the rear I/O board); R121 / R122 (CC) move to that board.
J1: 1 VBUS_USB before F1, 2 USB_DM, 3 USB_DP, 4 GND.   Usage: main_v23_usb_sch.py <in> <out>"""
import sys, os, uuid
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sexp import *
src, dst = sys.argv[1:3]
c = parse(open(src).read())
U = lambda: Q(str(uuid.uuid4()))
S = {propval(s, 'Reference'): s for s in find(c, 'symbol') if find1(s, 'lib_id') is not None}
J = S['J1']; assert at(J)[:2] == (31.75, 40.64)
def rm(e): c[:] = [x for x in c if x is not e]
for r in ('R121', 'R122', '#PWR074', '#PWR075', '#PWR084'): rm(S[r])
n = 0
for t in ('label', 'no_connect'):
    for l in list(find(c, t)):
        x, y = at(l)[:2]
        if (x == 46.99 and 26 < y < 57) or (t == 'label' and str(l[1]) in ('CC1', 'CC2')): rm(l); n += 1
assert n == 10, n
ls = find1(c, 'lib_symbols')
lib = parse(open('/usr/share/kicad/symbols/Connector.kicad_sym').read())
s = parse(dump([x for x in find(lib, 'symbol') if x[1] == 'Conn_01x04_Pin'][0])); s[1] = Q('Connector:Conn_01x04_Pin'); ls.append(s)
ls[:] = [x for x in ls if not (isinstance(x, list) and x[1] == 'Connector:USB_C_Receptacle_USB2.0_16P')]
X, Y = 41.91, 40.64                                   # pins at x 46.99, y 38.10 / 40.64 / 43.18 / 45.72
find1(J, 'lib_id')[1] = Q('Connector:Conn_01x04_Pin'); a = find1(J, 'at'); a[1], a[2] = str(X), str(Y)
for k, v in (('Value', 'USB carte arrière'), ('Footprint', 'Connector_JST:JST_EH_B4B-EH-A_1x04_P2.50mm_Vertical'),
             ('Datasheet', ''), ('Description', 'USB cable to J29 on the rear I/O board: 1 VBUS 2 D- 3 D+ 4 GND (1:1)'),
             ('Manufacturer_Part_Number', 'B4B-EH-A(LF)(SN)'), ('Manufacturer_Name', 'JST'), ('LCSC Part', 'C160258')):
    p = prop(J, k); assert p is not None, k
    p[2] = Q(v); pa = find1(p, 'at'); pa[1], pa[2] = str(X), str(Y)
for k, y in (('Reference', 33.02), ('Value', 35.56)):
    pa = find1(prop(J, k), 'at'); pa[1], pa[2] = '33.02', str(y)
J[:] = [e for e in J if not (isinstance(e, list) and e[0] == 'pin')]
i = [k for k, e in enumerate(J) if isinstance(e, list) and e[0] == 'instances'][0]
J[i:i] = [['pin', Q(str(k)), ['uuid', U()]] for k in (1, 2, 3, 4)]
c.append(['wire', ['pts', ['xy', '46.99', '38.1'], ['xy', '46.99', '25.4']], ['stroke', ['width', '0'], ['type', 'default']], ['uuid', U()]])
for name, y in (('USB_DM', 40.64), ('USB_DP', 43.18)):
    c.append(['label', Q(name), ['at', '46.99', str(y), '0'], ['effects', ['font', ['size', '1.27', '1.27']], ['justify', 'left', 'bottom']], ['uuid', U()]])
g = S['#PWR083']; ox, oy, _ = at(g); dx, dy = 46.99 - ox, 45.72 - oy
for e in [g] + find(g, 'property'):
    pa = find1(e, 'at'); pa[1], pa[2] = str(round(float(pa[1]) + dx, 2)), str(round(float(pa[2]) + dy, 2))
open(dst, 'w').write(dump(c) + '\n'); print('written', dst)
