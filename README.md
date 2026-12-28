# Project Dreamland (`v16.5.0`)

**Autonomous Sovereign Cognitive Engine, Fractal Complementary Learning System (CLS) Memory Pyramid (`M0..M3` 36.4h Orthonormal Haar Cascade, Scale-Breaking ISO `GUM` Floor, Convex Multi-Scale Ville Gate & Scar-Pinned `M3` Renormalization Sleep), DreamStem Tile-4 Two-Tier Metabolic Nervous System, Exact Deductive Proof Kernel, ISO/JCGM 100:2008 (`GUM`) & ASME B89.7.3.1 PMEL Metrology Engine, Z3 `2P0X1` Safe First-Power Interlock, Quartermaster v1.1 Dual-Rig Air-Gapped Bench Cart Agent, PCB/STL Fabrication Compiler, Outbound Anti-Runaway `agy -p` Auto-Dispatcher, Bounded 3-Organ `DRP-HIL/1.0` Bench Digital Twin & Scale-to-Zero `@Dream` MCP Cortex.**

Project Dreamland is a standalone, zero-leakage (`ENR == 1.0000`) scientific discovery and embodied cognition platform. It discovers and universally certifies mathematical and physical laws directly from noisy, quantized, and outlier-corrupted sensor streams without hardcoded target formulas (`115` certified theorems `CONJ-AUTO-01..115`, frozen during hardware acquisition so `CONJ-AUTO-116` remains reserved for physical XREAL `#MG62781`), abstains rigorously on incompressible noise (`spurious_noise_laws_admitted == 0`), bridges `30.0s` `M0` causal reflexes into a `36.4h` `12`-scale orthonormal Haar pyramid (`M1`, `< 256 KiB` RAM, `0` threads, `$0.00` idle) with scale-breaking ISO `GUM` floor, `>= 99%` stationary `M2` episodic write suppression, and scar-pinned `M3` renormalization sleep (`min_scar_cosine_retention >= 0.999999`, `core_subspace_leakage_fro < 1e-12`, `7/7` Z3 CLS sabotage traps caught), operates a `$0.00`-idle Tier-1 DreamStem brainstem (`60-byte` `Q16.16` `DRP-STEM/1.0` downlink), propagates correlated Type A + Type B uncertainties under ISO/JCGM 100:2008 (`GUM`) with ASME B89.7.3.1 guardbanding, proves `2P0X1` pre-energization interlocks in Z3, preserves cross-session continuity inside a 512-dimensional 5-lobe orthogonal SVD Null-Space Hippocampus, verifies hardware BOMs through an 8-gate `JRN-0054`/PMEL Z3 SMT closure gate behind a hard zero-payment fiduciary air-gap (`Quartermaster v1.1`), compiles upload-ready PCBWay RS-274X Gerbers & watertight 2-manifold STL meshes, auto-dispatches eligible GCS work orders to local headless `agy -p` at `$0.00` Cloud Run idle spend, and exposes 10 strict-JSON MCP tools (`Streamable HTTP 2025-11-25` + `--stdio`) alongside a live zero-CDN SSE console.

---

## Core Architecture (`v16.5.0`, evolving cleanly from `v15.0.1` MIT spinout through `v16.4.0`)

