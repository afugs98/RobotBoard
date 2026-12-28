# Main board V1: STEP notes

*Board commit 6277d7e (placement fix pass: placed, not routed). Made 2026-12-28 by `Scripts/run_all.sh`; re-run it on the final commit. EST = estimate, ASSUMED = not checked.*

**`MainBoardV1.step`**: the board, 950 parts with real KiCad 3D models, 49 parts as sized boxes, and the Nucleo as 4 boxes. Units mm.

| | |
|---|---|
| Origin | The board's **lower-left corner**. x right, y up, z up. |
| Board | 300 × 160 mm, 1.6 mm thick, 2 mm corner radius. Bottom face z = 0, top face z = 1.6; every part sits on z = 1.6. (KiCad writes the board solid as the dielectric only, z −0.05 to 1.52.) |
| Tallest part | **25 mm EST above the top face**: F1001 and F101 (EST: ATO holder with the fuse standing in it, ~25 mm). |
| Nucleo | Underside 8.5 mm EST above the top face, its top 10.1 mm EST, RJ45 top **23.6 mm EST**. |
| Below the board | No parts on the bottom side. Through-hole pin tails: 1.51 mm below the bottom face in KiCad's models (J401). |
| Checked | `check_step.py` reads the STEP back: the board is 0–300 × 0–160; every box lands within 0.01 mm of its footprint; every real-model height matches the placement report. |

## Keep-out heights

Heights are above the main board's **top face** (STEP z = height + 1.6).

