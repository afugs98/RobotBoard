#!/bin/zsh
# route_run.sh <run name> <code dir (holds Hardware/V1/Scripts)> [hash seed] [extra router args...]
# One full routing pass from 089ce85's unrouted board, in its own folder, with the repo's .kicad_pro beside it.
# Env AB_OFF (if set) is passed through to the router (partial runs).
set -u
AB=${0:A:h:h}
NAME=$1; CODE=$2; SEED=${3:-0}; shift 3 2>/dev/null || shift $#
PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
D=$AB/runs/$NAME
mkdir -p $D
cp $AB/start/RobotBoardV1.kicad_pcb $AB/start/RobotBoardV1.kicad_pro $D/
PRO_MD5=f680b4b6233060737ba54dec7ed7bd63
{
  echo "run $NAME code $CODE seed $SEED off=${AB_OFF:-} order=${AB_ORDER:-} args $* start $(date)"
  echo "pro md5 before: $(md5 -q $D/RobotBoardV1.kicad_pro)"
  echo "board md5 before: $(md5 -q $D/RobotBoardV1.kicad_pcb)"
  echo "code md5: $(cat $CODE/Hardware/V1/Scripts/*.py | md5 -q)"
} > $D/run.meta
PYTHONHASHSEED=$SEED /usr/bin/time -l nice -n 20 $PY $CODE/Hardware/V1/Scripts/route_board.py \
   --board=$D/RobotBoardV1.kicad_pcb --passes=1 --small "$@" > $D/route.log 2> $D/route.err
RC=$?
{
  echo "router exit $RC end $(date)"
  echo "pro md5 after: $(md5 -q $D/RobotBoardV1.kicad_pro)"
  [ "$(md5 -q $D/RobotBoardV1.kicad_pro)" = "$PRO_MD5" ] && echo "PRO OK" || echo "PRO CHANGED"
  echo "board md5 after: $(md5 -q $D/RobotBoardV1.kicad_pcb)"
} >> $D/run.meta
