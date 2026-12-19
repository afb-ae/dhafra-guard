# DhafraGuard AI 11.0 — standalone integration build
Target: Jetson Nano JetPack 4.6 / Python 3.6. Internet required for first install. No old project paths are used. Models and Python dependencies are downloaded, not bundled. Package repositories and ARM wheels must remain available.

1. Extract to Desktop; cd ~/Desktop/DhafraGuard_AI_v11; bash install.sh; bash run.sh.
2. Configure two distinct USB capture devices (prefer /dev/v4l/by-id). Reconnect. Verify both previews and AI results.
3. With rated servo supply, common ground and clear travel, open Configuration > Pan–Tilt. Enable manual, adjust home, verify directions and limits, save current position as HOME. Arm from the calibration window for this session. Subsequent launches automatically arm after a fresh secondary frame and AI initialization. STOP disables PWM and automatic startup for the current session. Support the tilt bracket before disabling PWM.
4. Edit each zone at its fixed/home view: click four convex corners clockwise. Camera 2 physical-zone assessment is unavailable during movement; fire screening continues. No physical zone compensation or person-following is implemented. Non-person target following is based on existing YOLO detection and class/centroid association; fast motion and target loss require hardware validation. No model training was performed.
5. Set verified coordinates in location settings. For embedded Google Static Maps export GOOGLE_MAPS_API_KEY before running; enabled API/billing and internet required. Without key, coordinates and browser link remain. No GPS fix is inferred.
6. Fire is experimental color screening (not a certified detector). Fire popup provides UAE Civil Defence 997 instructions, not automatic public emergency dialing. Verify all alarms and audio. GSM contacts require authorization and compatible network.
7. Preserve previous folders and evidence until standalone installation and hardware tests pass. Then move old folders to Trash using file manager, not permanent deletion. No old virtual environment is required by this installer.

Checks performed in build environment: Python 3.6 grammar parse, shell syntax, archive integrity. No Jetson, cameras, GSM, Google API or physical servo tests performed. Earlier experimental extensions are retained, not newly validated. Settings and demonstration dialogs remain within one application process.
