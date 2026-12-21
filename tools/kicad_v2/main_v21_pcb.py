#!/usr/bin/env python3
"""Main board PCB fixes v2.1 (see main_v21_sch.py): J45 -> JST VH 2P (pin 1 on the old jack pin 1, +12V track
unchanged, pin 2 GND to the planes), L1 -> SWPA4020S (same land), L2 -> MWSA0624S (same centre / rotation, pad
outer edges unchanged so the existing track ends stay inside the pads).  Fields are copied from the edited
schematic; the input net renamed to the schematic name (Net-(J45-Pin_1)).  Refill the zones afterwards.
Usage: python3 -I main_v21_pcb.py <main.kicad_pcb in> <out> <edited main.kicad_sch>
"""
import sys, os, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sexp import parse, find, find1, propval, prop

src, dst, sch = sys.argv[1:4]
T = os.path.dirname(os.path.abspath(__file__))
subprocess.run([sys.executable, '-I', os.path.join(T, 'swap_fp.py'), src, dst,
                'L1|Inductor_SMD:L_Sunlord_SWPA4020S|3.6uH',
                'L2|Inductor_SMD:L_Sunlord_MWSA0624S|6.8uH',
                'J45|Connector_JST:JST_VH_B2P-VH_1x02_P3.96mm_Vertical@pin1|12V IN (VH 2P)'], check=True)

import pcbnew
c = parse(open(sch).read())
syms = {propval(s, 'Reference'): s for s in find(c, 'symbol') if find1(s, 'lib_id') is not None}
b = pcbnew.LoadBoard(dst)
for ref in ('L1', 'L2', 'J45'):
    f = b.FindFootprintByReference(ref)
    for name in ('Description', 'LCSC Part', 'Manufacturer_Part_Number', 'Manufacturer_Name'):
        p = prop(syms[ref], name)
        if p is not None:
            f.SetField(name, str(p[2]).strip('"'))
old = b.FindNet('Net-(F2-Pad1)')
assert old is not None
old.SetNetname('Net-(J45-Pin_1)')
b.Save(dst)
print('fields synced, net Net-(F2-Pad1) -> Net-(J45-Pin_1)')
