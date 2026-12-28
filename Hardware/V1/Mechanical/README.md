# Main board V1: mechanical outputs

*Made 2026-12-28 from board commit **6277d7e** (branch `MainBoardPlacement`, placement fix pass 2: placed, not routed). Re-run on any later commit before anyone builds to these: one command, below.*

## Files

| File | What it is |
|---|---|
| `MainBoardV1-1to1-Letter.pdf` | The 1:1 print on US Letter: a cover page and 2 portrait tiles (A1, A2). Board outline, holes with diameters, the Nucleo outline and heights, every Zio pin as a dot (pin 1 a red square), the 5 standoff holes with 4.0 mm spacer circles, ST-LINK USB and RJ45 with cable arrows, every connector and part over 4.5 mm with its height and cable direction. 100 mm bars in x and y on every page. |
| `MainBoardV1-render-top.png`, `MainBoardV1-render-iso.png` | KiCad 3D renders (kicad-cli, high quality), with the boxes below and the Nucleo as a white box, without its keep-out envelope. |
| `MainBoardV1.step` | The board with every part: real KiCad models where this install has them, sized boxes where it doesn't, the Nucleo as boxes, and an orange keep-out envelope over the Nucleo. Origin at the board's lower-left corner. |
| `MainBoardV1-STEP-notes.md` | For Mechanical: which parts are real models and which are boxes, the hole table, keep-out heights above and below, the Nucleo stack. |
| `MainBoardV1-STEP-parts.csv` | Every footprint (1,012): real model, box (with size) or nothing, and its height and where the height comes from. |
| `MainBoardV1-STEP-boxes.json` | Every box and where it must land; `check_step.py` reads it. |
| `Checks-print.txt`, `Checks-step.txt` | The checkers' output for these files. |
| `Scripts/` | The scripts below. |

## Regenerate

```sh
bash Scripts/run_all.sh <path to Hardware/V1/RobotBoardV1.kicad_pcb> <board commit>
```

- Use a checkout or `git archive` copy of the board commit. The board's own `Scripts/check_placement.py` must sit next to it: the heights and cable directions come from it, so they match the placement report.
- Writes into this folder; a third argument picks another. Set `MECH_WORK` to keep the work files (box models, board copies) somewhere you choose.
- Needs: KiCad 10 (`kicad-cli` and its bundled Python), `python3` with matplotlib and numpy, and poppler's `pdfinfo`/`pdftocairo` for the print check. No installs; the KiCad app never opens.
- Takes ~1.5 min. It stops on any failed check.

| Script | Runs with | Does |
|---|---|---|
| `run_all.sh` | bash | All of the below, in order |
| `extract_board.py` | KiCad Python | Board → JSON: outline, holes, Nucleo, Zio pads, connectors and tall parts, 3D model status |
| `make_print_pdf.py` | python3 | JSON → the tiled 1:1 PDF |
| `check_print_pdf.py` | python3 | Measures the PDF (below) |
| `make_step.py` | KiCad Python | Board copy with boxes → `kicad-cli pcb export step` and `pcb render` |
| `check_step.py` | python3 | Reads the STEP back and checks the board and every box |
| `write_step_notes.py` | python3 | Writes the STEP notes |

## How the 1:1 scale is checked

`check_print_pdf.py`, on this file: **PASS**.
1. **Page size** (pdfinfo): every page 612 × 792 pt = 215.9 × 279.4 mm, US Letter.
2. **Scale bars, from the PDF's own drawing commands** (inflated and walked with the transform matrix): every page's x bar is 100.0000 mm and its y bar 100.0000 mm.
3. **The Zio dots, from the same commands:** CN8 odd column to CN7 even column 48.2600 mm; CN7 last row to CN10 first row 4.064 mm; all 100 dots within 0.0000 mm of the board file's pads.
4. **Rendered at 600 dpi** (pdftocairo): every bar 99.95 mm, one pixel (0.042 mm) short from edge anti-aliasing.

So the file is exact. What the printer does isn't: the Owner measures the bars on paper (cover page, step 1).

## Limits

- The stack assumes the Nucleo's morpho headers CN11/CN12 are not fitted (it ships without them). Never fit them: their pins would land on the parts under the Nucleo.

- Heights marked EST have no 3D model in this KiCad install (all Molex parts, the XT60, the ATO holders, the USB-C, the 1812 PTCs, four VSSOP LDOs, the 3-pad links). They are boxes from the courtyard, at the placement report's EST heights.
- The Nucleo is boxes only: PCB, RJ45 (13.5 mm EST), ST-LINK USB (3 mm EST), stack 8.5 mm EST. No ST CAD model was used.
- The Zio positions come from ST's manual drawing (UM2408), not ST's CAD files.
- Cables, plugs, screws and spacers aren't modeled. Cable directions are on the print.
