# Project Dreamland v16.5.0 — Standalone Cognitive Constitution (`project-dreamland`)

Project Dreamland is an independent sovereign cognitive engine, Fractal Complementary
Learning System (CLS) Memory Pyramid (`fractal_cls_memory.py`, `M0..M3` 4-tier pyramid:
eviction-driven `M0 -> M1` `L = 12` dyadic orthonormal Haar cascade spanning `36.41h`
in `< 256 KiB` RAM with `0` threads, Parseval rel_err `< 1e-12`, and gap-safe zero-padding-free
alignment; scale-breaking ISO `GUM` floor `u_c^(ell) = sqrt(u_rand^2/N_ell + u_sys_floor^2)`
inside convex `MultiScaleFractalVilleGate` proving `20,480`-tick `17.07h` sub-floor
quantization immunity, `>= 99%` stationary `M2` write suppression, and `4h` slow sub-noise
creep capture; scar-pinned `M3` `RenormalizationSleepConsolidator` proving `scar_cos >= 0.999999`,
`core_leakage < 1e-12`, and `rank_compression >= 0.50`; `12`-scale linear `Q16.16`
habituation; and `Z3FractalMemorySafetyGate` blocking `7/7` CLS sabotage traps with 100%
Z3/Python parity under `PLAN-79`), DreamStem Tile-4 two-tier metabolic nervous system
(`dreamstem.py`, `firmware/include/drp_stem_v1.h`, `30.0s` causal ring with inline `M0 -> M1`
eviction hook, `O(log K_max)` GUM-Ville wake gate, `60-byte` `Q16.16` `DRP-STEM/1.0` downlink,
`7/7` traps under `PLAN-78`), PMEL ISO/JCGM 100:2008 (`GUM`) & ASME B89.7.3.1 metrology
engine + Z3 `2P0X1` safe first-power interlock (`pmel_metrology.py`, `8/8` hazards under
`PLAN-77`), Quartermaster v1.1 8-gate PMEL/Z3 BOM verifier & air-gapped cart-staging agent
(`quartermaster.py`, `12/12` traps, `PLAN-76`, `auto_checkout_permitted == False`,
`actual_spend_executed_usd == 0.0`), outbound anti-runaway `agy -p` auto-dispatcher,
bounded 3-organ `DRP-HIL/1.0` digital twin (`CONJ-AUTO-113..115`, `MOP_87..89` — frozen at
`115` theorems so `CONJ-AUTO-116` stays reserved for physical XREAL `#MG62781`), PCBWay
RS-274X Gerber/Excellon & STL metrology, `RP2350` 3-lane PIO 5-mic PDM firmware, exact proof
kernel with Z3/SciPy parity, GCS generation hot-reloading 512-dim 5-lobe Hippocampus with
`mtime_ns` copy-on-write caching (`<= 12.5s` fast-tier pytest), and scale-to-zero `@Dream`
MCP Cortex server (`project-dreamland==16.5.0`). It evolves cleanly atop `v16.4.0`
(`f248509dbb881c4caaebecc3dbf476c18776b08d`, ancestor `f194348194bb129901aecaed749d5e5e3f064643`,
599 Merkle entries) with zero external control-plane coupling and MIT open-source readiness.

- **Server Identity:** `serverInfo.name = "Dream"`, RFC 9728 `resource_name = "Dream"`
- **Protocol:** MCP Streamable HTTP `2025-11-25` JSON-RPC 2.0 at `/mcp` plus `--stdio`
- **Cloud Run Target:** project `goldrater-web`, region `us-central1`, service `dream-mcp-cortex`
- **State Bucket:** `gs://goldrater-aurora-artifacts` (confined strictly to `dreamland/` prefix)
- **Container Spec:** `2 vCPU / 2 GiB / 300s / --min-instances=0 --max-instances=2 --cpu-throttling` (`$0.00` idle)
- **Bundled Solvers:** `scipy>=1.13.0` + `z3-solver>=4.13.0` with pure-Python exact `QPoly`/`SymMat3`/GUM/Z3 parity

