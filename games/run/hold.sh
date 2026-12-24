#!/bin/bash
# Started once by start.sh, through Windows. Keeps WSL open, keeps Windows awake and keeps the service running.
# It is not a start-up entry. It ends when the games are finished, halted or stopped.
cd "$(dirname "$0")/.." && . run/env.sh
export XDG_RUNTIME_DIR="/run/user/$(id -u)"
R="$MELEE_LOCAL/runs"
over() { [ -e "$R/mot_done" ] || [ -e "$R/mot_halt.txt" ] || ! tail -n 1 "$R/mot_control" | grep -qx run; }
exec 9>>"$R/mot_hold.lock"
flock -n 9 || exit 0
while ! over; do
  systemctl --user is-active -q melee-objective || systemctl --user start melee-objective
  # Ends by itself after 10 minutes, so nothing is left behind if WSL stops.
  timeout 700 /mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe -NoProfile -ExecutionPolicy Bypass \
    -File "$(wslpath -w probes/keep_awake.ps1)" -Minutes 10 </dev/null >>"$R/mot_hold.log" 2>&1 9>&- &
  for _ in $(seq 60); do
    sleep 10
    over && break
  done
done
exit 0
