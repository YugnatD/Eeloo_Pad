#!/bin/bash
# Routing of the v2 keypad board (kicad_v2/key), reproducible end to end.
# usage: route_key.sh <key netlist (kicad-cli sch export netlist)> <workdir>   -> <workdir>/b1.kicad_pcb (block 1),
#        b2.kicad_pcb (block 2), b3.kicad_pcb (block 3)
set -e
NET=$(realpath "$1"); W=$2; T=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$T/../.." && pwd)
mkdir -p "$W"; cd "$W"
F='Debug|GetWidth|assert'
py() { python3 -I "$@" 2>&1 | grep -Ev "$F" | grep -v '^   +' || true; }

# 0. placement (v1 key positions, J24 / IC3 beside the STAB key)
py $T/make_key_pcb.py "$ROOT" "$NET" p0.kicad_pcb

# 1. block 1 - power and LED chain
#    hand-drawn: +5V / +3.3V row bars (B) + two F trunks in the column gap, per-LED via/cap pattern, J24 feeds
py $T/key_backbones.py p0.kicad_pcb p1.kicad_pcb
export INC=1 ALLOWFAIL=1 HW=1.2 TC=2
#    keep-outs while routing the chain: left / right margins and the strip above STAB stay free for the key lanes
export KEEPOUT="323,111,327.6,238.05;360.5,134,366.35,238.05;323,111,366.35,121.6"
L="/LED_DIN_KEY:0.25"; for i in $(seq 1 10); do L="$L /LED_K$i:0.25"; done
py $T/route_nets.py p1.kicad_pcb b1.kicad_pcb $L /LED_RET_KEY:0.25
unset KEEPOUT

# 2. block 2 - key signals, I2C / INT, IC3 supply + addresses (hand-drawn, planar; IC3 pin map follows it)
py $T/key_ic.py b1.kicad_pcb b2.kicad_pcb

# 3. block 3 - GND planes F + B (clearance 0.2, min width 0.25), stitching vias where both fills exist, kicad-cli fill
#    (zone fill needs the project rules next to the board: same basename .kicad_pro / .kicad_dru)
refill() { cp "$ROOT/kicad_v2/key/key.kicad_pro" "${1%.kicad_pcb}.kicad_pro"; cp "$ROOT/kicad_v2/key/key.kicad_dru" "${1%.kicad_pcb}.kicad_dru"
           kicad-cli pcb drc --refill-zones --save-board -o /dev/null "$1" >/dev/null 2>&1 || true; }
py $T/add_gnd_zones.py b2.kicad_pcb z0.kicad_pcb 0.2 0.25; refill z0.kicad_pcb
py $T/gnd_stitch.py z0.kicad_pcb z1.kicad_pcb 5                                   # whole board, 5 mm grid
MINSEP=10 py $T/gnd_stitch.py z1.kicad_pcb z2.kicad_pcb 0.25 336,126,347.1,137.8  # B pocket under the STAB LED (LED1.3)
py $T/add_tracks.py z2.kicad_pcb b3.kicad_pcb 'GND|B|0.3|355.75,229.09;355.75,229.9,v' \
   'GND|F|0.3|334.8625,155.35;336.0,155.35' 'GND|F|0.3|334.8625,174.4;336.0,174.4' 'GND|F|0.3|334.8625,193.45;336.0,193.45'
#  ^ LED22.3 pocket (inside LED_K5) ; C96 / C101 / C92 GND pads boxed in by the LED chain: a stub into the plane
refill b3.kicad_pcb
echo DONE "$W/b3.kicad_pcb"
