# Quartermaster v1.1 Dossier — HW-02D 5-Mic Tetrahedral Closure Cart (`PLAN-75`, Repaired `v16.2.0`)

> **FIDUCIARY AIR-GAP STATUS:** `human_fiduciary_signoff_required = true` | `auto_checkout_permitted = false` | `actual_spend_executed_usd = 0.00 USD` | `synthetic_physics_churn_frozen = true` (`115` theorems unchanged)

> **FORENSIC REPAIR (`RES-V162-SKU-CATEGORY-CROSSWIRE`):** Line `L1` repaired from v16.1 offline cross-wire `1528-4505-ND` (Adafruit `4505` Air Quality Gas Sensor) to live-verified DigiKey **`1528-5613-ND`** (`Adafruit 5613` EYESPI pre-soldered `0.5mm` 18-pin FPC-to-`2.54mm` DIP breakout supporting pin-1 left-aligned 6-conductor `0.5mm` FFC tabs at `1.95 USD`; custom-solder alt: `Molex 0527460671` + `Chip Quik FPC050P010-ND`). Unverified synthetic Shopify `variant_id` stubs (`4182930101..04`) purged.

## 1. Eight-Gate Z3 SMT `JRN-0054` Closure Certificate & Biba Provenance

- **Primary BOM ID:** `HW02D-5MIC-CLOSURE-V162-PRIMARY` (`8/8` gates PASS, Z3 vs. Python parity: `True`)
- **Alternate BOM ID (USB-C RP2350 + `400ST160`):** `HW02D-5MIC-CLOSURE-V162-ALT-USBC` (`8/8` gates PASS, Z3 vs. Python parity: `True`)
- **Biba Promotion Certificate SHA-256:** `e1033658ce3117c44cf9c76df13ecd8ac57df6d414a5162844bf84d957bafbdc` (`TaintLevel = 3` catalog -> `TaintLevel = 1` `core.quartermaster_dossiers`)
- **Sabotage Traps Caught:** `12/12` `JRN-0054` + PMEL failure modes refuted with minimal Z3 witnesses
- **Primary Estimated Subtotal (Unpurchased):** `30.85 USD` (`Fisher info / USD = 0.9238 bits/USD`)
- **Alternate Estimated Subtotal (Unpurchased):** `41.50 USD` (`Fisher info / USD = 0.6867 bits/USD`)

## 2. Pending `0.00 USD` Seeded Assets Deducted First (`SPARK-33D9C99C` & `#MG62781`)

| Asset ID | Spark Gate | SKU / Quote ID | Role | Incremental Spend |
| :--- | :--- | :--- | :--- | ---: |
| `SPARK-33D9C99C-IM72D-FLEX` | `SPARK-33D9C99C` | `32AK9232` | Infineon 5x IM72D128V01 6-pin 0.5mm flex mics + 1x included ZIF adapter (Newark eval sample) | `0.00 USD` |
| `SPARK-33D9C99C-PCBWAY-CARRIER` | `SPARK-33D9C99C` | `W1212523AS6C1` | PCBWay saved quote: 2-layer opto-isolated carrier (6.02mm galvanic moat) | `0.00 USD` |
| `SPARK-33D9C99C-PCBWAY-SPIDER` | `SPARK-33D9C99C` | `C-6C3W1212523A` | PCBWay saved quote: L=80.0mm watertight 4+1 tetrahedral acoustic spider with 16.0mm centroid emitter seat | `0.00 USD` |
| `INBOUND-MG62781-XREAL` | `SPARK-A9DCFC70` | `MG62781` | Inbound XREAL Aura + Beam Pro + Eye optical/VIO rig (PLAN-59 held QUARANTINED_EMPIRICAL) | `0.00 USD` |

## 3. Primary Repaired `HW-02D` Closure BOM (`1528-5613-ND` + `SC1632` Pico 2 + `USB Micro-B` + `MA40S4S`)

