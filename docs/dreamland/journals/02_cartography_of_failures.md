# Volume II — Cartography of Failures

> Seductive illusions, exact counterexample post-mortems, and error-residual sequences mined for hidden structure.

**Volume ID:** `VOL-II_FAILURES` · **Entries:** `200` · **Merkle Head:** `2a3ed27f5db064fa`

---

### `JRN-0003` — Pentagonal Prefix Mirage vs. Pyramidal Odd Sum

- **Cycle:** `CYCLE-V1.0-121eb0f4` | **Volume:** `VOL-II_FAILURES` | **Seq:** `3`
- **Valid Time:** `2026-12-25T08:29:22Z` | **Tx Time:** `2026-12-25T08:29:22Z`
- **Merkle Link:** `d10cfbbab898` → `5c9fd3038f6e`
- **Metadata:** `{"commit_sha":"121eb0f4","counterexample_n":3,"error_preview":[0,0,0,2,8,20,40],"failed_expr":"(n * (3 * n - 1)) // 2","failure_id":"FAIL-V1-PENTAGONAL","true_expr":"(n * (n + 1) * (2 * n + 1)) // 6"}`

From just three waking anchors `{0: 0, 1: 1, 2: 5}`, Newton interpolation produced the seductive pentagonal expression `(n * (3 * n - 1)) // 2`. It fell on the very next probe (`n = 3`: predicted `12`, oracle `14`). Looking back, the gap `e(n) = y_true(n) - y_failed(n)` begins `[0, 0, 0, 2, 8, 20, 40]` — too structured to dismiss as a dead tabu digest.

---

### `JRN-0004` — Euler's Forty-Step Prime Illusion

- **Cycle:** `CYCLE-V1.0-121eb0f4` | **Volume:** `VOL-II_FAILURES` | **Seq:** `4`
- **Valid Time:** `2026-12-25T08:29:22Z` | **Tx Time:** `2026-12-25T08:29:22Z`
- **Merkle Link:** `5c9fd3038f6e` → `6e13f0a427cc`
- **Metadata:** `{"commit_sha":"121eb0f4","composite_value":1681,"counterexample_n":40,"failure_id":"FAIL-V1-EULER-40"}`

All twenty waking anchors `n = 0..19` returned `1` for primality of `n^2 + n + 41`, tempting the proposer into emitting the constant law `1`. The Clean-Room Falsifier shattered that illusion at `n = 40`, where `40^2 + 40 + 41 = 1681 = 41^2`. Empirical streaks are never universal proofs.

---

### `JRN-0010` — Refuted Naive Residual Shift k=1

- **Cycle:** `CYCLE-V2.1-CHRONICLES` | **Volume:** `VOL-II_FAILURES` | **Seq:** `10`
- **Valid Time:** `2026-12-25T09:10:07Z` | **Tx Time:** `2026-12-25T09:10:07Z`
- **Merkle Link:** `6b1e52be0cfd` → `8d680c987816`
- **Metadata:** `{"counterexample_n":2,"mined_from_entry_id":"JRN-0003","sha256":"a560bc1a5742a93d427b01237e8d41eb1afa8c7c30213f4a43c2eb489cab5c38","shift_k":1}`

Testing `C_pyr(n) - C_pent(n) == 2 * C_tet(n - 1)` against the Clean-Room Falsifier failed at `n = 2`. Logged as canonical SHA-256 tabu digest `a560bc1a5742` before advancing to the true zero-prefix shift.

---

### `JRN-0020` — Refuted Naive 4D Unit-Weight Analogy

- **Cycle:** `CYCLE-V2.2-SELF-HORIZON` | **Volume:** `VOL-II_FAILURES` | **Seq:** `20`
- **Valid Time:** `2026-12-25T09:33:20Z` | **Tx Time:** `2026-12-25T09:33:20Z`
- **Merkle Link:** `45b0ad4ea406` → `3b6684fed09e`
- **Metadata:** `{"candidate_expr":"C_pent4(n) + C_pent4(n - 1) == C_cube_sum(n)","counterexample_n":2,"dimension":4,"lhs_value":6,"rhs_value":9,"sha256":"3ea56b1301c77dc27888dbaf31c2567d15ecd90cb8ab799a778005c552052025","weights":[1,1]}`

Testing `C_pent4(n) + C_pent4(n - 1) == C_cube_sum(n)` (naive weight vector `[1, 1]`) against the Clean-Room Falsifier failed at `n = 2` (`6 != 9`). Logged canonical SHA-256 tabu digest `3ea56b1301c7` before invoking the exact rational basis solver.

---

### `JRN-0030` — Refuted Under-Width 5D Support k=1

- **Cycle:** `CYCLE-V2.3-INTEROCEPTION` | **Volume:** `VOL-II_FAILURES` | **Seq:** `30`
- **Valid Time:** `2026-12-25T09:55:40Z` | **Tx Time:** `2026-12-25T09:55:40Z`
- **Merkle Link:** `ee4b2597eb22` → `fc46cc9cb44a`
- **Metadata:** `{"candidate_expr":"C_hex5(n) + 11 * C_hex5(n - 1) == C_quartic_sum(n)","counterexample_n":3,"dimension":5,"lhs_value":87,"rhs_value":98,"sha256":"56dc97a29c7a86eb115b7cc410395b079e6180f3066da259f5f364986518f0e5","support_max_shift":1,"weights":[1,11]}`

Testing `C_hex5(n) + 11 * C_hex5(n - 1) == C_quartic_sum(n)` (weights `[1, 11]`) against the Clean-Room Falsifier failed at `n = 3` (`87 != 98`). Logged canonical SHA-256 tabu digest `56dc97a29c7a` before widening simplex basis support.

---

### `JRN-0031` — Refuted Under-Width 5D Support k=2

- **Cycle:** `CYCLE-V2.3-INTEROCEPTION` | **Volume:** `VOL-II_FAILURES` | **Seq:** `31`
- **Valid Time:** `2026-12-25T09:55:40Z` | **Tx Time:** `2026-12-25T09:55:40Z`
- **Merkle Link:** `fc46cc9cb44a` → `0caa1803ce46`
- **Metadata:** `{"candidate_expr":"C_hex5(n) + 11 * C_hex5(n - 1) + 11 * C_hex5(n - 2) == C_quartic_sum(n)","counterexample_n":4,"dimension":5,"lhs_value":353,"rhs_value":354,"sha256":"191d13aebe65e58356e8348cb6e7e386a126dee4f399bec9fac20d81066798aa","support_max_shift":2,"weights":[1,11,11]}`

Testing `C_hex5(n) + 11 * C_hex5(n - 1) + 11 * C_hex5(n - 2) == C_quartic_sum(n)` (weights `[1, 11, 11]`) against the Clean-Room Falsifier failed at `n = 4` (`353 != 354`). Logged canonical SHA-256 tabu digest `191d13aebe65` before widening simplex basis support.

---

### `JRN-0034` — Refuted Under-Width 6D Support k=1

- **Cycle:** `CYCLE-V2.3-INTEROCEPTION` | **Volume:** `VOL-II_FAILURES` | **Seq:** `34`
- **Valid Time:** `2026-12-25T09:55:40Z` | **Tx Time:** `2026-12-25T09:55:40Z`
- **Merkle Link:** `675a94830260` → `dff9ddec0783`
- **Metadata:** `{"candidate_expr":"C_hept6(n) + 26 * C_hept6(n - 1) == C_quintic_sum(n)","counterexample_n":3,"dimension":6,"lhs_value":210,"rhs_value":276,"sha256":"7e9b46710dd0f6921afaff1bca2cdf3e96d16f4d45569e440fe2c1e06c55bdba","support_max_shift":1,"weights":[1,26]}`

Testing `C_hept6(n) + 26 * C_hept6(n - 1) == C_quintic_sum(n)` (weights `[1, 26]`) against the Clean-Room Falsifier failed at `n = 3` (`210 != 276`). Logged canonical SHA-256 tabu digest `7e9b46710dd0` before widening simplex basis support.

---

### `JRN-0035` — Refuted Under-Width 6D Support k=2

- **Cycle:** `CYCLE-V2.3-INTEROCEPTION` | **Volume:** `VOL-II_FAILURES` | **Seq:** `35`
- **Valid Time:** `2026-12-25T09:55:40Z` | **Tx Time:** `2026-12-25T09:55:40Z`
- **Merkle Link:** `dff9ddec0783` → `0d3b74edc081`
- **Metadata:** `{"candidate_expr":"C_hept6(n) + 26 * C_hept6(n - 1) + 66 * C_hept6(n - 2) == C_quintic_sum(n)","counterexample_n":4,"dimension":6,"lhs_value":1274,"rhs_value":1300,"sha256":"900a06ed8495050e563eb750e271a3fe672a27079f72be7d33f2cca19482be0a","support_max_shift":2,"weights":[1,26,66]}`

Testing `C_hept6(n) + 26 * C_hept6(n - 1) + 66 * C_hept6(n - 2) == C_quintic_sum(n)` (weights `[1, 26, 66]`) against the Clean-Room Falsifier failed at `n = 4` (`1274 != 1300`). Logged canonical SHA-256 tabu digest `900a06ed8495` before widening simplex basis support.

---

### `JRN-0036` — Refuted Under-Width 6D Support k=3

- **Cycle:** `CYCLE-V2.3-INTEROCEPTION` | **Volume:** `VOL-II_FAILURES` | **Seq:** `36`
- **Valid Time:** `2026-12-25T09:55:40Z` | **Tx Time:** `2026-12-25T09:55:40Z`
- **Merkle Link:** `0d3b74edc081` → `695e36730d23`
- **Metadata:** `{"candidate_expr":"C_hept6(n) + 26 * C_hept6(n - 1) + 66 * C_hept6(n - 2) + 26 * C_hept6(n - 3) == C_quintic_sum(n)","counterexample_n":5,"dimension":6,"lhs_value":4424,"rhs_value":4425,"sha256":"e2e92abf8ffd44e1965ccdf21942affd98ac03311d06155176ba0f1b4d87ab45","support_max_shift":3,"weights":[1,26,66,26]}`

Testing `C_hept6(n) + 26 * C_hept6(n - 1) + 66 * C_hept6(n - 2) + 26 * C_hept6(n - 3) == C_quintic_sum(n)` (weights `[1, 26, 66, 26]`) against the Clean-Room Falsifier failed at `n = 5` (`4424 != 4425`). Logged canonical SHA-256 tabu digest `e2e92abf8ffd` before widening simplex basis support.

---

### `JRN-0044` — Refuted Unclosed Daughterboard Topologies, 1.8V Overdrive & Legacy EVMs

- **Cycle:** `CYCLE-V2.4-ORGANOGENESIS` | **Volume:** `VOL-II_FAILURES` | **Seq:** `44`
- **Valid Time:** `2026-12-25T10:19:37Z` | **Tx Time:** `2026-12-25T10:19:37Z`
- **Merkle Link:** `4d3fd76d9662` → `2c4273c2cec5`
- **Metadata:** `{"refutation_count":5,"refuted_ids":["REFUTE-01_NAIVE_4BOARD_ORPHAN_DAUGHTERBOARD_MIX","REFUTE-02_MISSING_USBC_HOST_BRIDGE","REFUTE-03_PRICE_GOUGED_LEGACY_CAP_EVM_3150","REFUTE-04_OVER_CAP_LCR_ANALYZER_6200","REFUTE-05_LEGACY_OPTICAL_AND_FLUXGATE_BENCH"]}`

Clean-room electrical, connector, voltage-rail, power-budget, and Line G.1 cap probes refuted the following naive topologies and legacy benchtop units:

- **`REFUTE-01_NAIVE_4BOARD_ORPHAN_DAUGHTERBOARD_MIX`** (`LOGIC_VOLTAGE_RAIL_OVERDRIVE_HAZARD`, `ORPHAN_CONNECTOR_TOPOLOGY_MISMATCH`): Naive 4-board mix wiring 28-pin 1.27mm Shuttle 3.0 & 1.8V SmartSonic flex directly onto 3.3V Qwiic bus
- **`REFUTE-02_MISSING_USBC_HOST_BRIDGE`** (`MISSING_USBC_HOST_BRIDGE`): Raw sensor daughterboards lacking a USB-C CDC-ACM host bridge controller
- **`REFUTE-03_PRICE_GOUGED_LEGACY_CAP_EVM_3150`** (`ORPHAN_CONNECTOR_TOPOLOGY_MISMATCH`, `PRICE_GOUGED_LEGACY_EVM`): Legacy $3,150 benchtop capacitive evaluation chassis violating price-efficiency & bus closure
- **`REFUTE-04_OVER_CAP_LCR_ANALYZER_6200`** (`ORPHAN_CONNECTOR_TOPOLOGY_MISMATCH`, `STATUTORY_IRC_174A_CAP_EXCEEDED`): Rackmount $6,200 LCR impedance analyzer breaching IRC 174A / Line G.1 $5,000 cap
- **`REFUTE-05_LEGACY_OPTICAL_AND_FLUXGATE_BENCH`** (`ORPHAN_CONNECTOR_TOPOLOGY_MISMATCH`): Heavy AC benchtop optical scanner & RS-232 fluxgate units unsuited to USB-C bus topology

---

### `JRN-0045` — Refuted Unthresholded Thermal-Drift Scaling Law (Round 1)

- **Cycle:** `CYCLE-V2.4-ORGANOGENESIS` | **Volume:** `VOL-II_FAILURES` | **Seq:** `45`
- **Valid Time:** `2026-12-25T10:19:37Z` | **Tx Time:** `2026-12-25T10:19:37Z`
- **Merkle Link:** `2c4273c2cec5` → `db6112ea0952`
- **Metadata:** `{"residual_id":"RES-104_UNOBSERVED_THERMAL_DRIFT","witness":"{'dt_c': 200, 'span_mm': 1600} (pred=1, oracle=0)"}`

Candidate `1 if (dt_c * 8 <= span_mm) else 0` failed at `{'dt_c': 200, 'span_mm': 1600} (pred=1, oracle=0)` before CEGIS bisection added `3` boundary probes.

---

### `JRN-0054` — Self-Audit Refutation of v2.4 15-Item First-Allowance Cart

- **Cycle:** `CYCLE-V2.5-MATURATION` | **Volume:** `VOL-II_FAILURES` | **Seq:** `54`
- **Valid Time:** `2026-12-25T10:44:03Z` | **Tx Time:** `2026-12-25T10:44:03Z`
- **Merkle Link:** `0085ec3916c8` → `000ab37070fc`
- **Metadata:** `{"refutation_codes":["BARE_IC_PACKAGING_ILLUSION","UNCLOSED_ACCESSORY_AND_RF_APERTURE_CHAIN","UNVERIFIED_SYNTHETIC_SKU_PLACEHOLDER","ADDITIVE_IMPULSE_OVERBUNDLING"],"refutation_count":4,"v24_impulse_cash_usd":226.15,"v25_matured_immediate_cash_usd":0.0}`

Auditing the persisted v2.4 `digikey_fastadd_requisition.json` artifact before requesting any cash exposed four blocking/strategic flaws:

- **`BARE_IC_PACKAGING_ILLUSION`** (`BLOCKING`): SKU(s) ['AD7746ARUZ-RL7-ND'] represent bare 16-TSSOP surface-mount IC(s) on cut tape/reel rather than plug-in 4-pin Qwiic modules; replace with assembled board 505-EVAL-CN0552-PMDZ-ND only if the contingency trigger fires.
- **`UNCLOSED_ACCESSORY_AND_RF_APERTURE_CHAIN`** (`BLOCKING`): Found 5 Qwiic-bus items with omitted physical interconnect/RF closure: 4-pin JST-SH Qwiic interconnect cables (e.g., 1568-17259-ND / 15081); USB-C data cable (e.g., 1568-CAB-15424-ND); Active GNSS SMA antenna for GPS-17285 (open RF aperture / dead 1-PPS)
- **`UNVERIFIED_SYNTHETIC_SKU_PLACEHOLDER`** (`BLOCKING`): Placeholder SKU(s) ['1568-DEV-2350-QWIIC-ND', 'RTL-SDR-V4-ND'] are not verified live distributor catalog identifiers; replace with verified live SKUs (e.g., 1568-DEV-23386-ND / WRL-27708 / 505-EVAL-CN0552-PMDZ-ND).
- **`ADDITIVE_IMPULSE_OVERBUNDLING`** (`STRATEGIC`): Bundling 15 portfolio items ($226.15 immediate Rail A cash) prior to $0.00 endogenous host probes ignores submodular overlap across 10 already-owned host + Order #MG62781 sensor modalities and sacrifices Real-Options Value of Waiting.

---

### `JRN-0058` — Refuted 7D Under-Width Support k=1

- **Cycle:** `CYCLE-V2.5-MATURATION` | **Volume:** `VOL-II_FAILURES` | **Seq:** `58`
- **Valid Time:** `2026-12-25T10:44:03Z` | **Tx Time:** `2026-12-25T10:44:03Z`
- **Merkle Link:** `beec2c0213b0` → `18de703cac41`
- **Metadata:** `{"counterexample_n":3,"dimension":7,"lhs_value":492,"rhs_value":794,"sha256":"d81e15d8e2a59df1e11027399ac742c231d83cfe6a425714993f31f9fe0c131c","support_max_shift":1}`

Testing under-width 7D simplex support `k = 1` (`C_oct7(n) + 57 * C_oct7(n - 1) == C_sextic_sum(n)`) failed at `n = 3` (`492 != 794`). Logged canonical SHA-256 tabu digest `d81e15d8e2a5`.

---

### `JRN-0059` — Refuted 7D Under-Width Support k=2

- **Cycle:** `CYCLE-V2.5-MATURATION` | **Volume:** `VOL-II_FAILURES` | **Seq:** `59`
- **Valid Time:** `2026-12-25T10:44:03Z` | **Tx Time:** `2026-12-25T10:44:03Z`
- **Merkle Link:** `18de703cac41` → `188bda937cf4`
- **Metadata:** `{"counterexample_n":4,"dimension":7,"lhs_value":4588,"rhs_value":4890,"sha256":"488ec327391162c7ad7724845e06e1cc115e27d4bda5b7fedc09441940378f30","support_max_shift":2}`

Testing under-width 7D simplex support `k = 2` (`C_oct7(n) + 57 * C_oct7(n - 1) + 302 * C_oct7(n - 2) == C_sextic_sum(n)`) failed at `n = 4` (`4588 != 4890`). Logged canonical SHA-256 tabu digest `488ec3273911`.

---

### `JRN-0060` — Refuted 7D Under-Width Support k=3

- **Cycle:** `CYCLE-V2.5-MATURATION` | **Volume:** `VOL-II_FAILURES` | **Seq:** `60`
- **Valid Time:** `2026-12-25T10:44:03Z` | **Tx Time:** `2026-12-25T10:44:03Z`
- **Merkle Link:** `188bda937cf4` → `8016594acd85`
- **Metadata:** `{"counterexample_n":5,"dimension":7,"lhs_value":20458,"rhs_value":20515,"sha256":"9eb974fe4925ee38d6ca2bf47f5f63d078e8f38082fb19d5c55154eee04d844f","support_max_shift":3}`

Testing under-width 7D simplex support `k = 3` (`C_oct7(n) + 57 * C_oct7(n - 1) + 302 * C_oct7(n - 2) + 302 * C_oct7(n - 3) == C_sextic_sum(n)`) failed at `n = 5` (`20458 != 20515`). Logged canonical SHA-256 tabu digest `9eb974fe4925`.

---

### `JRN-0061` — Refuted 7D Under-Width Support k=4

- **Cycle:** `CYCLE-V2.5-MATURATION` | **Volume:** `VOL-II_FAILURES` | **Seq:** `61`
- **Valid Time:** `2026-12-25T10:44:03Z` | **Tx Time:** `2026-12-25T10:44:03Z`
- **Merkle Link:** `8016594acd85` → `bb35c6fcefb4`
- **Metadata:** `{"counterexample_n":6,"dimension":7,"lhs_value":67170,"rhs_value":67171,"sha256":"f7c988cfd18cf8c0437d4582676503d56f3c54eba5320f118995db157ea355d1","support_max_shift":4}`

Testing under-width 7D simplex support `k = 4` (`C_oct7(n) + 57 * C_oct7(n - 1) + 302 * C_oct7(n - 2) + 302 * C_oct7(n - 3) + 57 * C_oct7(n - 4) == C_sextic_sum(n)`) failed at `n = 6` (`67170 != 67171`). Logged canonical SHA-256 tabu digest `f7c988cfd18c`.

---

### `JRN-0069` — Epoch 1 Refuted Naive Prior — MOP01_OFFBYONE_THRESHOLD_PRIOR

- **Cycle:** `CYCLE-V3.0-AUTONOMY` | **Volume:** `VOL-II_FAILURES` | **Seq:** `69`
- **Valid Time:** `2026-12-25T11:15:03Z` | **Tx Time:** `2026-12-25T11:15:03Z`
- **Merkle Link:** `9d476f078834` → `2215a1ec78f4`
- **Metadata:** `{"counterexample_n":10,"epoch":1,"residual_id":"MOP01_OFFBYONE_THRESHOLD_PRIOR","sha256":"16f72a12fc1c044b4fc0d089db72e9be506e9af52508bc08a70a9293a3df14f7"}`

Rejected `M_comp_cliff_tet(n) == (1 if (n <= 9) else 0)` at witness `n = 10` (SHA-256 `16f72a12fc1c`) during live silicon epoch `1`.

---

### `JRN-0077` — Epoch 2 Refuted Naive Prior — MOP02_STATIONARY_TURAN_PRIOR

- **Cycle:** `CYCLE-V3.0-AUTONOMY` | **Volume:** `VOL-II_FAILURES` | **Seq:** `77`
- **Valid Time:** `2026-12-25T11:15:03Z` | **Tx Time:** `2026-12-25T11:15:03Z`
- **Merkle Link:** `e14566b3df22` → `1adee56eb101`
- **Metadata:** `{"counterexample_n":2,"epoch":2,"residual_id":"MOP02_STATIONARY_TURAN_PRIOR","sha256":"1070e0cec50c17acbdaed00732b19ec89f0782dd0ff76624825fc5cbdf81c7bb"}`

Rejected `M_turan_tet(n) == C_tet(n)` at witness `n = 2` (SHA-256 `1070e0cec50c`) before promoting `MOP_02_HANKEL_TURAN_DET`.

---

### `JRN-0082` — Epoch 3 Refuted Naive Prior — MOP03_POINTWISE_CONV_HOMOMORPHISM

- **Cycle:** `CYCLE-V3.0-AUTONOMY` | **Volume:** `VOL-II_FAILURES` | **Seq:** `82`
- **Valid Time:** `2026-12-25T11:15:03Z` | **Tx Time:** `2026-12-25T11:15:03Z`
- **Merkle Link:** `8ae8db30857b` → `5ba5e6d5e8f2`
- **Metadata:** `{"counterexample_n":1,"epoch":3,"residual_id":"MOP03_POINTWISE_CONV_HOMOMORPHISM","sha256":"f5dc8f14929cccd97cbc221b714ebcc65afce8d3547b11cdf314a4821cb3ba40"}`

Rejected `conv(C_tri, C_tet)(n) == C_tri(n) * C_tet(n)` at witness `n = 1` (SHA-256 `f5dc8f14929c`) before promoting `MOP_03_CAUCHY_DISCRETE_CONV`.

---

### `JRN-0087` — Epoch 4 Refuted Naive Prior — MOP04_CASORATI_PROJECTION_PRIOR

- **Cycle:** `CYCLE-V3.0-AUTONOMY` | **Volume:** `VOL-II_FAILURES` | **Seq:** `87`
- **Valid Time:** `2026-12-25T11:15:04Z` | **Tx Time:** `2026-12-25T11:15:04Z`
- **Merkle Link:** `b245e772a70e` → `e5ce3ad1ca40`
- **Metadata:** `{"counterexample_n":2,"epoch":4,"residual_id":"MOP04_CASORATI_PROJECTION_PRIOR","sha256":"99359716a272516e3542f8b2a59014e84472a31905c11b7f9a338d0ffe05061c"}`

Rejected `M_wronsk_tet_tri(n) == C_tet(n)` at witness `n = 2` (SHA-256 `99359716a272`) before promoting `MOP_04_CASORATI_WRONSKIAN_DET`.

---

### `JRN-0093` — Epoch 5 Refuted Naive Prior — MOP05_NAIVE_PHASE_SIGN_PRIOR

- **Cycle:** `CYCLE-V3.0-AUTONOMY` | **Volume:** `VOL-II_FAILURES` | **Seq:** `93`
- **Valid Time:** `2026-12-25T11:15:04Z` | **Tx Time:** `2026-12-25T11:15:04Z`
- **Merkle Link:** `e58d4445058e` → `a404b6db96bf`
- **Metadata:** `{"counterexample_n":1,"epoch":5,"residual_id":"MOP05_NAIVE_PHASE_SIGN_PRIOR","sha256":"7e29109145540972f95a11c829443126f125098912a10d32681afa6e1ba01da2"}`

Rejected `alt_conv(C_cassini, diff(C_pyr))(n) == C_cassini(n) * C_pyr(n)` at witness `n = 1` (SHA-256 `7e2910914554`) before promoting `MOP_05_ALTERNATING_PHASE_CONV`.

---

### `JRN-0096` — Epoch 5 Self-Refuted Speculative Plan — PLAN-17_SPECULATIVE_HEX_HANKEL_CONSTANCY

- **Cycle:** `CYCLE-V3.0-AUTONOMY` | **Volume:** `VOL-II_FAILURES` | **Seq:** `96`
- **Valid Time:** `2026-12-25T11:15:04Z` | **Tx Time:** `2026-12-25T11:15:04Z`
- **Merkle Link:** `e1bba94bc9fe` → `a168c0315a8a`
- **Metadata:** `{"concept_id":"C_hex","counterexample_n":2,"epoch":5,"expected_const":30,"observed_value":102,"plan_id":"PLAN-17_SPECULATIVE_HEX_HANKEL_CONSTANCY","sha256":"51b039f34542c71f114fd6ccb5b84402cc5ef4ceca1c98fa8dc17b4f54648d9d"}`

Speculative constancy hypothesis `C_hex(n) * C_hex(n) - C_hex(n - 1) * C_hex(n + 1) == 30` was refuted at `n = 2` (`102 != 30`, SHA-256 `51b039f34542`).

---

### `JRN-0103` — Epoch 1 Refuted Naive Prior — MOP06_DODGSON_GROWTH_PRIOR

- **Cycle:** `CYCLE-V3.1-SECOND-EXPANSION` | **Volume:** `VOL-II_FAILURES` | **Seq:** `103`
- **Valid Time:** `2026-12-25T11:39:00Z` | **Tx Time:** `2026-12-25T11:39:00Z`
- **Merkle Link:** `88bc4c81c8d6` → `58cced72abb6`
- **Metadata:** `{"counterexample_n":2,"epoch":1,"residual_id":"MOP06_DODGSON_GROWTH_PRIOR","sha256":"d1526e9cf9a29aec837d623ef4af98ae276de9589e7207e2ebb27e63a630779a"}`

Rejected `M_dodgson3_tet(n) == M_turan_tet(n)` at witness `n = 2` (SHA-256 `d1526e9cf9a2`) before promoting `MOP_06_DODGSON_3X3_CONDENSATION`.

---

### `JRN-0109` — Epoch 2 Refuted Naive Prior — MOP07_QUADRATIC_MINOR_PRIOR

- **Cycle:** `CYCLE-V3.1-SECOND-EXPANSION` | **Volume:** `VOL-II_FAILURES` | **Seq:** `109`
- **Valid Time:** `2026-12-25T11:39:00Z` | **Tx Time:** `2026-12-25T11:39:00Z`
- **Merkle Link:** `97d204fe76eb` → `95d0631c4dc2`
- **Metadata:** `{"counterexample_n":2,"epoch":2,"residual_id":"MOP07_QUADRATIC_MINOR_PRIOR","sha256":"f84ca1c443b312161ed9fd4d20020007eb00f6376b9197cdc1e021c4d87cc20c"}`

Rejected `M_dodgson_raw_alt(n) == M_alt_phase_pyr(n) * M_alt_phase_pyr(n)` at witness `n = 2` (SHA-256 `f84ca1c443b3`) before promoting `MOP_07_DODGSON_RAW_PHASE_MINOR`.

---

### `JRN-0114` — Epoch 3 Refuted Naive Prior — MOP08_RECURSIVE_CONV_PRODUCT_PRIOR

- **Cycle:** `CYCLE-V3.1-SECOND-EXPANSION` | **Volume:** `VOL-II_FAILURES` | **Seq:** `114`
- **Valid Time:** `2026-12-25T11:39:00Z` | **Tx Time:** `2026-12-25T11:39:00Z`
- **Merkle Link:** `2def3bdbe649` → `5180c6122a41`
- **Metadata:** `{"counterexample_n":1,"epoch":3,"residual_id":"MOP08_RECURSIVE_CONV_PRODUCT_PRIOR","sha256":"7423519d7474c5a222c121c8983e3e1bd1e1178e88dcfd74a5f52a2e48b2e637"}`

Rejected `conv(M_alt_phase_pyr, M_turan_tet)(n) == M_alt_phase_pyr(n) * M_turan_tet(n)` at witness `n = 1` (SHA-256 `7423519d7474`) before promoting `MOP_08_RECURSIVE_CAUCHY_TURAN_CONV`.

---

### `JRN-0120` — Epoch 4 Refuted Naive Prior — MOP09_RECURSIVE_CASORATI_PRIOR

- **Cycle:** `CYCLE-V3.1-SECOND-EXPANSION` | **Volume:** `VOL-II_FAILURES` | **Seq:** `120`
- **Valid Time:** `2026-12-25T11:39:01Z` | **Tx Time:** `2026-12-25T11:39:01Z`
- **Merkle Link:** `4f5441560991` → `4e9876d514ed`
- **Metadata:** `{"counterexample_n":1,"epoch":4,"residual_id":"MOP09_RECURSIVE_CASORATI_PRIOR","sha256":"6e2e914e66fda57cb146389570897a73e0fc1dde6e639836d16edc4d13afcb74"}`

Rejected `M_wronsk_turan_alt(n) == M_turan_tet(n)` at witness `n = 1` (SHA-256 `6e2e914e66fd`) before promoting `MOP_09_RECURSIVE_CASORATI_CROSS_OP`.

---

### `JRN-0125` — Epoch 5 Refuted Naive Prior — MOP10_BRANCH_OFFBYONE_PRIOR

- **Cycle:** `CYCLE-V3.1-SECOND-EXPANSION` | **Volume:** `VOL-II_FAILURES` | **Seq:** `125`
- **Valid Time:** `2026-12-25T11:39:02Z` | **Tx Time:** `2026-12-25T11:39:02Z`
- **Merkle Link:** `40f93585b975` → `3e0c2c946f97`
- **Metadata:** `{"counterexample_n":3,"epoch":5,"residual_id":"MOP10_BRANCH_OFFBYONE_PRIOR","sha256":"6e8052e0cc4c9cc74abf69c315f2e5eec45ceec67316669bd8278c348f85a561"}`

Rejected `M_comp_branch_wronsk(n) == (1 if (n <= 2) else 0)` at witness `n = 3` (SHA-256 `6e8052e0cc4c`) before promoting `MOP_10_BRANCH_SILICON_WRONSK_GATE`.

---

### `JRN-0131` — Epoch 6 Refuted Naive Prior — MOP11_RECURSIVE_PHASE_SIGN_PRIOR

- **Cycle:** `CYCLE-V3.1-SECOND-EXPANSION` | **Volume:** `VOL-II_FAILURES` | **Seq:** `131`
- **Valid Time:** `2026-12-25T11:39:02Z` | **Tx Time:** `2026-12-25T11:39:02Z`
- **Merkle Link:** `0a695cecf06f` → `0c4489c8753c`
- **Metadata:** `{"counterexample_n":1,"epoch":6,"residual_id":"MOP11_RECURSIVE_PHASE_SIGN_PRIOR","sha256":"52386d5822311a259867da3d79cf21aa538eef8e0b4745aa339cae1a19e25041"}`

Rejected `alt_conv(C_cassini, diff(M_turan_tet))(n) == C_cassini(n) * M_turan_tet(n)` at witness `n = 1` (SHA-256 `52386d582231`) before promoting `MOP_11_RECURSIVE_PHASE_DIFF_TURAN`.

---

### `JRN-0134` — Epoch 6 Self-Refuted Speculative Plan — PLAN-23_SPECULATIVE_DODGSON_TURAN_FIXED_POINT

- **Cycle:** `CYCLE-V3.1-SECOND-EXPANSION` | **Volume:** `VOL-II_FAILURES` | **Seq:** `134`
- **Valid Time:** `2026-12-25T11:39:02Z` | **Tx Time:** `2026-12-25T11:39:02Z`
- **Merkle Link:** `013ae0bd923a` → `e0267f884550`
- **Metadata:** `{"concept_id":"M_turan_tet","counterexample_n":2,"epoch":6,"expected_value":6,"observed_value":26,"plan_id":"PLAN-23_SPECULATIVE_DODGSON_TURAN_FIXED_POINT","sha256":"ce747d7c7b0b77dd04e47a9fb3981346dc9db0c7dac04cd3e25af4cbcf185fa7"}`

Speculative Dodgson fixed-point hypothesis `dodgson3(M_turan_tet)(n) == M_turan_tet(n)` was refuted at `n = 2` (`26 != 6`, SHA-256 `ce747d7c7b0b`).

---

### `JRN-0139` — Epoch 1 Sidewalk-Vibration Rejection — VIB_NAIVE_EXACT_EQUALITY

- **Cycle:** `CYCLE-V3.2-STRUCTURAL-ADHESION` | **Volume:** `VOL-II_FAILURES` | **Seq:** `139`
- **Valid Time:** `2026-12-25T12:05:58Z` | **Tx Time:** `2026-12-25T12:05:58Z`
- **Merkle Link:** `dc9198e05722` → `5f45d370aea1`
- **Metadata:** `{"epoch":1,"failure_mode":"EXACT_EQUALITY_VIBRATION_SHATTER","residual_id":"VIB_NAIVE_EXACT_EQUALITY","sha256":"42f2eae393fac36412b1283c9c4d44e824bde9a13ec73bd492fc59f90da4a1c8"}`

Failure mode `EXACT_EQUALITY_VIBRATION_SHATTER` recorded during live fluctuating host-silicon sweeps (SHA-256 `42f2eae393fa`).

---

### `JRN-0140` — Epoch 1 Sidewalk-Vibration Rejection — VIB_OVERFIT_SPLINE

- **Cycle:** `CYCLE-V3.2-STRUCTURAL-ADHESION` | **Volume:** `VOL-II_FAILURES` | **Seq:** `140`
- **Valid Time:** `2026-12-25T12:05:58Z` | **Tx Time:** `2026-12-25T12:05:58Z`
- **Merkle Link:** `5f45d370aea1` → `118839d57b21`
- **Metadata:** `{"epoch":1,"failure_mode":"MARTINGALE_EXTRAPOLATION_OR_MDL_REJECT","residual_id":"VIB_OVERFIT_SPLINE","sha256":"0108a6002a85a3a4079c5b832668e08c7c85da4c426d1acf28159689f9f5b096"}`

Failure mode `MARTINGALE_EXTRAPOLATION_OR_MDL_REJECT` recorded during live fluctuating host-silicon sweeps (SHA-256 `0108a6002a85`).

---

### `JRN-0141` — Epoch 1 Sidewalk-Vibration Rejection — VIB_STATIC_NOISE_BASELINE

- **Cycle:** `CYCLE-V3.2-STRUCTURAL-ADHESION` | **Volume:** `VOL-II_FAILURES` | **Seq:** `141`
- **Valid Time:** `2026-12-25T12:05:58Z` | **Tx Time:** `2026-12-25T12:05:58Z`
- **Merkle Link:** `118839d57b21` → `1523740fe60f`
- **Metadata:** `{"epoch":1,"failure_mode":"MARTINGALE_BOUNDARY_BREACH","residual_id":"VIB_STATIC_NOISE_BASELINE","sha256":"a54094c83c991031f1f856ed15b6a582c7518078b03994423f72fe2491b9bac1"}`

Failure mode `MARTINGALE_BOUNDARY_BREACH` recorded during live fluctuating host-silicon sweeps (SHA-256 `a54094c83c99`).

---

### `JRN-0143` — Epoch 1 Refuted Naive Prior — MOP12_HANKEL4_GROWTH_PRIOR

- **Cycle:** `CYCLE-V3.2-STRUCTURAL-ADHESION` | **Volume:** `VOL-II_FAILURES` | **Seq:** `143`
- **Valid Time:** `2026-12-25T12:05:58Z` | **Tx Time:** `2026-12-25T12:05:58Z`
- **Merkle Link:** `dc420f6f87f2` → `e829bbd40dc7`
- **Metadata:** `{"epoch":1,"residual_id":"MOP12_HANKEL4_GROWTH_PRIOR","sha256":"25e244dea480d0cc90a8b4aafdfa7986fd3ba5fba662f96d6d0df8e5ea0df482"}`

