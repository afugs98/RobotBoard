# Main board on six layers: trial result

*ElectricalTeam board builder, 2026-12-31. This is an exploratory trial only. It is not the base board without the Owner's yes. Repo afugs98/RobotBoard, branch `MainBoardSixLayerTrial`, starting from 4082091.*

## 1. Short answer

Six layers helps a lot but **doesn't finish the board**.

- Stuck connections drop from 210 on 131 nets to 73 on 55 nets.
- Straight-line unrouted length drops 62 %, from 9,152 mm to 3,456 mm. Without the Zio socket stubs it drops 64 %, from 8,850 mm to 3,221 mm.
- DRC: 0 clearance errors and 0 parity errors.
- Every rule check passes except ISLANDS, PADLESS and FANOUT, which count unfinished work.

What's left mostly isn't a layer problem:
- **Pad escapes in dense F.Cu areas:** WS1_FB and WS2_FB inside the WSn_LDO pours, plus the Nucleo socket area and the drive-port sheets.
- **More layers can't reach these** unless power copper or placement changes, and this trial was told to change neither.

The power-copper faults that 4082091 already had are still here, unchanged, because the power copper was kept. They need fixing whichever board goes ahead. Not for fab.

## 2. Stackup

The stackup is JLCPCB's standard six-layer **JLC06161H-7628**:
- 1.6 mm board, 1 oz outer copper, 0.5 oz inner copper.
- Source: https://jlcpcb.com/impedance, read 2026-12-30.
- It matches the team's saved copy from 2026-12-23 (`Tools/JlcpcbRules/sources/Impedance.txt`).
- It's the six-layer version of the four-layer board's JLC04161H-7628.

| Layer | Use on this board | Thickness (mm) |
|---|---|---|
| F.Cu | signals, parts, outer pours | 0.035 |
| 7628 prepreg | | 0.2104 |
| In1.Cu | GND plane (unchanged) | 0.0152 |
| core | | 0.4 |
| In2.Cu | **new signal layer** (references In1 GND) | 0.0152 |
| 7628 prepreg | | 0.2028 |
| In3.Cu | **new signal layer** (references In4) | 0.0152 |
| core | | 0.4 |
| In4.Cu | 3V3 / 3V3_PERIPH / GND plane (the old In2, zones moved as they were) | 0.0152 |
| 7628 prepreg | | 0.2104 |
| B.Cu | signals, outer pours | 0.035 |

- The layers add up to 1.554 mm (my arithmetic).
- The page doesn't list Er per layer, so I kept the four-layer board's values: 4.4 for the prepreg and 4.6 for the core (ASSUMED).
- The two keep-outs that covered every copper layer now cover all six: the ESP32 antenna keep-out, and the one inside the ESP32-WROOM-32E footprint.

**Open items on the JLC rules (not invented, just flagged):**
- The `Tools/JlcpcbRules` `.kicad_dru` files say "4- and 6-layer", but their canary (`RunTest-V3.sh`) builds only four-layer test boards. So no six-layer value has ever been tested.
- BoardSetup lists only the four-layer stackup.
- I used the same JLC rule file unchanged. The canary passes, but only as a four-layer test (section 6).

## 3. How it was done

1. **Convert** (`Scripts/make_six_layer.py`):
   - 6 copper layers.
   - The 3 zones on In2 moved to In4.
   - The 2 all-copper keep-outs extended to all six layers.
   - The JLC06161H-7628 stackup written in.
2. **Rip up signals only** (`Scripts/ripup_signals.py`): removed 391 signal and high-Z nets, 11,242 tracks and 1,045 vias.
   - These were kept as they were: power copper, the R5 guarded nets, the WSn_PWR nets, every pour and every plane.
3. **Router and checks changed to take six layers** (commit 398ac32):
   - The router routes signals on F, In2, In3 and B.
   - R2 (no split-sensitive net over a plane split or void) now applies to In3 and B, which face the In4 split plane.
   - Guarded and Power-class nets are blocked from In2 and In3. This is the new INNER check.
   - A net whose current needs more than the floor width may use an inner layer only if its class width carries that current at the IPC-2221 inner rating (0.5 oz). Inner layers get no neck allowance.
4. **Routing runs:**
   - **Run 1:** the power and safety chain first (`Scripts/route_first_six.txt`), then everything else.
   - **Rounds A, B and C:** `--only` re-routes of the nets that failed, plus `route_repair` for dangling items.
