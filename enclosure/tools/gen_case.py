#!/usr/bin/env python3
"""Generate SolidCraft batch files (JSON) for the Eeloo Pad v2 enclosure.
Frame: X = x_kicad, Y = -y_kicad, Z = 0 at the front face of the panel, -Z towards the back.
Board-derived positions (switch centres, holes, display groups) are numbers taken from kicad_v2/*.kicad_pcb;
all case dimensions are SolidCraft parameters (expressions)."""
import json, os
OUT = os.path.join(os.path.dirname(__file__), '..', 'build')

def box(name, cx, cy, cz, lx, ly, lz, op='cut', target='Front'):
    return {"command": "solid.box", "params": {"name": name, "length": lx, "width": ly, "height": lz,
            "center": [cx, cy, cz], "operation": op, "targets": [target]}}

def cyl(name, x, y, z, d, h, op='cut', target='Front', axis=None):
    p = {"name": name, "diameter": d, "height": h, "base": [x, y, z], "operation": op, "targets": [target]}
    if axis: p["axis"] = axis
    return {"command": "solid.cylinder", "params": p}

def ky(y):  # kicad y -> SolidCraft Y
    return round(-y, 3)

params = [
    ("mx_hole", "14 mm"), ("mx_pocket", "15.6 mm"), ("win_lip", "1 mm"), ("scr_open", "89 mm"),
    ("slot_w", "3 mm"), ("slot_l", "65 mm"), ("js_hole", "41 mm"), ("js_pocket", "44 mm"), ("js_panel", "1.6 mm"),
    ("js_screw", "2.4 mm"), ("xb2_d", "22.5 mm"), ("boss_d", "7 mm"), ("ins_d", "4 mm"), ("ins_l", "6 mm"),
    ("pilot_d", "2.5 mm"), ("pilot_l", "4 mm"), ("post_d", "8 mm"), ("bb_d", "8 mm"), ("bb_h", "12 mm"),
    ("usb_w", "13 mm"), ("usb_h", "7 mm"), ("usb_screw", "28 mm"), ("dc_d", "12.2 mm"), ("port_z", "35 mm"),
    ("m3_clr", "3.4 mm"), ("m3_cb", "6.5 mm"), ("m3_cb_d", "1.8 mm"), ("back_seam_x", "190 mm"),
]

TOP_SW = [(143.561,26.924),(162.611,26.924),(181.661,26.924),(200.711,26.924),(219.761,26.924),(238.811,26.924),
          (257.861,26.924),(106.68,60.808),(68.58,60.808),(87.63,60.808),(44.552,26.924),(25.502,26.924),
          (63.602,26.924),(289.103,26.924),(308.153,26.924),(86.411,26.924),(105.461,26.924),(124.511,26.924)]
KEY_SW = [(343.525,128.0),(353.05,166.1),(334.0,166.1),(353.05,147.05),(334.0,147.05),(334.0,185.15),
          (353.05,185.15),(334.0,204.2),(353.05,204.2),(353.05,223.25),(334.0,223.25)]
SW = TOP_SW + KEY_SW
# display module groups (bbox of the 4 modules, from disp.step), kicad coords x0,y0,x1,y1
WIN = {"WinTop": (125.138, 53.615, 226.566, 74.753), "WinBL": (70.133, 91.688, 171.493, 112.808),
       "WinBR": (185.576, 91.213, 286.936, 112.333)}
H_TOPKEY = {"H5": (75.0, 26.92), "H6": (273.5, 26.92), "H20": (362.8, 114.8), "H12": (361.8, 233.5), "H21": (327.0, 233.5)}
H_DISP = {"H22": (66.0, 102.0), "H23": (291.0, 102.0), "H24": (178.7, 102.0), "H25": (128.0, 82.0), "H26": (224.0, 82.0)}
H_THR = {"H27": (23.2, 118.5), "H28": (23.2, 160.0), "H29": (23.2, 201.5)}
JS = {"JS_L": (67.0, 158.45), "JS_R": (295.8, 158.45)}
XB2 = (270.5, 207.0)
SLIDER = (33.2, 158.9)
# main board corners, relative to the v2 file (100..200) + offset main_dx/main_dy
MAIN_CORNERS = [("100", "100"), ("200", "100"), ("100", "200"), ("200", "200")]
# back-cover bosses (kicad coords), centre 3.5 mm inside the inner wall faces
BB = []
for x in ("ix0 + 3.5 mm", "ix1 - 3.5 mm"):
    for y in ("iy0 + 3.5 mm", "iy1 - 3.5 mm"):
        BB.append((x, y))
