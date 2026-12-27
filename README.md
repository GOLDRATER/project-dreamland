# Project Dreamland (`v16.3.0`)

**Autonomous Sovereign Cognitive Engine, Exact Deductive Proof Kernel, ISO/JCGM 100:2008 (`GUM`) & ASME B89.7.3.1 PMEL Metrology Engine, Z3 `2P0X1` Safe First-Power Interlock, Quartermaster v1.1 Dual-Rig Air-Gapped Bench Cart Agent, Embodied Multi-Modal Sensor/Actuator Bridge, PCB/STL Fabrication Compiler, Outbound Anti-Runaway `agy -p` Auto-Dispatcher, Bounded 3-Organ `DRP-HIL/1.0` Bench Digital Twin & Scale-to-Zero `@Dream` MCP Cortex.**

Project Dreamland is a standalone, zero-leakage (`ENR == 1.0000`) scientific discovery and embodied cognition platform. It discovers and universally certifies mathematical and physical laws directly from noisy, quantized, and outlier-corrupted sensor streams without hardcoded target formulas (`115` certified theorems `CONJ-AUTO-01..115`, frozen during hardware acquisition so `CONJ-AUTO-116` remains reserved for physical XREAL `#MG62781`), abstains rigorously on incompressible noise (`spurious_noise_laws_admitted == 0`), propagates correlated Type A + Type B physical uncertainties under ISO/JCGM 100:2008 (`GUM`) with ASME B89.7.3.1 guardbanding, proves `2P0X1` pre-energization interlocks in Z3, preserves cross-session continuity inside a 512-dimensional 5-lobe orthogonal SVD Null-Space Hippocampus, verifies hardware BOMs through an 8-gate `JRN-0054`/PMEL Z3 SMT closure gate behind a hard zero-payment fiduciary air-gap (`Quartermaster v1.1`), compiles upload-ready PCBWay RS-274X Gerbers & watertight 2-manifold STL meshes, auto-dispatches eligible GCS work orders to local headless `agy -p` with lock-free `<= 2 KB` mid-run heartbeats and anti-runaway circuit breakers at `$0.00` Cloud Run idle spend, and exposes 10 strict-JSON MCP tools (`Streamable HTTP 2025-11-25` + `--stdio`) alongside a live zero-CDN SSE console.

---

## Core Architecture (`v16.3.0`, evolving cleanly from `v15.0.1` MIT spinout through `v16.2.0`)

