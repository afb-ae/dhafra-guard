#!/bin/bash
set -euo pipefail
PORT=/dev/ttyTHS1
[ -c "$PORT" ] || { echo "UART missing: $PORT"; exit 1; }
sudo usermod -aG dialout "$USER"
printf '%s\n' 'SUBSYSTEM=="tty", KERNEL=="ttyTHS1", GROUP="dialout", MODE="0660"' | sudo tee /etc/udev/rules.d/99-dhafraguard-uart.rules >/dev/null
sudo udevadm control --reload-rules
sudo udevadm trigger --subsystem-match=tty --sysname-match=ttyTHS1
sudo chgrp dialout "$PORT"
sudo chmod 660 "$PORT"
ls -l "$PORT"
id
sudo fuser -v "$PORT" || true
echo 'If nvgetty owns the port and you do not use the serial console, stop it with sudo systemctl disable --now nvgetty.'
echo 'Launch with: sg dialout -c "bash run.sh" (or log out and back in first).'
