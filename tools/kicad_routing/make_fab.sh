#!/bin/sh
# Regenerate JLCPCB fab outputs from Kicad/Eeloo_Pad.kicad_pcb (zones must already be refilled+saved).
set -e
K=$(cd "$(dirname "$0")/../../Kicad" && pwd); cd "$K"
rm -rf fab/gerber fab/*.zip fab/*.csv; mkdir -p fab/gerber
kicad-cli pcb export gerbers -o fab/gerber/ --layers "F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts" --subtract-soldermask Eeloo_Pad.kicad_pcb >/dev/null
kicad-cli pcb export drill -o fab/gerber/ --format excellon --excellon-units mm --excellon-separate-th --generate-map --map-format gerberx2 Eeloo_Pad.kicad_pcb >/dev/null
kicad-cli pcb export pos -o fab/pos_raw.csv --format csv --units mm --side both --exclude-dnp Eeloo_Pad.kicad_pcb >/dev/null
python3 -I "$(dirname "$0")/make_fab.py" "$K" 2>&1 | grep -v "Debug\|GetWidth\|assert"
rm -f fab/pos_raw.csv
(cd fab/gerber && zip -q ../Eeloo_Pad_gerbers_JLCPCB.zip *.gtl *.gbl *.gtp *.gbp *.gto *.gbo *.gts *.gbs *.gm1 *.drl)
echo "fab outputs regenerated in $K/fab"
