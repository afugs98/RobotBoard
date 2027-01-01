#!/bin/sh
# MainBoardRouteSmall fixes 2, hand step: local rip-up for the islands a route_board --only run left open.
# For each "FAILED NET: island at (x0, y0)-(x1, y1)" line in LOG: take out the thin signal copper of other nets
# within R mm of the island, or 2R if there is none (rip.py --thin; never the R5 guarded nets), route NET and then the nets taken out
# (route_board --only), in LOG's order, and keep the result only if the board's unconnected count went down; else restore.
# usage: localrip.sh SCRIPTS BOARD LOG [R=1.0] [unconnected now, else the last count in LOG] [wide]
# "wide": take out any copper in the box (not only thin), except the guarded nets, the planes and the power trunks
# (PACK_PROT, BRAKE_PWR, MOTOR_BUS, GND, 3V3, 3V3_PERIPH), the one-layer WSn_PWR and the switch nodes; the router routes what it took out again at its floor.
S=$1; B=$2; LOG=$3; R=${4:-1.0}
PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
F="swig/python\|assert\|debug: adding\|wxapp"
KEEP=$(python3 -c "import re,sys; t=open(sys.argv[1]).read(); print(','.join(re.findall(r'\"([A-Z0-9_]+)\"', re.search(r'^GUARDED = \{(.*?)\}', t, re.S|re.M).group(1))))" $S/route_board.py)
THIN=--thin
if [ "$6" = wide ]; then THIN=; KEEP="$KEEP,PACK_PROT,BRAKE_PWR,MOTOR_BUS,GND,3V3,3V3_PERIPH,WS1_PWR,WS2_PWR,WS3_PWR,WS4_PWR,BUCK_SW,TRK_SW,NVB_SW,AUX_SW"; fi
D=$(dirname $B)
U=${5:-$(grep -o "unconnected now [0-9]*" $LOG | tail -1 | grep -o "[0-9]*$")}
grep "^FAILED" $LOG | awk "!seen[\$0]++" | while read -r L; do
  NET=$(echo "$L" | sed 's/^FAILED \([^:]*\):.*/\1/')
  A=$(echo "$L" | sed 's/.*island at \(([^)]*)-([^)]*)\).*/\1/')
  set -- $(echo "$A" | tr -d '()' | sed 's/)-(/ /;s/-/ /;s/,/ /g')
  RIP="removed: nothing"
  for RR in $R $(echo "$R * 2" | bc); do
    X0=$(echo "$1 - $RR" | bc); Y0=$(echo "$2 - $RR" | bc); X1=$(echo "$3 + $RR" | bc); Y1=$(echo "$4 + $RR" | bc)
    cp $B $D/lr_bak.kicad_pcb
    RIP=$(nice -n 20 $PY $S/hand/rip.py $B "--box=$X0,$Y0,$X1,$Y1" $THIN "--keep=$KEEP" 2>&1 | grep -o "removed.*")
    [ "$RIP" != "removed: nothing" ] && break
  done
  if [ "$RIP" = "removed: nothing" ]; then echo "skipped $NET at $A: no copper to take within $RR mm"; continue; fi
  NETS=$(echo "$RIP" | sed 's/removed: //;s/ [0-9]*//g;s/, /,/g' | tr ',' '\n' | grep -v "^$NET$" | grep -v nothing | tr '\n' ',')
  nice -n 20 $PY $S/route_board.py --norailgap --board=$B --passes=1 --small --only=$NET,${NETS%,} 2>&1 | grep -v -i "$F" > $D/lr.log
  U1=$(grep -o "unconnected now [0-9]*" $D/lr.log | tail -1 | grep -o "[0-9]*$")
  if [ -n "$U1" ] && [ "$U1" -lt "$U" ]; then
    echo "KEPT $NET at $A: $RIP; unconnected $U -> $U1"; U=$U1
  else
    cp $D/lr_bak.kicad_pcb $B; echo "undone $NET at $A: $RIP; unconnected $U -> $U1"
  fi
done