| Zone | Keep clear to | From |
|---|---|---|
| Whole board, above | **25 mm EST**, plus room to pull the fuses upward | F1001 (board x 21.05–27.54, y 73.96–94.45), F101 (board x 21.05–27.54, y 20.46–40.95) |
| Nucleo area (board x 224–294, y 22.66–156.06), above | **23.6 mm EST** | The Nucleo's RJ45 (13.5 mm EST above the Nucleo) |
| Rest of the board, above | 13.5 mm EST | J1001 13.5 EST; J1802 13 EST; J1803 13 EST; K1 11.5; C101 10.5 |
| Below the bottom face | **3 mm EST** | THT pin tails (1.5 mm in KiCad's models; real tails depend on trimming), plus screw heads at the holes |
| Under the Nucleo, between the boards | Parts on our board ≤ 1.25 mm; MH5's M3 screw head (3 mm EST) under the Nucleo's top-right corner. Assumes the Nucleo's morpho headers CN11/CN12 are not fitted (it ships without; never fit them) | Placement rule |

Cables need room past the board edges too: see the arrows on the 1:1 print.

## The Nucleo stack (all EST until the Owner measures the real Nucleo)

| Item | From | To | Note |
|---|---|---|---|
| Zio sockets J1502–J1505 | 0 | 8.5 | Real model (KiCad PinSocket, 8.5 mm body) |
| Nucleo PCB box, 70 × 133.34 × 1.6 | 8.5 | 10.1 | Underside on the socket tops (EST) |
| ST-LINK USB box | 10.1 | 13.1 | 3 mm EST; cable leaves toward the board's bottom edge |
| RJ45 box | 10.1 | 23.6 | 13.5 mm EST; cable leaves toward the board's top edge |
| Top keep-out envelope (orange box, STEP only) | 10.1 | 23.6 | Over the whole Nucleo outline; hide it to see the Nucleo |

Heights above our board's top face. Not modeled: the Nucleo's other parts, its male Zio pins, and the M2.5 spacers and screws at the five standoff holes (4.0 mm round spacers, ASSUMED). The Nucleo is in the frame of KiCad's ST_Morpho footprint, H1503, with the ST-LINK end toward our bottom edge.

## Holes (board mm, origin at the lower-left corner)

| Hole | x | y | Drill | For | KiCad (x, y) |
|---|---|---|---|---|---|
| MH1 | 4.00 | 4.00 | 3.2 | M3 main-board mounting (NPTH) | (54.00, 206.00) |
| MH2 | 196.00 | 156.00 | 3.2 | M3 main-board mounting (NPTH) | (246.00, 54.00) |
| MH3 | 196.00 | 4.00 | 3.2 | M3 main-board mounting (NPTH) | (246.00, 206.00) |
| MH4 | 4.00 | 156.00 | 3.2 | M3 main-board mounting (NPTH) | (54.00, 54.00) |
| MH5 | 296.00 | 156.00 | 3.2 | M3 main-board mounting (NPTH) | (346.00, 54.00) |
| MH6 | 296.00 | 4.00 | 3.2 | M3 main-board mounting (NPTH) | (346.00, 206.00) |
| Nucleo standoff 1 | 234.85 | 51.90 | 2.9 | M2.5 spacer under the Nucleo (NPTH) | (284.85, 158.10) |
| Nucleo standoff 2 | 236.15 | 126.80 | 2.9 | M2.5 spacer under the Nucleo (NPTH) | (286.15, 83.20) |
| Nucleo standoff 3 | 250.20 | 102.70 | 2.9 | M2.5 spacer under the Nucleo (NPTH) | (300.20, 107.30) |
| Nucleo standoff 4 | 281.86 | 126.79 | 2.9 | M2.5 spacer under the Nucleo (NPTH) | (331.86, 83.21) |
| Nucleo standoff 5 | 283.13 | 50.59 | 2.9 | M2.5 spacer under the Nucleo (NPTH) | (333.13, 159.41) |

## Which parts are boxes

49 parts have no 3D model in this KiCad install (the library lists one, but the file isn't shipped) or none at all (project footprints). Each is a box: its courtyard's extent (so ~0.25–0.5 mm bigger than the body each side), from the board up to the height below. Boxes are named `Box_<ref>_h<height>mm` in the STEP.

| Ref | Footprint | Box (board x × y) | Height | Height from |
|---|---|---|---|---|
| F1001 | Fuseholder_Blade_ATO_Littelfuse_Pudenz_2_Pin | 6.49 × 20.49 | 25 | EST: ATO holder with the fuse standing in it, ~25 mm |
| F101 | Fuseholder_Blade_ATO_Littelfuse_Pudenz_2_Pin | 6.49 × 20.49 | 25 | EST: ATO holder with the fuse standing in it, ~25 mm |
| J1001 | Molex_Mini-Fit_Jr_5569-02A2_2x01_P4.20mm_Horizontal | 22.24 × 6.39 | 13.5 | EST: Mini-Fit Jr right-angle, ~13.5 mm |
| J1802 | Molex_Micro-Fit_3.0_43045-2400_2x12_P3.00mm_Horizontal | 41.15 × 13.66 | 13 | EST: Micro-Fit dual-row right-angle, ~13 mm |
| J1803 | Molex_Micro-Fit_3.0_43045-2400_2x12_P3.00mm_Horizontal | 41.15 × 13.66 | 13 | EST: Micro-Fit dual-row right-angle, ~13 mm |
| J101 | AMASS_XT60PW-M_1x02_P7.20mm_Horizontal | 19.39 × 16.49 | 10 | EST: XT60 right-angle PCB plug, ~10 mm |
| J102 | Molex_Micro-Fit_3.0_43650-0200_1x02_P3.00mm_Horizontal | 10.65 × 10.9 | 10 | EST: Micro-Fit single-row right-angle, ~10 mm |
| J2001 | Molex_Micro-Fit_3.0_43650-0400_1x04_P3.00mm_Horizontal | 16.65 × 10.9 | 10 | EST: as the 1x2 right-angle |
| J2102 | Molex_Micro-Fit_3.0_43650-0200_1x02_P3.00mm_Horizontal | 10.65 × 10.9 | 10 | EST: Micro-Fit single-row right-angle, ~10 mm |
| J2103 | Molex_Micro-Fit_3.0_43650-0200_1x02_P3.00mm_Horizontal | 10.65 × 10.9 | 10 | EST: Micro-Fit single-row right-angle, ~10 mm |
| J2106 | Molex_Micro-Fit_3.0_43650-0600_1x06_P3.00mm_Horizontal | 22.65 × 10.9 | 10 | EST: as the 1x2 right-angle |
| J701 | Molex_Micro-Fit_3.0_43650-0800_1x08_P3.00mm_Horizontal | 28.65 × 10.9 | 10 | EST: as the 1x2 right-angle |
| J702 | Molex_Micro-Fit_3.0_43650-0400_1x04_P3.00mm_Horizontal | 16.65 × 10.9 | 10 | EST: as the 1x2 right-angle |
| J703 (DNP) | Molex_Micro-Fit_3.0_43650-0400_1x04_P3.00mm_Horizontal | 16.65 × 10.9 | 10 | EST: as the 1x2 right-angle |
| J801 | Molex_Micro-Fit_3.0_43650-0200_1x02_P3.00mm_Horizontal | 10.65 × 10.9 | 10 | EST: Micro-Fit single-row right-angle, ~10 mm |
| J901 | Molex_Micro-Fit_3.0_43650-0200_1x02_P3.00mm_Horizontal | 10.9 × 10.65 | 10 | EST: Micro-Fit single-row right-angle, ~10 mm |
| J902 | Molex_Micro-Fit_3.0_43650-0200_1x02_P3.00mm_Horizontal | 10.9 × 10.65 | 10 | EST: Micro-Fit single-row right-angle, ~10 mm |
| J903 | Molex_Micro-Fit_3.0_43650-0200_1x02_P3.00mm_Horizontal | 10.9 × 10.65 | 10 | EST: Micro-Fit single-row right-angle, ~10 mm |
| J904 | Molex_Micro-Fit_3.0_43650-0200_1x02_P3.00mm_Horizontal | 10.9 × 10.65 | 10 | EST: Micro-Fit single-row right-angle, ~10 mm |
| J2002 | Molex_Micro-Fit_3.0_43650-0415_1x04_P3.00mm_Vertical | 6.76 × 16.65 | 9.9 | EST: as the 1x2 vertical |
| J2003 | Molex_Micro-Fit_3.0_43650-0415_1x04_P3.00mm_Vertical | 6.76 × 16.65 | 9.9 | EST: as the 1x2 vertical |
| J2004 | Molex_Micro-Fit_3.0_43650-0415_1x04_P3.00mm_Vertical | 6.76 × 16.65 | 9.9 | EST: as the 1x2 vertical |
| J402 | Molex_Micro-Fit_3.0_43650-0215_1x02_P3.00mm_Vertical | 6.76 × 10.65 | 9.9 | EST: Molex Micro-Fit 3.0 vertical header, ~9.9 mm (typ. catalog figure, unverified) |
| J301 | USB_C_Receptacle_HRO_TYPE-C-31-M-12 | 10.63 × 9.41 | 3.3 | EST: HRO TYPE-C-31-M-12 mid-mount, ~3.3 mm |
| F102 | Fuse_1812_4532Metric | 3.89 × 5.89 | 1.8 | EST: 1812 PTC, <= ~1.8 mm |
| F103 | Fuse_1812_4532Metric | 5.89 × 3.89 | 1.8 | EST: 1812 PTC, <= ~1.8 mm |
| F1101 | Fuse_1812_4532Metric | 3.89 × 5.89 | 1.8 | EST: 1812 PTC, <= ~1.8 mm |
| F1501 | Fuse_1812_4532Metric | 5.89 × 3.89 | 1.8 | EST: 1812 PTC, <= ~1.8 mm |
| F2001 | Fuse_1812_4532Metric | 3.89 × 5.89 | 1.8 | EST: 1812 PTC, <= ~1.8 mm |
| F2101 | Fuse_1812_4532Metric | 3.89 × 5.89 | 1.8 | EST: 1812 PTC, <= ~1.8 mm |
| F2103 | Fuse_1812_4532Metric | 3.89 × 5.89 | 1.8 | EST: 1812 PTC, <= ~1.8 mm |
| F2104 | Fuse_1812_4532Metric | 3.89 × 5.89 | 1.8 | EST: 1812 PTC, <= ~1.8 mm |
| F701 | Fuse_1812_4532Metric | 5.89 × 3.89 | 1.8 | EST: 1812 PTC, <= ~1.8 mm |
| F702 | Fuse_1812_4532Metric | 5.89 × 3.89 | 1.8 | EST: 1812 PTC, <= ~1.8 mm |
| U2001 | Texas_DGN0008B_VSSOP-8-1EP_3x3mm_P0.65mm_EP2x3mm_Mask1.88x1.98mm_ThermalVias | 3.49 × 6.35 | 1.1 | VSSOP-8, 1.1 mm max |
| U2003 | Texas_DGN0008B_VSSOP-8-1EP_3x3mm_P0.65mm_EP2x3mm_Mask1.88x1.98mm_ThermalVias | 6.35 × 3.49 | 1.1 | VSSOP-8, 1.1 mm max |
| U2005 | Texas_DGN0008B_VSSOP-8-1EP_3x3mm_P0.65mm_EP2x3mm_Mask1.88x1.98mm_ThermalVias | 3.49 × 6.35 | 1.1 | VSSOP-8, 1.1 mm max |
| U2007 | Texas_DGN0008B_VSSOP-8-1EP_3x3mm_P0.65mm_EP2x3mm_Mask1.88x1.98mm_ThermalVias | 6.35 × 3.49 | 1.1 | VSSOP-8, 1.1 mm max |
| R1533 | ModeLink_3Pad_0603_FitB | 1.44 × 3.69 | 0.55 | a 0603 resistor (0.45-0.55 mm) |
| R1535 | ModeLink_3Pad_0603_FitB | 3.69 × 1.44 | 0.55 | a 0603 resistor (0.45-0.55 mm) |
| R1537 | ModeLink_3Pad_0603_FitB | 3.69 × 1.44 | 0.55 | a 0603 resistor (0.45-0.55 mm) |
| R1539 | ModeLink_3Pad_0603_FitB | 3.69 × 1.44 | 0.55 | a 0603 resistor (0.45-0.55 mm) |
| R1541 | ModeLink_3Pad_0603_FitB | 1.44 × 3.69 | 0.55 | a 0603 resistor (0.45-0.55 mm) |
| R1543 | ModeLink_3Pad_0603_FitB | 3.69 × 1.44 | 0.55 | a 0603 resistor (0.45-0.55 mm) |
| R1548 | ModeLink_3Pad_0603_FitB | 1.44 × 3.69 | 0.55 | a 0603 resistor (0.45-0.55 mm) |
| R419 | ModeLink_3Pad_0603_FitB | 3.69 × 1.44 | 0.55 | a 0603 resistor (0.45-0.55 mm) |
| R602 | ModeLink_3Pad_0603_FitB | 1.44 × 3.69 | 0.55 | a 0603 resistor (0.45-0.55 mm) |
| R613 | ModeLink_3Pad_0603_FitB | 3.69 × 1.44 | 0.55 | a 0603 resistor (0.45-0.55 mm) |
| R781 | ModeLink_3Pad_0603_FitB | 1.44 × 3.69 | 0.55 | a 0603 resistor (0.45-0.55 mm) |

The Nucleo boxes: `NucleoH755ZIQ_PCB_box`, `Nucleo_STLINK_USB_box_3mm_EST`, `Nucleo_RJ45_box_13.5mm_EST`, `Nucleo_TopKeepOut_13.5mm_EST`.

## Real models: connectors and tall parts

Extents as read back from the STEP (board mm). Heights are KiCad's model figures, not the makers'.

| Ref | x | y | Height |
|---|---|---|---|
| K1 | 66.33–76.22 | 39.45–59.76 | 11.5 |
| C209 | 45.26–54.95 | 148.31–157.39 | 10.5 |
| C101 | 38.01–50.20 | 30.30–41.64 | 10.5 |
| J2104 | 199.07–210.17 | 100.53–143.71 | 9.1 |
| J2105 | 199.07–210.17 | 71.77–99.70 | 9.1 |
| J401 | 82.55–95.25 | 156.51–159.06 | 8.65 |
| J2101 | 200.54–203.09 | 145.38–150.46 | 8.65 |
| J1902 | 193.97–199.04 | 71.83–79.45 | 8.65 |
| J1101 | 196.51–199.06 | 27.14–47.45 | 8.65 |
| J601 | 62.05–69.67 | 99.42–101.95 | 8.65 |
| J502 | 70.55–80.70 | 156.51–159.06 | 8.65 |
| J1901 | 196.51–199.06 | 50.13–70.45 | 8.65 |
| J1801 | 89.55–97.17 | 19.16–21.70 | 8.65 |
| J905 | 36.30–38.84 | 145.88–150.96 | 8.65 |
| J1503 | 279.32–284.40 | 63.29–83.61 | 8.5 |
| J1504 | 279.32–284.40 | 86.15–124.25 | 8.5 |
| J1505 | 233.60–238.68 | 81.07–124.25 | 8.5 |
| J1502 | 233.60–238.68 | 54.15–79.55 | 8.5 |
| F901 | 29.30–36.02 | 78.20–94.20 | 7.37 |
| R723 | 39.99–62.40 | 58.30–64.70 | 6.4 |
| R730 | 39.99–62.40 | 43.30–49.70 | 6.4 |

All 929 other real-model parts (small parts) are in the STEP too; `MainBoardV1-STEP-parts.csv` lists every footprint with its model or box. 12 footprints have no body at all: the six M3 holes, four fiducials and two test pads.

## Not in the STEP

- Mating plugs and cables. Their directions are on the 1:1 print.
- Screws, nuts, spacers and standoffs.
- The Nucleo's real shape (boxes only).
- F901's mini-blade fuse, if KiCad's holder model leaves it out (ASSUMED; the holder is 7.37 mm).
- DNP parts **are** in: J703 and J1902 (boxes or models), so the space they'd take shows.

## ASSUMED and EST

- Every height marked EST in the tables: no 3D model in this KiCad install, so a typical catalog figure (from the placement report, `check_placement.py` HEIGHT_EST).
- The Nucleo stack: 8.5 mm to its underside (the socket body), PCB 1.6 mm, RJ45 13.5 mm and ST-LINK USB 3 mm above its top.
- Nucleo outline 70 × 133.34 mm (ST UM2408); KiCad's F.Fab outline is 133.4, centered on the same middle.
- Pin tails below the board come from KiCad's models; real ones depend on how the leads are trimmed.
