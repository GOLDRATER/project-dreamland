# PCBWay Open-Source Hardware Sponsorship Dossier & BOM (`HW-03`)

- **Sponsor Target:** PCBWay Open-Source Hardware Sponsorship (2-layer opto-isolated PCB + SLA/FDM 3D-printed frame)
- **Tier:** Tier A (`$0.00` sponsorship target for PCB & structural print)
- **Associated Rig:** `hardware/hw03_pendulum_rig/`
- **Privacy Note:** Zero personal contact or shipping PII.

---

## 1. Open-Source Summary

The **`HW-03` Rotary Pendulum & Reaction-Wheel Active Rig** is an opto-isolated, watchdog-guarded desktop physics apparatus for autonomous causal law discovery. Instead of passively logging equilibrium noise, Project Dreamland synthesizes bounded Fisher-information-maximizing torque pulses, measures angle/velocity via a contactless AS5600 magnetic encoder, verifies physical conservation laws with exact rational arithmetic and Z3 SMT witnesses, and coasts safely to rest if host heartbeats lapse past `100 ms`.

## 2. PCB Fabrication Specification (2-Layer Opto-Isolated Carrier)

- **Board Dimensions:** `80 mm x 60 mm` (2-layer FR-4, `1.6 mm` thickness, `1 oz` copper, ENIG or HASL lead-free)
- **Isolation Barrier:** `>= 3.0 mm` milled air-gap/creepage slot separating **Domain A (`+5V_LOGIC` / `GND_LOGIC`)** from **Domain B (`+12V_MOTOR` / `GND_MOTOR`)**
- **Netlist Source:** `hardware/hw03_pendulum_rig/hw03_opto_isolated_dual_rail.net`
- **Silkscreen Labels:** Rail domain boundaries (`LOGIC DOMAIN` / `MOTOR DOMAIN`), polarity marks, `MAX 12V 2A`, `WATCHDOG 100ms`

## 3. 3D-Printed Structural Parts (`pendulum_reaction_wheel_mount.scad`)

| Part | Material | Layer Height / Infill | Purpose |
| :--- | :--- | :--- | :--- |
| Base Plate | PETG or PLA+ | `0.20 mm` / `35%` gyroid | Houses UNO R4 WiFi standoffs & motor upright |
| Motor Upright Flange | PETG | `0.20 mm` / `40%` gyroid | Rigid mount for DC gearmotor & bearing collar |
| AS5600 Encoder Bracket | PETG | `0.15 mm` / `30%` | Aligns IC coaxially at `1.5 mm` magnet air-gap |
| Pendulum Arm | PETG | `0.20 mm` / `40%` | Balanced rotary arm with counterweight holes |
| Reaction Flywheel | PETG | `0.20 mm` / `50%` | Rim-weighted rotor for angular-momentum tests |

## 4. Bill of Materials (BOM — Reference Designators Match Netlist)

| Ref | Qty | Part / Value | Domain | Function |
| :--- | ---: | :--- | :--- | :--- |
| `U1` | 1 | Arduino UNO R4 WiFi (RA4M1) | Logic | `DRP-HIL/1.0` MCU, 12x8 LED matrix, watchdog |
| `U2` | 1 | `6N137` High-Speed Optocoupler | Barrier | Opto-isolates PWM drive signal |
| `U3` | 1 | `PC817` Optocoupler | Barrier | Opto-isolates direction & enable control |
| `U4` | 1 | `DRV8871` Brushed DC Motor Driver | Motor | H-bridge with integrated current limiting |
| `U5` | 1 | `AS5600` 12-bit Magnetic Encoder | Logic | Contactless Qwiic angle readout (`0x36`) |
| `J1` | 1 | Qwiic 4-pin JST-SH Header | Logic | 3.3V I2C link to `HW-02` IMU + `AS5600` |
| `J2` | 1 | 2-pin Screw Terminal (`+12V_MOTOR`) | Motor | Isolated actuator power inlet |
| `F1` | 1 | `2.0A` Resettable Polyfuse (PTC) | Motor | Overcurrent protection on motor rail |
| `D1` | 1 | `SMBJ15A` TVS Diode | Motor | Inductive kick & transient clamping |
| `R1..R2` | 2 | `330 Ω` 0805 | Logic | Optocoupler LED current limiting |
| `R3` | 1 | `10 kΩ` 0805 (`R_WD_PULLDOWN`) | Motor | Fail-safe pull-down forcing coast-to-zero on reset |
| `C1` | 1 | `100 µF` 25V Electrolytic | Motor | Bulk decoupling near `DRV8871` VM pin |
| `C2..C3` | 2 | `100 nF` 0805 Ceramic | Both | High-frequency decoupling per domain |
| `M1` | 1 | 12V DC Motor w/ Diametric Magnet | Motor | Rotary pendulum / flywheel actuator |

## 5. Open-Source License & Attribution Plan

All CAD (`.scad`), netlist (`.net`), firmware (`.ino`), and Python host verification code are published openly in `project-dreamland` with full build photos, safety bench logs, and verification test outputs credited to the sponsor upon fabrication.
