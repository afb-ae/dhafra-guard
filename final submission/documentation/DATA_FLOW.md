# DhafraGuard AI v11 — data flow

These diagrams summarize the v11 code path. **Solid paths** represent the intended live camera-processing flow when hardware is connected and configured. Optional paths depend on corresponding hardware or external services. The application's demo scenario panel is simulated and is not part of the live camera data path.

## System block diagram

```mermaid
flowchart LR
    C1[USB camera 1<br/>fixed view] --> CAP[Camera capture workers<br/>FFmpeg / V4L2]
    C2[USB camera 2<br/>tracking view] --> CAP
    CFG[config.json<br/>device paths, formats,<br/>confidence, zone polygons] --> APP
    MODEL[YOLOv4-tiny assets<br/>weights, config, labels] --> DNN
    CAP --> FRAME[RGB frames]
    FRAME --> DNN[OpenCV DNN inference<br/>CPU in documented build]
    DNN --> DET[Boxes, classes,<br/>confidence scores]
    DET --> ZONE[Zone checks and<br/>short-lived association]
    ZONE --> RISK[Risk / visibility helpers]
    ZONE --> APP[App coordinator]
    RISK --> APP
    APP --> UI[Local dashboard<br/>overlays, status, counters]
    APP --> LOG[Local event and<br/>application logs]
    APP --> SOUND[Local alert audio]
    APP --> REPLAY[Optional short evidence clips]
    APP --> PT[Optional pan/tilt<br/>I²C PWM controller]
    APP --> GSM[Optional SIM808 modem<br/>SMS/call requires setup]
    APP --> MAP[Optional map display<br/>manual coordinates / internet]
    SIM[Demo scenarios<br/>SIMULATION ONLY] -. simulated actions .-> UI
    SIM -. no live GSM transmission .-> SOUND
```

## Runtime flowchart

```mermaid
flowchart TD
    A[Start run.sh] --> B[Load config and initialize UI]
    B --> C[Load model and labels]
    C --> D{Camera configured and available?}
    D -- No --> E[Show waiting/error state; operator checks device]
    E --> D
    D -- Yes --> F[Capture current camera frame]
    F --> G[Run object detector]
    G --> H[Filter detections and associate short-lived tracks]
    H --> I[Check object points/boxes against configured image zones]
    I --> J[Update risk helpers and dashboard overlays/status]
    J --> K{New event past cooldown?}
    K -- No --> N[Append available event/log data]
    K -- Yes --> L[Show alert and play local sound]
    L --> M{Optional external/device action configured?}
    M -- No --> N
    M -- Yes --> O[Pan/tilt or GSM path, if enabled and hardware works]
    O --> N
    N --> P[Continue with next frame]
    P --> F
    SIM[Operator opens Demo Scenarios] -. simulated scenario only .-> UI[Dashboard]
```

## Data fields and boundaries

| Data | Produced by | Used for |
| --- | --- | --- |
| RGB frame and capture timestamp/sequence | Camera worker | Preview and detector input |
| Class, confidence, bounding box | OpenCV DNN + configured model | Overlay and zone/risk checks |
| Short-lived track ID and image point | App detector | Associate nearby same-class detections over a few seconds |
| Normalized zone polygon | `config.json` | Per-frame image-plane membership test |
| Event label/time and incident state | App logic | Dashboard, audio, local event log |
| Station coordinates | Operator configuration | Optional map view; not a GPS fix |

The model weights are fetched during installation rather than bundled. The zone coordinates are image-relative, not surveyed world coordinates. The dashboard marks physical-zone status unverified while the tracking camera moves. Alerts from the demo scenario dialog are simulated; don't treat them as actual modem transmissions. See [technical notes](TECHNICAL_NOTES.md) and [testing notes](../demo/TESTING_NOTES.md).
