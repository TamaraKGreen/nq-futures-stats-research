#!/bin/bash
# Stages 1-3 for each lower timeframe, smallest workload first. Logs in results/<tf>/log.txt
cd "$(dirname "$0")"
for tf in 15min 5min 2min 1min; do
  mkdir -p results/$tf
  { echo "== $tf $(date)"; LC_TF=$tf python3 -c "import data; h=data.nq_bars('$tf'); print(h.shape)";
    LC_TF=$tf python3 run.py stage1 && LC_TF=$tf python3 run.py stage2 && LC_TF=$tf python3 run.py stage3;
    echo "== done $tf $(date)"; } > results/$tf/log.txt 2>&1
done