for x in (100, 180, 200, 280):
    BB.append((f"{x} mm", "iy0 + 3.5 mm"))
for x in (100, 180, 200, 300):
    BB.append((f"{x} mm", "iy1 - 3.5 mm"))
BB.append(("ix0 + 3.5 mm", "128 mm")); BB.append(("ix1 - 3.5 mm", "128 mm"))

s1 = [{"command": "parameters.add", "params": {"name": n, "expression": e}} for n, e in params]

# ---- relief of the panel rear over the switch boards (panel = T - relief there) ----
zr = "-(2*T + 1 mm - relief)/2"; hr = "relief + 1 mm"
for name, (x0, y0, x1, y1) in {"ReliefTopA": (16.0, 17.5, 317.5, 53.0), "ReliefTopB": (58.5, 51.0, 116.5, 74.0),
                               "ReliefKey": (322.0, 110.0, 367.35, 239.05)}.items():
    s1.append(box(name, round((x0+x1)/2, 3), ky((y0+y1)/2), zr, round(x1-x0, 3), round(y1-y0, 3), hr))

# ---- bosses (join) ----
for n, (x, y) in H_TOPKEY.items():
    s1.append(cyl("Boss_"+n, x, ky(y), "z_top", "boss_d", "-z_top - (T - relief)", op="join"))
for n, (x, y) in H_DISP.items():
    s1.append(cyl("Boss_"+n, x, ky(y), "z_disp", "boss_d", "-z_disp - T", op="join"))
for n, (x, y) in H_THR.items():
    s1.append(cyl("Boss_"+n, x, ky(y), "z_thr", "boss_d", "-z_thr - T", op="join"))
for i, (cx, cy) in enumerate(MAIN_CORNERS):
    s1.append(cyl(f"MainPost{i+1}", f"{cx} mm + main_dx", f"-({cy} mm + main_dy)", "z_main", "post_d", "-z_main - T", op="join"))
for i, (x, y) in enumerate(BB):
    s1.append(cyl(f"BackBoss{i+1}", x, f"-({y})", "-D", "bb_d", "bb_h", op="join"))

s2 = []
# ---- MX switch pockets (leave Tclip at the clips) and 14 mm holes ----
zp = "-(T + 1 mm + Tclip)/2"; hp = "T + 1 mm - Tclip"
for i, (x, y) in enumerate(SW):
    s2.append(box(f"MXPocket{i+1}", x, ky(y), zp, "mx_pocket", "mx_pocket", hp))
for i, (x, y) in enumerate(SW):
    s2.append(box(f"MXHole{i+1}", x, ky(y), "-T/2", "mx_hole", "mx_hole", "T + 2 mm"))
# ---- display windows ----
for n, (x0, y0, x1, y1) in WIN.items():
    s2.append(box(n, round((x0+x1)/2, 3), ky((y0+y1)/2), "-T/2", f"{round(x1-x0,3)} mm - 2*win_lip", f"{round(y1-y0,3)} mm - 2*win_lip", "T + 2 mm"))
