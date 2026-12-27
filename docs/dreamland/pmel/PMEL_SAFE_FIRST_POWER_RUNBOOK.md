# Project Dreamland v16.3.0 — PMEL (`2P0X1`) Safe First-Power & Pre-Energization Runbook

- **Formal Verification:** `z3_first_power_interlock_verified=True`, `z3_python_parity_100pct=True`, `first_power_hazards_caught=8/8`
- **Metrology Guardband Link:** `iso_gum_uncertainty_engine_verified=True`, `asme_guardband_abstention_verified=True`
- **Scope:** `W1212523AS6C1` ESD mat, `KA3005D` linear bench PSU, `Olimex USB-ISO` (`ADuM4160`), `Adafruit 5613` 18-pin `0.5 mm` FFC breakout, `HW-02D` (`RP2350`), `HW-03` (`UNO R4 WiFi` + `DRI0058` `DRV8313` + `FIT1034` + `MSR1-0R1F1`), and `0x3318` XREAL `#MG62781`.

## 1. Canonical Z3-Certified `2P0X1` Energization Sequence (`SAT`)

| Step | Gate | Action & Mandatory Pass Criterion |
| ---: | :--- | :--- |
| `1` | `G1` | Ground `W1212523AS6C1` ESD mat + wrist strap. With all power disconnected, DMM-probe the `6.02 mm` galvanic isolation moat between `5 V` logic GND and `12 V` motor GND: require `R_iso >= 10 MOhm` (pass benchmark `>= 250 MOhm`). |
| `2` | `G2` | With `KA3005D` output **OFF** and `DRI0058`/`FIT1034` leads **physically disconnected**, power on `KA3005D`, preset `CV = 12.00 V +/- 0.05 V` (`11950..12050 mV`) and `CC = 0.65 A` (`<= 1.20 A` ceiling), verify on DMM, then switch output **OFF**. |
| `3` | `G6/G7` | Under magnification, verify each `6-pin` `0.5 mm` PDM mic FFC in the `18-pin` `Adafruit 5613` socket is **Pin-1 left-justified (`pins 1..6`)** with **Type-A contacts facing down** (never pins `13..18`, never inverted). |
| `4` | `G4` | Connect `HW-03` `UNO R4 WiFi` USB **strictly through `Olimex USB-ISO` (`ADuM4160`)**; verify `3.3 V` / `5 V` logic rail bring-up on `HW-02D` (`RP2350`) and `HW-03` (`UNO R4`) with `12 V` bus still OFF. |
| `5` | `G5` | Establish `DRP-HIL/1.0` `CRC-16-CCITT` serial telemetry and confirm deadman watchdog heartbeat locks at `<= 100 ms` (`50 ms` nominal) with `DRV8313` `EN = LOW`. |
| `6` | `G1/G2` | Attach `KA3005D` leads to `HW-03` `12 V` bus, verify `MSR1-0R1F1` 4-wire Kelvin sense leads are landed (`P_shunt = 0.144 W <= 0.50 W`), and toggle `KA3005D` output **ON** while watching idle current `< 50 mA`. |
| `7` | `G5` | Only after Steps `1..6` pass, command `DRV8313` motor `EN = HIGH` under `u_max_pwm <= 0.65` and `omega_safe <= 18.0 rad/s`. |
| `8` | `G3/G8` | Attach `0x3318` XREAL directly to native host USB 3.1 Gen 1 (`>= 480 Mbps`, bypassing `12 Mbps` `ADuM4160`) and enforce ASME B89.7.3.1 guardband (`GUARDBAND_INDETERMINATE_RESCAN` whenever `|y - tau| < U_95`). |

## 2. Formally Blocked Bring-Up Hazards (`8/8` Z3 `UNSAT` + Counterexample Witnesses)

| Hazard ID | Blocked Gate | Z3 Status | Parity | Failure Mechanism |
| :--- | :--- | :---: | :---: | :--- |
| `HAZARD-01-UNVERIFIED-GALVANIC-MOAT` | `G1_ESD_AND_GALVANIC_MOAT_GE_10MOHM` | `UNSAT` | `True` | Galvanic isolation moat below 10 MOhm (2 MOhm conductive bridge) prior to 12 V energization |
| `HAZARD-02-LOAD-CONNECTED-KA3005D-PRESET` | `G2_KA3005D_OPEN_LOAD_CV_CC_PRESET` | `UNSAT` | `True` | DRI0058/FIT1034 load attached while presetting KA3005D CV/CC with over-limit 2.50 A CC |
| `HAZARD-03-XREAL-480MBPS-ON-12MBPS-ADUM4160` | `G3_XREAL_0X3318_BYPASSES_12MBPS_ADUM4160` | `UNSAT` | `True` | 480 Mbps 0x3318 XREAL routed through 12 Mbps Full-Speed ADuM4160 USB isolator |
| `HAZARD-04-UNISOLATED-12V-MOTOR-USB` | `G4_UNO_R4_12V_MOTOR_USB_ISOLATED_BY_ADUM4160` | `UNSAT` | `True` | 12 V motor-coupled UNO R4 WiFi connected directly to host USB without ADuM4160 isolation |
| `HAZARD-05-MOTOR-EN-BEFORE-CRC16-WATCHDOG` | `G5_DRV8313_EN_AFTER_CRC16_100MS_WATCHDOG_LOCK` | `UNSAT` | `True` | DRV8313 motor EN asserted before <= 100 ms DRP-HIL/1.0 CRC-16-CCITT deadman watchdog lock |
| `HAZARD-06-FFC-RIGHT-JUSTIFIED-PINS-13-18` | `G6_ADAFRUIT_5613_6PIN_LEFT_JUSTIFIED_PINS_1_6` | `UNSAT` | `True` | 6-pin 0.5 mm PDM mic FFC right-justified in pins 13..18 of 18-pin Adafruit 5613 breakout |
| `HAZARD-07-FFC-INVERTED-CONTACTS` | `G7_ADAFRUIT_5613_TYPE_A_CONTACTS_NOT_INVERTED` | `UNSAT` | `True` | 6-pin 0.5 mm Type-A FFC inserted with contacts inverted in Adafruit 5613 before 3.3 V power |
| `HAZARD-08-UNGUARDED-STATUTORY-VERDICT-INSIDE-U95` | `G8_ASME_GUARDBAND_ABSTENTION_WHEN_MARGIN_LT_U95` | `UNSAT` | `True` | Statutory COMPLIANT_PASS emitted inside ASME guardband |y - tau| = 180 mm < U_95 = 320 mm |
