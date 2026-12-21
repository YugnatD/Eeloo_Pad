#!/usr/bin/env python3
"""Stage v3 of the enclosure (SolidCraft batch JSON): rear I/O board (kicad_v2/io) on two 45 deg brackets of the rear wall,
USB-C and jack openings, connector proxies and cable keep-outs.  Run after deleting the v2 panel-connector features and
inserting boards/io.step at Z = z_io - pcb_t (see README, v3).
Frame: X = x_kicad, Y = -y_kicad, Z = 0 front face of the panel."""
import json, os
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'build', 'v3_io.json')
def P(n, e): return {"command": "parameters.add", "params": {"name": n, "expression": e}}
def box(n, x0, x1, y0, y1, zc, h, op, target=None, body=None):
    """x in mm or expr centre handled by caller; kicad y extents, z centre / height expressions"""
    p = {"name": n, "length": round(x1-x0, 3), "width": round(y1-y0, 3), "height": h,
         "center": [round((x0+x1)/2, 3), round(-(y0+y1)/2, 3), zc], "operation": op}
    if target: p["targets"] = [target]
    if body: p["body_name"] = body
    return {"command": "solid.box", "params": p}
s = [P("io_arm_t", "8 mm"), P("io_pilot_l", "8 mm"), P("eh_h", "10 mm")]
# brackets: 45 deg underside, printable without support (panel down)
for n, x0, x1 in (("ArmL", 122.0, 129.0), ("ArmR", 165.2, 172.0)):
    s += [box("IO_"+n, x0, x1, 16.5, 42.5, "z_io + 16.5 mm", "33 mm", "new", body="IO_"+n),
          {"command": "solid.chamfer", "params": {"name": "IO_"+n+"_slope", "body": "IO_"+n, "edges": [[(x0+x1)/2, -42.5, -10]], "distance": "33 mm - io_arm_t"}},
          {"command": "solid.combine", "params": {"name": "IO_"+n+"_join", "target": "FrontL", "tools": ["IO_"+n], "operation": "join"}}]
for n, x, y in (("H30", 126, 38.5), ("H31", 168, 38.5), ("H32", 126, 21.5), ("H33", 168, 21.5)):
    s.append({"command": "solid.cylinder", "params": {"name": "Pilot_"+n, "diameter": "pilot_d", "height": "io_pilot_l + 1 mm", "base": [x, -y, "z_io - 1 mm"],
              "axis": [0, 0, 1], "operation": "cut", "targets": ["FrontL"]}})
# openings: jack (flush), USB-C receptacle + 2.2 mm deep pocket for the plug overmould
s += [box("Jack_Opening", 155.1, 164.9, 13, 18, "z_io + 5.35 mm", "11.6 mm", "cut", "FrontL"),
      box("USBC_Opening", 136-4.8, 136+4.8, 13, 18, "z_io + 1.63 mm", "3.9 mm", "cut", "FrontL"),
      box("USBC_Pocket", 136-6.75, 136+6.75, 13, 16.2, "z_io + 1.63 mm", "8 mm", "cut", "FrontL")]
# proxies (no 3D model): USB-C receptacle, VH header + housing, main J1 (EH 4) with plug
s += [box("J27px", 136-4.47, 136+4.47, 16.5, 23.85, "z_io + 1.63 mm", "3.26 mm - 0.02 mm", "new", body="J27_USBC"),
      box("J30px", 150.1, 159.4, 31.6, 41.1, "z_io + vh_h/2 + 0.01 mm", "vh_h", "new", body="J30_VH_header"),
      box("J1px", 196.1, 209.7, 132.5, 137.3, "z_main - pcb_t - eh_h/2 - 0.06 mm", "eh_h", "new", body="J1_EH_main")]
# cable keep-outs: 12 V (J30 -> J45) and USB (J29 -> J1)
s += [box("KO12_a", 150.1, 159.4, 31.6, 52, "z_io + vh_h + vh_ko/2 + 0.05 mm", "vh_ko", "new", body="KO_DC_wire2"),
      box("KO12_b", 150.1, 159.4, 43.5, 52, "-32 mm", "32 mm", "join", "KO_DC_wire2"),
      box("KO12_c", 150.1, 226, 44, 52, "-44 mm", "8 mm", "join", "KO_DC_wire2"),
      box("KO12_d", 218, 226, 44, 202, "-44 mm", "8 mm", "join", "KO_DC_wire2"),
      box("KOu_a", 129.7, 142.3, 35.6, 59, "z_io + eh_h + 5 mm", "10 mm", "new", body="KO_USB_cable2"),
      box("KOu_b", 129.7, 207, 53, 59, "-33 mm", "7 mm", "join", "KO_USB_cable2"),
      box("KOu_c", 199, 207, 53, 131.5, "-33 mm", "7 mm", "join", "KO_USB_cable2"),
      box("KOu_d", 199, 207, 131, 138, "z_main - pcb_t - eh_h - 4.5 mm", "8 mm", "join", "KO_USB_cable2")]
json.dump({"commands": s}, open(OUT, 'w'), indent=1); print(len(s))
