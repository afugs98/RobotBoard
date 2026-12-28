# Zio socket positions from ST's UM2408 drawing (2026-12-28)

**Status: measured from the manual, not from ST's CAD files.** The checker re-derived them independently: 98 of 98 pads agree within 0.027 mm. Before any board order, check them against ST's CAD files or the real Nucleo (Wags, 2026-12-28; see Limits).

**Why:** placement needs the four Zio socket positions. ST's MB1363 CAD zip is still unreachable: st.com serves its PDFs but times out on the zip and the product page. No distributor hosts the zip. So these positions are measured from the mechanical drawing in ST's own user manual, which is already downloaded and logged: `Datasheets/ST-UM2408-Nucleo144-H7-MB1363-Rev6.pdf`, page 14, Figure 5.

## Method

1. **Extract the drawing.** Figure 5 is a 300 ppi raster (1560 × 2442 px), not vector art. It's extracted as is (`pdfimages`) into `ZioFromUM2408/UM2408-Fig5-embedded.png`.
2. **Find every pad.** Every round or square pad is found as a dark blob (`blobs.py`). Each pad's position is the center of its blob. Square pads (fill ≥ 0.9) mark pin 1.
3. **Set the scale.**
   - **Across:** from the two outer morpho columns, 63.50 mm apart (15.854 px/mm).
   - **Down:** from the first and last morpho rows, 88.90 mm apart (15.895 px/mm).
   - The two scales differ by 0.26–0.28 %, so each direction gets its own. The board outline proves the difference is real: with the x scale the width is 69.995 mm (ST: 70.00), and with the y scale the height is 133.30 mm (ST: 133.34). With one scale, x 55.88 would be off by about 0.16 mm.
4. **Put the pads in KiCad's frame.** Positions are in the frame of KiCad's `Module:ST_Morpho_Connector_144_STLink_MountingHoles` footprint, the one already on the board as H1503. Its origin is morpho pin 1 (the outer left column, first row), and it isn't mirrored. The drawing is a top view in the same orientation, with ST-LINK at the top. The extra 2-pin headers at the top corners have pins at y = −27.94 and −25.40 in both the drawing and KiCad (pads 145–148).

Scripts: `ZioFromUM2408/blobs.py`, `fit.py`, `zio.py`. Run them with `python3 -I`. They read the PNG only.

## Result (mm, footprint frame; every row 2.54 mm)

| Socket | Pins | Odd pins at x | Even pins at x | Pin 1 and 2 at y | Last row at y | Pin 1 square found |
|---|---|---|---|---|---|---|
| CN8 | 2 × 8 | 7.62 | 10.16 | 10.16 | 27.94 | yes |
| CN9 | 2 × 15 | 7.62 | 10.16 | 33.02 | 68.58 | yes |
| CN7 | 2 × 10 | 53.34 | 55.88 | 1.016 | 23.876 | yes |
| CN10 | 2 × 17 | 53.34 | 55.88 | 27.94 | 68.58 | yes |

- **Fit:**
  - every measured pad is within 0.03 mm of these grid values;
  - the blob finder skipped the CN10 row at y 48.26 (pins 17 and 18), where ST's 50.80 mm dimension line runs through the pads. The checker's edge scans clear of the line give (53.340, 48.260) and (55.879, 48.259): the table is complete;
  - one pixel of the drawing is 0.063 mm.
- **CN7 is off the 2.54 mm grid by 1.016 mm (40 mil).** It was measured at 0.397 of a pitch, which is 1.008 mm.

## Cross-checks

- **ST's own dimensions land on Zio pins** (the strongest evidence; found by the checker):
  - the bottom "48.26 mm" dimension's extension lines are at x 7.622 and 55.879: the CN8/CN9 odd column to the CN7/CN10 even column. The "45.72 mm" lines are the holes, at 8.891 and 54.610;
  - the left "20.32 mm" runs from y 68.569 (the last CN9 row) to 88.879 (the last morpho row);
  - "16.51 mm" and "12.70 mm" match within 0.03 mm.
- **Top view, not mirrored:**
  - U14 (LQFP-144) is numbered counterclockwise, 1 at bottom left;
  - the morpho pin-1 squares sit at (0, 0) and (60.96, 0), which are KiCad pads 1 and 73;
  - the ST-LINK USB (CN1) is centered at x ≈ 45.7, inside KiCad's Fab box (41.75–49.75);
  - UM2408 §7.16 (p. 37): the Zio connectors are female on top and male underneath. So our female sockets take the Nucleo's bottom pins with the Nucleo top-up, and the top-view frame is right.

- **Odd pins:** the odd pins are in the left column of every socket in UM2408 Figure 17 (page 36, same orientation), and the square pads say the same.
  - On CN8, NRST is pin 5 and VIN is pin 15, both odd, so they sit at x 7.62. VIN is the last row, next to CN9, which is the Arduino power-header order.
- **Arduino geometry:**
  - CN7's last row is 4.064 mm (160 mil) above CN10's first row. That is the Arduino Uno's well-known gap between D7 and D8.
  - The power/analog and digital Arduino columns are 48.26 mm (1.9 in) apart, VIN lines up with D7, and A5 with D0, as on the Uno R3.
  - CN8 and CN9 are one blank row apart.
  - The bottom rows of CN9 and CN10 line up.
- **Holes:** KiCad's footprint holes agree with UM2408's dimensions:
  - top holes 48.28 mm apart, against ST's 48.26;
  - bottom holes 45.71 mm apart, against 45.72;
  - left top hole 3.81 mm above morpho row 1, against 3.81;
  - right top hole 2.50 mm above, against ST's label 2.56 (the drawing itself measures 2.545);
  - middle hole 15.35 mm left of the right top hole, against 15.24 (0.11 mm);
  - middle hole 50.80 mm below the right top hole, against 50.80.

  The holes don't set the socket positions. Our standoffs go through them, so a 0.1 mm error there is taken up by the hole clearance.

## Limits

- **Measured, not taken from ST's CAD files.** The positions come from a drawing in ST's manual. The grid fit is tight, and every offset is a whole number of 0.1 in steps (or the known 40 mil and 160 mil Arduino offsets). So an error above about 0.05 mm is unlikely, but this is still an estimate.
- **A real-board check before ordering:**
  - The 1:1 printable outline will mark every Zio pin.
  - The Nucleo arrives 12-29. Laying it on the print, with its pins on the dots, catches a whole-row or 40 mil error in any socket. It can't catch 0.05 mm.
  - Printers scale x and y differently. Measure the print's 100 mm scale bar both ways with calipers first.
  - Caliper checks on the real Nucleo: CN8 odd column to CN7 even column = 48.26 mm; CN7 last row to CN10 first row = 4.06 mm; the last rows of CN9 and CN10 level.
  - If ST's zip arrives first, its drill file replaces this measurement.

## For placement

- These positions are in H1503's own frame. Apply H1503's rotation to them, and keep H1503 on F.Cu: a bottom-side flip mirrors x.
- UM2408 §7.17: the morpho headers CN11/CN12 aren't fitted by default, so no morpho pins stick out underneath. If anyone fits them, they'll hit the main board.
- **KiCad's generic footprint has the user USB in the wrong place.** Its Fab/courtyard box is at x 8.75–16.75. On the MB1363, CN13 sits at about x 12.9–22.4, roughly 4.6 mm further right. Don't use those footprint graphics as a keep-out.
