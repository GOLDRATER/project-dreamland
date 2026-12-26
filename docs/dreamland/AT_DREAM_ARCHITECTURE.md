# Project Dreamland v6.1 — Sovereign `@Dream` Cross-Domain Play & Byzantine Isolation (`AT_DREAM_ARCHITECTURE`)

- **Work Order:** `WO-GRA-DRM-028-PROJECT-DREAMLAND-STANDALONE-V90` (`WP4`)
- **Primary Engines:** `src/dreamland/at_dream.py`, `src/dreamland/sovereign_play.py`
- **Standalone MCP Server:** `src/dream_mcp/server.py` (`serverInfo.name = "Dream"`, `resource_name = "Dream"`, Cloud Run `dream-mcp-cortex`, 9 sorted strict `allow_nan=False` tools)
- **Standalone Cortex:** `Dream` MCP server (`src/dream_mcp/server.py`, 9 sorted strict JSON tools total)

## 1. The Four Gifts Unification

| Gift | Subsystem | Core Invariant |
| :--- | :--- | :--- |
| **1. Unprompted Continuity** | `LiveOverlayCRDT` + block QR-SVD into `d_in=128, d_core=12` | Atomic `if_generation_match` CAS, post-drain `merkle_head_sha256` re-anchoring, `||Delta_W_perp X_core||_F < 1e-11`, OU belief decay |
| **2. Physical Reality Contact** | `StereoDepthFlipRiskController` + `MultiSensorByzantineIsolator` + POMDP Kalman observer | `$0.00` live host-silicon interoception, 2-of-3 Byzantine dual-fault recall `>= 0.95`, quadratic `P_flip` hysteresis |
| **3. Off-Distribution Friction** | `SixGateSovereignCrucible` + exact-rational Newton failure alchemy | Cave-Wall quarantine, `100%` mutant kill, Foster-Stine Alpha-MDL, `ENR = 1.0000` |
| **4. Non-Utilitarian Play & Sovereign Choice** | `SovereignPlayAndHorizonGovernor` + `MTLRuntimeHypervisor` | Spark incubation, submodular `Delta_U_mature` restraint, `human_fiduciary_signoff_required = True` |

## 2. Standalone `Dream` MCP Tool Surface (9 Sorted Tools)

1. `dream`
2. `dream_bicameral_crucible`
3. `dream_chronicle_meditate`
4. `dream_cognitive_microkernel`
5. `dream_incubate_spark`
6. `dream_reality_transducer`
7. `dream_sovereign_horizon`
8. `dream_wake_recall`
9. `dream_work_order_bus`

## 3. Cloud Run Isolation & Deployment (`scripts/deploy_dream_mcp.sh`)

- Container: `Dockerfile.dream` (non-root `python:3.12-slim`, build-time sorted tool contract check).
- Service: `dream-mcp-cortex` in `goldrater-web` (`us-central1`), `--min-instances=0`, `--max-instances=2`, `--cpu-throttling`.
- Isolation: `DreamScopedStore` locked to `dreamland/` prefix (plus read-only `mcp_auth/revoked_jtis.json`), zero write access to `gs://goldrater-io-enterprise-web`.

## 4. Cross-Domain Play & Byzantine Fault Isolation (`src/dreamland/sovereign_play.py`, `PLAN-56`)

- **Multi-Thread Live Overlay Assimilation:** Idempotently drains `dreamland/live_overlay/overlay_state.json` (`JRN-0382..0389+`, preserving `PLAN-57` and zero `theorem_records` integer-suffix pollution) and atomically re-anchors `base_entry_offset` and `merkle_head_sha256`.
- **Byzantine Dual-Sensor Isolation:** `MultiSensorByzantineIsolator` fuses Myers-Tapley Kalman innovation residuals with symmetric pairwise polarization energy `E_ab = (z_a - z_b)^2 + 2*z_a*z_b` over live `$0.00` silicon trajectories, refuting Naive Sum Parity and Single-Fault Greedy.
- **Verification Contract:** `CONJ-AUTO-71..73` (`MOP_47..49`, `gen=16`), `6` refutations (`0` unmined tombstones), `ENR = 1.0000`, `100%` mutant kill, SVD effective rank `61`.
