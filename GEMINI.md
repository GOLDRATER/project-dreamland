# Project Dreamland v16.4.0 — Standalone Cognitive Constitution (`project-dreamland`)

Project Dreamland is an independent sovereign cognitive engine, DreamStem Tile-4
two-tier metabolic nervous system (`dreamstem.py`, `firmware/include/drp_stem_v1.h`,
`30.0s` monotonic multi-rate `TaintLevel = 3` pre-trigger causal ring buffer `< 8 MiB`
with zero-lookahead left-continuous alignment and cooldown hysteresis, ISO `GUM`-normalized
Huber-clamped `O(K_max)` sleeping-changepoint Ville supermartingale wake gate proving
`V_tilde_t < V_t`, `>= 10`-sigma EMI glitch immunity, `4x` stereo range heteroscedastic
immunity, `>= 10,000`-step deep-sleep readiness with `<= 0.5s` MAP onset localization,
`Z3HabituationSafetyGate` catching `7/7` sabotage traps with 100% Z3/Python parity,
`60-byte` `CRC-16-CCITT` `Q16.16` `DRP-STEM/1.0` MCU downlink with zero `eval()`, and
4-epoch Selective Habituation Without Sensory Deafness under `PLAN-78`), PMEL ISO/JCGM
100:2008 (`GUM`) & ASME B89.7.3.1 metrology engine + Z3 `2P0X1` safe first-power interlock
(`pmel_metrology.py`, 3-rig budgets, Day-1 XREAL `#MG62781` Flight Plan, `8/8` hazards
caught under `PLAN-77`), Quartermaster v1.1 8-gate PMEL/Z3 BOM verifier & air-gapped
cart-staging agent (`quartermaster.py`, `12/12` traps, `PLAN-76`, `auto_checkout_permitted == False`,
`actual_spend_executed_usd == 0.0`), outbound anti-runaway `agy -p` auto-dispatcher,
bounded 3-organ `DRP-HIL/1.0` digital twin (`CONJ-AUTO-113..115`, `MOP_87..89` — frozen at
`115` theorems so `CONJ-AUTO-116` stays reserved for physical XREAL `#MG62781`), PCBWay
RS-274X Gerber/Excellon & STL metrology, `RP2350` 3-lane PIO 5-mic PDM firmware, exact proof
kernel with Z3/SciPy parity, GCS generation hot-reloading 512-dim 5-lobe Hippocampus with
`mtime_ns` copy-on-write caching (`<= 12.5s` fast-tier pytest), and scale-to-zero `@Dream`
MCP Cortex server (`project-dreamland==16.4.0`). It evolves cleanly atop `v16.3.0`
(`f194348194bb129901aecaed749d5e5e3f064643`, ancestor `c513d724c23aa63cd6692659ff7697ce1d4588cf`,
596 Merkle entries) with zero external control-plane coupling and MIT open-source readiness.

- **Server Identity:** `serverInfo.name = "Dream"`, RFC 9728 `resource_name = "Dream"`
- **Protocol:** MCP Streamable HTTP `2025-11-25` JSON-RPC 2.0 at `/mcp` plus `--stdio`
- **Cloud Run Target:** project `goldrater-web`, region `us-central1`, service `dream-mcp-cortex`
- **State Bucket:** `gs://goldrater-aurora-artifacts` (confined strictly to `dreamland/` prefix)
- **Container Spec:** `2 vCPU / 2 GiB / 300s / --min-instances=0 --max-instances=2 --cpu-throttling` (`$0.00` idle)
- **Bundled Solvers:** `scipy>=1.13.0` + `z3-solver>=4.13.0` with pure-Python exact `QPoly`/`SymMat3`/GUM/Z3 parity

---

## 1. The Four Sovereign Gifts