5. **Fixes along the way:**
   - **Router bug:** a plane-net via in its own region was not counted as a void, so TFT_SCK_E crossed one on In3 (R2 failed 6 samples). I fixed the model, re-routed TFT_SCK_E, and R2 is now 0.
   - **Test:** `Scripts/test_six_layer.py` covers the inner-layer width and the INNER rule. 4 of 4 cases behave as expected.

**Beyond a pure signal-only rip-up (flag for the checker):** to free pad escapes, I cleared a few short power-net tracks near pads and let the router redo them:
- GND stub tracks within 1.2 mm of Q902.4 and Q903.4 (25 and 26 items).
- WS1–WS4_LDO tracks within 1.2 mm of pin 2 of U2001, U2003, U2005 and U2007 (3, 1, 3 and 7 items).

The router re-joined all of them; DRC and check_routing show no new unconnected items or width failures on those nets. Every other piece of power copper is exactly as it was in 4082091.

## 4. Numbers, side by side

The "4082091" column was measured on 4082091 converted to six layers before rip-up. Its copper is the same as 4082091's, and check_routing on it matches the 4082091 checker exactly.

| | 4082091 | Six-layer trial (b307330) | Source |
|---|---|---|---|
| Stuck connections (check_routing ISLANDS) | 210 on 131 nets | **73 on 55 nets** | check_routing.txt |
| Zio socket stubs deferred | 61 | 61 | check_routing.txt |
| DRC unconnected | 271 | **134** (72 without socket stubs) | drc.rpt |
| DRC clearance | 0 | 0 | drc.rpt |
| DRC schematic parity | 0 | 0 | drc.rpt |
| DRC other | 18 via_dangling, 19 lib_footprint_mismatch, 16 lib_footprint_issues | 18 via_dangling, 19 lib_footprint_mismatch | drc0.json, drc.rpt |
| Unrouted length, straight line | 9,152 mm (8,850 without sockets) | **3,456 mm** (3,221 without sockets) | Scripts/unrouted_length.py |
| PADLESS islands | 4 | 1 (N_UARTB_RX) | check_routing.txt |
| FANOUT problems | 4 | 1 (a stub with no end point) | check_routing.txt |
| Vias | 2,186 | 2,242 | route_stats |
| Track length | F 10,001 mm, B 7,506 mm | F 8,800, In2 6,838, In3 3,964, B 2,984 mm | route_stats |
| Run time | not on record here | 8,096 s (2 h 15 min): run 1 5,205 s, A 333 s, B 2,393 s, C 165 s | route logs |

- Run times come from a Mac shared with other teams' routers, at nice 20, with heavy swap. Run 1's model build alone took 385 s. Treat these times as an upper bound.
- Via sizes:
  - 4082091: 1,765 × 0.45/0.2, 36 × 0.6/0.2, 256 × 0.6/0.3, 107 × 0.8/0.4, 22 × 1.2/0.6.
  - Trial: 1,803 × 0.45/0.2, 36 × 0.6/0.2, 274 × 0.6/0.3, 107 × 0.8/0.4, 22 × 1.2/0.6.
  - route_stats prints the 0.45 mm via as "0.5/0.2".

**Stuck nets (73 on 55):**
- **Three each:** TEMP_R_A, PERIPH_OK, EXP_PWM1, CK_DIV.
- **Two each:** WS4, WS1_FB, TEMP_F_A, REGEN_R_A, ONB_SNS, DRV_RUN, DISP_DC, DISP_BL, CHG_E, BRK_PG.
- **One each:** ADC1_REF, CS_B, CS_E, DIR_R, DISP_MOSI, ESP_IO0, ESTOP_OK, EXP_ENC2_A, EXP_ENC2_B, EXP_PWM2, EXP_PWM3, EXP_PWM4, EXP_UARTB_TX, GATE_12V, H7_SCL, ISO_SCL, MB_SEL, MODEM_TX, MOSI_B, M_KBUF, N_UARTB_RX, PF_ATL, PF_DIRL_G, PF_REGEN_N, PR_PWM_L, PR_REGEN_N, RBL_E, RBR_B, SAFE_SDA, SCK_B, SCK_E, SCL, SD_CS, SHR_S, U0RXD, U0TXD, WS1, WS2, WS2_E, WS2_FB, WS3.

