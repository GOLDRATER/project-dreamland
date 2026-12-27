# Quartermaster v1.1 — Master Consolidated Dual-Rig Bench Cart (`HW-02D` + `HW-03`, `PLAN-76`)

> **FIDUCIARY AIR-GAP STATUS:** `human_fiduciary_signoff_required = true` | `auto_checkout_permitted = false` | `actual_spend_executed_usd = 0.00 USD` | `owned_usbc_cables_deducted = true` | `hw02d_l1_sku_crosswire_repaired = true` | `synthetic_physics_churn_frozen = true` (`115` theorems unchanged)

## 1. Consolidated Dual-Rig Cost & Fisher Information Summary

- **Strategy A (Unified DigiKey `16` lines + DFRobot Direct `2` lines):** **`225.94 USD`** (`8/8` Z3 gates PASS, `0.4028 bits/USD`, saves `30.60 USD` vs. Strategy B)
- **Strategy B (Single-Shipment All-DigiKey `19` lines):** **`256.54 USD`** (`8/8` Z3 gates PASS, `0.3547 bits/USD`)
- **Shared `0.00 USD` Assets Deduplicated:** `7` unique pending/owned assets (`2` cross-rig duplicate entries collapsed; custodian-owned `USB-C` cables deducted at `qty=0` / `0.00 USD`)
- **Biba Workspace Certificate SHA-256:** `1d24b1c76158a790334c8a73b0323206508f1ed5bb14a0ac1efbfc54af0f7ff6`

## 2. Deduplicated `0.00 USD` Pending & Owned Bench Assets

| Asset ID | Source / Spark | SKU / Quote | Incremental Spend | Description |
| :--- | :--- | :--- | ---: | :--- |
| `SPARK-33D9C99C-IM72D-FLEX` | `SPARK-33D9C99C` | `32AK9232` | `0.00 USD` | Infineon 5x IM72D128V01 6-pin 0.5mm flex mics + 1x included ZIF adapter (Newark eval sample) |
| `SPARK-33D9C99C-PCBWAY-CARRIER` | `SPARK-33D9C99C` | `W1212523AS6C1` | `0.00 USD` | PCBWay saved quote: 2-layer opto-isolated carrier (6.02mm galvanic moat) |
| `SPARK-33D9C99C-PCBWAY-SPIDER` | `SPARK-33D9C99C` | `C-6C3W1212523A` | `0.00 USD` | PCBWay saved quote: L=80.0mm watertight 4+1 tetrahedral acoustic spider with 16.0mm centroid emitter seat |
| `INBOUND-MG62781-XREAL` | `SPARK-A9DCFC70` | `MG62781` | `0.00 USD` | Inbound XREAL Aura + Beam Pro + Eye optical/VIO rig (PLAN-59 held QUARANTINED_EMPIRICAL) |
| `SPARK-33D9C99C-UNO-R4-WIFI` | `SPARK-33D9C99C` | `26E7B8` | `0.00 USD` | Arduino UNO R4 WiFi (Hackster Emotion in Motion submission slug 26e7b8 — pending 0.00 USD seeding) |
| `SPARK-33D9C99C-PCBWAY-SLED` | `SPARK-33D9C99C` | `C-6C2W1212523A` | `0.00 USD` | PCBWay saved quote: watertight 3D-printed rotary pendulum sled & concentric AS5600 hub (0.00 USD) |
| `OWNED-CUSTODIAN-USBC-CABLES` | `CUSTODIAN-OWNED-INVENTORY` | `OWNED-USBC-DATA` | `0.00 USD` | Custodian-owned USB-C data cables deducted at qty=0 / 0.00 USD (owned_usbc_cables_deducted=True) |

## 3. Master Strategy A — Unified DigiKey Single-Shipment BOM CSV (`https://www.digikey.com/en/mylists/bom`)

```csv
Quantity,Manufacturer Part Number,DigiKey Part Number,Customer Reference
4,5613,1528-5613-ND,J_ZIF1..J_ZIF4
5,15166-0063,WM10164-ND,W_FFC1..W_FFC5
1,SC1632,2648-SC1632-ND,U_RP2350
1,102-1043-BL-00100,1175-1692-ND,W_USB_MICROB
1,MA40S4S,490-10178-ND,LS_40KHZ
1,TC4427CPA,TC4427CPA-ND,U_TC4427
10,MFR-25FBF52-47R,47.0XBK-ND,R_CLK1..R_CLK3
5,C315C104K5R5TA,399-9867-ND,C_BP1..C_BP5
1,KA3005D,2260-KA3005D-ND,PS_12V_CVCC
2,CABLE-BANANA-ALIGATOR,1188-CABLE-BANANA-ALIGATOR-ND,W_PSU1..W_PSU2
1,USB-ISO,1188-1019-ND,ISO_USB_4160
4,6N137,751-1262-5-ND,U_OPTO1..U_OPTO4
2,MSR1-0R1F1,MSR1-0R1F1-ND,R_SHUNT1..R_SHUNT2
4,1729128,277-1247-ND,J_PWR1..J_PWR4
1,SEN-19764,1568-19764-ND,U_IMU_ISM330
2,PRT-17259,1568-17259-ND,W_QWIIC1..W_QWIIC2
```

## 4. Master Strategy A — DFRobot Direct Split Basket (`https://www.dfrobot.com/cart`)

- `FIT1034` (`qty=1`, `18.90 USD`, replaces 0-stock DigiKey `1738-FIT1034-ND`): https://www.dfrobot.com/product-2911.html
- `DRI0058` (`qty=1`, `5.90 USD`, replaces 0-stock DigiKey `1738-DRI0058-ND`): https://www.dfrobot.com/product-2910.html

## 5. Master Strategy B — Single-Vendor All-DigiKey BOM CSV

```csv
Quantity,Manufacturer Part Number,DigiKey Part Number,Customer Reference
4,5613,1528-5613-ND,J_ZIF1..J_ZIF4
5,15166-0063,WM10164-ND,W_FFC1..W_FFC5
1,SC1632,2648-SC1632-ND,U_RP2350
1,102-1043-BL-00100,1175-1692-ND,W_USB_MICROB
1,MA40S4S,490-10178-ND,LS_40KHZ
1,TC4427CPA,TC4427CPA-ND,U_TC4427
10,MFR-25FBF52-47R,47.0XBK-ND,R_CLK1..R_CLK3
5,C315C104K5R5TA,399-9867-ND,C_BP1..C_BP5
1,KA3005D,2260-KA3005D-ND,PS_12V_CVCC
2,CABLE-BANANA-ALIGATOR,1188-CABLE-BANANA-ALIGATOR-ND,W_PSU1..W_PSU2
1,USB-ISO,1188-1019-ND,ISO_USB_4160
4,6N137,751-1262-5-ND,U_OPTO1..U_OPTO4
2,MSR1-0R1F1,MSR1-0R1F1-ND,R_SHUNT1..R_SHUNT2
4,1729128,277-1247-ND,J_PWR1..J_PWR4
1,SEN-19764,1568-19764-ND,U_IMU_ISM330
2,PRT-17259,1568-17259-ND,W_QWIIC1..W_QWIIC2
1,MIKROE-5294,1471-MIKROE-5294-ND,U_DRV8313_CLICK
1,101020692,1597-101020692-ND,U_AS5600_GROVE
1,114992796,1597-114992796-ND,M_BLDC_12V_DK
```
