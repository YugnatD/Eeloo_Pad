#!/usr/bin/env python3
"""Stage v7 of the enclosure (SolidCraft batch JSON): board top v2.5.  The keys GEAR, BRAKE and LIGHT are 1.2192 mm further left (-X),
in line with the upper row; their holes, clip pockets, switch and keycap proxies follow, and the TOP board is replaced.
Run on a copy of the v6 .sc.  Frame: X = x_kicad, Y = -y_kicad, Z = 0 front face of the panel.  Feature ids = ids of the v6 design."""
import json, os
B = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OUT = os.path.join(B, 'build', 'v7_changes.json')
ed = lambda f, **k: {"command": "timeline.edit", "params": {"feature": f, "set": k}}
Y = -60.808
#        k   x v7      switch (top v2.5)      x v6
KEYS = ((8,  105.4608),   # SW17 LIGHT         106.68
        (9,   67.3608),   # SW18 GEAR           68.58
        (10,  86.4108))   # SW19 BRAKE          87.63
# ---- A. TOP board v2.5 ----
s = [{"command": "component.delete", "params": {"component": "TOP"}},
     {"command": "file.insert_step", "params": {"path": os.path.abspath(os.path.join(B, 'boards', 'top.step')), "flatten": True, "name": "TOP", "link": False,
                                                "matrix": [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, "z_top - pcb_t"]}}]
# ---- B. holes in the panel, then the proxies (MX_8..10, Keycap_8..10) ----
for k, x in KEYS:
    i = k - 8
    s += [ed(103 + i, corner=[x, Y, "-(T + 1 mm + Tclip)/2"]),      # MXPocket: 15.6 x 15.6 behind the 1.5 mm clip plate
          ed(132 + i, corner=[x, Y, "-T/2"]),                       # MXHole: 14 x 14 through the panel
          ed(260 + 3*i, corner=[x, Y, 3.3]), ed(261 + 3*i, corner=[x, Y, "-mx_pcb/2"]), ed(262 + 3*i, corner=[x, Y, 11.0])]   # MXtop, MXbot, Cap
if __name__ == '__main__':
    json.dump({"commands": s}, open(OUT, 'w'), indent=1); print(len(s))
