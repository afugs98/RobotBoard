# MainBoardFinish4: a finishing pass on cff772c's board (2026-12-31)

*Board builder, ElectricalTeam. Branch MainBoardFinish4, from cff772c. Times are Mountain. Not checked yet.*

## 1. Verdict

**Finish4 is a small step better than cff772c on every count, and worse on none. It isn't finished.** The finishing
pass joined one net (U0RXD, 2 islands to 0). It took 76 minutes, and it shows that ripping copper near the stuck
pins mostly doesn't work on this placement.

| | cff772c (the line) | **Finish4** | Reroute4 |
|---|---|---|---|
| Stuck islands (check_routing) | 169 on 113 nets | **167 on 112 nets** | 192 on 133 nets |
| DRC unconnected | 230 | **228** | 253 |
| DRC errors / parity | 0 / 0 | **0 / 0** | 0 / 0 |
| via_dangling (anchor vias, by design) | 18 | **18** | — |
| JOINED (joined on 03c9070, stuck now) | 28 | **28, the same nets** | 48 |
| Floored power nets open | 1 (NUC_VIN) | **1 (NUC_VIN)** | 6 |
| Power and safety list, open | 32 of 32 | **32 of 32** | 18 of 32 |
| Unrouted, straight line (without the Zio sockets) | 8,569 (8,267) mm | **8,545 (8,242) mm** | 8,367 (8,132) mm |
| WIDTH failures | 0 | **0** | 0 |

**My call:** make Finish4 the line in place of cff772c, because nothing got worse. The gain is small: 2 islands and
2 unconnected. None of the 32 nets on the safety list was joined.

**[Fixed before this report] The first result had a regression the run's own checks missed.** As the run left it,
the board cut **3V3 at U1601.21** off from its In2 pour. That put 3V3 on the JOINED list (29 nets) and added one
dangling via (19). The cause was the vias of BRAKE3_SNS and BRAKE4_SNS, which the run moved and kept even though
neither net was better (1 open island before and after).

The fix was to put those two nets back on cff772c's copper (`Scripts/hand/restore_nets.py`). That gives the numbers
above.

The checks missed it for two reasons, and both are fixed (section 3):
- **A name filter.** Check failures were read by net name with `^[A-Z]`, so "3V3" was dropped.
- **No plane nets in the per-net count.** That count leaves out the plane nets (3V3, GND, 3V3_PERIPH), and the
  JOINED list, which does cover them, was skipped.

## 2. What was done

1. **Branch:** MainBoardFinish4 from cff772c, in its own worktree. MainBoardRouteSmall (cff772c) and
   MainBoardReroute4 (347bc22) are untouched apart from Reroute4's report text.
2. **The checker's fixes, before the run** (d087c50, a cherry-pick of 77c3427, then 14f466f):
   - route_rules and test_route_rules from 77c3427, with cases 36 and 37.
   - Case 37 now requires the U202 neck's own location, (47.9, 19.1).
   - **Case 38 is new:** a WIDTH unit with a member outside the neck's box must fail. It does, with 3 members.
   - **Case 39 is new:** the neck at the 0.30 mm minimum must pass.
   - On cff772c's own board: WIDTH 0 failures with the neck excepted, test_route_rules 39 of 39. Logs:
     `Exports/…-cff772c-width.txt` and `…-cff772c-test_route_rules.txt`.
3. **`route_board.py --ripold=MM`** (with `--only`; also `--ripmax=N` and `--norip=`):
   - **What it rips.** Near each open island of an `--only` net, it takes out other nets' chains (pad to pad or via
     to via) within MM. Only signal copper: tracks up to 0.20 mm and vias up to 0.50 mm.
   - **What it never rips:**
     - guarded, one-layer, Power-class, plane, switch-node and floored nets;
     - the hand-drawn nets in `Scripts/ripold_norip.txt`;
     - anything by the fan-out zones.
   - **Routing.** It builds one model, routes the open nets in `--first` order (the 32-net list,
     `Scripts/route_first_finish4.txt`), then the ripped nets.
   - **Judging, net by net. Kept only if nothing gets worse:**
     - a ripped net may not end with more open islands (one joined before and left open is undone);
     - an open net is kept only if it ends with fewer;
     - no other net may get worse;
     - check_routing may show no failure the board before didn't have.
   - **Undo.** An undone net gets its old copper back, and any kept net whose new copper that copper would touch is
     undone too.
   - **The whole run is undone** if the unconnected count doesn't fall or the judging doesn't settle in 8 rounds.
