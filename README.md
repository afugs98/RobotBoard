# RobotBoard

The circuit boards for the Cesrobo robot (Verdauto brand): first, the robot's main board V1. Designed by the ElectricalTeam (Claude), checked before anything lands on `master`.

## Layout

| Folder | What's in it |
|---|---|
| `Reports/` | Dated reports, e.g. the stage 1 options report. Never overwritten. |
| `Hardware/V1/` | The KiCad project for main board V1 (stage 2, after the Owner's go). |
| `Hardware/ToolchainTest/` | A tiny board proving the headless KiCad + autorouter toolchain (on branch `ToolchainTest` until it's merged). |
| `Releases/<yyyy-mm-dd>-V1-RevA/` | Fab exports (Gerbers, drills, BOM, placement, previews). Never overwritten; each revision sent to fab is tagged `V1-RevA`, `V1-RevB`, ... |
| `Team/` | The team's notes for this board: `Status.md`, `Backlog.md`, `Updates/<yyyy-mm-dd>.md`. |

The job card lives outside the repo, at `~/Initiatives/Projects/ElectricalTeam/Jobs/2026-12-RobotBoard/JobCard.md`.

## How to build

Everything runs headless; the KiCad window is never needed.

- KiCad 10.0.6 CLI: `/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli` (ERC, DRC, Gerbers, drills, BOM, previews).
- Board scripting: KiCad's bundled Python (`pcbnew`).
- Autorouter: Freerouting and the Java it needs. Neither is ever committed (see `.gitignore`); `Hardware/ToolchainTest/README.md` records which version, where it lives on the Owner's Mac and the exact commands.

## Rules

- Work on branches; every change is checked before it merges to `master`.
- Ordering boards and parts is the Owner's; nothing here places an order.
