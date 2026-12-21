#!/usr/bin/env python3
"""pad_full.py <in.kicad_pcb> <out.kicad_pcb> REF:PAD[,REF:PAD...]
Set the listed pads to solid (FULL) zone connection - fixes starved thermals on pads whose
thermal spokes are blocked by neighbouring tracks."""
import sys, pcbnew
src, dst, spec = sys.argv[1:4]
b = pcbnew.LoadBoard(src)
for item in spec.split(','):
    ref, num = item.split(':')
    fp = b.FindFootprintByReference(ref)
    assert fp, ref
    pads = [p for p in fp.Pads() if p.GetNumber() == num]
    assert pads, item
    for p in pads:
        p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
        print(item, p.GetNetname(), 'FULL')
b.Save(dst)
