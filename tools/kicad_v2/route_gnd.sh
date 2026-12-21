#!/bin/bash
# GND planes of the v2 main board (after route_io.sh): local fixes so that every GND pad reaches the planes,
# then F.Cu + B.Cu GND zones (clearance 0.2, min width 0.2, thermals, islands removed), filled by kicad-cli.
# usage: route_gnd.sh <in.kicad_pcb (io routed)> <main.kicad_pro of the project> <workdir>  -> <workdir>/gnd.kicad_pcb
set -e
IN=$(realpath "$1"); PRO=$(realpath "$2"); W=$3; T=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$W"; cd "$W"
F='Debug|GetWidth|assert'
py() { python3 -I "$@" 2>&1 | grep -Ev "$F" | grep -v '^   +' || true; }
C=/control_module; A1='Net-(IC4-A1)'; SDA=$C/I2C1_SDA_50; SCL=$C/I2C1_SCL_50

# 1. tracks moved out of the way
#    IC4: GND pins 9/11 were walled in by +3.3V (pin 10 -> C85) and the A1 via
#    IC6: SDA_50 / SCL_50 pushed away from pin 4 to make room for a GND via
#    U8 (CH334F, EP = only GND): VBUS_USB via moved 0.5 mm left so the B plane enters over R134
py $T/rm_tracks.py "$IN" n1.kicad_pcb \
  '+3.3V|176.15,164.25;174.85,164.25' '+3.3V|174.85,164.25;174.65,164.05' '+3.3V|174.65,164.05;174.65,163.65' \
  "$A1|174.8,161.8" "$A1|174.8,161.8;173.15,161.8" "$A1|174.8,162.5;174.8,161.8" "$A1|176.9,164.6;174.8,162.5" \
  "$SDA|107.40,124.45;104.90,124.45" "$SDA|108.65,123.20;107.40,124.45" "$SDA|110.45,123.20;108.65,123.20" \
  "$SCL|107.85,122.55" "$SCL|107.85,122.55;107.55,122.85" "$SCL|107.55,122.85;107.55,152.45" "$SCL|110.45,122.55;107.85,122.55" \
  '/VBUS_USB|155.00,117.55' '/VBUS_USB|155.00,117.55;155.00,119.60'

# 2. new routes + GND links
py $T/add_tracks.py n1.kicad_pcb n2.kicad_pcb \
  "$A1|B|0.25|173.15,161.8,v;176.9,161.8;176.9,164.6" \
  '+3.3V|F|0.25|174.68,163.16;174.68,160.56' \
  'GND|F|0.25|174.03,163.16;174.03,164.25;175.32,164.25;175.32,163.16' 'GND|F|0.3|175.32,163.3;176.2,163.3,v' \
  "$SDA|F|0.25|104.90,124.45;105.40,124.95;107.65,124.95;109.40,123.20;110.45,123.20" \
  "$SCL|F|0.25|110.45,122.55;108.45,122.55,v" "$SCL|B|0.25|108.45,122.55;108.45,126.00;107.55,126.90;107.55,152.45" \
  'GND|F|0.3|106.90,123.85;107.55,124.00,v' \
  '/VBUS_USB|F|0.4|155.00,117.55;154.50,117.55,v' '/VBUS_USB|B|0.4|154.50,117.55;154.50,119.10;155.00,119.60' \
  'GND|B|0.3|140.66,122.12;142.00,123.46' \
  'GND|F|0.3|118.751,139.135,v'
#    last two: C26.2 into the channel between JOY_BTN_D / JOY_BTN_G (B); stitching via for the SW4.1 F island

# 3. zones, then fill with kicad-cli (pcbnew-python fills differ); the board must sit next to the project rules
py $T/add_gnd_zones.py n2.kicad_pcb gnd.kicad_pcb 0.2 0.2
cp "$PRO" gnd.kicad_pro
kicad-cli pcb drc --refill-zones --save-board -o refill.rpt gnd.kicad_pcb >/dev/null 2>&1 || true
echo DONE "$W/gnd.kicad_pcb"
