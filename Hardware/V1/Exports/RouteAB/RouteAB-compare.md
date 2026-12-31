| Run | Islands | Nets | Deferred | DRC unconnected | Wide copper >= 0.4 mm (mm) | Wide area (mm2) | Vias |
|---|---|---|---|---|---|---|---|
| A | 188 | 123 | 61 | 249 | 3788 | 2689 | 2314 |
| B | 210 | 135 | 61 | 271 | 4535 | 3412 | 2246 |
| full4 | 188 | 123 | 61 | 249 | 3788 | 2689 | 2314 |
| B0raw | 219 | 135 | 61 | - | 4629 | 3451 | 2180 |
| full5rf | 219 | 136 | 61 | 280 | 4629 | 3451 | 2178 |
| 03c9070 | 180 | 117 | 61 | 241 | 3853 | 2720 | 2339 |
| 81924ee | 210 | 131 | 61 | 271 | 4636 | 3454 | 2186 |

### A vs B
- stuck in both: 91 nets (141 vs 150 islands); Jaccard 0.54
- stuck only in A: 32 nets, 47 islands: CMP_HOLD, CON2_LO, DRIVE_EN, DSE_RC, ESTOP_SENSE (2), EXP_3V3 (3), GPS_TX, H7_PWM_R, ISF_R_A, K1_SENSE (5), MDDS_OE_N (3), MOD_VIN (2), N_I2C2_SDA (2), OLED_SCL, OLED_SDA, ONB_SNS (2), PF_ISENSE_L, PF_PWMR_G, PF_PWM_L, PF_REGEN_N, POR_OK (2), PR_REF_SENSE, PWM_R (2), REFS_R_A, SHR_S, START_RAW, SV_G, TMR_HI (2), UARTB_RX_B, VREF09, WS1_B, WS3_LDO
- stuck only in B: 44 nets, 60 islands: BRAKE2_G, BRAKE3_G, BRAKE4_SNS, CHG3_A, CON_AUX_RAW, DAC_SDA, DISP_SCK (3), ESP33, EXP3_P15, EXP3_P17, EXP_ENC2_A, EXP_PWM1 (3), GND (2), H7_PWM_L, HOLD_IN, ISR_R_A (2), MB_DIV (4), MOD_3V3, NF_OK, N_PWM3, N_SPI3_MISO, N_UARTA_RX, PD_OK, PF_DIR_L, PF_DRV_SLEEP_EN, PR_DSE_G, PS_G (3), PUMP_ON, PW_VCC, RBR_E (2), SW_G, SW_ON_K, TFT_CS, TFT_MOSI, TFT_SCK, TFT_SCK_E (2), TRIP_CLR_N, TRK_VCC, WS1_FB (2), WS2_FB, WS3_FB (2), WS4_E, WS4_F, WS4_FB (2)

### B vs B0raw
- stuck in both: 115 nets (189 vs 192 islands); Jaccard 0.74
- stuck only in B: 20 nets, 21 islands: CHG3_A, CON_PG, DAC_SDA, MOD_3V3, N_PWM3, ONB, PD_OK, PF_DIR_L, PF_DRV_SLEEP_EN, PF_PWM_R, PR_DSE_G, PR_PWM_R, PR_SHORT_N, PW_VCC, REGEN_F_A (2), SW_G, TCA_INT, TFT_CS, TFT_MOSI, TMR_RC
- stuck only in B0raw: 20 nets, 27 islands: 3V3_PERIPH, CHG_INH_N (5), CHG_OK_BUF, GPS_TX_O, H7_PWM_R, ISF_L_A (2), K1_Q4, OLED_SDA, ONB_OK, ONB_SNS (2), PF_ISENSE_L, PF_PWM_L, PF_REGEN_N, PR_DIR_L, PR_DIR_R, PR_REF_SENSE, PWM_R (2), START_RAW, SW_DRV2, WS4_B