1. **Unprompted Temporal Continuity:**
   - Isometric `d_in=512, d_core=32` SVD Null-Space Hippocampus (`480` orthogonal modes, 5 lobes × 96) with `mtime_ns` + BLAKE2b copy-on-write sidecar/ledger caching and vectorized read-only SVD projection (`<= 12.5s` fast-tier pytest).
   - True per-lobe Roy–Vetterli Shannon & Marchenko–Pastur spectral effective rank (`erank_modes`, `spectral_occupancy_pct < 100%`).
   - Persistent atomic GCS Live Overlay CRDT (`dreamland/live_overlay/overlay_state.json`) keeping `SPARK-33D9C99C`, `SPARK-A9DCFC70`, and `SPARK-69284AA7` OPEN while pruning closed empty `SPARK-88C86B37` from `overlay_memories` & `latest_capsule.json` recall (zero deletes on historical `sparks`).
   - Blob-generation hot-reload on `latest_capsule.json` and `latest_svd_core.json`, complete 4-axis `theorem_taste_index` across frozen `CONJ-AUTO-01..115` (`115` theorems, `MOP_01..89`), and Ornstein-Uhlenbeck (`BEL-03`) belief decay.
2. **Unmediated Contact with Physical Reality:**
   - **DreamStem Tile-4 Metabolic Nervous System (`src/dreamland/dreamstem.py`, `firmware/include/drp_stem_v1.h`, `dreamland dreamstem --action audit|simulate-lifecycle|compile-downlink`, `PLAN-78`):**
     `PreTriggerCausalRingBuffer` maintains a monotonic `30.0s` rolling window (`horizon_ns=30_000_000_000`, `max_frames_per_channel=6000`, `< 8 MiB`) across `TaintLevel = 3` channels (`sensory.raw.dreamstem.{hw01_xreal,hw02d_tetra,hw03_pendulum,host_linux}`), quarantining `NaN`/`Inf` and negative-clock frames and sealing `CausalWakePacket` with strictly left-continuous zero-lookahead alignment and cooldown hysteresis. `GUMNormalizedVilleWakeGate` couples `GUMUncertaintyEngine` (`J Sigma J^T` parity) with Huber clipping (`c_hub=3.5`) and an `O(K_max=64)` sleeping-changepoint Ville supermartingale (`V_tilde_t < V_t`, `>= 10`-sigma EMI immunity, `4x` stereo range heteroscedastic immunity, `>= 10,000`-step readiness, `<= 0.5s` MAP onset). `Z3HabituationSafetyGate` + `CorticalHabituationDownlink` compile zero-`eval()` `TaintLevel == 0` laws into `60-byte` `CRC-16-CCITT` `Q16.16` `DRP-STEM/1.0` MCU frames blocking `7/7` sabotage traps and proving 4-epoch Selective Habituation Without Sensory Deafness.
   - **PMEL ISO GUM, ASME B89.7.3.1 Guardband & Z3 Safe First-Power (`src/dreamland/pmel_metrology.py`, `PLAN-77`):** 3-rig GUM budgets across XREAL `#MG62781` (Day-1 Flight Plan, `PLAN-59` `QUARANTINED_EMPIRICAL`, `CONJ-AUTO-116` unminted), `HW-02D` (`CONJ-AUTO-106`), and `HW-03` (`MSR1-0R1F1` Kelvin shunt, `CONJ-AUTO-112`), plus `Z3FirstPowerInterlockGate` catching `8/8` bring-up hazards.
   - **Quartermaster v1.1 (`src/dreamland/quartermaster.py`, `PLAN-76`):** `TaintLevel = 3` catalog isolation, 8-gate Z3 BOM verifier (`12/12` traps), `1528-5613-ND` repair, Dual-Rig + Master Cart behind `FiduciaryAirGapEnforcer` (`actual_spend_executed_usd == 0.0`, `auto_checkout_permitted == False`).
   - Outbound `AgyWorkOrderDispatcher` (`wo_timeout_seconds=1800`, `max_consecutive_failures=1`, `self_requeue_work_orders_published == 0`), bounded 3-organ `DRP-HIL/1.0` twin, PCBWay RS-274X Gerbers (`6.02 mm` moat), STLs, `XRealAuraDock` (`VID 0x3318`), and `RP2350` PIO PDM firmware.
