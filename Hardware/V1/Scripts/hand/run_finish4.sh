#!/bin/sh
# MainBoardFinish4: one --ripold run on cff772c's 113 stuck nets, with a memory watch. Ran 10:59-12:15 on
# 2026-12-31 in rs/f4/run (cff772c's board and the repo .kicad_pro copied there); --only from finish4_only.txt.
# Then: hand/restore_nets.py <cff772c board> <out> <out> BRAKE3_SNS,BRAKE4_SNS (see its header).
W=/private/tmp/claude-501/s/859286711241/scratchpad/RobotBoardFinish4/Hardware/V1
R=/private/tmp/claude-501/s/859286711241/scratchpad/rs/f4/run
PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
cd $R
L=$R/route.log; M=$R/mem.log
echo "# MainBoardFinish4 --ripold run (rs/f4/run): --passes=0 --small --only=<cff772c's stuck nets> --first=route_first_finish4.txt --ripold=1.0 --ripmax=2" > $L
date >> $L
nice -n 20 $PY $W/Scripts/route_board.py --norailgap --board=$R/RobotBoardV1.kicad_pcb --passes=0 --small --only=$(cat $W/Scripts/hand/finish4_only.txt) --first=$W/Scripts/route_first_finish4.txt --ripold=1.0 --ripmax=2 >> $L 2>&1 &
RP=$!
echo "router pid $RP" > $M
while kill -0 $RP 2>/dev/null; do
  f=$(memory_pressure | awk '/free percentage/{print $5}' | tr -d '%')
  echo "$(date +%H:%M) free ${f}% rss $(ps -o rss= -p $RP 2>/dev/null)" >> $M
  if [ -n "$f" ] && [ "$f" -lt 8 ]; then echo "MEMORY TIGHT ($f%): router stopped" >> $M; kill $RP; fi
  sleep 120
done
wait $RP; echo "router exit $?" >> $M
date >> $L
