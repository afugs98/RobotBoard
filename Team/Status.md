# Status: RobotBoard

**Where things stand (2026-12-23):** the Owner answered questions 1–8a. Q1 changed the plan: V1 gets our own H-bridge drivers on all four wheels, plus an MDDS30 fallback port. The H-bridge options report and the e-stop one-pager are checked (four rounds) and on master: `Reports/2026-12-23-HBridgeOptions.md` and `Reports/2026-12-23-EstopOptions.md`. The interface is agreed with Firmware's lead. Q8a (ESP32 now, a JLCPCB-populated STM32H7 with a large display and Ethernet later) is being written up as an architecture options page. Draft6 schematic: branch `V1SchematicDraft` (29eef18), not merged; Draft7 waits on the Owner's choices from the H-bridge report (N1–N5).

## If we stopped right now
- **Half done:** the STM32H7 architecture options page (research running; nothing in the repo yet). Draft7 hasn't started.
- **Safe to repeat:** everything; nothing ordered, installed or downloaded.
- **Next:** the architecture page, checked, to master; then Draft7 once the Owner answers N1 (one board or main board plus two power boards) and the datasheet downloads (N3).
- **How to build:** see `README.md` and `Hardware/ToolchainTest/README.md`.
- **Accounts:** GitHub repo afugs98/RobotBoard (SSH). No fab account used.

## Usage
- 2026-12-23: lead (Opus) plus six researchers and one checker (four rounds).
- 2026-12-22: lead (Opus) plus nine helpers (seven researchers or fetchers, one board builder, one checker).
