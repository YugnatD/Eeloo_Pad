#!/bin/bash
# Routing of the v2 top-row board (kicad_v2/top), reproducible end to end.
# usage: route_top.sh <top netlist (kicad-cli sch export netlist)> <workdir>   -> <workdir>/b1 (block 1), b2 (block 2), b3.kicad_pcb (block 3, GND)
set -e
NET=$(realpath "$1"); W=$2; T=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$T/../.." && pwd)
mkdir -p "$W"; cd "$W"
F='Debug|GetWidth|assert'
py() { python3 -I "$@" 2>&1 | grep -Ev "$F" | grep -v '^   +' || true; }

# 0. placement (v1 positions, J23 / C152 right of the expanders)
py $T/make_top_pcb.py "$ROOT" "$NET" p0.kicad_pcb

# 1. block 1 - power and LED chain
#    hand-drawn: +5V bus (B) + per-LED via/cap pattern, +3.3V bus (B) + pull-up vias, key pull-up -> switch (F),
#    expander supply / address pull-ups / unused inputs tied high under the packages, extension +3.3V
py $T/top_backbones.py p0.kicad_pcb p1.kicad_pcb
export INC=1 ALLOWFAIL=1 HW=1.2 TC=2
L=""; for i in $(seq 1 12); do L="$L /LED_D$i:0.25"; done
py $T/route_nets.py p1.kicad_pcb p2.kicad_pcb $L /LED_DIN_TOP:0.25 /LED_RET_TOP:0.25
py $T/route_nets.py p2.kicad_pcb b1.kicad_pcb '+3.3V:0.4,0.3,0.25:20' '+5V:0.6,0.4:20'

# 2. block 2 - keys, I2C, INT, addresses (all hand-drawn, planar; IC2 pin map follows the lane order)
py $T/top_lanes.py b1.kicad_pcb l1.kicad_pcb     # 15 left keys: F lanes, staircase vias, B harness -> IC2
py $T/top_ic.py l1.kicad_pcb b2.kicad_pcb        # CTRL9, SAS, RCS, I2C, INT, address pins

# 3. block 3 - GND planes F + B (clearance 0.2, min width 0.25: no narrow necks between staggered vias), stitching vias where both fills exist, kicad-cli fill
#    (zone fill needs the project rules next to the board: same basename .kicad_pro / .kicad_dru)
refill() { cp "$ROOT/kicad_v2/top/top.kicad_pro" "${1%.kicad_pcb}.kicad_pro"; cp "$ROOT/kicad_v2/top/top.kicad_dru" "${1%.kicad_pcb}.kicad_dru"
           kicad-cli pcb drc --refill-zones --save-board -o /dev/null "$1" >/dev/null 2>&1 || true; }
py $T/add_gnd_zones.py b2.kicad_pcb z0.kicad_pcb 0.2 0.25; refill z0.kicad_pcb
py $T/gnd_stitch.py z0.kicad_pcb z1.kicad_pcb 5                                   # whole board, 5 mm grid
MINSEP=5 py $T/gnd_stitch.py z1.kicad_pcb z2.kicad_pcb 0.25 258,40,273,50         # F island left of IC8
MINSEP=10 py $T/gnd_stitch.py z2.kicad_pcb z3.kicad_pcb 0.25 62,31.8,312,36.2     # B strip under the LEDs
py $T/add_tracks.py z3.kicad_pcb b3.kicad_pcb 'GND|F|0.3|243.1375,41.0;243.1375,42.6' 'GND|F|0.3|263.1375,41.0;263.1375,42.6'
refill b3.kicad_pcb                                                                # C35/C36, C150/C151 GND pads tied
echo DONE "$W/b3.kicad_pcb"