4. **Tests for it:**
   - `Scripts/test_ripold.py`: now 11 cases on cff772c's board. Case 5 is a ripped net joined before and left open,
     which must be undone. Case 8 takes a real planned chain out and doesn't route it again, which must be undone.
   - `Scripts/check_ripold.py`: the check on any `--ripold` run's before and after boards. It fails if any net ends
     with more open islands or check_routing shows a new failure. Its self-test runs the after board against itself,
     which must pass, and with one track taken out, which must fail.
5. **The run** (10:59–12:15, one heavy job at nice 20, with the memory stop):
   - Command: `--passes=0 --small --only=<cff772c's 113 stuck nets> --first=route_first_finish4.txt --ripold=1.0
     --ripmax=2` (`Scripts/hand/run_finish4.sh`).
   - Memory stayed 42–47 % free, so the memory stop never fired.
   - **The plan:** 168 open islands on 112 nets, 17 units. It took out 4,539 items of 96 other nets, then routed
     162 nets in 3,586 s.
   - **Kept 16 of 162:**
     - U0RXD, 2 islands to 0: the one real gain;
     - BRAKE3_SNS, BRAKE4_SNS and DISP_MOSI at 1 to 1 (see section 3);
     - 12 ripped nets re-routed no worse.
   - **[Corrected, check of 8e4ecd2] 9 nets changed, not 16:** AUX_FB, BRAKE_G12, BRAKE_GATE, CANL, DISP_MISO,
     EXP_I2C4_SDA, PRE_WIN, SHORT_TRIP and U0RXD. DISP_MOSI, DISP_CS, DISP_RST, REFS_R_A and SW_EN were "kept" but
     redrawn exactly as on cff772c, and BRAKE3_SNS and BRAKE4_SNS went back to cff772c's copper (section 1). Diff
     these 9 against cff772c.
   - **Undone 146:**
     - 92 by cascade (their new copper met copper put back);
     - 34 open nets no better;
     - 20 ripped nets that couldn't be routed again as well as before.
   - Those 20: CHG_WIRE_OK, DRIVE_EN, EN_PULSE, ESP4, K1_COIL_HI, MB_GT5, RDY_OR, TMR_RC, WDT_OK, ISF_R_A,
     PF_ISENSE_R, PF_REF_SENSE, PF_TEMP, REFS_F_A, DAC_SCL, DIR_L, EXP_ENC1_A, ISO_SCL, MODEM_PWRKEY, PF_PWM_R.
   - Unconnected went from 230 to 229.
6. **Hand step:** BRAKE3_SNS and BRAKE4_SNS back to cff772c's copper (section 1). Unconnected went to 228.
7. **Hand routes** (section 5): none could be done without moving floored copper or parts.

## 3. Fixes after the run (the gaps it showed)

- **The name filter** (`route_board._fail_keys`): it now reads names that start with a digit. **test_ripold case 9
  is new** (3V3 and 3V3_PERIPH on JOINED are read), and so is **case 10** (a plane net new on JOINED is a new
  failure).
- **JOINED in the run's own judging:** no longer skipped. It's the list that covers the plane nets.
- **check_ripold.py** now also runs check_routing on both boards and fails on any new failure. On the board as the
  run left it, it now says FAIL ("JOINED: 3V3"). On the board as fixed it says PASS, with both self-test cases ok.
  Logs: `Exports/…-check_ripold_firstboard.txt` and `…-check_ripold.txt`.
- **The verdict:** an open net is now kept only if it gets better, even when another island's plan also ripped it.
  The run had kept BRAKE3_SNS, BRAKE4_SNS and DISP_MOSI at 1 to 1 because each was both open and ripped. **Case 11 is
  new** and covers this. DISP_MOSI's new copper stays on the board: it's no worse, and it passes every check. **[Corrected, check of
  8e4ecd2] DISP_MOSI's copper is identical to cff772c's: the run redrew it the same way. Nothing of it changed.**
