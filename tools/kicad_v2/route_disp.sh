#!/bin/bash
# Routing of the v2 display board (kicad_v2/disp), reproducible end to end.
# usage: route_disp.sh <disp netlist (kicad-cli sch export netlist)> <workdir>   -> <workdir>/b1.kicad_pcb (block 1),
#        b2.kicad_pcb (block 2), b3.kicad_pcb (block 3)
set -e
NET=$(realpath "$1"); W=$2; T=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$T/../.." && pwd)
V1="$ROOT/Kicad/Eeloo_Pad.kicad_pcb"
mkdir -p "$W"; cd "$W"
F='Debug|GetWidth|assert'
py() { python3 -I "$@" 2>&1 | grep -Ev "$F" | grep -v '^   +' || true; }

# 0. placement (v1 positions, upper displays 4.0 mm lower)
py $T/make_disp_pcb.py "$ROOT" "$NET" p0.kicad_pcb

# 1. block 1 - inside each display module: the v1 routing, copied rigidly around its HT16K33 (box = the module);
#    the bus (+5V, I2C) is left out, it is drawn again in block 2
export STRIP=/control_module NETMAP='/VBUS=+5V' SKIP='+5V,/I2C1_SCL_50,/I2C1_SDA_50'
cp p0.kicad_pcb m0.kicad_pcb; i=0
for u in U1 U4 U2 U5 U3 U6; do
  py $T/copy_v1_tracks.py "$V1" m$i.kicad_pcb m$((i+1)).kicad_pcb $u -39.9,-11.0,11.05,12.6; i=$((i+1))
done
unset STRIP NETMAP SKIP
cp m$i.kicad_pcb b1.kicad_pcb

# 2. block 2 - 5 V bus (+5V, SDA, SCL): per-module drops, F lanes under each display row, B link, J25 (hand-drawn)
py $T/disp_bus.py b1.kicad_pcb b2.kicad_pcb

# 3. block 3 - GND planes F + B (clearance 0.2, min width 0.25), stitching vias where both fills exist, kicad-cli fill
#    (zone fill needs the project file next to the board: same basename .kicad_pro)
refill() { cp "$ROOT/kicad_v2/disp/disp.kicad_pro" "${1%.kicad_pcb}.kicad_pro"
           kicad-cli pcb drc --refill-zones --save-board -o /dev/null "$1" >/dev/null 2>&1 || true; }
py $T/pad_full.py b2.kicad_pcb b2f.kicad_pcb U1:1,U4:1,U2:1,U5:1,U3:1,U6:1   # HT16K33 GND pin: spokes blocked
py $T/add_gnd_zones.py b2f.kicad_pcb z0.kicad_pcb 0.2 0.25; refill z0.kicad_pcb
py $T/gnd_stitch.py z0.kicad_pcb z1.kicad_pcb 5                                   # whole board, 5 mm grid
refill z1.kicad_pcb
# B pocket under each HT16K33 (closed by the bus tracks, only pin 1 inside): one via each, at the point farthest
# from both fill edges (0.86 mm) - U2 U5 U3 U6 U1 U4
py $T/add_tracks.py z1.kicad_pcb b3.kicad_pcb 'GND|B|0.3|114.2,107.65,v' 'GND|B|0.3|164.98,107.65,v' \
    'GND|B|0.3|229.64,107.17,v' 'GND|B|0.3|280.42,107.17,v' 'GND|B|0.3|169.2,69.59,v' 'GND|B|0.3|220.05,69.57,v'
refill b3.kicad_pcb
echo DONE "$W/b3.kicad_pcb"