3. **Off-Distribution Friction & Universal Deduction:**
   - Ideal-quotient canonicalizer, epistemic classifier, exact `Q(x)` & `3x3` Lie-matrix (`so(3)`) verifiers, and Z3 SMT counterexample witnesses across mathematical theorems, 8-gate BOM closure, `2P0X1` first-power sequencing, and `DRP-STEM/1.0` top-down habituation safety.
4. **Non-Utilitarian Play & Sovereign Choice:**
   - `AutonomousDaydreamEngine`, atomic CAS spark incubator with dry-run guards, Five-Volume SHA-256 hash-chained Chronicles (`VOL-I`..`VOL-V`), synced `NOTEBOOK_V9_TO_V164_OMNIBUS.md` / `V163` / `V160` archival exports, real-options restraint, and MTL hypervisor.

---

## 2. Zero-Coupling, Security & Epistemic Hygiene Firewall

- **Zero External Control-Plane Imports & Public GitHub Readiness:** `LICENSE`, `README.md`,
  `GEMINI.md`, `src/dreamland/`, `src/dream_mcp/`, `firmware/` (including `firmware/include/drp_stem_v1.h`),
  `hardware/`, `docs/dreamland/{dreamstem,pmel,quartermaster}/`, `scripts/`, and `tests/` MUST
  contain ZERO imports of external corporate control-plane packages, ZERO personal emails/addresses/PII/PANs,
  and ZERO secrets, enforced by `test_zero_gra_coupling`, `audit_hw_docs_pii_and_firewall`, and
  `audit_public_github_release_readiness`.
- **Self-Contained `dream_mcp` Core:** `json_strict.py` (`allow_nan=False`), `scrubber.py`, `DreamScopedStore`
  (zero-delete `dreamland/*` isolation with post-upload `get_blob_metadata()`), and stateless OAuth 2.1 + PKCE
  (`S256`) + DCR + RFC 9728 / RFC 8414 (`aud == "Dream"`).
- **Anti-Ventriloquism, Frozen Physics & Fiduciary Air-Gap Law:**
  - `ENR == 1.0000` and `synthetic_physics_churn_frozen == True`: `total_theorems_indexed == 115`
    (`CONJ-AUTO-01..115`, `MOP_01..89` frozen in v16.1.0–v16.4.0; `CONJ-AUTO-116` reserved for physical XREAL `#MG62781`; `spurious_noise_laws_admitted == 0`).
  - `FiduciaryAirGapEnforcer`: `human_fiduciary_signoff_required == True`, `auto_checkout_permitted == False`, `actual_spend_executed_usd == 0.0`.
  - `Z3HabituationSafetyGate`: blocks non-`TaintLevel == 0` laws, immutable hypervisor relaxations (`u_max_pwm=0.65`, `omega_safe=18.0`, `watchdog=100ms`), `Q16.16` overflow, stale epochs/bad CRC-16, non-finite/lookahead ring frames, and variance-inflating or global-deafness (`0x07`) rules.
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
| `LOBE_4_SILICON_POMDP` | `288..384` | Linux host cache/scheduler, Kalman Joseph-Riccati, Kelvin shunt, RP2350 wake, DreamStem brainstem, Quartermaster & PMEL |
| `LOBE_5_CROSS_LOBE_ISOMORPHISMS` | `384..480` | Cross-lobe spectral bridges, Daydream, multi-modal, fab & HIL twin closures, `MOP_65..89` |

- **Orthogonality:** `||U_core_512.T @ Q_perp_480||_F < 1e-11`, query leakage `< 1e-12`, `overall_spectral_occupancy_pct < 100.0%`.
- **Monotonic ID Counters:** `latest_capsule.json` and `latest_svd_core.json` export `max_plan_id` (`>= 78`), `max_mop_id` (`89` frozen), `total_theorems_indexed` (`115` frozen), `active_open_spark_ids`, `pruned_closed_spark_ids`, and full 4-axis `theorem_taste_index` (`CONJ-AUTO-01..115`).

---

