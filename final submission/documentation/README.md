# DhafraGuard AI 11.0

DhafraGuard AI is a Jetson Nano prototype for live restricted-zone monitoring using two USB cameras, object detection, experimental fire-color screening, event logging, and optional operator-confirmed GSM notifications. Version 11.0 is the current release in this package.

> **Prototype status:** Fire screening is experimental and is not a certified detector. This project does not automatically dial public emergency services. Validate all behavior on the target hardware before operational use.

## Features

- Two USB camera streams with configurable device paths and formats.
- YOLOv4-tiny object detection and configurable image-space restricted zones.
- Risk/event assessment, on-screen overlays, status indicators, sound alerts, and CSV event logging.
- Experimental fire-color screening.
- Pan/tilt support through the Jetson interface; requires safe, validated wiring and calibration.
- Optional GSM contact actions with confirmation and demo mode.
- Optional location/map display; map embedding requires a Google Maps Static API key.

## Hardware and software

The v11 installer targets **NVIDIA Jetson Nano, JetPack 4.6, Python 3.6**. It needs internet access for the first installation to download system packages, Python packages, and YOLO model files. The scripts install Linux/Jetson dependencies and are not Windows setup scripts.

## Quick start

1. Copy this folder to the Jetson Nano and open a terminal in it.
2. Install dependencies and download model files:

   ```bash
   bash install.sh
   ```

3. If the installer adds your account to device-access groups, log out and back in (or reboot) so the new memberships apply.
4. Connect both USB cameras and confirm their Linux device paths. Prefer stable `/dev/v4l/by-id/` paths where available. Edit `config.json` for `device`, `device2`, formats, and site settings as needed.
5. Start the application:

   ```bash
   bash run.sh
   ```

6. In Configuration, reconnect cameras and confirm both previews and AI results. Set the restricted zones by selecting four convex corners clockwise for each camera view, then save.
7. Before using pan/tilt, verify the rated servo power supply, common ground, mechanical clearance, travel limits, and direction. Calibrate at the stationary home view; use STOP to disable PWM.
8. Configure contacts and coordinates only with verified values. Test alerts in demo mode first; live contact actions require a valid consenting contact and user confirmation.

## How the application works

1. `run.sh` enters the project directory, prepares the OpenBLAS setting, creates the log directory, and starts `app.py` inside `.venv`.
2. `app.py` loads `config.json`, creates the Tkinter command-center interface, opens camera workers, and initializes AI inference in a background thread.
3. `camera.py` discovers and reads the configured USB camera streams. The UI renders previews while worker threads process frames.
4. The detector in `app.py` loads the YOLO model and labels specified by `config.json`, runs inference, filters detections, associates short-lived tracks, checks objects against configured image-space zones, and emits events.
5. Risk calculations and report/replay helpers are provided by `intelligence.py`; `fire.py` performs experimental visual color screening. `extensions.py`, `pantilt.py`, `stationmap.py`, and `gsm.py` add optional UI, motor, map, and modem behavior.
6. Events and evidence are written under `logs/`. Configuration changes are saved to `config.json`. Audio alerts use the WAV files in `sounds/` and system `aplay`.
7. Detection logic is CPU inference; actual frame rates, camera compatibility, modem behavior, servo behavior, map rendering, and thermal performance depend on the target hardware and need on-device validation.

## Configuration

Important `config.json` values include:

- `device`, `device2`: camera device paths.
- `format1`, `format2`: camera capture formats (`mjpeg` or `yuyv422`).
- `model`, `model_config`, `labels`: YOLO model files downloaded into `models/`.
- `confidence`: detector confidence threshold.
- `zone`, `zone2`: normalized coordinates defining image-space zones, not calibrated physical-world boundaries.
- `serial_port`, `baud`: modem/serial connection settings.
- `site`, `phone`, `contact`: site and contact metadata.
- `fire_enabled`: toggles the experimental fire color screen.

Do not commit personal phone numbers, secrets, or a real API key. Set `GOOGLE_MAPS_API_KEY` in the runtime environment if map tiles are required and the API is enabled for the account.

## Repository layout

```text
.
├── README.md                 # Project overview, install, usage, safety notes
├── FUNCTIONING_CODE.md       # Code walkthrough and runtime flow
├── app.py                    # Tkinter UI, detector and orchestration
├── camera.py                 # Camera acquisition
├── intelligence.py           # Risk assessment, replay and report helpers
├── extensions.py             # Optional interface and feature extensions
├── fire.py                   # Experimental fire-color screening
├── pantilt.py                # Pan/tilt controls and calibration
├── gsm.py                    # GSM serial operations
├── stationmap.py             # Location/map display
├── config.json               # Default runtime configuration
├── install.sh                # Jetson/Linux setup and model download
├── run.sh                    # Application launcher
├── diagnose.sh               # Diagnostic helper
├── fix_uart.sh               # UART setup helper
├── test_usb.sh               # USB camera helper
├── sounds/                   # Alert audio assets
├── models/                   # Downloaded runtime model assets (not tracked)
├── logs/                     # Runtime logs and evidence (not tracked)
└── .venv/                    # Local Python environment (not tracked)
```

## GitHub setup and contribution flow

1. Put the v11 project files at the repository root so `bash install.sh` and `bash run.sh` work from that root.
2. Keep the root `README.md` as the main entry point. Retain historical version notes only in an `docs/archive/` directory if they are still useful; do not present old versions as current.
3. Keep source files, scripts, config template, and sound assets in Git. Do not check in `.venv/`, runtime logs/evidence, downloaded YOLO weights, credentials, or machine-specific camera paths.
4. Create a branch for review, e.g. `docs/v11-readme-and-code-walkthrough`; inspect changes; then open a pull request to the repository's default branch.
5. After review and hardware validation, merge through the repository's normal process and tag the release (for example `v11.0`).

Suggested organization for a growing project:

```text
repo/
├── README.md
├── FUNCTIONING_CODE.md
├── LICENSE                  # Add only after choosing a project license
├── .gitignore
├── app.py
├── camera.py
├── intelligence.py
├── extensions.py
├── fire.py
├── pantilt.py
├── gsm.py
├── stationmap.py
├── config.example.json      # Sanitized template for public GitHub use
├── install.sh
├── run.sh
├── scripts/                 # Optional maintenance helpers
├── sounds/
├── docs/
│   ├── hardware.md
│   ├── safety-and-validation.md
│   └── archive/
├── tests/                   # Add hardware-independent tests as available
├── models/                  # Download at install time; ignore model binaries
└── logs/                     # Runtime only; ignored
```

## Limitations and validation

The v11 notes state that there is no physical-zone compensation or person-following. Camera 2 physical-zone assessment is unavailable while it moves; its fire screening continues. Fire screening is experimental color analysis. No model training is included. The packaged build notes report syntax/archive checks but no Jetson, camera, GSM, Google API, or physical servo validation. Treat this as a prototype, not a certified safety system.
