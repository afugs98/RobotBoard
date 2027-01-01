# MainBoardMerge5, step 2: the Zio fan-out (2027-01-01)

*Board builder, for the ElectricalTeam lead. Branch MainBoardMerge5, worktree
`/private/tmp/claude-501/s/859286711241/scratchpad/RobotBoardMerge5`. First the text and silk fixes from the
checker's re-check of 663aeb3 (`2026-12-31-CheckMerge5.md`, "Re-check of 663aeb3"). Then step 2: one `--only` run
for the Zio socket stubs and the H7 I/O behind them. Coordinates are KiCad mm (board mm + 50) unless marked "board
mm". The hand routes (step 3) have not started.*

## 1. Results against 663aeb3

| | 663aeb3 (1b + 1c) | **Zio** |
|---|---|---|
| DRC errors (clearance, width, silk, …) | 0 | **0** |
| DRC unconnected | 226 | **154** |
| DRC via_dangling / lib_footprint_mismatch | 18 / 19 | **9 / 19** (note 1) |
| DRC schematic parity | 0 | **0** |
| FANOUT, released rule (`--fanout`): socket pads open of 61 | 61 (the old keep-out rule: 4) | **5**: MOD_3V3 and NUC_VIN (left off, floored), J1503.8, J1503.12, J1504.4 |
| Stuck islands (check_routing `--fanout`) | 165 on 110 | **149 on 101** |
| JOINED | 28 | **25**; DISP_SCK, EXP_ENC2_A and WS4_B joined; none new |
| PADLESS | 4 | **4**, the same anchor vias |
| R3 / R5 / ONE / VIP | 0 | **0** |
| WIDTH (77 floored nets) | 0 | **0** |
| Unrouted, straight line (DRC pairs) | 8,392 mm | **7,751 mm** (−641) |
| Tracks / vias (route_stats) | 18,664 mm / 2,343 | **19,375 mm / 2,420** |
| ERC | 1 (U302/U303) | **1**, the same |
| check_netlist | 0 (1,017 parts, 583 nets) | **0** |
| test_pin_rules | 107 of 107 | **107 of 107** |
| safety_diagram | 0 problems | **0 problems** |
| check_placement | PASS | **PASS** |
| test_route_rules / test_r5 / test_ripold | 41 / 12 / 14 | **41 of 41 / 12 of 12 / 14 of 14** |
| test_fixwidths | 3 of 3; 8e4ecd2's code 2 of 3, exit 1 | **3 of 3; 8e4ecd2's code 2 of 3, exit 1**, the same |
| check_ripold | PASS, all 7 | **PASS, all 8** (run10 with its self-test, run11, R1, R1b-b, R2c, R2e, R3, and the Zio run with its self-test; all with `--fanout`, note 2) |
| Canary (JLCPCB rules) | PASS | **PASS** |

Nothing got worse. Every check ran on the final copper.

1. The 18 dangling vias on 663aeb3 were all socket anchor vias. 10 of them are joined now. The 9 left are the anchors of
   MOD_3V3, NUC_VIN, N_SPI3_MISO, N_UARTA_RX, N_UARTB_RX, N_PWM4, N_CAN_RX and N_ENC1_B, plus D2115.2's old GND via
   (section 3).
2. Without `--fanout`, run10 and run11 failed on the final board, each with "FANOUT count up". The old rule counts
   the released stubs as copper in the keep-out. I ran the five 1b runs with `--fanout` from the start. With the
   released rule, all pass.

**No power, guarded or floored copper moved.** I compared every track and via, net by net, before and after
(`moved.py`, section 5):
- 66 nets changed, and every one only gained copper. No item was taken out or moved.
- 65 of them are on the `--only` list.
- The 66th is GND: section 3's added via and stub.
- The guarded nets on the list (M_HB, M_K1_ALLOW, M_NRST) each gained one socket stub. R5 and ONE pass.
- No Power-class, floored (other than GND's addition), plane or MOD_3V3/NUC_VIN copper changed.
- MOTOR_BUS, MOTOR_BUS_IN and TRK_FUSED were not on the list and didn't change.

## 2. The run

**The router change (`--fanout`):** the Owner laid the real Nucleo on the 1:1 print and it lines up, so the fan-out
is released.
- With `route_board.py --fanout`, the fan-out keep-out zones are gone. A group of socket pads alone is now an island
  to route, not a deferred stub.
- ripold still stays off chains inside the old zones (`ripable` keeps the real zones).
- `check_routing.py --fanout` allows routed stubs and other nets' copper in the zones; DRC covers clearance. It
  fails FANOUT for each socket pad not yet on an island with an off-socket pad.
- `check_ripold.py --fanout` passes the flag on.
- Without the flag, nothing changes: 663aeb3's board still gives FANOUT 4 under the old rule, and test_route_rules
  and test_ripold pass as before.

**The list:** 103 nets, in `Exports/RobotBoardV1-MainBoardMerge5-Zio-2027-01-01-only.txt`.
- The 58 Zio socket signal nets, plus the stuck nets on the Nucleo sheets (p15, p21) behind them.
- MOD_3V3 and NUC_VIN are socket nets but floored, so they're left off; fix_widths could re-lay them. NUC_VIN is the
  first hand route in step 3. MOD_3V3's J1503.7 stub stays open until then.
- MOTOR_BUS, MOTOR_BUS_IN and TRK_FUSED are off the list.

**The command:**
`route_board.py --passes=1 --small --fanout --ripold=1.0 --ripmax=2 --only=<list>`, on bf88691's board (663aeb3's
copper plus the "CUT" text).

