# Functioning Code — DhafraGuard AI 11.0

This document explains how the v11 source files cooperate at runtime. It is a code map and operational walkthrough, not a claim that the hardware has been tested. The current implementation is the code in this repository; `README.md` contains the installation instructions.

## Runtime sequence

```text
run.sh
  └─ app.py (Tkinter application and coordinator)
       ├─ config.json (camera, zone, model, serial, site settings)
       ├─ camera.py (camera discovery and capture workers)
       ├─ Detector in app.py
       │    ├─ OpenCV DNN + YOLOv4-tiny model/labels
       │    ├─ zone/object association and event generation
       │    ├─ intelligence.py (risk scoring, replay/report helpers)
       │    └─ fire.py (experimental visual fire-color screen)
       ├─ extensions.py (additional interface features)
       ├─ pantilt.py (pan/tilt controls and calibration)
       ├─ gsm.py (optional modem status, SMS/call actions)
       ├─ stationmap.py (location/map helpers)
       ├─ sounds/*.wav (audio feedback)
       └─ logs/ (events, application log, saved evidence)
```

## File responsibilities

| File | Role |
| --- | --- |
| `app.py` | Starts the UI, loads configuration, runs inference workers, updates dashboards, coordinates alerts, demo actions, logs, and UI controls. It contains the `Detector` class and the `App` controller. |
| `camera.py` | Camera enumeration and capture interfaces used for the primary and secondary streams. |
| `intelligence.py` | Risk assessment and supporting replay/report functionality used by the app. |
| `fire.py` | Experimental color-based candidate flame screening. It is not a certified fire detector. |
| `extensions.py` | Additional UI and feature extensions connected to the main application. |
| `pantilt.py` | Pan/tilt controls and calibration workflow. Physical safe setup is required. |
| `gsm.py` | Serial modem communication for optional contact operations. |
| `stationmap.py` | Site location/map display helpers. |
| `config.json` | Default hardware paths, detector thresholds, zones, and site options. |
| `install.sh` | Installs Jetson/Linux dependencies, creates `.venv`, fetches model assets, and configures device groups/rules. |
| `run.sh` | Verifies the local environment and launches `app.py`, teeing console output to `logs/application.log`. |
| `sounds/` | WAV files played for state and modem alerts. |

## Detailed processing path

1. **Launch and setup.** Run `bash run.sh`. The launcher changes to its own directory, creates `logs/`, sets `OPENBLAS_CORETYPE`, verifies `.venv`, and starts Python.
2. **Configuration and interface.** `App` reads `config.json`, builds the Tkinter dashboard and settings windows, initializes queues/state, and starts camera and modem worker threads.
3. **Model initialization.** A background loader builds the OpenCV DNN model from the configured weights/configuration and loads class labels. The model is not trained by this application; weights are downloaded during install.
4. **Camera capture.** Camera workers use configured device paths/formats. Each live frame is made available for preview and queued for processing. Camera 1 is fixed; camera 2 can be connected to the pan/tilt assembly.
5. **Detection and restricted-zone check.** The detector creates a normalized polygon from `zone` or `zone2`, executes YOLO inference, filters overlapping boxes, associates nearby detections into short-lived tracks, and checks object points/boxes against the polygon. Matching objects produce active hazard descriptions and cooldown-limited events.
6. **Risk and fire checks.** The risk helper evaluates detected object motion/occupancy and produces risk outputs. When enabled, `fire.py` screens for candidate flame regions; repeated hits can raise an experimental warning. These visual heuristics require validation and can produce false positives/negatives.
7. **Display and alert handling.** Results return through a thread-safe queue. The UI updates camera overlays, status lights, charts, incident counts, and sounds. The operator can run demo scenarios. Demo mode simulates actions rather than contacting external services.
8. **Logging and evidence.** Events are appended to the CSV log under `logs/`; application output goes to `logs/application.log`; snapshots are saved under `logs/` when available.
9. **Optional integrations.** Pan/tilt functions depend on correctly powered and calibrated hardware. GSM actions depend on a compatible configured modem and valid consenting contact. Map embedding depends on valid location values, network access, and an enabled API key.

## What “working” requires

- The target is Jetson Nano with JetPack 4.6 and compatible Python 3.6 packages as specified by the installer.
- `install.sh` completes and downloads model files successfully.
- Both camera paths and capture formats match the connected devices.
- The configured polygons are calibrated for the camera views. They are image coordinates, not surveyed physical-space zones.
- Camera, servo, modem, alert audio, and map behavior are checked on their real hardware/services before demonstration.
- Live messaging is tested only with an authorized consenting contact. Demo mode should be used for presentation rehearsals.

## Known v11 boundaries

- Inference is CPU-based; camera streams are processed alternately rather than guaranteed simultaneous full-rate inference.
- No model training, cross-camera identity matching, person-following, or calibrated physical-zone compensation is included.
- Camera 2 physical-zone assessment is unavailable during pan/tilt movement; fire screening continues.
- Fire screening is experimental, not a certified detector.
- Public emergency dialing is not automated; the interface provides instructions only.
- Build notes report no physical Jetson, camera, GSM, API, or servo validation. Validate before relying on any result.