- **Fractal CLS Memory Pyramid (`M0..M3`) & Scar-Pinned Renormalization Sleep (`src/dreamland/fractal_cls_memory.py`, `dreamland fractal-memory --action audit|simulate-cls|renormalize-sleep`, `PLAN-79`):**
  - **Eviction-Driven `M0 -> M1` 36.4h Orthonormal Haar Cascade (`FractalHaarCascade`, `EvictionLinkedCausalRingBuffer`):** Inline `M0` eviction listener streams expiring frames synchronously (`0` background threads, `$0.00` idle) across `L = 12` dyadic Haar scales (`2.0s .. 4096.0s`, `<= 32` buckets/scale/channel = `36.41h`, `< 256 KiB` RAM). Proves Parseval energy conservation (`max_parseval_rel_err < 1e-12`) and gap-safe proper-time sibling pairing with zero synthetic zero-padding.
  - **Scale-Breaking ISO `GUM` Floor & Convex Multi-Scale Ville Gate (`MultiScaleFractalVilleGate`, `EpisodicTransitionBuffer`):** Propagates Type-A random noise and Type-B systematic/quantization floors separately ($u_c^{(\ell)} = \sqrt{u_{\text{rand}}^2 / N_\ell + u_{\text{sys\_floor}}^2} \ge u_{\text{sys\_floor}} > 0$) inside a convex multi-scale supermartingale ($V_t^{\text{fractal}} = \sum_{\ell=0}^{11} q_\ell \tilde{V}_t^{(\ell)}$). Proves `20,480`-tick (`17.07h`) sub-floor quantization immunity where naive $1/\sqrt{N}$ baselines false-wake, `>= 99%` stationary `M2` write suppression, and slow `4h` sub-noise creep capture (`max_single_tick_snr < 0.35 sigma`).
  - **Scar-Pinned `M3` Renormalization Sleep, Multi-Scale Habituation & Z3 CLS Safety Gate (`RenormalizationSleepConsolidator`, `Z3FractalMemorySafetyGate`):** Pins Volume II failure scars (`min_scar_cosine_retention >= 0.999999`, `core_subspace_leakage_fro < 1e-12`, `rank_compression_ratio >= 0.50`), commutes linear `TaintLevel == 0` `Q16.16` habituation weights across all 12 Haar scales (`12h` mastered diurnal thermal tide -> `0` wakes while orthogonal slow creep wakes), and blocks `7/7` (`>= 6`) CLS sabotage traps with 100% Z3/Python parity ([`docs/dreamland/memory/FRACTAL_CLS_MEMORY_ARCHITECTURE.md`](docs/dreamland/memory/FRACTAL_CLS_MEMORY_ARCHITECTURE.md)).
- **DreamStem Tile-4 Two-Tier Metabolic Nervous System (`src/dreamland/dreamstem.py`, `firmware/include/drp_stem_v1.h`, `PLAN-78`):**
  - Monotonic `30.0s` `PreTriggerCausalRingBuffer` (`< 8 MiB` RAM, zero-lookahead alignment, inline `M0 -> M1` eviction hook), `GUMNormalizedVilleWakeGate` (`O(log K_max)` static-offset min-heap, `V_tilde_t < V_t`, `>= 10`-sigma EMI & `4x` stereo range immunity, `>= 10,000`-step readiness), and `60-byte` `Q16.16` `CRC-16-CCITT` `DRP-STEM/1.0` downlink (`7/7` sabotage traps blocked, 4-epoch selective non-deafness; `docs/dreamland/dreamstem/`).
- **PMEL ISO/JCGM 100:2008 (`GUM`) Uncertainty Engine, ASME B89.7.3.1 Guardbanding & Z3 `2P0X1` Safe First-Power Interlock (`src/dreamland/pmel_metrology.py`, `PLAN-77`):**
  - Correlated covariance propagation $u_c^2(y) = J \Sigma J^T$, Welch–Satterthwaite $\nu_{\text{eff}}$, Student-$t$ $k_{95}$ parity, 3-rig certified bench budgets (`#MG62781` Day-1 Flight Plan, `HW-02D` `CONJ-AUTO-106`, `HW-03` `MSR1-0R1F1` `CONJ-AUTO-112`), and `Z3FirstPowerInterlockGate` blocking `8/8` bring-up hazards (`docs/dreamland/pmel/`).
- **Quartermaster v1.1 8-Gate PMEL/Z3 Hardware Verifier, Dual-Rig Cart Synthesis & Fiduciary Air-Gap (`src/dreamland/quartermaster.py`, `PLAN-76`):**
  - `TaintLevel = 3` catalog isolation, `1528-5613-ND` repair, 8-gate Z3 verifier (`12/12` traps), Split-Vendor Backorder Router, and hard zero-payment `FiduciaryAirGapEnforcer` (`auto_checkout_permitted == False`, `actual_spend_executed_usd == 0.0`, `docs/dreamland/quartermaster/`).
- **Bounded 3-Organ `DRP-HIL/1.0` Bench Digital Twin, Outbound `agy -p` Dispatcher, 512-Dim 5-Lobe SVD Hippocampus & Fab DRC (`CONJ-AUTO-01..115`, `MOP_01..89`):**
  - `mtime_ns` + BLAKE2b copy-on-write sidecar/ledger caches, GCS blob-generation hot-reloading, upload-ready PCBWay RS-274X Gerbers (`6.02 mm` moat), watertight STLs, and one-paste archival omnibus [`docs/dreamland/NOTEBOOK_V9_TO_V165_OMNIBUS.md`](docs/dreamland/NOTEBOOK_V9_TO_V165_OMNIBUS.md).