### B0raw vs full5rf
- stuck in both: 135 nets (219 vs 218 islands); Jaccard 0.99
- stuck only in B0raw: 0 nets, 0 islands: 
- stuck only in full5rf: 1 nets, 1 islands: PF_DIR_R

### A vs full4
- stuck in both: 123 nets (188 vs 188 islands); Jaccard 1.00
- stuck only in A: 0 nets, 0 islands: 
- stuck only in full4: 0 nets, 0 islands: 

### 03c9070 vs 81924ee
- stuck in both: 86 nets (132 vs 144 islands); Jaccard 0.53
- stuck only in 03c9070: 31 nets, 48 islands: CMP_HOLD, CON2_LO, CON_PG, DRIVE_EN, DSE_RC, ESTOP_SENSE (2), EXP_3V3 (3), GPS_TX, ISF_R_A, K1_SENSE (5), MDDS_OE_N (3), N_I2C2_SDA (2), OLED_SCL, ONB, PF_PWMR_G, PF_PWM_R, POR_OK (2), PR_PWM_R, PR_SHORT_N, PUMP_G (2), REFS_R_A, REGEN_F_A (2), SHR_S, SV_G, TCA_INT, TMR_HI (2), TMR_RC, UARTB_RX_B, USB_DP (4), VREF09, WS1_B
- stuck only in 81924ee: 45 nets, 66 islands: 3V3_PERIPH, BRAKE2_G, BRAKE3_G, BRAKE4_SNS, CHG_INH_N (5), CHG_OK_BUF, CON_AUX_RAW, DISP_RST (2), DISP_SCK (3), ESP33, EXP3_P15, EXP3_P17, EXP_ENC2_A, EXP_PWM1 (3), GPS_TX_O, H7_PWM_L, HOLD_IN, ISF_L_A (2), ISR_R_A (2), K1_Q4, MB_DIV (4), NF_OK, NUC_VIN, N_SPI3_MISO, N_UARTA_RX, ONB_OK, PERIPH_EN, PR_DIR_L, PR_DIR_R, PS_G (3), PUMP_ON, RBR_E (2), SW_DRV2, SW_ON_K, TFT_SCK, TFT_SCK_E, TRIP_CLR_N, USB_VBUS (2), WS1_FB (2), WS2_FB, WS3_FB (2), WS4_B, WS4_E, WS4_F, WS4_FB (2)

### A vs 03c9070
- stuck in both: 117 nets (180 vs 180 islands); Jaccard 0.95
- stuck only in A: 6 nets, 8 islands: DISP_RST (2), MOD_VIN (2), NUC_VIN, PERIPH_EN, WS2_LDO, WS3_LDO
- stuck only in 03c9070: 0 nets, 0 islands: 

### B vs 81924ee
- stuck in both: 110 nets (179 vs 181 islands); Jaccard 0.71
- stuck only in B: 25 nets, 31 islands: CHG3_A, CON_PG, DAC_SDA, GND (2), MOD_3V3, N_PWM3, ONB, PD_OK, PF_DIR_L, PF_DRV_SLEEP_EN, PF_PWM_R, PR_DSE_G, PR_PWM_R, PR_SHORT_N, PUMP_G (2), PW_VCC, REGEN_F_A (2), SW_G, TCA_INT, TFT_CS, TFT_MOSI, TMR_RC, TRK_VCC, USB_DP (4), WS2_LDO
- stuck only in 81924ee: 21 nets, 29 islands: 3V3_PERIPH, CHG_INH_N (5), CHG_OK_BUF, GPS_TX_O, H7_PWM_R, ISF_L_A (2), K1_Q4, OLED_SDA, ONB_OK, ONB_SNS (2), PF_ISENSE_L, PF_PWM_L, PF_REGEN_N, PR_DIR_L, PR_DIR_R, PR_REF_SENSE, PWM_R (2), START_RAW, SW_DRV2, USB_VBUS (2), WS4_B