By sheet: p15 25, p21 16, p16 12, p18 10, p20 9, p5 7, p4 6, p17 5, p7 4, p9 3, p19 3, p3 3, p10 1, p11 1. The full list with pads and boxes is in `stuck.tsv`.

**Power and safety nets still open:**
- **GATE_12V:** the U1001 group is now joined (on In2 at 0.55 mm, 0.57 A inner rating against ≤ 25 mA). The R912.1 leg is still open.
- **NUC_VIN:** joined from L2101 to its anchor. Its socket pad, J1503.15, waits with the 61 Zio stubs, so measure_paths reports it "NOT CONNECTED".
- **Safety-chain nets still open:**
  - from the route-first list: WS1_FB (2), WS2_FB (1), ONB_SNS (2), SAFE_SDA (1);
  - not on that list: ESTOP_OK (1), BRK_PG (2), M_KBUF (1), DRV_RUN (2).
  - WS1_FB and WS2_FB can't escape their pads inside the WSn_LDO F.Cu pour, next to the guarded H7_HB and K1A_H7.
- **Closed since 4082091:** 3V3 (U601.3), 3V3_PERIPH and USB_VBUS, plus every other net on the route-first list.

## 5. Current paths, measured by hand-script

The script is `Scripts/measure_paths.py`. It finds the max flow and the widest single path over the copper overlap graph:
- Track capacity is the IPC-2221 rating at 20 °C rise: 1 oz outer, 0.5 oz inner.
- Via ratings come from `route_width.via_amps` (EST).
- Pads and pours count as unlimited.
- Load currents are the ones in the script (EST where marked).

Full output: `measure.txt`; 4082091: `measure-4082091.txt`. **Every inherited power path measures the same as on 4082091.**

| Path | Needs | Narrowest track / weakest item | Max flow | Same as 4082091? |
|---|---|---|---|---|
| PACK_PROT to each fuse and U201 | 1–3 A each | 1.00 mm B.Cu; U201 leg 0.40 mm F.Cu | ok on every load; vias alone 6.0 A | yes |
| BRAKE_PWR, all four brakes | 5 A | 0.55 mm F.Cu at (30.2, 44.9–45.9) | **2.10 A SHORT** | yes |
| TRK_SW | 2.5 A EST | two single 0.6/0.3 vias, 0.40 mm F.Cu | **1.50 A SHORT** | yes |
| BUCK_SW, NVB_SW, AUX_SW | 2.5 A EST | 0.40 mm F.Cu | **1.67 A SHORT** | yes |
| 3V3_BUCK (L201 to U202) | 2 A | 0.20 mm F.Cu at U202 | **1.01 A SHORT** | yes |
| 3V3 (U202 to plane) | 2 A | 0.20 mm F.Cu at U202 | **1.01 A SHORT** | yes |
| TRK_VIN | 3 A | 0.40 mm F.Cu | **1.67 A SHORT** | yes |
| TRK_5V | 2 A | 0.55 mm F.Cu | 2.10 A ok | yes |
| 5V_AUX legs | 0.5–0.6 A | 0.40 mm, 0.6/0.3 vias | ok | yes |
| NUC_VIN | 0.45 A | not connected at J1503.15 (socket stub) | — | yes (was not connected) |
| GATE_12V to U1001 | ≤ 25 mA | 0.55 mm In2.Cu | 0.57 A ok | new (was not connected) |
| USB_VBUS | 0.5 A | 0.40 mm F.Cu, 0.6/0.3 vias | 1.50 A ok | yes |
| 3V3_PERIPH to its plane | 1 A ASSUMED | an inherited 0.45/0.20 via at (174.18, 123.57), rated 1.0 A | 1.50 A ok | inherited copper |

- **PACK_PROT:** no track is below 1.0 mm. Every layer change on it is a 1.20/0.60 via rated 3.0 A (EST). The vias in parallel give 6.0 A on every leg, which is at least 4.3 A.
- **BRAKE_PWR:** no BRAKE_PWR copper is on an inner layer (INNER check 0). The 5 A shortfall comes from 4082091's own outer-layer necks.
- **Layer changes:** every via that carries load current is within its rating. The list is at the end of `measure.txt`. Two are at exactly their rating:
  - the two single TRK_SW vias (1.5 of 1.5 A), but TRK_SW needs 2.5 A;
  - one PACK_PROT via to F1101 (3.0 of 3.0 A).

