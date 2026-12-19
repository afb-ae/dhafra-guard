# DhafraGuard AI v11 — judge entry point

DhafraGuard AI is a prototype for local camera-based hazard and restricted-zone monitoring. This repository contains its v11 code, setup material, hardware photos, and dashboard evidence.

## Start here

- **[Judges' guide](JUDGES.md)** — working-MVP summary, evidence, data reality, novelty, and how to inspect the project.
- **[Complete standalone v11 package](final%20submission/DhafraGuard_AI_v11/)** — source, config, install/run scripts, sounds, and demo evidence in the layout expected by the scripts.
- **[Data-flow diagrams](final%20submission/documentation/DATA_FLOW.md)** — system block diagram and runtime flowchart.
- **[Technical notes](final%20submission/documentation/TECHNICAL_NOTES.md)** — architecture, run instructions, limitations, and validation status.
- **[v11 setup guide](final%20submission/DhafraGuard_AI_v11/README_V11.md)** — installation and initial configuration.
- **[Hardware and demo evidence](final%20submission/demo/README.md)** — prototype photo, dashboard screenshots, and setup/testing guides.
- **[Functioning code map](final%20submission/DhafraGuard_AI_v11/FUNCTIONING_CODE.md)** — runtime responsibilities of the source files.

## Project layout

```text
final submission/
├── audio/                         # Alert and status sounds
├── configuration and scripts/     # v11 config, installer, launch and diagnostic scripts
├── demo/                           # Judge-facing photos, screenshots, and guides
│   └── screenshots/
├── documentation/                 # Setup, code map, diagrams, and technical notes
└── python/                         # v11 application modules
```

See [JUDGES.md](JUDGES.md) first. This is a prototype demonstration, not a certified safety system.

The repository's categorized folders remain easy to browse. Use the standalone v11 package for installation and execution so the scripts find the app, configuration, and sounds at their expected relative paths.