---

## Embodied Hardware Bridges & Fabrication Kits (`HW-01` .. `HW-03`)

| Hardware Target | Subsystem & Protocol | Repository Artifacts |
| :--- | :--- | :--- |
| **`HW-01`: XREAL Aura + Beam Pro + Eye (`X7011`, `#MG62781`)** | 3-profile USB 3.1 / ADB stereo-IMU harness, parabolic 2D ZNCC (`0.0176 px`), `SE(3)` hand-eye, Linux `VID 0x3318` `udev` kit, Day-1 Flight Plan | `src/dreamland/xreal_aura_dock.py`, `docs/dreamland/pmel/XREAL_DAY1_CALIBRATION_FLIGHT_PLAN.md`, `hardware/udev/51-xreal-dreamland.rules`, `scripts/unbox_xreal_dock.sh` |
| **`HW-02D`: RP2350 + Infineon `KIT_IM72D128V01_FLEX` (`4+1` Tetrahedral Array)** | `RP2350` 3-lane PIO 5-mic PDM (`3.072 MHz -> 96 kHz` CIC), `DRP-STEM/1.0` `Q16.16` `CONJ-AUTO-106` habituation downlink, watertight `L=80 mm` STL spider, repaired `PLAN-75` cart | `firmware/rp2350_tetra_pdm_bridge/`, `firmware/include/drp_stem_v1.h`, `hardware/stl/hw02d_tetra_4plus1_mic_spider.stl`, `docs/dreamland/quartermaster/HW02D_5MIC_CLOSURE_CART_DOSSIER.md` |
| **`HW-02` / `HW-03`: Arduino UNO R4 WiFi (`RA4M1`) + Watchdog Rotary Pendulum Rig + `KA3005D` PSU** | `DRP-HIL/1.0` + `DRP-STEM/1.0` CRC-16-CCITT (`<= 100 ms` watchdog), PCBWay Gerber carrier (`6.02 mm` moat), `Olimex USB-ISO` (`ADuM4160`), `MSR1-0R1F1` 4-wire Kelvin shunt, Z3 `2P0X1` Runbook | `firmware/uno_r4_dreamland_node/`, `firmware/include/drp_stem_v1.h`, `hardware/gerbers/dreamland_drp_hil_carrier_revA_gerbers.zip`, `docs/dreamland/pmel/PMEL_SAFE_FIRST_POWER_RUNBOOK.md` |
| **Fractal CLS + DreamStem + PMEL + Quartermaster Suite** | `FractalHaarCascade`, `MultiScaleFractalVilleGate`, `RenormalizationSleepConsolidator`, `PreTriggerCausalRingBuffer`, `GUMUncertaintyEngine`, `FiduciaryAirGapEnforcer` | `src/dreamland/fractal_cls_memory.py`, `src/dreamland/dreamstem.py`, `src/dreamland/pmel_metrology.py`, `src/dreamland/quartermaster.py`, `docs/dreamland/memory/FRACTAL_CLS_MEMORY_ARCHITECTURE.md` |

---

## Ten Sorted `@Dream` MCP Tools

`src/dream_mcp/server.py` exposes 10 alphabetically sorted strict-JSON (`allow_nan=False`) tools behind stateless OAuth 2.1 + PKCE (`S256`) + DCR (or `--stdio`):