# ---- screen opening ----
s2.append(cyl("ScreenOpening", "150 mm + main_dx", "-(150 mm + main_dy)", "-T - 1 mm", "scr_open", "T + 2 mm"))
# ---- throttle slot ----
s2.append(box("SliderSlot", SLIDER[0], ky(SLIDER[1]), "-T/2", "slot_w", "slot_l", "T + 2 mm"))
# ---- joysticks ----
zj = "-(T + 1 mm + js_panel)/2"; hj = "T + 1 mm - js_panel"
for n, (x, y) in JS.items():
    s2.append(box(n+"_Pocket", x, ky(y), zj, "js_pocket", "js_pocket", hj))
    s2.append(cyl(n+"_Hole", x, ky(y), "-T - 1 mm", "js_hole", "T + 2 mm"))
    for k, (dx, dy) in enumerate([(-16.25, -16.25), (16.25, -16.25), (-16.25, 16.25), (16.25, 16.25)]):
        s2.append(cyl(f"{n}_M2_{k+1}", round(x+dx, 3), ky(y+dy), "-T - 1 mm", "js_screw", "T + 2 mm"))
# ---- XB2 STAGE ----
s2.append(cyl("XB2_Hole", XB2[0], ky(XB2[1]), "-T - 1 mm", "xb2_d", "T + 2 mm"))
# ---- insert / pilot holes ----
for n, (x, y) in H_TOPKEY.items():
    s2.append(cyl("Pilot_"+n, x, ky(y), "z_top - 0.5 mm", "pilot_d", "pilot_l + 0.5 mm"))
for n, (x, y) in list(H_DISP.items()):
    s2.append(cyl("Ins_"+n, x, ky(y), "z_disp - 0.5 mm", "ins_d", "ins_l + 0.5 mm"))
for n, (x, y) in list(H_THR.items()):
    s2.append(cyl("Ins_"+n, x, ky(y), "z_thr - 0.5 mm", "ins_d", "ins_l + 0.5 mm"))
for i, (cx, cy) in enumerate(MAIN_CORNERS):
    s2.append(cyl(f"Ins_MainPost{i+1}", f"{cx} mm + main_dx", f"-({cy} mm + main_dy)", "z_main - 0.5 mm", "ins_d", "ins_l + 0.5 mm"))
for i, (x, y) in enumerate(BB):
    s2.append(cyl(f"Ins_BackBoss{i+1}", x, f"-({y})", "-D - 0.5 mm", "ins_d", "ins_l + 0.5 mm"))
# ---- ports in the top wall: panel-mount USB-C extension + panel-mount DC jack ----
s2.append(box("USB_Cutout", 205, "-(iy0 - wall/2)", "-port_z", "usb_w", "wall + 2 mm", "usb_h"))
for k, dx in enumerate((-1, 1)):
    s2.append(cyl(f"USB_Screw{k+1}", f"205 mm + {dx}*usb_screw/2", "-(iy0 - wall - 1 mm)", "-port_z", "3.2 mm", "wall + 2 mm", axis=[0, -1, 0]))
s2.append(cyl("DC_Hole", 258, "-(iy0 - wall - 1 mm)", "-port_z", "dc_d", "wall + 2 mm", axis=[0, -1, 0]))

json.dump({"commands": s1}, open(os.path.join(OUT, 'stage2_relief_bosses.json'), 'w'), indent=1)
json.dump({"commands": s2}, open(os.path.join(OUT, 'stage3_cutouts.json'), 'w'), indent=1)

# ---- back cover ----
s4 = [
    {"command": "sketch.create", "params": {"plane": "XY", "offset": "-(D + Tb)", "name": "BackSk"}},
    {"command": "sketch.rectangle.rounded", "params": {"p0": ["ix0 - wall", "-(iy1 + wall)"], "p1": ["ix1 + wall", "-(iy0 - wall)"], "radius": "r_out"}},
    {"command": "sketch.finish", "params": {}},
    {"command": "solid.extrude", "params": {"distance": "Tb", "name": "BackPlate", "body_name": "Back", "operation": "new"}},
]
for i, (x, y) in enumerate(BB):
    s4.append(cyl(f"BackScrew{i+1}", x, f"-({y})", "-(D + Tb) - 1 mm", "m3_clr", "Tb + 2 mm", target="Back"))
    s4.append(cyl(f"BackCB{i+1}", x, f"-({y})", "-(D + Tb) - 1 mm", "m3_cb", "m3_cb_d + 1 mm", target="Back"))
