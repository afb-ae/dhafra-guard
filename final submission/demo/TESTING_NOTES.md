# Testing notes and evidence

## What the supplied screenshots illustrate

- The hardware overview photo shows two cameras, a tracking mechanism, SIM808 GSM/GPRS module, PWM controller, and Jetson Nano.
- The tracking dashboard photo shows two camera panels, zone overlays, tracking telemetry, and system-health fields. Station and regional coordinates have been masked.
- The alert dashboard photo shows a laptop detected in a restricted zone, with tracking telemetry. Station and regional coordinates have been masked.

The team reports that the camera feeds, detections, dashboard updates, alerts, and tracking shown in these dashboard captures were live. The screenshots are selected evidence and are not a substitute for repeatable test records.

These are selected visual examples. They do not establish measured accuracy, latency, reliability, or safe performance across all conditions.

## Validation checklist for the actual device

Record the date, device/build version, configuration, operator, result, and evidence for each test before making claims in a judging presentation.

| Area | Suggested check | Evidence to capture |
| --- | --- | --- |
| Installation | Installer completes on the intended Jetson image; model files load | Terminal output with usernames and private paths removed |
| Camera 1 and 2 | Reconnect each camera; confirm preview and AI status | Screenshot/video with private location data hidden |
| Zone detection | Test an object inside and outside each stationary zone; note false positives/negatives | Short labeled clips and test log |
| Pan/tilt | Verify direction, home, and travel limits with mechanism supported | Calibration record; do not film unsafe motion |
| GSM | Use only an authorized test contact and verify modem behavior | Redacted confirmation; omit numbers and message content |
| Audio | Confirm alert sounds and STOP behavior | Short demonstration clip |
| Fire screening | Test only as an experimental visual heuristic; do not use a live fire test | Clearly labeled simulated/controlled evidence |
| Restart and recovery | Check startup, camera disconnect/reconnect, and log output | Redacted logs and outcomes |

## Claims and limitations

Do not describe this prototype as a certified security, fire, or life-safety system. The packaged v11 notes state that fire screening is experimental, physical-zone compensation and person-following are not implemented, and some moving-camera assessment is unavailable. Hardware-specific behavior must be validated on the actual unit before claiming it works reliably.

No additional hardware test results have been created for this guide. Fill in the checklist only after performing the tests.