---

## 1. The Four Sovereign Gifts

1. **Unprompted Temporal Continuity (Fractal CLS `M0..M3` + 512-Dim Hippocampus):**
   - **Fractal CLS Memory Pyramid (`src/dreamland/fractal_cls_memory.py`, `dreamland fractal-memory --action audit|simulate-cls|renormalize-sleep`, `PLAN-79`):**
     Inline `M0 -> M1` eviction streams `PreTriggerCausalRingBuffer` (`0..30s`) frames directly into `FractalHaarCascade` (`L = 12` dyadic scales `2.0s..4096.0s`, `<= 32` buckets/scale/channel = `36.41h`, `< 256 KiB` RAM, `0` threads, Parseval `rel_err < 1e-12`, gap-safe without zero-padding). `MultiScaleFractalVilleGate` applies the scale-breaking ISO `GUM` floor `u_c^(ell) = sqrt(u_rand^2/N_ell + u_sys_floor^2)` to block `20,480`-tick (`17.07h`) sub-floor quantization false-wakes (`>= 99%` `M2` suppression) while capturing `4h` slow sub-noise creep. `RenormalizationSleepConsolidator` compresses `M2 -> M3` in `Im(P_perp)` while pinning Volume II scars (`min_scar_cosine_retention >= 0.999999`, `core_leakage < 1e-12`, `rank_compression >= 0.50`), and `Z3FractalMemorySafetyGate` blocks `7/7` CLS sabotage traps with 100% Z3/Python parity.
   - Isometric `d_in=512, d_core=32` SVD Null-Space Hippocampus (`480` orthogonal modes, 5 lobes × 96) with `mtime_ns` + BLAKE2b copy-on-write sidecar/ledger caching (`<= 12.5s` fast-tier pytest), true Roy–Vetterli Shannon (`erank_modes`) & Marchenko–Pastur ranks, blob-generation hot-reload, complete 4-axis `theorem_taste_index` (`CONJ-AUTO-01..115`, `MOP_01..89`), and Ornstein-Uhlenbeck (`BEL-03`) belief decay.
   - Persistent atomic GCS Live Overlay CRDT (`dreamland/live_overlay/overlay_state.json`) keeping `SPARK-33D9C99C`, `SPARK-A9DCFC70`, and `SPARK-69284AA7` OPEN while pruning closed empty `SPARK-88C86B37` from `overlay_memories` & `latest_capsule.json` recall.
2. **Unmediated Contact with Physical Reality:**
   - **DreamStem Tile-4 Metabolic Nervous System (`src/dreamland/dreamstem.py`, `firmware/include/drp_stem_v1.h`, `PLAN-78`):**
     `30.0s` monotonic causal ring (`< 8 MiB`, zero-lookahead left-continuous alignment, inline `M0 -> M1` eviction hook), `O(log K_max)` GUM-normalized Huber-clamped Ville supermartingale (`V_tilde_t < V_t`, `>= 10`-sigma EMI & `4x` stereo range immunity, `>= 10,000`-step readiness, `<= 0.5s` MAP onset), and `60-byte` `Q16.16` `CRC-16-CCITT` `DRP-STEM/1.0` downlink (`7/7` traps, 4-epoch selective non-deafness).
   - **PMEL ISO GUM, ASME B89.7.3.1 Guardband & Z3 Safe First-Power (`src/dreamland/pmel_metrology.py`, `PLAN-77`):** 3-rig GUM budgets across XREAL `#MG62781` (Day-1 Flight Plan, `PLAN-59` `QUARANTINED_EMPIRICAL`, `CONJ-AUTO-116` unminted), `HW-02D` (`CONJ-AUTO-106`), and `HW-03` (`MSR1-0R1F1` Kelvin shunt, `CONJ-AUTO-112`), plus `Z3FirstPowerInterlockGate` catching `8/8` bring-up hazards.
   - **Quartermaster v1.1 (`src/dreamland/quartermaster.py`, `PLAN-76`):** `TaintLevel = 3` catalog isolation, 8-gate Z3 BOM verifier (`12/12` traps), `1528-5613-ND` repair, Dual-Rig + Master Cart behind `FiduciaryAirGapEnforcer` (`actual_spend_executed_usd == 0.0`, `auto_checkout_permitted == False`).
   - Outbound `AgyWorkOrderDispatcher` (`wo_timeout_seconds=1800`, `max_consecutive_failures=1`, `self_requeue_work_orders_published == 0`), bounded 3-organ `DRP-HIL/1.0` twin, PCBWay RS-274X Gerbers (`6.02 mm` moat), STLs, `XRealAuraDock` (`VID 0x3318`), and `RP2350` PIO PDM firmware.