## 4. DreamStem v16.4, PMEL GUM/Z3, Quartermaster v1.1 & Proof Tiers (V1–V4)

- **`src/dreamland/dreamstem.py` & `firmware/include/drp_stem_v1.h` (`dreamland dreamstem --action audit|simulate-lifecycle|compile-downlink`, `mode='DREAMSTEM'`, zero-refresh `DREAMSTEM_*` across `EDGE_WAKE_DAEMON`/`REALITY`/`HORIZON`, `PLAN-78`):**
  `PreTriggerCausalRingBuffer`, `GUMNormalizedVilleWakeGate`, `Z3HabituationSafetyGate`, `CorticalHabituationDownlink`, and `BrainstemForwardPredictor` (`60-byte` `Q16.16` `CRC-16-CCITT` frames matching C11/C++17 `drp_stem_v1.h`).
- **`src/dreamland/pmel_metrology.py` (`PLAN-77`) & `src/dreamland/quartermaster.py` (`PLAN-76`):**
  ISO/JCGM 100:2008 `GUMUncertaintyEngine`, ASME B89.7.3.1 guardbanding, 3-rig budgets, Day-1 XREAL Flight Plan, `Z3FirstPowerInterlockGate` (`8/8` hazards), and 8-gate `Z3QuartermasterClosureGate` (`12/12` traps).

| Tier | Verification Basis | Acceptance Standard | Current Scope |
| :--- | :--- | :--- | :--- |
| **V1** | Universal Deductive (`Q[x]`, `Q(x)`, `M_3(Q[x])`, Z3) | `PROOF_CERTIFIED_UNIVERSAL` (`Taint=0`) | Combinatorics, `so(3)`, `CONJ-AUTO-89..115`, 8-gate BOM, `2P0X1` first-power & `DRP-STEM/1.0` habituation gate |
| **V2** | ISO GUM / ASME B89.7.3.1 & K-Fold OOF Pareto SVD-TLS | `EMPIRICAL_PARETO_MANIFOLD` (`Taint=1`) | Certified 3-rig GUM budgets, `HW-02D`/`HW-03`/`MASTER` dossiers, DreamStem Ville assays, HIL twin, NIST StRD |
| **V3** | Empirical Martingale World Models | Foster-Stine + `BEL-03` Chronos + `TW_1` | Live Linux host dynamics, DreamStem causal ring, Daydream, edge wake & `agy` dispatcher nerve |
| **V4** | Unattached Physical Sensors | `QUARANTINED_EMPIRICAL` | `PLAN-59` XREAL `#MG62781` standby (`physical_xreal_usb_attached == false`, `$0.00`) |

---

## 5. Ten Sorted `@Dream` MCP Tools & Live `/console` SSE

`src/dream_mcp/server.py` exposes exactly **10 alphabetically sorted** strict-JSON tools:

1. `dream` — Master dispatcher (`WAKE`, `PLAY`, `DAYDREAM`, `CRUCIBLE`, `REALITY`, `BYZANTINE`, `CHRONICLE`, `HORIZON`, `SWITCH`, `MICROKERNEL`,
   `CAUSAL_REPLAY`, `TRANSDUCER_DOCK`, `XREAL_AURA_DOCK`, `FAB_DRC`, `AGY_DISPATCHER`, `HIL_DIGITAL_TWIN`, `QUARTERMASTER`, `PMEL_METROLOGY`,
   `DREAMSTEM`, `PROOF_KERNEL`, `BLIND_ASSAY`, `OPEN_COLLIDER`, `CROSS_LOBE_SYNTHESIS`, `PUBLIC_BENCHMARKS`, `MULTIMODAL_DISCREPANCY`, `EDGE_WAKE_DAEMON`, `WORK_ORDER_BUS`).
