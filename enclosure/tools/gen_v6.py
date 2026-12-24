#!/usr/bin/env python3
"""Stage v6 of the enclosure (SolidCraft batch JSON): main board v2.7 screwed through its own M3 holes (H5-H8, 3 mm from the edges).
The four posts go under the board corners.  The screen module (dia. 126) slides between them when the board goes in, so they are cut
at scr_pocket/2 over their whole height; what is left takes a self-tapping M3 screw, not an insert (wall 1.42 mm instead of 0.67).
Run on a copy of the v5 .sc.  Frame: X = x_kicad, Y = -y_kicad, Z = 0 front face of the panel.  Feature ids = ids of the v5 design."""
import json, os
B = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OUT = os.path.join(B, 'build', 'v6_changes.json')
add = lambda n, e, c: {"command": "parameters.add", "params": {"name": n, "expression": e, "comment": c}}
ed = lambda f, **k: {"command": "timeline.edit", "params": {"feature": f, "set": k}}
ren = lambda f, n: {"command": "timeline.rename", "params": {"feature": f, "name": n}}
rm = lambda f: {"command": "timeline.delete", "params": {"feature": f}}
CX, CY = "150 mm + main_dx", "-(150 mm + main_dy)"
s = [add("post_in", "3 mm", "axe des vis de la carte mere (H5-H8), distance aux bords du PCB"),
     add("main_pilot_l", "10 mm", "profondeur des avant-trous des colonnes de la carte mere"),
     # ---- A. main board v2.7 ----
     {"command": "component.delete", "params": {"component": "MAIN"}},
     {"command": "file.insert_step", "params": {"path": os.path.abspath(os.path.join(B, 'boards', 'main_noscreen.step')), "flatten": True, "name": "MAIN",
                                                "matrix": [1, 0, 0, "main_dx", 0, 1, 0, "-main_dy", 0, 0, 1, "z_main - pcb_t"]}},
     rm(471)]                                       # MainSeat: the shoulder beside the board edge is gone
# ---- B. posts, pilot holes, screws (M3 x 8 self-tapping, drawn with their core diameter) ----
for k, (x, y) in enumerate((("100 mm + main_dx + post_in", "-(100 mm + main_dy + post_in)"), ("200 mm + main_dx - post_in", "-(100 mm + main_dy + post_in)"),
                            ("100 mm + main_dx + post_in", "-(200 mm + main_dy - post_in)"), ("200 mm + main_dx - post_in", "-(200 mm + main_dy - post_in)"))):
    s += [ed(78 + k, base=[x, y, "z_main"], height="-z_main - T"),
          ren(185 + k, f"Pilot_MainPost{k+1}"), ed(185 + k, base=[x, y, "z_main - 0.5 mm"], height="main_pilot_l + 0.5 mm", radius="pilot_d/2"),
          ren(526 + 3*k, f"SCR_main{k+1}_screwhead"), ed(526 + 3*k, base=[x, y, "z_main - pcb_t - 2.4 mm"], height="2.4 mm", radius="2.85 mm"),
          rm(527 + 3*k),
          ed(528 + 3*k, base=[x, y, "z_main - pcb_t"], height="8 mm", radius="1.2 mm")]
# ---- C. room for the screen module along the posts (the box keeps the tool away from the bottom wall, y > 232) ----
s += [{"command": "solid.cylinder", "params": {"name": "PostClr", "diameter": "scr_pocket", "height": "-z_main - T + 1 mm", "base": [CX, CY, "z_main - 1 mm"],
                                               "operation": "new", "body_name": "PostClr"}},
      {"command": "solid.box", "params": {"name": "PostClr_wall", "center": [CX, "-242 mm", "z_main + 8 mm"], "length": "140 mm", "width": "20 mm", "height": "30 mm",
                                          "operation": "cut", "targets": ["PostClr"]}},
      {"command": "solid.combine", "params": {"name": "PostClr_cut", "target": "FrontL", "tools": ["PostClr"], "operation": "cut"}}]
s += [{"command": "parameters.delete", "params": {"name": n}} for n in ("post_out", "post_along", "pcb_clr")]
if __name__ == '__main__':
    json.dump({"commands": s}, open(OUT, 'w'), indent=1); print(len(s))