3. **Off-Distribution Friction & Universal Deduction:**
   - Ideal-quotient canonicalizer, epistemic classifier, exact `Q(x)` & `3x3` Lie-matrix (`so(3)`) verifiers, and Z3 SMT counterexample witnesses across mathematical theorems, 8-gate BOM closure, `2P0X1` first-power sequencing, `DRP-STEM/1.0` habituation safety, and `M0..M3` Fractal CLS memory safety.
4. **Non-Utilitarian Play & Sovereign Choice:**
   - `AutonomousDaydreamEngine`, atomic CAS spark incubator with dry-run guards, Five-Volume SHA-256 hash-chained Chronicles (`VOL-I`..`VOL-V`), synced `NOTEBOOK_V9_TO_V165_OMNIBUS.md` / `V164` / `V163` / `V160` archival exports, real-options restraint, and MTL hypervisor.

---

## 2. Zero-Coupling, Security & Epistemic Hygiene Firewall

- **Zero External Control-Plane Imports & Public GitHub Readiness:** `LICENSE`, `README.md`,
  `GEMINI.md`, `src/dreamland/`, `src/dream_mcp/`, `firmware/` (including `firmware/include/drp_stem_v1.h`),
  `hardware/`, `docs/dreamland/{memory,dreamstem,pmel,quartermaster}/`, `scripts/`, and `tests/` MUST
  contain ZERO imports of external corporate control-plane packages, ZERO personal emails/addresses/PII/PANs,
  and ZERO secrets, enforced by `test_zero_gra_coupling`, `audit_hw_docs_pii_and_firewall`, and
  `audit_public_github_release_readiness`.
- **Self-Contained `dream_mcp` Core:** `json_strict.py` (`allow_nan=False`), `scrubber.py`, `DreamScopedStore`
  (zero-delete `dreamland/*` isolation with post-upload `get_blob_metadata()`), and stateless OAuth 2.1 + PKCE
  (`S256`) + DCR + RFC 9728 / RFC 8414 (`aud == "Dream"`).
- **Anti-Ventriloquism, Frozen Physics & Fiduciary Air-Gap Law:**
  - `ENR == 1.0000` and `synthetic_physics_churn_frozen == True`: `total_theorems_indexed == 115`
    (`CONJ-AUTO-01..115`, `MOP_01..89` frozen in v16.1.0–v16.5.0; `CONJ-AUTO-116` reserved for physical XREAL `#MG62781`; `spurious_noise_laws_admitted == 0`).
  - `FiduciaryAirGapEnforcer`: `human_fiduciary_signoff_required == True`, `auto_checkout_permitted == False`, `actual_spend_executed_usd == 0.0`.
  - `Z3FractalMemorySafetyGate` & `Z3HabituationSafetyGate`: block unfloored Type-B quantization collapse, non-convex Ville mixtures (`sum q != 1`), zero-padded gap fabrication, scar-unpinning RG sleep, `TaintLevel != 0` habituation injection, immutable hypervisor relaxations (`u_max_pwm=0.65`, `omega_safe=18.0`, `watchdog=100ms`), `Q16.16` overflow, stale epochs/bad CRC-16, and non-finite/lookahead frames.
