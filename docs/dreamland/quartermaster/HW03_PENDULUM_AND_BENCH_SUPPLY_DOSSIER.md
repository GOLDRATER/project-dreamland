# Quartermaster v1.1 Companion Dossier — HW-03 Rotary Pendulum, ADuM4160 Isolation & 12V Linear Bench Supply (`PLAN-76`)

> **FIDUCIARY AIR-GAP STATUS:** `human_fiduciary_signoff_required = true` | `auto_checkout_permitted = false` | `actual_spend_executed_usd = 0.00 USD` | `owned_usbc_cables_deducted = true` | `synthetic_physics_churn_frozen = true` (`115` theorems unchanged)

## 1. Eight-Gate PMEL + `JRN-0054` Z3 Closure Certificate

- **Strategy A (Split-Vendor Optimal — DigiKey + DFRobot Direct):** `HW03-PENDULUM-PSU-V162-STRAT-A-SPLIT` (`8/8` gates PASS, parity=`True`, est. `195.09 USD`, `0.3204 bits/USD`)
- **Strategy B (All-DigiKey In-Stock):** `HW03-PENDULUM-PSU-V162-STRAT-B-ALL-DK` (`8/8` gates PASS, parity=`True`, est. `225.69 USD`, `0.2769 bits/USD`)
- **Biba Promotion SHA-256:** `fad9b7cf5ac1ef0be85f25743adbec40cd364c8c6b6369ed96d0579bc31304ef` (`TaintLevel = 3` -> `TaintLevel = 1` `core.quartermaster_dossiers`)
- **Gate 7 PMEL Metrology Lock:** `KA3005D` Linear CV/CC (`<= 2.0 mVrms`, `0 Hz` SMPS hash), `I_cc = 1.20 A <= 1.50 A` motor / `3.00 A` leads, Kelvin shunt `MSR1-0R1F1` `0.10-ohm 1W` dissipates `0.144 W <= 0.50 W` (`<= 50%` derated).
- **Gate 8 Isolation & Bandwidth Lock:** `Olimex USB-ISO` (`ADuM4160`, `12 Mbps`, `2.5 kVrms`, alternates `Adafruit 2900` / `EVAL-ADUM4160EBZ`) passes `12 Mbps` `UNO R4 WiFi` & `RP2350` CDC (`<= 180 mA <= 350 mA`) while blocking `480 Mbps` XREAL video; `6N137` (`10 MBd`) passes `32 kHz` FOC PWM (`>= 320 kbps`).

## 2. Pending & Custodian-Owned `0.00 USD` Assets Deducted First

| Asset ID | Gate / Source | SKU / Quote | Qty Ordered | Incremental Spend | Role |
| :--- | :--- | :--- | ---: | ---: | :--- |
| `SPARK-33D9C99C-UNO-R4-WIFI` | `SPARK-33D9C99C` | `26E7B8` | `0` | `0.00 USD` | Arduino UNO R4 WiFi (Hackster Emotion in Motion submission slug 26e7b8 — pending 0.00 USD seeding) |
| `SPARK-33D9C99C-PCBWAY-CARRIER` | `SPARK-33D9C99C` | `W1212523AS6C1` | `0` | `0.00 USD` | PCBWay saved quote: 2-layer opto-isolated carrier PCB (6.02mm galvanic moat, 0.00 USD sponsorship) |
| `SPARK-33D9C99C-PCBWAY-SLED` | `SPARK-33D9C99C` | `C-6C2W1212523A` | `0` | `0.00 USD` | PCBWay saved quote: watertight 3D-printed rotary pendulum sled & concentric AS5600 hub (0.00 USD) |
| `INBOUND-MG62781-XREAL` | `SPARK-A9DCFC70` | `MG62781` | `0` | `0.00 USD` | Inbound XREAL Aura + Beam Pro + Eye optical rig (PLAN-59 held QUARANTINED_EMPIRICAL; never routed through 12Mbps USB isolator) |
| `OWNED-CUSTODIAN-USBC-CABLES` | `CUSTODIAN-OWNED-INVENTORY` | `OWNED-USBC-DATA` | `0` | `0.00 USD` | Custodian-owned USB-C data cables deducted at qty=0 / 0.00 USD (owned_usbc_cables_deducted=True) |

## 3. Strategy A — Split-Vendor Optimal BOM (DigiKey In-Stock + DFRobot Direct)

