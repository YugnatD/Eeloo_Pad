#!/usr/bin/env python3
"""Stage v4 of the enclosure (SolidCraft batch JSON): main-board posts moved off the PCB corners with a locating shoulder,
45 deg supports under the back bosses and splice pads, longer slider slot, published JST mated heights, screw / plug proxies.
Run on a copy of the v3 .sc, after replacing the MAIN component by boards/main_noscreen.step.
Frame: X = x_kicad, Y = -y_kicad, Z = 0 front face of the panel."""
import json, os
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'build', 'v4_changes.json')

def P(n, e, c=""): return {"command": "parameters.add", "params": {"name": n, "expression": e, **({"comment": c} if c else {})}}
def box(n, c, s, op, target=None, body=None):
    p = {"name": n, "length": s[0], "width": s[1], "height": s[2], "center": c, "operation": op}
    if target: p["targets"] = [target]
    if body: p["body_name"] = body
    return {"command": "solid.box", "params": p}
def cyl(n, base, d, h, op, target=None, body=None, axis=None):
    p = {"name": n, "diameter": d, "height": h, "base": base, "operation": op}
    if target: p["targets"] = [target]
    if body: p["body_name"] = body
    if axis: p["axis"] = axis
    return {"command": "solid.cylinder", "params": p}

s = [P("post_out", "2.1 mm", "axe des vis de la carte mere, hors du bord du PCB"),
     P("post_along", "4 mm", "distance axe de vis - coin du PCB, le long du bord"),
     P("pcb_clr", "0.3 mm", "jeu entre le bord du PCB et l epaulement des colonnes"),
     P("pin_pad", "1.2 mm", "surepaisseur interieure des parois autour des trous de pions"),
     P("bb4_dy", "16 mm", "bossage 4 du couvercle : distance a la paroi du bas (acces au tournevis de la vis H12)"),
     {"command": "parameters.change", "params": {"name": "slot_l", "expression": "69 mm"}},
     {"command": "parameters.change", "params": {"name": "vh_h", "expression": "16.5 mm"}},
     {"command": "parameters.change", "params": {"name": "vh_ko", "expression": "14 mm"}},
     {"command": "parameters.change", "params": {"name": "eh_h", "expression": "8.1 mm"}}]

# ---- A. main-board posts: one per PCB edge (pinwheel), axis outside the board, shoulder level with the rear PCB face ----
x0, x1 = "100 mm + main_dx", "200 mm + main_dx"
y0, y1 = "100 mm + main_dy", "200 mm + main_dy"
POST = [(f"{x0} - post_out", f"{y0} + post_along"),      # 1: left edge, near the top-left corner
        (f"{x1} - post_along", f"{y0} - post_out"),      # 2: top edge, near the top-right corner
        (f"{x0} + post_along", f"{y1} + post_out"),      # 3: bottom edge, near the bottom-left corner
        (f"{x1} + post_out", f"{y1} - post_along")]      # 4: right edge, near the bottom-right corner
SH = "pcb_t - 0.1 mm"                                     # shoulder height behind the PCB seat (0.1 mm below the rear face)
for i, (x, y) in enumerate(POST):
    s.append({"command": "timeline.edit", "params": {"feature": 78 + i, "set": {"base": [x, f"-({y})", f"z_main - ({SH})"], "height": f"-z_main - T + {SH}"}}})
    s.append({"command": "timeline.edit", "params": {"feature": 185 + i, "set": {"base": [x, f"-({y})", "z_main - pcb_t - 0.5 mm"], "height": "ins_l + pcb_t + 0.5 mm"}}})
s.append(box("MainSeat", ["150 mm + main_dx", "-(150 mm + main_dy)", "z_main - 1.5 mm"],
             ["100 mm + 2*pcb_clr", "100 mm + 2*pcb_clr", "3 mm"], "cut", "FrontL"))

# ---- A2. back boss 4 moved up the right wall: at the corner it stood right above the KEY screw H12 ----
B4 = ["ix1 - 3.5 mm", "-(iy1 - bb4_dy)"]
for fid, z in ((85, "-D"), (192, "-D - 0.5 mm"), (215, "-(D + Tb) - 1 mm"), (216, "-(D + Tb) - 1 mm")):
    s.append({"command": "timeline.edit", "params": {"feature": fid, "set": {"base": B4 + [z]}}})
s.append({"command": "timeline.edit", "params": {"feature": 430, "set": {"corner": ["ix1 - lip_clr - lip_w/2", "-(133 mm + iy1 - bb4_dy - 5 mm)/2", "-D + lip_h/2 - 0.5 mm"],
          "width": "iy1 - bb4_dy - 5 mm - 133 mm"}}})