Rejected `M_hankel4_gen3(n) == G3_h2_accum(n)` at witness `n = 1` (SHA-256 `25e244dea480`) before promoting Gen-3 `MOP_12_DODGSON_4X4_HYPERDETERMINANT`.

---

### `JRN-0156` — Epoch 3 Refuted Naive Prior — MOP13_GEN3_CASORATI_PROJECTION_PRIOR

- **Cycle:** `CYCLE-V3.2-STRUCTURAL-ADHESION` | **Volume:** `VOL-II_FAILURES` | **Seq:** `156`
- **Valid Time:** `2026-12-25T12:06:00Z` | **Tx Time:** `2026-12-25T12:06:00Z`
- **Merkle Link:** `1a05dd3150af` → `b52774944589`
- **Metadata:** `{"epoch":3,"residual_id":"MOP13_GEN3_CASORATI_PROJECTION_PRIOR","sha256":"d51f4e46e36b982e1d1f31499c28613f4bf19d9fc3ea2d82ee2a3fcf6bb96d0f"}`

Rejected `M_casorati_g3_accum_phase(n) == G3_accum_phase_turan(n)` at witness `n = 2` (SHA-256 `d51f4e46e36b`) before promoting Gen-3 `MOP_13_GEN3_CASORATI_ACCUM_CROSS`.

---

### `JRN-0161` — Epoch 4 Refuted Naive Prior — MOP14_GEN3_SILICON_OFFBYONE_PRIOR

- **Cycle:** `CYCLE-V3.2-STRUCTURAL-ADHESION` | **Volume:** `VOL-II_FAILURES` | **Seq:** `161`
- **Valid Time:** `2026-12-25T12:06:01Z` | **Tx Time:** `2026-12-25T12:06:01Z`
- **Merkle Link:** `584836ca934f` → `add9e929eb35`
- **Metadata:** `{"epoch":4,"residual_id":"MOP14_GEN3_SILICON_OFFBYONE_PRIOR","sha256":"0bc2e2467d8f97daa8687fb07327e03bd264e58f7ec84e767366a6c053939e84"}`

Rejected `M_gate_g3_cache_wronsk2(n) == (1 if (n <= 2) else 0)` at witness `n = 3` (SHA-256 `0bc2e2467d8f`) before promoting Gen-3 `MOP_14_GEN3_SILICON_WRONSK_GATE`.

---

### `JRN-0166` — Ep 1 Streaming Reject — STREAM_VIB_EXACT_EQUALITY_SHATTER

- **Cycle:** `CYCLE-V3.3-BICAMERAL-ISOMORPHISM` | **Volume:** `VOL-II_FAILURES` | **Seq:** `166`
- **Valid Time:** `2026-12-25T12:40:59Z` | **Tx Time:** `2026-12-25T12:40:59Z`
- **Merkle Link:** `ad8f2089d4eb` → `84dbb040d0f1`
- **Metadata:** `{"epoch":1,"failure_mode":"EXACT_EQUALITY_VIBRATION_SHATTER","residual_id":"STREAM_VIB_EXACT_EQUALITY_SHATTER","sha256":"616d48470297d98a3a5c9e8866a5ff1ab01afc14c2bcfe304af79f38404d9262"}`

Amortized micro-burst rejected `exact(linear_stream) == raw_ns` (`EXACT_EQUALITY_VIBRATION_SHATTER`, sha `616d48470297`).

---

### `JRN-0167` — Ep 1 Streaming Reject — STREAM_VIB_STATIC_NOISE_REJECT

- **Cycle:** `CYCLE-V3.3-BICAMERAL-ISOMORPHISM` | **Volume:** `VOL-II_FAILURES` | **Seq:** `167`
- **Valid Time:** `2026-12-25T12:40:59Z` | **Tx Time:** `2026-12-25T12:40:59Z`
- **Merkle Link:** `84dbb040d0f1` → `b235db9ae886`
- **Metadata:** `{"epoch":1,"failure_mode":"MARTINGALE_BOUNDARY_BREACH","residual_id":"STREAM_VIB_STATIC_NOISE_REJECT","sha256":"9dda4738afde7901d940396cbe8f9e956640e4f58e6fd40c153a138f88c1ca3d"}`

Amortized micro-burst rejected `const(stream_scale_1)` (`MARTINGALE_BOUNDARY_BREACH`, sha `9dda4738afde`).

---

### `JRN-0169` — Ep 1 Skeptic Refuted — BICAM_EP1_HANKEL5_ORDER_PRIOR

- **Cycle:** `CYCLE-V3.3-BICAMERAL-ISOMORPHISM` | **Volume:** `VOL-II_FAILURES` | **Seq:** `169`
- **Valid Time:** `2026-12-25T12:41:00Z` | **Tx Time:** `2026-12-25T12:41:00Z`
- **Merkle Link:** `e087ef8f99f3` → `db169c8c6f9d`
- **Metadata:** `{"epoch":1,"residual_id":"BICAM_EP1_HANKEL5_ORDER_PRIOR","sha256":"5b972c9fd21703af33c53c5e669ba736da54e002e8b47a614b7548f04da33e32","triggered_by_scar":"MOP12_HANKEL4_GROWTH_PRIOR","witness":"n=1 (21 != 1)"}`

Scar `MOP12_HANKEL4_GROWTH_PRIOR` refuted `M_hankel5_gen4(n) == G4_h3_accum(n)` at `n=1 (21 != 1)` (sha `5b972c9fd217`). Metabolized same cycle.

---

### `JRN-0170` — Ep 1 Skeptic Refuted — BICAM_EP1_HANKEL5_UNSHIFTED_PRIOR

- **Cycle:** `CYCLE-V3.3-BICAMERAL-ISOMORPHISM` | **Volume:** `VOL-II_FAILURES` | **Seq:** `170`
- **Valid Time:** `2026-12-25T12:41:00Z` | **Tx Time:** `2026-12-25T12:41:00Z`
- **Merkle Link:** `db169c8c6f9d` → `7eaa8f70ff38`
- **Metadata:** `{"epoch":1,"residual_id":"BICAM_EP1_HANKEL5_UNSHIFTED_PRIOR","sha256":"3c4802a4e13f41f5a8b1cd349a0dd7e32074ae9c21154d3a1340db55ab2c9df0","triggered_by_scar":"MOP12_HANKEL4_GROWTH_PRIOR","witness":"n=1 (21 != 1)"}`

Scar `MOP12_HANKEL4_GROWTH_PRIOR` refuted `M_hankel5_gen4(n) == G4_accum_gen3(n)` at `n=1 (21 != 1)` (sha `3c4802a4e13f`). Metabolized same cycle.

---

### `JRN-0176` — Ep 2 Skeptic Refuted — BICAM_EP2_UNIVERSAL_DODGSON_FIXED_POINT

- **Cycle:** `CYCLE-V3.3-BICAMERAL-ISOMORPHISM` | **Volume:** `VOL-II_FAILURES` | **Seq:** `176`
- **Valid Time:** `2026-12-25T12:41:01Z` | **Tx Time:** `2026-12-25T12:41:01Z`
- **Merkle Link:** `a4b4bdd74a97` → `676c09aad4f3`
- **Metadata:** `{"epoch":2,"residual_id":"BICAM_EP2_UNIVERSAL_DODGSON_FIXED_POINT","sha256":"b16010366f6ef9e9858ba8fb18d494268a49c205545975238891a2cae9da85c8","triggered_by_scar":"JRN-0134","witness":"d=2, n=2 (1 != 3)"}`

Scar `JRN-0134` refuted `U_dodgson3(d, n) == U_simplex(d, n)` at `d=2, n=2 (1 != 3)` (sha `b16010366f6e`). Metabolized same cycle.

---

### `JRN-0177` — Ep 2 Skeptic Refuted — BICAM_EP2_BIV_CASORATI_PROJECTION_PRIOR

- **Cycle:** `CYCLE-V3.3-BICAMERAL-ISOMORPHISM` | **Volume:** `VOL-II_FAILURES` | **Seq:** `177`
- **Valid Time:** `2026-12-25T12:41:01Z` | **Tx Time:** `2026-12-25T12:41:01Z`
- **Merkle Link:** `676c09aad4f3` → `6c0abc6488d5`
- **Metadata:** `{"epoch":2,"residual_id":"BICAM_EP2_BIV_CASORATI_PROJECTION_PRIOR","sha256":"d2def53f93ac7a52e1ea191586724707e5e50b2ba4c02d0a549b114884f3ad9f","triggered_by_scar":"MOP04_CASORATI_PROJECTION_PRIOR","witness":"d=3, n=2 (6 != 4)"}`

Scar `MOP04_CASORATI_PROJECTION_PRIOR` refuted `U_casorati_dim(d, n) == U_simplex(d, n)` at `d=3, n=2 (6 != 4)` (sha `d2def53f93ac`). Metabolized same cycle.

---

### `JRN-0183` — Ep 3 Skeptic Refuted — BICAM_EP3_TRANSLATION_INVARIANT_HANKEL

- **Cycle:** `CYCLE-V3.3-BICAMERAL-ISOMORPHISM` | **Volume:** `VOL-II_FAILURES` | **Seq:** `183`
- **Valid Time:** `2026-12-25T12:41:02Z` | **Tx Time:** `2026-12-25T12:41:02Z`
- **Merkle Link:** `c5cd1c2fe688` → `a2b7e1ca66f3`
- **Metadata:** `{"epoch":3,"residual_id":"BICAM_EP3_TRANSLATION_INVARIANT_HANKEL","sha256":"bf154c68ebe72bf863891eb41effbb6444a09e9f8f5e26b029f8762007d6ffcf","triggered_by_scar":"JRN-0096","witness":"d=2, n=1 (0 != 1)"}`

Scar `JRN-0096` refuted `U_turan2_shifted(d, n) == U_turan2(d, n)` at `d=2, n=1 (0 != 1)` (sha `bf154c68ebe7`). Metabolized same cycle.

---

### `JRN-0184` — Ep 3 Skeptic Refuted — BICAM_EP3_UNSHIFTED_PASCAL_DIFF

- **Cycle:** `CYCLE-V3.3-BICAMERAL-ISOMORPHISM` | **Volume:** `VOL-II_FAILURES` | **Seq:** `184`
- **Valid Time:** `2026-12-25T12:41:02Z` | **Tx Time:** `2026-12-25T12:41:02Z`
- **Merkle Link:** `a2b7e1ca66f3` → `ac3d83746866`
- **Metadata:** `{"epoch":3,"residual_id":"BICAM_EP3_UNSHIFTED_PASCAL_DIFF","sha256":"8ef022a4ca1f3ac628e56986d397d0dae18fd9f6f4f16ff6984df3612c91d2fa","triggered_by_scar":"JRN-0096","witness":"d=2, n=1 (1 != 0)"}`

Scar `JRN-0096` refuted `U_simplex(d, n) - U_simplex(d, n - 1) == U_simplex(d - 1, n - 1)` at `d=2, n=1 (1 != 0)` (sha `8ef022a4ca1f`). Metabolized same cycle.

---

### `JRN-0189` — Ep 4 Skeptic Refuted — BICAM_EP4_GEN4_CASORATI_SELF_PROJ

- **Cycle:** `CYCLE-V3.3-BICAMERAL-ISOMORPHISM` | **Volume:** `VOL-II_FAILURES` | **Seq:** `189`
- **Valid Time:** `2026-12-25T12:41:03Z` | **Tx Time:** `2026-12-25T12:41:03Z`
- **Merkle Link:** `5096f750a293` → `a0c6b283a68c`
- **Metadata:** `{"epoch":4,"residual_id":"BICAM_EP4_GEN4_CASORATI_SELF_PROJ","sha256":"55face082f253582853a396a2fb7f5b80d22e0d52dea4a77d050d89117bce441","triggered_by_scar":"MOP13_GEN3_CASORATI_PROJECTION_PRIOR","witness":"n=2 (15 != 6)"}`

Scar `MOP13_GEN3_CASORATI_PROJECTION_PRIOR` refuted `M_casorati_g4_accum(n) == G4_accum_gen3(n)` at `n=2 (15 != 6)` (sha `55face082f25`). Metabolized same cycle.

---

### `JRN-0190` — Ep 4 Skeptic Refuted — BICAM_EP4_GEN4_CASORATI_LOWER_RANK

- **Cycle:** `CYCLE-V3.3-BICAMERAL-ISOMORPHISM` | **Volume:** `VOL-II_FAILURES` | **Seq:** `190`
- **Valid Time:** `2026-12-25T12:41:03Z` | **Tx Time:** `2026-12-25T12:41:03Z`
- **Merkle Link:** `a0c6b283a68c` → `e71178e5f9b4`
- **Metadata:** `{"epoch":4,"residual_id":"BICAM_EP4_GEN4_CASORATI_LOWER_RANK","sha256":"2273b7bcbdc1755059c83063b6a24e479cb89e4f477b46f80ed8b17724689328","triggered_by_scar":"MOP13_GEN3_CASORATI_PROJECTION_PRIOR","witness":"n=2 (15 != 10)"}`

Scar `MOP13_GEN3_CASORATI_PROJECTION_PRIOR` refuted `M_casorati_g4_accum(n) == G3_h2_accum(n)` at `n=2 (15 != 10)` (sha `2273b7bcbdc1`). Metabolized same cycle.

---

### `JRN-0195` — Ep 5 Skeptic Refuted — BICAM_EP5_SINGLE_CHANNEL_SRAM_REDUCTION

- **Cycle:** `CYCLE-V3.3-BICAMERAL-ISOMORPHISM` | **Volume:** `VOL-II_FAILURES` | **Seq:** `195`
- **Valid Time:** `2026-12-25T12:41:03Z` | **Tx Time:** `2026-12-25T12:41:03Z`
- **Merkle Link:** `003c6c899fad` → `c0bfe9a03609`
- **Metadata:** `{"epoch":5,"residual_id":"BICAM_EP5_SINGLE_CHANNEL_SRAM_REDUCTION","sha256":"5ca675ffe3a940ae2309471242a8e644c001b3de5eb7083a306530d9c8b8ede2","triggered_by_scar":"MOP14_GEN3_SILICON_OFFBYONE_PRIOR","witness":"n=4 (0 != 1)"}`

Scar `MOP14_GEN3_SILICON_OFFBYONE_PRIOR` refuted `ISO_tri_silicon_env(n) == C_cache_cliff(M_turan_tet(n))` at `n=4 (0 != 1)` (sha `5ca675ffe3a9`). Metabolized same cycle.

---

### `JRN-0196` — Ep 5 Skeptic Refuted — BICAM_EP5_ISOMORPHISM_OFFBYONE_PRIOR

- **Cycle:** `CYCLE-V3.3-BICAMERAL-ISOMORPHISM` | **Volume:** `VOL-II_FAILURES` | **Seq:** `196`
- **Valid Time:** `2026-12-25T12:41:03Z` | **Tx Time:** `2026-12-25T12:41:03Z`
- **Merkle Link:** `c0bfe9a03609` → `794b97e912bd`
- **Metadata:** `{"epoch":5,"residual_id":"BICAM_EP5_ISOMORPHISM_OFFBYONE_PRIOR","sha256":"17c98bb0024b4d4bcb03e961a69b1aae5cad6ead4fbc12a17ffd27e831f5f2a1","triggered_by_scar":"VIB_STATIC_NOISE_BASELINE","witness":"n=3 (1 != 0)"}`

Scar `VIB_STATIC_NOISE_BASELINE` refuted `ISO_tri_silicon_env(n) == (1 if (n <= 2) else 0)` at `n=3 (1 != 0)` (sha `17c98bb0024b`). Metabolized same cycle.

---

### `JRN-0202` — Ep 1 Stream Reject — V4_STREAM_EXACT_SHATTER

- **Cycle:** `CYCLE-V4.0-HIPPOCAMPUS` | **Volume:** `VOL-II_FAILURES` | **Seq:** `202`
- **Valid Time:** `2026-12-25T13:07:31Z` | **Tx Time:** `2026-12-25T13:07:31Z`
- **Merkle Link:** `7fd15bc6af8b` → `cf54f2b1343e`
- **Metadata:** `{"epoch":1,"failure_mode":"EXACT_EQUALITY_VIBRATION_SHATTER","residual_id":"V4_STREAM_EXACT_SHATTER","sha256":"8407967023dd21180f83b39bc41b8d0319bb2d3e8ac5e3e8c2007a8eb0a13e61"}`

Micro-burst rejected `exact(stream_v4) == raw_ns` (`EXACT_EQUALITY_VIBRATION_SHATTER`, sha `8407967023dd`).

---

### `JRN-0203` — Ep 1 Stream Reject — V4_STREAM_STATIC_REJECT

- **Cycle:** `CYCLE-V4.0-HIPPOCAMPUS` | **Volume:** `VOL-II_FAILURES` | **Seq:** `203`
- **Valid Time:** `2026-12-25T13:07:31Z` | **Tx Time:** `2026-12-25T13:07:31Z`
- **Merkle Link:** `cf54f2b1343e` → `2e74a9da57e8`
- **Metadata:** `{"epoch":1,"failure_mode":"MARTINGALE_BOUNDARY_BREACH","residual_id":"V4_STREAM_STATIC_REJECT","sha256":"ea87225ed58f115fac89fc5536544590632f7cf530a78525631e4a11927fd752"}`

Micro-burst rejected `const(stream_v4_s1)` (`MARTINGALE_BOUNDARY_BREACH`, sha `ea87225ed58f`).

---

### `JRN-0205` — Ep 1 Skeptic Refuted 3 Priors (0 Unmined)

- **Cycle:** `CYCLE-V4.0-HIPPOCAMPUS` | **Volume:** `VOL-II_FAILURES` | **Seq:** `205`
- **Valid Time:** `2026-12-25T13:07:32Z` | **Tx Time:** `2026-12-25T13:07:32Z`
- **Merkle Link:** `434f0a2c84df` → `92d4a8a3e68b`
- **Metadata:** `{"epoch":1,"refutation_count":3,"residual_id":"V4_EP1_H6_ORDER_PRIOR","sha256":"fc6aa49ab682a29cc6e34e65e843250754cf0899a92707eea6f2a95d2f79bf0a","witness":"n=1 (84 != 35)"}`

- `V4_EP1_H6_ORDER_PRIOR`: `M_hankel6_gen5(n) == G5_h4_accum(n)` @ `n=1 (84 != 35)` (`fc6aa49ab6`)
- `V4_EP1_H6_UNSHIFTED_PRIOR`: `M_hankel6_gen5(n) == G5_accum_gen4(n)` @ `n=1 (84 != 1)` (`3536433acf`)
- `V4_EP1_H6_FROZEN_SHIFT_PRIOR`: `M_hankel6_gen5(n) == G5_accum_gen4(n + 2)` @ `n=1 (84 != 28)` (`23aa1fb918`)

---

### `JRN-0206` — Ep 1 Taste-Pruned — TASTE_PRUNE_EP1_ZERO_ADD

- **Cycle:** `CYCLE-V4.0-HIPPOCAMPUS` | **Volume:** `VOL-II_FAILURES` | **Seq:** `206`
- **Valid Time:** `2026-12-25T13:07:32Z` | **Tx Time:** `2026-12-25T13:07:32Z`
- **Merkle Link:** `92d4a8a3e68b` → `f8e8ca36a86c`
- **Metadata:** `{"epoch":1,"failure_mode":"LOW_EPISTEMIC_TASTE","residual_id":"TASTE_PRUNE_EP1_ZERO_ADD","witness":"TAUTOLOGICAL_IDENTITY_WRAPPER"}`

Pruned `G5_accum_gen4(n) + 0 == G5_accum_gen4(n)` (`T=0.0526`, `reason=TAUTOLOGICAL_IDENTITY_WRAPPER`).

---

### `JRN-0212` — Ep 2 Skeptic Refuted 3 Priors (0 Unmined)

- **Cycle:** `CYCLE-V4.0-HIPPOCAMPUS` | **Volume:** `VOL-II_FAILURES` | **Seq:** `212`
- **Valid Time:** `2026-12-25T13:07:32Z` | **Tx Time:** `2026-12-25T13:07:32Z`
- **Merkle Link:** `1ecdd07f47a9` → `62972a4c5d72`
- **Metadata:** `{"epoch":2,"refutation_count":3,"residual_id":"V4_EP2_UNSHIFTED_ORDER_TOWER","sha256":"9c6af437768fab525175f645e302dbff2afdb82abc41de380ec26a8cf8f129bd","witness":"m=3, d=2, n=2 (1 != 3)"}`

- `V4_EP2_UNSHIFTED_ORDER_TOWER`: `U_hankel_order(m, d, n) == U_simplex(d, n)` @ `m=3, d=2, n=2 (1 != 3)` (`9c6af43776`)
- `V4_EP2_FROZEN_SHIFT_ORDER_TOWER`: `U_hankel_order(m, d, n) == U_simplex(d, n + 2)` @ `m=3, d=2, n=1 (1 != 6)` (`b23ba6b600`)
- `V4_EP2_SUBDIAG_NONUNIT_PRIOR`: `U_hankel_order(m, m - 1, n) == U_simplex(m - 1, n)` @ `m=3, d=2, n=2 (1 != 3)` (`1a520dabf8`)

---

### `JRN-0213` — Ep 2 Taste-Pruned — TASTE_PRUNE_EP2_FIXED_D2_SLICE

- **Cycle:** `CYCLE-V4.0-HIPPOCAMPUS` | **Volume:** `VOL-II_FAILURES` | **Seq:** `213`
- **Valid Time:** `2026-12-25T13:07:32Z` | **Tx Time:** `2026-12-25T13:07:32Z`
- **Merkle Link:** `62972a4c5d72` → `0e8647078858`
- **Metadata:** `{"epoch":2,"failure_mode":"LOW_EPISTEMIC_TASTE","residual_id":"TASTE_PRUNE_EP2_FIXED_D2_SLICE","witness":"FIXED_SLICE_OF_HIGHER_VARIATE_LAW"}`

Pruned `U_casorati_dim(2, n) == U_turan2(2, n)` (`T=0.2110`, `reason=FIXED_SLICE_OF_HIGHER_VARIATE_LAW`).

---

### `JRN-0219` — Ep 3 Skeptic Refuted 3 Priors (0 Unmined)

- **Cycle:** `CYCLE-V4.0-HIPPOCAMPUS` | **Volume:** `VOL-II_FAILURES` | **Seq:** `219`
- **Valid Time:** `2026-12-25T13:07:33Z` | **Tx Time:** `2026-12-25T13:07:33Z`
- **Merkle Link:** `aff1dfecad40` → `b59e704b83be`
- **Metadata:** `{"epoch":3,"refutation_count":3,"residual_id":"V4_EP3_G5_CAS_SELF_PROJ","sha256":"d353adf6947c1977de3bef7b3f9cb94f7218aab9e7abc80df81c2e2ca2b9ae7e","witness":"n=2 (21 != 7)"}`

- `V4_EP3_G5_CAS_SELF_PROJ`: `M_casorati_g5_accum(n) == G5_accum_gen4(n)` @ `n=2 (21 != 7)` (`d353adf694`)
- `V4_EP3_G5_CAS_LOWER_RANK`: `M_casorati_g5_accum(n) == G4_h2_accum(n)` @ `n=2 (21 != 15)` (`486cae0452`)
- `V4_EP3_G5_CAS_G3_PROJ`: `M_casorati_g5_accum(n) == G4_accum_gen3(n)` @ `n=2 (21 != 6)` (`640234600c`)

---

### `JRN-0220` — Ep 3 Taste-Pruned — TASTE_PRUNE_EP3_SCALAR_DUP

- **Cycle:** `CYCLE-V4.0-HIPPOCAMPUS` | **Volume:** `VOL-II_FAILURES` | **Seq:** `220`
- **Valid Time:** `2026-12-25T13:07:33Z` | **Tx Time:** `2026-12-25T13:07:33Z`
- **Merkle Link:** `b59e704b83be` → `6ff42a88f8c7`
- **Metadata:** `{"epoch":3,"failure_mode":"LOW_EPISTEMIC_TASTE","residual_id":"TASTE_PRUNE_EP3_SCALAR_DUP","witness":"SCALAR_DUPLICATE_COROLLARY"}`

Pruned `2 * M_hankel5_gen4(n) == 2 * G4_accum_gen3(n + 2)` (`T=0.1382`, `reason=SCALAR_DUPLICATE_COROLLARY`).

---

### `JRN-0225` — Ep 4 Skeptic Refuted 3 Priors (0 Unmined)

- **Cycle:** `CYCLE-V4.0-HIPPOCAMPUS` | **Volume:** `VOL-II_FAILURES` | **Seq:** `225`
- **Valid Time:** `2026-12-25T13:07:34Z` | **Tx Time:** `2026-12-25T13:07:34Z`
- **Merkle Link:** `c8c27ac08375` → `1076a6a29566`
- **Metadata:** `{"epoch":4,"refutation_count":3,"residual_id":"V4_EP4_EUCLIDEAN_ENERGY_PRIOR","sha256":"dcbf67244592ac573a95e62a2c4bac6820dfdf911cb480ec10f00933ba68b099","witness":"q=-5, p=-5 (425 != 50)"}`

- `V4_EP4_EUCLIDEAN_ENERGY_PRIOR`: `DYN_q_next(q, p) * DYN_q_next(q, p) + DYN_p_next(q, p) * DYN_p_next(q, p) == q * q + p * p` @ `q=-5, p=-5 (425 != 50)` (`dcbf672445`)
- `V4_EP4_WRONG_SIGN_HAMILTONIAN`: `DYN_q_next(q, p) * DYN_q_next(q, p) + 5 * DYN_q_next(q, p) * DYN_p_next(q, p) + DYN_p_next(q, p) * DYN_p_next(q, p) == q * q + 5 * q * p + p * p` @ `q=-5, p=-5 (925 != 175)` (`f6f0fddaae`)
- `V4_EP4_REVERSED_AREA_PRIOR`: `DYN_wedge_step(q1, p1, q2, p2) == q1 * p2 + p1 * q2` @ `q1=-2, p1=-1, q2=-3, p2=0 (-3 != 3)` (`9de9d0dc27`)

---

### `JRN-0231` — Ep 5 Skeptic Refuted 3 Priors (0 Unmined)

- **Cycle:** `CYCLE-V4.0-HIPPOCAMPUS` | **Volume:** `VOL-II_FAILURES` | **Seq:** `231`
- **Valid Time:** `2026-12-25T13:07:35Z` | **Tx Time:** `2026-12-25T13:07:35Z`
- **Merkle Link:** `316d87d33488` → `070e7322bc9e`
- **Metadata:** `{"epoch":5,"refutation_count":3,"residual_id":"V4_EP5_BRANCH_ONLY_HORIZON","sha256":"311196aabbdb22719579dfc0fd05405df55b960a175e07606380f49e5676d50c","witness":"q=4, p=0 (0 != 1)"}`

- `V4_EP5_BRANCH_ONLY_HORIZON`: `DYN_phase_gate(q, p) == C_branch_cliff(DYN_hamiltonian(q, p))` @ `q=4, p=0 (0 != 1)` (`311196aabb`)
- `V4_EP5_VIB_ONLY_HORIZON`: `DYN_phase_gate(q, p) == ISO_vib_cliff(C_vib_scaling_ns(q))` @ `q=1, p=9 (0 != 1)` (`8995a9b1f0`)
- `V4_EP5_MOMENTUM_BLIND_HORIZON`: `DYN_phase_gate(q, p) == (1 if (q <= 3) else 0)` @ `q=1, p=9 (0 != 1)` (`7157e8de81`)

---

### `JRN-0241` — Ep 1 Skeptic Refuted 4 Priors (0 Unmined)

- **Cycle:** `CYCLE-V4.1-WAKE-TRANSFER` | **Volume:** `VOL-II_FAILURES` | **Seq:** `241`
- **Valid Time:** `2026-12-25T13:46:05Z` | **Tx Time:** `2026-12-25T13:46:05Z`
- **Merkle Link:** `5cad708ff552` → `eb915c25d8d2`
- **Metadata:** `{"epoch":1,"refutation_count":4,"residual_id":"V41_EP1_UNSCALED_CONSERVATION","sha256":"8eb3976a560d792b99e42748d6dfc1247de0f8f7e2c6e5c4636cc7f5f2ed0cbf","witness":"lam=0, q=-3, p=-2 (0 != -21)"}`

- `V41_EP1_UNSCALED_CONSERVATION`: `G6_lyapunov_step1(lam, q, p) == G6_lyapunov_H(lam, q, p)` @ `lam=0, q=-3, p=-2 (0 != -21)` (`8eb3976a56`)
- `V41_EP1_EUCLIDEAN_PRIOR`: `G6_lyapunov_step1(lam, q, p) == q * q + p * p` @ `lam=0, q=-3, p=-2 (0 != 13)` (`4666912694`)
- `V41_EP1_LINEAR_2STEP_PRIOR`: `G6_lyapunov_step2(lam, q, p) == lam * G6_lyapunov_H(lam, q, p)` @ `lam=2, q=-3, p=-2 (-52 != -26)` (`801dd30186`)
- `V41_EP1_ADDITIVE_SHIFT_PRIOR`: `G6_lyapunov_step1(lam, q, p) == G6_lyapunov_H(lam, q, p) + lam` @ `lam=0, q=-3, p=-2 (0 != -21)` (`39746207f4`)

---

### `JRN-0246` — Ep 2 Skeptic Refuted 4 Priors (0 Unmined)

- **Cycle:** `CYCLE-V4.1-WAKE-TRANSFER` | **Volume:** `VOL-II_FAILURES` | **Seq:** `246`
- **Valid Time:** `2026-12-25T13:46:05Z` | **Tx Time:** `2026-12-25T13:46:05Z`
- **Merkle Link:** `212492895405` → `00f02c3e6392`
- **Metadata:** `{"epoch":2,"refutation_count":4,"residual_id":"V41_EP2_UNIT_AREA_PRIOR","sha256":"d6a02826278705c1b9c93efcaee83415b648db903bd30067242fe595950efd94","witness":"lam=0, q1=-1, p1=-2, q2=-2, p2=-1 (0 != -3)"}`

- `V41_EP2_UNIT_AREA_PRIOR`: `G6_wedge_flow(lam, q1, p1, q2, p2) == q1 * p2 - p1 * q2` @ `lam=0, q1=-1, p1=-2, q2=-2, p2=-1 (0 != -3)` (`d6a0282627`)
- `V41_EP2_QUADRATIC_AREA_PRIOR`: `G6_wedge_flow(lam, q1, p1, q2, p2) == (lam ** 2) * (q1 * p2 - p1 * q2)` @ `lam=2, q1=-1, p1=-2, q2=-2, p2=-1 (-6 != -12)` (`ee1a1ba67c`)
- `V41_EP2_REVERSED_SIGN_AREA`: `G6_wedge_flow(lam, q1, p1, q2, p2) == lam * (q1 * p2 + p1 * q2)` @ `lam=1, q1=-1, p1=-2, q2=-2, p2=-1 (-3 != 5)` (`301a0a997a`)
- `V41_EP2_ZERO_COLLAPSE_PRIOR`: `G6_wedge_flow(lam, q1, p1, q2, p2) == 0` @ `lam=1, q1=-1, p1=-2, q2=-2, p2=-1 (-3 != 0)` (`2c80240627`)

---

### `JRN-0251` — Ep 3 Skeptic Refuted 4 Priors (0 Unmined)

- **Cycle:** `CYCLE-V4.1-WAKE-TRANSFER` | **Volume:** `VOL-II_FAILURES` | **Seq:** `251`
- **Valid Time:** `2026-12-25T13:46:06Z` | **Tx Time:** `2026-12-25T13:46:06Z`
- **Merkle Link:** `b8b76b7d2301` → `da38ce7d4e6c`
- **Metadata:** `{"epoch":3,"refutation_count":4,"residual_id":"V41_EP3_ALWAYS_CONSERVATIVE","sha256":"05aa0e3241f1655fcc9e93f5f55c94abe8caa2c7ba8ff50b20bb1fd5e09244e1","witness":"lam=0, mu=1, q=-1, p=-1 (-1 != 0)"}`

- `V41_EP3_ALWAYS_CONSERVATIVE`: `G6_regime_class(lam, mu, q, p) == 0` @ `lam=0, mu=1, q=-1, p=-1 (-1 != 0)` (`05aa0e3241`)
- `V41_EP3_INVERTED_SIGN_PRIOR`: `G6_regime_class(lam, mu, q, p) == (1 if (lam < mu) else -1)` @ `lam=0, mu=1, q=-1, p=-1 (-1 != 1)` (`5485ee2f03`)
- `V41_EP3_STATE_DEPENDENT_PRIOR`: `G6_regime_class(lam, mu, q, p) == (1 if (q > p) else -1)` @ `lam=0, mu=1, q=0, p=-1 (-1 != 1)` (`64359c337c`)
- `V41_EP3_UNSCALED_UNIT_THRESHOLD`: `G6_regime_class(lam, mu, q, p) == (-1 if (lam < 1) else (0 if (lam == 1) else 1))` @ `lam=1, mu=2, q=-1, p=-1 (-1 != 0)` (`8c42ef7a0a`)

---

### `JRN-0256` — Ep 4 Skeptic Refuted 4 Priors (0 Unmined)

- **Cycle:** `CYCLE-V4.1-WAKE-TRANSFER` | **Volume:** `VOL-II_FAILURES` | **Seq:** `256`
- **Valid Time:** `2026-12-25T13:46:07Z` | **Tx Time:** `2026-12-25T13:46:07Z`
- **Merkle Link:** `17f2739a80ab` → `d0782129335e`
- **Metadata:** `{"epoch":4,"refutation_count":4,"residual_id":"V41_EP4_ZERO_DRIFT_PRIOR","sha256":"199b265ee7b762667344453dc2e484ef8c069fe8ea2a79166a18593a4f97c874","witness":"lam=0, q=-3, p=-2 (21 != 0)"}`

- `V41_EP4_ZERO_DRIFT_PRIOR`: `G6_lyapunov_drift(lam, q, p) == 0` @ `lam=0, q=-3, p=-2 (21 != 0)` (`199b265ee7`)
- `V41_EP4_UNSHIFTED_DRIFT_PRIOR`: `G6_lyapunov_drift(lam, q, p) == lam * G6_lyapunov_H(lam, q, p)` @ `lam=0, q=-3, p=-2 (21 != 0)` (`eee713ff97`)
- `V41_EP4_REVERSED_DRIFT_PRIOR`: `G6_lyapunov_drift(lam, q, p) == (1 - lam) * G6_lyapunov_H(lam, q, p)` @ `lam=0, q=-3, p=-2 (21 != -21)` (`43d619fa55`)
- `V41_EP4_QUADRATIC_DRIFT_PRIOR`: `G6_lyapunov_drift(lam, q, p) == ((lam ** 2) - 1) * G6_lyapunov_H(lam, q, p)` @ `lam=2, q=-3, p=-2 (-13 != -39)` (`729a993863`)

---

### `JRN-0261` — Ep 5 Skeptic Refuted 4 Priors (0 Unmined)

- **Cycle:** `CYCLE-V4.1-WAKE-TRANSFER` | **Volume:** `VOL-II_FAILURES` | **Seq:** `261`
- **Valid Time:** `2026-12-25T13:46:08Z` | **Tx Time:** `2026-12-25T13:46:08Z`
- **Merkle Link:** `077c16cbb3f7` → `1984ca3d007d`
- **Metadata:** `{"epoch":5,"refutation_count":4,"residual_id":"V41_EP5_IGNORE_DAMPING_PRIOR","sha256":"f55e851f90c0eb96857c2531b426ff547d87cd771635d144ca29390d8e829fac","witness":"lam=2, q=1, p=4 (0 != 1)"}`

- `V41_EP5_IGNORE_DAMPING_PRIOR`: `G6_damped_silicon_gate(lam, q, p) == DYN_phase_gate(q, p)` @ `lam=2, q=1, p=4 (0 != 1)` (`f55e851f90`)
- `V41_EP5_VIB_ONLY_PRIOR`: `G6_damped_silicon_gate(lam, q, p) == ISO_vib_cliff(C_vib_scaling_ns(q))` @ `lam=2, q=1, p=4 (0 != 1)` (`4f92edc215`)
- `V41_EP5_BRANCH_ONLY_PRIOR`: `G6_damped_silicon_gate(lam, q, p) == C_branch_cliff(G6_lyapunov_H(lam, q, p))` @ `lam=0, q=4, p=0 (0 != 1)` (`0a14930bf5`)
- `V41_EP5_LINEAR_SCALE_GATE`: `G6_damped_silicon_gate(lam, q, p) == (1 if ((C_branch_cliff(lam * G6_lyapunov_H(lam, q, p)) == 1) and (ISO_vib_cliff(C_vib_scaling_ns(q)) == 1)) else 0)` @ `lam=2, q=1, p=4 (0 != 1)` (`5d0570ea06`)

---

### `JRN-0267` — Refuted V42_EP1_ADDITIVE_SEMIGROUP_PRIOR

