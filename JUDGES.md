# DhafraGuard AI v11 — judges' guide

## Working MVP

DhafraGuard AI is an edge-oriented prototype that uses camera video, object detection, configured image-space zones, and an operator dashboard to surface potential hazards. The categorized source is available in [`final submission/python/`](final%20submission/python/) and [`final submission/configuration and scripts/`](final%20submission/configuration%20and%20scripts/). For install/run, use the [complete standalone v11 package](final%20submission/DhafraGuard_AI_v11/) so the scripts' relative paths resolve correctly.

## Hardware evidence

The [hardware overview](final%20submission/demo/screenshots/01-hardware-overview.jpeg) shows the two cameras, tracking mechanism, SIM808 GSM/GPRS module, PWM controller, and Jetson Nano. The [dashboard screenshots](final%20submission/demo/screenshots/) show a live tracking state and a critical alert. Station and regional coordinates are masked. The tracking camera detects and tracks objects live. Its restricted-zone polygon is defined in image coordinates; when the camera pans or tilts, the view-to-world mapping changes and the software does not recalibrate the polygon against a fixed physical boundary. The displayed alert is real, but it is an image-space alert, not proof that an object crossed a verified physical-world boundary. These selected images do not establish measured accuracy or reliability.

See [demo materials](final%20submission/demo/README.md) for image descriptions and [hardware setup notes](final%20submission/demo/HARDWARE_SETUP.md) for a cautious setup checklist.

## How data flows

1. USB camera streams supply frames to the capture workers.
2. OpenCV's DNN interface runs the configured YOLOv4-tiny model on frames.
3. Detections are associated into short-lived tracks and checked against configured image-space polygons.
4. Risk/zone results update the local dashboard; event logic can produce audio and append records to local logs.
5. Optional pan/tilt and GSM paths use their configured hardware. These integrations need working, connected hardware and operator setup.

See the [block diagram and flowchart](final%20submission/documentation/DATA_FLOW.md) for the full path.

## What was live and what was not demonstrated

**Live in the demonstration (team-confirmed):** both connected camera feeds, object detection on captured frames, dashboard updates, alerting, and object tracking operated on live camera input. The screenshots show selected moments from that live run; they are not replayed or simulated detections. The application has a separate, clearly labeled “SIMULATION ONLY” panel for exercising alert actions, but that panel was not used for the submitted live-demo evidence.

**GSM and location test status:** The team reports one successful test with a SIM card installed: the SIM808 operated, confirming the GSM notification path at least once. The location information shown during that test was correct, according to the team. GSM and location behavior were not tested repeatedly, so reliability across runs has not been established. The dashboard can also show Dhafra reference coordinates entered in configuration; the screenshot's “not GPS” label applies to that reference value, not to a GPS fix. For moving Camera 2, the image-space zone does not represent a calibrated fixed physical boundary. Its alerts are live visual detections, but must not be described as verified physical-world zone incursions. Fire screening is an experimental visual heuristic, not a certified detector.

In short, the demonstrated camera and detection workflow was live; “simulation” refers only to the separate optional software panel, not to the submitted camera evidence. The code notes also document functions that have not been verified on target hardware. The repository does not include independent test logs proving measured accuracy, latency, or reliability. See [testing notes](final%20submission/demo/TESTING_NOTES.md). Do not imply certification or emergency-service readiness.

## Technical notes and run instructions

- Target environment: Jetson Nano / JetPack 4.6 as described in the v11 documentation.
- First installation requires internet to install dependencies and retrieve model assets.
- From `final submission/DhafraGuard_AI_v11/`, run `bash install.sh`, then `bash run.sh` on the documented target device.
- Configure the two camera device paths, formats, and image-space polygons in `config.json`; verify previews and detections on the actual unit.
- Calibrate pan/tilt only with a suitable power supply, supported bracket, clear travel, and STOP access. GSM alerts require a SIM, active service, and configured modem/contact settings; use an authorized consenting contact.

Full guidance: [v11 setup](final%20submission/DhafraGuard_AI_v11/README_V11.md), [technical notes](final%20submission/documentation/TECHNICAL_NOTES.md), and [functioning code map](final%20submission/DhafraGuard_AI_v11/FUNCTIONING_CODE.md).

## Novelty and contribution

The contribution emphasized here is the integration of local multi-camera monitoring, image-space restricted-zone checks, short-lived object tracking, a live operator dashboard, and event logging in one prototype workflow. The project uses an existing YOLOv4-tiny model through OpenCV; it does not claim a newly trained model or a new detection algorithm. The judges can inspect the implementation in `app.py`, `camera.py`, `intelligence.py`, and `pantilt.py`.

## Partnership bonus

No partnership bonus is claimed. The team has stated that it has no proven collaboration evidence to submit. No outreach, intended contact, or unconfirmed relationship is represented as a partnership.

## Repository map

- [`final submission/python/`](final%20submission/python/) — application and runtime modules
- [`final submission/configuration and scripts/`](final%20submission/configuration%20and%20scripts/) — config, installer, launcher, diagnostics
- [`final submission/audio/`](final%20submission/audio/) — alert and status WAV files
- [`final submission/documentation/`](final%20submission/documentation/) — code map, v11 setup, diagrams, technical notes
- [`final submission/demo/`](final%20submission/demo/) — hardware/dashboard evidence and setup/testing guides
- [`final submission/DhafraGuard_AI_v11/`](final%20submission/DhafraGuard_AI_v11/) — complete standalone package, with the relative paths expected by its scripts

This judges' guide is intended as the repository's first stop. The live demonstration video is available in this [Google Drive folder](https://drive.google.com/drive/folders/1AGGB6yABoj4mTD3cWyDv1SzWOij0p4NH?usp=sharing). Screenshot evidence is in the demo folder.