## 6. Every check result

| Check | Result |
|---|---|
| DRC (`--refill-zones --severity-all --schematic-parity`) | 134 unconnected, 0 clearance, 0 parity, 18 via_dangling, 19 lib_footprint_mismatch |
| check_routing FAILS | ISLANDS 73, PADLESS 1, FANOUT 1 (all unfinished work) |
| check_routing R2 (split planes, In3 and B over In4) | 0 (202 samples waived at the net's own vias) |
| check_routing R3 (high-Z 1 mm from Power copper) | 0 |
| check_routing R5 (guarded band) | 0 |
| WSn_PWR on F.Cu, no vias | 0 |
| INNER (guarded or Power-class on In2/In3) | 0 |
| ONE (guarded and WSn_PWR nets in one island) | 0 |
| WIDTH (tracks and vias against their current) | 0 and 0 |
| FLOOR / CLASS | 0 missing / 0 misclassed |
| VIP (vias in or touching SMD pads) | 0 (60 thermal-pad vias, allowed) |
| test_route_rules | 26 of 26 |
| test_r5 | 12 of 12 |
| test_six_layer | 4 of 4 |
| JLC canary (`RunTest-V3.sh`) | PASS (four-layer test boards only) |

About the 18 via_dangling: they're the same 18 nets as on the converted 4082091 (16 Nucleo `N_*` nets, plus MOD_3V3 and NUC_VIN). Each is an anchor via that waits for its Zio socket stub. The 16 lib_footprint_issues in the 4082091 column most likely came from running that DRC in a scratch folder with no `fp-lib-table`. Every DRC since ran in the worktree and shows none, so they aren't a board difference.

One more note: check_routing's R2 line still says "In2 split" in its text. The check itself tests In4 on six layers; only the label is stale.

## 7. Cost

Six layers costs more at JLCPCB than four. Not priced, as asked.

## 8. Verdict

**Six layers doesn't, on its own, finish this board.**

Why it helps:
- It clears about two thirds of the stuck connections and of the unrouted length.
- It joins every power net the router owns except GATE_12V's R912.1 leg.
- It does this with clean DRC and every rule held.

Why it doesn't finish:
1. **Most of the remaining 73 are pad escapes or local F.Cu crowding,** not a shortage of layers. Examples: WS1_FB and WS2_FB boxed in by the WSn_LDO pour and the guarded nets, the drive-port sheets (p15, p21), and the Nucleo and ESP areas. An inner layer only helps once a net has a via near its pad, and there's no legal room for one.
2. **The inherited power-copper faults stay on either board.** BRAKE_PWR is 2.10 A against 5 A; TRK_SW 1.50 A against 2.5 A; the three other switch nodes 1.67 A; 3V3 and 3V3_BUCK 1.01 A against 2 A; TRK_VIN 1.67 A against 3 A. Fixing them means widening outer power copper, which will take back some of the room the router used.
3. **The six-layer JLC rule values were never tested** (section 2).

My honest read:
- Six layers would cut the hand-finishing work by roughly two thirds, but it would still need hand work on about 55 nets, plus the power-copper fixes. A few local placement or pour changes around the WSn_LDO area and the drive ports would probably matter more than the extra layers.
- If the Owner wants to finish the four-layer board by hand, the work is about 131 nets plus the same power fixes.

## Files

All on branch `MainBoardSixLayerTrial`, under `Hardware/V1/`.

- `RobotBoardV1.kicad_pcb`: the trial board.
- `Scripts/make_six_layer.py`, `ripup_signals.py`, `route_first_six.txt`, `measure_paths.py`, `clear_near.py`, `unrouted_length.py`, `test_six_layer.py`.
- Changed for six layers: `route_board.py`, `route_rules.py`, `route_width.py`, `check_routing.py`, `r5_rule.py`.
- Exports, all prefixed `RobotBoardV1-MainBoardSixLayerTrial-2026-12-31-`:
  - final board: `drc.rpt`, `check_routing.txt`, `measure.txt`, `stats.txt`, `stuck.tsv`, `stuck.txt`, `test_route_rules.txt`, `test_six_layer.txt`;
  - run 1: `drc1.rpt`, `check_routing1.txt`, `measure1.txt`, `stats1.txt`, `route1.log`, `test_route_rules1.txt`;
  - 4082091 baseline: `measure-4082091.txt`.