# vibration motor cradle (coin motor 10 mm) on the inside of the back cover
s4.append(cyl("MotorRing", 110, -205, "-D", "14 mm", "3 mm", op="join", target="Back"))
s4.append(cyl("MotorSeat", 110, -205, "-D - 0.5 mm", "10.4 mm", "4 mm", target="Back"))
json.dump({"commands": s4}, open(os.path.join(OUT, 'stage4_back.json'), 'w'), indent=1)

# ---- proxies of parts with no usable STEP (VRML only) ----
s5 = []
for i, (x, y) in enumerate(SW):
    # top housing above the plate, bottom housing through the hole down to the PCB
    s5.append({"command": "solid.box", "params": {"name": f"MXtop{i+1}", "length": 15.6, "width": 15.6, "height": 6.6,
               "center": [x, ky(y), 3.3], "operation": "new", "body_name": f"MX_{i+1}"}})
    s5.append({"command": "solid.box", "params": {"name": f"MXbot{i+1}", "length": 13.9, "width": 13.9, "height": "mx_pcb",
               "center": [x, ky(y), "-mx_pcb/2"], "operation": "join", "targets": [f"MX_{i+1}"]}})
    # keycap envelope (18 x 18, from 6.6 to 14.6 mm above the plate) -> checks neighbours
    s5.append({"command": "solid.box", "params": {"name": f"Cap{i+1}", "length": 18, "width": 18, "height": 8,
               "center": [x, ky(y), 11.0], "operation": "new", "body_name": f"Keycap_{i+1}"}})
for n, (x, y) in JS.items():
    s5 += [
        {"command": "solid.cylinder", "params": {"name": n+"_flange", "diameter": 49.6, "height": 2.5, "base": [x, ky(y), 0], "operation": "new", "body_name": n}},
        {"command": "solid.cylinder", "params": {"name": n+"_boot", "diameter": 35, "height": 45, "base": [x, ky(y), 12], "operation": "join", "targets": [n]}},
        {"command": "solid.cylinder", "params": {"name": n+"_neck", "diameter": 8, "height": 9.5, "base": [x, ky(y), 2.5], "operation": "join", "targets": [n]}},
        {"command": "solid.box", "params": {"name": n+"_body", "length": 40.4, "width": 40.4, "height": 25.5, "center": [x, ky(y), "-js_panel - 12.75 mm"], "operation": "new", "body_name": n+"_body"}},
        {"command": "solid.box", "params": {"name": n+"_potY", "length": 6.2, "width": 17, "height": 17, "center": [x-23.3, ky(y), "-js_panel - 12.5 mm"], "operation": "join", "targets": [n+"_body"]}},
        {"command": "solid.box", "params": {"name": n+"_potX", "length": 17, "width": 6.2, "height": 17, "center": [x, ky(y)-23.3, "-js_panel - 12.5 mm"], "operation": "join", "targets": [n+"_body"]}},
    ]
x, y = XB2
s5 += [
    {"command": "solid.cylinder", "params": {"name": "XB2_head", "diameter": 40, "height": 20, "base": [x, ky(y), 0], "operation": "new", "body_name": "XB2"}},
    {"command": "solid.cylinder", "params": {"name": "XB2_shank", "diameter": 22, "height": "T", "base": [x, ky(y), "-T"], "operation": "new", "body_name": "XB2_shank"}},
    {"command": "solid.box", "params": {"name": "XB2_body", "length": 30, "width": 40, "height": 45, "center": [x, ky(y), "-T - 22.5 mm"], "operation": "new", "body_name": "XB2_rear"}},
    {"command": "solid.cylinder", "params": {"name": "Motor", "diameter": 10, "height": 2.7, "base": [110, -205, "-D"], "operation": "new", "body_name": "Vib_motor"}},
]
json.dump({"commands": s5}, open(os.path.join(OUT, 'stage5_proxies.json'), 'w'), indent=1)
print(len(s1), len(s2), len(s4), len(s5))
