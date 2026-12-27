# Hardware Allocation & Seeding Log (`HW-LOG-001`)

- **Ledger ID:** `HW-LOG-001`
- **Repository:** `project-dreamland` (standalone v16.1.0, atop v16.0.0 `3c579f69c6e0`)
- **Last Verified (UTC):** `2026-12-27`
- **PII / Firewall Status:** Scrubbed — zero personal street addresses, postal codes, SSNs, telephone numbers, personal emails, cloud keys, or external corporate/grant identifiers.
- **Fiduciary Governance:** `human_fiduciary_signoff_required = true` | `auto_checkout_permitted = false` | Unilateral Out-of-Pocket Spend = `$0.00`
- **Active Action Gate (`SPARK-33D9C99C`, `JRN-0576`):** **SUBMITTED — AWAITING FULFILLMENT** — All three 2026-12-27 `$0.00` hardware seeding & evaluation submissions completed (`26e7b8`, PCBWay quotes `W1212523AS6C1` / `C-6C2W1212523A` / `C-6C3W1212523A`, distributor evaluation SKU `32AK9232`). Sparks `SPARK-33D9C99C`, `SPARK-A9DCFC70`, and `SPARK-69284AA7` remain `OPEN` pending physical hardware arrival and USB/bench verification. Quartermaster v1.0 (`PLAN-75`) stages the Z3-verified `HW-02D` 5-mic closure cart strictly behind the zero-payment fiduciary air-gap (`docs/dreamland/quartermaster/HW02D_5MIC_CLOSURE_CART_DOSSIER.md`).

---

## 1. Allocation Registry (`HW-00-SWEEP`, `HW-01`..`HW-05`, `HW-02A`/`HW-02D`/`HW-03A`)

