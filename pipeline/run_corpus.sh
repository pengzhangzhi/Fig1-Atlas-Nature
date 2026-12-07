#!/usr/bin/env bash
# Annotate the whole corpus, newest papers first, while the fetch stage is still filling in.
#
# n3_annotate is resumable and re-reads fig1_<key>.jsonl on every pass, so looping it picks up
# whatever the fetcher has checkpointed since the last pass. The loop ends when a pass finds
# nothing to do and the fetcher has exited.
#
# Usage: run_corpus.sh <key> [workers]
set -u
KEY="${1:-natcommun}"
W="${2:-64}"
PY=/work/zp70/fig1-atlas-cache/env/bin/python
CACHE=${FIG1N_CACHE:-/work/zp70/fig1-nature-cache}
cd "$(dirname "$0")"

count() { ls "$CACHE"/ann/*.json 2>/dev/null | wc -l; }

while true; do
  before=$(count)
  fetching=0; pgrep -f "n2_fetch.py $KEY" > /dev/null && fetching=1
  "$PY" -u n3_annotate.py "$KEY" --workers "$W" --order recent
  after=$(count)
  echo "=== $(date +%H:%M) annotated: $after (+$((after - before))) ==="
  # stop only when the fetcher had already exited BEFORE this pass and the pass added nothing
  if [ "$fetching" = 0 ] && [ "$before" = "$after" ]; then
    echo "=== complete at $(date +%H:%M): $after annotated ==="
    break
  fi
  sleep 30
done