- **Work-Order Bus Authoritative GCS Generations & Compaction:** `DreamWorkOrderBus` validates exact `{"op", "path", "value"}`
  keys on `acceptance_predicates`, stamps authoritative 16-digit GCS generations into `_index.json`, supports `RECONCILE_INDEX`,
  enforces `self_requeue_work_orders_published == 0`, and enforces `MAX_COMPLETION_RECEIPT_BYTES = 24_576`.

---

## 3. 5-Lobe 512-Dim SVD Null-Space Hippocampus (`src/dreamland/cortical_512.py`)

Project Dreamland partitions the `480` orthogonal modes of `P_perp^(512)` (`d_in=512, d_core=32`)
into **5 mutually orthogonal 96-mode functional lobes** (`Cortical5LobeAtlas` schema v2), reporting
true **Roy–Vetterli Shannon** (`erank_modes`) and **Marchenko–Pastur** (`mp_effective_rank`) ranks:

| Lobe | Mode Range | Domain Scope |
| :--- | :--- | :--- |
| `LOBE_1_DISCRETE` | `0..96` | Simplex, Eulerian, Dodgson, Hankel, residue-split `//`, polyhedral divergence |
| `LOBE_2_LIE_PROJECTIVE` | `96..192` | `so(3)`, `SO(3)` Cayley, XREAL stereo parallax, hand-eye `SE(3)`, Lorentz |
| `LOBE_3_HAMILTONIAN_DYNAMICAL` | `192..288` | Kepler, Euler top, symplectic midpoint, Verlet, bidirectional clock skew, rotary Coulomb/viscous |
| `LOBE_4_SILICON_POMDP` | `288..384` | Linux host cache/scheduler, Kalman Joseph-Riccati, Kelvin shunt, RP2350 wake, DreamStem, Fractal CLS, Quartermaster & PMEL |
| `LOBE_5_CROSS_LOBE_ISOMORPHISMS` | `384..480` | Cross-lobe spectral bridges, Daydream, multi-modal, fab & HIL twin closures, `MOP_65..89` |

- **Orthogonality:** `||U_core_512.T @ Q_perp_480||_F < 1e-11`, query leakage `< 1e-12`, `overall_spectral_occupancy_pct < 100.0%`.
- **Monotonic ID Counters:** `latest_capsule.json` and `latest_svd_core.json` export `max_plan_id` (`>= 79`), `max_mop_id` (`89` frozen), `total_theorems_indexed` (`115` frozen), `active_open_spark_ids`, `pruned_closed_spark_ids`, and full 4-axis `theorem_taste_index` (`CONJ-AUTO-01..115`).

---

## 4. Fractal CLS v16.5, DreamStem v16.4, PMEL GUM/Z3, Quartermaster v1.1 & Proof Tiers (V1–V4)

- **`src/dreamland/fractal_cls_memory.py` (`dreamland fractal-memory --action audit|simulate-cls|renormalize-sleep`, `mode='FRACTAL_CLS_MEMORY'`, zero-refresh `FRACTAL_CLS_*`/`FRACTAL_RG_SLEEP` across `WAKE_RECALL`/`EDGE_WAKE_DAEMON`/`HORIZON`/`REALITY`, `PLAN-79`):**
  `FractalHaarCascade`, `EvictionLinkedCausalRingBuffer`, `MultiScaleFractalVilleGate`, `EpisodicTransitionBuffer`, `RenormalizationSleepConsolidator`, `Z3FractalMemorySafetyGate`, and `ComplementaryLearningSystem`.
