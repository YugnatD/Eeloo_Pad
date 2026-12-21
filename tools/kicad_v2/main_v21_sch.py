#!/usr/bin/env python3
"""Main board schematic fixes found by the enclosure fit check (v2.1).

  J45  barrel jack -> JST VH 2-pin wire connector (B2P-VH, 10 A): the 12 V jack moves to the case wall (panel-mount
       5.5x2.1, wired to J45), the main board sits in the middle of the case behind the screen.  Pin 1 +12V (jack
       centre), pin 2 GND.  Symbol Connector:Conn_01x02_Pin, placed so pin 1 lands on the old pin 1; a short wire
       joins the new pin 2 to the old pin 2 end.
  L1   SWPA4030S 3.9uH (3.0 mm) -> SWPA4020S3R6MT 3.6uH (2.0 mm, same land pattern)
  L2   SMMS0630-8R2M 8.2uH (3.0 mm) -> MWSA0624S-6R8MT 6.8uH (2.4 mm, 7 x 6.6)
       Both inductors sit under the Waveshare module plate, 2.90 mm above the board: 3.0 mm parts collided.
Usage: main_v21_sch.py <main.kicad_sch in> <out>
"""
import sys, os, uuid
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sexp import *

src, dst = sys.argv[1:3]
c = parse(open(src).read())
syms = {propval(s, 'Reference'): s for s in find(c, 'symbol') if find1(s, 'lib_id') is not None}

def setp(s, name, val):
    p = prop(s, name)
    assert p is not None, (propval(s, 'Reference'), name)
    p[2] = Q(val)

# ---------------------------------------------------------------- inductors
L1 = syms['L1']
setp(L1, 'Value', '3.6uH'); setp(L1, 'Footprint', 'Inductor_SMD:L_Sunlord_SWPA4020S')
setp(L1, 'LCSC Part', 'C142483'); setp(L1, 'Manufacturer_Part_Number', 'SWPA4020S3R6MT')
if prop(L1, 'Manufacturer_Name') is not None: setp(L1, 'Manufacturer_Name', 'Sunlord')
if prop(L1, 'Description') is not None:
    setp(L1, 'Description', '3.6uH, Isat 2.8A, 2.0 mm high (under the screen module plate, 2.9 mm clearance)')
L2 = syms['L2']
setp(L2, 'Value', '6.8uH'); setp(L2, 'Footprint', 'Inductor_SMD:L_Sunlord_MWSA0624S')
setp(L2, 'LCSC Part', 'C408434'); setp(L2, 'Manufacturer_Part_Number', 'MWSA0624S-6R8MT')
setp(L2, 'Manufacturer_Name', 'Sunlord')
setp(L2, 'Description', '6.8uH, Isat 6A, Irms 4A, 2.4 mm high (under the screen module plate, 2.9 mm clearance); '
                        'LMR33630A 400 kHz 12->5 V: ripple ~1.1 A p-p (K 0.36 at 3 A)')

# ---------------------------------------------------------------- J45: lib symbol
ls = find1(c, 'lib_symbols')
if not any(str(s[1]) == 'Connector:Conn_01x02_Pin' for s in find(ls, 'symbol')):
    lib = parse(open('/usr/share/kicad/symbols/Connector.kicad_sym').read())
    s = parse(dump([x for x in find(lib, 'symbol') if x[1] == 'Conn_01x02_Pin'][0]))
    s[1] = Q('Connector:Conn_01x02_Pin')
    ls.append(s)

J = syms['J45']
x, y, rot = at(J)
assert rot == 0
# Barrel_Jack pins: 1 at (x+7.62, y-2.54), 2 at (x+7.62, y+2.54).  Conn_01x02_Pin pins: 1 at (x'+5.08, y'), 2 at
# (x'+5.08, y'+2.54).  Put pin 1 on the old pin 1 -> x' = x+2.54, y' = y-2.54; new pin 2 at y, old pin 2 at y+2.54.
nx, ny = round(x + 2.54, 2), round(y - 2.54, 2)
find1(J, 'lib_id')[1] = Q('Connector:Conn_01x02_Pin')
a = find1(J, 'at'); a[1], a[2] = str(nx), str(ny)
setp(J, 'Value', '12V IN (VH 2P)')
setp(J, 'Footprint', 'Connector_JST:JST_VH_B2P-VH_1x02_P3.96mm_Vertical')
setp(J, 'Description', '12 V input: wires to the panel-mount 5.5x2.1 jack on the case wall (pin 1 +12V centre, '
                       'pin 2 GND), 12 V 2 A adapter')
setp(J, 'LCSC Part', 'C160315'); setp(J, 'Manufacturer_Part_Number', 'B2P-VH(LF)(SN)')
if prop(J, 'Manufacturer_Name') is not None: setp(J, 'Manufacturer_Name', 'JST')
for name, (dx, dy) in (('Reference', (2.54, -3.81)), ('Value', (2.54, 5.08))):
    pa = find1(prop(J, name), 'at'); pa[1], pa[2] = str(round(nx + dx, 2)), str(round(ny + dy, 2))
for name in ('Footprint', 'Datasheet', 'Description', 'LCSC Part', 'Manufacturer_Part_Number', 'Manufacturer_Name'):
    p = prop(J, name)
    if p is not None:
        pa = find1(p, 'at'); pa[1], pa[2] = str(nx), str(ny)
px = round(x + 7.62, 2)
c.append(['wire', ['pts', ['xy', str(px), str(round(y, 2))], ['xy', str(px), str(round(y + 2.54, 2))]],
          ['stroke', ['width', '0'], ['type', 'default']], ['uuid', Q(str(uuid.uuid4()))]])
open(dst, 'w').write(dump(c) + '\n')
print('written', dst, 'J45 at', nx, ny)
