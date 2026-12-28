# Dockerfile — Scale-to-Zero Cloud Run Container for Project Dreamland v11.0 (@Dream / dream-mcp-cortex)
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONPATH=/app/src \
    DREAMLAND_GCS_BUCKET=goldrater-aurora-artifacts \
    PORT=8080

WORKDIR /app

COPY requirements.txt pyproject.toml ./
COPY src/ /app/src/
COPY data/ /app/data/
COPY firmware/ /app/firmware/
COPY hardware/ /app/hardware/
COPY infra/ /app/infra/
COPY Dockerfile.dream_job_l4 /app/Dockerfile.dream_job_l4
COPY scripts/unbox_xreal_dock.sh /app/scripts/unbox_xreal_dock.sh
COPY scripts/agy_bus_dispatcher.py /app/scripts/agy_bus_dispatcher.py
COPY scripts/install_agy_dispatcher_systemd.sh /app/scripts/install_agy_dispatcher_systemd.sh
COPY scripts/setup_pubsub_bus_notifications.sh /app/scripts/setup_pubsub_bus_notifications.sh
COPY scripts/deploy_dream_sleep_job.sh /app/scripts/deploy_dream_sleep_job.sh
COPY docs/dreamland/sidecars ./docs/dreamland/sidecars
COPY docs/dreamland/quartermaster ./docs/dreamland/quartermaster
COPY docs/dreamland/pmel ./docs/dreamland/pmel
COPY docs/dreamland/dreamstem ./docs/dreamland/dreamstem
COPY docs/dreamland/memory ./docs/dreamland/memory
COPY docs/dreamland/mjx ./docs/dreamland/mjx
COPY docs/dreamland/federation ./docs/dreamland/federation
COPY web/ /app/web/

RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir --no-deps . \
    && useradd --create-home --uid 10001 dreamuser \
    && mkdir -p /tmp/dreamland_v110 \
    && chown -R dreamuser:dreamuser /app /tmp/dreamland_v110

USER dreamuser