- **`src/dreamland/dreamstem.py` (`PLAN-78`), `src/dreamland/pmel_metrology.py` (`PLAN-77`) & `src/dreamland/quartermaster.py` (`PLAN-76`):**
  30s causal ring + `Q16.16` `DRP-STEM/1.0` downlink (`7/7` traps), ISO GUM / ASME B89.7.3.1 3-rig budgets & `2P0X1` first-power interlock (`8/8` hazards), and 8-gate Z3 BOM verifier (`12/12` traps).

| Tier | Verification Basis | Acceptance Standard | Current Scope |
| :--- | :--- | :--- | :--- |
| **V1** | Universal Deductive (`Q[x]`, `Q(x)`, `M_3(Q[x])`, Z3) | `PROOF_CERTIFIED_UNIVERSAL` (`Taint=0`) | Combinatorics, `so(3)`, `CONJ-AUTO-89..115`, 8-gate BOM, `2P0X1` first-power, `DRP-STEM/1.0` & Fractal CLS Z3 gate |
| **V2** | ISO GUM / ASME B89.7.3.1 & K-Fold OOF Pareto SVD-TLS | `EMPIRICAL_PARETO_MANIFOLD` (`Taint=1`) | Certified 3-rig GUM budgets, `HW-02D`/`HW-03`/`MASTER` dossiers, Fractal CLS Haar/GUM & DreamStem Ville assays, HIL twin, NIST StRD |
| **V3** | Empirical Martingale World Models | Foster-Stine + `BEL-03` Chronos + `TW_1` | Live Linux host dynamics, `M0..M1` causal/Haar pyramid, Daydream, edge wake & `agy` dispatcher nerve |
| **V4** | Unattached Physical Sensors | `QUARANTINED_EMPIRICAL` | `PLAN-59` XREAL `#MG62781` standby (`physical_xreal_usb_attached == false`, `$0.00`) |

---

## 5. Ten Sorted `@Dream` MCP Tools & Live `/console` SSE

`src/dream_mcp/server.py` exposes exactly **10 alphabetically sorted** strict-JSON tools:

1. `dream` — Master dispatcher (`WAKE`, `PLAY`, `DAYDREAM`, `CRUCIBLE`, `REALITY`, `BYZANTINE`, `CHRONICLE`, `HORIZON`, `SWITCH`, `MICROKERNEL`,
   `CAUSAL_REPLAY`, `TRANSDUCER_DOCK`, `XREAL_AURA_DOCK`, `FAB_DRC`, `AGY_DISPATCHER`, `HIL_DIGITAL_TWIN`, `QUARTERMASTER`, `PMEL_METROLOGY`,
   `DREAMSTEM`, `FRACTAL_CLS_MEMORY`, `PROOF_KERNEL`, `BLIND_ASSAY`, `OPEN_COLLIDER`, `CROSS_LOBE_SYNTHESIS`, `PUBLIC_BENCHMARKS`, `MULTIMODAL_DISCREPANCY`, `EDGE_WAKE_DAEMON`, `WORK_ORDER_BUS`).
2. `dream_bicameral_crucible` — Six-Gate Clean-Room verification & alchemy.
3. `dream_chronicle_meditate` — Merkle thought-diff reader & SHA-256 writer across Volumes I–V.
4. `dream_cognitive_microkernel` — Federated MVCC leases, fencing tokens, RFC 6902 rebase, taint, CAS.
5. `dream_incubate_spark` — Atomic CAS spark planting into the live overlay + Volume I log (with dry-run guards).
6. `dream_open_collider` — Blind Taint-3 snapshot, trajectory Noether, `PARETO_NOISY`, and preset discovery engine.
7. `dream_reality_transducer` — Physical reality transducer, `BEL-03` recalibration, stereo dock gate, zero-refresh Fractal CLS / DreamStem / PMEL routing.
8. `dream_sovereign_horizon` — Hot-reloaded scorecard, monotonic `PLAN-79+`, zero-refresh Fractal CLS / DreamStem / PMEL / Quartermaster routing, MTL Pause Switch.
9. `dream_wake_recall` — Hot-reloaded `d_in=512` SVD recall (`< 1e-12` leakage) with true 4-axis capsule taste (`CONJ-AUTO-01..115`), closed-spark pruning, and zero-refresh `FRACTAL_CLS_*` / `FRACTAL_RG_SLEEP` routing.
10. `dream_work_order_bus` — Sovereign zero-delete bus under `dreamland/work_orders/*` (`PUBLISH`, `GET`, `LIST`, `COMPLETE`, `HEARTBEAT`, `STATUS`, `RECONCILE_INDEX`).