# ---- B. 45 deg supports (panel-down printing): under the 14 back bosses and the 4 splice pads ----
VAL = dict(ix0=15.5, ix1=368, iy0=17, iy1=239.6, D=53, pin_pad=1.2, bb4_dy=16, bb_h=12, bb_d=8, pad_t=6, pad_h=14)
def num(e): return round(eval(str(e).replace(" mm", ""), {}, VAL), 4)
def corbel(n, wall, u, w, depth, z_under, t, ov="1 mm"):
    """wall in top/bottom/left/right; u = coordinate along the wall (kicad, expr); w = width; z_under = underside (print side) of the part to carry"""
    e = "0.5 mm"                                           # overlap into the wall (ov: height of the straight part above the slope)
    ln = f"({depth}) + {e}"; h = f"({depth}) + {ov}"; zc = f"{z_under} + ({depth})/2 - {ov}/2"
    zt = f"{z_under} + ({depth})"
    if wall == "top":    c, sz, ed = [u, f"-(iy0 + ({depth})/2 - {e}/2)", zc], [w, ln, h], [u, f"-(iy0 + ({depth}))", zt]
    if wall == "bottom": c, sz, ed = [u, f"-(iy1 - ({depth})/2 + {e}/2)", zc], [w, ln, h], [u, f"-(iy1 - ({depth}))", zt]
    if wall == "left":   c, sz, ed = [f"ix0 + ({depth})/2 - {e}/2", f"-({u})", zc], [ln, w, h], [f"ix0 + ({depth})", f"-({u})", zt]
    if wall == "right":  c, sz, ed = [f"ix1 - ({depth})/2 + {e}/2", f"-({u})", zc], [ln, w, h], [f"ix1 - ({depth})", f"-({u})", zt]
    s.append(box(n, c, sz, "new", body=n))
    ed = [num(v) for v in ed]                              # an edge pick is a number; it follows the edge when parameters change
    s.append({"command": "solid.chamfer", "params": {"name": n + "_slope", "body": n, "edges": [ed], "distance": depth}})
    s.append({"command": "solid.combine", "params": {"name": n + "_join", "target": t, "tools": [n], "operation": "join"}})

BD, BZ = "3.5 mm + bb_d/2", "-D + bb_h"
for i, (w, u, t) in enumerate([("top", "ix0 + 3.5 mm", "FrontL"), ("bottom", "ix0 + 3.5 mm", "FrontL"),
                               ("top", "ix1 - 3.5 mm", "FrontR"), ("right", "iy1 - bb4_dy", "FrontR"),
                               ("top", "100 mm", "FrontL"), ("top", "180 mm", "FrontL"), ("top", "200 mm", "FrontL"), ("top", "280 mm", "FrontR"),
                               ("bottom", "100 mm", "FrontL"), ("bottom", "180 mm", "FrontL"), ("bottom", "200 mm", "FrontL"), ("bottom", "300 mm", "FrontR"),
                               ("left", "128 mm", "FrontL"), ("right", "128 mm", "FrontR")]):
    corbel(f"BossSup{i+1}", w, u, "bb_d - 2 mm" if i == 7 else "bb_d", BD, BZ, t)   # 8: narrower, screwdriver room for H6
PZ = "-30 mm + pad_h/2"
for n, w, u, t in [("PadSupT1", "top", "220.3 mm", "FrontL"), ("PadSupT2", "top", "238.3 mm", "FrontR"),
                   ("PadSupB1", "bottom", "233 mm", "FrontL"), ("PadSupB2", "bottom", "251 mm", "FrontR")]:
    corbel(n, w, u, "14 mm", "pad_t", PZ, t)

# ---- B1. alignment pins of the walls: 0.55 mm of plastic on each side of the holes -> wall thickened by pin_pad, axis moved inwards by half of it ----
#      (pin T1 lowered from z -10 to -16: at -10 the thicker wall would face the seated TOP board with 0.3 mm only)
PIN = {"T": ("top", "229.3 mm", "-(iy0 - wall/2 + pin_pad/2)"), "B": ("bottom", "242 mm", "-(iy1 + wall/2 - pin_pad/2)")}
PINS = [(395, "T", "-16 mm"), (396, "B", "-10 mm"), (397, "T", "-45 mm"), (398, "B", "-45 mm")]
for fid, w, z in PINS:
    s.append({"command": "timeline.edit", "params": {"feature": fid, "set": {"base": [f"{PIN[w][1]} - 4 mm", PIN[w][2], z]}}})
for k, (fid, w, z) in enumerate(PINS):
    for side, sg, t in (("L", "-", "FrontL"), ("R", "+", "FrontR")):
        corbel(f"PinPad{w}{k//2+1}{side}", PIN[w][0], f"{PIN[w][1]} {sg} 2.5 mm", "5 mm", "pin_pad", f"{z} + 2.1 mm", t, ov="4.2 mm")
    s.append(cyl(f"PinRecut{w}{k//2+1}", [f"{PIN[w][1]} - 4 mm", PIN[w][2], z], "pin_d", "8 mm", "cut", "FrontL", axis=[1, 0, 0]))
    s[-1]["params"]["targets"] = ["FrontL", "FrontR"]