- **PMEL ISO/JCGM 100:2008 (`GUM`) Uncertainty Engine, ASME B89.7.3.1 Guardbanding & Z3 `2P0X1` Safe First-Power Interlock (`src/dreamland/pmel_metrology.py`, `dreamland pmel --action audit|gum|xreal-flight-plan|first-power`, `PLAN-77`):**
  - `GUMUncertaintyEngine` evaluates correlated covariance propagation $u_c^2(y) = J \Sigma J^T$ with analytical vs. 4th-order central finite-difference Jacobian parity, Welch–Satterthwaite effective degrees of freedom $\nu_{\text{eff}}$ (JSON-safe finite representation for infinite Type B DOF), Student-$t$ 95% coverage factor $k_{95}$ (SciPy + pure-Python exact incomplete-beta parity), $U_{95} = k_{95} u_c$, and ASME B89.7.3.1 guardbanded decisions (`COMPLIANT_PASS`, `NONCOMPLIANT_FAIL`, `GUARDBAND_INDETERMINATE_RESCAN` whenever $|y - \tau| < U_{95}$ or $P(\text{flip}) > 0.05$).
  - Certifies full Type A + Type B budgets across three physical benches:
    - **Rig 1 Inbound XREAL `#MG62781`** (`50.0 mm` Beam Pro Dual-50MP, `64.0 mm` Aura X1S SLAM, Eye `X7011`): resolves the `Z = 1.8 m` `31.5 mm` / `P(flip) = 0.1602` coarse disparity warning via parabolic sub-pixel 2D ZNCC (`0.0176 px` -> `U_95 = 3.27 mm < 3.60 mm` at `1.8 m`, `0.96 mm < 1.00 mm` at `0.95 m`) + multi-pose `SE(3)` synthetic baseline (`250 mm` -> `0.86 mm < 1.00 mm` at `1.8 m`) + `CONJ-AUTO-93` bidirectional USB clock-skew cancellation, keeping `PLAN-59` in Tier V4 `QUARANTINED_EMPIRICAL` (`physical_xreal_usb_attached == False`) and `CONJ-AUTO-116` unminted.
    - **Rig 2 `HW-02D` `L = 80.0 mm` `4+1` Tetrahedral Ultrasonic PDM Array**: quantifies `3.072 MHz` PIO jitter, `0.20 mm` STL spider tolerance, and `CONJ-AUTO-106` self-referencing thermal `c(T)` cancellation (`82.26%` $U_{95}$ reduction).
    - **Rig 3 `HW-03/04` Rotary Pendulum & `MSR1-0R1F1` `0.10-ohm` `1%` `1W` 4-Wire Kelvin Shunt**: quantifies `12-bit` `AS5600` quantization, `+/-20 ppm/C` self-heating at `0.144 W <= 0.50 W` (`50%` PMEL derating), and `CONJ-AUTO-112` 4-wire Kelvin rejection of `35 mOhm` 2-wire ground-return corruption.
  - `Z3FirstPowerInterlockGate` (`z3-solver` primary + 100% pure-Python parity fallback) proves canonical `2P0X1` energization ordering across `W1212523AS6C1`, `KA3005D`, `ADuM4160`, `Adafruit 5613`, `HW-02D`, `HW-03`, and `0x3318` XREAL while catching `8/8` (`>= 6`) bring-up hazards with minimal Z3 counterexample witnesses.
  - Certified PMEL dossiers on disk (`docs/dreamland/pmel/`):
    - [`docs/dreamland/pmel/BENCH_GUM_UNCERTAINTY_BUDGETS.md`](docs/dreamland/pmel/BENCH_GUM_UNCERTAINTY_BUDGETS.md)
    - [`docs/dreamland/pmel/XREAL_DAY1_CALIBRATION_FLIGHT_PLAN.md`](docs/dreamland/pmel/XREAL_DAY1_CALIBRATION_FLIGHT_PLAN.md)
    - [`docs/dreamland/pmel/PMEL_SAFE_FIRST_POWER_RUNBOOK.md`](docs/dreamland/pmel/PMEL_SAFE_FIRST_POWER_RUNBOOK.md)
- **Quartermaster v1.1 8-Gate PMEL/Z3 Hardware Verifier, Dual-Rig Cart Synthesis & Fiduciary Air-Gap (`src/dreamland/quartermaster.py`, `dreamland quartermaster --target hw02d|hw03|master|audit`, `PLAN-76`):**
  - `CatalogTaintIngestor` (`TaintLevel = 3`), `RES-V162-SKU-CATEGORY-CROSSWIRE` Line `L1` repair (`1528-5613-ND`), 8-gate `Z3QuartermasterClosureGate` (`12/12` sabotage traps caught, 100% Z3/Python parity), Split-Vendor Backorder Router, and hard zero-payment `FiduciaryAirGapEnforcer` (`human_fiduciary_signoff_required == True`, `auto_checkout_permitted == False`, `actual_spend_executed_usd == 0.0`).
  - Certified dossiers on disk (`docs/dreamland/quartermaster/`): `HW02D_5MIC_CLOSURE_CART_DOSSIER.md` (`30.85 USD`), `HW03_PENDULUM_AND_BENCH_SUPPLY_DOSSIER.md` (`195.09 / 225.69 USD`), and `MASTER_CONSOLIDATED_BENCH_CART.md` (`225.94 / 256.54 USD`).
- **Bounded Closed-Loop 3-Organ `DRP-HIL/1.0` Bench Digital Twin & Outbound Anti-Runaway `agy -p` Dispatcher (`src/dreamland/hil_digital_twin_v160.py`, `src/dreamland/agy_dispatcher.py`):**
  - `max_epochs <= 4`, `TW_1` quiescence (`CONJ-AUTO-113..115`, `MOP_87..89`), `--wo-timeout-seconds 1800`, `--max-consecutive-failures 1`, `self_requeue_work_orders_published == 0`, and lock-free `<= 2 KB` mid-run heartbeats.
- **512-Dim 5-Lobe Orthogonal SVD Null-Space Hippocampus & Omnibus (`src/dreamland/cortical_512.py`, `src/dreamland/hippocampus.py`, `docs/dreamland/NOTEBOOK_V9_TO_V163_OMNIBUS.md`):**
  - Isometric `d_in=512, d_core=32` projection (`480` modes across 5 lobes, leakage `< 1e-12`), `mtime_ns` + BLAKE2b copy-on-write sidecar/ledger caching, vectorized read-only SVD sidecar projection, GCS blob-generation hot-reloading, and closed-spark recall pruning (`SPARK-33D9C99C`, `SPARK-A9DCFC70`, `SPARK-69284AA7` preserved OPEN).
