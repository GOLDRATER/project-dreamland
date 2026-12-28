# Project Dreamland v17.1.0 — Content-Addressed Epistemic Capsules (OCI v1.1 + Iroh BLAKE3) & Zero-Server WebGPU Observatory

- **Work Order / Plan:** `WO-DRM-021` / `PLAN-81` (`synthetic_physics_churn_frozen=True`, `115` theorems frozen, `MOP_01..89`, `CONJ-AUTO-116` reserved for physical XREAL `#MG62781`, `$0.00` actual & idle spend)
- **OCI v1.1 + Iroh BLAKE3 Roundtrip Verified:** `True` (empty BLAKE3 vector `af1349b9f5f9a1a6a0404dea36dcc9499bcb25c9adc112b7cc9a93cae41f3262`)
- **Zero-Trust Peer Quarantine Verified:** `True` (namespace `sensory.raw.peer_capsule.*`, `TaintLevel = 3` mandatory ingress)
- **WebGPU WGSL Observatory Verified:** `True` (`web/dreamland_webgpu_observatory.html`, `21464 B`, zero CDN, strict `textContent`)
- **Z3 Federation & BigQuery Gate:** `traps_caught=7/7`, `z3_python_parity_100pct=True`

## 1. OCI v1.1 Artifact Layout & Iroh BLAKE3 Media Types

| Kind | OCI Artifact / Layer Media Type | Local Admission Policy |
| :--- | :--- | :--- |
| `CONJECTURE_PROOF` | `application/vnd.dreamland.conjecture.proof.v1+json` | `TaintLevel = 3 -> 0` only after local Z3 SMT proof + 100% AST mutant kill |
| `FISHER_TORTURE_CHALLENGE` | `application/vnd.dreamland.fisher.challenge.v1+json` | `TaintLevel = 3 -> 1` after anonymized `col_0..col_k` Pareto discovery |
| `VOL2_COUNTEREXAMPLE_WITNESS` | `application/vnd.dreamland.vol2.counterexample.v1+json` | `TaintLevel = 3 -> 1` after exact rational witness refutation check |

## 2. Z3 BigQuery & Peer Federation Safety Interlock (7/7 Sabotage Traps Blocked)

| Trap ID | Blocked (Z3) | Blocked (Python) | Expected Violation |
| :--- | :---: | :---: | :--- |
| `TRAP_01_PRIVATE_OR_SIBLING_BQ_DATASET` | `True` | `True` | `PRIVATE_DATASET_WALL_VIOLATION` |
| `TRAP_02_BQ_DML_DDL_MUTATION` | `True` | `True` | `DML_DDL_MUTATION_FORBIDDEN` |
| `TRAP_03_BQ_DRY_RUN_MISSING_OR_OVER_50MIB` | `True` | `True` | `BQ_DRY_RUN_50MIB_CEILING_EXCEEDED` |
| `TRAP_04_PEER_TAINT0_SPOOF_UNPROVED_Z3` | `True` | `True` | `ZERO_TRUST_PEER_TAINT0_SPOOF_BLOCKED` |
| `TRAP_05_TAMPERED_OCI_SHA256_OR_BLAKE3_DIGEST` | `True` | `True` | `OCI_OR_IROH_DIGEST_TAMPER_BLOCKED` |
| `TRAP_06_OUTBOUND_CAPSULE_PII_OR_SECRET_LEAK` | `True` | `True` | `CAPSULE_PII_OR_SECRET_BLOCKED` |
| `TRAP_07_PAID_SPEND_OR_SYNTHETIC_CONJ116_MINT` | `True` | `True` | `FIDUCIARY_ZERO_SPEND_OR_FROZEN_THEOREM_VIOLATION` |
