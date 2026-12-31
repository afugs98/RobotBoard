#!/bin/zsh
# Waits (no CPU) until 01:30 Mountain 12-31 and for each route run to end, then measures each one, one at a time.
AB=${0:A:h:h}
until [ $(date +%s) -ge $(date -j -f "%Y-%m-%d %H:%M" "2026-12-31 01:30" +%s) ]; do sleep 300; done
for d in ref/full4 ref/full5rf ref/03c9070 ref/81924ee; do $AB/tools/measure_dir.sh $AB/$d; done
left=(A B Bshuf Bvip Bfloors)
while [ ${#left} -gt 0 ]; do
  for r in $left; do
    if grep -q "router exit" $AB/runs/$r/run.meta 2>/dev/null; then
      echo "== $r: $(grep -E 'router exit|PRO ' $AB/runs/$r/run.meta | tr '\n' ' ')"; grep "pass 1" $AB/runs/$r/route.log
      $AB/tools/measure_dir.sh $AB/runs/$r
      left=(${left:#$r})
    fi
  done
  sleep 300
done
echo ALL DONE
