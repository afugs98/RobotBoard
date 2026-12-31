#!/bin/zsh
# measure_dir.sh <dir>: ab_measure (islands, copper, vias) and KiCad DRC (unconnected) on <dir>/RobotBoardV1.kicad_pcb
set -u
D=$1
AB=${0:A:h:h}
PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
M=/private/tmp/claude-501/s/859286711241/scratchpad/RobotBoardAB/Hardware/V1/Scripts/RouteAB/ab_measure.py
P0=$(md5 -q $D/RobotBoardV1.kicad_pro); B0=$(md5 -q $D/RobotBoardV1.kicad_pcb)
nice -n 10 $PY $M $AB/codeB/Hardware/V1/Scripts $D/RobotBoardV1.kicad_pcb $D/m.json 2>&1 | grep -v "assert"
nice -n 10 $K pcb drc --format json --severity-all --refill-zones -o $D/drc.json $D/RobotBoardV1.kicad_pcb > $D/drc.out 2>&1
python3 -c "
import json,collections,sys
d=json.load(open('$D/drc.json'))
u=len(d.get('unconnected_items',[]))
c=collections.Counter(v['type'] for v in d.get('violations',[]))
m=json.load(open('$D/m.json')); m['drc_unconnected']=u; m['drc_violations']=dict(c); json.dump(m,open('$D/m.json','w'),indent=1)
print('$D'.split('/')[-1], 'DRC unconnected', u, dict(c))"
[ "$P0" = "$(md5 -q $D/RobotBoardV1.kicad_pro)" ] && [ "$B0" = "$(md5 -q $D/RobotBoardV1.kicad_pcb)" ] && echo "files unchanged by measuring" || echo "WARNING: measuring changed a file"
