# Status: RobotBoard

**Where things stand (2026-12-26, night):** after the Owner's deep dive, V1 is a NUCLEO-H755ZI-Q (STM32H755) plugged straight onto a 300 × 160 mm main board.
- The Owner hand-solders the Zio sockets; power comes in on VIN (~7.5 V, JP2 on 3–4).
- Ethernet to the Linux computer is the point of V1.
- Mode A (the ESP32 as the main brain) is kept, chosen by unfitted 0 Ω either/or links.
- The custom H757 module is shelved for later, and the carrier board idea is retired.
- No deadline.

The ElectricalTeam folder holds the full record:
- `Jobs/2026-12-RobotBoard/OwnerDecisions.md`
- `Plans/2026-12-26-H7OrderReadyPlan.md`
- `Updates/2026-12-26.md`

## What changed since 2026-12-23
- Draft8–Draft12c, Layout1e and the power board's Layout3, all checked; the cost-down and H7 sizing PDFs (branches `CostDown`, `H7Sizing`).
- **2026-12-26:**
  - the H7Main schematic pass (branch `H7Main` 0f149fb), checked "OK with fixes"; the fixes landed at 24c8e89;
  - Nucleo pin map V2.1, agreed with Firmware;
  - a placement study (300 × 160), checked.

## If we stopped right now
- **Half done:**
  - `H7Main` 24c8e89: the checker's fixes are committed and pushed, awaiting the checker's glance;
  - `MainBoardNucleo` (cut at 24c8e89; the builder pushes it as it works): the Nucleo fold-in schematic, in progress;
  - placement waits for ST's MB1363 CAD zip. The Owner said yes, but st.com timed out on 12-26.
- **Shelved or retired:** `H757Module` 3d0ebc0 (later); `NucleoCarrier` adde8a9 (retired; its README keeps the carrier pin map).
- **Unchanged:** `MainBoardRouting` 422d543, `PowerBoardRouting` a9031f4, `V1SchematicDraft` 8accd32 (Draft12c, Layout1e).
- **Safe to repeat:** everything. Nothing has been ordered. The only install is the Freerouting binary below.
- **Downloads:** datasheets, manuals, app notes and reference designs from makers and major distributors, under the team's standing yes. Each is logged with its source, size and sha256 in the ElectricalTeam folder at `Jobs/2026-12-RobotBoard/Datasheets/Downloads.tsv`. They include ST UM2408, DS12930, DS12931, AN4938 and the MB1363 schematic.
- **Installed:** the Freerouting CLI 2.6.0 binary (Owner's yes, 2026-12-23), in ElectricalTeam `Tools/Freerouting-2.6.0/`, not in git; its checksum matched the release's.
- **Next:** fixes → fold-in schematic → checker → CAD files → placement → 1:1 print and STEP for Mechanical → routing → DRC → order package (no ordering without the Owner).
- **How to build:** see `README.md` and `Hardware/ToolchainTest/README.md`.
- **Accounts:** GitHub repo afugs98/RobotBoard (SSH). No fab account used, no quotes.

## Usage
- 2026-12-26: lead (Opus) plus two builders, four researchers, a placement planner and five checker runs.
- 2026-12-23: lead (Opus) plus six researchers and one checker (four rounds).
- 2026-12-22: lead (Opus) plus nine helpers (seven researchers or fetchers, one board builder, one checker).
