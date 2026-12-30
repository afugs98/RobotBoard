#!/bin/zsh
# freeroute_run.sh <dir> <name> <max_passes> <unused> [extra flags...]: one Freerouting 2.6.0 run on <dir>/<name>.dsn,
# writing <name>.ses and the DEBUG log <name>-fr.log; set NECK=true for automatic neckdown. Analytics and telemetry
# are turned off per run by flag (Freerouting's own settings file is not edited).
D=$1; N=$2; MP=$3; TO=$4; shift 4
FR=/Users/afuglem/Initiatives/Projects/ElectricalTeam/Tools/Freerouting-2.6.0/bin/freerouting-cli
cd $D
IGN=$(cat $N-ignore.txt)
nice -n 10 $FR -de $N.dsn -do $N.ses --router.autorouter.max_passes=$MP --router.fanout.enabled=false \
  --router.automatic_neckdown=${NECK:-false} --router.autorouter.fallback_strategies=continue \
  --router.autorouter.ignore_net_classes=$IGN --router.max_threads=2 \
  --usage_and_diagnostic_data.disable_analytics=true --profile.allow_telemetry=false \
  --logging.console.level=DEBUG "$@" > $N-fr.log 2>&1 &
P=$!
echo $P > $N-fr.pid
wait $P
echo "exit $?"