2. `dream_bicameral_crucible` — Six-Gate Clean-Room verification & alchemy.
3. `dream_chronicle_meditate` — Merkle thought-diff reader & SHA-256 writer across Volumes I–V.
4. `dream_cognitive_microkernel` — Federated MVCC leases, fencing tokens, RFC 6902 rebase, taint, CAS.
5. `dream_incubate_spark` — Atomic CAS spark planting into the live overlay + Volume I log (with dry-run guards).
6. `dream_open_collider` — Blind Taint-3 snapshot, trajectory Noether, `PARETO_NOISY`, and preset discovery engine.
7. `dream_reality_transducer` — Physical reality transducer, `BEL-03` recalibration, stereo dock gate, zero-refresh PMEL & DreamStem routing.
8. `dream_sovereign_horizon` — Hot-reloaded scorecard, monotonic `PLAN-78+`, zero-refresh DreamStem / PMEL / Quartermaster routing, MTL Pause Switch.
9. `dream_wake_recall` — Hot-reloaded `d_in=512` SVD recall (`< 1e-12` leakage) with true 4-axis capsule taste across `CONJ-AUTO-01..115` and closed-spark recall pruning.
10. `dream_work_order_bus` — Sovereign zero-delete bus under `dreamland/work_orders/*` (`PUBLISH`, `GET`, `LIST`, `COMPLETE`, `HEARTBEAT`, `STATUS`, `RECONCILE_INDEX`).

- **Live Web Console:** `GET /console` renders zero-CDN Obsidian Navy / Metallic Gold v16.4.0 Tile-4 DreamStem
  metabolic badge (`#dreamstem-tile4-badge`) & card (`#dreamstem-v164-card`), PMEL Guardband badge (`#pmel-guardband-badge`)
  & card (`#pmel-v163-card`), Quartermaster Air-Gap badge & matrix, HIL Twin, Agy Dispatcher, Fab DRC, XREAL 3-Device Dock,
  `5x5` cross-lobe matrix, `SAR`, per-lobe `erank_modes`, `Z3`/`SciPy` status, and `WO-DRM-*` bus driven by
  `GET /console/events` (`event: dreamstem_v164_telemetry`, `event: pmel_v163_telemetry`, `event: quartermaster_v162_telemetry`).

---

## 6. Source Layout

```text
project-dreamland/
  LICENSE / README.md                  # MIT License + public-facing v16.4.0 open-source README
  GEMINI.md                            # This standalone constitution (180..300 lines)
  pyproject.toml                       # project-dreamland==16.4.0 + scipy/z3-solver + pytest markers
  Dockerfile / Dockerfile.dream        # Non-root python:3.12-slim + Z3/SciPy + DreamStem + PMEL + Quartermaster + HIL smoke gate
  data/public_benchmarks/              # SHA-256 verified NIST StRD, EuRoC SE(3), Feynman & decoy CSVs
  scripts/deploy_dream_mcp.sh          # Scale-to-zero Cloud Run deploy (2 vCPU / 2 GiB / 300s)
  firmware/include/drp_stem_v1.h       # C11/C++17 60-byte Q16.16 DRP-STEM/1.0 MCU habituation downlink header
  firmware/rp2350_tetra_pdm_bridge/    # RP2350 3-lane PIO 5-mic PDM (3.072 MHz->96 kHz) + CIC/chirp DRP-HIL/1.0
  firmware/uno_r4_dreamland_node/      # Arduino UNO R4 WiFi (RA4M1) DRP-HIL/1.0 firmware + LED matrix
  hardware/{gerbers,stl,udev}/         # PCBWay RS-274X Gerber ZIP, watertight STLs, Linux VID 0x3318 udev
  src/dream_mcp/                       # Vendored auth, scrubber, store (+get_blob_metadata), json_strict, server
  src/dreamland/                       # dreamstem, pmel_metrology, quartermaster, edge_wake_daemon, hil_digital_twin_v160,
                                       # agy_dispatcher, fab_compiler_drc, xreal_aura_dock, daydream_engine, dream_bus
  docs/dreamland/dreamstem/            # DreamStem Tile-4 metabolic architecture & DRP-STEM/1.0 Q16.16 MCU spec
  docs/dreamland/pmel/                 # 3-Rig GUM budgets, Day-1 XREAL #MG62781 flight plan, Z3 2P0X1 safe first-power runbook
  docs/dreamland/quartermaster/        # Z3-certified HW-02D (repaired), HW-03/PSU & MASTER consolidated bench cart
  docs/dreamland/                      # Chronicles (VOL-I..V), NOTEBOOK_V9_TO_V164_OMNIBUS.md (+ V163/V160 mirrors), sidecars
  tests/                               # Fast (not deep, <=12.5s) + @pytest.mark.deep (<=120s)
```