# Build-time deterministic 10-tool MCP protocol, Z3/SciPy parity, v17.1.0 BQ Public/OCI+BLAKE3/WebGPU, v17.0.0 MJX/PubSub/L4, v16.5.0 Fractal CLS, v16.4.0 DreamStem, v16.3.0 PMEL, v16.2.0 Quartermaster v1.1, v16.0.0 HIL, v15.2.0 dispatcher, v15.1.0 Fab DRC, DAYDREAM, benchmarks & RP2350 smoke gate
RUN python3 -m dream_mcp.server --smoke \
    && python3 -c "import os; from dream_mcp import DREAM_RESOURCE_NAME, VERSION; from dream_mcp.server import app, DREAM_TOOL_NAMES, DreamMcpService; from dream_mcp.store import DreamScopedStore, InMemoryGcsStore; from dreamland.rational_matrix_proof import get_solver_backend_info, verify_polyhedral_feasibility_z3; from dreamland.public_benchmarks import load_public_benchmark_anonymized; from dreamland.acoustic_3d_simplex import verify_rp2350_pio_pdm_firmware; from dreamland.xreal_aura_dock import XRealBundleProfileRegistry; from dreamland.fab_compiler_drc import verify_fab_artifacts_on_disk; from dreamland.agy_dispatcher import verify_systemd_installer_on_disk; from dreamland.quartermaster import verify_quartermaster_v162_dossiers_on_disk; from dreamland.pmel_metrology import run_pmel_v163_audit; from dreamland.dreamstem import run_dreamstem_v164_audit; from dreamland.fractal_cls_memory import run_fractal_cls_v165_audit; from dreamland.mjx_digital_twin import run_mjx_twin_v170_audit; from dreamland.pubsub_sleep_jobs import run_pubsub_l4_v170_audit; from dreamland.bq_public_observatory import run_bq_public_v171_audit; from dreamland.epistemic_capsules import run_capsule_webgpu_v171_audit; bi = get_solver_backend_info(); assert bi['scipy_available'] is True and bi['z3_available'] is True, bi; zres = verify_polyhedral_feasibility_z3(['x >= 1', 'x + y == 3'], ['x', 'y']); assert zres['backend'] == 'z3_smt' and zres['feasible'] is True, zres; pb = load_public_benchmark_anonymized('public:nist_wampler'); assert pb['row_count'] == 21; fw = verify_rp2350_pio_pdm_firmware('/app'); assert fw['rp2350_pio_pdm_firmware_verified'] is True, fw; xa = XRealBundleProfileRegistry().audit_bundle_profiles(); assert xa['xreal_3profile_dock_verified'] is True, xa; fb = verify_fab_artifacts_on_disk('/app'); assert fb['ok'] is True and fb['gerber_zip_drc_and_creepage_verified'] is True and fb['stl_meshes_watertight_manifold_verified'] is True, fb; sd = verify_systemd_installer_on_disk('/app'); assert sd['ok'] is True and sd['systemd_installer_syntax_verified'] is True, sd; qd = verify_quartermaster_v162_dossiers_on_disk('/app'); assert qd['ok'] is True and qd['hw02d_l1_sku_crosswire_repaired'] is True and qd['hw03_pendulum_psu_dossier_generated'] is True and qd['master_consolidated_bench_cart_generated'] is True, qd; pm = run_pmel_v163_audit('/app', write_docs=False); assert pm['ok'] is True and pm['iso_gum_uncertainty_engine_verified'] is True and pm['asme_guardband_abstention_verified'] is True and pm['z3_first_power_interlock_verified'] is True and pm['first_power_hazards_caught'] >= 6, pm; ds = run_dreamstem_v164_audit('/app', write_docs=False, quiet_steps=2000); assert ds['ok'] is True and ds['causal_ring_30s_horizon_verified'] is True and ds['gum_ville_wake_gate_verified'] is True and ds['selective_habituation_non_deafness_verified'] is True and ds['habituation_sabotage_traps_caught'] >= 6, ds; fc = run_fractal_cls_v165_audit('/app', write_docs=False); assert fc['ok'] is True and fc['haar_parseval_energy_conserved'] is True and fc['m0_to_m1_eviction_cascade_verified'] is True and fc['scale_breaking_gum_floor_verified'] is True and fc['rg_sleep_zero_scar_forgetting_verified'] is True and fc['cls_sabotage_traps_caught'] >= 6, fc; mj = run_mjx_twin_v170_audit('/app', include_live_jax_vmap=False, write_docs=False); assert mj['ok'] is True and mj['mjcf_stl_inertia_closure_verified'] is True, mj; ps = run_pubsub_l4_v170_audit('/app', write_docs=False); assert ps['ok'] is True and ps['l4_cloud_run_job_manifest_verified'] is True and ps['pubsub_streaming_pull_fallback_verified'] is True and ps['fiduciary_sabotage_traps_caught'] >= 6, ps; bq = run_bq_public_v171_audit('/app', write_docs=False); assert bq['ok'] is True and bq['bq_dry_run_50mib_guard_verified'] is True and bq['bq_public_laws_recovered'] >= 3 and bq['spurious_noise_laws_admitted'] == 0, bq; cw = run_capsule_webgpu_v171_audit('/app', write_docs=False); assert cw['ok'] is True and cw['oci_iroh_capsule_roundtrip_verified'] is True and cw['zero_trust_peer_quarantine_verified'] is True and cw['webgpu_wgsl_observatory_verified'] is True and cw['federation_bq_sabotage_traps_caught'] >= 6, cw; os.chdir('/tmp'); store_mem = DreamScopedStore(InMemoryGcsStore()); svc = DreamMcpService(store_mem); dd = svc.call_tool('dream', {'mode': 'DAYDREAM', 'persist_overlay': False}); assert dd['ok'] is True and dd['persisted_overlay'] is False and dd['daydream_theorems_proved_count'] == 3, dd; pl = svc.call_tool('dream', {'mode': 'PLAY', 'action': 'DAYDREAM_EPISODE', 'auto_commit_overlay': False}); assert pl['ok'] is True and pl['persisted_overlay'] is False, pl; fd = svc.call_tool('dream', {'mode': 'FAB_DRC'}); assert fd['ok'] is True, fd; ag = svc.call_tool('dream', {'mode': 'AGY_DISPATCHER'}); assert ag['ok'] is True, ag; hl = svc.call_tool('dream', {'mode': 'HIL_DIGITAL_TWIN', 'action': 'STATUS'}); assert hl['ok'] is True and hl['bounded_tw1_report']['final_state'] == 'QUIESCENT', hl; qm = svc.call_tool('dream', {'mode': 'QUARTERMASTER', 'action': 'QUARTERMASTER_MASTER_CART'}); assert qm['ok'] is True and qm['z3_eight_gate_verifier_active'] is True and qm['actual_spend_executed_usd'] == 0.0 and qm['auto_checkout_permitted'] is False, qm; pr = svc.call_tool('dream', {'mode': 'PMEL_METROLOGY', 'action': 'PMEL_FIRST_POWER_INTERLOCK'}); assert pr['ok'] is True and pr['z3_first_power_interlock_verified'] is True and pr['first_power_hazards_caught'] >= 6, pr; ds_res = svc.call_tool('dream', {'mode': 'DREAMSTEM', 'action': 'DREAMSTEM_AUDIT'}); assert ds_res['ok'] is True and ds_res['causal_ring_30s_horizon_verified'] is True and ds_res['habituation_sabotage_traps_caught'] >= 6 and ds_res['overlay_mutated'] is False, ds_res; fc_res = svc.call_tool('dream', {'mode': 'FRACTAL_CLS_MEMORY', 'action': 'FRACTAL_CLS_AUDIT'}); assert fc_res['ok'] is True and fc_res['haar_parseval_energy_conserved'] is True and fc_res['cls_sabotage_traps_caught'] >= 6 and fc_res['overlay_mutated'] is False, fc_res; mj_res = svc.call_tool('dream', {'mode': 'MJX_DIGITAL_TWIN', 'action': 'MJX_TWIN_AUDIT'}); assert mj_res['ok'] is True and mj_res['mjcf_stl_inertia_closure_verified'] is True and mj_res['overlay_mutated'] is False, mj_res; ps_res = svc.call_tool('dream', {'mode': 'PUBSUB_SLEEP_JOBS', 'action': 'PUBSUB_L4_JOB_AUDIT'}); assert ps_res['ok'] is True and ps_res['fiduciary_sabotage_traps_caught'] >= 6 and ps_res['overlay_mutated'] is False, ps_res; bq_res = svc.call_tool('dream', {'mode': 'BQ_PUBLIC_OBSERVATORY', 'action': 'BQ_PUBLIC_AUDIT'}); assert bq_res['ok'] is True and bq_res['bq_public_laws_recovered'] >= 3 and bq_res['overlay_mutated'] is False, bq_res; cw_res = svc.call_tool('dream', {'mode': 'EPISTEMIC_CAPSULES', 'action': 'CAPSULE_FEDERATION_AUDIT'}); assert cw_res['ok'] is True and cw_res['oci_iroh_capsule_roundtrip_verified'] is True and cw_res['overlay_mutated'] is False, cw_res; assert store_mem.get_generation('dreamland/live_overlay/overlay_state.json') == 0; assert app is not None and VERSION == '17.1.0' and DREAM_RESOURCE_NAME == 'Dream' and len(DREAM_TOOL_NAMES) == 10 and DREAM_TOOL_NAMES == sorted(DREAM_TOOL_NAMES) and 'dream_open_collider' in DREAM_TOOL_NAMES"

EXPOSE 8080

CMD ["python3", "-m", "dream_mcp.server"]