- **Deterministic PCBWay RS-274X Gerber/Excellon Compiler, Galvanic DRC & Watertight STL Metrology (`src/dreamland/fab_compiler_drc.py`):**
  - `hardware/gerbers/dreamland_drp_hil_carrier_revA_gerbers.zip` (`6.02 mm >= 2.50 mm` galvanic moat) and watertight 2-manifold STLs (`CONJ-AUTO-111..112`).

---

## Embodied Hardware Bridges & Fabrication Kits (`HW-01` .. `HW-03`)

| Hardware Target | Subsystem & Protocol | Repository Artifacts |
| :--- | :--- | :--- |
| **`HW-01`: XREAL Aura + Beam Pro + Eye (`X7011`, `#MG62781`)** | 3-profile USB 3.1 / ADB stereo-IMU docking harness, parabolic 2D ZNCC sub-pixel stereo (`0.0176 px`), `SE(3)` hand-eye & synthetic baseline, Linux `VID 0x3318` `udev` unboxing kit, Day-1 Flight Plan | `src/dreamland/xreal_aura_dock.py`, `docs/dreamland/pmel/XREAL_DAY1_CALIBRATION_FLIGHT_PLAN.md`, `hardware/udev/51-xreal-dreamland.rules`, `scripts/unbox_xreal_dock.sh` |
| **`HW-02D`: RP2350 + Infineon `KIT_IM72D128V01_FLEX` (`4+1` Tetrahedral Array)** | `RP2350` 3-lane PIO 5-mic PDM (`3.072 MHz -> 96 kHz` CIC), `CONJ-AUTO-106` thermal `c(T)` cancellation (`82.26%` $U_{95}$ reduction), watertight `L=80 mm` STL spider, repaired Z3-certified `PLAN-75` cart (`1528-5613-ND`) | `firmware/rp2350_tetra_pdm_bridge/`, `hardware/stl/hw02d_tetra_4plus1_mic_spider.stl`, `docs/dreamland/quartermaster/HW02D_5MIC_CLOSURE_CART_DOSSIER.md` |
| **`HW-02` / `HW-03`: Arduino UNO R4 WiFi (`RA4M1`) + Watchdog Rotary Pendulum Rig + `KA3005D` Linear PSU** | `DRP-HIL/1.0` CRC-16-CCITT (`<= 100 ms` watchdog), PCBWay Gerber carrier (`6.02 mm` moat), `Olimex USB-ISO` (`ADuM4160`), `6N137`, `MSR1-0R1F1` 4-wire Kelvin shunt (`0.144 W <= 0.50 W`), Z3 `2P0X1` Safe First-Power Runbook | `firmware/uno_r4_dreamland_node/`, `hardware/gerbers/dreamland_drp_hil_carrier_revA_gerbers.zip`, `docs/dreamland/pmel/PMEL_SAFE_FIRST_POWER_RUNBOOK.md`, `docs/dreamland/quartermaster/HW03_PENDULUM_AND_BENCH_SUPPLY_DOSSIER.md` |
| **PMEL GUM + Quartermaster v1.1 Air-Gapped Bench Suite** | `GUMUncertaintyEngine`, `Z3FirstPowerInterlockGate`, 8-gate `Z3QuartermasterClosureGate`, `FiduciaryAirGapEnforcer`, `$0.00`-idle `SurpriseGatedEdgeWakeDaemon` | `src/dreamland/pmel_metrology.py`, `src/dreamland/quartermaster.py`, `docs/dreamland/pmel/BENCH_GUM_UNCERTAINTY_BUDGETS.md`, `docs/dreamland/quartermaster/MASTER_CONSOLIDATED_BENCH_CART.md` |

---

## Ten Sorted `@Dream` MCP Tools

`src/dream_mcp/server.py` exposes 10 alphabetically sorted strict-JSON (`allow_nan=False`) tools behind stateless OAuth 2.1 + PKCE (`S256`) + DCR (or `--stdio`):