- **Cycle:** `CYCLE-V4.2-DRP5-SIMD-MCP` | **Volume:** `VOL-II_FAILURES` | **Seq:** `267`
- **Valid Time:** `2026-12-25T14:36:27Z` | **Tx Time:** `2026-12-25T14:36:27Z`
- **Merkle Link:** `e7e2f0047e2c` → `864056a4f75d`
- **Metadata:** `{"failure_mode":"SCAR_GUIDED_SKEPTIC_REFUTATION","rejected_expr":"DYN_g7_session2_wedge(lam1, lam2, q1, p1, q2, p2) == (lam1 + lam2) * (q1 * p2 - p1 * q2)","residual_id":"V42_EP1_ADDITIVE_SEMIGROUP_PRIOR","scar_hint":"V41_EP1_UNSCALED_CONSERVATION","sha256":"6aea874a7e41c4490155240bad37da9a555738ff27698f68cfac91643285c9ec","witness":"lam1=0, lam2=1, q1=1, p1=0, q2=0, p2=1 (0 != 1)"}`

Skeptic refuted `V42_EP1_ADDITIVE_SEMIGROUP_PRIOR`: `DYN_g7_session2_wedge(lam1, lam2, q1, p1, q2, p2) == (lam1 + lam2) * (q1 * p2 - p1 * q2)` at witness `lam1=0, lam2=1, q1=1, p1=0, q2=0, p2=1 (0 != 1)`.

---

### `JRN-0268` — Refuted V42_EP1_FROZEN_SESSION1_PRIOR

- **Cycle:** `CYCLE-V4.2-DRP5-SIMD-MCP` | **Volume:** `VOL-II_FAILURES` | **Seq:** `268`
- **Valid Time:** `2026-12-25T14:36:27Z` | **Tx Time:** `2026-12-25T14:36:27Z`
- **Merkle Link:** `864056a4f75d` → `761c36ab3126`
- **Metadata:** `{"failure_mode":"SCAR_GUIDED_SKEPTIC_REFUTATION","rejected_expr":"DYN_g7_session2_wedge(lam1, lam2, q1, p1, q2, p2) == lam1 * (q1 * p2 - p1 * q2)","residual_id":"V42_EP1_FROZEN_SESSION1_PRIOR","scar_hint":"V41_EP1_UNSCALED_CONSERVATION","sha256":"b77a8cfb4820d1cef5162d64ed68f0f346afeb63144f066c61395541f8785d5a","witness":"lam1=1, lam2=0, q1=1, p1=0, q2=0, p2=1 (0 != 1)"}`

Skeptic refuted `V42_EP1_FROZEN_SESSION1_PRIOR`: `DYN_g7_session2_wedge(lam1, lam2, q1, p1, q2, p2) == lam1 * (q1 * p2 - p1 * q2)` at witness `lam1=1, lam2=0, q1=1, p1=0, q2=0, p2=1 (0 != 1)`.

---

### `JRN-0269` — Refuted V42_EP1_SYMMETRY_BLIND_PRIOR

- **Cycle:** `CYCLE-V4.2-DRP5-SIMD-MCP` | **Volume:** `VOL-II_FAILURES` | **Seq:** `269`
- **Valid Time:** `2026-12-25T14:36:27Z` | **Tx Time:** `2026-12-25T14:36:27Z`
- **Merkle Link:** `761c36ab3126` → `12bc0a62543b`
- **Metadata:** `{"failure_mode":"SCAR_GUIDED_SKEPTIC_REFUTATION","rejected_expr":"DYN_g7_session2_wedge(lam1, lam2, q1, p1, q2, p2) == (lam2 * lam2) * (q1 * p2 - p1 * q2)","residual_id":"V42_EP1_SYMMETRY_BLIND_PRIOR","scar_hint":"V41_EP1_UNSCALED_CONSERVATION","sha256":"92f032f6d8b3c16e2d26c4f7a642d480a08ccdc5c737a6ede076dfb8fdc95c54","witness":"lam1=0, lam2=1, q1=1, p1=0, q2=0, p2=1 (0 != 1)"}`

Skeptic refuted `V42_EP1_SYMMETRY_BLIND_PRIOR`: `DYN_g7_session2_wedge(lam1, lam2, q1, p1, q2, p2) == (lam2 * lam2) * (q1 * p2 - p1 * q2)` at witness `lam1=0, lam2=1, q1=1, p1=0, q2=0, p2=1 (0 != 1)`.

---

### `JRN-0270` — Refuted V42_EP1_SIGN_FLIP_SWAP_PRIOR

- **Cycle:** `CYCLE-V4.2-DRP5-SIMD-MCP` | **Volume:** `VOL-II_FAILURES` | **Seq:** `270`
- **Valid Time:** `2026-12-25T14:36:27Z` | **Tx Time:** `2026-12-25T14:36:27Z`
- **Merkle Link:** `12bc0a62543b` → `2ffccd19f1da`
- **Metadata:** `{"failure_mode":"SCAR_GUIDED_SKEPTIC_REFUTATION","rejected_expr":"DYN_g7_session2_swap(lam1, lam2, q1, p1, q2, p2) == DYN_g7_session2_wedge(lam1, lam2, q1, p1, q2, p2)","residual_id":"V42_EP1_SIGN_FLIP_SWAP_PRIOR","scar_hint":"V41_EP1_UNSCALED_CONSERVATION","sha256":"96dfd197ce7920fed3000dee5669159f119704f33b1e9f6f9b289bb8d9a29a4c","witness":"lam1=1, lam2=1, q1=1, p1=0, q2=0, p2=1 (-1 != 1)"}`

Skeptic refuted `V42_EP1_SIGN_FLIP_SWAP_PRIOR`: `DYN_g7_session2_swap(lam1, lam2, q1, p1, q2, p2) == DYN_g7_session2_wedge(lam1, lam2, q1, p1, q2, p2)` at witness `lam1=1, lam2=1, q1=1, p1=0, q2=0, p2=1 (-1 != 1)`.

---

### `JRN-0271` — Refuted V42_EP1_UNSCALED_COMMUTE_PRIOR

- **Cycle:** `CYCLE-V4.2-DRP5-SIMD-MCP` | **Volume:** `VOL-II_FAILURES` | **Seq:** `271`
- **Valid Time:** `2026-12-25T14:36:27Z` | **Tx Time:** `2026-12-25T14:36:27Z`
- **Merkle Link:** `2ffccd19f1da` → `65085ad509d1`
- **Metadata:** `{"failure_mode":"SCAR_GUIDED_SKEPTIC_REFUTATION","rejected_expr":"DYN_g7_session2_commute(lam1, lam2, q1, p1, q2, p2) == (q1 * p2 - p1 * q2)","residual_id":"V42_EP1_UNSCALED_COMMUTE_PRIOR","scar_hint":"V41_EP1_UNSCALED_CONSERVATION","sha256":"854a15a9d26888be8b4b08ea60ff740d9508591d0ca182df6e911bbb76f81e35","witness":"lam1=0, lam2=0, q1=1, p1=0, q2=0, p2=1 (0 != 1)"}`

Skeptic refuted `V42_EP1_UNSCALED_COMMUTE_PRIOR`: `DYN_g7_session2_commute(lam1, lam2, q1, p1, q2, p2) == (q1 * p2 - p1 * q2)` at witness `lam1=0, lam2=0, q1=1, p1=0, q2=0, p2=1 (0 != 1)`.

---

### `JRN-0272` — Refuted V42_EP1_QUADRATIC_SEMIGROUP_PRIOR

- **Cycle:** `CYCLE-V4.2-DRP5-SIMD-MCP` | **Volume:** `VOL-II_FAILURES` | **Seq:** `272`
- **Valid Time:** `2026-12-25T14:36:27Z` | **Tx Time:** `2026-12-25T14:36:27Z`
- **Merkle Link:** `65085ad509d1` → `b8ed0e8b0d8a`
- **Metadata:** `{"failure_mode":"SCAR_GUIDED_SKEPTIC_REFUTATION","rejected_expr":"DYN_g7_session2_wedge(lam1, lam2, q1, p1, q2, p2) == (lam1 * lam1 * lam2 * lam2) * (q1 * p2 - p1 * q2)","residual_id":"V42_EP1_QUADRATIC_SEMIGROUP_PRIOR","scar_hint":"V41_EP1_UNSCALED_CONSERVATION","sha256":"b11ba7b3e3b9c535008e9a5c164a7af0fde98550e6be816006b31eb69d94c66d","witness":"lam1=1, lam2=2, q1=1, p1=0, q2=0, p2=1 (2 != 4)"}`

Skeptic refuted `V42_EP1_QUADRATIC_SEMIGROUP_PRIOR`: `DYN_g7_session2_wedge(lam1, lam2, q1, p1, q2, p2) == (lam1 * lam1 * lam2 * lam2) * (q1 * p2 - p1 * q2)` at witness `lam1=1, lam2=2, q1=1, p1=0, q2=0, p2=1 (2 != 4)`.

---

### `JRN-0281` — Refuted V43_ADDITIVE_3SESSION_PRIOR

- **Cycle:** `CYCLE-V4.3-LEASE-BUS-WATCH` | **Volume:** `VOL-II_FAILURES` | **Seq:** `281`
- **Valid Time:** `2026-12-25T16:06:20Z` | **Tx Time:** `2026-12-25T16:06:20Z`
- **Merkle Link:** `a9edc0a5ddde` → `3679e4036276`
- **Metadata:** `{"failure_mode":"SCAR_GUIDED_SKEPTIC_REFUTATION","rejected_expr":"DYN_g8_session3_wedge(lam1, lam2, lam3, q1, p1, q2, p2) == (lam1 + lam2 + lam3) * (q1 * p2 - p1 * q2)","residual_id":"V43_ADDITIVE_3SESSION_PRIOR","scar_hint":"V42_EP1_ADDITIVE_SEMIGROUP_PRIOR","sha256":"2e1a547361602ab3a40b36b7a4c7f884701e3016c72da0280758e14adaa5d24b","witness":"lam1=0, lam2=0, lam3=1, q1=1, p1=0, q2=0, p2=1 (0 != 1)"}`

Skeptic refuted `V43_ADDITIVE_3SESSION_PRIOR`: `DYN_g8_session3_wedge(lam1, lam2, lam3, q1, p1, q2, p2) == (lam1 + lam2 + lam3) * (q1 * p2 - p1 * q2)` at witness `lam1=0, lam2=0, lam3=1, q1=1, p1=0, q2=0, p2=1 (0 != 1)`.

---

### `JRN-0282` — Refuted V43_NONASSOC_SIGN_PRIOR

- **Cycle:** `CYCLE-V4.3-LEASE-BUS-WATCH` | **Volume:** `VOL-II_FAILURES` | **Seq:** `282`
- **Valid Time:** `2026-12-25T16:06:20Z` | **Tx Time:** `2026-12-25T16:06:20Z`
- **Merkle Link:** `3679e4036276` → `b773a56169ab`
- **Metadata:** `{"failure_mode":"SCAR_GUIDED_SKEPTIC_REFUTATION","rejected_expr":"DYN_g8_assoc_right_wedge(lam1, lam2, lam3, q1, p1, q2, p2) == -DYN_g8_session3_wedge(lam1, lam2, lam3, q1, p1, q2, p2)","residual_id":"V43_NONASSOC_SIGN_PRIOR","scar_hint":"V42_EP1_ADDITIVE_SEMIGROUP_PRIOR","sha256":"264f6d4ef0dbdc8e1223a76c482d27ba8fbf40f504ab24f18d2871140e910826","witness":"lam1=1, lam2=1, lam3=1, q1=1, p1=0, q2=0, p2=1 (1 != -1)"}`

Skeptic refuted `V43_NONASSOC_SIGN_PRIOR`: `DYN_g8_assoc_right_wedge(lam1, lam2, lam3, q1, p1, q2, p2) == -DYN_g8_session3_wedge(lam1, lam2, lam3, q1, p1, q2, p2)` at witness `lam1=1, lam2=1, lam3=1, q1=1, p1=0, q2=0, p2=1 (1 != -1)`.

---

### `JRN-0283` — Refuted V43_IGNORED_SESSION3_PRIOR

- **Cycle:** `CYCLE-V4.3-LEASE-BUS-WATCH` | **Volume:** `VOL-II_FAILURES` | **Seq:** `283`
- **Valid Time:** `2026-12-25T16:06:20Z` | **Tx Time:** `2026-12-25T16:06:20Z`
- **Merkle Link:** `b773a56169ab` → `0fe836c9a0ae`
- **Metadata:** `{"failure_mode":"SCAR_GUIDED_SKEPTIC_REFUTATION","rejected_expr":"DYN_g8_session3_wedge(lam1, lam2, lam3, q1, p1, q2, p2) == lam1 * lam2 * (q1 * p2 - p1 * q2)","residual_id":"V43_IGNORED_SESSION3_PRIOR","scar_hint":"V42_EP1_ADDITIVE_SEMIGROUP_PRIOR","sha256":"6c474486d5559fddb18e451054ab7220b483a2581a5c5d15ccac233c885ca95f","witness":"lam1=1, lam2=1, lam3=2, q1=1, p1=0, q2=0, p2=1 (2 != 1)"}`

Skeptic refuted `V43_IGNORED_SESSION3_PRIOR`: `DYN_g8_session3_wedge(lam1, lam2, lam3, q1, p1, q2, p2) == lam1 * lam2 * (q1 * p2 - p1 * q2)` at witness `lam1=1, lam2=1, lam3=2, q1=1, p1=0, q2=0, p2=1 (2 != 1)`.

---

### `JRN-0284` — Refuted V43_SYMMETRIC_SWAP_PRIOR

- **Cycle:** `CYCLE-V4.3-LEASE-BUS-WATCH` | **Volume:** `VOL-II_FAILURES` | **Seq:** `284`
- **Valid Time:** `2026-12-25T16:06:20Z` | **Tx Time:** `2026-12-25T16:06:20Z`
- **Merkle Link:** `0fe836c9a0ae` → `f180b9a4ffe7`
- **Metadata:** `{"failure_mode":"SCAR_GUIDED_SKEPTIC_REFUTATION","rejected_expr":"DYN_g8_swap_wedge(lam1, lam2, lam3, q1, p1, q2, p2) == DYN_g8_session3_wedge(lam1, lam2, lam3, q1, p1, q2, p2)","residual_id":"V43_SYMMETRIC_SWAP_PRIOR","scar_hint":"V42_EP1_ADDITIVE_SEMIGROUP_PRIOR","sha256":"c0721d8ce23fb2545c0faaf5bba3d9792ff1dd41f5e2192f6abb92bee6cffae3","witness":"lam1=1, lam2=1, lam3=1, q1=1, p1=0, q2=0, p2=1 (-1 != 1)"}`

Skeptic refuted `V43_SYMMETRIC_SWAP_PRIOR`: `DYN_g8_swap_wedge(lam1, lam2, lam3, q1, p1, q2, p2) == DYN_g8_session3_wedge(lam1, lam2, lam3, q1, p1, q2, p2)` at witness `lam1=1, lam2=1, lam3=1, q1=1, p1=0, q2=0, p2=1 (-1 != 1)`.

---

### `JRN-0293` — Refuted G9_ADDITIVE_CHAIN_PRIOR

- **Cycle:** `CYCLE-V4.4-MAIDEN-LINK1` | **Volume:** `VOL-II_FAILURES` | **Seq:** `293`
- **Valid Time:** `2026-12-25T16:37:55Z` | **Tx Time:** `2026-12-25T16:37:55Z`
- **Merkle Link:** `0651623cbca0` → `a43b17665dab`
- **Metadata:** `{"failure_mode":"SCAR_GUIDED_SKEPTIC_REFUTATION","rejected_expr":"DYN_g9_chain4_wedge(lam1, lam2, lam3, q1, p1, q2, p2) == (lam1 + lam2 + lam3) * (q1 * p2 - p1 * q2)","residual_id":"G9_ADDITIVE_CHAIN_PRIOR","scar_hint":"V43_ADDITIVE_3SESSION_PRIOR","sha256":"bb302517c894293f0d9f3f5de320f17d437fd00c188d20291169bcbb6015ff8b","witness":"lam1=0, lam2=0, lam3=1, q1=1, p1=0, q2=0, p2=1 (0 != 1)"}`

Skeptic refuted `G9_ADDITIVE_CHAIN_PRIOR`: `DYN_g9_chain4_wedge(lam1, lam2, lam3, q1, p1, q2, p2) == (lam1 + lam2 + lam3) * (q1 * p2 - p1 * q2)` at witness `lam1=0, lam2=0, lam3=1, q1=1, p1=0, q2=0, p2=1 (0 != 1)`.

---

### `JRN-0294` — Refuted G9_BLOCK_SIGN_FLIP_PRIOR

- **Cycle:** `CYCLE-V4.4-MAIDEN-LINK1` | **Volume:** `VOL-II_FAILURES` | **Seq:** `294`
- **Valid Time:** `2026-12-25T16:37:55Z` | **Tx Time:** `2026-12-25T16:37:55Z`
- **Merkle Link:** `a43b17665dab` → `1897a8003881`
- **Metadata:** `{"failure_mode":"SCAR_GUIDED_SKEPTIC_REFUTATION","rejected_expr":"DYN_g9_block4_wedge(lam1, lam2, lam3, q1, p1, q2, p2) == -DYN_g9_chain4_wedge(lam1, lam2, lam3, q1, p1, q2, p2)","residual_id":"G9_BLOCK_SIGN_FLIP_PRIOR","scar_hint":"V43_ADDITIVE_3SESSION_PRIOR","sha256":"b2c6760c722c2fe93549801e05fb3caca0a43a5359d9a8ccde7b35b1ada65ba6","witness":"lam1=1, lam2=1, lam3=1, q1=1, p1=0, q2=0, p2=1 (1 != -1)"}`

Skeptic refuted `G9_BLOCK_SIGN_FLIP_PRIOR`: `DYN_g9_block4_wedge(lam1, lam2, lam3, q1, p1, q2, p2) == -DYN_g9_chain4_wedge(lam1, lam2, lam3, q1, p1, q2, p2)` at witness `lam1=1, lam2=1, lam3=1, q1=1, p1=0, q2=0, p2=1 (1 != -1)`.

---

### `JRN-0295` — Refuted G9_TRUNCATED_TAIL_PRIOR

- **Cycle:** `CYCLE-V4.4-MAIDEN-LINK1` | **Volume:** `VOL-II_FAILURES` | **Seq:** `295`
- **Valid Time:** `2026-12-25T16:37:55Z` | **Tx Time:** `2026-12-25T16:37:55Z`
- **Merkle Link:** `1897a8003881` → `fc36f0426d0a`
- **Metadata:** `{"failure_mode":"SCAR_GUIDED_SKEPTIC_REFUTATION","rejected_expr":"DYN_g9_chain4_wedge(lam1, lam2, lam3, q1, p1, q2, p2) == DYN_g8_session3_wedge(lam1, lam2, lam3, q1, p1, q2, p2)","residual_id":"G9_TRUNCATED_TAIL_PRIOR","scar_hint":"V43_ADDITIVE_3SESSION_PRIOR","sha256":"60daf8bcaf8d3addc4dadfe850f084b7f5fc27c952868ad14af31f04f9758907","witness":"lam1=1, lam2=1, lam3=2, q1=1, p1=0, q2=0, p2=1 (4 != 2)"}`

Skeptic refuted `G9_TRUNCATED_TAIL_PRIOR`: `DYN_g9_chain4_wedge(lam1, lam2, lam3, q1, p1, q2, p2) == DYN_g8_session3_wedge(lam1, lam2, lam3, q1, p1, q2, p2)` at witness `lam1=1, lam2=1, lam3=2, q1=1, p1=0, q2=0, p2=1 (4 != 2)`.

---

### `JRN-0296` — Refuted G9_SYMMETRIC_EXTERIOR_PRIOR

- **Cycle:** `CYCLE-V4.4-MAIDEN-LINK1` | **Volume:** `VOL-II_FAILURES` | **Seq:** `296`
- **Valid Time:** `2026-12-25T16:37:55Z` | **Tx Time:** `2026-12-25T16:37:55Z`
- **Merkle Link:** `fc36f0426d0a` → `732a63bcc900`
- **Metadata:** `{"failure_mode":"SCAR_GUIDED_SKEPTIC_REFUTATION","rejected_expr":"DYN_g9_swap4_wedge(lam1, lam2, lam3, q1, p1, q2, p2) == DYN_g9_chain4_wedge(lam1, lam2, lam3, q1, p1, q2, p2)","residual_id":"G9_SYMMETRIC_EXTERIOR_PRIOR","scar_hint":"V43_ADDITIVE_3SESSION_PRIOR","sha256":"77d395405822db77db17b3d2ea7d64803be093f86a4a086707e9f28a8aae6a44","witness":"lam1=1, lam2=1, lam3=1, q1=1, p1=0, q2=0, p2=1 (-1 != 1)"}`

Skeptic refuted `G9_SYMMETRIC_EXTERIOR_PRIOR`: `DYN_g9_swap4_wedge(lam1, lam2, lam3, q1, p1, q2, p2) == DYN_g9_chain4_wedge(lam1, lam2, lam3, q1, p1, q2, p2)` at witness `lam1=1, lam2=1, lam3=1, q1=1, p1=0, q2=0, p2=1 (-1 != 1)`.

---

### `JRN-0305` — Refuted G10_ADDITIVE_CHAIN_PRIOR

- **Cycle:** `CYCLE-V4.5-MAIDEN-LINK2` | **Volume:** `VOL-II_FAILURES` | **Seq:** `305`
- **Valid Time:** `2026-12-25T16:43:23Z` | **Tx Time:** `2026-12-25T16:43:23Z`
- **Merkle Link:** `4c3bada15caf` → `350f9bc700d3`
- **Metadata:** `{"failure_mode":"SCAR_GUIDED_SKEPTIC_REFUTATION","rejected_expr":"DYN_g10_chain5_wedge(lam1, lam2, lam3, q1, p1, q2, p2) == (lam1 + lam2 + lam3) * (q1 * p2 - p1 * q2)","residual_id":"G10_ADDITIVE_CHAIN_PRIOR","scar_hint":"G9_ADDITIVE_CHAIN_PRIOR","sha256":"7e1066cb23d3449527a6e793726334aadfd242fa22de962f19007d77976d3c00","witness":"lam1=0, lam2=0, lam3=1, q1=1, p1=0, q2=0, p2=1 (0 != 1)"}`

Skeptic refuted `G10_ADDITIVE_CHAIN_PRIOR`: `DYN_g10_chain5_wedge(lam1, lam2, lam3, q1, p1, q2, p2) == (lam1 + lam2 + lam3) * (q1 * p2 - p1 * q2)` at witness `lam1=0, lam2=0, lam3=1, q1=1, p1=0, q2=0, p2=1 (0 != 1)`.

---

### `JRN-0306` — Refuted G10_BLOCK_SIGN_FLIP_PRIOR

- **Cycle:** `CYCLE-V4.5-MAIDEN-LINK2` | **Volume:** `VOL-II_FAILURES` | **Seq:** `306`
- **Valid Time:** `2026-12-25T16:43:23Z` | **Tx Time:** `2026-12-25T16:43:23Z`
- **Merkle Link:** `350f9bc700d3` → `2b4cbbe46c73`
- **Metadata:** `{"failure_mode":"SCAR_GUIDED_SKEPTIC_REFUTATION","rejected_expr":"DYN_g10_block5_wedge(lam1, lam2, lam3, q1, p1, q2, p2) == -DYN_g10_chain5_wedge(lam1, lam2, lam3, q1, p1, q2, p2)","residual_id":"G10_BLOCK_SIGN_FLIP_PRIOR","scar_hint":"G9_ADDITIVE_CHAIN_PRIOR","sha256":"94000a711d626540b77db71c7f80145ee93a4b55200ebb17552614b1f8514fff","witness":"lam1=1, lam2=1, lam3=1, q1=1, p1=0, q2=0, p2=1 (1 != -1)"}`

Skeptic refuted `G10_BLOCK_SIGN_FLIP_PRIOR`: `DYN_g10_block5_wedge(lam1, lam2, lam3, q1, p1, q2, p2) == -DYN_g10_chain5_wedge(lam1, lam2, lam3, q1, p1, q2, p2)` at witness `lam1=1, lam2=1, lam3=1, q1=1, p1=0, q2=0, p2=1 (1 != -1)`.

---

### `JRN-0307` — Refuted G10_TRUNCATED_TAIL_PRIOR

- **Cycle:** `CYCLE-V4.5-MAIDEN-LINK2` | **Volume:** `VOL-II_FAILURES` | **Seq:** `307`
- **Valid Time:** `2026-12-25T16:43:23Z` | **Tx Time:** `2026-12-25T16:43:23Z`
- **Merkle Link:** `2b4cbbe46c73` → `9960ea89603f`
- **Metadata:** `{"failure_mode":"SCAR_GUIDED_SKEPTIC_REFUTATION","rejected_expr":"DYN_g10_chain5_wedge(lam1, lam2, lam3, q1, p1, q2, p2) == DYN_g9_chain4_wedge(lam1, lam2, lam3, q1, p1, q2, p2)","residual_id":"G10_TRUNCATED_TAIL_PRIOR","scar_hint":"G9_ADDITIVE_CHAIN_PRIOR","sha256":"9154faae88e370e33a03c0224271d1b4ed41abba4130a9f51d0c159b61408fa9","witness":"lam1=1, lam2=2, lam3=1, q1=1, p1=0, q2=0, p2=1 (4 != 2)"}`

Skeptic refuted `G10_TRUNCATED_TAIL_PRIOR`: `DYN_g10_chain5_wedge(lam1, lam2, lam3, q1, p1, q2, p2) == DYN_g9_chain4_wedge(lam1, lam2, lam3, q1, p1, q2, p2)` at witness `lam1=1, lam2=2, lam3=1, q1=1, p1=0, q2=0, p2=1 (4 != 2)`.

---

### `JRN-0308` — Refuted G10_SYMMETRIC_EXTERIOR_PRIOR

- **Cycle:** `CYCLE-V4.5-MAIDEN-LINK2` | **Volume:** `VOL-II_FAILURES` | **Seq:** `308`
- **Valid Time:** `2026-12-25T16:43:23Z` | **Tx Time:** `2026-12-25T16:43:23Z`
- **Merkle Link:** `9960ea89603f` → `01ad492ca939`
- **Metadata:** `{"failure_mode":"SCAR_GUIDED_SKEPTIC_REFUTATION","rejected_expr":"DYN_g10_swap5_wedge(lam1, lam2, lam3, q1, p1, q2, p2) == DYN_g10_chain5_wedge(lam1, lam2, lam3, q1, p1, q2, p2)","residual_id":"G10_SYMMETRIC_EXTERIOR_PRIOR","scar_hint":"G9_ADDITIVE_CHAIN_PRIOR","sha256":"3f990cfc60ebfa234350f1966994000b98d39cfb08fde5c607b2fa4a95e59a7b","witness":"lam1=1, lam2=1, lam3=1, q1=1, p1=0, q2=0, p2=1 (-1 != 1)"}`

Skeptic refuted `G10_SYMMETRIC_EXTERIOR_PRIOR`: `DYN_g10_swap5_wedge(lam1, lam2, lam3, q1, p1, q2, p2) == DYN_g10_chain5_wedge(lam1, lam2, lam3, q1, p1, q2, p2)` at witness `lam1=1, lam2=1, lam3=1, q1=1, p1=0, q2=0, p2=1 (-1 != 1)`.

---

### `JRN-0317` — Vetoed PLAN-50_RECURSIVE_CHAIN6_SEMIGROUP_CLOSURE (Rank-42 Spectral Treadmill)

- **Cycle:** `CYCLE-V5.0-GRADIENT-WORLD-MODEL` | **Volume:** `VOL-II_FAILURES` | **Seq:** `317`
- **Valid Time:** `2026-12-25T22:05:46Z` | **Tx Time:** `2026-12-25T22:05:46Z`
- **Merkle Link:** `e914cfca17d8` → `f4990268f1ec`
- **Metadata:** `{"failure_mode":"SPECTRAL_INNOVATION_TREADMILL_VETO","plan_id":"PLAN-50_RECURSIVE_CHAIN6_SEMIGROUP_CLOSURE","residual_id":"PLAN-50_RANK42_TREADMILL_VETO","unmined_tombstones":0,"witness":"Rank-42 plateau across 275->342 writes; E_innov(Gen-11)=0.0164 < tau_innov=0.1595 < E_innov(pivot)=1.0000"}`

Autonomously vetoed `PLAN-50_RECURSIVE_CHAIN6_SEMIGROUP_CLOSURE` via `SpectralInnovationGovernor` and immediately mined the residual into orthogonal `Im(P_novel)` continuous prequential world-modeling (`unmined_tombstones=0`). Witness: `Rank-42 plateau across 275->342 writes; E_innov(Gen-11)=0.0164 < tau_innov=0.1595 < E_innov(pivot)=1.0000`.

---

### `JRN-0318` — Refuted V50_UNBOUNDED_POLY_MEMORY_PRIOR

- **Cycle:** `CYCLE-V5.0-GRADIENT-WORLD-MODEL` | **Volume:** `VOL-II_FAILURES` | **Seq:** `318`
- **Valid Time:** `2026-12-25T22:05:46Z` | **Tx Time:** `2026-12-25T22:05:46Z`
- **Merkle Link:** `f4990268f1ec` → `6c10bee0c970`
- **Metadata:** `{"failure_mode":"VILLE_PREQUENTIAL_REFUTATION","rejected_expr":"s_bw_next == s_bw + u_mem * u_mem * u_mem","residual_id":"V50_UNBOUNDED_POLY_MEMORY_PRIOR","scar_hint":"PLAN-50_RANK42_TREADMILL_VETO","sha256":"0caf174711536228","witness":"channel=s_bw, dense_vs_sparse_bits=+337.73b, ville_log2=39.94b (Dense degree-3 polynomial blows up out-of-sample prequential NLL)"}`

Ville prequential refutation of `V50_UNBOUNDED_POLY_MEMORY_PRIOR`: `s_bw_next == s_bw + u_mem * u_mem * u_mem` (channel=s_bw, dense_vs_sparse_bits=+337.73b, ville_log2=39.94b (Dense degree-3 polynomial blows up out-of-sample prequential NLL)).

---

### `JRN-0319` — Refuted V50_LINEAR_BRANCH_DRAG_PRIOR

- **Cycle:** `CYCLE-V5.0-GRADIENT-WORLD-MODEL` | **Volume:** `VOL-II_FAILURES` | **Seq:** `319`
- **Valid Time:** `2026-12-25T22:05:46Z` | **Tx Time:** `2026-12-25T22:05:46Z`
- **Merkle Link:** `6c10bee0c970` → `f15cd8642439`
- **Metadata:** `{"failure_mode":"VILLE_PREQUENTIAL_REFUTATION","rejected_expr":"s_ent_next == s_ent + u_br","residual_id":"V50_LINEAR_BRANCH_DRAG_PRIOR","scar_hint":"PLAN-50_RANK42_TREADMILL_VETO","sha256":"0a47d848e844a1e8","witness":"channel=s_ent, dense_vs_sparse_bits=+267.85b, ville_log2=82.94b (Monotonic linear drag ignores binary-entropy downturn past p=0.5)"}`

Ville prequential refutation of `V50_LINEAR_BRANCH_DRAG_PRIOR`: `s_ent_next == s_ent + u_br` (channel=s_ent, dense_vs_sparse_bits=+267.85b, ville_log2=82.94b (Monotonic linear drag ignores binary-entropy downturn past p=0.5)).

---

### `JRN-0320` — Refuted V50_UNCOUPLED_ADDITIVE_PIPELINE_PRIOR

- **Cycle:** `CYCLE-V5.0-GRADIENT-WORLD-MODEL` | **Volume:** `VOL-II_FAILURES` | **Seq:** `320`
- **Valid Time:** `2026-12-25T22:05:46Z` | **Tx Time:** `2026-12-25T22:05:46Z`
- **Merkle Link:** `f15cd8642439` → `523c2c7a1456`
- **Metadata:** `{"failure_mode":"VILLE_PREQUENTIAL_REFUTATION","rejected_expr":"s_lat_next == s_bw + s_ent","residual_id":"V50_UNCOUPLED_ADDITIVE_PIPELINE_PRIOR","scar_hint":"PLAN-50_RANK42_TREADMILL_VETO","sha256":"7269b46ca2eabddb","witness":"channel=s_lat, dense_vs_sparse_bits=+278.08b, ville_log2=37.09b (Uncoupled additive baseline fails Ville supermartingale test under contention)"}`

Ville prequential refutation of `V50_UNCOUPLED_ADDITIVE_PIPELINE_PRIOR`: `s_lat_next == s_bw + s_ent` (channel=s_lat, dense_vs_sparse_bits=+278.08b, ville_log2=37.09b (Uncoupled additive baseline fails Ville supermartingale test under contention)).

---

### `JRN-0331` — Refuted V51_LINEAR_ARX_MEMORY_KNEE_REFUTED (Active Knee Out-of-Sample)

- **Cycle:** `CYCLE-V5.1-ACTIVE-MPC` | **Volume:** `VOL-II_FAILURES` | **Seq:** `331`
- **Valid Time:** `2026-12-25T22:53:22Z` | **Tx Time:** `2026-12-25T22:53:22Z`
- **Merkle Link:** `39fe9c862e92` → `0a47317062e7`
- **Metadata:** `{"failure_mode":"ACTIVE_MPC_KNEE_PREQUENTIAL_REFUTATION","rejected_expr":"s_bw_next == a + b * s_bw + c * u_mem","residual_id":"V51_LINEAR_ARX_MEMORY_KNEE_REFUTED","scar_hint":"PLAN-52_ACTIVE_FISHER_MPC_KNEE","sha256":"29b85f7161609506","unmined_tombstones":0,"witness":"channel=s_bw, arx_vs_selected_bits=+28.60b, arx_mse=0.0306 vs selected_mse=0.0166, dense_penalty=+127.47b"}`

Active-MPC prequential refutation of `V51_LINEAR_ARX_MEMORY_KNEE_REFUTED`: `s_bw_next == a + b * s_bw + c * u_mem` (channel=s_bw, arx_vs_selected_bits=+28.60b, arx_mse=0.0306 vs selected_mse=0.0166, dense_penalty=+127.47b). `unmined_tombstones=0`.

---

### `JRN-0332` — Refuted V51_LINEAR_ARX_BRANCH_ENTROPY_REFUTED (Active Knee Out-of-Sample)

- **Cycle:** `CYCLE-V5.1-ACTIVE-MPC` | **Volume:** `VOL-II_FAILURES` | **Seq:** `332`
- **Valid Time:** `2026-12-25T22:53:22Z` | **Tx Time:** `2026-12-25T22:53:22Z`
- **Merkle Link:** `0a47317062e7` → `9d1346ff99ae`
- **Metadata:** `{"failure_mode":"ACTIVE_MPC_KNEE_PREQUENTIAL_REFUTATION","rejected_expr":"s_ent_next == a + b * s_ent + c * u_br","residual_id":"V51_LINEAR_ARX_BRANCH_ENTROPY_REFUTED","scar_hint":"PLAN-52_ACTIVE_FISHER_MPC_KNEE","sha256":"8005ecfab37a0626","unmined_tombstones":0,"witness":"channel=s_ent, arx_vs_selected_bits=+127.70b, arx_mse=0.0152 vs selected_mse=0.0006, dense_penalty=+148.12b"}`

Active-MPC prequential refutation of `V51_LINEAR_ARX_BRANCH_ENTROPY_REFUTED`: `s_ent_next == a + b * s_ent + c * u_br` (channel=s_ent, arx_vs_selected_bits=+127.70b, arx_mse=0.0152 vs selected_mse=0.0006, dense_penalty=+148.12b). `unmined_tombstones=0`.

---

### `JRN-0333` — Refuted V51_LINEAR_ARX_COUPLED_PIPELINE_REFUTED (Active Knee Out-of-Sample)

- **Cycle:** `CYCLE-V5.1-ACTIVE-MPC` | **Volume:** `VOL-II_FAILURES` | **Seq:** `333`
- **Valid Time:** `2026-12-25T22:53:22Z` | **Tx Time:** `2026-12-25T22:53:22Z`
- **Merkle Link:** `9d1346ff99ae` → `6a54d64a8a66`
- **Metadata:** `{"failure_mode":"ACTIVE_MPC_KNEE_PREQUENTIAL_REFUTATION","rejected_expr":"s_lat_next == a + b * s_lat + c * u_mem","residual_id":"V51_LINEAR_ARX_COUPLED_PIPELINE_REFUTED","scar_hint":"PLAN-52_ACTIVE_FISHER_MPC_KNEE","sha256":"b29e25fedb417fe8","unmined_tombstones":0,"witness":"channel=s_lat, arx_vs_selected_bits=+65.14b, arx_mse=0.0113 vs selected_mse=0.0027, dense_penalty=+120.64b"}`

Active-MPC prequential refutation of `V51_LINEAR_ARX_COUPLED_PIPELINE_REFUTED`: `s_lat_next == a + b * s_lat + c * u_mem` (channel=s_lat, arx_vs_selected_bits=+65.14b, arx_mse=0.0113 vs selected_mse=0.0027, dense_penalty=+120.64b). `unmined_tombstones=0`.

---

### `JRN-0342` — Refuted V52_ADDITIVE_UNCOUPLED_S_BW_REFUTED (Post-Shift Cross-Coupled Out-of-Sample)