| Designator | Qty | Distributor | MPN | DigiKey PN | Est. Unit | Role |
| :--- | ---: | :--- | :--- | :--- | ---: | :--- |
| `PS_12V_CVCC` | `1` | `digikey` | `KA3005D` | `2260-KA3005D-ND` | `104.14 USD` | SRA KA3005D 0-30V 0-5A Linear Transformer CV/CC Bench Power Supply (<=2.0mVrms ripple; zero >=25kHz SMPS ultrasonic hash) |
| `W_PSU1..W_PSU2` | `2` | `digikey` | `CABLE-BANANA-ALIGATOR` | `1188-CABLE-BANANA-ALIGATOR-ND` | `2.56 USD` | 2x pairs Olimex CABLE-BANANA-ALIGATOR 4mm banana-to-alligator 3A test leads for KA3005D to carrier 12V motor rail |
| `ISO_USB_4160` | `1` | `digikey` | `USB-ISO` | `1188-1019-ND` | `20.83 USD` | Olimex USB-ISO ADuM4160 1000V/2.5kVrms 12Mbps Full-Speed Galvanic USB Isolator (documented alternates: Adafruit 2900 ADuM3160 & Analog Devices EVAL-ADUM4160EBZ; dedicated to 12Mbps UNO R4 WiFi / RP2350 CDC, never 480Mbps XREAL video) |
| `U_OPTO1..U_OPTO4` | `4` | `digikey` | `6N137` | `751-1262-5-ND` | `0.94 USD` | 4x Vishay/Lite-On 6N137 DIP-8 10MBd high-speed digital optoisolators spanning 6.02mm carrier moat (W1212523AS6C1) |
| `R_SHUNT1..R_SHUNT2` | `2` | `digikey` | `MSR1-0R1F1` | `MSR1-0R1F1-ND` | `1.62 USD` | 2x Bourns/Riedon MSR1-0R1F1 0.10-ohm 1% 1W non-inductive 4-wire Kelvin current-sense shunt resistor (<=50% derated at 1.2A = 0.144W) |
| `J_PWR1..J_PWR4` | `4` | `digikey` | `1729128` | `277-1247-ND` | `0.95 USD` | 4x 5.08mm 2-pos screw terminals & 2.54mm carrier pin-header kit populating PCBWay carrier W1212523AS6C1 |
| `U_IMU_ISM330` | `1` | `digikey` | `SEN-19764` | `1568-19764-ND` | `25.50 USD` | SparkFun ISM330DHCX Qwiic 6-DoF Industrial IMU breakout (3.3V I2C, 2.54mm + Qwiic JST-SH) |
| `W_QWIIC1..W_QWIIC2` | `2` | `digikey` | `PRT-17259` | `1568-17259-ND` | `1.95 USD` | 2x SparkFun 100mm Qwiic JST-SH 4-pin shielded I2C cables linking UNO R4 WiFi Qwiic to ISM330DHCX |
| `M_BLDC_2804` | `1` | `dfrobot_direct` | `FIT1034` | `1738-FIT1034-ND` | `18.90 USD` | DFRobot FIT1034 12V 2804 Gimbal BLDC Motor w/ Integrated AS5600 12-bit Magnetic Encoder (0 stock DigiKey 1738-FIT1034-ND -> DFRobot Direct) |
| `U_DRV8313` | `1` | `dfrobot_direct` | `DRI0058` | `1738-DRI0058-ND` | `5.90 USD` | DFRobot DRI0058 SimpleFOCmini DRV8313 3-Phase BLDC Driver breakout (0 stock DigiKey 1738-DRI0058-ND -> DFRobot Direct) |

## 4. Strategy B — All-DigiKey In-Stock Substitution (Zero Backorder Split)

Replaces backordered DigiKey `1738-FIT1034-ND` and `1738-DRI0058-ND` with in-stock DigiKey equivalents:

- `U_DRV8313_CLICK` (`qty=1`): **`MIKROE-5294`** (DigiKey `1471-MIKROE-5294-ND`, `29.00 USD`) — MikroElektronika MIKROE-5294 Brushless 20 Click DRV8313 3-Phase BLDC driver board (All-DigiKey in-stock)
- `U_AS5600_GROVE` (`qty=1`): **`101020692`** (DigiKey `1597-101020692-ND`, `6.50 USD`) — Seeed Studio 101020692 Grove AS5600 12-bit magnetic rotary position sensor breakout (All-DigiKey in-stock)
- `M_BLDC_12V_DK` (`qty=1`): **`114992796`** (DigiKey `1597-114992796-ND`, `19.90 USD`) — In-stock 12V 2804 hollow-shaft gimbal BLDC rotary actuator with diametric magnet rotor (All-DigiKey in-stock)

## 5. Air-Gapped Staging Payloads (`0.00 USD` Executed)

### 5.1 Strategy A DigiKey BOM Manager CSV (`https://www.digikey.com/en/mylists/bom`)

```csv
Quantity,Manufacturer Part Number,DigiKey Part Number,Customer Reference
1,KA3005D,2260-KA3005D-ND,PS_12V_CVCC
2,CABLE-BANANA-ALIGATOR,1188-CABLE-BANANA-ALIGATOR-ND,W_PSU1..W_PSU2
1,USB-ISO,1188-1019-ND,ISO_USB_4160
4,6N137,751-1262-5-ND,U_OPTO1..U_OPTO4
2,MSR1-0R1F1,MSR1-0R1F1-ND,R_SHUNT1..R_SHUNT2
4,1729128,277-1247-ND,J_PWR1..J_PWR4
1,SEN-19764,1568-19764-ND,U_IMU_ISM330
2,PRT-17259,1568-17259-ND,W_QWIIC1..W_QWIIC2
```

### 5.2 Strategy A DFRobot Direct Split Basket (`https://www.dfrobot.com/cart`)

- `FIT1034` (`qty=1`, `18.90 USD`, backordered DigiKey `1738-FIT1034-ND`): https://www.dfrobot.com/product-2911.html
- `DRI0058` (`qty=1`, `5.90 USD`, backordered DigiKey `1738-DRI0058-ND`): https://www.dfrobot.com/product-2910.html

### 5.3 Strategy B All-DigiKey BOM Manager CSV

```csv
Quantity,Manufacturer Part Number,DigiKey Part Number,Customer Reference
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

- **Playwright MCP Staging Recipe:** `STAGING_ONLY_HALT_BEFORE_CHECKOUT` (`steps=10`, `halt_at_cart_review=True`, `actual_spend_executed_usd=0.00`).
