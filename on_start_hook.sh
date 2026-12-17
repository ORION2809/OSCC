#!/bin/bash
# Lightning Studio on_start hook — auto-relaunches the OralPath MIL supervisor.
# Idempotent: if supervisor is already running or training is fully complete,
# does nothing.

RUN=/home/zeus/oralpath_runs/mil_prod
SUP=/home/zeus/oralpath/supervisor_mil.sh

# Deferred install so script doesn't run before pip deps ready etc.
[ -x "$SUP" ] || exit 0

# Already running?
if [ -f "$RUN/supervisor.pid" ] && kill -0 "$(cat "$RUN/supervisor.pid")" 2>/dev/null; then
  echo "[on_start] supervisor already running pid=$(cat "$RUN/supervisor.pid")"
  exit 0
fi

# Already done?
if [ -f "$RUN/.phase_training.done" ]; then
  echo "[on_start] training complete; nothing to do"
  exit 0
fi

# Relaunch under nohup, streaming to a fresh log rotate.
nohup "$SUP" >> "$RUN/supervisor.log" 2>&1 &
echo "[on_start] launched supervisor pid=$!"