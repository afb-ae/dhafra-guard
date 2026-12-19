#!/bin/bash
cd "$(dirname "$0")"
export OPENBLAS_CORETYPE=ARMV8
cat /etc/nv_tegra_release
ls -l /dev/video* /dev/ttyTHS* 2>/dev/null
v4l2-ctl --list-devices
for d in /dev/video[0-9]*; do v4l2-ctl -d "$d" --list-formats-ext; done
ffmpeg -version | head -1
.venv/bin/python -c 'import numpy,cv2; print(numpy.__version__,cv2.__version__,hasattr(cv2,"dnn"))'
