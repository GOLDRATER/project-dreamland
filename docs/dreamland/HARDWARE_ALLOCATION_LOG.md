# Hardware Allocation & Seeding Log (`HW-LOG-001`)

- **Ledger ID:** `HW-LOG-001`
- **Repository:** `project-dreamland` (standalone v11.1.0, atop v11.0.0 `b97cf6fd6575`)
- **Last Verified (UTC):** `2026-12-26`
- **PII / Firewall Status:** Scrubbed — zero personal street addresses, postal codes, SSNs, telephone numbers, personal emails, cloud keys, or external corporate/grant identifiers.
- **Fiduciary Governance:** `human_fiduciary_signoff_required = true` | Unilateral Out-of-Pocket Spend = `$0.00`

---

## 1. Allocation Registry (`HW-00-SWEEP` & `HW-01`..`HW-05`)

| Asset ID | Subsystem Role | Target Hardware | Taint / Safety Boundary | Tier | Out-of-Pocket Cost | Status |
| :--- | :--- | :--- | :--- | :--- | ---: | :--- |
| `HW-00-SWEEP` | Recurring developer-seeding & sponsorship sweep | Open contests, RoadTests, PCB/3D sponsorships | Public read-only tracking | **Tier A** | `$0.00` | `ACTIVE_SWEEP` |
| `HW-01` | Embodied epistemic display & host bridge node | Arduino UNO R4 WiFi (Renesas RA4M1, 12x8 LED matrix, Qwiic I2C) | `DRP-HIL/1.0` CRC-16-CCITT host/MCU link | **Tier A** | `$0.00` | `READY_FOR_SEEDING_SUBMIT` |
| `HW-02` | Multi-sensor "Eyes & Ears" pod | 6-DoF IMU + acoustic FFT mic + barometric/thermal sensor (Qwiic I2C) | Strictly `TaintLevel = 3` (`sensory.raw.hw02.*`) | **Tier A** | `$0.00` | `READY_FOR_SEEDING_SUBMIT` |
| `HW-03` | First active causal-movement actuator rig | Opto-isolated dual-rail rotary pendulum / reaction wheel + AS5600 encoder + DRV8871 | `|u_pwm| <= 0.65`, `|omega_rad_s| <= 18.0`, `<= 100 ms` deadman watchdog | **Tier A** (PCB/frame sponsorship) / **Tier B** (motor spares) | `$0.00` (Tier A) | `ARTIFACTS_CHECKED_IN` |
| `HW-04` | Stereo-IMU burst capture standby (`PLAN-59`) | Dual-baseline global-shutter stereo + synchronized IMU | Tier V4 `QUARANTINED_EMPIRICAL` | **Tier B** | `$0.00` | `QUARANTINED_EMPIRICAL` |
| `HW-05` | Bench isolation, dual-rail PSU, & edge NPU kits | Isolated 12V/5V supplies, logic analyzer, spare motor drivers, NPU dev kits | Human allocation review gate | **Tier B** | `$0.00` (deferred) | `DEFERRED_REVIEW` |

---

## 2. Tier A — `$0.00` Out-of-Pocket Developer-Seeding & Open-Source Sponsorship Targets

| Campaign / Sponsor | Target Asset(s) | Key Deadline | Submission Artifact | Required Human Action |
| :--- | :--- | :--- | :--- | :--- |
| **Hackster / Renesas / Arduino — "Emotion in Motion"** (500-board UNO R4 WiFi seeding) | `HW-01`, `HW-02` | **January 10, 2027** | [`01_EMOTION_IN_MOTION_UNO_R4_BRIEF.md`](hardware_campaigns/01_EMOTION_IN_MOTION_UNO_R4_BRIEF.md) + `firmware/uno_r4_dreamland_node/uno_r4_dreamland_node.ino` | Review & submit application with shipping details kept strictly off-repo |
| **PCBWay Open-Source Hardware Sponsorship** (2-layer opto-isolated PCB + 3D-printed frame) | `HW-03` | Rolling (submit post-repo tag `v11.1.0`) | [`02_PCBWAY_SPONSORSHIP_AND_BOM.md`](hardware_campaigns/02_PCBWAY_SPONSORSHIP_AND_BOM.md) + `hardware/hw03_pendulum_rig/` | Attach public repo link & Gerber export after human bench review |
| **element14 RoadTests** (sensor, isolation, & microcontroller evaluation kits) | `HW-02`, `HW-05` | Rolling campaign windows | [`03_ELEMENT14_AND_HACKSTER_HOLIDAYS_BRIEF.md`](hardware_campaigns/03_ELEMENT14_AND_HACKSTER_HOLIDAYS_BRIEF.md) | Submit RoadTest proposal with published evaluation protocol |
| **Hackster Holidays / Junk Drawer** | `HW-01`, `HW-03` | **January 10, 2027** | [`03_ELEMENT14_AND_HACKSTER_HOLIDAYS_BRIEF.md`](hardware_campaigns/03_ELEMENT14_AND_HACKSTER_HOLIDAYS_BRIEF.md) | Submit open-source build log & firmware walkthrough |

---

## 3. Tier B — Unobtainable-by-AI Human Allocation Review Log

These items require manual fiduciary approval, physical receiving, or safety sign-off. Zero autonomous purchasing is permitted (`human_fiduciary_signoff_required = true`, `$0.00` idle spend).

| Review ID | Asset(s) | Item Description | Why Deferred / Human Gate | Current Authorization |
| :--- | :--- | :--- | :--- | :--- |
| `REV-HW03-BENCH` | `HW-03` | Bench DC gearmotor + diametric neodymium magnet + bearings + opto-coupler spares | Physical assembly & current-limit bench check before energizing motor rail | `PENDING_HUMAN_SIGNOFF` |
| `REV-HW04-PLAN59` | `HW-04` | `PLAN-59` dual-baseline stereo-IMU burst hardware | Submodular real-options patience holds acquisition in Tier V4 `QUARANTINED_EMPIRICAL` | `QUARANTINED_EMPIRICAL` |
| `REV-HW05-ISO` | `HW-05` | Current-limited dual-rail bench power supply (5V logic / 12V motor), TVS spares, & edge NPU kit | Manual fiduciary review; zero unilateral spend permitted | `DEFERRED_0USD` |

---

## 4. Safety & Verification Cross-References

- Protocol & watchdog safety hypervisor: `src/dreamland/embodied_io.py` (`DRP-HIL/1.0`, CRC-16-CCITT, `<= 100 ms` deadman cutoff)
- MCU firmware: `firmware/uno_r4_dreamland_node/uno_r4_dreamland_node.ino`
- Mechanical mount & isolation netlist: `hardware/hw03_pendulum_rig/`
- Consolidated v9.0–v11.1 research mirror: `docs/dreamland/NOTEBOOK_HW_AND_V11_MIRROR.md`