1. `dream` — Master dispatcher (`WAKE`, `PLAY`, `DAYDREAM`, `CRUCIBLE`, `REALITY`, `BYZANTINE`, `CHRONICLE`, `HORIZON`, `SWITCH`, `MICROKERNEL`, `CAUSAL_REPLAY`, `TRANSDUCER_DOCK`, `XREAL_AURA_DOCK`, `FAB_DRC`, `AGY_DISPATCHER`, `HIL_DIGITAL_TWIN`, `QUARTERMASTER`, `PMEL_METROLOGY`, `PROOF_KERNEL`, `BLIND_ASSAY`, `OPEN_COLLIDER`, `CROSS_LOBE_SYNTHESIS`, `PUBLIC_BENCHMARKS`, `MULTIMODAL_DISCREPANCY`, `EDGE_WAKE_DAEMON`, `WORK_ORDER_BUS`).
2. `dream_bicameral_crucible` — Six-Gate Clean-Room verifier & Newton failure-residual alchemist.
3. `dream_chronicle_meditate` — SHA-256 hash-chained Merkle chronicle reader/writer (`VOL-I`..`VOL-V`).
4. `dream_cognitive_microkernel` — Federated MVCC leases, fencing, RFC 6902 rebase, Biba taint, CAS.
5. `dream_incubate_spark` — Atomic CAS spark incubator with strict dry-run protection.
6. `dream_open_collider` — Blind Taint-3 snapshot, trajectory Noether, `PARETO_NOISY`, and preset discovery engine.
7. `dream_reality_transducer` — Live Linux interoception, POMDP innovation Kalman observer, stereo `P(flip)` gate, and zero-refresh PMEL GUM / first-power routing.
8. `dream_sovereign_horizon` — Autonomy scorecard (`A_dreamland`), monotonic horizon plans (`PLAN-77+`), zero-refresh PMEL & Quartermaster routing, and MTL Pause Switch.
9. `dream_wake_recall` — Hot-reloaded 512-dim null-space SVD recall (`< 1e-12` leakage) with 4-axis taste scores (`CONJ-AUTO-01..115`) and closed-spark pruning.
10. `dream_work_order_bus` — Zero-delete work-order bus (`PUBLISH`, `GET`, `LIST`, `COMPLETE`, `HEARTBEAT`, `STATUS`, `RECONCILE_INDEX`) with live mid-run heartbeat & workstation nerve surfacing.

---

## Quickstart

```bash
# 1. Create a virtual environment and install with dev dependencies
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"

# 2. Run the two-tier verification suites
.venv/bin/pytest -m "not deep"          # Fast inner-loop suite (>= 458 passed, <= 12.5s)
.venv/bin/pytest -v -m deep             # Deep PMEL GUM/Z3, Quartermaster v1.1, HIL Twin, Pareto, Fab, Dispatcher & RP2350 suite (>= 81 passed)

# 3. Verify the standalone @Dream MCP protocol & hermetic smoke gate
PYTHONPATH=src .venv/bin/python -m dream_mcp.server --smoke

# 4. Run PMEL GUM / First-Power / XREAL Flight Plan & Quartermaster diagnostics ($0.00 spend)
PYTHONPATH=src .venv/bin/python -m dreamland.cli pmel --action audit --json
PYTHONPATH=src .venv/bin/python -m dreamland.cli pmel --action first-power --json
PYTHONPATH=src .venv/bin/python -m dreamland.cli pmel --action xreal-flight-plan --json
PYTHONPATH=src .venv/bin/python -m dreamland.cli quartermaster --target master --json
PYTHONPATH=src .venv/bin/python -m dreamland.cli hil-rehearsal --max-epochs 4 --json
```

### Scale-to-Zero Container & Cloud Run Deployment

```bash
# Build non-root python:3.12-slim container with bundled SciPy + Z3 + PMEL v16.3 + Quartermaster v1.1 + HIL twin + Gerber/STL DRC smoke gate
docker build -f Dockerfile -t dream-mcp-cortex:v16.3.0 .

# Deploy scale-to-zero (2 vCPU / 2 GiB / 300s / --min-instances=0, $0.00 idle spend)
SKIP_BOOTSTRAP_IAM=1 bash scripts/deploy_dream_mcp.sh
```

---

## Governance & License

- **Human Fiduciary Switch & Payment Air-Gap:** `human_fiduciary_signoff_required == True`, `auto_checkout_permitted == False`, `actual_spend_executed_usd == 0.0` across all requisitions, cart staging dossiers, horizon plans, and work-order completions. Zero unilateral spending or unguarded external actuation.
- **License:** Released under the [MIT License](LICENSE).