| Designator | Qty | MPN | DigiKey PN | Mouser PN | Package | Est. Unit | Role |
| :--- | ---: | :--- | :--- | :--- | :--- | ---: | :--- |
| `J_ZIF1..J_ZIF4` | `4` | `5613` | `1528-5613-ND` | `485-5613` | `PREMOUNTED_254MM_BREAKOUT` | `1.95 USD` | 4x Adafruit 5613 EYESPI pre-soldered 0.5mm 18-pin FPC-to-2.54mm DIP breakouts supporting pin-1 left-aligned 6-conductor 0.5mm FFC tabs (repaired from RES-V162-SKU-CATEGORY-CROSSWIRE; custom-solder alt: Molex 0527460671 + Chip Quik FPC050P010-ND) |
| `W_FFC1..W_FFC5` | `5` | `15166-0063` | `WM10164-ND` | `538-15166-0063` | `PRETERMINATED_FFC_RIBBON` | `1.12 USD` | 5x 150mm 6-conductor 0.5mm-pitch Type-A FFC extension ribbons (TAB_MALE <-> ZIF_SOCKET_FEMALE) |
| `U_RP2350` | `1` | `SC1632` | `2648-SC1632-ND` | `358-SC1632` | `DIP_254MM_HEADERED_MODULE` | `6.00 USD` | RP2350 3-lane PIO synchronous 5-mic PDM controller (SC1632 headered; SC1631 bare-pad alt) |
| `W_USB_MICROB` | `1` | `102-1043-BL-00100` | `1175-1692-ND` | `490-USB-MB-1M` | `PRETERMINATED_CABLE` | `3.25 USD` | Shielded USB-A to USB Micro-B data + 5V power cable matching SC1631/SC1632 Pico 2 |
| `LS_40KHZ` | `1` | `MA40S4S` | `490-10178-ND` | `81-MA40S4S` | `RADIAL_THT_16MM` | `4.15 USD` | Murata MA40S4S 16.0mm 40kHz open-aperture ultrasonic emitter (coaxial spider seat) |
| `U_TC4427` | `1` | `TC4427CPA` | `TC4427CPA-ND` | `579-TC4427CPA` | `DIP_8_THT` | `1.85 USD` | Microchip TC4427CPA DIP-8 dual 1.5A MOSFET bridge driver for 2400pF 40kHz piezo |
| `R_CLK1..R_CLK3` | `10` | `MFR-25FBF52-47R` | `47.0XBK-ND` | `603-MFR-25FBF52-47R` | `AXIAL_THT` | `0.10 USD` | 47-ohm 1% 1/4W THT series termination resistors for 3.072MHz synchronous PDM_CLK |
| `C_BP1..C_BP5` | `5` | `C315C104K5R5TA` | `399-9867-ND` | `80-C315C104K5R5TA` | `RADIAL_THT` | `0.24 USD` | 5x 100nF (0.1uF) 50V X7R 2.54mm radial ceramic local 3.3V VDD bypass capacitors |

## 4. Z3-Verified Alternate Option (`USB-C` RP2350 + `400ST160` Narrow-Beam Emitter)

Swap the MCU, USB cable, and coaxial 16.0 mm emitter as an atomic triple so Gate (b) gender closure stays satisfied:

- `U_RP2350_USBC` (`qty=1`): **`PIM724`** (DigiKey `1778-PIM724-ND`, Mouser `474-DEV-24870`, `14.50 USD`) — USB-C RP2350 alternate (Pimoroni Pico Plus 2 PIM724, 2.54mm headered)
- `W_USBC_DATA` (`qty=1`): **`CAB-14743`** (DigiKey `1568-1934-ND`, Mouser `474-CAB-14743`, `4.95 USD`) — Shielded USB-C to USB-C data cable matching USB-C RP2350 alternate (custodian-owned qty=0 option in HW-03/Master)
- `LS_40KHZ_ALT` (`qty=1`): **`400ST160`** (DigiKey `400ST160-ND`, Mouser `490-400ST160`, `4.60 USD`) — Prowave 400ST160 16.0mm 40kHz narrow-beam ultrasonic emitter alternate

## 5. `JRN-0054` + PMEL Eight-Gate Z3 Sabotage Rejection Log (`12/12` Caught)

