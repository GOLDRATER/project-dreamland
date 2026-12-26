# Campaign Brief: Hackster / Renesas / Arduino — "Emotion in Motion" (`HW-01` / `HW-02`)

- **Campaign Target:** Hackster / Renesas / Arduino "Emotion in Motion" UNO R4 WiFi 500-Board Developer Seeding
- **Deadline:** **January 10, 2027**
- **Tier:** Tier A (`$0.00` out-of-pocket)
- **Associated Assets:** `HW-01` (Arduino UNO R4 WiFi, Renesas RA4M1), `HW-02` (Qwiic 6-DoF IMU + acoustic/baro/thermal pod)
- **Privacy Note:** Ready-to-submit open-source dossier with zero personal contact or shipping PII.

---

## Project Title

**Epistemic Lantern: Giving an Autonomous Physics Discovery Engine Eyes, Ears, and Emotional Telemetry on Arduino UNO R4 WiFi**

## Abstract

*Epistemic Lantern* turns the Arduino UNO R4 WiFi's onboard `12x8` LED matrix into the live emotional face of **Project Dreamland**, an open-source scientific discovery engine that proposes conjectures, proves conservation laws universally over `Q(x)` with Z3 SMT cross-checking, and tracks its own uncertainty across a 5-lobe 512-dimensional spectral memory.

Over the open **DRP-HIL/1.0** CRC-16-CCITT JSON-lines serial/WiFi protocol, the UNO R4 WiFi streams Qwiic 6-DoF IMU, acoustic FFT, and magnetic encoder telemetry (`TaintLevel = 3`) while rendering four live epistemic emotions directly on the `12x8` LED matrix:

1. **Curiosity (`T_ep` Pulse):** Expanding concentric ring proportional to epistemic temperature when passive observations leave an unidentifiable mirage.
2. **Five-Lobe Spectral Occupancy (`erank` Bars):** Real-time bar chart of Roy–Vetterli Shannon effective rank across Dreamland's 5 orthogonal cortical lobes (Discrete, Lie/Projective, Hamiltonian, Silicon/POMDP, Cross-Lobe).
3. **Surprise / Falsification Flash:** Crisp alternating diagonal alert whenever a candidate hypothesis is refuted by an exact counterexample witness.
4. **Quiescent Rest (Breathing Dot):** Calm center breathing dot when the active actuator rig returns to rest (`|omega_rad_s| <= 0.05`, `u_pwm == 0`).

## Why UNO R4 WiFi (Renesas RA4M1) Is Essential

- Native **12x8 LED Matrix** (`Arduino_LED_Matrix.h`) eliminates external display wiring for live epistemic feedback.
- Onboard **Qwiic I2C header** enables solderless `HW-02` IMU + AS5600 magnetic angle encoder readout.
- **32-bit Arm Cortex-M4 (48 MHz) + ESP32-S3 WiFi** executes exact bitwise CRC-16-CCITT framing, monotonic sequence validation, and a hardware-enforced **`<= 100 ms` deadman watchdog** that coasts motor torque to zero on host silence.

## Open-Source Deliverables Already Checked In

- Complete firmware: `firmware/uno_r4_dreamland_node/uno_r4_dreamland_node.ino`
- Host protocol & safety hypervisor: `src/dreamland/embodied_io.py`
- Active causal discovery benchmark: `ActivePhysicalExperimentController` breaking a small-angle pendulum mirage to discover driven work-energy conservation (`CONJ-AUTO-95`).
- Verified 2-tier pytest suite covering CRC-16-CCITT vectors, tamper rejection, watchdog cutoff, and active discovery.

## Build Timeline (Post-Seeding)

1. **Week 1:** Flash `uno_r4_dreamland_node.ino`, verify `DRP-HIL/1.0` CRC-16-CCITT loopback and 4 epistemic matrix animations.
2. **Week 2:** Attach Qwiic 6-DoF IMU + AS5600 encoder; log `TaintLevel = 3` streams into `Hw02SensoryIngestor`.
3. **Week 3:** Record live demo showing passive small-angle mirage flash → active torque pulse → verified work-energy conservation law → `QUIESCENT` breathing dot.
4. **Week 4:** Publish full open-source write-up, schematics, and reproducible dataset.