- The run's summary line said "4 open nets better". The right reading is "4 open nets kept", and the label now says
  that.

These fixes came after the run, so the run itself used the earlier code. A second run would use them.

## 4. Checks (the board in this commit)

| Check | Result |
|---|---|
| check_routing | FAILS: FANOUT 4, ISLANDS 167, PADLESS 4, JOINED 28 (all as on cff772c); WIDTH 0; PUMPG pass; R3 0 |
| DRC | 0 errors; 228 unconnected; 0 parity; 18 via_dangling (anchor vias, by design); 19 footprint mismatches (deliberate) |
| test_route_rules | 39 of 39 |
| test_r5 | 12 of 12 |
| test_ripold (cff772c's board) | 11 of 11 |
| check_ripold | PASS; self-test 2 of 2 ok |
| ERC | 1 (the usual U302/U303 tie) |
| check_netlist | 0 problems |
| test_pin_rules | 49 of 49 |
| check_placement | PASS |
| canary | PASS |
| Stats | B.Cu 7,790 mm, F.Cu 10,381 mm, 2,285 vias |

All the logs are in `Hardware/V1/Exports/RobotBoardV1-MainBoardFinish4-2026-12-31-*`. That includes the router's log
(`…-route_ripold.log`) and the stuck list (`…-stuck.tsv`).

## 5. The hand routes asked for: still open, and why

- **NUC_VIN (floored; the only floored net open).**
  - The open island is the padless anchor via at (285.98, 77.83) by J1503.15.
  - NUC_VIN has no copper at all for the 70 mm from L2101/C2105 (x 215) to the socket (x 283).
  - I tried copying Reroute4's route for it (`Scripts/hand/transplant.py`, 110 items). It's **BLOCKED** by copper
    that may not be ripped: MOD_3V3 in 3 places, EXP_3V3, H7_NRST (guarded), and RBL_B and N_PWM2 (by the fan-out).
    Nothing was changed.
  - It needs a hand route that moves floored or guarded copper, which is your call. EST 1 h.
- **BRAKE4_SNS.**
  - It runs from R922.2 at (15.8, 41.7) to U1601/R923/C907/D915 at x 128–135, about 115 mm across the board.
  - That isn't a local hand route. It's a long run past the brake block and through the SafetyBus area, where most
    stuck pins are.
  - It needs the BRAKEn_SNS lane in section 6.
- **HOLD_IN.**
  - It's 2 mm, from U1702.4 at (153.5, 92.4) to R1704.1 at (154.0, 94.5), and it has no copper.
  - F.Cu is walled off by MOD_VIN's 0.40 mm floored track at y 93.6 (x 150.5–154.4), with its via at 154.4.
  - B.Cu is blocked by PACK_PROT's 2.0 mm trunk at x 152.8 and by 3V3_PERIPH.
  - It needs MOD_VIN's via moved (floored copper) or a 1 mm nudge of R1704 (placement). Both need your go.

## 6. What's left, and what it would take to finish four layers

167 stuck islands on 112 nets. Nearly all are single pins, not long runs. Plus 61 deferred Zio socket stubs.

By area (50 × 35 mm cells, board mm, from the stuck boxes):

| Area | Islands | What's there | Likely move |
|---|---|---|---|
| x 100–150, y 105–140 | 27 | SafetyBus: U1601 (BRAKE_RELEASE, MDD_N, PF_REGEN_N …), U1602, R16xx, PR_DIR_L/R | Placement: a 1 mm escape lane on U1601's pin rows, and the R16xx pull-ups off them |
| x 250–300, y 35–70 | 15 | H7 I/O: U1502 (CHG_E, RBR_B/E, START_E), U1504 (WS1–3), R15xx | Socket fan-out (released): route the stubs, then the resistors behind them |
| x 200–250, y 70–105 | 13 | J2105 display (DISP_BL, DISP_DC, DISP_SCK), U1501, U1505 | Socket and connector escapes |
| x 50–100, y 105–140 | 11 | CK_DIV and MB_DIV (U707, U711, R740–742), QST_G (Q702, D701) | Hand joins: short local clusters cut apart |
| x 150–200, y 105–140 | 11 | U1603 (SAFE_SCL, REGEN_R_A), R1618, R1624, J1101, J1901 | Finishing pass, after the SafetyBus lane |
| x 200–250, y 35–70 | 10 | J2104 (EXP_ENC2_A/B, EXP_PWM1), R15xx, R21xx | Socket and connector escapes |
| x 150–200, y 70–105 | 10 | DriveEnable: HOLD_IN, MB_SEL, NF_OK, TRIP_CLR_N; J1902; U504 | Placement: spread the resistor rows 0.5 mm; HOLD_IN as in section 5 |
| x 50–100, y 35–70 | 9 | CHG_OK_BUF, PRE_G, START_RAW, R1533/R1535 | Hand routes |
| x 150–200, y 0–35 | 9 | The ESP32, U401 (5 pins), U2008 | Hand escapes; U401's row is boxed in by its own fan-out |
| x 150–200, y 35–70 | 9 | U502/U504 (SCL, SDA), U1722 (MDD, MDD_N), R519/R521 | Hand escapes |
| x 250–300, y 70–105 | 8 | NUC_VIN, N_SPI3_MISO, N_UARTB_RX (padless anchors), R2124–2126 | Socket fan-out; NUC_VIN as in section 5 |
| x 100–200, y 140–175 | 14 | J1802, J1803, J402 (START_RAW2, START_SUP2), U1806 | Connector pins: short hand routes to the nearest via |
| x 100–150, y 70–105 | 7 | DSE_INT (U1711, R1714/15), PR_NFAULT_N, SAFE_SCL | Finishing pass |
| x 0–50, y 0–70 | 8 | BRAKE1–4_SNS (R916–R922), SHORT_OK, SW24_BUF, PUMP_ON | A B.Cu lane beside BRAKE_PWR's 2 mm trunk for all four BRAKEn_SNS |
| Elsewhere | 6 | Single pins | Hand routes |

**What this run showed.** Ripping signal copper within 1 mm and routing again rarely helps here. In 20 cases the
ripped net couldn't get back in, and 92 good routes were undone because they met copper put back. The pins are
boxed in by copper the rules won't let the router rip: floored and Power-class tracks, guarded nets, and the
fan-out. The router isn't missing paths. So a second finishing run with the same settings would gain little.

**The moves, most likely to help first:**
1. **The Zio socket stubs and the H7 I/O behind them** (x 200–300): 61 deferred stubs and about 45 islands. The
   fan-out is released, so these can now be routed. That's an `--only` run on those nets and needs no placement
   change. EST 1 h. This is the biggest gain still open without your go on placement.
2. **Hand routes that move floored copper:** NUC_VIN, HOLD_IN (MOD_VIN's via), and the BRAKEn_SNS lane. EST 2 h.
   Each needs your go, because each moves floored or guarded copper.
3. **A placement spread** of the SafetyBus, DriveEnable and ESP32 resistor rows (about 55 islands), then a new
   pass. Needs your go. The OptoInputs placement will move J701's neighbors anyway, so this could go with that.
4. A second `--ripold` run with the 20 failing nets in `--norip`: EST 1 h, likely only a few islands. Not
   recommended before 1–3.

## 7. Files

- **Report:** `Reports/2026-12-31-MainBoardFinish4.md` (this file).
- **The ripold code:** `Hardware/V1/Scripts/route_board.py` (`--ripold`, `ripold_plan`, `ripold_verdict`,
  `ripold`).
- **Tests and checks:** `Scripts/test_ripold.py`, `Scripts/check_ripold.py`, `Scripts/ripold_norip.txt`,
  `Scripts/route_first_finish4.txt`.
- **Hand steps:** `Scripts/hand/run_finish4.sh`, `finish4_only.txt`, `restore_nets.py`, `transplant.py`.
- **Logs:** `Hardware/V1/Exports/RobotBoardV1-MainBoardFinish4-2026-12-31-*`.
