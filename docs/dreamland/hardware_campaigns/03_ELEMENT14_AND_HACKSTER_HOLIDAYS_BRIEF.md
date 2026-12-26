# Campaign Briefs: element14 RoadTests & Hackster Holidays / Junk Drawer (`HW-02`, `HW-03`, `HW-05`)

- **Tier:** Tier A (`$0.00` out-of-pocket)
- **Privacy Note:** Ready-to-submit public project dossier; zero personal address, phone, SSN, or email PII.

---

## 1. element14 RoadTest Evaluation Plan (`HW-02` / `HW-05`)

**Proposed Review Title:** *Formal Safety & Spectral-Noise Audit of Multi-Sensor Telemetry & Isolated Actuator Hardware Under an Autonomous Physics Discovery Kernel*

### Objective & Test Methodology
Rather than subjective unboxing impressions, this RoadTest evaluates hardware kits using Project Dreamland's reproducible, deterministic test harness:

1. **Ingress Integrity (`DRP-HIL/1.0`):** Continuous CRC-16-CCITT framing over 10,000+ sensor frames (`6-DoF IMU`, acoustic FFT bins, barometric pressure, temperature, monotonic `clock_us`) measuring dropped/corrupted frames and jitter.
2. **Noise-Floor & Abstention Test:** Feed live quiescent desk-vibration and thermal-drift frames into `TemporalTrajectoryDiscoverer` at `TaintLevel = 3` and verify zero spurious conservation laws are promoted (`spurious_noise_laws_admitted == 0`).
3. **Isolation & Watchdog Safety Test:** Verify logic-to-motor galvanic barrier under PWM step loads, verify `< 100 ms` coast-to-zero deadman cutoff using logic capture, and verify `|omega_rad_s| <= omega_safe` overspeed trip.
4. **Published Reproducibility:** Release full raw datasets, CRC-verified logs, OpenSCAD fixtures, and Python/pytest notebooks publicly for the element14 community.

---

## 2. Hackster Holidays / Junk Drawer Entry (`HW-01` / `HW-03`)

- **Deadline:** **January 10, 2027**
- **Entry Concept:** *Autonomous Curiosity on a Scrap-Desk Pendulum*

### Build Story
Combine an Arduino UNO R4 WiFi (`HW-01`), a salvaged DC motor (`M1`), a printed rotary arm (`pendulum_reaction_wheel_mount.scad`), and an AS5600 magnetic angle sensor (`HW-02`) to demonstrate **active causal science** on a desktop:

- **Phase 1 — Passive Mirage:** Let the pendulum settle near equilibrium. Passive observations only see tiny oscillations and mistakenly assume a linear small-angle oscillator law.
- **Phase 2 — Curiosity Flash (`SURPRISE` / `T_ep`):** The UNO R4 WiFi `12x8` matrix pulses outward as the host computes a Fisher-information-maximizing torque pulse sequence within the safety envelope.
- **Phase 3 — Self-Determined Movement & Proof:** The controller applies safe bounded torque pulses, shatters the small-angle mirage, discovers the exact driven work-energy conservation law, cross-checks it with Z3 SMT, and promotes the theorem across Dreamland's Biba taint gate (`TaintLevel 3 -> 0`).
- **Phase 4 — Quiescent Rest:** Active braking brings the rotor back to rest and the LED matrix settles into a calm center breathing dot.
