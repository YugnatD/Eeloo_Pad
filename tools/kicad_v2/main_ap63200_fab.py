#!/usr/bin/env python3
"""JLCPCB files of the main board (v2.9 and later) with the AP63200 instead of the AP63203 (see main_v29_ap63200.py).
Writes main_AP63200_BOM.csv and main_AP63200_CPL.csv; the gerbers are the same for both versions.
The board is only read: the parts are swapped on a temporary copy, then make_fab.py runs on it.
Usage: python3 main_ap63200_fab.py <kicad_v2> <out_dir>      (without -I: make_fab.py needs matplotlib)
"""
import os
import shutil
import subprocess
import sys
import tempfile

import pcbnew

K, OUT = sys.argv[1:3]
SWAP = {'U7': ('AP63200WU', 'C780769', 'C2071868', 'AP63200WU-7', 'Diodes Incorporated'),
        'L1': ('6.8uH', 'C142483', 'C83425', 'SWPA4020S6R8MT', 'Sunlord'),
        'R154': ('75k', 'C21189', 'C23242', '0603WAF7502T5E', 'UNI-ROYAL')}
FIT = ('R155', 'C131')
with tempfile.TemporaryDirectory() as tmp:
    os.makedirs(f'{tmp}/main'); os.makedirs(f'{tmp}/out')
    shutil.copy(f'{K}/main/main.kicad_pro', f'{tmp}/main/')
    b = pcbnew.LoadBoard(shutil.copy(f'{K}/main/main.kicad_pcb', f'{tmp}/main/'))
    for r, (val, old, lcsc, mpn, man) in SWAP.items():
        f = b.FindFootprintByReference(r); assert f.GetFieldText('LCSC Part') == old, r
        f.SetValue(val); f.SetField('LCSC Part', lcsc); f.SetField('Manufacturer_Part_Number', mpn); f.SetField('Manufacturer_Name', man)
    for r in FIT:
        f = b.FindFootprintByReference(r); assert f.IsDNP(), r; f.SetDNP(False)
    b.Save(f'{tmp}/main/main.kicad_pcb')
    subprocess.run([sys.executable, f'{os.path.dirname(os.path.abspath(__file__))}/make_fab.py', tmp, 'main', f'{tmp}/out'], check=True)
    for k in ('BOM', 'CPL'): shutil.copy(f'{tmp}/out/main_{k}.csv', f'{OUT}/main_AP63200_{k}.csv')
