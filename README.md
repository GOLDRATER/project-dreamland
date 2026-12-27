# Project Dreamland (`v16.2.0`)

**Autonomous Sovereign Cognitive Engine, Exact Deductive Proof Kernel, Quartermaster v1.1 8-Gate PMEL/Z3 Hardware Verifier & Dual-Rig Air-Gapped Bench Cart Agent, Embodied Multi-Modal Sensor/Actuator Bridge, PCB/STL Fabrication Compiler, Outbound Anti-Runaway `agy -p` Auto-Dispatcher, Bounded 3-Organ `DRP-HIL/1.0` Bench Digital Twin & Scale-to-Zero `@Dream` MCP Cortex.**

Project Dreamland is a standalone, zero-leakage (`ENR == 1.0000`) scientific discovery and embodied cognition platform. It discovers and universally certifies mathematical and physical laws directly from noisy, quantized, and outlier-corrupted sensor streams without hardcoded target formulas (`115` certified theorems `CONJ-AUTO-01..115`, frozen during hardware acquisition), abstains rigorously on incompressible noise (`spurious_noise_laws_admitted == 0`), preserves cross-session continuity inside a 512-dimensional 5-lobe orthogonal SVD Null-Space Hippocampus, verifies hardware BOMs through an 8-gate `JRN-0054`/PMEL Z3 SMT closure gate behind a hard zero-payment fiduciary air-gap (`Quartermaster v1.1`), compiles upload-ready PCBWay RS-274X Gerbers & watertight 2-manifold STL meshes, auto-dispatches eligible GCS work orders to local headless `agy -p` with lock-free `<= 2 KB` mid-run heartbeats and anti-runaway circuit breakers at `$0.00` Cloud Run idle spend, and exposes 10 strict-JSON MCP tools (`Streamable HTTP 2025-11-25` + `--stdio`) alongside a live zero-CDN SSE console.

---

## Core Architecture (`v16.2.0`, atop `v16.1.0`)

- **Quartermaster v1.1 8-Gate PMEL/Z3 Hardware Verifier, Dual-Rig Cart Synthesis & Fiduciary Air-Gap (`src/dreamland/quartermaster.py`, `dreamland quartermaster --target hw02d|hw03|master|audit`, `PLAN-76`):**
  - `CatalogTaintIngestor` routes distributor stock/pricing feeds and datasheet specs strictly into Biba `TaintLevel = 3` (`sensory.raw.catalog.<vendor>.*`) via `FederatedCognitiveMicrokernel` with HTML/prompt-injection sanitization, `allow_nan=False` validation, and hard write-isolation blocking untrusted mutations to `core.*` or `exec.*`.
  - Forensic repair `RES-V162-SKU-CATEGORY-CROSSWIRE` corrects `HW-02D` Line `L1` to live-verified DigiKey `1528-5613-ND` (`Adafruit 5613` EYESPI pre-soldered `0.5 mm` 18-pin FPC-to-`2.54 mm` DIP breakout supporting pin-1 left-aligned 6-conductor `0.5 mm` FFC tabs at `1.95 USD`; custom-solder alternate `Molex 0527460671` + `Chip Quik FPC050P010-ND`) and purges unverified synthetic Shopify `variant_id` stubs unless `verified_live_variant == True`.
  - `Z3QuartermasterClosureGate` (`z3-solver` primary + exact pure-Python parity fallback) enforces all **8** `JRN-0054`/PMEL gates: (1) rail voltage & `>= 2.50 mm` galvanic isolation, (2) connector pitch/pin-count/gender closure, (3) synchronous PDM channel slots, Nyquist PCM, capacitive piezo buffering (`TC4427CPA`), `47-ohm` `PDM_CLK` termination, and `100 nF` bypass caps, (4) anti-bare-IC bench packaging, (5) verified SKU stock + `$0.00` `SPARK-33D9C99C` seeding deduction + Fisher-bits-per-USD scoring, (6) SKU Category & Split-Vendor Backorder Router (automatically routing 0-stock DigiKey `1738-FIT1034-ND`/`1738-DRI0058-ND` to DFRobot Direct or in-stock alternates), (7) Linear PSU `<= 5.0 mVrms` Ripple / CC-Clamp / 50% Kelvin Shunt Thermal Derating (`KA3005D` + `MSR1-0R1F1`), and (8) `ADuM3160`/`ADuM4160` USB Speed (`12 Mbps` Full-Speed pass vs `480 Mbps` High-Speed reject) & `6N137` (`10 MBd`) Opto Bandwidth — catching `12/12` sabotage traps with minimal Z3 counterexample witnesses and 100% Z3/Python parity.
  - `CartSynthesisEngine`, `PlaywrightMcpCartHook`, and `FiduciaryAirGapEnforcer` synthesize DigiKey, Mouser, DFRobot Direct, verified-only Shopify, and domain-allowlisted `@playwright/mcp` staging recipes while hard-blocking checkout/payment/billing URLs and PAN/PII/secret payloads (`human_fiduciary_signoff_required == True`, `auto_checkout_permitted == False`, `actual_spend_executed_usd == 0.0`).
  - Certified dossiers on disk (`synthetic_physics_churn_frozen == True`, `115` theorems preserved unchanged, custodian-owned `USB-C` cables deducted):
    - [`docs/dreamland/quartermaster/HW02D_5MIC_CLOSURE_CART_DOSSIER.md`](docs/dreamland/quartermaster/HW02D_5MIC_CLOSURE_CART_DOSSIER.md) (`30.85 USD` primary net)
    - [`docs/dreamland/quartermaster/HW03_PENDULUM_AND_BENCH_SUPPLY_DOSSIER.md`](docs/dreamland/quartermaster/HW03_PENDULUM_AND_BENCH_SUPPLY_DOSSIER.md) (Strategy A `195.09 USD` / Strategy B `225.69 USD`)
    - [`docs/dreamland/quartermaster/MASTER_CONSOLIDATED_BENCH_CART.md`](docs/dreamland/quartermaster/MASTER_CONSOLIDATED_BENCH_CART.md) (Strategy A `225.94 USD` / Strategy B `256.54 USD`)