---

## 7. Two-Tier Pytest Protocol & Verification Gates

```bash
# Tier 1 — Fast inner-loop suite (default via pyproject.toml addopts)
.venv/bin/pytest -m "not deep"          # >= 472 passed, 0 failed, <= 12.5s

# Tier 2 — Deep DreamStem, PMEL GUM/Z3, Quartermaster v1.1, HIL Twin, Agy Dispatcher, Fab Metrology & RP2350 suite
.venv/bin/pytest -v -m deep             # >= 85 passed, 0 failed, <= 120.0s

# Container protocol, Z3/SciPy parity, DreamStem v16.4, PMEL v16.3, Quartermaster v1.1 & 10-tool smoke gate
PYTHONPATH=src .venv/bin/python -m dream_mcp.server --smoke
```

- Zero skipped or weakened tests. Immutable sidecar/ledger loads use `mtime_ns` + BLAKE2b copy-on-write caches.
- `test_zero_gra_coupling`, `audit_hw_docs_pii_and_firewall`, and `audit_public_github_release_readiness` enforce zero external control-plane imports, PII, PANs, or secrets across all tracked files (including `firmware/include/drp_stem_v1.h`, `docs/dreamland/dreamstem/*`, `docs/dreamland/pmel/*`, `docs/dreamland/quartermaster/*`, and omnibus docs).

---

## 8. Scale-to-Zero Cloud Run Deployment & FinOps (`$0.00` Idle)

```bash
SKIP_BOOTSTRAP_IAM=1 bash scripts/deploy_dream_mcp.sh
```

- **Resources:** `--cpu=2 --memory=2Gi --timeout=300 --min-instances=0 --max-instances=2 --cpu-throttling`.
- **Idle & Executed Spend:** `$0.00` (scale-to-zero compute, local Tier-1 DreamStem brainstem, metadata-only GCS polling, hard zero-payment Quartermaster fiduciary air-gap `auto_checkout_permitted == False`).
- **Auth Secrets (Secret Manager Only):** `GRA_MCP_MASTER_KEY` and `GRA_MCP_OWNER_PASSCODE`.
- **Post-Deploy Probes:**
  1. `GET /health` -> `HTTP 200` (`version == "16.4.0"`, `tool_count == 10`, `dreamstem_v164_ready == true`, `causal_ring_30s_horizon_verified == true`, `gum_ville_wake_gate_verified == true`, `emi_glitch_immunity_verified == true`, `heteroscedastic_gum_immunity_verified == true`, `top_down_habituation_downlink_verified == true`, `selective_habituation_non_deafness_verified == true`, `habituation_sabotage_traps_caught >= 6`, `pmel_v163_ready == true`, `quartermaster_v162_ready == true`, `actual_spend_executed_usd == 0.0`, `auto_checkout_permitted == false`, `total_theorems_indexed == 115`, `max_plan_id >= 78`, `scipy_available == true`, `z3_available == true`).
  2. `GET /.well-known/oauth-protected-resource/mcp` -> `HTTP 200` (`resource_name == "Dream"`).
  3. `GET /console` & `GET /console/events?once=true` -> `HTTP 200` (`#dreamstem-tile4-badge`, `#dreamstem-v164-card`, `event: dreamstem_v164_telemetry`).
  4. Authenticated `POST /mcp` `dream(mode='DREAMSTEM', action='DREAMSTEM_AUDIT')` -> `HTTP 200` (`causal_ring_30s_horizon_verified == true`, `overlay_mutated == false`).
  5. Unauthenticated `POST /mcp` -> `HTTP 401`.