| Asset ID | Subsystem Role | Target Hardware | Taint / Safety Boundary | Tier | Out-of-Pocket Cost | Status |
| :--- | :--- | :--- | :--- | :--- | ---: | :--- |
| `HW-00-SWEEP` | Recurring developer-seeding & sponsorship sweep | Open contests, RoadTests, PCB/3D sponsorships | Public read-only tracking | **Tier A** | `$0.00` | `ACTIVE_SWEEP` |
| `HW-01` | Primary Embodied Optical-Inertial-Acoustic Bundle (USB 3.1 / ADB) | **XREAL Aura** (Android XR compute puck + X1S `70 deg` 6-DoF SLAM & perception + 4-mic array) + **XREAL Beam Pro** (`50.0 mm` dual-50 MP SBS stereo + `SensorManager` 6-axis IMU/mag) + **XREAL Eye** (Model `X7011` `12 MP f/2.25` `1600x1200@60fps` EIS) | Strictly `TaintLevel = 3` (`sensory.raw.xreal.{aura,beam_pro,eye}.*`); Linux `VID 0x3318` `udev` + `scripts/unbox_xreal_dock.sh`; `PLAN-59` kept `QUARANTINED_EMPIRICAL` until physical USB/ADB attachment | **Tier B** (Owned / Inbound Hardware) | `$0.00` (AI Spend) | `3PROFILE_DOCK_AND_UDEV_READY` |
| `HW-02A` / `HW-03A` | Embodied epistemic display & host MCU bridge node | Arduino UNO R4 WiFi (Renesas RA4M1, 12x8 LED matrix, Qwiic I2C) | `DRP-HIL/1.0` CRC-16-CCITT host/MCU link | **Tier A** | `$0.00` | `SUBMITTED_2026_12_27` (`26e7b8`) |
| `HW-02` | Multi-sensor "Eyes & Ears" pod | 6-DoF IMU + acoustic FFT mic + barometric/thermal sensor (Qwiic I2C) | Strictly `TaintLevel = 3` (`sensory.raw.hw02.*`) | **Tier A** | `$0.00` | `SUBMITTED_2026_12_27` (`26e7b8`) |
| `HW-02D` | `4 + 1` Centroid Tetrahedral Phase-Matched PDM Array + Active Chirp Transducer | Infineon `KIT_IM72D128V01_FLEX` / `KITIM72D128V01FLEXTOBO1` (`32AK9232`) 5-flex kit (`72 dB(A) SNR`, `128 dB SPL AOP`, `1.62–3.6V VDD`) + RP2350 3-lane `3.072 MHz` PIO PDM bridge + coaxial `25–40 kHz` chirp emitter + watertight STL spider | Strictly `TaintLevel = 3` (`sensory.raw.hw02d.*`); `0`-cycle lane skew; `hardware/stl/hw02d_tetra_4plus1_mic_spider.stl` (`364` tris, `0` open edges, `L=80.0 mm` + centroid `r_0=(0,0,0)`) | **Tier A** (sample eval / 3D print) + **Tier B** (`JRN-0054` Z3-staged `PLAN-75`) | `$0.00` (Executed) | `SUBMITTED_2026_12_27` (`C-6C3W1212523A`, `32AK9232`) |
| `HW-03` | First active causal-movement actuator rig | Opto-isolated dual-rail 2-layer `100x80 mm` PCBWay carrier (`6.02 mm` galvanic creepage moat, `'SPONSORED BY PCBWAY.COM'`, 6 `2P0X1` test points) + watertight rotary pendulum sled STL + AS5600 encoder + DRV8313/DRV8871 | `|u_pwm| <= 0.65`, `|omega_rad_s| <= 18.0`, `<= 100 ms` deadman watchdog; `hardware/gerbers/dreamland_drp_hil_carrier_revA_gerbers.zip` + `hardware/stl/hw03_pendulum_sled.stl` (`1,000` tris, `0` open edges) | **Tier A** (PCB/frame sponsorship) / **Tier B** (motor spares) | `$0.00` (Tier A) | `SUBMITTED_2026_12_27` (`W1212523AS6C1`, `C-6C2W1212523A`) |
| `HW-04` | Stereo-IMU burst capture standby (`PLAN-59`) | Dual-baseline global-shutter stereo + synchronized IMU (`HW-01` physical USB gate) | Tier V4 `QUARANTINED_EMPIRICAL` (`physical_xreal_usb_attached == false`) | **Tier B** | `$0.00` | `QUARANTINED_EMPIRICAL` |
| `HW-05` | Bench isolation, dual-rail PSU, & edge NPU kits | Isolated 12V/5V supplies, logic analyzer, spare motor drivers, NPU dev kits | Human allocation review gate | **Tier B** | `$0.00` (deferred) | `DEFERRED_REVIEW` |

---

## 2. Tier A — `$0.00` Out-of-Pocket Developer-Seeding & Open-Source Sponsorship Targets

