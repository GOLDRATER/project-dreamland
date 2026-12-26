# element14 RoadTest Open Call & Infineon Sample Evaluation Dossier (`HW-02D`)

- **Asset ID:** `HW-02D` — `4 + 1` Centroid Tetrahedral Phase-Matched PDM Array + Active Chirp Transducer
- **Primary Evaluation Kit:** Infineon **`KIT_IM72D128V01_FLEX`** (orderable part **`KITIM72D128V01FLEXTOBO1`**, 5 phase-matched flex MEMS microphones)
- **Key Sensor Specs:** `72 dB(A) SNR`, `128 dB SPL AOP`, `1.62–3.6 V VDD`, digital PDM output on 6-pin `0.5 mm` flex tails
- **Target Program:** **Tier A (`$0.00` out-of-pocket)** — element14 RoadTest Open Call (`<= $175`) & Infineon sample evaluation; 3D-printed spider mount via PCBWay Open-Source Hardware Sponsorship
- **Privacy & Firewall Note:** Ready-to-submit public technical dossier. Zero personal street addresses, postal codes, SSNs, telephone numbers, emails, secrets, or external corporate/grant tokens.

---

## 1. Proposal Title & Executive Summary

**Title:** *Formal Verification of a `4 + 1` Centroid Tetrahedral PDM Acoustic Array for 3D Wavefront Disambiguation and Active Chirp Echolocation*

Standard stereo microphone pairs suffer from a **1D cone of confusion**, and 2D planar arrays suffer from a **mirror-flip ambiguity** across the array plane (`+z` vs `-z`). Placing **4 outer phase-matched IM72D128V01 flex microphones** at alternating corners of a cube centered at the origin and **1 centroid reference microphone + coaxial `25–40 kHz` chirp emitter** at `r_0 = (0, 0, 0)` turns nonlinear 3D Time-of-Arrival (ToA) trilateration into an **exact Hadamard-linear system** with an algebraic **echo-rejection curvature parity law** that cancels cross-terms identically:

- Outer vertices (`edge_len_L = 80.0 mm`, `a = L / sqrt(8) = 28.284 mm`):
  - `r_1 = (+a, +a, +a)`
  - `r_2 = (+a, -a, -a)`
  - `r_3 = (-a, +a, -a)`
  - `r_4 = (-a, -a, +a)`
- Centroid reference & coaxial active chirp emitter: `r_0 = (0, 0, 0)`
- Zero-centroid invariant: `r_1 + r_2 + r_3 + r_4 = (0, 0, 0)`
- Dot-product cancellation law: `sum_{i=1..4} (||s - r_i||^2 - ||s||^2) = 4 * 3 * a^2 = 12 * a^2`

Project Dreamland's software stack (`src/dreamland/acoustic_3d_simplex.py`) already proves these laws symbolically over `Q(sx, sy, sz, a)` with Z3 SMT cross-checks (`CONJ-AUTO-96+`), and this RoadTest bridges the verified math to physical phase-matched Infineon silicon.

---

## 2. `JRN-0054` Connector-Closure & Companion BOM (Tier B Human Review)

The `KIT_IM72D128V01_FLEX` kit supplies 5 phase-matched flex MEMS microphones plus 1 evaluation adapter board. Capturing all **5 channels synchronously** across the `80 mm` tetrahedral spider requires the following companion items logged under `REV-HW02D-JRN0054`:

