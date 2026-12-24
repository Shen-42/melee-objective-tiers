#!/bin/bash
# Install the service file, start the games, and keep WSL open for them.
# The last line of mot_control says whether the games should run: "run" or "stop".
cd "$(dirname "$0")/.." && . run/env.sh
mkdir -p "$HOME/.config/systemd/user"
cp run/melee-objective.service "$HOME/.config/systemd/user/melee-objective.service"
echo run >>"$MELEE_LOCAL/runs/mot_control"
systemctl --user daemon-reload
systemctl --user start melee-objective
/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe -NoProfile -Command \
  "Start-Process -WindowStyle Hidden wsl.exe -ArgumentList '-d','$WSL_DISTRO_NAME','--exec','$PWD/run/hold.sh'"
