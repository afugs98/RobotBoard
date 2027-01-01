#!/bin/zsh
# freeroute2_run.sh <dir> <name> <max_passes> [extra flags...]: one Freerouting 2.6.0 run on <dir>/<name>.dsn at
# nice 20, writing <name>.ses and the DEBUG log <name>-fr.log (MainBoardFreeroute2; from freeroute_run.sh on
# MainBoardFreeroute). Analytics and telemetry are off by flag (Freerouting's own settings file is not edited).
# Fan-out, neck-down, the optimizer and via-in-pad are off; 2 threads (another builder shares the Mac).
D=$1; N=$2; MP=$3; shift 3
FR=/Users/afuglem/Initiatives/Projects/ElectricalTeam/Tools/Freerouting-2.6.0/bin/freerouting-cli
cd $D
IGN=$(cat $N-ignore.txt)
nice -n 20 $FR -de $N.dsn -do $N.ses --router.autorouter.max_passes=$MP --router.fanout.enabled=false \
  --router.automatic_neckdown=false --router.autorouter.fallback_strategies=continue \
  --router.autorouter.ignore_net_classes=$IGN --router.max_threads=2 --router.optimizer.enabled=false \
  --router.autorouter.via_in_pad=false \
  --usage_and_diagnostic_data.disable_analytics=true --profile.allow_telemetry=false \
  --logging.console.level=DEBUG "$@" > $N-fr.log 2>&1 &
P=$!
echo $P > $N-fr.pid
wait $P
echo "exit $?"