| Qty | Component | Specification / Role | Tier |
| :---: | :--- | :--- | :--- |
| 1 | Infineon `KIT_IM72D128V01_FLEX` (`KITIM72D128V01FLEXTOBO1`) | 5x phase-matched IM72D128V01 flex PDM microphones (`72 dB(A) SNR`, `128 dB SPL AOP`, `1.62–3.6 V VDD`) | Tier A (RoadTest `<= $175` / sample) |
| 4 | 6-pin `0.5 mm` pitch FFC/FPC ZIF breakout boards | Break out the 4 outer flex tails cleanly onto rigid headers (`JRN-0054` closure) | Tier B (`REV-HW02D-JRN0054`) |
| 5 | `15 cm` 6-pin `0.5 mm` pitch FFC ribbons | Low-mass routed interconnects along spider strut channels to hub PCB | Tier B (`REV-HW02D-JRN0054`) |
| 1 | Synchronous 3-lane RP2350 PIO PDM bridge | Shared bit-clock + 3 stereo/mono PDM data lanes (Ch 1–2, Ch 3–4, Ch 0 ref) for sub-microsecond inter-channel lock | Tier B (`REV-HW02D-JRN0054`) |
| 1 | Coaxial `25–40 kHz` piezo / ultrasonic chirp emitter | Active `t_0` pulse emitter seated at centroid `r_0 = (0, 0, 0)` for spherical range closure | Tier B (`REV-HW02D-JRN0054`) |
| 1 | `tetra_4plus1_mic_spider.scad` 3D print | PETG / SLA open low-diffraction spider frame (`L = 80 mm`, `M3` & `1/4-20` tripod boss) | Tier A (PCBWay 3D-print sponsorship) |

---

## 3. Four-Phase Formal Evaluation Protocol

1. **Phase 1 — Ingress Integrity & Taint Isolation (`sensory.raw.hw02d.*`):**
   Stream 5-channel `HW02D_TETRA_OBS` frames over `DRP-HIL/1.0` (CRC-16-CCITT) with monotonic `seq`, `clock_us`, `t0_chirp_us`, and `toa_us[0..4]` strictly into `TaintLevel = 3`. Measure inter-channel PDM phase skew, dropped frames, and SNR floor across `1.8 V` and `3.3 V` VDD rails.
2. **Phase 2 — Geometric Illusion Refutation Benchmarks:**
   Sweep an acoustic source around a circle in the `yz` plane (constant 1D stereo TDOA) and across `±z` mirror positions (constant 2D planar TDOA) to verify empirical match against Dreamland's Vol II Z3 refutations (`RES-V112-MIRAGE-1D-STEREO-CONE-OF-CONFUSION` and `RES-V112-MIRAGE-2D-PLANAR-MIRROR-FLIP`).
3. **Phase 3 — Active Chirp 3D Echolocation & Curvature Parity:**
   Fire bounded `25–40 kHz` chirps from `r_0 = (0, 0, 0)`, solve `(sx, sy, sz)` via the Hadamard linear inverse, and measure empirical residuals against the zero-sum plane-wave echo-rejection parity law and spherical closure identity (`CONJ-AUTO-96+`).
4. **Phase 4 — Reverberant & Impulse Noise Abstention:**
   Test in reflective hard-wall rooms and with synthetic impulse glitches, verifying the engine flags multipath frames via curvature parity residual and abstains on incompressible noise (`spurious_noise_laws_admitted == 0`).

---

## 4. Open-Source Deliverables Published for Community

- Parametric OpenSCAD CAD: `hardware/hw02d_tetra_acoustic_array/tetra_4plus1_mic_spider.scad`
- Geometry, BOM & RP2350 wiring guide: `hardware/hw02d_tetra_acoustic_array/README.md`
- Cycle-accurate RP2350 3-lane `3.072 MHz` PIO PDM + `25–40 kHz` FM-chirp DSP firmware: `firmware/rp2350_tetra_pdm_bridge/` (`tetra_pdm_3lane.pio`, `tetra_cic_chirp_dsp.h`, `rp2350_tetra_pdm_bridge.cpp`, `CMakeLists.txt`)
- Exact proof kernel, Taint-3 ingestor & observatory: `src/dreamland/acoustic_3d_simplex.py`
- Public CRC-verified datasets, latency histograms, and reproducible pytest suite (`tests/test_acoustic_3d_simplex.py`, `tests/test_multimodal_wake_and_rp2350_v140.py`).