**The outcome:**
- Pass 1 joined 72 islands, failed 65, and cut DRC unconnected from 226 to 155. It took 33 minutes and added 196 vias. **[Corrected 2027-01-01, step 3: 196 is the router's "vias added" counter, not the board's net change. The board gained 77 vias: 76 from the run and 1 from the GND fix. Checker's CheckZio nit 2.]**
- 56 of the 59 signal socket pads joined.
- Other nets joined whole: DISP_BL, DISP_MOSI, DISP_SCK, EXP_ENC2_A, MOSI_B, M_KBUF, M_SCK, PERIPH_OK, SD_CS and
  WS4_B. PR_ATL and SDA each joined one island.
- **ripold:** 65 open islands on 40 nets, 9 units. It took out 1,426 items of 37 other nets and routed again.
  Unconnected didn't fall (155 → 155), so the router **undid it all**. No ripped net's copper changed.
- **Still open at the sockets:** J1503.8 (N_SPI3_MISO), J1503.12 (N_UARTB_RX) and J1504.4 (N_UARTA_RX). Each pad
  and its padless anchor via, 2 mm west, couldn't reach the net's R2107–R2109 side.

**A first try was stopped** after 20 minutes. It was the same command on the same board. I stopped it because every
net in its log showed "0 joined". That was my misreading: the log prints only nets with a failure, so nets that joined
fully don't appear. A test of M_HB and N_PWM3 alone joined both, and I restarted the same run from a fresh copy of
bf88691's board. Only the second run's board and log are kept. It cost about 25 minutes.

## 3. D2115.2's GND

The run's new EXP_ENC2_A via at (304.48, 99.42) sits beside EXP_ENC1_B's two vias. Its In1 antipad choked the GND
fill round D2115.2's GND via at (303.82, 99.97), so check_routing's JOINED list gained GND.

Plane copper may not move in step 2, so I tried moving the new signal via first. It had 4 clear spots within 2 mm,
and none of them freed the fill.

So `Scripts/hand/merge5_zio_gndvia.py` **adds** copper instead:
- a second GND via (0.45/0.2) at (304.85, 100.50), with a 0.40 mm F.Cu stub from the pad's center;
- 0.20 mm clear of every other net on all four layers, and 0.05 mm off every SMD pad (VIP 0);
- the pad is on the plane again, and GND is off the JOINED list.

The old via and stub stay. They are now DRC's ninth dangling via, a warning: the via touches only F.Cu. Taking it
out is plane copper, so I'll do it in step 3 under your go for floored copper, unless you say otherwise.

A first version moved the old via instead. check_routing flagged it as touching the pad (VIP 1), so I dropped it.

## 4. The text and silk fixes (bf88691, before the run)

- **Nit 1:** "CUT" on F.Silkscreen at (138.35, 125.70), 1.0 mm characters, 1.5 mm from JP701's east cut tick. DRC
  shows 0 silk items.
  - The README's bring-up step 1 (the fallback: cut JP701) now gives JP701's spot, (135.25, 127.0) rotated 90°, and
    the "CUT" mark.
  - It says the label sits 19.3 mm east, at (154.0, 131.5), and to cut away from U719 pins 7–8.
  - It also says CON_DLY runs under JP701 on B.Cu.
  - The 1b/1c README section notes the silk.
- **Nit 4:** in `design_calcs.py`, D801 leaks 4 µA at 85 °C (Diodes' typical curve, Fig. 2), for 10 µA in total.
  - The low is 0.30 V typical and 0.50 V worst at 85 °C (0.60 V at 125 °C without D801).
  - With R803 open, the high is ≥ 2.19 V. PD1 reads "charger in", but U504 P12 (VIH ≈ 2.24 V) is not assured.
  - Firmware's PD1/P12 disagreement check flags it, and PD1 still stops the robot, which fails safe.
  - The README's charger bullets and the 1b/1c report carry [Corrected] markers.
- **Nit 5:** the README and the 1b/1c report say Field24 enforces clearance only. Its copper is 0.15 mm with 0.45/0.2
  vias, not the class's 0.20 mm and 0.6/0.3.
- **Nit 6:** START_RAW's re-route is added to the 1b/1c report: ripped for the TRK_FUSED corridor (38 items out),
  re-routed by job R1 (12 items in, 62.8 → 62.3 mm).
- **Nit 7:** the 10 µA Ioff is the 74LVC1G125's figure (SCES223U). SCAS290 has no Ioff row. The README's "No
  back-powering" and PERIPH_OK lines now call the quad LVC125A's inputs "5.5 V tolerant, no clamp to VCC", not an
  "Ioff buffer".
  - R513's note (`design.py`, then the schematic and the footprint's Notes field, via `Scripts/hand/sync_notes.py`)
    says the 1G125 figure is a proxy.
  - R513's 10k holds to about 80 µA of leakage (`design_calcs.py`).

## 5. Files

- `Hardware/V1/Scripts/route_board.py`, `check_routing.py`, `check_ripold.py`: `--fanout` (commit d11c8fd).
- `Hardware/V1/Scripts/hand/run_merge5_zio.sh`: the replay (the run, then the GND via).
- `Hardware/V1/Scripts/hand/merge5_zio_gndvia.py`; from the text fixes, `merge5_step2_cutsilk.py` and
  `sync_notes.py`.
- Logs: `Hardware/V1/Exports/RobotBoardV1-MainBoardMerge5-Zio-2027-01-01-*`: the route log, the net list, and every
  check on the final board.
- The copper diff script (`moved.py`) is in my scratch folder, not the repo. Its result is in section 1.

## 6. Next

The hand routes (step 3) wait for your answer: NUC_VIN first, then HOLD_IN, then the B.Cu lane for the four
BRAKEn_SNS. I'd add taking out D2115.2's old GND via (section 3) to them.