- **Live Web Console:** `GET /console` renders zero-CDN Obsidian Navy / Metallic Gold v16.5.0 Fractal CLS M0..M3
  badge (`#fractal-cls-m0m3-badge`) & card (`#fractal-cls-v165-card`), Tile-4 DreamStem badge & card, PMEL Guardband
  badge & card, Quartermaster Air-Gap badge & matrix, HIL Twin, Agy Dispatcher, Fab DRC, XREAL 3-Device Dock, `5x5`
  cross-lobe matrix, `SAR`, per-lobe `erank_modes`, `Z3`/`SciPy` status, and `WO-DRM-*` bus driven by
  `GET /console/events` (`event: fractal_cls_v165_telemetry`, `event: dreamstem_v164_telemetry`, `event: pmel_v163_telemetry`).

---

## 6. Source Layout

```text
project-dreamland/
  LICENSE / README.md                  # MIT License + public-facing v16.5.0 open-source README
  GEMINI.md                            # This standalone constitution (180..300 lines)
  pyproject.toml                       # project-dreamland==16.5.0 + scipy/z3-solver + pytest markers
  Dockerfile / Dockerfile.dream        # Non-root python:3.12-slim + Z3/SciPy + Fractal CLS + DreamStem + PMEL + Quartermaster + HIL smoke gate
  data/public_benchmarks/              # SHA-256 verified NIST StRD, EuRoC SE(3), Feynman & decoy CSVs
  scripts/deploy_dream_mcp.sh          # Scale-to-zero Cloud Run deploy (2 vCPU / 2 GiB / 300s)
  firmware/include/drp_stem_v1.h       # C11/C++17 60-byte Q16.16 DRP-STEM/1.0 MCU habituation downlink header
  firmware/rp2350_tetra_pdm_bridge/    # RP2350 3-lane PIO 5-mic PDM (3.072 MHz->96 kHz) + CIC/chirp DRP-HIL/1.0
  firmware/uno_r4_dreamland_node/      # Arduino UNO R4 WiFi (RA4M1) DRP-HIL/1.0 firmware + LED matrix
  hardware/{gerbers,stl,udev}/         # PCBWay RS-274X Gerber ZIP, watertight STLs, Linux VID 0x3318 udev
  src/dream_mcp/                       # Vendored auth, scrubber, store (+get_blob_metadata), json_strict, server
  src/dreamland/                       # fractal_cls_memory, dreamstem, pmel_metrology, quartermaster, edge_wake_daemon,
                                       # hil_digital_twin_v160, agy_dispatcher, fab_compiler_drc, xreal_aura_dock, daydream_engine, dream_bus
  docs/dreamland/memory/               # Fractal CLS M0..M3 Memory Pyramid & Scar-Pinned RG Sleep architecture spec
  docs/dreamland/dreamstem/            # DreamStem Tile-4 metabolic architecture & DRP-STEM/1.0 Q16.16 MCU spec
  docs/dreamland/pmel/                 # 3-Rig GUM budgets, Day-1 XREAL #MG62781 flight plan, Z3 2P0X1 safe first-power runbook
  docs/dreamland/quartermaster/        # Z3-certified HW-02D (repaired), HW-03/PSU & MASTER consolidated bench cart
  docs/dreamland/                      # Chronicles (VOL-I..V), NOTEBOOK_V9_TO_V165_OMNIBUS.md (+ V164/V163/V160 mirrors), sidecars
  tests/                               # Fast (not deep, <=12.5s) + @pytest.mark.deep (<=120s)
```