# ---- B2. notches of the real module rear plate around its lower mounting bosses (free radius 5.05 mm in the Waveshare STEP) ----
for k, x in ((3, "112.5 mm"), (4, "187.5 mm")):
    s.append(cyl(f"ScrNotch{k}", [f"{x} + main_dx", "-(187.5 mm + main_dy)", "z_main + 2.9 mm"], "10 mm", "5.5 mm", "cut", "ScreenModule_simpl"))

# ---- C. proxies for the checks (never printed): J1 plug, main-board screws, spacers, mated plugs ----
s.append({"command": "timeline.edit", "params": {"feature": 459, "set": {"corner": [202.86, -134.87, "z_main - pcb_t - (6.1 mm + eh_h)/2"], "length": "12.5 mm", "width": "3.8 mm", "height": "eh_h - 6.1 mm"}}})
for i, (x, y) in enumerate(POST):       # M3 x 8, washer 7 x 0.5, head 5.7 x 2.4 (ISO 7089 / pan head)
    b = f"SCR_main{i+1}"
    s += [cyl(b + "_washer", [x, f"-({y})", "z_main - pcb_t - 0.5 mm"], "7 mm", "0.5 mm", "new", body=b),
          cyl(b + "_head", [x, f"-({y})", "z_main - pcb_t - 2.9 mm"], "5.7 mm", "2.4 mm", "join", b),
          cyl(b + "_shank", [x, f"-({y})", "z_main - pcb_t - 0.5 mm"], "3 mm", "8 mm - 0.5 mm + 0.4 mm", "join", b)]
for k, (dx, dy) in enumerate([(-37.5, -37.5), (37.5, -37.5), (-37.5, 37.5), (37.5, 37.5)]):   # 12 mm spacers under the screen module, screw heads behind
    b = f"SPACER{k+1}"
    s += [cyl(b, [f"150 mm + main_dx + ({dx} mm)", f"-(150 mm + main_dy + ({dy} mm))", "z_main"], "6 mm", "scr_off - 5.85 mm", "new", body=b),
          cyl(b + "_head", [f"150 mm + main_dx + ({dx} mm)", f"-(150 mm + main_dy + ({dy} mm))", "z_main - pcb_t - 2.4 mm"], "5.7 mm", "2.4 mm", "new", body=b + "_head")]
def plug(ref, xa, xb, ya, yb, z_pcb, h0, h1, off=("0 mm", "0 mm")):
    s.append(box("PLUG_" + ref, [f"{round((xa+xb)/2, 3)} mm + {off[0]}", f"-({round((ya+yb)/2, 3)} mm + {off[1]})", f"{z_pcb} - ({h0} + {h1})/2"],
                 [f"{round(xb-xa, 3)} mm", f"{round(yb-ya, 3)} mm", f"{h1} - {h0}"], "new", body="PLUG_" + ref))
# courtyard extents (world, kicad) of the B-side connectors; IDC: 17 mm above the PCB (assumed); EH: 8.1 mm (JST eEH) + 6 mm of wire bend
IDC = [("J23", 282.8, 303.2, 41, 49, "z_top - pcb_t"), ("J24", 328, 336, 118.3, 138.7, "z_top - pcb_t"), ("J25", 168.3, 183.7, 77, 85, "z_disp - pcb_t"),
       ("J20", 144.1, 164.5, 126.4, 134.4, "z_main - pcb_t"), ("J21", 168.1, 188.5, 126.4, 134.4, "z_main - pcb_t"), ("J22", 133.1, 141.1, 173.9, 189.3, "z_main - pcb_t")]
for r, a, b, c, d, z in IDC: plug(r, a, b, c, d, z, "9.3 mm", "17 mm")
EH3 = [("J10", 208.01, 212.90), ("J11", 175.01, 179.90), ("J14", 181.62, 186.50), ("J4", 155.22, 160.11), ("J5", 161.81, 166.70), ("J6", 168.42, 173.31),
       ("J8b", 194.81, 199.70), ("J9", 201.42, 206.31)]
for r, a, b in EH3: plug(r, a, b, 212.43, 223.51, "z_main - pcb_t", "0.1 mm", "14 mm")
for r, a, b in (("J3", 148.62, 153.50), ("J7", 188.21, 193.11)): plug(r, a, b, 214.93, 223.51, "z_main - pcb_t", "0.1 mm", "14 mm")
plug("J44", 132.62, 137.50, 191.62, 200.21, "z_main - pcb_t", "6.2 mm", "14 mm")
plug("J46", 132.62, 137.50, 200.62, 209.21, "z_main - pcb_t", "6.2 mm", "14 mm")
plug("J26", 27.66, 38.74, 197.54, 202.43, "z_thr - pcb_t", "6.2 mm", "14 mm")
json.dump({"commands": s}, open(OUT, 'w'), indent=1); print(len(s))
