# Main board V1: placement with the Nucleo on Zio sockets (MainBoardPlacement + fix pass, 2026-12-28)

**Placement only, no routing. Not for fab.** All 1,001 schematic parts are on the 300 × 160 mm board, plus the board-only Nucleo footprint H1503, holes and fiducials. The NUCLEO-H755ZI-Q sits on four Zio sockets. Every check passes; the numbers are in section 7. Fix pass 2 (after the checker's re-read of 847a123) is in section 0b.

- **Branch:** `MainBoardPlacement`, worktree `/private/tmp/claude-501/s/859286711241/scratchpad/RobotBoardPlacement`. Started at 90d4029. Not pushed.
- **Commits:**
  - 3ddefdd: socket footprints, vertical Micro-Fit, Layout2 seed;
  - 67ba7dc: placement, checker, nits;
  - 043802d: README, drawing (the version the checker read).
  - **Fix pass** (after the checker's "OK with fixes"; the lead's decisions 1–8):
    - f026b1c, fix 1: the holes-only Nucleo footprint (5 × M2.5), net_lengths.py;
    - 91875d4, fix 2: interface block under the Nucleo, bumpers, standoffs, fiducial, nits;
    - af31e8c, fix 3: routing rule R5 for the guarded MCU nets;
    - 847a123, fix 4: README.
  - **Fix pass 2** (after the checker's re-read of 847a123), section 0b:
    - d558e96, fix 5: H1503 board-only, 4.0 mm spacers, morpho note.
    - 075902b, fix 6: R5 check waives only the meeting point; self-test.
    - 6bcbcfb, fix 7: R5 aggressors and K_BUF; In2 antipads for R2.
    - 46d6229, fix 8: README.
    - 589838d, fix 9: K_BUF band-only, K1A_H7 first, guarded retry.
    - 6277d7e, fix 10: R2 antipads for existing vias; vias off split tracks.
    - README updated in fixes 8–10.
  - **Fix pass 3** (after the checker's final read of 6277d7e; no part moves, the board file is byte-identical): section 8 question 2; K_BUF under R2; r5_rule measures guarded pads and uses the pad outline; R2's own-via waiver covers only that via's antipad; the scratch net list is committed.
    - 87b5a31, fix 11: R5 measures guarded pads; pad-outline waiver; test_r5 8 of 8.
    - 1e70beb, fix 12: K_BUF under R2; own-antipad-only waiver; IN2_SLIVER; net list; README.
- **Drawing:** `2026-12-28-MainBoardPlacement.svg` (next to this report, now the fix-pass board), 1:1 in mm, KiCad coordinates. It shows:
  - courtyards, colored by kind, with heights on parts over 4.5 mm;
  - the Nucleo outline;
  - the sockets, pin 1 in red;
  - the 2.9 mm holes, each with a 4.0 mm spacer circle and the 3.6 mm keep-out;
  - the keep-outs.

Coordinates here are **board mm** (KiCad = board + 50) unless marked KiCad.

## 0. The fix pass in short

| Lead's item | Done |
|---|---|
| 1. Interface block next to the sockets | U1501, U1502, U1504, U1505, their decouplers and input pull-downs are in the strip between the socket columns. Every series resistor on a module line is **3.0–3.3 mm** from its socket pin. TSSOP and SOT-23 are now allowed under the Nucleo (`LOW_UNDER_NUCLEO`). Q1503 stays by U504 (section 2). |
| 2. Long MCU nets | Section 2a: the table, what a glitch does on each, and the routing rule R5, coded in `route_board.py` and checked by `check_routing.py`. C601, R603, R609 and R602 moved to R604 at U601: **WDT_AC 69.7 → 4.2 mm**. |
| 3. Holes-only H1503 | `NucleoH755ZIQ_Holes_M2.5`: 5 holes and the outline, no morpho pads. Morpho In2 areas and the cut courtyard are gone. Socket pad test: 100 pads, 0 problems, same pose. |
| 4. M2.5 standoffs | 2.9 mm NPTH. Spacer room per hole in section 4. A 4.5 mm spacer touched CN7's body (−0.004 mm); fix pass 2 makes them 4.0 mm. |
| 5. Bumpers, option (a) | J2102 and J2103 on the bottom edge at x 260 and 273, right of the ST-LINK corridor. Their 10k, clamp and cap are within 5 mm. |
| 6. Isolated copper | In2 no-fill over J2104, J2105 and J1902: **22 → 2**. The old explanation was wrong (section 7). |
| 7. Fiducial | FID4 at (297, 80). |
| 8. Nits | All done (sections 2, 4, 7 and the README). The 3-pad "B" label moves off a pad where it can: R1541. |

## 0b. Fix pass 2 in short

| Lead's item | Done |
|---|---|
| 1. R5 waived whole segments | `Scripts/r5_rule.py` (used by `check_routing.py`) samples each guarded track every 0.05 mm and waives only the points that meet an aggressor within the pad waiver, on either side. New self-test `Scripts/test_r5.py`, **8 of 8** after fix pass 3. On the checker's own boards (`R5Test/`), the 847a123 check found 0 problems on t_long and t_split (1 mm); the new one finds the SCK_E track on all three. |
| 2. Aggressor list | Added PUMP_LO, PUMP_G/GH/GL, the four *_BOOT nodes, the wheel pulses, the encoders and ESP4 (98 aggressor nets, was 53). Aggressor pours (PUMP_LO) are in the router's band and in the check. |
| 3. K_BUF | Guarded by R5 (the whole net; the tooling can't guard single branches). **Band only, not F.Cu-only:** fully guarded (F.Cu, no vias), 3 of its 19 pads stayed unjoined in the scratch route, so K_BUF keeps the 0.65 mm band on both layers, vias included, but may use B.Cu and vias (`GUARDED_2L`). Section 2a has both glitch directions. |
| 4–5. H7_NRST and H7_HB text | Section 2a, rewritten with the lead's facts. |
| 6. Spacers 4.0 mm | Everywhere (footprint circles, check, notes). CN7 0.246 mm, CN9 0.540, CN10 0.550 (section 4). |
| 7. The R2 gap | `route_board.py` now marks In2 antipads as voids: round every through-hole pad, NPTH hole and existing via at the start (radius + 0.5 mm, In2's zone clearance), and round each via as it's committed. Other nets' vias keep off split-net B.Cu tracks. The check waives a track's own via antipad only. Scratch route: R2 0 (section 2a). |
| Found on the way | Fully guarded, the set didn't route: K_BUF left 3 islands on F.Cu alone, so it's band-only (B.Cu and vias allowed, band kept). K1A_H7 now routes before H7_HB, which crosses its way, and a failed guarded net gets one retry on a fresh model. With that, all 12 join. |
| 8. Feasibility | R5 on the full board is **not proven yet**; section 2a says what the scratch route covers. |
| Nits 10–14 | `%.2f`; 93 parts plus MH5; H1503 board-only (no symbol, 0 net_conflict); docstring 300 × 160; "never fit the morpho headers" and the rework line in the README and on F.Fab. |

## 1. A correction to the brief: the socket footprint

KiCad's stock `PinSocket_2xNN` can't be used. It puts pad 2 at −2.54 mm in x, the mirror of PinHeader. Zio needs pad 2 at +2.54 mm and pad 3 at +2.54 mm in y, in H1503's frame. That takes a mirror, and no rotation gives a mirror.

So I made four project footprints, `RobotBoardV1.pretty/NucleoZio_Socket_2x08/2x10/2x15/2x17_P2.54mm`:
- `Scripts/make_zio_sockets.py` writes them: KiCad's PinSocket mirrored in x, with the 3D model offset to match.
- Each is placed at 180°, like H1503.
- The parts are the same: a 2.54 mm dual-row female socket, 8.5 mm body, THT, hand-soldered with the Nucleo as the jig. Only the pad numbering is new.
- design.py now points the four sockets at these footprints.

**Pad n = Zio pin n, checked.**
- Positions: `check_placement.py` turns an independent copy of the Zio table (`Research/2026-12-28-ZioPositionsFromUM2408.md`) by H1503's pose, read from the board.
- It checks all **100 pads, 0 problems, to 0.001 mm**. This still holds after the fix pass.
- It also checks 10 hand-computed points, e.g. CN8 pin 15 VIN at KiCad (333.13, 127.66) and CN10 pin 34 at (284.87, 87.02).
- `build_layout.py` runs the same check and fails the build on any miss.
- The Nucleo is top-up and not mirrored.

**Each socket's odd and even columns** (KiCad x, read from the board):

| Socket | Ref | Odd pins (1, 3, …) | Even pins (2, 4, …) | Pin 1 at (KiCad) |
|---|---|---|---|---|
| CN7 (2×10) | J1502 | x 287.41, inner (toward the Nucleo's middle) | x 284.87, outer (toward the column) | (287.41, 154.584) |
| CN10 (2×17) | J1505 | x 287.41, inner | x 284.87, outer | (287.41, 127.66) |
| CN8 (2×8) | J1503 | x 333.13, outer (toward the right edge) | x 330.59, inner | (333.13, 145.44) |
| CN9 (2×15) | J1504 | x 333.13, outer | x 330.59, inner | (333.13, 122.58) |

Pin numbers rise toward the top edge, in −y: H1503 is turned 180°. Pin 1 of each socket is the bottom end of its odd column, marked red on the drawing.

## 2. What moved and why

**Kept.** The board is built from a Layout2 seed (`Scripts/layout2_seed.json`, read from the board at 90d4029). **689 parts sit exactly where they were in Layout2** (736 before the fix pass; the fix pass moved the interface block, the watchdog's AC coupling, the links and D2003/D2004/R2034). Another 8 have a new footprint on the same center: J402, R1104, R1111, and the 3-pads R1533, R1535, R1537, R1539 and R613.

**Removed** (17 designators, no longer in design.py):
- J1501, H1501, H1502;
- U1503, C1505, R1512, R517;
- the burned A halves R601, R1532, R1534, R1536, R1538, R1540, R1542, R1547, R409, R611.

**The Nucleo.** H1503 sits at KiCad (340.75, 155.6), turned 180°, as in MainBoardNucleo.
- **Fix pass:** its footprint is `RobotBoardV1:NucleoH755ZIQ_Holes_M2.5`, written by `Scripts/make_nucleo_holes.py`:
  - the 5 holes at the stock footprint's positions, 2.9 mm NPTH;
  - the outline, the RJ45 and ST-LINK USB boxes, and a 4.0 mm spacer circle per hole (fix pass 2; was 4.5), all on F.Fab;
  - a courtyard circle round each hole;
  - no copper.
- It is in the stock footprint's frame, so the pose and the Zio table didn't change.
- **Fix pass 2:** H1503 is board-only, like the MH holes and fiducials. `build_layout.py` adds it; design.py and the schematic no longer have it (1,001 parts). So there is no dummy pin and no parity warning.

**The module interface block (fix pass, decision 1).** Moved into the strip between the CN7/CN10 and CN8/CN9 columns (x 239–279):

| Part | Where (board) | What it drives |
|---|---|---|
| U1501 | (246.1, 76.6) | SPI (SCK, MOSI, CS), RB_L |
| U1505 | (247.6, 85.5) | ATL, KBUF, PERIPH_OK |
| U1502 | (269.3, 56.9) | RB_R, START, CHG, MODE |
| U1504 | (269.6, 44.6) | WS1–WS4 |

- Their decouplers C1502–C1507 are within 2.3 mm.
- The input pull-downs R1523–R1529, the CS pull-up R1549 and the ONB_SNS link R1550 moved with them.
- Every series resistor is at its socket pin, **3.0–3.3 mm** away, limit 5 mm: the 330Rs R1513–R1520 and R1560–R1568, R1506 (heartbeat) and R1511 (NRST 100R).
- **Q1503 (NRST pull FET) stays by U504**, which drives its gate. Moving it to the Nucleo would make NRST_PULL 118 mm, not 17, and the reset node is ~220 mm either way (section 2a).
- The long runs are now on the buffers' input side: the ESP32, the wheel front ends and the links into the buffers.

**Links and series parts, measured against their source (fix pass):**
- R1544, R1545, R1548 and R1551 moved to the ESP32's pins: 3.7, 4.7, 5.9 and 9.3 mm. Their limit is 7 mm; R1551's is 10, because START_SENSE's pin sits beside R412.
- R2019 and R2028 moved to U2004 and U2006 (2.1, 2.4 mm). They had sat at the old U1504, 73–83 mm from their source.
- Already at their source, kept: R1552 (D801), R1555/R1556 (PWM_L/R readback, at U1202/U1203), R1557 (U602), R2010 and R2037 (wheel front ends). So the PWM nets don't grow.
- C1816/C1817 (the AT_LIMIT 1 nF RC caps) sat at the old U1505. They now sit at their 10k (R1829, R1831), so each RC stays one compact filter.

**Re-placed by the placer** in the first pass, because the pin they served is gone or moved:

| Parts | Why |
|---|---|
| R1504–R1510, R1521, R1522, R1530, R1531, R1558, R1559, R1568–R1570, R2132–R2134, R2137–R2139 | They served J1501, which is gone. Their only anchor is now a Zio socket pin, so they go to the socket: 0603s at or under the Nucleo's edge. |
| **R1567** | **New, not re-placed** (correction): PERIPH_OK's 330R, added in H7Main. It goes to its socket pin like the others. |
| R801, R802, C801, D802 | CHG_INH_N's parts. Their reader is now the new charger window, U802–U803. The window (U802–U804) went into the old J1501 area, at board (106–119, 92–104). |
| C1202, C1205 | The 22 µF 1210s on 3V3M_ESR, at R1212's ESR end (section 6). |
| C2105, C2106 | NUC_VIN output caps, at L2101's output pad. |
| C1102, C203, R1541, R1543, R419, R732, R733 | New, bigger footprints; their old spot didn't fit. |
| J2002–J2004 | Now vertical Micro-Fit 43650-0415, per the study. **Their pad rows moved 1.965 mm in x** (x 190.135 → 192.1, same y, 270°): at the old x, the vertical part's latch side hit its neighbors. So the study's "pads stay put" holds in y only. **Fix pass:** D2003, D2004 and R2034 moved 1.965 mm in +x with them. Where the shifted spot was taken, the placer put the part back within 8 mm. |

**Moved by stage 2 of the placer** (it may move a seeded support part to make room near a re-placed one), correction to the first report: **C2016** (WS4_F's 1 nF) moved. WS4_F grew from 38.7 mm (90d4029) to 47.5 mm (043802d); it is 47.7 mm now. C2016 is 4.8 mm from J2004, inside the 8 mm limit.

**New parts.** These go in the new column (section 3) and below the Nucleo. U802–U804 is the charger window (above). New corner holes are at KiCad **(346, 54)** and **(346, 206)**, board (296, 4) and (296, 156). The old holes at board (196, 4) and (196, 156) stay as mid-board holes. **FID4** is new at board (297, 80), outside the Nucleo outline (x 294.05).

**Zones.**
- New zones for the column and the strip below the Nucleo.
- In2 no-fill areas over the four sockets' pins and, since the fix pass, over J2104's, J2105's and J1902's pins. The morpho areas are gone with the morpho pads.
- The build is deterministic: **two runs gave byte-identical boards** (fix pass too).

**ModeLink footprints** load from `RobotBoardV1.pretty` (confirmed: all 11 are on the board with `ModeLink_3Pad_0603_FitB`).

## 2a. Long MCU nets (checker must-fix 1)

Lengths are the shortest tree over each net's pad centers (`Scripts/net_lengths.py`), so the routed length will be longer. Columns: **90d4029** (Layout2, the module on J1501 at (109, 66)), **043802d** (the first placement), **now** (the fix pass).

| Net | What it is | 90d4029 | 043802d | Now |
|---|---|---|---|---|
| M_START | START into the M4 | 25.9 | 188.2 | **3.1** |
| START_E | START_SENSE link → U1502 input | 5.9 | 5.9 | 138.0 |
| M_CHG | CHG into the M4 | 33.3 | 182.9 | **5.3** |
| CHG_E | CHARGER_PRESENT link → U1502 | 84.3 | 84.3 | 91.7 |
| M_MODE | MODE into the M4 | 26.5 | 165.3 | **3.2** |
| M_WS2 / M_WS3 / M_WS4 | wheel pulses into the M4 | 34.8 / 44.6 / 42.5 | 158.8 / 154.8 / 144.8 | **3.2 / 3.2 / 3.2** |
| WS2 / WS3 / WS4 | wheel front end → ESP32 and U1504 | 73.7 / 85.6 / 83.9 | same | 88.1 / 90.0 / 99.3 |
| M_RB_R | PWM_R readback into the M4 | 15.7 | 126.1 | **3.3** |
| RBR_E | PWM_R readback link → U1502 | 82.6 | 82.6 | 183.1 |
| M_NRST | socket → R1511 (100R) | 61.2 | 115.6 | **3.1** |
| H7_NRST | R1511 → Q1503 drain and R1557 (stretcher U602) | 98.4 | 98.4 | 220.4 |
| NRST_PULL | U504 → Q1503 gate (R510 100k) | 16.7 | 16.7 | 16.7 |
| M_SCK / M_MOSI / M_CS | SPI into the M4 | 42.7 / 42.4 / 54.9 | 107.4 / 98.6 / 90.1 | **3.3 / 3.3 / 3.3** |
| SCK_E / MOSI_E / CS_E | ESP32 → U1501 inputs | 5.6 / 5.9 / 7.7 | 5.6 / 5.9 / 7.8 | 110.3 / 116.2 / 112.3 |
| M_MISO / H7_MISO | M4 → R1507 → ESP32 | 3.3 / 89.4 | 5.6 / 86.7 | 3.3 / 77.0 |
| M_KBUF | K_BUF into the M4 (two socket pins) | 58.5 | 142.8 | **56.0** |
| K_BUF | the buffered K1 state, fanned out over the safety sheets | 242.8 | 343.7 | 401.6 |
| M_HB | M4 heartbeat → R1506 | 3.0 | 3.0 | 3.0 |
| H7_HB | R1506 → R602 | 1.8 | 128.6 | 185.1 |
| HEARTBEAT_SEL | R602 → C601, R609 (100k) | 82.3 | 5.3 | 7.9 |
| WDT_AC | C601 → R603 (100k), R604 (high-Z node) | 69.7 | 69.7 | **4.2** |
| WDT_B | R604 → U601 | 2.3 | 2.3 | 2.3 |
| M_K1_ALLOW | socket → R1568 | n/a | 3.2 | 3.2 |
| K1A_H7 | R1568 → R781 (0R link) at Q729 | n/a | 141.3 | 141.3 |
| K1_ALLOW | Q729 gate, R779 100k pull-down | n/a | 6.1 | 6.1 |
| BUMP1_IN / BUMP2_IN | bumper connector → 10k | n/a | 214.5 / 212.4 | **8.7 / 8.7** |
| N_BUMP1 / N_BUMP2 | clamped side → socket | n/a | 63.4 / 19.6 | 99.5 / 65.1 |

What moved: every M_ line is now 3–6 mm, and the long run is on the driven side, into the buffers. K_BUF grew by 58 mm because U1505 moved further right. M_KBUF is still 56 mm because it goes to two socket pins, one on CN9 and one on CN10.

**What a coupled glitch does and doesn't do** (fix pass 2: corrected with the lead's and the checker's reading):
- **M_NRST / H7_NRST.** The H7's reset node: open drain (Q1503), the H7's own weak pull-up, ~220 mm either way (the stretcher U602 is at (73, 48), the socket at x 283; the fix pass only moved the 100R to the socket end).
  - The node also runs to U602's STR_IN through R1557. U602 is an edge-triggered '123 with a Schmitt input and no filter, so **it sets the sensitivity, not the H7's NRST filter**: a short low glitch gives a full 0.29–0.49 s stretch, and STR_OK opens Q727, so K1 drops.
  - That **fails safe**, but it's a **nuisance stop that needs Start** to re-arm.
  - NRST_PULL (Q1503's gate, 17 mm, R510 100k at the FET): a glitch turns Q1503 on briefly, with the same result.
- **K1A_H7.** The M4 drives it push-pull through R1568 (330R); R781 links it to K1_ALLOW, and R779 (100k) holds Q729's gate low at the gate.
  - A glitch can give **at most a brief allow** on Q729. Q703, Q727 and Q704 still gate K1's coil, and K1 is a relay that takes milliseconds to close, so a glitch can't arm K1 on its own.
  - Not covered: if Q703, Q727 and Q704 are already on and the allow has just dropped, a long enough glitch could re-pull K1 briefly. R5 keeps aggressors away.
- **K_BUF** (fix pass 2; now guarded by R5). The buffered K1 state, fanned out over the safety sheets. The two long branches are new: U1706 → U1505, 92 mm, and U1505 → U2106, 96 mm.
  - **Low glitch while driving:** DRV_RUN gates every PWM, the brakes engage, and U710's PRE_DONE clears. That's a **latching nuisance stop**.
  - **High glitch with K1 dropped:** the PWM gate opens briefly, but motor power is already cut, so nothing moves.
- **M_KBUF.** K1's state into the M4, held low at the Nucleo side by R1570 (100k). A glitch reads as "K1 dropped": a **nuisance break**, no unsafe action.
- **H7_HB and WDT_AC.** The case R5 exists for: a **periodic aggressor** (PWM, buck switch node, SPI clock) coupled into the heartbeat path could look like a heartbeat, because the watchdog sees edges through C601.
  - What the fix pass did: the high-impedance part (WDT_AC, 100k to GND) is now 4.2 mm at U601, not 69.7 mm. The long run is now H7_HB, 185 mm, driven push-pull through R1506 (330R).
  - **A CPU hang leaves the pin driven** (high or low), so a hang doesn't float the line. Only reset, brown-out or a pin-mode change floats it; then H7_HB is held only by R609 (100k) at the far end.
  - **During reset**, STR_OK holds Q727 off and K1_ALLOW falls to R779 (Q729 off), and re-arming needs START_PULSE **and** WDT_OK (U702). So a coupled fake heartbeat can't re-close K1. The most it can do is keep WDT_OK up while the H7 is in reset.
  - Shortening H7_HB further means moving the watchdog U601 (and U602) toward the Nucleo: open question.
- **The other M_ lines** (START, CHG, MODE, WS2–4, RB_R, SPI). Each is now 3–6 mm, driven by a '125 buffer. Their long input runs are driven push-pull by the ESP32 or the source, with a 100k pull-down at the buffer. A glitch passes through as a short pulse.
  - START, CHG and MODE are slow signals, so firmware filtering covers them (ASSUMED: Firmware debounces them; TO AGREE).
  - SPI's 110–116 mm on SCK_E/MOSI_E/CS_E is a signal-integrity point for the SPI clock rate (TO AGREE with Firmware). SCK_E is itself an aggressor under R5.

**Routing rule R5 (mandatory; coded now).**
- `route_board.py` routes the guarded nets **on F.Cu only, the layer next to In1 GND, with no vias**:
  - H7_HB, WDT_AC, M_NRST/NRST_PULL and K1A_H7;
  - plus the nets on the other side of their series parts: M_HB, HEARTBEAT_SEL, WDT_B, H7_NRST, M_K1_ALLOW and K1_ALLOW.
- **K_BUF (fix pass 2) is guarded by the band only.** On F.Cu alone with no vias, 3 of its 19 pads (U1702, U1706, U1717 pin 1) stayed unjoined: a 400 mm tree over the safety sheets can't cross the other F.Cu tracks. So it may use B.Cu and vias, and keeps the 0.65 mm band on both layers, its vias included (`GUARDED_2L`). K_BUF's B.Cu runs reference In2, the 3V3 plane, which is split; R2 keeps them off the split and voids, and the band guards them (fix pass 3: K_BUF is in R2's split set, in the router and in the check).
- They route right after the supplies, before any aggressor. **K1A_H7 goes first** (fix pass 2): H7_HB runs east-west at y 48–54 across K1A_H7's way (R781 at y 71 to R1568 at y 38). With no vias, the second of the two must go round an end of the first; routed H7_HB first, K1A_H7 found no way round, and routed K1A_H7 first, everything joined.
- A hard band keeps them **0.65 mm edge to edge** from the aggressors, both ways. That's 0.15 mm clearance + 0.5 mm, over 3× the 0.2 mm track width. The aggressors (fix pass 2 list; their pads, tracks, vias and pours all count):
  - PWM and PWM-readback lines;
  - the buck switch nodes BUCK_SW, TRK_SW, NVB_SW and AUX_SW, and their boot nodes;
  - the pump's switch node PUMP_LO (and its pours) and its gates PUMP_G/GH/GL;
  - wheel pulses (WSn, WSn_SIG/_F/_E/_B, M_WSn) and encoder pulses (N_ENCn_A/B, ENCnx_B, EXP_ENCn_x);
  - SPI and I²C clocks, and ESP4 (the mode-B MISO stub that ends 0.55 mm from HEARTBEAT_SEL at R602).
- The band is waived only within 0.4 mm of a net's own pads, where the pin pitch sets the gap.
- **The check** (`r5_rule.py`, used by `check_routing.py`): fix pass 2 samples each guarded track every 0.05 mm and waives only the points that meet an aggressor inside a pad waiver, on either side (aggressor pads, vias and pours get no waiver of their own). Before, a segment that touched its own pad was waived along its whole length.
  - Fix pass 3: each guarded pad's outline is also measured against aggressor tracks (sampled, with the aggressor's own-pad waiver), vias and pours (no waiver). This covers WDT_AC's pads at C601 and R604, which have almost no track. Aggressor pads beside guarded pads are the parts' placement (pin pitch) and aren't checked.
  - Fix pass 3: "near its own pad" means within GUARD_ESC (0.4 mm) of the pad's outline, in the check and in the router (was half the pad's bounding box + 0.4 mm from its centre, which waived more at the pad's sides).
  - **Self-test** `test_r5.py`: **8 of 8**. These must fail: the checker's 40 mm segment, the splits at 1 mm and 3 mm, an aggressor via, and (fix pass 3) an SCK_E track 0.3 mm beside R1506's pad 2 with no SCK_E pad near (6277d7e's check passes it: 7 of 8). These must pass: an aggressor 1.0 mm away, a guarded track that stops short, and at R602 a HEARTBEAT_SEL track that passes ESP4's pad only inside its own pad waiver (fix pass 3; it replaces a control that the pad check now rightly fails).
  - **Before and after**, on the checker's boards (`R5Test/`, not edited): the 847a123 check found 0 problems on t_long and t_split (the 1 mm split) and 1 on t_split3; the new check finds the SCK_E track on all three.
- **Scratch route** (fix pass 3; a copy outside the repo, never the repo board). The nets are in `Scripts/r5_scratch_nets.txt`: the 12 guarded nets, **68 of the 98 aggressor nets** (PWM and readback, SPI and I²C clocks, pump gates, boot nodes, wheel and encoder pulses, ESP4; the other 30 are switch nodes, pours and nets with no long run), and MOSI_E and CS_E for R2. Exact command, from `Hardware/V1`:

  ```
  cp RobotBoardV1.kicad_pcb RobotBoardV1.kicad_pro <copy dir>/
  $PY Scripts/route_board.py --board=<copy dir>/RobotBoardV1.kicad_pcb --passes=2 --only=$(paste -sd, Scripts/r5_scratch_nets.txt)
  $PY Scripts/check_routing.py <copy dir>/RobotBoardV1.kicad_pcb
  ```
  - **All 12 guarded nets joined.** H7_HB 216 mm, H7_NRST 236 mm, K1A_H7 166 mm, all on F.Cu with no vias. K_BUF 388 mm, with 9 B.Cu segments and 10 vias (band-only, under R2 now).
  - H7_HB needed the retry: it ran out of search budget on the first try, then joined on a fresh model before any aggressor routed.
  - **3 aggressor islands stayed unjoined, in 3 nets:** EXP_PWM4 (R2126.2), M_SCK (J1505.26) and RBL_E (R1555.2, at x 75). Fix pass 2's route left 6 islands in 5 nets (EXP_PWM3, EXP_PWM4, RBR_E ×2, SCK_E, WS1). The set moves from run to run because the order and the waivers changed; neither run joined every aggressor.
  - **check_routing: R2 0, R3 0, R5 0** (8 sample points waived near own pads), WSn_PWR 0, R4 OK. R2 waived 259 sample points inside the tracks' own via antipads (below).
- **Feasibility on the full board is not proven yet.** The scratch route covers the guarded nets and 68 of the 98 aggressor nets only, on an otherwise empty board, and even there aggressor islands stay unjoined. Whether every guarded net still fits on F.Cu with no vias, and every aggressor still routes, once all 571 nets are in is for the full scratch route at the routing stage.
- Router changes for the 300 mm board: its grid is now 300 × 160; a far island aims at the whole main island; the coarse search budget is 2M.
- **R2 (fix pass 2, checker should-fix 7):** the router used to read In2 from zone outlines, but the check reads the fill, which has a void round every via and through-hole pad. Now the router marks those antipads as not OK for split-sensitive B.Cu tracks and vias: round every through-hole pad and NPTH hole at the start (pad radius + In2's 0.5 mm zone clearance), and round each via as it's committed. Also:
  - vias already on the board (stitching, thermal, earlier passes) count, not only through-hole pads;
  - no via of another net may sit where its antipad would come within SPLIT_GUARD of a split net's B.Cu track already routed (in the first fix-pass-2 scratch route, 6 of the R2 hits were GND, SCK_E, WS4_E and N_I2C2_SCL vias dropped beside an SPI or I²C track);
  - `check_routing.py` waives the void that is the track's **own** via's antipad, where it changes layer: 23 of the 29 hits in that first route were this. Fix pass 3 (checker nit 5) narrows it: at each sample point, every offset that finds no In2 copper must lie inside an own via's antipad (via radius + 0.5 mm + 0.02 mm), and the copper the other offsets find must be one net. With that, fix pass 2's last scratch board showed one real case: two MOSI_E vias 1.66 mm apart whose antipads merged into one void (the 0.06 mm web between them is below In2's 0.25 mm minimum width, so the fill drops it).
  - So, fix pass 3: a split net's via also needs a 0.30 mm In2 web all round its own antipad (`IN2_SLIVER`), and K_BUF (`GUARDED_2L`) is in R2's split set, in the router and in the check.
  - Result: R2 0 in the fix-pass-3 scratch route (was 9 at 847a123, 29 before the fix-pass-2 fixes; at 6277d7e's scratch board the fix-pass-3 check finds 46 K_BUF hits, since K_BUF wasn't under R2 then, and the MOSI_E case).

## 3. Column layout

Left to right:

| Area | What's there |
|---|---|
| x 0–14, left edge | Brake and pump connectors J901–J904, J1001 (the bumpers left this edge in the fix pass) |
| x 14–190 | Old layout (power, safety chain, ESP32 top right, drive and wheel blocks); the watchdog's AC-coupling parts now sit at U601, (59–66, 45–52) |
| x 190–200 | Wheel sensors J2002–J2004 (vertical), J1902, J1901, J1101; J402 bottom |
| **x 200–223.5, the new column** | From the top: J2101 CAN terminator jumper (top edge), U2106; **J2104 expansion 2×13 box header** (y 22.6), U2107 EXP LDO, F2103 display PTC; D2101 CAN ESD, **U2103 CAN-FD** (y 61.5); **J2105 display 2×7 box header** (y 66.6); F2101 expansion PTC; **U2101 + L2101, NUC_VIN buck** (y 95–98), its 1210 caps; **U2104 expansion buffer** (y 111); **U2102 + L2102, 5V_AUX buck** (y 122–125); F2104; **J2106 relay connector** (bottom edge, y 150) |
| x 223.95–294.05, the Nucleo | Sockets; **the interface block U1501, U1502, U1504, U1505 and the expansion buffers U2105 (249.8, 45.4) and U2108 (272.3, 80.7)** in the strip between the columns; series parts beside the sockets (section 4) |
| Below the Nucleo, x 251–299.6, y 137.4–160 | **Bumpers J2102 (x 259.9) and J2103 (x 272.9)** on the bottom edge, facing down, with their 10k, BAT54S clamps D2102/D2103 (3.6 mm from pin 1) and 100 nF caps; U2109 (SC-70, expansion UART buffer) at (280.5, 141.2) |
| x 296–297, right of the Nucleo | MH5, MH6 and FID4 (297, 80) |

The JP2 note "NUCLEO JP2 ON 3-4 (VIN)" is on the silkscreen below the Nucleo, at board (252, 139.6).

## 4. Under and near the Nucleo

Keep-outs, all checked by `check_placement.py`:
- **Under the Nucleo** (KiCad x 273.95–344.05, y 53.89–187.39): only parts ≤ 1.25 mm (fix pass; the study's own limit is 4.5 mm). The placer allows 0402–0805 R/C, SOD-323/523, the 3-pad links, TSSOP and 3-pin SOT-23 there.
  - Why 1.25, not the lead's 1.2: a 10 µF 0805 MLCC (C1502) is 1.25 mm thick in its KiCad model.
  - Not allowed: SOT-23-5/6 (1.45 mm), SOIC, or anything taller.
- **ST-LINK plug corridor** (KiCad x 285–301, y 187.39–210): empty.
- **RJ45 overhang** (KiCad x 292.5–306.7, y 50–53.89): empty.
- **Standoff spots** (3.6 mm around each of the 5 holes): **clear of every part except the socket bodies**, which can't move (correction: the first report said "empty"). The sockets' clearance is in the table below.

**Under the Nucleo: 93 parts, tallest 1.25 mm (C1502), plus MH5's screw head (3 mm EST) at the corner.** (The fix-pass report said 95; the 93 is the checker's count and what `check_placement.py` prints now.)

| Parts | Height | Where |
|---|---|---|
| U1501, U1502, U1504, U1505, U2105, U2108 (TSSOP-14) | 1.0 mm | The strip between the socket columns |
| D2114–D2117, D2125, D2126, D2130 (SOD-523, expansion clamps) | 0.63 mm | Beside the sockets |
| C1502 (10 µF 0805) | 1.25 mm | At U1501 |
| C1503, C1504, C1506, C1507, C2117, C2123 (0603) | 0.8 mm | At their ICs |
| 0603 resistors: the series and pull parts R1504–R1531, R1549, R1550, R1558–R1570, the expansion parts R2110–R2146, R2161, R2162 | 0.45 mm | Beside the sockets and the buffers |
| MH5 (M3 hole, KiCad (346, 54)) | ~3 mm screw head (EST) | Its courtyard clips the Nucleo's top-right corner by ~1.5 mm. **Fit the main-board screws before plugging in the Nucleo** (on F.Fab and in the README) |

Q1503 (SOT-23, 1.2 mm) is not under the Nucleo: it stays by U504.

**Within 10 mm of the Nucleo's outline**, taller than 1.25 mm. The full list is in the checker's `--tall` JSON.

| Part | Height | Distance |
|---|---|---|
| L2101, L2102 (SRN6045TA) | 4.33 mm | 7.4 mm |
| C2105, C2106, C2111, C2112 (1210) | 2.5 mm | 2.3–7.2 mm |
| F2101, F2103, F2104 (1812 PTC) | 1.8 mm EST | 0.7–5.7 mm |
| U2103 SOIC-8 | 1.75 mm | 3.7 mm |
| U2107 SOT-23-5 | 1.55 mm | 5.0 mm |

Nothing taller than 4.5 mm is within 10 mm of the Nucleo, apart from the sockets and the bumper connectors on the bottom edge.

**Standoffs: M2.5 for all five (fix pass), round spacers 4.0 mm (fix pass 2).**
- Holes: 2.9 mm NPTH (ISO 273 medium clearance for M2.5).
- Spacers: round M2.5, **OD 4.0 mm** (ASSUMED; the lead, fix pass 2). The stack height stays EST until the Owner measures the real Nucleo.
- The table gives the room between a 4.0 mm spacer (r 2.0) and the nearest socket body, taken as the pad rows ± 1.27 mm (ASSUMED). `check_placement.py` prints it for each hole.

| Hole (KiCad) | Nearest socket body | Distance from the hole center | 4.0 mm spacer clears it by | Largest spacer that fits |
|---|---|---|---|---|
| (333.13, 159.41) | J1503 (CN8) | 12.700 mm | 10.700 mm | 25.4 mm |
| (331.86, 83.21) | J1504 (CN9) | 2.540 mm | **0.540 mm** | 5.08 mm |
| (300.20, 107.30) | J1505 (CN10) | 11.520 mm | 9.520 mm | 23.0 mm |
| (286.15, 83.20) | J1505 (CN10) | 2.550 mm | **0.550 mm** | 5.10 mm |
| (284.85, 158.10) | J1502 (CN7) | 2.246 mm | **0.246 mm** | 4.49 mm |

The CN7 hole is the tight one: it sits 3.516 mm past CN7's pin 1 in y, so the body end is 2.246 mm from its center. A 4.5 mm spacer would have touched it (−0.004 mm). **Check CN7 against the real Nucleo with a real 4.0 mm spacer** before ordering.

## 5. Tall parts (over 4.5 mm), with cable direction

Heights come from KiCad's 3D models: the STEP file's z extent. Where this install has no model, the figure is an EST from typical catalog values and is marked EST.

| Part | Height | Cable or access |
|---|---|---|
| F101, F1001 ATO fuse holders | 25 EST (with the fuse) | Fuse lifts out upward |
| J1001 Mini-Fit Jr 2-pin | 13.5 EST | Left edge, horizontal |
| J1802, J1803 Micro-Fit 2×12 | 13.0 EST | Bottom edge, horizontal |
| K1 relay G5V-2 | 11.5 | — |
| C101 (10×10.5), C209 (8×10.5) electrolytics | 10.5 | — |
| J101 XT60 | 10.0 EST | Left edge, horizontal |
| J901–J904 (Micro-Fit 2) | 10.0 EST | Left edge, horizontal |
| J702, J703 (DNP), J701, J102, J801, J2106, **J2102, J2103** | 10.0 EST | Bottom edge, horizontal |
| J2001 Micro-Fit 4 | 10.0 EST | Top edge, horizontal |
| J2002–J2004 (Micro-Fit 4), J402 (Micro-Fit 2), vertical | 9.9 EST | Up |
| J2104, J2105 box headers | 9.1 | Up (IDC ribbon) |
| J401, J502, J601, J905, J1101, J1801, J1901, J1902 (DNP), J2101 pin headers | 8.7 | Up |
| J1502–J1505 Zio sockets | 8.5 | Up (the Nucleo) |
| F901 mini-blade holder | 7.4 | Fuse lifts out upward |
| R723, R730 5 W axial | 6.4 | 3 mm stand-off, as before |

## 6. The checker's items (first review)

- **Each socket's odd and even columns:** section 1. Checked pad by pad.
- **R1212, C1202 and C1205 next to U1201:**
  - R1212 is at board (77.5, 31.8). Its pad 1 is **2.6 mm** from U1201's pin 3 (3V3_MOTOR).
  - C1202's 3V3M_ESR pad is **2.2 mm** from R1212's pad 2. C1205's is **5.2 mm**.
  - Centers from U1201: R1212 6.3 mm, C1202 9.9 mm, C1205 13.0 mm.
  - The proximity limit for C1202 and C1205 is 6 mm, against R1212's pad 2 (the chain limit), so they can't drift.
  - C1205 is the loose one. It's inside the limit, but a later pass could tighten it.
- **3-pad parts and JLC:**
  - All 11 use `ModeLink_3Pad_0603_FitB`.
  - The footprint origin is the fitted 0603's center, between pads 2 and 3. Pad 1 has no paste. Rotation is the footprint's.
  - So the CPL file should be right as written. **Before ordering, check in JLC's placement preview** that each part lands on pads 2–3 and pad 1 stays bare: R419, R602, R613, R781, R1533, R1535, R1537, R1539, R1541, R1543, R1548.
  - The pad size (0.7 × 0.95 mm) is still TO VERIFY against JLC's rules (README S1).
  - **Fix pass:** the build checks each "B" label against every pad (0.16 mm; 0.1 mm to its own pads) and other parts' silk. Where it collides, the build tries spots above and below. Only R1541's needed it; it moved to (0.62, −1.45) in the footprint's frame. R602 and R1548 moved with their parts and are clear now.
- **README nit N8:** open item 11 now says Q704 and Q729 are on the 60 V logic-level line. It gives the pick target: ≤ 3 Ω max at VGS 2.5 V, ≤ 0.5 Ω preferred, VDS ≥ 60 V.
- **README nit N9:** design_calcs' K1 printout now labels the 0.3 V STOP_RET path and the ~1 Ω-per-FET figure as EST.
- **Fix-pass nits:**
  - D2012's limit is back to 8 mm (5.16 mm). D2003 and D2004 are at 4.6 mm and R2034 at 4.1 mm, all inside 8 mm. D2013 keeps its exception (20 mm; 18.95 mm).
  - R1567 is new (section 2). C2016's move and WS4_F's growth are in section 2.
  - BOM/CPL: the future exporter must drop the HAND-FIT parts: J1502–J1505, F101, F1001 and F703 (README and F.Fab note).

## 7. Checks (fix pass 2, on the final board)

| Check | Result |
|---|---|
| `build_layout.py` | Completes. Two runs give **byte-identical** boards (and identical logs). Proximity: 766 support parts, **0 too far** (worst: D2013 19.0 mm against its 20 mm exception, D1003 12.4, C209 11.6, D102 11.3; all exceptions from before). Zio check: 100 pads, 0 problems. |
| `check_placement.py` | **PASS**: 1,012 footprints (1,001 design parts + H1503 + 10 holes and fiducials), 0 missing, **0 courtyard overlaps** (polygon test), 0 on the bottom side, all inside the 0.3 mm edge margin. Accepted: U401's courtyard past the top edge (antenna, as in Layout2) and MH5 under the Nucleo's corner. 93 parts under the Nucleo, ≤ 1.25 mm. No WARN lines (CN7's spacer clears by 0.246 mm). |
| DRC (`kicad-cli pcb drc --refill-zones --severity-all --schematic-parity`) | **499 unconnected** (expected: no tracks), **2 isolated_copper**, **19 lib_footprint_mismatch**, **0 parity issues** (was 1 net_conflict). No silk warnings. Nothing else. Report: `Exports/RobotBoardV1-MainBoardPlacementFix-2026-12-28-drc.rpt`. Each item is explained below. |
| ERC | 1 violation, the usual U302/U303 tie. |
| `check_netlist.py` | **0 problems**: 1,001 parts (H1503 is board-only now), 571 nets; 2,961 footprint pads, 94 on the NC list |
| `test_pin_rules.py` | **38 of 38** as expected |
| `test_r5.py` (new) | **8 of 8** as expected (fix pass 3) |
| JLC rules canary (`RunTest-V3.sh` on the project's `.kicad_dru`) | **PASS** |
| `design_calcs.py`, `safety_diagram.py` | Run clean (safety diagram: 0 problems) |
| `route_board.py` + `check_routing.py`, scratch copy, `r5_scratch_nets.txt` (fix pass 3) | All 12 guarded nets joined; 3 aggressor islands left (section 2a). **R2 0, R3 0, R5 0**, WSn_PWR 0, R4 OK. Full-board feasibility not proven yet. |

**Every DRC item that isn't "unconnected":**
- **2 isolated_copper.** Both are whole In2 planes with no via yet: In2 3V3 (no through-hole pad on 3V3 anywhere) and In2 3V3_PERIPH's drive-side plane (none in its area). Routing adds their vias.
  - **Correction:** the first report called the 22 items "zone islands with no tracks yet". That was wrong. 20 of them were 3V3 slivers between the pin rows of J2104, J2105 and J1902. The fix pass puts an In2 no-fill area over each, as on the sockets, and they're gone.
- **19 lib_footprint_mismatch.** These are footprints the build edits on purpose, so they no longer match the library copy:
  - library silk within 0.16 mm of a pad removed (JLC clips it anyway): R775, SW401, SW402, TP401, TP501, U401 and the others;
  - library thermal-via pads turned into real vias: the bucks U201, U1101, U2101 and U2102, and the wheel LDOs U2001, U2003, U2005 and U2007;
  - J101's retention pads enlarged;
  - the inductors L201, L1101, L2101 and L2102: flagged since Layout1 (L2101/L2102 are new copies of the same edited footprint).
- **No parity issues.** Fix pass 1 had one net_conflict, H1503's dummy NC pin; H1503 is board-only now, so the warning is gone.

**Proximity exceptions now, with reasons:**
- **Removed:** D2003, D2004, D2012 and R2034 are back to the 8 mm connector limit. The old R602 measure (against C601) is gone too.
- **D2013: 20 mm** (18.95 mm), as before.
- **C1202 and C1205: 6 mm**, as before.
- **New, fix pass:**
  - The series resistors on module lines: 5 mm, measured against their socket pin.
  - R1544, R1545 and R1548: 7 mm, and R1551: 10 mm, against their ESP32 pin.
  - C601, R603, R609 and R602: 6 mm, against R604's WDT_AC pad.
  - The bumper 10k parts: 5 mm against their connector's pin 1, and the caps against the 10k's far pad.

## 8. Open questions (top 5 first)

1. **Check the Zio positions, and CN7's spacer, on the real Nucleo (arriving 12-29) before anything else is built on them.** Print the drawing at 1:1 and lay the Nucleo on it, or measure CN7-1 to CN8-1. Fit a real 4.0 mm M2.5 spacer in the CN7-end hole: it clears the socket body by only 0.246 mm on paper. The positions come from UM2408 plus KiCad's footprint; spacer OD and stack height are ASSUMED/EST.
2. **R5's feasibility on the full board is not proven.** Even on an otherwise empty board with 68 of the 98 aggressors, the band leaves aggressor islands unjoined: 3 in 3 nets in the fix-pass-3 scratch route (EXP_PWM4 at R2126.2, M_SCK at J1505.26, RBL_E at R1555.2), 6 in 5 nets in fix pass 2's, and the set moves between runs. The full scratch route at the routing stage must show all 12 guarded nets (K_BUF band-only on both layers) and every aggressor joined.
3. **H7_HB is 185 mm and the NRST node ~220 mm.** R5 guards both, but only moving the watchdog U601 and the stretcher U602 toward the Nucleo would shorten them. That is a bigger move into the safety sheet 6 block. Want it in a later pass?
4. **Candidates for the next schematic pass** (the lead: not now):
   - a 100 pF–1 nF cap at U602's STR_IN, so a short glitch on the NRST node doesn't trigger a full 0.29–0.49 s stretch;
   - a 10k pull-down on H7_HB at R1506, so the line doesn't float during reset or brown-out.
5. **J2002–J2004 moved 1.965 mm in x** to fit the vertical Micro-Fit. The study said the pads stay put. Also, the **LCSC codes for the vertical Micro-Fit 43650-0415 and 43650-0215** (J2002–J2004, J402) are still to find. They're on `LCSC_TO_FIND`. Their 9.9 mm height is EST.

Smaller:
- The SPI lines into U1501 are 110–116 mm (SCK_E, MOSI_E, CS_E), driven by the ESP32: fine for a few MHz; the SPI clock rate is TO AGREE with Firmware.
- The under-Nucleo limit is 1.25 mm, not 1.2, because of C1502's 0805 (section 4).
- K_BUF's tree grew to 402 mm (was 344): U1505 moved right. It's a buffered push-pull line, now guarded by R5.
- The bumper lines N_BUMP1/2 run 65–100 mm from the clamp to the socket, behind the 10k series resistor.
- The ST-LINK and RJ45 cable clearance above the board is not checked here. Only the corridor on the board is.
- `pcb_nucleo.py` is superseded. `build_layout.py` owns the outline, H1503 and the sockets.

## 9. ASSUMED and EST

- ~5.5 mm clear under the Nucleo (ASSUMED, from the study), hence its 4.5 mm limit. The fix pass uses 1.25 mm. Our parts under it are ≤ 1.25 mm, apart from MH5's screw head at the corner.
- Round M2.5 spacers, OD 4.0 mm (ASSUMED; fix pass 2). The Nucleo stack height is EST until the Owner measures it.
- A socket body is the pad rows ± 1.27 mm (ASSUMED). It sets the standoff room in section 4.
- The 3.6 mm standoff keep-out and the 16 mm ST-LINK corridor come from the study (ASSUMED there).
- Firmware debounces START, CHG and MODE (ASSUMED; TO AGREE).
- Heights are EST wherever this KiCad install ships no 3D model:
  - vertical Micro-Fit 9.9;
  - right-angle Micro-Fit 10, dual-row 13;
  - Mini-Fit Jr 13.5;
  - XT60 10;
  - ATO holder with fuse 25;
  - USB-C 3.3;
  - 1812 PTC 1.8;
  - M3 screw head 3.

  The rest come from KiCad's STEP models, so they are KiCad's figures, not the makers'.
- Net lengths are trees over pad centers, a lower bound on the routed length.
- Cable directions are worked out from the footprint type and the nearest edge.
- KiCad's F.Fab CN13 (user USB) box is ~4.6 mm off the real part (study). The holes-only footprint leaves it out.

## 10. How to rebuild

From `Hardware/V1`. The README's "Regenerate" section has the full steps.

```sh
PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
python3 Scripts/make_nucleo_holes.py        # only if H1503's footprint needs rewriting
python3 Scripts/build_schematic.py
$PY Scripts/build_layout.py                 # ~40 s; fails on a Zio miss or a support part too far
python3 Scripts/build_schematic.py          # restores the .kicad_pro sheet list the board save empties
$PY Scripts/check_placement.py RobotBoardV1.kicad_pcb --tall <scratch>/heights.json
$PY Scripts/placement_svg.py RobotBoardV1.kicad_pcb <scratch>/heights.json <out>.svg
$PY Scripts/net_lengths.py RobotBoardV1.kicad_pcb H7_HB WDT_AC K1A_H7 H7_NRST
$PY Scripts/test_r5.py                      # R5 self-test: 8 of 8
```

## Routing-stage carry-overs (checker, fix-pass-3 re-check)

- Another net's via can still be placed next to a split net's via antipad, because `svia` guards only the track. The check catches it if a track crosses the merged void. Close an IN2_SLIVER ring round each split net's via antipad to other nets' vias.
- test_r5 should test GUARD_ESC's size (an aggressor meeting a guarded track 0.6 mm from the pad outline fails; at 0.3 mm it's waived) and the aggressor-track own-pad waiver.