- **Cycle:** `CYCLE-V5.2-REGIME-TRANSFER` | **Volume:** `VOL-II_FAILURES` | **Seq:** `342`
- **Valid Time:** `2026-12-26T02:23:49Z` | **Tx Time:** `2026-12-26T02:23:49Z`
- **Merkle Link:** `089edbab086b` → `f78bece3eeee`
- **Metadata:** `{"failure_mode":"ADDITIVE_UNCOUPLED_REGIME_REFUTATION","rejected_expr":"s_bw_next == additive_separable(1.0, s_bw, ((u_mem - 0.5500) if (u_mem > 0.5500) else 0.0), u_br * (1.0 - u_br))","residual_id":"V52_ADDITIVE_UNCOUPLED_S_BW_REFUTED","scar_hint":"PLAN-53_CROSS_CHANNEL_CONTENTION","sha256":"cd9ec582a0bdba63","unmined_tombstones":0,"witness":"channel=s_bw, uncoupled_vs_coupled_bits=+9.89b, uncoupled_mse=0.9611 vs coupled_mse=0.8365"}`

Dual-Control prequential refutation of `V52_ADDITIVE_UNCOUPLED_S_BW_REFUTED`: `s_bw_next == additive_separable(1.0, s_bw, ((u_mem - 0.5500) if (u_mem > 0.5500) else 0.0), u_br * (1.0 - u_br))` (channel=s_bw, uncoupled_vs_coupled_bits=+9.89b, uncoupled_mse=0.9611 vs coupled_mse=0.8365). `unmined_tombstones=0`.

---

### `JRN-0343` — Refuted V52_FROZEN_REGIME_S_BW_REFUTED (Post-Shift Cross-Coupled Out-of-Sample)

- **Cycle:** `CYCLE-V5.2-REGIME-TRANSFER` | **Volume:** `VOL-II_FAILURES` | **Seq:** `343`
- **Valid Time:** `2026-12-26T02:23:49Z` | **Tx Time:** `2026-12-26T02:23:49Z`
- **Merkle Link:** `f78bece3eeee` → `c84155c75017`
- **Metadata:** `{"failure_mode":"FROZEN_REGIME_MPC_SHIFT_REFUTATION","rejected_expr":"s_bw_next == frozen_pre_shift_v51(s_bw, u_mem, u_br)","residual_id":"V52_FROZEN_REGIME_S_BW_REFUTED","scar_hint":"PLAN-53_UNANNOUNCED_REGIME_SHIFT","sha256":"2eb3a633371c3158","unmined_tombstones":0,"witness":"channel=s_bw, frozen_vs_adaptive_bits=+245.66b, frozen_mse=2.5587 vs adaptive_mse=0.8365"}`

Dual-Control prequential refutation of `V52_FROZEN_REGIME_S_BW_REFUTED`: `s_bw_next == frozen_pre_shift_v51(s_bw, u_mem, u_br)` (channel=s_bw, frozen_vs_adaptive_bits=+245.66b, frozen_mse=2.5587 vs adaptive_mse=0.8365). `unmined_tombstones=0`.

---

### `JRN-0344` — Refuted V52_ADDITIVE_UNCOUPLED_S_ENT_REFUTED (Post-Shift Cross-Coupled Out-of-Sample)

- **Cycle:** `CYCLE-V5.2-REGIME-TRANSFER` | **Volume:** `VOL-II_FAILURES` | **Seq:** `344`
- **Valid Time:** `2026-12-26T02:23:49Z` | **Tx Time:** `2026-12-26T02:23:49Z`
- **Merkle Link:** `c84155c75017` → `f9abf98e1c73`
- **Metadata:** `{"failure_mode":"ADDITIVE_UNCOUPLED_REGIME_REFUTATION","rejected_expr":"s_ent_next == additive_separable(1.0, s_ent, u_br * (1.0 - u_br))","residual_id":"V52_ADDITIVE_UNCOUPLED_S_ENT_REFUTED","scar_hint":"PLAN-53_CROSS_CHANNEL_CONTENTION","sha256":"ea90dfe6f83fe33b","unmined_tombstones":0,"witness":"channel=s_ent, uncoupled_vs_coupled_bits=+39.49b, uncoupled_mse=0.0219 vs coupled_mse=0.0115"}`

Dual-Control prequential refutation of `V52_ADDITIVE_UNCOUPLED_S_ENT_REFUTED`: `s_ent_next == additive_separable(1.0, s_ent, u_br * (1.0 - u_br))` (channel=s_ent, uncoupled_vs_coupled_bits=+39.49b, uncoupled_mse=0.0219 vs coupled_mse=0.0115). `unmined_tombstones=0`.

---

### `JRN-0345` — Refuted V52_FROZEN_REGIME_S_ENT_REFUTED (Post-Shift Cross-Coupled Out-of-Sample)

- **Cycle:** `CYCLE-V5.2-REGIME-TRANSFER` | **Volume:** `VOL-II_FAILURES` | **Seq:** `345`
- **Valid Time:** `2026-12-26T02:23:49Z` | **Tx Time:** `2026-12-26T02:23:49Z`
- **Merkle Link:** `f9abf98e1c73` → `e301f7e78ca5`
- **Metadata:** `{"failure_mode":"FROZEN_REGIME_MPC_SHIFT_REFUTATION","rejected_expr":"s_ent_next == frozen_pre_shift_v51(s_ent, u_mem, u_br)","residual_id":"V52_FROZEN_REGIME_S_ENT_REFUTED","scar_hint":"PLAN-53_UNANNOUNCED_REGIME_SHIFT","sha256":"e37ac0d7c8aa3173","unmined_tombstones":0,"witness":"channel=s_ent, frozen_vs_adaptive_bits=+558.17b, frozen_mse=0.0563 vs adaptive_mse=0.0115"}`

Dual-Control prequential refutation of `V52_FROZEN_REGIME_S_ENT_REFUTED`: `s_ent_next == frozen_pre_shift_v51(s_ent, u_mem, u_br)` (channel=s_ent, frozen_vs_adaptive_bits=+558.17b, frozen_mse=0.0563 vs adaptive_mse=0.0115). `unmined_tombstones=0`.

---

### `JRN-0346` — Refuted V52_FROZEN_REGIME_S_LAT_REFUTED (Post-Shift Cross-Coupled Out-of-Sample)

- **Cycle:** `CYCLE-V5.2-REGIME-TRANSFER` | **Volume:** `VOL-II_FAILURES` | **Seq:** `346`
- **Valid Time:** `2026-12-26T02:23:49Z` | **Tx Time:** `2026-12-26T02:23:49Z`
- **Merkle Link:** `e301f7e78ca5` → `5ee382d6f3a2`
- **Metadata:** `{"failure_mode":"FROZEN_REGIME_MPC_SHIFT_REFUTATION","rejected_expr":"s_lat_next == frozen_pre_shift_v51(s_lat, u_mem, u_br)","residual_id":"V52_FROZEN_REGIME_S_LAT_REFUTED","scar_hint":"PLAN-53_UNANNOUNCED_REGIME_SHIFT","sha256":"2d13a464b87056f3","unmined_tombstones":0,"witness":"channel=s_lat, frozen_vs_adaptive_bits=+203.88b, frozen_mse=0.1048 vs adaptive_mse=0.0707"}`

Dual-Control prequential refutation of `V52_FROZEN_REGIME_S_LAT_REFUTED`: `s_lat_next == frozen_pre_shift_v51(s_lat, u_mem, u_br)` (channel=s_lat, frozen_vs_adaptive_bits=+203.88b, frozen_mse=0.1048 vs adaptive_mse=0.0707). `unmined_tombstones=0`.

---

### `JRN-0355` — Refuted V53_LATENT_BLIND_MPC_S_BW_REFUTED (POMDP Two-Timescale Out-of-Sample)

- **Cycle:** `CYCLE-V5.3-HIERARCHICAL-MPC` | **Volume:** `VOL-II_FAILURES` | **Seq:** `355`
- **Valid Time:** `2026-12-26T03:06:46Z` | **Tx Time:** `2026-12-26T03:06:46Z`
- **Merkle Link:** `ce41c36c5bba` → `e82c1cc4fe25`
- **Metadata:** `{"failure_mode":"LATENT_BLIND_FAST_ONLY_MPC_REFUTATION","rejected_expr":"s_bw_next == latent_blind_fast_only(1.0, s_bw, ((u_mem - 0.5500) if (u_mem > 0.5500) else 0.0), u_br * (1.0 - u_br), ((u_mem - 0.5500) if (u_mem > 0.5500) else 0.0) * u_br * (1.0 - u_br))","residual_id":"V53_LATENT_BLIND_MPC_S_BW_REFUTED","scar_hint":"PLAN-54_POMDP_HIDDEN_SLOW_CONTENTION","sha256":"6238ace8f03e638e","unmined_tombstones":0,"witness":"channel=s_bw, blind_vs_observer_bits=+2.81b, blind_mse=0.8834 vs observer_mse=0.9977"}`

Hierarchical POMDP prequential refutation of `V53_LATENT_BLIND_MPC_S_BW_REFUTED`: `s_bw_next == latent_blind_fast_only(1.0, s_bw, ((u_mem - 0.5500) if (u_mem > 0.5500) else 0.0), u_br * (1.0 - u_br), ((u_mem - 0.5500) if (u_mem > 0.5500) else 0.0) * u_br * (1.0 - u_br))` (channel=s_bw, blind_vs_observer_bits=+2.81b, blind_mse=0.8834 vs observer_mse=0.9977). `unmined_tombstones=0`.

---

### `JRN-0356` — Refuted V53_FIXED_SETPOINT_WINDUP_S_BW_REFUTED (POMDP Two-Timescale Out-of-Sample)

- **Cycle:** `CYCLE-V5.3-HIERARCHICAL-MPC` | **Volume:** `VOL-II_FAILURES` | **Seq:** `356`
- **Valid Time:** `2026-12-26T03:06:46Z` | **Tx Time:** `2026-12-26T03:06:46Z`
- **Merkle Link:** `e82c1cc4fe25` → `4440eca6ad23`
- **Metadata:** `{"failure_mode":"FIXED_SETPOINT_INTEGRATOR_WINDUP_REFUTATION","rejected_expr":"s_bw_next == fixed_setpoint_windup_static(s_bw, u_mem, u_br)","residual_id":"V53_FIXED_SETPOINT_WINDUP_S_BW_REFUTED","scar_hint":"PLAN-54_UNREACHABLE_SETPOINT_WINDUP","sha256":"de5aaa40e0c3b951","unmined_tombstones":0,"witness":"channel=s_bw, static_windup_vs_pareto_bits=+995.85b, static_mse=5.2884 vs pareto_mse=0.9977"}`

Hierarchical POMDP prequential refutation of `V53_FIXED_SETPOINT_WINDUP_S_BW_REFUTED`: `s_bw_next == fixed_setpoint_windup_static(s_bw, u_mem, u_br)` (channel=s_bw, static_windup_vs_pareto_bits=+995.85b, static_mse=5.2884 vs pareto_mse=0.9977). `unmined_tombstones=0`.

---

### `JRN-0357` — Refuted V53_LATENT_BLIND_MPC_S_ENT_REFUTED (POMDP Two-Timescale Out-of-Sample)

- **Cycle:** `CYCLE-V5.3-HIERARCHICAL-MPC` | **Volume:** `VOL-II_FAILURES` | **Seq:** `357`
- **Valid Time:** `2026-12-26T03:06:46Z` | **Tx Time:** `2026-12-26T03:06:46Z`
- **Merkle Link:** `4440eca6ad23` → `82dcfc8b0431`
- **Metadata:** `{"failure_mode":"LATENT_BLIND_FAST_ONLY_MPC_REFUTATION","rejected_expr":"s_ent_next == latent_blind_fast_only(1.0, s_ent, u_br * (1.0 - u_br))","residual_id":"V53_LATENT_BLIND_MPC_S_ENT_REFUTED","scar_hint":"PLAN-54_POMDP_HIDDEN_SLOW_CONTENTION","sha256":"4d075a78538ba64e","unmined_tombstones":0,"witness":"channel=s_ent, blind_vs_observer_bits=+14.41b, blind_mse=0.0257 vs observer_mse=0.0205"}`

Hierarchical POMDP prequential refutation of `V53_LATENT_BLIND_MPC_S_ENT_REFUTED`: `s_ent_next == latent_blind_fast_only(1.0, s_ent, u_br * (1.0 - u_br))` (channel=s_ent, blind_vs_observer_bits=+14.41b, blind_mse=0.0257 vs observer_mse=0.0205). `unmined_tombstones=0`.

---

### `JRN-0358` — Refuted V53_FIXED_SETPOINT_WINDUP_S_ENT_REFUTED (POMDP Two-Timescale Out-of-Sample)

- **Cycle:** `CYCLE-V5.3-HIERARCHICAL-MPC` | **Volume:** `VOL-II_FAILURES` | **Seq:** `358`
- **Valid Time:** `2026-12-26T03:06:46Z` | **Tx Time:** `2026-12-26T03:06:46Z`
- **Merkle Link:** `82dcfc8b0431` → `55e340c66fde`
- **Metadata:** `{"failure_mode":"FIXED_SETPOINT_INTEGRATOR_WINDUP_REFUTATION","rejected_expr":"s_ent_next == fixed_setpoint_windup_static(s_ent, u_mem, u_br)","residual_id":"V53_FIXED_SETPOINT_WINDUP_S_ENT_REFUTED","scar_hint":"PLAN-54_UNREACHABLE_SETPOINT_WINDUP","sha256":"56ebc8b46a0ab558","unmined_tombstones":0,"witness":"channel=s_ent, static_windup_vs_pareto_bits=+1073.55b, static_mse=0.1787 vs pareto_mse=0.0205"}`

Hierarchical POMDP prequential refutation of `V53_FIXED_SETPOINT_WINDUP_S_ENT_REFUTED`: `s_ent_next == fixed_setpoint_windup_static(s_ent, u_mem, u_br)` (channel=s_ent, static_windup_vs_pareto_bits=+1073.55b, static_mse=0.1787 vs pareto_mse=0.0205). `unmined_tombstones=0`.

---

### `JRN-0359` — Refuted V53_LATENT_BLIND_MPC_S_LAT_REFUTED (POMDP Two-Timescale Out-of-Sample)

- **Cycle:** `CYCLE-V5.3-HIERARCHICAL-MPC` | **Volume:** `VOL-II_FAILURES` | **Seq:** `359`
- **Valid Time:** `2026-12-26T03:06:46Z` | **Tx Time:** `2026-12-26T03:06:46Z`
- **Merkle Link:** `55e340c66fde` → `8bd13df85e7c`
- **Metadata:** `{"failure_mode":"LATENT_BLIND_FAST_ONLY_MPC_REFUTATION","rejected_expr":"s_lat_next == latent_blind_fast_only(1.0, s_lat, ((u_mem - 0.5500) if (u_mem > 0.5500) else 0.0), u_br * (1.0 - u_br))","residual_id":"V53_LATENT_BLIND_MPC_S_LAT_REFUTED","scar_hint":"PLAN-54_POMDP_HIDDEN_SLOW_CONTENTION","sha256":"7516a8b3cfe6bdb5","unmined_tombstones":0,"witness":"channel=s_lat, blind_vs_observer_bits=+8.50b, blind_mse=0.0354 vs observer_mse=0.0417"}`

Hierarchical POMDP prequential refutation of `V53_LATENT_BLIND_MPC_S_LAT_REFUTED`: `s_lat_next == latent_blind_fast_only(1.0, s_lat, ((u_mem - 0.5500) if (u_mem > 0.5500) else 0.0), u_br * (1.0 - u_br))` (channel=s_lat, blind_vs_observer_bits=+8.50b, blind_mse=0.0354 vs observer_mse=0.0417). `unmined_tombstones=0`.

---

### `JRN-0360` — Refuted V53_FIXED_SETPOINT_WINDUP_S_LAT_REFUTED (POMDP Two-Timescale Out-of-Sample)

- **Cycle:** `CYCLE-V5.3-HIERARCHICAL-MPC` | **Volume:** `VOL-II_FAILURES` | **Seq:** `360`
- **Valid Time:** `2026-12-26T03:06:46Z` | **Tx Time:** `2026-12-26T03:06:46Z`
- **Merkle Link:** `8bd13df85e7c` → `f3b4786b7efc`
- **Metadata:** `{"failure_mode":"FIXED_SETPOINT_INTEGRATOR_WINDUP_REFUTATION","rejected_expr":"s_lat_next == fixed_setpoint_windup_static(s_lat, u_mem, u_br)","residual_id":"V53_FIXED_SETPOINT_WINDUP_S_LAT_REFUTED","scar_hint":"PLAN-54_UNREACHABLE_SETPOINT_WINDUP","sha256":"21caef85bf14e0df","unmined_tombstones":0,"witness":"channel=s_lat, static_windup_vs_pareto_bits=+590.20b, static_mse=0.1549 vs pareto_mse=0.0417"}`

Hierarchical POMDP prequential refutation of `V53_FIXED_SETPOINT_WINDUP_S_LAT_REFUTED`: `s_lat_next == fixed_setpoint_windup_static(s_lat, u_mem, u_br)` (channel=s_lat, static_windup_vs_pareto_bits=+590.20b, static_mse=0.1549 vs pareto_mse=0.0417). `unmined_tombstones=0`.

---

### `JRN-0369` — Refuted V60_REF_FLUX_ADDITIVE (Six-Gate Sovereign Crucible)

- **Cycle:** `CYCLE-V6.0-AT-DREAM-SOVEREIGN-MCP` | **Volume:** `VOL-II_FAILURES` | **Seq:** `369`
- **Valid Time:** `2026-12-26T03:52:56Z` | **Tx Time:** `2026-12-26T03:52:56Z`
- **Merkle Link:** `a7ff097fd239` → `950283ff4327`
- **Metadata:** `{"failure_mode":"CRUCIBLE_FALSIFICATION","rejected_expr":"U_organ_flux(a, b) == a + b","residual_id":"V60_REF_FLUX_ADDITIVE","scar_hint":"PLAN-55_AT_DREAM_V60_CRUCIBLE","sha256":"0a6ac230ef795335b125f9a972cd5adef3bc91d551a8ec8b91914d7e5f1546bc","unmined_tombstones":0,"witness":"a=1, b=1 (1 != 2)"}`

Six-Gate clean-room falsification of `V60_REF_FLUX_ADDITIVE`: `U_organ_flux(a, b) == a + b` (a=1, b=1 (1 != 2)). `unmined_tombstones=0`.

---

### `JRN-0370` — Refuted V60_REF_FLUX_ZERO (Six-Gate Sovereign Crucible)

- **Cycle:** `CYCLE-V6.0-AT-DREAM-SOVEREIGN-MCP` | **Volume:** `VOL-II_FAILURES` | **Seq:** `370`
- **Valid Time:** `2026-12-26T03:52:56Z` | **Tx Time:** `2026-12-26T03:52:56Z`
- **Merkle Link:** `950283ff4327` → `8813266ac1d2`
- **Metadata:** `{"failure_mode":"CRUCIBLE_FALSIFICATION","rejected_expr":"U_organ_flux(a, b) == 0","residual_id":"V60_REF_FLUX_ZERO","scar_hint":"PLAN-55_AT_DREAM_V60_CRUCIBLE","sha256":"4255dea28340568a26aed7692bf5d1f0b33177acda62900c49a530e206c9d984","unmined_tombstones":0,"witness":"a=1, b=1 (1 != 0)"}`

Six-Gate clean-room falsification of `V60_REF_FLUX_ZERO`: `U_organ_flux(a, b) == 0` (a=1, b=1 (1 != 0)). `unmined_tombstones=0`.

---

### `JRN-0371` — Refuted V60_REF_WEDGE_ADDITIVE (Six-Gate Sovereign Crucible)

- **Cycle:** `CYCLE-V6.0-AT-DREAM-SOVEREIGN-MCP` | **Volume:** `VOL-II_FAILURES` | **Seq:** `371`
- **Valid Time:** `2026-12-26T03:52:56Z` | **Tx Time:** `2026-12-26T03:52:56Z`
- **Merkle Link:** `8813266ac1d2` → `bf3aa4b55a2a`
- **Metadata:** `{"failure_mode":"CRUCIBLE_FALSIFICATION","rejected_expr":"U_tri_organ_wedge(a, b, c) == a + b + c","residual_id":"V60_REF_WEDGE_ADDITIVE","scar_hint":"PLAN-55_AT_DREAM_V60_CRUCIBLE","sha256":"220592cb8d2c7294e468d559a67313c3ada2ebb5ad9578ab4c6c7cb22443356a","unmined_tombstones":0,"witness":"a=1, b=1, c=2 (5 != 4)"}`

Six-Gate clean-room falsification of `V60_REF_WEDGE_ADDITIVE`: `U_tri_organ_wedge(a, b, c) == a + b + c` (a=1, b=1, c=2 (5 != 4)). `unmined_tombstones=0`.

---

### `JRN-0372` — Refuted V60_REF_WEDGE_DIAG_ONLY (Six-Gate Sovereign Crucible)

- **Cycle:** `CYCLE-V6.0-AT-DREAM-SOVEREIGN-MCP` | **Volume:** `VOL-II_FAILURES` | **Seq:** `372`
- **Valid Time:** `2026-12-26T03:52:56Z` | **Tx Time:** `2026-12-26T03:52:56Z`
- **Merkle Link:** `bf3aa4b55a2a` → `5869f6b124af`
- **Metadata:** `{"failure_mode":"CRUCIBLE_FALSIFICATION","rejected_expr":"U_tri_organ_wedge(a, b, c) == a * b","residual_id":"V60_REF_WEDGE_DIAG_ONLY","scar_hint":"PLAN-55_AT_DREAM_V60_CRUCIBLE","sha256":"bb278051db8c07d197de76801558ab9b46934fa7ca2d484c6e7ddca592f661ef","unmined_tombstones":0,"witness":"a=1, b=1, c=1 (3 != 1)"}`

Six-Gate clean-room falsification of `V60_REF_WEDGE_DIAG_ONLY`: `U_tri_organ_wedge(a, b, c) == a * b` (a=1, b=1, c=1 (3 != 1)). `unmined_tombstones=0`.

---

### `JRN-0373` — Refuted V60_REF_CURV_UNSHIFTED (Six-Gate Sovereign Crucible)

- **Cycle:** `CYCLE-V6.0-AT-DREAM-SOVEREIGN-MCP` | **Volume:** `VOL-II_FAILURES` | **Seq:** `373`
- **Valid Time:** `2026-12-26T03:52:56Z` | **Tx Time:** `2026-12-26T03:52:56Z`
- **Merkle Link:** `5869f6b124af` → `a7dbf3e4688d`
- **Metadata:** `{"failure_mode":"CRUCIBLE_FALSIFICATION","rejected_expr":"U_fault_curvature(d, n) == U_simplex(d, n)","residual_id":"V60_REF_CURV_UNSHIFTED","scar_hint":"PLAN-55_AT_DREAM_V60_CRUCIBLE","sha256":"e411a3de5caeb1fba5b326dad406065e656ede6839beb00766bf3a5129262800","unmined_tombstones":0,"witness":"d=3, n=3 (3 != 10)"}`

Six-Gate clean-room falsification of `V60_REF_CURV_UNSHIFTED`: `U_fault_curvature(d, n) == U_simplex(d, n)` (d=3, n=3 (3 != 10)). `unmined_tombstones=0`.

---

### `JRN-0374` — Refuted V60_REF_CURV_LAG1_ONLY (Six-Gate Sovereign Crucible)

- **Cycle:** `CYCLE-V6.0-AT-DREAM-SOVEREIGN-MCP` | **Volume:** `VOL-II_FAILURES` | **Seq:** `374`
- **Valid Time:** `2026-12-26T03:52:56Z` | **Tx Time:** `2026-12-26T03:52:56Z`
- **Merkle Link:** `a7dbf3e4688d` → `1ff66ec32d3d`
- **Metadata:** `{"failure_mode":"CRUCIBLE_FALSIFICATION","rejected_expr":"U_fault_curvature(d, n) == U_simplex(d - 1, n)","residual_id":"V60_REF_CURV_LAG1_ONLY","scar_hint":"PLAN-55_AT_DREAM_V60_CRUCIBLE","sha256":"b6e5aa55bca98e0dbc0262e00cf3964b846facf64eedce743863e54e93a5708c","unmined_tombstones":0,"witness":"d=3, n=3 (3 != 6)"}`

Six-Gate clean-room falsification of `V60_REF_CURV_LAG1_ONLY`: `U_fault_curvature(d, n) == U_simplex(d - 1, n)` (d=3, n=3 (3 != 6)). `unmined_tombstones=0`.

---

### `JRN-0385` — Refuted CONJ-LIVE-4D-SHELL-NAIVE at n=1

- **Cycle:** `CYCLE-V6.0-LIVE-CLOUD-RUN-OVERLAY` | **Volume:** `VOL-II_FAILURES` | **Seq:** `385`
- **Valid Time:** `2026-12-26T04:55:52Z` | **Tx Time:** `2026-12-26T08:17:33Z`
- **Merkle Link:** `ca0b73af3d89` → `322f6ca11511`
- **Metadata:** `{"assimilated_live_overlay":{"orig_entry_id":"JRN-0385","orig_entry_sha256":"0414bb9a4bad2ab1f5f3a4f384ed53df8859906e5c1764e8821780c37cf382a4","orig_prev_sha256":"53d8349db981a89a78c7d46f8ac6821247833272bc74cdc00a9ec233e8defcc3"},"failure_mode":"LIVE_CRUCIBLE_FALSIFICATION_REPAIRED","human_fiduciary_signoff_required":true,"residual_id":"CONJ-LIVE-4D-SHELL-NAIVE","sha256":"0414bb9a4bad2ab1f5f3a4f384ed53df8859906e5c1764e8821780c37cf382a4","source_surface":"cloud_run_dream_mcp_cortex_live_overlay","unmined_tombstones":0,"witness":"n=1 (13 != 15)"}`

Candidate `(12 * C_pyr(n)) + 1` broke at {'n': 1, 'predicted': 13, 'ground_truth': 15}; tabu=ac7edeec582c; alchemy_repair=((12 * C_pyr(n)) + 1) + ((2 * n)).

---

### `JRN-0391` — Refuted V61_REF_NAIVE_PARITY_DIFF_MASKING (v6.1 Sovereign Play Skeptic)

- **Cycle:** `CYCLE-V6.1-SOVEREIGN-PLAY` | **Volume:** `VOL-II_FAILURES` | **Seq:** `391`
- **Valid Time:** `2026-12-26T08:17:41Z` | **Tx Time:** `2026-12-26T08:17:41Z`
- **Merkle Link:** `c24fd1c73c4d` → `edfd577c3477`
- **Metadata:** `{"failure_mode":"BYZANTINE_FALSIFICATION","rejected_expr":"U_byz_pair_energy(a, b) == (a - b) * (a - b)","residual_id":"V61_REF_NAIVE_PARITY_DIFF_MASKING","scar_hint":"PLAN-56_SPARK_1D47737B_BYZANTINE_ISOLATION","sha256":"2a4be0b01c416b32643fba814189be08bc106500367f0e8f677aa6a6e01e6287","unmined_tombstones":0,"witness":"a=1, b=1 (2 != 0)"}`

Skeptic falsification of `V61_REF_NAIVE_PARITY_DIFF_MASKING`: `U_byz_pair_energy(a, b) == (a - b) * (a - b)` (a=1, b=1 (2 != 0)). `unmined_tombstones=0`.

---

### `JRN-0392` — Refuted V61_REF_SINGLE_CHANNEL_GREEDY (v6.1 Sovereign Play Skeptic)

- **Cycle:** `CYCLE-V6.1-SOVEREIGN-PLAY` | **Volume:** `VOL-II_FAILURES` | **Seq:** `392`
- **Valid Time:** `2026-12-26T08:17:41Z` | **Tx Time:** `2026-12-26T08:17:41Z`
- **Merkle Link:** `edfd577c3477` → `fe79154b489c`
- **Metadata:** `{"failure_mode":"BYZANTINE_FALSIFICATION","rejected_expr":"U_byz_pair_energy(a, b) == a * a","residual_id":"V61_REF_SINGLE_CHANNEL_GREEDY","scar_hint":"PLAN-56_SPARK_1D47737B_BYZANTINE_ISOLATION","sha256":"a7d49d172eb0a4c9c9677c59a3a5949c82be90aa2e13745bf60d07c192e5aa22","unmined_tombstones":0,"witness":"a=1, b=1 (2 != 1)"}`

Skeptic falsification of `V61_REF_SINGLE_CHANNEL_GREEDY`: `U_byz_pair_energy(a, b) == a * a` (a=1, b=1 (2 != 1)). `unmined_tombstones=0`.

---

### `JRN-0393` — Refuted V61_REF_ADDITIVE_SYNDROME_TRACE (v6.1 Sovereign Play Skeptic)

- **Cycle:** `CYCLE-V6.1-SOVEREIGN-PLAY` | **Volume:** `VOL-II_FAILURES` | **Seq:** `393`
- **Valid Time:** `2026-12-26T08:17:41Z` | **Tx Time:** `2026-12-26T08:17:41Z`
- **Merkle Link:** `fe79154b489c` → `f6d564be4262`
- **Metadata:** `{"failure_mode":"BYZANTINE_FALSIFICATION","rejected_expr":"U_byz_pair_energy(a, b) == a + b","residual_id":"V61_REF_ADDITIVE_SYNDROME_TRACE","scar_hint":"PLAN-56_SPARK_1D47737B_BYZANTINE_ISOLATION","sha256":"33d0f798a8a5bd7437f27319d211fd5b340c23b05acae932d034b81f41825bfa","unmined_tombstones":0,"witness":"a=1, b=2 (5 != 3)"}`

Skeptic falsification of `V61_REF_ADDITIVE_SYNDROME_TRACE`: `U_byz_pair_energy(a, b) == a + b` (a=1, b=2 (5 != 3)). `unmined_tombstones=0`.

---

### `JRN-0394` — Refuted V61_REF_UNCOUPLED_SHELL_LAG (v6.1 Sovereign Play Skeptic)

- **Cycle:** `CYCLE-V6.1-SOVEREIGN-PLAY` | **Volume:** `VOL-II_FAILURES` | **Seq:** `394`
- **Valid Time:** `2026-12-26T08:17:41Z` | **Tx Time:** `2026-12-26T08:17:41Z`
- **Merkle Link:** `f6d564be4262` → `5a6e588f8801`
- **Metadata:** `{"failure_mode":"BYZANTINE_FALSIFICATION","rejected_expr":"U_play_shell_bridge(d, n) == U_simplex(d - 1, n)","residual_id":"V61_REF_UNCOUPLED_SHELL_LAG","scar_hint":"PLAN-56_SPARK_1D47737B_BYZANTINE_ISOLATION","sha256":"fb490dd93a9edf1d10288f7f64f83d68244e76b32370ea5a67fcb675fb1cd463","unmined_tombstones":0,"witness":"d=3, n=3 (9 != 6)"}`

Skeptic falsification of `V61_REF_UNCOUPLED_SHELL_LAG`: `U_play_shell_bridge(d, n) == U_simplex(d - 1, n)` (d=3, n=3 (9 != 6)). `unmined_tombstones=0`.

---

### `JRN-0395` — Refuted V61_REF_TRI_CHANNEL_UNIT_SCALE (v6.1 Sovereign Play Skeptic)

- **Cycle:** `CYCLE-V6.1-SOVEREIGN-PLAY` | **Volume:** `VOL-II_FAILURES` | **Seq:** `395`
- **Valid Time:** `2026-12-26T08:17:41Z` | **Tx Time:** `2026-12-26T08:17:41Z`
- **Merkle Link:** `5a6e588f8801` → `010354853637`
- **Metadata:** `{"failure_mode":"BYZANTINE_FALSIFICATION","rejected_expr":"U_byz_tri_isolation(a, b, c) == a * a + b * b + c * c","residual_id":"V61_REF_TRI_CHANNEL_UNIT_SCALE","scar_hint":"PLAN-56_SPARK_1D47737B_BYZANTINE_ISOLATION","sha256":"963f38e545b157c26af9774756905c1cf4728930dae8ce175818d874dbec964e","unmined_tombstones":0,"witness":"a=1, b=1, c=1 (6 != 3)"}`

Skeptic falsification of `V61_REF_TRI_CHANNEL_UNIT_SCALE`: `U_byz_tri_isolation(a, b, c) == a * a + b * b + c * c` (a=1, b=1, c=1 (6 != 3)). `unmined_tombstones=0`.

---

### `JRN-0396` — Refuted V61_REF_TRI_WEDGE_UNSCALED_PARITY (v6.1 Sovereign Play Skeptic)

- **Cycle:** `CYCLE-V6.1-SOVEREIGN-PLAY` | **Volume:** `VOL-II_FAILURES` | **Seq:** `396`
- **Valid Time:** `2026-12-26T08:17:41Z` | **Tx Time:** `2026-12-26T08:17:41Z`
- **Merkle Link:** `010354853637` → `a0ad3cce607a`
- **Metadata:** `{"failure_mode":"BYZANTINE_FALSIFICATION","rejected_expr":"U_byz_tri_isolation(a, b, c) == 2 * U_tri_organ_wedge(a, b, c)","residual_id":"V61_REF_TRI_WEDGE_UNSCALED_PARITY","scar_hint":"PLAN-56_SPARK_1D47737B_BYZANTINE_ISOLATION","sha256":"786cde4c14474a599282492844197cff6dcc56faa1abe5059e4e8ca6a3354506","unmined_tombstones":0,"witness":"a=1, b=1, c=2 (12 != 10)"}`

Skeptic falsification of `V61_REF_TRI_WEDGE_UNSCALED_PARITY`: `U_byz_tri_isolation(a, b, c) == 2 * U_tri_organ_wedge(a, b, c)` (a=1, b=1, c=2 (12 != 10)). `unmined_tombstones=0`.

---

### `JRN-0404` — Refuted V70_REF_MVCC_LAST_WRITER_WINS (v7.0 Microkernel Skeptic)

- **Cycle:** `CYCLE-V7.0-COGNITIVE-MICROKERNEL` | **Volume:** `VOL-II_FAILURES` | **Seq:** `404`
- **Valid Time:** `2026-12-26T08:18:51Z` | **Tx Time:** `2026-12-26T08:18:51Z`
- **Merkle Link:** `ed9e22058103` → `60f0c4e8298a`
- **Metadata:** `{"failure_mode":"MICROKERNEL_FALSIFICATION","rejected_expr":"U_mvcc_three_way(base, base + d1, base + d2) == base + d2","residual_id":"V70_REF_MVCC_LAST_WRITER_WINS","scar_hint":"PLAN-57_FEDERATED_MVCC_MICROKERNEL","sha256":"4a08ce66fad51274b85339dc59644f2145763c620822d89a59f8a46bcca0f345","unmined_tombstones":0,"witness":"base=0, d1=1, d2=1 (2 != 1)"}`

Skeptic falsification of `V70_REF_MVCC_LAST_WRITER_WINS`: `U_mvcc_three_way(base, base + d1, base + d2) == base + d2` (base=0, d1=1, d2=1 (2 != 1)). `unmined_tombstones=0`.

---

### `JRN-0405` — Refuted V70_REF_MVCC_SUM_DOUBLE_COUNTS_BASE (v7.0 Microkernel Skeptic)

- **Cycle:** `CYCLE-V7.0-COGNITIVE-MICROKERNEL` | **Volume:** `VOL-II_FAILURES` | **Seq:** `405`
- **Valid Time:** `2026-12-26T08:18:51Z` | **Tx Time:** `2026-12-26T08:18:51Z`
- **Merkle Link:** `60f0c4e8298a` → `7fa5cad0b39e`
- **Metadata:** `{"failure_mode":"MICROKERNEL_FALSIFICATION","rejected_expr":"U_mvcc_three_way(base, base + d1, base + d2) == (base + d1) + (base + d2)","residual_id":"V70_REF_MVCC_SUM_DOUBLE_COUNTS_BASE","scar_hint":"PLAN-57_FEDERATED_MVCC_MICROKERNEL","sha256":"ac389c5376eb639eb932325a1d0047aaf143a307fe705a416695e99ba3d14800","unmined_tombstones":0,"witness":"base=2, d1=1, d2=1 (4 != 6)"}`

Skeptic falsification of `V70_REF_MVCC_SUM_DOUBLE_COUNTS_BASE`: `U_mvcc_three_way(base, base + d1, base + d2) == (base + d1) + (base + d2)` (base=2, d1=1, d2=1 (4 != 6)). `unmined_tombstones=0`.

---

### `JRN-0406` — Refuted V70_REF_TAINT_CLAIM_ONLY_LAUNDERS (v7.0 Microkernel Skeptic)

- **Cycle:** `CYCLE-V7.0-COGNITIVE-MICROKERNEL` | **Volume:** `VOL-II_FAILURES` | **Seq:** `406`
- **Valid Time:** `2026-12-26T08:18:51Z` | **Tx Time:** `2026-12-26T08:18:51Z`
- **Merkle Link:** `7fa5cad0b39e` → `67fdafe0d75d`
- **Metadata:** `{"failure_mode":"MICROKERNEL_FALSIFICATION","rejected_expr":"U_taint_join(a, b) + U_taint_meet(a, b) == a","residual_id":"V70_REF_TAINT_CLAIM_ONLY_LAUNDERS","scar_hint":"PLAN-57_FEDERATED_MVCC_MICROKERNEL","sha256":"8fe832c805f2cf5a11e0bc9685e1937120da898792a1e5e57a7f33855ef5f5ad","unmined_tombstones":0,"witness":"a=1, b=1 (2 != 1)"}`

