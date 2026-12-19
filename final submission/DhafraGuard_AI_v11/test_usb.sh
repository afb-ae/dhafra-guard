#!/bin/bash
set -eu
v4l2-ctl --list-devices
ls -l /dev/v4l/by-id/ 2>/dev/null || true
for d in "$@"; do
 v4l2-ctl -d "$d" --list-formats-ext
 timeout 15 ffmpeg -nostdin -hide_banner -loglevel error -f v4l2 -input_format "${FORMAT:-mjpeg}" -video_size 640x480 -i "$d" -frames:v 10 -f null -
 echo "$d: captured 10 frames"
done