| Campaign / Sponsor | Target Asset(s) | Key Deadline | Submission Artifact / Public Reference | Status (`JRN-0576`, `2026-12-27`) |
| :--- | :--- | :--- | :--- | :--- |
| **Hackster / Renesas / Arduino — "Emotion in Motion"** (500-board UNO R4 WiFi seeding) | `HW-02A`, `HW-03A`, `HW-02` | **January 10, 2027** | [`01_EMOTION_IN_MOTION_UNO_R4_BRIEF.md`](hardware_campaigns/01_EMOTION_IN_MOTION_UNO_R4_BRIEF.md) + `firmware/uno_r4_dreamland_node/uno_r4_dreamland_node.ino` + public Hackster project slug `26e7b8` | `SUBMITTED_AWAITING_FULFILLMENT` (`$0.00`, `SPARK-33D9C99C`) |
| **PCBWay Open-Source Hardware Sponsorship** (5x 2-layer opto-isolated carrier PCBs + 3D-printed pendulum & `4 + 1` acoustic spider frames) | `HW-03`, `HW-02D` | Rolling (`v15.1.0` Gerbers & STLs) | [`02_PCBWAY_SPONSORSHIP_AND_BOM.md`](hardware_campaigns/02_PCBWAY_SPONSORSHIP_AND_BOM.md) + quotes **`W1212523AS6C1`** (5x Rev A PCBs), **`C-6C2W1212523A`** (`hw03_pendulum_sled.stl`), **`C-6C3W1212523A`** (`hw02d_tetra_4plus1_mic_spider.stl`) | `SUBMITTED_AWAITING_FULFILLMENT` (`$0.00`, `SPARK-33D9C99C`) |
| **Distributor Sensor FAE Evaluation & Infineon Sample Request** (`KIT_IM72D128V01_FLEX` 5-flex PDM array) | `HW-02D` | Rolling evaluation window | [`04_ELEMENT14_INFINEON_TETRA_ACOUSTIC_ROADTEST.md`](hardware_campaigns/04_ELEMENT14_INFINEON_TETRA_ACOUSTIC_ROADTEST.md) + distributor evaluation SKU **`32AK9232`** | `SUBMITTED_AWAITING_FULFILLMENT` (`$0.00`, `SPARK-33D9C99C`) |
| **element14 RoadTests** (sensor, isolation, & microcontroller evaluation kits) | `HW-02`, `HW-05` | Rolling campaign windows | [`03_ELEMENT14_AND_HACKSTER_HOLIDAYS_BRIEF.md`](hardware_campaigns/03_ELEMENT14_AND_HACKSTER_HOLIDAYS_BRIEF.md) | Watch active campaign windows |
| **Hackster Holidays / Junk Drawer** | `HW-02A`, `HW-03` | **January 10, 2027** | [`03_ELEMENT14_AND_HACKSTER_HOLIDAYS_BRIEF.md`](hardware_campaigns/03_ELEMENT14_AND_HACKSTER_HOLIDAYS_BRIEF.md) | Ready for supplemental build log |

---

## 3. Tier B — Unobtainable-by-AI Human Allocation Review Log

These items require manual fiduciary approval, physical receiving, or physical USB docking. Zero autonomous purchasing is permitted (`human_fiduciary_signoff_required = true`, `auto_checkout_permitted = false`, `$0.00` executed spend).

| Review ID | Asset(s) | Item Description | Why Deferred / Human Gate | Current Authorization |
| :--- | :--- | :--- | :--- | :--- |
| `REV-HW01-XREAL-USB` | `HW-01` | Physical USB 3.1 / ADB cable docking of XREAL Aura + Beam Pro (`50 mm` SBS) + Eye (`X7011`) | Awaiting physical USB attachment (`physical_xreal_usb_attached == false`, `SPARK-A9DCFC70` OPEN); run `scripts/unbox_xreal_dock.sh` on arrival | `QUARANTINED_EMPIRICAL` |
| `REV-HW02D-JRN0054` | `HW-02D` | `JRN-0054` Z3-certified 5-mic closure cart (`PLAN-75`): `4x` pre-mounted `6-pin` `0.5 mm` ZIF-to-`2.54 mm` DIP breakouts, `5x` `150 mm` `6-pin` `0.5 mm` FFC ribbons, `1x` Pico 2 (`SC1632`/`SC1631`) + `USB Micro-B` cable (or `USB-C` RP2350 alt), `1x` `MA40S4S` (`400ST160` alt), `1x` DIP-8 `TC4427CPA`, `47-ohm` `PDM_CLK` resistors, `5x` `100 nF` bypass caps — [`HW02D_5MIC_CLOSURE_CART_DOSSIER.md`](quartermaster/HW02D_5MIC_CLOSURE_CART_DOSSIER.md) | Air-gapped DigiKey/Mouser/Shopify + `@playwright/mcp` staging dossier ready; zero checkout executed (`0.00 USD`); awaiting manual human fiduciary sign-off | `Z3_STAGED_PENDING_HUMAN_SIGNOFF` |
| `REV-HW03-BENCH` | `HW-03` | Bench DC gearmotor + diametric neodymium magnet + bearings + opto-coupler spares | Physical assembly & current-limit bench check before energizing motor rail | `PENDING_HUMAN_SIGNOFF` |
| `REV-HW04-PLAN59` | `HW-04` | `PLAN-59` dual-baseline stereo-IMU burst hardware | Submodular real-options patience holds acquisition in Tier V4 `QUARANTINED_EMPIRICAL` | `QUARANTINED_EMPIRICAL` |
| `REV-HW05-ISO` | `HW-05` | Current-limited dual-rail bench power supply (5V logic / 12V motor), TVS spares, & edge NPU kit | Manual fiduciary review; zero unilateral spend permitted | `DEFERRED_0USD` |