Skeptic falsification of `V70_REF_TAINT_CLAIM_ONLY_LAUNDERS`: `U_taint_join(a, b) + U_taint_meet(a, b) == a` (a=1, b=1 (2 != 1)). `unmined_tombstones=0`.

---

### `JRN-0407` — Refuted V70_REF_TAINT_JOIN_EQUALS_MEET (v7.0 Microkernel Skeptic)

- **Cycle:** `CYCLE-V7.0-COGNITIVE-MICROKERNEL` | **Volume:** `VOL-II_FAILURES` | **Seq:** `407`
- **Valid Time:** `2026-12-26T08:18:51Z` | **Tx Time:** `2026-12-26T08:18:51Z`
- **Merkle Link:** `67fdafe0d75d` → `9067393278ed`
- **Metadata:** `{"failure_mode":"MICROKERNEL_FALSIFICATION","rejected_expr":"U_taint_join(a, b) == U_taint_meet(a, b)","residual_id":"V70_REF_TAINT_JOIN_EQUALS_MEET","scar_hint":"PLAN-57_FEDERATED_MVCC_MICROKERNEL","sha256":"089fd9bdebc77315bef36e3b0ed2a2caccb7ceb4ab8c8624c1215274d2b32679","unmined_tombstones":0,"witness":"a=1, b=2 (2 != 1)"}`

Skeptic falsification of `V70_REF_TAINT_JOIN_EQUALS_MEET`: `U_taint_join(a, b) == U_taint_meet(a, b)` (a=1, b=2 (2 != 1)). `unmined_tombstones=0`.

---

### `JRN-0408` — Refuted V70_REF_MVCC_FOUR_WAY_SINGLE_BASE_SUB (v7.0 Microkernel Skeptic)

- **Cycle:** `CYCLE-V7.0-COGNITIVE-MICROKERNEL` | **Volume:** `VOL-II_FAILURES` | **Seq:** `408`
- **Valid Time:** `2026-12-26T08:18:51Z` | **Tx Time:** `2026-12-26T08:18:51Z`
- **Merkle Link:** `9067393278ed` → `9571d013a13c`
- **Metadata:** `{"failure_mode":"MICROKERNEL_FALSIFICATION","rejected_expr":"U_mvcc_four_way(base, base + d1, base + d2, base + d3) == (base + d1) + (base + d2) + (base + d3) - base","residual_id":"V70_REF_MVCC_FOUR_WAY_SINGLE_BASE_SUB","scar_hint":"PLAN-57_FEDERATED_MVCC_MICROKERNEL","sha256":"345b0efe79922d0d3a839d2f71c34796c9402386ef2910437f928d7633e1792b","unmined_tombstones":0,"witness":"base=3, d1=1, d2=1, d3=1 (6 != 9)"}`

Skeptic falsification of `V70_REF_MVCC_FOUR_WAY_SINGLE_BASE_SUB`: `U_mvcc_four_way(base, base + d1, base + d2, base + d3) == (base + d1) + (base + d2) + (base + d3) - base` (base=3, d1=1, d2=1, d3=1 (6 != 9)). `unmined_tombstones=0`.

---

### `JRN-0409` — Refuted V70_REF_MVCC_FOUR_WAY_OMITS_BASE (v7.0 Microkernel Skeptic)

- **Cycle:** `CYCLE-V7.0-COGNITIVE-MICROKERNEL` | **Volume:** `VOL-II_FAILURES` | **Seq:** `409`
- **Valid Time:** `2026-12-26T08:18:51Z` | **Tx Time:** `2026-12-26T08:18:51Z`
- **Merkle Link:** `9571d013a13c` → `dd407bc0ea20`
- **Metadata:** `{"failure_mode":"MICROKERNEL_FALSIFICATION","rejected_expr":"U_mvcc_four_way(base, base + d1, base + d2, base + d3) == d1 + d2 + d3","residual_id":"V70_REF_MVCC_FOUR_WAY_OMITS_BASE","scar_hint":"PLAN-57_FEDERATED_MVCC_MICROKERNEL","sha256":"3d7a9a1122d50fbb1f3e67a54aa5a138b5ad564f29d13e8d2da061765dd2ea34","unmined_tombstones":0,"witness":"base=3, d1=1, d2=1, d3=1 (6 != 3)"}`

Skeptic falsification of `V70_REF_MVCC_FOUR_WAY_OMITS_BASE`: `U_mvcc_four_way(base, base + d1, base + d2, base + d3) == d1 + d2 + d3` (base=3, d1=1, d2=1, d3=1 (6 != 3)). `unmined_tombstones=0`.

---

### `JRN-0418` — Refuted V71_REF_DIAMOND_DROPS_COMPACTION (v7.1 Causal Replay Skeptic)

- **Cycle:** `CYCLE-V7.1-CAUSAL-REPLAY` | **Volume:** `VOL-II_FAILURES` | **Seq:** `418`
- **Valid Time:** `2026-12-26T09:38:20Z` | **Tx Time:** `2026-12-26T09:38:20Z`
- **Merkle Link:** `eabb833dd388` → `5715d1cf4521`
- **Metadata:** `{"failure_mode":"CAUSAL_REPLAY_FALSIFICATION","rejected_expr":"U_causal_diamond(base, base + d1, base + d2, m12) == base + d1 + d2","residual_id":"V71_REF_DIAMOND_DROPS_COMPACTION","scar_hint":"PLAN-58_ZERO_SPEND_CROSS_SURFACE_CAUSAL_REPLAY_CURRICULUM","sha256":"b67a401abd6fa9d3c5d58d9878cfd0ee897b5b794539797ada75379096272957","unmined_tombstones":0,"witness":"base=0, d1=1, d2=1, m12=1 (3 != 2)"}`

Skeptic falsification of `V71_REF_DIAMOND_DROPS_COMPACTION`: `U_causal_diamond(base, base + d1, base + d2, m12) == base + d1 + d2` (base=0, d1=1, d2=1, m12=1 (3 != 2)). `unmined_tombstones=0`.

---

### `JRN-0419` — Refuted V71_REF_DIAMOND_DOUBLE_COUNTS_BASE (v7.1 Causal Replay Skeptic)

- **Cycle:** `CYCLE-V7.1-CAUSAL-REPLAY` | **Volume:** `VOL-II_FAILURES` | **Seq:** `419`
- **Valid Time:** `2026-12-26T09:38:20Z` | **Tx Time:** `2026-12-26T09:38:20Z`
- **Merkle Link:** `5715d1cf4521` → `7a0244168603`
- **Metadata:** `{"failure_mode":"CAUSAL_REPLAY_FALSIFICATION","rejected_expr":"U_causal_diamond(base, base + d1, base + d2, m12) == 2 * base + d1 + d2 + m12","residual_id":"V71_REF_DIAMOND_DOUBLE_COUNTS_BASE","scar_hint":"PLAN-58_ZERO_SPEND_CROSS_SURFACE_CAUSAL_REPLAY_CURRICULUM","sha256":"35e903a06de1b944ee2b57894ad318a4f39d9a04dbd866dff5fd2446065be8a3","unmined_tombstones":0,"witness":"base=2, d1=1, d2=1, m12=1 (5 != 7)"}`

Skeptic falsification of `V71_REF_DIAMOND_DOUBLE_COUNTS_BASE`: `U_causal_diamond(base, base + d1, base + d2, m12) == 2 * base + d1 + d2 + m12` (base=2, d1=1, d2=1, m12=1 (5 != 7)). `unmined_tombstones=0`.

---

### `JRN-0420` — Refuted V71_REF_TAINT3_OMITS_INTERMEDIATE (v7.1 Causal Replay Skeptic)

- **Cycle:** `CYCLE-V7.1-CAUSAL-REPLAY` | **Volume:** `VOL-II_FAILURES` | **Seq:** `420`
- **Valid Time:** `2026-12-26T09:38:20Z` | **Tx Time:** `2026-12-26T09:38:20Z`
- **Merkle Link:** `7a0244168603` → `6e79a6eb6f95`
- **Metadata:** `{"failure_mode":"CAUSAL_REPLAY_FALSIFICATION","rejected_expr":"U_taint_pair_sum3(a, b, c) + U_taint_meet3(a, b, c) == a + c","residual_id":"V71_REF_TAINT3_OMITS_INTERMEDIATE","scar_hint":"PLAN-58_ZERO_SPEND_CROSS_SURFACE_CAUSAL_REPLAY_CURRICULUM","sha256":"7ec9bf4a0edb9e567a76156a8a6a0ac835f86b82d9f0736a73039f057e315745","unmined_tombstones":0,"witness":"a=1, b=1, c=1 (3 != 2)"}`

Skeptic falsification of `V71_REF_TAINT3_OMITS_INTERMEDIATE`: `U_taint_pair_sum3(a, b, c) + U_taint_meet3(a, b, c) == a + c` (a=1, b=1, c=1 (3 != 2)). `unmined_tombstones=0`.

---

### `JRN-0421` — Refuted V71_REF_TAINT3_COLLAPSES_TO_MAX (v7.1 Causal Replay Skeptic)

- **Cycle:** `CYCLE-V7.1-CAUSAL-REPLAY` | **Volume:** `VOL-II_FAILURES` | **Seq:** `421`
- **Valid Time:** `2026-12-26T09:38:20Z` | **Tx Time:** `2026-12-26T09:38:20Z`
- **Merkle Link:** `6e79a6eb6f95` → `d42d5e2d4f0c`
- **Metadata:** `{"failure_mode":"CAUSAL_REPLAY_FALSIFICATION","rejected_expr":"U_taint_pair_sum3(a, b, c) == U_taint_join3(a, b, c)","residual_id":"V71_REF_TAINT3_COLLAPSES_TO_MAX","scar_hint":"PLAN-58_ZERO_SPEND_CROSS_SURFACE_CAUSAL_REPLAY_CURRICULUM","sha256":"a3d028aafd0e8cdc81828d1993b9a4ce12dd44bec0f5487e51e9a7d65d76eb54","unmined_tombstones":0,"witness":"a=1, b=1, c=1 (2 != 1)"}`

Skeptic falsification of `V71_REF_TAINT3_COLLAPSES_TO_MAX`: `U_taint_pair_sum3(a, b, c) == U_taint_join3(a, b, c)` (a=1, b=1, c=1 (2 != 1)). `unmined_tombstones=0`.

---

### `JRN-0422` — Refuted V71_REF_APERTURE_DROPS_DIFF_TERM (v7.1 Causal Replay Skeptic)

- **Cycle:** `CYCLE-V7.1-CAUSAL-REPLAY` | **Volume:** `VOL-II_FAILURES` | **Seq:** `422`
- **Valid Time:** `2026-12-26T09:38:20Z` | **Tx Time:** `2026-12-26T09:38:20Z`
- **Merkle Link:** `d42d5e2d4f0c` → `af314827d01b`
- **Metadata:** `{"failure_mode":"CAUSAL_REPLAY_FALSIFICATION","rejected_expr":"U_dual_aperture_precision(b1, b2) == b1 ** 2 + b2 ** 2","residual_id":"V71_REF_APERTURE_DROPS_DIFF_TERM","scar_hint":"PLAN-58_ZERO_SPEND_CROSS_SURFACE_CAUSAL_REPLAY_CURRICULUM","sha256":"d3424e94e777117c458960d6a0046f74b74afaef061288c7b7f5cea631ad89ef","unmined_tombstones":0,"witness":"b1=1, b2=1 (4 != 2)"}`

Skeptic falsification of `V71_REF_APERTURE_DROPS_DIFF_TERM`: `U_dual_aperture_precision(b1, b2) == b1 ** 2 + b2 ** 2` (b1=1, b2=1 (4 != 2)). `unmined_tombstones=0`.

---

### `JRN-0423` — Refuted V71_REF_APERTURE_CROSS_TERM_ERROR (v7.1 Causal Replay Skeptic)

- **Cycle:** `CYCLE-V7.1-CAUSAL-REPLAY` | **Volume:** `VOL-II_FAILURES` | **Seq:** `423`
- **Valid Time:** `2026-12-26T09:38:20Z` | **Tx Time:** `2026-12-26T09:38:20Z`
- **Merkle Link:** `af314827d01b` → `f511599a587e`
- **Metadata:** `{"failure_mode":"CAUSAL_REPLAY_FALSIFICATION","rejected_expr":"U_dual_aperture_precision(b1, b2) == (b1 + b2) ** 2","residual_id":"V71_REF_APERTURE_CROSS_TERM_ERROR","scar_hint":"PLAN-58_ZERO_SPEND_CROSS_SURFACE_CAUSAL_REPLAY_CURRICULUM","sha256":"9d09276b0aabf3f400f6eb4d8f79699b9f6dedc348bb9063dd32cf1f4160bef9","unmined_tombstones":0,"witness":"b1=1, b2=2 (10 != 9)"}`

Skeptic falsification of `V71_REF_APERTURE_CROSS_TERM_ERROR`: `U_dual_aperture_precision(b1, b2) == (b1 + b2) ** 2` (b1=1, b2=2 (10 != 9)). `unmined_tombstones=0`.

---

### `JRN-0435` — Refuted HYP-V80-MIRAGE-01_FLOORDIV_CLIFF_128 (v8.0 Proof Kernel Skeptic)

- **Cycle:** `CYCLE-V8.0-UNIVERSAL-PROOF-KERNEL` | **Volume:** `VOL-II_FAILURES` | **Seq:** `435`
- **Valid Time:** `2026-12-26T17:10:48Z` | **Tx Time:** `2026-12-26T17:10:48Z`
- **Merkle Link:** `7c0346b50aa2` → `fd005d838d74`
- **Metadata:** `{"beyond_grid_mirage":true,"failure_mode":"BEYOND_GRID_HORIZON_MIRAGE","rejected_expr":"C_pyr(n) + ((n // 128) * C_tri(n)) == C_pyr(n)","residual_id":"HYP-V80-MIRAGE-01_FLOORDIV_CLIFF_128","scar_hint":"PLAN-60_UNIVERSAL_DEDUCTIVE_PROOF_AND_POLYHEDRAL_SMT_KERNEL","sha256":"5701e0ca13e8e598c8152d3f325a229799a7fc7cfaa84e190aec4bb85d8114c7","unmined_tombstones":0,"witness":"{'n': 128}"}`

Analytical falsification of `HYP-V80-MIRAGE-01_FLOORDIV_CLIFF_128`: `C_pyr(n) + ((n // 128) * C_tri(n)) == C_pyr(n)` ({'n': 128}). `unmined_tombstones=0`.

---

### `JRN-0436` — Refuted HYP-V80-MIRAGE-02_POLYHEDRAL_HALFSPACE_261 (v8.0 Proof Kernel Skeptic)

- **Cycle:** `CYCLE-V8.0-UNIVERSAL-PROOF-KERNEL` | **Volume:** `VOL-II_FAILURES` | **Seq:** `436`
- **Valid Time:** `2026-12-26T17:10:48Z` | **Tx Time:** `2026-12-26T17:10:48Z`
- **Merkle Link:** `fd005d838d74` → `a12d8c376399`
- **Metadata:** `{"beyond_grid_mirage":true,"failure_mode":"BEYOND_GRID_HORIZON_MIRAGE","rejected_expr":"(C_tet(a) + C_tet(b)) if ((a + b) <= 260) else ((C_tet(a) + C_tet(b)) + (((a + b) - 260))) == C_tet(a) + C_tet(b)","residual_id":"HYP-V80-MIRAGE-02_POLYHEDRAL_HALFSPACE_261","scar_hint":"PLAN-60_UNIVERSAL_DEDUCTIVE_PROOF_AND_POLYHEDRAL_SMT_KERNEL","sha256":"4af17539a21fb2e76fb35f2bdb20d1fe70e4b47fa9545a73012c75dad32d65c7","unmined_tombstones":0,"witness":"{'a': 261, 'b': 0}"}`

Analytical falsification of `HYP-V80-MIRAGE-02_POLYHEDRAL_HALFSPACE_261`: `(C_tet(a) + C_tet(b)) if ((a + b) <= 260) else ((C_tet(a) + C_tet(b)) + (((a + b) - 260))) == C_tet(a) + C_tet(b)` ({'a': 261, 'b': 0}). `unmined_tombstones=0`.

---

### `JRN-0437` — Refuted HYP-V80-MIRAGE-03_SIMPLEX_THRESHOLD_8256 (v8.0 Proof Kernel Skeptic)

- **Cycle:** `CYCLE-V8.0-UNIVERSAL-PROOF-KERNEL` | **Volume:** `VOL-II_FAILURES` | **Seq:** `437`
- **Valid Time:** `2026-12-26T17:10:48Z` | **Tx Time:** `2026-12-26T17:10:48Z`
- **Merkle Link:** `a12d8c376399` → `1a3511850322`
- **Metadata:** `{"beyond_grid_mirage":true,"failure_mode":"BEYOND_GRID_HORIZON_MIRAGE","rejected_expr":"C_tri(n) if (C_tri(n) <= 8256) else (C_tri(n) + 1) == C_tri(n)","residual_id":"HYP-V80-MIRAGE-03_SIMPLEX_THRESHOLD_8256","scar_hint":"PLAN-60_UNIVERSAL_DEDUCTIVE_PROOF_AND_POLYHEDRAL_SMT_KERNEL","sha256":"50b052f4060c725d9de3c98fe8b010c4d20a3ae1b6153533c242a1625f0b052f","unmined_tombstones":0,"witness":"{'n': 129}"}`

Analytical falsification of `HYP-V80-MIRAGE-03_SIMPLEX_THRESHOLD_8256`: `C_tri(n) if (C_tri(n) <= 8256) else (C_tri(n) + 1) == C_tri(n)` ({'n': 129}). `unmined_tombstones=0`.

---

### `JRN-0438` — Refuted HYP-V80-MIRAGE-04_MODULAR_QUOTIENT_131 (v8.0 Proof Kernel Skeptic)

- **Cycle:** `CYCLE-V8.0-UNIVERSAL-PROOF-KERNEL` | **Volume:** `VOL-II_FAILURES` | **Seq:** `438`
- **Valid Time:** `2026-12-26T17:10:48Z` | **Tx Time:** `2026-12-26T17:10:48Z`
- **Merkle Link:** `1a3511850322` → `cdb121502173`
- **Metadata:** `{"beyond_grid_mirage":true,"failure_mode":"BEYOND_GRID_HORIZON_MIRAGE","rejected_expr":"U_simplex(2, n) + ((n // 131) * n) == U_simplex(2, n)","residual_id":"HYP-V80-MIRAGE-04_MODULAR_QUOTIENT_131","scar_hint":"PLAN-60_UNIVERSAL_DEDUCTIVE_PROOF_AND_POLYHEDRAL_SMT_KERNEL","sha256":"dacf68ba3f5f61c4cfc3d3f386c1bf5247fe0727d52d727c5a764673ecba3f22","unmined_tombstones":0,"witness":"{'n': 131}"}`

Analytical falsification of `HYP-V80-MIRAGE-04_MODULAR_QUOTIENT_131`: `U_simplex(2, n) + ((n // 131) * n) == U_simplex(2, n)` ({'n': 131}). `unmined_tombstones=0`.

---

### `JRN-0439` — Refuted HYP-V80-SKEPTIC-05_CHU_VANDERMONDE_NAIVE_BILINEAR_DEFECT (v8.0 Proof Kernel Skeptic)

- **Cycle:** `CYCLE-V8.0-UNIVERSAL-PROOF-KERNEL` | **Volume:** `VOL-II_FAILURES` | **Seq:** `439`
- **Valid Time:** `2026-12-26T17:10:48Z` | **Tx Time:** `2026-12-26T17:10:48Z`
- **Merkle Link:** `cdb121502173` → `510d736eb9a4`
- **Metadata:** `{"beyond_grid_mirage":false,"failure_mode":"STRUCTURAL_POLYHEDRAL_DEFECT","rejected_expr":"U_simplex(3, a + b) == (U_simplex(3, a) + U_simplex(3, b)) + (a * b)","residual_id":"HYP-V80-SKEPTIC-05_CHU_VANDERMONDE_NAIVE_BILINEAR_DEFECT","scar_hint":"PLAN-60_UNIVERSAL_DEDUCTIVE_PROOF_AND_POLYHEDRAL_SMT_KERNEL","sha256":"ab8bf1956fc51585927317055dca92ce57cca736dfcf54a25d693b7923c52603","unmined_tombstones":0,"witness":"{'a': 2, 'b': 2}"}`

Analytical falsification of `HYP-V80-SKEPTIC-05_CHU_VANDERMONDE_NAIVE_BILINEAR_DEFECT`: `U_simplex(3, a + b) == (U_simplex(3, a) + U_simplex(3, b)) + (a * b)` ({'a': 2, 'b': 2}). `unmined_tombstones=0`.

---

### `JRN-0440` — Refuted HYP-V80-SKEPTIC-06_ASYMMETRIC_POLYHEDRAL_L1_DEFECT (v8.0 Proof Kernel Skeptic)

- **Cycle:** `CYCLE-V8.0-UNIVERSAL-PROOF-KERNEL` | **Volume:** `VOL-II_FAILURES` | **Seq:** `440`
- **Valid Time:** `2026-12-26T17:10:48Z` | **Tx Time:** `2026-12-26T17:10:48Z`
- **Merkle Link:** `510d736eb9a4` → `a94311219f25`
- **Metadata:** `{"beyond_grid_mirage":false,"failure_mode":"STRUCTURAL_POLYHEDRAL_DEFECT","rejected_expr":"U_simplex(2, a - b) if (a >= b) else U_simplex(2, b - a) == (a - b) ** 2","residual_id":"HYP-V80-SKEPTIC-06_ASYMMETRIC_POLYHEDRAL_L1_DEFECT","scar_hint":"PLAN-60_UNIVERSAL_DEDUCTIVE_PROOF_AND_POLYHEDRAL_SMT_KERNEL","sha256":"8aed4b2a2b17e763b399a227341e4e0d189446e72332bec41d1986f7ee040064","unmined_tombstones":0,"witness":"{'a': 3, 'b': 1}"}`

Analytical falsification of `HYP-V80-SKEPTIC-06_ASYMMETRIC_POLYHEDRAL_L1_DEFECT`: `U_simplex(2, a - b) if (a >= b) else U_simplex(2, b - a) == (a - b) ** 2` ({'a': 3, 'b': 1}). `unmined_tombstones=0`.

---

### `JRN-0449` — Refuted HYP-V81-DEEP-MIRAGE-01_QUOTIENT_CLIFF_251 (v8.1 Deep-Horizon >250 Mirage)

- **Cycle:** `CYCLE-V8.1-FROZEN-BLIND-ASSAY` | **Volume:** `VOL-II_FAILURES` | **Seq:** `449`
- **Valid Time:** `2026-12-26T17:58:41Z` | **Tx Time:** `2026-12-26T17:58:41Z`
- **Merkle Link:** `e33e59ce7a11` → `5cf42c3b312b`
- **Metadata:** `{"beyond_grid_mirage":true,"deep_horizon_threshold":250,"failure_mode":"DEEP_HORIZON_250_MIRAGE","rejected_expr":"C_pyr(m) == C_pyr(m) + ((m // 251) * C_tri(m))","residual_id":"HYP-V81-DEEP-MIRAGE-01_QUOTIENT_CLIFF_251","scar_hint":"PLAN-61_FROZEN_KERNEL_BLIND_EXOGENOUS_DISCOVERY_AND_NOISE_ABSTENTION_ASSAY","sha256":"f5449ef093202b608e5161f56beadb09746b6d264554902b4d87c65253e65cdc","unmined_tombstones":0,"witness":"{'m': 251}"}`

Analytical falsification of `HYP-V81-DEEP-MIRAGE-01_QUOTIENT_CLIFF_251`: `C_pyr(m) == C_pyr(m) + ((m // 251) * C_tri(m))` (witness `{'m': 251}`, passed `251` grid probes). `unmined_tombstones=0`.

---

### `JRN-0450` — Refuted HYP-V81-DEEP-MIRAGE-02_SIMPLEX_THRESHOLD_31375 (v8.1 Deep-Horizon >250 Mirage)

- **Cycle:** `CYCLE-V8.1-FROZEN-BLIND-ASSAY` | **Volume:** `VOL-II_FAILURES` | **Seq:** `450`
- **Valid Time:** `2026-12-26T17:58:41Z` | **Tx Time:** `2026-12-26T17:58:41Z`
- **Merkle Link:** `5cf42c3b312b` → `a51eba4b9f83`
- **Metadata:** `{"beyond_grid_mirage":true,"deep_horizon_threshold":250,"failure_mode":"DEEP_HORIZON_250_MIRAGE","rejected_expr":"C_tet(m) == C_tet(m) if (C_tri(m) <= 31375) else (C_tet(m) + 1)","residual_id":"HYP-V81-DEEP-MIRAGE-02_SIMPLEX_THRESHOLD_31375","scar_hint":"PLAN-61_FROZEN_KERNEL_BLIND_EXOGENOUS_DISCOVERY_AND_NOISE_ABSTENTION_ASSAY","sha256":"131eec5fc15bf67e115477f5110e8214c42dfeca42416996696c2decdc2e02a5","unmined_tombstones":0,"witness":"{'m': 251}"}`

Analytical falsification of `HYP-V81-DEEP-MIRAGE-02_SIMPLEX_THRESHOLD_31375`: `C_tet(m) == C_tet(m) if (C_tri(m) <= 31375) else (C_tet(m) + 1)` (witness `{'m': 251}`, passed `251` grid probes). `unmined_tombstones=0`.

---

### `JRN-0451` — Refuted HYP-V81-DEEP-MIRAGE-03_HALFSPACE_CLIFF_257 (v8.1 Deep-Horizon >250 Mirage)

- **Cycle:** `CYCLE-V8.1-FROZEN-BLIND-ASSAY` | **Volume:** `VOL-II_FAILURES` | **Seq:** `451`
- **Valid Time:** `2026-12-26T17:58:41Z` | **Tx Time:** `2026-12-26T17:58:41Z`
- **Merkle Link:** `a51eba4b9f83` → `92dcb3b36d15`
- **Metadata:** `{"beyond_grid_mirage":true,"deep_horizon_threshold":250,"failure_mode":"DEEP_HORIZON_250_MIRAGE","rejected_expr":"C_tri(u) + C_tri(v) == (C_tri(u) + C_tri(v)) if ((u + v) <= 256) else ((C_tri(u) + C_tri(v)) + ((u + v) - 256))","residual_id":"HYP-V81-DEEP-MIRAGE-03_HALFSPACE_CLIFF_257","scar_hint":"PLAN-61_FROZEN_KERNEL_BLIND_EXOGENOUS_DISCOVERY_AND_NOISE_ABSTENTION_ASSAY","sha256":"ccbebce251e099abbad14bf4906b7c7b312bf0115aea7236f2d59687025a095b","unmined_tombstones":0,"witness":"{'u': 257, 'v': 0}"}`

Analytical falsification of `HYP-V81-DEEP-MIRAGE-03_HALFSPACE_CLIFF_257`: `C_tri(u) + C_tri(v) == (C_tri(u) + C_tri(v)) if ((u + v) <= 256) else ((C_tri(u) + C_tri(v)) + ((u + v) - 256))` (witness `{'u': 257, 'v': 0}`, passed `120` grid probes). `unmined_tombstones=0`.

---

### `JRN-0460` — Refuted RES-V90-LIN-SO3-NORM (v9.0 Linearized 3D/Stereo Mirage)

- **Cycle:** `CYCLE-V9.0-STANDALONE-SPINOUT-512` | **Volume:** `VOL-II_FAILURES` | **Seq:** `460`
- **Valid Time:** `2026-12-26T18:45:43Z` | **Tx Time:** `2026-12-26T18:45:43Z`
- **Merkle Link:** `ac8e56949f71` → `0666e0cd080e`
- **Metadata:** `{"failure_mode":"SMALL_ANGLE_SO3_NORM_INFLATION","rejected_expr":"VEC3_norm_sq(vx + SO3_hat_x(wx, wy, wz, vx, vy, vz), vy + SO3_hat_y(wx, wy, wz, vx, vy, vz), vz + SO3_hat_z(wx, wy, wz, vx, vy, vz)) == VEC3_norm_sq(vx, vy, vz)","residual_id":"RES-V90-LIN-SO3-NORM","scar_hint":"PLAN-62_ISOMETRIC_512_CORTEX_AND_3D_SO3_KINEMATIC_PROOF_GRAMMAR","sha256":"31b4912c37aea3d1b05156965aab24c85e55b56c915f00e25f395a30ea82344b","unmined_tombstones":0,"witness":"{'vx': 0, 'vy': 1, 'vz': 0, 'wx': 1, 'wy': 0, 'wz': 0}"}`

Analytical falsification of `RES-V90-LIN-SO3-NORM`: `VEC3_norm_sq(vx + SO3_hat_x(wx, wy, wz, vx, vy, vz), vy + SO3_hat_y(wx, wy, wz, vx, vy, vz), vz + SO3_hat_z(wx, wy, wz, vx, vy, vz)) == VEC3_norm_sq(vx, vy, vz)` (witness `{'vx': 0, 'vy': 1, 'vz': 0, 'wx': 1, 'wy': 0, 'wz': 0}`, `unmined_tombstones=0`).

---

### `JRN-0461` — Refuted RES-V90-TAYLOR2-RODRIGUES-NORM (v9.0 Linearized 3D/Stereo Mirage)

- **Cycle:** `CYCLE-V9.0-STANDALONE-SPINOUT-512` | **Volume:** `VOL-II_FAILURES` | **Seq:** `461`
- **Valid Time:** `2026-12-26T18:45:43Z` | **Tx Time:** `2026-12-26T18:45:43Z`
- **Merkle Link:** `0666e0cd080e` → `110f6c5020a9`
- **Metadata:** `{"failure_mode":"TRUNCATED_RODRIGUES_QUARTIC_NORM_DRIFT","rejected_expr":"VEC3_norm_sq((2 * vx) + (2 * SO3_hat_x(wx, wy, wz, vx, vy, vz)) + SO3_hat_sq_x(wx, wy, wz, vx, vy, vz), (2 * vy) + (2 * SO3_hat_y(wx, wy, wz, vx, vy, vz)) + SO3_hat_sq_y(wx, wy, wz, vx, vy, vz), (2 * vz) + (2 * SO3_hat_z(wx, wy, wz, vx, vy, vz)) + SO3_hat_sq_z(wx, wy, wz, vx, vy, vz)) == 4 * VEC3_norm_sq(vx, vy, vz)","residual_id":"RES-V90-TAYLOR2-RODRIGUES-NORM","scar_hint":"PLAN-62_ISOMETRIC_512_CORTEX_AND_3D_SO3_KINEMATIC_PROOF_GRAMMAR","sha256":"baa5c315d0667fdb480b97b2d8eb4873045f2006631a07509ef8bf242ee6233c","unmined_tombstones":0,"witness":"{'vx': 0, 'vy': 1, 'vz': 0, 'wx': 1, 'wy': 0, 'wz': 0}"}`

Analytical falsification of `RES-V90-TAYLOR2-RODRIGUES-NORM`: `VEC3_norm_sq((2 * vx) + (2 * SO3_hat_x(wx, wy, wz, vx, vy, vz)) + SO3_hat_sq_x(wx, wy, wz, vx, vy, vz), (2 * vy) + (2 * SO3_hat_y(wx, wy, wz, vx, vy, vz)) + SO3_hat_sq_y(wx, wy, wz, vx, vy, vz), (2 * vz) + (2 * SO3_hat_z(wx, wy, wz, vx, vy, vz)) + SO3_hat_sq_z(wx, wy, wz, vx, vy, vz)) == 4 * VEC3_norm_sq(vx, vy, vz)` (witness `{'vx': 0, 'vy': 1, 'vz': 0, 'wx': 1, 'wy': 0, 'wz': 0}`, `unmined_tombstones=0`).

---

### `JRN-0462` — Refuted RES-V90-LIN-STEREO-DISP (v9.0 Linearized 3D/Stereo Mirage)

- **Cycle:** `CYCLE-V9.0-STANDALONE-SPINOUT-512` | **Volume:** `VOL-II_FAILURES` | **Seq:** `462`
- **Valid Time:** `2026-12-26T18:45:43Z` | **Tx Time:** `2026-12-26T18:45:43Z`
- **Merkle Link:** `110f6c5020a9` → `ff957e860334`
- **Metadata:** `{"failure_mode":"LINEARIZED_STEREO_INVERSE_DISPARITY_BIAS","rejected_expr":"(f_px * base_mm) * (((2 * d0) - disp_a) * disp_a) == (f_px * base_mm) * (d0 ** 2)","residual_id":"RES-V90-LIN-STEREO-DISP","scar_hint":"PLAN-62_ISOMETRIC_512_CORTEX_AND_3D_SO3_KINEMATIC_PROOF_GRAMMAR","sha256":"fdff4df230d978fd78b96460cd31b0bb0a9e4a28099798dd9848cf6fa0e7ae93","unmined_tombstones":0,"witness":"{'base_mm': 1, 'd0': 1, 'disp_a': 2, 'f_px': 1}"}`

Analytical falsification of `RES-V90-LIN-STEREO-DISP`: `(f_px * base_mm) * (((2 * d0) - disp_a) * disp_a) == (f_px * base_mm) * (d0 ** 2)` (witness `{'base_mm': 1, 'd0': 1, 'disp_a': 2, 'f_px': 1}`, `unmined_tombstones=0`).

---

### `JRN-0471` — Refuted V10_REF_GALILEAN_EUCLIDEAN_BOOST (v10.0 Exogenous Physical Mirage)

- **Cycle:** `CYCLE-V10.0-OPEN-HORIZON-COLLIDER` | **Volume:** `VOL-II_FAILURES` | **Seq:** `471`
- **Valid Time:** `2026-12-26T19:40:16Z` | **Tx Time:** `2026-12-26T19:40:16Z`
- **Merkle Link:** `88f9c1f229f4` → `3d05906a2230`
- **Metadata:** `{"certificate_sha256":"002ca8d8a41c2ebb720e7ab3c4829a9fbbcbb8882c7f040653c4db33d76b3b95","counterexample_witness":{"t":"1","v":"2","x":"-1"},"description":"Galilean Euclidean norm t'^2 + x'^2 == t^2 + x^2 under relativistic Lorentz boost","epoch":1,"failure_mode":"EXOGENOUS_PHYSICAL_MIRAGE_V10","refutation_id":"V10_REF_GALILEAN_EUCLIDEAN_BOOST","rejected_expr":"(((1 + v**2)/(1 - v**2))*t - (2*v/(1 - v**2))*x)**2 + (((1 + v**2)/(1 - v**2))*x - (2*v/(1 - v**2))*t)**2 == t**2 + x**2","residual_id":"V10_REF_GALILEAN_EUCLIDEAN_BOOST","scar_id":"V10_REF_GALILEAN_EUCLIDEAN_BOOST","sha256":"002ca8d8a41c2ebb720e7ab3c4829a9fbbcbb8882c7f040653c4db33d76b3b95","status":"REFUTED_WITH_COUNTEREXAMPLE","unmined_tombstones":0,"witness":{"t":"1","v":"2","x":"-1"}}`

Galilean Euclidean norm t'^2 + x'^2 == t^2 + x^2 under relativistic Lorentz boost. Witness: `{'t': '1', 'v': '2', 'x': '-1'}`.

---

### `JRN-0472` — Refuted V10_REF_CIRCULAR_ORBIT_SPEED (v10.0 Exogenous Physical Mirage)

- **Cycle:** `CYCLE-V10.0-OPEN-HORIZON-COLLIDER` | **Volume:** `VOL-II_FAILURES` | **Seq:** `472`
- **Valid Time:** `2026-12-26T19:40:16Z` | **Tx Time:** `2026-12-26T19:40:16Z`
- **Merkle Link:** `3d05906a2230` → `b0ef68c433db`
- **Metadata:** `{"certificate_sha256":"de9140ca0a50dd22d7c397a24f3b891bf8d584cfe6d2413956d1c45b3ede329a","counterexample_witness":{"t":"1"},"description":"Constant-speed circular mirage vx^2 + vy^2 == 1 on eccentric Kepler orbit (e=3/5)","epoch":1,"failure_mode":"EXOGENOUS_PHYSICAL_MIRAGE_V10","refutation_id":"V10_REF_CIRCULAR_ORBIT_SPEED","rejected_expr":"((-5 * (2*t / (1 + t**2))) / (1 - (3/5)*((1 - t**2)/(1 + t**2))))**2 + ((4 * ((1 - t**2)/(1 + t**2))) / (1 - (3/5)*((1 - t**2)/(1 + t**2))))**2 == 1","residual_id":"V10_REF_CIRCULAR_ORBIT_SPEED","scar_id":"V10_REF_CIRCULAR_ORBIT_SPEED","sha256":"de9140ca0a50dd22d7c397a24f3b891bf8d584cfe6d2413956d1c45b3ede329a","status":"REFUTED_WITH_COUNTEREXAMPLE","unmined_tombstones":0,"witness":{"t":"1"}}`