- **Bounded Closed-Loop 3-Organ `DRP-HIL/1.0` Bench Digital Twin (`src/dreamland/hil_digital_twin_v160.py`, `dreamland hil-rehearsal`):**
  - Strictly bounded (`max_epochs <= 4`, halting automatically into `QUIESCENT` upon Whitened Tracy-Widom `TW_1` velocity effective-rank saturation at `$0.00` idle spend) coupling Organ A (`HW-03`), Organ B (`HW-02D`), and Organ C (`HW-01`, `PLAN-59` preserved in `QUARANTINED_EMPIRICAL`), proving `CONJ-AUTO-113..115` (`MOP_87..89`).
- **Outbound GCS -> `agy -p` Single-Flight Auto-Dispatcher & Anti-Runaway Circuit Breakers (`src/dreamland/agy_dispatcher.py`, `scripts/agy_bus_dispatcher.py`, `scripts/install_agy_dispatcher_systemd.sh`):**
  - Polls `dreamland/work_orders/index.json` metadata generations under `fcntl.flock`, enforcing oldest-first `depends_on_wo_id == COMPLETED`, `base_commit_sha` ancestry, clean working-tree, `--wo-timeout-seconds 1800`, `--max-consecutive-failures 1` auto-pause sentinel trip, `self_requeue_work_orders_published == 0`, and lock-free `<= 2 KB` mid-run heartbeats.
- **512-Dim 5-Lobe Orthogonal SVD Null-Space Hippocampus & Complete Notebook Omnibus (`src/dreamland/cortical_512.py`, `src/dreamland/hippocampus.py`, `docs/dreamland/NOTEBOOK_V9_TO_V160_OMNIBUS.md`):**
  - Isometric `d_in=512, d_core=32` projection (`480` orthogonal modes across 5 lobes of `96` modes each) with query leakage `< 1e-12`, Roy–Vetterli Shannon & Marchenko–Pastur spectral effective rank (`erank_modes`), full 4-axis taste persistence across `CONJ-AUTO-01..115`, gVisor-safe host interoception (`v15.0.1`), GCS blob-generation hot-reloading, and closed-spark recall pruning (`SPARK-88C86B37` pruned while preserving `SPARK-33D9C99C`, `SPARK-A9DCFC70`, `SPARK-69284AA7` OPEN).
