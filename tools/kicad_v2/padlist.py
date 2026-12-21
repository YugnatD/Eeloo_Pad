#!/usr/bin/env python3
"""List pads (ref.pin, position, side, value) of the given nets.  usage: python3 -I padlist.py board NET [NET ...]"""
import sys, pcbnew
from pcbnew import ToMM as M
b = pcbnew.LoadBoard(sys.argv[1])
for net in sys.argv[2:]:
    print('==', net)
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetNetname() == net:
                q = p.GetPosition(); s = p.GetSize()
                print(f'  {fp.GetReference()}.{p.GetNumber()} ({M(q.x):.2f},{M(q.y):.2f}) {M(s.x):.2f}x{M(s.y):.2f} {"B" if fp.IsFlipped() else "F"} {fp.GetValue()}')