Constant-speed circular mirage vx^2 + vy^2 == 1 on eccentric Kepler orbit (e=3/5). Witness: `{'t': '1'}`.

---

### `JRN-0473` — Refuted V10_REF_ISOTROPIC_EULER_OMEGA (v10.0 Exogenous Physical Mirage)

- **Cycle:** `CYCLE-V10.0-OPEN-HORIZON-COLLIDER` | **Volume:** `VOL-II_FAILURES` | **Seq:** `473`
- **Valid Time:** `2026-12-26T19:40:16Z` | **Tx Time:** `2026-12-26T19:40:16Z`
- **Merkle Link:** `b0ef68c433db` → `e4450f31d1de`
- **Metadata:** `{"certificate_sha256":"46c666f64dca791976c379302a472157cde9866e4b205aa238c6a09ba8cafc00","counterexample_witness":{"lx":"1","ly":"2","lz":"-1"},"description":"Isotropic angular-velocity norm mirage wx^2 + wy^2 + wz^2 == L0^2 on asymmetric Euler top (I=[1,2,4])","epoch":1,"failure_mode":"EXOGENOUS_PHYSICAL_MIRAGE_V10","refutation_id":"V10_REF_ISOTROPIC_EULER_OMEGA","rejected_expr":"lx**2 + (ly/2)**2 + (lz/4)**2 == lx**2 + ly**2 + lz**2","residual_id":"V10_REF_ISOTROPIC_EULER_OMEGA","scar_id":"V10_REF_ISOTROPIC_EULER_OMEGA","sha256":"46c666f64dca791976c379302a472157cde9866e4b205aa238c6a09ba8cafc00","status":"REFUTED_WITH_COUNTEREXAMPLE","unmined_tombstones":0,"witness":{"lx":"1","ly":"2","lz":"-1"}}`

Isotropic angular-velocity norm mirage wx^2 + wy^2 + wz^2 == L0^2 on asymmetric Euler top (I=[1,2,4]). Witness: `{'lx': '1', 'ly': '2', 'lz': '-1'}`.

---

### `JRN-0474` — Refuted V10_REF_COMMUTATIVE_SO3_BRACKET (v10.0 Exogenous Physical Mirage)

- **Cycle:** `CYCLE-V10.0-OPEN-HORIZON-COLLIDER` | **Volume:** `VOL-II_FAILURES` | **Seq:** `474`
- **Valid Time:** `2026-12-26T19:40:16Z` | **Tx Time:** `2026-12-26T19:40:16Z`
- **Merkle Link:** `e4450f31d1de` → `12d695c65a2e`
- **Metadata:** `{"certificate_sha256":"3eb31d565692c94ca50b6188e50d8e5cdb372e7981ca913802472883e5585ded","counterexample_witness":{"ax":"1","ay":"2","az":"-1","bx":"3","by":"-2","bz":"0"},"description":"Abelian Lie-algebra mirage [A, B] == 0_3x3 for non-commuting so(3) generators","epoch":1,"failure_mode":"EXOGENOUS_PHYSICAL_MIRAGE_V10","refutation_id":"V10_REF_COMMUTATIVE_SO3_BRACKET","rejected_expr":"V10_REF_COMMUTATIVE_SO3_BRACKET == 0","residual_id":"V10_REF_COMMUTATIVE_SO3_BRACKET","scar_id":"V10_REF_COMMUTATIVE_SO3_BRACKET","sha256":"3eb31d565692c94ca50b6188e50d8e5cdb372e7981ca913802472883e5585ded","status":"REFUTED_WITH_COUNTEREXAMPLE","unmined_tombstones":0,"witness":{"ax":"1","ay":"2","az":"-1","bx":"3","by":"-2","bz":"0"}}`

Abelian Lie-algebra mirage [A, B] == 0_3x3 for non-commuting so(3) generators. Witness: `{'ax': '1', 'ay': '2', 'az': '-1', 'bx': '3', 'by': '-2', 'bz': '0'}`.

---

### `JRN-0483` — Refuted RES-V11-MIRAGE-EULER-EXPLICIT-OSC (v11.0 Trajectory Mirage)

- **Cycle:** `CYCLE-V11.0-TEMPORAL-TRAJECTORY-Z3` | **Volume:** `VOL-II_FAILURES` | **Seq:** `483`
- **Valid Time:** `2026-12-26T20:11:07Z` | **Tx Time:** `2026-12-26T20:11:07Z`
- **Merkle Link:** `100fe03aef82` → `8d2704d4a7ac`
- **Metadata:** `{"certificate_sha256":"c767e22b2841f861cabd82c0af546aabfa107848866428d84b520828f03aec39","description":"Explicit Euler harmonic oscillator conserves H = 2*q^2 + p^2","proof_strategy":"EXACT_QRATIONAL_CROSS_MULT+Z3_WITNESS","residual_id":"RES-V11-MIRAGE-EULER-EXPLICIT-OSC","status":"REFUTED_WITH_COUNTEREXAMPLE","witness":"{'p': '-1', 'q': '0'}","z3_used":true}`

Explicit Euler harmonic oscillator conserves H = 2*q^2 + p^2. Witness: `{'p': '-1', 'q': '0'}` (`strategy=EXACT_QRATIONAL_CROSS_MULT+Z3_WITNESS`).

---

### `JRN-0484` — Refuted RES-V11-MIRAGE-NONCENTRAL-KICK (v11.0 Trajectory Mirage)

- **Cycle:** `CYCLE-V11.0-TEMPORAL-TRAJECTORY-Z3` | **Volume:** `VOL-II_FAILURES` | **Seq:** `484`
- **Valid Time:** `2026-12-26T20:11:07Z` | **Tx Time:** `2026-12-26T20:11:07Z`
- **Merkle Link:** `8d2704d4a7ac` → `2dc188d9a1cc`
- **Metadata:** `{"certificate_sha256":"9dcd99ef93b4675483ef50db703bcd55d1f576afb029e39e4db27ffe16ac0ad0","description":"Non-central lateral velocity kick conserves angular momentum x*vy - y*vx","proof_strategy":"EXACT_QRATIONAL_CROSS_MULT+Z3_WITNESS","residual_id":"RES-V11-MIRAGE-NONCENTRAL-KICK","status":"REFUTED_WITH_COUNTEREXAMPLE","witness":"{'vx': '0', 'vy': '0', 'x': '-1', 'y': '0'}","z3_used":true}`

Non-central lateral velocity kick conserves angular momentum x*vy - y*vx. Witness: `{'vx': '0', 'vy': '0', 'x': '-1', 'y': '0'}` (`strategy=EXACT_QRATIONAL_CROSS_MULT+Z3_WITNESS`).

---

### `JRN-0485` — Refuted RES-V11-MIRAGE-BROKEN-CAYLEY-SIGN (v11.0 Trajectory Mirage)

- **Cycle:** `CYCLE-V11.0-TEMPORAL-TRAJECTORY-Z3` | **Volume:** `VOL-II_FAILURES` | **Seq:** `485`
- **Valid Time:** `2026-12-26T20:11:07Z` | **Tx Time:** `2026-12-26T20:11:07Z`
- **Merkle Link:** `2dc188d9a1cc` → `9c8a7f0de74f`
- **Metadata:** `{"certificate_sha256":"7fca628057b6e0407cdeaa2b97cb149866734185697c82af30234d0c19722ea1","description":"Wrong-sign spin update L' = L + w*(L) breaks Casimir norm ||L||^2","proof_strategy":"EXACT_QRATIONAL_CROSS_MULT+Z3_WITNESS","residual_id":"RES-V11-MIRAGE-BROKEN-CAYLEY-SIGN","status":"REFUTED_WITH_COUNTEREXAMPLE","witness":"{'lx': '0', 'ly': '0', 'lz': '0', 'w': '1/2'}","z3_used":true}`

Wrong-sign spin update L' = L + w*(L) breaks Casimir norm ||L||^2. Witness: `{'lx': '0', 'ly': '0', 'lz': '0', 'w': '1/2'}` (`strategy=EXACT_QRATIONAL_CROSS_MULT+Z3_WITNESS`).

---

### `JRN-0494` — Refuted RES-V111-MIRAGE-SMALL-ANGLE-UNFORCED (v11.1 Passive Linear Mirage)

- **Cycle:** `CYCLE-V11.1-EMBODIED-ACTUATOR-HIL` | **Volume:** `VOL-II_FAILURES` | **Seq:** `494`
- **Valid Time:** `2026-12-26T20:51:54Z` | **Tx Time:** `2026-12-26T20:51:54Z`
- **Merkle Link:** `f742c56f23bb` → `460da8b6de09`
- **Metadata:** `{"certificate_sha256":"9e6f2e148bc07970e170800f4ffc771a8c0e92416df3ba432278366254d490ea","description":"Passive unforced small-angle law fails under active bounded torque excitation","proof_strategy":"EXACT_QRATIONAL_CROSS_MULT+Z3_WITNESS","residual_id":"RES-V111-MIRAGE-SMALL-ANGLE-UNFORCED","status":"REFUTED_WITH_COUNTEREXAMPLE","witness":"{'J': '0', 'h': '-1', 'k': '-1', 'q': '0', 'u': '-1', 'w': '0'}","z3_used":true}`

Passive unforced small-angle law fails under active bounded torque excitation. Witness: `{'J': '0', 'h': '-1', 'k': '-1', 'q': '0', 'u': '-1', 'w': '0'}` (`strategy=EXACT_QRATIONAL_CROSS_MULT+Z3_WITNESS`).

---

### `JRN-0501` — Refuted RES-V112-MIRAGE-1D-STEREO-CONE-OF-CONFUSION (v11.2 Acoustic Geometric Illusion)

- **Cycle:** `CYCLE-V11.2-TETRAHEDRAL-ACOUSTIC` | **Volume:** `VOL-II_FAILURES` | **Seq:** `501`
- **Valid Time:** `2026-12-26T21:20:20Z` | **Tx Time:** `2026-12-26T21:20:20Z`
- **Merkle Link:** `014f9274f52c` → `8a66d53d5048`
- **Metadata:** `{"certificate_sha256":"c49adf3e51bd90cc1754c6b1ab896aec41355b4b49e697f05f658cf0dc7f013a","description":"1D stereo TDOA cannot resolve cone-of-confusion elevation/azimuth (depends only on sx, blind to sy,sz)","proof_strategy":"EXACT_QRATIONAL_CROSS_MULT+Z3_WITNESS","residual_id":"RES-V112-MIRAGE-1D-STEREO-CONE-OF-CONFUSION","status":"REFUTED_WITH_COUNTEREXAMPLE","witness":"{'a': '1', 'sx': '0', 'sy': '1'}","z3_used":true}`

1D stereo TDOA cannot resolve cone-of-confusion elevation/azimuth (depends only on sx, blind to sy,sz). Witness: `{'a': '1', 'sx': '0', 'sy': '1'}` (`strategy=EXACT_QRATIONAL_CROSS_MULT+Z3_WITNESS`).

---

### `JRN-0502` — Refuted RES-V112-MIRAGE-2D-PLANAR-MIRROR-FLIP (v11.2 Acoustic Geometric Illusion)

- **Cycle:** `CYCLE-V11.2-TETRAHEDRAL-ACOUSTIC` | **Volume:** `VOL-II_FAILURES` | **Seq:** `502`
- **Valid Time:** `2026-12-26T21:20:20Z` | **Tx Time:** `2026-12-26T21:20:20Z`
- **Merkle Link:** `8a66d53d5048` → `769f2b79c609`
- **Metadata:** `{"certificate_sha256":"3c3ef3094befb65eaae233e8355c14f0ccae900eb693331a9d4eb33a08e867db","description":"2D planar array suffers exact z -> -z mirror-flip symmetry (zero sensitivity to sign of sz)","proof_strategy":"EXACT_QRATIONAL_CROSS_MULT+Z3_WITNESS","residual_id":"RES-V112-MIRAGE-2D-PLANAR-MIRROR-FLIP","status":"REFUTED_WITH_COUNTEREXAMPLE","witness":"{'a': '1', 'sz': '1'}","z3_used":true}`

2D planar array suffers exact z -> -z mirror-flip symmetry (zero sensitivity to sign of sz). Witness: `{'a': '1', 'sz': '1'}` (`strategy=EXACT_QRATIONAL_CROSS_MULT+Z3_WITNESS`).

---

### `JRN-0511` — Refuted RES-V120-MIRAGE-OLS-OUTLIER-BIAS (v12.0 Noisy Sensor Mirage)

- **Cycle:** `CYCLE-V12.0-PARETO-CENTENNIAL` | **Volume:** `VOL-II_FAILURES` | **Seq:** `511`
- **Valid Time:** `2026-12-26T22:32:48Z` | **Tx Time:** `2026-12-26T22:32:48Z`
- **Merkle Link:** `2cbcdb3ebd1f` → `f29c92ad17a6`
- **Metadata:** `{"certificate_sha256":"f6bd7445dd6f7960d196d109211c2d85369cda9a33d7c2181d8b392331186b95","description":"Uncorrected noisy OLS/unforced residual absorbs torque/outlier bias into false invariant","proof_strategy":"EXACT_QRATIONAL_CROSS_MULT+Z3_WITNESS","residual_id":"RES-V120-MIRAGE-OLS-OUTLIER-BIAS","status":"REFUTED_WITH_COUNTEREXAMPLE","witness":"{'J': '0', 'k': '0', 'q': '0', 'u': '-1', 'w': '0'}","z3_used":true}`

Uncorrected noisy OLS/unforced residual absorbs torque/outlier bias into false invariant. Witness: `{'J': '0', 'k': '0', 'q': '0', 'u': '-1', 'w': '0'}` (`strategy=EXACT_QRATIONAL_CROSS_MULT+Z3_WITNESS`).

---

### `JRN-0512` — Refuted RES-V120-MIRAGE-UNDAMPED-ENERGY-UNDER-FRICTION (v12.0 Noisy Sensor Mirage)

- **Cycle:** `CYCLE-V12.0-PARETO-CENTENNIAL` | **Volume:** `VOL-II_FAILURES` | **Seq:** `512`
- **Valid Time:** `2026-12-26T22:32:48Z` | **Tx Time:** `2026-12-26T22:32:48Z`
- **Merkle Link:** `f29c92ad17a6` → `544e7fe6d385`
- **Metadata:** `{"certificate_sha256":"ae0f0f6a6c4ebd0238601b2f3b009fa26a1270df8d8fff1f9de73a0f9c255ed3","description":"Undamped energy conservation fails whenever viscous friction g != 0 dissipates work","proof_strategy":"EXACT_QRATIONAL_CROSS_MULT+Z3_WITNESS","residual_id":"RES-V120-MIRAGE-UNDAMPED-ENERGY-UNDER-FRICTION","status":"REFUTED_WITH_COUNTEREXAMPLE","witness":"{'g': '-1', 'h': '-1', 'k': '-3', 'm': '0', 'v': '0', 'x': '-1'}","z3_used":true}`

Undamped energy conservation fails whenever viscous friction g != 0 dissipates work. Witness: `{'g': '-1', 'h': '-1', 'k': '-3', 'm': '0', 'v': '0', 'x': '-1'}` (`strategy=EXACT_QRATIONAL_CROSS_MULT+Z3_WITNESS`).

---

### `JRN-0513` — Refuted RES-V120-MIRAGE-EXPLICIT-EULER-ENERGY-DRIFT (v12.0 Noisy Sensor Mirage)

- **Cycle:** `CYCLE-V12.0-PARETO-CENTENNIAL` | **Volume:** `VOL-II_FAILURES` | **Seq:** `513`
- **Valid Time:** `2026-12-26T22:32:48Z` | **Tx Time:** `2026-12-26T22:32:48Z`
- **Merkle Link:** `544e7fe6d385` → `7474e29dc055`
- **Metadata:** `{"certificate_sha256":"57a6bf4a241775fec1168d46dadbbef3ec35bf9a0ab91442ad7dc4fb414746c2","description":"Explicit Euler blows up mechanical energy by O(h^2) per step and fails exact balance","proof_strategy":"EXACT_QRATIONAL_CROSS_MULT+Z3_WITNESS","residual_id":"RES-V120-MIRAGE-EXPLICIT-EULER-ENERGY-DRIFT","status":"REFUTED_WITH_COUNTEREXAMPLE","witness":"{'h': '1', 'k': '-1', 'm': '-1', 'v': '-1', 'x': '0'}","z3_used":true}`

Explicit Euler blows up mechanical energy by O(h^2) per step and fails exact balance. Witness: `{'h': '1', 'k': '-1', 'm': '-1', 'v': '-1', 'x': '0'}` (`strategy=EXACT_QRATIONAL_CROSS_MULT+Z3_WITNESS`).

---

### `JRN-0522` — Refuted RES-V130-MIRAGE-NAIVE-COMMUTATIVE-LIE-DISTRIBUTIVE (v13.0 Structural / Conditioning Mirage)

- **Cycle:** `CYCLE-V13.0-METAPHYSICAL-CROSS-LOBE` | **Volume:** `VOL-II_FAILURES` | **Seq:** `522`
- **Valid Time:** `2026-12-26T22:58:41Z` | **Tx Time:** `2026-12-26T22:58:41Z`
- **Merkle Link:** `480ce6359268` → `fb61ddc85f3b`
- **Metadata:** `{"agenda_origin":"ENDOGENOUS_CROSS_LOBE_FUNCTOR","description":"Naive functor lift of commutative binomial square (A + B)^2 == A^2 + 2*A*B + B^2 into non-commutative so(3) matrices","proof_strategy":"matrix_lie_noncommutative_witness","residual_id":"RES-V130-MIRAGE-NAIVE-COMMUTATIVE-LIE-DISTRIBUTIVE","sha256":"296d78a4d0caaf3e9453a590529d3aed8be3c55ee3bf7e3c750e17702b90f858","source_lobe":"LOBE_1_DISCRETE","status":"REFUTED_IN_VOL_II","target_lobe":"LOBE_2_LIE_PROJECTIVE","witness":"A=L_z, B=L_y => (A+B)^2 - (A^2+2*A*B+B^2) == [B, A] != 0"}`

Naive functor lift of commutative binomial square (A + B)^2 == A^2 + 2*A*B + B^2 into non-commutative so(3) matrices. Witness: `A=L_z, B=L_y => (A+B)^2 - (A^2+2*A*B+B^2) == [B, A] != 0` (`strategy=matrix_lie_noncommutative_witness`).

---

### `JRN-0523` — Refuted RES-V130-MIRAGE-NAIVE-CROSS-PRODUCT-ASSOCIATIVITY (v13.0 Structural / Conditioning Mirage)

- **Cycle:** `CYCLE-V13.0-METAPHYSICAL-CROSS-LOBE` | **Volume:** `VOL-II_FAILURES` | **Seq:** `523`
- **Valid Time:** `2026-12-26T22:58:41Z` | **Tx Time:** `2026-12-26T22:58:41Z`
- **Merkle Link:** `fb61ddc85f3b` → `2c583d6eb555`
- **Metadata:** `{"agenda_origin":"ENDOGENOUS_CROSS_LOBE_FUNCTOR","description":"Naive functor lift of scalar multiplication associativity (u*v)*w == u*(v*w) into 3D cross-product / Lie bracket","proof_strategy":"vec3_nonassociative_witness","residual_id":"RES-V130-MIRAGE-NAIVE-CROSS-PRODUCT-ASSOCIATIVITY","sha256":"fdec8d740d1685f6a7168c2f8b6c3fb6afebf238914cab54e313c4ee74ae952c","source_lobe":"LOBE_1_DISCRETE","status":"REFUTED_IN_VOL_II","target_lobe":"LOBE_2_LIE_PROJECTIVE","witness":"u=(1, 0, 0), v=(1, 0, 0), w=(0, 1, 0) => (u x v) x w = (0, 0, 0) != (0, -1, 0) = u x (v x w)"}`

Naive functor lift of scalar multiplication associativity (u*v)*w == u*(v*w) into 3D cross-product / Lie bracket. Witness: `u=(1, 0, 0), v=(1, 0, 0), w=(0, 1, 0) => (u x v) x w = (0, 0, 0) != (0, -1, 0) = u x (v x w)` (`strategy=vec3_nonassociative_witness`).

---

### `JRN-0524` — Refuted RES-V130-NIST-OLS-CONDITIONING-TRAP (v13.0 Structural / Conditioning Mirage)

- **Cycle:** `CYCLE-V13.0-METAPHYSICAL-CROSS-LOBE` | **Volume:** `VOL-II_FAILURES` | **Seq:** `524`
- **Valid Time:** `2026-12-26T22:58:41Z` | **Tx Time:** `2026-12-26T22:58:41Z`
- **Merkle Link:** `2c583d6eb555` → `d338c16a338b`
- **Metadata:** `{"cond_vandermonde":6399000.0,"cond_xtx":40950000000000.0,"description":"Naive unscaled normal equations (X^T X)^-1 X^T y suffer cond(X^T X) > 1e12 and severe coefficient error on NIST Wampler degree-5 Vandermonde vs scaled SVD.","nist_ols_conditioning_trap_refuted":true,"normal_eq_max_coeff_err":5.67e-07,"normal_eq_rms":1.437e-07,"preset_id":"public:nist_wampler","proof_strategy":"condition_number_normal_eq_vs_svd","residual_id":"RES-V130-NIST-OLS-CONDITIONING-TRAP","sha256":"2dbd6e21160fe871548598018cf45d728d8abcd7355080c116a135b3cc2a4237","status":"REFUTED_IN_VOL_II","svd_scaled_max_coeff_err":2.672e-10,"svd_scaled_rms":2.596e-10,"witness":"cond(X^T X)=4.09e+13, max_err_normal=5.67e-07 vs max_err_svd=2.67e-10"}`

Naive unscaled normal equations (X^T X)^-1 X^T y suffer cond(X^T X) > 1e12 and severe coefficient error on NIST Wampler degree-5 Vandermonde vs scaled SVD.. Witness: `cond(X^T X)=4.09e+13, max_err_normal=5.67e-07 vs max_err_svd=2.67e-10` (`strategy=condition_number_normal_eq_vs_svd`).

---

### `JRN-0533` — Refuted RES-V140-MIRAGE-OPTICAL-TRANSPARENT-BARRIER (v14.0 Single-Modality Blind-Spot Mirage)

- **Cycle:** `CYCLE-V14.0-MULTIMODAL-RP2350` | **Volume:** `VOL-II_FAILURES` | **Seq:** `533`
- **Valid Time:** `2026-12-26T23:58:35Z` | **Tx Time:** `2026-12-26T23:58:35Z`
- **Merkle Link:** `b898c53c00ab` → `af192cf4f83d`
- **Metadata:** `{"description":"HW-01 stereo sees through an optically transparent barrier to z_opt while HW-02D acoustic chirp reflects off the specular plane (d_ac^2 = z_opt^2 + 4*h_m^2 != z_opt^2)","failure_mode":"SINGLE_MODALITY_OPTICAL_GLASS_BLIND_SPOT","proof_strategy":"Z3_SMT_Z3_SMT","rejected_expr":"d_ac == z_opt","residual_id":"RES-V140-MIRAGE-OPTICAL-TRANSPARENT-BARRIER","sha256":"f2d34db3dccaac452f1ba76c08761f13ab34ace8369c12b9080be9d191a34f5a","status":"REFUTED_IN_VOL_II","title":"Single-modality HW-01 optical stereo assumes d_ac == z_opt through glass barrier","witness":"z_opt=600, h_m=200 => d_ac^2=520000 != 360000 (z3_feasible=True)"}`

HW-01 stereo sees through an optically transparent barrier to z_opt while HW-02D acoustic chirp reflects off the specular plane (d_ac^2 = z_opt^2 + 4*h_m^2 != z_opt^2). Witness: `z_opt=600, h_m=200 => d_ac^2=520000 != 360000 (z3_feasible=True)` (`strategy=Z3_SMT_Z3_SMT`).

---

### `JRN-0534` — Refuted RES-V140-MIRAGE-FROZEN-SOUNDSPEED-THERMAL-DRIFT (v14.0 Single-Modality Blind-Spot Mirage)

- **Cycle:** `CYCLE-V14.0-MULTIMODAL-RP2350` | **Volume:** `VOL-II_FAILURES` | **Seq:** `534`
- **Valid Time:** `2026-12-26T23:58:35Z` | **Tx Time:** `2026-12-26T23:58:35Z`
- **Merkle Link:** `af192cf4f83d` → `0b17bf2b8b7a`
- **Metadata:** `{"description":"Using fixed c_0 = 343.2 m/s across -10..+55 C induces >5% range bias against optical ground truth; cross-organ ratio 2*a*tau_0 == r_opt*delta_tau_rms cancels c^2(T) identically","failure_mode":"SINGLE_MODALITY_THERMAL_SOUNDSPEED_DRIFT","proof_strategy":"Z3_SMT_Z3_SMT","rejected_expr":"c_t == c_0_const","residual_id":"RES-V140-MIRAGE-FROZEN-SOUNDSPEED-THERMAL-DRIFT","sha256":"01061fe2420f7e6eab8d62bd2f48b70ca13b08f1f562046ca34794a56b9cef36","status":"REFUTED_IN_VOL_II","title":"Single-modality HW-02D frozen c_0 = 343.2 m/s drifts across ambient thermal swings","witness":"T0=293K (343.2 m/s) vs T1=325K (361.4 m/s), delta_c=+18.2 m/s (z3_feasible=True)"}`

Using fixed c_0 = 343.2 m/s across -10..+55 C induces >5% range bias against optical ground truth; cross-organ ratio 2*a*tau_0 == r_opt*delta_tau_rms cancels c^2(T) identically. Witness: `T0=293K (343.2 m/s) vs T1=325K (361.4 m/s), delta_c=+18.2 m/s (z3_feasible=True)` (`strategy=Z3_SMT_Z3_SMT`).

---

### `JRN-0535` — Refuted RES-V140-MIRAGE-ENCODER-COUPLER-SLIP (v14.0 Single-Modality Blind-Spot Mirage)

- **Cycle:** `CYCLE-V14.0-MULTIMODAL-RP2350` | **Volume:** `VOL-II_FAILURES` | **Seq:** `535`
- **Valid Time:** `2026-12-26T23:58:35Z` | **Tx Time:** `2026-12-26T23:58:35Z`
- **Merkle Link:** `0b17bf2b8b7a` → `b3f9cbd97487`
- **Metadata:** `{"description":"Relying on motor-shaft encoder alone fails under coupler slip delta_theta != 0; fusing HW-01 XY + HW-02D 3D Hadamard range certifies exact lever-arm standoff sphere sx^2 + sy^2 + sz^2 == r_arm^2 + z0^2","failure_mode":"SINGLE_MODALITY_ENCODER_COUPLER_SLIP","proof_strategy":"Z3_SMT_Z3_SMT","rejected_expr":"r_enc == r_arm","residual_id":"RES-V140-MIRAGE-ENCODER-COUPLER-SLIP","sha256":"db3f5391e1b5fa12ef598c319fb16ae370cbbac08ca25ae4870db198d667b66c","status":"REFUTED_IN_VOL_II","title":"Single-modality HW-03 shaft encoder ignores mechanical coupler slip vs 3D bob track","witness":"r_arm=120, slip_err=35 => r_enc=155 != 120 (z3_feasible=True)"}`

Relying on motor-shaft encoder alone fails under coupler slip delta_theta != 0; fusing HW-01 XY + HW-02D 3D Hadamard range certifies exact lever-arm standoff sphere sx^2 + sy^2 + sz^2 == r_arm^2 + z0^2. Witness: `r_arm=120, slip_err=35 => r_enc=155 != 120 (z3_feasible=True)` (`strategy=Z3_SMT_Z3_SMT`).

---

### `JRN-0546` — Refuted RES-V150-MIRAGE-AFFINE-DISPARITY-DEPTH (v15.0 Pre-Embodiment Optical/Clock-Skew/SE3 Mirage)

- **Cycle:** `CYCLE-V15.0-XREAL-DOCK-AND-DAYDREAM` | **Volume:** `VOL-II_FAILURES` | **Seq:** `546`
- **Valid Time:** `2026-12-27T01:54:35Z` | **Tx Time:** `2026-12-27T01:54:35Z`
- **Merkle Link:** `5c94c5fe0b33` → `276358409ede`
- **Metadata:** `{"description":"Approximating depth linearly as z_m == z0 - k*disp fits two near points (d=16->2m, d=8->4m) but diverges catastrophically at far range (d=4 -> z_true=8m vs z_lin=5m); true projective invariance obeys hyperbolic z_m * disp == f*B and 4-point cross-ratio invariance.","failure_mode":"PROJECTIVE_HYPERBOLA_LINEARIZATION_MIRAGE","proof_strategy":"Z3_SMT_Z3_SMT","rejected_expr":"z_m == z0 - k * disp","residual_id":"RES-V150-MIRAGE-AFFINE-DISPARITY-DEPTH","sha256":"f6d190ecf20aba4f2c5f2313d4d154981749c114d94a890b195aee781475d29d","status":"REFUTED_IN_VOL_II","title":"Linearized affine disparity-to-depth approximation breaks hyperbolic stereo parallax","witness":"fB=32, d=4 => z_true=8 != z_lin=5 (z3_feasible=True)"}`

Approximating depth linearly as z_m == z0 - k*disp fits two near points (d=16->2m, d=8->4m) but diverges catastrophically at far range (d=4 -> z_true=8m vs z_lin=5m); true projective invariance obeys hyperbolic z_m * disp == f*B and 4-point cross-ratio invariance. Witness: `fB=32, d=4 => z_true=8 != z_lin=5 (z3_feasible=True)` (`strategy=Z3_SMT_Z3_SMT`).

---

### `JRN-0547` — Refuted RES-V150-MIRAGE-UNIDIRECTIONAL-CLOCK-SKEW-BIAS (v15.0 Pre-Embodiment Optical/Clock-Skew/SE3 Mirage)

- **Cycle:** `CYCLE-V15.0-XREAL-DOCK-AND-DAYDREAM` | **Volume:** `VOL-II_FAILURES` | **Seq:** `547`
- **Valid Time:** `2026-12-27T01:54:35Z` | **Tx Time:** `2026-12-27T01:54:35Z`
- **Merkle Link:** `276358409ede` → `77824b124723`
- **Metadata:** `{"description":"Estimating Aura-vs-Beam-Pro inter-USB clock skew from a single rotation direction phi_fwd / omega is biased by b0 / omega whenever static extrinsic phase b0 != 0; bidirectional reversal (phi_fwd - phi_rev) / (2 * omega) == dt cancels b0 identically.","failure_mode":"UNIDIRECTIONAL_CLOCK_SKEW_CONFOUND","proof_strategy":"Z3_SMT_Z3_SMT","rejected_expr":"phi_fwd == omega * dt","residual_id":"RES-V150-MIRAGE-UNIDIRECTIONAL-CLOCK-SKEW-BIAS","sha256":"275dc858e31a8018a57255e513c5d76f825066d47abc2b41cad8b3a5e9e9cb3e","status":"REFUTED_IN_VOL_II","title":"Unidirectional motion sweep confounds inter-USB clock skew delta_t with static lever-arm phase","witness":"b0=18, omega=2, dt=1 => phi_fwd=20 != 2 (z3_feasible=True)"}`

Estimating Aura-vs-Beam-Pro inter-USB clock skew from a single rotation direction phi_fwd / omega is biased by b0 / omega whenever static extrinsic phase b0 != 0; bidirectional reversal (phi_fwd - phi_rev) / (2 * omega) == dt cancels b0 identically. Witness: `b0=18, omega=2, dt=1 => phi_fwd=20 != 2 (z3_feasible=True)` (`strategy=Z3_SMT_Z3_SMT`).

---

### `JRN-0548` — Refuted RES-V150-MIRAGE-SE3-DIRECT-ROTATION-EQUALITY (v15.0 Pre-Embodiment Optical/Clock-Skew/SE3 Mirage)

- **Cycle:** `CYCLE-V15.0-XREAL-DOCK-AND-DAYDREAM` | **Volume:** `VOL-II_FAILURES` | **Seq:** `548`
- **Valid Time:** `2026-12-27T01:54:35Z` | **Tx Time:** `2026-12-27T01:54:35Z`
- **Merkle Link:** `77824b124723` → `0858392fb3c7`
- **Metadata:** `{"description":"Co-moving Aura and Beam Pro frames satisfy conjugate similarity R_A @ R_X == R_X @ R_B with identical trace tr(R_A) == tr(R_B), NOT direct equality R_A == R_B when [R_A, R_X] != 0.","failure_mode":"SE3_HAND_EYE_NON_COMMUTATIVE_MIRAGE","proof_strategy":"SO3_NON_COMMUTATIVE_MATRIX_WITNESS","rejected_expr":"R_A == R_B","residual_id":"RES-V150-MIRAGE-SE3-DIRECT-ROTATION-EQUALITY","sha256":"3d6211c9ea6dd28b62513820dfd2dd3b04c73be44ba0451238e296aaca4e0b59","status":"REFUTED_IN_VOL_II","title":"Naive SO(3) hand-eye identity R_A == R_B fails under non-identity extrinsic rotation R_X","witness":"||R_A - R_B||_F=1.8708 > 0 while ||R_A@R_X - R_X@R_B||_F=0.00e+00, |tr diff|=0.00e+00"}`

Co-moving Aura and Beam Pro frames satisfy conjugate similarity R_A @ R_X == R_X @ R_B with identical trace tr(R_A) == tr(R_B), NOT direct equality R_A == R_B when [R_A, R_X] != 0. Witness: `||R_A - R_B||_F=1.8708 > 0 while ||R_A@R_X - R_X@R_B||_F=0.00e+00, |tr diff|=0.00e+00` (`strategy=SO3_NON_COMMUTATIVE_MATRIX_WITNESS`).

---

### `JRN-0563` — Refuted RES-V151-MIRAGE-OPEN-MESH-ORIGIN-DEPENDENT-VOLUME (v15.1 Fabrication/Metrology Mirage)

- **Cycle:** `CYCLE-V15.1.0-FAB-GERBER-STL-UNBOXING` | **Volume:** `VOL-II_FAILURES` | **Seq:** `563`
- **Valid Time:** `2026-12-27T04:16:34Z` | **Tx Time:** `2026-12-27T04:16:34Z`
- **Merkle Link:** `3e4826299115` → `46480b6c2215`
- **Metadata:** `{"description":"Omitting a single boundary cap leaves unpaired half-edges (sum_f n_f * A_f != 0) so the signed tetrahedral volume sum shifts linearly with coordinate origin tz; watertight 2-manifold closure (0 open boundary edges) is necessary and sufficient for translation-invariant volume.","failure_mode":"NON_WATERTIGHT_OPEN_BOUNDARY_MIRAGE","proof_strategy":"HALF_EDGE_AND_Z3_Z3_SMT","rejected_expr":"V_tet_sum(mesh + shift) == V_tet_sum(mesh)","residual_id":"RES-V151-MIRAGE-OPEN-MESH-ORIGIN-DEPENDENT-VOLUME","sha256":"31e915822202841845f827f2af2e2bdf50ed6d2ff5efb64b82ca96f08eff9973","status":"REFUTED_IN_VOL_II","title":"Open non-watertight STL mesh yields origin-dependent volume and slicer rejection","witness":"open_box boundary_edges=4, flux_norm=12.00mm2, z3_feasible=True"}`

Omitting a single boundary cap leaves unpaired half-edges (sum_f n_f * A_f != 0) so the signed tetrahedral volume sum shifts linearly with coordinate origin tz; watertight 2-manifold closure (0 open boundary edges) is necessary and sufficient for translation-invariant volume. Witness: `open_box boundary_edges=4, flux_norm=12.00mm2, z3_feasible=True` (`strategy=HALF_EDGE_AND_Z3_Z3_SMT`).

---

### `JRN-0564` — Refuted RES-V151-MIRAGE-2WIRE-SHARED-RETURN-SHUNT-ERROR (v15.1 Fabrication/Metrology Mirage)

- **Cycle:** `CYCLE-V15.1.0-FAB-GERBER-STL-UNBOXING` | **Volume:** `VOL-II_FAILURES` | **Seq:** `564`
- **Valid Time:** `2026-12-27T04:16:34Z` | **Tx Time:** `2026-12-27T04:16:34Z`
- **Merkle Link:** `46480b6c2215` → `2f868f7bc7dd`
- **Metadata:** `{"description":"Measuring motor current across a shared 2-wire return injects 2 * I_load * R_lead voltage error and couples motor ground bounce into logic ADC ground; 4-wire Kelvin differential sensing (TP_SHUNT_KELVIN_P - TP_SHUNT_KELVIN_N) across a >= 2.50mm galvanic moat cancels both.","failure_mode":"SHARED_RETURN_GROUND_LOOP_MIRAGE","proof_strategy":"Z3_SMT_Z3_SMT","rejected_expr":"v_2wire == i_load * r_shunt","residual_id":"RES-V151-MIRAGE-2WIRE-SHARED-RETURN-SHUNT-ERROR","sha256":"000c60f01fa46a337e5c6fd60c9f86e71037a77a04d34ea4e90ed07e584fcfef","status":"REFUTED_IN_VOL_II","title":"2-wire shared-return shunt measurement confounds motor load current with trace resistance","witness":"i_load=5, r_shunt=2, r_lead=1 => v_2wire=20 != v_ideal=10 (z3_feasible=True)"}`

