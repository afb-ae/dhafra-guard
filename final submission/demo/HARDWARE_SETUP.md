# Hardware and setup guide

This guide summarizes the visible prototype components and v11 setup notes. It does not replace the Jetson, camera, modem, or servo manufacturers' instructions. Confirm the actual wiring and ratings on the hardware before powering it.

## Visible prototype components

The supplied hardware overview image labels a fixed camera, a tracking mechanism, a SIM808 GSM/GPRS module, a PWM controller, and a Jetson Nano. The image does not establish exact wiring, pin assignments, power ratings, or which pins are safe to use. Verify these from the actual build and component datasheets before connecting power.

## Software target

The v11 package targets NVIDIA Jetson Nano with JetPack 4.6 and Python 3.6. Its installer expects Linux and internet access for package/model downloads. It is not a Windows installation script.

## Setup sequence

1. Place the application files together in the layout expected by the launcher: `app.py`, its imported Python modules, `config.json`, `install.sh`, `run.sh`, and the `sounds/` directory must be available from the project directory. The GitHub submission currently stores these in separate review folders, so assemble/copy them into a working directory before running the scripts.
2. On the Jetson, run `bash install.sh` from the application directory. The script installs packages, creates `.venv`, downloads YOLO assets, and changes device group/udev permissions. Review its actions before running it; sudo access is required.
3. If group memberships changed, log out and back in or reboot.
4. Connect both USB cameras. Confirm their device paths on the Jetson; configure `device`, `device2`, `format1`, and `format2` in `config.json`. Stable `/dev/v4l/by-id/` paths are preferable where available.
5. Start with `bash run.sh`. Verify both camera previews and AI readiness in the interface.
6. Configure each restricted zone from its stationary camera view by selecting four convex corners clockwise. Save and verify the overlay against the intended camera view.
7. Before using pan/tilt, verify the servo supply rating, common ground, mechanical clearance, direction, and travel limits. Keep the mechanism supported during calibration. Use the STOP control to disable PWM as described in the v11 notes.
8. Configure GSM contacts and site coordinates only with verified, authorized values. Exercise demo mode before any real contact action. Never use public emergency numbers as test contacts.

## Known setup boundaries

- `zone` and `zone2` are image-space polygons, not surveyed physical boundaries.
- Camera 2 physical-zone assessment is unavailable while that camera is moving; fire screening continues.
- The fire check is experimental color screening, not a certified detector.
- Google Static Maps embedding needs a valid environment-provided `GOOGLE_MAPS_API_KEY`, enabled API/billing, and network access. Do not commit a key.
- No physical Jetson, camera, GSM, map API, or servo validation is claimed by this guide.
