# DhafraGuard AI v11 — technical notes for reviewers

## Architecture

- `app.py` coordinates the Tkinter dashboard, detector, zone/event state, optional integrations, and logs.
- `camera.py` starts FFmpeg against V4L2 camera devices, reads RGB frames on a worker thread, and tracks frame sequence/time.
- OpenCV DNN loads the configured YOLOv4-tiny model and class names. Detections are thresholded and non-maximum suppression is applied per class.
- The app tracks nearby detections of the same class for short periods and checks object points/boxes against configured polygons.
- `intelligence.py` contains experimental image-plane risk/visibility helpers and replay/report utilities.
- `pantilt.py` controls an optional PCA9685-style PWM path over I²C; safe power and mechanical calibration are required.
- `gsm.py` implements optional serial modem operations. The demo panel is explicitly simulation-only and does not send GSM messages.
- `stationmap.py` supports a map view from operator-entered site coordinates; coordinates are not read from GPS.

See the [data-flow diagrams](DATA_FLOW.md) and [functioning code map](FUNCTIONING_CODE.md).

## Run the v11 project

The documented target is Jetson Nano with JetPack 4.6 and Python 3.6. Use the v11 package files in `final submission/`:

1. Extract the v11 package on the target device.
2. From its root, run `bash install.sh` and wait for dependency/model setup to finish. First install requires network access.
3. Configure camera devices/formats and the camera-specific zone polygons in `config.json`.
4. Connect cameras and verify that both previews and detector results update.
5. Run `bash run.sh`. Review `logs/application.log`, `logs/camera.log`, and event output if startup or capture fails.
6. Enable optional pan/tilt or GSM only after the hardware is wired, configured, and safely calibrated. Use STOP to disable servo PWM.

See [README_V11.md](README_V11.md) and [HARDWARE_SETUP.md](../demo/HARDWARE_SETUP.md) for details. Model assets and dependencies are fetched by the installer and are not committed as binaries.

## What is live versus simulated/configured

- **Live in the demonstrated hardware setup (team-reported):** camera feeds, model detections, dashboard refresh, alerts, and pan/tilt tracking. The software path reads connected camera frames, performs inference, and uses resulting detections for the UI and event logic.
- **Simulation:** the “SIMULATION ONLY” scenario window simulates alerts/actions; it is not evidence of an external SMS/call.
- **Configured, not sensed:** station coordinates and zone polygons are operator-provided settings. There is no GPS fix implied by the map.
- **Optional integrations:** modem, map service/API, and servo behavior require the right setup and were not independently validated in the build notes.
- **Evidence limits:** dashboard captures are selected snapshots. They do not establish measured detection accuracy, latency, reliability, or a full end-to-end hardware test record.

## Novelty stated conservatively

The project contribution is the integration of local multi-camera video, on-device object detection, image-space zone checks, short-lived object association, an operator dashboard, and local event logging. It uses an existing YOLOv4-tiny model via OpenCV; the project does not claim a newly trained model. The code also includes experimental risk/visibility heuristics and an optional pan/tilt path, which need real-world validation.

## Current limitations and validation gaps

- Zones are image-plane polygons; no calibrated physical-space zones or moving-camera compensation are implemented.
- The dashboard capture reports the tracking camera's physical zone as unverified while it moves; interpret that alert as an image/display event, not proof of physical-world zone membership.
- Short-lived image association is not cross-camera identity matching.
- CPU inference may process camera streams alternately; simultaneous full-rate inference is not guaranteed.
- Fire screening is experimental color-based candidate screening, not certified detection.
- Target setup and physical camera, servo, modem, and external map behavior require validation on the actual hardware.
- No performance metrics or repeatable test results are included. Report results only after recording the actual build, configuration, test conditions, and outcomes.
- This prototype is not certified for security, fire, or life-safety decisions.

## Partnership bonus

No collaboration is claimed because the team reports that it has no proof of a confirmed partner collaboration to submit.