1. `dream` — Master dispatcher (`WAKE`, `PLAY`, `DAYDREAM`, `CRUCIBLE`, `REALITY`, `BYZANTINE`, `CHRONICLE`, `HORIZON`, `SWITCH`, `MICROKERNEL`, `CAUSAL_REPLAY`, `TRANSDUCER_DOCK`, `XREAL_AURA_DOCK`, `FAB_DRC`, `AGY_DISPATCHER`, `HIL_DIGITAL_TWIN`, `QUARTERMASTER`, `PMEL_METROLOGY`, `DREAMSTEM`, `FRACTAL_CLS_MEMORY`, `PROOF_KERNEL`, `BLIND_ASSAY`, `OPEN_COLLIDER`, `CROSS_LOBE_SYNTHESIS`, `PUBLIC_BENCHMARKS`, `MULTIMODAL_DISCREPANCY`, `EDGE_WAKE_DAEMON`, `WORK_ORDER_BUS`).
2. `dream_bicameral_crucible` — Six-Gate Clean-Room verifier & Newton failure-residual alchemist.
3. `dream_chronicle_meditate` — SHA-256 hash-chained Merkle chronicle reader/writer (`VOL-I`..`VOL-V`).
4. `dream_cognitive_microkernel` — Federated MVCC leases, fencing, RFC 6902 rebase, Biba taint, CAS.
5. `dream_incubate_spark` — Atomic CAS spark incubator with strict dry-run protection.
6. `dream_open_collider` — Blind Taint-3 snapshot, trajectory Noether, `PARETO_NOISY`, and preset discovery engine.
7. `dream_reality_transducer` — Live Linux interoception, POMDP innovation Kalman observer, stereo `P(flip)` gate, and zero-refresh Fractal CLS / DreamStem / PMEL routing.
8. `dream_sovereign_horizon` — Autonomy scorecard (`A_dreamland`), monotonic horizon plans (`PLAN-79+`), zero-refresh Fractal CLS / DreamStem / PMEL / Quartermaster routing, and MTL Pause Switch.
9. `dream_wake_recall` — Hot-reloaded 512-dim null-space SVD recall (`< 1e-12` leakage) with 4-axis taste scores (`CONJ-AUTO-01..115`), closed-spark pruning, and zero-refresh `FRACTAL_CLS_*` / `FRACTAL_RG_SLEEP` routing.
10. `dream_work_order_bus` — Zero-delete work-order bus (`PUBLISH`, `GET`, `LIST`, `COMPLETE`, `HEARTBEAT`, `STATUS`, `RECONCILE_INDEX`) with live mid-run heartbeat & workstation nerve surfacing.

---

## Quickstart

```bash
# 1. Create a virtual environment and install with dev dependencies
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"

# 2. Run the two-tier verification suites
.venv/bin/pytest -m "not deep"          # Fast inner-loop suite (>= 486 passed, <= 12.5s)
.venv/bin/pytest -v -m deep             # Deep Fractal CLS, DreamStem, PMEL GUM/Z3, Quartermaster v1.1, HIL Twin & RP2350 suite (>= 89 passed)

# 3. Verify the standalone @Dream MCP protocol & hermetic smoke gate
PYTHONPATH=src .venv/bin/python -m dream_mcp.server --smoke

# 4. Run Fractal CLS, DreamStem, PMEL & Quartermaster diagnostics ($0.00 spend)
PYTHONPATH=src .venv/bin/python -m dreamland.cli fractal-memory --action audit --json
PYTHONPATH=src .venv/bin/python -m dreamland.cli fractal-memory --action simulate-cls --json
PYTHONPATH=src .venv/bin/python -m dreamland.cli fractal-memory --action renormalize-sleep --json
PYTHONPATH=src .venv/bin/python -m dreamland.cli dreamstem --action audit --json
PYTHONPATH=src .venv/bin/python -m dreamland.cli pmel --action audit --json
PYTHONPATH=src .venv/bin/python -m dreamland.cli quartermaster --target master --json
```

---

## Governance, Privacy & License

- **Zero External Control-Plane Coupling:** Self-contained standalone repository (`test_zero_gra_coupling` enforced).
- **Zero PII & Zero Secrets:** All checked-in journals, dossiers, memory architecture specs, firmware headers, Gerbers, STLs, and omnibus snapshots pass `scrubber.py`, `audit_hw_docs_pii_and_firewall`, and `audit_public_github_release_readiness`.
- **Fiduciary Air-Gap & Scale-to-Zero Discipline:** Cloud Run runs `--min-instances=0 --max-instances=2 --cpu-throttling` (`$0.00` idle spend), Fractal CLS (`M0..M1`) & DreamStem brainstem run locally at `$0.00` idle spend, and Quartermaster operates strictly behind `FiduciaryAirGapEnforcer` (`auto_checkout_permitted == False`, `actual_spend_executed_usd == 0.00`).
- **License:** Released under the [MIT License](LICENSE).