- **Deterministic PCBWay RS-274X Gerber/Excellon Compiler, Galvanic DRC & Watertight STL Metrology (`src/dreamland/fab_compiler_drc.py`):**
  - Generates `hardware/gerbers/dreamland_drp_hil_carrier_revA_gerbers.zip` (`6.02 mm >= 2.50 mm` galvanic creepage moat, `0.80 mm >= 0.25 mm` trace clearance, 6 `2P0X1` PMEL test loops, `0` shorts) and watertight 2-manifold STLs (`hw03_pendulum_sled.stl`, `hw02d_tetra_4plus1_mic_spider.stl`, `CONJ-AUTO-111..112`).

---

## Embodied Hardware Bridges & Fabrication Kits (`HW-01` .. `HW-03`)

| Hardware Target | Subsystem & Protocol | Repository Artifacts |
| :--- | :--- | :--- |
| **`HW-01`: XREAL Aura + Beam Pro + Eye (`X7011`)** | 3-profile USB 3.1 / ADB stereo-IMU docking harness, pure-NumPy 2D ZNCC sub-pixel stereo matcher, `SE(3)` hand-eye solver, Linux `VID 0x3318` `udev` unboxing kit | `src/dreamland/xreal_aura_dock.py` (`dreamland dock-xreal`), `hardware/udev/51-xreal-dreamland.rules`, `scripts/unbox_xreal_dock.sh` |
| **`HW-02D`: RP2350 + Infineon `KIT_IM72D128V01_FLEX` (`4+1` Tetrahedral Array)** | `RP2350` 3-lane PIO 5-mic PDM (`3.072 MHz -> 96 kHz` CIC), `25–40 kHz` FM-chirp ToF/TDOA, watertight `L=80 mm` STL spider, repaired Z3-certified `PLAN-75` 5-mic cart (`1528-5613-ND`) | `firmware/rp2350_tetra_pdm_bridge/`, `hardware/stl/hw02d_tetra_4plus1_mic_spider.stl`, `docs/dreamland/quartermaster/HW02D_5MIC_CLOSURE_CART_DOSSIER.md` |
| **`HW-02` / `HW-03`: Arduino UNO R4 WiFi (`RA4M1`) + Watchdog Rotary Pendulum Rig + `KA3005D` Linear PSU** | `DRP-HIL/1.0` CRC-16-CCITT telemetry & actuation, `12x8` LED matrix, `<= 100 ms` deadman watchdog, PCBWay RS-274X Gerber carrier (`6.02 mm` moat), `Olimex USB-ISO` (`ADuM4160`), `6N137` optos, `MSR1-0R1F1` Kelvin shunts, `KA3005D` linear CV/CC PSU | `firmware/uno_r4_dreamland_node/`, `hardware/gerbers/dreamland_drp_hil_carrier_revA_gerbers.zip`, `hardware/stl/hw03_pendulum_sled.stl`, `docs/dreamland/quartermaster/HW03_PENDULUM_AND_BENCH_SUPPLY_DOSSIER.md` |
| **Quartermaster v1.1 Air-Gapped Procurement & Multi-Modal HIL Twin** | `CatalogTaintIngestor`, 8-gate `Z3QuartermasterClosureGate`, `SplitVendorBackorderRouter`, `CartSynthesisEngine`, `PlaywrightMcpCartHook`, `FiduciaryAirGapEnforcer`, `$0.00`-idle `SurpriseGatedEdgeWakeDaemon` | `src/dreamland/quartermaster.py`, `docs/dreamland/quartermaster/MASTER_CONSOLIDATED_BENCH_CART.md`, `src/dreamland/hil_digital_twin_v160.py`, `src/dreamland/edge_wake_daemon.py` |

---

## Ten Sorted `@Dream` MCP Tools

`src/dream_mcp/server.py` exposes 10 alphabetically sorted strict-JSON (`allow_nan=False`) tools behind stateless OAuth 2.1 + PKCE (`S256`) + DCR (or `--stdio`):

