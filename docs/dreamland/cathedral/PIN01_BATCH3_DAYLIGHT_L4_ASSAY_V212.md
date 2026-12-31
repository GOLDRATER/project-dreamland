# Project Dreamland `v21.2.0` — PIN-01 Batch-3 Daylight Cloud L4 `W4` Assay & Live Cockpit Revision Fix (`PLAN-103`)

## Purpose

`WO-DRM-041-PIN01-BATCH3-DAYLIGHT-L4-ASSAY-V212` (`PLAN-103`) runs an honest, zero-bluff real-photon photogrammetry assay on `XREAL_Dropzone_Batch3` atop `v21.1.0` (`97ed12c3e79a95bc8905b160f4b6bab50b353f36`), preserving strict separation between physical optical validation and synthetic fallbacks while fixing the live Cockpit Feed Cloud Run revision stamp.

## Key Architecture & Invariants

1. **Title-Resolved Media Pull & Local In-Memory ISOBMFF PII Scrub (`scripts/stage_xreal_batch_to_gcs.py`, `src/dreamland/l4_pin01_statutory_cegis.py`)**
   - Resolves `Project Dreamland / XREAL_Dropzone_Batch3` strictly by exact folder title (`0` raw Google Drive IDs in git or logs).
   - Zero-wipes ISOBMFF `udta`/`meta`/`©xyz`/`free`/`uuid` containers in local memory at `TaintLevel = 3` before computing SHA-256 + Iroh BLAKE3 digests and staging to `gs://<configured-bucket>/dreamland/xreal_dropzone/batch3_20261231/` (`0` `.mp4` binaries in git).
2. **Daylight Cohort Isolation (`src/dreamland/xreal_dropzone_ingestor.py`, `src/dreamland/l4_gpu_runner.py`)**
   - Classifies `SV_20261231_*.mp4` (3 clips) as `DAYLIGHT_20261231` and `SV_20261229_*.mp4` (2 clips) as `LEGACY_INDOOR_20261229`.
   - Reports per-clip diagnostics (`frames_decoded`, `valid_stereo_pairs`, `max_tilt_deg`, `ptc_slope_gain_dn`, `ptc_corr_r`, `glare_saturated_patch_pct`, `lr_noise_corr`, `photon_provenance_attested`) across all 5 files while isolating today's daylight cohort so Dec 29 indoor clips cannot contaminate PTC or Zhang focal fits.
3. **Live Cloud `NVIDIA L4` `W4` Multi-Tilt Zhang Photogrammetry & Strict Anti-Sycophant `CONJ-AUTO-116` Gate**
   - Executes `dream-l4-sleep-job:v21.2.0` (`--tasks 1 --task-timeout 300s --run-budget-cap-usd 0.15`, `active_escrow_reserved_usd == 0.0`) with column-norm-balanced `MultiTiltZhangFocalAutoLocker`, blind 50/50 out-of-fold vergence calibration, 5-rule correlated-GUM (`J * Sigma * J^T`) statutory ADA/IBC checks, and real-scalar `Z3DropzoneGraduationGate` (`G1..G7`).
   - **Branch A** (IF AND ONLY IF real decoded `SV_20261231_*` photons satisfy ALL 7 `G1..G7` gates, `zhang_well_conditioned == True`, `COMPLIANT_PASS`, and `P(flip) <= 0.05`): constructively certifies `CONJ-AUTO-116` (`0 sorry`, `total_theorems_indexed == 136`) and marks `PLAN-59` `FULFILLED`.
   - **Branch B** (otherwise): preserves `CONJ-AUTO-116` `RESERVED_UNMINTED` (`0` synthetic fallback, `0` threshold relaxation), preserves `PLAN-59` `QUARANTINED_EMPIRICAL`, and logs `SCAR-PIN01-BATCH3-DAYLIGHT-DIAGNOSTIC-V212` plus CEGIS rescan target `(Z*, tilt*, DN_range*, K_frames*, b_eff_mm*)`.
4. **`Z3Batch3DaylightSaboteurGate` (`10/10` Traps) & `8/8` AST Mutant Kill**
   - Verifies Z3/Python parity across synthetic fallback, un-scrubbed ISOBMFF metadata, Dec 29 cohort contamination, flat-pose Zhang spoof, glare-clipped PTC spoof, unattested `CONJ-AUTO-116` mint, `> $0.15` escrow overrun, stale `pre-deploy-local-preview` revision stamp, and `TaintLevel` downgrade traps.
5. **Cockpit Live Revision Fix & Observatory Panel 15 (`scripts/sync_cockpit_drive_feed.py`, `web/dreamland_webgpu_observatory.html`)**
   - Resolves `Cloud Run Revision:` live via `gcloud run services describe dream-mcp-cortex --format='value(status.latestReadyRevisionName)'` rather than printing `pre-deploy-local-preview`.
   - Renders `## Latest Batch-3 Daylight PIN-01 L4 Photogrammetry` in Drive Cockpit Feed and Panel 15 (`#panel-pin01-batch3-v212`) via strict `textContent`.
   - Exposes `@Dream` zero-refresh hot-reads `PIN01_BATCH3_V212_AUDIT` & `READ_LATEST_BATCH3_PIN01_L4` (`dream_tool_count == 10`).