---

## 4. Safety & Verification Cross-References

- Quartermaster v1.0 Z3 `JRN-0054` Hardware Closure Gate & Air-Gapped Multi-Distributor Cart Staging (`PLAN-75`, `0.00 USD` executed spend): `src/dreamland/quartermaster.py` (`dreamland quartermaster`, `docs/dreamland/quartermaster/HW02D_5MIC_CLOSURE_CART_DOSSIER.md`, `docs/dreamland/quartermaster/hw02d_5mic_closure_cart.json`)
- Bounded `DRP-HIL/1.0` full-bench digital-twin rehearsal & cross-organ theorems: `src/dreamland/hil_digital_twin_v160.py` (`dreamland hil-rehearsal`, `CONJ-AUTO-113..115`, `MOP_87..89`, `TW_1` auto-quiescent `<= 4` epochs)
- Anti-runaway outbound dispatcher circuit breakers (`--wo-timeout-seconds 1800`, `--max-consecutive-failures 1`, `self_requeue_work_orders_published == 0`): `src/dreamland/agy_dispatcher.py`, `scripts/install_agy_dispatcher_systemd.sh`
- Deterministic PCBWay RS-274X Gerber/Excellon compiler, galvanic creepage DRC & watertight STL compiler: `src/dreamland/fab_compiler_drc.py` (`dreamland fab-drc`, `hardware/gerbers/dreamland_drp_hil_carrier_revA_gerbers.zip`, `hardware/stl/{hw03_pendulum_sled,hw02d_tetra_4plus1_mic_spider}.stl`, `CONJ-AUTO-111..112`)
- Three-profile XREAL Aura + Beam Pro + Eye USB 3.1 / ADB docking harness & Linux `VID 0x3318` unboxing kit: `src/dreamland/xreal_aura_dock.py` (`dreamland dock-xreal`), `hardware/udev/51-xreal-dreamland.rules`, `scripts/unbox_xreal_dock.sh`
- Autonomous Pre-Embodiment Daydream & Endogenous Linux Host Experience Engine: `src/dreamland/daydream_engine.py` (`dreamland daydream`, `CONJ-AUTO-108..110`, `TW_1` homeostatic halt)
- Protocol & watchdog safety hypervisor: `src/dreamland/embodied_io.py` (`DRP-HIL/1.0`, CRC-16-CCITT, `<= 100 ms` deadman cutoff)
- `4 + 1` centroid tetrahedral acoustic engine: `src/dreamland/acoustic_3d_simplex.py` (`sensory.raw.hw02d.*`, `CONJ-AUTO-96+`)
- Surprise-gated edge wake daemon & cross-organ hunter: `src/dreamland/edge_wake_daemon.py`, `src/dreamland/multimodal_discrepancy.py` (`$0.00` idle cloud spend, `CONJ-AUTO-105..107`)
- MCU firmware: `firmware/uno_r4_dreamland_node/uno_r4_dreamland_node.ino` (`HW-02A`/`HW-03`) & `firmware/rp2350_tetra_pdm_bridge/` (`HW-02D` RP2350 3-lane `3.072 MHz` PIO PDM + `25–40 kHz` FM-chirp DSP)
- Complete v9.0–v16.1 archival omnibus (`JRN-0459..HEAD`, `CONJ-AUTO-86..115`, `PLAN-75`): `docs/dreamland/NOTEBOOK_V9_TO_V160_OMNIBUS.md` (alongside `docs/dreamland/NOTEBOOK_V9_TO_V151_OMNIBUS.md` & `docs/dreamland/NOTEBOOK_HW_AND_V11_MIRROR.md`)