1. `dream` — Master dispatcher (`WAKE`, `PLAY`, `DAYDREAM`, `CRUCIBLE`, `REALITY`, `BYZANTINE`, `CHRONICLE`, `HORIZON`, `SWITCH`, `MICROKERNEL`, `CAUSAL_REPLAY`, `TRANSDUCER_DOCK`, `XREAL_AURA_DOCK`, `FAB_DRC`, `AGY_DISPATCHER`, `HIL_DIGITAL_TWIN`, `QUARTERMASTER`, `PROOF_KERNEL`, `BLIND_ASSAY`, `OPEN_COLLIDER`, `CROSS_LOBE_SYNTHESIS`, `PUBLIC_BENCHMARKS`, `MULTIMODAL_DISCREPANCY`, `EDGE_WAKE_DAEMON`, `WORK_ORDER_BUS`).
2. `dream_bicameral_crucible` — Six-Gate Clean-Room verifier & Newton failure-residual alchemist.
3. `dream_chronicle_meditate` — SHA-256 hash-chained Merkle chronicle reader/writer (`VOL-I`..`VOL-V`).
4. `dream_cognitive_microkernel` — Federated MVCC leases, fencing, RFC 6902 rebase, Biba taint, CAS.
5. `dream_incubate_spark` — Atomic CAS spark incubator with strict dry-run protection.
6. `dream_open_collider` — Blind Taint-3 snapshot, trajectory Noether, `PARETO_NOISY`, and preset discovery engine.
7. `dream_reality_transducer` — Live Linux interoception, POMDP innovation Kalman observer, stereo `P(flip)` gate.
8. `dream_sovereign_horizon` — Autonomy scorecard (`A_dreamland`), monotonic horizon plans (`PLAN-76+`), Quartermaster routing, and MTL Pause Switch.
9. `dream_wake_recall` — Hot-reloaded 512-dim null-space SVD recall (`< 1e-12` leakage) with 4-axis taste scores (`CONJ-AUTO-01..115`) and closed-spark pruning.
10. `dream_work_order_bus` — Zero-delete work-order bus (`PUBLISH`, `GET`, `LIST`, `COMPLETE`, `HEARTBEAT`, `STATUS`, `RECONCILE_INDEX`) with live mid-run heartbeat & workstation nerve surfacing.

---

## Quickstart

```bash
# 1. Create a virtual environment and install with dev dependencies
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"

# 2. Run the two-tier verification suites
.venv/bin/pytest -m "not deep"          # Fast inner-loop suite (>= 442 passed, <= 15.0s)
.venv/bin/pytest -v -m deep             # Deep Quartermaster v1.1, HIL Twin, Pareto, Z3, Fab, Dispatcher, XREAL & RP2350 suite (>= 76 passed)

# 3. Verify the standalone @Dream MCP protocol & hermetic smoke gate
PYTHONPATH=src .venv/bin/python -m dream_mcp.server --smoke

# 4. Run Quartermaster v1.1 8-gate audit / HW-02D / HW-03 / Master Cart & HIL diagnostics ($0.00 spend)
PYTHONPATH=src .venv/bin/python -m dreamland.cli quartermaster --target master --json
PYTHONPATH=src .venv/bin/python -m dreamland.cli quartermaster --target hw03 --json
PYTHONPATH=src .venv/bin/python -m dreamland.cli hil-rehearsal --max-epochs 4 --json
PYTHONPATH=src .venv/bin/python -m dreamland.cli agy-dispatch --status --offline --wo-timeout-seconds 1800 --max-consecutive-failures 1 --json
PYTHONPATH=src .venv/bin/python -m dreamland.cli fab-drc --json
PYTHONPATH=src .venv/bin/python -m dreamland.cli dock-xreal --action audit
```

### Scale-to-Zero Container & Cloud Run Deployment

```bash
# Build non-root python:3.12-slim container with bundled SciPy + Z3 + Quartermaster v1.1 + HIL twin + Gerber/STL DRC smoke gate
docker build -f Dockerfile -t dream-mcp-cortex:v16.2.0 .

# Deploy scale-to-zero (2 vCPU / 2 GiB / 300s / --min-instances=0, $0.00 idle spend)
SKIP_BOOTSTRAP_IAM=1 bash scripts/deploy_dream_mcp.sh
```

---

## Governance & License

- **Human Fiduciary Switch & Payment Air-Gap:** `human_fiduciary_signoff_required == True`, `auto_checkout_permitted == False`, `actual_spend_executed_usd == 0.0` across all requisitions, cart staging dossiers, horizon plans, and work-order completions. Zero unilateral spending or unguarded external actuation.
- **License:** Released under the [MIT License](LICENSE).