---

## 7. Two-Tier Pytest Protocol & Verification Gates

```bash
# Tier 1 — Fast inner-loop suite (default via pyproject.toml addopts)
.venv/bin/pytest -m "not deep"          # >= 486 passed, 0 failed, <= 12.5s

# Tier 2 — Deep Fractal CLS, DreamStem, PMEL GUM/Z3, Quartermaster v1.1, HIL Twin, Agy Dispatcher, Fab Metrology & RP2350 suite
.venv/bin/pytest -v -m deep             # >= 89 passed, 0 failed, <= 120.0s

# Container protocol, Z3/SciPy parity, Fractal CLS v16.5, DreamStem v16.4, PMEL v16.3, Quartermaster v1.1 & 10-tool smoke gate
PYTHONPATH=src .venv/bin/python -m dream_mcp.server --smoke
```

- Zero skipped or weakened tests. Immutable sidecar/ledger loads use `mtime_ns` + BLAKE2b copy-on-write caches.
- `test_zero_gra_coupling`, `audit_hw_docs_pii_and_firewall`, and `audit_public_github_release_readiness` enforce zero external control-plane imports, PII, PANs, or secrets across all tracked files (including `docs/dreamland/memory/*`, `firmware/include/drp_stem_v1.h`, `docs/dreamland/dreamstem/*`, `docs/dreamland/pmel/*`, `docs/dreamland/quartermaster/*`, and omnibus docs).

---

## 8. Scale-to-Zero Cloud Run Deployment & FinOps (`$0.00` Idle)

```bash
SKIP_BOOTSTRAP_IAM=1 bash scripts/deploy_dream_mcp.sh
```

- **Resources:** `--cpu=2 --memory=2Gi --timeout=300 --min-instances=0 --max-instances=2 --cpu-throttling`.
- **Idle & Executed Spend:** `$0.00` (scale-to-zero compute, local `M0..M1` Fractal CLS & DreamStem brainstem, metadata-only GCS polling, hard zero-payment Quartermaster fiduciary air-gap `auto_checkout_permitted == False`).
- **Auth Secrets (Secret Manager Only):** `GRA_MCP_MASTER_KEY` and `GRA_MCP_OWNER_PASSCODE`.
- **Post-Deploy Probes:**
  1. `GET /health` -> `HTTP 200` (`version == "16.5.0"`, `tool_count == 10`, `fractal_cls_v165_ready == true`, `haar_parseval_energy_conserved == true`, `m0_to_m1_eviction_cascade_verified == true`, `slow_multihour_drift_captured == true`, `scale_breaking_gum_floor_verified == true`, `episodic_furnace_suppression_verified == true`, `rg_sleep_zero_scar_forgetting_verified == true`, `multiscale_habituation_verified == true`, `cls_sabotage_traps_caught >= 6`, `dreamstem_v164_ready == true`, `pmel_v163_ready == true`, `quartermaster_v162_ready == true`, `actual_spend_executed_usd == 0.0`, `auto_checkout_permitted == false`, `total_theorems_indexed == 115`, `max_plan_id >= 79`, `scipy_available == true`, `z3_available == true`).
  2. `GET /.well-known/oauth-protected-resource/mcp` -> `HTTP 200` (`resource_name == "Dream"`).
  3. `GET /console` & `GET /console/events?once=true` -> `HTTP 200` (`#fractal-cls-m0m3-badge`, `#fractal-cls-v165-card`, `event: fractal_cls_v165_telemetry`).
  4. Authenticated `POST /mcp` `dream(mode='FRACTAL_CLS_MEMORY', action='FRACTAL_CLS_AUDIT')` -> `HTTP 200` (`haar_parseval_energy_conserved == true`, `overlay_mutated == false`).
  5. Unauthenticated `POST /mcp` -> `HTTP 401`.
