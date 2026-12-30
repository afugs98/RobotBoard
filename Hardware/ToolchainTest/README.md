# ToolchainTest: KiCad toolchain smoke test

*2026-12-22, ElectricalTeam board builder. Throwaway board; not for manufacture.*

> **Dated record (note added 2026-12-30).** The autorouter part below is out of date. The Owner approved Freerouting CLI 2.6.0 on 2026-12-23. It's a native arm64 program, needs no Java, and is kept outside git in the ElectricalTeam folder, `Tools/Freerouting-2.6.0/` (its README has the command). The current routing commands are in `Hardware/V1/README.md` (Routing and Regenerate) on the main-board branches. The KiCad paths below still hold.

**Result: 4 of 5 steps worked. Autorouting is blocked:** the only Freerouting on this Mac is an old version (1.4.x, 2020) that cannot run without opening a window.

## Versions

| Tool | Version | Path |
|---|---|---|
| KiCad / kicad-cli | 10.0.6 | `/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli` |
| KiCad bundled Python (pcbnew) | 3.9.13, pcbnew 10.0.6 | `/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3` |
| kipy (KiCad IPC API client) | kicad-python 0.8.0 | `~/anaconda3/envs/kicad-codex/bin/python` |
| Java | OpenJDK 17.0.20.1 | `~/Cesrobo/KiCAD+Codex_Testing/PCB_Testing/First_Test_Revision_1/tools/jdk-17.0.20.1+1-jre/Contents/Home/bin/java` (run in place, not copied) |
| Freerouting | 1.4.x (`eu.mihosoft.freerouting`, built 2020-04-19) | same `tools/` folder, `freerouting-executable.jar` (run in place) |

## Steps

### 1. KiCad API: worked
Read-only calls only (ping and version); no board or document access.
```
~/anaconda3/envs/kicad-codex/bin/python -c "from kipy import KiCad; k=KiCad(); print('ping:', k.ping()); print('version:', k.get_version())"
```
Output: `ping: None` (no error, so the socket answered) and `version: 10.0.6 (10.0.6)`.

### 2. Build a tiny board headlessly: worked
`build_board.py` uses KiCad's bundled pcbnew. It draws a 30×20 mm Edge.Cuts outline, places R1 (`Resistor_SMD:R_0805_2012Metric`) and J1 (`Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical`) from KiCad's stock libraries, adds nets SIG and GND (R1.1–J1.1, R1.2–J1.2) and no tracks. It saves `ToolchainTest.kicad_pcb` and exports `ToolchainTest.dsn`.
```
cd <this folder>
/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 build_board.py
```
Output: `footprints: 2 nets: 2 tracks: 0` and `DSN export: True`. The board also printed one harmless wx warning (`create wxApp before calling this`), which is normal for standalone pcbnew.
KiCad also wrote `ToolchainTest.kicad_pro` and `.kicad_prl` next to the board.

### 3. Autoroute round trip (DSN, Freerouting, SES): FAILED at Freerouting
- DSN export: worked (`ToolchainTest.dsn`, see step 2).
- Freerouting: I ran it once with Java's headless switch, which makes opening a window impossible. Its log was kept in the scratchpad, not in this repo:
  ```
  java -Djava.awt.headless=true -jar freerouting-executable.jar -de ToolchainTest.dsn -do ToolchainTest.ses -mp 20
  ```
  Result: `java.awt.HeadlessException`, exit 1, no `.ses`. Freerouting 1.4.x has no headless mode: its batch mode builds its Swing board window (`BoardFrame`) even with `-de/-do`. Codex's routing log (`~/Cesrobo/KiCAD+Codex_Testing/logs/freerouter.log`) shows the same version, so Codex's routing run must have opened a window on screen.
- I did **not** retry without the headless switch, because that would open a window on the Owner's Mac.
- SES import (`pcbnew.ImportSpecctraSES`) and `ToolchainTest-routed.kicad_pcb`: not done, because there was no `.ses` to import. Codex's `import_route.py` shows the call: `ImportSpecctraSES(board, path)`, then `SaveBoard`.
- Track count: 0 before. No "after" count, since routing never ran.

### 4. DRC and previews: worked (on the unrouted board)
Because no routed board exists, these ran on `ToolchainTest.kicad_pcb`.
```
C=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
$C pcb drc --severity-all -o Exports/ToolchainTest-2026-12-22-drc.rpt ToolchainTest.kicad_pcb
$C pcb export svg --mode-single --exclude-drawing-sheet --fit-page-to-board -l F.Cu,F.SilkS,F.Mask,Edge.Cuts -o Exports/ToolchainTest-2026-12-22-top.svg ToolchainTest.kicad_pcb
$C pcb render --side top -o Exports/ToolchainTest-2026-12-22-top.png ToolchainTest.kicad_pcb
```
- DRC: 0 violations, 2 unconnected items (SIG and GND). That's expected for a board with no tracks.
- SVG: `Exports/ToolchainTest-2026-12-22-top.svg`.
- PNG: `pcb render` exists in 10.x and works headless (3D raytrace, about 0.2 s). Output: `Exports/ToolchainTest-2026-12-22-top.png` (1600×900).

## What's missing / next

To finish the autoroute step, the Owner needs to pick one of these:
1. **Get Freerouting 2.x** (its own jar, run with the same Java 17). It has a real headless mode (`--gui.enabled=false`). This is a download, so it needs the Owner's yes. This is the recommended choice.
2. **Let Freerouting 1.4 open its window** for a few seconds during routing. That needs no install, but a window pops up on the Owner's screen each run.
3. **Skip autorouting** and route by script (pcbnew `PCB_TRACK`) or by hand in KiCad.

After that, rerun step 3, then step 4 on `ToolchainTest-routed.kicad_pcb`. This time, also compare the track count before and after, and expect 0 unconnected items.

## Update, 2026-12-22 11:31: the round trip works with the window allowed (option B)

Wags relayed the Owner's choice: let Freerouting 1.4 open its window for now. The full round trip then worked:

| Step | Result |
|---|---|
| Freerouting 1.4, window allowed, `-mp 5` | Routed and saved the `.ses` in about 2 s, then exited on its own (exit 0). No manual exit step needed with `-do`. |
| SES import (`import_route.py`, bundled pcbnew) | `ImportSpecctraSES` True; tracks 0 → 4; saved as `ToolchainTest-routed.kicad_pcb` (input kept). |
| DRC on the routed board | 0 violations, 0 unconnected. `Exports/ToolchainTest-2026-12-22-routed-drc.rpt` |
| Preview | `Exports/ToolchainTest-2026-12-22-routed-top.png` (render) and `-routed-top.svg`. |

Command (run from any scratch folder; Java and the jar are run in place from Codex's read-only tools folder, nothing copied):

```sh
T=~/Cesrobo/KiCAD+Codex_Testing/PCB_Testing/First_Test_Revision_1/tools
"$T/jdk-17.0.20.1+1-jre/Contents/Home/bin/java" -jar "$T/freerouting-executable.jar" \
  -de ToolchainTest.dsn -do ToolchainTest.ses -mp 5
```

Notes:
- Freerouting 1.4's only routing option is `-mp` (max passes); its other options are `-de -di -do -dr -l -s -test -w`. The optimizer can't be switched off, so a big board can sit at "Generating snapshot" for minutes (Codex's FirstTest took about 5 minutes) before it saves. Cap runs with a timeout.
- Option A (Freerouting 2.x, true no-window mode) is a download and is in the stage 1 report's questions for the Owner.