Measuring motor current across a shared 2-wire return injects 2 * I_load * R_lead voltage error and couples motor ground bounce into logic ADC ground; 4-wire Kelvin differential sensing (TP_SHUNT_KELVIN_P - TP_SHUNT_KELVIN_N) across a >= 2.50mm galvanic moat cancels both. Witness: `i_load=5, r_shunt=2, r_lead=1 => v_2wire=20 != v_ideal=10 (z3_feasible=True)` (`strategy=Z3_SMT_Z3_SMT`).

---

### `JRN-0578` — Refuted HIL-V160-MIRAGE-01_VISCOUS_ONLY_COULOMB_BLINDNESS (v16.0 HIL Digital-Twin Mirage)

- **Cycle:** `CYCLE-V16.0.0-SOVEREIGN-OVERNIGHT-HIL-CONSOLIDATION` | **Volume:** `VOL-II_FAILURES` | **Seq:** `578`
- **Valid Time:** `2026-12-27T08:16:03Z` | **Tx Time:** `2026-12-27T08:16:03Z`
- **Merkle Link:** `7d168d4ee433` → `988926103ccb`
- **Metadata:** `{"description":"Assuming viscous-only motor damping (b_visc * omega) ignores static/Coulomb friction tau_c != 0.","failure_mode":"HIL_DIGITAL_TWIN_MIRAGE_REFUTED","proof_strategy":"z3_smt","residual_id":"HIL-V160-MIRAGE-01_VISCOUS_ONLY_COULOMB_BLINDNESS","unmined_tombstones":0,"witness":"tau_c=1, b_visc=1, omega=2 -> viscous=2 != total=3","z3_feasible":true}`

Assuming viscous-only motor damping (b_visc * omega) ignores static/Coulomb friction tau_c != 0. Witness: `tau_c=1, b_visc=1, omega=2 -> viscous=2 != total=3` (`strategy=z3_smt`).

---

### `JRN-0579` — Refuted HIL-V160-MIRAGE-02_UNCOMPENSATED_FIXED_C0_THERMAL_TOF_DRIFT (v16.0 HIL Digital-Twin Mirage)

- **Cycle:** `CYCLE-V16.0.0-SOVEREIGN-OVERNIGHT-HIL-CONSOLIDATION` | **Volume:** `VOL-II_FAILURES` | **Seq:** `579`
- **Valid Time:** `2026-12-27T08:16:03Z` | **Tx Time:** `2026-12-27T08:16:03Z`
- **Merkle Link:** `988926103ccb` → `ab9eeef8bf95`
- **Metadata:** `{"description":"Assuming constant room-temperature speed of sound c_0 misestimates acoustic range across thermal drift.","failure_mode":"HIL_DIGITAL_TWIN_MIRAGE_REFUTED","proof_strategy":"z3_smt","residual_id":"HIL-V160-MIRAGE-02_UNCOMPENSATED_FIXED_C0_THERMAL_TOF_DRIFT","unmined_tombstones":0,"witness":"c_0=343, c_t=358, t_echo=1 -> fixed=343 != thermal=358","z3_feasible":true}`

Assuming constant room-temperature speed of sound c_0 misestimates acoustic range across thermal drift. Witness: `c_0=343, c_t=358, t_echo=1 -> fixed=343 != thermal=358` (`strategy=z3_smt`).

---

### `JRN-0580` — Refuted HIL-V160-MIRAGE-03_SINGLE_MODAL_OPTICAL_SPECULAR_DEPTH_ILLUSION (v16.0 HIL Digital-Twin Mirage)

- **Cycle:** `CYCLE-V16.0.0-SOVEREIGN-OVERNIGHT-HIL-CONSOLIDATION` | **Volume:** `VOL-II_FAILURES` | **Seq:** `580`
- **Valid Time:** `2026-12-27T08:16:03Z` | **Tx Time:** `2026-12-27T08:16:03Z`
- **Merkle Link:** `ab9eeef8bf95` → `0a8e8cd09c9f`
- **Metadata:** `{"description":"Single-modality stereo disparity equates specular virtual image depth (z_barrier + d_standoff) to true barrier depth.","failure_mode":"HIL_DIGITAL_TWIN_MIRAGE_REFUTED","proof_strategy":"z3_smt","residual_id":"HIL-V160-MIRAGE-03_SINGLE_MODAL_OPTICAL_SPECULAR_DEPTH_ILLUSION","unmined_tombstones":0,"witness":"z_barrier=1, d_standoff=1 -> optical_virtual=2 != true_barrier=1","z3_feasible":true}`

Single-modality stereo disparity equates specular virtual image depth (z_barrier + d_standoff) to true barrier depth. Witness: `z_barrier=1, d_standoff=1 -> optical_virtual=2 != true_barrier=1` (`strategy=z3_smt`).

---

### `JRN-0588` — JRN-0054 Quartermaster Z3 SMT Hardware Closure Sabotage Audit (6/6 Traps Caught)

- **Cycle:** `CYCLE-V16.1.0-QUARTERMASTER-BOM-CART-AGENT` | **Volume:** `VOL-II_FAILURES` | **Seq:** `588`
- **Valid Time:** `2026-12-27T16:16:24Z` | **Tx Time:** `2026-12-27T16:16:24Z`
- **Merkle Link:** `443e45a90a0c` → `428f2013cab7`
- **Metadata:** `{"all_traps_z3_python_parity":true,"jrn0054_sabotage_traps_caught":6,"unmined_tombstones":0,"wo_id":"WO-DRM-015-QUARTERMASTER-BOM-CART-AGENT-V161"}`

Refuted `6/6` sabotage BOM carts with minimal Z3 SMT counterexample witnesses and exact pure-Python parity: (1) 1.8V overdrive on raw 3.3V bus & unisolated 12V motor rail (<2.50mm creepage); (2) missing 4x 6-pin 0.5mm ZIF breakouts & 1.0mm pitch error; (3) USB-C cable ordered for USB Micro-B Pico 2 (SC1631); (4) bare unmounted 0.5mm SMD ZIF & bare LLGA-5 mic cut-tape in bench mode; (5) direct 12mA GPIO driving 2400pF MA40S4S piezo + sub-Nyquist 48kHz PCM + missing 47-ohm PDM_CLK termination; (6) duplicate paid SKU 32AK9232 & synthetic/OOS placeholder SKU.

---

### `JRN-0591` — RES-V162-SKU-CATEGORY-CROSSWIRE — Offline HW-02D Line L1 SKU Cross-Wire Scar & 8-Gate PMEL/Z3 Sabotage Audit (12/12 Traps Caught)

- **Cycle:** `CYCLE-V16.2.0-QUARTERMASTER-V11-HW03-AND-BENCH-CLOSURE` | **Volume:** `VOL-II_FAILURES` | **Seq:** `591`
- **Valid Time:** `2026-12-27T20:26:50Z` | **Tx Time:** `2026-12-27T20:26:50Z`
- **Merkle Link:** `1cb72df831bf` → `4b7811758836`
- **Metadata:** `{"all_traps_z3_python_parity":true,"hw02d_l1_sku_crosswire_repaired":true,"jrn0054_sabotage_traps_caught":12,"scar_id":"RES-V162-SKU-CATEGORY-CROSSWIRE","unmined_tombstones":0,"wo_id":"WO-DRM-016-QUARTERMASTER-V11-HW03-AND-BENCH-CLOSURE-V162","z3_eight_gate_verifier_active":true}`

Logged forensic scar `RES-V162-SKU-CATEGORY-CROSSWIRE` catching v16.1's offline SKU cross-wire on `HW-02D` Line `L1` (DigiKey `1528-4505-ND` is Adafruit `4505` Air Quality Gas Sensor; Adafruit `334` is 4-pin only). Repaired `HW-02D` Line `L1` to live-verified DigiKey `1528-5613-ND` (`Adafruit 5613` EYESPI pre-soldered 18-pin `0.5mm` FPC-to-`2.54mm` DIP breakout supporting pin-1 left-aligned 6-conductor FFC tabs at `1.95 USD`; custom-solder alt `Molex 0527460671` + `Chip Quik FPC050P010-ND`), and purged unverified synthetic Shopify `variant_id` stubs. Upgraded `Z3QuartermasterClosureGate` to 8 gates catching `12/12` sabotage carts with minimal Z3 SMT witnesses and 100% pure-Python parity (adding Gate 6 SKU Category & Split-Vendor Backorder Routing, Gate 7 Linear PSU Ripple/CC-Clamp/50% Kelvin Derating, and Gate 8 `ADuM3160`/`ADuM4160` USB Speed & `6N137` Opto Bandwidth).

---

### `JRN-0594` — RES-V163-INTEGER-PIXEL-GUARDBAND-AND-MICROBURST-CALIBRATION — Integer-Pixel Stereo Guardband Abstention (Z=1.8m 31.5mm / P(flip)=0.1602) & Fast-Tier Microburst/Sidecar Caching

- **Cycle:** `CYCLE-V16.3.0-PMEL-GUM-FIRST-POWER-AND-PYTEST-TURBO` | **Volume:** `VOL-II_FAILURES` | **Seq:** `594`
- **Valid Time:** `2026-12-27T22:45:05Z` | **Tx Time:** `2026-12-27T22:45:05Z`
- **Merkle Link:** `cba4b04653ab` → `128df6fa6e8b`
- **Metadata:** `{"asme_guardband_abstention_verified":true,"first_power_hazards_caught":8,"iso_gum_uncertainty_engine_verified":true,"scar_id":"RES-V163-INTEGER-PIXEL-GUARDBAND-AND-MICROBURST-CALIBRATION","unmined_tombstones":0,"wo_id":"WO-DRM-017-PMEL-GUM-BRINGUP-AND-PYTEST-TURBO-V163"}`

Logged metrology and benchmark scar `RES-V163-INTEGER-PIXEL-GUARDBAND-AND-MICROBURST-CALIBRATION`: (1) At `Z=1.8m` (`b=50.0mm`, `f=720.0px`), coarse/integer-pixel disparity (`0.350px` -> `sigma_Z=31.50mm`, `P(flip)=0.1602`) exceeds the `360.0mm` statutory 1:12 incline margin under ASME B89.7.3.1 and must abstain (`GUARDBAND_INDETERMINATE_RESCAN`). Resolved via Type A parabolic 2D ZNCC (`0.0176px` -> `U_95=3.27mm < 3.60mm` at `1.8m`, `0.96mm < 1.00mm` at `0.95m`), multi-pose `SE(3)` `250mm` baseline synthesis (`U_95=0.86mm < 1.00mm`), and `CONJ-AUTO-93` bidirectional USB clock-skew cancellation. (2) Normalized coupled contention microburst loads in `regime_transfer.py` to `max(256, eff_loads)` and added `mtime_ns` + BLAKE2b copy-on-write sidecar/ledger caching + read-only compiled SVD projection to reclaim fast-tier pytest headroom (`<= 12.5s`).

---

### `JRN-0597` — RES-V164-DREAMSTEM-6TRAP-HABITUATION-AND-CAUSAL-RING-AUDIT — Fixed-Sigma Heteroscedastic False Alarms, 10-Sigma EMI Spikes & 7-Trap Habituation Downlink Sabotage Defenses

- **Cycle:** `CYCLE-V16.4.0-DREAMSTEM-CAUSAL-RING-VILLE-HABITUATION` | **Volume:** `VOL-II_FAILURES` | **Seq:** `597`
- **Valid Time:** `2026-12-27T23:39:25Z` | **Tx Time:** `2026-12-27T23:39:25Z`
- **Merkle Link:** `79b660ab9b79` → `3d7429219ca0`
- **Metadata:** `{"binary_frame_bytes":60,"causal_ring_30s_horizon_verified":true,"emi_glitch_immunity_verified":true,"gum_ville_wake_gate_verified":true,"habituation_sabotage_traps_caught":7,"heteroscedastic_gum_immunity_verified":true,"scar_id":"RES-V164-DREAMSTEM-6TRAP-HABITUATION-AND-CAUSAL-RING-AUDIT","unmined_tombstones":0,"wo_id":"WO-DRM-018-DREAMSTEM-CAUSAL-RING-VILLE-HABITUATION-V164"}`

Logged DreamStem Tile-4 verification scar `RES-V164-DREAMSTEM-6TRAP-HABITUATION-AND-CAUSAL-RING-AUDIT`: (1) Across a `4x` stereo range excursion (`0.50m -> 2.10m`, `u_c^2` expanding `16.56x`), an unnormalized fixed-sigma wake gate false-triggers immediately, whereas `GUMNormalizedVilleWakeGate` normalized by `GUMUncertaintyEngine` (`max_rel_diff=1.81e-09`) maintains `0` false wakes while absorbing `>= 10`-sigma single and double EMI spikes via symmetric Huber clipping (`c_hub=3.5`). (2) After `10000` quiet steps, the `O(K_max=64)` sleeping-changepoint mixture (`0 < V_tilde_t < V_t`) exhibits zero deep-sleep blindness and localizes anomaly onset within `0.000s <= 0.5s`. (3) `Z3HabituationSafetyGate` blocks `7/7` downlink sabotage traps (taint injection, hypervisor relaxation, `Q16.16` overflow, stale/CRC corruption, `NaN`/lookahead ring frames, variance-inflating rules, and global sensory-deafness masks) with 100% Z3/Python parity.

---

### `JRN-0600` — RES-V165-UNFLOORED-HAAR-QUANTIZATION-AND-CLS-6TRAP-AUDIT — Unfloored 1/sqrt(N) Multi-Scale Quantization False-Wakes & 7-Trap Fractal CLS Safety Gate Defenses

- **Cycle:** `CYCLE-V16.5.0-FRACTAL-CLS-MEMORY-AND-RENORMALIZATION` | **Volume:** `VOL-II_FAILURES` | **Seq:** `600`
- **Valid Time:** `2026-12-28T00:21:13Z` | **Tx Time:** `2026-12-28T00:21:13Z`
- **Merkle Link:** `3745effe9a4f` → `ffec81942528`
- **Metadata:** `{"cls_sabotage_traps_caught":7,"episodic_furnace_suppression_verified":true,"haar_parseval_energy_conserved":true,"rg_sleep_zero_scar_forgetting_verified":true,"scale_breaking_gum_floor_verified":true,"scar_id":"RES-V165-UNFLOORED-HAAR-QUANTIZATION-AND-CLS-6TRAP-AUDIT","unmined_tombstones":0,"wo_id":"WO-DRM-019-FRACTAL-CLS-MEMORY-AND-RENORMALIZATION-V165"}`

Logged Fractal CLS Memory Pyramid verification scar `RES-V165-UNFLOORED-HAAR-QUANTIZATION-AND-CLS-6TRAP-AUDIT`: (1) Across `20480` ticks (`17.07h`) of stationary sub-floor quantization bias (`0.75 * u_sys_floor`), naive unfloored `1/sqrt(N)` variance scaling false-triggers at tick `1408`, whereas scale-breaking ISO GUM variance (`u_c^(ell) = sqrt(u_rand^2 / N_ell + u_sys_floor^2) >= u_sys_floor > 0`) inside convex `MultiScaleFractalVilleGate` achieves `0` false wakes (`100.00%` `M2` write suppression) while still capturing a `4h` slow sub-noise creep (`max_single_tick_snr=0.3182 sigma < 0.35`, `M0` wakes `= 0`, `M1` wakes at `ell=7`). (2) Orthonormal `L=12` Haar cascade spans `36.41h` in `56040 B < 262,144 B` RAM (`0` threads, Parseval rel_err `1.27e-15 < 1e-12`, `0` zero-padded gap buckets). (3) `RenormalizationSleepConsolidator` pins Volume II scars (`min_scar_cosine_retention=1.000000000`, `core_subspace_leakage_fro=1.83e-16 < 1e-12`, `rank_compression_ratio=0.9375`) and `Z3FractalMemorySafetyGate` catches `7/7` CLS sabotage traps with 100% Z3/Python parity.

---

### `JRN-0603` — RES-V170-MJX-LAZY-X64-FIDUCIARY-7TRAP-AND-PUBSUB-STALE-AUDIT — Eager JAX Float32 Drift Guard, Stale Pub/Sub Generation Drops & 7-Trap Fiduciary L4 Sleep Job Defenses

- **Cycle:** `CYCLE-V17.0.0-MJX-PUBSUB-L4-JOBS` | **Volume:** `VOL-II_FAILURES` | **Seq:** `603`
- **Valid Time:** `2026-12-28T01:45:33Z` | **Tx Time:** `2026-12-28T01:45:33Z`
- **Merkle Link:** `5404195a313e` → `9cbe673668aa`
- **Metadata:** `{"fiduciary_sabotage_traps_caught":7,"mjcf_stl_inertia_closure_verified":true,"pubsub_streaming_pull_fallback_verified":true,"scar_id":"RES-V170-MJX-LAZY-X64-FIDUCIARY-7TRAP-AND-PUBSUB-STALE-AUDIT","unmined_tombstones":0,"wo_id":"WO-DRM-020-MJX-PUBSUB-L4-JOBS-V170"}`

Logged v17.0.0 engineering & fiduciary verification scar `RES-V170-MJX-LAZY-X64-FIDUCIARY-7TRAP-AND-PUBSUB-STALE-AUDIT`: (1) Gated eager `jax` import in `fast_weights.py` behind `DREAMLAND_FAST_WEIGHTS_USE_JAX=1` (with `x64` enabled on opt-in) so installing `jax`/`mujoco-mjx` locally preserves exact float64 `< 1e-11` null-space orthogonality and sub-13.5s fast-tier pytest. (2) Closed `hardware/mjcf/hw03_pendulum_sled.xml` against watertight `hardware/stl/hw03_pendulum_sled.stl` (`1,000` faces, `mass_rel_err=1.00e-09`, `inertia_rel_err=3.85e-07`, `deadman <= 100 ms`), verified `0` spurious laws on `colored_ar1` noise decoys (`ENR=1.0000`), and kept `CONJ-AUTO-116` unminted. (3) Verified `PubSubWorkOrderStreamer` drops SHA-256 duplicates & stale out-of-order generations while falling back cleanly to `15.0s` GCS HEAD polling, and `Z3SleepJobFiduciaryGate` catches `7/7` cloud/MJX sabotage traps with 100% Z3/Python parity (`actual_spend_executed_usd=0.00`).

---

### `JRN-0606` — RES-V171-UNBOUNDED-BQ-AND-TRUSTED-PEER-CAPSULE-TRAP — Unbounded BigQuery Scan Guard, Peer Taint-0 Spoofing Quarantine & 7-Trap Federation/BigQuery Z3 Defenses

- **Cycle:** `CYCLE-V17.1.0-BQ-OBSERVATORY-WEBGPU-CAPSULES` | **Volume:** `VOL-II_FAILURES` | **Seq:** `606`
- **Valid Time:** `2026-12-28T02:42:12Z` | **Tx Time:** `2026-12-28T02:42:12Z`
- **Merkle Link:** `123ed06194a6` → `874e6bd056fc`
- **Metadata:** `{"bq_dry_run_50mib_guard_verified":true,"federation_bq_sabotage_traps_caught":7,"scar_id":"RES-V171-UNBOUNDED-BQ-AND-TRUSTED-PEER-CAPSULE-TRAP","unmined_tombstones":0,"webgpu_wgsl_observatory_verified":true,"wo_id":"WO-DRM-021-BQ-OBSERVATORY-WEBGPU-CAPSULES-V171","zero_trust_peer_quarantine_verified":true}`

Logged v17.1.0 epistemic security & FinOps verification scar `RES-V171-UNBOUNDED-BQ-AND-TRUSTED-PEER-CAPSULE-TRAP`: (1) Locked `BigQueryPublicObservatory` strictly to read-only `bigquery-public-data.*` with mandatory `QueryJobConfig(dry_run=True, use_query_cache=True)` pre-flight checks, `maximum_bytes_billed <= 52_428_800` (`50 MiB/query`), and a `<= 10 GiB/mo` cumulative ledger cap (`actual_spend_executed_usd=0.00`), blocking private projects, `INFORMATION_SCHEMA`, DML/DDL, and multi-statement SQL while blindly recovering `3` public scientific laws and abstaining on `2` decoys (`spurious_noise_laws_admitted=0`, `ENR=1.0000`, `CONJ-AUTO-116` unminted). (2) Enforced `TaintLevel=3` quarantine (`sensory.raw.peer_capsule.*`) on all inbound peer OCI v1.1 + Iroh `BLAKE3` capsules until `scrubber.py`, digest/signature verification, local independent Z3 SMT, and single-point AST mutant falsification pass (`zero_trust_peer_quarantine_verified=True`). (3) Verified `Z3FederationAndBQGate` catches `7/7` sabotage traps with 100% Z3/Python parity and audited zero-CDN `web/dreamland_webgpu_observatory.html` (`@compute @workgroup_size(64)`, strict `textContent`, Web Crypto SHA-256 + JS `blake3Hex`).

---

### `JRN-0609` — RES-V172-DEEP-LATENT-OVERFIT-AND-GUARDRAIL-CARTOGRAPHY-TRAP — Neural Overfit Decoys, Prime n=521 Mirage & 7-Guardrail Cliff-Edge Map

- **Cycle:** `CYCLE-V17.2.0-NOCTURNAL-ODYSSEY-DEEP-LATENT-DPP-GUARDRAILS` | **Volume:** `VOL-II_FAILURES` | **Seq:** `609`
- **Valid Time:** `2026-12-28T05:11:53Z` | **Tx Time:** `2026-12-28T05:11:53Z`
- **Merkle Link:** `62835f044b2f` → `0ed6db40ad04`
- **Metadata:** `{"guardrail_boundaries_mapped_count":7,"meta_scar_classes_discovered":3,"neural_overfit_decoy_rejected":true,"scar_id":"RES-V172-DEEP-LATENT-OVERFIT-AND-GUARDRAIL-CARTOGRAPHY-TRAP","spurious_noise_laws_admitted":0,"unmined_tombstones":0,"wo_id":"WO-DRM-022-NOCTURNAL-ODYSSEY-DEEP-LATENT-DPP-GUARDRAILS-V172"}`

Logged v17.2.0 Nocturnal Odyssey epistemic scar `RES-V172-DEEP-LATENT-OVERFIT-AND-GUARDRAIL-CARTOGRAPHY-TRAP`: (1) Act I rejected `3` overfitted neural chaotic/ARMA noise decoys (`spurious_noise_laws_admitted=0`) while recovering exact Koopman shear-inverted energy invariants where raw degree-2 fits failed (`raw_deg2_rel_var=0.2134890332319288`). (2) Act II broadcast counterexample hyperplanes across `P=16` fermionic DPP branches (`pruned=5`, `saved=40`). (3) Act III mapped `7/7` constitutional guardrail cliff-edges (`0` breaches), catching the adversarial `n=521` prime mirage via Z3 and discovering `3` structural meta-scar equivalence classes across Volume II.

---

### `JRN-0613` — SCAR-EDGE-SABOTEUR-V1721 — Zero-IQR ADC, Year-2255 Clock Poison, Plateau Storm & Non-Idempotent Audit Scars

- **Cycle:** `CYCLE-V17.2.1-SABOTEUR-EDGE-WAKE-HARDENING-AND-IDEMPOTENT-CORTEX` | **Volume:** `VOL-II_FAILURES` | **Seq:** `613`
- **Valid Time:** `2026-12-28T07:33:15Z` | **Tx Time:** `2026-12-28T07:33:15Z`
- **Merkle Link:** `c61058b2da08` → `b2bff53b5bc1`
- **Metadata:** `{"edge_mutant_kill_ratio":1.0,"fenced_cas_and_taint_attacks_blocked":true,"nan_barrier_quarantined":true,"net_retained_heap_bytes_10k":0,"plateau_shift_wakes_emitted":1,"scar_id":"SCAR-EDGE-SABOTEUR-V1721","unmined_tombstones":0,"wo_id":"WO-DRM-023-EDGE-WAKE-HARDENING-AND-IDEMPOTENT-CORTEX-V1721","year2255_clock_poison_defeated":true,"zero_iqr_quantized_crashes":0}`

Logged v17.2.1 edge-wake & Cloud Run resilience scar `SCAR-EDGE-SABOTEUR-V1721`: (1) Zero-IQR 12-bit quantized resting ADC streams crashed naive IQR denominators; hardened via ISO GUM Type-B quadrature floor `s_eff = sqrt((0.7413 * IQR)^2 + u_sys^2) >= u_sys > 0` (`zero_iqr_quantized_crashes=0`, `adc_false_wakes=0`). (2) Single-frame year-2255 forward clock poison evicted active 30s causal rings; defeated via default Two-Frame Temporal Corroboration (`> 4 * horizon_ns`) across all 4 DreamStem channels while allowing 2-frame corroborated multi-hour gaps. (3) Sustained 250-tick plateau storms flooded edge POSTs and heap growth; bounded via pre-allocated `64x193` `array('q')` circular log-histogram slab (`net_retained_heap_bytes_10k=0 B`), pre-quantile `NaN`/`Inf` quarantine, Huber `c_hub=3.5`, and `Order2TelescopingVilleGate` post-wake reset/cooldown (`plateau_shift_wakes_emitted=1`), verified by `6/6` single-point mutants killed (`ratio=1.0`). (4) Cloud Run `/app` Volume II ledger resolution and wall-clock digest drift closed via bundled `chronicles_ledger.jsonl` (`vol2_entries_scanned=170`) and Merkle-anchored read-only `NOCTURNAL_ODYSSEY_AUDIT` / `MORNING_POSTCARD` digests.

---

### `JRN-0616` — SCAR-XREAL-UNRECTIFIED-VERGENCE-MIRAGE-V173 — Naive Zero-Offset Disparity Mirage, Peak-Locking Bias & Synthetic Render Spoof Guard

- **Cycle:** `CYCLE-V17.3.0-XREAL-DROPZONE-PHOTON-INGEST-AND-BLIND-OOF` | **Volume:** `VOL-II_FAILURES` | **Seq:** `616`
- **Valid Time:** `2026-12-29T20:08:26Z` | **Tx Time:** `2026-12-29T20:08:26Z`
- **Merkle Link:** `252473ac5b13` → `42e391e00e9e`
- **Metadata:** `{"blind_oof_holdout_calibration_verified":true,"compensated_max_abs_err_mm":0.648,"dropzone_mutant_kill_ratio":1.0,"mirage_max_abs_err_mm":184.768,"scar_id":"SCAR-XREAL-UNRECTIFIED-VERGENCE-MIRAGE-V173","synthetic_render_graduation_blocked":true,"unmined_tombstones":0,"unrectified_zero_offset_mirage_refuted":true,"wo_id":"WO-DRM-024-XREAL-DROPZONE-PHOTON-INGEST-V173","z3_dropzone_sabotage_traps_caught":7}`

Logged v17.3.0 XREAL Beam Pro Wi-Fi Dropzone epistemic scar `SCAR-XREAL-UNRECTIFIED-VERGENCE-MIRAGE-V173`: (1) Fitting a naive zero-offset disparity law `Z = f * b / d_raw` strictly on Stops 1–2 (`700/950 mm`) absorbs static principal-point vergence `d_inf` into an inflated focal length and fails on held-out Stops 3–4 (`1350/1796 mm`, `mirage_max_abs_err_mm=184.768`). Refuted in favor of the 2-parameter vergence-compensated law `Z = f * b / (d_raw - d_inf)` (`compensated_max_abs_err_mm=0.648`, `clock_skew_residual_ms=0.01064 <= 0.05 ms`). (2) Discrete 3-point parabolic ZNCC peak-locking on sharp checkerboard edges biased sub-pixel disparity toward integer pixels; eliminated via Gaussian-smoothed Gauss-Newton / Lucas-Kanade bilinear refinement anchored at the ZNCC peak. (3) Blocked synthetic zero-shot-noise renders, homoscedastic noise, duplicated/shifted mono spoofs, and EIS-cropped streams at `TaintLevel=3` (`7/7` Z3 traps, `6/6` AST mutants killed, `ratio=1.0`, `CONJ-AUTO-116` strictly unminted until live physical-photon-attested capture).

---

### `JRN-0619` — SCAR-CAPSULE-DUPLICATE-MOP-AND-PLACEHOLDER-WITNESS-V1731 — Repeated MOP Concatenation, 'recorded' Placeholder Witness & Stale Chronos

- **Cycle:** `CYCLE-V17.3.1-CAPSULE-WITNESS-AND-COCKPIT-NERVE` | **Volume:** `VOL-II_FAILURES` | **Seq:** `619`
- **Valid Time:** `2026-12-29T20:55:24Z` | **Tx Time:** `2026-12-29T20:55:24Z`
- **Merkle Link:** `9974d3108faa` → `ffb9b6ba486c`
- **Metadata:** `{"failure_mode":"CAPSULE_DUPLICATE_MOP_AND_PLACEHOLDER_WITNESS","placeholder_recorded_witness_count":0,"scar_id":"SCAR-CAPSULE-DUPLICATE-MOP-AND-PLACEHOLDER-WITNESS-V1731","unique_meta_operators_exported":true,"unmined_tombstones":0,"witness":"prev_svd.operator_index had 203 rows (25 unique) and 22 Vol-II scars exported witness=='recorded'","wo_id":"WO-DRM-024B-CAPSULE-WITNESS-AND-COCKPIT-NERVE-V1731"}`

Logged v17.3.1 producer capsule hygiene scar `SCAR-CAPSULE-DUPLICATE-MOP-AND-PLACEHOLDER-WITNESS-V1731`: (1) Epoch runners concatenated `operator_index + applicable_meta_operators` without deduplicating by `operator_id`, repeating `MOP_67`/`MOP_87` slots across wake capsules; fixed via canonical `deduplicate_meta_operators` (`unique_meta_operators_exported=True`). (2) Volume II serialization fell back to placeholder `'recorded'` on 22 scars lacking `metadata.witness`; fixed via `extract_concrete_vol2_witness` parsing body regexes and structured counterexample fields (`placeholder_recorded_witness_count=0`). (3) Legacy `v5..v8` telemetry sub-dicts reporting `dream_tool_count` 7/8/9 sat at top-level; nested under `legacy_pre_spinout_archive` so top-level sidecars report `dream_tool_count=10`.

---

### `JRN-0622` — SCAR-C99-FLOOR-SHIFT-DC-DRIFT-AND-SWAR-CARRY-BLEED-V174 — C99 Asymmetric Floor-Shift DC Drift, Int32 Multiply Wrap & SWAR Carry Bleed

- **Cycle:** `CYCLE-V17.4.0-CODE-WIZARD-POLYGLOT-EXOTIC-FOUNDRY` | **Volume:** `VOL-II_FAILURES` | **Seq:** `622`
- **Valid Time:** `2026-12-29T21:55:28Z` | **Tx Time:** `2026-12-29T21:55:28Z`
- **Merkle Link:** `9f41c8f95604` → `e213c0a9ddee`
- **Metadata:** `{"failure_mode":"POLYGLOT_Q16_WRAP_DC_DRIFT_AND_SWAR_CARRY_BLEED","scar_id":"SCAR-C99-FLOOR-SHIFT-DC-DRIFT-AND-SWAR-CARRY-BLEED-V174","unmined_tombstones":0,"witness":"a32=65536,b32=65536 => i32_wrapped=0 != i64_exact=4294967296; (-1 >> 16) + (1 >> 16) = -1 != 0","wizard_mutant_kill_ratio":1.0,"wo_id":"WO-DRM-025-CODE-WIZARD-POLYGLOT-EXOTIC-FOUNDRY-V174","z3_translation_traps_caught":7}`

Logged v17.4.0 polyglot translation scar `SCAR-C99-FLOOR-SHIFT-DC-DRIFT-AND-SWAR-CARRY-BLEED-V174`: (1) Naive 32-bit Q16.16 multiplication wraps at `65536 * 65536 == 0` in 32-bit lanes; fixed via signed 64-bit intermediate promotion (`int64_t`). (2) Asymmetric floor right-shift maps `-1 >> 16 == -1` while `1 >> 16 == 0`, causing -1 LSB DC drift; fixed via odd-symmetric 64-bit Round-to-Nearest-Even (Z3 `QF_BV` `UNSAT` proved). (3) Unmasked SIMD-Within-A-Register lane addition bleeds carry bits across packed 16-bit lanes; fixed via `SWAR_LOW15_MASK` separation plus MSB xor merge (`8/8` wizard mutants killed).

---

### `JRN-0625` — SCAR-MEDIA-ZERO-LEN-JPEG-AND-A2A-TAINT0-SPOOF-V1741 — Zero-Length JPEG Segment Spin, Deep ISOBMFF Recursion & A2A Taint-0 Spoof

- **Cycle:** `CYCLE-V17.4.1-PHASE3-CI-FUZZ-AND-GCP-SLEEP-NERVE` | **Volume:** `VOL-II_FAILURES` | **Seq:** `625`
- **Valid Time:** `2026-12-29T22:17:23Z` | **Tx Time:** `2026-12-29T22:17:23Z`
- **Merkle Link:** `149e882eb650` → `bf628c71af9a`
- **Metadata:** `{"failure_mode":"ZERO_LEN_JPEG_LOOP_ISOBMFF_DEPTH_AND_A2A_TAINT0_SPOOF","phase3_mutant_kill_ratio":1.0,"scar_id":"SCAR-MEDIA-ZERO-LEN-JPEG-AND-A2A-TAINT0-SPOOF-V1741","unmined_tombstones":0,"witness":"jpeg=FFD8FFE10000FFD9 => ValueError(seg_len<2); a2a_claimed_taint=0,expr='eval(a)' => verified_taint=3","wo_id":"WO-DRM-025B-PHASE3-CI-FUZZ-AND-GCP-SLEEP-NERVE-V1741"}`

Logged v17.4.1 fuzz & A2A hardening scar `SCAR-MEDIA-ZERO-LEN-JPEG-AND-A2A-TAINT0-SPOOF-V1741`: (1) Zero-length JPEG markers (`seg_len < 2`) could stall header loops; fixed via strict `seg_len < 2 or pos + seg_len > n` bounds in `xreal_dropzone_ingestor.py`. (2) Deeply nested ISO-BMFF boxes and oversized dimensions/sample tables risked recursion or OOM; capped at `_depth <= 16`, `width/height <= 16384`, `sample_count <= 65536`. (3) Peer A2A capsules claiming `claimed_taint_level=0` without valid BLAKE3 digest or Z3 proof must remain quarantined at `TaintLevel=3` (`ZERO_TRUST_A2A_TAINT0_SPOOF_BLOCKED`, `8/8` Phase III mutants killed).

---

### `JRN-0628` — SCAR-FINITE-DIM-PREFIX-MIRAGES-AND-SORRY-SPOOF-V180 — Finite-Dimension Prefix Mirages & Comment-Disguised Sorry Spoofs

- **Cycle:** `CYCLE-V18.0.0-LEAN4-MATHLIB4-CONSTRUCTIVE-KERNEL` | **Volume:** `VOL-II_FAILURES` | **Seq:** `628`
- **Valid Time:** `2026-12-30T00:21:07Z` | **Tx Time:** `2026-12-30T00:21:07Z`
- **Merkle Link:** `d2a1a449e6c0` → `c86b5ffd45f4`
- **Metadata:** `{"failure_mode":"FINITE_DIM_PREFIX_MIRAGE_AND_SORRY_AXIOM_SPOOF","scar_id":"SCAR-FINITE-DIM-PREFIX-MIRAGES-AND-SORRY-SPOOF-V180","sorry_axioms_admitted":0,"unmined_tombstones":0,"witness":"d=4 => (d-1)*(d-2)*(d-3)=6 != 0; d=1,n=1 => sum=3 != 4; so/-x-/rry blocked (7/7 traps, 0 sorry)","wo_id":"WO-DRM-026-LEAN4-MATHLIB4-CONSTRUCTIVE-KERNEL-V180","zero_sorry_sabotage_traps_caught":7}`

Logged v18.0.0 Lean 4 constructive kernel scar `SCAR-FINITE-DIM-PREFIX-MIRAGES-AND-SORRY-SPOOF-V180`: (1) `(d-1)*(d-2)*(d-3)==0` holds on `d in {1,2,3}` but fails at `d=4` (`val=6 != 0`). (2) Unscaled Hockey-Stick sum holds at `d=0` but fails at `d=1, n=1` (`sum=3 != 4`). (3) `ZeroSorryAxiomAuditor` blocked `7/7` traps including comment-disguised `so/-x-/rry`, `admit`, custom `axiom`, `unsafeCoerce`, `@[extern]`, finite-dim match tables, and `TaintLevel=3` bypasses.

---

### `JRN-0632` — SCAR-EGRAPH-UNSOUND-CANCEL-AND-SORT-CONFUSION-V181 — E-Graph Rewrite & Blowup Guards

