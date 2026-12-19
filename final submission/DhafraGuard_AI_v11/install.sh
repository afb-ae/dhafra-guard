#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_CORETYPE=ARMV8
mkdir -p logs models
sudo apt-get update
sudo apt-get install -y python3-venv python3-pip python3-tk ffmpeg alsa-utils v4l-utils i2c-tools curl espeak
if [ -L .venv ]; then echo 'Refusing external virtual environment'; exit 1; fi
python3 -m venv .venv
.venv/bin/python -m pip install 'pip==21.3.1' 'setuptools<60' wheel
.venv/bin/python -m pip install 'numpy==1.19.5' 'opencv-python==4.5.5.64' 'pyserial==3.5'
fetch(){ if [ ! -s "models/$1" ]; then curl --fail --location --retry 3 "$2" -o "models/$1.part"; mv "models/$1.part" "models/$1"; fi; }
fetch yolov4-tiny.cfg https://raw.githubusercontent.com/AlexeyAB/darknet/master/cfg/yolov4-tiny.cfg
fetch coco.names https://raw.githubusercontent.com/AlexeyAB/darknet/master/data/coco.names
fetch yolov4-tiny.weights https://github.com/AlexeyAB/darknet/releases/download/darknet_yolo_v4_pre/yolov4-tiny.weights
.venv/bin/python -c 'import cv2,numpy,serial,tkinter; cv2.dnn.readNetFromDarknet("models/yolov4-tiny.cfg","models/yolov4-tiny.weights")'
if ! getent group i2c >/dev/null; then sudo groupadd -r i2c; fi
sudo usermod -aG i2c,video,dialout "$USER"
echo 'KERNEL=="i2c-1", GROUP="i2c", MODE="0660"' | sudo tee /etc/udev/rules.d/99-dhafra-i2c.rules >/dev/null
sudo udevadm control --reload-rules
sudo udevadm trigger --subsystem-match=i2c-dev
if [ ! -w /dev/i2c-1 ]; then echo 'I2C not writable: reconnect hardware or log out/in if group newly added.'; fi
echo 'Standalone installation complete. Run bash run.sh.'
