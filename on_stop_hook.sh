#!/bin/bash
# Lightning Studio on_stop hook — log when the studio is going to sleep at the
# 4-hour limit. The current supervisor will be killed by the OS; its sentinels
# guarantee safe resume on next start.

RUN=/home/zeus/oralpath_runs/mil_prod
LOG="$RUN/supervisor.log"
{
  echo "[$(date -u +%FT%TZ) on_stop] studio going to sleep — supervisor will be killed; sentinels preserved for resume"
  if [ -f "$RUN/supervisor.pid" ] && kill -0 "$(cat "$RUN/supervisor.pid")" 2>/dev/null; then
    echo "[$(date -u +%FT%TZ) on_stop] supervisor pid=$(cat "$RUN/supervisor.pid") was still alive (will be killed by shutdown)"
  fi
} >> "$LOG" 2>&1 || true