| Sabotage Cart | Target Gate | Caught | Z3/Py Parity | Witness Count |
| :--- | :--- | :---: | :---: | ---: |
| `SABOTAGE-01-1V8-OVERDRIVE-AND-UNISOLATED-12V` | `RAIL_VOLTAGE_AND_GALVANIC_SAFETY` | `True` | `True` | `2` |
| `SABOTAGE-02-MISSING-ZIF-BREAKOUTS-AND-PITCH-MISMATCH` | `CONNECTOR_PITCH_PINCOUNT_AND_GENDER_CLOSURE` | `True` | `True` | `2` |
| `SABOTAGE-03-PICO2-SC1631-USB-C-CABLE-MISMATCH` | `CONNECTOR_PITCH_PINCOUNT_AND_GENDER_CLOSURE` | `True` | `True` | `1` |
| `SABOTAGE-04-BARE-SMD-ZIF-AND-LLGA-CUT-TAPE` | `ANTI_BARE_IC_BENCH_PACKAGING_GATE` | `True` | `True` | `2` |
| `SABOTAGE-05-UNBUFFERED-PIEZO-SUBNYQUIST-NO-CLK-TERM` | `SYNC_CHANNEL_AND_SIGNAL_INTEGRITY_CLOSURE` | `True` | `True` | `3` |
| `SABOTAGE-06-DUPLICATE-SEEDED-32AK9232-AND-SYNTHETIC-OOS` | `VERIFIED_SKU_STOCK_AND_SEEDING_PATIENCE_GATE` | `True` | `True` | `5` |
| `SABOTAGE-07-SKU-CATEGORY-CROSSWIRE-1528-4505-AND-4PIN-334` | `SKU_CATEGORY_AND_BACKORDER_ROUTING_GATE` | `True` | `True` | `2` |
| `SABOTAGE-08-UNROUTED-ZERO-STOCK-FIT1034-AND-DRI0058` | `SKU_CATEGORY_AND_BACKORDER_ROUTING_GATE` | `True` | `True` | `4` |
| `SABOTAGE-09-UNCLAMPED-50KHZ-SMPS-ULTRASONIC-HASH-BRICK` | `PSU_RIPPLE_CC_CLAMP_AND_THERMAL_DERATING_GATE` | `True` | `True` | `2` |
| `SABOTAGE-10-KELVIN-SHUNT-THERMAL-AND-MOTOR-OVERCURRENT` | `PSU_RIPPLE_CC_CLAMP_AND_THERMAL_DERATING_GATE` | `True` | `True` | `2` |
| `SABOTAGE-11-HIGHSPEED-480MBPS-XREAL-ON-12MBPS-USB-ISO` | `USB_ISOLATOR_SPEED_AND_CARRIER_OPTO_BANDWIDTH_GATE` | `True` | `True` | `2` |
| `SABOTAGE-12-SLOW-PC817-OPTO-ON-32KHZ-FOC-PWM` | `USB_ISOLATOR_SPEED_AND_CARRIER_OPTO_BANDWIDTH_GATE` | `True` | `True` | `1` |

## 6. Air-Gapped Multi-Distributor Cart Staging Payloads (`0.00 USD` Executed)

### 6.1 DigiKey BOM Manager CSV (`https://www.digikey.com/en/mylists/bom`)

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
```

### 6.2 Mouser Project BOM Pipe Import (`https://www.mouser.com/Bom/`)

```text
485-5613|4|J_ZIF1..J_ZIF4
538-15166-0063|5|W_FFC1..W_FFC5
358-SC1632|1|U_RP2350
490-USB-MB-1M|1|W_USB_MICROB
81-MA40S4S|1|LS_40KHZ
579-TC4427CPA|1|U_TC4427
603-MFR-25FBF52-47R|10|R_CLK1..R_CLK3
80-C315C104K5R5TA|5|C_BP1..C_BP5
```

### 6.3 Shopify Storefront Permalinks (`verified_live_variant == true` Gate)

- Unverified synthetic Shopify `variant_id` stubs purged (`unverified_synthetic_variants_purged = true`).

### 6.4 Local Playwright MCP Staging Recipe (`@playwright/mcp`)

- **Execution Mode:** `STAGING_ONLY_HALT_BEFORE_CHECKOUT` (`halt_at_cart_review = True`, `steps = 7`)
- **Allowlisted Hosts:** `api.digikey.com, api.mouser.com, shop.pimoroni.com, www.adafruit.com, www.dfrobot.com, www.digikey.com, www.mikroe.com, www.mouser.com, www.olimex.com, www.pcbway.com, www.seeedstudio.com, www.sparkfun.com`
- **Human Fiduciary Review:** Required prior to any checkout, payment entry, or shipping selection.
