#!/bin/bash
# Route the rear I/O board: tracks, GND planes, stitching.  usage: io_route.sh <placed io.kicad_pcb> <out io.kicad_pcb>
# <out> needs its .kicad_pro next to it (refill).
set -e
H=$(cd "$(dirname "$0")" && pwd); in=$1; out=$2; t=${out%.kicad_pcb}_t
python3 -I $H/add_tracks.py $in $t.kicad_pcb \
 '/USB_DM|F|0.2|135.75,23.97;135.75,25.9;135.05,26.6;135.05,30.637;135.05,37.0;134.75,37.3' \
 '/USB_DM|F|0.2|135.75,23.6;135.75,23.1;135.95,22.9;136.55,22.9;136.75,23.1;136.75,23.6' \
 '/USB_DP|F|0.2|136.25,23.97;136.25,25.35;136.4,25.5,v;136.95,26.05;136.95,30.637;136.95,37.0;137.25,37.3' \
 '/USB_DP|F|0.2|135.25,23.97;135.25,25.25;135.1,25.4,v' \
 '/USB_DP|B|0.2|135.1,25.4;135.2,25.5;136.4,25.5' \
 '/CC2|F|0.2|134.25,23.97;134.25,25.9,v' '/CC2|B|0.2|134.25,25.9;131.0,25.9,v' '/CC2|F|0.2|131.0,25.9;131.0,27.6875' \
 '/CC1|F|0.2|137.25,23.97;137.25,25.4;137.75,25.9,v' '/CC1|B|0.2|137.75,25.9;141.0,25.9,v' '/CC1|F|0.2|141.0,25.9;141.0,27.6875' \
 '/VBUS_USB|F|0.6|133.6,23.97;133.6,25.0;132.5,26.1' '/VBUS_USB|F|1.0|132.5,26.1;132.5,37.05;132.25,37.3' \
 '/VBUS_USB|F|0.6|138.4,23.97;138.4,25.0;139.3,25.9;139.3,27.2,v;138.5,27.2,v' \
 '/VBUS_USB|F|0.6|132.5,27.2,v;133.3,27.2,v' '/VBUS_USB|B|0.8|132.5,27.2;139.3,27.2' \
 '/VBUS_USB|F|0.4|136.0,27.2,v;136.0,28.363' \
 '+12V|F|2.5|160.0,27.75;153.0,34.75;153.0,35.8' \
 'GND|F|0.4|132.8,24.0;131.68,24.0' 'GND|F|0.4|139.2,24.0;140.32,24.0' \
 'GND|F|0.4|136.0,30.637;136.0,31.8,v' >/dev/null
python3 -I $H/add_gnd_zones.py $t.kicad_pcb $out 0.2 0.25
rm -f $t.kicad_pcb
kicad-cli pcb drc --refill-zones --save-board -o /dev/null $out >/dev/null 2>&1 || true
cp $out ${out%.kicad_pcb}_f.kicad_pcb
MINSEP=${MINSEP:-1.0} python3 -I $H/gnd_stitch.py ${out%.kicad_pcb}_f.kicad_pcb $out 4
rm -f ${out%.kicad_pcb}_f.kicad_pcb
kicad-cli pcb drc --refill-zones --save-board -o /dev/null $out >/dev/null 2>&1 || true