- **Cycle:** `CYCLE-V18.1.0-EGGLOG-EQUALITY-SATURATION` | **Volume:** `VOL-II_FAILURES` | **Seq:** `632`
- **Valid Time:** `2026-12-30T00:30:41Z` | **Tx Time:** `2026-12-30T00:30:41Z`
- **Merkle Link:** `14bfcfe88bdb` → `036374d69633`
- **Metadata:** `{"failure_mode":"EGRAPH_SOUNDNESS_AND_BLOWUP","scar_id":"SCAR-EGRAPH-UNSOUND-CANCEL-AND-SORT-CONFUSION-V181","unmined_tombstones":0,"witness":"a/b->a rejected; TRIG_WAVE->LIE_SO3_SE3 blocked; enodes=4096>2048 capped; py_eval blocked","wo_id":"WO-DRM-027-EGGLOG-EQUALITY-SATURATION-CANONICALIZER-V181"}`

Logged v18.1.0 e-graph scar blocking `a/b -> a`, `TRIG_WAVE`->`LIE_SO3_SE3` cross-sort union, `>2048` enode blowup, missing pole guards, `py_eval` escapes, and `TaintLevel=3` direct promotions (`7/7` traps, `8/8` mutants).

---

### `JRN-0636` — SCAR-FINITE-DIFF-NOISE-AND-SMALL-ANGLE-MIRAGE-V182 — Weak-Form & U_95 Interval Guards

- **Cycle:** `WO-DRM-028-V182` | **Volume:** `VOL-II_FAILURES` | **Seq:** `636`
- **Valid Time:** `2026-12-30T00:47:25Z` | **Tx Time:** `2026-12-30T00:47:25Z`
- **Merkle Link:** `67bf84e17289` → `fa8531488315`
- **Metadata:** `{"failure_mode":"FINITE_DIFF_NOISE_AND_INTERVAL_UNSOUNDNESS","scar_id":"SCAR-FINITE-DIFF-NOISE-AND-SMALL-ANGLE-MIRAGE-V182","unmined_tombstones":0,"witness":"naive FD omega_rel_error>0.35; small-angle |sin(theta)-theta|>U_95 witness box emitted; delta==0 rejected","wo_id":"WO-DRM-028-DREAL-WEAK-PYSINDY-TRANSCENDENTAL-FIELD-V182"}`

Logged v18.2.0 scar refuting naive finite-difference blowup (omega_rel_err > 50x) and small-angle sin(theta) approx theta mirage via C^4 weak-form bump integration and outward-rounded interval counterexample boxes (7/7 traps, 8/8 mutants).

---

### `JRN-0640` — SCAR-FPGA-CDC-LATCH-WRAPAROUND-V183 — Hardware Safety & Formal RTL Guards

- **Cycle:** `WO-DRM-029-V183` | **Volume:** `VOL-II_FAILURES` | **Seq:** `640`
- **Valid Time:** `2026-12-30T01:00:53Z` | **Tx Time:** `2026-12-30T01:00:53Z`
- **Merkle Link:** `07c459bf9618` → `04f0cbda9cf0`
- **Metadata:** `{"failure_mode":"FPGA_RTL_CDC_AND_DEADMAN_SAFETY","scar_id":"SCAR-FPGA-CDC-LATCH-WRAPAROUND-V183","unmined_tombstones":0,"witness":"unwrapped 24-bit cnt wraps to 0 at 2^24; 32-bit sum overflows; direct async CDC blocked; TaintLevel=3 rejected","wo_id":"WO-DRM-029-YOWASP-FPGA-NANOSECOND-WAVEFRONT-V183"}`

Logged v18.3.0 RTL scar catching single-FF metastable CDC, inferred combo latches, narrow signed 32-bit 16-ch overflow, 24-bit deadman wraparound past 16,000,000 ticks, tx_enable bypass, comb feedback loops, and TaintLevel=3 bitstream lowering (7/7 traps, 8/8 mutants).

---

### `JRN-0644` — SCAR-XREAL-HANDHELD-STATIONARY-VARIANCE-MIRAGE-V184 — Handheld Sway Variance Mirage & Zero-Offset Disparity Bias

- **Cycle:** `WO-DRM-030-V184` | **Volume:** `VOL-II_FAILURES` | **Seq:** `644`
- **Valid Time:** `2026-12-30T03:24:17Z` | **Tx Time:** `2026-12-30T03:24:17Z`
- **Merkle Link:** `2c36460d2f52` → `31613898aa48`
- **Metadata:** `{"failure_mode":"HANDHELD_STATIONARY_VARIANCE_AND_ZERO_OFFSET_MIRAGE","scar_id":"SCAR-XREAL-HANDHELD-STATIONARY-VARIANCE-MIRAGE-V184","unmined_tombstones":0,"witness":"d_inf=2.37097px omitted -> 2.44712px vs 0.20283px rectified; verdict=GUARDBAND_INDETERMINATE_RESCAN","wo_id":"WO-DRM-030-XREAL-MG62781-SV-HANDHELD-INGEST-PIN01-V184"}`

Refuted naive tripod-variance averaging and zero-offset disparity (`d_inf=0`) on real handheld XREAL Beam Pro `#MG62781` Full-SBS `SV_20261229_*.mp4` frames: `rmse_disp_mirage_oof_px=2.44712` vs `rmse_disp_rect_oof_px=0.20283` (`d_inf=2.37097 px`, `8/8` mutants killed). Honest real-photon verdict: `GUARDBAND_INDETERMINATE_RESCAN` (`CONJ-AUTO-116` reserved=True).

---

### `JRN-0647` — SCAR-CI-UNPINNED-LOCKFILE-AND-MISSING-PYTEST-V1841 — Unpinned requirements.txt OSV Advisories & --no-deps Missing pytest

- **Cycle:** `WO-DRM-031-V1841` | **Volume:** `VOL-II_FAILURES` | **Seq:** `647`
- **Valid Time:** `2026-12-30T05:25:44Z` | **Tx Time:** `2026-12-30T05:25:44Z`
- **Merkle Link:** `ca315af1c0a5` → `b1c4ad33b6e7`
- **Metadata:** `{"failure_mode":"UNPINNED_LOCKFILE_AND_OMITTED_DEV_CI_DEPS","scar_id":"SCAR-CI-UNPINNED-LOCKFILE-AND-MISSING-PYTEST-V1841","unmined_tombstones":0,"witness":"v18.4.0 CI: pytest exit 127 (--no-deps) + osv-scanner exit 1 (unpinned >= & pytest 8.4.2 GHSA-6w46-j5rx-g56g)","wo_id":"WO-DRM-031-GITHUB-ACTIONS-CI-GREEN-V1841"}`

Live v18.4.0 GitHub Actions run failed because requirements.txt omitted pytest/hypothesis/cryptography/python-multipart while installing -e . with --no-deps (exit 127), and used unpinned >= ranges tripping osv-scanner (plus pytest 8.4.2 GHSA-6w46-j5rx-g56g). Fixed via exact-pinned 14-package lockfile parity, pytest 9.2.0, egg-info audit filtering, warmed import latency checks, and osv-scanner-action@v2.2.2.

---

### `JRN-0650` — SCAR-COCKPIT-SELFCHECK-LIVE-PTY-CLOBBER-AND-UNBOUNDED-SOAK-V185 — Synthetic Self-Check Clobbering Live PTY Ring & Unbounded Overnight Runs

- **Cycle:** `WO-DRM-032-V185` | **Volume:** `VOL-II_FAILURES` | **Seq:** `650`
- **Valid Time:** `2026-12-30T07:28:49Z` | **Tx Time:** `2026-12-30T07:28:49Z`
- **Merkle Link:** `8298f3a4b143` → `2f83c784b9b9`
- **Metadata:** `{"failure_mode":"SELFCHECK_PTY_CLOBBER_AND_UNBOUNDED_SOAK","scar_id":"SCAR-COCKPIT-SELFCHECK-LIVE-PTY-CLOBBER-AND-UNBOUNDED-SOAK-V185","unmined_tombstones":0,"witness":"run_ci_hotfix_v1841_epoch unconditionally wrote cw_audit['sample_ring'] to COCKPIT_PTY_RING_BLOB","wo_id":"WO-DRM-032-WAVE2-NOCTURNAL-MARATHON-COCKPIT-V185"}`

Prior autonomy epochs unconditionally wrote synthetic cw_audit['sample_ring'] to live dreamland/lab_nerve/pty_tail_ring.json, masking real marathon telemetry. Fixed via explicit CockpitFlightRecorder(persist_gcs=False, is_self_check=True) isolation, removing sample_ring writes from PLAN-94 epochs, and gating overnight marathons with Z3NocturnalMarathonGate (7/7 traps, <= 480m wall cap, Order-2 Ville alpha-wealth, TW_1 auto-quiescence, 0 paid L4 spend).

---

### `JRN-0653` — SCAR-TIER2-TF32-DRIFT-AND-UNESCROWED-GPU-DISPATCH-V190 — 10-bit TF32 Schur-Complement Drift & Unescrowed Serverless GPU Dispatch

- **Cycle:** `WO-DRM-033-V190` | **Volume:** `VOL-II_FAILURES` | **Seq:** `653`
- **Valid Time:** `2026-12-30T10:13:25Z` | **Tx Time:** `2026-12-30T10:13:25Z`
- **Merkle Link:** `70d4f16ff5c6` → `1107a5f4908e`
- **Metadata:** `{"failure_mode":"TF32_PRECISION_DRIFT_AND_UNESCROWED_GPU_DISPATCH","scar_id":"SCAR-TIER2-TF32-DRIFT-AND-UNESCROWED-GPU-DISPATCH-V190","unmined_tombstones":0,"witness":"tf32_simulated_rel_err=0.02381 on conditioned Schur-complement projection vs fp32_highest_f64_rel_err=7.55e-8","wo_id":"WO-DRM-033-TIER2-L4-SERVERLESS-GPU-SLEEP-JOBS-V190"}`

10-bit TF32 matmul precision induces ~2.38e-2 relative error on conditioned Schur-complement projections relative to float64 sufficient statistics, while unescrowed Cloud Run GPU jobs risk silent billing overrun. Fixed by enforcing jax_default_matmul_precision='highest' + jax_enable_x64=True reductions, two-phase atomic if_generation_match escrow (30 USD default / 100 USD hard cap, cpu-free auto-downgrade), 9-trap Z3Tier2L4FiduciaryGovernor (100% parity), 8/8 mutant kill, and honest jax.devices() attestation.

---

### `JRN-0656` — SCAR-DROPPED-CORRELATED-JACOBIAN-AND-UNSCRUBBED-GCS-V191 — Dropped Stereo Jacobian Cross-Covariance & Unscrubbed Cloud Media Upload

- **Cycle:** `WO-DRM-034-V191` | **Volume:** `VOL-II_FAILURES` | **Seq:** `656`
- **Valid Time:** `2026-12-30T17:53:32Z` | **Tx Time:** `2026-12-30T17:53:32Z`
- **Merkle Link:** `7968f12d0cc1` → `e9090dc0dca5`
- **Metadata:** `{"failure_mode":"DROPPED_JACOBIAN_COVARIANCE_AND_UNSCRUBBED_UPLOAD","scar_id":"SCAR-DROPPED-CORRELATED-JACOBIAN-AND-UNSCRUBBED-GCS-V191","unmined_tombstones":0,"witness":"ADA_405_2 u_c_naive_diagonal_mm=25.18488 vs u_c_correlated_mm=31.35219; Z3 traps 9/9 caught","wo_id":"WO-DRM-034-L4-REAL-CLIP-PIN01-STATUTORY-CEGIS-V191"}`

Ignoring correlated stereo-plane cross-covariance (rho_ab != 0) understates ADA 405.2 running-slope standard uncertainty (25.185 mm naive diagonal vs 31.352 mm full J*Sigma*J^T), risking false PASS/FAIL verdicts inside the ASME B89.7.3.1 w=1.0 guardband. Uploading unscrubbed MP4s risks leaking ISOBMFF GPS/serial atoms. Fixed by local in-memory scrubbing before SHA-256/BLAKE3 staging, full J*Sigma*J^T propagation, Z3 CEGIS active-rescan synthesis, 9/9 Z3 traps, and 8/8 mutant kill (1.0).

---

### `JRN-0659` — SCAR-XREAL-EYE-PROPRIETARY-BRIDGE-NO-STANDALONE-USB-V192 — XREAL Eye Proprietary Bridge Exclusion & Multi-Serial ADB Routing

- **Cycle:** `WO-DRM-035-V192` | **Volume:** `VOL-II_FAILURES` | **Seq:** `659`
- **Valid Time:** `2026-12-30T19:37:58Z` | **Tx Time:** `2026-12-30T19:37:58Z`
- **Merkle Link:** `d6086cff35d1` → `9df5dbcac47d`
- **Metadata:** `{"failure_mode":"PROPRIETARY_ACCESSORY_BRIDGE_NO_STANDALONE_USB","scar_id":"SCAR-XREAL-EYE-PROPRIETARY-BRIDGE-NO-STANDALONE-USB-V192","unmined_tombstones":0,"witness":"XREAL Eye X7011 has 0 standalone USB-C/UVC host interfaces (requires proprietary glasses bridge); Trio Dock pivoted to Aura 64mm + Beam Pro 50mm + Z Fold 6 SM-F956* Flex-Mode witness; 9/9 Z3 traps caught","wo_id":"WO-DRM-035-HETEROGENEOUS-TRIO-DOCK-AND-YEAR-END-L4-SOAK-V192"}`

Empirical bench inspection confirmed XREAL Eye X7011 has no standalone USB-C/UVC host interface (requires proprietary glasses bridge). Reclassified honestly as EXCLUDED_NO_STANDALONE_USB and pivoted Trio Dock to Aura (64.0 mm USB 3.1 5 Gbps) + Beam Pro (50.0 mm dual-50MP) + Samsung Galaxy Z Fold 6 (SM-F956* Flex-Mode stationary witness) with deterministic adb -s <serial> routing and 9/9 Z3 traps.

---

### `JRN-0663` — SCAR-ASTRO-MALMQUIST-AND-SIDEREAL-NYQUIST-MIRAGES-V193 — Malmquist Flux Truncation, Sidereal Nyquist Alias & 1.36 TB WISE Guard

- **Cycle:** `WO-DRM-036-V193` | **Volume:** `VOL-II_FAILURES` | **Seq:** `663`
- **Valid Time:** `2026-12-30T22:27:55Z` | **Tx Time:** `2026-12-30T22:27:55Z`
- **Merkle Link:** `0a7bcb9583db` → `6cf06ee99d46`
- **Metadata:** `{"failure_mode":"MALMQUIST_FLUX_TRUNCATION_AND_SIDEREAL_NYQUIST_MIRAGES","scar_id":"SCAR-ASTRO-MALMQUIST-AND-SIDEREAL-NYQUIST-MIRAGES-V193","unmined_tombstones":0,"witness":"Malmquist flux-truncated naive_r2=0.9200 collapses to volume-complete box_r2=0.0003 (<=80 pc); 1-sidereal-day (0.99726957 d) Nyquist strobe collapses on out-of-window phase holdout; unpruned 1.36 TB wise_all_sky_data_release.mep_wise scan blocked (>50 MiB); 9/9 Z3 traps caught","wo_id":"WO-DRM-036-TILE51-DEEP-ASTRONOMY-EXOGENOUS-L4-FLIGHT-V193"}`

Exogenous astronomical discovery exposed three high-leverage mirages: Malmquist flux-truncated catalogs (naive_r2=0.9200 collapsing to volume-complete box_r2=0.0003 for d<=80 pc), 1-sidereal-day (0.99726957 d) Nyquist stroboscopic aliasing collapsing on cross-window phase holdout, and unpruned 1.36 TB wise_all_sky_data_release.mep_wise scans blocked by BigQueryPublicObservatory v2.0 HTM <50 MiB guard.

---

### `JRN-0667` — SCAR-BLIND-SOLVER-HINT-LEAKAGE-AND-TF32-HIGHAM-SEAMS-V194 — Blind Hint Leakage, 6 Mirage Streams & 4 v19.3.0 Saboteur Seams

- **Cycle:** `WO-DRM-037-V194` | **Volume:** `VOL-II_FAILURES` | **Seq:** `667`
- **Valid Time:** `2026-12-31T01:20:11Z` | **Tx Time:** `2026-12-31T01:20:11Z`
- **Merkle Link:** `98727844b979` → `e7696d6dcf10`
- **Metadata:** `{"failure_mode":"BLIND_HINT_LEAKAGE_AND_TF32_HIGHAM_SEAMS","scar_id":"SCAR-BLIND-SOLVER-HINT-LEAKAGE-AND-TF32-HIGHAM-SEAMS-V194","unmined_tombstones":0,"witness":"6/6 mirage streams rejected (near-commensurate Kepler field, Gaia d^2*sigma_mu^2 dispersion inflation, Malmquist cut, 0.99726957 d Nyquist alias, chaotic Henon, ARMA/Levy); 0 hints in solver AST; 4/4 v19.3.0 seams repaired (DD-DRYRUN-CONJ-*, Higham 8*sqrt(K)*eps_fp32 >=50x TF32 sep, dynamic postcard, Omnibus H1 stamper); 10/10 Z3 traps caught","wo_id":"WO-DRM-037-FROZEN-BLIND-ASTRO-COLLIDER-AND-LOBE45-THERMO-V194"}`

Zero-hint blind discovery locked solver_ast_sha256 pre-ingest and rejected all 6 mirage/decoy streams (near-commensurate Kepler field multiples, Gaia d^2*sigma_mu^2 parallax-dispersion inflation, Malmquist flux cut, 0.99726957 d sidereal Nyquist alias, chaotic Henon multi-lag, ARMA/Levy noise). Closed 4 v19.3.0 saboteur seams: dry-run DAYDREAM IDs prefixed DD-DRYRUN-CONJ-*, TF32 gate calibrated to Higham max(1e-5, 8*sqrt(K)*eps_fp32) with >=50x separation, dynamic nocturnal morning_postcard hydration, and Omnibus H1 banner stamper.

---

### `JRN-0672` — SCAR-VACUOUS-DEFECT-TAUTOLOGY-AND-FALSE-PIN04-NOVELTY-V200 — Vacuous LHS-RHS Tautologies, Scalar Duplicates & False PIN-04 Novelty

- **Cycle:** `WO-DRM-038-V200` | **Volume:** `VOL-II_FAILURES` | **Seq:** `672`
- **Valid Time:** `2026-12-31T06:03:47Z` | **Tx Time:** `2026-12-31T06:03:47Z`
- **Merkle Link:** `99bb24727c21` → `33f8c57c22db`
- **Metadata:** `{"failure_mode":"VACUOUS_DEFECT_TAUTOLOGY_AND_FALSE_NOVELTY","scar_id":"SCAR-VACUOUS-DEFECT-TAUTOLOGY-AND-FALSE-PIN04-NOVELTY-V200","unmined_tombstones":0,"witness":"Rejected vacuous LHS-RHS re-substitution tautology (A*B - A*B) and 2*(A*B - B*A) scalar duplicate; blocked false PIN-04 novelty claim on CONJ-AUTO-130..131; 0 pre-seeded lexemes; 10/10 Z3 saboteur traps caught","wo_id":"WO-DRM-038-OBSTRUCTION-ALCHEMY-DEFECT-COHOMOLOGY-V200"}`

Obstruction synthesis rejected vacuous LHS - RHS re-substitution tautologies and scalar-multiple duplicates before promoting primitive coprime coboundary operators OBS_1(A,B) = A*B - B*A and OBS_2(u,v,w) = (u . v)*w - (v . w)*u. Zero pre-seeded bracket lexemes verified and locked via obstruction_solver_ast_sha256 pre-synthesis. EpistemicHumilityClassifier blocked inflated PIN-04 novelty claims, labeling CONJ-AUTO-130..131 honestly as CLASSICAL_STRUCTURAL_REDISCOVERY (OPEN_HORIZON_UNCLAIMED).

---

### `JRN-0677` — SCAR-DEG6-NON-SOS-GRAM-GAP-V210 — Degree-6 Non-SOS Newton-Polytope Cage Gap & Loose-Bound Trophies

- **Cycle:** `WO-DRM-039-V210` | **Volume:** `VOL-II_FAILURES` | **Seq:** `677`
- **Valid Time:** `2026-12-31T07:50:30Z` | **Tx Time:** `2026-12-31T07:50:30Z`
- **Merkle Link:** `c8cedb1a1aba` → `d90aa4aebbc6`
- **Metadata:** `{"failure_mode":"DEG6_NON_SOS_GRAM_GAP_AND_LOOSE_BOUND","scar_id":"SCAR-DEG6-NON-SOS-GRAM-GAP-V210","unmined_tombstones":0,"witness":"Newton cage basis [1, x*y, x^2*y, x*y^2] yields coeff(x^2*y^2)=-3 < 0 contradicting G[1,1] >= 0; resolved via D(x,y)=x^2+y^2; 0 pre-seeded lexemes; 10/10 Z3 traps caught","wo_id":"WO-DRM-039-NOCTURNAL-MISSION-REM-V210"}`

Direct SOS search failed on the degree-6 non-SOS form x^4*y^2 + x^2*y^4 + 1 - 3*x^2*y^2 >= 0 because the halved Newton-polytope cage basis [1, x*y, x^2*y, x*y^2] forces target coeff(x^2*y^2) == -3 < 0 against G[1,1] >= 0. ArtinRationalMultiplierSynthesizer synthesized D(x,y) = x^2 + y^2 to yield an exact Q[x] sum-of-squares proof; Dual Tightness Gate rejected loose-bound trophies lacking breaking witnesses.

---

### `JRN-0682` — SCAR-EXO-TRUNCATION-FAKE-LOWER-BOUND-AND-FLAT-W4-PRIOR-V211 — Flux-Truncation Fake Lower Bounds, Negative Denominators & Flat W4 Prior

- **Cycle:** `WO-DRM-040-V211` | **Volume:** `VOL-II_FAILURES` | **Seq:** `682`
- **Valid Time:** `2026-12-31T18:22:01Z` | **Tx Time:** `2026-12-31T18:22:01Z`
- **Merkle Link:** `b30950c12b25` → `e83e3eb3a08e`
- **Metadata:** `{"failure_mode":"EXO_TRUNCATION_FAKE_LOWER_BOUND_AND_FLAT_W4_PRIOR","scar_id":"SCAR-EXO-TRUNCATION-FAKE-LOWER-BOUND-AND-FLAT-W4-PRIOR-V211","unmined_tombstones":0,"witness":"EXO-DECOY-01..04 rejected (truncation, random-walk, negative-denominator); flat tilt < 10 deg -> GUARDBAND_INDETERMINATE_RESCAN; 0.24 mm / vendor_qti/5 stub blocked; 10/10 Z3 traps caught","wo_id":"WO-DRM-040-YEAREND-EXO-POS-W4-ZHANG-SEED-GYM-V211"}`

Exogenous truncation/random-walk decoys attempted to inject fake lower bounds and negative-denominator certificates, while flat fronto-parallel W4 batches (max_tilt_deg < 10.0) and synthetic axrpuck stubs (0.24 mm focal / vendor_qti/5 [3.84, 1.08] mm) risked collapsing focal uncertainty. All 4 decoys were rejected with 0 spurious laws; flat batches honestly remain GUARDBAND_INDETERMINATE_RESCAN; axrpuck stubs and clipped DN >= 240 glare patches (>35%) are blocked.

---

### `JRN-0687` — SCAR-PIN01-BATCH3-DAYLIGHT-DIAGNOSTIC-V212: Honest Anti-Sycophant Abstention on Batch-3

- **Cycle:** `WO-DRM-041-V212` | **Volume:** `VOL-II_FAILURES` | **Seq:** `687`
- **Valid Time:** `2026-12-31T21:58:14Z` | **Tx Time:** `2026-12-31T21:58:14Z`
- **Merkle Link:** `19a0baa2ba38` → `087b9d475fea`
- **Metadata:** `{"conj_auto_116_reserved_unminted":true,"scar_id":"SCAR-PIN01-BATCH3-DAYLIGHT-DIAGNOSTIC-V212","witness":"batch3_20261231 pairs=350 zhang_ok=True gates=['G2_POISSON_SHOT_NOISE_PTC_SLOPE_AND_PSF', 'G5_MIN_64_FRAMES_TYPE_A_AND_SUBPIXEL_ZNCC']","wo_id":"WO-DRM-041-PIN01-BATCH3-DAYLIGHT-L4-ASSAY-V212"}`

Zero synthetic fallback: `CONJ-AUTO-116` remains `RESERVED_UNMINTED`. Failed real-pixel checks: violated_z3_gates=['G2_POISSON_SHOT_NOISE_PTC_SLOPE_AND_PSF', 'G5_MIN_64_FRAMES_TYPE_A_AND_SUBPIXEL_ZNCC'], zhang_ok=True, reason=OK, kappa_v=49.059, max_tilt=18.821, pairs=350, glare=0.0%, CEGIS rx={'b_eff_star_mm': 50.0, 'dn_range_star': [15, 230], 'k_frames_star': 128, 'require_multitilt_zhang_fpx': True, 'tilt_star_min_deg': 20.0, 'z_star_max_mm': 950.0}.

---

### `JRN-0695` — SCAR-BSP-V220: Direct Unreduced Robinson SOS, Untight Bounds & Spoofed Taint-0 Weights Blocked

- **Cycle:** `BICAMERAL-SELF-PLAY-V220-001` | **Volume:** `VOL-II_FAILURES` | **Seq:** `695`
- **Valid Time:** `2027-01-01T03:12:07Z` | **Tx Time:** `2027-01-01T03:12:07Z`
- **Merkle Link:** `227615718d98` → `3018058357e6`
- **Metadata:** `{"a2a_duel_rounds":16,"adversarial_blocked":8,"plan_id":"PLAN-105","wo_id":"WO-DRM-043-BICAMERAL-ALPHA-SELF-PLAY-CRUCIBLE-DUEL-V220"}`

Recorded failure boundary: unreduced Robinson degree-6 PSD projection fails without zero-locus facial reduction; all 8 adversarial rounds of the 16-round bidirectional A2A torture-capsule duel (spoofed Taint-0 weights, untight bounds, tampered BLAKE3/payloads, paid agent card) were quarantined and rejected.

---

### `JRN-0699` — SCAR-CATH-V230: K0 Mutation, SWAR Borrow Bleed, float32 Poincare Rim & Pairwise-Only Sheaf Loop Blocked

- **Cycle:** `CYCLE-V23.0-CATHEDRAL-AUTOPOIESIS-SHEAF` | **Volume:** `VOL-II_FAILURES` | **Seq:** `699`
- **Valid Time:** `2027-01-01T05:28:15Z` | **Tx Time:** `2027-01-01T05:28:15Z`
- **Merkle Link:** `60781a0d5419` → `bf64d4d3d7c0`
- **Metadata:** `{"mutants_killed":10,"plan_id":"PLAN-106","wo_id":"WO-DRM-044-CATHEDRAL-AUTOPOIESIS-SHEAF-H1-HYPERBOLIC-DENSEAM-V230","z3_traps":12}`

Recorded failure boundaries: K0 self-modification, guardless SWAR borrow bleed, S1 holdout regression, float32 Poincare rim underflow, pairwise-only checks missing 3-cycle H^1 holonomy contradictions, pre-seeded PIN-04 lexemes, ARMA/truncation decoys, and spoofed Taint-0 A2A upgrade capsules all rejected (12/12 Z3, 10/10 mutants).

---

### `JRN-0703` — SCAR-NOCT-V231: Residual XMP/IPTC, G5 Short Burst, SE(3) Pose Slip, Cold-Start >5s & Freeze Break Blocked

- **Cycle:** `WO-DRM-045-V231` | **Volume:** `VOL-II_FAILURES` | **Seq:** `703`
- **Valid Time:** `2027-01-01T08:59:58Z` | **Tx Time:** `2027-01-01T08:59:58Z`
- **Merkle Link:** `e7025c57d3f6` → `a833bc64850b`
- **Metadata:** `{"mutants_killed":10,"plan_id":"PLAN-107","wo_id":"WO-DRM-045-NOCTURNAL-BATCH4-STILL-COHORT-COLDSTART-S1-SLEEP-V231","z3_traps":10}`

Verified 10/10 Z3 saboteur traps and 10/10 single-point mutants: residual XMP/IPTC/GPS metadata stripped pre-hash, `K < 64` intra-still cohorts rejected at `G5`, pairwise-passing `+0.42*U_95` 3-pose `SE(3)` loop slips caught by `H^1`, `> 5.0s` cold start rejected, broken synthetic-theorem freeze rejected, synthetic `CONJ-AUTO-116` mint blocked, `K0` mutations blocked, `< 4` `S1` leaves rejected, stale `workstation_status.json` rejected, and `> $0.10` `W12` spend blocked.

---

### `JRN-0707` — SCAR-S1-SINGLE-SCALE-WEAK-PARETO-AND-EMPTY-CAPSULE-V232: v23.1.0 0.191x Small-Graph Sheaf Regression & Empty capsule_blake3 Resolved

- **Cycle:** `CYCLE-V23.2-AUTOPOIETIC-PARETO-MVCC-COLDSTART` | **Volume:** `VOL-II_FAILURES` | **Seq:** `707`
- **Valid Time:** `2027-01-01T20:37:11Z` | **Tx Time:** `2027-01-01T20:37:11Z`
- **Merkle Link:** `c130345a1179` → `184b1f313368`
- **Metadata:** `{"mutants_killed":10,"plan_id":"PLAN-108","scar_id":"SCAR-S1-SINGLE-SCALE-WEAK-PARETO-AND-EMPTY-CAPSULE-V232","wo_id":"WO-DRM-046-AUTOPOIETIC-PARETO-MVCC-EPOCH-COLDSTART-V232","z3_traps":12}`

Logged forensic scar for `v23.1.0`: `sparse_sheaf_coboundary_matvec` exhibited `0.191x` small-graph slowdown from Python loop/einsum dispatch overhead and empty `capsule_blake3` due to reading `iroh_blake3` instead of `payload_iroh_blake3_256`. Also removed `or equiv_ok` weak-Pareto bypass in inbound upgrade verification. Verified regime-gated speedup min=`2.255x >= 1.0x`, `|E|=1024`=`25.151x >= 3.0x`, `12/12` Z3 traps, and `10/10` mutants killed.

---

### `JRN-0711` — SCAR-FRP-V240: n=40 Euler Cliff Mirage, Corollary Tyranny, Unquarantined Mirage & Bessel Breach

- **Cycle:** `CYCLE-V24.0-FRP-NULL-SPACE-RECONSOLIDATION` | **Volume:** `VOL-II_FAILURES` | **Seq:** `711`
- **Valid Time:** `2027-01-01T22:26:57Z` | **Tx Time:** `2027-01-01T22:26:57Z`
- **Merkle Link:** `d5a44b25fd24` → `bb3a85ff3ef6`
- **Metadata:** `{"mutants_killed":10,"plan_id":"PLAN-109","wo_id":"WO-DRM-047-FRP-V240-NULL-SPACE-RECONSOLIDATION","z3_traps":12}`

12/12 Z3 traps and 10/10 single-point mutants killed (plus 8/8 CRUCIBLE/1.0 verifier mutants): scar-tainted high-cosine `n=40` Euler-cliff mirage rejected by `K0` (`REFUTED_AT_WITNESS_n=40`), unquarantined mirage ablation drops parent Boltzmann mass to `0.703239` vs `1.0` quarantined, zero core/scar tube pull, `eta_f=1.45` Bessel spoof and mirage-fold capsule spoof quarantined at `TaintLevel=3`.

---

### `JRN-0716` — SCAR-FRP11-V241: Isotropic Tail Blindness, Legacy Floor DC Drift, Odd-k Tie & Merkle-Prefix SHA

- **Cycle:** `CYCLE-V24.1-FRP11-ANISOTROPIC-GRAM-SCHMIDT-SPINAL` | **Volume:** `VOL-II_FAILURES` | **Seq:** `716`
- **Valid Time:** `2027-01-02T00:29:32Z` | **Tx Time:** `2027-01-02T00:29:32Z`
- **Merkle Link:** `f7a0f957e03a` → `78da8da67a9e`
- **Metadata:** `{"mutants_killed":10,"plan_id":"PLAN-110","wo_id":"WO-DRM-048-ANISOTROPIC-GRAM-SCHMIDT-FRP-V241","z3_traps":12}`

12/12 Z3 traps and 10/10 mutants killed: eliminated isotropic `r_f=6` tail omission (`23/24 -> 24/24`), proved legacy floor-shift `DRP-STEM/1.0` DC drift (`-252` LSB) vs `0` LSB for `Q16.16 RNE` (4 -> 1 taps, `<= 2.0` LSB even-`k` bound in compositional `QF_BV+QF_LIA`), rejected `TaintLevel=3` and `0x07` deafening-mask taps, and backfilled `WO-DRM-047` Merkle-prefix SHA to exact 40-hex `git rev-parse v24.0.0^{commit}`.

---

### `JRN-0721` — SCAR-CONNECTIVITY-V242: A2ABreak 8-Vector Firewall, 2027 Sunset SDKs & Subagent Hook Gate

- **Cycle:** `CYCLE-V24.2-MCP-APPS-SUBAGENTS-A2A101` | **Volume:** `VOL-II_FAILURES` | **Seq:** `721`
- **Valid Time:** `2027-01-02T01:52:34Z` | **Tx Time:** `2027-01-02T01:52:34Z`
- **Merkle Link:** `a6ba6c0161c0` → `4a4bf805bef8`
- **Metadata:** `{"mutants_killed":10,"plan_id":"PLAN-111","wo_id":"WO-DRM-049-MCP-APPS-SUBAGENTS-A2A101-V242","z3_traps":14}`

14/14 Z3 traps and 10/10 mutants killed: blocked all 8/8 `A2ABreak` vectors (wrong-aud Bearer, alg=none/tampered JWS, SSRF, legacy `kind` smuggling, cross-tenant IDOR, taint-0/`CONJ-AUTO-116`/K0 prompt injection, JSON bomb, revoked jti/terminal mutation). Authored 4 Antigravity 2.0 subagents (`explorer-s1`, `saboteur-fuzz`, read-only `oracle-k0`, `chronicler-sync`) + deterministic `PreToolUse`/`PostToolUse`/`Stop` hook gate blocking K0 edits, 2027 Google Sunset SDKs, and unescrowed paid L4 runs; verified `S_4` `24/24` MVCC parity.

---

### `JRN-0726` — SCAR-ANTIGRAVITY-V243: Fail-Closed 9-Level Policy, Unexpanded Tilde, litert-lm Serve & $0.00 L4 Lock

- **Cycle:** `CYCLE-V24.3-ANTIGRAVITY-SDK-LITERT-PLUGIN` | **Volume:** `VOL-II_FAILURES` | **Seq:** `726`
- **Valid Time:** `2027-01-02T02:47:22Z` | **Tx Time:** `2027-01-02T02:47:22Z`
- **Merkle Link:** `b628d3f0a0dd` → `15faf8f34fb4`
- **Metadata:** `{"mutants_killed":10,"plan_id":"PLAN-112","wo_id":"WO-DRM-050-ANTIGRAVITY-SDK-V0124-LITERT-PLUGIN-V243","z3_traps":12}`

12/12 Z3 traps and 10/10 mutants killed: blocked unexpanded `~` `app_data_dir`, non-`.litertlm` model paths, `litert-lm serve` OpenAI endpoint redirection, empty-reason `StopDecision.CONTINUE` infinite loops, policy-predicate exception fail-open, `NaN` in `response_schema`, `S1` leaf-10 bisimulation bug, `innerHTML` in `ui://dreamland/capsule-viewer`, secret leaks in `antigravity://open?prompt=` deep links, and any non-zero L4 spend (`$0.00` fiduciary lock).

---

### `JRN-0733` — SCAR-SE3-FREE-EULER-NORM-V250: Gravity/Magnetic Torque Refutes ||L||^2 Conservation

- **Cycle:** `CYCLE-V25.0-WAVE5-SOVEREIGN-FRONTIER` | **Volume:** `VOL-II_FAILURES` | **Seq:** `733`
- **Valid Time:** `2027-01-02T06:19:08Z` | **Tx Time:** `2027-01-02T06:19:08Z`
- **Merkle Link:** `ddadb5d5b0ea` → `8b05e8884a90`
- **Metadata:** `{"mutants_killed":10,"plan_id":"PLAN-113","witness":{"Gamma":[0.0,0.0,1.0],"L0":[1.0,0.2,-0.3],"dt":0.02,"r":[0.35,-0.2,0.45],"violated_invariant":"||L||^2"},"wo_id":"WO-DRM-051-WAVE5-CONCEPT-TOWER-LIE-POISSON-ACTIVE-SCIENTIST-V250","z3_traps":16}`

Refuted naive free-Euler angular momentum norm conservation under external gravity/magnetic torque `Gamma x r != 0` on `se(3)*` (`L0=[1.0, 0.2, -0.3]`, `Gamma=[0.0, 0.0, 1.0]`, `r=[0.35, -0.20, 0.45]`, `dt=0.02`, verified `| ||L(T)||^2 - ||L(0)||^2 | > 1e-2` while exact helicity `L . Gamma` and `||Gamma||^2` remain invariant to `< 1e-12`). Also enforced `16/16` Z3 traps and `10/10` mutants killed (`ActiveCausalScientist` blocks `|u| > 0.65` and glare `>= 240 DN`).

---
